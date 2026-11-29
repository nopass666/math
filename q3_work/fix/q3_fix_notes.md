# Q3-F fix notes — Q3 blockers B1–B3 and sensitivities M1/M2/M7/M8/M9

- Date: 2026-11-29
- Agent: Q3-F
- Environment: `C:/ProgramData/Anaconda3/python.exe` (Python 3.14.6; numpy 2.4.6, pandas 3.0.3, scipy 1.18.0, statsmodels 0.14.6, matplotlib 3.11.0). **lifelines is not installed and is not used.**
- Data: `2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv` (278 x 40).
- Isolation: everything below is under `q3_work/fix/`; no tracked file was modified. Committed outputs in `2026APMCM_C_Q1Q3/data_derived/` were only read for comparison.
- Reproduction: `C:/ProgramData/Anaconda3/python.exe q3_work/fix/run_all.py` — **exit 0**, ~35 s, fixed seed 20261126. Full stdout in `q3_work/fix/run_all_log.txt`.

## 0. Verdict

| Item | Status | Evidence |
|---|---|---|
| B1 pipeline not reproducible | **Closed** | End-to-end exit 0; singular-Hessian fallback added; committed `q3_presp` reproduced to 7.8e-7; committed `q3_pred` medians reproduced to 6.1e-3 s; no lifelines |
| B2 wrong responder definition | **Closed** | `q3_latency_v2.csv` selects `YesNo==1`; approach events 28→23, vocal 78→76; 5 of 27 cell medians change |
| B3 F7 invents censoring | **Closed** | `F7_v2.pdf` is conditional-on-response (all responders are events); 0 censoring times assumed; non-responders excluded and labelled |
| M1 distance mismatch | Addressed | 90/139 mismatched pairs disclosed; 49-pair matched McNemar; paired distance-adjusted conditional logit (any OR 35.68 [8.75, 145.53]) |
| M2 combination inference | Addressed | Exact paired McNemar + BH for all 8 combinations; permutation floor removed |
| M7 prediction grid | Addressed | `q3_presp_v2.csv` restricted to the 13 observed distances 5–200 m; 50/100/150 m explicit |
| M8 zero-latency clip | Addressed | 0.1/0.5/1.0 s clip and exclude-zeros full-fit AFT table; tv 50 m 2.379→3.220 s when zeros are excluded |
| M9 60 s duration ceiling | Addressed (flagged) | 4/55 heads-up and 7/23 approach responders at exactly 60 s; not modelled, only reported |

## 1. B1 — reproducible pipeline, no lifelines

### 1.1 Robust bootstrap logistic fit (`q3_presp`)

The old `_build_presp` crashed on the 9th replicate (0-based index 8) where all 36 resampled `searching` call trials responded, making the context coefficient completely separated and the Newton Hessian singular. `fit_logit_robust` now catches `np.linalg.LinAlgError`, catches non-converged Newton fits, and refits with BFGS (cluster-robust first, non-robust BFGS as a second fallback). Failure counts over the same 200 resamples / 400 fits used by the committed grid:

| Counter | Count |
|---|---:|
| Newton singular, full model (call type + context + distance + Npenguins) | **8 / 200** |
| Newton singular, context-free model | **0 / 200** |
| Newton non-converged, full model | **23 / 200** |
| Newton non-converged, context-free model | **0 / 200** |
| Bootstrap replicates needing at least one fallback | **31 / 200** |
| BFGS fallback fits attempted | 31 |
| BFGS fallback fits that failed | **0** |
| Final unrecovered failures | **0** |

The singular replicate is the one Q3-A identified: replicate 8 (0-based) has 36/36 `searching` trials responding. After refitting non-converged Newton fits, the committed old-grid `q3_presp.csv` is reproduced to:

- max |Δp_resp| = **7.75e-7**
- max |Δci_low| = **2.11e-5**
- max |Δci_high| = **1.41e-6**

(0 of 84 rows differ by more than 1e-5 in `p_resp`.) The v2 table is nevertheless computed from the robust fits, so the shipped pipeline no longer depends on a fragile Newton step.

Other committed tables reproduce deterministically under the new code (fixed seed unchanged):

| Table | max absolute difference vs committed |
|---|---|
| `q3_rate` | diff 8.3e-17, CI 5.6e-17, McNemar p 2.6e-26 |
| `q3_logit` | OR 2.1e-14, CI 4.8e-13, p 3.4e-15 |
| `q3_combo` probabilities | 6.9e-17 |

### 1.2 Self-contained Weibull AFT (`q3_pred`)

`run_c06_v2` implements the AFT directly (`log T = X beta + sigma W`, all events, conditional on responding) with `scipy.optimize.minimize` (L-BFGS-B, tight tolerances; Powell retry if the line search terminates abnormally). Design: intercept + mod + tv + Distance + Npenguins; `Npenguins = 8` for prediction. The full fit converged with sigma = **0.704788**.

