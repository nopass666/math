"""Joint bootstrap integrity audit for q2_behavior_joint_bootstrap_v2.csv.

Checks every draw is present, state counts are explicit, valid_fraction is
correct, and independently recomputes the interval-censored quantiles from the
stated rule.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
BASE = REPO / "q2_work" / "model_v2"
OUT = REPO / "q2_work" / "verify" / "q2v"

boot = pd.read_csv(BASE / "q2_behavior_joint_bootstrap_v2.csv")
summ = pd.read_csv(BASE / "q2_behavior_joint_summary_v2.csv")
linked = pd.read_csv(BASE / "q2_behavior_linked_distances_v2.csv")

out = {}
out["rows"] = int(len(boot))
out["columns"] = list(boot.columns)
out["units"] = boot["bootstrap_unit"].value_counts().to_dict()
out["draw_id_nunique"] = boot.groupby("bootstrap_unit")["draw_id"].nunique().to_dict()
out["draw_id_minmax"] = boot.groupby("bootstrap_unit")["draw_id"].agg(["min", "max"]).to_dict()

group_cols = ["bootstrap_unit", "behavior", "model", "call_type", "relative_response_criterion"]
groups = boot.groupby(group_cols, sort=False)
sizes = groups.size()
out["n_groups"] = int(len(sizes))
out["group_size_min"] = int(sizes.min())
out["group_size_max"] = int(sizes.max())
out["expected_rows"] = int(1000 * 54 + 500 * 54)

# every draw id present exactly once per group?
missing = []
for key, sub in groups:
    expected = 1000 if key[0] == "expID" else 500
    ids = sub["draw_id"].to_numpy()
    if len(ids) != expected or len(np.unique(ids)) != expected:
        missing.append({"group": key, "n": int(len(ids)), "n_unique": int(len(np.unique(ids)))})
out["groups_with_missing_or_dup_draws"] = missing

# state vocabulary
out["status_counts"] = boot["status"].value_counts().to_dict()
status_cols = {
    "estimated": "n_estimated",
    "below_acoustic_floor": "n_below_acoustic_floor",
    "above_acoustic_ceiling": "n_above_acoustic_ceiling",
    "distance_below_5m": "n_distance_below_5m",
    "distance_above_200m": "n_distance_above_200m",
    "not_estimable_nonpositive_fidelity_slope": "n_nonpositive_fidelity_slope",
    "not_estimable_no_fidelity_term": "n_no_fidelity_term",
    "behavior_fit_failed": "n_fit_failed",
    "acoustic_fit_failed": "n_fit_failed",
}

# recompute summary fields and censored quantiles independently
def quantiles(sub):
    values = sub["distance_raw_m"].to_numpy(float)
    states = sub["status"].to_numpy(object)
    n = len(values)
    excluded = np.isin(states, [
        "fit_failed", "behavior_fit_failed", "acoustic_fit_failed", "not_estimable",
        "not_estimable_nonpositive_fidelity_slope", "not_estimable_no_fidelity_term"])
    left = (~excluded) & np.isin(states, ["above_acoustic_ceiling", "distance_below_5m"])
    right = (~excluded) & np.isin(states, ["below_acoustic_floor", "distance_above_200m"])
    interior = (~excluded) & ~left & ~right & np.isfinite(values)
    usable = interior | left | right
    mapped = values.copy()
    mapped[left] = 5.0
    mapped[right] = 200.0
    uv = mapped[usable]
    res = {"n_total": n, "n_usable": int(uv.size), "n_interior": int(interior.sum()),
           "n_left": int(left.sum()), "n_right": int(right.sum()),
           "valid_fraction": float(uv.size / n) if n else 0.0,
           "ci_low": np.nan, "ci_high": np.nan, "ci_low_censored": False, "ci_high_censored": False,
           "ci_low_inrange": np.nan, "ci_high_inrange": np.nan}
    if uv.size:
        lo = float(np.quantile(uv, 0.025)); hi = float(np.quantile(uv, 0.975))
        lf = float(left.sum() / uv.size); rf = float(right.sum() / uv.size)
        if lf >= 0.025:
            lo = 5.0
        if rf >= 0.025:
            hi = 200.0
        res.update(ci_low=lo, ci_high=hi, ci_low_censored=bool(lf >= 0.025),
                   ci_high_censored=bool(rf >= 0.025))
        if interior.sum():
            res["ci_low_inrange"] = float(np.quantile(values[interior], 0.025))
            res["ci_high_inrange"] = float(np.quantile(values[interior], 0.975))
    return res, res["n_usable"], res["n_left"], res["n_right"]

mismatch = []
state_mismatch = []
quant_mismatch = []
for key, sub in groups:
    unit, behavior, model, call, crit = key
    row = summ[(summ.bootstrap_unit == unit) & (summ.behavior == behavior) & (summ.model == model)
               & (summ.call_type == call) & np.isclose(summ.relative_response_criterion, crit)]
    if len(row) != 1:
        mismatch.append({"group": key, "summary_rows": int(len(row))})
        continue
    r = row.iloc[0]
    if int(r["n_draws"]) != len(sub):
        mismatch.append({"group": key, "n_draws": int(r["n_draws"]), "csv_rows": int(len(sub))})
    # state counts
    excepted = sub["status"].value_counts().to_dict()
    if int(r["n_estimated"]) != excepted.get("estimated", 0):
        state_mismatch.append({"group": key, "field": "n_estimated", "summary": int(r["n_estimated"]), "csv": excepted.get("estimated", 0)})
    for st, col in status_cols.items():
        if col == "n_fit_failed":
            continue
        if int(r[col]) != excepted.get(st, 0):
            state_mismatch.append({"group": key, "field": col, "summary": int(r[col]), "csv": excepted.get(st, 0)})
    if int(r["n_fit_failed"]) != excepted.get("behavior_fit_failed", 0) + excepted.get("acoustic_fit_failed", 0):
        state_mismatch.append({"group": key, "field": "n_fit_failed", "summary": int(r["n_fit_failed"])})
    # quantiles
    res, nu, nl, nr = quantiles(sub)
    if abs(float(r["valid_fraction"]) - res["valid_fraction"]) > 1e-12:
        quant_mismatch.append({"group": key, "field": "valid_fraction", "summary": float(r["valid_fraction"]), "mine": res["valid_fraction"]})
    for f in ("ci_low_m", "ci_high_m", "ci_low_inrange_m", "ci_high_inrange_m"):
        mine = {"ci_low_m": res["ci_low"], "ci_high_m": res["ci_high"],
                "ci_low_inrange_m": res["ci_low_inrange"], "ci_high_inrange_m": res["ci_high_inrange"]}[f]
        sv = float(r[f]); mv = float(mine) if mine is not None else np.nan
        if not ((np.isnan(sv) and np.isnan(mv)) or abs(sv - mv) < 1e-9):
            quant_mismatch.append({"group": key, "field": f, "summary": sv, "mine": mv})
    if bool(r["ci_high_censored"]) != res["ci_high_censored"] or bool(r["ci_low_censored"]) != res["ci_low_censored"]:
        quant_mismatch.append({"group": key, "field": "censored_flags",
                               "summary": [bool(r["ci_low_censored"]), bool(r["ci_high_censored"])],
                               "mine": [res["ci_low_censored"], res["ci_high_censored"]]})
out["summary_group_mismatch"] = mismatch
out["state_count_mismatches"] = state_mismatch
out["quantile_mismatches"] = quant_mismatch

# state total conservation
tot = sum(int(summ[c].sum()) for c in ["n_estimated", "n_below_acoustic_floor", "n_above_acoustic_ceiling",
                                       "n_distance_below_5m", "n_distance_above_200m",
                                       "n_nonpositive_fidelity_slope", "n_no_fidelity_term", "n_fit_failed"])
out["state_total_vs_rows"] = {"state_total": int(tot), "csv_rows": int(len(boot))}

# acoustic draws consistent within unit/draw/call
ac = boot.drop_duplicates(subset=["bootstrap_unit", "draw_id", "call_type"])[
    ["bootstrap_unit", "draw_id", "call_type", "acoustic_k", "acoustic_d50", "acoustic_L", "acoustic_U",
     "acoustic_256_support", "acoustic_fit_ok"]]
out["acoustic_unique_rows"] = int(len(ac))
out["acoustic_256_support_counts"] = {
    f"{u}|{c}|{s}": int(v)
    for (u, c, s), v in ac.groupby(["bootstrap_unit", "call_type"])["acoustic_256_support"].value_counts().items()
}
out["acoustic_k_summary"] = {}
for (unit, ct), g in ac.groupby(["bootstrap_unit", "call_type"]):
    out["acoustic_k_summary"][f"{unit}|{ct}"] = {
        "min": float(g.acoustic_k.min()), "q025": float(g.acoustic_k.quantile(0.025)),
        "median": float(g.acoustic_k.median()), "q975": float(g.acoustic_k.quantile(0.975)),
        "max": float(g.acoustic_k.max()), "n": int(len(g)),
    }

# point distances in summary vs linked table median rows
point_mismatch = []
for key, sub in groups:
    unit, behavior, model, call, crit = key
    row = summ[(summ.bootstrap_unit == unit) & (summ.behavior == behavior) & (summ.model == model)
               & (summ.call_type == call) & np.isclose(summ.relative_response_criterion, crit)].iloc[0]
    lr = linked[(linked.behavior == behavior) & (linked.model == model) & (linked.call_type == call)
                & (linked.group_scenario == "median") & np.isclose(linked.relative_response_criterion, crit)].iloc[0]
    if not ((np.isnan(row["point_distance_m"]) and np.isnan(lr["distance_m"]))
            or abs(float(row["point_distance_m"]) - float(lr["distance_m"])) < 1e-9):
        point_mismatch.append({"group": key, "summary": row["point_distance_m"], "linked": lr["distance_m"]})
out["point_distance_mismatch"] = point_mismatch

# explicit state columns present with zero categories
out["state_columns_present"] = {c: (c in summ.columns) for c in [
    "n_above_acoustic_ceiling", "n_distance_below_5m", "n_distance_above_200m",
    "n_nonpositive_fidelity_slope", "n_no_fidelity_term", "n_fit_failed", "valid_fraction"]}
out["zero_state_columns"] = {c: int(summ[c].sum()) for c in [
    "n_above_acoustic_ceiling", "n_distance_below_5m", "n_fit_failed"]}

# Specific note example rows
examples = {}
for unit, b, m, ct in [("PlaybackTrack", "head_up", "shipped_F_group", "mod"),
                       ("expID", "head_up", "shipped_F_group", "mod"),
                       ("expID", "vocal", "call_indicator_F_group", "flat")]:
    r = summ[(summ.bootstrap_unit == unit) & (summ.behavior == b) & (summ.model == m)
             & (summ.call_type == ct) & (summ.group_size == 8) & np.isclose(summ.relative_response_criterion, 0.5)].iloc[0]
    examples[f"{unit}|{b}|{m}|{ct}"] = {
        "n_draws": int(r["n_draws"]), "valid_fraction": float(r["valid_fraction"]),
        "n_estimated": int(r["n_estimated"]), "n_nonpositive": int(r["n_nonpositive_fidelity_slope"]),
        "n_below_floor": int(r["n_below_acoustic_floor"]), "n_above_200": int(r["n_distance_above_200m"]),
        "ci_low": float(r["ci_low_m"]), "ci_high": float(r["ci_high_m"]),
        "ci_high_censored": bool(r["ci_high_censored"]), "ci_high_inrange": float(r["ci_high_inrange_m"]),
        "ci_rule": str(r["ci_rule"]),
    }
out["note_examples"] = examples

with open(OUT / "joint_check.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, default=float, ensure_ascii=False)

print(json.dumps({k: v for k, v in out.items() if k not in ("acoustic_k_summary",)}, indent=2, default=float, ensure_ascii=False)[:6000])
print("\nacoustic k summary:")
print(json.dumps(out["acoustic_k_summary"], indent=2, default=float))
