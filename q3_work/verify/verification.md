# Q3 Independent Verification — 2026 APMCM Problem C, Problem 3

- **Verifier:** Q3-V (independent; did not write the Q3 analysis, CSVs or report).
- **Date:** 2026-11-29.
- **Verdict (post-fix, 2026-11-30):** **PARTIAL PASS — one residual.** No blockers; every recomputed headline number still matches; 10 of 11 first-pass items are **CLOSED**. **V-M2 remains OPEN in one artefact: the legend inside `q3_final/figures/F_combo_model.pdf` still says “true RRR = infinity”** (all body text, the TeX caption and the README are fixed). Regenerate that figure legend and the package is PASS. See Section 9.
- **Environment:** `C:/ProgramData/Anaconda3/python.exe` (Python 3.14.6; numpy 2.4.6, pandas 3.0.3, scipy 1.18.0, statsmodels 0.14.6).
- **Data:** `2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv` (278 × 40).
- **Independence:** two new scripts written for this audit —
  `q3_work/verify/scripts/verify_q3.py` and `q3_work/verify/scripts/verify_track_de.py` — read the raw CSV only; they do not import or call any `q3_work/analysis/` or `q3_work/fix/` code. Committed CSVs were opened only for comparison.
- **Logs:** `q3_work/verify/verify_run.log`, `q3_work/verify/track_de_run.log`.
- **Constraints respected:** nothing outside `q3_work/verify/` was written; no tracked file was modified. The authors' pipelines were not re-run because they write into `q3_work/fix/` and `q3_work/analysis/` (read-only for this audit); independent recomputation covers the headline numbers instead.

---

## 0. What was checked

1. Requirement coverage P3.1–P3.6 in both the Chinese report and the English TeX.
2. All 36 Appendix-A traceability items (A36 was added by the fix; Section 2).
3. Independent recomputation of 22 headline statistics from Data02 (Section 3).
4. All seven red lines, both deliverables (Section 4).
5. Data consistency: 278 rows / 139 expIDs, 28 tracks, four vocal inconsistencies, five approach latency-only rows, 60 s ceiling, structural zeros (Section 5).
6. Document quality: page count, tables, figures, `\linespread{1.05}`, the 2.36 vs 2.35/2.38 latency discrepancy (Section 6).

---

## 1. Requirement coverage P3.1–P3.6

Legend: **PASS** = dedicated subsection in both deliverables and the requirement's core content is actually present and numerically verified. "Caveat" rows are still PASS but carry a disclosed scope limitation.

*Note on line numbers in Sections 1–6: they were taken from the 2026-11-29 first-pass files. Q3-D's edits shifted body lines by a few; Section 9 gives the current line numbers for every re-checked fix.*

| Req. | Chinese report | English TeX | What is actually there | Verdict |
|---|---|---|---|---|
| **P3.1** Overall response rates | §4.1, `Q3_REPORT.md:158-173`, Table 2 `:162-169` | §1.2, `05_q3_v2.tex:53-89`, Table 1 `:69-89` | Call vs control rates for any/heads-up/vocal/approach, paired risk differences + bootstrap CI, exact McNemar, Fisher reference, complete separation of approach (23/0). Independently recomputed exactly. | **PASS** |
| **P3.2** Relation to Context, CallType, Distance, Npenguins | §4.2, `Q3_REPORT.md:175-196`, Table 3 `:179-192` | §1.3, `05_q3_v2.tex:91-109` | Cluster-robust logit with all four factors; 4-level CallType variant; nested AIC/BIC/CV comparison (M1–M5); predicted response grid 50/100/150 m. Every reported OR/p reproduced. Caveat: additive models only — no Type×covariate interactions, so heterogeneity of the call–control difference is not modelled; disclosed at `Q3_REPORT.md:370(iv)` and `05_q3_v2.tex:407-408`. | **PASS** |
| **P3.3** Heads-up / vocal / approach as three behaviours | §4.3, `Q3_REPORT.md:198-210`, Table 4 `:202-208` | §1.4, `05_q3_v2.tex:111-124` | Three separate binary models; approach fitted with Firth because control is 0/139; within-call p = 0.454/0.709/0.194. Heads-up and vocal within-call Wald statistics reproduced exactly (1.5773/p=0.4544; 0.6875/p=0.7091). | **PASS** |
| **P3.4** Eight response-profile distribution | §4.4, `Q3_REPORT.md:212-233`, Table 5 `:218-229` | §1.5, `05_q3_v2.tex:126-183`, Table 2 `:143-168` | Eight call/control profile probabilities, per-profile exact paired McNemar, BH over eight tests, comparison with the old 10⁻⁴ permutation floor. All counts and p/q reproduced exactly. | **PASS** |
| **P3.5** Unified model and CallType effect on specific profiles | §4.5, `Q3_REPORT.md:235-257`, Table 6 `:239-249` | §1.6, `05_q3_v2.tex:185-235` | Firth 8-category multinomial logit (56 parameters, expID sandwich), hurdle decomposition, three joint binary models, conditional logit and distance-matched Firth models; within-call CallType tests. All reported RRRs and tests reproduced or traced. | **PASS** |
| **P3.6** Intensity measures and response latency | §4.6, `Q3_REPORT.md:259-318`; intensity §4.6.1 `:261-288`, Table 7 `:269-284`; latency §4.6.2 `:290-318`, Tables 8–9 `:294-312` | §1.7, `05_q3_v2.tex:237-297`, Table 3 `:277-297` | NB2 for VocalNcalls (81 responders), Gamma for HeadsUpDuration (68) and ApproachDuration (23); Weibull AFT conditional on heads-up responders (55); Npenguins fixed at median 8; 50/100/150 m table; zero-event cells flagged; 60 s ceiling sensitivity; zero-latency clip/exclude sensitivity; no response never coded as zero. All multipliers and AFT medians reproduced. Caveat: an AFT is fitted only to heads-up latency; vocal and approach latencies are summarised empirically (27-cell medians), not modelled — disclosed at `q3_work/fix/q3_fix_notes.md:193`. | **PASS** (scope caveat) |

No requirement is FAIL. The two scope caveats (P3.2 interactions, P3.6 vocal/approach latency) are disclosed limitations, not hidden omissions.

---

## 2. Traceability spot-check (Appendix A)

