#!/usr/bin/env python3
"""Validate a FREUID submission against a flat test-image directory."""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

SUPPORTED_EXTENSIONS = {".jpeg", ".jpg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("submission", type=Path)
    parser.add_argument("image_dir", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    expected = {
        path.stem
        for path in args.image_dir.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    }
    with args.submission.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != ["id", "label"]:
            raise SystemExit(f"expected columns ['id', 'label']; got {reader.fieldnames}")
        rows = list(reader)

    ids = [row["id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise SystemExit("submission contains duplicate ids")
    actual = set(ids)
    if missing := sorted(expected - actual):
        raise SystemExit(f"missing {len(missing)} ids; first: {missing[:5]}")
    if extra := sorted(actual - expected):
        raise SystemExit(f"found {len(extra)} extra ids; first: {extra[:5]}")
    for index, row in enumerate(rows, start=2):
        try:
            value = float(row["label"])
        except ValueError as exc:
            raise SystemExit(f"non-numeric label on CSV row {index}") from exc
        if not math.isfinite(value):
            raise SystemExit(f"non-finite label on CSV row {index}")
    print(f"valid submission: {len(rows)} unique rows")


if __name__ == "__main__":
    main()

