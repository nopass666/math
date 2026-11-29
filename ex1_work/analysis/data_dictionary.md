# Q1 analysis data dictionary

Scope: every CSV written by `ex1_work/analysis/scripts/run_all.py`. Paths are
relative to `ex1_work/analysis/`. Units are shown in brackets; `--` means the
cell is intentionally empty (structural absence or not applicable), never an
imputed value.

Common conventions
- `call_type` / `group_a` / `group_b`: `flat`, `mod`, `tv` (two-voice).
- `p_raw`, `p_bh`: raw and Benjamini-Hochberg adjusted p-values unless a column
  says otherwise.
- `n` is the number of calls contributing to the cell/statistic.
- Seeds: model 0, permutation 20261129, bootstrap 0, rule-cluster bootstrap
  20261129.

---

## q1_descriptive_extended.csv — 27 rows x 21 columns

8 measures x 3 call types (24 rows) plus 3 low-Fpeak proportion rows.

| Column | Meaning |
|---|---|
| `measure` | Duration, F01, F02, Fpeak, Q25, Q50, Q75, PulseRate, or `Fpeak_low_mode(<500Hz)` |
| `feature_group` | source / filter / temporal / mixture |
| `call_type` | flat / mod / tv |
| `n` | valid calls in the cell [count]; 0 for structural cells |
| `n_missing` | missing calls [count]; 44 for F02 flat/mod and PulseRate flat |
| `mean`, `sd`, `min`, `max` | mean, sample SD (ddof=1), min, max; units: s for Duration, Hz otherwise; `--` when n=0 |
| `median`, `q1`, `q3` | median and quartiles; same units |
| `mean_sd_range`, `median_iqr` | formatted strings for the same values |
| `kw_p_raw`, `kw_p_bh` | Kruskal-Wallis p, raw and BH over 6 continuous measures |
| `epsilon_sq` | rank effect size epsilon-squared |
| `posthoc_vs_flat_bh`, `posthoc_vs_mod_bh`, `posthoc_vs_tv_bh` | pairwise Mann-Whitney BH p within the 18-comparison family |
| `test_note` | why a cell is blank or which test was used |

Missingness: structural cells are `--` with an explicit note (F02 flat/mod,
PulseRate flat); no value is imputed.

## q1_fpeak_mixture.csv — 9 rows x 19 columns

3 summary rows (one per type) + 3 Fisher low-mode rows + 3 high-mode MWU rows.

| Column | Meaning |
|---|---|
| `section` | `summary`, `fisher_low_prop`, `mwu_high_mode` |
| `call_type` | type for summary rows |
| `n`, `n_low`, `pct_low`, `pct_low_ci_low`, `pct_low_ci_high` | calls, calls with Fpeak<500 Hz, percentage and 95% binomial CI [%] |
| `n_high`, `median_high`, `q1_high`, `q3_high` | calls with Fpeak>=500 Hz and their median/IQR [Hz] |
| `n_fund_peak`, `pct_fund_peak` | calls with |Fpeak/F01-1|<=5% and percentage |
| `test`, `group_a`, `group_b` | `fisher_exact` or `mannwhitney_u` and the pair |
| `p_raw`, `p_bh` | raw p and BH within the family (3 Fisher or 3 MWU tests) |
| `note` | counts, odds ratio, Cliff's delta |

Missingness: none; structural absence is handled by presence tests elsewhere.

## q1_fpeak_per_call.csv — 108 rows x 7 columns

| Column | Meaning |
|---|---|
| `call_index` | 1..108 (row order of Data01) |
| `call_type` | flat / mod / tv |
| `F01_Hz`, `Fpeak_Hz` | measured fundamentals and peak frequency [Hz] |
| `Fpeak_over_F01` | ratio [dimensionless] |
| `low_fpeak_lt500` | 1 if Fpeak<500 Hz, else 0 |
| `fundamental_peak_5pct` | 1 if |Fpeak/F01-1|<=0.05, else 0 |

Missingness: none.

## q1_beat.csv — 37 rows x 12 columns

Long-format table of the two-voice ratio, Delta, pulse-rate, agreement,
association, regression and permutation results.

| Column | Meaning |
|---|---|
| `section` | ratio / delta / pulse / agreement / association / regression / permutation / comparison |
| `analysis` | statistic name |
| `group_a`, `group_b` | groups compared (where applicable) |
| `n` | calls contributing |
| `statistic_name` | e.g. `spearman`, `ols Delta ~ PulseRate`, `mannwhitney_u` |
| `value`, `ci_low`, `ci_high` | estimate and 95% interval [Hz, Hz/Hz, or dimensionless] |
| `p_value`, `p_bh` | p-value and BH where a family exists |
| `note` | definition or permutation count |

Missingness: n=20 for Delta/PulseRate rows (4 two-voice calls lack PulseRate).

## q1_baselines.csv — 13 rows x 16 columns

Baselines and permutation nulls.

