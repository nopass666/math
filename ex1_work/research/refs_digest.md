# Q1 参考文献 digest（EX1 / 2026 APMCM C Problem 1）

> 生成日期：2026-11-29
> 范围：非洲企鹅（*Spheniscus demersus*）海面叫声的三类结构（flat / modulated / two-voice）、声学量定义、DFA/分类方法、缺失结构、叫声功能与传播稳健性。
> 取证规则：每条定量结论都给出页码/章节/图表 locator；只拿到摘要的条目单独标注；未获取全文的条目不写“方法细节”，只写摘要能支持的内容。
> 证据强度：**[A]** 全文 PDF；**[B]** 全文 HTML；**[C]** 仅摘要/元数据；**[D]** 未获取全文（付费墙/反爬）。
> 选文依据：队友 `2026APMCM_C_Q1Q3/data_derived/refs_models_part1.md`–`part4.md` 的 86 条参考文献判读 + 元论文参考文献表；优先 Favaro 2014/2015、Osiecka 2023、Thiebault 2019b、McInnes 2020。

---

## 0. 数据源与元论文 provenance

### 0.1 Zenodo record 21376649

| 字段 | 值 |
|---|---|
| Title | African penguins sea-surface vocalisations and playback experiment at sea. |
| Author | Thiebault, Andréa (ORCID 0000-0001-9585-1083) |
| Publication date | 2026-07-15 |
| DOI | 10.5281/zenodo.21376649 |
| Resource type | Dataset |
| License | CC BY 4.0 |
| Related publication | 记录页正文写明：“Article currently awaiting peer-review in Open Research Europe: https://doi.org/10.12688/openreseurope.24618.1”。API 的 `related_identifiers` 为空，因此该关系来自 Zenodo 记录页 HTML，而不是 API 字段。 |
| 备注 | 元论文 Data availability 把 **underlying data** 指向 `10.5281/zenodo.21376648`、把 **extended data** 指向 `10.5281/zenodo.21376649`（meta p.16–17）。实际抓取 21376648 时其 DOI 解析回 21376649，两者文件集合完全相同（各 20 个，键名无差异）；本 digest 以 21376649 的 API 文件清单为准。 |

**对 Q1 的意义**：`Data01_AfricanPenguins_seasurface_calls_acoustics.csv`（7,743 B）就是元论文 Table 2 的逐叫声测量表，也是 EX1 Q1 的原始数据来源。引用数据时应同时引 Zenodo DOI 与元论文。

### 0.1b 检索与取回说明（透明度）

- **Unpaywall API 未使用**：本机 DNS 无法解析 `api.unpaywall.org`（`curl: (6) Could not resolve host`）。改用 **OpenAlex**（`best_oa_location` / `locations`）、**Semantic Scholar**（`openAccessPdf`）、**Crossref**（`link`）和 **PMC/Europe PMC** 交叉核对 OA 状态。
- **没有绕过任何付费墙或反爬**：PMC 的 proof-of-work 挑战、Wiley 的 403、HAL 的 Anubis bot challenge、Royal Society 的 403 均按失败记录，不尝试破解、不使用影子图书馆。HAL 页面用 WebFetch 也被域名安全策略拒绝。
- **实际取回**：6 个合法 OA PDF（meta、Favaro 2014、Favaro 2015、Osiecka 2023、Pichegru 2013、Thiebault 2019a）；Favaro 2023 取 PMC HTML 全文（无 PDF）；Thiebault 2019b、McInnes 2020、Aubin 2000 仅摘要；Kondo 2009、Marler 2004、Aubin & Jouventin 2002、Sugiura 2007 付费墙未取回。

| 状态 | 数量 | keys |
|---|---|---|
| retrieved_pdf | 6 | thiebault2026, favaro2014, favaro2015, osiecka2023, pichegru2013, thiebault2019a |
| retrieved_html | 1 | favaro2023 |
| abstract_only | 3 | thiebault2019b, mcinnes2020, aubin2000 |
| not_retrieved | 4 | kondo2009, marler2004, aubin2002, sugiura2007 |
| metadata_only | 1 | zenodo_dataset |

### 0.2 文件清单（Zenodo 21376649，20 个文件）

