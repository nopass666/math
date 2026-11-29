"""Task 6 (R3): formal influencing-factor analysis.

Definition used here: an influencing factor is a feature whose value or
presence changes the class posterior / separates the classes.  Four
complementary operationalisations are reported:

  (a) random-forest permutation importance on one stratified 75/25 fit
      (mean +- SD over 50 permutations of each held-out feature), plus the
      same fit's impurity importance;
  (b) mutual information with call type (10 seeds, kNN estimator);
  (c) PIC analogue = between-type CV / mean within-type CV (Favaro 2015
      formula with the small-sample correction), restricted to comparable
      subsets where the measure exists;
  (d) standardised multinomial logistic-regression coefficients (S1 and S2).

Outputs
    q1_importance.csv
    figures/F_importance.pdf
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import q1_common as c

FEATURES_MODEL = c.CONTINUOUS + c.FLAGS
N_MI_SEEDS = 10
N_RF_REPEATS = 50


def pic_analogue(values, labels, classes_present):
    """CV_between / mean(CV_within), Favaro (2015) small-sample correction."""
    means, cvs, ns = [], [], []
    for t in classes_present:
        x = np.asarray(values[labels == t], dtype=float)
        if len(x) < 2:
            return float("nan")
        m, s = x.mean(), x.std(ddof=1)
        means.append(m)
        ns.append(len(x))
        cvs.append((s / m) * (1 + 1.0 / (4.0 * len(x))))
    means = np.asarray(means)
    cv_between = means.std(ddof=1) / means.mean()
    return float(cv_between / np.mean(cvs))


def main() -> int:
    plt = c.apply_style()
    df = c.load_data()
    y = df["CallType"].to_numpy()
    codes = c.class_codes(df)

    # ---------------------------------------------------------------
    # (a) random-forest permutation importance on one held-out split
    # ---------------------------------------------------------------
    X = np.column_stack([df[f].to_numpy(dtype=float) for f in FEATURES_MODEL])
    Xtr, Xte, ytr, yte = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=c.SEED)
    rf = RandomForestClassifier(n_estimators=500, random_state=c.SEED, n_jobs=1)
    rf.fit(Xtr, ytr)
    holdout_acc = float(accuracy_score(yte, rf.predict(Xte)))
    perm = permutation_importance(rf, Xte, yte, scoring="accuracy",
                                  n_repeats=N_RF_REPEATS,
                                  random_state=c.SEED, n_jobs=1)
    # accuracy is a coarse metric on a 27-call held-out set; the increase in
    # multiclass log loss picks up graded changes in the class posterior.
    perm_ll = permutation_importance(rf, Xte, yte, scoring="neg_log_loss",
                                     n_repeats=N_RF_REPEATS,
                                     random_state=c.SEED, n_jobs=1)
    impurity = dict(zip(FEATURES_MODEL, rf.feature_importances_))
    perm_mean = dict(zip(FEATURES_MODEL, perm.importances_mean))
    perm_sd = dict(zip(FEATURES_MODEL, perm.importances_std))
    perm_ll_mean = dict(zip(FEATURES_MODEL, perm_ll.importances_mean))
    perm_ll_sd = dict(zip(FEATURES_MODEL, perm_ll.importances_std))

    # ---------------------------------------------------------------
    # (b) mutual information with call type
    # ---------------------------------------------------------------
    from sklearn.feature_selection import mutual_info_classif
    mi_runs = {f: [] for f in FEATURES_MODEL}
    for s in range(N_MI_SEEDS):
        mi = mutual_info_classif(X, codes, discrete_features=[False] * 6 + [True] * 2,
                                 n_neighbors=3, random_state=c.SEED + s)
        for f, v in zip(FEATURES_MODEL, mi):
            mi_runs[f].append(float(v))
    mi_mean = {f: float(np.mean(v)) for f, v in mi_runs.items()}
    mi_sd = {f: float(np.std(v, ddof=1)) for f, v in mi_runs.items()}

    # PulseRate: only mod/tv calls carry a value; 2-class MI on that subset
    mask_pt = df["PulseRate"].notna().to_numpy()
    mi_pt_runs = []
    for s in range(N_MI_SEEDS):
        mi = mutual_info_classif(
            df.loc[mask_pt, ["PulseRate"]].to_numpy(dtype=float),
            pd.Categorical(df.loc[mask_pt, "CallType"],
                           categories=["mod", "tv"]).codes,
            n_neighbors=3, random_state=c.SEED + s)
        mi_pt_runs.append(float(mi[0]))
    mi_pulse_mean = float(np.mean(mi_pt_runs))
    mi_pulse_sd = float(np.std(mi_pt_runs, ddof=1))

    # ---------------------------------------------------------------
    # (c) PIC analogue
    # ---------------------------------------------------------------
    pic = {}
    pic_note = {}
    for m in c.CONTINUOUS:
        pic[m] = pic_analogue(df[m].to_numpy(dtype=float),
                              df["CallType"].to_numpy(), c.CLASSES)
        pic_note[m] = "3-class CV ratio"
    pic["PulseRate"] = pic_analogue(
        df.loc[mask_pt, "PulseRate"].to_numpy(dtype=float),
        df.loc[mask_pt, "CallType"].to_numpy(), ["mod", "tv"])
    pic_note["PulseRate"] = "2-class (mod vs tv, n=54) CV ratio"
    pic["F02"] = float("nan")
    pic_note["F02"] = "undefined: F02 exists only in tv"
    pic["has_F02"] = float("nan")
    pic_note["has_F02"] = "not a continuous measure"
    pic["has_pulse"] = float("nan")
    pic_note["has_pulse"] = "not a continuous measure"

    # ---------------------------------------------------------------
    # (d) standardised multinomial logistic-regression coefficients
    # ---------------------------------------------------------------
    def fit_coef(features):
        XX = np.column_stack([df[f].to_numpy(dtype=float) for f in features])
        pipe = Pipeline([("scaler", StandardScaler()),
                         ("clf", LogisticRegression(max_iter=5000,
                                                    random_state=c.SEED))])
        pipe.fit(XX, y)
        coef = pipe.named_steps["clf"].coef_
        classes = list(pipe.named_steps["clf"].classes_)
        out = {}
        for i, t in enumerate(c.CLASSES):
            j = classes.index(t)
            out[t] = coef[j]
        return out

    coef_s2 = fit_coef(FEATURES_MODEL)
    coef_s1 = fit_coef(c.CONTINUOUS)

    # ---------------------------------------------------------------
    # assemble table
    # ---------------------------------------------------------------
    all_features = c.CONTINUOUS + ["F02", "PulseRate"] + c.FLAGS
    rows = []
    for f in all_features:
        in_model = f in FEATURES_MODEL
        row = {
            "feature": f, "feature_group": c.FEATURE_GROUP[f],
            "in_multivariate_model": in_model,
            "rf_perm_importance_mean": perm_mean.get(f, ""),
            "rf_perm_importance_sd": perm_sd.get(f, ""),
            "rf_perm_logloss_increase_mean": perm_ll_mean.get(f, ""),
            "rf_perm_logloss_increase_sd": perm_ll_sd.get(f, ""),
            "rf_impurity_importance": impurity.get(f, ""),
            "mi_mean_nats": mi_mean.get(f, ""),
            "mi_sd_nats": mi_sd.get(f, ""),
            "pic_analogue": pic.get(f, ""),
            "pic_note": pic_note.get(f, ""),
            "coef_flat": coef_s2["flat"][FEATURES_MODEL.index(f)] if in_model else "",
            "coef_mod": coef_s2["mod"][FEATURES_MODEL.index(f)] if in_model else "",
            "coef_tv": coef_s2["tv"][FEATURES_MODEL.index(f)] if in_model else "",
            "max_abs_coef": (float(np.max(np.abs([coef_s2[t][FEATURES_MODEL.index(f)]
                                                  for t in c.CLASSES])))
                             if in_model else ""),
            "coef_flat_S1": (float(coef_s1["flat"][c.CONTINUOUS.index(f)])
                             if f in c.CONTINUOUS else ""),
            "coef_mod_S1": (float(coef_s1["mod"][c.CONTINUOUS.index(f)])
                            if f in c.CONTINUOUS else ""),
            "coef_tv_S1": (float(coef_s1["tv"][c.CONTINUOUS.index(f)])
                           if f in c.CONTINUOUS else ""),
            "rf_holdout_accuracy": round(holdout_acc, 6),
            "rf_n_train": len(ytr), "rf_n_test": len(yte),
            "note": "",
        }
        if f == "F02":
            row["note"] = ("numeric F02 is defined only for tv (n=24); its "
                           "information is carried by has_F02. Not imputed.")
        elif f == "PulseRate":
            row["note"] = ("numeric PulseRate is missing by design in flat; "
                           "MI/PIC use the 54 mod+tv calls only. RF/coef use "
                           "has_pulse instead.")
        elif f == "F01":
            row["note"] = ("FDR-significant KW (p_bh=0.031) and the strongest "
                           "mutual information among the continuous measures; "
                           "retained as a secondary source measure even though "
                           "has_F02 absorbs most of its class signal.")
        elif f == "Fpeak":
            row["note"] = ("its FDR-significant KW is a mixture-proportion "
                           "effect (low-Fpeak share 9.1% vs 37.5%); PIC is "
                           "high but the unique multivariate contribution is "
                           "small once the structural flags are present.")
        elif f in c.FLAGS:
            row["note"] = ("0/1 structural flag; permutation importance and "
                           "coefficients are per 1 SD of the flag (standardised). "
                           "Dominant because has_F02 is present in 24/24 tv and "
                           "0/84 flat+mod, and has_pulse in 34/40 mod but 0/44 "
                           "flat.")
        rows.append(row)

    out = pd.DataFrame(rows)

    # ranks (1 = most influential) within each metric's available set
    def add_rank(metric_col, rank_col, ascending=False):
        vals = pd.to_numeric(out[metric_col], errors="coerce")
        ranks = vals.rank(ascending=ascending, method="min")
        out[rank_col] = ranks

    add_rank("rf_perm_logloss_increase_mean", "rank_rf_perm")
    add_rank("rf_perm_importance_mean", "rank_rf_acc")
    add_rank("mi_mean_nats", "rank_mi")
    add_rank("pic_analogue", "rank_pic")
    add_rank("max_abs_coef", "rank_coef")
    # The global ranking uses only metrics available for every feature in the
    # multivariate model (RF permutation, mutual information, |coefficient|).
    # PIC is supplementary: it is undefined for the two structural flags, so
    # including it would penalise features with fewer available metrics.
    rank_cols = ["rank_rf_perm", "rank_mi", "rank_coef"]
    out["n_metrics"] = out[rank_cols].notna().sum(axis=1)
    out["mean_rank"] = out[rank_cols].mean(axis=1, skipna=True).round(3)
    out["rank_overall"] = out["mean_rank"].rank(method="min").astype("Int64")
    out["ranked_globally"] = out["n_metrics"] == len(rank_cols)
    # fill MI for PulseRate (2-class restricted) after the rank column is built
    out.loc[out["feature"] == "PulseRate", "mi_mean_nats"] = round(mi_pulse_mean, 6)
    out.loc[out["feature"] == "PulseRate", "mi_sd_nats"] = round(mi_pulse_sd, 6)
    out = out.sort_values("rank_overall")
    c.write_csv(out, "q1_importance.csv")

    # ---------------------------------------------------------------
    # figure
    # ---------------------------------------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.6))

    # (a) RF permutation importance (increase in held-out log loss)
    ax = axes[0]
    feats = list(FEATURES_MODEL)
    vals = np.array([perm_ll_mean[f] for f in feats])
    errs = np.array([perm_ll_sd[f] for f in feats])
    order = np.argsort(vals)
    group_colors = {"source": c.COLORS["flat"], "filter": c.COLORS["tv"],
                    "temporal": c.COLORS["mod"],
                    "structure": c.sci_style.COLORS["violet"]}
    cols = [group_colors[c.FEATURE_GROUP[feats[i]]] for i in order]
    ax.barh(np.arange(len(feats)), vals[order], xerr=errs[order],
            color=cols, edgecolor="white", linewidth=0.6, capsize=2,
            error_kw={"ecolor": c.sci_style.TEXT, "elinewidth": 1.0,
                      "capthick": 1.0})
    ax.set_yticks(np.arange(len(feats)))
    ax.set_yticklabels([feats[i] for i in order], fontsize=8)
    ax.set_xlabel("Increase in held-out log loss when permuted")
    ax.set_title("RF permutation importance\n(single 75/25 fit)")
    ax.grid(axis="x", alpha=0.5)
    handles = [plt.Rectangle((0, 0), 1, 1, color=v) for v in group_colors.values()]
    ax.legend(handles, group_colors.keys(), fontsize=8, loc="lower right")
    c.soften(ax)
    c.panel_label(ax, "a")

    # (b) PIC analogue
    ax = axes[1]
    pic_feats = [f for f in all_features if np.isfinite(pic.get(f, np.nan))]
    pic_vals = [pic[f] for f in pic_feats]
    order = np.argsort(pic_vals)
    cols = [group_colors[c.FEATURE_GROUP[pic_feats[i]]] for i in order]
    ax.barh(np.arange(len(pic_feats)), np.array(pic_vals)[order],
            color=cols, edgecolor="white", linewidth=0.6)
    ax.axvline(1.0, color=c.sci_style.MUTED, linestyle="--", linewidth=0.9)
    ax.text(1.02, 0.2, "PIC = 1", fontsize=7, color=c.sci_style.MUTED)
    ax.set_yticks(np.arange(len(pic_feats)))
    ax.set_yticklabels([pic_feats[i] for i in order], fontsize=8)
    ax.set_xlabel("PIC analogue (between-type CV / within-type CV)")
    ax.set_title("Discriminability index\n(F02 undefined outside tv)")
    ax.grid(axis="x", alpha=0.5)
    c.soften(ax)
    c.panel_label(ax, "b")

    # (c) standardised coefficients heatmap (S2 model)
    ax = axes[2]
    mat = np.array([[coef_s2[t][FEATURES_MODEL.index(f)] for t in c.CLASSES]
                    for f in FEATURES_MODEL])
    vmax = np.max(np.abs(mat))
    im = ax.imshow(mat, cmap=c.sci_style.diverging_cmap(), vmin=-vmax,
                   vmax=vmax, aspect="auto")
    ax.set_xticks(range(3))
    ax.set_xticklabels(["flat", "mod", "tv"])
    ax.set_yticks(range(len(FEATURES_MODEL)))
    ax.set_yticklabels(FEATURES_MODEL, fontsize=8)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            ax.text(j, i, f"{mat[i, j]:+.2f}", ha="center", va="center",
                    fontsize=7, color="black" if abs(mat[i, j]) < 0.6 * vmax
                    else "white")
    ax.set_title("Standardised multinomial\nlogit coefficients (S2)")
    ax.grid(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03,
                      label="log-odds per SD")
    cb.ax.tick_params(labelsize=8, width=0.8, length=3)
    cb.outline.set_linewidth(0.6)
    cb.outline.set_edgecolor(c.sci_style.SPINE)
    c.panel_label(ax, "c")

    fig.suptitle("What separates the three call types: structural flags "
                 "dominate; F01 retains independent source information",
                 fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    c.savefig(fig, "F_importance.pdf")
    plt.close(fig)

    print(out[["feature", "rf_perm_importance_mean", "mi_mean_nats",
               "pic_analogue", "max_abs_coef", "mean_rank",
               "rank_overall"]].to_string(index=False))
    print(f"RF held-out accuracy: {holdout_acc:.4f} "
          f"({int(round(holdout_acc*len(yte)))}/{len(yte)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
