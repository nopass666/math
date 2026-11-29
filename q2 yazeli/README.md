# 2026 APMCM C题 Q2：声学保真度、有效距离与行为一致性

本目录包含 Q2 的完整数据流程、模型选择、稳健性分析、行为连接、结果表和论文图。当前版本保留声学保真度四参数 logistic 主模型，并新增一个基于 Data02 配对回放实验的行为一致性层。

主要文件：

- `q2_analysis/README.md`：完整技术说明
- `q2_analysis/q2_analysis_notes.md`：机器可读结果摘要
- `q2_analysis/figures/F4–F12*.pdf`：论文用矢量图
- `q2_analysis/docx_figures/F4–F12*.png`：Word 排版用图
- `Q2_声学传播与行为一致性完整报告.docx`：当前唯一完整 Word 报告，12 页

## 1. Q2 要回答什么

Q2 要求分析不同非洲企鹅叫声在海上传播时，声学信息怎样随距离退化，并建立可比较的有效通讯距离。题目给出的三个声学表示是：

1. 频谱图相关 `r_spectrogram`：描述频率调制结构；
2. 幅度谱相关 `r_amplitude`：描述频率能量分布；
3. 包络相关 `r_envelope`：描述时间幅值调制。

三类叫声为：

| 官方标签 | 含义 | 数据文件组 |
|---|---|---|
| `flat` | 平直型 | Data03、Data06、Data09 |
| `mod` | 调制型 | Data04、Data07、Data10 |
| `tv` | 双声部型 | Data05、Data08、Data11 |

官方数据已经按叫声类型分文件，因此 Q2 直接使用官方标签，不使用 Q1 分类器的预测标签。

## 2. 数据与预处理

### 2.1 声学传播数据

Data03–11 共有：

| 项目 | 数值 |
|---|---:|
| 叫声类型 | 3 |
| 声学表示 | 3 |
| 重复行 | 300 |
| 距离 | 4、8、16、32、64、128、256 m |
| 理论长表行数 | 18,900 |

处理原则：

- 按 `call_type + rep_id + distance` 合并三种相关表示；
- 保留缺失值，不插补；
- 每个距离的可用样本量单独记录；
- 300 行是相关重复或重采样层观测，不解释为 300 次独立野外实验。

### 2.2 回放行为数据

Data02 包含 139 组配对实验、每组一条叫声播放和一条对照记录，共 278 行。用于行为连接的三类响应为：

- `VocalYesNo`：是否发生发声响应，对应 contact；
- `HeadsUpYesNo`：是否抬头，对应 attention；
- `ApproachYesNo`：是否接近，对应 recruitment。

回放距离范围为 5–200 m。因此行为连接结果只解释到 200 m；Q2 声学保真度曲线仍可展示到 256 m。

## 3. 声学保真度模型

### 3.1 Fisher-z 综合

对第 \(i\) 个重复、第 \(j\) 个声学表示、距离 \(d\) 的相关系数 \(r_{ij}(d)\)：

\[
z_{ij}(d)=\operatorname{arctanh}(r_{ij}(d))
\]

\[
F_i(d)=\tanh\left(
\frac{\sum_j w_j z_{ij}(d)}
{\sum_j w_j}
\right)
\]

主模型采用等权 \(w_j=1/3\)。Fisher-z 不是题目强制要求，而是为了稳定相关系数的方差，同时仍把结果变换回 `[0,1]`。

稳健性权重方案包括：

- 等权 Fisher-z；
- Q1 信息权重；
- CRITIC 权重；
- 熵权；
- 完整案例；
- 单一表示敏感性。

### 3.2 四参数 logistic 主曲线

对每种叫声 \(j\)：

\[
F_j(d)=L_j+\frac{U_j-L_j}
{1+\exp\left[k_j(d-d_{50,j})\right]}
\]

参数意义：

- \(L_j\)：远距离噪声下限；
- \(U_j\)：近距离上平台；
- \(d_{50,j}\)：曲线中点距离；
- \(k_j\)：下降陡度。

最终参数：

| 叫声 | \(L\) | \(U\) | \(d_{50}\) / m | \(k\) |
|---|---:|---:|---:|---:|
| flat | 0.1639 | 1.0000 | 74.76 | 0.02243 |
| mod | 0.2300 | 0.8450 | 135.84 | 0.02783 |
| tv | 0.2792 | 0.7672 | 131.34 | 0.44028 |

