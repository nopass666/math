# Q4 independent verification — 2026 APMCM Problem C, Problem 4

- Verifier: Q4-V (independent; did not write the analysis or the report)
- Date: 2026-11-30
- Files verified: `q4_work/q4_final/Q4_REPORT.md` (01:21), `q4_work/q4_final/tex/06_q4_v2.tex` (01:21), `q4_work/q4_final/tex/main_q4.pdf` (01:21), `q4_work/analysis/*.csv` (00:59), `q4_work/q4_final/figures/*.pdf` (01:03).
- Independent recomputation script: `q4_work/verify/scripts/recompute_q4.py`; full log `q4_work/verify/recompute_out.txt` (0 warnings).
- Environment: `C:/ProgramData/Anaconda3/python.exe` (Python 3.14.6; numpy 2.4.6, pandas 3.0.3, scipy 1.18.0). PDF inspection with `pdfinfo`, `pdftotext`, `pdftoppm` (TeX Live 2026).
- No file under `q4_work/analysis/`, `q4_work/q4_final/` or tracked paths was modified; all new files are under `q4_work/verify/`.

## 0. Verdict

| Check | Result |
|---|---|
| Task-1 coverage (P4.1–P4.6) | **5 PASS + 1 PARTIAL** (P4.1 context is disclosed but not integrated) |
| Task-2 independent recomputation | **6/6 target groups PASS**; 36/36 decay-scenario cells PASS; 9/9 E=0.5 weight cells and 27/27 weight-scheme F radii PASS; 0 warnings |
| Task-3 traceability (Appendix A) | **29 PASS + 1 PARTIAL across the 30 A-entries** (A29 rounding; A20/A21 combined in the table below) |
| Task-4 red lines | **7/7 PASS** |
| Task-5 document quality | **PASS with minors** (8 body pages; 4 figures present; tables contained; every figure referenced) |
| Blockers | **0** |
| Biggest substantive discrepancy | **P4.1 context is not integrated**: the index and all headlines use `context="all"`; Q3's own context-specific P rows give E=0.5 radii far from the reported values (flat NC/22.8/82.2 m vs 39.83 m; mod 32.0/65.1/134.3 m vs 91.98 m; tv 52.7/121.0/131.1 m vs 128.06 m). |
| Largest numerical deviation | The `r -> 0.8r` claim "F falls 21.0–21.5%": rowwise mean values are **21.58 / 21.01 / 21.19%** and per-distance values span **20.07–22.32%**. The conclusion ("slightly more than 20%") survives; the stated upper bound is 0.08 pp too low. |

## 1. Coverage matrix (P4.1–P4.6)

Chinese report = `q4_work/q4_final/Q4_REPORT.md`; English tex = `q4_work/q4_final/tex/06_q4_v2.tex`.

