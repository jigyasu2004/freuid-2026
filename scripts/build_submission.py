#!/usr/bin/env python3
"""Merge predictions for currently available images into the full Kaggle template.

The unreleased private rows are always assigned one explicit, fixed placeholder.
Keeping this value unchanged is required for honest public-leaderboard
comparisons because the organizers reported that the custom evaluator can be
influenced by private-row values.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", type=Path, default=Path("data/raw/sample_submission.csv"))
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--placeholder", type=float, default=0.5)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    template = pd.read_csv(args.template, dtype={"id": str})
    predictions = pd.read_csv(args.predictions, dtype={"id": str})
    required = ["id", "label"]
    if list(template.columns) != required or list(predictions.columns) != required:
        raise SystemExit("template and predictions must contain exactly: id,label")
    if template.id.duplicated().any() or predictions.id.duplicated().any():
        raise SystemExit("duplicate ids are not allowed")
    if not np.isfinite(predictions.label.to_numpy(dtype=float)).all():
        raise SystemExit("prediction labels must be finite")
    if not 0.0 <= args.placeholder <= 1.0:
        raise SystemExit("placeholder must be in [0,1]")
    extra = set(predictions.id) - set(template.id)
    if extra:
        raise SystemExit(f"predictions contain {len(extra)} ids absent from the template")

    output = template[["id"]].copy()
    output["label"] = float(args.placeholder)
    score_by_id = predictions.set_index("id")["label"]
    matched = output.id.isin(score_by_id.index)
    output.loc[matched, "label"] = output.loc[matched, "id"].map(score_by_id).astype(float)
    if len(output) != len(template) or output.id.duplicated().any():
        raise RuntimeError("output integrity failure")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(args.output, index=False)
    print(
        f"wrote {len(output)} rows to {args.output}: "
        f"{int(matched.sum())} predicted, {int((~matched).sum())} fixed placeholders"
    )


if __name__ == "__main__":
    main()
