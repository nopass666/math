# Q3（2026 APMCM C 题 · Problem 3）获奖级重构计划

> 版本：v1.0 ｜ 建立：2026-11-29 ｜ 负责人：Claude（主控）
> 范围：按 Q1 同级标准重构 Q3 分析、图表与论文节；不重做数据采集
> 标准：G1–G7 + A1–A12

---

## 0. 任务定义

**Q3 = Problem 3：海上回放实验的行为响应建模。**

题目要求（P3.1–P3.6）：

| 编号 | 要求 |
|---|---|
| P3.1 | 比较自然叫声与对照声的总体响应率 |
| P3.2 | 分析响应差异与 Context、CallType、Distance、Npenguins 的关系 |
| P3.3 | 把抬头、发声、靠近作为三种响应行为 |
| P3.4 | 分析单次回放后**响应行为组合**的概率分布，比较自然声与对照声 |
| P3.5 | 在**统一建模框架**内比较自然声与对照声，并检验叫声类型是否提高特定组合的概率 |
| P3.6 | 对响应强度量（VocalNcalls、HeadsUpDuration、ApproachDuration）建立**响应潜时模型**，比较不同条件下的起始时间；给出 Npenguins 中位数、距离 50/100/150 m 的数值表；无响应按"无响应"处理 |

---

## 1. 现有基础

- 数据：Data02，278 行 = 139 个 `expID` × 2（call / control），40 列
- 响应率：任一 64.7% vs 12.9%；抬头 39.6% vs 9.4%；发声 54.7% vs 3.6%；靠近 16.5% vs 0%（完全分离）
- 配对检验：McNemar 精确检验；Fisher 作非配对对照
- 回归：`expID` 聚类稳健 logit；合并 OR 16.05 [8.37, 30.78]；三类互比无差异
- 组合：8 种组合，10000 次置换检验
- 潜时：两段式（响应概率 + 仅响应者的 Weibull AFT）；给出 50/100/150 m 预测表
- 输出：`q3_rate.csv`、`q3_logit.csv`、`q3_presp.csv`、`q3_combo.csv`、`q3_latency.csv`、`q3_pred.csv`
- 论文节：`paper_sections/05_q3.tex`（6.8 KB）

**已有结论（保留）：** 自然声远胜对照；三类叫声之间无显著差异；距离对"愿不愿反应"影响很弱；潜时随距离仅温和上升。

---

## 2. 要补的缺口

| 编号 | 缺口 | 证据 | 处理 |
|---|---|---|---|
| G1 | **组合行为没有统一模型**：只有描述统计 + 置换，未在同一框架内检验 call type 对特定组合的影响 | 题目 P3.5 明确要求 | 多项 logit（8 组合）或联合二元模型；call/control + CallType + Distance + Npenguins；`expID` 聚类 |
| G2 | **响应强度量未建模**：VocalNcalls（计数）、HeadsUpDuration、ApproachDuration（时长）只有中位数 | `q3_notes.md` §7 | 负二项/泊松（VocalNcalls）；对数正态/Gamma（时长，仅响应者）；给出效应量与 CI |
| G3 | **音轨层聚类未处理**：139 次试验来自 29 条 `PlaybackTrack`，只按 expID 聚类 | 交接 README 风险 #6 | 音轨层 cluster bootstrap 敏感性；与 expID 聚类对比 |
| G4 | **VR1–VR19 未分析**：企鹅是否用同类型叫声回应 | 交接 README 风险 #7 | 刺激类型 × 响应类型的列联表 + 置换检验 |
| G5 | **数据一致性**：4 行 `VocalYesNo=0` 但 `VocalNcalls≥1`；HeadsUpLatency 有 9 个 0 | `q3_notes.md` §2 | 敏感性分析：两种口径的结果差异 |
| G6 | **多重比较**：4 种行为 × 多个模型项 × 8 组合，未统一 BH | 现有表 | 预先指定族，BH 校正；报告 raw 与 BH |
| G7 | **模型选择**：合并 logit 一次放入所有预测变量，未比较嵌套模型 | `q3_response.py` | AIC/BIC/LOO 比较：Type；+Context；+Distance；+Npenguins；+CallType |
| G8 | **潜时不确定性**：预测表无 CI；零事件格子是外推 | `q3_pred.csv` | bootstrap CI；零事件格子显式标注；条件于响应的口径写清 |
| G9 | **论文节太薄**：6.8 KB，无强度量、无 VR、无组合模型 | `05_q3.tex` | 重写为完整章节，覆盖 P3.1–P3.6 |
| G10 | **图不足**：F6/F7 两张 | 现有图 | 新增组合分布图、强度量图、VR 列联图；出版级矢量 |

