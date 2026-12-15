# -*- coding: utf-8 -*-
"""Validate a built lab-report PDF against the spec and the user's checklist."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import pymupdf as fitz

from common import load_json, norm_text, output_basename, spec_fingerprint, student_of


def _setup_report(spec_path: Path, pdf_path: Path) -> tuple[dict, dict, list[str], list[str]]:
    spec = load_json(spec_path)
    spec["_base_dir"] = str(spec_path.parent)
    errors: list[str] = []
    warnings: list[str] = []

    if not pdf_path.exists():
        errors.append(f"找不到 PDF：{pdf_path}")
        return spec, {}, errors, warnings

    student = student_of(spec)
    src = Path(spec.get("source_pdf") or "")
    if not src.is_absolute():
        src = (spec_path.parent / src).resolve()

    doc = fitz.open(str(pdf_path))
    page_texts = [p.get_text("text") for p in doc]
    all_text = "\n".join(page_texts)
    norm = norm_text(all_text)
    first_two = norm_text("\n".join(page_texts[:2]))
    source_pages = None
    if src.exists() and bool(spec.get("include_source", True)):
        with fitz.open(str(src)) as sdoc:
            source_pages = sdoc.page_count
    info = {
        "pdf": str(pdf_path),
        "pages": doc.page_count,
        "source_pages": source_pages,
        "chars": len(all_text),
    }
    doc.close()

    identity = spec.get("identity") or {}
    every_page = bool(identity.get("every_page", True))
    check_pages = page_texts if every_page else page_texts[:2]
    missing_identity = []
    for pi, text in enumerate(check_pages, start=1):
        if student["name"] not in text or student["student_id"] not in text:
            missing_identity.append(pi)
    if missing_identity:
        label = "全篇" if every_page else "前两页"
        errors.append(f"{label}第 {missing_identity} 页未同时找到姓名“{student['name']}”和学号“{student['student_id']}”")
    if not any(x in norm for x in ("五、实验报告要求", "六、实验报告要求")):
        errors.append("未找到“实验报告要求”部分")
    if not any(x in norm for x in ("六、", "七、")):
        errors.append("未找到结论/分析部分（六、或七、）")
    for keyword in ("实验结论", "误差分析", "实验感悟", "改进建议"):
        if keyword not in norm:
            warnings.append(f"第六部分可能缺少“{keyword}”")

    expected = output_basename(spec)
    if pdf_path.stem != expected:
        warnings.append(f"文件名不是规范名：期望“{expected}.pdf”，实际“{pdf_path.name}”")

    if info["source_pages"] is not None and info["pages"] < info["source_pages"]:
        errors.append(f"输出页数 {info['pages']} 少于源 PDF 页数 {info['source_pages']}")
    if "待审稿" in norm:
        errors.append("输出 PDF 仍带“待审稿”标记")

    review = spec.get("review") or {}
    if not review.get("confirmed"):
        errors.append("尚未记录用户确认（review.confirmed 不是 true）")
    elif review.get("spec_sha256") and review["spec_sha256"] != spec_fingerprint(spec):
        errors.append("确认后 report.json 又被修改，请重新生成待审稿并让用户再次确认")

    figure_label = str(spec.get("figure_label") or "").strip()
    figure_numbers: list[int] = []
    for section in spec.get("sections") or []:
        for block in section.get("blocks") or []:
            btype = (block.get("type") or "").lower()
            if btype == "table":
                cols = block.get("columns") or []
                rows = block.get("rows") or []
                if not block.get("title"):
                    warnings.append("存在没有表号的表格；老师会按“无图号图注”扣分")
                if not rows:
                    errors.append(f"表格“{block.get('title', '')}”没有数据行")
                for ri, row in enumerate(rows, start=1):
                    if len(row) != len(cols):
                        errors.append(f"表格“{block.get('title', '')}”第 {ri} 行长度与列数不一致")
                    if any(str(c).strip() == "" for c in row):
                        warnings.append(f"表格“{block.get('title', '')}”第 {ri} 行有空单元格")
            elif btype == "figure":
                caption = str(block.get("caption") or "").strip()
                if not caption:
                    warnings.append("存在没有图号的图片；老师会按“无图号图注”扣分")
                is_screenshot = (block.get("kind") == "screenshot"
                                 or bool(block.get("appendix"))
                                 or (figure_label and caption.startswith(figure_label)))
                if figure_label and is_screenshot:
                    pat = rf"^{re.escape(figure_label)}\s*(\d+)"
                    m = re.match(pat, caption)
                    if not m:
                        errors.append(f"图片题注必须以“{figure_label}N”开头：{caption or '(空)'}")
                    else:
                        figure_numbers.append(int(m.group(1)))
                if any(k in caption for k in ("组图", "拼图", "合集", "长图")):
                    errors.append(f"疑似把多张截图拼成组图/长图：{caption}")
                p = Path(block.get("path") or "")
                if not p.is_absolute():
                    p = (spec_path.parent / p).resolve()
                if not p.exists():
                    errors.append(f"缺少图片：{p}")

    if figure_label and figure_numbers:
        expected_numbers = list(range(1, len(figure_numbers) + 1))
        if figure_numbers != expected_numbers:
            errors.append(
                f"{figure_label}编号必须从1连续递增且按正文顺序，"
                f"实际为 {figure_numbers}"
            )

    for chk in spec.get("checks") or []:
        if chk.get("pass") is False:
            errors.append(f"数据校验未通过：{chk.get('name')}")

    forbidden = ["TODO", "待补", "此处填写", "（略）"]
    for word in forbidden:
        if word in all_text:
            warnings.append(f"正文仍含占位词“{word}”")

    return spec, info, errors, warnings


def main() -> None:
    ap = argparse.ArgumentParser(description="校验最终实验报告 PDF")
    ap.add_argument("spec", help="report.json")
    ap.add_argument("--pdf", default=None, help="待校验 PDF；默认按规范名查找")
    args = ap.parse_args()

    spec_path = Path(args.spec).resolve()
    spec = load_json(spec_path)
    if args.pdf:
        pdf_path = Path(args.pdf).resolve()
    else:
        out_dir = Path(spec.get("output_dir") or "final")
        if not out_dir.is_absolute():
            out_dir = (spec_path.parent / out_dir).resolve()
        pdf_path = out_dir / (output_basename(spec) + ".pdf")

    _, info, errors, warnings = _setup_report(spec_path, pdf_path)
    print(f"PDF: {pdf_path}")
    if info:
        print(f"页数: {info['pages']}  字符: {info['chars']}")
    if warnings:
        print("警告:")
        for w in warnings:
            print(f"  - {w}")
    if errors:
        print("未通过:")
        for e in errors:
            print(f"  - {e}")
        raise SystemExit(1)
    print("校验通过：姓名/学号、五与六部分、页数、图片、文件名和用户确认均符合。")


if __name__ == "__main__":
    main()
