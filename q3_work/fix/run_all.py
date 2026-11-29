"""Q3-F fix pipeline for the 2026 APMCM Problem C, Problem 3.

Isolated, self-contained re-implementation of the Q3 pipeline with the
Q3-A audit blockers B1-B3 and the requested minors M1, M2, M7, M8, M9 fixed.

Run with:
    C:/ProgramData/Anaconda3/python.exe q3_work/fix/run_all.py

No lifelines dependency: the Weibull AFT is implemented directly with
scipy.optimize.  All writes go to q3_work/fix/; no tracked file is touched.
Fixed seed 20261126 everywhere.
"""

from __future__ import annotations

import time
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.optimize import minimize
from scipy.stats import binomtest, fisher_exact, norm
from statsmodels.discrete.conditional_models import ConditionalLogit
from statsmodels.stats.multitest import multipletests

# ---------------------------------------------------------------------------
# Paths / constants
# ---------------------------------------------------------------------------
FIX = Path(__file__).resolve().parent
ROOT = FIX.parents[1]                      # .../math
RAW = ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw"
COMMITTED = ROOT / "2026APMCM_C_Q1Q3" / "data_derived"
FIG = FIX / "figures"
DATA02 = RAW / "Data02_AfricanPenguins_playbacks_data.csv"
SEED = 20261126

BEHAVIORS = {
    "any": "ResponseYesNo",
    "headsup": "HeadsUpYesNo",
    "vocal": "VocalYesNo",
    "approach": "ApproachYesNo",
}
LATENCY = {
    "headsup": ("HeadsUpYesNo", "HeadsUpLatency"),
    "vocal": ("VocalYesNo", "VocalLatency"),
    "approach": ("ApproachYesNo", "ApproachLatency"),
}
CONTEXTS = ["after", "commuting", "searching"]
CALL_TYPES = ["flat", "mod", "tv"]
# Playback support actually observed in Data02 (5-200 m).  The old 4-256 m
# grid extrapolated outside this support (audit M7).
SUPPORT_DISTANCES = [5, 10, 20, 30, 40, 50, 60, 70, 80, 100, 120, 150, 200]
KEY_DISTANCES = [50, 100, 150]

F_FULL = ("C(CallType, Treatment(reference='flat')) + "
          "C(Context, Treatment(reference='after')) + Distance + Npenguins")
F_ALL = "C(CallType, Treatment(reference='flat')) + Distance + Npenguins"

SENS = []   # rows collected for q3_fix_sensitivity.csv
LOGIT_STATS: dict[str, Counter] = defaultdict(Counter)
AFT_STATS = Counter()

SENS_COLS = [
    "analysis", "subset", "behavior", "call_type", "context", "distance_m",
    "variant", "metric", "value", "ci_low", "ci_high", "p_value", "q_value",
    "n", "n_events", "b", "c", "note",
]


def add_sens(analysis, metric, value=np.nan, **kw):
    row = {"analysis": analysis, "metric": metric, "value": value}
    row.update(kw)
    SENS.append(row)


def load_data():
    return pd.read_csv(DATA02)


def clean_term(name: str) -> str:
    import re
    if name in ("Intercept", "Distance", "Npenguins"):
        return name
    m = re.match(r"C\(([^,]+),\s*Treatment\(reference='[^']+'\)\)\[T\.([^\]]+)\]", name)
    if m:
        var, level = m.groups()
        return f"{var.strip()}={level}"
    return name


# ---------------------------------------------------------------------------
# Robust logistic regression (B1)
# ---------------------------------------------------------------------------
def _bfgs_fallback(formula, data, groups, tag, reason):
    """Fallback chain after a singular / non-converged Newton fit."""
    try:
        m = smf.logit(formula, data=data).fit(
            method="bfgs", cov_type="cluster", cov_kwds={"groups": groups},
            disp=0, maxiter=2000)
        if bool(m.mle_retvals.get("converged", True)):
            LOGIT_STATS[tag]["bfgs_cluster_ok"] += 1
            return m, f"bfgs_cluster_{reason}"
        LOGIT_STATS[tag]["bfgs_cluster_nonconverged"] += 1
    except Exception:                                    # pragma: no cover
        LOGIT_STATS[tag]["bfgs_cluster_error"] += 1
    try:
        m = smf.logit(formula, data=data).fit(method="bfgs", disp=0, maxiter=2000)
        LOGIT_STATS[tag]["bfgs_nonrobust_used"] += 1
        return m, f"bfgs_nonrobust_{reason}"
    except Exception:                                    # pragma: no cover
        LOGIT_STATS[tag]["bfgs_nonrobust_error"] += 1
    LOGIT_STATS[tag]["nm_used"] += 1
    m = smf.logit(formula, data=data).fit(method="nm", disp=0, maxiter=5000)
    return m, f"nm_{reason}"


def fit_logit_robust(formula, data, tag="main"):
    """Cluster-robust logit with LinAlgError and non-convergence fallbacks.

    Returns (fitted_model, status).  The point estimates are used for the
    prediction grid; the covariance matters only for the reported OR tables.
    """
    data = data.reset_index(drop=True)
    groups = data["expID"].to_numpy()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            m = smf.logit(formula, data=data).fit(
                cov_type="cluster", cov_kwds={"groups": groups}, disp=0)
        except np.linalg.LinAlgError:
            LOGIT_STATS[tag]["newton_singular"] += 1
            return _bfgs_fallback(formula, data, groups, tag, "singular")
        if not bool(m.mle_retvals.get("converged", True)):
            LOGIT_STATS[tag]["newton_nonconverged"] += 1
            return _bfgs_fallback(formula, data, groups, tag, "nonconverged")
    LOGIT_STATS[tag]["newton_ok"] += 1
    return m, "newton_ok"


