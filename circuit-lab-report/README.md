# Circuit Lab Report Skill

把中文《电路基础实验报告》PDF（含手写数据、示波器截图）整理成可直接提交的 PDF。
面向电路实验、电工学实验、基尔霍夫定律、叠加定理、戴维南定理、RC/RLC、常用电信号观察等实验报告。

> 本目录是技能本体。仓库总览、安装方式与完整说明见 [仓库根目录 README](https://github.com/xjunrao-ux/CircuitReport-Skill)。

## 特点

- **每次实验一个独立文件夹**：`实验X/{data,work,figs,review,final}/` + `reportX.json`；原 PDF 与原始截图进 `data/`，待审稿进 `review/`，定稿只进 `final/`。
- **先读原报告，再动笔**：保留原题、原表格和原始数据；手写数据电子化；扫描页 OCR 后回看局部放大图核对。
- **实验报告要求是评分主线**：逐小问独立作答，预习/思考题逐点回答，误差分析写到“机制+方向+数值”，交付前用 `requirements` 做逐问审计。
- **利用同名实验资料夹**：自动查找 PDF 同目录或工作目录下的 `实验N/`、`实验九/`、`RC一阶电路/` 等文件夹，优先采用其中按课程命名整理好的图片和数据。
- **重写讲义式原理/步骤**：老师明确扣“照搬讲义”时，用 `include_source:false` 重建整份报告，不直接把原页交上去。
- **原始截图逐张保留**：一张示波器截图 = 一个独立 `附图N`，图题紧贴图下，按答题顺序排列；不拼长图、不重绘波形。
- **数据图由 matplotlib 生成**：U-I 曲线、误差对比、RC 充放电、预习预测曲线等由 `plot_figs.py` 生成；作图前自动加载 `nature-figure` 并按其图面规范自查。
- **预习内容也算答题**：题目要求“画出……波形/曲线”时，列条件、算 τ/分界条件、给公式并生成理论预测曲线。
- **老师评分点自检**：姓名/学号每页可见、老师格式文件名、符号/参考方向、逐点误差表、图表题注、图表交叉引用。
- **先待审、后定稿**：先输出待审 PDF、表格/图片清单和待确认问题；用户确认后才生成最终 PDF；确认后内容再改动需重新确认。
- **跨平台**：Windows/macOS/Linux 自动选择宋体/黑体/Times 字体，缺失时可用环境变量覆盖。

## 安装

### 方式一：复制目录

```text
把整个 circuit-lab-report/ 放到：
  Windows : %USERPROFILE%\.dsh\skills\circuit-lab-report\
  macOS/Linux : ~/.dsh/skills/circuit-lab-report/
```

DSH 会自动发现 `~/.dsh/skills/`（以及项目内 `.dsh/skills/`、`.agents/skills/`）下的技能，无需重启。其他 Agent 可放到各自的 skills 目录；`SKILL.md` 采用通用 Skill 格式。

### 方式二：安装 `.skill` 包

`.skill` 是 zip 压缩包，顶层目录为 `circuit-lab-report/`。下载后复制为 `.zip`（或直接用解压工具打开），解压到上述 `skills` 目录即可，最终路径为 `skills/circuit-lab-report/SKILL.md`。

### 环境检查

```bash
python scripts/doctor.py
```

输出 `Result: PASS` 后即可使用。检查项：

- Python 3.10+
- `pymupdf`、`reportlab`、`matplotlib`、`Pillow`、`pypdf`
- 可选：`rapidocr`（扫描页 OCR；已安装时 doctor 会识别 `rapidocr` 或旧版 `rapidocr_onnxruntime`）
- 中文字体（宋体/黑体/Times；Linux 上宋体为必需）

字体环境变量（可选）：

```text
CIRCUIT_FONT_SONG
CIRCUIT_FONT_SONG_BOLD
CIRCUIT_FONT_HEI
CIRCUIT_FONT_TIMES
```

## 基本用法

### 1. 把 PDF 放进工作目录

建议目录（一次实验一个文件夹）：

```text
实验10/
  source.pdf              # 原始讲义/空白报告
  source5.pdf             # 带手写数据的扫描件（可选）
  report10.json           # 唯一内容源，output_dir=final
  data/                   # 原始截图、电子测量表、数据字典
  work/                   # 解析、裁剪、计算、预览
  figs/                   # matplotlib 输出（PNG+PDF+JSON）
  review/                 # review.md、表格/图片、__待审.pdf
  final/                  # 确认后的最终 PDF
```

建目录并复制原件（不覆盖已有文件）：

```bash
python scripts/prepare_experiment.py --root "X:\电路实验" --name "实验10" \
  --source "D:\...\source.pdf" --data "D:\...\screenshots"
```

技能会自动查找与实验同名的文件夹（如 `实验10/`）作为图片/数据来源；已有文件夹直接复用，不另建平行目录。完整约定见 `references/experiment-folder.md`。

### 2. 解析原报告

```bash
python scripts/inspect_pdf.py source.pdf --out work --dpi 150
```

扫描页可继续做 OCR：

```bash
python scripts/ocr_pdf.py source.pdf --out work --pages all --dpi 240
```

`--pages` 支持 `1,2,5-7` 这样的页码；结果写入 `work/ocr.json`（带坐标文字）。

### 3. 写 `report.json`

最小示例：

```json
{
  "source_pdf": "source.pdf",
  "include_source": false,
  "student": {"name": "姓名", "student_id": "学号"},
  "report_no": "10",
  "title": "RC 一阶电路动态响应过程研究",
  "naming": "teacher",
  "output_dir": "final",
  "figure_label": "附图",
  "figure_policy": "single_screenshot",
  "identity": {"every_page": true, "banner": true},
  "header": {"first_page": false},
  "style": {
    "top_margin_mm": 28,
    "body_font": "Song",
    "heading_font": "Hei"
  },
  "sections": [
    {
      "heading": "一、实验目的",
      "blocks": [
        {"type": "paragraph", "text": "……"}
      ]
    }
  ],
  "review": {"confirmed": false}
}
```

常用字段：

| 字段 | 作用 |
|---|---|
| `include_source` | `true` 保留原 PDF 页；`false` 从头重建正文 |
| `naming` | `teacher`（学号 姓名 实验X）、`no_number`（电路基础实验报告：标题）；不写则用 `电路基础实验报告N（中文数字）：标题` |
| `output_name` | 显式指定文件名（不含 `.pdf`），一般不用 |
| `output_dir` | 最终 PDF 目录，默认 `final`（相对 `report.json` 所在目录） |
| `report_no` | 实验序号，写入文件名和页眉 |
| `title` | 实验主题，用于封面与文档属性；`naming: "no_number"` 时也进文件名 |
| `identity.every_page` | 每页显示姓名/学号 |
| `identity.banner` | 首页左上角单独显示姓名/学号 |
| `header.first_page` | 首页是否显示页眉；标题页通常设 `false` |
| `figure_label` | 数据图用“图”，原始截图用“附图” |
| `figure_policy` | `single_screenshot` 时截图逐张独立插入 |
| `style.top_margin_mm` | 有页眉时建议 ≥28，避免页眉压正文 |
| `requirements` | 逐题对照表：`{no, text, answer, evidence, status}` |
| `checks` | 自洽验算：`{name, actual, expected, tolerance}`，待审时显示 |
| `questions` | 待确认问题数组，review.md 开头显示，不进最终 PDF |
| `review` | 审核状态；由 `confirm_report.py` 写入，确认哈希不一致时 `validate_report.py` 报错 |

block 类型：`paragraph`、`subheading`、`table`、`figure`、`callout`、`pagebreak`。完整字段与示例见 `references/spec-format.md`。

### 4. 原始截图写法

一张截图一个 `figure` 块，禁止用长图/拼图：

```json
{
  "type": "figure",
  "kind": "screenshot",
  "path": "data/实验一0.01μ.jpg",
  "caption": "附图1 微分电路 C=0.01 μF（R=10 kΩ，5 Vpp，T=2 ms）",
  "width_mm": 130
}
```

规则：

1. 题注以 `附图N` 开头。
2. 按实验报告要求的答题顺序插入。
3. 不重绘示波器截图。
4. 不把 9 张截图拼成 3 张组图。
5. 图片居中，题注在图下。
6. 图片较多时，优先 `width_mm:120~135`，两张一页。

### 5. 数据图 / 预习图

数据图由 `plot_figs.py` 生成，并在 `report.json` 中引用：

```json
{
  "type": "figure",
  "path": "figs/vsource.png",
  "caption": "图 9-4 阶跃响应预测曲线",
  "width_mm": 135
}
```

预习曲线：在 `预习内容` 小节中按题目给出的 R、C、方波频率逐组计算，图中明确写“理论预测”，实测截图另用 `附图N` 保存。作图配置与图面自查见 `references/plot-recipes.md`、`references/figure-evidence.md`。

### 6. 生成待审稿和最终稿件

```bash
# 待审材料（review.md + 表格/图片 + 待审 PDF）
python scripts/review_packet.py report10.json --out review

# 用户确认后
python scripts/confirm_report.py report10.json --note "已确认"
python scripts/build_report.py report10.json
python scripts/validate_report.py report10.json
```

只生成待审 PDF 也可用：

```bash
python scripts/build_report.py report10.json --draft
```

最终命名（`naming: "teacher"`）：

```text
学号 姓名 实验X.pdf
```

## 老师评分点清单

- **身份**：姓名、学号每页都有；首页在左上角。
- **命名**：`25308061 谢钧饶 实验10.pdf` 这种格式；放在 `实验X/final/`。
- **原理/步骤**：不要整段照搬讲义；用自己的话重写，保留关键公式和实验条件。
- **符号**：写清电流方向、电压上端/下端、参考方向；正负号不是错。
- **自洽验算**：KCL/KVL/U-I/时间常数/预习曲线至少做一项逐点或交叉验算。
- **误差**：给逐点绝对误差/相对误差表，指出最大偏差和原因；不要只写“仪器误差”。
- **图表**：表有表号、图有图号、正文有交叉引用；原始截图逐张 `附图N`。
- **预习**：题目要求画曲线时，必须给出理论条件、公式、曲线和简短分析。
- **待审问题**：对可疑图片、与理论不符的数据、读图不确定的位置，先向用户列出，不把猜测写成事实。

## 文件结构

```text
circuit-lab-report/
  SKILL.md
  README.md
  requirements.txt
  scripts/
    prepare_experiment.py
    inspect_pdf.py
    ocr_pdf.py
    plot_figs.py
    review_packet.py
    build_report.py
    validate_report.py
    confirm_report.py
    doctor.py
    common.py
  references/
    experiment-folder.md
    spec-format.md
    teacher-rubric.md
    report-requirements.md
    figure-evidence.md
    preview-and-questions.md
    review-checklist.md
    plot-recipes.md
```

## 参考文档

| 文档 | 内容 |
|---|---|
| `references/experiment-folder.md` | 每次实验的文件夹约定、输入/中间产物/定稿边界 |
| `references/spec-format.md` | `report.json` 完整字段、block 类型与最小示例 |
| `references/teacher-rubric.md` | 老师评分点与扣分项清单 |
| `references/report-requirements.md` | 如何完成“实验报告要求”各部分及逐题对照 |
| `references/figure-evidence.md` | 原始截图与数据图的证据规范、图题/编号规则 |
| `references/preview-and-questions.md` | 预习/预测题与思考题的作答规范 |
| `references/review-checklist.md` | 待审稿逐项检查清单 |
| `references/plot-recipes.md` | matplotlib 数据图配置示例与图面自查 |

## 常见问题

**Q：Word 能预览吗？**
A：Word 只作可选文字草稿，版式以 PDF 为准；不要把 Word 当最终交付物。

**Q：截图被老师误认为组图？**
A：检查 `figure_policy` 是否为 `single_screenshot`，每个 `figure` 的题注是否以 `附图N` 开头；`validate_report.py` 会检查编号连续性和是否出现“组图/拼图/合集/长图”。

**Q：图片大小不一致？**
A：所有图片统一 `width_mm`，并让图片居中；不要按像素直接设定宽度。

**Q：Linux 上中文变成方框？**
A：运行 `doctor.py` 查看缺哪个字体；用 `CIRCUIT_FONT_SONG` 等环境变量指向本机字体文件。

**Q：默认姓名学号是谁？**
A：默认值在 `SKILL.md` 顶部（姓名：谢钧饶，学号：25308061）。请改成你自己的，或在对话中明确告诉 Agent 姓名学号。

**Q：没有 `nature-figure` 怎么办？**
A：`plot_figs.py` 仍可生成数据图；安装后可按其图面规范与自查项检查坐标单位、图例、字号、留白与清晰度。

**Q：如何作为 GitHub 仓库发布？**
A：仓库根目录放本目录（`circuit-lab-report/`）、总览 `README.md` 和 `.skill` 安装包。本仓库已按此结构整理；修改技能后重新打包 `.skill` 即可。
