# -*- coding: utf-8 -*-
"""Build the final lab-report PDF.

Strategy: keep every original page untouched except for explicit overlays, then
append newly typeset pages (tables, figures, section 五 answers, section 六).
This preserves the teacher-provided layout while allowing extra pages.
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

import pymupdf as fitz
from PIL import Image as PILImage
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm as rl_mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Frame,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

# Reportlab's built-in CJK line breaker does not include the full-width comma
# and a few common Chinese punctuation marks in its "cannot start a line" set.
# Extend it so a comma never lands at the start of a line (避头尾).
import reportlab.platypus.paragraph as _rl_paragraph
import reportlab.lib.textsplit as _rl_textsplit
_CJK_CANNOT_START = "，；：！？…）】》」』”’、％"
_rl_paragraph.ALL_CANNOT_START = _rl_paragraph.ALL_CANNOT_START + _CJK_CANNOT_START
_rl_textsplit.ALL_CANNOT_START = _rl_textsplit.ALL_CANNOT_START + _CJK_CANNOT_START

from common import (
    FONT_HEI,
    FONT_KAI,
    FONT_SONG,
    FONT_SONG_BOLD,
    FONT_SONG_FALLBACK,
    FONT_TIMES,
    FONT_TIMES_BOLD,
    load_json,
    mm,
    output_basename,
    rect_from_mm,
    sanitize_filename,
    student_of,
    write_json,
)

BODY_SIZE = 10.5
TABLE_SIZE = 9.0
GRID_COLOR = "#333333"
HEADER_FILL = "#E7E6E6"

DEFAULT_STYLE = {
    "body_font": "Song",
    "body_size": BODY_SIZE,
    "leading": 17.0,
    "heading_font": "Hei",
    "heading_size": 15.0,
    "subheading_size": 12.0,
    "subsubheading_size": 10.5,
    "caption_size": 9.0,
    "table_size": TABLE_SIZE,
    "note_size": 8.0,
    "header_size": 8.0,
    "left_margin_mm": 22.0,
    "right_margin_mm": 22.0,
    "top_margin_mm": 24.0,
    "bottom_margin_mm": 20.0,
    "paragraph_space_after": 5.0,
    "indent_chars": 2.0,
}


def _profile(spec: dict) -> dict:
    p = dict(DEFAULT_STYLE)
    p.update(spec.get("style") or {})
    return p


def register_fonts() -> dict[str, str]:
    missing = [str(p) for p in (FONT_SONG, FONT_SONG_BOLD, FONT_HEI, FONT_TIMES) if not p.exists()]
    if missing:
        raise SystemExit("缺少字体文件：" + "；".join(missing) + "\n请安装宋体/黑体，或修改 common.py 中的字体路径。")
    def reg(name: str, path: Path) -> None:
        if path.suffix.lower() == ".ttc":
            pdfmetrics.registerFont(TTFont(name, str(path), subfontIndex=0))
        else:
            pdfmetrics.registerFont(TTFont(name, str(path)))

    reg("Song", FONT_SONG)
    reg("SongBold", FONT_SONG_BOLD)
    reg("Hei", FONT_HEI)
    reg("Times", FONT_TIMES)
    if FONT_TIMES_BOLD.exists():
        reg("Times-Bold-CN", FONT_TIMES_BOLD)
    if FONT_KAI.exists():
        reg("Kai", FONT_KAI)
    if FONT_SONG_FALLBACK.exists():
        # Kept as an explicit fallback name for older specs.
        reg("SongFallback", FONT_SONG_FALLBACK)
    return {"song": "Song", "song_bold": "SongBold", "hei": "Hei", "times": "Times"}


def _esc(text: Any) -> str:
    s = html.escape(str(text if text is not None else ""), quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r'<font name="Hei">\1</font>', s)
    # Lightweight math typography for model/component symbols in running text.
    s = re.sub(r"(?<![A-Za-z0-9])([A-Za-z])_([A-Za-z0-9]+)", r"\1<sub>\2</sub>", s)
    s = s.replace("exp(-t/τ)", "e<super>-t/τ</super>")
    s = re.sub(r"\^(-?[0-9]+)", r"<super>\1</super>", s)
    s = s.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br/>")
    return s


def _styles(profile: dict) -> dict[str, ParagraphStyle]:
    body_size = float(profile["body_size"])
    leading = float(profile["leading"])
    base = dict(fontName=profile["body_font"], fontSize=body_size, leading=leading,
                textColor=colors.black, alignment=TA_JUSTIFY, wordWrap="CJK",
                spaceBefore=0, spaceAfter=float(profile["paragraph_space_after"]))
    h1_size = float(profile["heading_size"])
    h2_size = float(profile["subheading_size"])
    h3_size = float(profile["subsubheading_size"])
    return {
        "title": ParagraphStyle("Title", fontName=profile["heading_font"], fontSize=h1_size * 1.35,
                                leading=h1_size * 1.8, alignment=TA_CENTER, spaceBefore=2,
                                spaceAfter=8, textColor=colors.black, wordWrap="CJK"),
        "body": ParagraphStyle("Body", firstLineIndent=body_size * float(profile["indent_chars"]), **base),
        "body_noindent": ParagraphStyle("BodyNoIndent", firstLineIndent=0, **base),
        "bullet": ParagraphStyle("Bullet", firstLineIndent=0, leftIndent=body_size * 1.6,
                                 bulletIndent=body_size * 0.4, bulletFontName=profile["body_font"],
                                 bulletFontSize=body_size,
                                 **{**base, "alignment": TA_LEFT, "spaceAfter": 3}),
        "h1": ParagraphStyle("H1", fontName=profile["heading_font"], fontSize=h1_size,
                             leading=h1_size * 1.65, spaceBefore=7, spaceAfter=4,
                             textColor=colors.black, alignment=TA_LEFT, wordWrap="CJK",
                             keepWithNext=True),
        "h2": ParagraphStyle("H2", fontName=profile["heading_font"], fontSize=h2_size,
                             leading=h2_size * 1.65, spaceBefore=5, spaceAfter=2,
                             textColor=colors.black, alignment=TA_LEFT, wordWrap="CJK",
                             keepWithNext=True),
        "h3": ParagraphStyle("H3", fontName=profile["heading_font"], fontSize=h3_size,
                             leading=h3_size * 1.65, spaceBefore=3, spaceAfter=1,
                             textColor=colors.black, alignment=TA_LEFT, wordWrap="CJK",
                             keepWithNext=True),
        "caption": ParagraphStyle("Caption", fontName=profile["body_font"], fontSize=float(profile["caption_size"]),
                                  leading=float(profile["caption_size"]) * 1.55, alignment=TA_CENTER,
                                  spaceBefore=3, spaceAfter=2, wordWrap="CJK"),
        "note": ParagraphStyle("Note", fontName=profile["body_font"], fontSize=float(profile["note_size"]),
                               leading=float(profile["note_size"]) * 1.55, textColor=colors.HexColor("#444444"),
                               alignment=TA_LEFT, wordWrap="CJK", spaceBefore=1, spaceAfter=4),
        "equation": ParagraphStyle("Equation", fontName="Times", fontSize=body_size, leading=leading,
                                   alignment=TA_CENTER, spaceBefore=2, spaceAfter=3, wordWrap="CJK"),
        "callout": ParagraphStyle("Callout", fontName=profile["body_font"], fontSize=body_size * 0.9,
                                  leading=leading * 0.9, alignment=TA_JUSTIFY,
                                  wordWrap="CJK", backColor=colors.HexColor("#F2F2F2"),
                                  borderColor=colors.HexColor("#BFBFBF"), borderWidth=0.5, borderPadding=6,
                                  spaceBefore=4, spaceAfter=7),
    }


def _cell_paragraph(value: Any, *, header: bool, align: str, size: float, profile: dict) -> Paragraph:
    text = "" if value is None else str(value)
    style = ParagraphStyle(
        "CellH" if header else "Cell",
        fontName=profile["heading_font"] if header else profile["body_font"],
        fontSize=size,
        leading=size * 1.32,
        alignment={"left": TA_LEFT, "center": TA_CENTER, "right": 2}.get(align, TA_CENTER),
        wordWrap="CJK",
        textColor=colors.black,
        spaceBefore=0,
        spaceAfter=0,
    )
    return Paragraph(_esc(text), style)


def _looks_numeric(values: list[Any]) -> bool:
    seen = 0
    for v in values:
        s = str(v).strip().replace("−", "-").replace("%", "").replace("±", "").split("±")[0]
        if not s:
            continue
        try:
            float(s)
            seen += 1
        except ValueError:
            return False
    return seen > 0


def _table_flowables(block: dict, avail_width: float, styles: dict[str, ParagraphStyle], profile: dict) -> list:
    columns = [str(c) for c in (block.get("columns") or [])]
    rows = block.get("rows") or []
    if not columns:
        raise ValueError("table 缺少 columns")
    if not rows:
        raise ValueError(f"table {block.get('title', '')} 没有 rows")

    caption = block.get("title") or ""
    flow: list = []
    if caption:
        flow.append(Paragraph(_esc(caption), styles["caption"]))

    raw_widths = block.get("widths_mm")
    if raw_widths and len(raw_widths) == len(columns):
        widths = [mm(float(w)) for w in raw_widths]
        total = sum(widths)
        if total > avail_width:
            widths = [w * avail_width / total for w in widths]
        elif total < avail_width * 0.7:
            # Preserve deliberate narrow tables, but never overflow.
            pass
        else:
            widths = [w * avail_width / total for w in widths]
    else:
        widths = [avail_width / len(columns)] * len(columns)

    align_cfg = block.get("align")
    if isinstance(align_cfg, str):
        align_cfg = [align_cfg] * len(columns)
    if not align_cfg or len(align_cfg) != len(columns):
        align_cfg = []
        for ci in range(len(columns)):
            col_vals = [r[ci] if ci < len(r) else "" for r in rows]
            align_cfg.append("center" if _looks_numeric(col_vals) else "left")
    align_cfg = list(align_cfg)[:len(columns)] + ["center"] * max(0, len(columns) - len(align_cfg))

    table_size = float(block.get("font_size") or profile["table_size"])
    data = [[_cell_paragraph(c, header=True, align="center", size=table_size, profile=profile) for c in columns]]
    for row in rows:
        if not isinstance(row, (list, tuple)):
            raise ValueError("table 的每一行必须是数组")
        data.append([
            _cell_paragraph(row[ci] if ci < len(row) else "", header=False, align=align_cfg[ci],
                            size=table_size, profile=profile)
            for ci in range(len(columns))
        ])

    table = Table(data, colWidths=widths, repeatRows=1, hAlign="CENTER")
    cmds = [
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor(GRID_COLOR)),
        ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor(GRID_COLOR)),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(HEADER_FILL)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 3.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3.5),
    ]
    # A subtle zebra stripe improves readability without looking like a web table.
    for ri in range(2, len(data), 2):
        cmds.append(("BACKGROUND", (0, ri), (-1, ri), colors.HexColor("#FAFAFA")))
    table.setStyle(TableStyle(cmds))
    flow.append(table)

    note = block.get("note")
    if note:
        flow.append(Paragraph(_esc(note), styles["note"]))
    flow.append(Spacer(1, 3 * rl_mm))
    return flow


def _figure_flowables(block: dict, avail_width: float, base_dir: Path, styles: dict[str, ParagraphStyle]) -> list:
    path = block.get("path")
    if not path:
        raise ValueError("figure 缺少 path")
    p = Path(path)
    if not p.is_absolute():
        p = (base_dir / p).resolve()
    if not p.exists():
        raise FileNotFoundError(f"找不到图片：{p}")
    with PILImage.open(p) as im:
        iw, ih = im.size
    width = mm(float(block.get("width_mm") or 145))
    width = min(width, avail_width)
    height = width * ih / max(1, iw)
    max_h = mm(float(block.get("max_height_mm") or 185))
    if height > max_h:
        width *= max_h / height
        height = max_h
    img = Image(str(p), width=width, height=height)
    img.hAlign = "CENTER"
    flow: list = [Spacer(1, 1.5 * rl_mm), img]
    caption = block.get("caption")
    if caption:
        flow.append(Paragraph(_esc(caption), styles["caption"]))
    note = block.get("note")
    if note:
        flow.append(Paragraph(_esc(note), styles["note"]))
    flow.append(Spacer(1, 3 * rl_mm))
    return flow


def _story_for_blocks(blocks: list[dict], avail_width: float, base_dir: Path,
                      styles: dict[str, ParagraphStyle], profile: dict) -> list:
    story: list = []
    for bi, block in enumerate(blocks):
        if not isinstance(block, dict):
            raise ValueError(f"blocks[{bi}] 必须是对象")
        btype = (block.get("type") or "paragraph").lower()
        if btype == "title":
            story.append(Paragraph(_esc(block.get("text", "")), styles["title"]))
        elif btype == "heading":
            level = int(block.get("level") or 1)
            st = styles["h1"] if level <= 1 else styles["h2"] if level == 2 else styles["h3"]
            story.append(Paragraph(_esc(block.get("text", "")), st))
        elif btype == "subheading":
            level = int(block.get("level") or 2)
            st = styles["h2"] if level <= 2 else styles["h3"]
            story.append(Paragraph(_esc(block.get("text", "")), st))
        elif btype == "paragraph":
            text = str(block.get("text") or "")
            if not text.strip():
                continue
            # Each JSON paragraph is one visual paragraph; double newlines split it.
            for part in re.split(r"\n\s*\n", text):
                if not part.strip():
                    continue
                st = styles["body"] if block.get("indent", True) else styles["body_noindent"]
                story.append(Paragraph(_esc(part.strip()), st))
        elif btype in {"bullets", "list"}:
            for item in block.get("items") or []:
                story.append(Paragraph(_esc(item), styles["bullet"], bulletText="•"))
            story.append(Spacer(1, 1.5 * rl_mm))
        elif btype == "numbered":
            for ni, item in enumerate(block.get("items") or [], start=1):
                story.append(Paragraph(_esc(item), styles["bullet"], bulletText=f"{ni}."))
            story.append(Spacer(1, 1.5 * rl_mm))
        elif btype == "equation":
            story.append(Paragraph(_esc(block.get("text", "")), styles["equation"]))
        elif btype == "note":
            story.append(Paragraph(_esc(block.get("text", "")), styles["note"]))
        elif btype == "callout":
            story.append(Paragraph(_esc(block.get("text", "")), styles["callout"]))
        elif btype == "table":
            flow = _table_flowables(block, avail_width, styles, profile)
            if len(flow) <= 5 and block.get("keep_together", True):
                story.append(KeepTogether(flow))
            else:
                story.extend(flow)
        elif btype == "figure":
            flow = _figure_flowables(block, avail_width, base_dir, styles)
            if block.get("keep_together", True):
                story.append(KeepTogether(flow))
            else:
                story.extend(flow)
        elif btype == "spacer":
            story.append(Spacer(1, mm(float(block.get("height_mm") or 5))))
        elif btype == "pagebreak":
            story.append(PageBreak())
        else:
            raise ValueError(f"未知 block 类型：{btype}")
    return story


def _resolve_page_size(spec: dict, source: Path) -> tuple[float, float]:
    page = spec.get("page") or {}
    if page.get("size") == "source":
        with fitz.open(str(source)) as sdoc:
            return float(sdoc[0].rect.width), float(sdoc[0].rect.height)
    if page.get("width_mm") and page.get("height_mm"):
        return mm(float(page["width_mm"])), mm(float(page["height_mm"]))
    return A4


def _make_canvas_header(student: dict[str, str], draft: bool, pagesize: tuple[float, float],
                        profile: dict, running_header: str = "电路基础实验报告 · 附页",
                        footer_label: str = "第 {page} 页（附页）",
                        identity_banner: bool = False,
                        first_page_header: bool = True):
    def on_page(canvas, doc):
        canvas.saveState()
        w, h = pagesize
        left = float(profile["left_margin_mm"]) * rl_mm
        right = float(profile["right_margin_mm"]) * rl_mm
        hsize = float(profile["header_size"])
        show_header = not (doc.page == 1 and not first_page_header)
        if show_header:
            # top rule + running header
            canvas.setStrokeColor(colors.HexColor("#BFBFBF"))
            canvas.setLineWidth(0.5)
            canvas.line(left, h - 24 * rl_mm, w - right, h - 24 * rl_mm)
            canvas.setFont(profile["body_font"], hsize)
            canvas.setFillColor(colors.HexColor("#444444"))
            canvas.drawString(left, h - 21 * rl_mm, running_header)
            if not (identity_banner and doc.page == 1):
                canvas.drawRightString(w - right, h - 21 * rl_mm,
                                       f"姓名：{student['name']}    学号：{student['student_id']}")
        if identity_banner and doc.page == 1:
            canvas.setFont(profile["body_font"], max(11.0, hsize + 1.0))
            canvas.setFillColor(colors.black)
            canvas.drawString(left, h - 7.5 * rl_mm, f"姓名：{student['name']}")
            canvas.drawString(left, h - 13.5 * rl_mm, f"学号：{student['student_id']}")
        # footer
        canvas.setStrokeColor(colors.HexColor("#D0D0D0"))
        canvas.line(left, 16 * rl_mm, w - right, 16 * rl_mm)
        canvas.setFont(profile["body_font"], hsize)
        canvas.setFillColor(colors.HexColor("#555555"))
        canvas.drawCentredString(w / 2, 10 * rl_mm, footer_label.format(page=doc.page))
        if draft and show_header:
            canvas.setFont(profile["body_font"], hsize)
            canvas.setFillColor(colors.HexColor("#C00000"))
            canvas.drawCentredString(w / 2, h - 21 * rl_mm, "待审稿")
        canvas.restoreState()
    return on_page


def build_appendix(spec: dict, out_pdf: Path, draft: bool = False) -> dict:
    register_fonts()
    profile = spec.get("_profile") or _profile(spec)
    styles = _styles(profile)
    student = student_of(spec)
    sections = spec.get("sections") or []
    if not sections:
        raise ValueError("spec 中没有 sections，无法生成附页")

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    pagesize = spec.get("_page_size") or A4
    lm = float(profile["left_margin_mm"]) * rl_mm
    rm = float(profile["right_margin_mm"]) * rl_mm
    tm = float(profile["top_margin_mm"]) * rl_mm
    bm = float(profile["bottom_margin_mm"]) * rl_mm
    doc = BaseDocTemplate(
        str(out_pdf), pagesize=pagesize,
        leftMargin=lm, rightMargin=rm,
        topMargin=tm, bottomMargin=bm,
        title=spec.get("title") or "电路基础实验报告",
        author=student["name"],
        subject="电路基础实验报告",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame],
                                       onPage=_make_canvas_header(
                                           student, draft, pagesize, profile,
                                           running_header=str(spec.get("running_header") or "电路基础实验报告 · 附页"),
                                           footer_label=str(spec.get("footer_label") or "第 {page} 页（附页）"),
                                           identity_banner=bool((spec.get("identity") or {}).get("banner", True)),
                                           first_page_header=bool((spec.get("header") or {}).get("first_page", True)),
                                       ))])

    story: list = []
    base_dir = Path(spec.get("_base_dir") or ".")
    avail = doc.width
    for si, section in enumerate(sections):
        if not isinstance(section, dict):
            raise ValueError(f"sections[{si}] 必须是对象")
        heading = section.get("heading")
        level = int(section.get("level") or 1)
        if heading:
            st = styles["h1"] if level <= 1 else styles["h2"] if level == 2 else styles["h3"]
            story.append(Paragraph(_esc(heading), st))
        story.extend(_story_for_blocks(section.get("blocks") or [], avail, base_dir, styles, profile))
        if section.get("pagebreak_after"):
            story.append(PageBreak())

    if not story:
        raise ValueError("sections 没有可排版内容")
    # A trailing Spacer or PageBreak can make reportlab emit a blank final page.
    while story and isinstance(story[-1], (Spacer, PageBreak)):
        story.pop()
    doc.build(story)
    return {"appendix_pdf": str(out_pdf), "sections": len(sections), "draft": draft}


def build_cover(spec: dict, out_pdf: Path) -> None:
    register_fonts()
    from reportlab.pdfgen import canvas
    student = student_of(spec)
    title = str(spec.get("title") or "电路基础实验报告")
    course = str(spec.get("course") or "电路基础实验")
    no = int(spec.get("report_no") or 1)
    date = str(spec.get("date") or datetime.now().strftime("%Y年%m月%d日"))
    pagesize = spec.get("_page_size") or A4
    c = canvas.Canvas(str(out_pdf), pagesize=pagesize)
    w, h = pagesize
    c.setFillColor(colors.HexColor(HEADER_COLOR))
    c.rect(0, h - 8 * rl_mm, w, 8 * rl_mm, fill=1, stroke=0)
    c.setFillColor(colors.black)
    c.setFont("Hei", 16)
    c.drawCentredString(w / 2, h - 42 * rl_mm, course)
    c.setFont("Hei", 24)
    # manual wrap for long titles
    max_chars = 16
    lines = [title[i:i + max_chars] for i in range(0, len(title), max_chars)] or [title]
    y = h - 72 * rl_mm
    for line in lines:
        c.drawCentredString(w / 2, y, line)
        y -= 12 * rl_mm
    c.setFont("Song", 14)
    c.drawCentredString(w / 2, y - 8 * rl_mm, f"实验报告（第 {no} 次）")
    c.setStrokeColor(colors.HexColor("#999999"))
    c.setLineWidth(0.8)
    c.line(55 * rl_mm, 118 * rl_mm, w - 55 * rl_mm, 118 * rl_mm)
    c.setFont("Hei", 14)
    c.drawString(62 * rl_mm, 98 * rl_mm, f"姓    名：{student['name']}")
    c.drawString(62 * rl_mm, 84 * rl_mm, f"学    号：{student['student_id']}")
    c.setFont("Song", 12)
    c.drawString(62 * rl_mm, 70 * rl_mm, f"课程名称：{course}")
    c.drawRightString(w - 55 * rl_mm, 34 * rl_mm, date)
    c.showPage()
    c.save()


def _overlay_text(page: fitz.Page, rect_pt: tuple[float, float, float, float], text: str,
                  font_size: float, align: int, color: tuple[float, float, float],
                  cover: bool, line_height: float | None = None) -> None:
    if cover:
        page.draw_rect(fitz.Rect(*rect_pt), color=None, fill=(1, 1, 1), overlay=True)
    if not text.strip():
        return
    kwargs = dict(fontname="song", fontfile=str(FONT_SONG), fontsize=font_size,
                  color=color, align=align, overlay=True)
    if line_height:
        kwargs["lineheight"] = line_height
    rc = page.insert_textbox(fitz.Rect(*rect_pt), text, **kwargs)
    if rc < 0:
        # Shrink to fit rather than spilling over the teacher's layout.
        size = font_size
        while size > 6.5:
            size -= 0.5
            if cover:
                page.draw_rect(fitz.Rect(*rect_pt), color=None, fill=(1, 1, 1), overlay=True)
            kwargs["fontsize"] = size
            rc = page.insert_textbox(fitz.Rect(*rect_pt), text, **kwargs)
            if rc >= 0:
                return
        raise ValueError(f"覆盖文字放不下：{text[:30]}...（页码 {page.number + 1}）")


def apply_overlays(source: Path, target: Path, spec: dict) -> dict:
    student = student_of(spec)
    doc = fitz.open(str(source))
    applied = 0

    # Optional redactions are useful for scanned pages: white vector overlays may
    # sit below a full-page image, while a redaction really removes those pixels.
    for rd in spec.get("redactions") or []:
        page = doc[int(rd.get("page") or 1) - 1]
        page.add_redact_annot(fitz.Rect(*rect_from_mm(rd["rect_mm"])), fill=(1, 1, 1))
    if spec.get("redactions"):
        for page in doc:
            page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS)

    for io in spec.get("image_overlays") or []:
        page = doc[int(io.get("page") or 1) - 1]
        path = Path(io["path"])
        if not path.is_absolute():
            path = (Path(spec.get("_base_dir") or ".") / path).resolve()
        page.insert_image(fitz.Rect(*rect_from_mm(io["rect_mm"])), filename=str(path),
                          overlay=True, keep_proportion=False)
        applied += 1

    header = spec.get("header") or {}
    mode = (header.get("mode") or "overlay").lower()
    header_text = header.get("text") or f"姓名：{student['name']}    学号：{student['student_id']}"

    items = list(spec.get("overlays") or [])
    if mode == "overlay":
        page_no = int(header.get("page") or 1)
        page = doc[page_no - 1]
        pw, ph = page.rect.width, page.rect.height
        rect_mm = header.get("rect_mm") or [pw / 72 * 25.4 - 86, 8, pw / 72 * 25.4 - 15, 20]
        rect_pt = rect_from_mm(rect_mm)
        color = header.get("color") or [0, 0, 0]
        _overlay_text(page, rect_pt, header_text, float(header.get("font_size") or 9),
                      {"left": 0, "center": 1, "right": 2}.get(header.get("align", "right"), 2),
                      tuple(color), bool(header.get("cover", False)),
                      header.get("line_height"))
        applied += 1

    for oi, ov in enumerate(items):
        page_no = int(ov.get("page") or 1)
        if not (1 <= page_no <= doc.page_count):
            raise ValueError(f"overlays[{oi}] 页码越界：{page_no}")
        page = doc[page_no - 1]
        rect_pt = rect_from_mm(ov["rect_mm"])
        color = ov.get("color") or [0, 0, 0]
        _overlay_text(page, rect_pt, str(ov.get("text") or ""), float(ov.get("font_size") or BODY_SIZE),
                      {"left": 0, "center": 1, "right": 2, "justify": 3}.get(ov.get("align", "left"), 0),
                      tuple(color), bool(ov.get("cover", True)), ov.get("line_height"))
        if ov.get("border"):
            page.draw_rect(fitz.Rect(*rect_pt), color=(0, 0, 0), width=0.6, fill=None, overlay=True)
        applied += 1

    doc.save(str(target), garbage=3, deflate=True)
    doc.close()
    return {"overlays": applied, "header_mode": mode}


def merge_pdfs(source: Path, appendix: Path, out_pdf: Path, spec: dict) -> dict:
    reader_src = PdfReader(str(source))
    reader_app = PdfReader(str(appendix))
    writer = PdfWriter()
    insert_at = spec.get("insert_at", "end")
    app_pages = list(reader_app.pages)
    if insert_at == "end":
        for p in reader_src.pages:
            writer.add_page(p)
        for p in app_pages:
            writer.add_page(p)
    else:
        idx = max(0, min(int(insert_at), len(reader_src.pages)))
        for i, p in enumerate(reader_src.pages):
            if i == idx:
                for ap in app_pages:
                    writer.add_page(ap)
            writer.add_page(p)
        if idx >= len(reader_src.pages):
            for ap in app_pages:
                writer.add_page(ap)

    student = student_of(spec)
    writer.add_metadata({
        "/Title": output_basename(spec),
        "/Author": student["name"],
        "/Subject": "电路基础实验报告",
        "/Creator": "circuit-lab-report skill",
    })
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    with out_pdf.open("wb") as f:
        writer.write(f)
    return {"source_pages": len(reader_src.pages), "appendix_pages": len(app_pages), "total_pages": len(writer.pages)}


def build(spec_path: Path, out_pdf: Path | None = None, draft: bool = False) -> dict:
    spec = load_json(spec_path)
    spec["_base_dir"] = str(spec_path.parent)
    source = Path(spec.get("source_pdf") or "")
    if not source.is_absolute():
        source = (spec_path.parent / source).resolve()
    if not source.exists():
        raise SystemExit(f"找不到源 PDF：{source}")
    spec["_page_size"] = _resolve_page_size(spec, source)
    spec["_profile"] = _profile(spec)

    if out_pdf is None:
        name = output_basename(spec) + ("__待审.pdf" if draft else ".pdf")
        out_dir = Path(spec.get("output_dir") or "final")
        if not out_dir.is_absolute():
            out_dir = (spec_path.parent / out_dir).resolve()
        out_pdf = out_dir / sanitize_filename(name)
    out_pdf = Path(out_pdf).resolve()
    if draft and not out_pdf.stem.endswith("__待审"):
        out_pdf = out_pdf.with_name(out_pdf.stem + "__待审.pdf")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="labreport_") as tmp:
        tmp = Path(tmp)
        overlaid = tmp / "source_overlaid.pdf"
        ov = apply_overlays(source, overlaid, spec)

        header_mode = (spec.get("header") or {}).get("mode", "overlay")
        body_source = overlaid
        cover_pdf = None
        if header_mode == "cover":
            cover_pdf = tmp / "cover.pdf"
            build_cover(spec, cover_pdf)
            if ov["overlays"] == 0:
                body_source = source

        appendix = tmp / "appendix.pdf"
        app = build_appendix(spec, appendix, draft=draft)

        if not bool(spec.get("include_source", True)):
            # Full rebuild: the appendix itself is the report (used when the
            # handout's 二/四 wording must be rewritten instead of copied).
            shutil.copyfile(appendix, out_pdf)
            with fitz.open(str(out_pdf)) as fdoc:
                total = fdoc.page_count
            merge_info = {"source_pages": 0, "appendix_pages": total, "total_pages": total}
        else:
            merged = tmp / "merged.pdf"
            merge_info = merge_pdfs(body_source, appendix, merged, spec)

            final = merged
            if cover_pdf:
                with tempfile.TemporaryDirectory(prefix="covermerge_") as tmp2:
                    cover_merged = Path(tmp2) / "cover_merged.pdf"
                    merge_pdfs(cover_pdf, merged, cover_merged, spec)
                    shutil.copyfile(cover_merged, out_pdf)
                with fitz.open(str(out_pdf)) as fdoc:
                    total = fdoc.page_count
                merge_info["total_pages"] = total
                merge_info["source_pages"] = total - merge_info["appendix_pages"]
            else:
                shutil.copyfile(final, out_pdf)

    result = {
        "output_pdf": str(out_pdf),
        "draft": draft,
        "output_name": out_pdf.name,
        "source": str(source),
        **merge_info,
        **ov,
        "appendix_sections": app["sections"],
    }
    write_json(out_pdf.with_suffix(".build.json"), result)
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description="生成实验报告 PDF（默认定稿，--draft 生成待审稿）")
    ap.add_argument("spec", help="report.json")
    ap.add_argument("--out", default=None, help="输出 PDF；默认按命名规范")
    ap.add_argument("--draft", action="store_true", help="生成待审稿（文件名带 __待审）")
    args = ap.parse_args()
    result = build(Path(args.spec).resolve(), Path(args.out).resolve() if args.out else None, args.draft)
    print(json_dumps(result))


def json_dumps(data: Any) -> str:
    import json
    return json.dumps(data, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