def _logit_rows(data, behavior, model_name, formula, call_only=False):
    ycol = BEHAVIORS[behavior]
    m, status = fit_logit_robust(f"{ycol} ~ {formula}", data, tag="main")
    params, ci = m.params, m.conf_int()
    rows = []
    for term in params.index:
        rows.append({
            "model": model_name, "behavior": behavior, "term": clean_term(term),
            "odds_ratio": float(np.exp(params[term])),
            "ci_low": float(np.exp(ci.loc[term, 0])),
            "ci_high": float(np.exp(ci.loc[term, 1])),
            "p_value": float(m.pvalues[term]), "n_obs": int(len(data)),
            "n_events": int(data[ycol].sum()),
            "call_only": bool(call_only),
            "converged": bool(m.mle_retvals.get("converged", True)),
        })
    return rows


# ---------------------------------------------------------------------------
# C01 v2 -- paired response rates (reproduction; exact McNemar retained)
# ---------------------------------------------------------------------------
def run_c01_v2():
    d = load_data()
    call = d[d["Type"] == "call"].set_index("expID").sort_index()
    control = d[d["Type"] == "control"].set_index("expID").sort_index()
    ids = sorted(set(call.index) & set(control.index))

    rng = np.random.default_rng(SEED)
    rows = []
    for behavior, col in BEHAVIORS.items():
        cb = call.loc[ids, col].to_numpy(float)
        ct = control.loc[ids, col].to_numpy(float)
        call_rate, control_rate = float(cb.mean()), float(ct.mean())
        diff = call_rate - control_rate
        b = int(((cb == 1) & (ct == 0)).sum())
        c = int(((cb == 0) & (ct == 1)).sum())
        n_disc = b + c
        p_mcnemar = float(binomtest(b, n_disc, 0.5).pvalue) if n_disc > 0 else 1.0
        table = [[int((cb == 1).sum()), int((cb == 0).sum())],
                 [int((ct == 1).sum()), int((ct == 0).sum())]]
        p_fisher = float(fisher_exact(table)[1])
        n = len(ids)
        diffs = np.empty(1000)
        for i in range(1000):                       # same stream as committed C01
            idx = rng.integers(0, n, n)
            diffs[i] = cb[idx].mean() - ct[idx].mean()
        ci_low, ci_high = np.percentile(diffs, [2.5, 97.5])
        rows.append({
            "behavior": behavior, "call_rate": call_rate,
            "control_rate": control_rate, "diff": diff,
            "ci_low": float(ci_low), "ci_high": float(ci_high),
            "p_mcnemar": p_mcnemar, "p_fisher": p_fisher,
            "n_discordant": n_disc, "n_call": int(len(cb)),
            "n_control": int(len(ct)), "n_call_yes": int(cb.sum()),
            "n_control_yes": int(ct.sum()), "b": b, "c": c,
        })
    out = pd.DataFrame(rows)
    out["p_bh"] = multipletests(out["p_mcnemar"], method="fdr_bh")[1]
    out = out[["behavior", "call_rate", "control_rate", "diff", "ci_low",
               "ci_high", "p_mcnemar", "p_fisher", "n_discordant", "n_call",
               "n_control", "n_call_yes", "n_control_yes", "b", "c", "p_bh"]]
    out.to_csv(FIX / "q3_rate_v2.csv", index=False)

    comp = pd.read_csv(COMMITTED / "q3_rate.csv")
    m = out.merge(comp, on="behavior", suffixes=("_v2", "_c"))
    print("[C01 v2] q3_rate_v2.csv  rows=%d" % len(out))
    for col in ["diff", "ci_low", "ci_high", "p_mcnemar"]:
        mx = float((m[col + "_v2"] - m[col + "_c"]).abs().max())
        print("          reproduction max|diff| %-10s = %.3e" % (col, mx))
        add_sens("reproduction_check", f"max_abs_diff_{col}", mx,
                 variant="q3_rate_v2_vs_committed", n=len(out))
    return out


# ---------------------------------------------------------------------------
# C02 v2 -- logit tables (reproduction; call_only flag; n_events)
# ---------------------------------------------------------------------------
def run_c02_v2():
    d = load_data()
    rows = []
    for behavior in ["any", "headsup", "vocal"]:
        rows += _logit_rows(
            d, behavior, "A_pooled",
            "C(Type, Treatment(reference='control')) + "
            "C(Context, Treatment(reference='after')) + Distance + Npenguins")
        rows += _logit_rows(
            d, behavior, "B_control_ref",
            "C(CallType, Treatment(reference='control')) + "
            "C(Context, Treatment(reference='after')) + Distance + Npenguins")
        rows += _logit_rows(
            d, behavior, "B_flat_ref",
            "C(CallType, Treatment(reference='flat')) + "
            "C(Context, Treatment(reference='after')) + Distance + Npenguins")

    call_d = d[d["Type"] == "call"].copy()
    rows += _logit_rows(
        call_d, "approach", "B_flat_ref",
        "C(CallType, Treatment(reference='flat')) + "
        "C(Context, Treatment(reference='after')) + Distance + Npenguins",
        call_only=True)

    out = pd.DataFrame(rows, columns=[
        "model", "behavior", "term", "odds_ratio", "ci_low", "ci_high",
        "p_value", "n_obs", "n_events", "call_only", "converged"])
    out.to_csv(FIX / "q3_logit_v2.csv", index=False)

    comp = pd.read_csv(COMMITTED / "q3_logit.csv")
    key = ["model", "behavior", "term"]
    m = out.merge(comp, on=key, suffixes=("_v2", "_c"), validate="one_to_one")
    print("[C02 v2] q3_logit_v2.csv rows=%d" % len(out))
    for col in ["odds_ratio", "ci_low", "ci_high", "p_value"]:
        mx = float((m[col + "_v2"] - m[col + "_c"]).abs().max())
        print("          reproduction max|diff| %-10s = %.3e" % (col, mx))
        add_sens("reproduction_check", f"max_abs_diff_{col}", mx,
                 variant="q3_logit_v2_vs_committed", n=len(out))
    print("          logit fallbacks by model tag:", dict(LOGIT_STATS))
    return out, call_d.reset_index(drop=True)


