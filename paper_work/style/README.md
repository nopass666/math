# 统一科研图风格：海盐珊瑚

> 来源模板：`Desktop/亚太杯/配色/科研配色｜海盐珊瑚篇/`
> 适用：Q1–Q4 全部论文图（PDF 矢量）+ 中文报告图

## 1. 模板原色（8 色）

| 名称 | Hex | 用途 |
|---|---|---|
| 冰白 | `#F7FAFC` | 背景、留白 |
| 浅海蓝 | `#A7C7E7` | flat 填充、色带 |
| 浅青 | `#CFEAF6` | 次级填充、热图低值 |
| 浅珊瑚 | `#F4A7AE` | mod 填充、色带 |
| 浅蜜桃 | `#FBD9C9` | 暖色补充 |
| 深海蓝 | `#5878A6` | 面板标签、标题装饰 |
| 浅海青 | `#A6D0C6` | tv 填充、色带 |
| 浅灰 | `#DADDE3` | 网格、边框 |

## 2. 数据色（经 CVD 验证）

模板粉彩作为**数据标记色**不合格：teal 与 coral 在绿色盲下 ΔE 3.4、正常视力 13.8。因此数据标记使用同色相加深后的版本：

| 类别 | Hex | 用途 |
|---|---|---|
| flat | `#2E6FA8` | 线条、点、柱 |
| mod | `#E0705F` | 线条、点、柱 |
| tv | `#00A98C` | 线条、点、柱 |
| control | `#8A94A6` | 对照、无效类别 |
| accent | `#5878A6` | 面板标签、分隔线 |
| violet | `#6A4CE2` | 第四分类（特征组） |

验证命令（dataviz skill）：

```bash
node .../dataviz/scripts/validate_palette.js "#2E6FA8,#E0705F,#00A98C" --mode light
# ALL CHECKS PASS；CVD deutan ΔE 8.5；normal-vision ΔE 25.5
```

- teal 的对比度为 2.98（略低于 3:1），按规范所有图必须有图例或直接标注；我们的图均有。
- 第四色 `#6A4CE2` 与前三色一起验证也通过（adjacent pairlist）。

## 3. 规则

1. 三类固定映射：**flat = 海蓝，mod = 珊瑚，tv = 海青**；不随图换色。
2. 粉彩只做**填充/背景**（alpha 0.30–0.45），线条与点用数据色。
3. 顺序色带：单色蓝，浅→深；发散色带：海蓝 ↔ 珊瑚，中性灰中点。
4. 网格浅灰、虚线可选；去掉上/右边框；线宽 1.6；点 4；误差棒 1.0 + cap 2。
5. 每图必须有图例（≥2 系列）或直接标注；禁止双 y 轴。
6. 面板标签：深蓝圆角方块 + 白色字母 `(a)`。
7. 字体 DejaVu Sans；字号 8–10；PDF fonttype 42；300 dpi PNG 预览。

## 4. 用法

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[N] / "paper_work" / "style"))
import sci_style
sci_style.apply_style()
ax.plot(x, y, color=sci_style.COLORS["flat"], label="flat")
sci_style.panel_label(ax, "a")
sci_style.soften(ax)
fig.savefig(out, **sci_style.SAVEFIG)
```

## 5. 文件

- `sci_style.py` — 唯一真源
- `make_preview.py` — 色板与示例图
- `palette_preview.pdf` / `.png`
