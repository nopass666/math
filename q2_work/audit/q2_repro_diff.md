# Q2 Reproduction Diff — regenerated vs committed `q2_analysis/`

Sub-agent: Q2-A (audit)
Date: 2026-11-29
Repo root: `C:\Users\admin\Desktop\亚太杯\math`

This report compares **every committed CSV** in `q2 yazeli/q2_analysis/` (20 files)
against an isolated re-run of the authors' two scripts.

---

## 1. What was run

| # | Command (isolated copy) | Exit | Duration | Outputs |
|---|---|---:|---|---|
| 1 | `python q2_model_compare.py` | **0** | 4m01s | 11 CSVs + `q2_analysis_notes.md` |
| 2 | `python q2_complete_analysis.py` (no reportlab) | **1** | <1s | none — `ModuleNotFoundError` at line 9 |
| 3 | `python q2_complete_analysis.py` (reportlab stub) | **0** | 1m57s | all 20 CSVs + `README.md` + notes + 6 PDFs (stub) |
| 4 | `python q2_complete_analysis.py` (real reportlab 5.1.2) | **0** | 1m39s | all 20 CSVs + `README.md` + notes + 6 real PDFs |

- Copy: `q2_work/audit/code_copy/` (`q2_model_compare.py`, `q2_complete_analysis.py`).
- `DATA_DIR` edited at `code_copy/q2_model_compare.py:10-12` to
  `C:\Users\admin\Desktop\亚太杯\math\2026APMCM_C_Q1Q3\data\raw`.
  The original `q2 yazeli/q2_model_compare.py:10-13` still points at
  `E:\数模\...\date`.
- `OUT_DIR` is `Path(__file__).with_name("q2_analysis")` (`q2_model_compare.py:14`),
  so all output landed in `q2_work/audit/code_copy/q2_analysis/`.
- Run 2 exact error (from `q2_work/audit/logs/complete_analysis_noreportlab.stderr.txt`):

  ```
  File "...\q2_work\audit\code_copy\q2_complete_analysis.py", line 9, in <module>
      from reportlab.lib import colors
  ModuleNotFoundError: No module named 'reportlab'
  ```

- Runs 3 and 4 produced **bit-identical CSVs, README.md and q2_analysis_notes.md**
  (verified with `cmp` on all 22 files; the 6 PDFs differ because the stub wrote
  placeholders). The stub is therefore a faithful substitute for the numeric core;
  the reportlab dependency affects only the figures.
- Run 4 was made after the coordinator installed reportlab 5.1.2 (user
  site-packages, not importable under `python -I`). **All outputs listed in this
  report are from run 4**; run 3 is preserved at
  `q2_work/audit/code_copy/q2_analysis_stubrun/` and is identical.

Environment: Python 3.14.6, numpy 2.4.6, pandas 3.0.3, scipy 1.18.0,
matplotlib 3.11.0, statsmodels 0.14.6; reportlab 5.1.2.

## 2. Comparison method

- Rows are aligned on explicit key columns per file (e.g.
  `(call_type, rep_id, distance_m)` for the composite tables, `(call_type, model)`
  for `q2_model_comparison.csv`, `(scheme, call_type, threshold)` for the
  sensitivity table). Row-order differences therefore do not create false diffs.
- "Max abs diff" is the maximum absolute difference over matched rows for a
  numeric column. Missing/extra rows are counted from the key sets.
- `parameters_json` columns are parsed and compared numerically parameter by
  parameter (the "JSON max diff" column in the summary table below).
- All zero-difference columns are included in Appendix A.

## 3. Summary table (20/20 committed CSVs)