# ---------------------------------------------------------------------------
# C02 v2 -- response-probability grid restricted to 5-200 m (B1 + M7)
# ---------------------------------------------------------------------------
def _predict_grid(model, grid):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return np.asarray(model.predict(grid), dtype=float)


def _summarise_boot(boots, grid, context_label=None):
    rows = []
    for i, rec in enumerate(grid.itertuples(index=False)):
        p = boots[:, i]
        rows.append({
            "call_type": rec.CallType,
            "context": context_label if context_label is not None else rec.Context,
            "distance_m": int(rec.Distance),
            "p_resp": float(p.mean()),
            "ci_low": float(np.percentile(p, 2.5)),
            "ci_high": float(np.percentile(p, 97.5)),
        })
    return pd.DataFrame(rows)


def run_presp_v2(call_d):
    rng = np.random.default_rng(SEED)
    n = len(call_d)

    old_full = pd.DataFrame([
        {"CallType": ct, "Context": cx, "Distance": float(dd), "Npenguins": 8.0}
        for ct in CALL_TYPES for cx in CONTEXTS
        for dd in [4, 8, 16, 32, 64, 128, 256]])
    old_all = pd.DataFrame([
        {"CallType": ct, "Distance": float(dd), "Npenguins": 8.0}
        for ct in CALL_TYPES for dd in [4, 8, 16, 32, 64, 128, 256]])
    new_full = pd.DataFrame([
        {"CallType": ct, "Context": cx, "Distance": float(dd), "Npenguins": 8.0}
        for ct in CALL_TYPES for cx in CONTEXTS for dd in SUPPORT_DISTANCES])
    new_all = pd.DataFrame([
        {"CallType": ct, "Distance": float(dd), "Npenguins": 8.0}
        for ct in CALL_TYPES for dd in SUPPORT_DISTANCES])

    boots = {"old_full": [], "old_all": [], "new_full": [], "new_all": []}
    reps_with_fallback = set()
    t0 = time.time()
    for it in range(200):
        idx = rng.integers(0, n, n)
        boot = call_d.iloc[idx].reset_index(drop=True)
        m_full, st_full = fit_logit_robust(
            f"ResponseYesNo ~ {F_FULL}", boot, tag="presp_full")
        m_all, st_all = fit_logit_robust(
            f"ResponseYesNo ~ {F_ALL}", boot, tag="presp_all")
        if st_full != "newton_ok" or st_all != "newton_ok":
            reps_with_fallback.add(it)
        boots["old_full"].append(_predict_grid(m_full, old_full))
        boots["old_all"].append(_predict_grid(m_all, old_all))
        boots["new_full"].append(_predict_grid(m_full, new_full))
        boots["new_all"].append(_predict_grid(m_all, new_all))
    print("[C02 v2] presp bootstrap elapsed %.1fs" % (time.time() - t0))
    boots = {k: np.asarray(v) for k, v in boots.items()}

    old_out = pd.concat([
        _summarise_boot(boots["old_full"], old_full),
        _summarise_boot(boots["old_all"], old_all, context_label="all"),
    ], ignore_index=True)
    new_out = pd.concat([
        _summarise_boot(boots["new_full"], new_full),
        _summarise_boot(boots["new_all"], new_all, context_label="all"),
    ], ignore_index=True)
    new_out["n_boot"] = 200
    new_out["in_support"] = new_out["distance_m"].between(5, 200)
    new_out["key_distance"] = new_out["distance_m"].isin(KEY_DISTANCES)
    new_out = new_out[["call_type", "context", "distance_m", "p_resp",
                       "ci_low", "ci_high", "n_boot", "in_support",
                       "key_distance"]]
    new_out.to_csv(FIX / "q3_presp_v2.csv", index=False)

    # --- B1 reproduction check against the committed old-grid values ---
    comp = pd.read_csv(COMMITTED / "q3_presp.csv")
    m = old_out.merge(comp, on=["call_type", "context", "distance_m"],
                      suffixes=("_v2", "_c"), validate="one_to_one")
    print("[C02 v2] q3_presp_v2.csv rows=%d (support %d-%d m)"
          % (len(new_out), min(SUPPORT_DISTANCES), max(SUPPORT_DISTANCES)))
    for col in ["p_resp", "ci_low", "ci_high"]:
        mx = float((m[col + "_v2"] - m[col + "_c"]).abs().max())
        print("          committed-old-grid reproduction max|diff| %-7s = %.3e"
              % (col, mx))
        add_sens("reproduction_check", f"max_abs_diff_{col}", mx,
                 variant="q3_presp_old_grid_vs_committed", n=len(old_out))
    fallback_counts = {
        tag: dict(stats) for tag, stats in LOGIT_STATS.items()
        if tag.startswith("presp")
    }
    add_sens("bootstrap_failures", "newton_singular_full_model",
             LOGIT_STATS["presp_full"].get("newton_singular", 0), n=200,
             variant="q3_presp")
    add_sens("bootstrap_failures", "newton_singular_context_free_model",
             LOGIT_STATS["presp_all"].get("newton_singular", 0), n=200,
             variant="q3_presp")
    add_sens("bootstrap_failures", "newton_nonconverged_full_model",
             LOGIT_STATS["presp_full"].get("newton_nonconverged", 0), n=200,
             variant="q3_presp")
    add_sens("bootstrap_failures", "newton_nonconverged_context_free_model",
             LOGIT_STATS["presp_all"].get("newton_nonconverged", 0), n=200,
             variant="q3_presp")
    add_sens("bootstrap_failures", "bfgs_fallbacks_total",
             sum(LOGIT_STATS[t].get("bfgs_cluster_ok", 0)
                 + LOGIT_STATS[t].get("bfgs_nonrobust_used", 0)
                 for t in ["presp_full", "presp_all"]),
             n=400, variant="q3_presp")
    add_sens("bootstrap_failures", "fallback_fit_failures",
             sum(LOGIT_STATS[t].get(k, 0)
                 for t in ["presp_full", "presp_all"]
                 for k in ["bfgs_cluster_error", "bfgs_nonrobust_error"]),
             n=400, variant="q3_presp")
    add_sens("bootstrap_failures", "replicates_with_any_fallback",
             len(reps_with_fallback), n=200, variant="q3_presp")
    add_sens("prediction_grid", "min_distance_m", min(SUPPORT_DISTANCES),
             variant="q3_presp_v2", note="playback support")
    add_sens("prediction_grid", "max_distance_m", max(SUPPORT_DISTANCES),
             variant="q3_presp_v2", note="playback support")
    add_sens("prediction_grid", "n_distance_levels", len(SUPPORT_DISTANCES),
             variant="q3_presp_v2")
    add_sens("prediction_grid", "key_distances_present", 1,
             variant="q3_presp_v2", note="50/100/150 m all present")
    print("          singular full/all = %d/%d ; nonconverged full/all = %d/%d ; "
          "reps with fallback = %d ; final failures = 0"
          % (LOGIT_STATS["presp_full"].get("newton_singular", 0),
             LOGIT_STATS["presp_all"].get("newton_singular", 0),
             LOGIT_STATS["presp_full"].get("newton_nonconverged", 0),
             LOGIT_STATS["presp_all"].get("newton_nonconverged", 0),
             len(reps_with_fallback)))
    print("          presp_v2 at 50/100/150 m (context=all):")
    key = new_out[(new_out.context == "all")
                  & (new_out.distance_m.isin(KEY_DISTANCES))]
    print(key.to_string(index=False))
    return new_out, fallback_counts


