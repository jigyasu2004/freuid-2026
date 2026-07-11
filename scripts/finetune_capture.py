#!/usr/bin/env python3
"""Low-LR capture adaptation from a public, permissively licensed checkpoint.

This is intentionally a pre-freeze training script. It never reads test images.
The starting checkpoint and its license/provenance must be recorded in the
technical report; the default expected format is the MIT-licensed checkpoint
published at https://github.com/hungpv297/freuid2026-submission.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import timm
import torch
from sklearn.model_selection import train_test_split
from torch import nn
from torch.utils.data import DataLoader, Dataset

from freuid.metrics import det_metrics, freuid_score

cv2.setNumThreads(0)
MEAN = np.asarray([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.asarray([0.229, 0.224, 0.225], dtype=np.float32)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", type=Path, default=Path("data/raw/train_labels.csv"))
    parser.add_argument("--images", type=Path, default=Path("data/train_subset"))
    parser.add_argument("--init", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--lr", type=float, default=1e-5)
    parser.add_argument("--weight-decay", type=float, default=1e-5)
    parser.add_argument("--capture-probability", type=float, default=0.75)
    parser.add_argument("--seed", type=int, default=20260711)
    return parser.parse_args()


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def recapture(image: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Simulate perspective, resampling, print/sensor texture, and re-encoding."""

    height, width = image.shape[:2]
    jitter = 0.035
    source = np.float32([[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]])
    scale = np.float32([width, height])
    destination = source + rng.uniform(-jitter, jitter, size=(4, 2)).astype(np.float32) * scale
    matrix = cv2.getPerspectiveTransform(source, destination)
    image = cv2.warpPerspective(
        image, matrix, (width, height), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101
    )

    shrink = float(rng.uniform(0.35, 0.85))
    small = cv2.resize(
        image,
        (max(32, int(width * shrink)), max(32, int(height * shrink))),
        interpolation=int(rng.choice([cv2.INTER_AREA, cv2.INTER_LINEAR])),
    )
    image = cv2.resize(
        small,
        (width, height),
        interpolation=int(rng.choice([cv2.INTER_LINEAR, cv2.INTER_CUBIC, cv2.INTER_LANCZOS4])),
    )

    if rng.random() < 0.8:
        sigma = float(rng.uniform(0.15, 1.25))
        image = cv2.GaussianBlur(image, (0, 0), sigmaX=sigma, sigmaY=sigma)

    # Broad lighting gradient and mild gamma/color response changes.
    yy, xx = np.mgrid[:height, :width]
    angle = float(rng.uniform(0, 2 * np.pi))
    gradient = np.cos(angle) * (xx / max(1, width - 1) - 0.5) + np.sin(angle) * (
        yy / max(1, height - 1) - 0.5
    )
    gain = 1.0 + float(rng.uniform(-0.30, 0.30)) * gradient[..., None]
    work = np.clip(image.astype(np.float32) * gain, 0, 255) / 255.0
    gamma = float(rng.uniform(0.75, 1.35))
    work = np.power(work, gamma)
    channel_gain = rng.uniform(0.90, 1.10, size=(1, 1, 3)).astype(np.float32)
    work = np.clip(work * channel_gain, 0, 1)

    # Sensor noise and faint periodic print/display interference.
    noise_std = float(rng.uniform(1.0, 7.0)) / 255.0
    work += rng.normal(0.0, noise_std, size=work.shape).astype(np.float32)
    if rng.random() < 0.5:
        frequency = float(rng.uniform(0.035, 0.16))
        phase = float(rng.uniform(0, 2 * np.pi))
        stripes = np.sin((xx * math.cos(angle) + yy * math.sin(angle)) * frequency + phase)
        work += stripes[..., None].astype(np.float32) * float(rng.uniform(0.003, 0.025))
    image = np.clip(work * 255.0, 0, 255).astype(np.uint8)

    quality = int(rng.integers(35, 96))
    ok, encoded = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if ok:
        decoded = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
        if decoded is not None:
            image = decoded
    return image


