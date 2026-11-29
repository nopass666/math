# PAPER-V2 independent verification

Target: `paper_work/full/main.pdf` (MD5 0168676dc8eeefa895462d86d4f0820e; identical to `paper.pdf`)
Date: 2026-11-30. Read-only check; no paper source or PDF was modified.

## 1. Format

| Check | Result | Evidence |
|---|---|---|
| Total pages 30 | PASS | `pdfinfo`: Pages 30; A4 |
| Summary sheet p1 | PASS | p1 "2026 APMCM summary sheet", title, abstract, keywords |
| Contents p2 | PASS | p2 "Contents", entries 1-9 and A-C |
| Body p3-p26, 24 pp | PARTIAL | Body starts p3, but main text continues onto p27 (Limitations items 6-7, top of p27). References also start p27; Appendix A heading is at the bottom of p27. Body content therefore spans p3-p27 = 25 pages, still within the 25-page cap, but not 24 pages as stated |
| Appendix p27-p30, 4 pp | PASS | A heading p27; A.1/B.1 p28; B.2/C.1 p29; software p30. Appendix A starts on the same page as References |
| Body font 11 pt | PASS | `pdftohtml -zoom 1`: page 3 body fontspec size 11 pt; summary page 12 pt |
| Header every page `Team Capmcm263XXXXX ... Page N of 30` | PASS | 30/30 pages contain "Page N of 30"; left header present on all pages. Summary sheet p1 uses "Team Number: apmcm263XXXXX", inconsistent with the header spelling "Capmcm" (minor) |
| No `??` | PASS | 0 matches in extracted PDF text |
| No undefined citations | PASS | final `paper.log`: 0 undefined citations; 13 cite keys, 13 bibliographic entries. Note: `main.log` is a stale first-pass log (29 pages, undefined refs) and does not correspond to the final PDF |
| No CJK characters | PASS | Unicode CJK range scan over all 30 extracted pages: 0 hits |
| 8 figures / 9 tables all referenced | PASS | Figures 1-8 referenced pp3-23; Tables 1-5 referenced pp5-17; A.1 p7/p27, B.1/B.2 p24, C.1 p28. See appendix ordering issue below |

## 2. Requirement matrix

Legend: PASS = requirement met with explicit analysis; PARTIAL = material part missing or only a range/statement.

