"""Independent-ish consistency checks on the Q1 analysis deliverables.

Reads only the produced CSVs, the raw data and the committed benchmark row;
does not re-fit any model except recomputing the Brier score from the saved
out-of-fold probabilities.  Exit code 0 means every check passed.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd

import q1_common as c

A = c.ANALYSIS_DIR
FAIL = []


def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {name}" + (f"  ({detail})" if detail else ""))
    if not condition:
        FAIL.append(name)


def main() -> int:
    df = c.load_data()
    y = df["CallType"].to_numpy()
    oof = pd.read_csv(A / "q1_oof_predictions.csv")
    check("OOF rows", len(oof) == 108)
    check("OOF class counts",
          oof["true_type"].value_counts().to_dict()
          == {"flat": 44, "mod": 40, "tv": 24})
    probs = oof[["p_flat", "p_mod", "p_tv"]].to_numpy()
    check("OOF probabilities sum to 1",
          np.max(np.abs(probs.sum(axis=1) - 1)) < 1e-6,
          f"max dev {np.max(np.abs(probs.sum(axis=1)-1)):.2e}")
    pred_arg = np.array(c.CLASSES)[probs.argmax(axis=1)]
    check("OOF pred_type = argmax probability",
          np.all(pred_arg == oof["pred_type"].to_numpy()))
    check("OOF correct flag",
          np.all((oof["pred_type"] == oof["true_type"]).astype(int)
                 == oof["correct"].to_numpy()))

    # rule from the raw structural flags must equal the OOF logreg prediction
    rule = np.where(df["has_F02"].to_numpy() == 1, "tv",
                    np.where(df["has_pulse"].to_numpy() == 1, "mod", "flat"))
    check("rule predictions = OOF logreg predictions",
          np.all(rule == oof["pred_type"].to_numpy()),
          f"{int(np.sum(rule == oof['pred_type'].to_numpy()))}/108")
    check("rule accuracy = 102/108",
          np.mean(rule == y) == 102 / 108)
    rulecsv = pd.read_csv(A / "q1_rule.csv")
    conf = rulecsv[rulecsv["section"] == "confusion"]
    check("rule confusion matrix sums to 108",
          int(conf["value"].sum()) == 108, str(int(conf["value"].sum())))

    # DFA against the committed benchmark
    dfa = pd.read_csv(A / "q1_dfa.csv").set_index("model")
    bench = pd.read_csv(c.REPO_ROOT / "2026APMCM_C_Q1Q3" / "data_derived"
                        / "q1_clf_bench_v2.csv")
    lda_s1 = bench[(bench.model == "lda") &
                   (bench.feature_set == "S1_continuous")].iloc[0]["accuracy"]
    lda_s2 = bench[(bench.model == "lda") &
                   (bench.feature_set == "S2_plus_flags")].iloc[0]["accuracy"]
    check("DFA std S1 accuracy = committed LDA/S1",
          abs(dfa.loc["dfa_std_S1", "accuracy"] - lda_s1) < 1e-6,
          f"{dfa.loc['dfa_std_S1','accuracy']} vs {lda_s1}")
    check("DFA std S2 accuracy = committed LDA/S2",
          abs(dfa.loc["dfa_std_S2", "accuracy"] - lda_s2) < 1e-6,
          f"{dfa.loc['dfa_std_S2','accuracy']} vs {lda_s2}")
    for m in dfa.index:
        r = dfa.loc[m]
        csum = (r["cm_pred_flat_true_flat"] + r["cm_pred_flat_true_mod"]
                + r["cm_pred_flat_true_tv"] + r["cm_pred_mod_true_flat"]
                + r["cm_pred_mod_true_mod"] + r["cm_pred_mod_true_tv"]
                + r["cm_pred_tv_true_flat"] + r["cm_pred_tv_true_mod"]
                + r["cm_pred_tv_true_tv"])
        check(f"{m} confusion sums to 108", int(csum) == 108, str(int(csum)))
        check(f"{m} has 1000 permutations", int(r["n_perm"]) == 1000)
    check("DFA std S2 Wilks lambda = 0 (singular)",
          dfa.loc["dfa_std_S2", "wilks_lambda"] == 0)

    # baselines
    base = pd.read_csv(A / "q1_baselines.csv")
    maj = base[base.comparison == "reference_level"].set_index("reference")
    check("majority baseline 44/108",
          abs(float(maj.loc["majority class (flat)", "reference_accuracy"])
              - 44 / 108) < 1e-6)
    check("prior-expected baseline (44^2+40^2+24^2)/108^2",
          abs(float(maj.loc["prior-expected sum p_i^2", "reference_accuracy"])
              - (44**2 + 40**2 + 24**2) / 108**2) < 1e-6)

    # Fpeak mixture
    fm = pd.read_csv(A / "q1_fpeak_mixture.csv")
    low = fm[fm.section == "summary"].set_index("call_type")["n_low"].to_dict()
    check("low-Fpeak counts 4/15/9",
          low == {"flat": 4, "mod": 15, "tv": 9}, str(low))
    fund = fm[fm.section == "summary"].set_index("call_type")["n_fund_peak"].to_dict()
    check("fundamental-peak counts 2/14/5",
          fund == {"flat": 2, "mod": 14, "tv": 5}, str(fund))
    percall = pd.read_csv(A / "q1_fpeak_per_call.csv")
    check("per-call Fpeak table has 108 rows", len(percall) == 108)
    check("per-call low-mode sum = 28", int(percall["low_fpeak_lt500"].sum()) == 28)
    check("per-call fundamental-peak sum = 21",
          int(percall["fundamental_peak_5pct"].sum()) == 21)
    ratio_calc = percall["Fpeak_Hz"] / percall["F01_Hz"]
    check("per-call ratio recomputes",
          np.max(np.abs(ratio_calc - percall["Fpeak_over_F01"])) < 1e-6)

    # beat
    beat = pd.read_csv(A / "q1_beat.csv")

    def bv(sec, ana):
        r = beat[(beat.section == sec) & (beat.analysis == ana)].iloc[0]
        return float(r["value"])

    check("F02/F01 range never reaches 2",
          bv("ratio", "F02/F01_max") < 1.5,
          f"max {bv('ratio','F02/F01_max'):.4f}")
    check("Delta median 29.5", abs(bv("delta", "F02-F01_median") - 29.5) < 1e-9)
    check("PulseRate median 31.072",
          abs(bv("pulse", "PulseRate_median") - 31.072) < 1e-9)
    check("Spearman rho 0.47196",
          abs(bv("association", "spearman_rho") - 0.47196115895080504) < 1e-9)

    # descriptive structural cells
    desc = pd.read_csv(A / "q1_descriptive_extended.csv", dtype=str)
    for m, t in [("F02", "flat"), ("F02", "mod"), ("PulseRate", "flat")]:
        r = desc[(desc.measure == m) & (desc.call_type == t)].iloc[0]
        check(f"{m}/{t} structural cell marked --",
              r["median"] == "--" and r["mean"] == "--",
              f"median={r['median']} mean={r['mean']}")
    check("descriptive has 27 rows", len(desc) == 27)

    # calibration Brier recomputed from OOF
    Y = np.eye(3)[pd.Categorical(oof["true_type"],
                                 categories=c.CLASSES).codes]
    brier = float(np.mean(np.sum((probs - Y) ** 2, axis=1)))
    cal = pd.read_csv(A / "q1_calibration.csv")
    brier_csv = float(cal[(cal.section == "summary") &
                          (cal.metric == "brier_multiclass")]["value"].iloc[0])
    check("calibration Brier matches OOF", abs(brier - brier_csv) < 1e-6,
          f"{brier:.8f} vs {brier_csv:.8f}")

    # grouped CV
    grp = pd.read_csv(A / "q1_grouped_cv.csv")
    logo = grp[grp.scheme == "pooled_leave_one_date_out"].iloc[0]
    loo = grp[grp.scheme == "pooled_loocv"].iloc[0]
    check("LOGO 99/108", int(logo["n_correct"]) == 99)
    check("LOOCV 102/108", int(loo["n_correct"]) == 102)
    check("16 dates reported",
          grp[grp.scheme == "leave_one_date_out"]["held_out"].nunique() == 16)

    # importance flags on top
    imp = pd.read_csv(A / "q1_importance.csv")
    check("has_F02 ranked 1", int(imp[imp.feature == "has_F02"]["rank_overall"].iloc[0]) == 1)
    check("has_pulse ranked 2", int(imp[imp.feature == "has_pulse"]["rank_overall"].iloc[0]) == 2)

    # new t11-t15 deliverables
    pw = pd.read_csv(A / "q1_pairwise_effects.csv")
    check("pairwise effects: 22 rows", len(pw) == 22, str(len(pw)))
    check("pairwise effects: 19 + 3 families",
          pw["family"].value_counts().to_dict()
          == {"continuous_19": 19, "fpeak_high_3": 3})
    check("pairwise effects: every row has raw and BH p",
          pw["p_raw"].notna().all() and pw["p_bh"].notna().all())
    so = pd.read_csv(A / "q1_structural_or.csv")
    check("structural OR: 6 presence tests", len(so) == 6, str(len(so)))
    check("structural OR: CI brackets the corrected OR",
          bool(((so["ci_low"] <= so["odds_ratio_ha"])
                & (so["odds_ratio_ha"] <= so["ci_high"])).all()))
    rc = pd.read_csv(A / "q1_rule_cluster_ci.csv")
    cl = rc[rc.scheme == "date_cluster_bootstrap"].iloc[0]
    check("rule cluster CI contains 94.44%",
          cl["ci_low"] <= 102 / 108 <= cl["ci_high"],
          f"[{cl['ci_low']}, {cl['ci_high']}]")
    inf = pd.read_csv(A / "q1_information.csv")
    h_c = float(inf["H_C_nats"].iloc[0])
    check("information: H(C) = 1.067939",
          abs(h_c - 1.067939) < 1e-6, f"{h_c}")
    check("information: structural flags lead MI",
          set(inf.sort_values("MI_nats", ascending=False)
              .head(2)["feature"]) == {"has_F02", "has_pulse"})

    # figures
    for name in ["F_descriptive.pdf", "F_fpeak_mixture.pdf", "F_beat.pdf",
                 "F_dfa_biplot.pdf", "F_importance.pdf", "F_calibration.pdf"]:
        p = A / "figures" / name
        check(f"figure {name} is a PDF",
              p.exists() and p.read_bytes()[:5] == b"%PDF-")

    print()
    if FAIL:
        print(f"{len(FAIL)} CHECK(S) FAILED: {FAIL}")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
