# EX1（2026 APMCM C 题 · Problem 1）完善工作计划

> 版本：v1.0 ｜ 建立：2026-11-29 ｜ 负责人：Claude（主控）
> 工作目录：`ex1_work/` ｜ 仓库：`c:\Users\admin\Desktop\亚太杯\math`
> 用途：练习，不参赛；以「做对、可验证、可复现」为唯一标准。

---

## 0. 任务定义与范围

**EX1 指 2026 APMCM C 题 Problem 1：海面叫声的声学特征与分类。**

题目原文要求（Problem 1）：

> Using the call data provided, examine three call types (flat, modulated, two-voice).
> Perform descriptive statistics and visualizations for call duration, characteristic
> frequencies, peak frequency, spectral quartiles, and pulse rate, and compare the
> principal differences among the three call types. Identify the main influencing
> factors and build a classifier for the three call types. Select at least two
> nonparametric tests to determine whether acoustic-feature measures differ
> significantly among call types. Combine the classification results with the
> propagation and playback data to discuss potential differences among the three call
> types in information function and transmission robustness, and select key acoustic
> measures for subsequent signal degradation and behavioral-response models.

**范围边界：**

- 覆盖 Problem 1 全部要求，包括与 Q2（传播退化）、Q3（回放响应）的**交叉论证**；
- 不重做 Q2/Q3/Q4 的模型，只调用其已有输出；
- 产出独立分析包 `ex1_work/q1_final/`，**不覆盖**队友的 `2026APMCM_C_Q1Q3/` 原文件。

---

## 1. 题目要求逐条拆解（验收基线）

| 编号 | 要求 | 可验证形式 |
|---|---|---|
| R1 | 描述统计 + 可视化：duration、F01/F02、Fpeak、Q25/Q50/Q75、PulseRate | 描述统计表 + 至少 2 张图覆盖全部 8 个指标 |
| R2 | 比较三类叫声的主要差异 | 差异表 + 文字结论（哪些指标、方向、大小） |
| R3 | 识别主要影响因素 | 特征重要性/效应量/规则表，明确"影响因素"定义并给出排序 |
| R4 | 三类分类器 | 至少 1 个分类器 + 留一法或交叉验证 + 混淆矩阵 + 随机基线 |
| R5 | ≥2 种非参数检验 | Kruskal–Wallis + Mann–Whitney（含多重比较校正），另加至少 1 种稳健性检验 |
| R6 | 结合传播/回放数据讨论信息功能与传输稳健性 | 三类叫声的 F(d)、P(d)、稳健性排序 + 与声学结构的对应解释 |
| R7 | 选出关键声学量供后续模型 | 关键量清单 + 选择依据 + 去向（Q2/Q3 用到哪里） |

---

## 2. 现状盘点（队友 P1 的 Q1 成果）

**已有且质量较高：**

- 描述统计：中位数 + IQR，`q1_descriptive.csv`；图 `F2.pdf`
- 非参数检验：Kruskal–Wallis → 两两 Mann–Whitney → BH-FDR 校正 → Cliff's delta；`q1_tests.csv`
- 分类器：8 个模型 × 3 个特征集 × 留一法（108 折），`q1_clf_bench_v2.csv`；图 `F3_bench_v2.pdf`
- 关键量：`q1_key_measures.csv`（has_F02、PulseRate、Fpeak）
- 论文章节：`paper_sections/03_q1.tex`（英文，结构完整）

**已确认的核心发现：**

1. 三类叫声的差异是**结构性**的（有无第二基频、有无脉冲），不是连续量的渐变；
2. 仅用 6 个连续量：最好 52.8%（随机基线 33.3%）；加入 `has_F02` + `has_pulse` 后 8 个模型全部 ≥90.7%，最好 94.4%；
3. KW 校正后仅 F01（p=0.031）与 Fpeak（p=0.013）显著；flat vs mod 的 Fpeak 是唯一稳健的连续量差异（δ=0.41, p=0.024）。