### 3.3 模型选择

比较了 7 类、17 个候选模型变体，包括 exponential、power、Weibull、Hill-logistic、Gompertz 和 logistic。

模型选择依据：

- 距离均值的留一距离 RMSE；
- AICc；
- 重复层 AICc 作为次级指标；
- 边界合理性；
- 单调性；
- 权重和模型形式敏感性。

四参数 logistic 在全局可解释性和均值拟合 R²（0.978）之间最平衡。原论文 Supplementary4 使用 GAM，因此本 README 把 GAM 定位为形状基准，把 logistic 定位为参数化摘要，而不声称 logistic 是官方指定模型。

## 4. 操作性声学有效距离

题目没有给企鹅的感知阈值，因此使用三个透明的操作阈值：

| 情景 | 保真度阈值 | 解释 |
|---|---:|---|
| 潜在可用 | 0.50 | 至少一半的声学信息仍保持 |
| 较可靠 | 0.60 | 较严格的信息保持要求 |
| 严格 | 0.70 | 对远距离退化更保守 |

结果：

| 阈值 | flat | mod | tv |
|---|---:|---:|---:|
| 0.50 | 92.5 m | 144.6 m | 131.8 m |
| 0.60 | 70.9 m | 121.0 m | 129.9 m |
| 0.70 | 48.9 m | 93.6 m | 127.2 m |

95% bootstrap 区间：

| 叫声 | 0.50 | 0.60 | 0.70 |
|---|---:|---:|---:|
| flat | 33.1–132.7 | 31.9–110.5 | 19.4–83.3 |
| mod | 105.1–233.4 | 78.8–229.1 | 50.7–225.4 |
| tv | 130.1–≥256 | 127.5–≥256 | 69.6–≥256 |

其中 tv 的若干上界触及 256 m，必须保留右删失标记，不能写成精确的 256 m。

## 5. 新增的行为一致性模型

### 5.1 为什么不能直接把固定阈值称为企鹅识别概率

保真度 \(F_j(d)\) 衡量的是录音信号与 1 m 参考信号之间的相似性，不是企鹅已经识别到信号的概率。为了检验声学模型是否与行为数据一致，新增 Data02 的配对对照模型。

### 5.2 零输入对照

令：

\[
F_{ij}=
\begin{cases}
F_j(d_{ij}), & \text{播放叫声}\\
0, & \text{对照}
\end{cases}
\]

对照组的 `F=0` 表示没有播放叫声，不表示录音质量为零。呼叫组和对照组按同一 `expID` 保留在同一条实验簇中。

### 5.3 行为响应模型

对每种行为 \(b\)：

\[
\operatorname{logit}P_b(F_{ij})
=\beta_{0b}+\beta_{Fb}F_{ij}
+\beta_{Nb}z\!\left(\log(1+N_i)\right)
\]

其中：

- \(N_i\) 是实验时企鹅群体数量；
- \(z(\cdot)\) 是标准化；
- \(b\) 分别为 vocal、head-up、approach。

模型比较包括：

- `F`；
- `F + context`；
- `F + group size`；
- `F + context + group size`；
- 加入叫声类型；
- 加入 `context × call type`。

### 5.4 模型结果

三类行为均选择 `F + group size` 模型。approach 的 BIC 与 `F` 模型只差约 0.8，视为实际并列；加入叫声类型或交互项没有改善泛化。

| 行为 | 观测数 | 实验簇 | \(\beta_F\) | 95% 聚类稳健区间 | 分组CV AUC |
|---|---:|---:|---:|---:|---:|
| vocal | 278 | 139 | 4.144 | 3.170–5.118 | 0.844 |
| head-up | 278 | 139 | 2.705 | 1.816–3.594 | 0.736 |
| approach | 278 | 139 | 6.332 | 3.030–9.634 | 0.852 |

三个 \(\beta_F\) 均为正，说明较高声学保真度与更高行为响应概率相关。验证采用 leave-one-experiment-out，每个实验的 call/control 两行同时留出；置信区间采用按 `expID` 聚类的稳健标准误。

### 5.5 行为权重系数

群体规模标准化系数：

