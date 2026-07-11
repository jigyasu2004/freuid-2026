#!/usr/bin/env python3
"""Create a fixed weighted blend from aligned per-model prediction columns."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def parse_weights(value: str) -> np.ndarray:
    weights = np.asarray([float(item) for item in value.split(",")], dtype=np.float64)
    if weights.size == 0 or not np.isfinite(weights).all() or (weights < 0).any():
        raise argparse.ArgumentTypeError("weights must be finite, non-negative numbers")
    total = float(weights.sum())
    if total <= 0:
        raise argparse.ArgumentTypeError("at least one weight must be positive")
    return weights / total


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--columns", required=True, help="Comma-separated prediction columns")
    parser.add_argument("--weights", type=parse_weights, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    columns = [column.strip() for column in args.columns.split(",") if column.strip()]
    if len(columns) != len(args.weights):
        raise SystemExit("the numbers of columns and weights must match")

    frame = pd.read_csv(args.input, dtype={"id": str})
    if "id" not in frame or frame.id.duplicated().any():
        raise SystemExit("input must contain a unique id column")
    missing = set(columns) - set(frame.columns)
    if missing:
        raise SystemExit(f"missing prediction columns: {sorted(missing)}")
    values = frame[columns].to_numpy(dtype=np.float64)
    if not np.isfinite(values).all():
        raise SystemExit("prediction values must be finite")

    output = pd.DataFrame({"id": frame.id, "label": values @ args.weights})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(args.output, index=False)
    print(f"wrote {len(output)} predictions to {args.output}")


if __name__ == "__main__":
    main()