All 36 Appendix-A items were opened in the named CSV and compared (A36 was added by the Q3-D fix; A30 was revised). **No numeric mismatch was found.** The table below lists all 36; `Q3_REPORT.md` line = the Appendix-A row. "Found" is the value read from the CSV (full precision shown where useful).

| A# | Claim in Appendix A (report line) | Named source | Value found | Verdict |
|---|---|---|---|---|
| A1 | 278 rows, 139 expIDs, 139 pairs (`:393`) | `q3_pair_balance.csv`; raw Data02 | 278×40; 139 expIDs; 139 pair rows; 2 rows/expID | PASS |
| A2 | Context after 36 / commuting 65 / searching 38 (`:394`) | `q3_pair_balance.csv`, `Context_call` | 36 / 65 / 38 | PASS |
| A3 | 13 distances 5–200 m; call mean 77.09, control 83.56 (`:395`) | `q3_pair_balance.csv`, `Distance_call/control` | 77.0863 / 83.5612; 13 levels | PASS |
| A4 | Npenguins 1–40, median 8, mean 10.76 (`:396`) | `q3_pair_balance.csv` | min 1, max 40, median 8, mean 10.7554 | PASS |
| A5 | 28 tracks (flat 11, mod 7, tv 10) + ALL_CALL + control (`:397`) | `q3_track_inventory.csv` | 30 rows = 28 real tracks + ALL_CALL + control; 11/7/10 | PASS |
| A6 | 90/139 mismatch; 49 exact, 60 ≤10 m, 84 ≤20 m; median 20, max 150 (`:398`) | `q3_distance_matching.csv`, `record_type=pair_structure` | 90; 49; 60; 84; median 20; max 150 | PASS |
| A7 | 4 rows VocalYesNo=0 but VocalNcalls≥1: 34/80/136/160 (`:399`) | `q3_vr_inconsistent.csv`; `q3_responder_definition.csv` | 4 rows; 34/80 control, 136/160 call | PASS |
| A8 | 5 approach latency-only rows: 25/53/80/129/130 (`:400`) | `q3_responder_definition.csv`, `behavior=approach` | 5 extra IDs 25,53,80,129,130 | PASS |
| A9 | Rates 64.7/12.9 etc.; p=7.75e-20 etc. (`:401`) | `q3_rate_v2.csv` | 90/139=0.647482, 18/139=0.129496; p=7.747704e-20; b/c 74/2 | PASS |
| A10 | Pooled Type OR 16.05 [8.37, 30.78] (`:402`) | `q3_logit_v2.csv`, `A_pooled/any` | 16.051781 [8.371023, 30.779948], p=6.4556e-17 | PASS |
| A11 | flat/mod/tv 13.07/15.30/19.88; mod/tv vs flat 1.171/1.521 (`:403`) | `q3_logit_v2.csv`, B models | 13.065118, 15.302869, 19.877624; 1.171277, 1.521427 | PASS |
| A12 | Within-call p=0.626 (χ²=0.937, df=2) (`:404`) | `q3_hurdle_tests.csv`, `within_call_2df` | χ²=0.937200, df=2, p=0.625878 | PASS |
| A13 | M4 AIC 275.28; M5 p=0.625 (`:405`) | `q3_combo_model_fit.csv` | M4 AIC 275.284882, CV 0.501975; M5 LR p=0.625124 | PASS |
| A14 | 50/100/150 m probabilities flat .672/.640/.605 etc. (`:406`) | `q3_presp_v2.csv`, `context=all` | 0.671860/0.639967/0.604560; 0.732495/0.704370/0.670380; 0.781935/0.758232/0.728025 | PASS |
| A15 | Behaviour ORs 8.04/8.30/5.03; 52.13/41.07/61.08; 28.35/82.60/66.02 (`:407`) | `q3_joint_binary.csv` | 8.037942/8.301306/5.030173; 52.127926/41.066028/61.079982; 28.348066/82.597380/66.023543 | PASS |
| A16 | Eight combo counts/probabilities (`:408`) | `q3_combo_v2.csv` | 49/121, 10/13, 29/5, 1/0, 28/0, 3/0, 5/0, 14/0; probs exact | PASS |
| A17 | Exact p and BH q per combo (`:409`) | `q3_combo_v2.csv`, `p_exact/p_bh` | 7.7477e-20/6.1982e-19, 0.6476/0.7401, 8.4303e-6/2.2481e-5, 1/1, 7.4506e-9/2.9802e-8, 0.25/0.3333, 0.0625/0.1, 1.2207e-4/2.4414e-4 | PASS |
| A18 | Firth RRR C010 17.34, C110 183.6, C011 31.39 (`:410`) | `q3_combo_model.csv`, `call_vs_control_avg` | 17.339711, 183.642354, 31.391615 | PASS |
| A19 | Global χ²=565.26 df21; within χ²=31.20 df14 p=0.0052 (`:411`) | `q3_combo_tests.csv` | 565.257955, df 21; 31.202853, df 14, p=0.005192 | PASS |
| A20 | C011 mod-vs-flat 9.82 [2.87,33.67] q=0.0058; matched p .242/.075/.178 (`:412`) | `q3_combo_model.csv`; `q3_combo_model_matched.csv` | 9.822309 [2.865613,33.667406], q=0.005836; p=0.241974/0.075271/0.177623 | PASS |
| A21 | C100 flat 0.049 vs control 0.100; no-response 0.363 vs 0.837 (`:413`) | `q3_combo_pred.csv`, `marginal_standardized` | 0.049098 vs 0.099598; 0.362501 vs 0.836964 | PASS |
| A22 | Hurdle stage-1 ORs; stage-2 global p=0.156 (`:414`) | `q3_hurdle.csv`; `q3_hurdle_tests.csv` | 13.065118, 15.302869, 19.877624; stage-2 global χ²=9.329, df 6, p=0.155892 | PASS |
| A23 | 49-pair McNemar +0.510 (1.62e-6), +0.204 (6.35e-3), +0.551 (1.12e-7), +0.184 (3.91e-3) (`:415`) | `q3_distance_matching.csv`, `stratum=exact_match` | 0.510204/1.624227e-6; 0.204082/6.347656e-3; 0.551020/1.117587e-7; 0.183673/3.906250e-3 | PASS |
| A24 | Conditional logit 35.68 [8.75,145.53], 18.52 [4.43,77.39], 35.50 [8.62,146.24] (`:416`) | `q3_conditional_logit.csv`, `type_distance` | 35.675294 [8.745506,145.529212]; 18.517248 [4.430730,77.388714]; 35.503356 [8.619163,146.242537] | PASS |
| A25 | Matched Firth C100≈1.03/1.00/0.99; C110 54.9/61.6/82.1; C010 28.6/16.3/12.5 (`:417`) | `q3_combo_model_matched.csv` | 1.034291/0.996174/0.991146; 54.851282/61.611725/82.062779; 28.587732/16.274330/12.457256 | PASS |
| A26 | Intensity IRR/multipliers (`:418`) | `q3_intensity.csv` | Vocal all n.s.; heads-up mod 1.719535, tv 1.809841, N 0.965274; approach tv 1.869370 | PASS |
| A27 | NB2 α=0.291 (SE 0.089), Poisson dispersion 2.757 (`:419`) | `q3_intensity_fit.csv` | α=0.291245, SE=0.088738; dispersion=2.757371 (independently refitted: 2.757371) | PASS |
| A28 | 60 s ceiling 4/55 and 7/23; approach excl60 tv 1.36 p=0.121 (`:420`) | `q3_intensity_checks.csv`; `q3_intensity.csv` | 4/55; 7/23; 1.360504 [0.921854,2.007879], p=0.121080 | PASS |
| A29 | 27-cell conditional latency medians (`:421`) | `q3_latency_v2.csv` | 27/27 cells; max difference vs raw `YesNo==1` medians = 0.0 | PASS |
| A30 | AFT 1.85–3.07 s, CI, zero-event flags; bootstrap 2.3498 (2.35), full fit 2.3789 (2.38), old 2.36 = 2.3559 (`:422`) | `q3_pred_v2.csv`, `latency_median`/`median_fullfit`/`ci_low`/`ci_high`/`zero_event`; `fix/q3_fix_notes.md` for the old value | all 9 medians and 18 CI endpoints match; zero_event True for flat150/mod100/mod150; both columns now named | **PASS** (V-m3 closed) |
| A31 | Zero-latency tv 50 m 2.379→3.220; gradient +26.9%→+4.2% (`:421`) | `q3_latency_clip_sensitivity.csv`; `q3_fix_sensitivity.csv`, `aft_zero_clip` | 2.378870→3.219695; 26.937%→4.186% | PASS |
| A32 | Track DE 0.64/1.04/1.01/0.79/0.54/1.13/0.82 (`:422`) | `q3_cluster_sensitivity.csv`, `design_effect` | 0.639530/1.035059/1.005954/0.789965/0.544748/1.125699/0.816978 | PASS |
| A33 | VR 46/77=0.597, CI [0.494,0.701], chance 0.504, p=0.031, BH q=0.153 (`:423`) | `q3_vr.csv` | 0.597403 [0.493506,0.701299]; null mean 0.504210; p=0.030698; q=0.153492 (in `p_bh_all5_posthoc`, not `p_bh`) | PASS (column nuance) |
| A34 | VR1 3×3 p=0.733, V=0.118; strict 3×2 p=0.280, q=0.560 (`:424`) | `q3_vr.csv` | V=0.117869, p=0.733413; V=0.183380, p=0.280086, q=0.560172 | PASS |
| A35 | Reproduction errors 8.3e-17/2.1e-14/6.9e-17; 31/200 fallbacks, 0 failures (`:427`) | `q3_fix_sensitivity.csv` | rate 8.326673e-17; logit OR 2.131628e-14; combo 6.938894e-17; `replicates_with_any_fallback`=31; `fallback_fit_failures`=0 | PASS |
| A36 | 0/139 exact 95% upper bound 2.62% (`:428`) | `q3_rate_v2.csv`, `behavior=approach`, `n_control_yes=0`, `n_control=139`; Clopper–Pearson | 0/139; β₀.₉₇₅(1,139)=0.026190 = 2.62% | PASS |