| Req. | Verdict | Evidence |
|---|---|---|
| Q1 R1 descriptive statistics + visualizations | PARTIAL | §3.3.1 p7 and Table A.1 p28 cover all eight measures with per-cell n and structural missingness; no dedicated distribution/boxplot/descriptive visualization appears in body or appendix (Figs 2-3 are DFA and cross-question, not descriptive) |
| Q1 R2 principal differences | PASS | §3.3.2 p7: KW/BH, low-mode proportions 4/44, 15/40, 9/24, Fisher p values, structural tests, beat test |
| Q1 R3 main influencing factors | PASS | §3.3.3 p7: RF permutation importance, MI, PIC analogue, standardised coefficients, ranks |
| Q1 R4 three-class classifier | PASS | §3.3.4 p8, Table 3: eight classifiers, DFA, two-question key, LOOCV, calibration |
| Q1 R5 >=2 nonparametric tests | PASS | §3.3.5 p8: Kruskal-Wallis, Mann-Whitney U with Cliff's delta/BH, Fisher exact |
| Q1 R6 classification + propagation/playback / robustness | PASS | §3.3.6 p9: F(d), P(d), E(d), radii and ranking; caveat that Q2 uses official labels, not Q1 predictions |
| Q1 R7 key measures for downstream | PASS | §3.3.7 p10: three tiers (structural flags; F01/duration; Fpeak/pulse rate); states numeric F02 never imputed |
| Q2 P2.1 composite fidelity F(d) | PASS | §4.4.1 p12, Eq. (1) p11, Fig. 4 p12: Fisher-z composite of three representations |
| Q2 P2.2 degradation models | PASS | §4.4.2 p12: four-parameter logistic parameters, SSE, k-profile, model-form/AICc comparison |
| Q2 P2.3 tiered thresholds | PASS | §4.4.3 p12: 0.50/0.60/0.70 tiers, point distances 92.46/144.65/131.77 m at 0.50 |
| Q2 P2.4 effective distances + uncertainty/sensitivity | PASS | §4.4.4 p13, Table 4, Fig. 5 p14: point, CI, k-profile, model-form, replicate spread; five sensitivity layers |
| Q2 P2.5 long-range robustness ranking | PASS | §4.4.5 p14: flat closest at all tiers, mod furthest at 0.50, tv at 0.60/0.70; mod-tv overlap stated |
| Q2 P2.6 cross-question consistency | PASS | §4.4.6 pp14-15: Q3 reconciliation, Q1 far-field ordering, Q4 use of F(d); behavioural layer exploratory |
| Q3 P3.1 overall response rates | PASS | §5.2 p16: 64.7% vs 12.9%, RD +51.8 pp [43.2, 60.4], exact McNemar p=7.75e-20 |
| Q3 P3.2 predictors | PASS | §5.3 pp16-17: Context, CallType, Distance, Npenguins; pooled OR 16.05; type p=0.626; distance p=0.459 |
| Q3 P3.3 three behaviours | PASS | §5.4 p17: separate heads-up, vocal, approach models; Firth for approach |
| Q3 P3.4 eight response profiles | PASS | §5.5 p17, Table 5, Fig. 6 p18: distributions and exact paired McNemar with BH |
| Q3 P3.5 unified model + call-type effects | PASS | §5.6 pp18-19: Firth eight-category multinomial logit, hurdle decomposition, matched-pair sensitivity |
| Q3 P3.6 intensity/latency model + numerical table | PARTIAL | §5.7 p19 has NB2/Gamma intensity models and Weibull AFT, but no numerical table of predicted latency by call type at 50/100/150 m (N=8). It gives only the range "1.85-3.07 s"; source Q3 Table 9 has per-type values and a 1.75 s minimum (mod at 50 m) |
| Q4 P4.1 index + weights/ecology | PASS | §6.1 p21 and §6.3.1 p22: E=F*P, equal Fisher-z primary, Q1-information/entropy sensitivity, ecological interpretation. Scope narrowed to any-response, not the eight-profile distribution (explicitly stated p21) |
| Q4 P4.2 radius / responders | PASS | §6.3.2 p22: E=0.5 radii 39.83/91.98/128.06 m, F radii, N*q*P responder counts |
| Q4 P4.3 sensitivity to responding proportion | PASS | §6.3.3 p24: q in {0.3,0.5,0.7,1.0}, N in {3,8,15}, independent-bird inversion |
| Q4 P4.4 threshold + 5-20% decay | PASS | §6.3.4 p24: F=0.5/0.6/0.7, 5/10/20% decay, E and F chains, upper/lower envelopes, P held fixed stated |
| Q4 P4.5 experimental improvements | PASS | §6.3.5 p24 + Appendix Table B.1 p28 (7 items with quantitative basis and conditions) |
| Q4 P4.6 conservation recommendations | PASS | §6.3.5 p24 + Appendix Table B.2 p29 (7 items with basis, conditions, limitations) |

Summary: 23 PASS, 2 PARTIAL (Q1 R1, Q3 P3.6), 0 FAIL. No requirement is absent.

## 3. Numeric spot-check

All headline values checked against section CSVs/reports. `value` is what the paper prints; `source` is the computed/source value.

