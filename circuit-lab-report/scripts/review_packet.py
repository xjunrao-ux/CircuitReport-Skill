# -*- coding: utf-8 -*-
"""Create a human-review packet: Markdown text, CSV/PNG tables, copied figures, draft PDF."""
from __future__ import annotations

import argparse
import csv
import re
import shutil
from pathlib import Path
from typing import Any

from common import load_json, output_basename, setup_matplotlib_fonts, student_of, write_json


def _md_escape(value: Any) -> str:
    s = "" if value is None else str(value)
    return s.replace("|", "\\|").replace("\r", " ").replace("\n", "<br>")


def _visual_len(text: str) -> int:
    return sum(2 if ord(ch) > 127 else 1 for ch in str(text))


def _wrap_cell(text: Any, max_visual: int = 26) -> str:
    s = "" if text is None else str(text)
    if _visual_len(s) <= max_visual:
        return s
    lines: list[str] = []
    cur = ""
    cur_len = 0
    for ch in s:
        w = 2 if ord(ch) > 127 else 1
        if cur and cur_len + w > max_visual:
            lines.append(cur)
            cur, cur_len = ch, w
        else:
            cur += ch
            cur_len += w
    if cur:
        lines.append(cur)
    return "\n".join(lines)


def render_table_png(title: str, columns: list[str], rows: list[list[Any]], path: Path) -> None:
    setup_matplotlib_fonts()
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    song = font_manager.FontProperties(fname=r"C:\Windows\Fonts\simsun.ttc")
    hei = font_manager.FontProperties(fname=r"C:\Windows\Fonts\simsun.ttc")

    max_len = [max([_visual_len(c)] + [_visual_len(r[i]) if i < len(r) else 0 for r in rows]) for i, c in enumerate(columns)]
    weights = [max(8, min(30, v)) for v in max_len]
    total = sum(weights)
    widths = [w / total for w in weights]
    wrapped = [[_wrap_cell(c, 24) for c in columns]]
    for row in rows:
        wrapped.append([_wrap_cell(row[i] if i < len(row) else "", 24) for i in range(len(columns))])

    max_lines = max(sum(c.count("\n") + 1 for c in row) for row in wrapped)
    fig_w = max(7.0, min(12.5, total * 0.095 + 1.2))
    fig_h = max(1.2, 0.36 * len(wrapped) + 0.55 + 0.10 * max_lines)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=220)
    ax.axis("off")
    if title:
        ax.set_title(title, fontproperties=hei, fontsize=11, pad=8)
    table = ax.table(cellText=wrapped[1:], colLabels=wrapped[0], cellLoc="center", loc="center",
                     colWidths=widths)
    table.auto_set_font_size(False)
    table.set_fontsize(8.4)
    table.scale(1.0, 1.55)
    for (r, c), cell in table.get_celld().items():
        cell.set_linewidth(0.6)
        cell.set_edgecolor("#333333")
        if r == 0:
            cell.set_facecolor("#E7E6E6")
            cell.get_text().set_fontproperties(hei)
            cell.get_text().set_fontsize(8.6)
        else:
            cell.set_facecolor("white" if r % 2 else "#FAFAFA")
            cell.get_text().set_fontproperties(song)
            cell.get_text().set_fontsize(8.2)
    fig.tight_layout(pad=0.3)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=220, bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)


def _table_markdown(columns: list[str], rows: list[list[Any]]) -> str:
    head = "| " + " | ".join(_md_escape(c) for c in columns) + " |"
    sep = "| " + " | ".join("---" for _ in columns) + " |"
    body = ["| " + " | ".join(_md_escape(r[i] if i < len(r) else "") for i in range(len(columns))) + " |" for r in rows]
    return "\n".join([head, sep] + body)


def _checks(spec: dict) -> list[dict]:
    out = []
    for i, chk in enumerate(spec.get("checks") or [], start=1):
        name = chk.get("name") or f"校验{i}"
        try:
            actual = float(chk["actual"])
            expected = float(chk["expected"])
            tol = float(chk.get("tolerance") or 0.0)
            relative = chk.get("relative")
            if relative is not None:
                tol = abs(expected) * float(relative)
            err = actual - expected
            ok = abs(err) <= abs(tol) + 1e-12
            out.append({"name": name, "actual": actual, "expected": expected, "error": err,
                        "tolerance": tol, "pass": ok})
        except Exception:
            out.append({"name": name, "note": str(chk.get("note") or "无法数值比较"), "pass": None})
    return out


