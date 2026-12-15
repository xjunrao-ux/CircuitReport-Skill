# -*- coding: utf-8 -*-
"""Shared helpers for the circuit-lab-report skill.

All lengths in the JSON spec are millimetres; PyMuPDF/reportlab use points.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Iterable

MM = 72.0 / 25.4
A4_MM = (210.0, 297.0)

def _pick_font(env_name: str, candidates: list[Path]) -> Path:
    """Pick the first existing font; allow an explicit env override.

    This keeps the skill usable on Windows, macOS and Linux instead of
    hard-coding C:\\Windows\\Fonts.  If none exists, return the first
    candidate so the caller can report the expected path.
    """
    override = os.environ.get(env_name)
    if override:
        return Path(override)
    for p in candidates:
        if p.exists():
            return p
    return candidates[0]


_WIN_FONTS = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
_MAC_FONTS = Path("/System/Library/Fonts")
_MAC_SUPP = Path("/System/Library/Fonts/Supplemental")
_LINUX_FONTS = Path("/usr/share/fonts")
_NOTO_SERIF = _LINUX_FONTS / "opentype" / "noto" / "NotoSerifCJK-Regular.ttc"
_NOTO_SANS = _LINUX_FONTS / "opentype" / "noto" / "NotoSansCJK-Regular.ttc"
_DEJAVU_SERIF = _LINUX_FONTS / "truetype" / "dejavu" / "DejaVuSerif.ttf"

FONT_SONG = _pick_font("CIRCUIT_FONT_SONG", [
    _WIN_FONTS / "simsun.ttc",
    _MAC_SUPP / "Songti.ttc",
    _MAC_FONTS / "Songti.ttc",
    _NOTO_SERIF,
    _LINUX_FONTS / "opentype" / "noto" / "NotoSerifCJK-Regular.otf",
])
FONT_SONG_BOLD = _pick_font("CIRCUIT_FONT_SONG_BOLD", [
    _WIN_FONTS / "simsunb.ttf",
    FONT_SONG,
])
FONT_SONG_FALLBACK = _pick_font("CIRCUIT_FONT_SONG_FALLBACK", [
    _WIN_FONTS / "STSONG.TTF",
    FONT_SONG,
])
FONT_HEI = _pick_font("CIRCUIT_FONT_HEI", [
    _WIN_FONTS / "simhei.ttf",
    _MAC_SUPP / "PingFang.ttc",
    _MAC_FONTS / "PingFang.ttc",
    _NOTO_SANS,
    _LINUX_FONTS / "opentype" / "noto" / "NotoSansCJK-Regular.otf",
])
FONT_KAI = _pick_font("CIRCUIT_FONT_KAI", [
    _WIN_FONTS / "simkai.ttf",
    _MAC_SUPP / "Kaiti.ttc",
    FONT_SONG,
])
FONT_TIMES = _pick_font("CIRCUIT_FONT_TIMES", [
    _WIN_FONTS / "times.ttf",
    _MAC_SUPP / "Times New Roman.ttf",
    _DEJAVU_SERIF,
])
FONT_TIMES_BOLD = _pick_font("CIRCUIT_FONT_TIMES_BOLD", [
    _WIN_FONTS / "timesbd.ttf",
    _MAC_SUPP / "Times New Roman Bold.ttf",
    FONT_TIMES,
])

DEFAULT_STUDENT = {"name": "谢钧饶", "student_id": "25308061"}
DEFAULT_COURSE = "电路基础实验"


def mm(value: float) -> float:
    return float(value) * MM


def rect_from_mm(values: Iterable[float]) -> tuple[float, float, float, float]:
    vals = [float(v) for v in values]
    if len(vals) != 4:
        raise ValueError("rect_mm 必须是 [x0, y0, x1, y1] 四个数")
    return tuple(mm(v) for v in vals)  # type: ignore[return-value]


def load_json(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"找不到 JSON 文件：{p}")
    with p.open("r", encoding="utf-8-sig") as f:
        return json.load(f)


def write_json(path: str | Path, data: Any) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def resolve(base: Path, value: str | Path | None) -> Path | None:
    if value is None or str(value).strip() == "":
        return None
    p = Path(value)
    if not p.is_absolute():
        p = (base / p).resolve()
    return p


def cn_number(n: int) -> str:
    """Chinese numeral for report numbers 1..99 (enough for lab reports)."""
    digits = "零一二三四五六七八九"
    if n < 0:
        return str(n)
    if n < 10:
        return digits[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + digits[n % 10]
    if n < 100:
        tens, ones = divmod(n, 10)
        return digits[tens] + "十" + (digits[ones] if ones else "")
    return str(n)


def sanitize_filename(name: str, max_len: int = 120) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name)
    name = re.sub(r"\s+", " ", name).strip().strip(".")
    if len(name) > max_len:
        name = name[:max_len].rstrip(" .")
    return name


def output_basename(spec: dict[str, Any]) -> str:
    """Return the required final basename, without .pdf."""
    explicit = (spec.get("output_name") or "").strip()
    if explicit:
        return sanitize_filename(re.sub(r"\.pdf$", "", explicit, flags=re.I))
    title = sanitize_filename(str(spec.get("title") or "实验报告"))
    naming = str(spec.get("naming") or "").strip()
    # Teacher rule: PDF named "学号 姓名 实验X".
    if naming == "teacher":
        student = student_of(spec)
        no = str(spec.get("report_no") or "").strip()
        return sanitize_filename(f"{student['student_id']} {student['name']} 实验{no}")
    # Some reports must not carry an experiment number in the filename.
    if naming == "no_number" or spec.get("report_no") in (None, ""):
        return sanitize_filename(f"电路基础实验报告：{title}")
    no = int(spec.get("report_no") or 1)
    return sanitize_filename(f"电路基础实验报告{no}（{cn_number(no)}）：{title}")


def student_of(spec: dict[str, Any]) -> dict[str, str]:
    s = dict(DEFAULT_STUDENT)
    s.update(spec.get("student") or {})
    if not str(s.get("name", "")).strip():
        s["name"] = DEFAULT_STUDENT["name"]
    if not str(s.get("student_id", "")).strip():
        s["student_id"] = DEFAULT_STUDENT["student_id"]
    return {"name": str(s["name"]).strip(), "student_id": str(s["student_id"]).strip()}


def setup_matplotlib_fonts() -> None:
    """Configure matplotlib for Chinese labels and minus signs."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    candidates = [FONT_SONG, FONT_SONG_BOLD, FONT_SONG_FALLBACK, FONT_HEI, Path(r"C:\Windows\Fonts\msyh.ttc")]
    registered: list[str] = []
    for font_path in candidates:
        if font_path.exists():
            try:
                font_manager.fontManager.addfont(str(font_path))
                registered.append(font_manager.FontProperties(fname=str(font_path)).get_name())
            except Exception:
                continue
    if registered:
        plt.rcParams["font.family"] = "sans-serif"
        plt.rcParams["font.sans-serif"] = list(dict.fromkeys(registered + ["SimHei", "Microsoft YaHei", "DejaVu Sans"]))
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.facecolor"] = "white"
    plt.rcParams["savefig.facecolor"] = "white"


def spec_fingerprint(spec: dict[str, Any]) -> str:
    """Hash everything except the review block, to detect edits after confirmation."""
    payload = {k: v for k, v in spec.items() if k != "review" and not str(k).startswith("_")}
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def norm_text(text: str) -> str:
    return re.sub(r"\s+", "", (text or "").replace("\u3000", " "))


def fail(message: str, code: int = 2) -> "None":
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(code)
