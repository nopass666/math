# 参考文献模型判读 — 第 4 批（n=64..83）

> 数据源：`out/tables/refs_slices/part4.csv`（摘要由 Crossref 抓取并截断到 700 字符；本批 14 条摘要为空）。
> 判读规则：优先看摘要；摘要为空或未点名模型时按标题/领域常识推断，置信度标低、证据写 `inferred from title`；不确定一律写「未明示（推测：…）」，不写成确定结论。
> 类型口径：`方法` = 本身是统计/计算方法的论文（软件包、模型比较）；`实证` = 野外/实验数据研究；`理论` = 数学/理论模型；`综述` = 综述或书章，没有自己的模型。
> 证据来源：`abstract` = 本批 CSV 摘要（可能截断）；`web` = 外部核实；`元论文` = 本地 `extract/meta_paper.txt`（这 83 条文献的源文献，Thiebault et al. 2026, Open Research Europe 6:343）的正文/参考文献/数据可用性声明。
> 外部核实 3 篇（未超上限）：n=64（MEPS 出版社摘要片段）、n=77（出版社/Google Scholar 摘要）、n=72（Dryad/Zenodo 数据集说明）。n=73 由本地元论文定位，未占外部额度。

| n | 文献 | 年份 | 类型 | 使用的模型/方法 | 证据 | 置信度 |
|---|---|---|---|---|---|---|
| 64 | Silverman | 2004 | 实证 | 船测样带（shipboard transects）的海鸟**物种共现格局分析**：以同种/异种邻居作为猎物位置线索，检验「最近邻（nearest neighbors）＝觅食线索」的信息传递假说；具体统计模型未点名 | web：MEPS 摘要片段（South Georgia 船测样带；"analyzed patterns of seabird species co-occurrence along shipboard transects"，并以 "conspecifics and heterospecifics as cues to prey location" 为验证目标）+ 元论文引用语境（用其他捕食者作线索） | 中 |
| 65 | Sørensen | 2020 | 实证 | 未明示（推测：水下声回放实验 + 行为响应统计；比例/时滞型响应，可能 GLMM 或非参数检验） | inferred from title（"react to underwater sounds" 需回放实验验证；摘要为空） | 低 |
| 66 | Sørensen | 2023 | 实证 | 未明示（推测：受控合作任务实验，人为噪声条件下合作成功率/潜伏期的混合效应模型（GLMM）） | inferred from title（"Anthropogenic noise impairs cooperation" 属实验性因果结论） | 低 |
| 67 | Sugiura | 2007 | 实证 | 声学变量测量（sound spectrograph，5 只雌性共 280 声）并按 **proximity（与群体距离）× activity（行为情境）** 做组间比较；具体检验未点名（推测 ANOVA/MANOVA 或非参数检验） | abstract（截断：设计完整，方法句被截断；"some of the acoustic variables differed by proximity but not by activity"） | 中 |
| 68 | Sutton | 2015 | 实证 | 未明示（推测：按猎物类型分层的群/独觅食收益比较，GLM/GLMM 或非参数检验） | inferred from title（"Benefits of Group Foraging Depend on Prey Type"）+ 元论文引用语境（小企鹅群体收益不明显） | 低 |
| 69 | Takahashi | 2004 | 实证 | 动物携带相机（penguin-mounted cameras）水下视频记录 + 群体行为描述统计；未见统计模型（Proc B 增刊短文） | inferred from title（"cameras glimpse underwater group behaviour"）+ 元论文引用语境（群体摄食、潜水同步） | 低 |
| 70 | Templeton | 1995 | 实证 | 未明示（推测：椋鸟群觅食实验，检验「公共信息（public information）」是否被用于斑块评估；斑块利用/放弃密度类组间比较） | inferred from title（"evidence for the use of public information" 为实验验证） | 低 |
| 71 | Thiebault 2019a（水下发声） | 2019 | 实证 | 水下声学记录 + 声学参数测量（时间/频率域）与描述/比较统计；具体模型未点名 | abstract（截断：明示 "First evidence of underwater vocalisations in hunting penguins" 的设计） | 中 |
| 72 | Thiebault 2019b（海面声库） | 2019 | 实证 | **随机森林（random forest）**判别不同行为情境下的叫声；个体编码潜力指数 **PIC** 逐声学变量评估 + 多变量判别分析（原文表述 "similar multivariate analysis"，未点名 DFA） | web：Dryad/Zenodo 数据集说明（"discrimination among calls from different contexts was tested using the random forest algorithm"；PIC；multivariate analysis）+ abstract（1348 声/18 只鸟/1718 次记录） | 高 |
| 73 | Thiebault（Zenodo 数据仓库）※ | 2026 | 数据仓库（非论文，不计入四类） | 原始数据与代码仓库：11 个数据文件（海面叫声声学测量、回放实验、3 类叫声×3 种度量的信号退化相关数据）+ 2 个 R 分析脚本（回放实验统计、信号退化统计）；对应元论文的**贝叶斯多层模型（hurdle/负二项/二项）+ loo 模型比较** | 元论文参考文献第 73 条 + 数据可用性声明（本地 `extract/meta_paper.txt`）："African penguins sea-surface vocalisations and playback experiment at sea"，DOI 10.5281/zenodo.21376648 → Zenodo；CSV 原行为 `FETCH_FAILED` | 高（身份定位）/中（脚本内容） |
| 74 | Thiebault | 2014 | 实证 | 未明示（推测：现场观测「反应距离（reaction distances）」与捕食者聚集的觅食后果，线性/GLM 类模型） | inferred from title | 低 |
| 75 | Thiebault | 2016 | 实证 | 水下影像直接测量个体摄食成功率，分析连续捕食者攻击的影响；具体模型未点名（推测 GLMM，二项/泊松响应） | abstract（截断："underwater film footage… directly measured the in situ feeding success"；模型句被截断） | 中 |
| 76 | Tremblay | 1999 | 实证 | 未明示（推测：潜水记录仪数据 + 潜水同步性（diving synchrony）统计与描述比较） | inferred from title + 元论文引用语境（"synchronising dives"） | 低 |
| 77 | Turner | 1986 | 理论 | **ESS（演化稳定策略）模型**：把「躲避（attack avoidance：群体增大→受攻击概率下降）」与「稀释（dilution：个体命中概率≈1/N）」两种反捕食收益合并，推导群大小与个体被捕食风险的关系，即 attack abatement（攻击消减）模型 | web：出版社/Google Scholar 摘要（"An evolutionarily-stable-strategy model for the antipredator advantages of group living in animals…"）+ 标题 + 元论文引用语境（dilution effect） | 高 |
| 78 | Vehtari | 2017 | 方法 | **PSIS-LOO**（Pareto 平滑重要性抽样的留一交叉验证）+ **WAIC** 的实用贝叶斯模型比较/评估框架：以重要性抽样高效计算 LOO，用 **Pareto k̂** 诊断逐点权重是否可靠（k̂ 过大时 LOO 不可信），逐点样本外预测精度比较模型；配套 **loo** R 包 | 标题明示 LOO-CV 与 WAIC；PSIS/Pareto-k̂ 为该文核心贡献（方法学常识；元论文 line 329 用其 loo 包做先验选择） | 高 |
| 79 | Weimerskirch | 2003 | 实证 | 未明示（推测：飞行记录仪（GPS/气压高度）数据的飞行性能分析与描述统计；Nature 短报告） | inferred from title（"Frigatebirds ride high on thermals"） | 低 |
| 80 | Wickham | 2016 | 方法 | **图形的语法（Grammar of Graphics）的 R 实现**：图层式绘图模型 data → aesthetic mapping → geom → stat → position → scale → coord → facet/theme；用于可视化与探索性分析，**不含统计推断模型**（载体为 Springer《Use R!》专著/书章） | 题名 "ggplot2" + 出版信息（Use R! 丛书，Springer 2016）；摘要为空，非摘要证据 | 中 |
| 81 | Wilson | 1986 | 实证 | 描述性观察：按群大小分组的潜水同步性（<12 只恒同步、>17 只恒不同步）与海面群大小上限；摘要未点名统计检验 | abstract（完整，但无方法名） | 中 |
| 82 | Wittenberger | 1985 | 综述 | 无自有单一模型：系统评述「殖民性（coloniality）」的适应性解释（天敌稀释/躲避、觅食信息传递等），并提出 **「觅食网络（foraging network）」概念框架**；是否含解析模型需查原书 | 元论文参考文献条目（Avian Biology, Academic Press, 1985, 1–78 = 78 页书章）+ 元论文引用语境（"foraging network (first suggested by Wittenberger and Hunt, 1985)"）；无摘要 | 中 |
| 83 | Wright | 2011 | 实证 | 海上现场实验：DMS（二甲基硫醚）诱饵 vs 对照，观测企鹅的接近/聚集响应；具体统计检验未点名 | abstract（截断于 "We confirm…"，明示实验设计） | 中 |