| Requirement | Chinese report evidence | English tex evidence | Verdict | Basis |
|---|---|---|---|---|
| **P4.1** index + ecological weighting explanation, integrating fidelity, response probability and context | §4.1 `Q4_REPORT.md:174-209`; index `:104-108`; weights `:110-118`; context disclosure `:88-92`; Table 1 `:37-42` | P4.1 `06_q4_v2.tex:140-167`; index/weights `:58-80`; context `:40-48` | **PARTIAL** | Index `E=F×P` and the equal/Q1-information/entropy weights are explained ecologically and quantitatively. But the index is **context-free**: `context="all"` is Q3's model with the context term dropped, not a context-conditioned or context-weighted index (`Q4_REPORT.md:88-92`; `06_q4_v2.tex:40-48`). No context-specific E, radius or sensitivity is reported in §3.5/§4.1; context appears only descriptively in EXP3 (`Q4_REPORT.md:291`) and CON5 (`:313`). The requirement explicitly says "整合…情境". See §2.4 below for the computed context-specific radii. A second simplification: the behavioural factor is the single group-level **any-response** probability, not the eight response-combination probabilities that Q3 models (`q3_work/fix/q3_combo_v2.csv`; Q4 uses them only in EXP6, `Q4_REPORT.md:297`). The choice is defensible only if justified by Q3's non-significant context test (`q3_work/analysis/q3_hurdle_tests.csv:4`, context 2 df p=0.187; `q3_work/fix/q3_logit_v2.csv:5-6`, commuting p=0.693, searching p=0.228), which the Q4 report does not cite. |
| **P4.2** effective radius or expected responders at typical group size | §3.1 `:124-130`; §3.4 `:148-154`; §4.2 `:211-235`; Tables 5–6 `:217-233` | Methods `:85-125`; P4.2 `:229-260`; Tables 3–4 `:274-311` | **PASS** | Both answers are given: E=0.5 radii (39.83/91.98/128.06 m with P-only and F/P upper bounds and lower-status), F recognition radii (9 finite values + ranges + CI), and responders at d* for N=8 (NP upper bound, q=0.3, independent-bird inversion; N×q grid 0.61–11.13). `NP` is correctly labelled an all-or-none upper bound (`Q4_REPORT.md:15,225`; `06_q4_v2.tex:118-125,253-260`). |
| **P4.3** sensitivity to observed responding proportion and related assumptions | §3.4 `:148-154`; §3.5 `:158-164`; §4.3 `:237-241` | Methods `:113-125`; P4.3 `:313-332` | **PASS** | q∈{0.3,0.5,0.7,1.0}, N∈{3,8,15}, independent-bird inversion, and the explicit statement that q is a scenario, not an estimate, because Data02's VR columns are not individual counts (27/139 call rows exceed `Npenguins`). The context dimension is the one sensitivity not run (covered under P4.1). |
| **P4.4** recognition threshold 0.5→0.6/0.7 or correlations down 5–20%; radius and response-probability changes | §3.5 `:162`; §4.4 `:243-281`; Tables 7–8 `:247-273`; Figures 3–4 `:275-277` | Methods `:127-135`; P4.4 `:334-376` | **PASS** | F-threshold scenarios (0.5/0.6/0.7 × 0/5/10/20% decay) and E=0.5 decay scenarios are separated, with point/range/P-upper/F-P-upper values. The report explicitly states P is held at its Q3 v2 point curve in the decay scenarios (zero within-scenario change by construction) and reports the context-free P gradient 18.2/15.8/13.0% as reference (`Q4_REPORT.md:281`; `06_q4_v2.tex:368-376`). The 20% equivalence is correctly given as F=0.625, not 0.7 (`Q4_REPORT.md:245`; `06_q4_v2.tex:345-348`). |
| **P4.5** future playback-experiment improvements for sample limitations | §4.5 `:283-299` | P4.5 `:378-415`; Table 5 | **PASS** | Seven experiments (EXP1–EXP7), each with a numeric basis, applicability condition and limitation; bases checked against Data02/Q3. |
| **P4.6** foraging-habitat protection advice from acoustic-disturbance control, with conditions/limits | §4.6 `:301-317` | P4.6 `:417-460`; Table 6 | **PASS** | Seven conservation measures (CON1–CON7): habitat screening by radius, vessel-speed/routing and noise limits as a precautionary scenario, no playback deterrent, monitoring, scope restrictions, uncertainty reporting, and E=0.6/0.7 semantics. Every measure has conditions and limitations; no measured causal noise/vessel effect is claimed. |

## 2. Independent recomputation

### 2.1 Target values required by the verification brief

All values below were recomputed from the primary inputs (`q2_selected_parameters_v2.csv`, `q3_presp_v2.csv`; for the weight sensitivity, the raw Data03–Data11 correlation matrices) with the verifier's own code, not by re-running `build_q4_v2.py`.

