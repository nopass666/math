# Q2 最终交付包 —— 2026 APMCM C 题 问题二（v2 修正版）

本目录是问题二（非洲企鹅三类海面叫声的传播退化、分级有效距离与行为层可识别性）的最终交付物。全部数值来自 `q2_work/model_v2/` 的 CSV；修正依据是 `q2_work/audit2/q2_audit_v2.md` 的 BL1–BL6 与 M1–M10。中文报告附录 A 给出 59 条数值溯源，逐条映射到 CSV 的列/行。

## 1 交付物地图

| 路径 | 内容 |
|---|---|
| `Q2_REPORT.md` | 中文获奖级报告（约 1.0 万汉字）：摘要、7 节正文、P2.1–P2.6 逐条、附录 A 数值溯源（T01–T56）、附录 B 复现命令、附录 C 文件清单 |
| `tex/main_q2.tex` | 英文论文主文件（APMCM 模板）：标题、摘要、关键词、目录、正文 `\input`、参考文献 |
| `tex/04_q2_v2.tex` | 英文论文正文：P2.1–P2.6 各有独立小节，3 图 2 表 |
| `tex/apmcmthesis.cls`、`tex/apmcmthesis.cfg` | 官方模板类文件（从题目模板目录原样复制） |
| `tex/main_q2.pdf` | 编译产物（pdflatex 两次，exit 0；共 10 页：摘要 1 页 + 目录 1 页 + 正文 8 页，参考文献在正文第 8 页） |
| `figures/F5_v2.pdf` | 合成保真度、logistic 拟合与 k-profile 带 |
| `figures/F6_v2.pdf` | 三阈值有效距离：点 + 同估计量 CI + k-profile + 模型形式 |
| `figures/F_behavior_effects.pdf` | 行为层：呼叫对对照 OR 与呼叫内 β_F |

`figures/` 中的 3 张图原样复制自 `q2_work/model_v2/figures/`，未改数值。

## 2 编译英文论文

要求：TeX Live（本包在 TeX Live 2026 / pdfTeX 3.141592653-2.6-1.40.29 下编译通过）。模板使用 `CJK` + `newtxtext`/`newtxmath` 的 pdflatex 路径，正文为纯 ASCII LaTeX。

```bat
cd "C:\Users\admin\Desktop\亚太杯\math\q2_work\q2_final\tex"
pdflatex main_q2.tex
pdflatex main_q2.tex
```

必须在 `tex/` 目录内编译：`\input{04_q2_v2.tex}` 与 `\graphicspath{{../figures/}{figures/}}` 均相对于该目录解析。当前产物 `main_q2.pdf` 共 10 页：摘要 1 页、目录 1 页、正文 8 页（含参考文献）。正文为紧凑排版：11 pt、单倍行距、浮动体间距 7 pt，这是为满足"正文 7–8 页"的目标而设置；摘要仍为模板默认 12 pt。

若要改参赛编号，编辑 `main_q2.tex` 中的 `\baominghao{apmcm263XXXXX}`；选题已设为 `\tihao{C}`。

## 3 复现分析

环境：`C:\ProgramData\Anaconda3\python.exe`（Python 3.14.6），numpy 2.4.6、pandas 3.0.3、scipy 1.18.0、matplotlib 3.11.0。

一条命令从 `2026APMCM_C_Q1Q3/data/raw/Data02–11` 与 `data_derived/q3_logit.csv` 生成 `q2_work/model_v2/` 下的全部 CSV 与 3 张图：

```bat
C:\ProgramData\Anaconda3\python.exe -I "C:\Users\admin\Desktop\亚太杯\math\q2_work\model_v2\run_all.py"
```

原始数据只读；`q2 yazeli/` 上游包未被修改。声学 bootstrap 每类 2,000 次；行为联合 bootstrap 按 expID 1,000 次或按回放音轨 500 次；随机种子固定。

## 4 与旧版的关键差异

| 项目 | 旧版 | v2（本包） |
|---|---|---|
| 点估计 vs 区间 | 加权点 + 非加权逐重复分位 | 同估计量 bootstrap（2,000 次），复现层散布单列 |
| tv 0.5 区间 | 130.1–≥256 m，标"右删失" | 131.68–131.86 m（同估计量）；k-profile 128.06–204.09；模型形式 131.76–173.05 |
| 256 m | "≥256 m 右删失" | 三类均有观测（n=290/300/210，最大 0.317/0.386/0.419，无 >0.5）；撤回删失表述 |
| k | 5 位小数（0.44028） | 2 位有效数字（0.44）+ profile 0.0062–>50 |
| 行为 β_F | 4.14/2.71/6.33 解释为保真度效应 | 仅 call-vs-control 可识别；呼叫内 β_F = −1.61/2.33/4.98（p=0.189/0.068/0.065） |
| 行为距离的 k 敏感性 | 未量化 | `q2_behavior_distance_k_sensitivity.csv`：抬头 flat 86.7–135.8、mod 149.6–193.4（上端 >200）、tv 140.2–177.7（上端 >200）；接近 43.6–69.7 / 72.3–128.0 / 81.8–129.8；vocal 不可估计 |
| vocal 联合距离 | 88.3/143.3/132.3 m | 不可估计（非正斜率） |
| 模型计数 | 17 | 16 个不同模型（logistic3_anchor = logistic3_upper1） |
| 完整案例 | 一项敏感性 | 与等权逐格相同（最大绝对差 = 0），非独立敏感性 |

## 5 验收自检

- `tex/main_q2.pdf` 编译：pdflatex 两次，exit 0；共 10 页，正文 8 页。
- P2.1–P2.6：中文报告 4.1–4.6 与英文正文 2.1–2.6 各有独立小节。
- 附录 A：T01–T59 数值溯源表，覆盖报告全部头条数字。
- 无过度声称：vocal 不作保真度效应；vocal 联合距离标"不可估计"；抬头/接近标"模型依赖的弱倾向"；Q3 距离 OR 全零、不作验证；256 m 只写观测外推；同估计量 CI 不冒充全部不确定性。
- 数值核对：197 项逐值断言对照 CSV 通过（6 项为 0.05 m 的一位小数舍入）。

## 6 已知边界

- 声学权重情景（envelope-only 等）不在 v2 修正包内；本包不作为结论引用。
- Q3 的 50% 交叉距离是线性外推，只用于对账，不作为"实测行为距离"。
- 行为层是观察性的，群规模未随机化；联合距离只作探索性情景，且其 bootstrap 区间条件于 point-k 分支；k-profile 边界敏感性见 `q2_behavior_distance_k_sensitivity.csv`。
- 300 行无录音/批次标识，同估计量 bootstrap 是"可交换重复"的近似。
