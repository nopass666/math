"""Independent recomputation for EX1 verification (sub-agent V).

Reads ONLY the raw Data01 CSV and the Q2/Q3/Q4 source tables.  Does not import
or reuse any code from ex1_work/analysis/.  Writes ex1_work/verify/recompute.csv.

Run:
  C:/ProgramData/Anaconda3/python.exe -I ex1_work/verify/scripts/recompute.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
DATA = REPO / "2026APMCM_C_Q1Q3/data/raw/Data01_AfricanPenguins_seasurface_calls_acoustics.csv"
Q2_PARAMS = REPO / "q2 yazeli/q2_analysis/q2_selected_parameters.csv"
Q3_PRESP = REPO / "2026APMCM_C_Q1Q3/data_derived/q3_presp.csv"
Q4_INDEX = REPO / "2026APMCM_C_Q1Q3/data_derived/q4_index.csv"
Q4_RADIUS = REPO / "2026APMCM_C_Q1Q3/data_derived/q4_radius.csv"
OUT = REPO / "ex1_work/verify/independent_raw.csv"


def main() -> int:
    df = pd.read_csv(DATA)
    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True)
    df["has_F02"] = df["F02"].notna().astype(int)
    df["has_pulse"] = df["PulseRate"].notna().astype(int)
    y = df["CallType"].to_numpy()
    rows = []

    def add(key, metric, value, unit="", note=""):
        rows.append({"key": key, "metric": metric, "value": value,
                     "unit": unit, "note": note})

    # ---------------------------------------------------------------- counts
    add("N", "n_rows", len(df))
    for t in ["flat", "mod", "tv"]:
        add("N", f"n_{t}", int((y == t).sum()))
    add("F02", "n_missing_total", int(df["F02"].isna().sum()))
    add("F02", "n_missing_flat", int(df.loc[df.CallType == "flat", "F02"].isna().sum()))
    add("F02", "n_missing_mod", int(df.loc[df.CallType == "mod", "F02"].isna().sum()))
    add("F02", "n_present_tv", int(df.loc[df.CallType == "tv", "F02"].notna().sum()))
    add("PulseRate", "n_missing_total", int(df["PulseRate"].isna().sum()))
    add("PulseRate", "n_present_flat", int(df.loc[df.CallType == "flat", "PulseRate"].notna().sum()))
    add("PulseRate", "n_present_mod", int(df.loc[df.CallType == "mod", "PulseRate"].notna().sum()))
    add("PulseRate", "n_present_tv", int(df.loc[df.CallType == "tv", "PulseRate"].notna().sum()))
    add("dates", "n_unique_dates", int(df["Date"].nunique()))
    add("location", "n_FalseBay", int((df.Location == "FalseBay").sum()))
    add("location", "n_Seapoint", int((df.Location == "Seapoint").sum()))
    add("dates", "max_share_date_pct", float(df["Date"].value_counts(normalize=True).max() * 100))

    # ---------------------------------------------------------- two-question
    rule = np.where(df["has_F02"] == 1, "tv",
                    np.where(df["has_pulse"] == 1, "mod", "flat"))
    add("rule", "acc_pct", float(np.mean(rule == y) * 100))
    add("rule", "n_correct", int(np.sum(rule == y)))
    for p in ["flat", "mod", "tv"]:
        for t in ["flat", "mod", "tv"]:
            add("rule_confusion", f"pred_{p}_true_{t}",
                int(np.sum((rule == p) & (y == t))))
    # per-class recall
    for t in ["flat", "mod", "tv"]:
        add("rule", f"recall_{t}", float(np.mean(rule[y == t] == t)))
    # agreement with S2 logreg LOOCV
    X1 = df[["Duration", "F01", "Fpeak", "Q25", "Q50", "Q75"]].to_numpy(float)
    X2 = np.column_stack([X1, df[["has_F02", "has_pulse"]].to_numpy(float)])
    loo = LeaveOneOut()

    def loocv_acc(X, model_factory):
        pred = np.empty(len(y), dtype=object)
        for tr, te in loo.split(X):
            pipe = Pipeline([("sc", StandardScaler()), ("m", model_factory())])
            pipe.fit(X[tr], y[tr])
            pred[te[0]] = pipe.predict(X[te])[0]
        return pred

    pred_s2_lr = loocv_acc(X2, lambda: LogisticRegression(max_iter=5000, random_state=0))
    add("logreg_S2", "acc_pct", float(np.mean(pred_s2_lr == y) * 100))
    add("logreg_S2", "n_correct", int(np.sum(pred_s2_lr == y)))
    add("rule", "agreement_with_logreg_S2", int(np.sum(rule == pred_s2_lr)))
    add("logreg_S1", "acc_pct",
        float(np.mean(loocv_acc(X1, lambda: LogisticRegression(max_iter=5000, random_state=0)) == y) * 100))

    # OOF probabilities and Brier (own implementation)
    proba = np.zeros((len(y), 3))
    for tr, te in loo.split(X2):
        pipe = Pipeline([("sc", StandardScaler()),
                         ("m", LogisticRegression(max_iter=5000, random_state=0))])
        pipe.fit(X2[tr], y[tr])
        proba[te[0]] = pipe.predict_proba(X2[te])[0]
    classes = np.array(sorted(set(y)))
    Y = np.eye(3)[np.array([list(classes).index(v) for v in y])]
    add("calibration", "brier_multiclass", float(np.mean(np.sum((proba - Y) ** 2, axis=1))))
    priors3 = np.array([np.mean(y == c) for c in classes])
    prior_proba = np.tile(priors3, (len(y), 1))
    brier_prior = float(np.mean(np.sum((prior_proba - Y) ** 2, axis=1)))
    add("calibration", "brier_prior", brier_prior)
    add("calibration", "brier_skill", 1 - float(np.mean(np.sum((proba - Y) ** 2, axis=1))) / brier_prior)
    add("calibration", "log_loss",
        float(-np.mean(np.log(proba[np.arange(len(y)), [list(classes).index(v) for v in y]]))))

    # rule bootstrap CI (percentile, 2000 draws, seed 0)
    rng = np.random.default_rng(0)
    correct = (rule == y).astype(float)
    bs = rng.integers(0, len(correct), size=(2000, len(correct)))
    boot = np.array([correct[b].mean() for b in bs])
    add("rule", "ci_low", float(np.quantile(boot, 0.025)))
    add("rule", "ci_high", float(np.quantile(boot, 0.975)))
    add("rule", "balanced_acc", float(np.mean([np.mean(rule[y == t] == t) for t in ["flat", "mod", "tv"]])))

    # leave-one-date-out CV, same S2 logistic model
    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True)
    pred_logo = np.empty(len(y), dtype=object)
    for d in df["Date"].unique():
        te = (df["Date"] == d).to_numpy()
        tr = ~te
        pipe = Pipeline([("sc", StandardScaler()),
                         ("m", LogisticRegression(max_iter=5000, random_state=0))])
        pipe.fit(X2[tr], y[tr])
        pred_logo[te] = pipe.predict(X2[te])
    add("grouped_cv", "logo_acc_pct", float(np.mean(pred_logo == y) * 100))
    add("grouped_cv", "logo_n_correct", int(np.sum(pred_logo == y)))
    for t in ["flat", "mod", "tv"]:
        add("grouped_cv", f"logo_recall_{t}", float(np.mean(pred_logo[y == t] == t)))

    # ------------------------------------------------------------ baselines
    priors = np.array([(y == t).mean() for t in ["flat", "mod", "tv"]])
    add("baseline", "majority_acc", float(priors.max()))
    add("baseline", "majority_n", int(round(priors.max() * len(y))))
    add("baseline", "prior_expected_acc", float(np.sum(priors ** 2)))
    add("baseline", "balanced_third", 1 / 3)

    # ------------------------------------------------------------- DFA S1/S2
    pred_s1_lda = loocv_acc(X1, LinearDiscriminantAnalysis)
    pred_s2_lda = loocv_acc(X2, LinearDiscriminantAnalysis)
    add("dfa_S1", "acc_pct", float(np.mean(pred_s1_lda == y) * 100))
    add("dfa_S1", "n_correct", int(np.sum(pred_s1_lda == y)))
    add("dfa_S2", "acc_pct", float(np.mean(pred_s2_lda == y) * 100))
    add("dfa_S2", "n_correct", int(np.sum(pred_s2_lda == y)))
    for t in ["flat", "mod", "tv"]:
        add("dfa_S2", f"recall_{t}", float(np.mean(pred_s2_lda[y == t] == t)))
        add("dfa_S1", f"recall_{t}", float(np.mean(pred_s1_lda[y == t] == t)))

    # ----------------------------------------------------------- Wilks lambda
    Xs = (X1 - X1.mean(0)) / X1.std(0, ddof=0)
    n_, p_ = Xs.shape
    k_ = 3
    W = np.zeros((p_, p_))
    B = np.zeros((p_, p_))
    grand = Xs.mean(0)
    for c in range(k_):
        Xc = Xs[y == classes[c]]
        mc = Xc.mean(0)
        W += Xc.T @ Xc - len(Xc) * np.outer(mc, mc)
        d = mc - grand
        B += len(Xc) * np.outer(d, d)
    lam = float(np.linalg.det(W) / np.linalg.det(W + B))
    chi2 = float(-(n_ - 1 - (p_ + k_) / 2) * np.log(lam))
    add("wilks", "lambda_S1", lam)
    add("wilks", "chi2_S1", chi2)
    add("wilks", "p_S1", float(stats.chi2.sf(chi2, p_ * (k_ - 1))))

    # ------------------------------------------------------- Fpeak mixture
    df["low"] = df["Fpeak"] < 500.0
    for t in ["flat", "mod", "tv"]:
        sub = df[df.CallType == t]
        add("fpeak_low", f"n_low_{t}", int(sub["low"].sum()))
        add("fpeak_low", f"pct_low_{t}", float(sub["low"].mean() * 100))
    tab = [[int(((df.CallType == a) & df.low).sum()),
            int(((df.CallType == a) & ~df.low).sum())] for a in ["flat", "mod"]]
    _, p_fm = stats.fisher_exact(tab)
    add("fpeak_low", "fisher_flat_mod_p", float(p_fm))
    tab2 = [[int(((df.CallType == a) & df.low).sum()),
             int(((df.CallType == a) & ~df.low).sum())] for a in ["flat", "tv"]]
    _, p_ft = stats.fisher_exact(tab2)
    add("fpeak_low", "fisher_flat_tv_p", float(p_ft))
    tab3 = [[int(((df.CallType == a) & df.low).sum()),
             int(((df.CallType == a) & ~df.low).sum())] for a in ["mod", "tv"]]
    _, p_mt = stats.fisher_exact(tab3)
    add("fpeak_low", "fisher_mod_tv_p", float(p_mt))
    for t in ["flat", "mod", "tv"]:
        sub = df[df.CallType == t]
        add("fpeak_high", f"median_high_{t}", float(sub.loc[~sub.low, "Fpeak"].median()))
    df["fund"] = (df["Fpeak"] / df["F01"] - 1).abs() <= 0.05
    for t in ["flat", "mod", "tv"]:
        add("fund_peak", f"n_{t}", int(df.loc[df.CallType == t, "fund"].sum()))
    add("fund_peak", "n_total", int(df["fund"].sum()))

    # --------------------------------------------------------- beat analysis
    tv = df[df.CallType == "tv"]
    ratio = tv["F02"] / tv["F01"]
    add("beat", "ratio_min", float(ratio.min()))
    add("beat", "ratio_max", float(ratio.max()))
    add("beat", "ratio_median", float(ratio.median()))
    add("beat", "ratio_mean", float(ratio.mean()))
    both = tv.dropna(subset=["F02", "PulseRate"])
    delta = (both["F02"] - both["F01"]).to_numpy(float)
    pulse = both["PulseRate"].to_numpy(float)
    add("beat", "n_both", len(both))
    rho, p_rho = stats.spearmanr(delta, pulse)
    add("beat", "spearman_rho", float(rho))
    add("beat", "spearman_p_asymptotic", float(p_rho))
    add("beat", "delta_median", float(np.median(delta)))
    add("beat", "pulse_median", float(np.median(pulse)))
    add("beat", "mean_abs_diff", float(np.mean(np.abs(delta - pulse))))
    add("beat", "n_within_5Hz", int(np.sum(np.abs(delta - pulse) <= 5)))
    lr = stats.linregress(pulse, delta)
    add("beat", "ols_slope", float(lr.slope))
    add("beat", "ols_r2", float(lr.rvalue ** 2))
    # own permutation test, own seed
    rng = np.random.default_rng(987654321)
    null = np.empty(10000)
    for i in range(10000):
        null[i] = stats.spearmanr(delta, rng.permutation(pulse)).statistic
    add("beat", "spearman_perm_p_ownseed", float((1 + np.sum(null >= rho)) / 10001))

    # ------------------------------------------ Q2/Q3/Q4 external consistency
    params = {}
    for _, r in pd.read_csv(Q2_PARAMS).iterrows():
        params[r["call_type"]] = json.loads(r["parameters_json"])
    presp = pd.read_csv(Q3_PRESP)
    p_all = presp[presp.context == "all"].set_index(["call_type", "distance_m"])["p_resp"]
    q4 = pd.read_csv(Q4_INDEX)
    q4r = pd.read_csv(Q4_RADIUS)

    def F(t, d):
        p = params[t]
        return p["L"] + (p["U"] - p["L"]) / (1.0 + np.exp(p["k"] * (d - p["d50"])))

    grid = [4, 8, 16, 32, 64, 128, 256]
    e_curves = {}
    for t in ["flat", "mod", "tv"]:
        for d in [64, 128, 256]:
            add("crosswalk_F", f"F{d}_{t}", float(F(t, d)))
            add("crosswalk_P", f"P{d}_{t}", float(p_all.loc[(t, float(d))]))
            add("crosswalk_E", f"E{d}_{t}", float(F(t, d) * p_all.loc[(t, float(d))]))
        # Q4 radius check + own PCHIP
        e = np.array([F(t, d) * p_all.loc[(t, float(d))] for d in grid])
        e_curves[t] = e
        f_int = PchipInterpolator(grid, e)
        root = brentq(lambda x: f_int(x) - 0.5, 4.0, 256.0)
        add("radius_E05", t, float(root))
        add("radius_E05_q4", t,
            float(q4r.loc[q4r.call_type == t, "radius_m"].iloc[0]))
        # F=0.5 fidelity-only distance (compare Q2 distance table)
        add("F_eq_05_dist", t, float(brentq(lambda x: F(t, x) - 0.5, 1.0, 5000.0)))
        # q4 index agreement
        sub = q4[q4.call_type == t].set_index("distance_m")
        for d in [64, 128, 256]:
            add("q4_index_vs_own", f"E{d}_{t}",
                float(sub.loc[float(d), "index"] - F(t, d) * p_all.loc[(t, float(d))]))
            add("q4_index_vs_own", f"F{d}_{t}",
                float(sub.loc[float(d), "fidelity"] - F(t, d)))

    # E curve crossing mod vs tv (own PCHIP, fine grid + Brent)
    em = PchipInterpolator(grid, e_curves["mod"])
    etv = PchipInterpolator(grid, e_curves["tv"])
    xs = np.linspace(4.0, 256.0, 5001)
    diff = em(xs) - etv(xs)
    roots = []
    for i in range(len(xs) - 1):
        if diff[i] * diff[i + 1] < 0:
            roots.append(float(brentq(lambda x: em(x) - etv(x), xs[i], xs[i + 1])))
    add("crosswalk_crossing", "E_mod_vs_tv", roots[0] if roots else float("nan"))
    for d in [4, 8, 16, 32]:
        add("crosswalk_Egrid", f"E{d}_mod", float(e_curves["mod"][grid.index(d)]))
        add("crosswalk_Egrid", f"E{d}_tv", float(e_curves["tv"][grid.index(d)]))
        add("crosswalk_Egrid", f"E{d}_flat", float(e_curves["flat"][grid.index(d)]))

    out = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(out.to_string(max_rows=300))
    print(f"\n[write] {OUT} ({len(out)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
