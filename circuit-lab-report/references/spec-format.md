# `report.json` 规格

`report.json` 是唯一内容源。所有长度单位是 **毫米**；页面坐标从左上角量。路径可以相对 `report.json` 所在目录。

## 顶层字段

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `source_pdf` | 是 | 原报告 PDF，相对或绝对路径 |
| `student.name` | 否 | 默认“谢钧饶” |
| `student.student_id` | 否 | 默认“25308061” |
| `course` | 否 | 默认“电路基础实验” |
| `report_no` | 是 | 实验序号，阿拉伯数字，如 `1` |
| `title` | 是 | 实验主题，如“基尔霍夫定律的验证”；用于文件名和封面 |
| `date` | 否 | 封面日期；默认当天 |
| `naming` | 否 | `"teacher"` → `学号 姓名 实验X.pdf`；`"no_number"` → `电路基础实验报告：{title}.pdf` |
| `include_source` | 否 | 默认 `true`；`false` 表示不合并原讲义页，用附页内容重建成整份报告（重写二/四时用） |
| `identity` | 否 | `{"every_page": true, "banner": true}`；每页姓名学号，首页左上角两行 |
| `figure_label` | 否 | 图题编号体系；题目要求“附图1～附图9”时写 `"附图"`，否则默认“图” |
| `figure_policy` | 否 | `"single_screenshot"` 表示原始截图一张一图、按答题顺序插入，禁止组图/长图 |
| `running_header` | 否 | 附页页眉左侧文字，默认“电路基础实验报告 · 附页” |
| `footer_label` | 否 | 页脚格式，默认“第 {page} 页（附页）” |
| `style` | 否 | 字体/字号/行距/页边距，见下；不写则用通用兜底 |
| `page` | 否 | 附页纸张；`{"size":"source"}` 跟随原 PDF，或 `{"width_mm":225.8,"height_mm":319.8}`；默认 A4 |
| `output_dir` | 否 | 最终 PDF 目录，默认 `final`（相对 `report.json` 所在目录） |
| `output_name` | 否 | 手动指定文件名（不含 `.pdf`），一般不用；默认按规范生成 |
| `header` | 否 | 姓名学号放置方式，见下 |
| `overlays` | 否 | 在原有页面上覆盖文字/白块，见下 |
| `sections` | 是 | 新增附页内容，见下 |
| `insert_at` | 否 | `"end"`（默认）或 0 基页索引，附页插在该页之前 |
| `checks` | 否 | 数据一致性检查，待审时显示 |
| `questions` | 否 | 待确认问题字符串数组；review.md 开头自动列出，最终 PDF 不包含 |
| `requirements` | 否 | 老师“实验报告要求”逐题对照表；每项 `{no,text,answer,evidence,status}`，review.md 中自动列为“实验报告要求对照” |
| `review` | 是 | 审核状态；`confirm_report.py` 写入 `confirmed` 与 `spec_sha256`，`validate_report.py` 要求 `confirmed` 为 `true` 且哈希与当前内容一致 |

预习/预测题不需要新 block 类型：用 `section.heading = "四、预习内容（续）"`，正文写条件/公式，`figure` 放 matplotlib 预测曲线，题注写“图 9-4 预习：……”，与实测截图 `附图N` 分开编号。详见 `references/preview-and-questions.md`。

老师评分默认文件名：

```json
"naming": "teacher",
"report_no": "5"
```

输出 `25308061 谢钧饶 实验5.pdf`。

用户说“命名不用数字”时才用：

```json
"naming": "no_number",
"title": "电压源和电流源的转换"
```

输出 `电路基础实验报告：电压源和电流源的转换.pdf`，不带“实验三/第 3 次”。

需要重写讲义“二、实验原理”“四、实验内容与步骤”时，用 `include_source: false`；此时 `sections` 就是整份报告，必须自己写标题、一至六部分、图表和题注。

## `style`

如果原报告不是“宋体 10.5 + 黑体标题”，必须写 `style`，否则附页会明显不像原报告。

```json
"style": {
  "body_font": "Song",
  "body_size": 12.9,
  "leading": 25.4,
  "heading_font": "Song",
  "heading_size": 12.9,
  "subheading_size": 12.9,
  "subsubheading_size": 12.9,
  "caption_size": 12.0,
  "table_size": 10.8,
  "note_size": 9.5,
  "header_size": 9.5,
  "left_margin_mm": 34,
  "right_margin_mm": 34,
  "top_margin_mm": 30,
  "bottom_margin_mm": 28,
  "paragraph_space_after": 0,
  "indent_chars": 2
}
```