| # | Claim | Claimed value (rounded as in the brief/report) | Independent value | Difference vs full-precision CSV | Verdict |
|---|---|---|---|---|---|
| 1 | E=0.5 effectiveness radii, 5–200 m | flat 39.83, mod 91.98, tv 128.06 m | 39.825460, 91.979057, 128.060631 m | +4.6e-8, +4.0e-8, +3.0e-6 m | **PASS** |
| 2 | F recognition radii at F=0.5/0.6/0.7 | flat 92.5/70.9/48.9; mod 144.6/121.0/93.6; tv 131.8/129.9/127.2 m | 92.4593/70.9023/48.8756; 144.6498/121.0294/93.5884; 131.7696/129.8562/127.1697 m | < 1.5e-12 m (analytic inverse) | **PASS** |
| 3 | Weight sensitivity at E=0.5 | equal 39.8/92.0/128.1; Q1-info 47.1/100.4/128.9; entropy 18.8/66.5/92.7 m | equal 39.8255/91.9791/128.0606; Q1-info 47.0893/100.3869/128.9122; entropy 18.7923/66.5032/92.6506 m | < 1e-11 m | **PASS** |
| 4 | 20% decay, point E(5 m) | flat 0.4759, mod 0.4989, tv 0.4894 | 0.475913, 0.498933, 0.489368 | < 1e-16 | **PASS** |
| 5 | 20% decay, P-upper radii | 36.5/82.1/126.8 m | 36.5034/82.0819/126.7659 m | < 1.2e-7 m | **PASS** |
| 6 | 20% decay, joint F/P-upper radii | 42.4/127.8/127.9 m | 42.4079/127.7991/127.9249 m | < 1e-12 m | **PASS** |
| 7 | Responders at d*, N=8, q=1 | 5.42/5.67/5.94 | 5.42124/5.67452/5.93567 | < 1.5e-8 | **PASS** |
| 8 | Responders at d*, N=8, q=0.3 | 1.63/1.70/1.78 | 1.62637/1.70236/1.78070 | < 4.5e-9 | **PASS** |
| 9 | Independent-bird expected count, N=8 | 1.06/1.14/1.25 | 1.05568/1.14484/1.24616 | < 6.2e-9 | **PASS** |
| 10 | E=0.6 flat unreachable; E=0.7 all unreachable | max E 0.595/0.624/0.612 | flat max 0.594892 (<0.6); E=0.7 maxima 0.594892/0.623666/0.611710 | exact | **PASS** |

The "Claimed" column is the rounded value used in the brief/report; the difference is computed against the full-precision value in the named CSV (e.g. flat E=0.5 is 39.82545995455029 in `q4_radius_v2.csv`, not exactly 39.83).

Notes:
- The E=0.5 radii are insensitive to the P interpolation: linear-vs-PCHIP differences are −0.001/−0.030/−0.005 m (script §2).
- `P(d*)` for tv differs by 1.9e-9 from the CSV because the filed d*=128.0606307 m and the independently solved root 128.0606337 m differ by 3e-6 m; this is root tolerance, not a value disagreement (script §6). Rounding to 0.678/0.709/0.742 is exact.

### 2.2 Additional recomputation (beyond the required targets)

| Check | Result |
|---|---|
| Index table `q4_index_v2.csv` vs recomputed F, P, E, F_low/F_high, E_low/E_high (39 rows) | max abs diff **8.3e-17** |
| Equal-weight composite vs shipped `q2_composite_v2.csv` (3 × 300 × 7) | max abs diff **2.2e-16** |
| Own multistart WLS fit of all 9 scheme × call-type composites vs reported `sse_weighted` | identical to 8 decimals; reported parameters are at the WLS optimum (script §4b) |
| Recognition radius ranges from 23/159/164 candidate curves vs `q4_recognition_v2.csv` | all 18 range endpoints within **3e-11 m**; `n_f_candidates` 23/159/164 reproduced |
| F-threshold × decay scenarios (`q4_scen_v2.csv`, 36 cells: point + low + high + status) | **36/36 cells OK**; no mismatch |
| E=0.5 × decay scenarios (`q4_scen_e_v2.csv`, 12 cells) | all point/P-upper/joint-upper values match; 20% point radii NC |
| Data02 raw counts: 139 call/139 control; call types 48/33/58; N median 8, quartiles 3/15, range 1–40; 150 m 8 trials/6 any/1 heads; 200 m 5/5/1; context 19/36, 35/65, 36/38; 27/139 VR > N; 12 dates | all exact |
| 0/139 exact 95% upper bound | 0.026190 = 2.62% |
| q3_rate_v2: any 90/139 vs 18/139; approach 23/139 vs 0/139; p-values | exact |
| Old 7-node PCHIP artifacts | 66.3598/123.8904/173.9521 m and 36.6713/80.5942/111.3681 m reproduced from `data_derived/q2_fit.csv` + `q3_presp.csv` |
| Input snapshot hashes (`q4_input_snapshot.csv`, 10 files) | all 10 SHA-256 prefixes match current files |