| # | Quantity | Paper value (page) | Source / computed | Status |
|---|---|---|---|---|
| 1 | Q1 two-question key accuracy | 94.44%, 102/108 (p1, p8, p25) | `ex1_work/analysis/q1_rule.csv`: 0.944444, 102/108 | PASS |
| 2 | Q1 DFA S1 accuracy | 38.89% (p1, p8, p25) | `ex1_work/analysis/q1_dfa.csv`: 0.388889 | PASS |
| 3 | Q1 DFA S2 accuracy | 90.74% (p1, p8, p25) | `q1_dfa.csv`: 0.907407 (98/108) | PASS |
| 4 | Q2 flat F=0.50 radius | 92.46 m (p1, p12, Table 4 p13) | `q2_work/model_v2/q2_distance_table_v2.csv`: 92.4593 m | PASS |
| 5 | Q2 mod F=0.50 radius | 144.65 m (p1, p12, Table 4) | 144.6498 m | PASS |
| 6 | Q2 tv F=0.50 radius | 131.77 m (p1, p12, Table 4) | 131.7696 m | PASS |
| 7 | Q2 tv k-profile range at 0.50 | 128.06-204.09 m (p9, p13) | 128.0552-204.0865 m | PASS |
| 8 | Q3 any-response call rate | 64.7% (p1, p16) | 90/139 = 64.75%; `q3_combo_desc.csv` no-response 35.25% | PASS |
| 9 | Q3 any-response control rate | 12.9% (p1, p16) | 18/139 = 12.95% | PASS |
| 10 | Q3 pooled Type OR | 16.05 [8.37, 30.78] (p1, p16) | `q3_work/fix/q3_logit_v2.csv`: 16.0518 [8.371, 30.780] | PASS |
| 11 | Q4 flat E=0.5 radius | 39.83 m (p1, p22, p24) | `q4_work/analysis/q4_radius_v2.csv`: 39.8255 m | PASS |
| 12 | Q4 mod E=0.5 radius | 91.98 m (p1, p22, p24) | 91.9791 m | PASS |
| 13 | Q4 tv E=0.5 radius | 128.06 m (p1, p22, p24) | 128.0606 m | PASS |
| 14 | Q4 joint F/P upper bounds | 73.6/140.1/175.2 m (p1, p22, p24) | 73.633/140.074/175.233 m | PASS |
| 15 | Q4 20% decay E(5 m) | 0.4759/0.4989/0.4894; mod margin 0.00107 (p24, p26) | `q4_work/analysis/q4_scen_e_v2.csv`: 0.475913/0.498933/0.489368; margin 0.001067 | PASS |
| 16 | Q4 responders at d*, N=8, q=1 | 5.42/5.67/5.94 (p22, p24) | `q4_responders_v2.csv`: 5.4212/5.6745/5.9357 | PASS |
| 17 | Q2 observed 256 m maxima | 0.317/0.386/0.419 (p12, p13) | `q2_distance_table_v2.csv`: 0.3169/0.3858/0.4186 | PASS |
| 18 | Q1 Fpeak low-mode shares | 9.09/37.5/37.5% (p7) | `q1_fpeak_mixture.csv`: 9.0909/37.5/37.5% | PASS |
| 19 | Q1 F01 mutual information | 0.1328 nats (p7, p10) vs "at most 0.090849 for any continuous measure" (p7) | 0.1328 = `q1_importance.csv mi_mean_nats`; 0.090849 = `q1_information.csv` quartile-binned MI | FLAG: two estimators in the same paragraph, unlabeled |
| 20 | Q3 AFT predicted median range | 1.85-3.07 s (p19) | Q3 report Table 9: mod at 50 m = 1.75 s; full range 1.75-3.07 s | FLAG: lower bound should be 1.75 s |

Also checked: Q2 256 m mean/max/n (0.176/0.251/0.279; maxima above; n=290/300/210) match CSV; Q4 entropy radii 18.79/66.50/92.65 m and Q1-information 47.09/100.39/128.91 m match `q4_sensitivity.csv`.

## 4. Red-line table

| Red line | Verdict | Evidence |
|---|---|---|
| No ">=256 m right-censored" claim | PASS | p1 "earlier right-censored reading is withdrawn"; p13 "not right-censoring and not tv reaches at least 256 m"; p9 only refers to refits "previously called censored", all lacking a 256 m observation |
| No structural zero / true RRR infinity | PASS | no "structural zero"/"infinity" strings; p16-p17 call 0/139 "sample zeros", "not identified"; p24 "not structural impossibility"; Firth RRR finite with dagger |
| 20% decay not "all communication fails" without upper-envelope caveat | PASS | p24 "it is not true that all communication fails"; p26 "upper envelopes retain radii of 36.5-127.9 m, so 'all communication fails' is not supported" |
| E not a probability | PASS | p20 "E is a dimensionless index, not a probability"; p21 "E is not a probability"; p27 limitation 6 repeats |
| E=0.6/0.7 not recognition thresholds | PASS | p20 "F thresholds are similarity criteria, not perceptual thresholds"; p23 Fig. 7 caption "supplementary E levels, not recognition thresholds"; p24 uses F-threshold radii; p29 CON7 |
| No old 256 m / censoring / zero claims in figures | PASS | Fig. 1 has result pills only; Fig. 4 caption says no observed 256 m value exceeds 0.5; Fig. 7 caption repeats the E-threshold caveat |