| 行为 | 群体规模系数 | 解释 |
|---|---:|---|
| vocal | -0.863 | 群体越大，发声响应概率越低 |
| head-up | -0.386 | 群体越大，抬头概率越低 |
| approach | -0.518 | 群体越大，接近概率越低 |

这支持将群体规模保留在模型中，但不能解释为因果关系。

## 6. 行为相关有效距离

### 6.1 定义

对每个行为 \(b\) 和叫声 \(j\)，把 5 m 处叫声的预测响应概率定义为近距行为潜力：

\[
P_{bj}^{\max}=P_b\left(F_j(5\text{ m})\right)
\]

主情景要求保留 50% 的近距行为潜力：

\[
P_{bj}^{\text{target}}=0.5P_{bj}^{\max}
\]

从行为模型反求满足该目标概率的保真度阈值：

\[
\tau_{bj}=P_{bj}^{-1}\left(0.5P_{bj}^{\max}\right)
\]

再用 Q2 声学曲线反求距离：

\[
D_{bj}=F_j^{-1}(\tau_{bj})
\]

因此该指标称为“行为潜力保留 50% 的联合有效距离”，不能称为 50% 识别概率。

### 6.2 主情景结果

主情景使用中位群体规模 \(N=8\)。区间来自 500 次按实验整簇重采样，条件于主 logistic 声学曲线：

| 行为 | 叫声 | 保真度阈值 | 联合距离 | 95% bootstrap 区间 |
|---|---|---:|---:|---:|
| vocal | flat | 0.519 | 88.3 m | 77.3–100.8 |
| vocal | mod | 0.506 | 143.3 m | 131.6–156.7 |
| vocal | tv | 0.471 | 132.3 m | 131.4–133.5 |
| head-up | flat | 0.450 | 103.8 m | 83.9–142.3 |
| head-up | mod | 0.433 | 161.4 m | 139.2–193.5 |
| head-up | tv | 0.389 | 134.1 m | 132.2–140.0 |
| approach | flat | 0.715 | 45.4 m | 26.8–60.1 |
| approach | mod | 0.693 | 95.8 m | 66.0–114.1 |
| approach | tv | 0.639 | 129.0 m | 126.5–130.4 |

主要解释：

- `flat` 在三种行为上都是最保守的通讯选择；
- `mod` 对维持联系和引发注意的潜在距离更远；
- `tv` 的远距离优势最稳定，尤其对接近和保持声学结构更有利；
- 对 approach，tv 与 mod 的差距缩小，因此不能无条件断言 tv 全面优于 mod。

群体规模敏感性（行为潜力保留 50%）：

| 行为 | 叫声 | 小群 \(N=3\) | 中群 \(N=8\) | 大群 \(N=15\) |
|---|---|---:|---:|---:|
| vocal | flat | 115.5 m | 88.3 m | 75.5 m |
| vocal | mod | 172.0 m | 143.3 m | 130.2 m |
| vocal | tv | 134.6 m | 132.3 m | 131.4 m |
| head-up | flat | 116.1 m | 103.8 m | 97.2 m |
| head-up | mod | 174.8 m | 161.4 m | 154.4 m |
| head-up | tv | 135.5 m | 134.1 m | 133.5 m |
| approach | flat | 49.3 m | 45.4 m | 43.4 m |
| approach | mod | 100.2 m | 95.8 m | 93.5 m |
| approach | tv | 129.2 m | 129.0 m | 128.9 m |

群体规模对 flat 和 mod 的联系/注意距离影响较明显，对 tv 影响很小。由于大群中任一个体发生某种行为的总体概率可能更高，本模型的结果应解释为“观测到的群体层面响应潜力”，不是单个企鹅的独立概率。

## 7. 稳健性

### 7.1 声学层

- 五类融合权重；
- 单一声学表示；
- 完整案例；
- 17 个退化模型；
- 三种操作阈值；
- 重复/bootstrap 重采样；
- 256 m 右删失；
- 64–128 m 采样空档。

### 7.2 行为层

- leave-one-experiment-out 交叉验证；
- 按实验配对的聚类稳健区间；
- 500 次实验簇 bootstrap；
- 群体规模 3、8、15 三档；
- 行为潜力保留 30%、50%、70%；
- 含/不含 context、call type 和交互项的模型比较。

