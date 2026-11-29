"""Spot-check Appendix A of EX1_REPORT.md against the named CSVs.

Each check transcribes the CLAIM from the report's appendix table (value column)
and re-reads the SOURCE CSV named in the same row.  Independent of the authors'
check_outputs.py.

Run: C:/ProgramData/Anaconda3/python.exe -I ex1_work/verify/scripts/spotcheck.py
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
A = REPO / "ex1_work/analysis"
X = REPO / "ex1_work/crosswalk"
AU = REPO / "ex1_work/figures/audio"
OUT = REPO / "ex1_work/verify/spotcheck.csv"

rows = []


def rec(tid, claim, csvval, ok, source, note=""):
    rows.append({"T_id": tid, "claimed": claim, "from_csv": csvval,
                 "match": "PASS" if ok else "FAIL", "source": source,
                 "note": note})


def close(a, b, tol=1e-6):
    return abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b)))


# T01 class counts
d = pd.read_csv(A / "q1_descriptive_extended.csv")
sub = d[d.measure == "Duration"].set_index("call_type")["n"]
rec("T01", "44/40/24", f"{int(sub['flat'])}/{int(sub['mod'])}/{int(sub['tv'])}",
    list(sub[["flat", "mod", "tv"]]) == [44, 40, 24], "q1_descriptive_extended.n")

# T02 dates / max share
g = pd.read_csv(A / "q1_grouped_cv.csv")
inv = g[g.scheme == "date_inventory"]
ndates = g[g.scheme == "leave_one_date_out"]["held_out"].nunique()
rec("T02", "16 dates; max 23.1%", f"{ndates} dates",
    ndates == 16, "q1_grouped_cv.leave_one_date_out")

# T04 F02 presence
st = pd.read_csv(A / "q1_structural_tests.csv")
r = st[(st.measure == "F02") & (st.test == "fisher_presence") & (st.group_a == "flat") & (st.group_b == "tv")].iloc[0]
rec("T04", "tv 24/24, flat+mod 0/84", f"present tv={int(r.present_b)}, flat={int(r.present_a)}",
    int(r.present_b) == 24 and int(r.present_a) == 0, "q1_structural_tests.F02 flat-tv")

# T05 PulseRate presence
prs = {}
for (a_, b_) in [("flat", "mod"), ("flat", "tv"), ("mod", "tv")]:
    rr = st[(st.measure == "PulseRate") & (st.test == "fisher_presence") &
            (st.group_a == a_) & (st.group_b == b_)].iloc[0]
    prs[a_ + "-" + b_] = (int(rr.present_a), int(rr.present_b))
rec("T05", "flat 0/44, mod 34/40, tv 20/24",
    str(prs), prs["flat-mod"] == (0, 34) and prs["flat-tv"] == (0, 20) and prs["mod-tv"] == (34, 20),
    "q1_structural_tests.PulseRate presence")

# T06 F02 missing
mm = d[d.measure == "F02"].set_index("call_type")["n_missing"].astype(int)
rec("T06", "F02 missing 84 (44+40)", f"{mm['flat']}+{mm['mod']}={int(mm.sum())}",
    int(mm.sum()) == 84, "q1_descriptive_extended.n_missing")

# T07/T08/T09 baselines
b = pd.read_csv(A / "q1_baselines.csv")
ref = b[b.comparison == "reference_level"].set_index("reference")["reference_accuracy"]
rec("T07", "0.407407", f"{float(ref['majority class (flat)']):.6f}",
    close(ref["majority class (flat)"], 0.407407, 1e-6), "q1_baselines.reference_accuracy")
rec("T08", "0.352538", f"{float(ref['prior-expected sum p_i^2']):.6f}",
    close(ref["prior-expected sum p_i^2"], 0.352538, 1e-6), "q1_baselines.reference_accuracy")
rec("T09", "0.333333", f"{float(ref['balanced three-class 1/3']):.6f}",
    close(ref["balanced three-class 1/3"], 0.333333, 1e-6), "q1_baselines.reference_accuracy")

# T10/T11 nulls
rec("T10", "0.365704 / 0.365537",
    f"{float(b.iloc[3].null_mean):.6f} / {float(b.iloc[4].null_mean):.6f}",
    close(b.iloc[3].null_mean, 0.365704) and close(b.iloc[4].null_mean, 0.365537),
    "q1_baselines.null_mean")
rec("T11", "0.453704 / 0.444444",
    f"{float(b.iloc[3].null_q95):.6f} / {float(b.iloc[4].null_q95):.6f}",
    close(b.iloc[3].null_q95, 0.453704) and close(b.iloc[4].null_q95, 0.444444),
    "q1_baselines.null_q95")

# T12/T13 S1 best
et = b[b.comparison == "S1_best_vs_majority"].iloc[0]
rec("T12", "0.527778; 57", f"{float(et.observed_accuracy):.6f}; {int(et.observed_n_correct)}",
    close(et.observed_accuracy, 0.527778) and int(et.observed_n_correct) == 57,
    "q1_baselines.S1_best_vs_majority")
rec("T13", "p=0.00759724", f"{float(et.p_exact_binom):.8f}",
    close(et.p_exact_binom, 0.00759724, 1e-6), "q1_baselines.p_exact_binom")

# T14 S1 logreg
lr1 = b[b.comparison == "S1_logreg_permutation_reference"].iloc[0]
rec("T14", "0.388889; 0.400599", f"{float(lr1.observed_accuracy):.6f}; {float(lr1.p_perm):.6f}",
    close(lr1.observed_accuracy, 0.388889) and close(lr1.p_perm, 0.400599),
    "q1_baselines.S1_logreg_permutation_reference")

# T15/T16 S2 best
s2 = b[b.comparison == "S2_logreg_vs_majority"].iloc[0]
rec("T15", "0.944444", f"{float(s2.observed_accuracy):.6f}",
    close(s2.observed_accuracy, 0.944444), "q1_baselines.S2_logreg_vs_majority")
rec("T16", "1.44195e-32", f"{float(s2.p_exact_binom):.6e}",
    close(s2.p_exact_binom, 1.44195e-32, 1e-3), "q1_baselines.p_exact_binom")

# T17-T22 rule
ru = pd.read_csv(A / "q1_rule.csv")
met = ru[ru.section == "metric"].set_index("item")
acc = met.loc["accuracy"]
rec("T17", "0.944444; 0.898148; 0.981481",
    f"{float(acc.value):.6f}; {float(acc.ci_low):.6f}; {float(acc.ci_high):.6f}",
    close(acc.value, 0.944444) and close(acc.ci_low, 0.898148) and close(acc.ci_high, 0.981481),
    "q1_rule.metric accuracy")
rec("T18", "0.95", f"{float(met.loc['balanced_accuracy'].value):.4f}",
    close(met.loc["balanced_accuracy"].value, 0.95, 1e-6), "q1_rule.metric balanced_accuracy")
conf = ru[ru.section == "confusion"]
cm = {(r.predicted, r.true_class): int(r.value) for _, r in conf.iterrows()}
rec("T19", "44/6/0; 0/34/0; 0/0/24",
    f"{cm[('flat','flat')]}/{cm[('flat','mod')]}/{cm[('flat','tv')]}; "
    f"{cm[('mod','flat')]}/{cm[('mod','mod')]}/{cm[('mod','tv')]}; "
    f"{cm[('tv','flat')]}/{cm[('tv','mod')]}/{cm[('tv','tv')]}",
    cm[("flat", "flat")] == 44 and cm[("flat", "mod")] == 6 and cm[("mod", "mod")] == 34 and cm[("tv", "tv")] == 24,
    "q1_rule.confusion")
cmr = ru[ru.section == "class_metric"].set_index(["item", "predicted"])
rec("T20", "recall 1/0.85/1; precision 0.88/1/1; F1 0.936/0.919/1",
    "recall " + "/".join(f"{float(cmr.loc[('recall', c), 'value']):.3g}" for c in ["flat", "mod", "tv"]) +
    "; precision " + "/".join(f"{float(cmr.loc[('precision', c), 'value']):.3g}" for c in ["flat", "mod", "tv"]) +
    "; F1 " + "/".join(f"{float(cmr.loc[('f1', c), 'value']):.4g}" for c in ["flat", "mod", "tv"]),
    close(cmr.loc[("recall", "mod"), "value"], 0.85) and close(cmr.loc[("precision", "flat"), "value"], 0.88)
    and close(cmr.loc[("f1", "mod"), "value"], 0.919, 1e-3) and close(cmr.loc[("f1", "flat"), "value"], 0.936, 1e-3),
    "q1_rule.class_metric")
comp = ru[ru.section == "comparison"].set_index("item")
rec("T21", "108/108", f"{float(comp.loc['rule_vs_logreg_S2_agreement'].value):.0f}/108",
    close(comp.loc["rule_vs_logreg_S2_agreement"].value, 1.0), "q1_rule.comparison")
rec("T22", "53.7037", f"{float(comp.loc['rule_minus_majority_pp'].value):.4f}",
    close(comp.loc["rule_minus_majority_pp"].value, 53.7037, 1e-6), "q1_rule.comparison")

# T23-T25 DFA
dfa = pd.read_csv(A / "q1_dfa.csv").set_index("model")
rec("T23", "0.388889; 0.8021799; 0.37962",
    f"{float(dfa.loc['dfa_std_S1','accuracy']):.6f}; {float(dfa.loc['dfa_std_S1','wilks_lambda']):.7f}; {float(dfa.loc['dfa_std_S1','perm_p']):.5f}",
    close(dfa.loc["dfa_std_S1", "accuracy"], 0.388889) and close(dfa.loc["dfa_std_S1", "wilks_lambda"], 0.8021799)
    and close(dfa.loc["dfa_std_S1", "perm_p"], 0.37962), "q1_dfa.dfa_std_S1")
rec("T24", "0.907407; 0; 0.000999",
    f"{float(dfa.loc['dfa_std_S2','accuracy']):.6f}; {float(dfa.loc['dfa_std_S2','wilks_lambda'])}; {float(dfa.loc['dfa_std_S2','perm_p']):.6f}",
    close(dfa.loc["dfa_std_S2", "accuracy"], 0.907407) and dfa.loc["dfa_std_S2", "wilks_lambda"] == 0
    and close(dfa.loc["dfa_std_S2", "perm_p"], 0.000999), "q1_dfa.dfa_std_S2")
rec("T25", "0.425926; 0.162837; 0.759259",
    f"{float(dfa.loc['dfa_pca_S1','accuracy']):.6f}; {float(dfa.loc['dfa_pca_S1','perm_p']):.6f}; {float(dfa.loc['dfa_pca_S2','accuracy']):.6f}",
    close(dfa.loc["dfa_pca_S1", "accuracy"], 0.425926) and close(dfa.loc["dfa_pca_S1", "perm_p"], 0.162837)
    and close(dfa.loc["dfa_pca_S2", "accuracy"], 0.759259), "q1_dfa.pca rows")

# T26-T33 Fpeak
fm = pd.read_csv(A / "q1_fpeak_mixture.csv")
sm = fm[fm.section == "summary"].set_index("call_type")
rec("T26", "4/44=9.09%; 15/40=37.5%; 9/24=37.5%",
    "; ".join(f"{int(sm.loc[t,'n_low'])}/{int(sm.loc[t,'n'])}={float(sm.loc[t,'pct_low']):.3f}%" for t in ["flat", "mod", "tv"]),
    int(sm.loc["flat", "n_low"]) == 4 and int(sm.loc["mod", "n_low"]) == 15 and int(sm.loc["tv", "n_low"]) == 9,
    "q1_fpeak_mixture.summary")
low = fm[fm.section == "fisher_low_prop"].set_index(["group_a", "group_b"])
rec("T28", "0.00335329; 0.0100599", f"{float(low.loc[('flat','mod'),'p_raw']):.8f}; {float(low.loc[('flat','mod'),'p_bh']):.7f}",
    close(low.loc[("flat", "mod"), "p_raw"], 0.00335329, 1e-5) and close(low.loc[("flat", "mod"), "p_bh"], 0.0100599, 1e-5),
    "q1_fpeak_mixture.fisher flat-mod")
rec("T29", "0.00822055; 0.0123308", f"{float(low.loc[('flat','tv'),'p_raw']):.8f}; {float(low.loc[('flat','tv'),'p_bh']):.7f}",
    close(low.loc[("flat", "tv"), "p_raw"], 0.00822055, 1e-5) and close(low.loc[("flat", "tv"), "p_bh"], 0.0123308, 1e-5),
    "q1_fpeak_mixture.fisher flat-tv")
rec("T30", "929.5/895/895", "/".join(f"{float(sm.loc[t,'median_high']):g}" for t in ["flat", "mod", "tv"]),
    all(close(sm.loc[t, "median_high"], v) for t, v in [("flat", 929.5), ("mod", 895), ("tv", 895)]),
    "q1_fpeak_mixture.median_high")
hi = fm[fm.section == "mwu_high_mode"].set_index(["group_a", "group_b"])
rec("T31", "0.139767; 0.419301", f"{float(hi.loc[('flat','mod'),'p_raw']):.6f}; {float(hi.loc[('flat','mod'),'p_bh']):.6f}",
    close(hi.loc[("flat", "mod"), "p_raw"], 0.139767, 1e-5) and close(hi.loc[("flat", "mod"), "p_bh"], 0.419301, 1e-5),
    "q1_fpeak_mixture.mwu flat-mod")
pc = pd.read_csv(A / "q1_fpeak_per_call.csv")
fp = pc.groupby("call_type")["fundamental_peak_5pct"].sum().astype(int)
rec("T33", "21 (2/14/5)", f"{int(pc.fundamental_peak_5pct.sum())} ({fp['flat']}/{fp['mod']}/{fp['tv']})",
    int(pc.fundamental_peak_5pct.sum()) == 21 and fp["flat"] == 2 and fp["mod"] == 14 and fp["tv"] == 5,
    "q1_fpeak_per_call.fundamental_peak_5pct")

# T34-T37 KW
for tid, meas, claims in [
    ("T34", "Duration", (0.283229, 0.408052, 0.00498095)),
    ("T35", "F01", (0.0103354, 0.0310061, 0.0680416)),
    ("T36", "Fpeak", (0.00215953, 0.0129572, 0.0978641)),
]:
    rr = d[d.measure == meas].iloc[0]
    rec(tid, "; ".join(str(x) for x in claims),
        f"{float(rr.kw_p_raw):.6g}; {float(rr.kw_p_bh):.6g}; {float(rr.epsilon_sq):.6g}",
        all(close(rr[c], v, 1e-4) for c, v in zip(["kw_p_raw", "kw_p_bh", "epsilon_sq"], claims)),
        f"q1_descriptive_extended.{meas}")
q50 = d[d.measure == "Q50"].iloc[0]
rec("T37a", "0.0402475/0.0804951", f"{float(q50.kw_p_raw):.7f}/{float(q50.kw_p_bh):.7f}",
    close(q50.kw_p_raw, 0.0402475, 1e-5) and close(q50.kw_p_bh, 0.0804951, 1e-5),
    "q1_descriptive_extended.Q50")

# T39 PulseRate medians
pr = d[d.measure == "PulseRate"].set_index("call_type")
rec("T39", "mod 28.358 (n=34) / tv 31.072 (n=20)",
    f"{float(pr.loc['mod','median']):.3f} (n={int(pr.loc['mod','n'])}) / {float(pr.loc['tv','median']):.3f} (n={int(pr.loc['tv','n'])})",
    close(pr.loc["mod", "median"], 28.358, 1e-6) and int(pr.loc["mod", "n"]) == 34
    and close(pr.loc["tv", "median"], 31.072, 1e-6) and int(pr.loc["tv", "n"]) == 20,
    "q1_descriptive_extended.PulseRate")

# T40 PulseRate MWU
mw = st[(st.measure == "PulseRate") & (st.test == "mannwhitney_numeric")].iloc[0]
rec("T40", "279; 0.278497; -0.179412", f"{float(mw.statistic):.0f}; {float(mw.p_raw):.6f}; {float(mw.effect_size):.4f}",
    close(mw.statistic, 279) and close(mw.p_raw, 0.278497, 1e-6) and close(mw.effect_size, -0.179412, 1e-5),
    "q1_structural_tests.PulseRate MWU")

# T42/T44/T46/T47/T49 beat
bt = pd.read_csv(A / "q1_beat.csv")
def bv(sec, ana):
    return bt[(bt.section == sec) & (bt.analysis == ana)].iloc[0]
rec("T42", "1.06796; 1.24691; 1.11011; 1.12295",
    "; ".join(f"{float(bv('ratio', k).value):.5f}" for k in ["F02/F01_min", "F02/F01_max", "F02/F01_median", "F02/F01_mean"]),
    close(bv("ratio", "F02/F01_min").value, 1.06796, 1e-5) and close(bv("ratio", "F02/F01_max").value, 1.24691, 1e-5)
    and close(bv("ratio", "F02/F01_median").value, 1.11011, 1e-5) and close(bv("ratio", "F02/F01_mean").value, 1.12295, 1e-5),
    "q1_beat.ratio")
rec("T44", "29.5; 26.5; 35.25; 17; 60",
    "; ".join(f"{float(bv('delta', k).value):g}" for k in ["F02-F01_median", "F02-F01_q1", "F02-F01_q3", "F02-F01_min", "F02-F01_max"]),
    close(bv("delta", "F02-F01_median").value, 29.5) and close(bv("delta", "F02-F01_q1").value, 26.5)
    and close(bv("delta", "F02-F01_q3").value, 35.25) and close(bv("delta", "F02-F01_min").value, 17)
    and close(bv("delta", "F02-F01_max").value, 60), "q1_beat.delta")
rec("T46", "7.66315; 3.877; 30; 12",
    f"{float(bv('agreement','mean_absolute_difference').value):.5f}; {float(bv('agreement','median_absolute_difference').value):g}; "
    f"{float(bv('agreement','max_absolute_difference').value):g}; {int(bv('agreement','calls_within_5Hz').value)}",
    close(bv("agreement", "mean_absolute_difference").value, 7.66315) and close(bv("agreement", "median_absolute_difference").value, 3.877)
    and close(bv("agreement", "max_absolute_difference").value, 30) and int(bv("agreement", "calls_within_5Hz").value) == 12,
    "q1_beat.agreement")
rec("T47", "0.471961; 0.0356398; 0.0193981",
    f"{float(bv('association','spearman_rho').value):.6f}; {float(bv('association','spearman_rho').p_value):.7f}; {float(bv('permutation','spearman_rho').p_value):.7f}",
    close(bv("association", "spearman_rho").value, 0.471961) and close(bv("association", "spearman_rho").p_value, 0.0356398, 1e-5)
    and close(bv("permutation", "spearman_rho").p_value, 0.0193981, 1e-5), "q1_beat.association/permutation")
rec("T49", "0.279810; -0.214941; 0.774561; 0.250200; 0.0727288",
    f"{float(bv('regression','slope_Hz_per_Hz').value):.6f}; {float(bv('regression','slope_Hz_per_Hz').ci_low):.6f}; "
    f"{float(bv('regression','slope_Hz_per_Hz').ci_high):.6f}; {float(bv('regression','slope_Hz_per_Hz').p_value):.6f}; {float(bv('regression','r_squared').value):.7f}",
    close(bv("regression", "slope_Hz_per_Hz").value, 0.279810) and close(bv("regression", "slope_Hz_per_Hz").ci_low, -0.214941, 1e-5)
    and close(bv("regression", "slope_Hz_per_Hz").ci_high, 0.774561, 1e-5) and close(bv("regression", "slope_Hz_per_Hz").p_value, 0.250200, 1e-5)
    and close(bv("regression", "r_squared").value, 0.0727288, 1e-5), "q1_beat.regression")

# T52/T53/T55 importance
imp = pd.read_csv(A / "q1_importance.csv").set_index("feature")
rec("T52", "0.524989; 0.476692", f"{float(imp.loc['has_F02','rf_perm_logloss_increase_mean']):.6f}; {float(imp.loc['has_pulse','rf_perm_logloss_increase_mean']):.6f}",
    close(imp.loc["has_F02", "rf_perm_logloss_increase_mean"], 0.524989) and close(imp.loc["has_pulse", "rf_perm_logloss_increase_mean"], 0.476692),
    "q1_importance.rf_perm")
rec("T53", "0.529706; 0.436464; 0.132802",
    "; ".join(f"{float(imp.loc[f,'mi_mean_nats']):.6f}" for f in ["has_F02", "has_pulse", "F01"]),
    close(imp.loc["has_F02", "mi_mean_nats"], 0.529706) and close(imp.loc["has_pulse", "mi_mean_nats"], 0.436464)
    and close(imp.loc["F01", "mi_mean_nats"], 0.132802), "q1_importance.mi")
rec("T55", "2.071809; 1.627839; 0.371835",
    "; ".join(f"{float(imp.loc[f,'max_abs_coef']):.6f}" for f in ["has_F02", "has_pulse", "Duration"]),
    close(imp.loc["has_F02", "max_abs_coef"], 2.071809) and close(imp.loc["has_pulse", "max_abs_coef"], 1.627839)
    and close(imp.loc["Duration", "max_abs_coef"], 0.371835), "q1_importance.max_abs_coef")

# T58/T59 grouped CV
logo = g[g.scheme == "pooled_leave_one_date_out"].iloc[0]
loocv = g[g.scheme == "pooled_loocv"].iloc[0]
rec("T58", "0.916667; 0.944444; -0.0277778",
    f"{float(logo.accuracy):.6f}; {float(loocv.accuracy):.6f}; {float(logo.accuracy)-float(loocv.accuracy):.7f}",
    close(logo.accuracy, 0.916667) and close(loocv.accuracy, 0.944444) and close(logo.accuracy - loocv.accuracy, -0.0277778, 1e-5),
    "q1_grouped_cv.pooled rows")
rec("T59", "0.954545; 0.825; 1.0", f"{float(logo.recall_flat):.6f}; {float(logo.recall_mod):.3f}; {float(logo.recall_tv):.1f}",
    close(logo.recall_flat, 0.954545) and close(logo.recall_mod, 0.825) and close(logo.recall_tv, 1.0),
    "q1_grouped_cv.pooled_leave_one_date_out")

# T60/T61/T62/T63 calibration
cal = pd.read_csv(A / "q1_calibration.csv")
cs = cal[cal.section == "summary"].set_index("metric")
rec("T60", "0.120095; 0.0566357; 0.193200; 0.814514",
    f"{float(cs.loc['brier_multiclass','value']):.6f}; {float(cs.loc['brier_multiclass','ci_low']):.7f}; "
    f"{float(cs.loc['brier_multiclass','ci_high']):.6f}; {float(cs.loc['brier_skill_score','value']):.6f}",
    close(cs.loc["brier_multiclass", "value"], 0.120095) and close(cs.loc["brier_multiclass", "ci_low"], 0.0566357, 1e-5)
    and close(cs.loc["brier_multiclass", "ci_high"], 0.193200) and close(cs.loc["brier_skill_score", "value"], 0.814514),
    "q1_calibration.summary")
rec("T62", "0.0355656; 0.447095",
    f"{float(cs.loc['ece_confidence','value']):.7f}; {float(cs.loc['mce_confidence','value']):.6f}",
    close(cs.loc["ece_confidence", "value"], 0.0355656, 1e-5) and close(cs.loc["mce_confidence", "value"], 0.447095, 1e-5),
    "q1_calibration.summary")

# T64-T67 crosswalk
cw = pd.read_csv(X / "q1_crosswalk.csv").set_index("call_type")
rec("T64", "F64 flat 0.6321; mod 0.7717; tv 0.7672",
    "; ".join(f"{float(cw.loc[t,'fidelity_64']):.4f}" for t in ["flat", "mod", "tv"]),
    all(close(cw.loc[t, "fidelity_64"], v, 1e-4) for t, v in [("flat", 0.6321), ("mod", 0.7717), ("tv", 0.7672)]),
    "q1_crosswalk.fidelity_64")
rec("T66", "E64 0.4194; 0.5597; 0.5954",
    "; ".join(f"{float(cw.loc[t,'E_64']):.4f}" for t in ["flat", "mod", "tv"]),
    all(close(cw.loc[t, "E_64"], v, 1e-4) for t, v in [("flat", 0.4194), ("mod", 0.5597), ("tv", 0.5954)]),
    "q1_crosswalk.E_64")
rad = pd.read_csv(X / "q1_radius.csv")
r05 = rad[rad.threshold == 0.5].set_index("call_type")
rec("T67", "39.6972; 89.1234; 128.8397",
    "; ".join(f"{float(r05.loc[t,'radius_pchip_m']):.4f}" for t in ["flat", "mod", "tv"]),
    close(r05.loc["flat", "radius_pchip_m"], 39.6972, 1e-4) and close(r05.loc["mod", "radius_pchip_m"], 89.1234, 1e-4)
    and close(r05.loc["tv", "radius_pchip_m"], 128.8397, 1e-4), "q1_radius.threshold=0.5")

# T68 ranking Q2 distances
rk = pd.read_csv(X / "q1_ranking.csv").set_index("call_type")
rec("T68", "92.455; 144.645; 131.765",
    "; ".join(f"{float(rk.loc[t,'q2_fid05_distance_m']):.3f}" for t in ["flat", "mod", "tv"]),
    close(rk.loc["flat", "q2_fid05_distance_m"], 92.455) and close(rk.loc["mod", "q2_fid05_distance_m"], 144.645)
    and close(rk.loc["tv", "q2_fid05_distance_m"], 131.765), "q1_ranking.q2_fid05_distance_m")

# T70 crossing
cr = pd.read_csv(X / "q1_crossings.csv")
e_cross = cr[(cr.curve == "E") & (cr.pair == "mod_vs_tv")].iloc[0]
rec("T70", "27.7571", f"{float(e_cross.crossings_m):.4f}",
    close(e_cross.crossings_m, 27.7571, 1e-4), "q1_crossings.mod_vs_tv.E")

# T71 Q2 bootstrap
q2r = pd.read_csv(REPO / "q2 yazeli/q2_analysis/q2_ranking.csv")
tvm = q2r[(q2r.threshold == 0.5) & (q2r.comparison == "tv-mod")].iloc[0]
rec("T71", "0.734678; 26.42; -77.835; 139.435",
    f"{float(tvm.probability_left_greater):.6f}; {float(tvm.median_difference_m):.2f}; {float(tvm.ci_low_m):.3f}; {float(tvm.ci_high_m):.3f}",
    close(tvm.probability_left_greater, 0.734678) and close(tvm.median_difference_m, 26.42)
    and close(tvm.ci_low_m, -77.835) and close(tvm.ci_high_m, 139.435), "q2_ranking.tv-mod@0.5")

# T72/T73 playback
pl = pd.read_csv(X / "q1_playback_link.csv").set_index("stimulus")
rec("T72", "0; 0.0833; 0.2424; 0.1897",
    "; ".join(f"{float(pl.loc[s,'approach_rate']):.4f}" for s in ["control", "flat", "mod", "tv"]),
    all(close(pl.loc[s, "approach_rate"], v, 1e-4) for s, v in [("control", 0.0), ("flat", 0.0833), ("mod", 0.2424), ("tv", 0.1897)]),
    "q1_playback_link.approach_rate")
rec("T73", "0.1295; 0.6042; 0.6364; 0.6897",
    "; ".join(f"{float(pl.loc[s,'any_response_rate']):.4f}" for s in ["control", "flat", "mod", "tv"]),
    all(close(pl.loc[s, "any_response_rate"], v, 1e-4) for s, v in [("control", 0.1295), ("flat", 0.6042), ("mod", 0.6364), ("tv", 0.6897)]),
    "q1_playback_link.any_response_rate")

# T74/T75/T76 audio
pa = pd.read_csv(AU / "pulse_rate_estimates.csv").set_index("call_type")
rec("T74", "27.7249; 28.3580; -2.233%",
    f"{float(pa.loc['modulated','consensus_hz']):.4f}; {float(pa.loc['modulated','data01_pr_median_hz']):.4f}; {float(pa.loc['modulated','diff_pct']):.3f}%",
    close(pa.loc["modulated", "consensus_hz"], 27.7249) and close(pa.loc["modulated", "data01_pr_median_hz"], 28.3580)
    and close(pa.loc["modulated", "diff_pct"], -2.233, 1e-4), "pulse_rate_estimates.modulated")
rec("T75", "35.8209; 31.0720; +15.284%",
    f"{float(pa.loc['two-voice','consensus_hz']):.4f}; {float(pa.loc['two-voice','data01_pr_median_hz']):.4f}; {float(pa.loc['two-voice','diff_pct']):.3f}%",
    close(pa.loc["two-voice", "consensus_hz"], 35.8209) and close(pa.loc["two-voice", "data01_pr_median_hz"], 31.0720)
    and close(pa.loc["two-voice", "diff_pct"], 15.284, 1e-4), "pulse_rate_estimates.two-voice")
rec("T76", "25.0708; 22.8884; 30.4569; 0.5796",
    f"{float(pa.loc['flat','ac_hz']):.4f}; {float(pa.loc['flat','welch_hz']):.4f}; {float(pa.loc['flat','peak_count_hz']):.4f}; {float(pa.loc['flat','interval_cv']):.4f}",
    close(pa.loc["flat", "ac_hz"], 25.0708) and close(pa.loc["flat", "welch_hz"], 22.8884)
    and close(pa.loc["flat", "peak_count_hz"], 30.4569) and close(pa.loc["flat", "interval_cv"], 0.5796, 1e-4),
    "pulse_rate_estimates.flat")
rec("T77", "4.8978e-05", f"{float(pd.read_csv(X/'validation.csv').iloc[0].max_abs_diff):.6e}",
    close(pd.read_csv(X / "validation.csv").iloc[0].max_abs_diff, 4.8978e-5, 1e-4),
    "validation.max_abs_diff F(d)")

out = pd.DataFrame(rows)
OUT.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT, index=False)
print(out.to_string())
print(f"\n{len(out)} checks, {sum(out.match=='FAIL')} FAIL")
print(f"[write] {OUT}")
