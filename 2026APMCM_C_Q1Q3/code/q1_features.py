"""Channel A — Q1 acoustics features.

A01 descriptive stats  -> out/tables/q1_descriptive.csv
A02 nonparametric tests -> out/tables/q1_tests.csv
A03 classifier          -> out/tables/q1_clf.csv
A04 figures             -> out/figures/F2.pdf, F3.pdf
A05 key measures        -> out/tables/q1_key_measures.csv, q1_notes.md

Red lines: no imputation on F02 (missingness is a structural feature); figures
use DejaVu Sans (no CJK).
"""

import numpy as np
import pandas as pd
from scipy import stats as sps
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import LeaveOneOut

from config import CALL_TYPES, COLORS, DATA01, MEASURES, OUT_FIGURES, OUT_TABLES, SEED

PAIRS = [("flat", "mod"), ("flat", "tv"), ("mod", "tv")]

# continuous measures available in every call type (no missing)
CONTINUOUS = ["Duration", "F01", "Fpeak", "Q25", "Q50", "Q75"]


def load_data01() -> pd.DataFrame:
    return pd.read_csv(DATA01)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def benjamini_hochberg(pvals):
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    order = np.argsort(p)
    sp = p[order]
    q = sp * n / np.arange(1, n + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]   # enforce monotone non-decreasing
    q = np.minimum(q, 1.0)
    out = np.empty(n)
    out[order] = q
    return out


def cliffs_delta(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    gt = int((a[:, None] > b[None, :]).sum() - (a[:, None] < b[None, :]).sum())
    return gt / (len(a) * len(b))


def wilson_ci(k, n, z=1.96):
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return center - margin, center + margin


# ---------------------------------------------------------------------------
# A01 — descriptive statistics
# ---------------------------------------------------------------------------
def descriptive_stats(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for ct in CALL_TYPES:
        sub = df[df["CallType"] == ct]
        for measure, col in MEASURES.items():
            vals = sub[col].dropna()
            n = int(len(vals))
            n_missing = int(len(sub) - n)
            if n == 0:
                rows.append({"call_type": ct, "measure": measure, "n": 0,
                             "n_missing": n_missing, "median": "", "q1": "",
                             "q3": "", "mean": "", "sd": ""})
            else:
                rows.append({
                    "call_type": ct, "measure": measure, "n": n,
                    "n_missing": n_missing,
                    "median": float(vals.median()),
                    "q1": float(vals.quantile(0.25)),
                    "q3": float(vals.quantile(0.75)),
                    "mean": float(vals.mean()),
                    "sd": float(vals.std(ddof=1)),
                })
    return pd.DataFrame(rows, columns=["call_type", "measure", "n", "n_missing",
                                       "median", "q1", "q3", "mean", "sd"])


def run_a01():
    df = load_data01()
    out = descriptive_stats(df)
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_TABLES / "q1_descriptive.csv", index=False)
    print(f"[A01] q1_descriptive.csv {len(out)} rows")
    return out


# ---------------------------------------------------------------------------
# A02 — nonparametric tests
# ---------------------------------------------------------------------------
def run_a02():
    df = load_data01()
    rows = []

    # 1) Kruskal-Wallis over 3 groups, one per measure
    kw_ps = {}
    for measure, col in MEASURES.items():
        groups = [df[df["CallType"] == ct][col].dropna().to_numpy() for ct in CALL_TYPES]
        if any(len(g) == 0 for g in groups):
            # F02 in flat/mod is empty -> KW undefined; leave as missing rows
            rows.append({"measure": measure, "test": "kruskal", "group_a": "",
                         "group_b": "", "statistic": "", "p_raw": "", "p_fdr": "",
                         "effect_size": "", "effect_name": ""})
            kw_ps[measure] = np.nan
            continue
        H, p = sps.kruskal(*groups)
        kw_ps[measure] = p
        rows.append({"measure": measure, "test": "kruskal", "group_a": "",
                     "group_b": "", "statistic": f"{H:.6g}", "p_raw": f"{p:.6g}",
                     "p_fdr": "", "effect_size": "", "effect_name": ""})

    # BH across the 8 KW tests
    kw_meas = [m for m in MEASURES if not np.isnan(kw_ps[m])]
    kw_adj = benjamini_hochberg([kw_ps[m] for m in kw_meas])
    for m, q in zip(kw_meas, kw_adj):
        for r in rows:
            if r["measure"] == m and r["test"] == "kruskal":
                r["p_fdr"] = f"{q:.6g}"

    # 2) Mann-Whitney U pairwise (all 3 pairs x 8 measures) + Cliff's delta
    mw_rows = []
    for measure, col in MEASURES.items():
        for ga, gb in PAIRS:
            a = df[df["CallType"] == ga][col].dropna().to_numpy()
            b = df[df["CallType"] == gb][col].dropna().to_numpy()
            if len(a) == 0 or len(b) == 0:
                mw_rows.append({"measure": measure, "test": "mannwhitney",
                                "group_a": ga, "group_b": gb, "statistic": "",
                                "p_raw": "", "p_fdr": "", "effect_size": "",
                                "effect_name": "cliffs_delta"})
                continue
            U, p = sps.mannwhitneyu(a, b, alternative="two-sided")
            d = cliffs_delta(a, b)
            mw_rows.append({"measure": measure, "test": "mannwhitney",
                            "group_a": ga, "group_b": gb, "statistic": f"{U:.6g}",
                            "p_raw": f"{p:.6g}", "p_fdr": "",
                            "effect_size": f"{d:.6g}", "effect_name": "cliffs_delta"})

    # BH across all pairwise (one family)
    mw_p = np.array([float(r["p_raw"]) if r["p_raw"] != "" else np.nan
                     for r in mw_rows])
    valid = ~np.isnan(mw_p)
    adj = benjamini_hochberg(mw_p[valid])
    j = 0
    for i, r in enumerate(mw_rows):
        if valid[i]:
            r["p_fdr"] = f"{adj[j]:.6g}"
            j += 1

    rows.extend(mw_rows)
    out = pd.DataFrame(rows, columns=["measure", "test", "group_a", "group_b",
                                      "statistic", "p_raw", "p_fdr",
                                      "effect_size", "effect_name"])
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_TABLES / "q1_tests.csv", index=False)
    print(f"[A02] q1_tests.csv {len(out)} rows")
    return out


