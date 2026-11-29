"""Independent audit of the Q2 behavior-linked layer.

Does not import any code from `q2 yazeli`. Reimplements the logistic fit,
cluster-robust covariance, LOEO CV, model comparison, joint threshold
calculation and a set of identification diagnostics from the raw Data02 and
the committed parameter/threshold CSVs.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import minimize, minimize_scalar

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw" / "Data02_AfricanPenguins_playbacks_data.csv"
OUT = ROOT / "q2 yazeli" / "q2_analysis"
AUD = ROOT / "q2_work" / "audit2"

BEHAVIORS = {"vocal": "VocalYesNo", "head_up": "HeadsUpYesNo", "approach": "ApproachYesNo"}
RIDGE = 1e-5
SCEN = {"q25": 3, "median": 8, "q75": 15}
CRITERIA = (0.30, 0.50, 0.70)
CALLS = ("flat", "mod", "tv")


def sigmoid(z):
    z = np.clip(z, -60.0, 60.0)
    return 1.0 / (1.0 + np.exp(-z))


def loglik(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))


def fit_logit(X, y, ridge=0.0, maxiter=500, tol=1e-10):
    """IRLS with ridge on non-intercept terms (authors' scheme), step halving."""
    n, k = X.shape
    beta = np.zeros(k)
    pen = ridge * np.eye(k)
    pen[0, 0] = 0.0

    def objective(b):
        p = sigmoid(X @ b)
        return -(loglik(y, p) - 0.5 * b @ pen @ b)

    converged = False
    it = 0
    for it in range(1, maxiter + 1):
        p = sigmoid(X @ beta)
        w = np.maximum(p * (1 - p), 1e-9)
        info = X.T @ (w[:, None] * X) + pen + 1e-12 * np.eye(k)
        grad = X.T @ (y - p) - pen @ beta
        try:
            step = np.linalg.solve(info, grad)
        except np.linalg.LinAlgError:
            step = np.linalg.pinv(info) @ grad
        base = objective(beta)
        scale = 1.0
        improved = False
        for _ in range(40):
            cand = beta + scale * step
            if objective(cand) <= base + 1e-15:
                beta = cand
                improved = True
                break
            scale *= 0.5
        if not improved:
            beta = beta + 1e-4 * step
        if np.max(np.abs(scale * step)) < tol:
            converged = True
            break
    p = sigmoid(X @ beta)
    return {
        "beta": beta,
        "p": p,
        "loglik": loglik(y, p),
        "converged": converged,
        "iterations": it,
        "max_abs_beta": float(np.max(np.abs(beta))) if k else 0.0,
    }


def cluster_cov(X, y, beta, groups, ridge=0.0):
    p = sigmoid(X @ beta)
    w = np.maximum(p * (1 - p), 1e-9)
    n, k = X.shape
    pen = ridge * np.eye(k)
    pen[0, 0] = 0.0
    bread = np.linalg.pinv(X.T @ (w[:, None] * X) + pen)
    score = X * (y - p)[:, None]
    frame = pd.DataFrame(score)
    frame["_g"] = np.asarray(groups)
    S = frame.groupby("_g", sort=False)[list(range(k))].sum().to_numpy()
    G = S.shape[0]
    meat = S.T @ S
    corr = G / max(G - 1, 1) * (n - 1) / max(n - k, 1)
    V = corr * bread @ meat @ bread
    return np.sqrt(np.maximum(np.diag(V), 0.0)), V


def auc(y, score):
    y = np.asarray(y, int)
    score = np.asarray(score, float)
    pos = score[y == 1]
    neg = score[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    d = pos[:, None] - neg[None, :]
    return float(np.mean((d > 0) + 0.5 * (d == 0)))


def fidelity(params, distance):
    d = np.asarray(distance, float)
    lo, hi, d50, kk = (float(params[x]) for x in ("L", "U", "d50", "k"))
    return lo + (hi - lo) / (1.0 + np.exp(np.clip(kk * (d - d50), -50, 50)))


def distance_from_fidelity(params, f):
    lo, hi, d50, kk = (float(params[x]) for x in ("L", "U", "d50", "k"))
    if not (lo < f < hi):
        return np.nan
    return d50 + np.log((hi - f) / (f - lo)) / kk


# ---------------------------------------------------------------- data build
raw = pd.read_csv(RAW)
raw = raw.reset_index(drop=True)
params = pd.read_csv(OUT / "q2_selected_parameters.csv")
pmap = {r["call_type"]: json.loads(r["parameters_json"]) for _, r in params.iterrows()}
is_call = raw["Type"].eq("call").to_numpy()
fid = np.zeros(len(raw))
for ct in CALLS:
    m = raw["CallType"].eq(ct).to_numpy()
    fid[m] = fidelity(pmap[ct], raw.loc[m, "Distance"].to_numpy(float))
log_group = np.log1p(raw["Npenguins"].astype(float).to_numpy())
gmean = log_group.mean()
gsd = log_group.std(ddof=0)
gz = (log_group - gmean) / gsd
y = {b: raw[col].to_numpy(float) for b, col in BEHAVIORS.items()}
ctx_search = raw["Context"].eq("searching").to_numpy(float)
ctx_after = raw["Context"].eq("after").to_numpy(float)
ct_mod = raw["CallType"].eq("mod").to_numpy(float)
ct_tv = raw["CallType"].eq("tv").to_numpy(float)

results = {}

# ---------------------------------------------------------- 1. trial rebuild
committed_trials = pd.read_csv(OUT / "q2_behavior_linked_trials.csv")
results["trial_rebuild"] = {
    "n_rows": int(len(raw)),
    "n_expid": int(raw["expID"].nunique()),
    "n_call": int(is_call.sum()),
    "n_control": int((~is_call).sum()),
    "fidelity_max_abs_diff": float(np.max(np.abs(committed_trials["fidelity"].to_numpy() - fid))),
    "call_type_matches": bool((committed_trials["CallType"].to_numpy() == raw["CallType"].to_numpy()).all()),
    "distance_matches": bool((committed_trials["distance_m"].to_numpy() == raw["Distance"].to_numpy()).all()),
    "n_penguin_matches": bool((committed_trials["n_penguins"].to_numpy() == raw["Npenguins"].to_numpy()).all()),
    "fidelity_call_min": float(fid[is_call].min()),
    "fidelity_call_q01": float(np.quantile(fid[is_call], 0.01)),
    "fidelity_call_q05": float(np.quantile(fid[is_call], 0.05)),
    "fidelity_call_median": float(np.median(fid[is_call])),
    "fidelity_call_max": float(fid[is_call].max()),
    "n_calls_below_0p20": int((fid[is_call] < 0.20).sum()),
    "n_calls_below_0p30": int((fid[is_call] < 0.30).sum()),
    "n_tv_at_upper_asymptote_1e-6": int(np.sum((raw["CallType"].eq("tv") & is_call) & (np.abs(fid - float(pmap["tv"]["U"])) < 1e-6))),
}
# paired structure
call_rows = raw[raw["Type"] == "call"].set_index("expID")
ctrl_rows = raw[raw["Type"] == "control"].set_index("expID")
pair = pd.DataFrame({
    "call_dist": call_rows["Distance"], "ctrl_dist": ctrl_rows["Distance"],
    "call_n": call_rows["Npenguins"], "ctrl_n": ctrl_rows["Npenguins"],
    "call_ctx": call_rows["Context"], "ctrl_ctx": ctrl_rows["Context"],
})
results["paired_structure"] = {
    "n_pairs": int(len(pair)),
    "n_distance_mismatch": int((pair["call_dist"] != pair["ctrl_dist"]).sum()),
    "n_group_mismatch": int((pair["call_n"] != pair["ctrl_n"]).sum()),
    "n_context_mismatch": int((pair["call_ctx"] != pair["ctrl_ctx"]).sum()),
    "example_mismatches": pair[pair["call_dist"] != pair["ctrl_dist"]].head(8).reset_index().to_dict("records"),
    "call_type_counts": raw[raw["Type"] == "call"]["CallType"].value_counts().to_dict(),
    "playback_tracks_call": int(raw[raw["Type"] == "call"]["PlaybackTrack"].nunique()),
    "playback_tracks_all": int(raw["PlaybackTrack"].nunique()),
    "context_counts": raw["Context"].value_counts().to_dict(),
    "distance_values": sorted(int(x) for x in raw["Distance"].unique()),
    "group_quartiles": {k: int(round(float(raw["Npenguins"].quantile(q)))) for k, q in [("q25", 0.25), ("median", 0.5), ("q75", 0.75)]},
    "group_min": int(raw["Npenguins"].min()), "group_max": int(raw["Npenguins"].max()),
    "response_rates": {
        b: {"call": float(raw.loc[is_call, col].mean()), "control": float(raw.loc[~is_call, col].mean()),
            "call_sum": int(raw.loc[is_call, col].sum()), "control_sum": int(raw.loc[~is_call, col].sum())}
        for b, col in BEHAVIORS.items()
    },
}

# ---------------------------------------------- 2. reproduce authors' models
CAND = {
    "F": dict(context=False, call_type=False, group=False, interaction=False),
    "F_context": dict(context=True, call_type=False, group=False, interaction=False),
    "F_group": dict(context=False, call_type=False, group=True, interaction=False),
    "F_context_group": dict(context=True, call_type=False, group=True, interaction=False),
    "F_context_group_type": dict(context=True, call_type=True, group=True, interaction=False),
    "F_full": dict(context=True, call_type=True, group=True, interaction=True),
}


def design(spec, idx=None):
    idx = np.arange(len(raw)) if idx is None else idx
    cols = [np.ones(len(idx)), fid[idx]]
    names = ["intercept", "fidelity"]
    if spec["context"]:
        cols += [ctx_search[idx], ctx_after[idx]]
        names += ["context_searching", "context_after"]
    if spec["call_type"]:
        cols += [ct_mod[idx], ct_tv[idx]]
        names += ["call_type_mod", "call_type_tv"]
    if spec["group"]:
        cols += [gz[idx]]
        names += ["group_log_z"]
    if spec["interaction"]:
        for ct, ctv in (("mod", ct_mod), ("tv", ct_tv)):
            for cn, cv in (("searching", ctx_search), ("after", ctx_after)):
                cols.append((ctv * cv)[idx])
                names.append(f"call_type_{ct}_x_context_{cn}")
    return np.column_stack(cols), names


committed_cmp = pd.read_csv(OUT / "q2_behavior_model_comparison.csv")
repro_rows = []
fits = {}
for beh in BEHAVIORS:
    for cand, spec in CAND.items():
        X, names = design(spec)
        f = fit_logit(X, y[beh], ridge=RIDGE)
        k = X.shape[1]
        # LOEO
        pred = np.full(len(raw), np.nan)
        conv_folds = 0
        for e in raw["expID"].drop_duplicates():
            te = raw["expID"].eq(e).to_numpy()
            tr = ~te
            ff = fit_logit(X[tr], y[beh][tr], ridge=RIDGE)
            conv_folds += int(ff["converged"])
            pred[te] = sigmoid(X[te] @ ff["beta"])
        pc = np.clip(pred, 1e-12, 1 - 1e-12)
        ll = loglik(y[beh], f["p"])
        row = dict(
            behavior=beh, candidate=cand, n_parameters=k, log_likelihood=ll,
            aic=2 * k - 2 * ll, bic=np.log(len(raw)) * k - 2 * ll,
            fidelity_coefficient=float(f["beta"][1]),
            grouped_cv_log_loss=float(-np.mean(y[beh] * np.log(pc) + (1 - y[beh]) * np.log(1 - pc))),
            grouped_cv_brier=float(np.mean((y[beh] - pred) ** 2)),
            grouped_cv_auc=auc(y[beh], pred), loeo_folds_converged=conv_folds,
            converged=f["converged"], max_abs_beta=f["max_abs_beta"],
        )
        repro_rows.append(row)
        fits[(beh, cand)] = (f, X, names)
repro = pd.DataFrame(repro_rows)
merged = repro.merge(
    committed_cmp,
    on=["behavior", "candidate"], suffixes=("_ind", "_com"),
)
results["model_comparison_repro"] = {
    "max_abs_diff_beta": float(np.max(np.abs(merged["fidelity_coefficient_ind"] - merged["fidelity_coefficient_com"]))),
    "max_abs_diff_aic": float(np.max(np.abs(merged["aic_ind"] - merged["aic_com"]))),
    "max_abs_diff_bic": float(np.max(np.abs(merged["bic_ind"] - merged["bic_com"]))),
    "max_abs_diff_cv_auc": float(np.max(np.abs(merged["grouped_cv_auc_ind"] - merged["grouped_cv_auc_com"]))),
    "max_abs_diff_cv_logloss": float(np.max(np.abs(merged["grouped_cv_log_loss_ind"] - merged["grouped_cv_log_loss_com"]))),
    "all_loeo_converged": bool((repro["loeo_folds_converged"] == raw["expID"].nunique()).all()),
}
# BIC / CV table for the six candidates
sel_tab = repro[["behavior", "candidate", "n_parameters", "bic", "grouped_cv_log_loss", "grouped_cv_auc", "fidelity_coefficient"]].copy()
sel_tab["bic_rank"] = sel_tab.groupby("behavior")["bic"].rank(method="min")
sel_tab["cv_logloss_rank"] = sel_tab.groupby("behavior")["grouped_cv_log_loss"].rank(method="min")
sel_tab["delta_bic_vs_F"] = sel_tab["bic"] - sel_tab.groupby("behavior")["bic"].transform("min")
results["selection_table"] = sel_tab.round(6).to_dict("records")
# best per behavior
results["best_by_bic"] = {b: sel_tab[sel_tab.behavior == b].sort_values("bic").iloc[0][["candidate", "bic"]].to_dict() for b in BEHAVIORS}
results["best_by_cv"] = {b: sel_tab[sel_tab.behavior == b].sort_values("grouped_cv_log_loss").iloc[0][["candidate", "grouped_cv_log_loss"]].to_dict() for b in BEHAVIORS}
results["delta_bic_F_group_vs_F"] = {
    b: float(sel_tab[(sel_tab.behavior == b) & (sel_tab.candidate == "F_group")]["bic"].iloc[0]
             - sel_tab[(sel_tab.behavior == b) & (sel_tab.candidate == "F")]["bic"].iloc[0])
    for b in BEHAVIORS
}
results["delta_cv_F_group_vs_F"] = {
    b: float(sel_tab[(sel_tab.behavior == b) & (sel_tab.candidate == "F_group")]["grouped_cv_log_loss"].iloc[0]
             - sel_tab[(sel_tab.behavior == b) & (sel_tab.candidate == "F")]["grouped_cv_log_loss"].iloc[0])
    for b in BEHAVIORS
}
results["delta_auc_F_group_vs_F"] = {
    b: float(sel_tab[(sel_tab.behavior == b) & (sel_tab.candidate == "F_group")]["grouped_cv_auc"].iloc[0]
             - sel_tab[(sel_tab.behavior == b) & (sel_tab.candidate == "F")]["grouped_cv_auc"].iloc[0])
    for b in BEHAVIORS
}

# ------------------------------------------- 3. primary parameters reproduce
committed_par = pd.read_csv(OUT / "q2_behavior_parameters.csv")
par_rows = []
for beh in BEHAVIORS:
    f, X, names = fits[(beh, "F_group")]
    se, _ = cluster_cov(X, y[beh], f["beta"], raw["expID"].to_numpy(), ridge=RIDGE)
    for i, nm in enumerate(names):
        par_rows.append(dict(behavior=beh, term=nm, estimate_ind=float(f["beta"][i]),
                             se_ind=float(se[i]), est_com=float(committed_par[(committed_par.behavior == beh) & (committed_par.term == nm)]["estimate"].iloc[0]),
                             se_com=float(committed_par[(committed_par.behavior == beh) & (committed_par.term == nm)]["cluster_robust_se"].iloc[0]),
                             n_iter=f["iterations"], converged=f["converged"], max_abs_beta=f["max_abs_beta"]))
pp = pd.DataFrame(par_rows)
results["primary_param_repro"] = pp.assign(
    d_est=pp.estimate_ind - pp.est_com, d_se=pp.se_ind - pp.se_com
)[["behavior", "term", "estimate_ind", "est_com", "se_ind", "se_com", "d_est", "d_se", "n_iter", "max_abs_beta"]].round(6).to_dict("records")

# ------------------------------------- 4. identification: call vs control
# F=0 only for controls. Quantify the gap and refit with a call indicator.
diag = {}
diag["max_control_F"] = float(fid[~is_call].max())
diag["min_call_F"] = float(fid[is_call].min())
diag["gap"] = diag["min_call_F"] - diag["max_control_F"]
diag["corr_F_call_type_mod"] = float(np.corrcoef(fid, ct_mod)[0, 1])
diag["corr_F_call_type_tv"] = float(np.corrcoef(fid, ct_tv)[0, 1])
diag["corr_F_distance"] = float(np.corrcoef(fid[is_call], raw.loc[is_call, "Distance"].astype(float))[0, 1])
diag["corr_group_distance"] = float(np.corrcoef(gz[is_call], raw.loc[is_call, "Distance"].astype(float))[0, 1])
diag["corr_group_F"] = float(np.corrcoef(gz[is_call], fid[is_call])[0, 1])
# mean group size by distance (call rows)
grd = raw[is_call].groupby("Distance")["Npenguins"].agg(["mean", "count"]).round(2)
diag["group_by_distance"] = {int(k): {"mean": float(v["mean"]), "n": int(v["count"])} for k, v in grd.iterrows()}

alt_rows = []
# call-only models
for beh in BEHAVIORS:
    yc = y[beh][is_call]
    gc = raw.loc[is_call, "expID"].to_numpy()
    Xf = np.column_stack([np.ones(is_call.sum()), fid[is_call], gz[is_call]])
    X0 = np.column_stack([np.ones(is_call.sum()), gz[is_call]])
    Xct = np.column_stack([np.ones(is_call.sum()), fid[is_call], gz[is_call], ct_mod[is_call], ct_tv[is_call]])
    Xdist = np.column_stack([np.ones(is_call.sum()), np.log(raw.loc[is_call, "Distance"].astype(float)), gz[is_call]])
    Xfd = np.column_stack([np.ones(is_call.sum()), fid[is_call], np.log(raw.loc[is_call, "Distance"].astype(float)), gz[is_call]])
    ff = fit_logit(Xf, yc, ridge=0.0)
    f0 = fit_logit(X0, yc, ridge=0.0)
    fct = fit_logit(Xct, yc, ridge=0.0)
    fdist = fit_logit(Xdist, yc, ridge=0.0)
    ffd = fit_logit(Xfd, yc, ridge=0.0)
    se, _ = cluster_cov(Xf, yc, ff["beta"], gc, ridge=0.0)
    lr = 2 * (ff["loglik"] - f0["loglik"])
    alt_rows.append(dict(
        behavior=beh, model="call_only_F_group", n=len(yc),
        b0=ff["beta"][0], bF=ff["beta"][1], bG=ff["beta"][2],
        seF=se[1], zF=ff["beta"][1] / se[1], pF=2 * stats.norm.sf(abs(ff["beta"][1] / se[1])),
        loglik=ff["loglik"], converged=ff["converged"],
        lrt_F=lr, p_lrt_F=float(stats.chi2.sf(lr, 1)),
        auc_within_calls=auc(yc, ff["p"]),
    ))
    alt_rows.append(dict(behavior=beh, model="call_only_group_noF", n=len(yc), b0=f0["beta"][0], bF=np.nan, bG=f0["beta"][1],
                         seF=np.nan, zF=np.nan, pF=np.nan, loglik=f0["loglik"], converged=f0["converged"],
                         lrt_F=np.nan, p_lrt_F=np.nan, auc_within_calls=auc(yc, f0["p"])))
    alt_rows.append(dict(behavior=beh, model="call_only_F_group_calltype", n=len(yc), b0=fct["beta"][0], bF=fct["beta"][1], bG=fct["beta"][2],
                         seF=np.nan, zF=np.nan, pF=np.nan, loglik=fct["loglik"], converged=fct["converged"],
                         lrt_F=np.nan, p_lrt_F=np.nan, auc_within_calls=auc(yc, fct["p"])))
    alt_rows.append(dict(behavior=beh, model="call_only_logdistance_group", n=len(yc), b0=fdist["beta"][0], bF=np.nan, bG=fdist["beta"][2],
                         seF=np.nan, zF=np.nan, pF=np.nan, loglik=fdist["loglik"], converged=fdist["converged"],
                         lrt_F=np.nan, p_lrt_F=np.nan, auc_within_calls=auc(yc, fdist["p"])))
    alt_rows.append(dict(behavior=beh, model="call_only_F_logdistance_group", n=len(yc), b0=ffd["beta"][0], bF=ffd["beta"][1], bG=ffd["beta"][3],
                         seF=np.nan, zF=np.nan, pF=np.nan, loglik=ffd["loglik"], converged=ffd["converged"],
                         lrt_F=np.nan, p_lrt_F=np.nan, auc_within_calls=auc(yc, ffd["p"])))
    # all-rows call-indicator decomposition
    Xci = np.column_stack([np.ones(len(raw)), is_call.astype(float), fid, gz])
    fci = fit_logit(Xci, y[beh], ridge=RIDGE)
    seci, _ = cluster_cov(Xci, y[beh], fci["beta"], raw["expID"].to_numpy(), ridge=RIDGE)
    Xci0 = np.column_stack([np.ones(len(raw)), is_call.astype(float), gz])
    fci0 = fit_logit(Xci0, y[beh], ridge=RIDGE)
    lr2 = 2 * (fci["loglik"] - fci0["loglik"])
    alt_rows.append(dict(
        behavior=beh, model="allrows_call_indicator_F_group", n=len(raw),
        b0=fci["beta"][0], bF=fci["beta"][2], bG=fci["beta"][3],
        seF=seci[2], zF=fci["beta"][2] / seci[2], pF=2 * stats.norm.sf(abs(fci["beta"][2] / seci[2])),
        loglik=fci["loglik"], converged=fci["converged"],
        lrt_F=lr2, p_lrt_F=float(stats.chi2.sf(lr2, 1)),
        auc_within_calls=auc(y[beh][is_call], sigmoid(Xci[is_call] @ fci["beta"])),
    ))
    alt_rows.append(dict(behavior=beh, model="allrows_call_indicator_group_noF", n=len(raw),
                         b0=fci0["beta"][0], bF=np.nan, bG=fci0["beta"][2],
                         seF=np.nan, zF=np.nan, pF=np.nan, loglik=fci0["loglik"], converged=fci0["converged"],
                         lrt_F=np.nan, p_lrt_F=np.nan, auc_within_calls=auc(y[beh][is_call], sigmoid(Xci0[is_call] @ fci0["beta"]))))
alt = pd.DataFrame(alt_rows)
results["identification_models"] = alt.round(6).to_dict("records")

# AUC decomposition for the shipped F_group model
aucdec = {}
for beh in BEHAVIORS:
    f, X, _ = fits[(beh, "F_group")]
    p = f["p"]
    aucdec[beh] = {
        "auc_all_rows": auc(y[beh], p),
        "auc_call_rows_only": auc(y[beh][is_call], p[is_call]),
        "auc_control_rows_only": auc(y[beh][~is_call], p[~is_call]),
        "auc_call_indicator_only": auc(y[beh], is_call.astype(float)),
        "call_rate": float(y[beh][is_call].mean()),
        "control_rate": float(y[beh][~is_call].mean()),
    }
results["auc_decomposition"] = aucdec

# ------------------------------------------------- 5. ridge / separation
pen_rows = []
for beh in BEHAVIORS:
    X, names = design(CAND["F_group"])
    for ridge in [0.0, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2]:
        f = fit_logit(X, y[beh], ridge=ridge, maxiter=2000)
        se, _ = cluster_cov(X, y[beh], f["beta"], raw["expID"].to_numpy(), ridge=ridge)
        pen_rows.append(dict(behavior=beh, ridge=ridge, b0=f["beta"][0], bF=f["beta"][1], bG=f["beta"][2],
                             seF=se[1], loglik=f["loglik"], converged=f["converged"],
                             n_iter=f["iterations"], max_abs_beta=f["max_abs_beta"]))
# also an explicitly unpenalised BFGS fit for approach to expose divergence
X, names = design(CAND["F_group"])
ya = y["approach"]

def negll(b):
    return -loglik(ya, sigmoid(X @ b))

bf = minimize(negll, np.zeros(X.shape[1]), method="L-BFGS-B",
              options={"maxiter": 5000, "ftol": 1e-15, "gtol": 1e-12, "maxls": 50})
pen_rows.append(dict(behavior="approach", ridge=np.nan, b0=bf.x[0], bF=bf.x[1], bG=bf.x[2],
                     seF=np.nan, loglik=-bf.fun, converged=bool(bf.success),
                     n_iter=int(bf.nit), max_abs_beta=float(np.max(np.abs(bf.x)))))
results["penalty_sensitivity"] = pd.DataFrame(pen_rows).round(6).to_dict("records")

# ---------------------------------------------- 6. joint thresholds reproduce
committed_sum = pd.read_csv(OUT / "q2_behavior_joint_summary.csv")
committed_thr = pd.read_csv(OUT / "q2_behavior_joint_thresholds.csv")
beta_fg = {beh: fits[(beh, "F_group")][0]["beta"] for beh in BEHAVIORS}
joint_rows = []
for beh in BEHAVIORS:
    b = beta_fg[beh]
    for scen, n in SCEN.items():
        z = (np.log1p(n) - gmean) / gsd
        for ct in CALLS:
            p5 = float(fidelity(pmap[ct], 5.0))
            near = float(sigmoid(b[0] + b[1] * p5 + b[2] * z))
            for crit in CRITERIA:
                target = crit * near
                fthr = (np.log(target / (1 - target)) - b[0] - b[2] * z) / b[1]
                dist = distance_from_fidelity(pmap[ct], fthr)
                joint_rows.append(dict(behavior=beh, call_type=ct, group_scenario=scen, group_size=n,
                                       criterion=crit, near_fidelity=p5, near_p=near, target_p=target,
                                       fidelity_threshold=fthr, distance_m=dist))
jr = pd.DataFrame(joint_rows)
thr_ren = committed_thr[["behavior", "call_type", "group_scenario", "relative_response_criterion", "fidelity_threshold", "distance_m", "status"]].rename(columns={"relative_response_criterion": "criterion"})
cmpj = jr.merge(thr_ren,
                on=["behavior", "call_type", "group_scenario", "criterion"], how="left", suffixes=("_ind", "_com"))
results["joint_repro"] = {
    "n_rows": int(len(jr)),
    "max_abs_diff_fidelity_threshold": float(np.nanmax(np.abs(cmpj["fidelity_threshold_ind"] - cmpj["fidelity_threshold_com"]))),
    "max_abs_diff_distance": float(np.nanmax(np.abs(cmpj["distance_m_ind"] - cmpj["distance_m_com"]))),
    "n_distance_diff_gt_1e-6": int((np.abs(cmpj["distance_m_ind"] - cmpj["distance_m_com"]) > 1e-6).sum()),
    "n_status_est_com": int((cmpj["status"] == "estimated").sum()),
    "n_nan_ind": int(cmpj["distance_m_ind"].isna().sum()),
}
# primary table from summary
primary = committed_sum[(committed_sum["context"] == "pooled") & (committed_sum["group_scenario"] == "median") & np.isclose(committed_sum["relative_response_criterion"], 0.5)]
results["primary_joint_committed"] = primary[["behavior", "call_type", "group_size", "fidelity_threshold", "distance_m", "status", "ci_low", "ci_high", "n_bootstrap_valid", "valid_fraction"]].round(6).to_dict("records")

# ---------------------- 7. same joint distances under alternative beta models
# Fit call-only and call-indicator models once more, store betas, recompute median joint distances.
alt_beta = {}
for beh in BEHAVIORS:
    yc = y[beh][is_call]
    Xf = np.column_stack([np.ones(is_call.sum()), fid[is_call], gz[is_call]])
    ff = fit_logit(Xf, yc, ridge=0.0)
    Xci = np.column_stack([np.ones(len(raw)), is_call.astype(float), fid, gz])
    fci = fit_logit(Xci, y[beh], ridge=RIDGE)
    alt_beta[beh] = {"call_only": ff["beta"], "call_indicator": np.array([fci["beta"][0], fci["beta"][2], fci["beta"][3]]),
                     "call_only_logdist": None}
    Xd = np.column_stack([np.ones(is_call.sum()), np.log(raw.loc[is_call, "Distance"].astype(float)), gz[is_call]])
    fd = fit_logit(Xd, yc, ridge=0.0)
    alt_beta[beh]["call_only_logdist"] = fd["beta"]

rows = []
for beh in BEHAVIORS:
    for model in ("call_only", "call_indicator", "call_only_logdist"):
        b = alt_beta[beh][model]
        z = (np.log1p(8) - gmean) / gsd
        for ct in CALLS:
            p5 = float(fidelity(pmap[ct], 5.0))
            if model == "call_only_logdist":
                # group z coefficient is index 2; model has no F, so cannot invert to fidelity
                rows.append(dict(behavior=beh, model=model, call_type=ct, near_p=np.nan, F_threshold=np.nan, distance_m=np.nan))
                continue
            near = float(sigmoid(b[0] + b[1] * p5 + b[2] * z))
            target = 0.5 * near
            fthr = (np.log(target / (1 - target)) - b[0] - b[2] * z) / b[1]
            dist = distance_from_fidelity(pmap[ct], fthr)
            rows.append(dict(behavior=beh, model=model, call_type=ct, near_p=near, F_threshold=fthr, distance_m=dist))
results["joint_under_alt_beta"] = pd.DataFrame(rows).round(6).to_dict("records")

# ---------------------------- 8. acoustic-parameter sensitivity of tv joint D
dist_summary = pd.read_csv(OUT / "q2_distance_summary.csv")
print("distance_summary columns:", dist_summary.columns.tolist())
# fit fixed-k alternatives for tv to the 7 distance means (weighted by n)
tvsum = dist_summary[dist_summary["call_type"] == "tv"].sort_values("distance_m")
dobs = tvsum["distance_m"].to_numpy(float)
yobs = tvsum["mean_fidelity"].to_numpy(float) if "mean_fidelity" in tvsum else tvsum["mean_f"].to_numpy(float)
wobs = tvsum["n_valid"].to_numpy(float) if "n_valid" in tvsum else tvsum["n"].to_numpy(float)
lo_tv, hi_tv = float(pmap["tv"]["L"]), float(pmap["tv"]["U"])


def sse_fixed(params_vec, kk):
    lo, hi, d50 = params_vec
    pred = lo + (hi - lo) / (1 + np.exp(np.clip(kk * (dobs - d50), -50, 50)))
    return float(np.sum(wobs * (pred - yobs) ** 2))


alt_sets = {}
for kk in (0.32936263, 0.44027607729166646, 0.8, 1.2, 2.0):
    best = None
    for d50_start in (80, 100, 120, 131, 140, 160):
        r = minimize(lambda v: sse_fixed(v, kk), x0=[lo_tv, hi_tv, d50_start], method="Nelder-Mead",
                     options={"maxiter": 5000, "xatol": 1e-8, "fatol": 1e-14})
        if best is None or r.fun < best.fun:
            best = r
    alt_sets[kk] = dict(L=float(best.x[0]), U=float(best.x[1]), d50=float(best.x[2]), k=kk, sse=float(best.fun))
results["tv_fixed_k_fits"] = alt_sets

# joint distance for tv rows under each fixed-k fit, median N
tv_sens = []
for beh in BEHAVIORS:
    b = beta_fg[beh]
    z = (np.log1p(8) - gmean) / gsd
    row = committed_sum[(committed_sum.behavior == beh) & (committed_sum.call_type == "tv") & (committed_sum.group_scenario == "median") & np.isclose(committed_sum.relative_response_criterion, 0.5)].iloc[0]
    fthr = float(row["fidelity_threshold"])
    for kk, pset in alt_sets.items():
        tv_sens.append(dict(behavior=beh, k=kk, d50=pset["d50"], F_threshold=fthr,
                            distance_m=distance_from_fidelity(pset, fthr), sse=pset["sse"]))
results["tv_joint_distance_vs_k"] = pd.DataFrame(tv_sens).round(6).to_dict("records")

# ----------------------------------------------- 9. bootstrap structure checks
boot = pd.read_csv(OUT / "q2_behavior_joint_bootstrap.csv")
summ = committed_sum
results["bootstrap_checks"] = {
    "n_rows": int(len(boot)),
    "draws_per_behavior": {b: int(boot[boot.behavior == b]["draw_id"].nunique()) for b in BEHAVIORS},
    "rows_per_behavior": {b: int((boot.behavior == b).sum()) for b in BEHAVIORS},
    "status_counts": boot["status"].value_counts().to_dict(),
    "criterion_valid_fraction": {str(c): {k: float(v) for k, v in summ[summ.relative_response_criterion == c]["valid_fraction"].describe().items()} for c in CRITERIA},
    "n_summary_rows": int(len(summ)),
    "n_summary_estimated": int((summ.status == "estimated").sum()),
    "n_summary_outside": int((summ.status == "outside_behavior_distance_range").sum()),
    "max_ci_width_median_0p5": float((summ[(summ.group_scenario == "median") & np.isclose(summ.relative_response_criterion, 0.5)]["ci_high"] - summ[(summ.group_scenario == "median") & np.isclose(summ.relative_response_criterion, 0.5)]["ci_low"]).max()),
    "min_ci_width_median_0p5": float((summ[(summ.group_scenario == "median") & np.isclose(summ.relative_response_criterion, 0.5)]["ci_high"] - summ[(summ.group_scenario == "median") & np.isclose(summ.relative_response_criterion, 0.5)]["ci_low"]).min()),
}
# reproduce one bootstrap draw's cluster multiplicities to confirm cluster resampling
rng = np.random.default_rng(20261129)
experiments = raw["expID"].drop_duplicates().to_numpy()
sizes = []
for _ in range(500):
    s = rng.choice(experiments, size=len(experiments), replace=True)
    sizes.append(len(np.unique(s)))
results["bootstrap_checks"]["unique_clusters_per_draw"] = {
    "min": int(np.min(sizes)), "max": int(np.max(sizes)), "mean": float(np.mean(sizes)),
    "expected_unique_in_bootstrap": float(len(experiments) * (1 - (1 - 1 / len(experiments)) ** len(experiments))),
    "all_draws_full_size": bool(all(len(rng.choice(experiments, size=len(experiments), replace=True)) == len(experiments) for _ in range(1))),
}

# ----------------------- 10. compare with Q3 derived results (consistency)
q3rate = pd.read_csv(ROOT / "2026APMCM_C_Q1Q3" / "data_derived" / "q3_rate.csv")
q3logit = pd.read_csv(ROOT / "2026APMCM_C_Q1Q3" / "data_derived" / "q3_logit.csv")
q3presp = pd.read_csv(ROOT / "2026APMCM_C_Q1Q3" / "data_derived" / "q3_presp.csv")
results["q3_consistency"] = {
    "q3_rate": q3rate.round(6).to_dict("records"),
    "q3_distance_terms": q3logit[q3logit.term == "Distance"][["model", "behavior", "odds_ratio", "p_value", "n_obs"]].round(6).to_dict("records"),
    "q3_calltype_contrasts_flat_ref_any": q3logit[(q3logit.model == "B_flat_ref") & (q3logit.behavior == "any") & (q3logit.term.str.startswith("CallType"))][["term", "odds_ratio", "p_value"]].round(6).to_dict("records"),
    "q3_presp_at_4m": q3presp[q3presp.distance_m == 4][["call_type", "context", "p_resp"]].pivot(index="call_type", columns="context", values="p_resp").round(4).to_dict(),
    "q2_near_p_median8": {r["call_type"]: r["near_behavior_probability"] for r in committed_thr[(committed_thr.behavior == "vocal") & (committed_thr.group_scenario == "median") & np.isclose(committed_thr.relative_response_criterion, 0.5)].to_dict("records")},
}

# ---------------------------------------------------------------- write out
with open(AUD / "independent_behavior_results.json", "w", encoding="utf-8") as fh:
    json.dump(results, fh, indent=2, default=str)
print("WROTE", AUD / "independent_behavior_results.json")
for key in ("trial_rebuild", "paired_structure", "model_comparison_repro", "best_by_bic", "best_by_cv",
            "delta_bic_F_group_vs_F", "delta_cv_F_group_vs_F", "delta_auc_F_group_vs_F",
            "identification_models", "auc_decomposition", "joint_repro", "bootstrap_checks",
            "tv_fixed_k_fits", "tv_joint_distance_vs_k"):
    print("\n==", key, "==")
    print(json.dumps(results[key], indent=2, default=str)[:9000])
