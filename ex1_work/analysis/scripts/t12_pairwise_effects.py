"""Task 12: pairwise Mann-Whitney effects with raw and BH p, Cliff's delta.

One row per comparison:
  * 18 continuous comparisons (6 measures x 3 pairs);
  * 3 high-mode Fpeak comparisons (calls with Fpeak >= 500 Hz), BH within 3;
  * PulseRate mod vs tv (the only comparable numeric pulse-rate pair).

The 18 continuous comparisons plus PulseRate mod-vs-tv form the 19-test
legacy MWU family used elsewhere in the package; BH is applied within that
family.  High-mode Fpeak pairs are a separate 3-test family.

Output
    q1_pairwise_effects.csv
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


def mwu_row(measure: str, subset: str, a: str, b: str,
            xa: np.ndarray, xb: np.ndarray, family: str) -> dict:
    r = stats.mannwhitneyu(xa, xb, alternative="two-sided")
    u = float(r.statistic)
    delta = float(2.0 * u / (len(xa) * len(xb)) - 1.0)
    if delta > 0:
        direction = f"{a} > {b}"
    elif delta < 0:
        direction = f"{b} > {a}"
    else:
        direction = "tie"
    return {
        "measure": measure,
        "subset": subset,
        "group_a": a,
        "group_b": b,
        "n_a": len(xa),
        "n_b": len(xb),
        "U": round(u, 4),
        "p_raw": float(r.pvalue),
        "p_bh": np.nan,
        "cliff_delta": round(delta, 6),
        "direction": direction,
        "family": family,
    }


def main() -> int:
    df = c.load_data()
    rows = []

    # ---- 18 continuous comparisons (+ PulseRate mod vs tv) ---------------
    for m in c.CONTINUOUS:
        for a, b in PAIRS:
            xa = df.loc[df["CallType"] == a, m].dropna().to_numpy(dtype=float)
            xb = df.loc[df["CallType"] == b, m].dropna().to_numpy(dtype=float)
            rows.append(mwu_row(m, "all", a, b, xa, xb, "continuous_19"))

    pm = df.loc[(df["CallType"] == "mod") & df["PulseRate"].notna(),
                "PulseRate"].to_numpy(dtype=float)
    pt = df.loc[(df["CallType"] == "tv") & df["PulseRate"].notna(),
                "PulseRate"].to_numpy(dtype=float)
    rows.append(mwu_row("PulseRate", "measurable_mod_tv", "mod", "tv",
                        pm, pt, "continuous_19"))

    fam = [r for r in rows if r["family"] == "continuous_19"]
    for r, q in zip(fam, c.bh_adjust([r["p_raw"] for r in fam])):
        r["p_bh"] = float(q)

    # ---- high-mode Fpeak comparisons (Fpeak >= 500 Hz) -------------------
    high = df[df["Fpeak"] >= c.LOW_FPEAK_HZ]
    high_rows = []
    for a, b in PAIRS:
        xa = high.loc[high["CallType"] == a, "Fpeak"].to_numpy(dtype=float)
        xb = high.loc[high["CallType"] == b, "Fpeak"].to_numpy(dtype=float)
        high_rows.append(mwu_row("Fpeak", "high_mode_ge500Hz", a, b, xa, xb,
                                 "fpeak_high_3"))
    for r, q in zip(high_rows, c.bh_adjust([r["p_raw"] for r in high_rows])):
        r["p_bh"] = float(q)
    rows.extend(high_rows)

    out = pd.DataFrame(rows)
    for col in ("p_raw", "p_bh"):
        out[col] = out[col].map(lambda x: f"{x:.6g}" if pd.notna(x) else "")
    # keep numeric columns readable but precise enough to reproduce tests
    out["cliff_delta"] = out["cliff_delta"].map(lambda x: f"{x:.6f}")
    c.write_csv(out, "q1_pairwise_effects.csv")

    # ---- reconciliation against the committed legacy table --------------
    committed = pd.read_csv(c.REPO_ROOT / "2026APMCM_C_Q1Q3" / "data_derived"
                            / "q1_tests.csv")
    diffs = []
    for _, r in committed.iterrows():
        if pd.isna(r["p_raw"]) or r["test"] != "mannwhitney":
            continue
        name = {"duration": "Duration"}.get(r["measure"], r["measure"])
        hit = out[(out["measure"] == name) & (out["subset"] == "all")
                  & (out["group_a"] == r["group_a"])
                  & (out["group_b"] == r["group_b"])]
        if len(hit):
            diffs.append(abs(float(hit.iloc[0]["p_raw"]) - float(r["p_raw"])))
    print(f"max |p_raw - committed q1_tests.csv MWU| = {max(diffs):.3e} "
          f"over {len(diffs)} comparisons")
    print(out.groupby("family").size().to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
