"""Compare regenerated q2_analysis CSVs with the committed ones."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
COM = ROOT / "q2 yazeli" / "q2_analysis"
REG = ROOT / "q2_work" / "audit2" / "code_copy" / "q2_analysis"
AUD = ROOT / "q2_work" / "audit2"

KEYCOLS = {
    "q2_behavior_joint_bootstrap.csv": ["draw_id", "behavior", "call_type", "group_scenario", "relative_response_criterion"],
    "q2_behavior_joint_curves.csv": ["call_type", "context", "group_scenario", "group_size", "distance_m"],
    "q2_behavior_joint_thresholds.csv": ["behavior", "call_type", "context", "group_scenario", "relative_response_criterion"],
    "q2_behavior_joint_summary.csv": ["behavior", "call_type", "context", "group_scenario", "relative_response_criterion"],
    "q2_behavior_linked_trials.csv": ["expID", "CallType"],
    "q2_behavior_model_comparison.csv": ["behavior", "candidate"],
    "q2_behavior_parameters.csv": ["behavior", "term"],
    "q2_bootstrap_distances.csv": ["call_type", "rep_id", "threshold"],
    "q2_composite.csv": ["call_type", "rep_id", "distance_m"],
    "q2_composite_weighted.csv": ["call_type", "rep_id", "distance_m"],
    "q2_distance_summary.csv": ["call_type", "distance_m"],
    "q2_distance_table.csv": ["call_type", "threshold"],
    "q2_long.csv": ["call_type", "corr_family", "rep_id", "distance_m"],
    "q2_model_comparison.csv": ["call_type", "model"],
    "q2_model_global_summary.csv": ["model"],
    "q2_model_uncertainty.csv": ["call_type", "threshold"],
    "q2_profile_k.csv": ["call_type"],
    "q2_rank_stability.csv": ["threshold"],
    "q2_ranking.csv": ["threshold", "comparison"],
    "q2_sensitivity_distances.csv": ["scheme", "call_type", "threshold"],
    "q2_sensitivity_parameters.csv": ["scheme", "call_type"],
    "q2_transition_evidence.csv": ["call_type", "distance_m"],
    "q2_weight_schemes.csv": ["scheme"],
}

files = sorted(p.name for p in COM.glob("*.csv"))
rows = []
for name in files:
    rp = REG / name
    if not rp.exists():
        rows.append(dict(file=name, status="MISSING_REGENERATED"))
        continue
    a = pd.read_csv(COM / name, low_memory=False)
    b = pd.read_csv(rp, low_memory=False)
    rec = dict(file=name, n_rows_com=int(len(a)), n_rows_reg=int(len(b)),
               n_cols_com=int(a.shape[1]), n_cols_reg=int(b.shape[1]),
               columns_identical=bool(a.columns.tolist() == b.columns.tolist()))
    if a.columns.tolist() == b.columns.tolist() and len(a) == len(b):
        key = KEYCOLS.get(name)
        if key and all(k in a.columns for k in key):
            a2 = a.sort_values(key).reset_index(drop=True)
            b2 = b.sort_values(key).reset_index(drop=True)
        else:
            a2, b2 = a.reset_index(drop=True), b.reset_index(drop=True)
        num_diffs, obj_diffs, details = [], [], []
        for col in a.columns:
            if pd.api.types.is_bool_dtype(a[col]) or pd.api.types.is_bool_dtype(b[col]):
                ne = int((a2[col].astype(bool) != b2[col].astype(bool)).sum())
                obj_diffs.append(ne)
                if ne:
                    details.append(f"{col}: {ne} bool mismatches")
            elif pd.api.types.is_numeric_dtype(a[col]) and pd.api.types.is_numeric_dtype(b[col]):
                da = (a2[col] - b2[col]).abs()
                md = float(np.nanmax(da)) if da.notna().any() else 0.0
                num_diffs.append(md)
                if md > 1e-9:
                    details.append(f"{col}: max|d|={md:.3g}, n>1e-9={int((da > 1e-9).sum())}")
            else:
                ne = int((a2[col].astype(str) != b2[col].astype(str)).sum())
                obj_diffs.append(ne)
                if ne:
                    details.append(f"{col}: {ne} string mismatches")
        rec.update(
            status="COMPARED",
            max_abs_numeric_diff=float(max(num_diffs) if num_diffs else 0.0),
            n_numeric_cols=int(len(num_diffs)),
            n_string_mismatches=int(sum(obj_diffs)),
            details=details[:8],
        )
    else:
        rec["status"] = "SHAPE_OR_COLUMN_MISMATCH"
    rows.append(rec)

cmp = pd.DataFrame(rows)
print(cmp[["file", "status", "n_rows_com", "n_rows_reg", "max_abs_numeric_diff", "n_string_mismatches"]].to_string(index=False))
print("\nDETAILS")
for r in cmp.to_dict("records"):
    if r["status"] != "COMPARED" or r.get("details"):
        print(r["file"], r.get("status"), r.get("details"))
with open(AUD / "repro_compare.json", "w", encoding="utf-8") as fh:
    json.dump(cmp.to_dict("records"), fh, indent=2, default=str)
print("\nWROTE", AUD / "repro_compare.json")
