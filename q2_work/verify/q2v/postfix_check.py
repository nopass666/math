"""Targeted post-fix recheck of the Q2-F corrections (no full bootstrap)."""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
B = REPO / "q2_work" / "model_v2"
OUT = REPO / "q2_work" / "verify" / "q2v"

out = {}
sel = pd.read_csv(B / "q2_selected_parameters_v2.csv").set_index("call_type")
prof = pd.read_csv(B / "q2_profile_k_v2.csv").set_index("call_type")
det = pd.read_csv(B / "q2_profile_k_detail.csv")
rng = pd.read_csv(B / "q2_profile_distance_ranges.csv")
dt = pd.read_csv(B / "q2_distance_table_v2.csv")
linked = pd.read_csv(B / "q2_behavior_linked_distances_v2.csv")
joint = pd.read_csv(B / "q2_behavior_joint_summary_v2.csv")
ksens = pd.read_csv(B / "q2_behavior_distance_k_sensitivity.csv")
claims = pd.read_csv(B / "q2_claim_checks.csv")
notes = (B / "q2_model_notes_v2.md").read_text(encoding="utf-8")

out["selected"] = {
    ct: {"k_low": float(sel.loc[ct, "k_low"]), "k_high": float(sel.loc[ct, "k_high"]),
         "k_high_unbounded": bool(sel.loc[ct, "k_high_unbounded"]),
         "k_profile_interval": str(sel.loc[ct, "k_profile_interval"]),
         "k_raw_numeric": float(sel.loc[ct, "k_raw_numeric"]),
         "d50_m": float(sel.loc[ct, "d50_m"])}
    for ct in ("flat", "mod", "tv")
}
out["profile_summary"] = {
    ct: {"k_high": float(prof.loc[ct, "k_high"]), "unbounded": bool(prof.loc[ct, "k_high_unbounded"]),
         "n_grid_inside": int(prof.loc[ct, "n_grid_inside"])}
    for ct in ("flat", "mod", "tv")
}
# mod profile at the former discontinuity and at the grid boundary
for k in (4.148700895706621, 4.390172877618189, 49.99999999999999):
    row = det[(det.call_type == "mod") & np.isclose(det.k, k)].iloc[0]
    out.setdefault("mod_profile_rows", []).append(
        {"k_grid": float(row.k), "sse": float(row.sse), "inside": bool(row.inside_95_profile),
         "params": json.loads(row.parameters_json)})
# adjacent-SSE jumps across the whole mod profile
m = det[det.call_type == "mod"].sort_values("k")
jumps = np.abs(np.diff(m.sse.to_numpy(float)))
out["mod_profile_max_adjacent_sse_jump"] = float(jumps.max())
out["mod_profile_max_sse"] = float(m.sse.max())
out["mod_profile_min_sse"] = float(m.sse.min())
out["criterion_mod"] = float(prof.loc["mod", "interval_criterion"])
# tv boundary
tv50 = det[(det.call_type == "tv") & np.isclose(det.k, 50.0)].iloc[0]
out["tv_k50"] = {"sse": float(tv50.sse), "inside": bool(tv50.inside_95_profile),
                 "params": json.loads(tv50.parameters_json)}
# profile distance ranges
out["profile_ranges"] = {}
for _, r in rng.iterrows():
    out["profile_ranges"][f"{r.call_type}|{r.threshold}"] = {
        "low": float(r.profile_low_m), "high": float(r.profile_high_m),
        "n_fits": int(r.n_profile_fits)}
# distance table profile columns consistent with ranges
mis = []
for _, r in dt.iterrows():
    key = f"{r.call_type}|{r.threshold}"
    if abs(float(r.profile_distance_low_m) - out["profile_ranges"][key]["low"]) > 1e-9 or \
       abs(float(r.profile_distance_high_m) - out["profile_ranges"][key]["high"]) > 1e-9:
        mis.append(key)
out["distance_table_vs_profile_ranges_mismatch"] = mis
# labels
out["acoustic_conditioning"] = {
    "linked": linked["acoustic_conditioning"].value_counts().to_dict(),
    "joint": joint["acoustic_conditioning"].value_counts().to_dict(),
}
out["withdrawn"] = {
    "vocal_presentation": linked[linked.behavior == "vocal"]["presentation_status"].value_counts().to_dict(),
    "n_presentation_withdrawn": int((linked["presentation_status"] == "withdrawn").sum()),
}
out["k_sensitivity"] = {
    "shape": list(ksens.shape),
    "groups": {f"{b}|{m}": int(n) for (b, m), n in ksens.groupby(["behavior", "model"]).size().items()},
    "n_censored_range_high": int(ksens["range_high_censored"].sum()),
    "n_censored_range_low": int(ksens["range_low_censored"].sum()),
    "head_up_mod_05": ksens[(ksens.behavior == "head_up") & (ksens.call_type == "mod")
                            & np.isclose(ksens.relative_response_criterion, 0.5)].to_dict("records"),
    "head_up_tv_05": ksens[(ksens.behavior == "head_up") & (ksens.call_type == "tv")
                           & np.isclose(ksens.relative_response_criterion, 0.5)].to_dict("records"),
}
# notes statements
out["notes_flags"] = {
    "both_mod_and_tv_unbounded": bool(re.search(r"both mod and two-voice are unbounded above", notes)),
    "old_mod_bounded_phrase_present": bool(re.search(r"mod reaches k", notes)),
    "not_fully_propagated": bool(re.search(r"not fully acoustic-uncertainty-propagated", notes)),
    "finite_range_lower_bound": bool(re.search(r"finite range shown is a lower bound", notes)),
    "m2_cluster_bic_caveat": bool(re.search(r"neither is a full clustered/composite likelihood", notes)),
    "m9_anchor_justification": bool(re.search(r"left unanchored because the task requires", notes)),
}
# upstream dependency in code (ignore comments/docstrings by checking path string only)
code = "\n".join((B / f).read_text(encoding="utf-8") for f in ("q2_acoustic_v2.py", "run_all.py", "q2_k_sensitivity_v2.py"))
out["upstream_dependency"] = {
    "q2_yazeli_path_in_code": bool(re.search(r"q2 yazeli[\"']\s*/\s*[\"']q2_analysis", code)),
    "upstream_model_count_check_function": "upstream_model_count_check" in code,
    "old_upstream_count_csv_exists": (B / "q2_upstream_model_count_check.csv").exists(),
    "claim_status": claims[claims.claim.str.contains("model comparison")]["status"].iloc[0],
}
# point estimates and CI unchanged vs pre-fix values recorded in verification
out["distance_table_point_ci"] = dt[["call_type", "threshold", "point_distance_m", "ci_low_m", "ci_high_m"]].to_dict("records")

with open(OUT / "postfix_check.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, default=float, ensure_ascii=False)
print(json.dumps(out, indent=2, default=float, ensure_ascii=False))