| Column | Meaning |
|---|---|
| `comparison` | reference-level, S1/S2 vs majority/prior, permutation rows |
| `feature_set`, `classifier` | S1/S2 and model name |
| `observed_n_correct`, `observed_accuracy` | observed LOOCV result [count, proportion] |
| `reference`, `reference_accuracy` | baseline name and value [proportion] |
| `diff_pp` | difference in percentage points |
| `null_mean`, `null_q95`, `null_q99` | permutation null summaries [proportion] |
| `p_perm`, `n_perm`, `p_exact_binom`, `seed` | permutation p, draws, exact binomial p, seed |
| `note` | caveats (e.g. approximate ET null) |

Missingness: permutation columns blank on reference-level rows.

## q1_structural_tests.csv — 10 rows x 17 columns

Presence/absence Fisher tests, the PulseRate numeric MWU, and two
"not defined" notes.

| Column | Meaning |
|---|---|
| `measure` | F02 / PulseRate |
| `test` | `fisher_presence`, `mannwhitney_numeric`, `kruskal_not_defined`, `descriptive_tv_only` |
| `group_a`, `group_b`, `n_a`, `n_b` | groups and counts |
| `present_a`, `present_b`, `pct_a`, `pct_b` | present counts and percentages [count, %] |
| `statistic`, `p_raw`, `p_bh`, `p_bh_legacy_19mwu` | U statistic and p-values |
| `effect_size`, `effect_name` | Cliff's delta / Fisher odds ratio label |
| `note` | explanation, including the tv-only F02 median/IQR |

Missingness: blank cells on the "not defined" rows are intentional.

## q1_dfa.csv — 4 rows x 45 columns

One row per DFA model (standardised/PCA x S1/S2).

| Column | Meaning |
|---|---|
| `model`, `description`, `feature_set`, `n_features`, `n_calls` | model identity |
| `accuracy`, `balanced_accuracy` | LOOCV accuracy [proportion] |
| `perm_observed_accuracy`, `perm_p`, `n_perm`, `n_null_ge_observed`, `null_mean`, `null_q95`, `seed` | permutation test |
| `wilks_lambda`, `wilks_chi2`, `wilks_df`, `wilks_p` | Wilks' lambda and chi-square approximation; `--` when singular |
| `df1_*`, `df2_*` | per-discriminant-function lambda/chi2/df/p |
| `recall_flat`, `recall_flat_lo`, `recall_flat_hi` (and mod/tv) | per-class recall and 95% bootstrap CI |
| `cm_pred_*_true_*` | confusion matrix cells (rows predicted, columns true) |
| `note` | model caveats |

Missingness: Wilks chi-square cells are `--` for the singular S2 model.

## q1_importance.csv — 10 rows x 32 columns

Variable importance under four metrics plus ranks.

| Column | Meaning |
|---|---|
| `feature`, `feature_group`, `in_multivariate_model` | feature identity |
| `rf_perm_importance_mean`, `rf_perm_importance_sd` | RF permutation importance (accuracy scale) |
| `rf_perm_logloss_increase_mean`, `rf_perm_logloss_increase_sd` | held-out log-loss increase |
| `rf_impurity_importance` | impurity importance |
| `mi_mean_nats`, `mi_sd_nats` | mutual information [nats] (10 seeds, kNN estimator) |
| `pic_analogue`, `pic_note` | PIC analogue (between/within CV) and its domain |
| `coef_flat`, `coef_mod`, `coef_tv`, `max_abs_coef` | standardised multinomial coefficients (S2) |
| `coef_*_S1` | coefficients on S1 |
| `rf_holdout_accuracy`, `rf_n_train`, `rf_n_test` | RF 75/25 hold-out |
| `rank_rf_perm`, `rank_rf_acc`, `rank_mi`, `rank_pic`, `rank_coef`, `n_metrics`, `mean_rank`, `rank_overall`, `ranked_globally` | ranks and composite |
| `note` | caveats |

Missingness: F02 and PulseRate rows lack metrics that are undefined
(F02 numeric exists only in tv; PulseRate numeric is a 2-class variable).

## q1_rule.csv — 34 rows x 8 columns

Two-question key definition, confusion matrix, metrics, comparisons, errors.

| Column | Meaning |
|---|---|
| `section` | definition / confusion / metric / class_metric / comparison / error |
| `item` | metric or comparison name |
| `predicted`, `true_class` | confusion cells |
| `value`, `ci_low`, `ci_high` | estimate and 95% CI [proportion or pp] |
| `note` | counts, probabilities, identity of the six errors |

Missingness: CIs only on the accuracy and recall rows.

## q1_rule_cluster_ci.csv — 3 rows x 9 columns

Date-cluster bootstrap for the rule accuracy (new).

| Column | Meaning |
|---|---|
| `scheme` | point estimate, date-cluster bootstrap, call-level reference |
| `accuracy` | rule accuracy [proportion] |
| `ci_low`, `ci_high` | percentile 95% CI [proportion]; blank for the point row |
| `n_boot`, `n_dates`, `n_calls`, `seed` | bootstrap draws, dates, calls, seed |
| `note` | resampling scheme |

Missingness: CI cells blank for the point-estimate row by design.

## q1_calibration.csv — 30 rows x 13 columns

Brier, log loss, ECE/MCE and reliability bins.