Bootstrap (200 resamples, seed 20261126): 194 L-BFGS-B fits OK, **6 abnormal line-search terminations, all 6 recovered by Powell, 0 unrecovered**. Compared with the committed lifelines `q3_pred.csv`:

- max |Δ bootstrap median| = **0.0061 s** (worst cell tv @ 50 m: committed 2.3559 s → 2.3498 s)
- max |Δ ci_low| = **0.0383 s** (tv @ 150 m lower bound: 1.8458 → 1.8840 s)
- max |Δ ci_high| = **3.97e-5 s**

All other CI endpoints agree to <4e-5 s. The 0.038 s lower-bound difference is optimizer/Monte-Carlo noise in a cell with 1 responder, not a specification change. `q3_pred_v2.csv` also carries the full-fit median (`median_fullfit`), addressing audit minor m6 (committed `latency_median` is the median of the 200 bootstrap predictions; full-fit values differ by up to 0.146 s, e.g. tv 100 m 2.680 vs 2.826 s).

## 2. B2 — corrected responder definition

`q3_latency_v2.csv` uses **call rows only** and defines a responder as the behaviour-specific flag equal to 1: `HeadsUpYesNo==1`, `VocalYesNo==1`, `ApproachYesNo==1`. Every flag-positive call row has a recorded latency (verified by assertion). `n_nonresponders = n_trials − n_events`; the ambiguous word "censored" is no longer used.

Responder totals:

| Behaviour | Committed (latency non-missing) | Corrected (`YesNo==1`) |
|---|---:|---:|
| Heads-up | 55 | **55** (unchanged) |
| Vocal | 78 | **76** |
| Approach | 28 | **23** |

The excluded call rows are the 5 approach rows with `ApproachYesNo=0` but a recorded latency (expID 25, 53, 80, 129, 130; all have `ApproachDuration=0`, `ApproachRelDist=0`) and the 2 call vocal rows expID 136 and 160 (the other 2 of the 4 known vocal inconsistents are control rows and never enter the call-only table). Overall call responder medians: heads-up **2.0 s** (n=55), vocal **2.9 s** (n=76), approach **8.0 s** (n=23).

Exactly 22 of 27 cell medians are unchanged. The five changes are:

| Behaviour | Call type | Context | n events old → new | Committed median (s) | Corrected median (s) | Δ (s) |
|---|---|---|---:|---:|---:|---:|
| vocal | tv | after | 6 → 5 | 7.15 | **8.9** | +1.75 |
| vocal | tv | searching | 16 → 15 | 2.40 | **2.7** | +0.30 |
| approach | flat | after | 3 → 2 | 9.00 | **8.0** | −1.00 |
| approach | tv | after | 3 → 2 | 5.00 | **19.5** | +14.50 |
| approach | tv | commuting | 8 → 5 | 8.50 | **9.0** | +0.50 |

This is the audit's B2 cell list; the headline change is approach tv/after 5.0 → 19.5 s. `q3_pred_v2.csv` is numerically unchanged relative to the committed heads-up predictions because `HeadsUpYesNo==1` is equivalent to "latency recorded" for heads-up (55/55); it is regenerated only to remove lifelines and to state the definition explicitly.

## 3. B3 — F7 without invented censoring

`F7_v2.pdf` replaces the old KM, which filled every non-responder with 10 s and `event=0`, by a **conditional-on-response** survival curve. For each distance (50/100/150 m) only heads-up responders are used, and every observed latency is an event. There is no censoring time: the observation window is not recorded in Data02, so none is imputed. The legend reports responders/trials (50 m: 12/21; 100 m: 9/30; 150 m: 1/8), and the figure carries the note "Non-responders excluded. The observation window is not recorded, so no censoring time is imputed."

This curve answers "how long do responders take?", not "what fraction of trials respond by time t". The latter is not identifiable from these data without an external observation-window definition. The 150 m curve is based on a single responder and should be read as descriptive only.

## 4. M1 — within-pair distance mismatch

- Distance differs between call and control in **90 / 139** pairs (49 equal). Median |gap| = **20 m**, max = **150 m**; call is closer in 52 pairs and farther in 38.
- Npenguins differs in **2 / 139** pairs: expID 42 (5 vs 3) and expID 66 (6 vs 10).

McNemar exact in the 49 distance-matched pairs (risk difference and exact p):

| Behaviour | b | c | Risk difference | Exact p |
|---|---:|---:|---:|---:|
| any | 27 | 2 | +0.5102 | 1.62e-6 |
| headsup | 11 | 1 | +0.2041 | 6.35e-3 |
| vocal | 28 | 1 | +0.5510 | 1.12e-7 |
| approach | 9 | 0 | +0.1837 | 3.91e-3 |

