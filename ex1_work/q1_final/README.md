# Q1（EX1）最终交付包 —— 2026 APMCM C 题 问题一

本目录是问题一（非洲企鹅海面三类叫声的声学结构、分类与传播—响应含义）的最终交付物。全部数值来自 `ex1_work/analysis/`、`ex1_work/crosswalk/` 与 `ex1_work/figures/audio/` 的 CSV；新增的 t11–t15（描述图、逐对效应、结构 OR、决策键整群区间、信息论表）也先写入 CSV 再被报告与论文引用，未手工改数。中文报告附录 A 给出逐条溯源表，`analysis/data_dictionary.md` 给出列名、单位与缺失说明。

## 1 交付物地图

| 路径 | 内容 |
|---|---|
| `EX1_REPORT.md` | 中文获奖级报告（约 1.1 万汉字）：摘要、7 节正文、5 条结论、附录 A 数值溯源表（101 条）、附录 B 复现命令、附录 C 文件清单 |
| `tex/main_q1.tex` | 英文论文主文件（APMCM 模板）：标题、摘要、关键词、目录、正文 `\input`、参考文献 |
| `tex/03_q1_v2.tex` | 英文论文正文：R1–R7 各有独立小节，5 图 3 表 |
| `tex/apmcmthesis.cls`、`tex/apmcmthesis.cfg` | 官方模板类文件（从题目模板目录原样复制） |
| `tex/main_q1.pdf` | 完整版编译产物（pdflatex，两次编译，exit 0，18 页） |
| `tex/main_q1_compact.tex` | 紧凑版主文件（用于 25 页四问论文，正文 9 页以内） |
| `tex/03_q1_compact.tex` | 紧凑版正文（R1–R7 七小节，3 图 2 表） |
| `tex/main_q1_compact.pdf` | 紧凑版编译产物（pdflatex，两次编译，exit 0，12 页） |
| `figures/` | 报告与论文用到的 9 张矢量 PDF |
| `../analysis/data_dictionary.md` | 16 张 analysis CSV 的列名、单位、行数与缺失说明 |
| `../run_ex1.py` | 一条命令：分析 + 交叉论证 + 音频 + 两版 tex 编译 |
| `README.md` | 本文件 |

`figures/` 中的 9 张图：

- `F_descriptive.pdf` —— 8 个声学量的完整分布（小提琴 + 箱线 + 散点；结构性空格标注）
- `F_call_examples.pdf` —— 三类叫声波形 + 频谱示例（官方 Supplementary5）
- `F_call_spectra.pdf` —— 示例频谱 + Hilbert 包络（脉冲率校验）
- `F_fpeak_mixture.pdf` —— Fpeak 双模与混合比例
- `F_beat.pdf` —— 第二基频与拍频假说
- `F_dfa_biplot.pdf` —— DFA 判别双标图（S1 vs S2）
- `F_importance.pdf` —— 变量重要性（RF 置换、PIC 类比、标准化系数）
- `F_calibration.pdf` —— S2 logistic 回归校准
- `F_crosswalk.pdf` —— F(d)、P(d)、E(d) 交叉论证

## 2 编译英文论文

要求：TeX Live（本包在 TeX Live 2026 / pdfTeX 3.141592653-2.6-1.40.29 下编译通过）。模板使用 `CJK` + `newtxtext`/`newtxmath` 的 pdflatex 路径，正文为纯 ASCII LaTeX，不依赖 XeLaTeX 或中文字体。

```bat
cd "C:\Users\admin\Desktop\亚太杯\math\ex1_work\q1_final\tex"
pdflatex main_q1.tex
pdflatex main_q1.tex
```

必须在 `tex/` 目录内编译：`\input{03_q1_v2.tex}` 与 `\graphicspath{{../figures/}{figures/}}` 均相对于该目录解析。第二次编译用于解析目录、图表编号与 `LastPage` 引用。当前产物 18 页（封面摘要 1 页、目录 1 页、正文 14 页、参考文献 2 页）；仅有 fancyhdr 的 `headheight` 提示与 3 处不超过 6.4 pt 的 overfull hbox，均为可接受的排版警告。

若要改参赛编号，编辑 `main_q1.tex` 中的 `\baominghao{apmcm263XXXXX}`；选题已设为 `\tihao{C}`。

### 2.1 紧凑版（四问 25 页论文用）

完整版正文 14 页，适合作为独立 Q1 章节；若并入 25 页的四问总论文，使用紧凑版：

```bat
cd "C:\Users\admin\Desktop\亚太杯\math\ex1_work\q1_final\tex"
pdflatex main_q1_compact.tex
pdflatex main_q1_compact.tex
```

产物 `main_q1_compact.pdf` 共 12 页：封面摘要 1 页、目录 1 页、正文 9 页以内、参考文献 2 页（正文在第 9 页上半结束，参考文献自第 9 页开始）。正文保留 R1–R7 七个小节与全部核心证据（S1/S2 对比、两问决策键、形式化 DFA、Fpeak 混合比例、拍频假说、留一日期交叉验证、R6 交叉论证、R7 三层变量清单），但：

