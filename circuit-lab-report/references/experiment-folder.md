# 每次实验一个独立文件夹

## 目标

不要把不同实验的截图、数据表、中间图、最终 PDF 混在一个目录里。每做一次实验，就在工作区下建一个以实验命名的文件夹（如 `实验10/`），本次实验的所有输入、中间产物、待审稿、定稿都只放在里面。

## 目录结构

```text
<工作区>/
└── 实验X/                         # 一次实验一个文件夹；名字用“实验10”或用户给的实验名
    ├── source.pdf                 # 老师下发的原始空白报告（只读，不覆盖）
    ├── source5.pdf                # 可选：带手写数据的扫描件/照片版（保留原件）
    ├── data/                      # 原始数据（只放原始件 + 数据字典，不覆盖原件）
    │   ├── 15_16_31.jpeg          # 示波器截图原件，文件名保留时间戳
    │   ├── 15_44_25.jpeg
    │   ├── measurements.csv       # 电子化测量表（可追溯每一格来源）
    │   └── README.md              # 文件 → 实验条件 → 附图N 映射
    ├── work/                      # 解析、裁剪、计算、预览等中间结果
    │   ├── analysis.json
    │   ├── pages/
    │   └── calcs.json
    ├── figs/                      # matplotlib 生成的图（PNG + 可编辑源配置 JSON）
    │   ├── preview.png / preview.pdf
    │   └── ...
    ├── review/                    # 待审材料（review.md、表格/图片副本、待审 PDF）
    ├── final/                     # 用户确认后的最终 PDF（只放定稿，不放过程稿）
    └── reportX.json               # 唯一内容源（如 report10.json）
```

## 命名规则

- 最终 PDF：`学号 姓名 实验X.pdf`，例如 `25308061 谢钧饶 实验10.pdf`，放进 `实验X/final/`。
- 待审 PDF：`学号 姓名 实验X__待审.pdf`，只放在 `实验X/review/`，**不要**放进 `final/`，也不要改名充当定稿。
- 数据/图在 `reportX.json` 里一律写**相对实验文件夹**的路径，例如 `"path": "data/15_44_25.jpeg"`、`"path": "figs/preview.png"`；这样整个文件夹可以整体移动。
- `source_pdf` 写相对路径（如 `"source5.pdf"`）；若最终报告不插原页，`include_source: false`，`source_pdf` 仍保留用于溯源。
- 不要把最终 PDF 建在工作区根目录；根目录只保留工作区级说明、旧实验归档和公共脚本。旧实验的 `final/` 可保留不动，新实验按本规范执行。

## 标准命令

```powershell
$PY = "<python.exe>"
$SKILL = "C:\Users\Xenop\.dsh\skills\circuit-lab-report"

# 建目录、复制原 PDF 与原始截图（不覆盖已有文件）
& $PY -X utf8 "$SKILL\scripts\prepare_experiment.py" `
  --root "X:\电路实验" --name "实验10" `
  --source "D:\...\source.pdf" `
  --data "D:\...\screenshots"
```

之后所有命令都以 `实验X/reportX.json` 为参数，在实验文件夹内执行：

```powershell
cd "X:\电路实验\实验10"
& $PY -X utf8 "$SKILL\scripts\review_packet.py" "report10.json" --out "review"
& $PY -X utf8 "$SKILL\scripts\build_report.py" "report10.json" --draft
```

`report10.json` 顶层写：

```json
{
  "source_pdf": "source5.pdf",
  "output_dir": "final",
  "review_dir": "review",
  "output_basename": "25308061 谢钧饶 实验10"
}
```

- 待审阶段用 `--draft`，输出 `final/25308061 谢钧饶 实验10__待审.pdf`；只有确认后才生成无“待审”字样的最终 PDF。
- 如果用户直接给了一个已建好的实验文件夹（如 `实验10/`），直接用它，不要另建 `实验10_新`、`review10` 之类的平行目录。

## 检查

- `实验X/` 里能看到 `source*.pdf`、`data/`、`work/`、`figs/`、`review/`、`final/`、`reportX.json`；
- `final/` 里只有用户确认过的定稿 PDF；
- 原始截图原件仍在 `data/`，没有被裁剪/重绘版本覆盖；
- `reportX.json` 能脱离工作区根目录单独构建。
