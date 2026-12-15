# -*- coding: utf-8 -*-
"""Check runtime, fonts and optional dependencies for circuit-lab-report.

Run this first on a new machine / new agent:
    python scripts/doctor.py
Exit code 0 means core checks pass; 1 means a required item is missing.
"""
from __future__ import annotations

import importlib.util
import platform
import sys
from pathlib import Path

from common import (
    FONT_HEI,
    FONT_SONG,
    FONT_SONG_BOLD,
    FONT_TIMES,
    FONT_TIMES_BOLD,
)


def _check_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def main() -> None:
    print("Python:", sys.version.split()[0])
    print("Platform:", platform.platform())
    print("Executable:", sys.executable)
    print()

    required = {
        "fitz": "pymupdf",
        "reportlab": "reportlab",
        "matplotlib": "matplotlib",
        "PIL": "pillow",
        "pypdf": "pypdf",
    }
    ocr_ok = any(_check_module(mod) for mod in ("rapidocr", "rapidocr_onnxruntime"))
    ok = True
    print("Dependencies:")
    for mod, label in required.items():
        good = _check_module(mod)
        print(f"  [{'OK' if good else 'MISSING'}] {label}")
        ok = ok and good
    print(f"  [{'OK' if ocr_ok else 'optional'}] rapidocr (OCR, optional)")

    print("\nFonts:")
    for label, path in [
        ("Song", FONT_SONG),
        ("SongBold", FONT_SONG_BOLD),
        ("Hei", FONT_HEI),
        ("Times", FONT_TIMES),
        ("TimesBold", FONT_TIMES_BOLD),
    ]:
        print(f"  [{'OK' if Path(path).exists() else 'MISSING'}] {label}: {path}")
    if not Path(FONT_SONG).exists():
        ok = False
        print("  -> 设置环境变量 CIRCUIT_FONT_SONG 指向宋体/思源宋体 .ttf/.ttc")
    if not Path(FONT_HEI).exists():
        print("  -> 可选：设置 CIRCUIT_FONT_HEI 指向黑体/思源黑体")

    print("\nResult:", "PASS" if ok else "FAIL")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
