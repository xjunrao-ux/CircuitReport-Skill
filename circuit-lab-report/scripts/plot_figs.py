# -*- coding: utf-8 -*-
"""Create report-quality circuit figures with matplotlib (plt).

The JSON config is intentionally small and reviewable; every series can be
given inline or read from a CSV.  A fit line and R^2 are available for
linear V-I / U-I characteristics.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

from common import load_json, setup_matplotlib_fonts, write_json


def _numbers(values: Any) -> np.ndarray:
    return np.asarray([float(v) for v in values], dtype=float)


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


def _series_xy(series: dict, base: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
    if "x" in series and "y" in series:
        x = _numbers(series["x"])
        y = _numbers(series["y"])
        yerr = _numbers(series["yerr"]) if series.get("yerr") is not None else None
        return x, y, yerr

    csv_name = series.get("data_csv") or series.get("csv")
    if not csv_name:
        raise ValueError("series 需要 x/y 数组，或 data_csv + x_col/y_col")
    csv_path = Path(csv_name)
    if not csv_path.is_absolute():
        csv_path = (base / csv_path).resolve()
    _, rows = _read_csv(csv_path)
    x_col = series["x_col"]
    y_col = series["y_col"]
    x = _numbers([r[x_col] for r in rows])
    y = _numbers([r[y_col] for r in rows])
    yerr = None
    if series.get("yerr_col"):
        yerr = _numbers([r[series["yerr_col"]] for r in rows])
    return x, y, yerr


def _linear_fit(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    if len(x) < 2:
        return float("nan"), float("nan"), float("nan")
    k, b = np.polyfit(x, y, 1)
    y_hat = k * x + b
    ss_res = float(np.sum((y - y_hat) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0
    return float(k), float(b), float(r2)


def make_figure(config: dict, out_png: Path) -> dict:
    setup_matplotlib_fonts()
    import matplotlib.pyplot as plt
    from matplotlib.ticker import AutoMinorLocator

    base = Path(config.get("_base_dir") or ".")
    kind = (config.get("kind") or "line").lower()
    figsize = tuple(config.get("figsize") or (6.4, 4.2))
    dpi = int(config.get("dpi") or 300)
    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)

    fit_notes: list[str] = []
    handled_legend = False
    series_list = config.get("series") or []
    n_series = len(series_list)
    for i, series in enumerate(series_list):
        x, y, yerr = _series_xy(series, base)
        label = series.get("label") or f"系列{i + 1}"
        color = series.get("color") or ["#1f4e79", "#c00000", "#2e7d32", "#7b1fa2", "#ef6c00"][i % 5]
        marker = series.get("marker", "o" if kind in {"scatter", "line"} else None)
        linestyle = series.get("linestyle", "-" if kind == "line" else "None")
        linewidth = float(series.get("linewidth", 1.6))
        markersize = float(series.get("markersize", 5.5))

        if kind == "bar":
            group_width = float(series.get("width", 0.6))
            width = group_width / max(1, n_series)
            xpos = x + (i - (n_series - 1) / 2) * width if n_series > 1 else x
            ax.bar(xpos, y, width=width, label=label, color=color,
                   edgecolor="black", linewidth=0.5, yerr=yerr,
                   capsize=3 if yerr is not None else 0, error_kw={"elinewidth": 0.9})
        elif kind == "errorbar":
            ax.errorbar(x, y, yerr=yerr, label=label, color=color, marker=marker or "o",
                        linestyle=linestyle if linestyle != "None" else "None",
                        linewidth=linewidth, markersize=markersize, capsize=3,
                        elinewidth=0.9)
        elif kind == "scatter":
            ax.scatter(x, y, label=label, color=color, marker=marker or "o",
                       s=float(series.get("s", 30)), edgecolors="black", linewidths=0.4)
        else:
            ax.plot(x, y, label=label, color=color, marker=marker,
                    linestyle=linestyle, linewidth=linewidth, markersize=markersize)

        if series.get("fit"):
            k, b, r2 = _linear_fit(x, y)
            if np.isfinite(k):
                xs = np.linspace(float(np.min(x)), float(np.max(x)), 120)
                ax.plot(xs, k * xs + b, color=color, linestyle="--", linewidth=1.1, alpha=0.9)
                sign = "+" if b >= 0 else "−"
                fit_notes.append(f"{label}: y = {k:.4g}x {sign} {abs(b):.4g}, R² = {r2:.4f}")
                handled_legend = True

    # A text box is less likely to cover data than a legend when a fit is present.
    if fit_notes:
        ax.text(0.03, 0.97, "\n".join(fit_notes), transform=ax.transAxes,
                va="top", ha="left", fontsize=8.2,
                bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#999999", alpha=0.9))

    for ann in config.get("annotations") or []:
        ax.annotate(str(ann.get("text", "")),
                    xy=(float(ann["x"]), float(ann["y"])),
                    xytext=tuple(ann.get("xytext") or (12, 12)),
                    textcoords="offset points", fontsize=8.5,
                    arrowprops=dict(arrowstyle="->", lw=0.8, color="#333333") if ann.get("arrow", True) else None)

    if config.get("title"):
        ax.set_title(str(config["title"]), fontsize=11.5, pad=8)
    ax.set_xlabel(str(config.get("xlabel") or ""), fontsize=10.5)
    ax.set_ylabel(str(config.get("ylabel") or ""), fontsize=10.5)
    if config.get("xlim"):
        ax.set_xlim(*[float(v) for v in config["xlim"]])
    if config.get("ylim"):
        ax.set_ylim(*[float(v) for v in config["ylim"]])
    if config.get("xticks"):
        ax.set_xticks([float(v) for v in config["xticks"]])
    if config.get("xticklabels"):
        ax.set_xticklabels([str(v) for v in config["xticklabels"]], fontsize=9)
    if config.get("yticks"):
        ax.set_yticks([float(v) for v in config["yticks"]])

    ax.grid(bool(config.get("grid", True)), which="major", linestyle="--", linewidth=0.5, color="#c8c8c8", alpha=0.8)
    ax.set_axisbelow(True)
    ax.minorticks_on() if config.get("minor_ticks", False) else None
    if config.get("minor_ticks"):
        ax.xaxis.set_minor_locator(AutoMinorLocator())
        ax.yaxis.set_minor_locator(AutoMinorLocator())

    for spine in ax.spines.values():
        spine.set_linewidth(0.8)
        spine.set_color("#222222")
    ax.tick_params(direction="in", length=3.5, width=0.7, labelsize=9.5, colors="#222222")
    ax.tick_params(which="minor", direction="in", length=2, width=0.5)

    if config.get("legend", True) and not fit_notes and len(config.get("series") or []) >= 1:
        ax.legend(frameon=False, fontsize=9, loc=config.get("legend_loc", "best"))
    elif config.get("legend", True) and fit_notes and len(config.get("series") or []) > 1:
        # Show series identity separately from the fit box.
        ax.legend(frameon=False, fontsize=9, loc=config.get("legend_loc", "lower right"))

    fig.tight_layout(pad=0.6)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=dpi, bbox_inches="tight", pad_inches=0.05)
    pdf_path = out_png.with_suffix(".pdf")
    fig.savefig(pdf_path, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    return {"png": str(out_png), "pdf": str(pdf_path), "fit_notes": fit_notes}


def main() -> None:
    ap = argparse.ArgumentParser(description="用 matplotlib 生成实验报告图")
    ap.add_argument("--config", required=True, help="作图 JSON 配置")
    ap.add_argument("--out", required=True, help="输出 PNG 路径（同时生成同名 PDF）")
    ap.add_argument("--meta", default=None, help="可选：把作图配置和拟合结果写入 JSON")
    args = ap.parse_args()

    cfg_path = Path(args.config).resolve()
    cfg = load_json(cfg_path)
    cfg["_base_dir"] = str(cfg_path.parent)
    out = Path(args.out)
    if not out.is_absolute():
        out = (cfg_path.parent / out).resolve()
    if out.suffix.lower() != ".png":
        out = out.with_suffix(".png")

    result = make_figure(cfg, out)
    if args.meta:
        meta = {"config": {k: v for k, v in cfg.items() if not k.startswith("_")}, **result}
        write_json(Path(args.meta).resolve(), meta)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