完整结果见：

- `q2_analysis/q2_behavior_model_comparison.csv`
- `q2_analysis/q2_behavior_parameters.csv`
- `q2_analysis/q2_behavior_joint_curves.csv`
- `q2_analysis/q2_behavior_joint_thresholds.csv`
- `q2_analysis/q2_behavior_joint_bootstrap.csv`
- `q2_analysis/q2_behavior_joint_summary.csv`

## 8. 论文章节写法

### 8.1 模型建立段

可写：

> We represent each acoustic recording with three complementary correlation measures: spectrogram correlation captures frequency modulation, amplitude-spectrum correlation captures energy allocation across frequencies, and envelope correlation captures temporal amplitude modulation. Fisher-z transformation is used only as a variance-stabilising aggregation step. The resulting fidelity index remains on the original correlation scale and is bounded between zero and one.

### 8.2 退化曲线段

可写：

> A bounded four-parameter logistic model is retained as a parsimonious representation of the observed degradation process. Unlike a purely descriptive smoother, the model provides directly interpretable estimates of the near-distance plateau, residual fidelity floor, half-transition distance and steepness. Logistic, Hill, Weibull, Gompertz and exponential alternatives are compared; the selected logistic model provides the best compromise between accuracy, monotonicity and interpretability.

### 8.3 行为连接段

可写：

> Acoustic fidelity is not treated as a perceptual probability. To connect the propagation model to behaviour, the paired playback and control trials are modelled jointly. Control trials are assigned zero acoustic input, while call trials receive the fitted fidelity of the corresponding call type at their recorded distance. Behaviour is then regressed on fidelity and group size with experiment-clustered uncertainty and leave-one-experiment-out validation.

### 8.4 结果解释段

可写：

> Flat calls consistently produce the shortest behaviour-linked distance. Modulated calls retain a longer contact and attention range, whereas two-voice calls preserve the strongest far-distance acoustic structure. The distinction between modulated and two-voice calls depends on the behavioural criterion and should therefore be interpreted as a conditional tendency rather than an unconditional ranking.

## 9. 图表

| 图 | 内容 | 用途 |
|---|---|---|
| F4 | 三种声学表示的原始相关曲线 | 数据探索 |
| F5 | 综合保真度与 logistic 主曲线 | Q2 主结果 |
| F6 | 三档操作阈值的有效距离与区间 | 操作情景 |
| F7 | 融合权重敏感性 | 稳健性 |
| F8 | logistic、Hill、Weibull 模型形式不确定性 | 模型比较 |
| F10 | 行为响应概率与声学保真度的关系 | 新增行为连接 |
| F11 | 三种叫声的声学与行为联合距离剖面 | 新增联合解释 |
| F12 | 行为潜力保留 50% 的联合有效距离 | 新增论文主图 |

## 10. 模型边界

- `F(d)` 是相似性指标，不是企鹅识别概率；
- 0.50、0.60、0.70 是操作情景，不是实测感知阈值；
- 行为连接是观测关联，不是因果证明；
- 行为数据范围仅 5–200 m，不能外推到 256 m 的行为结论；
- 声学数据范围仅 4–256 m，不进行范围外预测；
- 300 行相关数据不是 300 次独立现场实验；
- tv 在 256 m 附近存在右删失；
- tv 的主过渡位于 64–128 m 采样空档，陡度参数的解释必须更保守；
- 群体规模系数表示统计关联，不应写成“群体越大必然减少响应”。

## 11. 复现

在 `q2 yazeli` 目录运行：

```powershell
python q2_model_compare.py
python q2_complete_analysis.py
python q2_behavior_link_analysis.py
python generate_q2_equations.py
python generate_q2_report.py
```

主要依赖为 `numpy`、`pandas`、`reportlab`、`Pillow`、`python-docx` 和 `matplotlib`。

官方数据目录在脚本中由 `DATA_DIR` 指定。输出路径自动定位到当前 `q2 yazeli/q2_analysis`，不依赖固定的工作目录。

`q2_behavior_link_analysis.py` 使用固定随机种子 `20261129`，执行 500 次实验簇 bootstrap。

## 12. 数据来源与核心文献

数据：