| # | File | Size | Download |
|---|---|---|---|
| 1 | `Data11_correlation1m_twovoice_call_envelope.csv` | 11.7 KB | [download](https://zenodo.org/records/21376649/files/Data11_correlation1m_twovoice_call_envelope.csv?download=1) |
| 2 | `Supplementary5_Audio_recordings_of_African_penguins’_sea-surfacecalls_modulated.wav` | 24.5 KB | [download](https://zenodo.org/records/21376649/files/Supplementary5_Audio_recordings_of_African_penguins%E2%80%99_sea-surfacecalls_modulated.wav?download=1) |
| 3 | `Supplementary5_Audio_recordings_of_African_penguins’_sea-surfacecalls_two-voice.wav` | 24.3 KB | [download](https://zenodo.org/records/21376649/files/Supplementary5_Audio_recordings_of_African_penguins%E2%80%99_sea-surfacecalls_two-voice.wav?download=1) |
| 4 | `Code1_AfricanPenguins_playbacks_analyses.R` | 34.1 KB | [download](https://zenodo.org/records/21376649/files/Code1_AfricanPenguins_playbacks_analyses.R?download=1) |
| 5 | `Code2_AfricanPenguins_signal_degradation.R` | 21.1 KB | [download](https://zenodo.org/records/21376649/files/Code2_AfricanPenguins_signal_degradation.R?download=1) |
| 6 | `Data01_AfricanPenguins_seasurface_calls_acoustics.csv` | 7.6 KB | [download](https://zenodo.org/records/21376649/files/Data01_AfricanPenguins_seasurface_calls_acoustics.csv?download=1) |
| 7 | `Data03_correlation1m_flat_call_spectrogram.csv` | 12.0 KB | [download](https://zenodo.org/records/21376649/files/Data03_correlation1m_flat_call_spectrogram.csv?download=1) |
| 8 | `Data04_correlation1m_modulated_call_spectrogram.csv` | 12.2 KB | [download](https://zenodo.org/records/21376649/files/Data04_correlation1m_modulated_call_spectrogram.csv?download=1) |
| 9 | `Supplementary2_Video_recordings_of_a_playback_experiment.mp4` | 59.6 MB | [download](https://zenodo.org/records/21376649/files/Supplementary2_Video_recordings_of_a_playback_experiment.mp4?download=1) |
| 10 | `Data08_correlation1m_twovoice_call_amplitude_spectrum.csv` | 11.7 KB | [download](https://zenodo.org/records/21376649/files/Data08_correlation1m_twovoice_call_amplitude_spectrum.csv?download=1) |
| 11 | `Data09_correlation1m_flat_call_envelope.csv` | 12.0 KB | [download](https://zenodo.org/records/21376649/files/Data09_correlation1m_flat_call_envelope.csv?download=1) |
| 12 | `Data10_correlation1m_modulated_call_envelope.csv` | 12.2 KB | [download](https://zenodo.org/records/21376649/files/Data10_correlation1m_modulated_call_envelope.csv?download=1) |
| 13 | `Supplementary1_Distribution_of_African_penguin_group_sizes.pdf` | 40.3 KB | [download](https://zenodo.org/records/21376649/files/Supplementary1_Distribution_of_African_penguin_group_sizes.pdf?download=1) |
| 14 | `Data05_correlation1m_twovoice_call_spectrogram.csv` | 11.7 KB | [download](https://zenodo.org/records/21376649/files/Data05_correlation1m_twovoice_call_spectrogram.csv?download=1) |
| 15 | `Data06_correlation1m_flat_call_amplitude_spectrum.csv` | 12.0 KB | [download](https://zenodo.org/records/21376649/files/Data06_correlation1m_flat_call_amplitude_spectrum.csv?download=1) |
| 16 | `Data07_correlation1m_modulated_call_amplitude_spectrum.csv` | 12.2 KB | [download](https://zenodo.org/records/21376649/files/Data07_correlation1m_modulated_call_amplitude_spectrum.csv?download=1) |
| 17 | `Supplementary3_Modelling_analyses_on_playback_experiments.pdf` | 495.5 KB | [download](https://zenodo.org/records/21376649/files/Supplementary3_Modelling_analyses_on_playback_experiments.pdf?download=1) |
| 18 | `Supplementary4_Signaldegradationestimation.pdf` | 123.9 KB | [download](https://zenodo.org/records/21376649/files/Supplementary4_Signaldegradationestimation.pdf?download=1) |
| 19 | `Supplementary5_Audio_recordings_of_African_penguins’_sea-surfacecalls_flat.wav` | 29.4 KB | [download](https://zenodo.org/records/21376649/files/Supplementary5_Audio_recordings_of_African_penguins%E2%80%99_sea-surfacecalls_flat.wav?download=1) |
| 20 | `Data02_AfricanPenguins_playbacks_data.csv` | 28.2 KB | [download](https://zenodo.org/records/21376649/files/Data02_AfricanPenguins_playbacks_data.csv?download=1) |

### 0.3 元论文（“original reference paper”）

**Thiebault A, Huetz C, Aubin T, Pichegru L, Carpenter-Kling T, McInnes A, Charrier I. 2026. Contact and recruit – the importance of acoustic communication in the foraging strategy of a flightless seabird. Open Research Europe 6:343. DOI: 10.12688/openreseurope.24618.1.** Version 1; peer review: awaiting peer review. CC BY 4.0.

- 本地 PDF：`ex1_work/research/downloads/thiebault2026_meta/paper.pdf`（1,338,977 B，19 页；来源为 Crossref `link` 给出的 ORE PDF `https://ore.eu/ore/article/download/1538/version/2510/5017`，不是 Zenodo 文件，因为 Zenodo 记录没有论文 PDF）。
- 状态：**[A] retrieved_pdf**；但**尚未同行评审**，引用时必须写 “version 1; peer review: awaiting peer review”，不能当作已定稿事实。
- **确认**：Crossref 元数据与 Zenodo 页面一致——7 位作者、first published 2026-09-10、Open Research Europe、CC BY 4.0；Zenodo 页面明确给出同一 DOI `10.12688/openreseurope.24618.1`。
- 为什么是 Q1 的核心：它把海面叫声明确分成 flat / modulated / two-voice 三类，给出逐项声学定义与 108 条叫声的 Table 2，报告三类在回放中的 contact（vocal response）与 recruitment（approach）差异，并给出 4–256 m 的信号退化曲线。Q1 的描述统计、分类标签、缺失结构、功能解释和 Q2/Q3 交叉论证都可以直接对齐这篇。

---

## 1. 元论文：Thiebault et al. 2026（Q1 主参照）**[A]**

### 1.1 可复用方法（Methods, p.4；Results, p.7–8；Degradation, p.6–7, p.13）

- **录音与预处理**：海面机会录音，Sennheiser MKH70（50–20,000 Hz）+ Zoom H4N Pro / Marantz PMD 671，采样 22.05 kHz；分析前重采样到 **12 kHz**，**170 Hz 高通**去背景噪声（p.4）。
- **只选高质量叫声**：要求与浪声、其他叫声无重叠（p.4）。这一点对 Q1 的“缺失机制”很关键：缺失既可能是结构性的（F02 不存在、无 AM），也可能是信号质量导致的。
- **测量软件**：Avisoft-SASLab Pro 5.3.01（p.4）。
- **8 个核心声学量**（p.4）：
  - **Duration (s)**：在 oscillogram 上测。
  - **F01 / F02 (Hz)**：基频，用 harmonic cursor 手工测；F02 只在 two-voice 中测量。
  - **Fpeak (Hz)**：最大振幅频率（dominant frequency），软件自动测。
  - **Q25 / Q50 / Q75 (Hz)**：能量分布的第一/第二/第三四分位，在 **180–3,000 Hz** 的平均振幅谱上自动测。
  - **Pulse rate (Hz)**：幅度调制率（AM rate），用 Pulse Train Analysis 测；只对显示 beats 的叫声测量。
- **统计**：先 Shapiro–Wilk 检验正态性；因并非全部正态，统一用非参数检验：**Kruskal–Wallis rank sum test**，显著后做 **post-hoc pairwise Wilcoxon rank sum test**（p.4）。这正是 Q1 R5 要求的“≥2 种非参数检验”的领域标准写法。
- **信号退化**：把三类叫声从 1 m 广播到 256 m（1, 4, 8, 16, 32, 64, 128, 256 m），用 Avisoft correlator 对 1 m 参考谱做 pairwise correlation；每个结构在每个距离做 10×10 repetitions×3 examples = **300 次相关测量**，再用 **Generalised Additive Model (GAM)** 拟合退化曲线（p.6–7；Figure 5 caption p.13）。
- **回放设计**：每个 track 是同一叫声重复 3 次，间隔随机 1.8–3.5 s，总长 7–10 s；flat 9 tracks、modulated 7 tracks、two-voice 10 tracks；control 为浪声；82–86 dB SPL at 1 m（p.4–5）。每个群体做 call + control 两次，随机顺序；组间距离 >300 m / 时间 >5 min，避免伪重复（p.5）。

### 1.2 样本与描述统计（Results, p.7–8；Table 2, p.8）

- **108 条海面叫声**：flat **N=44**、modulated **N=40**、two-voice **N=24**（Table 2 表头 “N 44 40 24”，p.8）。
- 总体：**duration 0.39 ± 0.09 s（N=108）**；大部分能量在 **220–1,400 Hz**（p.7）。
- **Table 2（p.8）逐项值**（mean ± SD [min–max]；原文 pypdf 把 ± 渲染成 `/C6`，表注明确为 mean ± SD）：

| 变量 | Flat (N=44) | Modulated (N=40) | Two-voice (N=24) | Kruskal–Wallis | Post-hoc Wilcoxon |
|---|---|---|---|---|---|
| Duration (s) | 0.37 ± 0.09 [0.19–0.53] | 0.40 ± 0.08 [0.18–0.58] | 0.41 ± 0.12 [0.21–0.65] | NS | — |
| F01 (Hz) | 289 ± 27 [237–334] | 284 ± 22 [221–324] | 271 ± 18 [225–309] | p < 0.05 | TV ≠ Mod p < 0.05；TV ≠ Flat p < 0.05 |
| F02 (Hz) | —（未定义：该结构无第二 voice） | —（未定义：该结构无第二 voice） | 304 ± 18 [259–330] | 单组，未检验 | — |
| Fpeak (Hz) | 869 ± 206 [231–1253] | 667 ± 316 [238–1271] | 676 ± 321 [205–1215] | p < 0.01 | Flat ≠ Mod p < 0.01；Flat ≠ TV p < 0.05 |
| Q25 (Hz) | 557 ± 150 [336–870] | 531 ± 127 [333–843] | 511 ± 141 [322–909] | NS | — |
| Q50 (Hz) | 889 ± 103 [533–1107] | 866 ± 70 [738–1086] | 846 ± 79 [656–1013] | p < 0.05 | Flat ≠ TV p = 0.079（原文如此；未过 0.05，Q50 只能算 marginal [uncertain]） |
| Q75 (Hz) | 1089 ± 126 [834–1318] | 1089 ± 85 [927–1274] | 1075 ± 92 [925–1299] | NS | — |
| Pulse rate (Hz) | —（无 AM） | N=34；29 ± 12 [7–53] | N=20；33 ± 9 [18–60] | NS | — |

**读法（Q1 最重要的一条）**：三类之间几乎所有的“连续量”都不显著（duration、Q25、Q75、pulse rate 全部 NS；F01 只有 TV 与另两类不同；Fpeak 只有 flat 与另两类不同；Q50 的 post-hoc 还是 p=0.079）。真正把三类分开的是**结构性的有/无**：F02 只有 two-voice 有，pulse rate 只有 modulated/two-voice 有。这与 EX1 现有 Q1 的结论（连续量最好 52.8%，加 `has_F02`+`has_pulse` 后 94.4%）完全同向。

**与 EX1 现有 Q1 的对照**：`2026APMCM_C_Q1Q3/data_derived/q1_tests.csv` 的 KW-FDR 结果为 F01 p=0.031、Fpeak p=0.013、Q50 p=0.080、duration/Q25/Q75 NS；两两 MWU 中 flat vs mod 的 Fpeak δ=0.41、p_FDR=0.024。这与 meta Table 2 的显著性模式一致：连续量只有 F01/Fpeak 稳健，Q50 marginal，其余 NS。`2026APMCM_C_Q1Q3/data_derived/q1_clf_bench_v2.csv` 的 S1 52.8% vs S2 94.4% 也支持“结构 flags 是主信号”。

- **谐波能量分布**（p.8）：flat 有 **70%** 的叫声最大能量在第三谐波（N=44）；modulated 为 **58%**（N=40），其中 **37%** 在第一谐波；two-voice 为 **59%**（N=24），其中 **33%** 在第一谐波。这解释了为什么 flat 的 Fpeak 均值更高（869 Hz vs 667/676 Hz）：flat 更“系统性地”落在第三谐波。
- **F02 只在 two-voice 中报告**：304 ± 18 Hz（[259–330]），Table 2 p.8。**不要**把 flat/mod 的 F02 当缺失值插补；这是“结构上不存在”。
- **Pulse rate 的有效 N 小于组 N**：modulated 只有 34/40、two-voice 只有 20/24 可测到 AM（Table 2 p.8）。因此 PulseRate 的缺失也有两层：flat 是结构缺失；mod/tv 是“有 AM 但可测性”缺失。

### 1.3 回放结果（Q1 功能解释 + Q3 交叉）

- **总体**：call playback 有反应 **90/139（65%）**，control **18/139（13%）**（Results, p.8）。
- **Heads up 概率**（Bayesian hurdle 模型）：control **9%**；flat **44%**；modulated **46%**；two-voice **33%**（p.9）。
- **Vocal activity 概率**：control **5%**；flat **55%**；modulated **49%**；two-voice **63%**（p.11）。
- **Approach 概率**：modulated **5–30%**；two-voice **7–10%**；flat **1–3%**，且 flat 与 control 无显著差异（p.11）。→ **recruitment 功能主要由 modulated/two-voice 承担**。
- **情境**：searching 时 **95%（36/38）** 有反应；commuting **54%（35/65）**；after feeding **53%（19/36）**（p.9）。Approach 比例：searching **26%** vs commuting **12%**、after feeding **13%**（p.14）。
- **功能结论**（Discussion, p.14）：作者提出**所有海面叫声都是 contact calls**；contact 功能（vocal response）由三类共同承担，**recruitment 功能（approach）只由 modulated/two-voice 承担**。modulated/two-voice 的快速 AM/FM 让声源更容易定位（p.14，引 Aubin et al. 2000；Aubin & Jouventin 2002）。
- **重要区分**：meta p.4 说 flat 结构上“像 contact call”、modulated/two-voice“像 agonistic call”，但这是**与圈养 colony 叫声的结构类比**，不是功能等同；p.14 明确“所有海面叫声都是 contact calls”。Q1 写作时不要把“像 agonistic”写成“就是 agonistic”。

### 1.4 信号退化（Q2 交叉）

- 1 m 参考与远距离录音的谱相关随距离下降：**flat 在 64–128 m 之间损失 50%**；**modulated/two-voice 在 128–256 m 之间才损失 50%**（Results, p.13；Figure 5 p.13）。
- 方法：4–256 m，每结构每距离 300 次相关测量，GAM 拟合，90% CI（p.6–7, Figure 5 caption p.13）。
- **Q1→Q2 的可执行含义**：`has_pulse`（AM 的有/无）比 pulse rate 的数值本身更可能是退化稳健性的主因；flat 的退化更快，与它缺少 AM/FM 的结构一致（p.13–14）。

---

## 2. Favaro et al. 2014：非洲企鹅 vocal repertoire + PCA→DFA **[A]**

**Favaro L, Ozella L, Pessani D. 2014. The vocal repertoire of the African penguin (*Spheniscus demersus*): structure and function of calls. PLoS ONE 9(7):e103460. DOI: 10.1371/journal.pone.0103460.**

- 本地 PDF：`ex1_work/research/downloads/favaro2014/paper.pdf`（703,387 B，10 页）。
- 状态：**[A] retrieved_pdf**。

### 2.1 为什么对 Q1 重要

这是非洲企鹅叫声分类的“领域标准”文献：用 **PCA + stepwise cross-validated (leave-one-out) DFA** 对 6 类叫声做统计验证，报告 **90.5%** 正确率和完整 confusion matrix。它还给出 contact call 与 agonistic call 的声学参数，正好对应海面 flat 与 modulated/two-voice 的结构类比（meta p.4）。

### 2.2 可复用方法（Methods, p.2–4；Table 1, p.3）

- **样本**：391 条高质量叫声，6 类：contact 36、agonistic 47、ecstatic display song 83、mutual display song 39、begging moan 57、begging peep 129（p.2–3）。
- **15 个声学参数**（Table 1, p.3）：F0 start/end/mean/min/max、F0 range、F0AbsSlope、FM rate、Jitter、Shimmer、**Q25/Q50/Q75**、AM rate、**Dur**。
- **F0 提取**：Praat 5.3.39，cross-correlation `Sound: To Pitch (cc)`；time step 0.01–0.02 s，pitch floor 150–1,000 Hz，ceiling 350–2,500 Hz（p.3）。
- **Q25/Q50/Q75 定义**：linear amplitude spectrum 上 energy quartile 的上限（Table 1, p.3）——与 meta 的定义一致。
- **统计流程**（p.3–4）：
  1. Kolmogorov–Smirnov 检验 → 数据显著偏离正态 → **log-transform**。
  2. **PCA + orthogonal varimax rotation**，保留 eigenvalue > 1 的 PC，以满足变量独立性。
  3. 以 call type 为 grouping variable、PC scores 为 predictors，做 **stepwise, cross-validated (leave-one-out) DFA**。
  4. 用 **Wilks' lambda** 衡量每个判别函数的分离度。
- **可复现细节**：SPSS v.20（p.3）；DFA 的 stepwise 与 LOO 设置可直接映射到 R `MASS::lda` / sklearn `LinearDiscriminantAnalysis` + `LeaveOneOut`。

### 2.3 可引用数值（locators）

- **DFA 总正确率 90.5%**（Results, p.4）。
- **四个判别函数均显著**（Results, p.4）：
  - DF1: Wilks' λ = 0.002, χ² = 2446.73, p < 0.001
  - DF2: Wilks' λ = 0.088, χ² = 934.53, p < 0.001
  - DF3: Wilks' λ = 0.519, χ² = 252.48, p < 0.001
  - DF4: Wilks' λ = 0.985, χ² = 5.93, p < 0.05
- **PCA**：PC1–PC4 共解释 **91.33%** 方差（PC1 60.0%、PC2 14.59%、PC3 9.64%、PC4 7.03%）；PC1 与 F0 参数高相关，PC2 与 Jitter/Shimmer/Dur，PC3 与 Q25/Q50/Q75，PC4 与 FM/AM rate（Results, p.4；Table 3, p.6）。注意：正文写 “three PCs showing eigenvalues >1”，但紧接着列出 PC1–PC4；这是原文内部不一致 **[uncertain]**。引用时建议写“保留 eigenvalue >1 的成分（文中报告 PC1–PC4，合计 91.33%）”，不要写“三个 PC”。
- **Confusion matrix（Table 4, p.8；对角线，按原文可读值）**：contact **77.8%**、agonistic **74.5%**、ecstatic display **97.6%**、mutual display **100%**、begging moan **73.7%**、begging peep **100%**。Table 4 的文本抽取有错位，以上为对角线上的可读值；引用前若需要逐格数字，应回看 PDF 表格。
- **Contact vs agonistic 的描述统计（Table 2, p.6）**：
  - Contact call（n=36）：Dur **0.58 ± 0.18 s**；F0 mean **282 ± 25 Hz**；Q25 **544 ± 181 Hz**；Q50 **811 ± 186 Hz**；Q75 **1310 ± 692 Hz**；AM rate **14.15 ± 4.38 s⁻¹**。
  - Agonistic call（n=47）：Dur **0.44 ± 0.15 s**；F0 mean **272 ± 30 Hz**；Q25 **448 ± 164 Hz**；Q50 **820 ± 242 Hz**；Q75 **1500 ± 406 Hz**；AM rate **18.75 ± 4.72 s⁻¹**。
  - 正文另给 contact call 0.58 ± 0.18 s、agonistic 0.44 ± 0.15 s（p.4）。
- **Jitter/Shimmer 在 agonistic 中最高**：Jitter **2.12 ± 1.09%**、Shimmer **14.47 ± 3.87%**（Table 2, p.6）；作者把这解释为高 arousal 的指标（Discussion, p.7）。
- **与文献基准的比较**：作者称 90.5% 高于鸟类 83.3%（Baldo & Mennill）和哺乳类 79.6%（Barros et al.）、69.1%（Déaux & Clarke）（Discussion, p.7）。这些二手数字引用时最好回查原文献；在 Q1 里只需用“90.5% 高于同期鸟类/哺乳类分类研究”这一层。

### 2.4 对 Q1 的直接用法

- 把 **PCA→DFA + LOO + Wilks' lambda + confusion matrix** 作为 Q1 的“field-standard”基线；EX1 现有 `lda` 已跑，但还没有以 DFA 名义报告 Wilks' lambda / 逐类 recall / confusion matrix。
- 把 15 个参数按 **source（F0 族）/ filter（Q 族）/ temporal（Dur、AM/FM rate）/ perturbation（Jitter、Shimmer）** 分组；这正好对应 Favaro 2014 的 PC1–PC4 结构，也可作为 Q1 特征分组的依据。
- **注意**：Favaro 2014 是圈养 colony 的 6 类叫声，不是海面 3 类；contact/agonistic 的数值只能作“结构类比”，不能直接当作海面 flat/mod/tv 的期望值。

---

## 3. Favaro et al. 2015：31 参数 + PIC 筛选 + stepwise LOO DFA **[A]**

**Favaro L, Gamba M, Alfieri C, Pessani D, McElligott AG. 2015. Vocal individuality cues in the African penguin (*Spheniscus demersus*): a source-filter theory approach. Scientific Reports 5:17255. DOI: 10.1038/srep17255.**

- 本地 PDF：`ex1_work/research/downloads/favaro2015/paper.pdf`（1,005,665 B，12 页）。
- 状态：**[A] retrieved_pdf**。

### 3.1 为什么对 Q1 重要

它给出 **31 个 source/filter 声学参数**的完整定义、**PIC（Potential of Individual Coding）** 的特征筛选流程、**stepwise DFA + leave-one-out** 的外部验证，以及“少特征也能高判别”的实例。Q1 可以借用它的**特征筛选 + LOOCV** 框架，但要把“个体身份”改成“call type”，并明确 PIC 不是为分类任务设计的。

### 3.2 可复用方法（Methods, p.7–10；Table 4, p.8）

- **样本**：12 只成年鸟；contact calls **118 条 / 6 只**；ecstatic display songs **64 条 / 7 只**（Table 3, p.7）。
- **31 个参数**（Table 4, p.8）：f0Start/End/Mean/Min/Max、Time f0Min/Max、f0AbsSlope、f0Var、FMRate、FMExtent、Jitter、Shimmer、Sonority（HNR）、AMRate、AMExtent、AmpVar、F1–F4Mean、ΔF、VTLest、Dur；另加 song-only 的 Type1/2/3、ΣType1/2/3、DurType2。
  - contact call 实际测 **24 个**（7 个 song-only 参数不适用）；EDS 测 **31 个**（p.3）。
- **PIC 定义**（p.10）：PIC = **CV_between / mean(CV_within)**；CV_within 用 small-sample correction（含 `1 + 1/(4n)` 项）。PIC > 1 表示个体间变异大于个体内变异；本文用 **PIC ≥ 1.1** 作为筛选阈值。
- **DFA**（p.10）：stepwise DFA，变量进入/剔除的 **F 阈值 = 3.84**；外部验证用 **leave-one-out cross-validation**；chance classification 按各组样本量计算（不是简单 1/k）；整体显著性用 **Yates-corrected χ²**，α = 0.001；SPSS v.22。
- **可迁移性**：Q1 可以把 PIC 改造成“**between-call-type CV / within-call-type CV**”的判别指数，作为 RF importance / FDR 之外的第二套筛选；但要在文中说明这是 PIC 的类比，不是原文的个体身份定义。

### 3.3 可引用数值（locators）

- Contact calls：**18/24** 个参数 PIC ≥ 1.1；DFA 重代入 **76.4%**，LOOCV **66.1%**；stepwise 经 10 步选出 **10 个**参数：f0Mean、f0Max、f0AbsSlope、Jitter、Shimmer、F1Mean、F2Mean、VTLest、Sonority、Dur（Results, p.3）。
- Ecstatic display songs：**14/31** 个参数 PIC ≥ 1.1；DFA 重代入 **71.9%**，LOOCV **62.5%**；stepwise 经 11 步选出 **9 个**参数：f0Start、f0Mean、f0Min、FMExtent、F1Mean、DurType2、Type2、ΣType2、ΣType3（Results, p.3）。
- **PIC 最高的一些参数（Table 5, p.9）**：AMExtent **1.85**（contact）/ **1.82**（EDS）；Jitter **1.60 / 1.21**；F1Mean **1.49 / 1.10**；f0Mean **1.42 / 1.31**；Dur **1.26 / 1.01**。
- **PIC 阈值与 chance 规则**（p.10）：PIC ≥ 1.1；chance 按 group sizes 计算；Yates χ²，α=0.001。
- **重要 caveat**：这些准确率是“个体身份”分类，不是 call type；66.1%/62.5% 不能与 Q1 的 94.4% 直接比较。它们支持的是**方法学**（PIC 筛选、stepwise、LOOCV、chance 校正），不是数值基准。

### 3.4 对 Q1 的直接用法

- 用 **PIC 类判别指数**做第一层特征筛选，再用 DFA/LDA；这比只按 RF importance 更可解释，也能处理 31 个参数的高度共线。
- 报告 **重代入 vs LOOCV** 的差值（76.4→66.1；71.9→62.5），提醒 Q1 的 94.4% 也必须同时给 LOOCV 与 bootstrap CI，避免“重代入乐观偏差”。
- 用 **group-size-adjusted chance** 替代 33.3% 的平衡基线（见 §12 建议 2）。

---

## 4. Osiecka et al. 2023：PCA→DFA + 1000 次置换的模板 **[A]**

**Osiecka AN, Briefer EF, Kidawa D, Wojczulanis-Jakubas K. 2023. Seabird’s cry: repertoire and vocal expression of contextual valence in the little auk (*Alle alle*). Scientific Reports 13:8623. DOI: 10.1038/s41598-023-35857-3.**

- 本地 PDF：`ex1_work/research/downloads/osiecka2023/paper.pdf`（1,831,188 B，10 页）。
- 状态：**[A] retrieved_pdf**。

### 4.1 为什么对 Q1 重要

这是 Q1 最接近的**多类 DFA 方法模板**：8 类叫声、240 条样本、20 个声学参数、PCA→DFA（`MASS::lda`）+ LOOCV，并用 **1000 次随机化**得到 chance 分布，报告 **61.7% vs 12.5%（p<0.001）**。它同时示范了 Q25/Q50/Q75、duration、f0 变量的描述统计表（Table 2, p.5）。

### 4.2 可复用方法（Methods, p.7–8）

- **样本**：508 h 27 min 录音中选 **240 条**（8 类 × 30 条/类）（p.7）。
- **声学分析**：Praat + custom script，20 个参数（Supplementary Table 2）；spectrogram Hann window，FFT length 715（p.7）。
- **统计**（p.8）：
  1. 对全部声学参数做 **PCA（`stats::prcomp`）**。
  2. 用 eigenvalue > 1 的 PC scores 做 **DFA（`MASS::lda`）**。
  3. **leave-one-out cross-validation** 得到正确率。
  4. 与 **1000 个随机化 chance levels** 比较（permutation test），判断 call types 是否 acoustic distinct。
- **MANOVA**：以 valence 为解释变量、call type 为 fixed factor；用前 5 个 PC 作 response（p.8）。结果 **F = 48.93, p < 0.001**（Results, p.2）。
- **8 个后续变量**：Max f0、Range f0、Mean f0、Q50%、f0 Abs Slope、f0 var、End f0、Sound duration（p.8）——可作为 Q1 选择连续变量的参考清单。

### 4.3 可引用数值（locators）

- **DFA 正确率 61.7%；chance 12.5%；p < 0.001**（Results, p.2）。12.5% = 1/8，因为 8 类平衡；Q1 是 44/40/24 的不平衡三类，不能直接用 33.3% 或 1/3 作为唯一基线（见建议 2）。
- **MANOVA F = 48.93, p < 0.001**（Results, p.2）。
- **240 条 calls，8 类，30 条/类**（p.7）。
- **20 个声学参数**（p.8）；**1000 chance levels**（p.8）。
- Table 2（p.5）给出 8 类叫声的 Q25/Q50/Q75、Duration 等 mean ± SD；如果 Q1 要模仿表格格式，这是最接近的模板。

### 4.4 对 Q1 的直接用法

- 把 **“LOOCV accuracy + 1000 次标签置换零分布 + p 值”** 作为 Q1 分类器评估的标准三件套；EX1 现在只有 bootstrap CI，没有 permutation p。
- 用 **PCA 后再 DFA** 处理 Q1 的 6 个连续量高度共线问题；同时保留一个“raw features + LDA”版本作敏感性分析。
- 注意：Osiecka 的 12.5% 是平衡 8 类的 chance；Q1 的 44/40/24 应使用 **group-size-preserving permutation**，而不是 1/3。

---

## 5. Pichegru et al. 2013：两特征 DFA 的 African penguin 先例 **[A]**

**Pichegru L, Cook T, Handley J, Voogt N, Watermeyer J, Nupen L, McQuaid CD. 2013. Sex-specific foraging behaviour and a field sexing technique for Endangered African penguins. Endangered Species Research 19(3):255–264. DOI: 10.3354/esr00477.**

- 本地 PDF：`ex1_work/research/downloads/pichegru2013/paper.pdf`（1,816,331 B，10 页）。
- 状态：**[A] retrieved_pdf**。

### 5.1 为什么对 Q1 重要

它不是叫声分类，但它是**非洲企鹅 + 少特征 DFA** 的清晰先例：只用 bill length + bill depth 两个量，cross-validated 正确率 **92%**。Q1 可以用它论证“DFA 在 African penguin 的小样本、少特征场景下可以是强基线”，并借用它的 **Wilks' lambda + 重代入/交叉验证分开报告** 的写法。

### 5.2 可复用方法（Results, p.258 / PDF p.4）

- 4 个体尺测量（bill length、bill depth、flipper length、body mass）在 **109 对** chick-rearing African penguins 上做 **backward stepwise DFA**。
- 最终只保留 **bill length (BL)** 与 **bill depth (BD)**；给出两个 classification functions（p.258）：
  - C1 = −350.677 + 7.589 BL + 9.320 BD
  - C2 = −292.189 + 6.962 BL + 8.421 BD
  - C1 > C2 → male；C1 < C2 → female。
- 在 **55 对** cloaca dataset 上做 cross-validation（p.258）。

### 5.3 可引用数值（locators）

- 重代入：**86%** 正确（male **87%**、female **84%**）（Results, p.258 / PDF p.4）。
- Cross-validation：**92%** 正确（male **93%**、female **91%**）（同上）。
- 总体 **Wilks' λ = 0.425, F4,215 = 144.29, p < 0.0001**；单变量 Wilks' λ：bill length **0.596**（F=85.803, p<0.0001）、bill depth **0.520**（F=47.894, p<0.0001）（Table 1, p.258）。
- **Caveat**：这是 sex classification，不是 call type；只能作为“少特征 DFA 可行 + 必须报告 cross-validation”的方法学旁证，不能把 92% 当成 Q1 的预期。

### 5.4 对 Q1 的直接用法

- 在 Q1 的 DFA 结果里，同时给 **resubstitution** 与 **LOOCV** 两个数，并给 **Wilks' lambda**；这比只给 accuracy 更接近领域惯例。
- 用“两个特征就能 92%”提醒 Q1：**特征少不等于性能差**；Q1 的 6 个连续量 52.8% 说明连续量本身区分弱，而不是特征太少。

---

## 6. Favaro et al. 2023：formant / vocal-tract 机制（支持解释，不是分类器）**[B]**

**Favaro L, Zanoli A, Ludynia K, Snyman A, Carugati F, Friard O, Scaglione FE, Manassero L, Valazza A, Mathevon N, Gamba M, Reby D. 2023. Vocal tract shape variation contributes to individual vocal identity in African penguins. Proceedings of the Royal Society B 290(2008):20231029. DOI: 10.1098/rspb.2023.1029.**

- 本地文本：`ex1_work/research/text/favaro2023_html.txt`（PMC 全文 HTML 转文本；**没有 PDF**）。
- 状态：**[B] retrieved_html**（PMC 全文可读；PDF 被 PMC proof-of-work / Royal Society 403 挡住，未下载）。

### 6.1 为什么对 Q1 重要

Q1 的 Fpeak、Q25/Q50/Q75 都是“能量分布”量；Favaro 2023 用 20 具标本的 vocal tract 几何 + 1,160 个虚拟声道模型，说明**formant 位置由 vocal tract 长度/截面积决定**，且 African penguin 的 formant 变异**不编码体型**。这能帮助 Q1 解释“Fpeak/quartile 差异是 filter 效应，不是体型/年龄的简单代理”，也提醒不要过度解释 Fpeak 的绝对值。

### 6.2 可复用方法（Methods / Results，按 HTML 章节定位）

- **标本**：20 只成年 African penguins（4 male / 16 female）的 silicone cast + CT（Methods, “Specimens and casting of the vocal tracts”）。
- **虚拟群体**：在实测 cross-sectional area 基础上扰动各区域长度/面积（single tracheal pipe 5–10%、trachea 5–20%、laryngopharyngeal 5–20%、oral cavity 5–15%），生成 **1,160 个虚拟 vocal tracts**；用 VTAR 计算 acoustic response，取前 4 个 formant 中心频率（Methods, “Computational modelling of the vocal tracts”）。
- **实测**：12 只成年鸟（11 male/1 female）的 EDS 录音，LPC 提取 F1–F4（max formants=5, max formant=4000 Hz, time step=0.045 s）；计算 inter-individual CV（Methods, “Acoustic analyses”）。
- **统计**：线性混合模型（8 个区域分别扰动）、Pearson 相关（ISL vs 区域长度/ formants）（Methods, “Statistical analyses”）。

### 6.3 可引用数值（locators）

- **实测 EDS formants**（Results, “Formants in actual penguins’ vocalizations versus predicted from modelled vocal tracts”）：
  - F1 = **812 Hz**（CV **8.67%**）；F2 = **1309 Hz**（CV **4.33%**）；F3 = **1851 Hz**（CV **4.52%**）；F4 = **2733 Hz**（CV **5.99%**）。
- **模型预测 formants**：F1 = **617 Hz**（CV **4.71%**）；F2 = **1390 Hz**（CV **5.96%**）；F3 = **2192 Hz**（CV **6.46%**）；F4 = **2908 Hz**（CV **9.01%**）；实测与预测平均差异 **<10%**（同节）。
- **体型**：ISL 与大多数 vocal tract 区域长度、与预测 formants 无显著相关；只有 oral cavity 与 ISL 显著相关，解释约 **20%** 的 formant 变异（Discussion）。
- **感知阈值**：作者引实验证据称 **±20% formant spacing** 足以让 African penguins 区分同种叫声（Discussion, 引文献 74）——这是二手引用，Q1 若用需回查原文献。

### 6.4 对 Q1 的直接用法

- 在 Q1 讨论中，把 Fpeak/Q 族的差异解释为 **filter/vocal-tract 效应**，并明确“formant 不编码体型”（Favaro 2023）；这能防止把 Fpeak 差异误读为个体大小差异。
- 不要用 Favaro 2023 的 formant 值去校准 Q1 的 Fpeak：Q1 的 Fpeak 是 180–3,000 Hz 平均谱的最大振幅频率，不是 LPC formant；两者概念不同。

---

## 7. Thiebault et al. 2019b：Cape gannet 海上叫声的随机森林分类 **[C]**

**Thiebault A, Charrier I, Pistorius P, Aubin T. 2019. At sea vocal repertoire of a foraging seabird. Journal of Avian Biology 50(5):e02032. DOI: 10.1111/jav.02032.**

- 本地 PDF：**无**（Wiley pdfdirect 返回 403；HAL `hal-02195038` 被 Anubis bot challenge 挡住；Mandela DSpace 条目无 bitstream）。
- 状态：**[C] abstract_only / not_retrieved**。以下所有数值均来自 **Abstract**（Crossref 摘要全文），不是全文方法节。

### 7.1 为什么对 Q1 重要

这是“**海鸟海上叫声 → 声学变量 → 随机森林分类**”的最直接先例（对象是 Cape gannet *Morus capensis*，不是 African penguin）。它的特征重要性结论对 Q1 很有用：**4 类情境**主要靠 temporal variables（sequence and call duration）；只分 **water vs air** 时，主要靠 frequency/spectral variables（**% energy below 1200 Hz** 和 **fundamental frequency**）。这支持 Q1 把“时间域 vs 频域”分开报告，而不是只给一个总 accuracy。

### 7.2 摘要可支持的数值（locator: Abstract）

- **1,718** 次 call sequences；**1,348** 条高质量 calls，来自 **18** 只鸟。
- 4 个行为情境：sitting on the water、flying、taking off、just before diving。
- 随机森林 **global accuracy 75%**（4 类）。
- 合并为 water vs air（flying + diving）时 **accuracy 86%**。
- 个体判别 **41–63%**（“calls from all contexts were not strongly individually distinct”）。
- 4 类时最重要的变量：**sequence and call duration**；2 类时最重要：**% energy below 1200 Hz** 和 **fundamental frequency**。
- 结论：海鸟海上叫声有 context-specific acoustic structure；声学变量组合才能判别个体。

### 7.3 不能写的内容（因为没有全文）

- 不能写 RF 的树数、mtry、CV 方案、class balance、特征总数、具体软件包；这些摘要没有。
- 不能把 75%/86% 与 Q1 的 94.4% 直接比较：分类任务（4 类情境 vs 3 类叫声）、样本量、类别平衡都不同。
- 引用时应写 “Thiebault et al. 2019b, Abstract”；若要写方法细节，需先获取全文。

### 7.4 对 Q1 的直接用法

- 用它的“**temporal vs spectral feature importance 随分类任务而变**”作为 Q1 讨论依据：Q1 的 S1 连续量（duration + Fpeak + Q 族）只有 52.8%，而结构 flags 把性能拉到 94.4%，说明“缺的不是更多连续量，而是结构信息”。
- 如果 Q1 要加 RF 的 permutation importance，可把变量分成 temporal（duration、pulse rate）与 spectral（F01、Fpeak、Q25/Q50/Q75），分别报告——这与 Thiebault 2019b 的摘要结论同构。

---

## 8. McInnes et al. 2020：三类海面叫声定义的来源 **[C]**

**McInnes AM, Thiebault A, Cloete T, Pichegru L, Aubin T, McGeorge C, Pistorius PA. 2020. Social context and prey composition are associated with calling behaviour in a diving seabird. Ibis 162(3):1047–1059. DOI: 10.1111/ibi.12806.**

- 本地 PDF：**无**（HAL `hal-05429871` 被 Anubis bot challenge 挡住；OpenAlex 只给 HAL）。
- 状态：**[C] abstract_only / not_retrieved**。以下均来自 **Abstract**。

### 8.1 为什么对 Q1 重要

这是 meta 论文三类海面叫声定义的**直接来源**：meta p.4 明确写 “Following a study based on penguin-borne cameras (McInnes et al., 2020), we studied sea-surface calls distinguished by their physical acoustic properties: two-voice / modulated / flat”。因此 Q1 的三类标签应同时引 McInnes 2020（定义来源）与 Thiebault 2026（测量与回放）。

### 8.2 摘要可支持的内容（locator: Abstract）

- African penguins 用 animal-borne video recorders 记录；分析 calling behaviour 与 behavioural modes（commuting、sedentary、dive bout）及 social status（solitary vs group）的关系。
- **记录到三类叫声：flat、modulated、two-voice**。
- **三类叫声与 behavioural modes 没有显著关系**（“there was no significant relationship detected with these call types and behavioural modes for solitary birds and birds in groups”）。
- 叫声概率在 commuting 早/晚（solitary）和 dive bouts（group）更高；dive bouts 中，遇到 schooling fish 时叫声频率更高、捕食后更早叫。
- 结论：海面发声用于多种行为情境；在更有价值猎物出现时增加叫声音，可能对群觅食重要。

### 8.3 不能写的内容

- 摘要没有给三类叫声的声学参数、N、统计模型、effect size；不能编造。
- 不能写 “McInnes 2020 用 DFA/RF 分类三类叫声”；摘要没有这么说。它只描述了三类的存在与行为关联。

### 8.4 对 Q1 的直接用法

- 用 “McInnes et al. 2020, Abstract” 支持“三类标签来自海上录像观察，不是 Q1 自己造的”。
- 用“三类与 behavioural mode 无显著关系”支持 Q1 的功能解释：call type 不是 behavioural context 的简单代理；meta 2026 进一步把它解释为 contact vs recruitment 的功能差异（p.14）。

---

## 9. Aubin et al. 2000：two-voice 机制与抗退化 **[C]**

**Aubin T, Jouventin P, Hildebrand C. 2000. Penguins use the two-voice system to recognize each other. Proceedings of the Royal Society of London B 267(1448):1081–1087. DOI: 10.1098/rspb.2000.1112.**

- 本地 PDF：**无**（PMC `PMC1690651` 只有 HTML 摘要 + PDF 链接；PDF 被 PMC proof-of-work / Royal Society 403 挡住）。
- 状态：**[C] abstract_only / not_retrieved**。以下来自 **Abstract（PMC1690651 HTML）**。

### 9.1 为什么对 Q1 重要

它解释 **two-voice 的物理机制**：鸟类 syrinx 是两部分，可独立发声；两个基频同时产生时形成 **beat pattern**。作者用 Emperor penguin 的回放证明：**two-voice beats 携带个体身份信息，并且能穿透群体中的身体障碍、对 sound degradation 稳健**；把其中一个 voice 实验性抑制（one-voice modified signals）后，成鸟和雏鸟都不再回应。

### 9.2 摘要可支持的内容（locator: Abstract）

- two-voice system 的解剖/生理/声学证据；两个独立声源产生 beat pattern，个体间 beat 不同。
- 回放：成鸟对配偶、雏鸟对亲本的 **two-voice control** 有回应；对 **one-voice modified signals** 无回应 → two-voice 含身份码。
- two-voice structure 在 **King penguin** 中也明显；在 **其他 14 种 nesting penguins** 中不明显。
- 作者结论：two-voice 是个体识别系统，增加 call complexity 且 **resists sound degradation**，与 loss of territoriality 平行演化。

### 9.3 重要 caveat

- 研究对象是 **Emperor / King penguins**（非 nesting / 极端环境），不是 African penguin。African penguin 是 **nesting** 物种，按 Aubin 2000 的说法，two-voice 在 14 种 nesting penguins 中“不明显”。因此**不能直接推断** African penguin 的 two-voice 海面叫声具有同样的个体识别功能 **[uncertain]**。
- 但 meta 2026 确实在 African penguin 海面叫声中定义了 two-voice 类，并发现它能 eliciting approach（p.11, p.14）。两者并不矛盾：two-voice 可以作为**声学结构**存在，其功能（identity vs recruitment）需要 African penguin 自己的回放来验证。
- Q1 写作建议：把 Aubin 2000 用作“two-voice 机制 + 抗退化假说”的来源，不要写成“African penguin 的 two-voice 已被证明用于个体识别”。

### 9.4 对 Q1 的直接用法

- 在 Q1 讨论 two-voice 的传输稳健性时，引用 “Aubin et al. 2000, Abstract” 的 beat pattern + degradation resistance，作为**机制假说**；再用 meta 2026 p.13 的退化曲线作为**本物种证据**。
- 在 Q3 行为响应解释中，可把 two-voice 的 approach 概率（7–10%，meta p.11）与 Aubin 的 “two-voice 更易定位/穿透” 假说连接，但标明是**推断**。

---

## 10. Thiebault et al. 2019a：水下发声（外围，非 African penguin）**[A]**

**Thiebault A, Charrier I, Aubin T, Green DB, Pistorius PA. 2019. First evidence of underwater vocalisations in hunting penguins. PeerJ 7:e8240. DOI: 10.7717/peerj.8240.**

- 本地 PDF：`ex1_work/research/downloads/thiebault2019a/paper.pdf`（3,588,755 B，16 页）。
- 状态：**[A] retrieved_pdf**。

### 10.1 为什么对 Q1 只是外围

它研究的是 **King / Gentoo / Macaroni** 三种企鹅的**水下**发声，不是 African penguin 的海面叫声。它不能支持 Q1 的三类分类；最多用于说明“企鹅在海上的声学空间不止海面，水下也有发声”，以及“短时长、Fmax 约 0.7–1.1 kHz”的跨物种背景。

### 10.2 可引用数值（locators）

- **203** 条水下 vocalisations，来自 3 种企鹅；**4 h 43 min** 水下录像（Abstract, p.1；Results, p.7）。
- 平均 duration **0.06 s**（Abstract, p.1；Results/Table 2, p.8）。
- Fmax 平均：King **998 Hz**、Gentoo **1097 Hz**、Macaroni **680 Hz**（Abstract, p.1；Table 2, p.8）。
- >50% 与 hunting behaviour 直接相关；加速平均在发声前 **2.2 s**，prey capture attempt 平均在发声后 **0.12 s**（Abstract, p.1）。
- 统计：Kruskal–Wallis（p.8 附近）。

### 10.3 对 Q1 的用法

- 只放在“研究背景/局限”里：Q1 只分析海面叫声，水下发声不在数据内；不要把它混入三类比较。
- 若 Q1 要讨论“海上声学通信的完整性”，可引它说明水下通道存在，但需明确物种不同。

---

## 11. 其他查阅文献（摘要级，用于功能/方法背景）

| Key | 文献 | 状态 | 可支持的内容（locator） | Q1 用法 |
|---|---|---|---|---|
| kondo2009 | Kondo N, Watanabe S. 2009. Contact calls: information and social function. Japanese Psychological Research 51(3):197–208. DOI: 10.1111/j.1468-5884.2009.00399.x | **[D] not_retrieved**（Wiley 付费墙） | 综述：contact calls 携带 sender 信息，功能是维持群体凝聚力、帮助视觉分离的个体重聚；并讨论 identity advertisement（Abstract） | 支撑 Q1 “flat/所有海面叫声 = contact function” 的定义；meta p.14 引它 |
| marler2004 | Marler P. 2004. Bird calls: their potential for behavioral neurobiology. Annals of the New York Academy of Sciences 1016(1):31–44. DOI: 10.1196/annals.1298.034 | **[D] not_retrieved**（Wiley 付费墙） | 综述：calls 比 songs 短、简单，但功能范围更大；包括 food signaling、social cohesion、contact calls、flight coordination、aggressive/sexual conflict；call repertoire 可达 ~20 类（Abstract） | 支撑 Q1 的“call type 功能多样性”框架；meta p.14 引它 |
| aubin2002 | Aubin T, Jouventin P. 2002. Localisation of an acoustic signal in a noisy environment: the display call of the king penguin *Aptenodytes patagonicus*. Journal of Experimental Biology 205(24):3793–3798. DOI: 10.1242/jeb.205.24.3793 | **[D] not_retrieved**（JEB 付费墙） | King penguin display call：每个 syllable 有两个 harmonic series，强 FM/AM，并有两 voice beats；FM pattern + two-voice 对个体识别重要；在噪声环境中定位声源（Abstract/Summary） | 支撑“fast AM/FM 让声源更易定位”的机制解释（meta p.14 引它）；不是 African penguin |
| sugiura2007 | Sugiura H. 2007. Effects of proximity and behavioral context on acoustic variation in the coo calls of Japanese macaques. American Journal of Primatology 69(12):1412–1424. DOI: 10.1002/ajp.20447 | **[D] not_retrieved**（Wiley 付费墙） | 5 只雌性、280 条 coo calls；离群成员越远，FM 更大、duration 更长；acoustic variables 随 proximity 变、不随 activity 变（Abstract） | 跨物种类比：contact call 可通过增加 FM/duration 提高可定位性；meta p.14 引它 |

---

## 12. Q1 可直接采用的方法/数值对照表

| Q1 需求 | 推荐做法 | 直接来源（locator） | 备注 |
|---|---|---|---|
| 三类标签定义 | flat / modulated / two-voice，按物理声学属性（无/有 AM、无/有第二基频） | McInnes 2020 Abstract；Thiebault 2026 p.4 | 不要把“像 agonistic”写成“功能是 agonistic” |
| 描述统计 | mean ± SD [min–max] + N per cell + KW p + post-hoc p | Thiebault 2026 Table 2 p.8；Favaro 2014 Table 2 p.6 | Q1 现有表可照此格式补齐 min–max 与 N |
| DFA 基线 | PCA（varimax 或 prcomp）→ DFA/LDA → LOO；报告 Wilks' λ 与 confusion matrix | Favaro 2014 p.3–4, Table 4 p.8；Favaro 2015 p.10；Osiecka 2023 p.8 | Q1 已有 `lda`，但需要以 DFA 名义报告 |
| 分类器显著性 | LOOCV accuracy + 1000 次 group-size-preserving permutation + p | Osiecka 2023 p.2, p.8 | 不要只用 bootstrap CI |
| Chance baseline | 多数类基线（44/108 = 40.7%）+ 比例 chance + permutation | Favaro 2015 p.10（按 group sizes）；Osiecka 2023 p.8 | Q1 现在的 33.3% 不适用于 44/40/24 |
| 缺失结构 | `has_F02`、`has_pulse` 作为结构特征；F02 只在 TV 内分析；PulseRate 只在 mod/tv 内分析 | Thiebault 2026 p.4, Table 2 p.8 | 不要插补 F02；PulseRate 的 flat 缺失是结构性的 |
| 非参数检验 | Shapiro–Wilk → KW → pairwise Wilcoxon → BH-FDR + effect size | Thiebault 2026 p.4；Q1 现有 q1_tests.csv | Q1 已做 KW/MWU/BH/Cliff's delta；补 epsilon-squared 更好 |
| 特征筛选 | 按 source/filter/temporal/perturbation 分组；PIC 类指数或 RF permutation importance | Favaro 2014 PC1–PC4 p.6；Favaro 2015 PIC p.10 | PIC 原为个体身份设计，改成 between-class/within-class CV |
| Q2 关键量 | `has_pulse` / `has_F02` + Fpeak + F01 + duration | Thiebault 2026 p.13（退化）；p.8（Table 2） | PulseRate 数值本身 mod vs tv 不显著，不要当主判别量 |
| Q3 功能解释 | 所有三类 = contact；mod/tv 额外 recruitment（approach） | Thiebault 2026 p.14；p.9/p.11（概率） | flat 的 approach 1–3%，与 control 无显著差异 |
| 传播稳健性 | flat 50% 相关损失在 64–128 m；mod/tv 在 128–256 m | Thiebault 2026 p.13, Figure 5 | 与“AM/FM 有无”对应，而不是与 pulse rate 数值对应 |
| 引用元论文 | 必须注明 “version 1; peer review: awaiting peer review” | Thiebault 2026 p.1 | 不能写成已同行评审定稿 |

---

## Q1 可执行建议

> 以下建议按“先改口径、再补方法、最后连 Q2/Q3”的顺序排列；每条都给出直接来源与可验证动作。

1. **把 DFA/LDA 正式列为 field-standard 基线，而不只是 8 个模型中的一个普通 `lda`。**
   - 动作：在 `q1_clf_bench_v2.csv` 之外新增一张 “DFA” 表：PCA（varimax 或 prcomp）→ LDA/DFA → LOOCV，报告 overall accuracy、balanced accuracy、per-class recall、Wilks' λ、confusion matrix。
   - 来源：Favaro 2014（90.5%，4 个显著 DF，Table 4 p.8）；Favaro 2015（stepwise LOO，66.1/62.5，p.3）；Osiecka 2023（61.7% vs 12.5%，p.2）；Pichegru 2013（2 特征 92%，p.258）。
   - 写作定位：DFA 是“领域标准、可解释、适合小样本”的基线；RF/GBM 是“性能上界”的对照。不要把 LDA 的 94.4% 说成“我们发明了新方法”。

2. **修正 chance baseline：33.3% 不适用于 44/40/24 的不平衡三类。**
   - 动作：同时报告三个基线：(a) 多数类基线 **44/108 = 40.74%**；(b) 按类别先验抽样的 expected accuracy（Σ p_i² = (44²+40²+24²)/108²）；(c) 1000 次 **group-size-preserving label permutation** 的零分布与 p 值。
   - 来源：Favaro 2015 p.10 明确 “percentage of classification expected by chance was calculated according to the group sizes”；Osiecka 2023 p.8 用 1000 次 permutation。
   - 影响：Q1 现在写“随机基线 33.3%”会被审稿人指出偏乐观；多数类基线 40.7% 会把 S1 的 52.8% 优势从 +19.4 pp 压缩到 +12.1 pp，结论更稳。

3. **把缺失当结构信号：F02 与 PulseRate 都不应插补。**
   - 动作：
     - `F02`：只在 two-voice（N=24）内做描述统计（304 ± 18 Hz [259–330]）；flat/mod 不插补，`has_F02` 作为 0/1 结构特征。
     - `PulseRate`：flat 不插补（结构上无 AM）；modulated 只在 N=34、two-voice 只在 N=20 内比较（29 ± 12 vs 33 ± 9 Hz，KW NS）；`has_pulse` 作为 0/1 结构特征。
     - 在 Methods 明确写“missing by design / structural absence”，不要写 “missing at random”，也不要做 Little's MCAR 检验。
   - 来源：Thiebault 2026 p.4（F02 只在 two-voice；Pulse rate 只对 AM calls）与 Table 2 p.8（N=34/20）。
   - 对应 Q1 G2：F02/PulseRate 的空白行应改为“存在性 Fisher 精确检验 + 可比子集 MWU”，并在正文解释为什么不能三组同跑 KW。

4. **按 meta Table 2 的格式重做描述统计表，逐格标 N 与 post-hoc p。**
   - 动作：8 个变量 × 3 类；每格 `mean ± SD [min–max]`，表头标 N；KW 列与 post-hoc 列分开；Q50 的 post-hoc p=0.079 照实写 “marginal”，不要写成显著。
   - 来源：Thiebault 2026 Table 2 p.8（这是 Q1 数据的直接母表）；Favaro 2014 Table 2 p.6（另一种格式）。
   - 影响：Q1 现有 `q1_descriptive.csv` 只有中位数+IQR；补 mean±SD[min–max] 后与领域文献可直接对比。

5. **把“结构 vs 连续”分解成 Q1 的主结果，而不是只报 94.4%。**
   - 动作：报告三行：
     - S1 连续量（6 个）：best 52.8%（ET）；
     - S2 + `has_F02` + `has_pulse`：best 94.4%（LogReg）；
     - S3 + PulseRate（插补）：best 94.4%，但比 S2 无增益（-0.3 pp）。
     再加一个“结构-only”模型（只用两个 flags）与一个“连续-only”模型，证明增益来自结构信息，而不是模型容量。
   - 来源：Q1 现有 `q1_clf_bench_v2.csv`；Thiebault 2026 p.8（连续量大多 NS、结构量有/无）；Favaro 2014 PC1/PC3（F0 vs quartile 分组）。
   - 影响：这直接回应“三类差异是结构性还是渐变性”的核心问题，也解释为什么 pulse rate 数值不该当主特征。

6. **补 effect size 与不确定性：Wilks' λ、ε²、Cliff's δ、per-class bootstrap CI。**
   - 动作：KW 加 **epsilon-squared**；MWU 保留 Cliff's delta；DFA 加 **Wilks' λ**；每个 per-class recall 给 95% bootstrap CI（按类分层重采样）；报告 exact p，不只星号。
   - 来源：Favaro 2014 p.4（Wilks' λ + χ²）；Pichegru 2013 Table 1 p.258（Wilks' λ）；Q1 现有 Cliff's delta。
   - 影响：N=108 的小样本下，p 值不稳；effect size + CI 才能支持“flat vs mod 的 Fpeak 是唯一稳健连续差异”这类结论。

7. **特征筛选用“物理分组 + 判别指数”两层，而不是只按 RF importance 或 p 值。**
   - 动作：
     - 第一层按物理意义分组：source（F01、F02、Fpeak）、filter（Q25、Q50、Q75）、temporal（Duration、PulseRate）、structure（has_F02、has_pulse）。
     - 第二层算“between-call-type CV / within-call-type CV”的 PIC 类指数（每个变量一个数），保留 ≥1.1 的变量，再做 DFA；与 RF permutation importance 排名对照。
   - 来源：Favaro 2015 PIC 公式与阈值 p.10、Table 5 p.9；Favaro 2014 PC1–PC4 分组 p.6。
   - 注意：PIC 原文是个体身份指数；Q1 要把它改成 call-type 版本，并在文中明确“analogue of PIC”，不要直接写“PIC”。

8. **Q2/Q3 的关键量：`has_pulse` / `has_F02` + Fpeak + F01 + duration；PulseRate 只作 mod/tv 内部变量。**
   - 动作：
     - 传给 Q2（传播退化）：`has_pulse`（主稳健性预测）、Fpeak、F01、duration；
     - 传给 Q3（行为响应）：`has_pulse`、`has_F02`、Fpeak（用于解释 approach vs vocal）；
     - `PulseRate` 只在 mod vs tv 的 Q3 子分析中使用，不进入三类全局模型。
   - 来源：Thiebault 2026 p.13（flat 50% loss at 64–128 m；mod/tv at 128–256 m）；p.11（approach 概率）；Table 2 p.8（PulseRate mod vs tv NS）。
   - 影响：Q1 现有 `q1_key_measures.csv` 保留 `has_F02`、`PulseRate`、`Fpeak`；建议把 `PulseRate` 改为 `has_pulse`（或两者并列，但注明数值版只用于 mod/tv），并保留 F01 作为二线连续量。

9. **功能解释要写成“contact + recruitment”，不要写成“flat=contact, mod/tv=agonistic”。**
   - 动作：Q1 Discussion 用三句话：
     1. 三类海面叫声都符合 contact call 的定义（维持群体联系、eliciting vocal response）；引 meta p.14 + Kondo 2009 + Marler 2004。
     2. modulated/two-voice 额外承担 recruitment（approach）；引 meta p.11 的 5–30% / 7–10% vs flat 1–3%。
     3. flat 与 colony contact call 结构相似、mod/tv 与 agonistic call 结构相似，但这是**结构类比**，不是功能等同；引 meta p.4。
   - 来源：Thiebault 2026 p.4, p.14；Favaro 2014 p.4（contact/agonistic 定义）。
   - 影响：避免 Q1 把“agonistic”误写成海面 mod/tv 的功能，审稿人最容易抓这一点。

10. **可复现性与引用规范：保存 OOF 预测、固定 seed、标注元论文的 peer-review 状态。**
    - 动作：
      - 保存 108 折的 out-of-fold 预测与每折 index，便于重算 confusion matrix / per-class CI；
      - 固定 seed=0（Q1 已做），并在 README 写清 Python / sklearn / scipy 版本；
      - 元论文引用写 “Thiebault et al. 2026, Open Research Europe 6:343, version 1; peer review: awaiting peer review”，不要写 “peer-reviewed”；
      - Zenodo 数据引用写 DOI 10.5281/zenodo.21376649（extended data）/ 21376648（underlying data，按 meta p.16–17）。
    - 来源：Thiebault 2026 p.1（版本/评审状态）、p.16–17（数据 DOI）；Q1 notes（seed=0）。
    - 影响：Q1 的 94.4% 是小样本 LOOCV 结果；没有 OOF 预测与版本信息，T6 无法独立复核。

---

## 13. 一句话总结（给 Q1 写作）

**Q1 的证据链应该是：** McInnes 2020/Thiebault 2026 定义三类与测量 → Favaro 2014/2015 提供 DFA/PIC 方法先例 → Osiecka 2023 提供 LOOCV+permutation 的现代评估 → Pichegru 2013 证明少特征 DFA 在 African penguin 可行 → Thiebault 2019b 提供 RF 的“temporal vs spectral”先例 → Thiebault 2026 的 Table 2/回放/退化把三类差异落到“结构有/无 + contact/recruitment + 传播稳健性”上。**最需要改的三件事**：chance baseline（40.7% 不是 33.3%）、缺失结构（F02/PulseRate 不插补）、DFA 的正式报告（Wilks' λ + confusion matrix + permutation p）。
