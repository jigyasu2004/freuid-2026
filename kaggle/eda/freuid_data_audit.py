"""Private Kaggle-side audit for the FREUID 2026 competition data."""

from __future__ import annotations

import hashlib
import json
import os
import platform
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from PIL import ExifTags, Image, UnidentifiedImageError

ROOT = Path("/kaggle/input/the-freuid-challenge-2026-ijcai-ecai")
OUTPUT = Path("/kaggle/working")
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
SEED = 20260711


def json_default(value: Any) -> Any:
    if isinstance(value, (np.integer, np.floating)):
        return value.item()
    if isinstance(value, Counter):
        return dict(value)
    raise TypeError(type(value).__name__)


def file_sha256(path: Path) -> tuple[str, str]:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return str(path.relative_to(ROOT)), digest.hexdigest()


def inspect_image(path: Path) -> dict[str, Any]:
    row: dict[str, Any] = {"path": str(path.relative_to(ROOT))}
    try:
        with Image.open(path) as image:
            image.load()
            rgb = np.asarray(image.convert("RGB").resize((64, 64)), dtype=np.float32) / 255.0
            exif = image.getexif()
            row.update(
                width=image.width,
                height=image.height,
                mode=image.mode,
                format=image.format,
                mean_rgb=rgb.mean(axis=(0, 1)).round(6).tolist(),
                std_rgb=rgb.std(axis=(0, 1)).round(6).tolist(),
                exif_tags=sorted(str(ExifTags.TAGS.get(tag, tag)) for tag in exif),
                error=None,
            )
    except (OSError, UnidentifiedImageError) as exc:
        row["error"] = f"{type(exc).__name__}: {exc}"
    return row


def csv_audit(path: Path) -> dict[str, Any]:
    relative = str(path.relative_to(ROOT))
    try:
        frame = pd.read_csv(path)
    except Exception as exc:
        return {"path": relative, "error": f"{type(exc).__name__}: {exc}"}
    result: dict[str, Any] = {
        "path": relative,
        "rows": len(frame),
        "columns": list(frame.columns),
        "dtypes": {column: str(dtype) for column, dtype in frame.dtypes.items()},
        "null_counts": frame.isna().sum().to_dict(),
        "unique_counts": frame.nunique(dropna=False).to_dict(),
        "head": frame.head(5).to_dict(orient="records"),
    }
    for column in frame.columns:
        if frame[column].nunique(dropna=False) <= 50:
            result.setdefault("value_counts", {})[column] = (
                frame[column]
                .astype("string")
                .fillna("<NA>")
                .value_counts(dropna=False)
                .head(50)
                .to_dict()
            )
    return result


def main() -> None:
    print("environment", platform.platform(), os.cpu_count())
    print("root", ROOT, "exists", ROOT.exists())
    files = sorted(path for path in ROOT.rglob("*") if path.is_file())
    rows = []
    for path in files:
        relative = path.relative_to(ROOT)
        rows.append(
            {
                "path": str(relative),
                "size": path.stat().st_size,
                "suffix": path.suffix.lower(),
                "top_level": relative.parts[0] if relative.parts else "<root>",
                "parent": str(relative.parent),
            }
        )
    inventory = pd.DataFrame(rows)
    inventory.to_csv(OUTPUT / "file_inventory.csv.gz", index=False, compression="gzip")

    images = [path for path in files if path.suffix.lower() in IMAGE_SUFFIXES]
    csvs = [path for path in files if path.suffix.lower() == ".csv"]
    summary: dict[str, Any] = {
        "root": str(ROOT),
        "file_count": len(files),
        "total_bytes": sum(path.stat().st_size for path in files),
        "image_count": len(images),
        "top_level_counts": Counter(row["top_level"] for row in rows),
        "top_level_bytes": inventory.groupby("top_level")["size"].sum().to_dict(),
        "suffix_counts": Counter(row["suffix"] or "<none>" for row in rows),
        "parent_counts": Counter(row["parent"] for row in rows),
        "csvs": [csv_audit(path) for path in csvs],
    }

    # Hash every image to detect exact duplicates and cross-directory leakage.
    print("hashing", len(images), "images")
    hash_paths: dict[str, list[str]] = defaultdict(list)
    with ThreadPoolExecutor(max_workers=min(16, os.cpu_count() or 4)) as executor:
        for relative, digest in executor.map(file_sha256, images, chunksize=32):
            hash_paths[digest].append(relative)
    duplicate_groups = [paths for paths in hash_paths.values() if len(paths) > 1]
    summary["exact_duplicate_groups"] = duplicate_groups
    summary["exact_duplicate_image_count"] = sum(len(group) for group in duplicate_groups)

    # Decode a deterministic, path-uniform sample for acquisition statistics.
    rng = np.random.default_rng(SEED)
    sample_size = min(2000, len(images))
    sample_indices = rng.choice(len(images), size=sample_size, replace=False) if images else []
    sampled = [images[int(index)] for index in sorted(sample_indices)]
    print("decoding sample", len(sampled))
    with ThreadPoolExecutor(max_workers=min(16, os.cpu_count() or 4)) as executor:
        image_rows = list(executor.map(inspect_image, sampled, chunksize=16))
    pd.DataFrame(image_rows).to_json(
        OUTPUT / "sampled_image_stats.jsonl", orient="records", lines=True
    )
    valid = [row for row in image_rows if row.get("error") is None]
    summary["sampled_image_summary"] = {
        "count": len(image_rows),
        "decode_errors": [row for row in image_rows if row.get("error")],
        "formats": Counter(row["format"] for row in valid),
        "modes": Counter(row["mode"] for row in valid),
        "dimensions": Counter(f"{row['width']}x{row['height']}" for row in valid),
        "exif_tags": Counter(tag for row in valid for tag in row["exif_tags"]),
    }

    (OUTPUT / "data_audit.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True, default=json_default), encoding="utf-8"
    )
    print(json.dumps({key: summary[key] for key in [
        "file_count", "total_bytes", "image_count", "top_level_counts",
        "top_level_bytes", "suffix_counts", "parent_counts",
        "exact_duplicate_image_count", "sampled_image_summary",
    ]}, indent=2, default=json_default))
    print("CSV AUDITS")
    print(json.dumps(summary["csvs"], indent=2, default=json_default))
    print("audit complete")


if __name__ == "__main__":
    main()