**Traceability result: 36/36 PASS.** No value in Appendix A is wrong. A33 has a column nuance only (BH q is in `p_bh_all5_posthoc`, not `p_bh`). A30 now names `median_fullfit` and reconciles the old 2.36 (V-m3 closed).

---

## 3. Independent recomputation

Tolerances applied: counts exact; proportions 1e-6; p-values 1e-3 relative; ORs 0.1 percentage points. "Independent" values come from `verify_q3.py`/`verify_track_de.py` reading only Data02 (track DE uses an independent seed and B=1000).

*Post-fix note (2026-11-30): the Q3-D edits changed no CSV and no headline number; the table below remains valid without re-running. The only new derived values are the 2.62% Clopper–Pearson bound (A36) and the 50.8% C011 share, both checked in Section 9.*

| # | Statistic | Reported (location) | Independent value | Match | Verdict |
|---|---|---|---|---|---|
| 1 | Any-response rates, n=139 | 64.7% / 12.9%, p=7.75e-20 (`Q3_REPORT.md:160`; `05_q3_v2.tex:56-59`) | 90/139=0.647482; 18/139=0.129496; exact McNemar p=7.747704e-20; b/c 74/2 | exact | PASS |
| 2 | Heads-up rates | 39.6% / 9.4%, p=1.31e-10 (`:160`) | 55/139=0.395683; 13/139=0.093525; p=1.312586e-10; 45/3 | exact | PASS |
| 3 | Vocal rates | 54.7% / 3.6%, p=1.51e-19 (`:160`) | 76/139=0.546763; 5/139=0.035971; p=1.509307e-19; 73/2 | exact | PASS |
| 4 | Approach rates | 16.5% / 0%, p=2.38e-7 (`:160`) | 23/139=0.165468; 0/139; p=2.384186e-7; 23/0 | exact | PASS |
| 5 | Pooled Type OR | 16.05 [8.37,30.78], p=6.46e-17 (`:177`; Table 3) | 16.051781 [8.371023,30.779948], p=6.455555e-17 | <1e-14 | PASS |
| 6 | CallType ORs vs control | 13.07/15.30/19.88 (`:177`) | 13.065118/15.302869/19.877624 | <1e-9 | PASS |
| 7 | Within-call CallType Wald | χ²=0.937, df=2, p=0.626 (`:177`) | χ²=0.937200, df=2, p=0.625878 | exact | PASS |
| 8 | Exact McNemar C000 | 7.75e-20 (`:222`) | 7.747704e-20 (b=2,c=74) | exact | PASS |
| 9 | Exact McNemar C010 | 8.43e-6 (`:224`) | 8.430332e-6 (b=27,c=3) | exact | PASS |
| 10 | Exact McNemar C110 | 7.45e-9 (`:226`) | 7.450581e-9 (b=28,c=0) | exact | PASS |
| 11 | Exact McNemar C111 | 1.22e-4 (`:229`) | 1.220703e-4 (b=14,c=0) | exact | PASS |
| 12 | Heads-up Gamma multipliers | mod 1.72 [1.12,2.65], tv 1.81 [1.17,2.80], φ=0.339 (`:265`) | 1.719535 [1.115159,2.651462]; 1.809841 [1.167818,2.804825]; φ=0.339083 | <1e-5 | PASS |
| 13 | Approach Gamma tv | 1.87 [1.33,2.63], p=3.1e-4 (`:267`) | 1.869370 [1.330429,2.626629], p=3.12e-4 | exact | PASS |
| 14 | Approach ceiling sensitivity | excl 60 s: tv 1.36 [0.92,2.01], p=0.121, n=16 (`:267`) | 1.360504 [0.921854,2.007879], p=0.121080, n=16 | exact | PASS |
| 15 | Corrected conditional latency medians | Table 8 (`:294-300`), 27-cell CSV (`:419`) | 27/27 cells match; max abs diff = 0.0; event totals 55/76/23 | exact | PASS |
| 16 | Weibull AFT σ and full-fit medians | σ=0.7048; full-fit tv 2.38/2.68/3.02 (`:302`, `:312`) | independently fitted σ=0.704787; full-fit flat 1.8705/2.1074/2.3744, mod 1.7131/1.9300/2.1745, tv 2.3789/2.6802/3.0197 — identical to `median_fullfit` | <1e-6 | PASS |
| 17 | Track-cluster DE range | 0.54–1.13, 28 tracks (`:322`, `:381`) | independent B=1000 track bootstrap DE 0.507–1.182; track CIs close (e.g. any diff [0.443,0.591] vs [0.446,0.586]; OR [11.20,29.98] vs [11.15,31.08]) | consistent within MC error | PASS |
| 18 | VR strict match | 46/77=59.7% (`:328`) | 46/77=0.597403; flat 16/26, mod 12/16, tv 18/35 | exact | PASS |
| 19 | VR sharp-null p and BH q | p=0.031, q=0.153 (`:328`) | own 20,000-permutation p=0.030698; BH over 5 p-values q=0.153492 | exact | PASS |
| 20 | Response-probability grid 50/100/150 m | flat .672/.640/.605; mod .732/.704/.670; tv .782/.758/.728 (`:196`) | 0.671860/0.639967/0.604560; 0.732495/0.704370/0.670380; 0.781935/0.758232/0.728025 | <1e-6 | PASS |
| 21 | Eight-combination counts | 49/121, 10/13, 29/5, 1/0, 28/0, 3/0, 5/0, 14/0 (`:222-229`) | exact | exact | PASS |
| 22 | Poisson dispersion (VocalNcalls) | 2.757 (`:263`) | independently fitted Poisson Pearson dispersion 2.757371 | exact | PASS |

