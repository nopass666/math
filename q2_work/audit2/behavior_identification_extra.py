"""Extra identification checks for the Q2 behavior layer.

(1) Formal comparison of the shipped F_group model with a call-indicator
    extension that does NOT force the control intercept onto the F=0 axis.
(2) Joint distance recomputation under the call-indicator parameterisation.
(3) Full (untruncated) bootstrap percentiles for the 0.50 criterion rows.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

import independent_behavior_audit as base

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "q2 yazeli" / "q2_analysis"
AUD = ROOT / "q2_work" / "audit2"

raw = base.raw
fid = base.fid
gz = base.gz
is_call = base.is_call
y = base.y
RIDGE = base.RIDGE


def loeo_predict(X, yy, groups, ridge=RIDGE):
    pred = np.full(len(yy), np.nan)
    for e in pd.unique(groups):
        te = groups == e
        f = base.fit_logit(X[~te], yy[~te], ridge=ridge)
        pred[te] = base.sigmoid(X[te] @ f["beta"])
    return pred


def cv_metrics(yy, pred):
    pc = np.clip(pred, 1e-12, 1 - 1e-12)
    return dict(
        logloss=float(-np.mean(yy * np.log(pc) + (1 - yy) * np.log(1 - pc))),
        brier=float(np.mean((yy - pred) ** 2)),
        auc=base.auc(yy, pred),
    )


Xf = np.column_stack([np.ones(len(raw)), fid, gz])
Xci = np.column_stack([np.ones(len(raw)), is_call.astype(float), fid, gz])
Xci0 = np.column_stack([np.ones(len(raw)), is_call.astype(float), gz])
groups = raw["expID"].to_numpy()

rows = []
fits = {}
for beh in base.BEHAVIORS:
    yy = y[beh]
    f_fg = base.fit_logit(Xf, yy, ridge=RIDGE)
    f_ci = base.fit_logit(Xci, yy, ridge=RIDGE)
    f_ci0 = base.fit_logit(Xci0, yy, ridge=RIDGE)
    se_fg, _ = base.cluster_cov(Xf, yy, f_fg["beta"], groups, ridge=RIDGE)
    se_ci, _ = base.cluster_cov(Xci, yy, f_ci["beta"], groups, ridge=RIDGE)
    se_ci0, _ = base.cluster_cov(Xci0, yy, f_ci0["beta"], groups, ridge=RIDGE)
    # LRT for b_call = 0 (F_group nested in call-indicator+F)
    lr_anchor = 2 * (f_ci["loglik"] - f_fg["loglik"])
    # LOEO
    cv_fg = cv_metrics(yy, loeo_predict(Xf, yy, groups))
    cv_ci = cv_metrics(yy, loeo_predict(Xci, yy, groups))
    cv_ci0 = cv_metrics(yy, loeo_predict(Xci0, yy, groups))
    fits[beh] = dict(f_fg=f_fg, f_ci=f_ci, f_ci0=f_ci0, se_fg=se_fg, se_ci=se_ci, se_ci0=se_ci0)
    for name, f, se, k, cv in [
        ("F_group (shipped)", f_fg, se_fg, 3, cv_fg),
        ("call_indicator + F + group", f_ci, se_ci, 4, cv_ci),
        ("call_indicator + group (no F)", f_ci0, se_ci0, 3, cv_ci0),
    ]:
        rows.append(dict(
            behavior=beh, model=name, k=k, loglik=f["loglik"],
            aic=2 * k - 2 * f["loglik"], bic=np.log(len(yy)) * k - 2 * f["loglik"],
            cv_logloss=cv["logloss"], cv_auc=cv["auc"],
            b0=float(f["beta"][0]),
            b_call=(float(f["beta"][1]) if name.startswith("call_indicator") else np.nan),
            se_call=(float(se[1]) if name.startswith("call_indicator") else np.nan),
            bF=(float(f["beta"][2]) if name.startswith("call_indicator") else float(f["beta"][1])),
            seF=(float(se[2]) if name.startswith("call_indicator") else float(se[1])),
            bG=float(f["beta"][-1]),
            lr_anchor=lr_anchor if name == "call_indicator + F + group" else np.nan,
            p_anchor=(float(stats.chi2.sf(lr_anchor, 1)) if name == "call_indicator + F + group" else np.nan),
        ))
cmp = pd.DataFrame(rows)
cmp["delta_bic_vs_shipped"] = cmp["bic"] - cmp.groupby("behavior")["bic"].transform("min")
cmp["delta_cv_vs_shipped"] = cmp["cv_logloss"] - cmp.groupby("behavior")["cv_logloss"].transform("min")
print("=== F_group vs call-indicator models ===")
print(cmp.round(6).to_string(index=False))

# predicted probabilities at the smallest and largest observed call fidelity
print("\n=== within-call predicted P at F_min / F_med / F_max (group z=0) ===")
grad_rows = []
for beh in base.BEHAVIORS:
    f = fits[beh]["f_ci"]
    b = f["beta"]
    for label, fv in (("F_min", fid[is_call].min()), ("F_med", float(np.median(fid[is_call]))), ("F_max", fid[is_call].max())):
        grad_rows.append(dict(behavior=beh, point=label, F=float(fv),
                              p_within_call=float(base.sigmoid(b[0] + b[1] + b[2] * fv)),
                              p_control=float(base.sigmoid(b[0]))))
grad = pd.DataFrame(grad_rows)
print(grad.round(6).to_string(index=False))

# joint distances under the call-indicator parameterisation (properly including b_call)
pmap = base.pmap
gmean, gsd = base.gmean, base.gsd
joint_rows = []
for beh in base.BEHAVIORS:
    b = fits[beh]["f_ci"]["beta"]  # b0, b_call, bF, bG
    z8 = (np.log1p(8) - gmean) / gsd
    for ct in base.CALLS:
        p5 = float(base.fidelity(pmap[ct], 5.0))
        near = float(base.sigmoid(b[0] + b[1] + b[2] * p5 + b[3] * z8))
        target = 0.5 * near
        fthr = (np.log(target / (1 - target)) - b[0] - b[1] - b[3] * z8) / b[2]
        dist = base.distance_from_fidelity(pmap[ct], fthr)
        joint_rows.append(dict(behavior=beh, model="call_indicator", call_type=ct,
                               near_p=near, F_threshold=fthr, distance_m=dist,
                               status=("estimated" if np.isfinite(dist) and 5 <= dist <= 200 else "not_estimable")))
joint_ci = pd.DataFrame(joint_rows)
print("\n=== joint distance under call-indicator (median N=8, 50% criterion) ===")
print(joint_ci.round(6).to_string(index=False))

# compare with the shipped values
shipped = pd.read_csv(OUT / "q2_behavior_joint_summary.csv")
thr = pd.read_csv(OUT / "q2_behavior_joint_thresholds.csv")
thr = thr[(thr.group_scenario == "median") & np.isclose(thr.relative_response_criterion, 0.5)][["behavior", "call_type", "near_behavior_probability", "fidelity_threshold", "distance_m"]]
compare = thr.merge(joint_ci, on=["behavior", "call_type"], suffixes=("_shipped", "_callind"))
compare["delta_distance"] = compare["distance_m_callind"] - compare["distance_m_shipped"]
print("\n=== shipped vs call-indicator joint distances ===")
print(compare.round(6).to_string(index=False))

# ---------------------------------------------------------------- bootstrap tails
boot = pd.read_csv(OUT / "q2_behavior_joint_bootstrap.csv")
params = base.pmap
crit_primary = shipped[(shipped.group_scenario == "median") & np.isclose(shipped.relative_response_criterion, 0.5)][["behavior", "call_type", "distance_m", "status"]]
tail_rows = []
for r in crit_primary.itertuples():
    sub = boot[(boot.behavior == r.behavior) & (boot.call_type == r.call_type) &
               (boot.group_scenario == "median") & np.isclose(boot.relative_response_criterion, 0.5)].copy()
    # recompute the mathematically defined distance for every draw (even outside 5-200)
    def dist_from_row(row):
        return base.distance_from_fidelity(params[row.call_type], row.fidelity_threshold)
    all_d = sub.apply(dist_from_row, axis=1)
    inrange = sub["status"].eq("estimated")
    tail_rows.append(dict(
        behavior=r.behavior, call_type=r.call_type, shipped_distance=r.distance_m,
        n_draws=len(sub), n_inrange=int(inrange.sum()),
        n_above_200=int((all_d > 200).sum()), n_below_5=int((all_d < 5).sum()),
        n_nan=float(np.sum(~np.isfinite(all_d))),
        pct2_5_all=float(np.nanpercentile(all_d, 2.5)),
        pct97_5_all=float(np.nanpercentile(all_d, 97.5)),
        pct2_5_inrange=float(np.nanpercentile(all_d[inrange], 2.5)),
        pct97_5_inrange=float(np.nanpercentile(all_d[inrange], 97.5)),
    ))
tails = pd.DataFrame(tail_rows)
print("\n=== full vs in-range bootstrap percentiles, median/50% rows ===")
print(tails.round(3).to_string(index=False))

out = dict(
    model_comparison=cmp.round(8).to_dict("records"),
    within_call_gradient=grad.round(8).to_dict("records"),
    joint_call_indicator=joint_ci.round(8).to_dict("records"),
    shipped_vs_call_indicator=compare.round(8).to_dict("records"),
    bootstrap_tails=tails.round(8).to_dict("records"),
)
with open(AUD / "identification_extra_results.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2, default=str)
print("\nWROTE", AUD / "identification_extra_results.json")