### 2.3 The r → 0.8r claim (A29)

The report states F "falls by about 21.0–21.5%" when correlations are rescaled as r→0.8r before recomputing the Fisher composite (`Q4_REPORT.md:166,245,349`; `06_q4_v2.tex:134,514`). Independent recomputation from Data03–Data11:

| Call type | Rowwise mean decline | Ratio-of-distance-means decline (4→256 m) |
|---|---:|---|
| flat | 21.58% | 22.08, 21.96, 21.99, 22.32, 21.78, 20.45, 20.07% |
| mod | 21.01% | 21.10, 21.07, 21.00, 21.48, 21.38, 20.97, 20.11% |
| tv | 21.19% | 20.81, 21.43, 21.22, 21.53, 21.55, 21.27, 20.37% |

The mean claim should read **21.0–21.6%** (not 21.0–21.5%), and the per-distance range is **20.1–22.3%**. The conclusion that E'=(1−δ)E is slightly optimistic survives. This is the largest numerical deviation found; it is minor.

### 2.4 Context-specific E=0.5 radii (P4.1 gap)

Q3 v2 provides context-specific P rows (`q3_work/fix/q3_presp_v2.csv:2-118`, contexts after/commuting/searching) and a separate context-free `all` model (`:119-157`). Recomputing E=F×P with the primary F and each context-specific P curve gives:

| Call type | after | commuting | searching | `all` (reported) |
|---|---:|---:|---:|---:|
| flat | **NC** (E(5)=0.4956) | 22.81 m | 82.15 m | 39.83 m |
| mod | 32.03 m | 65.05 m | 134.26 m | 91.98 m |
| tv | 52.68 m | 120.95 m | 131.13 m | 128.06 m |

The context-free P gradient (13–18% over 5–200 m) also understates the context-specific gradients (4.1–23.4%). This is the quantitative basis for the P4.1 PARTIAL: the report's headline radii are marginal values, not context-robust values, and no context-stratified E/radius is reported. Q3's context test is non-significant (p=0.187), so marginalisation is defensible, but that justification is absent from Q4.

## 3. Traceability (Appendix A)

Appendix A contains A1–A30 (30 entries). I checked all 30; 29 PASS and 1 PARTIAL. A20 and A21 are combined into one row below. "Source" is the file/column named in the appendix.

