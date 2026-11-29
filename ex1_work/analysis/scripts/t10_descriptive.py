"""Task 10: extended descriptive table (8 measures x 3 call types).

Columns give mean +- SD [min-max], median [IQR], per-cell n and n_missing,
Kruskal-Wallis p (raw and BH over the 6 testable measures), epsilon-squared,
pairwise BH-adjusted Mann-Whitney p, and the low-Fpeak mixture proportion.
Structural cells are written as "--" with an explicit reason; nothing is
imputed.

Outputs
    q1_descriptive_extended.csv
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

    # Kruskal-Wallis for the six fully measured continuous variables
    kw = {}
    for m in c.CONTINUOUS:
        groups = [df.loc[df["CallType"] == t, m].to_numpy(dtype=float)
                  for t in types]
        h = stats.kruskal(*groups)
        kw[m] = {"H": float(h.statistic), "p": float(h.pvalue)}
    kw_p_bh = dict(zip(c.CONTINUOUS,
                       c.bh_adjust([kw[m]["p"] for m in c.CONTINUOUS])))

    # Pairwise Mann-Whitney for every comparable numeric pair; the legacy
    # family is the 19 non-blank MWU tests (18 from the six continuous
    # measures + PulseRate mod vs tv), BH over that family.
    mwu = {}
    for m in c.CONTINUOUS:
        for a, b in pairs:
            xa = df.loc[df["CallType"] == a, m].to_numpy(dtype=float)
            xb = df.loc[df["CallType"] == b, m].to_numpy(dtype=float)
            r = stats.mannwhitneyu(xa, xb, alternative="two-sided")
            mwu[(m, a, b)] = {"U": float(r.statistic), "p": float(r.pvalue)}
    pm = df.loc[(df["CallType"] == "mod") & df["PulseRate"].notna(),
                "PulseRate"].to_numpy(dtype=float)
    pt = df.loc[(df["CallType"] == "tv") & df["PulseRate"].notna(),
                "PulseRate"].to_numpy(dtype=float)
    r = stats.mannwhitneyu(pm, pt, alternative="two-sided")
    mwu[("PulseRate", "mod", "tv")] = {"U": float(r.statistic),
                                      "p": float(r.pvalue)}
    keys = list(mwu.keys())
    for k, q in zip(keys, c.bh_adjust([mwu[k]["p"] for k in keys])):
        mwu[k]["p_bh"] = float(q)

    rows = []
    for m in c.MEASURES8:
        for t in types:
            sub = df[df["CallType"] == t]
            vals = sub[m].dropna().to_numpy(dtype=float)
            row = {
                "measure": m, "feature_group": c.FEATURE_GROUP[m],
                "call_type": t, "n": len(vals),
                "n_missing": int(sub[m].isna().sum()),
                "mean": "--", "sd": "--", "min": "--", "max": "--",
                "median": "--", "q1": "--", "q3": "--",
                "mean_sd_range": "--", "median_iqr": "--",
                "kw_p_raw": "", "kw_p_bh": "", "epsilon_sq": "",
                "posthoc_vs_flat_bh": "", "posthoc_vs_mod_bh": "",
                "posthoc_vs_tv_bh": "", "test_note": "",
            }
            if len(vals) > 0:
                row.update({
                    "mean": round(float(vals.mean()), 4),
                    "sd": round(float(vals.std(ddof=1)), 4) if len(vals) > 1 else "",
                    "min": round(float(vals.min()), 4),
                    "max": round(float(vals.max()), 4),
                    "median": round(float(np.median(vals)), 4),
                    "q1": round(float(np.quantile(vals, 0.25)), 4),
                    "q3": round(float(np.quantile(vals, 0.75)), 4),
                })
                if len(vals) > 1:
                    row["mean_sd_range"] = (
                        f"{vals.mean():.4g} +- {vals.std(ddof=1):.4g} "
                        f"[{vals.min():.4g}-{vals.max():.4g}]")
                else:
                    row["mean_sd_range"] = f"{vals[0]:.4g} (single call)"
                row["median_iqr"] = (
                    f"{np.median(vals):.4g} "
                    f"[{np.quantile(vals, 0.25):.4g}-"
                    f"{np.quantile(vals, 0.75):.4g}]")

            if m in c.CONTINUOUS:
                row["kw_p_raw"] = f"{kw[m]['p']:.6g}"
                row["kw_p_bh"] = f"{kw_p_bh[m]:.6g}"
                row["epsilon_sq"] = f"{c.epsilon_squared(kw[m]['H'], len(df), 3):.6g}"
                for other in types:
                    if other == t:
                        row[f"posthoc_vs_{other}_bh"] = "--"
                    else:
                        a, b = ((t, other) if (m, t, other) in mwu
                                else (other, t))
                        row[f"posthoc_vs_{other}_bh"] = f"{mwu[(m, a, b)]['p_bh']:.6g}"
                row["test_note"] = ("KW over 3 groups (BH over 6 measures); "
                                    "pairwise two-sided MWU (BH over the 19 "
                                    "non-blank MWU tests)")
            elif m == "F02":
                row["kw_p_raw"] = "--"
                row["kw_p_bh"] = "--"
                row["epsilon_sq"] = "--"
                for other in types:
                    row[f"posthoc_vs_{other}_bh"] = "--"
                if t == "tv":
                    row["test_note"] = ("F02 defined only in two-voice; "
                                        "single group, KW not defined. "
                                        "24/24 tv calls have a second "
                                        "fundamental; 84/84 flat+mod do not.")
                else:
                    row["test_note"] = ("structural absence: flat and mod "
                                        "calls have no second voice/fundamental "
                                        "(0/84). Not imputed.")
            elif m == "PulseRate":
                row["kw_p_raw"] = "--"
                row["kw_p_bh"] = "--"
                row["epsilon_sq"] = "--"
                for other in types:
                    row[f"posthoc_vs_{other}_bh"] = "--"
                if t == "flat":
                    row["test_note"] = ("structural absence: flat calls have no "
                                        "amplitude modulation, so PulseRate is "
                                        "not defined (0/44). Not imputed.")
                elif t == "mod":
                    row["posthoc_vs_tv_bh"] = f"{mwu[('PulseRate','mod','tv')]['p_bh']:.6g}"
                    row["test_note"] = ("34/40 measurable (6 unmeasurable); "
                                        "3-group KW not defined because flat "
                                        "is structurally 0. Numeric MWU vs tv: "
                                        f"p_raw={mwu[('PulseRate','mod','tv')]['p']:.6g}, "
                                        f"p_bh(19 MWU family)="
                                        f"{mwu[('PulseRate','mod','tv')]['p_bh']:.6g}")
                else:
                    row["posthoc_vs_mod_bh"] = f"{mwu[('PulseRate','mod','tv')]['p_bh']:.6g}"
                    row["test_note"] = ("20/24 measurable (4 unmeasurable); "
                                        "3-group KW not defined because flat "
                                        "is structurally 0. Numeric MWU vs mod: "
                                        f"p_raw={mwu[('PulseRate','mod','tv')]['p']:.6g}, "
                                        f"p_bh(19 MWU family)="
                                        f"{mwu[('PulseRate','mod','tv')]['p_bh']:.6g}")
            rows.append(row)

    # ---- low-mode Fpeak proportion block ---------------------------------
    low = df["low_fpeak"]
    fisher_low = {}
    for a, b in pairs:
        la = int(((df["CallType"] == a) & low).sum())
        lb = int(((df["CallType"] == b) & low).sum())
        na = int((df["CallType"] == a).sum())
        nb = int((df["CallType"] == b).sum())
        _, p = stats.fisher_exact([[la, na - la], [lb, nb - lb]],
                                  alternative="two-sided")
        fisher_low[(a, b)] = float(p)
    pvals_low = [fisher_low[k] for k in pairs]
    bh_low = dict(zip(pairs, c.bh_adjust(pvals_low)))
    for t in types:
        n = int((df["CallType"] == t).sum())
        k = int(((df["CallType"] == t) & low).sum())
        prop = k / n
        se = np.sqrt(prop * (1 - prop) / n)
        row = {
            "measure": "Fpeak_low_mode(<500Hz)",
            "feature_group": "mixture", "call_type": t,
            "n": k, "n_missing": "--",
            "mean": round(prop, 6), "sd": round(float(se), 6),
            "min": "--", "max": "--", "median": "--", "q1": "--", "q3": "--",
            "mean_sd_range": f"{100*prop:.1f}% ({k}/{n}) +- {100*se:.1f} pp",
            "median_iqr": "--", "kw_p_raw": "--", "kw_p_bh": "--",
            "epsilon_sq": "--",
            "posthoc_vs_flat_bh": "", "posthoc_vs_mod_bh": "",
            "posthoc_vs_tv_bh": "",
            "test_note": ("proportion of calls with Fpeak < 500 Hz; sd = "
                          "binomial SE; pairwise two-sided Fisher exact, BH "
                          "over 3 tests"),
        }
        for other in types:
            if other == t:
                row[f"posthoc_vs_{other}_bh"] = "--"
            else:
                a, b = (t, other) if (t, other) in bh_low else (other, t)
                row[f"posthoc_vs_{other}_bh"] = f"{bh_low[(a, b)]:.6g}"
        rows.append(row)

    out = pd.DataFrame(rows)
    c.write_csv(out, "q1_descriptive_extended.csv")

    # reconciliation against the committed q1_tests.csv (read-only check)
    committed = pd.read_csv(c.REPO_ROOT / "2026APMCM_C_Q1Q3" / "data_derived"
                            / "q1_tests.csv")
    diffs = []
    for _, r in committed.iterrows():
        if pd.isna(r["p_raw"]):
            continue
        name = {"duration": "Duration"}.get(r["measure"], r["measure"])
        if r["test"] == "kruskal":
            mine = kw[name]["p"]
        else:
            mine = mwu[(name, r["group_a"], r["group_b"])]["p"]
        diffs.append(abs(mine - r["p_raw"]))
    print(f"max |p_raw - committed q1_tests.csv| = {max(diffs):.3e} "
          f"over {len(diffs)} tests")
    print("KW p (BH): " + ", ".join(
        f"{m} {kw[m]['p']:.4g} ({kw_p_bh[m]:.4g})" for m in c.CONTINUOUS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