In the 90 mismatched pairs the corresponding differences are larger for heads-up (+0.3556, p=1.94e-8) than in matched pairs (+0.2041), while any (+0.5222), vocal (+0.4889) and approach (+0.1556) are close to their matched values. The heads-up effect size is therefore inflated by the distance imbalance; the qualitative conclusion survives matching.

Paired, distance-adjusted conditional logit (`Type + Distance`, groups = expID; 139 pairs):

| Behaviour | Type OR [95% CI] | p | Distance OR per m | Unadjusted Type OR |
|---|---|---:|---:|---:|
| any | **35.68 [8.75, 145.53]** | 6.25e-7 | 0.99324 [0.9585, 1.0292], p=0.709 | 37.00 |
| headsup | 18.52 [4.43, 77.39] | 6.33e-5 | 0.97320 [0.9450, 1.0022], p=0.0697 | 15.00 |
| vocal | 35.50 [8.62, 146.24] | 7.72e-7 | 0.99657 [0.9640, 1.0302], p=0.839 | 36.50 |
| approach | not estimable | — | — | — |

Approach is not estimable because 0/139 control trials responded (complete separation). The conditional OR is a discordant-pair estimand and is not directly comparable with the marginal pooled OR (16.05); it is reported as a robustness check.

## 5. M2 — exact paired McNemar for behaviour combinations

`q3_combo_v2.csv` replaces the global-shuffle permutation p-values (floored at 1e-4) with exact paired McNemar tests and Benjamini–Hochberg correction across the 8 combinations.

| Combination | b | c | Exact p | BH q | Committed permutation p |
|---|---:|---:|---:|---:|---:|
| HU0_VO0_AP0 | 2 | 74 | 7.75e-20 | 6.20e-19 | 1.0e-4 |
| HU0_VO0_AP1 | 1 | 0 | 1.00 | 1.00 | 1.00 |
| HU0_VO1_AP0 | 27 | 3 | 8.43e-6 | 2.25e-5 | 1.0e-4 |
| HU0_VO1_AP1 | 5 | 0 | 0.0625 | 0.100 | 0.0643 |
| HU1_VO0_AP0 | 8 | 11 | 0.648 | 0.740 | 0.670 |
| HU1_VO0_AP1 | 3 | 0 | 0.250 | 0.333 | 0.246 |
| HU1_VO1_AP0 | 28 | 0 | 7.45e-9 | 2.98e-8 | 1.0e-4 |
| HU1_VO1_AP1 | 14 | 0 | **1.22e-4** | **2.44e-4** | 1.0e-4 |

The three dominant cells are far more significant than the 1e-4 floor suggested. For HU1_VO1_AP1 the old permutation p (1.0e-4) was mildly anti-conservative relative to the exact paired p (1.22e-4); BH still leaves it significant at q=2.44e-4.

## 6. M7 — prediction grid restricted to playback support

`q3_presp_v2.csv` has 156 rows = 3 call types × 4 context levels (`after`, `commuting`, `searching`, `all`) × 13 observed distances **5, 10, 20, 30, 40, 50, 60, 70, 80, 100, 120, 150, 200 m**. The old 4 m and 256 m extrapolations are gone. `Npenguins` is fixed at 8. Predictions at the problem's key distances, context = all, mean over 200 robust bootstrap fits [2.5%, 97.5%]:

| Call type | 50 m | 100 m | 150 m |
|---|---|---|---|
| flat | 0.672 [0.519, 0.818] | 0.640 [0.497, 0.795] | 0.605 [0.356, 0.802] |
| mod | 0.732 [0.577, 0.873] | 0.704 [0.559, 0.849] | 0.670 [0.441, 0.862] |
| tv | 0.782 [0.651, 0.896] | 0.758 [0.619, 0.885] | 0.728 [0.531, 0.876] |

All 156 rows satisfy 5 ≤ distance ≤ 200 m.

## 7. M8 / M9 — zero-latency clip and the 60 s ceiling

### 7.1 Zero-latency sensitivity (full-fit AFT medians)

8 call heads-up responders have `HeadsUpLatency = 0`; C06 clips them to 0.5 s. Full-fit predicted medians (s) under alternatives:

| Variant | n | tv 50 m | tv 150 m | max |Δ| vs clip 0.5 | tv 50→150 increase |
|---|---:|---:|---:|---:|---:|
| clip 0.5 s (shipped) | 55 | 2.379 | 3.020 | 0 | **+26.9%** |
| clip 0.1 s | 55 | 1.977 | 2.668 | 0.402 | +35.0% |
| clip 1.0 s | 55 | 2.615 | 3.203 | 0.236 | +22.5% |
| exclude zeros | 47 | **3.220** | **3.354** | **0.841** | **+4.2%** |