- `body_font`/`heading_font` 可用 `Song`（SimSun）、`Hei`（SimHei）、`Times`；字体名由 `build_report.register_fonts()` 注册。
- `body_size`/`leading` 从原 PDF 的 span 和行 bbox 读取，不要凭感觉。
- `paragraph_space_after` 原报告段间无额外空距时设为 0。
- 标题没有合适粗体时，`heading_font` 保持 `"Song"`；`simsunb.ttf` 是扩展字符集，缺少常用汉字，不要用它排标题。
- 表格文字可以比正文小 1～2 pt，但不要低于 9 pt。

## `header`

```json
"header": {
  "mode": "overlay",
  "page": 1,
  "rect_mm": [112, 7.5, 195, 19],
  "font_size": 9,
  "align": "right",
  "cover": false,
  "text": "姓名：谢钧饶    学号：25308061"
}
```

- `mode: "overlay"`：在 `page` 页的 `rect_mm` 区域写姓名学号；`cover: true` 会先用白色矩形盖住该区域，仅在确认是空白时使用。
- `mode: "cover"`：在最前面生成一张封面，含课程、实验序号、标题、姓名、学号、日期；原页不动。
- `mode: "none"`：不处理姓名学号（不推荐）。
- `rect_mm` 省略时默认右上角 `[页宽-86, 8, 页宽-15, 20]`。
- `align`：`left` / `center` / `right`。
- `text` 省略时自动生成 `姓名：…    学号：…`。

先用 `inspect_pdf.py` 的预览图确认矩形内没有正文。若右上角被页眉占用，改到左上角、标题下方或使用封面。

## `overlays`

用于覆盖原页空白处、填写原表、或在指定位置补一句话。**不要覆盖原页正文。**

```json
"overlays": [
  {
    "page": 2,
    "rect_mm": [22, 120, 188, 150],
    "text": "（以下内容见附页）",
    "font_size": 10.5,
    "line_height": 1.5,
    "align": "left",
    "cover": true
  }
]
```

- `rect_mm`：`[x0, y0, x1, y1]`。
- `cover`：是否先填白。默认为 `true`；覆盖空白时可用，覆盖已有文字时禁止。
- `align`：`left` / `center` / `right` / `justify`。
- 文字放不下时脚本会自动缩小到 6.5 pt；仍放不下会报错，需要扩大矩形或改到附页。

## `sections`

每个 section 是一级/二级标题加一组 blocks。附页默认从新页开始。

```json
{
  "heading": "五、实验报告要求（续）",
  "level": 1,
  "pagebreak_after": false,
  "blocks": []
}
```

- `heading` 省略时不加标题。
- `level`：1/2/3，对应 15/12/10.5 pt 黑体。
- `pagebreak_after`：该节结束后强制分页。

### blocks

#### `paragraph`

```json
{"type": "paragraph", "text": "正文……", "indent": true}
```

- 首行缩进 2 字符；`indent: false` 用于顶格段落（如公式后说明）。
- 一个 block 是一段；`\n\n` 会拆成多段。
- 支持 `**加粗**`（转为黑体）。

#### `subheading`

```json
{"type": "subheading", "text": "1. 验证 KCL", "level": 2}
```

#### `bullets` / `numbered`

```json
{"type": "bullets", "items": ["第一点", "第二点"]}
{"type": "numbered", "items": ["第一点", "第二点"]}
```

#### `equation`

```json
{"type": "equation", "text": "I1 − I2 − I3 = 0"}
```

居中、Times 10.5 pt。复杂公式（分式、根号、积分）不要硬排，拆成文字或使用简单符号；不要贴低清截图。

#### `table`

```json
{
  "type": "table",
  "title": "表 1  各支路电流",
  "columns": ["支路", "测量值 I/mA", "计算值 I/mA", "相对误差/%"],
  "rows": [
    ["I1", "2.72", "2.727", "0.26"],
    ["I2", "1.65", "1.636", "0.86"]
  ],
  "widths_mm": [40, 38, 38, 34],
  "align": ["left", "center", "center", "center"],
  "note": "注：测量值按手写记录录入；计算值按标称参数计算。",
  "keep_together": true
}
```

- `columns` 与每行 `rows` 等长；空字符串会留空，但待审会提示空单元格。
- `widths_mm` 省略时等分；总和超过版心会自动等比缩放。
- `align` 省略时：整列都是数字则居中，否则左对齐。
- 表题在表上方居中；表注在表下方 8 pt。
- 跨页长表会重复表头；`keep_together` 默认 true，表太长时脚本会自动允许分页。
- 数字统一用普通减号 `-` 或 Unicode 负号 `−` 均可，但同一张表要一致；单位写在列名里，不要每格重复。

