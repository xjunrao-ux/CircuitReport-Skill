# -*- coding: utf-8 -*-
"""OCR pages of a lab-report PDF with RapidOCR (Chinese + English + digits)."""
from __future__ import annotations

import argparse
import logging
import tempfile
from pathlib import Path

logging.getLogger("RapidOCR").setLevel(logging.ERROR)
logging.getLogger("rapidocr").setLevel(logging.ERROR)

import pymupdf as fitz

from common import write_json


def parse_pages(value: str, count: int) -> list[int]:
    if value.strip().lower() in {"all", "*", ""}:
        return list(range(1, count + 1))
    result: list[int] = []
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            result.extend(range(int(a), int(b) + 1))
        else:
            result.append(int(part))
    return sorted({p for p in result if 1 <= p <= count})


def box_bbox(box) -> list[float]:
    xs = [float(p[0]) for p in box]
    ys = [float(p[1]) for p in box]
    return [min(xs), min(ys), max(xs), max(ys)]


def main() -> None:
    ap = argparse.ArgumentParser(description="对实验报告 PDF 做中文 OCR，输出带坐标的文字")
    ap.add_argument("pdf", help="源 PDF")
    ap.add_argument("--out", default="work", help="工作目录（默认 work）")
    ap.add_argument("--pages", default="all", help="页码，如 1,2,5-7；默认 all")
    ap.add_argument("--dpi", type=int, default=220, help="OCR 渲染分辨率")
    args = ap.parse_args()

    try:
        from rapidocr import RapidOCR
    except Exception as exc:
        raise SystemExit(
            "未安装 RapidOCR。请先运行：\n"
            "  python -m pip install rapidocr\n"
            f"原始错误：{exc}"
        )

    src = Path(args.pdf).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(str(src))
    pages = parse_pages(args.pages, doc.page_count)
    engine = RapidOCR()
    records = []

    with tempfile.TemporaryDirectory(prefix="labocr_") as tmp:
        for idx in pages:
            page = doc[idx - 1]
            pix = page.get_pixmap(dpi=args.dpi, alpha=False)
            png = Path(tmp) / f"p{idx:02d}.png"
            pix.save(str(png))
            result = engine(str(png))
            raw_txts = getattr(result, "txts", None)
            raw_scores = getattr(result, "scores", None)
            raw_boxes = getattr(result, "boxes", None)
            txts = list(raw_txts) if raw_txts is not None else []
            scores = list(raw_scores) if raw_scores is not None else []
            boxes = list(raw_boxes) if raw_boxes is not None else []
            scale = 72.0 / float(args.dpi)
            lines = []
            for text, score, box in zip(txts, scores, boxes):
                b = box_bbox(box)
                lines.append({
                    "text": text,
                    "score": round(float(score), 4),
                    "bbox_px": [round(v, 1) for v in b],
                    "bbox_pt": [round(v * scale, 2) for v in b],
                })
            records.append({
                "index": idx,
                "width_pt": round(page.rect.width, 2),
                "height_pt": round(page.rect.height, 2),
                "lines": lines,
            })
            preview = " / ".join(t for t in txts[:4])
            print(f"p{idx:02d}: {len(lines)} 行  {preview[:80]}")
    doc.close()

    write_json(out / "ocr.json", {"source": str(src), "dpi": args.dpi, "pages": records})
    print(f"OCR 结果: {out / 'ocr.json'}")


if __name__ == "__main__":
    main()