**缺口（本计划要补的）：**

| 编号 | 缺口 | 严重度 | 说明 |
|---|---|---|---|
| G1 | "主要影响因素"没有正式定义与分析 | 高 | 目前只有 RF importance 排序，未给置换重要性、互信息、决策规则或回归系数 |
| G2 | F02 与 PulseRate 的组间检验是空白行 | 高 | 结构性缺失导致 KW 无法三组同跑；应改用存在性 Fisher 精确检验 + 可比子集 MWU，并在正文说明 |
| G3 | 领域标准方法 DFA 未纳入基准 | 中 | 队友自己统计：文献中 4 篇用 DFA（Favaro 2014/2015、Osiecka 2023 等） |
| G4 | 缺混淆矩阵与逐类错误可视化 | 中 | 只有 F1 数值，没有 confusion matrix 图 |
| G5 | 与 Q2/Q3 的交叉论证在正文仅一句话 | 高 | R6 要求"结合传播与回放数据讨论信息功能与传输稳健性"，需要定量综合 |
| G6 | 复现性未验证 | 高 | pandas/scipy/sklearn/statsmodels 缺失；`data/raw/` 不存在；无一键复现脚本 |
| G7 | 参考论文与参考文献未系统提取 | 中 | 元论文（Thiebault et al. 2026, ORE）与其 86 篇参考文献仅做过 DOI 判读，未落成可引用的方法摘要 |

---

## 3. 子任务分解（可独立验证）

### T0 环境与数据准备（主控）

- 建独立 venv：`ex1_work/.venv`（Python 3.15）
- 安装：pandas、scipy、scikit-learn、statsmodels、matplotlib、seaborn、lifelines
- 复制原始数据到 `2026APMCM_C_Q1Q3/data/raw/`（该路径被 .gitignore 忽略）
- **验收**：`python -c "import pandas, scipy, sklearn, statsmodels"` 通过；9 个 CSV 校验和与官方一致

### T1 参考论文与文献研究（子代理 R）

- 从 Zenodo record 21376649 与 ORE DOI 10.12688/openreseurope.24618.1 获取元论文
- 解析其参考文献，优先下载 Q1 相关文献：非洲企鹅叫声分类、DFA、声学量定义、信号退化
- 产出 `ex1_work/research/refs_digest.md`：每篇文献的**可复用方法/数值/定义**，逐条标注页码或章节
- 产出 `ex1_work/research/refs.csv`：作者、年份、标题、DOI、URL、本地路径
- **验收**：每个结论有 locator；至少 6 篇可获取全文；PDF 均存于独立子目录

### T2 现有 Q1 复现与审计（子代理 A）

- 在 venv 中重跑 `q1_features.py`、`q1_clf_bench_v2.py`
- 逐项比对 `q1_descriptive.csv`、`q1_tests.csv`、`q1_clf*.csv` 与重跑结果
- 按 R1–R7 出验收清单：PASS / GAP，附证据
- 产出 `ex1_work/audit/q1_audit.md` + `ex1_work/audit/repro_diff.md`
- **验收**：数值差异有量化（容差 1e-6 或 0.1 个百分点）；每个 GAP 有最小复现证据

### T3 补强分析（子代理 B）

- G1：置换重要性 + 互信息 + 多项逻辑回归系数 + 决策树规则摘要
- G2：F02/PulseRate 存在性 Fisher 精确检验；PulseRate（mod vs tv）MWU；F02（tv）描述
- G3：标准化 + LOO 的 DFA/LDA（含逐步选择或 PCA+DFA），与现有 8 模型并列
- G4：最优模型混淆矩阵图 + 逐类错误分析
- 产出 `ex1_work/analysis/*.csv`、`ex1_work/analysis/figures/*.pdf`、`notes.md`
- **验收**：每个 CSV 有明确列定义与行数；脚本从原始数据一键跑通；结果与队友表可对齐

### T4 交叉论证（子代理 B，接 T3）

