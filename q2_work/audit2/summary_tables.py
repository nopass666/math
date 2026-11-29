"""Consolidate the key audit numbers into one JSON/console summary."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

with contextlib.redirect_stdout(io.StringIO()):
    import independent_behavior_audit as b

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "q2 yazeli" / "q2_analysis"
AUD = ROOT / "q2_work" / "audit2"
raw = b.raw
fid = b.fid
gz = b.gz
is_call = b.is_call
y = b.y

# ---------------------------------------------------------------- headline
pars = pd.read_csv(OUT / "q2_behavior_parameters.csv")
cmp = pd.read_csv(OUT / "q2_behavior_model_comparison.csv")
thr = pd.read_csv(OUT / "q2_behavior_joint_thresholds.csv")
summ = pd.read_csv(OUT / "q2_behavior_joint_summary.csv")
headline = []
for beh in b.BEHAVIORS:
    fp = pars[(pars.behavior == beh) & (pars.term == "fidelity")].iloc[0]
    c = cmp[(cmp.behavior == beh) & (cmp.candidate == "F_group")].iloc[0]
    for ct in b.CALLS:
        t = thr[(thr.behavior == beh) & (thr.call_type == ct) & (thr.group_scenario == "median") & np.isclose(thr.relative_response_criterion, 0.5)].iloc[0]
        s = summ[(summ.behavior == beh) & (summ.call_type == ct) & (summ.group_scenario == "median") & np.isclose(summ.relative_response_criterion, 0.5)].iloc[0]
        headline.append(dict(behavior=beh, call_type=ct, bF=float(fp.estimate), bF_se=float(fp.cluster_robust_se),
                             cv_auc=float(c.grouped_cv_auc), F_threshold=float(t.fidelity_threshold),
                             distance_m=float(t.distance_m), ci_low=float(s.ci_low), ci_high=float(s.ci_high),
                             valid_fraction=float(s.valid_fraction)))

# ---------------------------------------------------------------- F bins
c = raw[raw.Type == "call"].copy()
c["fidelity"] = fid[is_call]
bins = [0, 0.30, 0.50, 0.65, 0.78, 0.87]
labels = ["0.21-0.30", "0.30-0.50", "0.50-0.65", "0.65-0.78", "0.78-0.86"]
c["bin"] = pd.cut(c.fidelity, bins=bins, labels=labels, right=False)
fbin = []
for lab, g in c.groupby("bin", observed=True):
    row = dict(f_bin=str(lab), n=int(len(g)))
    for beh, col in b.BEHAVIORS.items():
        row[f"{beh}_rate"] = float(g[col].mean()); row[f"{beh}_n"] = int(g[col].sum())
    fbin.append(row)
ctrl = dict(f_bin="control F=0", n=int((~is_call).sum()))
for beh, col in b.BEHAVIORS.items():
    ctrl[f"{beh}_rate"] = float(raw.loc[~is_call, col].mean()); ctrl[f"{beh}_n"] = int(raw.loc[~is_call, col].sum())
fbin.append(ctrl)

# ---------------------------------------------------------------- calibration
X = np.column_stack([np.ones(len(raw)), fid, gz])
calib = []
dbins = [0, 40, 80, 120, 160, 220]
dlabs = ["5-40", "40-80", "80-120", "120-160", "160-200"]
for beh in b.BEHAVIORS:
    yy = y[beh]
    f = b.fit_logit(X, yy, ridge=1e-5)
    p = b.sigmoid(X @ f["beta"])
    ll_call = b.loglik(yy[is_call], p[is_call])
    Xc = np.column_stack([np.ones(is_call.sum()), fid[is_call], gz[is_call]])
    fc = b.fit_logit(Xc, yy[is_call], ridge=0.0)
    df = pd.DataFrame({"dist": raw.Distance, "obs": yy, "pred": p, "call": is_call})
    df["bin"] = pd.cut(df["dist"], bins=dbins, labels=dlabs, right=False)
    g = df[df.call].groupby("bin", observed=True).agg(n=("obs", "size"), obs=("obs", "mean"), pred=("pred", "mean"))
    calib.append(dict(behavior=beh, call_obs=float(df[df.call].obs.mean()), call_pred=float(df[df.call].pred.mean()),
                      control_obs=float(df[~df.call].obs.mean()), control_pred=float(df[~df.call].pred.mean()),
                      ll_total=float(f["loglik"]), ll_call_shipped=float(ll_call),
                      ll_call_only=float(fc["loglik"]), ll_gap_call=float(ll_call - fc["loglik"]),
                      by_distance={str(k): {"n": int(v.n), "obs": float(v.obs), "pred": float(v.pred)} for k, v in g.iterrows()}))

# ---------------------------------------------------------------- Q3 comparison
q = pd.read_csv(ROOT / "2026APMCM_C_Q1Q3" / "data_derived" / "q3_logit.csv")
q3coef = {}
for beh in ("vocal", "headsup", "approach"):
    sub = q[(q.behavior == beh) & (q.model == "B_flat_ref")]
    q3coef[beh] = {r.term: np.log(r.odds_ratio) for _, r in sub.iterrows()}


def q3p(beh, d, ct, n=8, ctx="after"):
    z = q3coef[beh]["Intercept"] + q3coef[beh].get(f"CallType={ct}", 0.0) + q3coef[beh]["Npenguins"] * n
    z += q3coef[beh].get(f"Context={ctx}", 0.0) + q3coef[beh]["Distance"] * d
    return float(1 / (1 + np.exp(-z)))


ds = np.linspace(4, 2000, 40000)
curves = pd.read_csv(OUT / "q2_behavior_joint_curves.csv")
q2_name = {"vocal": "vocal", "headsup": "head_up", "approach": "approach"}
q3dist = []
for beh in ("vocal", "headsup", "approach"):
    beh2 = q2_name[beh]
    for ct in b.CALLS:
        p4 = q3p(beh, 4, ct)
        target = 0.5 * p4
        base = q3coef[beh]["Intercept"] + q3coef[beh].get(f"CallType={ct}", 0.0) + q3coef[beh]["Npenguins"] * 8
        ps = 1 / (1 + np.exp(-(base + q3coef[beh]["Distance"] * ds)))
        below = np.where(ps <= target)[0]
        cross = float(ds[below[0]]) if len(below) else float("nan")
        q2row = [h for h in headline if h["behavior"] == beh2 and h["call_type"] == ct][0]
        c128 = curves[(curves.group_scenario == "median") & (curves.call_type == ct) & (curves.distance_m == 128)].iloc[0]
        c5 = curves[(curves.group_scenario == "median") & (curves.call_type == ct) & (curves.distance_m == 5)].iloc[0]
        q3dist.append(dict(behavior=beh2, call_type=ct, q3_p4=p4, q3_distance=cross,
                           q2_distance=q2row["distance_m"], q3_p_at_5=q3p(beh, 5, ct),
                           q2_p_at_5=float(c5[f"p_{beh2}"]), q3_p_at_128=q3p(beh, 128, ct),
                           q2_p_at_128=float(c128[f"p_{beh2}"])))
q3dist_df = pd.DataFrame(q3dist)
# context-weighted marginal Q3 predictions (fair to Q2's context-free model)
call_raw = raw[raw.Type == "call"]
ctx_weights = {ct: call_raw[call_raw.CallType == ct].Context.value_counts(normalize=True).to_dict() for ct in b.CALLS}


def q3p_ctx(beh, d, ct, ctx):
    z = q3coef[beh]["Intercept"] + q3coef[beh].get(f"CallType={ct}", 0.0) + q3coef[beh]["Npenguins"] * 8
    z += q3coef[beh].get(f"Context={ctx}", 0.0) + q3coef[beh]["Distance"] * d
    return float(1 / (1 + np.exp(-z)))


def q3p_marg(beh, d, ct):
    return float(sum(w * q3p_ctx(beh, d, ct, ctx) for ctx, w in ctx_weights[ct].items()))


q3marg = []
for beh in ("vocal", "headsup", "approach"):
    beh2 = q2_name[beh]
    for ct in b.CALLS:
        p4 = q3p_marg(beh, 4, ct)
        target = 0.5 * p4
        ps = np.array([q3p_marg(beh, dd, ct) for dd in ds])
        below = np.where(ps <= target)[0]
        cross = float(ds[below[0]]) if len(below) else float("nan")
        q2row = [h for h in headline if h["behavior"] == beh2 and h["call_type"] == ct][0]
        q3marg.append(dict(behavior=beh2, call_type=ct, q3_p4=p4, q3_p128=q3p_marg(beh, 128, ct),
                           q3_p256=q3p_marg(beh, 256, ct), q3_distance=cross,
                           q2_distance=q2row["distance_m"]))
qd = pd.read_csv(ROOT / "2026APMCM_C_Q1Q3" / "data_derived" / "q3_logit.csv")
q3terms = qd[qd.term == "Distance"][["model", "behavior", "odds_ratio", "p_value", "n_obs"]].round(6).to_dict("records")

# ---------------------------------------------------------------- track clustering
track = []
for beh in b.BEHAVIORS:
    idx = np.where(is_call)[0]
    Xc = np.column_stack([np.ones(len(idx)), fid[idx], gz[idx]])
    yy = y[beh][is_call]
    f = b.fit_logit(Xc, yy, ridge=0.0)
    se_e, _ = b.cluster_cov(Xc, yy, f["beta"], raw.loc[is_call, "expID"].to_numpy(), ridge=0.0)
    se_t, _ = b.cluster_cov(Xc, yy, f["beta"], raw.loc[is_call, "PlaybackTrack"].to_numpy(), ridge=0.0)
    track.append(dict(behavior=beh, bF=float(f["beta"][1]), se_expID=float(se_e[1]), p_expID=float(2 * stats.norm.sf(abs(f["beta"][1] / se_e[1]))),
                      se_track=float(se_t[1]), p_track=float(2 * stats.norm.sf(abs(f["beta"][1] / se_t[1])))))

res = dict(headline=headline, fidelity_bins=fbin, calibration=calib, q3_distance=q3dist_df.to_dict("records"),
           q3_marginal=q3marg, q3_distance_terms=q3terms, track_clustering=track,
           pair_mismatch=dict(n_distance=int((raw[raw.Type == "call"].set_index("expID")["Distance"] != raw[raw.Type == "control"].set_index("expID")["Distance"]).sum()),
                              n_group=int((raw[raw.Type == "call"].set_index("expID")["Npenguins"] != raw[raw.Type == "control"].set_index("expID")["Npenguins"]).sum()),
                              n_pairs=int(raw.expID.nunique())),
           fidelity_support=dict(n_distinct_levels=int(pd.Series(np.round(fid[is_call], 6)).nunique()),
                                 tv_at_upper=int(np.sum((raw.CallType.eq("tv") & is_call) & (np.abs(fid - float(b.pmap["tv"]["U"])) < 1e-6))),
                                 min_call=float(fid[is_call].min()), max_control=float(fid[~is_call].max())))
with open(AUD / "summary_tables.json", "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=2, default=str)
print(json.dumps(res, indent=2, default=str)[:16000])
