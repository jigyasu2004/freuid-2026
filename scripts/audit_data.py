#!/usr/bin/env python3
"""Inventory competition files and image integrity without modifying data."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from PIL import ExifTags, Image, UnidentifiedImageError

SUPPORTED_EXTENSIONS = {".jpeg", ".jpg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inspect_csv(path: Path) -> dict[str, Any]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle)
        header = next(reader, [])
        row_count = sum(1 for _ in reader)
    return {"path": str(path), "columns": header, "rows": row_count}


def main() -> None:
    args = parse_args()
    files = sorted(path for path in args.root.rglob("*") if path.is_file())
    report: dict[str, Any] = {
        "root": str(args.root.resolve()),
        "file_count": len(files),
        "total_bytes": sum(path.stat().st_size for path in files),
        "suffix_counts": Counter(path.suffix.lower() or "<none>" for path in files),
        "csvs": [],
        "images": {},
    }

    for path in files:
        if path.suffix.lower() == ".csv":
            report["csvs"].append(inspect_csv(path))

    image_paths = [path for path in files if path.suffix.lower() in SUPPORTED_EXTENSIONS]
    formats: Counter[str] = Counter()
    dimensions: Counter[str] = Counter()
    modes: Counter[str] = Counter()
    exif_tags: Counter[str] = Counter()
    failures: list[dict[str, str]] = []
    hashes: dict[str, list[str]] = defaultdict(list)
    for path in image_paths:
        hashes[sha256(path)].append(str(path))
        try:
            with Image.open(path) as image:
                image.verify()
            with Image.open(path) as image:
                formats[str(image.format)] += 1
                dimensions[f"{image.width}x{image.height}"] += 1
                modes[image.mode] += 1
                for tag_id in image.getexif():
                    exif_tags[str(ExifTags.TAGS.get(tag_id, tag_id))] += 1
        except (OSError, UnidentifiedImageError) as exc:
            failures.append({"path": str(path), "error": str(exc)})

    report["images"] = {
        "count": len(image_paths),
        "formats": formats,
        "dimensions": dimensions,
        "modes": modes,
        "exif_tag_counts": exif_tags,
        "decode_failures": failures,
        "exact_duplicate_groups": [paths for paths in hashes.values() if len(paths) > 1],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {args.output} ({len(image_paths)} images, {len(failures)} failures)")


if __name__ == "__main__":
    main()

