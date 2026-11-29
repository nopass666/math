"""Merge the independent recomputation with the values reported in the deliverables.

Reads the raw independent values from ex1_work/verify/independent_raw.csv
(written by recompute.py) and writes ex1_work/verify/recompute.csv with
independent vs reported values, absolute difference, tolerance and status.

Reported values are transcribed by the verifier from EX1_REPORT.md,
03_q1_v2.tex and the cited CSVs.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
V = REPO / "ex1_work/verify"
RAW = V / "independent_raw.csv"
OUT = V / "recompute.csv"

raw = pd.read_csv(RAW)
vals = {(r["key"], r["metric"]): float(r["value"]) for _, r in raw.iterrows()}

# (key, metric, reported, tolerance, source, note)
CHECKS = [
    ("N", "n_rows", 108, 0, "EX1_REPORT §2.1 / Table 1", ""),
    ("N", "n_flat", 44, 0, "Table 1", ""),
    ("N", "n_mod", 40, 0, "Table 1", ""),
    ("N", "n_tv", 24, 0, "Table 1", ""),
    ("F02", "n_missing_total", 84, 0, "EX1_REPORT §2.2", ""),
    ("F02", "n_present_tv", 24, 0, "Table 1 (24/24)", ""),
    ("PulseRate", "n_missing_total", 54, 0, "EX1_REPORT §2.2", ""),
    ("PulseRate", "n_present_mod", 34, 0, "Table 1 (34/40)", ""),
    ("PulseRate", "n_present_tv", 20, 0, "Table 1 (20/24)", ""),
    ("PulseRate", "n_present_flat", 0, 0, "Table 1 (0/44)", ""),
    ("dates", "n_unique_dates", 16, 0, "EX1_REPORT §2.1", ""),
    ("dates", "max_share_date_pct", 23.1, 0.05, "EX1_REPORT §2.3", ""),
    ("rule", "acc_pct", 94.4444, 0.1, "Table 4 / q1_rule", "accuracy 0.1 pp"),
    ("rule", "n_correct", 102, 0, "Table 4", ""),
    ("rule_confusion", "pred_flat_true_flat", 44, 0, "EX1_REPORT §4.4", ""),
    ("rule_confusion", "pred_flat_true_mod", 6, 0, "EX1_REPORT §4.4", ""),
    ("rule_confusion", "pred_flat_true_tv", 0, 0, "EX1_REPORT §4.4", ""),
    ("rule_confusion", "pred_mod_true_flat", 0, 0, "EX1_REPORT §4.4", ""),
    ("rule_confusion", "pred_mod_true_mod", 34, 0, "EX1_REPORT §4.4", ""),
    ("rule_confusion", "pred_mod_true_tv", 0, 0, "EX1_REPORT §4.4", ""),
    ("rule_confusion", "pred_tv_true_flat", 0, 0, "EX1_REPORT §4.4", ""),
    ("rule_confusion", "pred_tv_true_mod", 0, 0, "EX1_REPORT §4.4", ""),
    ("rule_confusion", "pred_tv_true_tv", 24, 0, "EX1_REPORT §4.4", ""),
    ("rule", "recall_flat", 1.0, 1e-6, "EX1_REPORT §4.4", ""),
    ("rule", "recall_mod", 0.85, 1e-6, "EX1_REPORT §4.4", ""),
    ("rule", "recall_tv", 1.0, 1e-6, "EX1_REPORT §4.4", ""),
    ("rule", "balanced_acc", 0.95, 1e-6, "Table 4", ""),
    ("rule", "ci_low", 0.8981481481, 1e-6, "Table 4 [89.81, 98.15]", ""),
    ("rule", "ci_high", 0.9814814815, 1e-6, "Table 4 [89.81, 98.15]", ""),
    ("rule", "agreement_with_logreg_S2", 108, 0, "EX1_REPORT §4.4", ""),
    ("logreg_S2", "acc_pct", 94.4444, 0.1, "Table 4", "accuracy 0.1 pp"),
    ("logreg_S2", "n_correct", 102, 0, "Table 4", ""),
    ("logreg_S1", "acc_pct", 38.8889, 0.1, "Table 4", "accuracy 0.1 pp"),
    ("baseline", "majority_acc", 0.4074074074, 1e-6, "EX1_REPORT §2.3", ""),
    ("baseline", "prior_expected_acc", 0.3525377229, 1e-6, "EX1_REPORT §2.3", ""),
    ("dfa_S1", "acc_pct", 38.8889, 0.1, "Table 4 / q1_dfa", "accuracy 0.1 pp"),
    ("dfa_S1", "n_correct", 42, 0, "EX1_REPORT §4.4", ""),
    ("dfa_S2", "acc_pct", 90.7407, 0.1, "Table 4 / q1_dfa", "accuracy 0.1 pp"),
    ("dfa_S2", "n_correct", 98, 0, "Table 4", ""),
    ("dfa_S2", "recall_flat", 1.0, 1e-6, "EX1_REPORT §4.4", ""),
    ("dfa_S2", "recall_mod", 0.75, 1e-6, "EX1_REPORT §4.4", ""),
    ("dfa_S2", "recall_tv", 1.0, 1e-6, "EX1_REPORT §4.4", ""),
    ("wilks", "lambda_S1", 0.8021799, 1e-6, "EX1_REPORT §4.4", ""),
    ("wilks", "chi2_S1", 22.593294, 1e-3, "q1_dfa.wilks_chi2", "relative 1e-3"),
    ("wilks", "p_S1", 0.031384, 1e-3, "q1_dfa.wilks_p", "relative 1e-3"),
    ("fpeak_low", "n_low_flat", 4, 0, "Table 1 / q1_fpeak_mixture", ""),
    ("fpeak_low", "n_low_mod", 15, 0, "Table 1", ""),
    ("fpeak_low", "n_low_tv", 9, 0, "Table 1", ""),
    ("fpeak_low", "pct_low_flat", 9.0909, 1e-4, "q1_fpeak_mixture", "1e-6 on fraction scale (=1e-4 pp)"),
    ("fpeak_low", "fisher_flat_mod_p", 0.0033532862905291164, 3.4e-6, "q1_fpeak_mixture", "relative 1e-3"),
    ("fpeak_low", "fisher_flat_tv_p", 0.008220550927435554, 8.2e-6, "q1_fpeak_mixture", "relative 1e-3"),
    ("fpeak_high", "median_high_flat", 929.5, 1e-6, "q1_fpeak_mixture", ""),
    ("fpeak_high", "median_high_mod", 895.0, 1e-6, "q1_fpeak_mixture", ""),
    ("fpeak_high", "median_high_tv", 895.0, 1e-6, "q1_fpeak_mixture", ""),
    ("fund_peak", "n_total", 21, 0, "EX1_REPORT §4.2", ""),
    ("fund_peak", "n_flat", 2, 0, "EX1_REPORT §4.2", ""),
    ("fund_peak", "n_mod", 14, 0, "EX1_REPORT §4.2", ""),
    ("fund_peak", "n_tv", 5, 0, "EX1_REPORT §4.2", ""),
    ("beat", "ratio_min", 1.067961, 1e-6, "EX1_REPORT §4.2", ""),
    ("beat", "ratio_max", 1.246914, 1e-6, "EX1_REPORT §4.2", ""),
    ("beat", "ratio_median", 1.110109, 1e-6, "EX1_REPORT §4.2", ""),
    ("beat", "ratio_mean", 1.122955, 1e-6, "EX1_REPORT §4.2", ""),
    ("beat", "spearman_rho", 0.471961, 1e-6, "EX1_REPORT §4.2", ""),
    ("beat", "spearman_p_asymptotic", 0.03564, 3.6e-5, "EX1_REPORT §4.2", "relative 1e-3"),
    ("beat", "spearman_perm_p_ownseed", 0.0194, 0.005, "EX1_REPORT §4.2", "seed-dependent permutation p; consistency band 0.005"),
    ("beat", "delta_median", 29.5, 1e-6, "EX1_REPORT §4.2", ""),
    ("beat", "pulse_median", 31.072, 1e-6, "EX1_REPORT §4.2", ""),
    ("beat", "mean_abs_diff", 7.66315, 1e-6, "EX1_REPORT §4.2", ""),
    ("beat", "n_within_5Hz", 12, 0, "EX1_REPORT §4.2", ""),
    ("beat", "ols_slope", 0.279810, 1e-6, "EX1_REPORT §4.2", ""),
    ("beat", "ols_r2", 0.072729, 1e-6, "EX1_REPORT §4.2", ""),
    ("calibration", "brier_multiclass", 0.1200950269329688, 1e-6, "EX1_REPORT §4.4", ""),
    ("calibration", "brier_prior", 0.6474622770919064, 1e-6, "q1_calibration", ""),
    ("calibration", "brier_skill", 0.8145142486564951, 1e-6, "EX1_REPORT §4.4", ""),
    ("grouped_cv", "logo_acc_pct", 91.6667, 0.1, "EX1_REPORT §4.5", "accuracy 0.1 pp"),
    ("grouped_cv", "logo_n_correct", 99, 0, "EX1_REPORT §4.5", ""),
    ("grouped_cv", "logo_recall_flat", 0.954545, 1e-6, "q1_grouped_cv", ""),
    ("grouped_cv", "logo_recall_mod", 0.825, 1e-6, "q1_grouped_cv", ""),
    ("grouped_cv", "logo_recall_tv", 1.0, 1e-6, "q1_grouped_cv", ""),
    ("crosswalk_F", "F64_flat", 0.6321, 5e-5, "Table 5 (q4_index 4 dp)", "4-dp storage limit"),
    ("crosswalk_F", "F64_mod", 0.7717, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_F", "F64_tv", 0.7672, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_F", "F128_flat", 0.3582, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_F", "F128_mod", 0.5709, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_F", "F128_tv", 0.6759, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_F", "F256_flat", 0.1780, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_F", "F256_mod", 0.2510, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_F", "F256_tv", 0.2792, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_P", "P64_flat", 0.6635, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_P", "P64_mod", 0.7253, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_P", "P64_tv", 0.7760, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_P", "P128_flat", 0.6203, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_P", "P128_mod", 0.6859, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_P", "P128_tv", 0.7420, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_P", "P256_flat", 0.5319, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_P", "P256_mod", 0.5924, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_P", "P256_tv", 0.6531, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_E", "E64_flat", 0.4194, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_E", "E64_mod", 0.5597, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_E", "E64_tv", 0.5954, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_E", "E128_flat", 0.2222, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_E", "E128_mod", 0.3916, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_E", "E128_tv", 0.5015, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_E", "E256_flat", 0.0946, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_E", "E256_mod", 0.1487, 5e-5, "Table 5", "4-dp"),
    ("crosswalk_E", "E256_tv", 0.1824, 5e-5, "Table 5", "4-dp"),
    ("radius_E05", "flat", 39.6972, 0.001, "q1_radius / Table 5", ""),
    ("radius_E05", "mod", 89.1234, 0.001, "q1_radius / Table 5", ""),
    ("radius_E05", "tv", 128.8397, 0.001, "q1_radius / Table 5", ""),
    ("radius_E05_q4", "flat", 39.7, 0.05, "q4_radius.csv (1 dp)", ""),
    ("radius_E05_q4", "mod", 89.1, 0.05, "q4_radius.csv (1 dp)", ""),
    ("radius_E05_q4", "tv", 128.8, 0.05, "q4_radius.csv (1 dp)", ""),
    ("F_eq_05_dist", "flat", 92.455, 0.01, "q1_ranking.q2_fid05_distance_m", "Q2 root tolerance ~0.005 m"),
    ("F_eq_05_dist", "mod", 144.645, 0.01, "q1_ranking", "Q2 root tolerance ~0.005 m"),
    ("F_eq_05_dist", "tv", 131.765, 0.01, "q1_ranking", "Q2 root tolerance ~0.005 m"),
    ("crosswalk_crossing", "E_mod_vs_tv", 27.7571, 0.001, "q1_crossings / EX1_REPORT §4.6", ""),
]

rows = []
for key, metric, reported, tol, source, note in CHECKS:
    if (key, metric) not in vals:
        rows.append({"item": f"{key}.{metric}", "independent": np.nan,
                     "reported": reported, "abs_diff": np.nan,
                     "tolerance": tol, "status": "MISSING",
                     "reported_source": source, "note": note})
        continue
    ind = vals[(key, metric)]
    diff = abs(ind - reported)
    status = "PASS" if diff <= tol + 1e-12 else "FAIL"
    rows.append({"item": f"{key}.{metric}", "independent": ind,
                 "reported": reported, "abs_diff": diff,
                 "tolerance": tol, "status": status,
                 "reported_source": source, "note": note})

out = pd.DataFrame(rows)
out.to_csv(OUT, index=False)
print(out.to_string())
print(f"\n{len(out)} comparisons; {int((out.status=='FAIL').sum())} FAIL; "
      f"{int((out.status=='MISSING').sum())} MISSING")
print(f"[write] {OUT}")