**Independent recomputation: 22/22 PASS.** The at-least-8-headline acceptance criterion is exceeded.

---

## 4. Red lines

| # | Red line | Evidence and quote | Verdict |
|---|---|---|---|
| R1 | Claiming the latency model is a **population survival model** | Explicitly denied: “该模型回答‘响应者多快抬头’，**不是**‘多大的 trial 比例在 t 秒内响应’的总体生存模型” (`Q3_REPORT.md:146`; also `:367`, `:380`). English: “a population survival model would require an invented censoring time, so we do not fit one” (`05_q3_v2.tex:258-260`); Limitations “The AFT describes responders only; the observation window of non-responders is not recorded” (`:395-397`). F7 legend: “Non-responders excluded… no censoring time is imputed” (figure text verified). | **PASS** |
| R2 | Claiming **overall call-type differences**; the within-call p=0.626 must be respected | Both abstracts report p=0.626 and state no difference: “三类之间无差异（组内 2 自由度 Wald p = 0.626）” (`Q3_REPORT.md:17`); “do not differ among themselves (within-call 2-df Wald χ²=0.937, p=0.626)” (`05_q3_v2.tex:97-99`). The profile-level global χ²=31.20 (p=0.0052) is reported but immediately attributed to C011 and labelled exploratory (`:207-218`). | **PASS** |
| R3 | Claiming **C011 is robust** (must be exploratory) | “因此本文把 C011 的信号记为**探索性**” (`Q3_REPORT.md:253`); “只能算探索性线索” (`:340`); “C011 的 CallType 信号在距离匹配后不显著” (`:365`). English: “We therefore report the vocal-plus-approach signal as **exploratory**” (`05_q3_v2.tex:217-218`); “not robust to distance matching (p=0.242, 0.075, 0.178)” (`:389-391`); Limitations `:410`. Figure caption `:179-181` says the same. | **PASS** |
| R4 | Claiming **vocal matching in VR** (must be weak/non-robust) | “不能解释为‘企鹅用同类型叫声回应’或‘识别了刺激类型’” (`Q3_REPORT.md:330`); “VR 不构成类型匹配的证据 … 存在弱而非稳健的总体超额” (`:382`). English: “a weak, non-robust nominal excess … no evidence of same-type reply” (`05_q3_v2.tex:336-338`); “No same-type reply claim is warranted” (`:394`). | **PASS** |
| R5 | Presenting **Firth zero-control-support RRRs as identified** | Text and status columns are explicit: “这些行一律标注 `Firth-penalised, not identified`” (`Q3_REPORT.md:122`); “表中 RRR 是**惩罚估计而非可识别参数**” (`:237`). Table 6 (`:241-251`) now has a separate “Firth 模型 p” column showing **“—（不可识别）”** for all five sample-zero profiles and a separate “精确 McNemar p（表 5）” column showing 1.00/7.45×10⁻⁹/0.250/0.0625/1.22×10⁻⁴; the old model p-values are gone. English: “finite ratios are compatible but Firth-penalised, not identified” (`05_q3_v2.tex:48-53`); Table 2 marks each with † and its caption says “sample zero; exact 95% upper bound 2.62%; the finite RRR is penalised, not identified” (`:155-157`). | **PASS (caveat closed)** — V-M1 fixed. |
| R6 | Treating **no response as zero latency** | “不含响应的 trial 不进入任何强度或潜时模型，绝不被编码为 0” (`Q3_REPORT.md:80`); responder = YesNo flag, not latency non-missing (`:78`). English: “No non-responder is coded as a zero in any intensity or latency model” (`05_q3_v2.tex:37`); legacy table corrected (`:33-37`). Verified: all intensity models have n_obs equal to the YesNo-positive counts (81/68/23), and the 27 latency cells use `YesNo==1` with 0 non-responders. | **PASS** |
| R7 | **Ignoring the 90/139 distance mismatch** | Disclosed in both: “90/139 对距离不匹配 … 49 对精确匹配、条件 logit 与匹配 Firth 模型三项敏感性” (`Q3_REPORT.md:88`); repeated in Discussion `:346` and Limitations `:369`. English: “90 of 139 pairs … we add a 49-pair matched McNemar, a distance-adjusted conditional logit and distance-matched Firth models” (`05_q3_v2.tex:39-43`); Limitations `:400-403`. | **PASS** |

