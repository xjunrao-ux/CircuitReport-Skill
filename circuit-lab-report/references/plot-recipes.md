# 作图配方

所有图用 `plot_figs.py` 生成，基于 matplotlib 的 `plt`。配置文件里的 `series` 可以直接给 `x`/`y` 数组，也可以给 `data_csv` + `x_col`/`y_col`。

## 通用配置

```json
{
  "kind": "line",
  "title": "",
  "xlabel": "电压 U / V",
  "ylabel": "电流 I / mA",
  "figsize": [6.2, 4.0],
  "dpi": 300,
  "grid": true,
  "legend": true,
  "series": []
}
```

- `figsize` 单位英寸；报告里一般宽 6.2～6.6、高 3.8～4.4。
- `dpi` 固定 300；同时输出 PDF，便于以后放大。
- `title` 一般留空，图题交给 `figure.caption`。
- `grid: true` 用浅灰虚线。
- 中文默认宋体/黑体；若乱码，先检查 `C:\Windows\Fonts\STSONG.TTF` 和 `simhei.ttf`。

## 1. U-I 特性（线性电阻）

```json
{
  "kind": "line",
  "xlabel": "电压 U / V",
  "ylabel": "电流 I / mA",
  "series": [
    {
      "x": [1.00, 2.00, 3.00, 4.00, 5.00],
      "y": [0.99, 2.01, 2.98, 4.02, 4.97],
      "label": "测量值",
      "marker": "o",
      "linestyle": "-",
      "fit": true
    }
  ]
}
```

`fit: true` 会用最小二乘法拟合一元一次直线，并在左上角标出 `y = kx + b` 和 `R²`。由 `R = 1/k`（注意 mA/V → kΩ）求电阻。

## 2. 散点 + 拟合（数据点少或不想连线）

```json
{
  "kind": "scatter",
  "xlabel": "电压 U / V",
  "ylabel": "电流 I / mA",
  "series": [
    {"x": [1, 2, 3, 4, 5], "y": [0.99, 2.01, 2.98, 4.02, 4.97], "label": "测量点", "fit": true}
  ]
}
```

## 3. 误差对比（柱状图）

```json
{
  "kind": "bar",
  "ylabel": "相对误差 / %",
  "figsize": [6.4, 3.6],
  "legend": false,
  "series": [
    {"x": [0, 1, 2, 3], "y": [0.74, 0.50, 0.37, 0.30], "label": "相对误差", "color": "#c00000", "width": 0.55}
  ],
  "xticks": [0, 1, 2, 3],
  "xticklabels": ["KCL节点A", "KVL回路1", "R1阻值", "U-I线性度"]
}
```

- 柱子太密时把 `width` 调到 0.5～0.6。
- 误差对比图不要和 U-I 曲线共用纵轴。

## 4. 带误差棒

```json
{
  "kind": "errorbar",
  "xlabel": "负载 R / Ω",
  "ylabel": "输出电压 U / V",
  "series": [
    {
      "x": [100, 200, 300, 400],
      "y": [4.98, 4.95, 4.91, 4.86],
      "yerr": [0.01, 0.01, 0.02, 0.02],
      "label": "测量值",
      "marker": "o",
      "linestyle": "-"
    }
  ]
}
```

## 5. RC 充放电

如果只测了离散点，用 `line` 画 `U_C`-`t`，不要把电容电压和电流画在同一纵轴。时间常数可取：

- 充电：`U_C(τ) ≈ 0.632U_0`；
- 放电：`U_C(τ) ≈ 0.368U_0`。

配置示例：

```json
{
  "kind": "line",
  "xlabel": "时间 t / ms",
  "ylabel": "电容电压 U_C / V",
  "series": [
    {"x": [0, 5, 10, 15, 20, 25, 30], "y": [0, 2.1, 3.5, 4.4, 4.9, 5.2, 5.4], "label": "充电", "marker": "o"}
  ]
}
```

若要拟合指数，先对 `ln(U_0-U_C)` 与 `t` 做线性化，再用 `fit`；不要在图里硬写未计算的 τ。

## 6. RLC 谐振

画 `I`-`f` 曲线，横轴用 Hz 或 kHz，标出峰值。若要做对数频率轴，`plot_figs.py` 目前不直接支持；可先对 `x` 取 `log10`，并在 `xlabel` 写 `lg(f/Hz)`，或在图注说明。不要用一条折线图同时画 `I` 和相位。

## 图的质量检查

- 坐标轴标题是否含物理量和单位；
- 刻度数字是否被裁掉；
- 图例是否挡住数据点；
- 拟合式和 R² 是否完整、字号是否过小；
- 中文是否有方框/乱码；
- 图像宽度放进 A4 版心（166 mm）后是否还看得清；
- 图注是否与图内标题重复。
