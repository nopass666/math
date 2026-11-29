import os
import pandas as pd
import numpy as np

BASE = r"c:\Users\admin\Desktop\亚太杯\math\q2_work\model_v2"

def show(name, n=30):
    print("\n" + "=" * 100)
    print(name)
    print("=" * 100)
    df = pd.read_csv(os.path.join(BASE, name))
    print("shape:", df.shape)
    return df

# linked distances
d = show("q2_behavior_linked_distances_v2.csv")
print("status counts:\n", d["status"].value_counts(dropna=False))
print("presentation counts:\n", d["presentation_status"].value_counts(dropna=False))
cols = ["behavior", "model", "call_type", "group_scenario", "relative_response_criterion",
        "near_probability", "fidelity_threshold", "distance_m", "status", "presentation_status"]
print(d[(d.group_scenario == "median") & np.isclose(d.relative_response_criterion, 0.5)][cols].to_string(index=False))

# reconciliation
r = show("q2_behavior_link_reconciliation.csv")
print(r.to_string(index=False))

# joint summary
s = show("q2_behavior_joint_summary_v2.csv")
print("n_draws distribution:\n", s["n_draws"].describe())
print("valid_fraction distribution:\n", s["valid_fraction"].describe())
print("state sums:\n", s[["n_below_acoustic_floor","n_above_acoustic_ceiling","n_distance_below_5m",
                          "n_distance_above_200m","n_nonpositive_fidelity_slope","n_no_fidelity_term",
                          "n_fit_failed","n_estimated"]].sum())
key = s[(s.group_size == 8) & (s.relative_response_criterion == 0.5)]
print("\n50% median-group rows:\n", key[["bootstrap_unit","behavior","model","call_type","point_distance_m",
      "n_draws","n_usable","valid_fraction","n_estimated","n_nonpositive_fidelity_slope",
      "n_below_acoustic_floor","n_distance_above_200m","ci_low_m","ci_high_m","ci_low_censored",
      "ci_high_censored","ci_low_inrange_m","ci_high_inrange_m"]].to_string(index=False))

# joint bootstrap raw
b = show("q2_behavior_joint_bootstrap_v2.csv")
print("columns:", list(b.columns))
print("bootstrap_unit counts:\n", b["bootstrap_unit"].value_counts())
print("status counts:\n", b["status"].value_counts(dropna=False))
print("draw_id range by unit:\n", b.groupby("bootstrap_unit")["draw_id"].agg(["min","max","nunique"]))
# unique draws per unit x behavior x model x call x criterion
g = b.groupby(["bootstrap_unit","behavior","model","call_type","relative_response_criterion"]).size()
print("group sizes: min/max", g.min(), g.max(), "n groups", len(g))
print("n_estimated by behavior/model (expID):")
print(b[b.bootstrap_unit=="expID"].groupby(["behavior","model"])["status"].value_counts().unstack(fill_value=0).to_string())

# claim checks
for nm in ["q2_claim_checks.csv", "q2_data02_claim_checks.csv", "q2_upstream_model_count_check.csv",
           "q2_upstream_candidate_bic.csv", "q2_profile_k_v2.csv", "q2_profile_distance_ranges.csv",
           "q2_observed_256m.json"]:
    print("\n" + "=" * 100)
    print(nm)
    p = os.path.join(BASE, nm)
    if nm.endswith(".json"):
        print(open(p).read())
    else:
        print(pd.read_csv(p).to_string(index=False))

# complete vs equal
c = show("q2_complete_vs_equal_check.csv")
print(c.head().to_string())
print("nan equal:", int(c["equal_fisher"].isna().sum()), "nan complete:", int(c["complete_fisher"].isna().sum()))
both = c.dropna(subset=["equal_fisher","complete_fisher"])
print("max abs diff:", float((both["complete_fisher"]-both["equal_fisher"]).abs().max()), "both rows:", len(both))

# model form distances
m = show("q2_model_form_distances_v2.csv")
print(m[["call_type","model","n_parameters","sse_weighted","distance_t50_m","distance_t60_m","distance_t70_m"]].to_string(index=False))

# gap
g2 = show("q2_distance_gap_sensitivity.csv")
print(g2.to_string(index=False))