- Zenodo: https://zenodo.org/records/21376649
- DOI: 10.5281/zenodo.21376649
- 原始论文 DOI: 10.12688/openreseurope.24618.1

本模型优先采用 2000 年后且与非洲企鹅声学、群体行为、噪声掩蔽或统计方法直接相关的文献：

1. Aubin T, Jouventin P. Localisation of an acoustic signal in a noisy environment: the display call of the king penguin *Aptenodytes patagonicus*. *J. Exp. Biol.* 2002;205:3793–3798.
2. Favaro L, Ozella L, Pessani D. The vocal repertoire of the African penguin (*Spheniscus demersus*): structure and function of calls. *PLoS One.* 2014;9:e103460.
3. Favaro L, Gamba M, Alfieri C, et al. Vocal individuality cues in the African penguin (*Spheniscus demersus*): a source-filter theory approach. *Sci. Rep.* 2015;5:17255.
4. Favaro L, Zanoli A, Ludynia K, et al. Vocal tract shape variation contributes to individual vocal identity in African penguins. *Proc. R. Soc. B.* 2023;290:20231029.
5. Thiebault A, Charrier I, Aubin T, et al. First evidence of underwater vocalisations in hunting penguins. *PeerJ.* 2019;7:e8240.
6. Thiebault A, Charrier I, Pistorius P, et al. At-sea vocal repertoire of a foraging seabird. *J. Avian Biol.* 2019;50.
7. McInnes AM, Ryan PG, Lacerda M, et al. Small pelagic fish responses to fine-scale oceanographic conditions: implications for the endangered African penguin. *Mar. Ecol. Prog. Ser.* 2017;569:187–203.
8. McInnes AM, Thiebault A, Cloete T, et al. Social context and prey composition are associated with calling behaviour in a diving seabird. *Ibis.* 2020;162:1047–1059.
9. Thiebault A, Mullers RHE, Pistorius PA, et al. Local enhancement in a seabird: reaction distances and foraging consequence of predator aggregations. *Behav. Ecol.* 2014;25:1302–1310.
10. Thiebault A, Semeria M, Lett C, et al. How to capture fish in a school? Effect of successive predator attacks on seabird feeding success. *J. Anim. Ecol.* 2016;85:157–167.
11. Kondo N, Watanabe S. Contact calls: information and social function. *Jpn. Psychol. Res.* 2009;51:197–208.
12. Choi N, Kim J-H, Kokubun N, et al. Group association and vocal behaviour during foraging trips in Gentoo penguins. *Sci. Rep.* 2017;7:7570.
13. Erbe C, Reichmuth C, Cunningham K, et al. Communication masking in marine mammals: a review and research strategy. *Mar. Pollut. Bull.* 2016;103:15–38.
14. Sørensen K, Neumann C, Dähne M, et al. Gentoo penguins (*Pygoscelis papua*) react to underwater sounds. *R. Soc. Open Sci.* 2020;7:191988.
15. Rasmussen MS, Sørensen K, Vittrup MF, et al. Pavlovian conditioning of gentoo penguins (*Pygoscelis papua*) to underwater sound. *Biol. Open.* 2022;11.
16. Bürkner P-C. Bayesian item response modeling in R with brms and Stan. *J. Stat. Softw.* 2021;100:1–54.
17. Vehtari A, Gelman A, Gabry J. Practical Bayesian model evaluation using leave-one-out cross-validation and WAIC. *Stat. Comput.* 2017;27:1413–1432.
18. Pichegru L, Nyengera R, McInnes AM, et al. Avoidance of seismic survey activities by penguins. *Sci. Rep.* 2017;7:1–8.
19. Pichegru L, Vibert L, Thiebault A, et al. Maritime traffic trends around the southern tip of Africa—did marine noise pollution contribute to the local penguins’ collapse? *Sci. Total Environ.* 2022;849:157878.
20. Sherley RB, Crawford RJM, de Blocq AD, et al. The conservation status and population decline of the African penguin deconstructed in space and time. *Ecol. Evol.* 2020;10:8506–8516.

## 13. Git 协作

推荐的 Q2 分支：

```powershell
git switch -c p2-propagation
git fetch origin
git merge origin/main
```

提交前：

```powershell
git status
git diff
```

不要提交官方原始音频、视频、压缩包、账号令牌或 Word/PDF 临时渲染目录。