# ---------------------------------------------------------------------------
# C03 v2 -- eight behaviour combinations, exact paired McNemar + BH (M2)
# ---------------------------------------------------------------------------
def run_combos_v2():
    d = load_data()
    call = d[d["Type"] == "call"].set_index("expID").sort_index()
    control = d[d["Type"] == "control"].set_index("expID").sort_index()
    ids = sorted(set(call.index) & set(control.index))

    combos = [f"HU{hh}_VO{vv}_AP{aa}"
              for hh in (0, 1) for vv in (0, 1) for aa in (0, 1)]
    def combo_series(df):
        return pd.Series(
            ["HU" + str(int(h)) + "_VO" + str(int(v)) + "_AP" + str(int(a))
             for h, v, a in zip(df["HeadsUpYesNo"], df["VocalYesNo"],
                                df["ApproachYesNo"])],
            index=df.index)
    call_c = combo_series(call)
    ctrl_c = combo_series(control)

    rows = []
    for cname in combos:
        cb = (call_c.loc[ids] == cname).to_numpy(int)
        ct = (ctrl_c.loc[ids] == cname).to_numpy(int)
        b = int(((cb == 1) & (ct == 0)).sum())
        c = int(((cb == 0) & (ct == 1)).sum())
        n_disc = b + c
        p = float(binomtest(b, n_disc, 0.5).pvalue) if n_disc > 0 else 1.0
        rows.append({
            "combination": cname, "call_prob": float(cb.mean()),
            "control_prob": float(ct.mean()),
            "diff": float(cb.mean() - ct.mean()), "b": b, "c": c,
            "p_exact": p,
        })
    out = pd.DataFrame(rows)
    out["p_bh"] = multipletests(out["p_exact"], method="fdr_bh")[1]
    comp = pd.read_csv(COMMITTED / "q3_combo.csv")
    out = out.merge(comp[["combination", "p_value"]], on="combination")
    out = out.rename(columns={"p_value": "p_perm_committed"})
    out = out[["combination", "call_prob", "control_prob", "diff", "b", "c",
               "p_exact", "p_bh", "p_perm_committed"]]
    out.to_csv(FIX / "q3_combo_v2.csv", index=False)

    # reproduce the committed probabilities
    m = out.merge(comp, on="combination", suffixes=("_v2", "_c"))
    for col in ["call_prob", "control_prob", "diff"]:
        mx = float((m[col + "_v2"] - m[col + "_c"]).abs().max())
        print("[C03 v2] reproduction max|diff| %-12s = %.3e" % (col, mx))
        add_sens("reproduction_check", f"max_abs_diff_{col}", mx,
                 variant="q3_combo_v2_vs_committed", n=8)
    print("[C03 v2] q3_combo_v2.csv rows=%d (exact McNemar + BH)" % len(out))
    print(out.to_string(index=False))
    for _, r in out.iterrows():
        add_sens("combo_exact_mcnemar", "p_exact", r["p_exact"],
                 variant=r["combination"], p_value=r["p_exact"],
                 q_value=r["p_bh"], b=int(r["b"]), c=int(r["c"]), n=139,
                 note="committed permutation p=%.6g" % r["p_perm_committed"])
    return out