| File | Committed rows | Rerun rows | Missing rows | Extra rows | Max abs numeric diff | Worst column | JSON max diff | Verdict |
|---|---:|---:|---:|---:|---:|---|---:|---|
| q2_all_model_distances.csv | 153 | 153 | 0 | 0 | 2.500e-02 | distance_m | 0 | REPRODUCES (≤0.025 m; 5 grid steps) |
| q2_behavior_threshold_distances.csv | 9 | 9 | 0 | 0 | 4.000e-02 | distance_m | 0 | REPRODUCES (≤0.04 m; statuses unchanged) |
| q2_bootstrap_distances.csv | 2610 | 2610 | 0 | 0 | 1.550e+02 | distance_m | 0 | DIFFERS at row level (quantiles stable) |
| q2_composite.csv | 6300 | 6300 | 0 | 0 | 0 | — | 0 | **EXACT** |
| q2_composite_weighted.csv | 5850 | 5850 | 0 | 0 | 0 | — | 0 | **EXACT** |
| q2_distance_summary.csv | 21 | 21 | 0 | 0 | 0 | — | 0 | **EXACT** |
| q2_distance_table.csv | 9 | 9 | 0 | 0 | 2.183e+00 | ci_high | 0 | DIFFERS (interval endpoints ≤2.18 m) |
| q2_long.csv | 18900 | 18900 | 0 | 0 | 0 | — | 0 | **EXACT** |
| q2_model_comparison.csv | 51 | 51 | 0 | 0 | 1.000e+00 | aicc_rank_within_type | 2.184e-01 | DIFFERS (one rank-tie flip) |
| q2_model_global_summary.csv | 17 | 17 | 0 | 0 | 3.333e-01 | mean_aicc_rank | 0 | DIFFERS (same rank-tie flip) |
| q2_model_uncertainty.csv | 9 | 9 | 0 | 0 | 2.500e-02 | logistic_distance_m | 0 | REPRODUCES (≤0.025 m) |
| q2_profile_k.csv | 3 | 3 | 0 | 0 | 3.367e-03 | k_mle | 0 | REPRODUCES (tv k_mle 0.4403→0.4436; bounds identical) |
| q2_rank_stability.csv | 24 | 24 | 0 | 0 | 0 | — | 0 | **EXACT** |
| q2_ranking.csv | 9 | 9 | 0 | 0 | 2.347e+00 | ci_low_m | 0 | DIFFERS (CI ≤2.35 m; P ≤0.0022) |
| q2_selected_curve.csv | 21 | 21 | 0 | 0 | 6.355e-08 | fitted_fidelity | 0 | REPRODUCES (≤1e-6) |
| q2_selected_parameters.csv | 3 | 3 | 0 | 0 | — | (JSON) | 2.532e-02 | REPRODUCES (flat/mod ≤2e-9; tv d50 0.025 m) |
| q2_sensitivity_distances.csv | 72 | 72 | 0 | 0 | 4.000e-02 | distance_m | 0 | REPRODUCES (≤0.04 m) |
| q2_sensitivity_parameters.csv | 24 | 24 | 0 | 0 | — | (JSON) | 2.860e-02 | REPRODUCES (tv d50 only) |
| q2_transition_evidence.csv | 9 | 9 | 0 | 0 | 0 | — | 0 | **EXACT** |
| q2_weight_schemes.csv | 3 | 3 | 0 | 0 | 0 | — | 0 | **EXACT** |

Tally: **7 exact, 8 reproduce with small drift (≤0.04 m / ≤1e-6 / tv-parameter last
digits), 5 differ at the interval or rank level.** No file has missing/extra rows
or a changed column set.

## 4. What each difference is

### 4.1 Exact (7 files)

`q2_composite.csv`, `q2_composite_weighted.csv`, `q2_distance_summary.csv`,
`q2_long.csv`, `q2_rank_stability.csv`, `q2_transition_evidence.csv`,
`q2_weight_schemes.csv`.

These depend only on deterministic loading/aggregation. Independent
recomputation from the raw CSVs agrees with `q2_composite.fidelity` to
**1.1e-16** and with `q2_distance_summary` to **5.6e-17** (`q2_work/audit/logs/independent_audit.txt`,
sections D and D2).

### 4.2 Reproduces with tv-only parameter drift (3 files)

`q2_selected_parameters.csv`, `q2_sensitivity_parameters.csv`,
`q2_selected_curve.csv`.

- flat and mod: L, U and k agree to **≤1.8e-9** (worst is flat L), and d50 to
  **≤1.3e-6** (worst is flat d50);