- 方法压缩为约 1.5 页，删除 PB 级实现细节（Newton/IRLS 零分布实现、S3 细节、PCA 敏感性、校准分箱等）；
- 保留表 1（8 个声学量）与表 2（基线/分类器/决策键），删除交叉论证表（F/P/E/半径数值改写进 R6 正文；完整表见中文报告表 5）；
- 保留 3 张图：图 1 为新的 8 面板描述统计图（宽 0.85），图 2 Fpeak 混合（宽 0.68），图 3 DFA 双标图（宽 0.68）；音频示例图从紧凑版移除、只保留在完整版，F_importance、F_calibration、F_crosswalk 仅保留在完整版与中文报告中；
- 讨论与局限各压缩约 30%，但保留全部影响解释的 caveat：v1 预印本、Q2 v2 撤回旧 256 m 右删失说法、结构标志接近标签定义、拍频斜率区间含 0、日期伪重复、Wilks λ = 0、校准区间偏宽；
- 紧凑版为排版目的把行距从模板的 1.38 调为 1.25，并收紧浮动体间距；完整版 `main_q1.tex` 未改动，严格保持模板默认。除行距与浮动间距外，两版使用同一 `apmcmthesis.cls`/`.cfg`、同一组图、同一组数值。

## 3 复现分析

环境见 `ex1_work/ENV.md`：`C:\ProgramData\Anaconda3\python.exe`（Python 3.14.6），numpy 2.4.6、pandas 3.0.3、scipy 1.18.0、scikit-learn 1.9.0、statsmodels 0.14.6、matplotlib 3.11.0。所有随机过程固定种子（模型 0、置换 20261129、bootstrap 0）。

一条命令跑完分析、交叉论证、音频校验与两版 tex 编译：

```bat
C:\ProgramData\Anaconda3\python.exe -I "C:\Users\admin\Desktop\亚太杯\math\ex1_work\run_ex1.py"
```

Q1 全流程（16 张 CSV、6 张图、`analysis_notes.md`；新增 `t11`–`t15` 已并入 `run_all.py`）：

```bat
C:\ProgramData\Anaconda3\python.exe -I "C:\Users\admin\Desktop\亚太杯\math\ex1_work\analysis\scripts\run_all.py"
```

快速冒烟测试（20 次置换，仅检查管道，不作结果）：

```bat
C:\ProgramData\Anaconda3\python.exe -I "...\analysis\scripts\run_all.py" --quick
```

交叉论证（重建 F/P/E、半径、排序，输出 `q1_crosswalk.csv` 等 7 张表与 `F_crosswalk.pdf`）：

```bat
C:\ProgramData\Anaconda3\python.exe -I "C:\Users\admin\Desktop\亚太杯\math\ex1_work\crosswalk\scripts\build_crosswalk.py"
C:\ProgramData\Anaconda3\python.exe -I "C:\Users\admin\Desktop\亚太杯\math\ex1_work\crosswalk\scripts\make_figure.py"
```

音频示例与脉冲率校验（输出图 1、图 2、`pulse_rate_estimates.csv`）：

```bat
C:\ProgramData\Anaconda3\python.exe -I "C:\Users\admin\Desktop\亚太杯\math\ex1_work\scripts\audio_figures.py" ^
  --audio-dir "C:\Users\admin\Desktop\亚太杯\题目\2026 APMCM Problem C\date" ^
  --data01 "C:\Users\admin\Desktop\亚太杯\math\2026APMCM_C_Q1Q3\data\raw\Data01_AfricanPenguins_seasurface_calls_acoustics.csv" ^
  --outdir "C:\Users\admin\Desktop\亚太杯\math\ex1_work\figures\audio"
```

检查输出完整性（行数、列名、关键值）：

```bat
C:\ProgramData\Anaconda3\python.exe -I "C:\Users\admin\Desktop\亚太杯\math\ex1_work\analysis\scripts\check_outputs.py"
```

## 4 核心结果（一页速览）

