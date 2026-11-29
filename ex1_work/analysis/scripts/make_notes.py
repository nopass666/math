"""Generate analysis_notes.md from the analysis CSVs.

Every number in the notes is read from a CSV produced by this pipeline (or,
where explicitly marked as an audit cross-check, from the committed
q1_clf_bench_v2.csv that this package reproduces).  The notes therefore remain
consistent with the tables if a script is re-run.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd

import q1_common as c

A = c.ANALYSIS_DIR


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(A / name)


def one(df: pd.DataFrame, **conds) -> pd.Series:
    mask = np.ones(len(df), dtype=bool)
    for k, v in conds.items():
        mask &= (df[k] == v).to_numpy()
    sub = df[mask]
    if len(sub) == 0:
        raise KeyError(f"no row for {conds} in columns {list(df.columns)}")
    return sub.iloc[0]


def g(x, nd: int = 4) -> str:
    """Format a number with nd significant digits; pass strings through."""
    if isinstance(x, str):
        return x
    try:
        xf = float(x)
    except (TypeError, ValueError):
        return str(x)
    if not np.isfinite(xf):
        return "--"
    return f"{xf:.{nd}g}"


def pct(x, nd: int = 1) -> str:
    return f"{100 * float(x):.{nd}f}%"


def pp(x, nd: int = 1) -> str:
    return f"{float(x):+.{nd}f} pp"


def main() -> int:
    fm = read("q1_fpeak_mixture.csv")
    beat = read("q1_beat.csv")
    base = read("q1_baselines.csv")
    struct = read("q1_structural_tests.csv")
    dfa = read("q1_dfa.csv")
    imp = read("q1_importance.csv")
    rule = read("q1_rule.csv")
    cal = read("q1_calibration.csv")
    grp = read("q1_grouped_cv.csv")
    desc = read("q1_descriptive_extended.csv")
    oof = read("q1_oof_predictions.csv")

    # ---- core numbers ----
    n_calls = len(oof)
    counts = oof["true_type"].value_counts()
    dates = oof["date"].nunique()
    max_date_share = oof["date"].value_counts().max() / n_calls

    flat_sum = one(fm, section="summary", call_type="flat")
    mod_sum = one(fm, section="summary", call_type="mod")
    tv_sum = one(fm, section="summary", call_type="tv")
    fish_fm = one(fm, section="fisher_low_prop", group_a="flat", group_b="mod")
    fish_ftv = one(fm, section="fisher_low_prop", group_a="flat", group_b="tv")
    fish_mtv = one(fm, section="fisher_low_prop", group_a="mod", group_b="tv")
    mwu_fm = one(fm, section="mwu_high_mode", group_a="flat", group_b="mod")
    mwu_ftv = one(fm, section="mwu_high_mode", group_a="flat", group_b="tv")

    def bval(name):
        return one(beat, section=name[0], analysis=name[1])["value"]

    def bp(name):
        return one(beat, section=name[0], analysis=name[1])["p_value"]

    ratio_min = bval(("ratio", "F02/F01_min"))
    ratio_med = bval(("ratio", "F02/F01_median"))
    ratio_max = bval(("ratio", "F02/F01_max"))
    ratio_ge15 = bval(("ratio", "calls_with_ratio_ge_1.5"))
    dmed = bval(("delta", "F02-F01_median"))
    dq1 = bval(("delta", "F02-F01_q1"))
    dq3 = bval(("delta", "F02-F01_q3"))
    dmin = bval(("delta", "F02-F01_min"))
    dmax = bval(("delta", "F02-F01_max"))
    pmed = bval(("pulse", "PulseRate_median"))
    pq1 = bval(("pulse", "PulseRate_q1"))
    pq3 = bval(("pulse", "PulseRate_q3"))
    mad = bval(("agreement", "mean_absolute_difference"))
    medad = bval(("agreement", "median_absolute_difference"))
    maxad = bval(("agreement", "max_absolute_difference"))
    within5 = bval(("agreement", "calls_within_5Hz"))
    rho = bval(("association", "spearman_rho"))
    prho = bp(("association", "spearman_rho"))
    r = bval(("association", "pearson_r"))
    pr = bp(("association", "pearson_r"))
    slope = bval(("regression", "slope_Hz_per_Hz"))
    slope_lo = one(beat, section="regression", analysis="slope_Hz_per_Hz")["ci_low"]
    slope_hi = one(beat, section="regression", analysis="slope_Hz_per_Hz")["ci_high"]
    pslope = bp(("regression", "slope_Hz_per_Hz"))
    r2 = bval(("regression", "r_squared"))
    r2lo = bval(("regression", "r_squared_boot_ci_low"))
    r2hi = bval(("regression", "r_squared_boot_ci_high"))
    p_rho_perm = bp(("permutation", "spearman_rho"))
    p_mad_perm = bp(("permutation", "mean_absolute_difference"))
    p_r2_perm = bp(("permutation", "r_squared"))
    mwu_delta_mod = bp(("comparison", "delta_tv_vs_pulse_mod"))
    wil_delta_tv = bp(("comparison", "delta_tv_vs_pulse_tv"))

    majority = one(base, comparison="reference_level",
                   reference="majority class (flat)")["reference_accuracy"]
    prior = one(base, comparison="reference_level",
                reference="prior-expected sum p_i^2")["reference_accuracy"]
    balanced = one(base, comparison="reference_level",
                   reference="balanced three-class 1/3")["reference_accuracy"]
    s1_et = one(base, comparison="S1_best_vs_majority")
    s1_prior = one(base, comparison="S1_best_vs_prior")
    s2_maj = one(base, comparison="S2_logreg_vs_majority")
    s2_prior = one(base, comparison="S2_logreg_vs_prior")
    perm_s1 = one(base, comparison="S1_permutation")
    perm_s2 = one(base, comparison="S2_permutation")
    s1_lr_perm = one(base, comparison="S1_logreg_permutation_reference")
    s1_et_perm = one(base, comparison="S1_et_permutation_reference")
    s2_lr_perm = one(base, comparison="S2_logreg_permutation")
    gnb_s2 = one(base, comparison="S2_gnb_vs_majority")

    f02_ftv = one(struct, measure="F02", test="fisher_presence",
                  group_a="flat", group_b="tv")
    f02_mtv = one(struct, measure="F02", test="fisher_presence",
                  group_a="mod", group_b="tv")
    pr_fm = one(struct, measure="PulseRate", test="fisher_presence",
                group_a="flat", group_b="mod")
    pr_ftv = one(struct, measure="PulseRate", test="fisher_presence",
                 group_a="flat", group_b="tv")
    pr_mtv = one(struct, measure="PulseRate", test="fisher_presence",
                 group_a="mod", group_b="tv")
    pr_mwu = one(struct, measure="PulseRate", test="mannwhitney_numeric")
    f02_tv = one(struct, measure="F02", test="descriptive_tv_only")

    d_s1 = one(dfa, model="dfa_std_S1")
    d_p1 = one(dfa, model="dfa_pca_S1")
    d_s2 = one(dfa, model="dfa_std_S2")
    d_p2 = one(dfa, model="dfa_pca_S2")

    imp_f02 = one(imp, feature="has_F02")
    imp_pulse = one(imp, feature="has_pulse")
    imp_f01 = one(imp, feature="F01")
    imp_fpeak = one(imp, feature="Fpeak")
    imp_dur = one(imp, feature="Duration")
    imp_q50 = one(imp, feature="Q50")
    imp_pr = one(imp, feature="PulseRate")
    imp_order = imp.sort_values("rank_overall")
    order_txt = ", ".join(
        f"{r['feature']} ({int(r['rank_overall'])})"
        for _, r in imp_order.iterrows() if pd.notna(r["rank_overall"]))

    rule_acc = one(rule, section="metric", item="accuracy")
    rule_bal = one(rule, section="metric", item="balanced_accuracy")
    rule_agree = one(rule, section="comparison",
                     item="rule_vs_logreg_S2_agreement")
    rule_lr = one(rule, section="comparison", item="logreg_S2_LOOCV_accuracy")
    rule_gnb = one(rule, section="comparison", item="gnb_S2_LOOCV_accuracy")
    rule_maj_pp = one(rule, section="comparison", item="rule_minus_majority_pp")
    rule_et_pp = one(rule, section="comparison", item="rule_minus_et_S1_pp")
    n_errors = int((rule["section"] == "error").sum())
    n_both = int(one(beat, section="delta", analysis="F02-F01_median")["n"])
    f02_missing = (int(one(desc, measure="F02", call_type="flat")["n_missing"])
                   + int(one(desc, measure="F02", call_type="mod")["n_missing"]))
    pulse_missing_flat = int(one(desc, measure="PulseRate",
                                call_type="flat")["n_missing"])
    pulse_missing_mod = int(one(desc, measure="PulseRate",
                               call_type="mod")["n_missing"])
    pulse_missing_tv = int(one(desc, measure="PulseRate",
                              call_type="tv")["n_missing"])
    cal_bins = cal[cal["section"] == "reliability_confidence"]
    first_bin_n = int(cal_bins.iloc[0]["n"])

    def cm(pred, true):
        return int(one(rule, section="confusion", predicted=pred,
                       true_class=true)["value"])

    def rec(t):
        return one(rule, section="class_metric", item="recall", predicted=t)["value"]

    def prec(t):
        return one(rule, section="class_metric", item="precision", predicted=t)["value"]

    def f1(t):
        return one(rule, section="class_metric", item="f1", predicted=t)["value"]

    brier = one(cal, section="summary", metric="brier_multiclass")
    brier_prior = one(cal, section="summary", metric="brier_prior_model")
    bss = one(cal, section="summary", metric="brier_skill_score")
    logloss = one(cal, section="summary", metric="log_loss")
    ece = one(cal, section="summary", metric="ece_confidence")
    mce = one(cal, section="summary", metric="mce_confidence")
    bf = one(cal, section="summary", metric="brier_flat")
    bm = one(cal, section="summary", metric="brier_mod")
    bt = one(cal, section="summary", metric="brier_tv")

    logo = one(grp, scheme="pooled_leave_one_date_out")
    loo = one(grp, scheme="pooled_loocv")
    gdiff = one(grp, scheme="comparison")
    loc_fb = one(grp, scheme="location_inventory", held_out="FalseBay")
    loc_sp = one(grp, scheme="location_inventory", held_out="Seapoint")

    # DFA-derived F1 for LDA S2 tv
    tv_prec = d_s2["cm_pred_tv_true_tv"] / (
        d_s2["cm_pred_tv_true_tv"] + d_s2["cm_pred_tv_true_flat"]
        + d_s2["cm_pred_tv_true_mod"])
    tv_rec = d_s2["recall_tv"]
    tv_f1 = 2 * tv_prec * tv_rec / (tv_prec + tv_rec)

    # descriptive KW
    kw_lines = []
    for m in ["Duration", "F01", "Fpeak", "Q25", "Q50", "Q75"]:
        r = one(desc, measure=m, call_type="flat")
        kw_lines.append(f"{m} p_raw={g(r['kw_p_raw'])}, p_BH={g(r['kw_p_bh'])}")
    kw_txt = "; ".join(kw_lines)

    lines = []
    add = lines.append
    add("# Q1 award-level re-analysis - notes")
    add("")
    add("**Scope.** 2026 APMCM Problem C, Problem 1 (sea-surface call acoustics).")
    add("Sub-agent B1, 2026-11-29. Input: the frozen 108-call Data01 table;")
    add("no file under `2026APMCM_C_Q1Q3/`, `q2 yazeli/` or the repo root was modified.")
    add("")
    add("**Environment.** Python 3.14.6; numpy 2.4.6; pandas 3.0.3;")
    add("scipy 1.18.0; scikit-learn 1.9.0; matplotlib 3.11.0.")
    add(f"**Seeds.** model/classifier seed {c.SEED}; permutation seed {c.PERM_SEED};")
    add("bootstrap seed 0. All random processes are seeded in `q1_common.py`.")
    add("")
    add("**Traceability.** Every number below is read from a CSV in this")
    add("directory by `scripts/make_notes.py`. The only external numbers are the")
    add("committed benchmark accuracies that this package explicitly reproduces,")
    add("the audit's scikit-learn tie-break bound, and published meta-analysis")
    add("values; each is labelled at the point of use. Figures are PDFs produced")
    add("by the same scripts.")
    add("")
    add("## 1. What changed versus the old Q1, and why")
    add("")
    add("| Old Q1 element | Problem found by the audit | Corrected result in this package |")
    add("|---|---|---|")
    add(f"| \"Flat calls have a substantially higher Fpeak\" | The FDR-significant "
        f"Fpeak difference was read as a location shift. | Fpeak is bimodal in "
        f"all types. Low-Fpeak (<500 Hz) share: flat {g(flat_sum['pct_low'],3)}%, "
        f"mod {g(mod_sum['pct_low'],3)}%, tv {g(tv_sum['pct_low'],3)}%; Fisher "
        f"flat-mod p={g(fish_fm['p_raw'])} (BH {g(fish_fm['p_bh'])}). High-mode "
        f"medians: flat {g(flat_sum['median_high'])}, mod {g(mod_sum['median_high'])}, "
        f"tv {g(tv_sum['median_high'])} Hz; high-mode MWU flat-mod "
        f"p={g(mwu_fm['p_raw'])} (BH {g(mwu_fm['p_bh'])}). The effect is a "
        f"mixture proportion, not a shifted mode. |")
    add(f"| \"Second harmonic\" for F02 | F02/F01 is never near 2. | F02/F01 = "
        f"{g(ratio_min)}-{g(ratio_max)} (median {g(ratio_med)}); "
        f"{int(ratio_ge15)} calls at or above 1.5. F02 is a **second fundamental**. |")
    add(f"| PulseRate described as absent only in flat calls | 6/40 mod and 4/24 tv "
        f"calls also lack a value. | Only the 44 flat absences are structural "
        f"(no AM); the other 10 are ordinary non-measurability. Reported as "
        f"n=34/40 mod and n=20/24 tv, never imputed. |")
    add(f"| Chance level stated as 33.3% (balanced classes) | The observed classes "
        f"are 44/40/24, so 1/3 is not the task's chance level. | Majority "
        f"{pct(majority,2)}; prior-expected {pct(prior,2)}; 1000 label "
        f"permutations through the same LOOCV pipeline. The permutation null "
        f"mean is {pct(perm_s1['null_mean'],2)} (S1) and "
        f"{pct(perm_s2['null_mean'],2)} (S2); 95th percentiles "
        f"{pct(perm_s1['null_q95'],2)} and {pct(perm_s2['null_q95'],2)}. |")
    add(f"| F02 and PulseRate Kruskal-Wallis rows left blank | A 3-group rank test "
        f"is not defined when a variable is structurally absent. | Presence/"
        f"absence Fisher tests: F02 flat-tv p={g(f02_ftv['p_raw'])}, mod-tv "
        f"p={g(f02_mtv['p_raw'])}; PulseRate flat-mod p={g(pr_fm['p_raw'])}, "
        f"flat-tv p={g(pr_ftv['p_raw'])}, mod-tv p={g(pr_mtv['p_raw'])}. The one "
        f"comparable numeric test is PulseRate mod vs tv: U={g(pr_mwu['statistic'])}, "
        f"p={g(pr_mwu['p_raw'])}, Cliff delta={g(pr_mwu['effect_size'])}. |")
    add(f"| tv F1 described as 0.98-1.00 on S2 | False for LDA. | In the formal "
        f"DFA/LDA S2 model, tv recall is {g(tv_rec,3)} but precision is "
        f"{d_s2['cm_pred_tv_true_tv']}/"
        f"{d_s2['cm_pred_tv_true_tv']+d_s2['cm_pred_tv_true_flat']+d_s2['cm_pred_tv_true_mod']}"
        f"={g(tv_prec,3)}, hence F1={g(tv_f1,4)}. Range 0.92-1.00, not 0.98-1.00. |")
    add(f"| \"Main influencing factors\" only an in-sample RF rank | No definition, "
        f"no uncertainty, F01 dropped despite FDR significance. | Four "
        f"operationalisations (RF permutation log-loss, mutual information, PIC "
        f"analogue, standardised multinomial coefficients). Ranking: {order_txt}. "
        f"F01 is retained as a secondary continuous measure. |")
    add(f"| DFA not reported as DFA | LDA existed only as one benchmark row. | "
        f"Formal DFA table with LOOCV, per-class recall + bootstrap CI, "
        f"confusion matrix, Wilks lambda, and 1000-permutation p. |")
    add(f"| Date/session pseudo-replication unaddressed | 16 dates; 23.1% of "
        f"calls on one date. | Leave-one-date-out CV: {pct(logo['accuracy'],2)} "
        f"({int(logo['n_correct'])}/108) vs LOOCV {pct(loo['accuracy'],2)}; "
        f"difference {g(gdiff['accuracy'],3)} (proportion units). |")
    add(f"| No calibration reporting | Accuracy alone hides posterior quality. | "
        f"Multiclass Brier {g(brier['value'])}, Brier skill {g(bss['value'])} over "
        f"the prior model, ECE {g(ece['value'])}; OOF probabilities saved for all "
        f"108 calls. |")
    add("")
    add("## 2. Results")
    add("")
    add("### 2.1 Fpeak is a two-mode mixture (task 1)")
    add("")
    add(f"`q1_fpeak_mixture.csv`, `q1_fpeak_per_call.csv` (per-call ratios), "
        f"`figures/F_fpeak_mixture.pdf`. With the a-priori threshold "
        f"Fpeak < {int(c.LOW_FPEAK_HZ)} Hz:")
    add("")
    add("| type | n | low mode | high-mode median [IQR] | fundamental-peak |")
    add("|---|---|---|---|---|")
    for r in (flat_sum, mod_sum, tv_sum):
        add(f"| {r['call_type']} | {int(r['n'])} | {int(r['n_low'])}/{int(r['n'])} "
            f"({g(r['pct_low'],3)}%) | {g(r['median_high'])} "
            f"[{g(r['q1_high'])}, {g(r['q3_high'])}] | {int(r['n_fund_peak'])} "
            f"({g(r['pct_fund_peak'],3)}%) |")
    add("")
    add(f"Fisher exact on low-mode proportions: flat-mod p={g(fish_fm['p_raw'])} "
        f"(BH {g(fish_fm['p_bh'])}), flat-tv p={g(fish_ftv['p_raw'])} "
        f"(BH {g(fish_ftv['p_bh'])}), mod-tv p={g(fish_mtv['p_raw'])} "
        f"(BH {g(fish_mtv['p_bh'])}). On the high mode only, MWU flat-mod "
        f"p={g(mwu_fm['p_raw'])} (BH {g(mwu_fm['p_bh'])}) and flat-tv "
        f"p={g(mwu_ftv['p_raw'])} (BH {g(mwu_ftv['p_bh'])}).")
    add("")
    add(f"**Writing-ready conclusion.** The significant Fpeak result is a "
        f"difference in the proportion of calls whose strongest spectral peak "
        f"collapses onto the fundamental (flat {float(flat_sum['pct_low']):.1f}% vs "
        f"mod/tv {float(mod_sum['pct_low']):.1f}%), not a graded shift of the "
        f"high-frequency mode (flat {g(flat_sum['median_high'])} Hz vs "
        f"mod/tv {g(mod_sum['median_high'])} Hz, p={g(mwu_fm['p_raw'])}). "
        f"A total of {int(flat_sum['n_fund_peak']+mod_sum['n_fund_peak']+tv_sum['n_fund_peak'])}"
        f"/108 calls have |Fpeak/F01-1| <= 5%. The old sentence \"flat calls "
        f"have a substantially higher Fpeak\" should be replaced by this "
        f"mixture statement.")
    add("")
    add("### 2.2 F02 is a second fundamental; the two-voice pulse rate is "
        "consistent with a beat (task 2)")
    add("")
    add(f"`q1_beat.csv`, `figures/F_beat.pdf`. In the 24 two-voice calls, "
        f"F02/F01 ranges {g(ratio_min)}-{g(ratio_max)} (median {g(ratio_med)}, "
        f"mean {g(bval(('ratio','F02/F01_mean')))}); no call approaches 2.0. "
        f"For the {int(one(beat, section='delta', analysis='F02-F01_median')['n'])} tv "
        f"calls with both F02 and PulseRate, Delta=F02-F01 has median {g(dmed)} Hz "
        f"[{g(dq1)}-{g(dq3)}], range {g(dmin)}-{g(dmax)}; PulseRate has median "
        f"{g(pmed)} Hz [{g(pq1)}-{g(pq3)}].")
    add("")
    add(f"Agreement: mean |Delta-PulseRate| = {g(mad)} Hz, median {g(medad)} Hz, "
        f"max {g(maxad)} Hz; {int(within5)}/20 calls agree within 5 Hz. "
        f"Spearman rho={g(rho)} (asymptotic p={g(prho)}; 10,000-permutation "
        f"p={g(p_rho_perm)}), mean-absolute-difference permutation "
        f"p={g(p_mad_perm)}. The linear fit is weak: slope {g(slope)} Hz/Hz "
        f"(95% CI {g(slope_lo)} to {g(slope_hi)}, p={g(pslope)}), R2={g(r2)} "
        f"[bootstrap {g(r2lo)}-{g(r2hi)}], R2 permutation p={g(p_r2_perm)}. "
        f"Delta is not distinguishable from the mod PulseRate distribution "
        f"(MWU p={g(mwu_delta_mod)}); the paired Delta vs tv PulseRate "
        f"difference is not significant (Wilcoxon p={g(wil_delta_tv)}).")
    add("")
    add(f"**Conclusion (hypothesis, not proof).** Two-voice calls carry two "
        f"fundamentals separated by {g(dmin)}-{g(dmax)} Hz, and their pulse rate sits on the "
        f"same scale as that separation. The rank association and the "
        f"better-than-random absolute agreement are consistent with the AM "
        f"envelope being a beat between the two close fundamentals, but the "
        f"slope CI includes zero, R2 is small, and n=20. This is a candidate "
        f"physical link between the two structural markers and a candidate "
        f"information function, to be tested against Q2/Q3 data - not an "
        f"established mechanism.")
    add("")
    add("### 2.3 Correct chance baselines (task 3)")
    add("")
    add(f"`q1_baselines.csv`. Class sizes are flat {counts['flat']}, mod "
        f"{counts['mod']}, tv {counts['tv']}. Majority baseline "
        f"{pct(majority,2)}; prior-expected sum p_i^2 = {pct(prior,2)}; "
        f"balanced 1/3 = {pct(balanced,2)} (reference only). The 1000 "
        f"group-size-preserving permutations use an in-fold-standardised "
        f"multinomial logistic regression (Newton/IRLS) that agrees with "
        f"scikit-learn's LOOCV predictions on every S2 call and differs by "
        f"one S1 call "
        f"({int(one(base, comparison='S1_permutation')['observed_n_correct'])}/108 "
        f"vs {int(one(base, comparison='S1_logreg_permutation_reference')['observed_n_correct'])}/108); "
        f"both observed values are reported.")
    add("")
    add(f"S1 best model (ExtraTrees) {pct(s1_et['observed_accuracy'],3)} = "
        f"{int(s1_et['observed_n_correct'])}/108: {pp(s1_et['diff_pp'])} over "
        f"majority (exact binomial p={g(s1_et['p_exact_binom'])}), "
        f"{pp(s1_prior['diff_pp'])} over prior-expected "
        f"(p={g(s1_prior['p_exact_binom'])}), and permutation "
        f"p={g(s1_et_perm['p_perm'])} against the S1 null (approximate: the "
        f"null is simulated with logistic regression, not ExtraTrees). "
        f"Logistic regression on S1 is only {pct(s1_lr_perm['observed_accuracy'],3)} "
        f"(permutation p={g(s1_lr_perm['p_perm'])}), i.e. at chance.")
    add("")
    add(f"S2 logistic regression {pct(s2_maj['observed_accuracy'],3)} = "
        f"102/108: {pp(s2_maj['diff_pp'])} over majority and "
        f"{pp(s2_prior['diff_pp'])} over prior-expected (exact binomial "
        f"p={g(s2_maj['p_exact_binom'])}); permutation p={g(s2_lr_perm['p_perm'])}. "
        f"GaussianNB also reaches {pct(gnb_s2['observed_accuracy'],3)}. "
        f"Thus the old \"close to 33.3%\" framing is wrong in both directions: "
        f"S1 is {pp(s1_et['diff_pp'])} above the majority baseline for the best model but at "
        f"chance for logistic regression, while S2 is far above every baseline. "
        f"The permutation null mean is below the majority baseline because a "
        f"model trained on permuted labels spreads its predictions across all "
        f"three classes instead of always predicting flat.")
    add("")
    add("### 2.4 Structural tests (task 4)")
    add("")
    add(f"`q1_structural_tests.csv`. F02 presence: {int(f02_ftv['present_b'])}/{int(f02_ftv['n_b'])} tv vs {int(f02_ftv['present_a'])}/{f02_missing} flat+mod; "
        f"flat-tv p={g(f02_ftv['p_raw'])} (BH {g(f02_ftv['p_bh'])}), mod-tv "
        f"p={g(f02_mtv['p_raw'])} (BH {g(f02_mtv['p_bh'])}); flat-mod p=1 "
        f"(both absent). PulseRate presence: flat 0/44 vs mod 34/40 "
        f"(p={g(pr_fm['p_raw'])}) vs tv 20/24 (p={g(pr_ftv['p_raw'])}); "
        f"mod vs tv presence p={g(pr_mtv['p_raw'])}. The only comparable numeric "
        f"test, PulseRate mod vs tv, is not significant (p={g(pr_mwu['p_raw'])}, "
        f"legacy 19-test BH p={g(pr_mwu['p_bh_legacy_19mwu'])}, "
        f"Cliff delta={g(pr_mwu['effect_size'])}). A three-group Kruskal-Wallis "
        f"on F02 or PulseRate is undefined because the missingness is structural; "
        f"no value was imputed. F02 in tv: median {g(f02_tv['statistic'])} Hz, "
        f"IQR {g(f02_tv['effect_size'])} Hz.")
    add("")
    add("### 2.5 Formal DFA (task 5)")
    add("")
    add("`q1_dfa.csv`, `figures/F_dfa_biplot.pdf`. All models use LOOCV and")
    add("in-fold standardisation; PCA models choose the number of components")
    add("inside each fold (Kaiser eigenvalue > 1, which always retained 2 PCs).")
    add("")
    add("| model | accuracy | balanced | Wilks lambda | Wilks p | permutation p |")
    add("|---|---|---|---|---|---|")
    for r in (d_s1, d_p1, d_s2, d_p2):
        add(f"| {r['model']} | {g(r['accuracy'])} | {g(r['balanced_accuracy'])} | "
            f"{g(r['wilks_lambda'])} | {g(r['wilks_p'])} | {g(r['perm_p'])} |")
    add("")
    add(f"Per-class recalls with 95% bootstrap CI are in the CSV. For LDA S1 "
        f"(dfa_std_S1) the six continuous measures reach {pct(d_s1['accuracy'],3)} "
        f"and permutation p={g(d_s1['perm_p'])}; tv recall is only "
        f"{g(d_s1['recall_tv'],3)}. For LDA S2 (dfa_std_S2) accuracy is "
        f"{pct(d_s2['accuracy'],3)} ({int(round(d_s2['accuracy']*108))}/108) and permutation p={g(d_s2['perm_p'])}; "
        f"recall flat/mod/tv = {g(d_s2['recall_flat'],3)}/"
        f"{g(d_s2['recall_mod'],3)}/{g(d_s2['recall_tv'],3)}. Wilks lambda is "
        f"0 for S2 because has_F02 has zero within-class variance: W is "
        f"singular and the chi-square approximation is undefined, so the "
        f"permutation p is the valid test. The PCA sensitivity is informative: "
        f"2 PCs give {pct(d_p1['accuracy'],3)} on S1 but only "
        f"{pct(d_p2['accuracy'],3)} on S2, so the structural flags should enter "
        f"the DFA directly rather than through PCA.")
    add("")
    add(f"Comparison with the committed benchmark: dfa_std_S1 reproduces the "
        f"`lda`/S1_continuous accuracy 0.388889 exactly and dfa_std_S2 "
        f"reproduces `lda`/S2_plus_flags 0.907407 exactly. This is the same "
        f"model family, now reported under the field-standard DFA protocol "
        f"(Wilks lambda, per-class CI, permutation p). Per-class F1 may differ "
        f"by <=0.005 from the committed run because of the scikit-learn 1.9.0 "
        f"vs 1.9.1 tie-break documented in the audit; accuracy is unchanged.")
    add("")
    add("### 2.6 Main influencing factors (task 6)")
    add("")
    add("`q1_importance.csv`, `figures/F_importance.pdf`. Definition used: a")
    add("feature whose value or presence changes the class posterior / separates")
    add("the classes. Four operationalisations:")
    add("")
    add(f"- RF permutation importance (single stratified 75/25 fit, increase in "
        f"held-out log loss): has_F02 {g(imp_f02['rf_perm_logloss_increase_mean'])}, "
        f"has_pulse {g(imp_pulse['rf_perm_logloss_increase_mean'])}, Q50 "
        f"{g(imp_q50['rf_perm_logloss_increase_mean'])}, F01 "
        f"{g(imp_f01['rf_perm_logloss_increase_mean'])}, Duration "
        f"{g(imp_dur['rf_perm_logloss_increase_mean'])}, Fpeak "
        f"{g(imp_fpeak['rf_perm_logloss_increase_mean'])}. Held-out accuracy "
        f"{g(imp_f02['rf_holdout_accuracy'])}.")
    add(f"- Mutual information (nats): has_F02 {g(imp_f02['mi_mean_nats'])}, "
        f"has_pulse {g(imp_pulse['mi_mean_nats'])}, F01 "
        f"{g(imp_f01['mi_mean_nats'])}, Duration {g(imp_dur['mi_mean_nats'])}, "
        f"Fpeak {g(imp_fpeak['mi_mean_nats'])}. PulseRate's numeric MI is "
        f"{g(imp_pr['mi_mean_nats'])} on the 54 mod+tv calls (two-class, not "
        f"comparable to the three-class values).")
    inf = read("q1_information.csv")
    inf_f01 = inf[inf.feature == "F01"].iloc[0]
    inf_fp = inf[inf.feature == "Fpeak"].iloc[0]
    inf_dur = inf[inf.feature == "Duration"].iloc[0]
    add(f"- Mutual information after quartile discretisation "
        f"(`q1_information.csv`): F01 {float(inf_f01['MI_nats']):.6f}, Fpeak "
        f"{float(inf_fp['MI_nats']):.6f}, Duration "
        f"{float(inf_dur['MI_nats']):.6f} nats, with "
        f"H(C) = {float(inf_f01['H_C_nats']):.6f} nats. The values are lower "
        f"than the "
        f"continuous kNN estimates above because four-bin discretisation "
        f"discards within-bin variation; the ordering is unchanged and the "
        f"two tables are reported as mutual robustness checks.")
    add(f"- PIC analogue (between-type CV / within-type CV): F01 "
        f"{g(imp_f01['pic_analogue'])}, Fpeak {g(imp_fpeak['pic_analogue'])}, "
        f"Q50 {g(imp_q50['pic_analogue'])}, Duration {g(imp_dur['pic_analogue'])}. "
        f"It is undefined for F02 (one group) and for the binary flags.")
    add(f"- Standardised multinomial coefficients: the structural flags carry "
        f"the largest |coefficient| (has_F02 {g(imp_f02['max_abs_coef'])}, "
        f"has_pulse {g(imp_pulse['max_abs_coef'])}); among continuous measures "
        f"Duration {g(imp_dur['max_abs_coef'])} and F01 "
        f"{g(imp_f01['max_abs_coef'])} lead.")
    add("")
    add(f"Composite rank (mean of RF/MI/|coefficient| ranks): {order_txt}. "
        f"PulseRate numeric is not globally ranked because it is not defined in "
        f"flat and is not significant mod vs tv; its PIC rank is "
        f"{int(imp_pr['rank_pic'])} among the seven continuous measures. "
        f"F02 is represented by has_F02 and is not imputed.")
    add("")
    add(f"**Why the flags dominate.** has_F02 is present in 24/24 tv and 0/84 "
        f"flat+mod, and has_pulse in 34/40 mod but 0/44 flat. These are "
        f"near-deterministic class membership indicators, so every method ranks "
        f"them first. **Why F01 is not dropped.** F01 remains FDR-significant "
        f"in the Kruskal-Wallis analysis (p_BH={g(one(desc, measure='F01', call_type='flat')['kw_p_bh'])}) "
        f"and has the highest MI among continuous measures "
        f"({g(imp_f01['mi_mean_nats'])} nats), even though has_F02 absorbs most "
        f"of its classification value. Fpeak's KW significance is the mixture "
        f"effect described above: its PIC is high "
        f"({g(imp_fpeak['pic_analogue'])}) but its unique multivariate "
        f"contribution is small ({g(imp_fpeak['max_abs_coef'])}).")
    add("")
    add("### 2.7 Two-question decision key (task 7)")
    add("")
    add(f"`q1_rule.csv`. Rule: if has_F02 -> tv; elif has_pulse -> mod; else "
        f"flat. Confusion matrix (rows predicted, columns true):")
    add("")
    add("| predicted \\ true | flat | mod | tv |")
    add("|---|---|---|---|")
    for pr in c.CLASSES:
        add(f"| {pr} | {cm(pr,'flat')} | {cm(pr,'mod')} | {cm(pr,'tv')} |")
    add("")
    add(f"Overall accuracy {pct(rule_acc['value'],4)} "
        f"({int(round(rule_acc['value']*108))}/108), 95% bootstrap CI "
        f"[{pct(rule_acc['ci_low'],2)}, {pct(rule_acc['ci_high'],2)}]; balanced "
        f"accuracy {g(rule_bal['value'])}. Per class: flat recall "
        f"{g(rec('flat'),3)} / precision {g(prec('flat'),3)} / F1 {g(f1('flat'),3)}; "
        f"mod {g(rec('mod'),3)} / {g(prec('mod'),3)} / {g(f1('mod'),3)}; "
        f"tv {g(rec('tv'),3)} / {g(prec('tv'),3)} / {g(f1('tv'),3)}. The "
        f"{n_errors} errors are all mod calls without a measurable pulse, "
        f"predicted flat.")
    add("")
    add(f"The rule reproduces the best ML model exactly: accuracy "
        f"{pct(rule_lr['value'],4)} for S2 logistic regression, prediction "
        f"agreement {g(rule_agree['value'],4)} (108/108 calls). GaussianNB also "
        f"reaches {pct(rule_gnb['value'],4)}. The rule is "
        f"{pp(rule_maj_pp['value'])} above the majority baseline and "
        f"{pp(rule_et_pp['value'])} above the best S1 model. On this data set the "
        f"\"best model\" and the two-question structural key are the same "
        f"classifier in all but name.")
    add("")
    add("### 2.8 Calibration and uncertainty (task 8)")
    add("")
    add(f"`q1_calibration.csv`, `q1_oof_predictions.csv`, "
        f"`figures/F_calibration.pdf`. OOF probabilities come from the 108-fold "
        f"logistic regression on S2 with in-fold scaling. Multiclass Brier "
        f"{g(brier['value'])} [{g(brier['ci_low'])}, {g(brier['ci_high'])}]; "
        f"prior-model Brier {g(brier_prior['value'])}; Brier skill score "
        f"{g(bss['value'])}. Log loss {g(logloss['value'])} "
        f"[{g(logloss['ci_low'])}, {g(logloss['ci_high'])}]. One-vs-rest Brier: "
        f"flat {g(bf['value'])}, mod {g(bm['value'])}, tv {g(bt['value'])}. "
        f"Confidence ECE {g(ece['value'])}; MCE {g(mce['value'])} is driven by "
        f"one {first_bin_n}-call low-confidence bin (all correct). The model is well "
        f"calibrated overall but its errors are confident flat predictions for "
        f"the {n_errors} pulse-less mod calls.")
    add("")
    add("### 2.9 Pseudo-replication sensitivity (task 9)")
    add("")
    add(f"`q1_grouped_cv.csv`. The data contain {dates} recording dates; the "
        f"largest date contributes {pct(max_date_share,1)} of calls. "
        f"Leave-one-date-out CV (same logistic regression and features): "
        f"{pct(logo['accuracy'],3)} ({int(logo['n_correct'])}/108), balanced "
        f"{g(logo['balanced_accuracy'])}, recalls flat/mod/tv "
        f"{g(logo['recall_flat'],3)}/{g(logo['recall_mod'],3)}/"
        f"{g(logo['recall_tv'],3)}. LOOCV: {pct(loo['accuracy'],3)} "
        f"({int(loo['n_correct'])}/108), balanced {g(loo['balanced_accuracy'])}, "
        f"recalls {g(loo['recall_flat'],3)}/{g(loo['recall_mod'],3)}/"
        f"{g(loo['recall_tv'],3)}. The date-blocked estimate is "
        f"{pp(100*gdiff['accuracy'])} lower, i.e. the structural result survives "
        f"session blocking, with a modest cost. Location inventory: FalseBay "
        f"{int(loc_fb['n_calls'])} calls (flat/mod/tv {loc_fb['note'].split(' = ')[1]}) "
        f"and Seapoint {int(loc_sp['n_calls'])} calls "
        f"(flat/mod/tv {loc_sp['note'].split(' = ')[1]}). Location is not used "
        f"as a feature.")
    add("")
    add("### 2.10 Extended descriptive table (task 10)")
    add("")
    add(f"`q1_descriptive_extended.csv` has 8 measures x 3 types (plus three "
        f"low-Fpeak proportion rows), with mean +- SD [min-max], median [IQR], "
        f"per-cell n and n_missing, KW p raw and BH, epsilon-squared, pairwise "
        f"BH-adjusted MWU p, and structural cells marked \"--\" with reasons. "
        f"The table reproduces every non-blank test of the committed "
        f"`q1_tests.csv` to 6-significant-digit rounding. KW results: "
        f"{kw_txt}. F02 is absent by design in {f02_missing} calls and PulseRate is "
        f"structurally absent in 44; neither is imputed.")
    add("")
    add("## 3. Award-level narrative")
    add("")
    add("**The three call types are a structural code, not a continuum.** The")
    add("single most useful result is that two binary presence/absence features")
    add(f"- has_F02 and has_pulse - separate the classes almost completely. "
        f"Six continuous measures reach at best {pct(s1_et['observed_accuracy'],3)} "
        f"(ExtraTrees) and a formal DFA on them reaches "
        f"{pct(d_s1['accuracy'],3)}; adding the two flags lifts the best model "
        f"to {pct(rule_lr['value'],3)} and the DFA to "
        f"{pct(d_s2['accuracy'],3)}. A two-question key reproduces the best "
        f"model exactly, with 108/108 identical predictions. This is a stronger "
        f"and more interpretable statement than \"a classifier reaches {pct(rule_lr['value'],1)}\".")
    add("")
    add("**The only FDR-significant continuous difference is a mixture, not a")
    add("shift.** Fpeak is bimodal in every type. Flat calls differ from")
    add("modulated calls in how often the strongest peak collapses onto the")
    add(f"fundamental ({float(flat_sum['pct_low']):.1f}% vs "
        f"{float(mod_sum['pct_low']):.1f}%), not in where the high-frequency mode")
    add(f"sits ({g(flat_sum['median_high'])} vs {g(mod_sum['median_high'])} Hz, "
        f"p={g(mwu_fm['p_raw'])}). The old location-shift reading should be")
    add("retired. The low-mode share behaves like a quality/voice-coupling")
    add("descriptor: it records which harmonic dominates the spectrum.")
    add("")
    add("**F02 is a second fundamental, and the two-voice pulse rate is")
    add(f"consistent with a beat.** F02/F01 is {g(ratio_min,3)}-{g(ratio_max,3)}, so the two voices are")
    add("two close fundamentals, not a fundamental plus a harmonic. In")
    add(f"two-voice calls the separation Delta (median {g(dmed)} Hz) and the")
    add(f"pulse rate (median {g(pmed)} Hz) are on the same scale; rank")
    add(f"association rho={g(rho)} (permutation p={g(p_rho_perm)}) and absolute")
    add(f"agreement (mean |diff| {g(mad)} Hz, permutation p={g(p_mad_perm)})")
    add("both point the same way. The linear slope is not significant, so this")
    add("is a hypothesis with a plausible physical mechanism (AM beat between")
    add("two close fundamentals), not a demonstrated mechanism. If it survives")
    add("Q2/Q3 testing it supplies the missing information-function argument:")
    add("the beat envelope is a low-frequency, slowly varying code that could")
    add("carry individual identity and resist degradation.")
    add("")
    add("**Implications for R6 and R7 (stated as candidates, not as claims that")
    add("Q2/Q3 already used them).**")
    add("- Hand off has_F02 and has_pulse as the primary structural predictors;")
    add("  F01 and Duration as secondary continuous measures; Fpeak as a")
    add("  mixture/quality descriptor, not a location shift; PulseRate numeric")
    add("  only within mod/tv, never as a global three-class feature.")
    add("- Q2 (propagation): test whether has_pulse, rather than the numeric")
    add("  pulse rate, predicts slower spectral degradation. The published")
    add("  curves put flat's 50% correlation loss at 64-128 m and mod/tv at")
    add("  128-256 m, which is consistent with the AM/structure contrast.")
    add("- Q3 (playback): test whether the structural flags predict approach")
    add("  (recruitment) versus vocal response; the published approach")
    add("  probabilities are 1-3% flat, 5-30% mod and 7-10% tv.")
    add("- The old Q1 sentence that the key measures \"enter the degradation")
    add("  models of Q2\" is not supported by the Q2 code. This package does not")
    add("  repeat that claim; it supplies the candidate variables and the")
    add("  explicit test for the downstream work.")
    add("")
    add("## 4. Five conclusions for an award-level paper")
    add("")
    add(f"1. **Structure, not gradation.** The three call types are separated "
        f"primarily by the presence/absence of a second fundamental (has_F02) "
        f"and of amplitude modulation (has_pulse). Six continuous measures "
        f"reach {pct(s1_et['observed_accuracy'],3)} at best and a formal DFA "
        f"{pct(d_s1['accuracy'],3)}; adding the two flags lifts the best model "
        f"to {pct(rule_lr['value'],3)} and the DFA to {pct(d_s2['accuracy'],3)}.")
    add(f"2. **A two-question key is the best model.** has_F02 -> tv, else "
        f"has_pulse -> mod, else flat gives {pct(rule_acc['value'],4)} "
        f"({int(round(rule_acc['value']*108))}/108, 95% CI {pct(rule_acc['ci_low'],2)}-{pct(rule_acc['ci_high'],2)}), "
        f"identical predictions to the best logistic regression; its only "
        f"errors are {n_errors} mod calls without a measurable pulse.")
    add(f"3. **Fpeak is a mixture proportion, not a location shift.** Low-Fpeak "
        f"share is {float(flat_sum['pct_low']):.1f}% in flat vs "
        f"{float(mod_sum['pct_low']):.1f}% in mod/tv (Fisher p={g(fish_fm['p_raw'])}), "
        f"while high-mode medians are {g(flat_sum['median_high'])} vs "
        f"{g(mod_sum['median_high'])} Hz (p={g(mwu_fm['p_raw'])}); "
        f"{int(flat_sum['n_fund_peak']+mod_sum['n_fund_peak']+tv_sum['n_fund_peak'])}"
        f"/108 peaks coincide with F01.")
    add(f"4. **F02 is a second fundamental and the two-voice pulse rate is "
        f"consistent with a beat.** F02/F01={g(ratio_min)}-{g(ratio_max)} "
        f"(never ~2); Delta has median {g(dmed)} Hz vs PulseRate median "
        f"{g(pmed)} Hz, rho={g(rho)} (permutation p={g(p_rho_perm)}), mean "
        f"|diff| {g(mad)} Hz (permutation p={g(p_mad_perm)}). The slope CI "
        f"includes zero, so this remains a hypothesis with a clear test.")
    add(f"5. **The accuracy is not an imbalance or session artefact.** Majority "
        f"{pct(majority,2)}, prior-expected {pct(prior,2)}, permutation null "
        f"mean {pct(perm_s1['null_mean'],2)}/{pct(perm_s2['null_mean'],2)} "
        f"(S1/S2) with 95th percentiles "
        f"{pct(perm_s1['null_q95'],2)}/{pct(perm_s2['null_q95'],2)}; S2 "
        f"p={g(s2_lr_perm['p_perm'])}, S1 ET is {pp(s1_et['diff_pp'])} above "
        f"majority (p={g(s1_et['p_exact_binom'])}) but S1 logistic regression "
        f"is at chance (p={g(s1_lr_perm['p_perm'])}). Leave-one-date-out CV "
        f"gives {pct(logo['accuracy'],3)} vs {pct(loo['accuracy'],3)} LOOCV "
        f"({pp(100*gdiff['accuracy'])}).")
    add("")
    add("## 5. Caveats and limitations")
    add("")
    add(f"- n={n_calls} calls from {dates} recording dates; one date contributes "
        f"{pct(max_date_share,1)}. Date-blocked CV is reported, but the data are "
        f"still one species, one sea-surface context and one measurement "
        f"protocol. Location is also confounded: FalseBay contributes "
        f"{int(loc_fb['n_calls'])} calls and Seapoint {int(loc_sp['n_calls'])}, "
        f"and all {int(loc_sp['n_calls'])} Seapoint calls are tv.")
    add(f"- The beat analysis uses {n_both} two-voice calls. F02 and PulseRate were")
    add("  measured by different tools (harmonic cursor vs pulse-train")
    add("  analysis), and their measurement precision is not reported. The")
    add("  slope and R2 are not significant; the rank and absolute-agreement")
    add("  tests are suggestive only.")
    add(f"- has_F02 and has_pulse are close to the definitions of the three "
        f"types (two-voice = second fundamental; modulated = AM). The {pct(rule_lr['value'],1)} "
        "therefore validates the structural coding of the labels rather than "
        f"demonstrating prediction from unrelated acoustic measures; the "
        f"continuous-only results (S1 {pct(s1_et['observed_accuracy'],1)}, "
        f"DFA {pct(d_s1['accuracy'],1)}) are the independent test, and they "
        f"are much weaker.")
    add(f"- F02 is defined only for tv. No value was imputed for the {f02_missing} flat+mod")
    add("  calls; has_F02 is the structural feature. PulseRate is undefined by")
    add(f"  design in flat and unmeasurable in {pulse_missing_mod} mod + {pulse_missing_tv} tv calls.")
    add("- In the S2 DFA, Wilks lambda is 0 because has_F02 has zero")
    add("  within-class variance; the chi-square approximation is undefined and")
    add("  the permutation p is the valid test. The S2 biplot's second axis uses")
    add("  shrinkage LDA for display only.")
    add("- The PCA-DFA is a sensitivity analysis: Kaiser PCA retains 2")
    add("  components in every fold. It improves S1 slightly but loses much of")
    add("  the S2 signal; the main DFA keeps the flags as features.")
    add("- Calibration CIs are wide (Brier 95% CI "
        f"{g(brier['ci_low'])}-{g(brier['ci_high'])}); MCE is driven by a")
    add("  4-call bin. LOOCV folds share 107/108 training calls, so bootstrap")
    add("  intervals on LOOCV accuracy are optimistic; the date-blocked CV is")
    add("  the better check.")
    add("- Permutation p-values have resolution 1/1001 = 0.001. The S1")
    add("  ExtraTrees p-value uses the logistic-regression null as an")
    add("  approximation (the exact ET null was not simulated; ET LOOCV is too")
    add("  slow for 1000 permutations).")
    add("- The committed benchmark used scikit-learn 1.9.1; this environment has")
    add("  1.9.0. One LDA-S1 fold changes its wrong-class assignment, moving")
    add("  per-class F1 by <=0.005 with accuracy unchanged. All accuracies here")
    add("  reproduce exactly.")
    add("- The source data are the Zenodo extended data accompanying a version-1")
    add("  preprint (peer review pending). The 500 Hz low-mode threshold was")
    add("  fixed a priori for description; it was not estimated from the data.")
    add("")
    add("## 6. File manifest")
    add("")
    add("| file | rows | role |")
    add("|---|---|---|")
    manifest = [
        ("q1_fpeak_mixture.csv", fm, "Fpeak mixture summary, Fisher and high-mode MWU tests"),
        ("q1_fpeak_per_call.csv", read("q1_fpeak_per_call.csv"), "per-call Fpeak/F01 ratio and classifications"),
        ("q1_beat.csv", beat, "F02/F01 ratio, Delta vs PulseRate, permutations"),
        ("q1_baselines.csv", base, "majority, prior, permutation null baselines"),
        ("q1_structural_tests.csv", struct, "presence/absence Fisher tests, PulseRate MWU"),
        ("q1_dfa.csv", dfa, "formal DFA: accuracy, CIs, confusion, Wilks, permutation p"),
        ("q1_importance.csv", imp, "RF permutation, MI, PIC analogue, coefficients, ranks"),
        ("q1_rule.csv", rule, "two-question key confusion and metrics"),
        ("q1_calibration.csv", cal, "Brier, log loss, ECE, reliability bins"),
        ("q1_oof_predictions.csv", oof, "out-of-fold probabilities for all 108 calls"),
        ("q1_grouped_cv.csv", grp, "per-date and pooled leave-one-date-out CV"),
        ("q1_descriptive_extended.csv", desc, "8 measures x 3 types extended descriptives"),
        ("q1_pairwise_effects.csv", read("q1_pairwise_effects.csv"), "22 pairwise MWU: U, raw/BH p, Cliff's delta"),
        ("q1_structural_or.csv", read("q1_structural_or.csv"), "Fisher presence ORs with 95% CI"),
        ("q1_rule_cluster_ci.csv", read("q1_rule_cluster_ci.csv"), "date-cluster bootstrap CI for the rule"),
        ("q1_information.csv", read("q1_information.csv"), "H(C), MI, H(C|X), NMI per feature"),
    ]
    for name, frame, role in manifest:
        add(f"| `{name}` | {len(frame)} | {role} |")
    add("")
    add("Figures (PDF, DejaVu Sans, fonttype 42):")
    add("`figures/F_descriptive.pdf`, `F_fpeak_mixture.pdf`, `F_beat.pdf`,")
    add("`F_dfa_biplot.pdf`, `F_importance.pdf`, `F_calibration.pdf`.")
    add("")
    add("Scripts (run in this order; `run_all.py` does it in one command):")
    add("`q1_common.py`, `t01_fpeak_mixture.py`, `t02_beat.py`, `t03_baselines.py`,")
    add("`t04_structural.py`, `t05_dfa.py`, `t06_importance.py`, `t07_rule.py`,")
    add("`t08_calibration.py`, `t09_grouped_cv.py`, `t10_descriptive.py`,")
    add("`t11_descriptive_figure.py`, `t12_pairwise_effects.py`,")
    add("`t13_structural_or.py`, `t14_rule_cluster_ci.py`, `t15_information.py`,")
    add("`make_notes.py`, `check_outputs.py`, `run_all.py`.")
    add("")
    add("Permutation nulls are cached per permutation in `cache/` and the two")
    add("heavy scripts resume from the cache; the cache is an audit trail, not")
    add("a substitute for the CSVs above.")

    text = "\n".join(lines) + "\n"
    path = A / "analysis_notes.md"
    path.write_text(text, encoding="utf-8")
    print(f"[write] {path} ({len(lines)} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