---

## 3. 子任务

### T0 环境与数据（主控）
- Anaconda Python 3.14.6；`statsmodels` 可用；lifelines 不需要（代码自带 AFT）
- 原始数据：`2026APMCM_C_Q1Q3/data/raw/Data02_*.csv`

### T1 审计与复现（子代理 Q3-A）
- 隔离副本，修 `config.py` 路径
- 重跑 `q3_response.py`（C01–C07）
- 逐表比对 `q3_rate.csv`、`q3_logit.csv`、`q3_presp.csv`、`q3_combo.csv`、`q3_latency.csv`、`q3_pred.csv`
- 数据完整性：278×40、139 expID、配对完整性、响应列一致性、缺失、零事件
- 代码审计：McNemar、聚类 SE、完全分离处理、AFT、置换、多重比较
- 产出 `q3_work/audit/q3_audit.md` + `q3_repro_diff.md`

### T2 统一组合模型（子代理 Q3-B）
- 多项 logit：8 组合 ~ Type + CallType + Distance + Npenguins + Context，`expID` 聚类；报告 OR/相对风险比与 CI
- 敏感性：联合二元模型（multivariate probit）或 log-linear
- 检验：CallType 是否提高特定组合（似然比 / Wald，BH）
- 产出 `q3_work/analysis/q3_combo_model.csv` + 图

### T3 响应强度模型（子代理 Q3-B）
- VocalNcalls：负二项/泊松，仅响应者；报告 IRR
- HeadsUpDuration / ApproachDuration：对数正态或 Gamma，仅响应者；报告倍率效应
- 产出 `q3_work/analysis/q3_intensity.csv` + 图

### T4 潜时与不确定性（子代理 Q3-B）
- 重跑两段式 AFT；bootstrap 预测 CI；零事件格子标注
- 敏感性：HeadsUpLatency=0 的处理（0.5 s clip vs 排除）
- 产出 `q3_work/analysis/q3_latency_v2.csv` + 图

### T5 聚类与 VR 分析（子代理 Q3-C）
- 音轨层 cluster bootstrap；与 expID 聚类对比
- VR1–VR19：刺激类型 × 响应类型列联表、置换检验、匹配率
- 产出 `q3_work/analysis/q3_cluster_sensitivity.csv`、`q3_vr.csv` + 图

### T6 写作（子代理 Q3-D）
- 中文报告 `q3_work/q3_final/Q3_REPORT.md`
- 英文 tex `q3_work/q3_final/tex/05_q3_v2.tex` + 编译 PDF
- 覆盖 P3.1–P3.6；数字可溯源

### T7 独立验证（子代理 Q3-V）
- 按 G1–G7 + A1–A12 复核；独立重算关键数字
- 产出 `q3_work/verify/verification.md`

---

## 4. 验收标准

1. P3.1–P3.6 逐条有对应分析、表/图、文字；
2. 每个数字可追溯到 CSV；
3. 统一组合模型有明确的效应量与 CI；
4. 强度量与潜时模型均条件于"响应者"，无响应不当 0；
5. 音轨聚类敏感性有量化；
6. 独立验证 PASS；
7. 不覆盖队友 `2026APMCM_C_Q1Q3/` 的 tracked 文件。

---

## 5. 风险

| 风险 | 对策 |
|---|---|
| 组合模型稀疏（8 组合 × 278 行） | 合并稀有组合；Firth/惩罚；报告不确定性 |
| 完全分离（approach 对照 0/139） | 仅叫声组建模；Firth；不删数据 |
| 零事件潜时格子 | 显式标注外推；bootstrap CI 宽 |
| 音轨只有 29 条 | 聚类 bootstrap，报告有效簇数 |
| VR 与 VocalYesNo 不一致 | 双口径敏感性 |

---

## 6. 状态表

| 任务 | 状态 | 开始 | 完成 | 备注 |
|---|---|---|---|---|
| T0 环境 | 待启动 | | | |
| T1 审计 | 待启动 | | | Q3-A |
| T2 组合模型 | 待启动 | | | Q3-B |
| T3 强度模型 | 待启动 | | | Q3-B |
| T4 潜时 | 待启动 | | | Q3-B |
| T5 聚类/VR | 待启动 | | | Q3-C |
| T6 写作 | 待启动 | | | Q3-D |
| T7 验证 | 待启动 | | | Q3-V |
