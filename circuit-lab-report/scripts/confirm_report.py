# -*- coding: utf-8 -*-
"""Record the user's explicit confirmation before a final build."""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from common import load_json, spec_fingerprint, write_json


def main() -> None:
    ap = argparse.ArgumentParser(description="记录用户已审核确认，允许生成最终 PDF")
    ap.add_argument("spec", help="report.json")
    ap.add_argument("--note", default="用户已核对表格、图像与文字，同意生成定稿。", help="确认说明")
    args = ap.parse_args()

    path = Path(args.spec).resolve()
    spec = load_json(path)
    spec["review"] = {
        "confirmed": True,
        "confirmed_at": datetime.now().isoformat(timespec="seconds"),
        "note": args.note,
        "spec_sha256": spec_fingerprint(spec),
    }
    write_json(path, spec)
    print(f"已记录确认：{path}")
    print(f"说明：{args.note}")


if __name__ == "__main__":
    main()