---

## 5. Data consistency

All checks are from raw Data02 (`verify_q3.py` Section A).

| Check | Expected | Found | Verdict |
|---|---|---|---|
| Shape / expIDs / pairing | 278×40; 139 expIDs; one call + one control each; no duplicate (`expID`,`Type`) | 278×40; 139; 2 rows/expID; 0 duplicates | PASS |
| `ResponseYesNo` = union of three flags | 278/278 | 278/278 | PASS |
| Context / Date constant within expID | 0 mismatches | 0 / 0 | PASS |
| CallType (call arm) | flat 48, mod 33, tv 58; control literal `control` | 48/33/58; 139 control | PASS |
| Context pairs | after 36, commuting 65, searching 38 | 36/65/38 | PASS |
| Distance | 13 levels 5–200 m; call mean 77.09, control 83.56 | 13 levels; 77.0863/83.5612 | PASS |
| Npenguins | 1–40, median 8, mean 10.76 | 1–40, 8, 10.7554 | PASS |
| Tracks | 28 real tracks (flat 11, mod 7, tv 10) + `control` pseudo-track; 1–10 trials each | 28; 11/7/10; sizes 1–10; 139 controls share `control` | PASS |
| Distance mismatch | 90/139; 49 exact; 60 ≤10 m; 84 ≤20 m; median 20, max 150; 52 closer / 38 farther | all exact | PASS |
| Npenguins mismatch | 2 pairs: expID 42 (5 vs 3), expID 66 (6 vs 10) | exact | PASS |
| Vocal inconsistency | 4 rows VocalYesNo=0, VocalNcalls≥1: 34/80 (control), 136/160 (call) | exact | PASS |
| Approach latency-only | 5 call rows: 25,53,80,129,130; ApproachDuration=0, RelDist=0; latency 3–13 s | exact | PASS |
| 60 s ceiling | HeadsUp 4/55; Approach 7/23; both variables max exactly 60 | exact | PASS |
| HeadsUpLatency zeros | 9 total; 8 call, 1 control; all have HeadsUpYesNo=1 | exact | PASS |
| Flag–latency consistency | every call YesNo-positive row has a recorded latency (55/76/23) | 0 missing | PASS |
| Sample zeros | 5 combos with 0 control support: C001,C110,C101,C011,C111 | exact data fact (C110 = heads-up + vocal, no approach component; control HU&VO 0 with independent expectation ≈0.47); 0/139 exact 95% upper bound 2.62% | PASS — both deliverables now use “sample zero”; V-M2 closed |

---

## 6. Document quality

| Check | Result | Verdict |
|---|---|---|
| `main_q3.pdf` page count | `pdfinfo`: **10 pages total**; body numbering “Page 1 of 8” … “Page 8 of 8” (references on body page 8). Target 8 body pages met. | PASS |
| `\linespread{1.05}` documented | Set at `main_q3.tex:18`; documented at `q3_final/README.md:42-44` with the reason (7–8 pages vs ~13 at class default). | PASS |
| Tables not overflowing | All three English tables rendered and inspected (pages 4, 5, 7 of the PDF): Table 1, Table 2, Table 3 fit within the text block and are legible. Post-fix recompile in `q3_work/verify/texcheck/` (twice, exit 0, 2026-11-30) produced **no Overfull/Underfull hbox warnings and no undefined references**; only expected fancyhdr/font warnings. Delivered PDF is 10 pages with body markers “Page 1 of 8” … “Page 8 of 8”. | PASS |
| Figures present and legible | Six PDFs exist in `q3_final/figures/`: F6_v2, F7_v2, F_combo_model, F_intensity, F_cluster_sensitivity, F_vr. Each is one page; rendered and inspected at 80–110 dpi; all labels/legends are legible; values match the CSVs. The Chinese report embeds all six. The English section now embeds Fig. 1 (`F_combo_model.pdf`) and cites Fig. S1 `F6_v2.pdf` (`05_q3_v2.tex:73`), S2 `F_intensity.pdf` (`:265`), S3 `F7_v2.pdf` (`:285-286`), S4 `F_cluster_sensitivity.pdf` (`:330-331`) and S5 `F_vr.pdf` (`:352`); `README.md:23-27` matches. **Caveat: the F_combo_model figure legend still says “true RRR = infinity” (V-M2 open); the caption/body are fixed.** | **PARTIAL** (V-m1 closed; V-M2 figure legend open) |
| 2.36 vs 2.35/2.38 tv@50 m latency | Old committed `q3_pred.csv` has tv@50 = **2.3559** (→2.36). `q3_pred_v2.csv` has `latency_median`=**2.3498** (→2.35, bootstrap median) and `median_fullfit`=**2.3789** (→2.38, full-fit MLE). The Chinese text now explicitly reconciles all three: “表中主列为 200 次 bootstrap 的中位数 … tv 50 m 2.379 vs 2.349 s … 任务书旧版给出的 tv 50 m 2.36 是已废弃的 lifelines 值 2.3559；`q3_pred_v2.csv` 的 bootstrap 中位数为 2.3498（2.35），全拟合为 2.3789（2.38）” (`Q3_REPORT.md:304`). Appendix A30 now names `latency_median`/`median_fullfit`/`ci_low`/`ci_high`/`zero_event` and records “旧 2.36 = 2.3559” (`:422`). English Table 3 caption also reconciles “previously quoted 2.36 … superseded lifelines value 2.3559” (`05_q3_v2.tex:294-297`). | **PASS** (V-m3 closed) |
| Table 8 / 27-cell claim | `Q3_REPORT.md:294` now says “完整的 27 个 behavior × call type × context 格子的中位数见 `q3_latency_v2.csv`；表 8 只摘录其中的抬头 9 格”; Table 8 (`:296-302`) is therefore correctly labelled as heads-up only, and A29 (`:421`) repeats the distinction. English text was already accurate (“full 27-cell table in `q3_latency_v2.csv`”, `05_q3_v2.tex:270-271`). | **PASS** (V-m4 closed) |
| Fisher reference | English text now says “Fisher's unpaired test agrees in all four rows (all p<1×10⁻⁷) but discards pairing” (`05_q3_v2.tex:70-71`) and no longer claims a Fisher column in Table 1; the four Fisher p-values in `q3_rate_v2.csv` are 1.92e-19, 4.28e-9, 5.76e-23 and 8.85e-8, all <1e-7. | **PASS** (V-m2 closed) |
| Chinese figure links | All six `figures/*.pdf` links resolve to existing files of the same names. | PASS |

