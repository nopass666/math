# 参考文献模型判读 — 第 2 批（n=22..42）

判读规则：摘要优先；摘要为空或未提方法时按标题/领域常识推断，置信度一律标「低」，证据注明 `inferred from title`；摘要被截断且未覆盖方法段的条目，方法细节写「未明示（推测：XXX）」并给中/低置信度。

| n | 文献 | 年份 | 研究类型 | 使用的模型/方法 | 证据 | 置信度 |
|---|---|---|---|---|---|---|
| 22 | Erbe 2016 | 2016 | 综述 | 无自有模型（海洋哺乳动物通信掩蔽的综述与研究策略） | abstract 为空；inferred from title（标题明示 "A review and research strategy"） | 低 |
| 23 | Evans 1999 | 1999 | 实证 | 未明示（推测：食物叫声回放实验 + 行为响应统计，可能为非参数检验） | inferred from title（"functionally referential" 需回放/行为实验验证） | 低 |
| 24 | Favaro 2015 | 2015 | 实证 | 判别函数分析（逐步 + 交叉验证 DFA）+ 个体编码潜力指数 PIC；31 个频谱/时域声学参数 | abstract（明示 "stepwise cross-validated discriminant function analysis (DFA)"、PIC） | 高 |
| 25 | Favaro 2014 | 2014 | 实证 | 主成分分析（PCA）→ 判别函数分析（DFA），用于叫声类型的统计验证与分类 | web 检索摘要（明示 "principal component analysis, followed by signal classification with a discriminant function analysis"）；本地摘要为空 | 高 |
| 26 | Favaro 2023 | 2023 | 理论 | 声道三维几何建模 + 声学响应模拟（20 具标本生成虚拟声道群体，预测前 4 个共振峰中心频率） | abstract（明示 "modelled the geometry ... virtual vocal tracts ... estimated the acoustic response"） | 高 |
| 27 | GAUNT 1973 | 1973 | 理论 | 鸣管发声机制模型（syringeal mechanism 的生物物理/力学建模） | inferred from title（"Models of Syringeal Mechanisms"） | 低 |
| 28 | Giese 1999 | 1999 | 实证 | 未明示（推测：直升机干扰下企鹅幼鸟的行为/生理响应实验 + 组间比较统计） | inferred from title | 低 |
| 29 | Giraldeau 2021 | 2021 | 综述 | 无自有模型（《行为生态学》教科书第 6 章「社会取食」书章，概念综述） | inferred from title（Chapitre 6 + 教科书 Écologie comportementale） | 低 |
| 30 | Grünbaum 2003 | 2003 | 理论 | 觅食探测模型（直接探测 vs 局部增强 local enhancement）+ 模型应用于黑眉信天翁现场数据，Allee 型密度依赖分析 | web 检索摘要（明示 "We developed a model of direct detection and local enhancement ... Application of the model to Black-browed Albatrosses"） | 高 |
| 31 | Hadden 2022 | 2022 | 实证 | 未明示（推测：三种企鹅眼球尺寸的比较形态测量 + 组间差异检验） | inferred from title | 低 |
| 32 | Hadden 2023 | 2023 | 综述 | 无自有模型（企鹅视觉系统综述） | abstract（"we provide a structured overview"） | 高 |
| 33 | （抓取失败） | — | 无法判读 | 元数据抓取失败（FETCH_FAILED，DOI 10.2307/3676427），无法判读 | 无摘要、无作者/标题 | 无法判断 |
| 34 | Hansen 2023 | 2023 | 综述 | 无自有模型（脊椎动物群体狩猎机制综述；讨论遥感/高时空分辨率追踪手段） | abstract（整合性论述，结果前截断）+ 期刊 Biological Reviews 为综述刊 | 中 |
| 35 | Harris 2023 | 2023 | 实证 | 未明示（推测：企鹅觅食/潜水追踪数据的混合模型或 GAM 类分析） | inferred from title | 低 |
| 36 | Hinke 2021 | 2021 | 实证 | 动物携带视频 + 深度记录仪观测；同步潜水与同时段捕获率的比较（描述性/配对比较，具体检验未明示） | abstract（明示仪器与观测设计；摘要结果前截断） | 中 |
| 37 | （抓取失败） | — | 无法判读 | 元数据抓取失败（FETCH_FAILED，DOI 10.2307/4086112），无法判读 | 无摘要、无作者/标题 | 无法判断 |
| 38 | Iasiello 2023 | 2023 | 实证 | 施工噪声回放实验（experimental playback）；行为（警戒/应激）与生理（心率）响应；统计模型未明示（推测：GLMM/重复测量或非参数检验） | abstract（明示实验设计）+ 检索摘要；统计方法段被截断 | 中 |
| 39 | Janik 2000 | 2000 | 实证 | 未明示（推测：野生海豚 bray 叫声声学分析 + 觅食行为观测关联） | inferred from title | 低 |
| 40 | KONDO 2009 | 2009 | 综述 | 无自有模型（接触叫声的信息与功能综述） | abstract（"In this review"） | 高 |
| 41 | Krause 2002 | 2002 | 综述 | 无自有模型（群居行为的概念框架专著） | abstract（"This book ... conceptual framework"） | 高 |
| 42 | Malakoff 2010 | 2010 | 综述 | 无自有模型（Science 新闻特写/评论，报道船舶噪声问题） | abstract（新闻短讯）；非研究论文 | 高 |

