"""Task 13: Fisher exact tests for structural presence, with odds ratios
and 95% confidence intervals.

For the six presence/absence comparisons (F02 and pulse rate, three pairs
each) we report the two-sided Fisher p, the uncorrected odds ratio, and a
Woolf 95% CI.  When any cell is zero the CI uses the Haldane-Anscombe 0.5
correction applied to all four cells; the uncorrected OR is then reported
as 0, inf or undefined in a separate note.

BH is applied over the six presence tests, matching q1_structural_tests.csv.

Output
    q1_structural_or.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from scipy import stats

import q1_common as c

PAIRS = [("flat", "mod"), ("flat", "tv"), ("mod", "tv")]
Z = 1.959963984540054


def or_ci(a: int, b: int, c_: int, d: int):
    """Uncorrected OR, Haldane-corrected OR and Woolf 95% CI."""
    cells = [a, b, c_, d]
    if all(v > 0 for v in cells):
        or_raw = (a * d) / (b * c_)
        note = ""
        aa, bb, cc, dd = a, b, c_, d
        corrected = False
    else:
        if a * d > 0 and b * c_ == 0:
            or_raw = float("inf")
        elif b * c_ > 0 and a * d == 0:
            or_raw = 0.0
        else:
            or_raw = float("nan")
        if a == 0 and c_ == 0:
            note = ("both groups structurally all-absent; OR not "
                    "interpretable; Haldane-Anscombe 0.5 correction applied "
                    "for the CI only")
        elif a == 0 or c_ == 0:
            note = ("one group structurally all-absent; Haldane-Anscombe 0.5 "
                    "correction applied to all cells")
        else:
            note = ("zero cell; Haldane-Anscombe 0.5 correction applied to "
                    "all cells")
        aa, bb, cc, dd = a + 0.5, b + 0.5, c_ + 0.5, d + 0.5
        corrected = True
    or_ha = (aa * dd) / (bb * cc)
    se = np.sqrt(1.0 / aa + 1.0 / bb + 1.0 / cc + 1.0 / dd)
    lo = float(np.exp(np.log(or_ha) - Z * se))
    hi = float(np.exp(np.log(or_ha) + Z * se))
    return or_raw, float(or_ha), lo, hi, corrected, note


def main() -> int:
    df = c.load_data()
    rows = []
    for measure, flag in (("F02", "has_F02"), ("PulseRate", "has_pulse")):
        for a, b in PAIRS:
            na = int((df["CallType"] == a).sum())
            nb = int((df["CallType"] == b).sum())
            pa = int(df.loc[df["CallType"] == a, flag].sum())
            pb = int(df.loc[df["CallType"] == b, flag].sum())
            table = [[pa, na - pa], [pb, nb - pb]]
            _, p = stats.fisher_exact(table, alternative="two-sided")
            or_raw, or_ha, lo, hi, corrected, note = or_ci(
                pa, na - pa, pb, nb - pb)
            rows.append({
                "measure": measure,
                "group_a": a, "group_b": b,
                "n_a": na, "n_b": nb,
                "present_a": pa, "present_b": pb,
                "pct_a": round(100 * pa / na, 4),
                "pct_b": round(100 * pb / nb, 4),
                "odds_ratio_raw": or_raw,
                "odds_ratio_ha": round(or_ha, 6),
                "ci_low": round(lo, 8),
                "ci_high": round(hi, 8),
                "p_raw": float(p),
                "p_bh": np.nan,
                "ci_method": "Woolf" + (" + Haldane 0.5" if corrected else ""),
                "note": note,
            })

    for r, q in zip(rows, c.bh_adjust([r["p_raw"] for r in rows])):
        r["p_bh"] = float(q)

    out = pd.DataFrame(rows)
    for col in ("p_raw", "p_bh"):
        out[col] = out[col].map(lambda x: f"{x:.6g}")
    for col in ("odds_ratio_raw", "odds_ratio_ha", "ci_low", "ci_high"):
        out[col] = out[col].map(
            lambda x: "" if (isinstance(x, float) and np.isnan(x)) else
            ("inf" if x == float("inf") else f"{x:.8g}"))
    c.write_csv(out, "q1_structural_or.csv")

    # consistency check against q1_structural_tests.csv
    ref = pd.read_csv(c.ANALYSIS_DIR / "q1_structural_tests.csv")
    ref = ref[ref["test"] == "fisher_presence"]
    diffs = []
    for _, r in ref.iterrows():
        hit = out[(out["measure"] == r["measure"])
                  & (out["group_a"] == r["group_a"])
                  & (out["group_b"] == r["group_b"])]
        if len(hit):
            diffs.append(abs(float(hit.iloc[0]["p_raw"]) - float(r["p_raw"])))
    print(f"max |p_raw - q1_structural_tests.csv| = {max(diffs):.3e} "
          f"over {len(diffs)} tests")
    print(out[["measure", "group_a", "group_b", "odds_ratio_ha",
               "ci_low", "ci_high"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