The paper's "~30% increase with distance" is therefore entirely dependent on the 0.5 s clip: excluding zero-latency responders leaves only a +4.2% gradient. The full 4-variant × 9-cell table is in `q3_fix_sensitivity.csv` (`analysis=aft_zero_clip`).

### 7.2 60 s duration ceiling

Among call responders, `HeadsUpDuration` equals exactly 60 s in **4/55 (7.3%)** heads-up responders (median duration 22.0 s) and `ApproachDuration` equals exactly 60 s in **7/23 (30.4%)** approach responders (median 32.0 s). Both variables max out at 60, consistent with a recording/observation cap. These are reported as ceiling counts only; no duration model is fitted here, so the values are not treated as ordinary continuous observations.

## 8. Output manifest (`q3_work/fix/`)

| File | Rows | Content |
|---|---:|---|
| `q3_rate_v2.csv` | 4 | Paired rates, exact McNemar, paired bootstrap CI (reproduces committed) |
| `q3_logit_v2.csv` | 73 | Cluster-robust logits; adds `n_events`, `call_only`, `converged` |
| `q3_presp_v2.csv` | 156 | Response grid on 5–200 m support, robust bootstrap CI |
| `q3_latency_v2.csv` | 27 | Conditional latency medians with `YesNo==1` responder definition |
| `q3_pred_v2.csv` | 9 | Heads-up Weibull AFT, bootstrap median + full-fit median + CI |
| `q3_combo_v2.csv` | 8 | Exact paired McNemar and BH q-values per combination |
| `q3_fix_sensitivity.csv` | 127 | M1 matched/mismatched McNemar, conditional logit, M8 zero clip, M9 ceiling, M2 exact p, B1 failure counts, B2 changed cells, reproduction checks, M7 grid metadata |
| `figures/F6_v2.pdf` | — | Response rate by context (Wilson CI) |
| `figures/F7_v2.pdf` | — | Conditional-on-response heads-up latency by distance (no censoring) |
| `run_all.py` | — | One-command pipeline (exit 0, no lifelines) |
| `run_all_log.txt` | — | Full stdout of the final run |

## 9. Remaining limitations

1. **AFT scope.** The Weibull AFT models heads-up latency only. Vocal and approach latencies are summarised empirically; no AFT/regression is fitted for them.
2. **Conditional-on-response estimand.** Both `q3_pred_v2.csv` and F7_v2 condition on responding. They do not estimate the population response-time distribution; that would require a known observation window, which Data02 does not record.
3. **Bootstrap CI endpoint.** `q3_pred_v2` median predictions reproduce the lifelines values to 0.0061 s, but the tv/150 m lower CI endpoint differs by 0.038 s (1.884 vs 1.846 s) because of optimizer/Monte-Carlo differences in a 1-responder cell. All other CI endpoints agree to <4e-5 s.
4. **Conditional logit estimand.** The M1 conditional OR (35.68 for any response) is a within-pair discordant-pair effect and is not on the same scale as the marginal pooled OR (16.05). It is a robustness check, not a replacement.
5. **Distance mismatch remains.** The main paired tests are on the as-recorded pairs; the mismatch (90/139) is disclosed but not corrected in the headline rates. Matched-pair McNemar and the distance-adjusted conditional logit show the direction is robust, but the heads-up effect size is inflated in mismatched pairs (+0.356 vs +0.204).
6. **Duration and intensity models.** The 60 s ceiling is counted and flagged, not modelled. Count/duration models (audit M4) remain out of scope for this fix.
7. **Monte Carlo error.** `q3_presp_v2` CIs use 200 bootstrap replicates (the same convention as the committed table); `q3_latency_v2` CIs use 1000. Unchanged latency cells can therefore have slightly different CIs from the committed 200-replicate table even though their medians are identical (e.g. heads-up flat/commuting lower bound 0.975 vs 1.0 s).
8. **Fixed prediction covariates.** The response grid fixes `Npenguins = 8`; predictions at other group sizes require refitting or re-prediction.
9. **Original artifacts untouched.** The committed `q3_*.csv` files and `05_q3.tex` are unchanged; this directory is the proposed replacement.

## 10. Acceptance checklist

- [x] `run_all.py` exits 0 in the isolated copy without lifelines.
- [x] B1 closed: robust fallback, failure counts reported, committed `q3_presp` reproducible to 7.8e-7 and `q3_pred` medians to 6.1e-3 s.
- [x] B2 closed: `q3_latency_v2.csv` and `q3_pred_v2.csv` use `YesNo==1`; changed cells reported.
- [x] B3 closed: `F7_v2.pdf` conditional on response, no censoring time invented.
- [x] M1, M2, M7, M8, M9 addressed with numbers in `q3_fix_sensitivity.csv` and this note.
- [x] v2 tables exist; all numbers generated by `run_all.py` with fixed seed 20261126.
