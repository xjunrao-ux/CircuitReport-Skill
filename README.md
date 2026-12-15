# CircuitReport-Skill

**把中文《电路基础实验报告》PDF 补全为可直接提交 PDF 的 Agent Skill。**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Agent Skill](https://img.shields.io/badge/Agent-Skill-6C5CE7)](https://github.com/xjunrao-ux/CircuitReport-Skill)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-2ea44f)](https://github.com/xjunrao-ux/CircuitReport-Skill)
[![PDF](https://img.shields.io/badge/Output-PDF-c0392b)](https://github.com/xjunrao-ux/CircuitReport-Skill)

`circuit-lab-report` 面向电路实验、电工学实验中的**基尔霍夫定律、叠加定理、戴维南定理、RC/RLC 动态电路、常用电信号观察**等报告：读取老师下发的空白模板或带手写数据、示波器截图的扫描件，整理数据，重写原理与步骤，逐题回答“实验报告要求”，先给出待审稿，确认后再生成定稿 PDF。

> 默认姓名/学号是仓库作者的，请在 `SKILL.md` 或对话中换成你自己的（见[使用须知](#使用须知)）。

## 目录

- [核心特性](#核心特性)
- [工作流程](#工作流程)
- [安装](#安装)
- [快速开始](#快速开始)
- [实验文件夹约定](#实验文件夹约定)
- [`reportX.json` 配置](#reportxjson-配置)
- [原始截图与数据图](#原始截图与数据图)
- [脚本一览](#脚本一览)
- [老师评分点自检](#老师评分点自检)
- [仓库结构](#仓库结构)
- [常见问题](#常见问题)
- [使用须知](#使用须知)

## 核心特性

- **先读原件，不编数据**：解析原 PDF 的文字、表格、图片并渲染页面预览；扫描页用 RapidOCR 识别，关键手写数字回看 200–300 dpi 局部放大图核对。无法辨认的数据才做推定，并在 `questions` 中标注“待核对”。
- **逐小问作答，实验报告要求是评分主线**：先建“题目—答案—证据”对照表（`requirements`），再写正文；预习题、思考题同样逐点作答，不合并、不遗漏。
- **一次实验一个文件夹**：`实验X/{data,work,figs,review,final}/` + `reportX.json`；输入、中间产物、待审稿、定稿互不污染。
- **重写讲义式原理/步骤**：老师扣“照搬讲义”时，用 `include_source: false` 重建整份报告，而不是把原页直接交上去。
- **原始截图一张一图**：示波器截图按 `附图1、附图2……` 独立插入，按答题顺序排列，不拼长图、不重绘波形。
- **数据图由 matplotlib 生成**：U–I 曲线、误差对比、RC 充放电、RLC 谐振、预习预测曲线等由 `plot_figs.py` 生成，并按 `nature-figure` 做图面自查（单位、图例、字号、留白、遮挡、清晰度）。
- **预习/预测题同样作答**：列条件、算 τ 或分界条件、写公式、画理论预测曲线，并与实测截图分开编号。
- **先待审、后定稿**：先输出 `review.md`、表格/图片清单、待审 PDF；确认后 `confirm_report.py` 写入确认哈希，确认后若再改内容必须重新确认。
- **交付前自动校验**：`validate_report.py` 检查每页姓名学号、五/六部分、图表题注、附图编号连续、文件名格式、无“待审稿”水印、确认哈希一致。
- **跨平台**：Windows / macOS / Linux 自动选择宋体、黑体、Times 字体，缺失时可用环境变量覆盖。

## 工作流程

```mermaid
flowchart LR
    A["原始 PDF + 截图"] --> B["prepare_experiment<br/>建实验文件夹"]
    B --> C["inspect_pdf / ocr_pdf<br/>解析原报告"]
    C --> D["整理数据 & 解题<br/>checks 自洽验算"]
    D --> E["plot_figs<br/>数据图 / 预习图"]
    E --> F["reportX.json<br/>唯一内容源"]
    F --> G["review_packet + build --draft<br/>待审材料 + 待审 PDF"]
    G --> H{"用户确认？"}
    H -- 修改 --> F
    H -- 确认 --> I["confirm_report + build_report<br/>定稿 PDF"]
    I --> J["validate_report<br/>交付校验"]
```

Agent 会先出待审稿并停下等待确认，不会擅自定稿。

## 安装

### 环境要求

- Python 3.10+
- 支持 Skills 的 Agent：DSH（DeepSeek Harness）或其他能读取 `SKILL.md` 的 Agent
- 依赖：`pymupdf`、`reportlab`、`matplotlib`、`pypdf`、`Pillow`；扫描页 OCR 需要 `rapidocr`
- 中文字体：宋体 / 黑体 / Times（Windows 自带；macOS/Linux 可用环境变量指定）
- 推荐同时安装 `nature-figure` skill（作图前加载，用于图面规范与自查；未安装时 `plot_figs.py` 仍可独立生成数据图）

### 方式一：DSH 安装（推荐）

```powershell
# Windows PowerShell
git clone https://github.com/xjunrao-ux/CircuitReport-Skill.git
New-Item -ItemType Directory -Force "$env:USERPROFILE\.dsh\skills" | Out-Null
Copy-Item -Recurse -Force ".\CircuitReport-Skill\circuit-lab-report" "$env:USERPROFILE\.dsh\skills\"
```

```bash
# macOS / Linux
git clone https://github.com/xjunrao-ux/CircuitReport-Skill.git
mkdir -p ~/.dsh/skills
cp -R CircuitReport-Skill/circuit-lab-report ~/.dsh/skills/
```

DSH 默认从 `~/.dsh/skills/`（以及项目内 `.dsh/skills/`、`.agents/skills/`）发现技能，安装后无需重启即可使用。最终路径应为：

```text
~/.dsh/skills/circuit-lab-report/SKILL.md
```

更新技能：`git pull` 后重新复制一次 `circuit-lab-report/` 目录即可。

> 也可以把本仓库链接直接发给 DSH Agent，让它克隆仓库并将 `circuit-lab-report/` 放到你的 skills 目录。

### 方式二：`.skill` 安装包

仓库根目录的 [`circuit-lab-report.skill`](circuit-lab-report.skill) 是打包好的技能压缩包（zip 格式，顶层目录为 `circuit-lab-report/`）：

```powershell
# Windows：先复制为 .zip，再解压到 skills 目录
Copy-Item .\circuit-lab-report.skill .\circuit-lab-report.zip
Expand-Archive .\circuit-lab-report.zip -DestinationPath "$env:USERPROFILE\.dsh\skills" -Force
```

```bash
# macOS / Linux
unzip circuit-lab-report.skill -d ~/.dsh/skills/
```

解压后确认路径为 `~/.dsh/skills/circuit-lab-report/SKILL.md`。

### 方式三：其他 Agent

把 `circuit-lab-report/` 复制到对应 Agent 的 skills 目录，或项目内的 `.agents/skills/`、`.dsh/skills/`。`SKILL.md` 采用通用 Skill 格式（YAML frontmatter + Markdown），不依赖 DSH 专有接口；自动发现路径取决于所用 Agent。

### 安装依赖并自检

```bash
python -m pip install -r circuit-lab-report/requirements.txt
python circuit-lab-report/scripts/doctor.py
```

`doctor.py` 会检查 Python 版本、依赖、字体与可选 OCR；输出 `Result: PASS` 即可使用。若使用 DSH 自带的 Python 运行时，请用该运行时的 `python` 执行以上命令。

字体可用环境变量覆盖：

```text
CIRCUIT_FONT_SONG
CIRCUIT_FONT_SONG_BOLD
CIRCUIT_FONT_HEI
CIRCUIT_FONT_TIMES
```

## 快速开始

一次实验放一个文件夹，例如：

```text
实验10/
  source.pdf          # 老师下发的空白报告或扫描件
  data/               # 原始截图、测量表等
```

然后在 DSH 中对 Agent 说（支持斜杠命令的客户端也可输入 `/circuit-lab-report`）：

> 用 `circuit-lab-report` 技能，把 `实验10/source.pdf` 整理成可提交的实验报告，截图在 `实验10/data/`。先出待审稿，我确认后再定稿。

Agent 会按 `SKILL.md` 完成解析、数据整理、逐题作答、作图和待审；你确认后再生成 `实验10/final/学号 姓名 实验10.pdf`。

### 手动运行（可选）

一般不需要手动执行，Agent 会按 `SKILL.md` 调用脚本；调试时可以按下面的顺序运行（Windows 把 `$SKILL` 换成 `"$env:USERPROFILE\.dsh\skills\circuit-lab-report"`）：

```bash
SKILL=~/.dsh/skills/circuit-lab-report

# 1. 建立实验文件夹并复制原件（不覆盖已有文件）
python "$SKILL/scripts/prepare_experiment.py" --root "~/电路实验" --name "实验10" \
  --source "~/下载/source.pdf" --data "~/下载/screenshots"

cd ~/电路实验/实验10

# 2. 解析原报告（扫描页再 OCR）
python "$SKILL/scripts/inspect_pdf.py" source.pdf --out work --dpi 150
python "$SKILL/scripts/ocr_pdf.py" source.pdf --out work --pages all --dpi 240

# 3. 生成数据图（配置示例见 references/plot-recipes.md）
python "$SKILL/scripts/plot_figs.py" --config figs/ui.json --out figs/ui.png

# 4. 生成待审材料（review.md、表格/图片清单、__待审.pdf）
python "$SKILL/scripts/review_packet.py" report10.json --out review

# 5. 用户确认后定稿并校验
python "$SKILL/scripts/confirm_report.py" report10.json --note "已确认"
python "$SKILL/scripts/build_report.py" report10.json
python "$SKILL/scripts/validate_report.py" report10.json
```

## 实验文件夹约定

```text
实验X/
├── source*.pdf        # 原始讲义 / 带手写数据的扫描件，只读保留
├── data/              # 原始数据：截图原件、测量表、数据字典
├── work/              # 解析、裁剪、计算、预览等中间结果
├── figs/              # matplotlib 生成的 PNG/PDF 及 JSON 配置
├── review/            # review.md、表格/图片副本、__待审.pdf
├── final/             # 用户确认后的定稿 PDF（只放最终版）
└── reportX.json       # 唯一内容源，路径相对实验文件夹
```

由 `prepare_experiment.py` 创建；已有目录和文件直接复用，不覆盖、不另建平行目录。完整约定见 [`experiment-folder.md`](circuit-lab-report/references/experiment-folder.md)。

## `reportX.json` 配置

`reportX.json` 是报告的唯一内容源。最小示例：

```json
{
  "source_pdf": "source.pdf",
  "student": {"name": "姓名", "student_id": "学号"},
  "report_no": 10,
  "title": "RC 一阶电路动态响应过程研究",
  "naming": "teacher",
  "include_source": false,
  "output_dir": "final",
  "figure_label": "附图",
  "figure_policy": "single_screenshot",
  "identity": {"every_page": true, "banner": true},
  "sections": [
    {"heading": "一、实验目的", "blocks": [{"type": "paragraph", "text": "……"}]}
  ],
  "review": {"confirmed": false}
}
```

常用字段：

| 字段 | 作用 |
|---|---|
| `source_pdf` | 原报告 PDF，相对或绝对路径（必填） |
| `report_no` / `title` | 实验序号与标题（必填）；`report_no` 用于实验命名与页眉，`title` 用于封面、文档属性及 `no_number` 文件名 |
| `student` | `{"name": "…", "student_id": "…"}`；缺省用 `SKILL.md` 中的默认值 |
| `include_source` | `true` 保留原 PDF 页并追加附页（默认）；`false` 从头重建整份报告 |
| `naming` | `teacher` → `学号 姓名 实验X.pdf`；`no_number` → `电路基础实验报告：{title}.pdf` |
| `output_name` | 显式指定最终文件名（不含 `.pdf`），覆盖 `naming` |
| `output_dir` | 最终 PDF 目录，默认 `final`（相对 `reportX.json` 所在目录） |
| `identity.every_page` / `banner` | 每页显示姓名学号 / 首页左上角单独显示 |
| `figure_label` | 数据图用“图”，原始截图用“附图” |
| `figure_policy` | `single_screenshot`：截图逐张独立插入，禁止组图/长图 |
| `header` | 姓名学号放置方式（`overlay` / `cover` / `none` 等），按原报告设置 |
| `requirements` | “实验报告要求”逐题对照表：`{no, text, answer, evidence, status}` |
| `checks` | 数据自洽验算，如 `{name, actual, expected, tolerance}`，待审时展示 |
| `questions` | 待确认问题；自动列在 `review.md` 开头，不进入最终 PDF |
| `review` | 审核状态；`confirmed: true` 且哈希一致才通过 `validate_report.py` |
| `style` | 字体、字号、行距、页边距，按原报告设置（如 `top_margin_mm`、`body_font`、`heading_font`） |

block 类型（`sections[].blocks[]`）：`paragraph`、`subheading`、`table`、`figure`、`callout`、`pagebreak`。完整字段、`style` / `header` / `overlays` 与示例见 [`spec-format.md`](circuit-lab-report/references/spec-format.md)。

## 原始截图与数据图

**原始截图**：一张截图一个 `figure` 块，题注以 `附图N` 开头，按答题顺序插入：

```json
{
  "type": "figure",
  "kind": "screenshot",
  "path": "data/实验一0.01μ.jpg",
  "caption": "附图1 微分电路 C=0.01 μF（R=10 kΩ，5 Vpp，T=2 ms）",
  "width_mm": 130,
  "max_height_mm": 95
}
```

规则：题注以 `附图N` 开头；按“实验报告要求”的答题顺序排列；不重绘示波器截图；不把多张截图拼成组图；图片居中、题注在图下；图片较多时优先 `width_mm: 120~135`，控制在两张一页。

**数据图**：由 `plot_figs.py` 生成后在 `reportX.json` 中引用：

```json
{
  "type": "figure",
  "path": "figs/vsource.png",
  "caption": "图 9-4 阶跃响应预测曲线",
  "width_mm": 135
}
```

预习/预测曲线：在 `预习内容` 小节中按题目给出的 R、C、方波频率逐组计算，图中明确写“理论预测”，实测截图另用 `附图N` 保存。

## 脚本一览

| 脚本 | 作用 |
|---|---|
| `prepare_experiment.py` | 建立 `实验X/{data,work,figs,review,final}` 并复制原件（不覆盖已有文件） |
| `inspect_pdf.py` | 提取 PDF 文字、坐标、字体、图片、表格，并渲染页面预览 |
| `ocr_pdf.py` | RapidOCR 识别扫描页（中文 + 英文 + 数字） |
| `plot_figs.py` | 按 JSON 配置用 matplotlib 生成 line/scatter/bar/errorbar 图（PNG + PDF） |
| `review_packet.py` | 生成 `review.md`、表格 CSV/PNG、图片副本、待审 PDF |
| `build_report.py` | 按 `reportX.json` 排版附页/重建报告，输出 PDF（`--draft` 为待审稿） |
| `confirm_report.py` | 记录用户确认并写入内容哈希 |
| `validate_report.py` | 校验姓名学号、章节、图表题注、附图编号、文件名、确认哈希等 |
| `doctor.py` | 检查 Python、依赖、字体与 OCR 环境 |
| `common.py` | 共享工具：字体/路径/命名/PDF 辅助函数 |

## 老师评分点自检

- **身份**：姓名、学号每页可见，首页在左上角；`validate_report.py` 逐页检查。
- **命名**：`学号 姓名 实验X.pdf`（如 `25308061 谢钧饶 实验10.pdf`），定稿放 `实验X/final/`。
- **原理/步骤**：不整段照搬讲义；用自己的话重写，保留关键公式与实验条件。
- **符号**：写清电流方向、电压上下端、参考方向；正负号不是错。
- **自洽验算**：KCL / KVL / U–I / 时间常数 / 预习曲线至少一项逐点或交叉验算。
- **误差**：逐点绝对/相对误差表，写清机制、方向、数值，指出最大偏差及原因，不只写“仪器误差”。
- **图表**：表有表号、图有图号、正文有交叉引用；原始截图逐张 `附图N`。
- **预习**：要求画曲线时给出条件、公式、曲线和分析。
- **待审问题**：可疑图片、与理论不符的数据、读图不确定处先列给用户，不把猜测写成事实。

详见 [`teacher-rubric.md`](circuit-lab-report/references/teacher-rubric.md)、[`report-requirements.md`](circuit-lab-report/references/report-requirements.md) 与 [`review-checklist.md`](circuit-lab-report/references/review-checklist.md)。

## 仓库结构

```text
CircuitReport-Skill/
├── README.md                     # 本文件
├── .gitignore
├── circuit-lab-report.skill      # 打包好的技能安装包（zip，内容与下方目录一致）
└── circuit-lab-report/           # 技能源码
    ├── SKILL.md                  # 技能主文档，Agent 按此执行
    ├── README.md                 # 技能使用说明（更详细的字段与命令）
    ├── requirements.txt
    ├── scripts/                  # 9 个脚本 + common.py
    └── references/               # 报告要求、评分点、图文规范等 8 份参考
```

`SKILL.md` 是 Agent 执行时的入口文档；本 README 面向使用者，更详细的字段说明见 [`circuit-lab-report/README.md`](circuit-lab-report/README.md)。

## 常见问题

**Q：和直接让 AI 写报告有什么区别？**
A：本技能把流程固定为“读原件 → 整理数据 → 按实验报告要求逐题作答 → 作图 → 待审 → 确认后定稿 → 校验”，并用 `reportX.json` 锁住内容与数据一致性；不是一次性的自由生成。

**Q：Word 能预览吗？**
A：Word 只作可选文字草稿，版式以 PDF 为准；不要把 Word 当最终交付物。

**Q：截图被老师误认为组图？**
A：检查 `figure_policy` 是否为 `single_screenshot`、每个 `figure` 的题注是否以 `附图N` 开头；`validate_report.py` 会检查编号连续性和是否出现“组图/拼图/合集/长图”。

**Q：图片大小不一致？**
A：统一 `width_mm` 并居中；不要按像素直接设定宽度。

**Q：Linux 上中文变成方框？**
A：运行 `doctor.py` 查看缺哪个字体；用 `CIRCUIT_FONT_SONG` 等环境变量指向本机字体文件。

**Q：扫描页手写数据看不清？**
A：技能会回到 200–300 dpi 局部放大核对，并将不确定项写入 `questions` 供你确认；不会把猜测当成事实。

**Q：没有 `nature-figure` 怎么办？**
A：`plot_figs.py` 仍可生成数据图；安装 `nature-figure` 后可按其图面规范与自查项检查坐标单位、图例、字号、留白与清晰度。

**Q：默认姓名学号是谁？怎么改？**
A：默认值在 `SKILL.md` 顶部（姓名：谢钧饶，学号：25308061）。请改成你自己的，或在对话中明确告诉 Agent 姓名学号。

**Q：能保证内容一定正确吗？**
A：不能替代本人核对。数据推定、读图存疑项会在待审材料中列出，请逐项确认后再定稿。

## 使用须知

- 默认姓名/学号是仓库作者的；公开使用前请改成自己的，避免误交。
- 技能不会伪造测量数据；无法辨认的数据会标为推定值并在待审时列出。
- 生成内容仅供学习参考，请遵守课程与学校的学术诚信要求。
- 提交前请自行核对最终 PDF 并妥善处理原始数据与个人身份信息。
