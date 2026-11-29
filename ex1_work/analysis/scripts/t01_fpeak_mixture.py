"""Task 1: Fpeak is a two-mode mixture; the flat-vs-mod difference is a
difference in mixture proportions, not a shift of the high-frequency mode.

Outputs
    q1_fpeak_mixture.csv
    figures/F_fpeak_mixture.pdf
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from scipy import stats

import q1_common as c


def wilson_ci(k: int, n: int, z: float = 1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (float(centre - half), float(centre + half))


def main() -> int:
    plt = c.apply_style()
    df = c.load_data()
    types = c.CLASSES

    summary_rows = []
    for t in types:
        sub = df[df["CallType"] == t]
        low = sub[sub["low_fpeak"]]
        high = sub[~sub["low_fpeak"]]
        lo, hi = wilson_ci(len(low), len(sub))
        summary_rows.append({
            "section": "summary",
            "call_type": t,
            "n": len(sub),
            "n_low": len(low),
            "pct_low": round(100.0 * len(low) / len(sub), 4),
            "pct_low_ci_low": round(100.0 * lo, 4),
            "pct_low_ci_high": round(100.0 * hi, 4),
            "n_high": len(high),
            "median_high": round(float(high["Fpeak"].median()), 4),
            "q1_high": round(float(high["Fpeak"].quantile(0.25)), 4),
            "q3_high": round(float(high["Fpeak"].quantile(0.75)), 4),
            "n_fund_peak": int(sub["fundamental_peak"].sum()),
            "pct_fund_peak": round(100.0 * sub["fundamental_peak"].mean(), 4),
            "test": "", "group_a": "", "group_b": "", "p_raw": "",
            "p_bh": "", "note": f"Fpeak < {c.LOW_FPEAK_HZ:.0f} Hz = low mode; "
                                f"|Fpeak/F01-1| <= {c.FUNDAMENTAL_TOL:.0%} = "
                                f"fundamental-peak",
        })

    # Fisher exact tests on the low-mode proportions (3 pairwise tests, BH)
    fisher_rows = []
    pairs = [("flat", "mod"), ("flat", "tv"), ("mod", "tv")]
    for a, b in pairs:
        la = int(df.loc[df["CallType"] == a, "low_fpeak"].sum())
        lb = int(df.loc[df["CallType"] == b, "low_fpeak"].sum())
        na = int((df["CallType"] == a).sum())
        nb = int((df["CallType"] == b).sum())
        table = [[la, na - la], [lb, nb - lb]]
        odds, p = stats.fisher_exact(table, alternative="two-sided")
        fisher_rows.append({"section": "fisher_low_prop", "call_type": "",
                            "n": na + nb, "n_low": la + lb, "pct_low": "",
                            "n_high": "", "median_high": "", "q1_high": "",
                            "q3_high": "", "n_fund_peak": "", "pct_fund_peak": "",
                            "test": "fisher_exact", "group_a": a, "group_b": b,
                            "p_raw": float(p), "p_bh": np.nan,
                            "note": f"low-mode calls {la}/{na} vs {lb}/{nb}; "
                                    f"odds ratio {odds:.6g}"})
    pv = [r["p_raw"] for r in fisher_rows]
    for r, q in zip(fisher_rows, c.bh_adjust(pv)):
        r["p_bh"] = float(q)

    # Mann-Whitney U on the high-mode locations only (3 tests, BH)
    mwu_rows = []
    for a, b in pairs:
        xa = df.loc[(df["CallType"] == a) & ~df["low_fpeak"], "Fpeak"]
        xb = df.loc[(df["CallType"] == b) & ~df["low_fpeak"], "Fpeak"]
        res = stats.mannwhitneyu(xa, xb, alternative="two-sided")
        mwu_rows.append({"section": "mwu_high_mode", "call_type": "",
                         "n": len(xa) + len(xb), "n_low": "", "pct_low": "",
                         "n_high": "", "median_high": "", "q1_high": "",
                         "q3_high": "", "n_fund_peak": "", "pct_fund_peak": "",
                         "test": "mannwhitney_u", "group_a": a, "group_b": b,
                         "p_raw": float(res.pvalue), "p_bh": np.nan,
                         "note": f"high-mode n = {len(xa)} vs {len(xb)}; "
                                 f"Cliff delta "
                                 f"{c.cliffs_delta(xa, xb):+.4f}"})
    pv = [r["p_raw"] for r in mwu_rows]
    for r, q in zip(mwu_rows, c.bh_adjust(pv)):
        r["p_bh"] = float(q)

    out = pd.DataFrame(summary_rows + fisher_rows + mwu_rows)
    c.write_csv(out, "q1_fpeak_mixture.csv")

    per_call = pd.DataFrame({
        "call_index": df["call_index"].to_numpy(),
        "call_type": df["CallType"].to_numpy(),
        "F01_Hz": df["F01"].to_numpy(),
        "Fpeak_Hz": df["Fpeak"].to_numpy(),
        "Fpeak_over_F01": df["fpeak_ratio"].round(8).to_numpy(),
        "low_fpeak_lt500": df["low_fpeak"].astype(int).to_numpy(),
        "fundamental_peak_5pct": df["fundamental_peak"].astype(int).to_numpy(),
    }).sort_values("call_index")
    c.write_csv(per_call, "q1_fpeak_per_call.csv")

    # ------------------------------------------------------------------
    # figure
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(12.4, 4.0))

    # (a) Fpeak distribution with the a-priori threshold
    ax = axes[0]
    bins = np.arange(0, 1350, 50)
    for t in types:
        vals = df.loc[df["CallType"] == t, "Fpeak"]
        ax.hist(vals, bins=bins, density=True, histtype="step", linewidth=1.6,
                color=c.COLORS[t], linestyle=c.LINESTYLES[t],
                label=f"{t} (n={len(vals)})")
    ax.axvline(c.LOW_FPEAK_HZ, color=c.sci_style.MUTED, linewidth=1.0,
               linestyle="--")
    ax.text(c.LOW_FPEAK_HZ + 12, ax.get_ylim()[1] * 0.92,
            "500 Hz", fontsize=8, color=c.sci_style.MUTED)
    ax.set_xlabel("Fpeak (Hz)")
    ax.set_ylabel("Density")
    ax.set_title("Fpeak is bimodal in every call type")
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(axis="y", alpha=0.5)
    c.soften(ax)
    c.panel_label(ax, "a")

    # (b) low-mode proportions with Wilson CIs
    ax = axes[1]
    x = np.arange(len(types))
    for i, t in enumerate(types):
        row = next(r for r in summary_rows if r["call_type"] == t)
        yerr = np.array([[row["pct_low"] - row["pct_low_ci_low"]],
                         [row["pct_low_ci_high"] - row["pct_low"]]])
        ax.bar(i, row["pct_low"], width=0.58, color=c.COLORS[t],
               edgecolor="white", linewidth=0.6, yerr=yerr, capsize=2,
               error_kw={"ecolor": c.sci_style.TEXT, "elinewidth": 1.0,
                         "capthick": 1.0})
        ax.text(i + 0.10, row["pct_low"] + 2.0,
                f"{row['n_low']}/{row['n']}", ha="left", fontsize=8,
                color=c.sci_style.TEXT)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{t}" for t in types])
    ax.set_ylabel("Calls in low-Fpeak mode (%)")
    ax.set_ylim(0, 60)
    ax.set_title("Mixture proportion differs (Fisher exact)")
    ax.grid(axis="y", alpha=0.5)
    # bracket annotations for the two significant Fisher tests
    ann = [("flat", "mod", fisher_rows[0]["p_raw"], 46, 50),
           ("flat", "tv", fisher_rows[1]["p_raw"], 54, 56)]
    for a, b, p, y, h in ann:
        ia, ib = types.index(a), types.index(b)
        # short bracket hooks outside the bar edges: clear of the error bars,
        # the n labels and the shaded bar tops
        xa, xb = ia - 0.30, ib + 0.30
        ax.plot([xa, xa, xb, xb], [y - 4.0, y, y, y - 4.0],
                color=c.sci_style.MUTED, linewidth=0.8)
        ax.text((ia + ib) / 2, y + 1.0, f"p={p:.3f}", ha="center", fontsize=7.5,
                color=c.sci_style.MUTED)
    c.soften(ax)
    c.panel_label(ax, "b")

    # (c) Fpeak vs F01, with the +-5% fundamental band
    ax = axes[2]
    f01 = np.linspace(200, 360, 200)
    ax.fill_between(f01, f01 * (1 - c.FUNDAMENTAL_TOL),
                    f01 * (1 + c.FUNDAMENTAL_TOL), color=c.FILLS["flat"],
                    alpha=0.45, linewidth=0, label="Fpeak = F01 +-5%")
    for t in types:
        sub = df[df["CallType"] == t]
        ax.scatter(sub["F01"], sub["Fpeak"], s=16, color=c.COLORS[t],
                   marker=c.MARKERS[t], edgecolor="white", linewidth=0.3,
                   alpha=0.85, label=t)
    ax.plot(f01, f01, color=c.sci_style.MUTED, linewidth=0.8,
            linestyle="--")
    ax.set_xlabel("F01 (Hz)")
    ax.set_ylabel("Fpeak (Hz)")
    ax.set_xlim(200, 360)
    ax.set_ylim(150, 1350)
    ax.set_title("21/108 peaks collapse onto F01")
    ax.legend(fontsize=7.5, loc="upper left")
    ax.grid(alpha=0.35)
    c.soften(ax)
    c.panel_label(ax, "c")

    fig.suptitle("Fpeak mixture: the flat-vs-modulated difference is a "
                 "proportion effect, not a location shift", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    c.savefig(fig, "F_fpeak_mixture.pdf")
    plt.close(fig)

    # console summary used when checking the numbers
    print("\nlow-mode shares: " + ", ".join(
        f"{r['call_type']} {r['n_low']}/{r['n']} ({r['pct_low']:.1f}%)"
        for r in summary_rows))
    print("high-mode medians: " + ", ".join(
        f"{r['call_type']} {r['median_high']:.1f}" for r in summary_rows))
    print("fundamental-peak counts: " + ", ".join(
        f"{r['call_type']} {r['n_fund_peak']}" for r in summary_rows))
    for r in fisher_rows + mwu_rows:
        print(f"{r['section']:16s} {r['group_a']}-{r['group_b']:4s} "
              f"p={r['p_raw']:.6g} p_bh={r['p_bh']:.6g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