- 读取 Q2 四参数 logistic（`q2_selected_parameters.csv`）与 Q3 响应概率（`q3_presp.csv`）
- 计算三类叫声的 F(d)、P(d)、E=F×P 在 4–256 m 的表
- 将声学结构（has_F02、PulseRate、Fpeak）与传输稳健性排序对应
- 产出 `ex1_work/analysis/q1_crosswalk.csv` + 图 + 解释要点
- **验收**：所有数值可追溯到 Q2/Q3 源文件；排序结论与 Q4 README 一致（tv > mod > flat）

### T5 报告写作（子代理 C）

- 中文报告 `ex1_work/q1_final/EX1_REPORT.md`：按 R1–R7 组织，含表、图、结论、局限
- 英文论文章节 `ex1_work/q1_final/03_q1_v2.tex`：在队友版本上补 G1–G6，保持模板可编译
- **验收**：每个 R 有对应小节；每个数字有出处；LaTeX 可 `pdflatex` 编译通过

### T6 独立验证（子代理 V）

- 不看写作过程，直接按 R1–R7 复核交付物
- 重跑 T3 脚本；抽查报告中 10 个数字；检查图表文件存在且可打开
- 产出 `ex1_work/verify/verification.md`：逐项 PASS/FAIL + 问题清单
- **验收**：FAIL 项必须修复后才算完成

---

## 4. 依赖与并行

```
T0 ──┬─▶ T2 ──┐
     │        ├─▶ T5 ─▶ T6
     └─▶ T1 ──┤
              └─▶ T3 ─▶ T4 ─┘
```

- T1（文献）与 T2（复现）可并行
- T3 在 T2 完成后启动（避免基于错误基线补强）
- T4 依赖 T3 与 Q2/Q3 数据
- T5 依赖 T1/T2/T3/T4 的产出
- T6 最后独立执行

---

## 5. 交付物清单

| 路径 | 内容 |
|---|---|
| `ex1_work/EX1_PLAN.md` | 本计划 |
| `ex1_work/research/refs_digest.md` | 文献方法与数值摘要 |
| `ex1_work/research/refs.csv` | 文献元数据 |
| `ex1_work/audit/q1_audit.md` | R1–R7 验收清单 |
| `ex1_work/audit/repro_diff.md` | 复现差异 |
| `ex1_work/analysis/` | 补强分析 CSV、图、notes |
| `ex1_work/q1_final/EX1_REPORT.md` | 中文报告 |
| `ex1_work/q1_final/03_q1_v2.tex` | 英文论文章节 |
| `ex1_work/verify/verification.md` | 独立验证报告 |

---

## 6. 验收标准（总）

1. **可追溯**：报告里每个数字都能在 `analysis/` 或 `audit/` 的 CSV 中找到；
2. **可复现**：从原始数据到全部输出的脚本一键运行，无手工步骤；
3. **覆盖完整**：R1–R7 逐条有对应内容，无遗漏；
4. **独立复核**：T6 验证者按清单全部 PASS；
5. **不覆盖原文件**：队友的 `2026APMCM_C_Q1Q3/` 保持不变。

---

## 7. 风险与对策

| 风险 | 概率 | 对策 |
|---|---|---|
| Python 3.15 与 sklearn/scipy 轮子不兼容 | 中 | 优先用 pip 官方轮子；失败则退回 3.13 venv 或 conda |
| 文献付费墙 | 中 | 只用开放获取（ORE、Zenodo、PMC、作者主页、Unpaywall） |
| 网络中断 | 低 | 已下载文件本地缓存；文献摘要可先依据队友的 refs_models_part1..4.md |
| 子代理产出不一致 | 中 | 每个任务有固定输出路径与验收标准；T6 独立复核 |
| 交叉论证与 Q4 口径不一致 | 中 | 统一以 `q2_selected_parameters.csv` 与 `q3_presp.csv` 为准 |

---

## 8. 进度与汇报