def build_review(spec_path: Path, review_dir: Path | None = None, make_draft: bool = True) -> dict:
    spec = load_json(spec_path)
    base = spec_path.parent
    spec["_base_dir"] = str(base)
    if review_dir is None:
        review_dir = base / "review"
    review_dir = review_dir.resolve()
    tables_dir = review_dir / "tables"
    figures_dir = review_dir / "figures"
    tables_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    student = student_of(spec)
    lines: list[str] = []
    warnings: list[str] = []
    table_count = 0
    figure_count = 0
    empty_cells = 0

    lines.append("# 实验报告待审内容")
    lines.append("")
    lines.append(f"- 姓名：{student['name']}")
    lines.append(f"- 学号：{student['student_id']}")
    lines.append(f"- 报告：{output_basename(spec)}")
    lines.append(f"- 源文件：`{spec.get('source_pdf', '')}`")
    lines.append("")
    lines.append("> 这是待审稿，不是最终提交版。请逐项核对表格、图像与文字后再定稿。")
    lines.append("")

    questions = spec.get("questions") or []
    if questions:
        lines.append("## 需要确认的问题")
        lines.append("")
        for i, q in enumerate(questions, 1):
            lines.append(f"{i}. {q}")
        lines.append("")

    requirements = spec.get("requirements") or []
    if requirements:
        lines.append("## 实验报告要求对照")
        lines.append("")
        lines.append("| 题号 | 原题要求 | 作答位置 | 证据（表/图/算式） | 状态 |")
        lines.append("| --- | --- | --- | --- | --- |")
        for req in requirements:
            no = str(req.get("no", ""))
            text = str(req.get("text", "")).replace("|", "\\|")
            answer = str(req.get("answer", "")).replace("|", "\\|")
            evidence = str(req.get("evidence", "")).replace("|", "\\|")
            status = str(req.get("status", "已作答")).replace("|", "\\|")
            lines.append(f"| {no} | {text} | {answer} | {evidence} | {status} |")
        lines.append("")

    for section in spec.get("sections") or []:
        heading = section.get("heading")
        if heading:
            lines.append(f"## {heading}")
            lines.append("")
        for block in section.get("blocks") or []:
            btype = (block.get("type") or "paragraph").lower()
            if btype in {"heading", "subheading"}:
                lines.append(f"### {block.get('text', '')}")
                lines.append("")
            elif btype == "paragraph":
                lines.append(str(block.get("text") or "").strip())
                lines.append("")
            elif btype in {"bullets", "list"}:
                for item in block.get("items") or []:
                    lines.append(f"- {item}")
                lines.append("")
            elif btype == "numbered":
                for ni, item in enumerate(block.get("items") or [], start=1):
                    lines.append(f"{ni}. {item}")
                lines.append("")
            elif btype == "equation":
                lines.append(f"$$ {block.get('text', '')} $$")
                lines.append("")
            elif btype in {"note", "callout"}:
                lines.append(f"> {block.get('text', '')}")
                lines.append("")
            elif btype == "table":
                table_count += 1
                columns = [str(c) for c in (block.get("columns") or [])]
                rows = block.get("rows") or []
                for row in rows:
                    if len(row) != len(columns):
                        warnings.append(f"表 {table_count} 有行长度 {len(row)} 与列数 {len(columns)} 不一致")
                    empty_cells += sum(1 for ci in range(len(columns)) if ci >= len(row) or str(row[ci]).strip() == "")
                title = block.get("title") or f"表{table_count}"
                lines.append(f"### {title}")
                lines.append("")
                lines.append(_table_markdown(columns, rows))
                lines.append("")
                csv_path = tables_dir / f"table-{table_count:02d}.csv"
                with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(columns)
                    writer.writerows(rows)
                png_path = tables_dir / f"table-{table_count:02d}.png"
                render_table_png(title, columns, rows, png_path)
                lines.append(f"![{title}](tables/{png_path.name})")
                lines.append("")
                lines.append(f"CSV：`{csv_path}`")
                if block.get("note"):
                    note = str(block["note"]).strip()
                    if not note.startswith("注"):
                        note = "注：" + note
                    lines.append("")
                    lines.append(note)
                lines.append("")
            elif btype == "figure":
                figure_count += 1
                src = Path(block.get("path") or "")
                if not src.is_absolute():
                    src = (base / src).resolve()
                caption = block.get("caption") or f"图{figure_count}"
                lines.append(f"### {caption}")
                lines.append("")
                if src.exists():
                    ext = src.suffix.lower() or ".png"
                    dst = figures_dir / f"figure-{figure_count:02d}{ext}"
                    shutil.copyfile(src, dst)
                    rel = f"figures/{dst.name}"
                    lines.append(f"![{caption}]({rel})")
                else:
                    warnings.append(f"找不到图片：{src}")
                    lines.append(f"**缺少图片：`{src}`**")
                lines.append("")
                if block.get("note"):
                    note = str(block["note"]).strip()
                    if not note.startswith("注"):
                        note = "注：" + note
                    lines.append(note)
                    lines.append("")
            elif btype == "pagebreak":
                lines.append("---")
                lines.append("")

    checks = _checks(spec)
    if checks:
        lines.append("## 数据一致性校验")
        lines.append("")
        lines.append("| 校验项 | 实测 | 期望 | 误差 | 容差 | 结果 |")
        lines.append("| --- | ---: | ---: | ---: | ---: | --- |")
        for c in checks:
            if c.get("pass") is None:
                lines.append(f"| {c['name']} | - | - | - | - | {c.get('note', '未比较')} |")
            else:
                lines.append(f"| {c['name']} | {c['actual']:.6g} | {c['expected']:.6g} | {c['error']:.6g} | {c['tolerance']:.6g} | {'通过' if c['pass'] else '**超差**'} |")
        lines.append("")

    lines.append("## 请确认")
    lines.append("")
    lines.append("1. 姓名、学号、报告序号与标题是否正确。")
    lines.append("2. 表格中的手写数据是否转录正确；标注为“推定/补测”的数值是否接受。")
    lines.append("3. 图像坐标、单位、图例与波形标注是否正确。")
    lines.append("4. “实验报告要求”各小问的文字、表格与计算是否满足题目要求。")
    lines.append("5. “实验结论、误差分析、实验感悟与改进建议”四部分是否认可。")
    lines.append("6. 是否允许生成最终 PDF。")
    lines.append("")

    md = "\n".join(lines).rstrip() + "\n"
    md_path = review_dir / "review.md"
    md_path.write_text(md, encoding="utf-8")

    draft_info = None
    if make_draft:
        try:
            from build_report import build as build_pdf
            draft_path = review_dir / (output_basename(spec) + "__待审.pdf")
            draft_info = build_pdf(spec_path, draft_path, draft=True)
            draft_info["output_pdf"] = str(draft_path)
        except Exception as exc:
            warnings.append(f"待审 PDF 生成失败：{exc}")

    summary = {
        "review_md": str(md_path),
        "tables": table_count,
        "figures": figure_count,
        "empty_cells": empty_cells,
        "questions": len(questions),
        "checks": checks,
        "warnings": warnings,
        "draft_pdf": draft_info.get("output_pdf") if draft_info else None,
    }
    write_json(review_dir / "summary.json", summary)
    print(f"待审材料: {md_path}")
    print(f"表格 {table_count} 个，图像 {figure_count} 幅，空单元格 {empty_cells} 个")
    if warnings:
        print("警告:")
        for w in warnings:
            print(f"  - {w}")
    if draft_info:
        print(f"待审 PDF: {draft_info['output_pdf']}")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description="生成文字/表格/图像待审包（不生成最终稿）")
    ap.add_argument("spec", help="report.json")
    ap.add_argument("--out", default=None, help="待审目录（默认 spec 同目录下 review）")
    ap.add_argument("--no-pdf", action="store_true", help="不生成待审 PDF")
    args = ap.parse_args()
    build_review(Path(args.spec).resolve(), Path(args.out).resolve() if args.out else None, not args.no_pdf)


if __name__ == "__main__":
    main()
