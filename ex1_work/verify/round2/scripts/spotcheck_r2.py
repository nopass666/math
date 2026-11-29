"""Spot-check 12 new rows of the updated 96-row Appendix A.

Claims transcribed from EX1_REPORT.md (revised) and compared against the named
CSVs; independent of the authors' check_outputs.py.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
A = REPO / "ex1_work/analysis"
X = REPO / "ex1_work/crosswalk"
OUT = REPO / "ex1_work/verify/round2/spotcheck_r2.csv"

rows = []


def rec(tid, claim, value, ok, source):
    rows.append({"T_id": tid, "claimed": claim, "from_csv": value,
                 "match": "PASS" if ok else "FAIL", "source": source})


def close(a, b, tol=1e-6):
    return abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b)))


# T64b near-field F from q1_curves
cur = pd.read_csv(X / "q1_curves.csv")
g = cur.set_index(["call_type", "distance_m"])["fidelity"]
vals = [g[("flat", 4.0)], g[("flat", 8.0)], g[("flat", 16.0)],
        g[("mod", 4.0)], g[("mod", 8.0)], g[("mod", 16.0)], g[("tv", 4.0)]]
rec("T64b", "0.8581;0.8472;0.8235;0.8297;0.8280;0.8239;0.7672",
    ";".join(f"{v:.4f}" for v in vals),
    all(close(v, w, 1e-4) for v, w in zip(vals, [0.8581, 0.8472, 0.8235, 0.8297, 0.8280, 0.8239, 0.7672])),
    "q1_curves.fidelity")

# T77a E max abs diff
val = pd.read_csv(X / "validation.csv")
e_row = val[val.check.str.startswith("E(d)")].iloc[0]
rec("T77a", "4.9913e-05", f"{float(e_row.max_abs_diff):.6e}",
    close(e_row.max_abs_diff, 4.9913e-5, 1e-4), "validation.E(d)")

# T78/T79/T80 pairwise
pw = pd.read_csv(A / "q1_pairwise_effects.csv")


def prow(meas, subset, a, b):
    return pw[(pw.measure == meas) & (pw.subset == subset) &
              (pw.group_a == a) & (pw.group_b == b)].iloc[0]


r = prow("Fpeak", "all", "flat", "mod")
rec("T78", "1240; 0.00128195; 0.0243571; 0.409091",
    f"{r.U:.0f}; {r.p_raw}; {r.p_bh}; {r.cliff_delta}",
    close(r.U, 1240) and close(r.p_raw, 0.00128195) and close(r.p_bh, 0.0243571) and close(r.cliff_delta, 0.409091),
    "q1_pairwise_effects.Fpeak flat-mod")
r = prow("F01", "all", "flat", "tv")
rec("T79", "737.5; 0.00729473; 0.0618154; 0.396780",
    f"{r.U}; {r.p_raw}; {r.p_bh}; {r.cliff_delta}",
    close(r.U, 737.5) and close(r.p_raw, 0.00729473) and close(r.p_bh, 0.0618154) and close(r.cliff_delta, 0.396780),
    "q1_pairwise_effects.F01 flat-tv")
r = prow("Fpeak", "high_mode_ge500Hz", "flat", "mod")
rec("T80", "0.139767; 0.419301; 0.220000",
    f"{r.p_raw}; {r.p_bh}; {r.cliff_delta}",
    close(r.p_raw, 0.139767) and close(r.p_bh, 0.419301) and close(r.cliff_delta, 0.220000),
    "q1_pairwise_effects.high-mode flat-mod")

# T81/T81b/T81c/T82 structural OR
so = pd.read_csv(A / "q1_structural_or.csv")


def orow(meas, a, b):
    return so[(so.measure == meas) & (so.group_a == a) & (so.group_b == b)].iloc[0]


r = orow("F02", "flat", "tv")
rec("T81", "0.000229; 4.41e-06; 0.011919",
    f"{float(r.odds_ratio_ha):.6g}; {float(r.ci_low):.6g}; {float(r.ci_high):.8g}",
    close(r.odds_ratio_ha, 0.000229, 1e-3) and close(r.ci_low, 4.41e-6, 1e-3) and close(r.ci_high, 0.011919, 1e-4),
    "q1_structural_or.F02 flat-tv")
r = orow("PulseRate", "flat", "mod")
rec("T81b", "0.002117; 1.153e-04; 0.038883; 0.002466; 1.268e-04; 0.047990",
    f"{float(r.odds_ratio_ha):.6g}; {float(r.ci_low):.6g}; {float(r.ci_high):.6g}; "
    f"{float(orow('PulseRate','flat','tv').odds_ratio_ha):.6g}; "
    f"{float(orow('PulseRate','flat','tv').ci_low):.6g}; "
    f"{float(orow('PulseRate','flat','tv').ci_high):.6g}",
    close(r.odds_ratio_ha, 0.002117, 1e-3) and close(r.ci_low, 1.153e-4, 1e-3)
    and close(r.ci_high, 0.038883, 1e-4) and close(orow("PulseRate", "flat", "tv").odds_ratio_ha, 0.002466, 1e-3)
    and close(orow("PulseRate", "flat", "tv").ci_low, 1.268e-4, 1e-3)
    and close(orow("PulseRate", "flat", "tv").ci_high, 0.047990, 1e-4),
    "q1_structural_or.PulseRate flat")
r = orow("F02", "mod", "tv")
rec("T81c", "0.000252; 4.84e-06; 0.013110",
    f"{float(r.odds_ratio_ha):.6g}; {float(r.ci_low):.6g}; {float(r.ci_high):.6g}",
    close(r.odds_ratio_ha, 0.000252, 1e-3) and close(r.ci_low, 4.84e-6, 1e-3) and close(r.ci_high, 0.013110, 1e-4),
    "q1_structural_or.F02 mod-tv")
r = orow("PulseRate", "mod", "tv")
rec("T82", "1.133333; 0.284992; 4.506953",
    f"{float(r.odds_ratio_ha):.6f}; {float(r.ci_low):.6f}; {float(r.ci_high):.7f}",
    close(r.odds_ratio_ha, 1.133333) and close(r.ci_low, 0.284992) and close(r.ci_high, 4.506953),
    "q1_structural_or.PulseRate mod-tv")

# T83 cluster CI
rc = pd.read_csv(A / "q1_rule_cluster_ci.csv")
cl = rc[rc.scheme == "date_cluster_bootstrap"].iloc[0]
rec("T83", "0.910111; 0.987346; 10000; 16",
    f"{float(cl.ci_low):.6f}; {float(cl.ci_high):.6f}; {int(cl.n_boot)}; {int(cl.n_dates)}",
    close(cl.ci_low, 0.910111) and close(cl.ci_high, 0.987346) and int(cl.n_boot) == 10000 and int(cl.n_dates) == 16,
    "q1_rule_cluster_ci")

# T84/T85/T85a information
inf = pd.read_csv(A / "q1_information.csv").set_index("feature")
rec("T84", "1.067939; 0.529706; 0.436464",
    f"{float(inf.loc['has_F02','H_C_nats']):.6f}; {float(inf.loc['has_F02','MI_nats']):.6f}; {float(inf.loc['has_pulse','MI_nats']):.6f}",
    close(inf.loc["has_F02", "H_C_nats"], 1.067939) and close(inf.loc["has_F02", "MI_nats"], 0.529706)
    and close(inf.loc["has_pulse", "MI_nats"], 0.436464), "q1_information")
rec("T85", "0.090849; 0.078681; 0.013927",
    f"{float(inf.loc['F01','MI_nats']):.6f}; {float(inf.loc['Fpeak','MI_nats']):.6f}; {float(inf.loc['Duration','MI_nats']):.6f}",
    close(inf.loc["F01", "MI_nats"], 0.090849) and close(inf.loc["Fpeak", "MI_nats"], 0.078681)
    and close(inf.loc["Duration", "MI_nats"], 0.013927), "q1_information")
rec("T85a", "0.496008; 0.408697; 0.085069",
    f"{float(inf.loc['has_F02','NMI']):.6f}; {float(inf.loc['has_pulse','NMI']):.6f}; {float(inf.loc['F01','NMI']):.6f}",
    close(inf.loc["has_F02", "NMI"], 0.496008) and close(inf.loc["has_pulse", "NMI"], 0.408697)
    and close(inf.loc["F01", "NMI"], 0.085069), "q1_information")

# T86 crosswalk E256
cw = pd.read_csv(X / "q1_crosswalk.csv").set_index("call_type")
rec("T86", "0.0946; 0.1487; 0.1824",
    "; ".join(f"{float(cw.loc[t,'E_256']):.4f}" for t in ["flat", "mod", "tv"]),
    all(close(cw.loc[t, "E_256"], v, 1e-4) for t, v in [("flat", 0.0946), ("mod", 0.1487), ("tv", 0.1824)]),
    "q1_crosswalk.E_256")

out = pd.DataFrame(rows)
out.to_csv(OUT, index=False)
print(out.to_string())
print(f"\n{len(out)} checks; {int((out.match=='FAIL').sum())} FAIL")
print(f"[write] {OUT}")