- tv: `d50 131.33601966197523 → 131.31069681911316` (**Δ 0.0253 m**),
  `k 0.44027607729166646 → 0.44364340035707156` (**Δ 0.00337, 0.77%**),
  while the weighted SSE changes by **2.6e-15** (`q2_model_comparison.csv`,
  logistic4 rows flat/mod/tv).
- `q2_selected_curve.csv` differs by ≤6.4e-8 because it is evaluated from the
  drifted tv parameters.
- `q2_sensitivity_parameters.csv`: only tv rows differ (worst d50 Δ0.0286 in
  `amplitude_only`); all flat/mod and CRITIC/entropy L,U are unchanged.

This is the signature of a flat likelihood ridge, not of a broken pipeline:
a 0.77% change in k changes the SSE by 2.6e-15/7.19e-3 ≈ **3.6e-13 relative**.
An independent optimiser lands even further away: `k=0.32936`, `d50=132.459`
with SSE higher by only **2.1e-12** (section 5.1).

### 4.3 Reproduces at grid resolution (5 files)

`q2_all_model_distances.csv`, `q2_behavior_threshold_distances.csv`,
`q2_model_uncertainty.csv`, `q2_profile_k.csv`,
`q2_sensitivity_distances.csv`.

All distances are evaluated by `threshold_distance()` on a 50,401-point grid
over [4, 256] (`q2_model_compare.py:653-655`), i.e. a **0.005 m** resolution.
The observed shifts (≤0.025 m in distance tables, ≤0.04 m in
behaviour/sensitivity) are 5–8 grid steps and come entirely from the tv
parameter drift. A 0.04 m shift on a 100–200 m distance is ≤0.04%.

`q2_profile_k.csv`: `k_low`/`k_high`/`touches_grid_boundary` are **identical**;
only `k_mle` moves (tv 0.4403→0.4436), because the k-MLE is one point on the
same ridge.

### 4.4 Differs at the interval level (3 files)

**`q2_bootstrap_distances.csv` (2610 rows).** Row-level refits are not
reproducible:

- 444/2610 rows differ by >0.01 m; 35 by >1 m; 18 by >10 m; **11 by >50 m**;
- 6 `right_censored` flags flip;
- `fit_rmse` agrees to 1.93e-5.

**`q2_distance_table.csv`.** Point distances differ by ≤0.025 m, but
percentile endpoints move: `ci_low` ≤0.304 m, `ci_high` ≤2.183 m
(mod 0.5: 233.391→231.269; flat 0.5: 132.674→131.431). `n_bootstrap_fits`
(280/280/272, 300/300/300, 290/290/269), `n_upper_censored` (0/0/0, 0/0/0,
63/63/54) and both flags are identical.

**`q2_ranking.csv`.** Median differences ≤0.3825 m, CI endpoints ≤2.347 m,
`probability_left_greater` ≤0.00215; n_left/n_right identical.

### 4.5 Differs at the rank level (2 files)

**`q2_model_comparison.csv`**: `aicc_rank_within_type` changes by 1 for one
pair. `logistic3_upper1` and `logistic3_anchor` have **identical** AICc
(-41.373527 for flat, printed to 6 dp) and swap ranks 2/3 between runs. Their
`parameters_json` values differ in the last digits; the largest JSON parameter
diff in the whole file is **not** the selected model but
`mod/gompertz3_anchor` parameter `b`: 0.2619 → 0.4802.

**`q2_model_global_summary.csv`**: `mean_aicc_rank` moves by 0.333 for the same
duplicate pair (`logistic3_upper1` 2.333↔2.667, `logistic3_anchor` 2.667↔2.333).
`mean_loo_rmse` differs by ≤7.8e-6.

## 5. Root cause

### 5.1 The tv logistic is on a flat ridge

Four parameter sets fit the tv distance means with indistinguishable SSE:

| Source | L | U | d50 | k | weighted SSE |
|---|---:|---:|---:|---:|---:|
| Committed `q2_selected_parameters.csv` | 0.279229718811 | 0.767204167808 | 131.33602 | 0.440276 | 7.185609783113e-03 |
| Rerun (this audit) | 0.279229718811 | 0.767204167808 | 131.31070 | 0.443643 | 7.185609783116e-03 |
| Independent scipy fit (400 starts) | 0.279229718811 | 0.767204167808 | 132.45943 | 0.329363 | 7.185609785226e-03 |
| Profile-grid MLE (coarse) | 0.27923 | 0.76720 | 132.53 | 0.324 | 7.18560979e-03 |

SSE spread across a 25% change in k: **≤2.1e-12** (relative 3e-10). The
committed 5-decimal k is therefore not a reproducible quantity; see the
statistical audit (blocker B3).

The same ridge is why the refit table and its percentile intervals move:
each of the 300 single-replicate fits is a 4-parameter fit to ≤7 points, and
small optimiser differences move (d50, k) along the ridge. The distance
quantiles are stable to ~1–2 m, but individual rows are not.

### 5.2 What does *not* move

The selection outcome (`logistic4` for all three call types), the AICc values
(≤1e-12), the point distances (≤0.025 m), the censoring counts, the fit counts,
the rank order of call types in every scheme, and every qualitative conclusion
in the README are unchanged.

## 6. Overall verdict

**The analysis reproduces in substance but is not bit-reproducible.**

- Deterministic data products: **exact** (composite, long table, distance
  summary, weights, transition evidence, rank stability).
- Main model and flat/mod parameters: **reproduce to ≤2e-9**.
- tv parameters: **not unique**; d50 reproducible to 0.03 m and k to 0.8%
  between runs, but only to ~1 m and ~25% between independent optimisers.
- Point distances: flat/mod exact; tv within 0.025 m.
- Uncertainty intervals and rank probabilities: **not bit-reproducible**;
  shifts up to 2.35 m and 0.0022, and individual bootstrap rows up to 155 m.
- One AICc rank tie flips because two models in the set are duplicates.

A reader re-running the committed code on a different numpy/optimiser build
will reproduce every table to within the tolerances above, but will **not**
obtain the committed values in `q2_distance_table.csv`, `q2_ranking.csv`,
`q2_bootstrap_distances.csv`, or the tv row of `q2_selected_parameters.csv`.
The archive should therefore publish the script plus tolerances, or round the
tv row and interval endpoints to a defensible precision, rather than claim
byte-level reproducibility.

## 7. README, notes and figures

- `q2_analysis/README.md`: regenerated content differs **only** in numbers that
  depend on the tv parameters and the 300 refits. The diff
  (`diff --strip-trailing-cr`) touches:
  - selected tv parameter row (131.34/0.44028 → 131.31/0.44364);
  - flat 0.5 CI (33.1–132.7 → 33.2–131.4), mod CIs (up to 2.1 m), tv point
    (131.8 → 131.7);
  - ranking table (≤0.4 m, P ≤0.002);
  - sensitivity tv values (≤0.1 m).
  Everything else (scope, missing table, weights, model table, profile table,
  behaviour table, limitations, figure captions) is identical.
- `q2_analysis_notes.md`: differs in the `mean_loo_rmse` last digits, the one
  rank-tie swap, and the distance/ranking numbers. `Global selected model:
  logistic4` is unchanged.
- Committed files are **LF**, regenerated files are **CRLF** (Python
  `Path.write_text` on Windows); this is a byte-level, not content, difference.
- Figures: 6 PDFs regenerate (F4–F9). Sizes are within 0.4% of the committed
  files (e.g. F5 15,497 vs 15,473 bytes; F8 46,663 vs 46,675), but none is
  byte-identical, mostly because reportlab embeds a creation timestamp and the
  tv curve moved slightly. F4 has the same byte size (11,552) but differs
  byte-wise (metadata).

## 8. File inventory

The committed `q2_analysis/` contains **20 CSVs, 6 figure PDFs and 6 PNGs**
(not 23 CSVs / 9 PDFs as stated in the task brief). All 20 CSVs are covered
above. The 6 PNGs in `docx_figures/` are produced by
`generate_q2_full_report.py`, which was outside the two-script scope; they were
not regenerated.

---

## Appendix A — max absolute numeric difference for every shared numeric column

