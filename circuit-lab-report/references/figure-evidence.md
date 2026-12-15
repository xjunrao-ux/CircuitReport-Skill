# 原始截图与“附图N”规则

这份规则来自老师对实验八的扣分：报告只画了原理示意图（图 8-1、8-2），**附图1～附图9 一张都没有**；老师原话是“把九张波形补上再归档”。另一个错误是把多张截图拼成一张长图，老师无法按“附图几”识别。

## 什么时候必须用原始截图

原报告/题目出现以下任一表述，截图就是必交内容：

- “所有波形图另外附图”
- “保存波形为附图N”
- “附图1～附图9”
- “将波形图附在报告后”
- “观察并保存波形为附图N”

不要用 matplotlib 重画示波器屏幕来冒充截图。数据图（U-I、误差对比、拟合曲线）才用 `plot_figs.py`；示波器/仪器屏幕截图原样使用。

## 必须遵守的五条

1. **一张截图一个 figure block。** 不能把 a/b/c/d 四个面板拼成一张长图，也不能用 `PIL` 先拼图再插入。
2. **图下题注写“附图N …”。** `N` 按原题编号，从 1 连续；不要改成“图 8-1（a）”，也不要只写“正弦波”不写编号。
3. **按答题顺序插入。** 第 1 题先表 8-1，再附图1、附图2、附图3；第 2 题附图4；第 3 题附图5、附图6；第 4 题附图7、附图8、附图9。不要全部堆到文末。
4. **题注紧贴图下方。** 用 `figure` 块的 `caption` 字段，不要用正文段落手动写图题；`build_report.py` 会把 caption 放在图片下方居中。
5. **正文有“见附图N”的交叉引用。** 每张附图至少在一段分析里被引用一次；编号必须和题注一致。

## report.json 写法

```json
{
  "figure_label": "附图",
  "figure_policy": "single_screenshot",
  "sections": [
    {
      "heading": "五、实验报告要求",
      "level": 1,
      "blocks": [
        {"type": "subheading", "text": "1. 正弦波参数测量", "level": 2},
        {"type": "paragraph", "text": "……无偏置正弦波波形见附图1，带 1 V 偏置的直流/交流耦合波形见附图2、附图3。"},
        {"type": "table", "title": "表 8-1 无偏置正弦波参数", "columns": ["项目", "万用表", "数格子", "光标", "自动"], "rows": [["…"]]},
        {"type": "figure", "kind": "screenshot", "path": "figs/scope1.png", "caption": "附图1 无偏置正弦波（CH1，Vpp=5 V，f=1 kHz）", "width_mm": 145, "max_height_mm": 95},
        {"type": "figure", "kind": "screenshot", "path": "figs/scope2.png", "caption": "附图2 带 1 V 直流偏置的正弦波（直流耦合）", "width_mm": 145, "max_height_mm": 95},
        {"type": "figure", "kind": "screenshot", "path": "figs/scope3.png", "caption": "附图3 同一信号的交流耦合波形", "width_mm": 145, "max_height_mm": 95},

        {"type": "subheading", "text": "2. 方波参数测量", "level": 2},
        {"type": "figure", "kind": "screenshot", "path": "figs/scope4.png", "caption": "附图4 50%/20% 双路方波", "width_mm": 145, "max_height_mm": 95},

        {"type": "subheading", "text": "3. 相位差测量", "level": 2},
        {"type": "figure", "kind": "screenshot", "path": "figs/scope5.png", "caption": "附图5 对齐前的双路正弦波", "width_mm": 145, "max_height_mm": 95},
        {"type": "figure", "kind": "screenshot", "path": "figs/scope6.png", "caption": "附图6 对齐后仍反相 180°", "width_mm": 145, "max_height_mm": 95},

        {"type": "subheading", "text": "4. 李萨如图形", "level": 2},
        {"type": "figure", "kind": "screenshot", "path": "figs/scope7.png", "caption": "附图7 相位差 90° 的李萨如图形（圆）", "width_mm": 120, "max_height_mm": 90},
        {"type": "figure", "kind": "screenshot", "path": "figs/scope8.png", "caption": "附图8 相位差 45° 的李萨如图形（斜椭圆）", "width_mm": 120, "max_height_mm": 90},
        {"type": "figure", "kind": "screenshot", "path": "figs/scope9.png", "caption": "附图9 相位差 0° 的李萨如图形（45° 直线）", "width_mm": 120, "max_height_mm": 90}
      ]
    }
  ]
}
```

注意：每个原始截图块必须写 `"kind": "screenshot"`；数据图不要写这个字段。`caption` 已经以“附图”开头，`build_report.py` 不会再自动加“图 N”；如果写成 `caption: "图 8-1 ..."`，老师会认为没有附图编号。`figure_label` 只校验 `kind: "screenshot"` 的图，数据图仍可用“图 1”编号，两套编号可以共存。

## 与“数据图”混排

- 数据图题注用 `图 1 ...`、`图 2 ...`；原始截图用 `附图1 ...`、`附图2 ...`。两套编号可以同时存在，不要混成一个序列。
- 若同一页既有数据图又有截图，按“先说明/公式，再数据图，再原始截图”的顺序；一张截图不要跨页拆开。
- 数据图可以合成多面板（如 U-I 曲线 + 误差条），但**原始截图不允许合成多面板**；这是硬区别。

## 校验

`validate_report.py` 在 `figure_label: "附图"` 时会检查：

- 每个 `kind: "screenshot"` 必须有 caption；
- screenshot 的 caption 必须以“附图”开头；
- 附图编号从 1 开始连续、按文档顺序递增；
- 缺号/重号/乱序会直接报错；数据图的“图 N”不参与附图序列。

运行：

```powershell
& $PY -X utf8 "$SKILL\scripts\validate_report.py" "report.json"
```

如果校验报“附图编号不连续”，不要改校验器，去改 report.json 的顺序或补图。