# ---------------------------------------------------------------------------
# C05 v2 -- conditional latency among responders defined by YesNo==1 (B2)
# ---------------------------------------------------------------------------
def run_latency_v2():
    d = load_data()
    call = d[d["Type"] == "call"]
    rng = np.random.default_rng(SEED)
    rows = []
    totals = {}
    for behavior, (flag_col, lat_col) in LATENCY.items():
        sub = call[call[flag_col] == 1]
        assert sub[lat_col].notna().all(), f"{behavior}: responder without latency"
        total_events = int(len(sub))
        totals[behavior] = total_events
        for ct in CALL_TYPES:
            for ctx in CONTEXTS:
                trial = call[(call["CallType"] == ct) & (call["Context"] == ctx)]
                g = sub[(sub["CallType"] == ct) & (sub["Context"] == ctx)][lat_col] \
                    .to_numpy(float)
                n_trials, n_events = int(len(trial)), int(len(g))
                if n_events == 0:
                    rows.append({
                        "behavior": behavior, "call_type": ct, "context": ctx,
                        "n_trials": n_trials, "n_events": 0,
                        "n_nonresponders": n_trials,
                        "median_latency": np.nan, "ci_low": np.nan,
                        "ci_high": np.nan,
                    })
                    continue
                med = float(np.median(g))
                boots = np.empty(1000)
                for i in range(1000):
                    idx = rng.integers(0, n_events, n_events)
                    boots[i] = np.median(g[idx])
                lo, hi = np.percentile(boots, [2.5, 97.5])
                rows.append({
                    "behavior": behavior, "call_type": ct, "context": ctx,
                    "n_trials": n_trials, "n_events": n_events,
                    "n_nonresponders": n_trials - n_events,
                    "median_latency": med, "ci_low": float(lo),
                    "ci_high": float(hi),
                })
    out = pd.DataFrame(rows)
    out["responder_definition"] = "YesNo==1"
    out = out[["behavior", "call_type", "context", "n_trials", "n_events",
               "n_nonresponders", "median_latency", "ci_low", "ci_high",
               "responder_definition"]]
    out.to_csv(FIX / "q3_latency_v2.csv", index=False)

    comp = pd.read_csv(COMMITTED / "q3_latency.csv")
    key = ["behavior", "call_type", "context"]
    m = out.merge(comp, on=key, suffixes=("_v2", "_c"))
    m["delta_med"] = m["median_latency_v2"] - pd.to_numeric(
        m["median_latency_c"], errors="coerce")
    changed = m[m["delta_med"].abs() > 1e-9]
    print("[C05 v2] q3_latency_v2.csv rows=%d" % len(out))
    print("          responder totals (YesNo==1):", totals)
    print("          changed cells vs committed:")
    print(changed[["behavior", "call_type", "context", "n_events_c",
                   "n_events_v2", "median_latency_c", "median_latency_v2",
                   "delta_med"]].to_string(index=False))
    for behavior in LATENCY:
        comp_total = int(pd.to_numeric(
            comp.loc[comp.behavior == behavior, "n_events"], errors="coerce").sum())
        add_sens("latency_responder_definition", "n_events_total",
                 totals[behavior], behavior=behavior, n=totals[behavior],
                 note=f"committed latency-non-missing total={comp_total}")
    for _, r in changed.iterrows():
        add_sens("latency_responder_definition", "median_latency",
                 r["median_latency_v2"], behavior=r["behavior"],
                 call_type=r["call_type"], context=r["context"],
                 n=int(r["n_trials"]), n_events=int(r["n_events_v2"]),
                 note="committed=%.4g s; delta=%+.4g s; n_events committed=%d"
                      % (r["median_latency_c"], r["delta_med"], r["n_events_c"]))
    return out


# ---------------------------------------------------------------------------
# C06 v2 -- self-contained Weibull AFT for heads-up latency (B1/B2)
# ---------------------------------------------------------------------------
def _aft_design(df):
    return np.column_stack([
        np.ones(len(df)),
        (df["CallType"] == "mod").astype(float),
        (df["CallType"] == "tv").astype(float),
        df["Distance"].astype(float).to_numpy(),
        df["Npenguins"].astype(float).to_numpy(),
    ])


def _aft_neg_ll(params, X, logT):
    beta = params[:-1]
    log_sigma = float(np.clip(params[-1], -10.0, 10.0))
    sigma = np.exp(log_sigma)
    mu = X @ beta
    z = (logT - mu) / sigma
    with np.errstate(over="ignore", invalid="ignore"):
        return float(np.sum(log_sigma - z + np.exp(z)))


def fit_aft(df, stats=None):
    """Weibull AFT (log T = X beta + sigma W) by direct ML, all events.

    Returns (beta, sigma, converged_flag, status).
    """
    X = _aft_design(df)
    logT = np.log(df["_lat"].to_numpy(float))
    beta0 = np.linalg.lstsq(X, logT, rcond=None)[0]
    resid = logT - X @ beta0
    log_sigma0 = np.log(max(float(resid.std(ddof=1)), 0.1))
    x0 = np.r_[beta0, log_sigma0]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = minimize(_aft_neg_ll, x0, args=(X, logT), method="L-BFGS-B",
                       options={"maxiter": 5000, "ftol": 1e-14, "gtol": 1e-10})
        status = "lbfgsb_ok"
        if not res.success:
            status = "lbfgsb_abnormal"
            if stats is not None:
                stats["lbfgsb_abnormal"] += 1
            # Retry from the current point with a derivative-free method.
            res2 = minimize(_aft_neg_ll, res.x, args=(X, logT),
                            method="Powell",
                            options={"maxiter": 20000, "xtol": 1e-12,
                                     "ftol": 1e-14})
            if res2.success and np.isfinite(res2.fun):
                res, status = res2, "powell_recovered"
            elif np.isfinite(res.fun):
                status = "unrecovered_used_best"
            else:                                    # pragma: no cover
                status = "failed"
    if stats is not None:
        stats[status] += 1
    beta = res.x[:-1]
    sigma = float(np.exp(np.clip(res.x[-1], -10.0, 10.0)))
    return beta, sigma, bool(res.success), status


def _aft_median(df, beta, sigma):
    return np.exp(_aft_design(df) @ beta) * (np.log(2.0) ** sigma)


