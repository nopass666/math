"""Task 4: structural presence/absence tests for F02 and PulseRate.

F02 exists only in two-voice calls; PulseRate is structurally absent in flat
calls and unmeasurable in 6 mod + 4 tv calls.  A three-group Kruskal-Wallis
test is therefore not defined for either variable.  Presence/absence is tested
with Fisher exact tests; the one comparable numeric subset (PulseRate,
mod vs tv) is tested with Mann-Whitney U.  Nothing is imputed.

Outputs
    q1_structural_tests.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from scipy import stats

import q1_common as c


def main() -> int:
    df = c.load_data()
    types = c.CLASSES
    pairs = [("flat", "mod"), ("flat", "tv"), ("mod", "tv")]
    rows = []

    # ---- presence / absence, Fisher exact ---------------------------------
    fisher_rows = []
    for measure in ["F02", "PulseRate"]:
        pres = df[measure].notna()
        for a, b in pairs:
            na = int((df["CallType"] == a).sum())
            nb = int((df["CallType"] == b).sum())
            pa = int(((df["CallType"] == a) & pres).sum())
            pb = int(((df["CallType"] == b) & pres).sum())
            table = [[pa, na - pa], [pb, nb - pb]]
            odds, p = stats.fisher_exact(table, alternative="two-sided")
            fisher_rows.append({
                "measure": measure, "test": "fisher_presence",
                "group_a": a, "group_b": b, "n_a": na, "n_b": nb,
                "present_a": pa, "present_b": pb,
                "pct_a": round(100.0 * pa / na, 4),
                "pct_b": round(100.0 * pb / nb, 4),
                "statistic": odds, "p_raw": float(p), "p_bh": np.nan,
                "p_bh_legacy_19mwu": "",
                "effect_size": "", "effect_name": "fisher_odds_ratio",
                "note": "two-sided Fisher exact on presence/absence",
            })
    for r, q in zip(fisher_rows, c.bh_adjust([r["p_raw"] for r in fisher_rows])):
        r["p_bh"] = float(q)
    rows.extend(fisher_rows)

    # ---- the only comparable numeric PulseRate subset ---------------------
    pm = df.loc[(df["CallType"] == "mod") & df["PulseRate"].notna(), "PulseRate"]
    pt = df.loc[(df["CallType"] == "tv") & df["PulseRate"].notna(), "PulseRate"]
    res = stats.mannwhitneyu(pm, pt, alternative="two-sided")
    # Legacy BH family: the 6 continuous measures x 3 pairs plus this numeric
    # PulseRate test = the 19 non-blank Mann-Whitney tests of q1_tests.csv.
    legacy_pvals = []
    for measure in c.CONTINUOUS:
        for a, b in pairs:
            xa = df.loc[df["CallType"] == a, measure].to_numpy(dtype=float)
            xb = df.loc[df["CallType"] == b, measure].to_numpy(dtype=float)
            legacy_pvals.append(float(stats.mannwhitneyu(
                xa, xb, alternative="two-sided").pvalue))
    legacy_pvals.append(float(res.pvalue))
    pulse_legacy_bh = float(c.bh_adjust(legacy_pvals)[-1])
    rows.append({
        "measure": "PulseRate", "test": "mannwhitney_numeric",
        "group_a": "mod", "group_b": "tv", "n_a": len(pm), "n_b": len(pt),
        "present_a": len(pm), "present_b": len(pt), "pct_a": "", "pct_b": "",
        "statistic": float(res.statistic), "p_raw": float(res.pvalue),
        "p_bh": float(res.pvalue),  # only one test in this structural family
        "p_bh_legacy_19mwu": pulse_legacy_bh,
        "effect_size": c.cliffs_delta(pm, pt), "effect_name": "cliffs_delta",
        "note": f"numeric comparison is possible only here; p_bh within this "
                f"structural family = raw p (one test). BH over the 19 "
                f"non-blank MWU tests (6 continuous x 3 pairs + this test) "
                f"gives p_bh_legacy_19mwu={pulse_legacy_bh:.6g}.",
    })

    # ---- explicitly record why the three-group KW is undefined ------------
    rows.append({
        "measure": "F02", "test": "kruskal_not_defined", "group_a": "",
        "group_b": "", "n_a": "", "n_b": "", "present_a": "", "present_b": "",
        "pct_a": "", "pct_b": "", "statistic": "", "p_raw": "", "p_bh": "",
        "p_bh_legacy_19mwu": "",
        "effect_size": "", "effect_name": "",
        "note": "F02 is structurally absent in all 44 flat and all 40 mod "
                "calls; only tv (24/24) has a second fundamental. A 3-group "
                "rank test would require imputing 84 values; not done.",
    })
    rows.append({
        "measure": "PulseRate", "test": "kruskal_not_defined", "group_a": "",
        "group_b": "", "n_a": "", "n_b": "", "present_a": "", "present_b": "",
        "pct_a": "", "pct_b": "", "statistic": "", "p_raw": "", "p_bh": "",
        "p_bh_legacy_19mwu": "",
        "effect_size": "", "effect_name": "",
        "note": "PulseRate is structurally absent in all 44 flat calls "
                "(no AM), and unmeasurable in 6/40 mod + 4/24 tv calls. "
                "A 3-group rank test is not defined; no imputation.",
    })

    # ---- descriptive context for the one populated cell -------------------
    f02 = df.loc[df["F02"].notna(), "F02"]
    rows.append({
        "measure": "F02", "test": "descriptive_tv_only", "group_a": "tv",
        "group_b": "", "n_a": len(f02), "n_b": "", "present_a": len(f02),
        "present_b": "", "pct_a": 100.0, "pct_b": "",
        "statistic": float(f02.median()), "p_raw": "", "p_bh": "",
        "p_bh_legacy_19mwu": "",
        "effect_size": float(f02.quantile(0.75) - f02.quantile(0.25)),
        "effect_name": "IQR_Hz",
        "note": f"tv F02: median {f02.median():.1f} Hz, IQR "
                f"[{f02.quantile(0.25):.1f}, {f02.quantile(0.75):.1f}], "
                f"range [{f02.min():.1f}, {f02.max():.1f}]",
    })

    out = pd.DataFrame(rows)
    c.write_csv(out, "q1_structural_tests.csv")

    print("presence tests:")
    for r in fisher_rows:
        print(f"  {r['measure']:9s} {r['group_a']}-{r['group_b']:4s} "
              f"{r['present_a']}/{r['n_a']} vs {r['present_b']}/{r['n_b']} "
              f"p={r['p_raw']:.3g} p_bh={r['p_bh']:.3g}")
    print(f"PulseRate mod vs tv MWU: U={res.statistic:.1f}, "
          f"p={res.pvalue:.6f}, delta={c.cliffs_delta(pm, pt):+.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