- 主控每 5 分钟向用户汇报一次：已完成 / 进行中 / 阻塞 / 下一步；
- 需要用户确认或提权的事项**立即**上报，不等待心跳；
- 子代理完成后，主控摘要其产出并更新本计划的状态表。

### 状态表（主控维护）

| 任务 | 状态 | 开始 | 完成 | 备注 |
|---|---|---|---|---|
| T0 环境 | ✅ 完成 | 2026-11-29 | 2026-11-29 | Anaconda Python 3.14.6；系统 3.15 缺 pandas 轮子 |
| T1 文献 | ✅ 完成 | 2026-11-29 | 2026-11-29 | `refs_digest.md` 57KB；10 篇主文献；6 个 PDF |
| T2 复现审计 | ✅ 完成 | 2026-11-29 | 2026-11-29 | 子代理 A；两处解释性错误 + 15 个新问题 |
| T3 补强分析 | ✅ 完成 | 2026-11-29 | 2026-11-29 | 子代理 B1；12 CSV + 5 图 + notes；全部自检通过 |
| T4 交叉论证 | ✅ 完成 | 2026-11-29 | 2026-11-29 | 子代理 B2；F/P/E 验证 9/9 通过；排序翻转；发现 Q2 bootstrap 不确定性 |
| T5 写作 | ✅ 完成 | 2026-11-29 | 2026-11-29 | 子代理 C；中文报告 10,991 字 + 英文完整版 16 页 + 紧凑版 12 页 |
| T6 验证 | ✅ 完成（R6 待 Q2） | 2026-11-29 | 2026-11-29 | 第 2 轮：G1–G7 / A1–A12 全 PASS；R1–R5、R7 PASS；仅 R6 等 Q2 修正 |
| T7 声学图 | ✅ 完成 | 2026-11-29 | 2026-11-29 | 子代理 B3；2 张 3x2 图 + 脉冲率估计（tv 与示例拍频差 0.3 Hz） |
| T11 发布 | ⏳ 检查点已推送 | 2026-11-29 | — | 分支 `ex1-q1-refinement` @ `79fda2c`；最终版待 Q2 修正后更新 |

---

## 9. 发布任务（T11，用户指令 2026-11-29）

**触发条件**：T6 独立验证通过（G1–G7 + A1–A12 无 FAIL）后自动执行。

**步骤：**

1. 从 `main` 新建分支：`ex1-q1-refinement`
2. 按 `ex1_work/.gitignore` 排除：
   - `research/downloads/`（第三方论文 PDF，版权）
   - `pdf/`（解密后的题目材料）
   - `.venv/`、`__pycache__/`、`audit/logs/`、`audit/code_copy/`、`**/render/`、`explore*.png`
3. 提交内容：
   - 计划与质量文件：`EX1_PLAN.md`、`QUALITY_GATES.md`、`ENV.md`
   - 文献：`research/refs_digest.md`、`research/refs.csv`
   - 审计：`audit/q1_audit.md`、`audit/repro_diff.md`
   - 补强分析：`analysis/*.csv`、`analysis/figures/*.pdf`、`analysis/scripts/*.py`、`analysis_notes.md`
   - 交叉论证：`crosswalk/*.csv`、`crosswalk/figures/*.pdf`、`crosswalk/scripts/*.py`、`crosswalk/notes.md`
   - 声学图：`figures/audio/*.pdf`、`*.csv`、`audio_notes.md`、`scripts/audio_figures.py`
   - 最终报告：`q1_final/EX1_REPORT.md`、`q1_final/03_q1_v2.tex`、`q1_final/*.pdf`
4. 提交信息：`EX1: award-level Q1 analysis (structural code, Fpeak mixture, beat hypothesis, DFA, crosswalk)`
5. `git push -u origin ex1-q1-refinement`
6. 向用户报告分支名、提交哈希、GitHub 分支链接

**红线：** 不在 `main` 上直接提交；不 `push -f`；不提交第三方 PDF 与原始数据副本。