| Column | Meaning |
|---|---|
| `section` | summary / reliability_confidence / reliability_class |
| `class` | all / flat / mod / tv |
| `metric` | brier_multiclass, brier_prior_model, brier_skill_score, log_loss, accuracy, brier_<class>, ece_confidence, mce_confidence |
| `value`, `ci_low`, `ci_high` | estimate and 95% bootstrap CI |
| `bin_lo`, `bin_hi`, `n`, `mean_predicted`, `observed_frequency`, `gap` | reliability bin [probability, count] |
| `note` | definition |

Missingness: bin columns blank on summary rows.

## q1_oof_predictions.csv — 108 rows x 9 columns

| Column | Meaning |
|---|---|
| `call_index`, `date`, `true_type`, `pred_type` | call identity and labels |
| `p_flat`, `p_mod`, `p_tv` | out-of-fold probabilities [0-1] |
| `confidence` | max probability [0-1] |
| `correct` | 1 if predicted = true, else 0 |

Missingness: none.

## q1_grouped_cv.csv — 37 rows x 11 columns

Per-date leave-one-date-out results, pooled results, date and location inventory.

| Column | Meaning |
|---|---|
| `scheme` | leave_one_date_out / pooled_leave_one_date_out / pooled_loocv / comparison / date_inventory / location_inventory |
| `held_out` | held-out date (per-date rows) |
| `n_dates`, `n_calls`, `n_correct` | counts |
| `accuracy`, `balanced_accuracy` | [proportion] |
| `recall_flat`, `recall_mod`, `recall_tv` | per-class recalls |
| `note` | composition, share of calls, comparison |

Missingness: recall cells blank when a date has no call of that class.

## q1_pairwise_effects.csv — 22 rows x 12 columns (new)

Every pairwise Mann-Whitney comparison with raw and BH p and Cliff's delta.

| Column | Meaning |
|---|---|
| `measure` | Duration, F01, Fpeak, Q25, Q50, Q75, PulseRate |
| `subset` | `all`, `high_mode_ge500Hz`, `measurable_mod_tv` |
| `group_a`, `group_b`, `n_a`, `n_b` | compared groups and counts |
| `U` | Mann-Whitney U statistic (group_a relative to group_b) |
| `p_raw`, `p_bh` | raw p and BH within `family` |
| `cliff_delta` | Cliff's delta, positive => group_a larger |
| `direction` | textual direction of the effect |
| `family` | `continuous_19` (18 continuous + PulseRate pair) or `fpeak_high_3` |

Missingness: none.

## q1_structural_or.csv — 6 rows x 17 columns (new)

Fisher presence tests with odds ratios and 95% CI.

| Column | Meaning |
|---|---|
| `measure`, `group_a`, `group_b`, `n_a`, `n_b` | test identity |
| `present_a`, `present_b`, `pct_a`, `pct_b` | present counts and percentages |
| `odds_ratio_raw` | uncorrected OR; blank when both groups are all-absent, 0 or inf otherwise |
| `odds_ratio_ha` | Haldane-corrected OR (0.5 added to all cells when any cell is zero) |
| `ci_low`, `ci_high` | Woolf 95% CI on the corrected OR |
| `p_raw`, `p_bh` | Fisher p and BH over the six presence tests |
| `ci_method`, `note` | correction used and interpretation |

Missingness: `odds_ratio_raw` blank for F02 flat-mod (both groups 0% present).

## q1_information.csv — 8 rows x 10 columns (new)

Information-theoretic contribution of each global feature.

| Column | Meaning |
|---|---|
| `feature`, `feature_group`, `n` | feature identity and calls used (108) |
| `n_bins` | number of bins after discretisation |
| `binning` | quartiles (qcut, duplicates dropped) or 0/1 flag |
| `H_C_nats` | class entropy [nats] = 1.067939 |
| `MI_nats` | mutual information with call type [nats] |
| `H_C_given_X_nats` | H(C) - MI [nats] |
| `NMI` | MI / H(C) [dimensionless] |
| `note` | reserved |

Missingness: none.

---

## Crosswalk and audio CSVs (not written by run_all.py)

| File | Rows | Content |
|---|---|---|
| `crosswalk/q1_curves.csv` | 21 | F, P, E at 4-256 m per call type |
| `crosswalk/q1_crosswalk.csv` | 3 | one row per type: n, medians, F/P/E at 64/128/256 m, radii |
| `crosswalk/q1_ranking.csv` | 3 | Q2 fidelity distance, Q4 E radius, ranks, P decline |
| `crosswalk/q1_radius.csv` | 9 | E=0.5/0.6/0.7 radii (PCHIP and linear) and Q4 references |
| `crosswalk/q1_crossings.csv` | 6 | F/E curve crossings |
| `crosswalk/q1_playback_link.csv` | 4 | raw playback approach/vocal/any-response rates |
| `crosswalk/validation.csv` | 8 | cell-by-cell validation against Q4 outputs |
| `figures/audio/pulse_rate_estimates.csv` | 3 | exemplar pulse-rate estimates and Data01 comparison |

Units: F, P, E dimensionless; distances m; radii m; rates proportion.
