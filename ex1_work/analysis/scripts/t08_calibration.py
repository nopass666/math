"""Task 8 (A6): calibration and uncertainty of the S2 logistic regression.

Fits the same 108-fold LOOCV pipeline as the benchmark (in-fold scaling) and
stores the out-of-fold class probabilities.  Reports the multiclass Brier
score (with bootstrap CI and a prior-model skill score), log loss, per-class
Brier scores, and confidence / one-vs-rest reliability diagrams.

Outputs
    q1_oof_predictions.csv
    q1_calibration.csv
    figures/F_calibration.pdf
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd

import q1_common as c

CONF_EDGES = [0.0, 0.7, 0.8, 0.9, 0.95, 1.0]
CLASS_EDGES = [0.0, 0.05, 0.5, 0.9, 0.99, 1.0]


def bin_rows(prob, outcome, edges):
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        if hi == 1.0:
            mask = (prob >= lo) & (prob <= hi)
        else:
            mask = (prob >= lo) & (prob < hi)
        n = int(mask.sum())
        if n == 0:
            rows.append({"bin_lo": lo, "bin_hi": hi, "n": 0,
                         "mean_predicted": np.nan,
                         "observed_frequency": np.nan,
                         "gap": np.nan})
            continue
        mp = float(prob[mask].mean())
        of = float(outcome[mask].mean())
        rows.append({"bin_lo": lo, "bin_hi": hi, "n": n,
                     "mean_predicted": mp, "observed_frequency": of,
                     "gap": of - mp})
    return rows


def ece_mce(rows):
    n = np.array([r["n"] for r in rows], dtype=float)
    gap = np.array([abs(r["gap"]) if r["n"] > 0 else 0.0 for r in rows])
    total = n.sum()
    ece = float(np.sum(n * gap) / total) if total else float("nan")
    mce = float(np.nanmax(gap)) if len(gap) else float("nan")
    return ece, mce


def main() -> int:
    plt = c.apply_style()
    df = c.load_data()
    y = df["CallType"].to_numpy()
    codes = c.class_codes(df)
    X2 = c.feature_sets(df)["S2"]
    pred, proba = c.sklearn_loocv(X2, y, model="logreg", return_proba=True)
    correct = pred == y
    conf = proba.max(axis=1)
    Y = np.eye(3)[codes]

    # OOF predictions
    oof = pd.DataFrame({
        "call_index": df["call_index"].to_numpy(),
        "date": df["Date"].dt.strftime("%Y-%m-%d"),
        "true_type": y,
        "pred_type": pred,
        "p_flat": proba[:, 0].round(8),
        "p_mod": proba[:, 1].round(8),
        "p_tv": proba[:, 2].round(8),
        "confidence": conf.round(8),
        "correct": correct.astype(int),
    })
    c.write_csv(oof, "q1_oof_predictions.csv")

    # metrics with bootstrap CIs
    def brier_multi(p, yy):
        return float(np.mean(np.sum((p - yy) ** 2, axis=1)))

    def logloss(p, yy):
        pt = np.sum(p * yy, axis=1)
        return float(-np.mean(np.log(np.clip(pt, 1e-12, 1.0))))

    brier = brier_multi(proba, Y)
    ll = logloss(proba, Y)
    prior = np.array([np.mean(codes == k) for k in range(3)])
    brier_prior = brier_multi(np.tile(prior, (len(y), 1)), Y)
    bss = 1.0 - brier / brier_prior

    rng = np.random.default_rng(c.SEED)
    idx = rng.integers(0, len(y), size=(c.N_BOOT, len(y)))
    brier_boot = np.array([brier_multi(proba[ii], Y[ii]) for ii in idx])
    ll_boot = np.array([logloss(proba[ii], Y[ii]) for ii in idx])
    acc_boot = np.array([np.mean(correct[ii]) for ii in idx])

    rows = []

    def add_summary(metric, value, lo="", hi="", note=""):
        rows.append({"section": "summary", "class": "all", "metric": metric,
                     "value": value, "ci_low": lo, "ci_high": hi,
                     "bin_lo": "", "bin_hi": "", "n": "", "mean_predicted": "",
                     "observed_frequency": "", "gap": "", "note": note})

    add_summary("brier_multiclass", brier,
                float(np.quantile(brier_boot, 0.025)),
                float(np.quantile(brier_boot, 0.975)),
                "mean_i sum_k (p_ik - y_ik)^2")
    add_summary("brier_prior_model", brier_prior, note="class priors only")
    add_summary("brier_skill_score", bss, note="1 - Brier/Brier_prior")
    add_summary("log_loss", ll,
                float(np.quantile(ll_boot, 0.025)),
                float(np.quantile(ll_boot, 0.975)))
    add_summary("accuracy", float(np.mean(correct)),
                float(np.quantile(acc_boot, 0.025)),
                float(np.quantile(acc_boot, 0.975)))
    for k, t in enumerate(c.CLASSES):
        bk = float(np.mean((proba[:, k] - Y[:, k]) ** 2))
        bk_boot = np.array([np.mean((proba[ii, k] - Y[ii, k]) ** 2)
                            for ii in idx])
        add_summary(f"brier_{t}", bk,
                    float(np.quantile(bk_boot, 0.025)),
                    float(np.quantile(bk_boot, 0.975)),
                    "one-vs-rest Brier")

    conf_rows = bin_rows(conf, correct.astype(float), CONF_EDGES)
    ece, mce = ece_mce(conf_rows)
    add_summary("ece_confidence", ece, note="weighted |observed - predicted|")
    add_summary("mce_confidence", mce, note="maximum bin gap")
    for r in conf_rows:
        rows.append({"section": "reliability_confidence", "class": "all",
                     "metric": "confidence", "value": "",
                     "ci_low": "", "ci_high": "", "bin_lo": r["bin_lo"],
                     "bin_hi": r["bin_hi"], "n": r["n"],
                     "mean_predicted": r["mean_predicted"],
                     "observed_frequency": r["observed_frequency"],
                     "gap": r["gap"], "note": "predicted-class confidence"})

    class_rows = []
    for k, t in enumerate(c.CLASSES):
        br = bin_rows(proba[:, k], Y[:, k], CLASS_EDGES)
        for r in br:
            class_rows.append((t, r))
            rows.append({"section": "reliability_class", "class": t,
                         "metric": "one_vs_rest", "value": "",
                         "ci_low": "", "ci_high": "", "bin_lo": r["bin_lo"],
                         "bin_hi": r["bin_hi"], "n": r["n"],
                         "mean_predicted": r["mean_predicted"],
                         "observed_frequency": r["observed_frequency"],
                         "gap": r["gap"], "note": ""})

    out = pd.DataFrame(rows)
    c.write_csv(out, "q1_calibration.csv")

    # ------------------------------------------------------------------
    # figure
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(13.0, 4.2))

    # (a) confidence reliability
    ax = axes[0]
    ax.plot([0, 1], [0, 1], color=c.sci_style.MUTED, linestyle="--",
            linewidth=1.0, label="perfect calibration")
    xs = [r["mean_predicted"] for r in conf_rows]
    ys = [r["observed_frequency"] for r in conf_rows]
    ns = [r["n"] for r in conf_rows]
    ax.plot(xs, ys, color=c.COLORS["tv"], marker="o", linewidth=1.6,
            markersize=4, label="LOOCV logistic (S2)")
    for x, yv, n in zip(xs, ys, ns):
        ax.annotate(str(n), (x, yv), textcoords="offset points",
                    xytext=(0, 7), ha="center", fontsize=7,
                    color=c.sci_style.MUTED)
    ax.set_xlabel("Mean predicted confidence")
    ax.set_ylabel("Observed accuracy")
    ax.set_xlim(0.35, 1.0)
    ax.set_ylim(0.0, 1.05)
    ax.set_title(f"Confidence reliability\nECE={ece:.3f}, "
                 f"Brier={brier:.3f}")
    ax.legend(fontsize=7.5, loc="lower right")
    ax.grid(alpha=0.35)
    c.soften(ax)
    c.panel_label(ax, "a")

    # (b) one-vs-rest reliability per class
    ax = axes[1]
    ax.plot([0, 1], [0, 1], color=c.sci_style.MUTED, linestyle="--",
            linewidth=1.0)
    for t in c.CLASSES:
        pts = [(r["mean_predicted"], r["observed_frequency"], r["n"])
               for tt, r in class_rows if tt == t and r["n"] >= 3]
        if not pts:
            continue
        xx = [p[0] for p in pts]
        yy = [p[1] for p in pts]
        ax.plot(xx, yy, color=c.COLORS[t], marker=c.MARKERS[t],
                linestyle=c.LINESTYLES[t], linewidth=1.6, markersize=4,
                label=t)
    ax.set_xlabel("Mean predicted P(class)")
    ax.set_ylabel("Observed frequency")
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.05)
    ax.set_title("One-vs-rest reliability (n >= 3 bins)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.35)
    c.soften(ax)
    c.panel_label(ax, "b")

    # (c) P(true class) by call type
    ax = axes[2]
    ptrue = proba[np.arange(len(y)), codes]
    data = [ptrue[y == t] for t in c.CLASSES]
    bp = ax.boxplot(data, widths=0.5, patch_artist=True, showfliers=False,
                    medianprops={"color": c.sci_style.TEXT,
                                 "linewidth": 1.2},
                    boxprops={"edgecolor": c.sci_style.TEXT,
                              "linewidth": 0.7},
                    whiskerprops={"color": c.sci_style.TEXT,
                                  "linewidth": 0.7},
                    capprops={"color": c.sci_style.TEXT, "linewidth": 0.7})
    for patch, t in zip(bp["boxes"], c.CLASSES):
        patch.set_facecolor(c.FILLS[t])
        patch.set_alpha(0.90)
    rng_j = np.random.default_rng(c.SEED)
    for i, (vals, t) in enumerate(zip(data, c.CLASSES)):
        jitter = rng_j.uniform(-0.12, 0.12, len(vals))
        ax.scatter(np.full(len(vals), i + 1) + jitter, vals, s=14,
                   color=c.COLORS[t], marker=c.MARKERS[t], alpha=0.75,
                   edgecolor="white", linewidth=0.2)
    ax.set_xticks([1, 2, 3])
    ax.set_xticklabels(c.CLASSES)
    ax.set_ylabel("OOF probability assigned to the true class")
    ax.set_title("Uncertainty is concentrated in flat/mod")
    ax.grid(axis="y", alpha=0.5)
    c.soften(ax)
    c.panel_label(ax, "c")

    fig.suptitle("Calibration of the S2 logistic regression (108-fold LOOCV, "
                 "in-fold scaling)", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    c.savefig(fig, "F_calibration.pdf")
    plt.close(fig)

    print(f"Brier={brier:.6f} [{np.quantile(brier_boot,0.025):.6f}, "
          f"{np.quantile(brier_boot,0.975):.6f}]; prior Brier={brier_prior:.6f}; "
          f"BSS={bss:.6f}")
    print(f"log loss={ll:.6f}; ECE={ece:.6f}; MCE={mce:.6f}")
    print("confidence bins:")
    for r in conf_rows:
        print(f"  [{r['bin_lo']},{r['bin_hi']}) n={r['n']} "
              f"pred={r['mean_predicted']:.3f} obs={r['observed_frequency']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