※ n=73 在 part4.csv 中为 `FETCH_FAILED`（无作者/年份/题名），经 DOI 10.5281/zenodo.21376648 与元论文参考文献第 73 条定位为 Thiebault et al. 2026 的 Zenodo 数据/代码仓库，即 Q1/Q3 所用原始数据的来源，**非研究论文**。

## 本批小结

- **类型分布**：实证 15（64、65、66、67、68、69、70、71、72、74、75、76、79、81、83）；理论 1（77）；方法 2（78、80）；综述/书章 1（82）；数据/代码仓库 1（73，不计入四类）。
- **出现的方法家族**：
  1. **机器学习/判别分类（确证）**：随机森林（n=72）；PIC + 多变量判别分析（n=72）——本批**唯一**明确使用现代分类器的实证文献。
  2. **贝叶斯模型评估/比较（确证）**：PSIS-LOO + WAIC + Pareto k̂ 诊断 + loo 包（n=78）。
  3. **数据可视化语法（确证）**：ggplot2 图层语法（n=80）。
  4. **理论/ESS 模型（确证）**：attack abatement 的演化稳定策略模型，躲避×稀释（n=77）。
  5. **行为实验/野外观测（本批实证主体）**：船测样带共现分析（64）、水下/水面声回放实验（65、83，66 为噪声-合作实验）、动物携带相机（69）、水下影像（75）、潜水同步观察（76、81）、群觅食实验（70）、反应距离观测（74）、水下/海面声学记录（71、72）。
  6. **统计模型明示率极低**：15 篇实证中仅 n=72 点名了统计模型（随机森林）；其余 14 篇（其中 5 篇有摘要：67、71、75、81、83）在可得文本中均未给出模型名，只能作「生态学应用先例」，不能用来提炼统计方法谱系（与第 3 批结论一致）。
