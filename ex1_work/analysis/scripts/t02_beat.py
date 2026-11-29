"""Task 2: F02 is a second fundamental, not a harmonic; the two-voice pulse
rate is consistent with a beat between the two close fundamentals.

Outputs
    q1_beat.csv
    figures/F_beat.pdf
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from scipy import stats

import q1_common as c

N_PERM_BEAT = 10000


def main() -> int:
    plt = c.apply_style()
    df = c.load_data()
    tv = df[df["CallType"] == "tv"].copy()
    mod = df[df["CallType"] == "mod"].copy()

    ratio = tv["F02"] / tv["F01"]
    both = tv.dropna(subset=["F02", "PulseRate"]).copy()
    delta = (both["F02"] - both["F01"]).to_numpy(dtype=float)
    pulse = both["PulseRate"].to_numpy(dtype=float)
    diff = delta - pulse

    rows = []

    def add(section, analysis, value="", n="", statistic_name="",
            ci_low="", ci_high="", p="", p_bh="", note="", group_a="",
            group_b=""):
        rows.append({"section": section, "analysis": analysis,
                     "group_a": group_a, "group_b": group_b, "n": n,
                     "statistic_name": statistic_name,
                     "value": value, "ci_low": ci_low, "ci_high": ci_high,
                     "p_value": p, "p_bh": p_bh, "note": note})

    # ---- F02 / F01 ratio: never a harmonic --------------------------------
    add("ratio", "F02/F01_min", float(ratio.min()), len(ratio),
        note="tv only (F02 defined only in two-voice)")
    add("ratio", "F02/F01_median", float(ratio.median()), len(ratio))
    add("ratio", "F02/F01_mean", float(ratio.mean()), len(ratio))
    add("ratio", "F02/F01_max", float(ratio.max()), len(ratio))
    add("ratio", "F02/F01_iqr_low", float(ratio.quantile(0.25)), len(ratio))
    add("ratio", "F02/F01_iqr_high", float(ratio.quantile(0.75)), len(ratio))
    add("ratio", "calls_with_ratio_ge_1.5", int((ratio >= 1.5).sum()), len(ratio),
        note="a true second harmonic would sit at 2.0")

    # ---- Delta versus PulseRate -------------------------------------------
    add("delta", "F02-F01_min", float(delta.min()), len(delta))
    add("delta", "F02-F01_median", float(np.median(delta)), len(delta))
    add("delta", "F02-F01_mean", float(delta.mean()), len(delta))
    add("delta", "F02-F01_q1", float(np.quantile(delta, 0.25)), len(delta))
    add("delta", "F02-F01_q3", float(np.quantile(delta, 0.75)), len(delta))
    add("delta", "F02-F01_max", float(delta.max()), len(delta))
    add("pulse", "PulseRate_median", float(np.median(pulse)), len(pulse))
    add("pulse", "PulseRate_q1", float(np.quantile(pulse, 0.25)), len(pulse))
    add("pulse", "PulseRate_q3", float(np.quantile(pulse, 0.75)), len(pulse))
    add("pulse", "PulseRate_mean", float(pulse.mean()), len(pulse))

    add("agreement", "mean_absolute_difference", float(np.mean(np.abs(diff))),
        len(delta), note="|Delta - PulseRate| in Hz")
    add("agreement", "median_absolute_difference",
        float(np.median(np.abs(diff))), len(delta))
    add("agreement", "max_absolute_difference", float(np.max(np.abs(diff))),
        len(delta))
    add("agreement", "calls_within_5Hz", int((np.abs(diff) <= 5).sum()),
        len(delta), note="agreement within 5 Hz")

    rho, p_rho = stats.spearmanr(delta, pulse)
    r, p_r = stats.pearsonr(delta, pulse)
    add("association", "spearman_rho", float(rho), len(delta),
        "spearman", p=float(p_rho))
    add("association", "pearson_r", float(r), len(delta), "pearson",
        p=float(p_r))

    lr = stats.linregress(pulse, delta)
    tcrit = stats.t.ppf(0.975, len(delta) - 2)
    slope_lo = lr.slope - tcrit * lr.stderr
    slope_hi = lr.slope + tcrit * lr.stderr
    r2 = lr.rvalue ** 2
    add("regression", "slope_Hz_per_Hz", float(lr.slope), len(delta),
        "ols Delta ~ PulseRate", ci_low=float(slope_lo),
        ci_high=float(slope_hi), p=float(lr.pvalue),
        note=f"intercept {lr.intercept:.4f} Hz")
    add("regression", "r_squared", float(r2), len(delta), "ols",
        note="Pearson r^2, not adjusted")

    # bootstrap CI for R^2 and mean absolute difference
    rng = np.random.default_rng(c.SEED)
    idx = rng.integers(0, len(delta), size=(c.N_BOOT, len(delta)))
    r2_boot = np.empty(c.N_BOOT)
    mad_boot = np.empty(c.N_BOOT)
    for b, ii in enumerate(idx):
        rr = stats.pearsonr(delta[ii], pulse[ii]).statistic
        r2_boot[b] = rr ** 2
        mad_boot[b] = np.mean(np.abs(delta[ii] - pulse[ii]))
    add("regression", "r_squared_boot_ci_low",
        float(np.quantile(r2_boot, 0.025)), len(delta),
        note="2000-call percentile bootstrap")
    add("regression", "r_squared_boot_ci_high",
        float(np.quantile(r2_boot, 0.975)), len(delta))
    add("agreement", "mad_boot_ci_low", float(np.quantile(mad_boot, 0.025)),
        len(delta))
    add("agreement", "mad_boot_ci_high", float(np.quantile(mad_boot, 0.975)),
        len(delta))

    # ---- permutation tests: random pairing of PulseRate within tv ---------
    prng = np.random.default_rng(c.PERM_SEED)
    null_rho = np.empty(N_PERM_BEAT)
    null_mad = np.empty(N_PERM_BEAT)
    null_r2 = np.empty(N_PERM_BEAT)
    for i in range(N_PERM_BEAT):
        perm = prng.permutation(pulse)
        rr = stats.spearmanr(delta, perm).statistic
        null_rho[i] = rr
        null_mad[i] = np.mean(np.abs(delta - perm))
        null_r2[i] = stats.pearsonr(delta, perm).statistic ** 2
    p_rho_perm, n_rho = c.permutation_p(float(rho), null_rho, greater=True)
    p_mad_perm, n_mad = c.permutation_p(float(np.mean(np.abs(diff))),
                                       null_mad, greater=False)
    p_r2_perm, n_r2 = c.permutation_p(float(r2), null_r2, greater=True)
    add("permutation", "spearman_rho", float(rho), len(delta),
        "observed", p=p_rho_perm,
        note=f"{N_PERM_BEAT} permutations of PulseRate within tv; "
             f"{n_rho} null rho >= observed")
    add("permutation", "mean_absolute_difference",
        float(np.mean(np.abs(diff))), len(delta), "observed", p=p_mad_perm,
        note=f"{n_mad} null MAD <= observed (one-sided better-than-chance)")
    add("permutation", "r_squared", float(r2), len(delta), "observed",
        p=p_r2_perm, note=f"{n_r2} null R2 >= observed")
    add("permutation", "null_spearman_95th",
        float(np.quantile(null_rho, 0.95)), N_PERM_BEAT, "null quantile")
    add("permutation", "null_mad_5th", float(np.quantile(null_mad, 0.05)),
        N_PERM_BEAT, "null quantile")

    # ---- compare Delta with the mod / tv PulseRate distributions ----------
    pm = mod["PulseRate"].dropna().to_numpy(dtype=float)
    res = stats.mannwhitneyu(delta, pm, alternative="two-sided")
    add("comparison", "delta_tv_vs_pulse_mod", float(np.median(delta)),
        len(delta), "mannwhitney_u", p=float(res.pvalue),
        note=f"mod PulseRate median {np.median(pm):.4f} Hz; Cliff delta "
             f"{c.cliffs_delta(delta, pm):+.4f}",
        group_a="delta_tv", group_b="pulse_mod")
    # Delta and PulseRate are paired within the same 20 tv calls
    try:
        w = stats.wilcoxon(delta, pulse, alternative="two-sided")
        add("comparison", "delta_tv_vs_pulse_tv", float(np.median(delta)),
            len(delta), "wilcoxon_signed_rank", p=float(w.pvalue),
            note=f"paired within the same {len(delta)} tv calls; median "
                 f"difference {np.median(delta - pulse):.4f} Hz",
            group_a="delta_tv", group_b="pulse_tv")
    except ValueError as exc:
        add("comparison", "delta_tv_vs_pulse_tv", float(np.median(delta)),
            len(delta), "wilcoxon_signed_rank", note=str(exc))
    ks = stats.ks_2samp(delta, pm)
    add("comparison", "delta_tv_vs_pulse_mod_ks", float(ks.statistic),
        len(delta), "ks_2samp", p=float(ks.pvalue),
        group_a="delta_tv", group_b="pulse_mod")

    out = pd.DataFrame(rows)
    c.write_csv(out, "q1_beat.csv")

    # ------------------------------------------------------------------
    # figure
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(12.4, 4.0))

    # (a) ratio distribution: not a harmonic
    ax = axes[0]
    ax.hist(ratio, bins=np.arange(1.0, 1.35, 0.02), color=c.COLORS["tv"],
            edgecolor="white", linewidth=0.6, alpha=0.92)
    ax.axvline(1.0, color=c.sci_style.MUTED, linestyle="--", linewidth=1.0,
               label="same frequency (1.0)")
    ax.axvline(2.0, color=c.COLORS["mod"], linestyle=":", linewidth=1.4,
               label="second harmonic (2.0)")
    ax.set_xlim(0.95, 2.1)
    ax.set_xlabel("F02 / F01")
    ax.set_ylabel("Two-voice calls")
    ax.set_title("F02/F01 = 1.07-1.25: not a harmonic")
    ax.legend(fontsize=7.5, loc="upper center")
    ax.grid(axis="y", alpha=0.5)
    ax.text(1.55, ax.get_ylim()[1] * 0.72,
            f"median {ratio.median():.3f}", ha="center", fontsize=8,
            color=c.sci_style.TEXT)
    c.soften(ax)
    c.panel_label(ax, "a")

    # (b) Delta versus PulseRate
    ax = axes[1]
    ax.scatter(pulse, delta, s=18, color=c.COLORS["tv"], marker=c.MARKERS["tv"],
               edgecolor="white", linewidth=0.4, zorder=3,
               label=f"tv calls with both (n={len(delta)})")
    lim = [10, 55]
    ax.plot(lim, lim, color=c.sci_style.MUTED, linestyle="--", linewidth=1.0,
            label="Delta = PulseRate")
    xx = np.linspace(min(pulse) - 2, max(pulse) + 2, 50)
    ax.plot(xx, lr.intercept + lr.slope * xx, color=c.COLORS["mod"],
            linestyle="-.", linewidth=1.6,
            label=f"OLS (slope {lr.slope:.2f}, R2={r2:.2f})")
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_xlabel("PulseRate (Hz)")
    ax.set_ylabel("Delta = F02 - F01 (Hz)")
    ax.set_title("Beat hypothesis: Delta ~ PulseRate")
    ax.legend(fontsize=7, loc="upper left")
    ax.grid(alpha=0.35)
    ax.text(0.97, 0.03,
            f"Spearman rho={rho:.3f}, p={p_rho:.3f}\n"
            f"permutation p={p_rho_perm:.3f}",
            transform=ax.transAxes, ha="right", fontsize=7.5,
            color=c.sci_style.MUTED)
    c.soften(ax)
    c.panel_label(ax, "b")

    # (c) Delta vs PulseRate distributions
    ax = axes[2]
    data = [delta, pulse, pm]
    labels = ["Delta (tv)", "PulseRate (tv)", "PulseRate (mod)"]
    colors = [c.COLORS["tv"], c.sci_style.COLORS["violet"], c.COLORS["mod"]]
    markers = [c.MARKERS["tv"], c.MARKERS["tv"], c.MARKERS["mod"]]
    rng_j = np.random.default_rng(c.SEED)
    for i, (vals, lab, col, mk) in enumerate(zip(data, labels, colors, markers)):
        jitter = rng_j.uniform(-0.09, 0.09, len(vals))
        ax.scatter(np.full(len(vals), i) + jitter, vals, s=16, color=col,
                   marker=mk, alpha=0.70, edgecolor="white", linewidth=0.2)
        med = np.median(vals)
        ax.plot([i - 0.22, i + 0.22], [med, med], color=c.sci_style.TEXT,
                linewidth=1.6)
        ax.text(i + 0.24, med, f"{med:.1f}", va="center", fontsize=7.5,
                color=c.sci_style.TEXT)
    ax.set_xticks(range(3))
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Frequency (Hz)")
    ax.set_title("Delta tracks the tv pulse-rate scale")
    ax.grid(axis="y", alpha=0.5)
    c.soften(ax)
    c.panel_label(ax, "c")

    fig.suptitle("Two-voice structure: the second fundamental sits 17-60 Hz "
                 "above the first, close to the pulse rate", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    c.savefig(fig, "F_beat.pdf")
    plt.close(fig)

    print(f"ratio min/med/max = {ratio.min():.6f}/{ratio.median():.6f}/"
          f"{ratio.max():.6f}")
    print(f"n both = {len(delta)}; Delta median = {np.median(delta):.4f}; "
          f"PulseRate median = {np.median(pulse):.4f}; "
          f"mean|diff| = {np.mean(np.abs(diff)):.4f}")
    print(f"Spearman rho={rho:.6f} p={p_rho:.6g}; perm p={p_rho_perm:.6g}; "
          f"MAD perm p={p_mad_perm:.6g}; R2={r2:.6f}")
    print(f"slope={lr.slope:.6f} [{slope_lo:.6f},{slope_hi:.6f}] p={lr.pvalue:.6g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