---

## 7. Prioritized issue list

**Post-fix status (2026-11-30): 10 of 11 items CLOSED; V-M2 is OPEN in the `F_combo_model` figure legend only. No new blocker.** The detailed descriptions below are the original first-pass findings, retained for traceability; the fix evidence is in this table and Section 9.

| Item | Status | Fix evidence (current files) |
|---|---|---|
| **V-M1** | **CLOSED** | CN Table 6 (L241-251) now has separate “Firth 模型 p” (“—（不可识别）”) and “精确 McNemar p（表 5）” columns; old 3.28e-11/2.69e-61/1.67e-8/1.92e-10/2.38e-35 are gone. |
| **V-M2** | **OPEN (figure only)** | Body text is fixed: CN L92/L122/L200/L364 and EN L48-53/L205-208/L391-394 now say “sample zero (0/139; exact 95% upper bound 2.62%); finite RRR compatible; Firth penalised, not identified”; C110 correctly described as heads-up + vocal with no approach component. **However `q3_final/figures/F_combo_model.pdf` (mtime 2026-11-29 23:17, not regenerated) still has the legend “filled = identified; open = 0 control events (Firth-penalised estimate; true RRR = infinity)”, visible in the embedded Figure 1 of `main_q3.pdf`, while the TeX caption on the same page says “sample zeros; penalised estimates, not identified”. Regenerate the figure legend.** |
| **V-m1** | **CLOSED** | EN cites Fig. S1 `F6_v2.pdf` L73, S2 `F_intensity.pdf` L265, S3 `F7_v2.pdf` L285-286, S4 `F_cluster_sensitivity.pdf` L330-331, S5 `F_vr.pdf` L352; README L23-27 updated. |
| **V-m2** | **CLOSED** | EN L70-71 now gives “all p<1×10⁻⁷” and no longer promises a Fisher column in Table 1. |
| **V-m3** | **CLOSED** | CN L304 and EN L294-297 reconcile old 2.36=2.3559, v2 bootstrap 2.3498, full-fit 2.3789; A30 (L422) names `latency_median`/`median_fullfit`. |
| **V-m4** | **CLOSED** | CN L294 now says the full 27 cells are in `q3_latency_v2.csv` and Table 8 shows only the 9 heads-up cells; A29 (L421) repeats it. |
| **V-m5** | **CLOSED** | CN L255 says “约一半（50.8%）”; EN L215-216 says “about half (50.8%)”. |
| **V-m6** | **CLOSED** | EN L104 now says “hurdle stage-1 cluster-robust 2-df Wald p=0.187”. |
| **V-m7** | **CLOSED** | CN L257 and EN L225-226 now state the stage-2 model is saturated in CallType and the fitted values are not independent evidence. |
| **V-m8** | **CLOSED** | CN L171/L173 now say “合并 0/139，分母分别为 36/65/38”. |
| **V-m9** | **CLOSED** | CN L372(iv)/(vii) and EN L420-425 now state the P3.2 additive/no-interaction and P3.6 heads-up-only AFT caveats explicitly. |

### Blockers (none)
**None.** No reported headline number is wrong; no committed table is invalid; the core P3.1–P3.6 conclusions are reproducible. The package is not blocked.

### Major (original findings; both CLOSED)

**V-M1 (reporting integrity, Chinese deliverable). Table 6 reports model p-values for the five non-identified structural-zero RRRs, contradicting §3.3 and Table 5 by up to 52 orders of magnitude.**
`Q3_REPORT.md:122` says the model p-values “不是对‘无穷’的有效检验” and that these rows should be marked not identified. Yet Table 6 (`:245-249`) prints p = 3.28×10⁻¹¹ (C001), 2.69×10⁻⁶¹ (C110), 1.67×10⁻⁸ (C101), 1.92×10⁻¹⁰ (C011), 2.38×10⁻³⁵ (C111). The same report's exact paired McNemar (Table 5, `:225-229`) gives p = 1.00 (C001), 7.45×10⁻⁹ (C110), 0.250 (C101), 0.0625 (C011), 1.22×10⁻⁴ (C111). The five p-values in Table 6 are invalid by the report's own statement and should be removed or replaced by an explicit “not identified; p not valid” marker per row. The English Table 2 is clean (it reports no model p for Firth RRRs), so this is a Chinese-deliverable-only defect. This is the largest numerical inconsistency found in either deliverable.

**V-M2 (interpretation, both deliverables). A 0/139 control count is treated as a population impossibility, and the Firth RRRs are described as estimates of an “infinite” truth.**
Chinese: “这是**结构零**（对照声不可能触发这些组合中的靠近成分）” (`Q3_REPORT.md:92`); “真实 RRR 为无穷” (`:122`); “真实 OR 为无穷” (`:200`); “真实值为无穷” (`:362`). English: “structural zeros … the true RRR is infinite” (`05_q3_v2.tex:48-49, 199-201`); “the true values are infinite” (`:377-380`).
The data establish only a **sample** zero: 0/139 control approach. The exact 95% upper bound for a 0/139 proportion is **2.62%** (Clopper–Pearson, computed). With call approach = 23/139 = 16.5%, a true odds ratio of ≈7.4 is compatible with the data; for the individual combos, compatible finite RRRs at that upper bound are ≈0.27 (C001), 1.39 (C011), 9.38 (C110) and 4.16 (C111). These are far from infinity, and in the C001 case the Firth interval [7.01, 35.87] does not cover the finite value 0.27 that is compatible with the data.
The parenthetical explanation at `Q3_REPORT.md:92` (“对照声不可能触发这些组合中的靠近成分”) is also **factually wrong for C110**: the C110 profile is heads-up + vocal, with **no approach component** (Table 5 row `:226`: 抬头+发声 28 call / 0 control). The control arm has 13 heads-up and 5 vocal responders, so a HU+VO control count of 0 is a sampling zero (independent expectation ≈0.47), not a design impossibility. The correct statement is: the sample MLE is at the boundary; the Firth values are penalised estimates, not identified; the exact McNemar is the valid marginal test; the population control probability and hence the true RRR are not identified and need not be infinite. The point matters for how the five RRRs and their CIs in Tables 2/6 are read. The main call-vs-control conclusion is unaffected (and the report does use the exact tests), so this is a major interpretation issue, not a blocker.