| Row | Claim checked | Source | Result |
|---|---|---|---|
| A1 | F parameters (L,U,k,d50) | `q4_sensitivity.csv` weight_scheme=equal; `q2_selected_parameters_v2.csv` | **PASS** (agrees to <1e-9) |
| A2 | 23/159/164 F curves | `q4_radius_v2.csv` `n_f_candidates` | **PASS** (23/159/164; primary 1 + 3 forms + 19/155/160 profile refits) |
| A3 | P 13 distances 5–200 m, in_support | `q3_work/fix/q3_presp_v2.csv` context=all | **PASS** (13 distances, all `in_support=True`) |
| A4 | Table 3 F/P/E/envelopes | `q4_index_v2.csv` at 5/50/100/200 | **PASS** (all 12 rows × 7 columns) |
| A5 | E=0.5 radii 39.83/91.98/128.06 | `q4_radius_v2.csv` threshold=0.5 | **PASS** |
| A6 | P-only 66.5/125.0/130.5; F/P upper 73.6/140.1/175.2 | `q4_radius_v2.csv` `radius_p_high`/`radius_high` | **PASS** (66.5304/125.0372/130.4861; 73.6332/140.0743/175.2330) |
| A7 | Lower not crossed; E_low(5) 0.411/0.423/0.472 | `q4_radius_v2.csv` | **PASS** (0.411291/0.422540/0.472116; all `not_crossed`) |
| A8 | F=0.5/0.6/0.7 radii and ranges | `q4_recognition_v2.csv` | **PASS** (all 9 point + 18 range endpoints) |
| A9 | Same-estimator CIs | `q4_recognition_v2.csv` vs `q2_distance_table_v2.csv` | **PASS** (max diff 0) |
| A10 | d* P=0.678/0.709/0.742; R scenarios | `q4_responders_v2.csv` at_d_star=True | **PASS** (with 1.9e-9 root-tolerance note) |
| A11 | Weight sensitivity E=0.5/F=0.7 | `q4_sensitivity.csv` | **PASS** (all 18 radii) |
| A12 | Entropy cuts 52.8/27.7/27.7% | `q4_sensitivity.csv` | **PASS** (52.81/27.70/27.65%, rounding) |
| A13 | E=0.6/0.7 reachability | `q4_radius_v2.csv` | **PASS** (flat 0.6 NC; 0.7 all NC; mod/tv 0.6 34.10/49.69 m) |
| A14 | F threshold × decay radii | `q4_scen_v2.csv` | **PASS** (36/36 cells including ranges) |
| A15 | E=0.5 × decay point/P-up/F-P-up | `q4_scen_e_v2.csv` | **PASS** (12/12 cells) |
| A16 | 20% E(5)=0.4759/0.4989/0.4894; mod margin 0.00107 | `q4_scen_e_v2.csv` | **PASS** (0.00106728) |
| A17 | 20% equivalent F threshold 0.625 | `q4_scen_v2.csv` `scaled_threshold` | **PASS** (0.625) |
| A18 | P decline 18.2/15.8/13.0%; F decline 75.3/61.6/63.6% | `q4_index_v2.csv` 5→200 m | **PASS** (18.179/15.770/13.013%; 75.291/61.614/63.604%) |
| A19 | Npenguins median 8, quartiles 3/15, range 1–40 | Data02 raw | **PASS** |
| A20/A21 | 7 EXP + 7 CON numeric bases | `q4_recommendations.csv` + Q3/Data02 | **PASS** (14/14 rows; spot-checked 150/200 m, distance matching, tracks, design effect, combo cells, latency, ORs) |
| A22 | 0/139 approach; exact upper 2.62% | `q3_rate_v2.csv` | **PASS** (0/139; 0.026190) |
| A23 | 64.7% vs 12.9%, RD +51.8 pp, p=7.75e-20 | `q3_rate_v2.csv` | **PASS** (90/139, 18/139, 0.517986, 7.7477e-20) |
| A24 | 150 m 8 trials/6 any/1 heads; 200 m 5/5/1 | Data02 raw | **PASS** |
| A25 | 90/139 distance mismatch; 49 exact; median 20 m | `q3_distance_matching.csv` | **PASS** |
| A26 | 28 tracks 11/7/10; DE 1.13 (0.70–2.09) | `q3_track_inventory.csv`; `q3_cluster_sensitivity.csv` | **PASS** (excluding the aggregate "all" row; DE from `p_none_call` row) |
| A27 | 10 input hashes/rows | `q4_input_snapshot.csv` | **PASS** (all 10 current) |
| A28 | Old-grid artifacts 66.36/123.89/173.95 and 36.67/80.59/111.37 | `q4_radius_v2.csv`; `q4_scen_e_v2.csv` | **PASS** (independently reproduced from old Q2/Q3 files) |
| A29 | r→0.8r F decline 21.0–21.5% | audit §1.6; q2 composite | **PARTIAL**: rowwise means 21.58/21.01/21.19%; per-distance 20.07–22.32%. The range should be 21.0–21.6% for the mean claim. |
| A30 | Four figures' data | `build_q4_v2.py`; figure PDFs | **PASS** (all four files present; hashes identical in `analysis/figures` and `q4_final/figures`) |

