#!/usr/bin/env python3
"""Frozen private-track inference entrypoint.

This wraps the pinned ETRI_MobilityAI capture-card implementation and changes
only the ensemble coefficients. Both supported variants were selected and
recorded before private-test release.
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM_SCRIPT = ROOT / "third_party" / "etri_mobilityai" / "scripts" / "docker_infer.py"
CHECKPOINTS = [
    ROOT / "checkpoints" / "exp_e6_fda" / "epoch2.pt",
    ROOT / "checkpoints" / "exp_e6reg_fda1120" / "epoch1.pt",
]
BLENDS = {
    "aggressive": np.asarray([0.005, 0.995], dtype=np.float64),
    "conservative": np.asarray([0.015, 0.985], dtype=np.float64),
}
FILL = 0.5


def load_upstream():
    spec = importlib.util.spec_from_file_location("etri_capture_infer", UPSTREAM_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load pinned upstream inference: {UPSTREAM_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    variant = os.environ.get("FREUID_BLEND", "aggressive").lower()
    if variant not in BLENDS:
        raise SystemExit(f"FREUID_BLEND must be one of {sorted(BLENDS)}")
    weights = BLENDS[variant]
    upstream = load_upstream()
    data_dir = os.environ.get("FREUID_DATA_DIR", "/data")
    output_dir = Path(os.environ.get("FREUID_OUT_DIR", "/submissions"))
    output_dir.mkdir(parents=True, exist_ok=True)

    frame = upstream.index_data(data_dir)
    print(f"[freuid] {len(frame)} images | device={upstream.DEVICE} | blend={variant}")
    if frame.empty:
        pd.DataFrame(columns=["id", "label"]).to_csv(output_dir / "submission.csv", index=False)
        return

    per_model = [upstream.run_one(str(checkpoint), frame) for checkpoint in CHECKPOINTS]
    labels: list[float] = []
    for image_id in frame.image_id.astype(str):
        values = np.asarray([predictions.get(image_id, np.nan) for predictions in per_model])
        valid = np.isfinite(values)
        if valid.any():
            valid_weights = weights[valid] / weights[valid].sum()
            labels.append(float(values[valid] @ valid_weights))
        else:
            labels.append(FILL)

    submission = pd.DataFrame({"id": frame.image_id.astype(str), "label": labels})
    submission.label = submission.label.fillna(FILL).clip(0.0, 1.0)
    submission.to_csv(output_dir / "submission.csv", index=False)
    print(f"[freuid] wrote {len(submission)} rows to {output_dir / 'submission.csv'}")


if __name__ == "__main__":
    main()