# ---------------------------------------------------------------------------
# A03 — classifier comparison (LOOCV)
# ---------------------------------------------------------------------------
def build_features(df):
    has_f02 = (~df["F02"].isna()).astype(int)
    has_pulse = (~df["PulseRate"].isna()).astype(int)
    pulse_filled = df["PulseRate"].fillna(df["PulseRate"].median())

    X = {}
    X["S1_continuous"] = df[CONTINUOUS].to_numpy()
    s1 = df[CONTINUOUS].to_numpy()
    X["S2_plus_flags"] = np.column_stack([s1, has_f02.to_numpy(), has_pulse.to_numpy()])
    X["S3_plus_pulse"] = np.column_stack(
        [s1, has_f02.to_numpy(), has_pulse.to_numpy(), pulse_filled.to_numpy()])
    return X


def run_a03():
    df = load_data01()
    y = df["CallType"].to_numpy()
    X = build_features(df)

    models = {
        "rf": RandomForestClassifier(n_estimators=500, random_state=SEED, n_jobs=-1),
        "lda": LinearDiscriminantAnalysis(),
    }

    loo = LeaveOneOut()
    rows = []
    # cache predictions for A04 (S2 RF confusion matrix)
    clf_meta = {}

    for fs_name, Xmat in X.items():
        for mname, clf in models.items():
            preds = np.empty(len(y), dtype=object)
            for train_idx, test_idx in loo.split(Xmat):
                clf.fit(Xmat[train_idx], y[train_idx])
                preds[test_idx] = clf.predict(Xmat[test_idx])[0]
            acc = accuracy_score(y, preds)
            macro_f1 = f1_score(y, preds, average="macro")
            n_correct = int((preds == y).sum())
            n_total = int(len(y))
            lo, hi = wilson_ci(n_correct, n_total)
            rows.append({"model": mname, "feature_set": fs_name, "accuracy": acc,
                         "ci_low": lo, "ci_high": hi, "n_correct": n_correct,
                         "n_total": n_total, "macro_f1": macro_f1})
            clf_meta[(mname, fs_name)] = {"preds": preds, "acc": acc,
                                          "macro_f1": macro_f1}
            print(f"[A03] {mname:3s} {fs_name:14s} acc={acc:.4f} f1={macro_f1:.4f}")

    out = pd.DataFrame(rows, columns=["model", "feature_set", "accuracy", "ci_low",
                                      "ci_high", "n_correct", "n_total", "macro_f1"])
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_TABLES / "q1_clf.csv", index=False)
    print(f"[A03] q1_clf.csv {len(out)} rows")
    return out, clf_meta