## 4. Red lines

| Red line | Evidence / quote | Verdict |
|---|---|---|
| E called a probability | The deliverables say the opposite repeatedly: `Q4_REPORT.md:50` "E 是两个有界因子的乘积…不是任何事件的概率"; `:58` "E 是指数，不是概率"; `:108` "不能写'通信成功的概率是 0.6'"; `:343` "E 不是概率"; `06_q4_v2.tex:66` "$E$ is not the probability of any event"; `:493-494` "$E$ is an index, not a probability". The abstract also says "$E$ is a dimensionless index, not a probability" (`main_q4.tex:33`). | **PASS** |
| E=0.6/0.7 called recognition thresholds | The deliverables explicitly deny it: `Q4_REPORT.md:17` "这些是补充的 E 水平诊断，不是识别阈值"; `:130` "E=0.6/0.7 只作为补充诊断…不作为识别阈值"; `:317` "CON7 不把 E=0.6/0.7 当识别阈值"; `06_q4_v2.tex:92-94` "supplementary E-level diagnostics …, not recognition thresholds"; `:362-366`; `:457` "Do not use E=0.6/0.7 as recognition thresholds". The problem-statement phrase "识别阈值 0.5→0.6/0.7" at `Q4_REPORT.md:11` is immediately mapped to F radii. | **PASS** |
| Any ">=256 m" right-censoring claim | No such claim. The deliverables say the opposite: `Q4_REPORT.md:98-100` "4 m 与 256 m 没有 P 支持…200 m 之外不写任何 E 或 P 结论"; `:348` same; `06_q4_v2.tex:51-56` "no E value, P value or E-based radius is reported at 4 m or 256 m"; `:508-510`. The only "censor" mentions are observation-window censoring for latency (`Q4_REPORT.md:289`; `06_q4_v2.tex:407`), not distance. | **PASS** |
| "Structural zero / impossible" for 0/139 approach controls | The deliverables explicitly call it a sample zero: `Q4_REPORT.md:21` "样本零…不是结构不可能"; `:309` "是样本零而非不可能"; `:347` "样本零…不是结构不可能"; `06_q4_v2.tex:434` "a sample zero, not a structural impossibility"; `:505-507`. | **PASS** |
| "20% decay = all communication fails" without the upper-envelope caveat | The deliverables explicitly reject that wording and give upper envelopes: `Q4_REPORT.md:61` "不把点估计的'不跨越'写成'通信失败'"; `:264` "**不能**写成'20% 衰减使所有通信失败'" with P-upper 36.5/82.1/126.8 m and F/P upper 42.4/127.8/127.9 m; `06_q4_v2.tex:352-358` "not an uncertainty-robust one… It is not true that all communication fails"; `:544-547`. | **PASS** |
| Causal claims for vessel/noise | No measured causal claim. `Q4_REPORT.md:21` "不声称噪声、船只或回放对适合度有已测因果效应"; `:307` "仅在'噪声通过降低跨表示相关性起作用'的情景下…20% 是压力测试，不是估计的噪声效应"; `:337` "所有噪声/衰减结论都是情景，不是剂量—反应"; `06_q4_v2.tex:421` "not measured causal effects"; `:428-433` "The data contain no noise, vessel or sea-state measurement… if noise acts by reducing…"; `:480` "neither is a causal fitness threshold". | **PASS** |
| 150 m described as "1 response event" | No such wording. The deliverables distinguish any-response from heads-up: `Q4_REPORT.md:287` "任一响应 6/8（2/3、2/3、2/2），抬头仅 1/8（0/3、0/3、1/2）"; `06_q4_v2.tex:384-387` "six any-responses (6/8) but only one heads-up event (1/8)"; table `:406` same. The old audit's "1 response event" error is fixed. | **PASS** |