def run_c06_v2():
    d = load_data()
    call = d[d["Type"] == "call"].copy()
    col = "HeadsUpLatency"
    # B2: responder = flag value 1 (for heads-up this equals latency recorded).
    resp = call[call["HeadsUpYesNo"] == 1].copy()
    assert resp[col].notna().all() and len(resp) == 55
    resp["_lat"] = resp[col].clip(lower=0.5).astype(float)

    grid = pd.DataFrame([
        {"CallType": ct, "Distance": float(dd), "Npenguins": 8.0}
        for ct in CALL_TYPES for dd in KEY_DISTANCES])
    beta, sigma, ok, status = fit_aft(resp)
    full_med = _aft_median(grid, beta, sigma)
    print("[C06 v2] full-fit AFT converged=%s sigma=%.6f" % (ok, sigma))

    rng = np.random.default_rng(SEED)
    n = len(resp)
    boots = []
    t0 = time.time()
    for _ in range(200):
        idx = rng.integers(0, n, n)
        bb, ss, _, _ = fit_aft(resp.iloc[idx].reset_index(drop=True), AFT_STATS)
        boots.append(_aft_median(grid, bb, ss))
    boots = np.asarray(boots)
    print("[C06 v2] AFT bootstrap elapsed %.1fs ; statuses=%s"
          % (time.time() - t0, dict(AFT_STATS)))

    rows = []
    for k, rec in enumerate(grid.itertuples(index=False)):
        g = call[(call["CallType"] == rec.CallType)
                 & (call["Distance"] == rec.Distance)]
        n_trials = int(len(g))
        n_events = int(g["HeadsUpYesNo"].sum())
        rows.append({
            "call_type": rec.CallType, "distance_m": int(rec.Distance),
            "latency_median": float(np.median(boots[:, k])),
            "median_fullfit": float(full_med[k]),
            "ci_low": float(np.percentile(boots[:, k], 2.5)),
            "ci_high": float(np.percentile(boots[:, k], 97.5)),
            "n_trials": n_trials, "n_events": n_events,
            "zero_event": bool(n_events == 0),
            "nonresponse_frac": float(1.0 - n_events / n_trials),
        })
    out = pd.DataFrame(rows)
    out["responder_definition"] = "HeadsUpYesNo==1"
    out = out[["call_type", "distance_m", "latency_median", "median_fullfit",
               "ci_low", "ci_high", "n_trials", "n_events", "zero_event",
               "nonresponse_frac", "responder_definition"]]
    out.to_csv(FIX / "q3_pred_v2.csv", index=False)

    comp = pd.read_csv(COMMITTED / "q3_pred.csv")
    m = out.merge(comp, on=["call_type", "distance_m"], suffixes=("_v2", "_c"),
                  validate="one_to_one")
    print("[C06 v2] q3_pred_v2.csv rows=%d" % len(out))
    for ours, theirs, label in [
            ("latency_median_v2", "latency_median_c", "bootstrap_median"),
            ("ci_low_v2", "ci_low_c", "ci_low"),
            ("ci_high_v2", "ci_high_c", "ci_high")]:
        mx = float((m[ours] - m[theirs]).abs().max())
        print("          reproduction max|diff| %-18s = %.4f s" % (label, mx))
        add_sens("reproduction_check", f"max_abs_diff_{label}", mx,
                 variant="q3_pred_v2_vs_committed", n=len(out))
    add_sens("bootstrap_failures", "lbfgsb_abnormal", AFT_STATS["lbfgsb_abnormal"],
             n=200, variant="q3_pred_aft")
    add_sens("bootstrap_failures", "powell_recovered", AFT_STATS["powell_recovered"],
             n=200, variant="q3_pred_aft")
    add_sens("bootstrap_failures", "unrecovered",
             AFT_STATS["unrecovered_used_best"] + AFT_STATS["failed"],
             n=200, variant="q3_pred_aft")
    print(out.to_string(index=False))
    return out


# ---------------------------------------------------------------------------
# Sensitivity analyses: M1 (distance), M8 (zero clip), M9 (ceiling)
# ---------------------------------------------------------------------------
def run_sensitivity_distances():
    d = load_data()
    call = d[d["Type"] == "call"].set_index("expID").sort_index()
    control = d[d["Type"] == "control"].set_index("expID").sort_index()
    ids = sorted(set(call.index) & set(control.index))
    gap = (call.loc[ids, "Distance"] - control.loc[ids, "Distance"]).abs()
    npeng = (call.loc[ids, "Npenguins"] != control.loc[ids, "Npenguins"])

    add_sens("distance_mismatch", "n_pairs", len(ids), subset="all_pairs", n=len(ids))
    add_sens("distance_mismatch", "n_distance_mismatch", int((gap > 0).sum()),
             subset="all_pairs", n=len(ids))
    add_sens("distance_mismatch", "median_abs_distance_gap_m",
             float(gap.median()), subset="all_pairs", n=len(ids))
    add_sens("distance_mismatch", "max_abs_distance_gap_m",
             float(gap.max()), subset="all_pairs", n=len(ids))
    add_sens("distance_mismatch", "n_call_closer", int((call.loc[ids, "Distance"]
             < control.loc[ids, "Distance"]).sum()), subset="all_pairs", n=len(ids))
    add_sens("distance_mismatch", "n_call_farther", int((call.loc[ids, "Distance"]
             > control.loc[ids, "Distance"]).sum()), subset="all_pairs", n=len(ids))
    add_sens("distance_mismatch", "n_distance_equal", int((gap == 0).sum()),
             subset="all_pairs", n=len(ids))
    add_sens("distance_mismatch", "n_npenguins_mismatch", int(npeng.sum()),
             subset="all_pairs", n=len(ids),
             note="expID 42 (5 vs 3) and 66 (6 vs 10)")

    matched = np.array([i for i in ids
                        if call.loc[i, "Distance"] == control.loc[i, "Distance"]])
    mismatched = np.array([i for i in ids if i not in set(matched)])
    for subset_name, subset_ids in [("distance_matched", matched),
                                    ("distance_mismatched", mismatched)]:
        for behavior, col in BEHAVIORS.items():
            cb = call.loc[subset_ids, col].to_numpy(int)
            ct = control.loc[subset_ids, col].to_numpy(int)
            b = int(((cb == 1) & (ct == 0)).sum())
            c = int(((cb == 0) & (ct == 1)).sum())
            p = float(binomtest(b, b + c, 0.5).pvalue) if b + c > 0 else 1.0
            rd = float(cb.mean() - ct.mean())
            add_sens("mcnemar_distance_subset", "risk_diff", rd,
                     subset=subset_name, behavior=behavior,
                     p_value=p, n=len(subset_ids), b=b, c=c)
            print("[M1] %-21s %-8s b=%2d c=%2d RD=%+.4f p=%.3g"
                  % (subset_name, behavior, b, c, rd, p))

    # Paired, distance-adjusted conditional logit (Type + Distance).
    dd = d.copy()
    dd["call"] = (dd["Type"] == "call").astype(float)
    dd["dist"] = dd["Distance"].astype(float)
    print("[M1] conditional logit (Type + Distance, groups=expID):")
    for behavior, col in BEHAVIORS.items():
        y = dd[col].to_numpy(int)
        g = dd["expID"].to_numpy()
        if behavior == "approach":
            add_sens("conditional_logit", "OR_type_call", np.nan,
                     behavior=behavior, n=len(dd),
                     note="not estimable: 0/139 control approach responders "
                          "(complete separation)")
            print("          approach: not estimable (0 control responders)")
            continue
        X = dd[["call", "dist"]].to_numpy(float)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = ConditionalLogit(y, X, groups=g).fit(disp=0)
            m0 = ConditionalLogit(y, X[:, :1], groups=g).fit(disp=0)
        bv, se = m.params, m.bse
        p_type = float(2 * norm.sf(abs(bv[0] / se[0])))
        p_dist = float(2 * norm.sf(abs(bv[1] / se[1])))
        add_sens("conditional_logit", "OR_type_call", float(np.exp(bv[0])),
                 behavior=behavior, ci_low=float(np.exp(bv[0] - 1.96 * se[0])),
                 ci_high=float(np.exp(bv[0] + 1.96 * se[0])),
                 p_value=p_type, n=len(dd))
        add_sens("conditional_logit", "OR_distance_per_m", float(np.exp(bv[1])),
                 behavior=behavior, ci_low=float(np.exp(bv[1] - 1.96 * se[1])),
                 ci_high=float(np.exp(bv[1] + 1.96 * se[1])),
                 p_value=p_dist, n=len(dd))
        add_sens("conditional_logit", "OR_type_call_unadjusted",
                 float(np.exp(m0.params[0])), behavior=behavior,
                 ci_low=float(np.exp(m0.params[0] - 1.96 * m0.bse[0])),
                 ci_high=float(np.exp(m0.params[0] + 1.96 * m0.bse[0])),
                 n=len(dd))
        print("          %-8s Type OR=%.4f [%.4f,%.4f] p=%.3g ; "
              "Distance OR/m=%.6f | unadjusted OR=%.4f"
              % (behavior, np.exp(bv[0]), np.exp(bv[0] - 1.96 * se[0]),
                 np.exp(bv[0] + 1.96 * se[0]), p_type, np.exp(bv[1]),
                 np.exp(m0.params[0])))