- **与本项目 Q1（三分类器对比）相关的方法**：
  - **n=72 Thiebault 2019b 最直接**：同为「海鸟叫声 → 声学变量 → 判别/分类」研究范式（对象是开普塘鹅 *Morus capensis*，**不是**非洲企鹅），用**随机森林**判别不同行为情境的叫声，并以**多变量判别分析**作对照——正好对应 Q1「RF vs LDA」的分类器对比；其 PIC（个体编码潜力）逐变量筛选思路可类比 Q1 的 RF 重要性/FDR 双重筛选。
  - **n=78 Vehtari 2017**：PSIS-LOO/WAIC 是 Q1 采用 **LOOCV** 评估分类器与小样本模型比较的方法学依据（LOO 思想直接对应；注意区分：Vehtari 是贝叶斯后验预测 LOO，Q1 是分类准确率的 LOOCV，引用时表述要准确）。Pareto k̂ 亦可作「哪些样本对 LOOCV 结果影响过大」的检查工具。
  - **n=80 Wickham 2016**：ggplot2 是 Q1 图 F2（8 指标×3 类分布）与 F3（准确率柱状图 + 混淆矩阵）的实现工具；提醒：图中必须为英文标签（团队硬规则：图内不能有中文）。
  - **n=67 Sugiura 2007**：声学变量随 proximity/activity 的组间比较，是 Q1「影响因素」分析的类比先例（非分类器方法）。
  - **n=77、n=82**：只提供「群体保护/信息功能」的理论与假说背景（可用于 Q1 讨论与 Q4 解释），与分类器方法无关。
