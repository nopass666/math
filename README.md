# 2026 APMCM C题协作仓库

> 题目：非洲企鹅（*Spheniscus demersus*）海上声通信与回放行为响应
> 截止：2026-11-30 09:00（北京时间）｜正文上限 25 页（含摘要页与目录页）

本仓库汇总 2026 亚太杯 C 题的全部研究材料：三块模型（Q1/Q2/Q3）、综合指数（Q4）、代码、结果表、矢量图与复现文档。

---

## 1. 目录索引

| 路径 | 内容 | 来源 |
|---|---|---|
| [`q2 yazeli/`](q2%20yazeli/) | **Q2 传播退化与有效通讯距离**：完整分析代码、结果表、Word 说明、矢量图 | 队友（P2） |
| [`q2 yazeli/README.md`](q2%20yazeli/README.md) | Q2 方法、结果与运行说明（首选入口） | 队友（P2） |
| [`q2 yazeli/q2_analysis/`](q2%20yazeli/q2_analysis/) | Q2 结果表、作图数据、图表 | 队友（P2） |
| [`2026APMCM_C_Q1Q3/`](2026APMCM_C_Q1Q3/) | **Q1 + Q3 + Q4**：方法说明、派生数据、图表、脚本、论文章节源码 | 队长机（P1） |
| [`2026APMCM_C_Q1Q3/README.md`](2026APMCM_C_Q1Q3/README.md) | Q1/Q3/Q4 统一说明文档（**接手写论文先读这个**） | 队长机（P1） |
| [`2026APMCM_C_Q1Q3/manifest.csv`](2026APMCM_C_Q1Q3/manifest.csv) | 该包 53 个文件的清单与 SHA256 校验 | 队长机（P1） |
| [`2026APMCM_C_Q1Q3/figures_ai/`](2026APMCM_C_Q1Q3/figures_ai/) | **AI 生成插画两张**（摘要页场景图、方法页实验布置图）+ 插入位置与图注 | 队长机（P1） |
| [`2026APMCM_C_Q1Q3/插图插入方案.md`](2026APMCM_C_Q1Q3/插图插入方案.md) | **九张图的插入位置、LaTeX 代码、英文图注、页数账、砍图顺序** | 队长机（P1） |
| [`ex1_work/`](ex1_work/) | Q1 精修与验收记录 | 队友 |
| [`q2_work/`](q2_work/) | Q2 审计与复现核对 | 队友 |
| [`q3_work/`](q3_work/) | Q3 计划 | 队友 |

---

## 2. 四问进度

| 问 | 状态 | 核心材料 |
|---|---|---|
| **Q1** 声学特征与分类 | ✅ 完成 | `2026APMCM_C_Q1Q3/data_derived/q1_*.csv`、`figures/F2.pdf`、`F3_bench_v2.pdf` |
| **Q2** 传播退化、有效距离与行为一致性 | ✅ 完成 | `q2 yazeli/q2_analysis/q2_distance_table.csv`、`q2_selected_parameters.csv`、`q2_behavior_joint_summary.csv`、`figures/F10–F12` |
| **Q3** 回放行为响应 | ✅ 完成 | `2026APMCM_C_Q1Q3/data_derived/q3_*.csv`、`figures/F6.pdf`、`F7.pdf` |
| **Q4** 通信有效性指数 | ✅ 已算出 | `2026APMCM_C_Q1Q3/data_derived/q4_*.csv`、`figures/F8.pdf` |
| 论文正文 | ⏳ 待整合 | 章节源码见 `2026APMCM_C_Q1Q3/paper_sections/` |

---

## 3. 结论主线（写作时按这条走）

四个问题不是并列的，是一条链：

```
Q1 关键声学量 ──▶ Q2 保真度 F(d) ──▶ Q3 响应概率 P(d) ──▶ Q4 指数 E = F × P
```

**三句话概括**：

1. **Q1**：三类叫声的差异是**结构性**的（有没有第二基频、有没有脉冲结构），不是连续声学量上的渐变；
2. **Q3**：真叫声远胜对照声，但**三类叫声之间没有差别**；距离对"愿不愿反应"影响很弱；
3. **Q4**：乘上响应概率后排序翻转，且 **20% 的噪声就足以让通信整体失效**。

**主结论**：远距离通信的瓶颈是"**听不清**"，不是"**不想理**"——所以保护重点是降噪、保住远距离的可识别性。

---

## 4. 关键数字速查

| 指标 | 值 | 出处 |
|---|---|---|
| 叫声样本 | 108 条（flat 44 / mod 40 / tv 24） | Data01 |
| `F02` 缺失 | 84 条（= flat + mod，只有 tv 有） | Data01 |
| Q1 三分类（连续量 / 加结构标志） | 52.8% → 94.4% | `q1_clf_bench_v2.csv` |
| Q1 随机基线 | 33.3% | — |
| Q2 有效距离（0.5 阈值） | flat 92.5 / mod 144.6 / tv 131.8 m | `q2_distance_table.csv` |
| Q2 tv 在 256 m | **右删失**，区间上端为 "≥256" | 同上 |
| Q3 响应率（真 / 对照） | 64.7% / 12.9% | `q3_rate.csv` |
| Q3 合并优势比 | OR 16.05 [8.37, 30.78] | `q3_logit.csv` |
| Q3 三类互比 | tv vs flat OR 1.52，p=0.33（**无差异**） | `q3_logit.csv` |
| Q4 有效半径（E=0.5） | flat 39.7 / mod 89.1 / tv 128.8 m | `q4_radius.csv` |