## 本批小结

- **类型分布**：综述/书章/新闻 7 篇（22、29、32、34、40、41、42）；实证 9 篇（23、24、25、28、31、35、36、38、39）；理论 3 篇（26、27、30）；方法 0 篇；无法判读 2 篇（33、37）。
- **出现的方法家族**：
  1. 监督分类/判别分析：PCA → DFA（25）、stepwise cross-validated DFA（24）——生态声学最经典的「降维 + 判别」管线；
  2. 个体编码指数与特征筛选：PIC ≥ 1.1 阈值筛选（24）、PCA 降维（25）；
  3. 计算声学建模：声道几何建模 + 声学响应/共振峰预测（26）；
  4. 生物物理/机制模型：鸣管发声机制模型（27）；
  5. 行为生态学模型：直接探测 vs 局部增强觅食模型 + Allee 型密度依赖（30）；
  6. 实验/观测统计：回放实验（23、38）、干扰实验（28）、比较形态测量（31）、追踪/潜水/视频记录（35、36）、声学 + 行为观察（39）；
  7. 其余为无模型的综述/书章/新闻（22、29、32、34、40、41、42）。
- **与本项目 Q1（三分类器对比）相关的方法**：
  - **n=24 的逐步交叉验证 DFA 与 n=25 的 PCA→DFA** 是 Q1 中 LDA 分类器在文献上的直接对应与前身；交叉验证 DFA 也支持 Q1 采用 LOOCV 的合理性；
  - **n=24 的 PIC（个体编码潜力）与 31 个声学参数** 对应 Q1 的特征筛选思路（PIC 阈值 ≈ RF 重要性 / FDR 双重筛选的文献先例）；
  - **n=25 的 PCA** 是 Q1 特征降维的可选替代方案（本批唯一出现 PCA 的文献）；
  - **n=26 的 source-filter / 共振峰（formant）** 与 Q1 的 Fpeak、F02 等特征解释相关，但不涉及分类器；
  - **n=27 的鸣管机制模型** 只作发声机制背景，不涉及分类；
  - 本批未见随机森林、SVM、GLMM 等方法的直接先例；Q1 所用 RF 在本批无对应文献。
- **备注（无法解析/低可信条目）**：
  - **n=33、n=37** 元数据抓取失败（DOI 分别为 10.2307/3676427、10.2307/4086112），作者/标题/年份均缺失，无法判读，建议补抓后再定；
  - 空摘要条目（22、23、27、28、29、31、35、39）按规则统一标「低」置信度——包括标题已明示 "A review" 的 n=22；
  - 摘要被截断在结果段之前（26、32、34、36、38），方法学细节有缺失，故 36、38 的方法只能给「推测」；
  - **n=42** 为 Science 新闻特写，无研究模型，按「综述」类归档；
  - 在线检索仅用 3 篇（Favaro 2014、Grünbaum 2003、Iasiello 2023），未超上限。