- **方法论文献提供了什么**：
  - **n=78 Vehtari 2017**：提供了「如何可靠地估计逐点样本外预测精度并据此选模型」的完整实用流程——① 用 PSIS 平滑重要性权重使 LOO 可算且稳定；② 用 Pareto k̂ 逐点诊断近似是否可靠（k̂ 大 → 该点 LOO 估计不可信）；③ 与 WAIC 对比，指出 WAIC 在大权重/截断重要性抽样下失效；④ 给出 loo R 包实现。对项目：Q1 的 LOOCV 与小样本模型/先验选择有直接方法学出处；Q3（元论文用 loo 选先验）是同一工具链。
  - **n=80 Wickham 2016**：不是统计推断方法，而是**数据可视化语法**——把图形拆成 data、aesthetic mapping、geom、stat、scale、coord、facet、theme 等可组合图层（Wilkinson《Grammar of Graphics》的 R 实现）。对项目：统一绘图管线、复现 F2/F3 等图，保证图表一致性与可复现性；不提供分类/建模方法。
- **备注**：
  - **摘要可得性是本批最大限制**：20 行中 14 行摘要为空（64、65、66、68、69、70、73、74、76、77、78、79、80、82），有摘要的 6 行中 5 行被 700 字符上限截断（67、71、72、75、83），仅 81（664 字符）接近完整。因此大量条目只能写「未明示（推测：…）」，置信度低/中；引用前须核对原文（与第 2、3 批同一问题）。
  - **n=73 需在汇总时特殊处理**：它是数据/代码仓库（Zenodo），不是论文；若按四类硬归只能作「实证配套数据/代码」。建议在参考文献表中作 **数据引用（data citation）** 单列，并注明仓库含回放实验与信号退化分析的 R 脚本。
  - **n=80 的类型口径**：载体是 Springer《Use R!》专著（书），内容为方法专著；本表按「纯方法文献」记 `方法`。若队内把「书章」统一归 `综述`，汇总时需单列「方法（软件/书章）」，避免与「统计方法论文」混算。
  - **n=82 的类型修正**：是 78 页书章（Avian Biology, Academic Press, 1985, 1–78），性质为**综述/概念框架**而非单篇解析模型论文；「觅食网络」概念由该章首次提出（元论文语）。它「建的是什么模型」的准确回答是：**没有提出单一新数学模型，而是整合并评估殖民性适应假说（稀释、躲避、信息中心、觅食效率）并提出觅食网络框架**；若论文正文需要引用其「模型」，须查原书确认是否含定量推导（本批未核，故置信度中）。
  - **n=77 的修正**：确证为 **ESS 模型**（演化稳定策略），攻击消减 = 躲避收益 × 稀释收益的组合；不要写成「纯概念」。可引作 Q3/Q4 中「群体规模→个体风险」的理论依据。
  - 外部核实仅 3 篇（n=64、n=77、n=72），未超上限；n=73 用本地元论文定位。其余条目证据停留在本地 CSV 摘要或标题推断。
  - **跨批提示**：本批与第 3 批一致——生态学实证文献几乎不提供可复用的统计模型细节；Q1 的 RF/LDA 对比、LOOCV 评估、ggplot2 作图的方法学出处应主要引 **n=72、n=78、n=80**，以及第 1 批的 **Bürkner 2021（brms）**。