## 5. Document quality

| Item | Evidence | Verdict |
|---|---|---|
| PDF page count | `pdfinfo main_q4.pdf` → **Pages: 10**; body pages are numbered **"Page 1 of 8" … "Page 8 of 8"** (`pdftotext`); front matter = summary sheet + TOC. Target 8 body pages. | **PASS** |
| Figures present | 4 PDFs in `q4_work/q4_final/figures/`; SHA-256 identical to `q4_work/analysis/figures/` copies. English PDF embeds Fig. 1 (`F_index_v2.pdf`) and Fig. 2 (`F_radius_v2.pdf`); Figs. S1/S2 (`F_scen_v2.pdf`, `F_scen_e_v2.pdf`) are cited at `06_q4_v2.tex:375-376`. Chinese report embeds all four (`Q4_REPORT.md:209,235,275,277`). | **PASS with minor**: S1/S2 are referenced but not embedded in the English PDF (they exist as separate files). |
| Figure legibility | All four render legibly at figure scale. Fig. 1 is included at 0.76\textwidth (`06_q4_v2.tex:171`); its in-panel annotations are small (marginally legible at a 110-dpi page render) but duplicate Table 1 values. | **PASS with minor** |
| Tables not overflowing | 6 English tables, 8 Chinese tables; all are within the text block in the rendered pages. `main_q4.log` has 16 overfull hboxes, max **5.16 pt**, all inside p-column table cells (Tables 5–6); no page-margin overflow. | **PASS with minor** |
| Every figure referenced | Chinese: Figs. 1–4 all cited. English: Fig. 1 (`:143`), Fig. 2 (`:232`), Figs. S1/S2 (`:375-376`). | **PASS** |
| Tables referenced | English Tables 1–6 and Chinese Tables 1–8 are all cited in text. | **PASS** |
| Placeholders | No TODO/XX placeholders in either deliverable. The only template placeholder is the team number `apmcm263XXXXX` (`main_q4.tex:14`; summary page). | **PASS with minor** (team number field) |
| Chinese report length | 9,117 CJK characters, consistent with README "~9,100". | **PASS** |

## 6. Prioritized issues

### Blockers

**None.** All six required recomputation groups match the deliverables; all 36 scenario cells match; all seven red lines pass; the PDF has 8 body pages; no numerical or semantic blocker was found.

### Major

1. **P4.1 context is disclosed, not integrated (coverage PARTIAL).**
   - Evidence: `Q4_REPORT.md:88-92` defines `context="all"` as a context-free marginal logit ("模型把情境项去掉后的边际化"); `06_q4_v2.tex:40-48` says the same. No context-specific E/radius appears in §3.5 or §4.1; context enters only in EXP3/EXP5/CON5 descriptively (`Q4_REPORT.md:291,313`). The behavioural factor is also the single any-response probability, not Q3's eight response-combination probabilities (`q3_work/fix/q3_combo_v2.csv`), which Q4 uses only for EXP6 (`Q4_REPORT.md:297`).
   - Impact: Q3's context-specific P rows (`q3_presp_v2.csv:2-118`) give E=0.5 radii of flat **NC/22.81/82.15 m**, mod **32.03/65.05/134.26 m**, tv **52.68/120.95/131.13 m**, versus the reported context-free 39.83/91.98/128.06 m. The headline flat radius is not context-robust: in the "after" context, E(5)=0.4956 and E never reaches 0.5.
   - Mitigation: Q3's context effect is not significant (`q3_hurdle_tests.csv:4`, p=0.187; `q3_logit_v2.csv:5-6`), so a marginal index is defensible; but the Q4 report does not cite this justification or report a context sensitivity. Adding either would close the gap.
   - This is a requirement-coverage issue, not a numerical error in any reported value.