### Minor (original findings; all CLOSED)

**V-m1. English PDF embeds only 1 of 6 figures; README claims the other five are cited.** `05_q3_v2.tex:172` is the only `\includegraphics`; there are no references to F6_v2/F7_v2/F_intensity/F_cluster_sensitivity/F_vr anywhere in the TeX. `README.md:23-27` says the English section “cites” them. All six PDFs exist and are legible, and the Chinese report embeds all six, so the package is not missing figures — but the English PDF is not self-contained and the README statement is inaccurate.

**V-m2. English Table 1 has no Fisher p column although the text says Fisher agrees in all four rows (Table 1).** `05_q3_v2.tex:66-67` says “Fisher’s unpaired test agrees in all four rows (Table 1)”, but Table 1 (`:79-88`) has columns Behaviour/Call/Control/RD/CI/b-c/McNemar only. The Chinese Table 2 (`Q3_REPORT.md:164-169`) does include Fisher p (1.92e-19, 4.28e-9, 5.76e-23, 8.85e-8, verified in `q3_rate_v2.csv`). Add the column or drop the sentence.

**V-m3. 2.36 vs 2.35/2.38 traceability is only partial.** The reports correctly distinguish the bootstrap median (2.35) from the full-fit median (2.38) — `Q3_REPORT.md:302,312`; `05_q3_v2.tex:283-285` — but Appendix A30 (`Q3_REPORT.md:420`) names `latency_median`/`ci_low`/`ci_high`/`zero_event` and omits `median_fullfit`; the English caption names no CSV column. The old committed 2.36 (`2026APMCM_C_Q1Q3/data_derived/q3_pred.csv`, tv@50 = 2.355933) is superseded but never explicitly reconciled. Recommend naming both columns in A30 and adding one sentence “old 2.36 was the old bootstrap median; v2 bootstrap median is 2.35 and the full-fit MLE is 2.38”.

**V-m4. Chinese text says the 27-cell median table is Table 8, but Table 8 shows only 9 heads-up cells.** `Q3_REPORT.md:292` vs `:294-300`. The full 27 cells are in `q3_latency_v2.csv` and are verified; the table/text mismatch is confusing. Either retitle Table 8 as “heads-up only” in the sentence or move the full table to an appendix.

**V-m5. “几乎完全由 C011 驱动” overstates the decomposition.** `Q3_REPORT.md:253`: global within-call χ²=31.20; C011=15.84 (50.8%), C001=4.32 (13.8%), remaining 8 contrasts ≈11.04 (35.4%). “About half, with C001 second” is accurate; “almost entirely” is not. The substantive conclusion (C011 exploratory) is unaffected.

**V-m6. English §1.3 attributes p=0.187 to “Context” without saying it is the hurdle stage-1 Wald test.** `05_q3_v2.tex:99-100` says “Context is not significant (2-df p=0.187)”; the pooled logit's individual context terms are p=0.693 (commuting) and p=0.228 (searching), while the 2-df joint test p=0.187 is the cluster-robust Wald from `q3_hurdle_tests.csv`. The Chinese report identifies it (“hurdle 阶段一的 2 自由度 Wald p=0.187”, `Q3_REPORT.md:177`). Add “hurdle stage-1 joint” to the English sentence.

**V-m7. The “hurdle predictions” are exactly the observed proportions.** `q3_hurdle_pred.csv` values for flat/mod/tv equal the empirical cell proportions (e.g. flat none 0.395833 = 19/48; tv vocal-only 0.310345 = 18/58), because the 4-profile conditional model is saturated in CallType. Calling them “hurdle 预测 … 与观测接近” (`Q3_REPORT.md:255`) is misleading; they are model-fitted values that reproduce the observations. Minor wording.

**V-m8. “approach 的 control 在三个情境均为 0/139” uses the pooled denominator in a per-context sentence.** `Q3_REPORT.md:173`; per-context control n is 36/65/38 (all 0), total 0/139. Trivial wording.

**V-m9. Scope caveats that a strict reading of P3.2/P3.6 could elevate.** (a) No Type×covariate interactions, so P3.2 does not test whether the call–control difference varies with Context/CallType/Distance/Npenguins; disclosed at `Q3_REPORT.md:370(iv)` and `05_q3_v2.tex:407-408`. (b) Only heads-up latency gets an AFT; vocal/approach latency are descriptive 27-cell medians; disclosed at `q3_work/fix/q3_fix_notes.md:193`. Both are honestly disclosed and do not invalidate the main conclusions, but they are the two places where a judge could press on “fully addressed”.

---

## 8. Acceptance checklist (post-fix)

| Criterion | Result |
|---|---|
| Independent recomputation covers ≥8 headline numbers | **PASS** — 22 statistics recomputed; all match (Section 3) |
| P3.1–P3.6 explicitly adjudicated | **PASS** — 6/6 PASS, with two disclosed scope caveats (Section 1) |
| Red lines explicitly adjudicated | **PASS** — 7/7 PASS; the former R5 caveat is closed (Section 4) |
| Prioritized issue list produced | **PASS** — no blockers; 10/11 items CLOSED; V-M2 OPEN in the figure legend only (Section 7) |
| Traceability spot-check ≥15 Appendix-A items | **PASS** — all 36 checked; 36/36 PASS (Section 2) |
| Document quality | **PARTIAL** — page count 10/8, linespread, tables, all six figure citations, 2.36 reconciliation and Table 8 label are fixed, but the `F_combo_model` figure legend still says “true RRR = infinity” (V-M2, Section 6) |
| Recompile | **PASS** — `main_q3.pdf` 10 pages, body 1–8, exit 0, no undefined refs/overfull (Section 9) |
| No source modification | **PASS** — all writes confined to `q3_work/verify/` |