## 5. Appendix and figure/table audit

- Appendix Tables A.1, B.1, B.2, C.1 all exist. Software versions on p28/p30: Python 3.14.6, NumPy 2.4.6, SciPy 1.18.0, scikit-learn 1.9.0, Matplotlib 3.11.0, TeX Live 2026.
- Appendix ordering is broken: Table B.1 is on p28 before the "B. Experimental and Conservation Recommendations" heading; Table B.2 is on p29 after the "C. Software and Source-Code Inventory" heading. The reader encounters C before B.2. This is a float/section placement defect, not a missing table.
- Figure 1 (p4) is the compressed legible workflow: three phases (DATA & PREP, MODEL DEVELOPMENT Q1-Q4, APPLICATION), one-line Q1-Q4 methods, result pills (key 94.4%; F(d)+uncertainty; P(d), 5-200 m; 39.8/92.0/128.1 m), synthesis band, and validation/sensitivity band. PASS.
- Figure 2(b) has some overlapping loading labels (Q25/Q50 near arrows), but remains readable at 150 dpi. Minor.
- Body page 27 has only Limitations items 6-7 before References; the 25-page body therefore has no page-limit margin if references are counted.

## 6. Prioritized issues

1. HIGH (requirement): Q3 P3.6 lacks the required numerical table of predicted latency for each call type at 50/100/150 m with Npenguins at its median. p19 gives only "1.85-3.07 s" and no per-type table; Q3 source Table 9 exists but was dropped. Also the correct full range is 1.75-3.07 s.
2. HIGH (presentation): Appendix A/B/C order is wrong. Table B.1 precedes the B heading (p28); Table B.2 follows the C heading (p29), so Appendix C begins before Appendix B's second table. Fix float placement/`\clearpage`.
3. MEDIUM (format claim): body content is p3-p27, not p3-p26. Limitations spills onto p27 and references/Appendix A start there. Body = 25 pages, exactly at the cap if references are counted; the stated "24 pages" is inaccurate. No hard page-limit violation.
4. MEDIUM (requirement, low severity): Q1 R1 has descriptive statistics (Table A.1) but no dedicated descriptive visualization of the eight measures in body/appendix.
5. MEDIUM (consistency): p5 says Python 3.13; p28/p30 say Python 3.14.6 with pinned library versions. Correct p5 to 3.14.6.
6. MEDIUM (numeric provenance): p7 uses F01 MI 0.1328 nats and also says "at most 0.090849 for any continuous measure" in the same paragraph. These are different estimators (`mi_mean_nats` vs quartile-binned MI) but the paper does not label them; a reader sees a contradiction.
7. MEDIUM (numeric provenance): p9 says "63 refits previously called censored", p13 says tv's "50/50/43 boundary refits at 0.50/0.60/0.70". Q2 audit2 records 63/63/54 censored refits under a different definition; the current `q2_distance_table_v2.csv` has 50/50/43 boundary refits. Reconcile or label the 63 as a historical/alternative count.
8. LOW: header "Team Capmcm263XXXXX" vs summary "apmcm263XXXXX" and "Team Number: apmcm263XXXXX". Confirm the intended team string; "Capmcm" looks like a typo for "APMCM".
9. LOW: p15 reports distance p=0.458 (control-reference model) while p1/p16 report p=0.459 (pooled model); both are in source CSVs, but the two models should be labeled or harmonized.
10. LOW: build artifacts stale: `main.log` describes a 29-page first pass with undefined references; `paper.log` is the clean 30-page final. `README.md` still says 28 pages, "Page N of 28", body 24, appendix 3.
11. LOW: Figure 2(b) label overlap; no scientific impact.

## 7. Bottom line

No red-line violation and no hard page-limit violation. Requirement coverage is 23/25 PASS with two PARTIALs (Q1 R1 visualization; Q3 P3.6 latency table). The most consequential issue is the missing P3.6 numerical latency table; the most visible presentation issue is the Appendix B/C table ordering. Headline numbers are otherwise consistent with the Q1-Q4 CSVs, including all twelve values named in the verification brief and the 20% decay upper-envelope caveat.