#### `figure`

```json
{
  "type": "figure",
  "path": "figs/ui.png",
  "caption": "图 1  R1 的 U-I 特性曲线",
  "width_mm": 138,
  "max_height_mm": 185,
  "note": "注：拟合式 I=0.997U+0.003，R²=0.9998。"
}
```

- `path`：数据图必须是 `plot_figs.py` 生成的 PNG（300 dpi）；**原始示波器/仪器截图直接使用原图，不要重绘**。
- `kind`：原始截图写 `"screenshot"`，数据图省略。`figure_label: "附图"` 的编号校验只作用于 screenshot 块。
- 宽度默认 145 mm，自动保持纵横比；超过 `max_height_mm` 会等比缩小。
- 图题在图下方居中；图注 8 pt。
- `caption` 已以“图”或“附图”开头时原样使用，`build_report.py` 不会再加“图 N”。
- 题目要求“附图1～附图9”时，每个截图单独一个 `figure` 块，写 `"caption": "附图1 ..."`，按答题顺序插入；禁止把多张截图拼成组图/长图。详见 [原始截图与附图规则](figure-evidence.md)。
- 不要把图题写进图片本身，否则会出现两个标题。

#### `note` / `callout`

```json
{"type": "note", "text": "注：……"}
{"type": "callout", "text": "结论：……"}
```

`note` 是小字灰色说明；`callout` 是浅灰底、细边框的结论框。

#### `spacer` / `pagebreak`

```json
{"type": "spacer", "height_mm": 5}
{"type": "pagebreak"}
```

## `checks`

用于待审时的数据一致性表：

```json
"checks": [
  {"name": "KCL 节点 A 残差/mA", "actual": -0.02, "expected": 0.0, "tolerance": 0.03},
  {"name": "R1 相对误差/%", "actual": 0.30, "expected": 0.0, "tolerance": 1.0},
  {"name": "U-I 拟合 R²", "actual": 0.9998, "expected": 1.0, "relative": 0.002}
]
```

- `tolerance`：绝对容差；`relative`：相对容差（优先）。
- 通过显示“通过”，超差显示“**超差**”；待审时必须让用户看到。

## `review`

```json
"review": {"confirmed": false}
```

用户确认后由 `confirm_report.py` 写成：

```json
"review": {
  "confirmed": true,
  "confirmed_at": "2026-11-22T21:30:00",
  "note": "用户已核对表格、图像与文字，同意生成定稿",
  "spec_sha256": "…"
}
```

`build_report.py` 不检查该字段（便于生成待审稿），`validate_report.py` 会检查；它还会把当前的 `report.json`（不含 `review`）重新哈希，与 `spec_sha256` 比较。确认后又改了数据、图或文字，哈希会变化，校验会要求重新审核。因此不要手改 PDF 绕过流程，也不要改完 `report.json` 不重新确认。

## 完整最小示例

```json
{
  "source_pdf": "报告.pdf",
  "student": {"name": "谢钧饶", "student_id": "25308061"},
  "course": "电路基础实验",
  "report_no": 1,
  "title": "基尔霍夫定律的验证",
  "page": {"size": "source"},
  "header": {"mode": "overlay", "page": 1, "rect_mm": [112, 7.5, 195, 19]},
  "sections": [
    {
      "heading": "五、实验报告要求（续）",
      "level": 1,
      "blocks": [
        {"type": "subheading", "text": "1. KCL 验证", "level": 2},
        {"type": "paragraph", "text": "以节点 A 为对象，I1 流入，I2、I3 流出……"},
        {"type": "table", "title": "表 1  支路电流", "columns": ["支路", "I/mA"], "rows": [["I1", "2.72"]]},
        {"type": "figure", "path": "figs/ui.png", "caption": "图 1  U-I 特性"},
        {"type": "pagebreak"}
      ]
    },
    {
      "heading": "六、实验结论、误差分析与改进建议",
      "level": 1,
      "blocks": [
        {"type": "subheading", "text": "6.1 实验结论", "level": 2},
        {"type": "paragraph", "text": "……"},
        {"type": "subheading", "text": "6.2 误差分析", "level": 2},
        {"type": "bullets", "items": ["仪表误差……", "接触电阻……"]},
        {"type": "subheading", "text": "6.3 实验感悟", "level": 2},
        {"type": "paragraph", "text": "……"},
        {"type": "subheading", "text": "6.4 改进建议", "level": 2},
        {"type": "numbered", "items": ["……"]}
      ]
    }
  ],
  "checks": [{"name": "KCL 残差/mA", "actual": -0.02, "expected": 0, "tolerance": 0.03}],
  "review": {"confirmed": false}
}
```