**Overall:** the Q3 package is **numerically sound and reproducible on every headline statistic**. After the Q3-D fix, V-M1 and all nine minor items are **CLOSED**; V-M2 is **CLOSED in all text** but **OPEN in the `F_combo_model.pdf` figure legend**, which still says “true RRR = infinity”. No blockers remain, but the figure legend should be regenerated before submission. The only other residual (disclosed) limitations are the P3.2 additive-model scope and the P3.6 heads-up-only AFT, plus the A33 column nuance noted in Section 2.

---

## 9. Post-fix targeted re-check (2026-11-30)

Q3-D edited the Chinese report, English TeX and README. This is a targeted re-check of the 11 first-pass items and the build; it is **not** a re-audit. No numeric value used in the 22-statistic recomputation changed, so that recomputation was not repeated. New derived values are the 2.62% Clopper–Pearson bound (A36) and the 50.8% C011 share.

| Check | Status | Evidence (current files) |
|---|---|---|
| **V-M1** CN Table 6 invalid Firth p-values | **CLOSED** | Table 6 (L241-251) now has columns 组合 / RRR / 95% CI / Firth 模型 p / 精确 McNemar p（表 5） / 状态. C001/C110/C101/C011/C111 show `—（不可识别）` in the Firth-p column and exact McNemar values **1.00 / 7.45×10⁻⁹ / 0.250 / 0.0625 / 1.22×10⁻⁴**; note L251 says the Firth p is not a marginal test. A grep for the old values (3.28×10⁻¹¹, 2.69×10⁻⁶¹, 1.67×10⁻⁸, 1.92×10⁻¹⁰, 2.38×10⁻³⁵) returns no hits. |
| **V-M2** structural-zero / infinite-truth language | **OPEN (figure only)** | Text is fixed: CN L92/L122/L200/L364 and EN L48-53/L205-208/L391-394 now use “样本零/sample zero (0/139; exact 95% upper bound 2.62%); finite RRR compatible; Firth penalised, not identified”; C110 is described as heads-up + vocal with no approach component (CN L92/L251; EN L50-51); the two 2.62% statements are correct (β₀.₉₇₅(1,139)=0.026190). **Residual: `q3_final/figures/F_combo_model.pdf` (mtime 2026-11-29 23:17, unchanged) still prints the legend “filled = identified; open = 0 control events (Firth-penalised estimate; true RRR = infinity)” — visible in the embedded Figure 1 of `main_q3.pdf` — while the TeX caption on the same page says “sample zeros; penalised estimates, not identified”. Text and figure are mutually inconsistent. The same file is linked by the Chinese report at L233, so the residual affects both rendered deliverables. Regenerate the figure legend; no other file contains “infinity”.** |
| **Minor 1** EN figure citations | **CLOSED** | EN now cites Fig. S1 `F6_v2.pdf` (L73), S2 `F_intensity.pdf` (L265), S3 `F7_v2.pdf` (L285-286), S4 `F_cluster_sensitivity.pdf` (L330-331), S5 `F_vr.pdf` (L352); README L23-27 matches. |
| **Minor 2** Table 1 Fisher promise | **CLOSED** | EN L70-71 now says “Fisher's unpaired test agrees in all four rows (all p<1×10⁻⁷) but discards pairing”; no Fisher column is promised. The four `q3_rate_v2.csv` Fisher p-values are 1.92e-19, 4.28e-9, 5.76e-23, 8.85e-8, all <1e-7. |
| **Minor 3** A30 / 2.36 reconciliation | **CLOSED** | CN L304 reconciles 2.36 (old lifelines 2.3559) vs 2.3498 (bootstrap, 2.35) vs 2.3789 (full fit, 2.38); EN L294-297 does the same; A30 L422 names `latency_median`/`median_fullfit` and records the old value. |
| **Minor 4** Table 8 / 27 cells | **CLOSED** | CN L294 now says the full 27 cells are in `q3_latency_v2.csv` and Table 8 shows only the 9 heads-up cells; A29 L421 repeats it. |
| **Minor 5** C011 share | **CLOSED** | CN L255 “约一半（50.8%）”; EN L215-216 “about half (50.8%)”. |
| **Minor 6** hurdle stage-1 flag | **CLOSED** | EN L104 “Context is not significant (hurdle stage-1 cluster-robust 2-df Wald p=0.187)”. |
| **Minor 7** saturated stage-2 note | **CLOSED** | CN L257 and EN L225-226 state the stage-2 model is saturated in CallType and the fitted values are not independent evidence. |
| **Minor 8** pooled 0/139 wording | **CLOSED** | CN L171/L173 “合并 0/139，分母分别为 36/65/38”. |
| **Minor 9** P3.2/P3.6 scope caveats | **CLOSED** | CN L372(iv)/(vii); EN L420-425 explicitly state the additive/no-interaction P3.2 model and heads-up-only AFT. |
| **Recompile** | **PASS** | `q3_work/q3_final/tex/main_q3.pdf`: 10 pages; body markers “Page 1 of 8” … “Page 8 of 8”; CreationDate 2026-11-30 00:20. A fresh two-pass compile in `q3_work/verify/texcheck/` exits 0 and produces 10 pages with **no undefined references and no Overfull/Underfull hbox warnings** (only expected fancyhdr/font warnings). Rendered page 5 shows the updated Table 2 caption; Table 1/2/3 fit. |
| **New blocker** | **NONE** | The fixes are textual/table-level; no headline number changed. The only new values (2.62%, 50.8%) are derivable and correct. The residual V-M2 figure legend is a major figure artefact, not a blocker. |

**Re-check verdict: 10/11 first-pass items CLOSED; V-M2 OPEN in the `F_combo_model` figure legend only; recompile PASS; no new blocker. The package is PASS once that figure legend is regenerated.**

---

*Verification artifacts: `q3_work/verify/scripts/verify_q3.py`, `q3_work/verify/scripts/verify_track_de.py`, `q3_work/verify/verify_run.log`, `q3_work/verify/track_de_run.log`, rendered pages/figures under `q3_work/verify/render/` and `render2/`, and the post-fix clean recompile under `q3_work/verify/texcheck/`.*
