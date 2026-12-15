# -*- coding: utf-8 -*-
"""Inspect a source lab-report PDF: text, coordinates, fonts, images, tables, page renders."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pymupdf as fitz

from common import load_json, write_json


def span_color(span: dict) -> str:
    c = span.get("color", 0)
    if isinstance(c, int):
        return f"#{c:06x}"
    return str(c)


def inspect_page(page: fitz.Page, index: int, out_dir: Path, render_dpi: int) -> dict:
    rect = page.rect
    text_chars = 0
    blocks: list[dict] = []
    d = page.get_text("dict")
    for b in d.get("blocks", []):
        if b.get("type") != 0:
            continue
        lines = []
        block_text = []
        for line in b.get("lines", []):
            spans = []
            for s in line.get("spans", []):
                txt = s.get("text", "")
                if txt:
                    text_chars += len(txt)
                    block_text.append(txt)
                spans.append({
                    "text": txt,
                    "font": s.get("font", ""),
                    "size": round(float(s.get("size", 0)), 2),
                    "color": span_color(s),
                    "bbox": [round(v, 2) for v in s.get("bbox", [])],
                })
            lines.append({"bbox": [round(v, 2) for v in line.get("bbox", [])], "spans": spans})
        text = "".join(block_text).strip()
        if text or lines:
            blocks.append({
                "bbox": [round(v, 2) for v in b.get("bbox", [])],
                "text": text,
                "lines": lines,
            })

    images = []
    for img in page.get_images(full=True):
        xref = img[0]
        try:
            for r in page.get_image_rects(xref):
                images.append({
                    "xref": xref,
                    "bbox": [round(v, 2) for v in r],
                    "width_px": img[2],
                    "height_px": img[3],
                })
        except Exception:
            pass

    tables = []
    try:
        finder = page.find_tables()
        for ti, table in enumerate(finder.tables, start=1):
            try:
                rows = table.extract()
            except Exception:
                rows = []
            tables.append({
                "index": ti,
                "bbox": [round(v, 2) for v in table.bbox],
                "row_count": table.row_count,
                "col_count": table.col_count,
                "rows": rows,
            })
    except Exception as exc:  # table detection is best-effort
        tables.append({"error": str(exc)})

    render_rel = None
    if render_dpi > 0:
        png_dir = out_dir / "pages"
        png_dir.mkdir(parents=True, exist_ok=True)
        render_rel = f"pages/page-{index:02d}.png"
        pix = page.get_pixmap(dpi=render_dpi, alpha=False)
        pix.save(str(out_dir / render_rel))

    # Image coverage is a useful scanned-page signal, but text may still be present.
    page_area = max(1.0, rect.width * rect.height)
    image_area = sum(max(0.0, (im["bbox"][2] - im["bbox"][0]) * (im["bbox"][3] - im["bbox"][1])) for im in images)
    return {
        "index": index,
        "width_pt": round(rect.width, 2),
        "height_pt": round(rect.height, 2),
        "width_mm": round(rect.width / 72 * 25.4, 2),
        "height_mm": round(rect.height / 72 * 25.4, 2),
        "rotation": page.rotation,
        "text_chars": text_chars,
        "text_blocks": blocks,
        "image_count": len(images),
        "images": images,
        "image_coverage": round(image_area / page_area, 3),
        "drawing_count": len(page.get_drawings()),
        "tables": tables,
        "render": render_rel,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="检查实验报告 PDF 的版面、文字、表格与图片")
    ap.add_argument("pdf", help="源 PDF")
    ap.add_argument("--out", default="work", help="工作目录（默认 work）")
    ap.add_argument("--dpi", type=int, default=144, help="页面预览分辨率，0 表示不渲染")
    args = ap.parse_args()

    src = Path(args.pdf).resolve()
    if not src.exists():
        raise SystemExit(f"找不到 PDF：{src}")
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(str(src))
    pages = [inspect_page(page, i + 1, out, args.dpi) for i, page in enumerate(doc)]
    doc.close()

    scanned = [p["index"] for p in pages if p["text_chars"] < 40]
    tables_total = sum(len([t for t in p["tables"] if "rows" in t]) for p in pages)
    data = {
        "source": str(src),
        "page_count": len(pages),
        "page_size_pt": [round(pages[0]["width_pt"], 2), round(pages[0]["height_pt"], 2)] if pages else [],
        "likely_scanned_pages": scanned,
        "tables_detected": tables_total,
        "pages": pages,
    }
    write_json(out / "analysis.json", data)

    print(f"PDF: {src}")
    print(f"页数: {len(pages)}  页面: {data['page_size_pt']} pt")
    print(f"检测到表格: {tables_total}  疑似扫描页: {scanned or '无'}")
    for p in pages:
        print(f"  p{p['index']:02d}: 文字 {p['text_chars']} 字, 图 {p['image_count']}, "
              f"表 {len([t for t in p['tables'] if 'rows' in t])}, 预览 {p['render']}")
    print(f"分析文件: {out / 'analysis.json'}")


if __name__ == "__main__":
    main()