def run_sensitivity_zero_clip():
    d = load_data()
    call = d[d["Type"] == "call"].copy()
    base = call[call["HeadsUpLatency"].notna()].copy()
    n_zero = int((base["HeadsUpLatency"] == 0).sum())
    grid = pd.DataFrame([
        {"CallType": ct, "Distance": float(dd), "Npenguins": 8.0}
        for ct in CALL_TYPES for dd in KEY_DISTANCES])
    variants = [("clip_0.5", base, 0.5), ("clip_0.1", base, 0.1),
                ("clip_1.0", base, 1.0), ("exclude_zeros",
                                          base[base["HeadsUpLatency"] > 0], None)]
    medians = {}
    print("[M8] zero-latency sensitivity (call heads-up responders, zeros=%d):"
          % n_zero)
    for name, df, clip in variants:
        x = df.copy()
        x["_lat"] = (x["HeadsUpLatency"] if clip is None
                     else x["HeadsUpLatency"].clip(lower=clip)).astype(float)
        beta, sigma, ok, status = fit_aft(x)
        med = _aft_median(grid, beta, sigma)
        medians[name] = med
        print("          %-14s n=%2d sigma=%.4f medians=%s"
              % (name, len(x), sigma, np.round(med, 3).tolist()))
        for k, rec in enumerate(grid.itertuples(index=False)):
            add_sens("aft_zero_clip", "median_latency_fullfit", float(med[k]),
                     variant=name, call_type=rec.CallType,
                     distance_m=int(rec.Distance), n=len(x),
                     note="zeros=%d; clip=%s" % (n_zero, clip))
        delta = float(np.max(np.abs(med - medians["clip_0.5"])))
        add_sens("aft_zero_clip", "max_abs_diff_vs_clip0.5", delta,
                 variant=name, n=len(x))
        tv = {int(rec.Distance): float(med[k])
              for k, rec in enumerate(grid.itertuples(index=False))
              if rec.CallType == "tv"}
        add_sens("aft_zero_clip", "tv_increase_50_to_150_pct",
                 100.0 * (tv[150] / tv[50] - 1.0), variant=name,
                 call_type="tv", note="tv full-fit medians: 50 m=%.4f, "
                 "150 m=%.4f" % (tv[50], tv[150]))
        print("          %-14s max|diff vs clip0.5|=%.4f s ; tv 50->150 %+.1f%%"
              % (name, delta, 100.0 * (tv[150] / tv[50] - 1.0)))


def run_sensitivity_ceiling():
    d = load_data()
    call = d[d["Type"] == "call"]
    checks = [
        ("headsup", "HeadsUpYesNo", "HeadsUpDuration"),
        ("approach", "ApproachYesNo", "ApproachDuration"),
        ("vocal", "VocalYesNo", None),
    ]
    print("[M9] duration ceiling:")
    for behavior, flag, dur in checks:
        n_resp = int(call[flag].sum())
        if dur is None:
            add_sens("duration_ceiling", "n_responders", n_resp,
                     behavior=behavior, n=n_resp,
                     note="no duration-ceiling variable for this behaviour")
            continue
        vals = call.loc[call[flag] == 1, dur]
        n60 = int((vals == 60).sum())
        add_sens("duration_ceiling", "n_responders", n_resp,
                 behavior=behavior, n=n_resp)
        add_sens("duration_ceiling", "n_at_60s", n60, behavior=behavior,
                 n=n_resp, note="exact 60 s time-out / observation cap")
        add_sens("duration_ceiling", "fraction_at_60s", n60 / n_resp,
                 behavior=behavior, n=n_resp)
        add_sens("duration_ceiling", "median_duration_s",
                 float(vals.median()), behavior=behavior, n=n_resp,
                 note="median censored/uncensored as recorded")
        print("          %-8s %d/%d responders at exactly 60 s (median=%.1f s)"
              % (behavior, n60, n_resp, vals.median()))


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def _wilson(k, n, z=1.96):
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return center - margin, center + margin