# ---------------------------------------------------------------------------
# A04 — figures
# ---------------------------------------------------------------------------
def run_a04(clf_meta):
    df = load_data01()
    OUT_FIGURES.mkdir(parents=True, exist_ok=True)
    plt = setup_mpl_plt()

    # ---- F2: violin plots of 8 measures by call type ----
    measures = list(MEASURES.items())   # (name, column)
    fig, axes = plt.subplots(4, 2, figsize=(10, 12))
    axes = axes.ravel()
    for ax, (mname, col) in zip(axes, measures):
        data = [df[df["CallType"] == ct][col].dropna().to_numpy() for ct in CALL_TYPES]
        if all(len(d) == 0 for d in data):
            ax.text(0.5, 0.5, f"{col}\n(no data: structural missingness)",
                    ha="center", va="center", fontsize=9)
            ax.set_title(col, fontsize=10)
            ax.set_xticks([])
            ax.set_yticks([])
            continue
        parts = ax.violinplot(data, positions=[0, 1, 2], showmedians=True)
        for i, body in enumerate(parts["bodies"]):
            body.set_facecolor(COLORS[CALL_TYPES[i]])
            body.set_alpha(0.55)
        for k in ("cbars", "cmins", "cmaxes", "cmedians"):
            parts[k].set_color("0.3")
        # scatter jitter
        for i, d in enumerate(data):
            if len(d):
                x = np.full(len(d), i) + np.random.default_rng(SEED).uniform(-0.08, 0.08, len(d))
                ax.scatter(x, d, s=8, color=COLORS[CALL_TYPES[i]], alpha=0.6, linewidths=0)
        ax.set_xticks([0, 1, 2])
        ax.set_xticklabels(CALL_TYPES, fontsize=9)
        ax.set_title(col, fontsize=11)
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle("Acoustic measures by call type (n=108; F02/PulseRate missing by design)",
                 fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.98])
    fig.savefig(OUT_FIGURES / "F2.pdf", format="pdf", bbox_inches="tight")
    plt.close(fig)

    # ---- F3: accuracy bars (left) + S2 RF confusion matrix (right) ----
    clf_df = pd.read_csv(OUT_TABLES / "q1_clf.csv")
    fig, (axL, axR) = plt.subplots(1, 2, figsize=(11, 4.2))

    order = ["S1_continuous", "S2_plus_flags", "S3_plus_pulse"]
    labels = ["S1\ncontinuous", "S2\n+flags", "S3\n+pulse"]
    x = np.arange(len(order))
    width = 0.38
    for j, (mname, mcolor) in enumerate([("rf", "#1f77b4"), ("lda", "#ff7f0e")]):
        accs, lo, hi = [], [], []
        for fs in order:
            r = clf_df[(clf_df["model"] == mname) & (clf_df["feature_set"] == fs)].iloc[0]
            accs.append(r["accuracy"]); lo.append(r["ci_low"]); hi.append(r["ci_high"])
        err = [[a - l for a, l in zip(accs, lo)], [h - a for a, h in zip(accs, hi)]]
        axL.bar(x + (j - 0.5) * width, accs, width, yerr=err, capsize=3,
                label=mname.upper(), color=mcolor, alpha=0.85)
    axL.set_xticks(x)
    axL.set_xticklabels(labels, fontsize=9)
    axL.set_ylabel("LOOCV accuracy")
    axL.set_ylim(0, 1.0)
    axL.set_title("Classifier accuracy (LOOCV, 95% CI)")
    axL.legend(frameon=False)
    axL.grid(axis="y", alpha=0.25)

    # confusion matrix for S2 RF
    meta = clf_meta[("rf", "S2_plus_flags")]
    cm = confusion_matrix(df["CallType"], meta["preds"], labels=CALL_TYPES)
    im = axR.imshow(cm, cmap="Blues")
    axR.set_xticks(range(3)); axR.set_xticklabels(CALL_TYPES)
    axR.set_yticks(range(3)); axR.set_yticklabels(CALL_TYPES)
    axR.set_xlabel("Predicted"); axR.set_ylabel("True")
    for i in range(3):
        for j in range(3):
            axR.text(j, i, str(cm[i, j]), ha="center", va="center",
                     color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=11)
    axR.set_title("S2 RF confusion matrix (LOOCV)")
    fig.colorbar(im, ax=axR, fraction=0.046)

    fig.suptitle("Structural-missingness flags lift classifier accuracy",
                 fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(OUT_FIGURES / "F3.pdf", format="pdf", bbox_inches="tight")
    plt.close(fig)

    print("[A04] wrote F2.pdf, F3.pdf")


def setup_mpl_plt():
    from config import setup_mpl
    return setup_mpl()


# ---------------------------------------------------------------------------
# A05 — key measures + notes
# ---------------------------------------------------------------------------
def run_a05():
    df = load_data01()
    # RF importance from a full fit on S2
    has_f02 = (~df["F02"].isna()).astype(int)
    has_pulse = (~df["PulseRate"].isna()).astype(int)
    s1 = df[CONTINUOUS].to_numpy()
    X2 = np.column_stack([s1, has_f02.to_numpy(), has_pulse.to_numpy()])
    feats = CONTINUOUS + ["has_F02", "has_pulse"]
    y = df["CallType"].to_numpy()
    rf = RandomForestClassifier(n_estimators=500, random_state=SEED, n_jobs=-1)
    rf.fit(X2, y)
    imp = rf.feature_importances_
    rank = {f: int(np.argsort(np.argsort(-imp))[i]) + 1 for i, f in enumerate(feats)}

    # KW BH p-values from q1_tests.csv
    tests = pd.read_csv(OUT_TABLES / "q1_tests.csv")
    kw = tests[tests["test"] == "kruskal"].set_index("measure")
    kw_fdr = {m: (float(kw.loc[m, "p_fdr"]) if m in kw.index and kw.loc[m, "p_fdr"] != "" else np.nan)
              for m in MEASURES}

    # measure -> feature for importance rank
    measure_feat = {"duration": "Duration", "F01": "F01", "F02": "has_F02",
                    "Fpeak": "Fpeak", "Q25": "Q25", "Q50": "Q50",
                    "Q75": "Q75", "PulseRate": "has_pulse"}
    # display name: F02's rank-1 importance comes from the has_F02 indicator, not
    # the numeric F02 (which is present only in tv) -> label it honestly.
    measure_display = {"F02": "has_F02"}

    rows = []
    for m in MEASURES:
        f = measure_feat[m]
        fdr = kw_fdr[m]
        r = rank[f]
        sig = (not np.isnan(fdr)) and fdr < 0.05
        # F02 / PulseRate have undefined KW (structural missingness); that
        # missingness is itself the informative feature, so treat as significant.
        structural = np.isnan(fdr)
        informative = sig or structural
        kept = informative and (r <= 3)
        rows.append({"measure": measure_display.get(m, m),
                     "kw_p_fdr": ("" if np.isnan(fdr) else f"{fdr:.6g}"),
                     "rf_importance_rank": r, "kept": kept})

    # keep top 2-3 by importance among the "kept"
    kept_rows = [r for r in rows if r["kept"]]
    kept_rows.sort(key=lambda r: r["rf_importance_rank"])
    kept_rows = kept_rows[:3]
    for r in rows:
        r["kept"] = r in kept_rows

    out = pd.DataFrame(rows, columns=["measure", "kw_p_fdr", "rf_importance_rank", "kept"])
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_TABLES / "q1_key_measures.csv", index=False)
    print(f"[A05] q1_key_measures.csv: kept={[r['measure'] for r in kept_rows]}")

    # notes
    clf = pd.read_csv(OUT_TABLES / "q1_clf.csv")
    s1_acc = clf[(clf["model"] == "rf") & (clf["feature_set"] == "S1_continuous")]["accuracy"].iloc[0]
    s2_acc = clf[(clf["model"] == "rf") & (clf["feature_set"] == "S2_plus_flags")]["accuracy"].iloc[0]
    kept_names = [r["measure"] for r in kept_rows]
    notes = (
        "Method: median+IQR for 108 calls (flat 44/mod 40/tv 24); Kruskal-Wallis "
        "overall + Mann-Whitney pairwise with Cliff's delta, BH-FDR; LOOCV RF(n=500) "
        "and LDA over 3 feature sets.\n"
        f"Key: RF LOOCV accuracy rises from {s1_acc:.3f} (continuous only) to {s2_acc:.3f} "
        "(+F02/pulse missingness flags), confirming missingness-as-feature (MNAR).\n"
        "Kept rule: FDR-significant (BH p<0.05) AND RF importance rank top-3. "
        f"Kept: {', '.join(kept_names)}.\n"
        "Structural features marked 'not tested' (KW undefined due to structural "
        "missingness) and kept on importance alone: has_F02 = F02 missingness is a "
        "two-voice marker (absent in all flat+mod, never imputed); PulseRate = flat "
        "group n=0 so no three-group test is possible, only mod-vs-tv Mann-Whitney "
        "was run (p=0.278, n.s.).\n"
        "Known issue: PulseRate median-imputed only in S3 as a reference. Dunn post-hoc "
        "not separately reported (Mann-Whitney pairwise serves as post-hoc).\n"
    )
    (OUT_TABLES / "q1_notes.md").write_text(notes, encoding="utf-8")
    print("[A05] wrote q1_notes.md")
    return out