### Minor

1. **`r→0.8r` range is slightly too narrow.** A29/the report state 21.0–21.5%; rowwise means are 21.58/21.01/21.19%, and per-distance values span 20.07–22.32%. The qualitative conclusion (F falls slightly more than 20%) is correct; the upper bound should be 21.6%.
2. **Traceability overstatement.** `Q4_REPORT.md:5` says all numbers are traceable to "8 个 CSV" in `q4_work/analysis/`; Appendix A itself cites Q3 files and Data02 for A19 and A22–A26, and `q4_input_snapshot.csv` is a ninth CSV. Recommendation bases also live in Q3/Data02. The appendix is accurate; the opening sentence is not.
3. **tv joint F/P upper bound is driven by a poorly fitting model form.** The 175.2 m joint upper (`q4_radius_v2.csv`) comes from the anchored logistic3 curve (weighted SSE 0.01983 vs 0.00719 for logistic4; `q4_work/analysis/notes.md:166-172`). The main report labels the envelope "conservative" and reports the P-only 130.5 m separately, but does not flag the poor fit of the driving model. This could overstate the precautionary buffer if readers use 175.2 m.
4. **Figure 1 is small in the English PDF.** 0.76\textwidth with in-panel annotations; legible at zoom but marginal in print. Values are duplicated in Table 1, so no information is lost.
5. **Supporting figures S1/S2 are not embedded in the English PDF.** They are referenced at `06_q4_v2.tex:375-376` and exist in `q4_final/figures/`; the English PDF is not self-contained for those two figures. The Chinese report embeds all four.
6. **P-only lower crossing for tv is not mentioned.** `q4_radius_v2.csv` has `radius_p_low=49.165 m` for tv (a non-monotone CI pocket), while the report says only that the joint lower envelope is not identified. The statement is correct for the joint envelope; the P-only nuance is in `notes.md:214-218` but not the main report.
7. **"Spectral similarity" shorthand.** F is a composite of spectrogram, amplitude-spectrum and envelope correlations (`Q4_REPORT.md:74`; `06_q4_v2.tex:26-28`), not purely spectral. The text explains the three representations elsewhere; the shorthand is minor.
8. **Team-number placeholder** `apmcm263XXXXX` remains in `main_q4.tex:14` and on the summary page. If this is a submission copy, fill it (or confirm anonymous-review formatting).

## 7. Reproduction

```bash
cd "c:/Users/admin/Desktop/亚太杯/math"
C:/ProgramData/Anaconda3/python.exe -I q4_work/verify/scripts/recompute_q4.py
# writes q4_work/verify/recompute_out.txt (0 warnings)

pdfinfo q4_work/q4_final/tex/main_q4.pdf | grep Pages
pdftotext -layout q4_work/q4_final/tex/main_q4.pdf - | grep "Page .* of 8"
```

The verification script reads only primary inputs (Q2 v2 parameters/profiles, Q3 v2 predictions, raw Data02–Data11) plus the Q4 CSVs under test. It does not import or execute `q4_work/analysis/build_q4_v2.py`.

## 8. Verification artifacts

| Path | Content |
|---|---|
| `q4_work/verify/scripts/recompute_q4.py` | Independent recomputation script (index, radii, weights, scenarios, responders, Data02 counts, context check, old-grid artifact reproduction) |
| `q4_work/verify/recompute_out.txt` | Full recomputation log, 0 warnings |
| `q4_work/verify/pages/*.png` | Rendered `main_q4.pdf` pages (110 dpi) for layout inspection |
| `q4_work/verify/figs/*.png` | Rendered Q4 figures (150 dpi) for legibility inspection |
| `q4_work/verify/verification.md` | This report |