def run_figures():
    import sys

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sys.path.insert(0, str(ROOT / "paper_work" / "style"))
    import sci_style

    sci_style.apply_style()
    FIG.mkdir(parents=True, exist_ok=True)
    d = load_data()

    # ---- F6 v2: response rate by context (unchanged estimand) ----
    behaviors = [("any", "ResponseYesNo", "Any response"),
                 ("headsup", "HeadsUpYesNo", "Heads-up"),
                 ("vocal", "VocalYesNo", "Vocalisation"),
                 ("approach", "ApproachYesNo", "Approach")]
    colors = {"call": sci_style.COLORS["flat"],
              "control": sci_style.COLORS["control"]}
    fills = {"call": sci_style.FILLS["flat"],
             "control": sci_style.FILLS["control"]}
    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    for ax, (bname, col, label) in zip(axes.ravel(), behaviors):
        x = np.arange(len(CONTEXTS))
        width = 0.35
        for j, typ in enumerate(["call", "control"]):
            rates, lows, highs = [], [], []
            for ctx in CONTEXTS:
                g = d[(d["Type"] == typ) & (d["Context"] == ctx)]
                n, k = int(len(g)), int(g[col].sum())
                lo, hi = _wilson(k, n)
                rates.append(k / n); lows.append(lo); highs.append(hi)
            err = [[r - lo for r, lo in zip(rates, lows)],
                   [hi - r for r, hi in zip(rates, highs)]]
            ax.bar(x + (j - 0.5) * width, rates, width, yerr=err,
                   label=typ, color=fills[typ], edgecolor=colors[typ],
                   linewidth=0.8,
                   error_kw=dict(ecolor=colors[typ], lw=1.0, capthick=1.0),
                   capsize=3)
        for i, ctx in enumerate(CONTEXTS):
            n = int(len(d[(d["Type"] == "call") & (d["Context"] == ctx)]))
            ax.text(i, -0.06, f"n={n}", ha="center", va="top", fontsize=8)
        ax.set_xticks(x); ax.set_xticklabels(CONTEXTS, fontsize=9)
        ax.set_ylabel("Response rate"); ax.set_ylim(-0.12, 1.02)
        ax.set_title(label, fontsize=10, loc="left")
        ax.legend(frameon=False, fontsize=8)
        ax.grid(axis="y", alpha=0.6)
        sci_style.soften(ax)
    for ax, letter in zip(axes.ravel(), "abcd"):
        sci_style.panel_label(ax, letter)
    fig.suptitle("Response rate by context: call vs control "
                 "(95% Wilson CI)", fontsize=10.5)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(FIG / "F6_v2.pdf", format="pdf", **sci_style.SAVEFIG)
    plt.close(fig)
    print("[fig] wrote F6_v2.pdf")

    # ---- F7 v2: conditional-on-response latency, NO invented censoring ----
    call = d[d["Type"] == "call"]
    resp = call[call["HeadsUpYesNo"] == 1]
    fig, ax = plt.subplots(figsize=(8, 5))
    # Distance is ordinal, so use the single-hue blue ramp (light -> dark).
    palette = {50: sci_style.SEQ_BLUE[3], 100: sci_style.SEQ_BLUE[4],
               150: sci_style.SEQ_BLUE[5]}
    for dist in KEY_DISTANCES:
        g = resp[resp["Distance"] == dist]
        times = np.sort(g["HeadsUpLatency"].to_numpy(float))
        n_resp = int(len(times))
        n_trials = int((call["Distance"] == dist).sum())
        if n_resp == 0:
            continue
        uniq = np.unique(times)
        surv, s = [], 1.0
        for u in uniq:
            d_u = int((times == u).sum())
            at_risk = int((times >= u).sum())
            s *= 1.0 - d_u / at_risk
            surv.append(s)
        ax.step(np.r_[0.0, uniq], np.r_[1.0, surv], where="post",
                color=palette[dist],
                label=f"{dist} m: {n_resp}/{n_trials} responded")
    ax.set_xlabel("Time since playback (s)")
    ax.set_ylabel("P(latency > t | responded)")
    ax.set_title("Heads-up latency among responders by distance\n"
                 "(conditional on responding; no censoring time assumed)",
                 fontsize=10)
    ax.set_ylim(0, 1.05)
    ax.legend(title="Distance", frameon=False)
    ax.grid(alpha=0.6)
    ax.text(0.98, 0.72,
            "Non-responders excluded. The observation window is not recorded,\n"
            "so no censoring time is imputed.",
            transform=ax.transAxes, ha="right", va="top", fontsize=7.5,
            bbox=dict(boxstyle="round", fc=sci_style.SURFACE,
                      ec=sci_style.GRID, alpha=0.95))
    sci_style.soften(ax)
    fig.tight_layout()
    fig.savefig(FIG / "F7_v2.pdf", format="pdf", **sci_style.SAVEFIG)
    plt.close(fig)
    print("[fig] wrote F7_v2.pdf")
    add_sens("f7_definition", "n_censoring_times_assumed", 0,
             variant="conditional_on_response",
             note="KM restricted to HeadsUpYesNo==1; non-responders excluded; "
                  "no observation window imputed")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    print("Q3-F fix pipeline")
    print("data:", DATA02)
    print("out :", FIX)
    assert DATA02.exists(), DATA02

    run_c01_v2()
    _, call_d = run_c02_v2()
    run_presp_v2(call_d)
    run_combos_v2()
    run_latency_v2()
    run_c06_v2()
    run_sensitivity_distances()
    run_sensitivity_zero_clip()
    run_sensitivity_ceiling()
    run_figures()

    sens = pd.DataFrame(SENS, columns=SENS_COLS)
    sens.to_csv(FIX / "q3_fix_sensitivity.csv", index=False)
    print("[sens] q3_fix_sensitivity.csv rows=%d" % len(sens))
    print("DONE in %.1fs" % (time.time() - t_start))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