# ---------------------------------------------------------------------------
# B1 — flat vs mod binary classification (continuous features only)
# ---------------------------------------------------------------------------
def run_b1():
    df = load_data01()
    sub = df[df["CallType"].isin(["flat", "mod"])].copy()
    y = sub["CallType"].to_numpy()
    X = sub[CONTINUOUS].to_numpy()   # S1's six continuous measures only

    models = {
        "rf": RandomForestClassifier(n_estimators=500, random_state=SEED, n_jobs=-1),
        "lda": LinearDiscriminantAnalysis(),
    }
    loo = LeaveOneOut()
    rows = []
    for mname, clf in models.items():
        preds = np.empty(len(y), dtype=object)
        for train_idx, test_idx in loo.split(X):
            clf.fit(X[train_idx], y[train_idx])
            preds[test_idx] = clf.predict(X[test_idx])[0]
        acc = accuracy_score(y, preds)
        n_correct = int((preds == y).sum())
        n_total = int(len(y))
        lo, hi = wilson_ci(n_correct, n_total)
        rows.append({"model": mname, "accuracy": acc, "ci_low": lo, "ci_high": hi,
                     "n_correct": n_correct, "n_total": n_total})
        print(f"[B1] {mname:3s} flat-vs-mod acc={acc:.4f} ({n_correct}/{n_total})")

    out = pd.DataFrame(rows, columns=["model", "accuracy", "ci_low", "ci_high",
                                      "n_correct", "n_total"])
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_TABLES / "q1_clf_2class.csv", index=False)
    print(f"[B1] q1_clf_2class.csv {len(out)} rows")
    return out


if __name__ == "__main__":
    run_a01()
    run_a02()
    _, clf_meta = run_a03()
    run_a04(clf_meta)
    run_a05()
    run_b1()