- 数据：108 条叫声，flat 44 / modulated 40 / two-voice 24；16 个录音日期；最大日期占 23.1%。
- 连续量上限：S1 最佳 ExtraTrees 52.78%（57/108），形式化 DFA 38.89%（Wilks λ = 0.8022，置换 p = 0.3796）。
- 结构模型：S2 最佳 logistic 回归 94.44%（102/108），GaussianNB 94.44%，DFA 90.74%（置换 p = 0.000999）。
- 两问决策键：has_F02 → two-voice，否则 has_pulse → modulated，否则 flat；94.44%（95% CI 89.81–98.15%），平衡准确率 0.95，与最佳 logistic 回归 108/108 预测一致。
- 正确零分布：多数类 40.74%，先验期望 35.25%，置换零均值 36.57%（S1）/36.55%（S2），95 分位 45.37%/44.44%；平衡 33.33% 仅作参照。
- Fpeak：低模比例 9.09% / 37.5% / 37.5%（Fisher flat–mod p = 0.003353，BH 0.01006）；高模中位 929.5 / 895 / 895 Hz（p = 0.1398）；21/108 条最强峰落在 F01 ±5% 内。
- 拍频假说：F02/F01 = 1.068–1.247；Δ 中位 29.5 Hz，PulseRate 中位 31.072 Hz，ρ = 0.472（置换 p = 0.0194），平均绝对差 7.663 Hz（置换 p = 0.0484）；斜率 0.2798（95% CI −0.2149 至 0.7746），R² = 0.0727——假说，非证明。
- 会话稳健性：留一日期 91.67%（99/108），比 LOOCV 低 2.78 个百分点。
- 交叉论证：E = 0.5 半径点估计 39.83 / 91.98 / 128.06 m（Q4 v2 等权 Fisher-z；Q1 PCHIP 重建为 39.70/89.12/128.84 m）；Q2 保真度点估计排序 mod > tv > flat，Q4 有效性点估计排序 tv > mod > flat，翻转仅提示性（Q2 v2 同估计量区间与 k-profile/model-form 范围、Q4 包络与权重敏感性见报告 §4.6）。
- 信息论（四分位离散化）：H(C) = 1.067939 nats；has_F02 / has_pulse 的 MI 为 0.529706 / 0.436464，连续量最高 F01 0.090849；NMI 0.496008 / 0.408697。
- 结构存在性 OR：F02 flat–tv 0.000229 [4.41×10⁻⁶, 0.011919]；PulseRate mod–tv 1.133333 [0.284992, 4.506953]（跨 1）。
- 决策键日期整群 bootstrap：94.44% [91.01%, 98.73%]（16 个日期，10,000 次），与逐叫声区间 [89.81%, 98.15%] 并列。

## 5 写作与统计口径

- 全文使用“第二基频”（second fundamental），不使用“二次谐波”。
- 不平衡三分类的随机水平用多数类 40.74% 与先验期望 35.25%；33.33% 只在明确标注“仅参照”时出现。
- Fpeak 一律按混合比例表述，不写成位置移动。
- 拍频结果一律写成假说，并注明斜率区间含 0、n = 20。
- Q2/Q3 使用官方类别标签，不声称已采用 Q1 的关键量；本文提供“候选变量与显式检验”。
- 94.44% 的定位是“验证标签的结构编码自洽”，不是“从无关声学量预测类别”；连续量单独的结果（52.78%/38.89%）才是独立检验。
- 元论文引用写作：Thiebault et al. 2026, *Open Research Europe* 6:343, version 1; peer review: awaiting peer review。

## 6 质量闸门对照

| 闸门 | 本包对应物 |
|---|---|
| G1 可复现 | `analysis/scripts/run_all.py`、`run_ex1.py`、固定种子、`ENV.md`、16 张 CSV + 6 张图 |
| G2 可追溯 | 中文报告附录 A（101 条：数值 → 文件 → 列/行）；`analysis_notes.md` |
| G3 统计有效 | 40.74%/35.25%/置换零分布；BH 校正；ε²、Cliff's δ、Wilks λ；结构性缺失不插补 |
| G4 要求覆盖 | 中文报告 4.1–4.7 与英文 1.3.1–1.3.7 逐条对应 R1–R7 |
| G5 外部一致 | `crosswalk/validation.csv`：F/P/E 与 Q4 逐格对齐（≤ 4.9×10⁻⁵）；半径采用 Q4 v2 点估计（与 Q1 PCHIP 重建相差 ≤ 2.86 m，口径差异见 `crosswalk/README_revision.md`） |
| G6 独立复核 | `audit/q1_audit.md`（旧版审计）、`analysis/scripts/check_outputs.py` |
| G7 写作质量 | 结论强度与证据匹配；局限单列；结构类比与功能等同分开 |
| A1–A12 | 科学叙事、互信息、两问决策键、DFA、正确零分布、校准、音频示例图、交叉论证、生态解释、可复现包、出版级图、中英双语写作 |

## 7 已知边界

- 完整版英文正文 14 页（5 图 3 表），略长于初拟的 6–8 页；紧凑版正文不超过 9 页（3 图 2 表），供 25 页四问总论文使用。APMCM 模板为 12 pt、1.38 倍行距、单栏，正文每页约 440 词；R1–R7 七个小节在保证可读字号的前提下难以进一步压缩。中文报告承担完整细节。
- `F_call_examples.pdf` 与 `F_call_spectra.pdf` 各只含每类 1 条示例，属于形态示意，不承担分布推断。
- 旧版 Q2 的 two-voice "256 m 右删失"说法已被 Q2 v2 撤回：256 m 处无观测保真度超过 0.5（tv n = 210，均值 0.279，最大 0.419），63 条旧"删失"重拟合均缺少 256 m 观测；Q2 的 mod/tv 先后仍是点估计倾向，Q4 的排序翻转只写为提示性。
- 元论文为第 1 版预印本，同行评审尚在进行；所有引用数值以该版本为准。
- 环境为 scikit-learn 1.9.0，提交基准为 1.9.1；LDA-S1 某一折的错类归属变化使逐类 F1 变动 ≤ 0.005，准确率不变。
