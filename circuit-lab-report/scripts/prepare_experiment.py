#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Create the per-experiment folder layout and copy input files safely.

Usage:
  python prepare_experiment.py --root "X:\\电路实验" --name "实验10" \
      --source "D:\\path\\source.pdf" --data "D:\\path\\screenshots"

Result:
  <root>/<name>/{data,work,figs,review,final}/
  sources are copied to <root>/<name>/ (file name preserved);
  data files/folders are copied into <root>/<name>/data/.
Existing destination files are never overwritten (skipped with a note).
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

SUBDIRS = ("data", "work", "figs", "review", "final")


def _copy_one(src: Path, dst_dir: Path) -> str:
    if not src.exists():
        return f"MISSING  {src}"
    if not src.is_file():
        return f"SKIP     {src} (not a file)"
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / src.name
    if dst.exists():
        if dst.resolve() == src.resolve():
            return f"KEEP     {dst} (same file)"
        return f"SKIP     {dst} (already exists)"
    shutil.copy2(src, dst)
    return f"COPIED   {dst}"


def _copy_data(src: Path, data_dir: Path) -> list[str]:
    if not src.exists():
        return [f"MISSING  {src}"]
    if src.is_dir():
        out: list[str] = []
        for p in sorted(src.iterdir()):
            if p.is_file():
                out.append(_copy_one(p, data_dir))
        return out
    return [_copy_one(src, data_dir)]


def main() -> int:
    ap = argparse.ArgumentParser(description="Create one folder per experiment and copy raw inputs.")
    ap.add_argument("--root", required=True, help="workspace root, e.g. X:\\电路实验")
    ap.add_argument("--name", required=True, help="experiment folder name, e.g. 实验10")
    ap.add_argument("--source", action="append", default=[], help="source PDF/image, may repeat")
    ap.add_argument("--data", action="append", default=[], help="data file or folder, may repeat")
    ap.add_argument("--dry-run", action="store_true", help="print actions without creating files")
    args = ap.parse_args()

    root = Path(args.root).expanduser().resolve()
    exp = root / args.name
    if not root.exists():
        print(f"ERROR: root does not exist: {root}", file=sys.stderr)
        return 2
    if args.dry_run:
        print(f"[dry-run] experiment folder: {exp}")
        for sub in SUBDIRS:
            print(f"[dry-run] mkdir {exp / sub}")
        for s in args.source:
            print(f"[dry-run] source -> {exp}: {s}")
        for d in args.data:
            print(f"[dry-run] data -> {exp / 'data'}: {d}")
        return 0

    exp.mkdir(parents=True, exist_ok=True)
    for sub in SUBDIRS:
        (exp / sub).mkdir(parents=True, exist_ok=True)

    print(f"experiment folder: {exp}")
    for s in args.source:
        print(_copy_one(Path(s).expanduser(), exp))
    for d in args.data:
        for line in _copy_data(Path(d).expanduser(), exp / "data"):
            print(line)

    print("\nlayout:")
    for p in [exp, *[exp / s for s in SUBDIRS]]:
        print(f"  {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
