# 2026 APMCM C 题 · 四问最终图

> 统一风格：海盐珊瑚（Sea Salt Coral）
> 数据色：flat `#2E6FA8` ／ mod `#E0705F` ／ tv `#00A98C`
> 所有 PDF 为矢量图（DejaVu Sans，fonttype 42）；同名 PNG 为 150 dpi 预览。

## Q1 · 声学特征与分类

| 文件 | 内容 | 论文位置 |
|---|---|---|
| `F_descriptive` | 8 个声学量的分布（小提琴 + 箱线 + 散点），结构缺失格留空 | Fig. 1 / §4.1 |
| `F_call_examples` | 三类叫声的波形 + 频谱图（官方 WAV 示例） | Fig. 2 |
| `F_fpeak_mixture` | Fpeak 双峰、低峰比例、Fpeak–F01 关系 | Fig. 3 |
| `F_dfa_biplot` | DFA 判别双标图：连续量 vs 结构码 | Fig. 4 |
| `F_crosswalk` | F(d) / P(d) / E(d) 交叉论证 | Fig. 5 / §4.6 |
| `F_beat` | F02/F01 比值与双声部拍频假说 | 支撑图 |
| `F_importance` | 置换重要性 / 判别指数 / 标准化系数 | 支撑图 |
| `F_calibration` | 概率校准曲线 | 支撑图 |
| `F_call_spectra` | 幅度谱与包络、检测到的脉冲峰 | 支撑图 |

## Q2 · 传播退化与有效距离

| 文件 | 内容 | 论文位置 |
|---|---|---|
| `F5_v2` | 合成保真度与四参数 logistic 拟合（含 k-profile 带） | Fig. 1 |
| `F6_v2` | 有效距离森林图（three-state censoring） | Fig. 2 |
| `F_behavior_effects` | call-vs-control OR 与组内保真度斜率 | Fig. 3 |

## Q3 · 回放行为响应

| 文件 | 内容 | 论文位置 |
|---|---|---|
| `F_combo_model` | 8 种响应组合的 Firth RRR 与识别状态 | Fig. 1 |
| `F6_v2` | 各类叫声 × 情境的响应率 | Supporting S1 |
| `F_intensity` | 响应强度模型（VocalNcalls / HeadsUpDuration / ApproachDuration） | Supporting S2 |
| `F7_v2` | 条件于响应的潜时曲线 | Supporting S3 |
| `F_cluster_sensitivity` | expID vs 音轨聚类敏感性 | Supporting S4 |
| `F_vr` | VR1–VR19 回应叫声类型匹配 | Supporting S5 |

## Q4 · 通信有效性指数与保护情景

| 文件 | 内容 | 论文位置 |
|---|---|---|
| `F_index_v2` | 有效性指数 E(d) = F(d)·P(d) | Fig. 1 |
| `F_radius_v2` | E=0.5 有效半径与 F 识别阈值半径 | Fig. 2 |
| `F_scen_v2` | F 阈值 × 相关性衰减（0–20%）情景 | Fig. 3 |
| `F_scen_e_v2` | E=0.5 × 相关性衰减情景 | Fig. 4 |

## 风格

- `style/palette_preview`：模板 8 色、验证后的数据色、示例曲线。

## 概念与示意（非数据）

| 文件 | 内容 | 论文位置 |
|---|---|---|
| `concept/fig0_flowchart` | 研究流程图：数据 → Q1/Q2/Q3 → Q4 → 情景与建议 | 引言/方法开头 Fig. 1 |
| `concept/fig1_scene` | 海上声通信示意（AI 生成） | 摘要页 |
| `concept/fig2_setup` | 回放实验布置（AI 生成，无文字） | 方法节 |
| `concept/F9_soundscape` | 海上声景：船噪与叫声频段重叠 | §6 保护建议 |
| `concept/F0_mockup_design` | 三类叫声诊断表 | §3 Q1 |

> AI 生成图仅作示意，图注须写 "Schematic; visual proportions are not to scale."
> `F9_soundscape` 图底的旧半径句子与 Q4 v2 不一致，插入前需替换为 Q4 v2 的表述。

## 约定

- 三类叫声颜色固定：flat 海蓝、mod 珊瑚、tv 海青；不随图换色。
- 粉彩只做填充/背景；线条与点用数据色。
- 顺序色带为单色蓝；发散色带为海蓝↔珊瑚，中性灰中点。
- 每图有图例或直接标注；不使用双 y 轴。
- 源文件与复现脚本见各问题的 `*_work/` 目录；本文件夹只放最终图。