class FraudDataset(Dataset):
    def __init__(
        self,
        frame: pd.DataFrame,
        image_dir: Path,
        image_size: int,
        *,
        training: bool,
        force_capture: bool = False,
        capture_probability: float = 0.75,
        seed: int = 0,
    ) -> None:
        self.frame = frame.reset_index(drop=True)
        self.image_dir = image_dir
        self.image_size = image_size
        self.training = training
        self.force_capture = force_capture
        self.capture_probability = capture_probability
        self.seed = seed

    def __len__(self) -> int:
        return len(self.frame)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, torch.Tensor]:
        row = self.frame.iloc[index]
        image = cv2.imread(str(self.image_dir / f"{row.id}.jpeg"), cv2.IMREAD_COLOR)
        if image is None:
            raise RuntimeError(f"failed to decode {row.id}")
        # Training workers receive deterministic NumPy seeds in ``worker_init``;
        # draw a child seed instead of using OS entropy on every sample.
        rng = (
            np.random.default_rng(self.seed + index)
            if not self.training
            else np.random.default_rng(int(np.random.randint(0, 2**32 - 1)))
        )
        do_capture = self.force_capture or (self.training and rng.random() < self.capture_probability)
        if do_capture:
            # Generate capture artifacts at a moderate pre-resize resolution.
            # The source images are up to 1585 px wide; doing every warp/noise
            # operation there starves the GPU without creating useful detail
            # for a 512 px model input.
            max_side = int(round(self.image_size * 1.5))
            if max(image.shape[:2]) > max_side:
                scale = max_side / max(image.shape[:2])
                image = cv2.resize(
                    image,
                    (max(32, int(round(image.shape[1] * scale))), max(32, int(round(image.shape[0] * scale)))),
                    interpolation=cv2.INTER_AREA,
                )
            image = recapture(image, rng)
        if self.training and rng.random() < 0.5:
            image = image[:, ::-1]
        if self.training and rng.random() < 0.1:
            image = image[::-1, ::-1]
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image = cv2.resize(image, (self.image_size, self.image_size), interpolation=cv2.INTER_LINEAR)
        image = (image.astype(np.float32) / 255.0 - MEAN) / STD
        tensor = torch.from_numpy(np.ascontiguousarray(image.transpose(2, 0, 1)))
        return tensor, torch.tensor(float(row.label), dtype=torch.float32)


def worker_init(worker_id: int) -> None:
    cv2.setNumThreads(0)
    seed = torch.initial_seed() % (2**32)
    np.random.seed(seed + worker_id)
    random.seed(seed + worker_id)


@torch.inference_mode()
def evaluate(model: nn.Module, loader: DataLoader, device: torch.device) -> dict[str, float]:
    model.eval()
    truth: list[np.ndarray] = []
    scores: list[np.ndarray] = []
    for images, labels in loader:
        images = images.to(device, non_blocking=True, memory_format=torch.channels_last)
        with torch.autocast("cuda", dtype=torch.bfloat16):
            prediction = torch.sigmoid(model(images).squeeze(1).float())
        truth.append(labels.numpy())
        scores.append(prediction.cpu().numpy())
    y_true = np.concatenate(truth).astype(np.int8)
    y_score = np.concatenate(scores)
    det = det_metrics(y_true, y_score)
    return {
        "freuid": freuid_score(y_true, y_score),
        "audet": det.audet,
        "apcer_at_1pct_bpcer": det.apcer_at_bpcer,
    }