Generated from `q2_work/audit/logs/repro_diff_details.json` (matched rows only).
| File | Numeric column | Max abs diff (matched rows) |
|---|---|---:|
| q2_all_model_distances.csv | threshold | 0.000e+00 |
| q2_all_model_distances.csv | distance_m | 2.500e-02 |
| q2_all_model_distances.csv | right_censored | 0.000e+00 |
| q2_behavior_threshold_distances.csv | threshold | 0.000e+00 |
| q2_behavior_threshold_distances.csv | distance_m | 4.000e-02 |
| q2_behavior_threshold_distances.csv | relative_height_above_floor | 1.778e-09 |
| q2_behavior_threshold_distances.csv | right_censored | 0.000e+00 |
| q2_bootstrap_distances.csv | rep_id | 0.000e+00 |
| q2_bootstrap_distances.csv | threshold | 0.000e+00 |
| q2_bootstrap_distances.csv | distance_m | 1.550e+02 |
| q2_bootstrap_distances.csv | right_censored | 1.000e+00 |
| q2_bootstrap_distances.csv | fit_rmse | 1.930e-05 |
| q2_composite.csv | rep_id | 0.000e+00 |
| q2_composite.csv | distance_m | 0.000e+00 |
| q2_composite.csv | r_spectrogram | 0.000e+00 |
| q2_composite.csv | r_amplitude | 0.000e+00 |
| q2_composite.csv | r_envelope | 0.000e+00 |
| q2_composite.csv | n_family | 0.000e+00 |
| q2_composite.csv | fidelity | 0.000e+00 |
| q2_composite_weighted.csv | rep_id | 0.000e+00 |
| q2_composite_weighted.csv | distance_m | 0.000e+00 |
| q2_composite_weighted.csv | amplitude | 0.000e+00 |
| q2_composite_weighted.csv | envelope | 0.000e+00 |
| q2_composite_weighted.csv | spectrogram | 0.000e+00 |
| q2_composite_weighted.csv | fidelity | 0.000e+00 |
| q2_composite_weighted.csv | equal_fisher | 0.000e+00 |
| q2_composite_weighted.csv | complete_fisher | 0.000e+00 |
| q2_composite_weighted.csv | info_fisher | 0.000e+00 |
| q2_composite_weighted.csv | critic_arithmetic | 0.000e+00 |
| q2_composite_weighted.csv | entropy_geometric | 0.000e+00 |
| q2_composite_weighted.csv | spectrogram_only | 0.000e+00 |
| q2_composite_weighted.csv | amplitude_only | 0.000e+00 |
| q2_composite_weighted.csv | envelope_only | 0.000e+00 |
| q2_distance_summary.csv | distance_m | 0.000e+00 |
| q2_distance_summary.csv | n_valid | 0.000e+00 |
| q2_distance_summary.csv | mean_fidelity | 0.000e+00 |
| q2_distance_summary.csv | sd_fidelity | 0.000e+00 |
| q2_distance_summary.csv | median_fidelity | 0.000e+00 |
| q2_distance_table.csv | threshold | 0.000e+00 |
| q2_distance_table.csv | distance_m | 2.500e-02 |
| q2_distance_table.csv | ci_low | 3.041e-01 |
| q2_distance_table.csv | ci_high | 2.183e+00 |
| q2_distance_table.csv | n_bootstrap_fits | 0.000e+00 |
| q2_distance_table.csv | n_upper_censored | 0.000e+00 |
| q2_distance_table.csv | ci_high_censored | 0.000e+00 |
| q2_distance_table.csv | right_censored | 0.000e+00 |
| q2_long.csv | rep_id | 0.000e+00 |
| q2_long.csv | distance_m | 0.000e+00 |
| q2_long.csv | correlation | 0.000e+00 |
| q2_model_comparison.csv | n_parameters | 0.000e+00 |
| q2_model_comparison.csv | sse | 3.450e-14 |
| q2_model_comparison.csv | rmse | 2.449e-14 |
| q2_model_comparison.csv | r2 | 2.001e-13 |
| q2_model_comparison.csv | aicc | 7.262e-12 |
| q2_model_comparison.csv | observation_aicc | 6.730e-10 |
| q2_model_comparison.csv | observation_rmse | 2.100e-14 |
| q2_model_comparison.csv | loo_rmse | 2.331e-05 |
| q2_model_comparison.csv | monotonic_violation | 0.000e+00 |
| q2_model_comparison.csv | boundary_ok | 0.000e+00 |
| q2_model_comparison.csv | aicc_rank_within_type | 1.000e+00 |
| q2_model_comparison.csv | selected_global_model | 0.000e+00 |
| q2_model_global_summary.csv | n_parameters | 0.000e+00 |
| q2_model_global_summary.csv | sum_aicc | 9.805e-12 |
| q2_model_global_summary.csv | sum_observation_aicc | 8.804e-10 |
| q2_model_global_summary.csv | mean_aicc_rank | 3.333e-01 |
| q2_model_global_summary.csv | mean_r2 | 6.684e-14 |
| q2_model_global_summary.csv | min_r2 | 2.001e-13 |
| q2_model_global_summary.csv | mean_loo_rmse | 7.770e-06 |
| q2_model_global_summary.csv | max_loo_rmse | 4.566e-09 |
| q2_model_global_summary.csv | mean_observation_rmse | 8.396e-15 |
| q2_model_global_summary.csv | max_monotonic_violation | 0.000e+00 |
| q2_model_global_summary.csv | all_boundaries_ok | 0.000e+00 |
| q2_model_global_summary.csv | global_rank | 0.000e+00 |
| q2_model_uncertainty.csv | threshold | 0.000e+00 |
| q2_model_uncertainty.csv | logistic_distance_m | 2.500e-02 |
| q2_model_uncertainty.csv | range_low_m | 2.500e-02 |
| q2_model_uncertainty.csv | range_high_m | 1.000e-02 |
| q2_profile_k.csv | k_mle | 3.367e-03 |
| q2_profile_k.csv | k_low | 0.000e+00 |
| q2_profile_k.csv | k_high | 0.000e+00 |
| q2_profile_k.csv | min_sse | 1.999e-16 |
| q2_profile_k.csv | interval_criterion | 7.997e-16 |
| q2_profile_k.csv | grid_low | 0.000e+00 |
| q2_profile_k.csv | grid_high | 0.000e+00 |
| q2_profile_k.csv | touches_grid_boundary | 0.000e+00 |
| q2_rank_stability.csv | threshold | 0.000e+00 |
| q2_rank_stability.csv | flat_rank | 0.000e+00 |
| q2_rank_stability.csv | mod_rank | 0.000e+00 |
| q2_rank_stability.csv | tv_rank | 0.000e+00 |
| q2_ranking.csv | threshold | 0.000e+00 |
| q2_ranking.csv | median_difference_m | 3.825e-01 |
| q2_ranking.csv | ci_low_m | 2.347e+00 |
| q2_ranking.csv | ci_high_m | 1.290e+00 |
| q2_ranking.csv | probability_left_greater | 2.149e-03 |
| q2_ranking.csv | n_left | 0.000e+00 |
| q2_ranking.csv | n_right | 0.000e+00 |
| q2_selected_curve.csv | distance_m | 0.000e+00 |
| q2_selected_curve.csv | fitted_fidelity | 6.355e-08 |
| q2_sensitivity_distances.csv | threshold | 0.000e+00 |
| q2_sensitivity_distances.csv | distance_m | 4.000e-02 |
| q2_sensitivity_distances.csv | right_censored | 0.000e+00 |
| q2_transition_evidence.csv | distance_m | 0.000e+00 |
| q2_transition_evidence.csv | mean_correlation | 0.000e+00 |
| q2_transition_evidence.csv | sd_correlation | 0.000e+00 |
| q2_transition_evidence.csv | n_correlation_values | 0.000e+00 |
| q2_weight_schemes.csv | equal | 0.000e+00 |
| q2_weight_schemes.csv | q1_information | 0.000e+00 |
| q2_weight_schemes.csv | critic | 0.000e+00 |
| q2_weight_schemes.csv | entropy | 0.000e+00 |