---

## 5. Q2 主要内容

Q2 对官方 Data03–11 中 `flat`、`mod`、`tv` 三类叫声分别计算频谱图相关、幅度谱相关和包络相关，并通过 Fisher-z 变换融合为综合保真度。随后比较 17 个退化模型变体，以四参数 logistic 曲线描述保真度随距离的下降，并输出 0.50、0.60、0.70 三档阈值下的有效通讯距离、bootstrap 区间及敏感性结果。

优化版还用 Data02 的 278 条配对播放/对照记录建立行为一致性模型。对照组定义为零声学输入，播放组映射到其叫声类型和距离对应的 Q2 保真度；三类行为均选择“保真度 + 群体规模”模型，并通过按实验整体留出的交叉验证和分层 bootstrap 检验。该层用于避免把声学相似度直接误称为企鹅识别概率。

完整结果和复现步骤见 [`q2 yazeli/README.md`](q2%20yazeli/README.md)。

> 四参数 logistic 的拟合参数（L / U / d50 / k）在 `q2 yazeli/q2_analysis/q2_selected_parameters.csv`，Q4 的指数计算直接引用了这组参数。

---

## 6. Q1 / Q3 / Q4 主要内容

- **Q1**：108 条叫声、8 个声学指标。`F02` 缺失 84 条恰好是 flat+mod，属结构性缺失（MNAR），因此**不插补**、改用两个指示变量。八分类器基准显示：仅连续量时全部停在 39–53%，加入结构标志后全部升到 90% 以上，前六名挤在 93.5–94.4%（相差一到两次预测）。
- **Q3**：139 组配对回放实验。`Approach` 在对照组 **0/139**（完全分离），潜时缺失对应未响应（右删失）。响应率比较用 McNemar 配对检验，回归按 expID 聚类，潜时用"条件于响应"的 Weibull AFT。
- **Q4**：`E(d) = F(d) × P(d)`，乘法而非加权和——必须既被认出又引起反应才算通信成功。有效半径 39.7 / 89.1 / 128.8 m。

详细方法与口径见 [`2026APMCM_C_Q1Q3/README.md`](2026APMCM_C_Q1Q3/README.md)。

---

## 7. 整合前必读的风险清单

1. **页数**：正文现约 23 页，§4/§6/§8 尚未填满，预计到 28 页——**超限 3 页**。压缩顺序：完整基准表挪附录 → §5 压 1 页 → §2 压 0.5 页 → §7 并入 §8。
2. **三个 0 事件格子**：flat@150、mod@100、mod@150 的潜时是模型外推，论文须标 "zero events, model-based only"。
3. **tv 在 256 m 右删失**：不能写成精确上界。
4. **Data02 与 Data01 的叫声分布不同**（48/33/58 vs 44/40/24），§5 必须解释，否则与 §3 表 1 矛盾。
5. **三类叫声无显著差异**：只能写"未检出差异"，不能写"效果相同"。

---

## 8. 数据来源

官方赛题数据包（Data01–11 + 2 个 R 脚本），原始出处：

```
https://zenodo.org/records/21376649
```

对应论文：Thiebault A. 等，*Contact and recruit — the importance of acoustic communication in the foraging strategy of a flightless seabird*，Open Research Europe 6:343（2026），DOI [10.12688/openreseurope.24618.1](https://doi.org/10.12688/openreseurope.24618.1)。

**本仓库不存放官方原始数据**（避免重复受版权约束的文件）。文件名与获取方式见 [`2026APMCM_C_Q1Q3/DATA_SOURCES.md`](2026APMCM_C_Q1Q3/DATA_SOURCES.md)。

---

## 9. 协作方式

每名队员建议创建独立分支，例如：

```powershell
git switch -c p2-propagation
git fetch origin
git merge origin/main
```

不要提交账号、密码、Personal Access Token、`.env`、官方原始音频/视频或本机渲染缓存。官方数据来源、对应论文及使用边界已记录在 Q2 说明与 `DATA_SOURCES.md` 中。

---

## 10. 插画与图示

论文的示意图分两类，**来源不同，引用时必须区分**：

| 图 | 位置 | 内容 | 来源 |
|---|---|---|---|
| `figures_ai/fig1_scene_ai.png` | 摘要页 | 发声—声波—响应 | **豆包生成**（构图底稿与提示词由本队提供） |
| `figures_ai/fig2_setup_ai.jpg` | 方法节 | 科考船、水下扬声器、企鹅群 | **豆包生成**（同上） |
| `F9_soundscape.pdf` | 结论/建议 | 噪声与叫声频带重叠 | 本队 matplotlib 矢量绘制 |
| `F0_mockup_design.pdf` | Q1 节 | 三类叫声诊断表 | 本队 matplotlib 矢量绘制 |

**数据图全部由本队计算并绘制**，未经 AI 生成：F2 指标分布、F3 分类器基准、F6 响应率、F7 潜时曲线、F8 有效性指数。

插入位置、可直接使用的英文图注、尺寸与占页，见 [`2026APMCM_C_Q1Q3/figures_ai/README.md`](2026APMCM_C_Q1Q3/figures_ai/README.md)。

⚠️ 两张 AI 图**只作概念示意，不含数据**；图注须写明 "Schematic; visual proportions are not to scale"。