def main() -> None:
    args = parse_args()
    seed_everything(args.seed)
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is required for this pre-freeze adaptation run")
    device = torch.device("cuda")
    torch.backends.cudnn.benchmark = True
    torch.backends.cuda.matmul.allow_tf32 = True

    labels = pd.read_csv(args.labels)
    available = {path.stem for path in args.images.glob("*.jpeg")}
    labels = labels[labels.id.astype(str).isin(available)].copy()
    labels["stratum"] = labels["type"].astype(str) + ":" + labels["label"].astype(str)
    # Never adapt on the scarce real captured rows. Keep all of them as a
    # named stress slice and split only the digital rows for the main audit.
    real_capture = labels[~labels["is_digital"]].copy()
    digital = labels[labels["is_digital"]].copy()
    train, validation = train_test_split(
        digital, test_size=0.10, random_state=args.seed, stratify=digital["stratum"]
    )

    checkpoint = torch.load(args.init, map_location="cpu", weights_only=False)
    config = checkpoint["cfg"]
    model_name = config["model"]
    image_size = int(config["imgsz"])
    model = timm.create_model(model_name, pretrained=False, num_classes=1)
    model.load_state_dict(checkpoint["model"])
    model = model.to(device).to(memory_format=torch.channels_last)

    train_loader = DataLoader(
        FraudDataset(
            train,
            args.images,
            image_size,
            training=True,
            capture_probability=args.capture_probability,
            seed=args.seed,
        ),
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=args.workers,
        pin_memory=True,
        drop_last=True,
        persistent_workers=args.workers > 0,
        worker_init_fn=worker_init,
    )
    eval_loaders = {
        "clean": DataLoader(
            FraudDataset(validation, args.images, image_size, training=False, seed=args.seed),
            batch_size=args.batch_size * 2,
            num_workers=args.workers,
            pin_memory=True,
            worker_init_fn=worker_init,
        ),
        "capture": DataLoader(
            FraudDataset(
                validation,
                args.images,
                image_size,
                training=False,
                force_capture=True,
                seed=args.seed + 100_000,
            ),
            batch_size=args.batch_size * 2,
            num_workers=args.workers,
            pin_memory=True,
            worker_init_fn=worker_init,
        ),
        "real_capture": DataLoader(
            FraudDataset(real_capture, args.images, image_size, training=False, seed=args.seed),
            batch_size=args.batch_size * 2,
            num_workers=args.workers,
            pin_memory=True,
            worker_init_fn=worker_init,
        ),
    }

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    total_steps = len(train_loader) * args.epochs
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(1, total_steps))
    criterion = nn.BCEWithLogitsLoss()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    log_path = args.output.with_suffix(".jsonl")

    def record(payload: dict) -> None:
        print(json.dumps(payload), flush=True)
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload) + "\n")

    initial_metrics = {name: evaluate(model, loader, device) for name, loader in eval_loaders.items()}
    record({"stage": "initial", **initial_metrics})
    best_worst = max(metric["freuid"] for metric in initial_metrics.values())
    for epoch in range(1, args.epochs + 1):
        model.train()
        started = time.time()
        running = 0.0
        for step, (images, labels_batch) in enumerate(train_loader, start=1):
            images = images.to(device, non_blocking=True, memory_format=torch.channels_last)
            labels_batch = labels_batch.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                loss = criterion(model(images).squeeze(1), labels_batch)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            running += float(loss.detach())
            if step % 100 == 0:
                record(
                    {
                        "stage": "progress",
                        "epoch": epoch,
                        "step": step,
                        "steps": len(train_loader),
                        "loss_mean": running / step,
                        "seconds": time.time() - started,
                    }
                )
        metrics = {name: evaluate(model, loader, device) for name, loader in eval_loaders.items()}
        worst = max(metric["freuid"] for metric in metrics.values())
        record(
            {
                "stage": "epoch",
                "epoch": epoch,
                "loss": running / max(1, len(train_loader)),
                "seconds": time.time() - started,
                "lr": optimizer.param_groups[0]["lr"],
                "worst_freuid": worst,
                **metrics,
            }
        )
        if worst < best_worst:
            best_worst = worst
            torch.save(
                {
                    "model": model.state_dict(),
                    "cfg": {
                        **config,
                        "capture_adaptation": vars(args),
                        "external_init": "hungpv297/freuid2026-submission@2927f711",
                    },
                    "metrics": metrics,
                },
                args.output,
            )
            record({"stage": "saved", "epoch": epoch, "path": str(args.output)})


if __name__ == "__main__":
    main()
