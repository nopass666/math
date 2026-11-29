# 2026 APMCM C题：非洲企鹅海上声学通讯

本仓库用于保存 2026 APMCM C题的研究代码、处理后的数据、结果表、论文图和方法说明。当前完成的是 **Q2 声信传播退化与有效通讯距离**。

Q2 研究的完整英文论文材料位于：

- [`q2_analysis/README.md`](q2_analysis/README.md)
- [`Q2_声学保真度与有效通讯距离完整说明.docx`](Q2_声学保真度与有效通讯距离完整说明.docx)

## 研究框架

Q2 的研究链为：

```text
三种声学相关
→ Fisher-z 综合保真度 F(d)
→ 三类叫声的退化模型
→ 分级阈值下的有效距离
→ bootstrap 不确定区间
→ 权重、模型和阈值敏感性
```

官方数据已经按叫声类型分文件提供：

| 叫声类型 | 频谱图相关 | 幅度谱相关 | 包络相关 |
|---|---|---|---|
| flat | Data03 | Data06 | Data09 |
| mod | Data04 | Data07 | Data10 |
| tv | Data05 | Data08 | Data11 |

Q2 直接使用官方文件标签，不使用 Q1 分类器的预测类别。

## 主要结果

最终选择的退化模型为四参数 logistic：

```text
F(d) = L + (U - L) / (1 + exp(k * (d - d50)))
```

| 叫声 | L | U | d50 (m) | k |
|---|---:|---:|---:|---:|
| flat | 0.1639 | 1.0000 | 74.76 | 0.02243 |
| mod | 0.2300 | 0.8450 | 135.84 | 0.02783 |
| tv | 0.2792 | 0.7672 | 131.34 | 0.44028 |

主阈值结果：

| 阈值 | flat | mod | tv |
|---|---:|---:|---:|
| 0.50 | 92.5 m | 144.6 m | 131.8 m |
| 0.60 | 70.9 m | 121.0 m | 129.9 m |
| 0.70 | 48.9 m | 93.6 m | 127.2 m |

主要结论：

- flat 的有效通讯距离最短，且在所有敏感性和权重方案下都保持最短。
- mod 在较低识别阈值下可能覆盖更远距离。
- tv 在远距离尾部保持更高保真度，在严格阈值下更稳健。
- mod 与 tv 的差异依赖阈值和权重，不能描述为无条件的全面优劣。

## 目录结构

```text
.
├── q2_model_compare.py
├── q2_complete_analysis.py
├── generate_q2_full_report.py
├── generate_q2_methods_docx.py
├── Q2_声学保真度与有效通讯距离完整说明.docx
├── Q2_完整分析与结果说明.docx
├── Q2_方法说明.docx
└── q2_analysis/
    ├── README.md
    ├── q2_*.csv
    ├── figures/
    │   └── F4–F9*.pdf
    └── docx_figures/
        └── F4–F9*.png
```

## 代码说明

### `q2_model_compare.py`

- 读取 Data03–11；
- 按叫声类型、重复编号和距离合并三种相关表示；
- 构造 Fisher-z 综合保真度；
- 比较 7 类、17 个退化模型变体；
- 生成参数、距离表和模型比较结果。

### `q2_complete_analysis.py`

- 计算等权、完整案例、Q1 信息权重、CRITIC、熵权和单族表示敏感性；
- 生成行为标定阈值情景；
- 生成模型形式不确定性；
- 计算 64–128 米过渡带证据和 `k` 的 profile likelihood 区间；
- 生成 F4–F9 矢量图并更新英文 README。

### `generate_q2_full_report.py`

- 读取 Q2 结果表；
- 生成完整中文 Word 说明；
- 嵌入 F4–F9 图、结论、限制和复现说明。

## 主要数据文件

| 文件 | 内容 |
|---|---|
| `q2_analysis/q2_long.csv` | 三种相关表示的 18,900 行长表 |
| `q2_analysis/q2_composite_weighted.csv` | 不同权重方案下的综合保真度 |
| `q2_analysis/q2_model_comparison.csv` | 所有叫声类型和模型变体的指标 |
| `q2_analysis/q2_selected_parameters.csv` | 最终 logistic 参数 |
| `q2_analysis/q2_distance_table.csv` | 三档阈值距离及 bootstrap 区间 |
| `q2_analysis/q2_sensitivity_distances.csv` | 权重方案敏感性 |
| `q2_analysis/q2_behavior_threshold_distances.csv` | 行为标定阈值情景 |
| `q2_analysis/q2_model_uncertainty.csv` | logistic、Hill、Weibull 模型距离范围 |
| `q2_analysis/q2_transition_evidence.csv` | 64、128、256 米处相关统计 |
| `q2_analysis/q2_profile_k.csv` | logistic 陡度参数 profile 区间 |

## 图

| 图 | 内容 |
|---|---|
| F4 | 三类叫声 × 三种相关表示的分面曲线 |
| F5 | 综合保真度、最终 logistic 曲线和主阈值 |
| F6 | 三档阈值下的有效距离和不确定区间 |
| F7 | 融合权重方案敏感性 |
| F8 | logistic、Hill、Weibull 模型形式不确定性 |
| F9 | 发声、抬头、接近对应的行为标定阈值 |

论文使用 `q2_analysis/figures/*.pdf` 中的矢量图。`q2_analysis/docx_figures/*.png` 仅用于 Word 文档排版。

## 运行方法

建议使用 Python 3.12。主要依赖：

```text
numpy
pandas
reportlab
Pillow
python-docx
```

依次运行：

```powershell
python q2_model_compare.py
python q2_complete_analysis.py
python generate_q2_full_report.py
```

官方数据需要从本机数模题目目录读取，因此 `DATA_DIR` 仍是外部绝对路径：

```text
E:\数模\...\2026 APMCM Problem C\date
```

结果表和文档输出会自动写入当前 `q2 yazeli` 文件夹。在其他电脑使用时，只需修改 `DATA_DIR` 为本机官方数据目录。

## 数据来源

官方数据只读，不直接提交到本仓库，避免重复保存大文件并符合竞赛支撑材料要求。

数据集：

- Zenodo: https://zenodo.org/records/21376649
- DOI: 10.5281/zenodo.21376649

对应论文：

- Thiebault, A., Huetz, C., Aubin, T., Pichegru, L., Carpenter-Kling, T., McInnes, A., & Charrier, I. (2026).
  *Contact and recruit – the importance of acoustic communication in the foraging strategy of a flightless seabird.*
  Open Research Europe.
- DOI: 10.12688/openreseurope.24618.1

## 使用边界

- 0.50、0.60、0.70 是操作性识别阈值，不是实测企鹅识别概率。
- 有效距离只适用于 4–256 米观测范围。
- 300 行是重复或 bootstrap 层观测，不是 300 次独立野外实验。
- tv 在 256 米处存在右删失，区间上界应解释为“至少 256 米”。
- tv 的主要过渡位于 64–128 米采样空档，陡度参数需要结合 profile 区间解释。
- 声学保真度不能替代 Q3 的行为响应概率。

## Git 协作

建议每名队员使用独立分支：

```powershell
git switch -c p1-acoustics
git switch -c p2-propagation
git switch -c p3-behavior
```

开始工作前先同步：

```powershell
git fetch origin
git merge origin/main
```

提交前检查：

```powershell
git status
git diff
```

不要提交账号密码、Personal Access Token、`.env`、官方原始大文件或本机渲染缓存。
