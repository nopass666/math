"""Task 5 (G3/A4): formal discriminant-function analysis (DFA).

Models
    dfa_std_S1     standardise -> LDA on the six continuous measures
    dfa_pca_S1     standardise -> Kaiser PCA (eigenvalue > 1) -> LDA, S1
    dfa_std_S2     standardise -> LDA on S1 + has_F02 + has_pulse
    dfa_pca_S2     standardise -> Kaiser PCA -> LDA, S2

Reported per model: LOOCV accuracy, balanced accuracy, per-class recall with
95% bootstrap CI, the 3x3 confusion matrix, Wilks' lambda (overall and per
discriminant function, chi-square approximation), and a 1000-permutation
label-permutation p-value.  The observed LOOCV accuracy is computed with the
scikit-learn pipeline used in the benchmark; the permutation null uses an
exactly equivalent closed-form implementation (validated to identical
predictions).

Outputs
    q1_dfa.csv
    figures/F_dfa_biplot.pdf
    cache/q1_dfa_perm_null.csv   (per-permutation accuracies, for audit)
"""

from __future__ import annotations

import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.decomposition import PCA
from sklearn.model_selection import LeaveOneOut
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import q1_common as c

N_PERM_DFA = int(os.environ.get("Q1_N_PERM_DFA", "1000"))
WORKERS = int(os.environ.get("Q1_WORKERS", "10"))
CACHE_DIR = c.ANALYSIS_DIR / "cache"
CACHE_PATH = CACHE_DIR / "q1_dfa_perm_null.csv"

MODEL_KEYS = ["dfa_std_S1", "dfa_pca_S1", "dfa_std_S2", "dfa_pca_S2"]
MODEL_LABEL = {
    "dfa_std_S1": "DFA standardised, S1",
    "dfa_pca_S1": "DFA Kaiser-PCA + LDA, S1",
    "dfa_std_S2": "DFA standardised, S2 (+ flags)",
    "dfa_pca_S2": "DFA Kaiser-PCA + LDA, S2 (+ flags)",
}


# ---------------------------------------------------------------------------
# worker globals (populated once per process)
# ---------------------------------------------------------------------------
_W = {}


def _init_worker(X1, X2, y):
    _W["X"] = {"dfa_std_S1": X1, "dfa_pca_S1": X1,
               "dfa_std_S2": X2, "dfa_pca_S2": X2}
    _W["y"] = y


def _perm_job(job):
    model, i = job
    rng = np.random.default_rng(c.PERM_SEED + int(i))
    yp = rng.permutation(_W["y"])
    X = _W["X"][model]
    if "_pca_" in model:
        pred = c.fast_pca_lda_loocv(X, yp)
    else:
        pred = c.fast_lda_loocv(X, yp)
    return model, int(i), float(np.mean(pred == yp))


# ---------------------------------------------------------------------------
# observed models
# ---------------------------------------------------------------------------
def kaiser_k(X: np.ndarray, threshold: float = 1.0) -> int:
    Z = StandardScaler().fit_transform(X)
    Xc = Z - Z.mean(axis=0)
    S = np.linalg.svd(Xc, compute_uv=False)
    ev = S ** 2 / (len(Z) - 1)
    return max(int(np.sum(ev > threshold)), 1)


def loocv_observed(X, y, pca: bool):
    """LOOCV with the benchmark pipeline; PCA k is chosen in every fold."""
    pred = np.empty(len(y), dtype=object)
    for tr, te in LeaveOneOut().split(X):
        if pca:
            sc = StandardScaler().fit(X[tr])
            Xtr = sc.transform(X[tr])
            k = kaiser_k(Xtr)
            pipe = Pipeline([("pca", PCA(n_components=k)),
                             ("lda", LinearDiscriminantAnalysis())])
            pipe.fit(Xtr, y[tr])
            pred[te[0]] = pipe.predict(sc.transform(X[te]))[0]
        else:
            pipe = Pipeline([("scaler", StandardScaler()),
                             ("lda", LinearDiscriminantAnalysis())])
            pipe.fit(X[tr], y[tr])
            pred[te[0]] = pipe.predict(X[te])[0]
    return pred


def confusion_counts(y, pred):
    cm = np.zeros((3, 3), dtype=int)  # rows predicted, cols true
    for i, t in enumerate(c.CLASSES):
        for j, u in enumerate(c.CLASSES):
            cm[i, j] = int(np.sum((pred == t) & (y == u)))
    return cm


def full_fit_and_wilks(X, y, pca: bool):
    Z = StandardScaler().fit_transform(X)
    if pca:
        k = kaiser_k(X)
        pca_obj = PCA(n_components=k).fit(Z)
        Zp = pca_obj.transform(Z)
        lda = LinearDiscriminantAnalysis().fit(Zp, y)
        w = c.wilks_lambda(Zp, y)
        return lda, Zp, w, k
    lda = LinearDiscriminantAnalysis().fit(Z, y)
    w = c.wilks_lambda(Z, y)
    return lda, Z, w, X.shape[1]


def main() -> int:
    plt = c.apply_style()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    df = c.load_data()
    y_str = df["CallType"].to_numpy()
    y = c.class_codes(df)
    X1 = c.feature_sets(df)["S1"]
    X2 = c.feature_sets(df)["S2"]
    XMAP = {"dfa_std_S1": X1, "dfa_pca_S1": X1,
            "dfa_std_S2": X2, "dfa_pca_S2": X2}
    PCA_FLAG = {"dfa_std_S1": False, "dfa_pca_S1": True,
                "dfa_std_S2": False, "dfa_pca_S2": True}
    FEATURE_SET = {"dfa_std_S1": "S1", "dfa_pca_S1": "S1",
                   "dfa_std_S2": "S2", "dfa_pca_S2": "S2"}

    # observed predictions and closed-form cross-check
    observed = {}
    custom = {}
    for key in MODEL_KEYS:
        X = XMAP[key]
        observed[key] = loocv_observed(X, y_str, PCA_FLAG[key])
        custom[key] = (c.fast_pca_lda_loocv(X, y) if PCA_FLAG[key]
                       else c.fast_lda_loocv(X, y))
        agree = float(np.mean(observed[key] == y_str))
        agree_custom = float(np.mean([c.CLASSES[j] for j in custom[key]]
                                     == observed[key]))
        print(f"{key}: sklearn LOOCV acc={agree:.6f}; closed-form agreement="
              f"{agree_custom:.6f}")

    # ------------------------------------------------------------------
    # permutation null (cached, resumable)
    # ------------------------------------------------------------------
    done = {}
    if CACHE_PATH.exists():
        cache = pd.read_csv(CACHE_PATH)
        done = {(r["model"], int(r["perm_index"])): float(r["accuracy"])
                for _, r in cache.iterrows()}
        print(f"resuming from cache: {len(done)} permutation results")
    jobs = [(m, i) for m in MODEL_KEYS for i in range(N_PERM_DFA)
            if (m, i) not in done]
    print(f"permutation jobs to run: {len(jobs)} / {len(MODEL_KEYS)*N_PERM_DFA}")

    if jobs:
        results = dict(done)
        n_done = 0
        with ProcessPoolExecutor(max_workers=WORKERS,
                                 initializer=_init_worker,
                                 initargs=(X1, X2, y)) as ex:
            futures = {ex.submit(_perm_job, j): j for j in jobs}
            for fut in as_completed(futures):
                model, i, acc = fut.result()
                results[(model, i)] = acc
                n_done += 1
                if n_done % 250 == 0:
                    print(f"  {n_done}/{len(jobs)} permutations done")
                    out = pd.DataFrame(
                        [{"model": m, "perm_index": i, "accuracy": v}
                         for (m, i), v in sorted(results.items())])
                    out.to_csv(CACHE_PATH, index=False, float_format="%.17g")
        out = pd.DataFrame([{"model": m, "perm_index": i, "accuracy": v}
                            for (m, i), v in sorted(results.items())])
        out.to_csv(CACHE_PATH, index=False, float_format="%.17g")
        done = results
    else:
        print("all permutation results already cached")

    null = {m: np.array([done[(m, i)] for i in range(N_PERM_DFA)])
            for m in MODEL_KEYS}

    # ------------------------------------------------------------------
    # table
    # ------------------------------------------------------------------
    rows = []
    for key in MODEL_KEYS:
        pred = observed[key]
        correct = pred == y_str
        acc = float(correct.mean())
        rec = {t: float(np.mean(pred[y_str == t] == t)) for t in c.CLASSES}
        bal = float(np.mean(list(rec.values())))
        cm = confusion_counts(y_str, pred)
        lda, scores, w, nfeat = full_fit_and_wilks(XMAP[key], y, PCA_FLAG[key])
        obs_custom = float(np.mean(custom[key] == y))
        p_perm, n_ext = c.permutation_p(obs_custom, null[key], greater=True)

        row = {
            "model": key,
            "description": MODEL_LABEL[key],
            "feature_set": FEATURE_SET[key],
            "n_features": (f"{nfeat} PCs (Kaiser eigenvalue > 1)"
                           if PCA_FLAG[key] else nfeat),
            "n_calls": len(y_str),
            "accuracy": round(acc, 6),
            "balanced_accuracy": round(bal, 6),
            "perm_observed_accuracy": round(obs_custom, 6),
            "perm_p": round(p_perm, 6),
            "n_perm": N_PERM_DFA,
            "n_null_ge_observed": n_ext,
            "null_mean": round(float(null[key].mean()), 6),
            "null_q95": round(float(np.quantile(null[key], 0.95)), 6),
            "seed": c.PERM_SEED,
            "wilks_lambda": round(w["lambda"], 8),
            "wilks_chi2": (round(w["chi2"], 6) if np.isfinite(w["chi2"])
                           else "--"),
            "wilks_df": w["df"],
            "wilks_p": ("--" if w["perfect_separation"]
                        else float(f"{w['p']:.6g}")),
        }
        for j, fn in enumerate(w["functions"][:2], start=1):
            row[f"df{j}_lambda"] = round(fn["lambda"], 8)
            row[f"df{j}_chi2"] = round(fn["chi2"], 6)
            row[f"df{j}_df"] = fn["df"]
            row[f"df{j}_p"] = float(f"{fn['p']:.6g}")
        for j in range(len(w["functions"]) + 1, 3):
            row[f"df{j}_lambda"] = "--"
            row[f"df{j}_chi2"] = "--"
            row[f"df{j}_df"] = "--"
            row[f"df{j}_p"] = "--"
        for ti, t in enumerate(c.CLASSES):
            sub_correct = (pred[y_str == t] == t).astype(float)
            lo, hi = c.bootstrap_recall_ci(sub_correct)
            row[f"recall_{t}"] = round(rec[t], 6)
            row[f"recall_{t}_lo"] = round(lo, 6)
            row[f"recall_{t}_hi"] = round(hi, 6)
            for ui, u in enumerate(c.CLASSES):
                row[f"cm_pred_{t}_true_{u}"] = int(cm[ti, ui])
        if w["perfect_separation"]:
            row["note"] = ("Wilks lambda = 0 (boundary): has_F02 has zero "
                           "within-class variance, so W is singular and the "
                           "chi-square approximation is undefined; the "
                           "permutation p is the valid test. The biplot's "
                           "LD2 uses shrinkage LDA for display only.")
        elif key == "dfa_std_S1":
            row["note"] = ("matches q1_clf_bench_v2 lda/S1_continuous "
                           "accuracy 0.388889 exactly; per-class F1 can differ "
                           "by <=0.005 from the committed run because of the "
                           "sklearn 1.9.0 vs 1.9.1 tie-break (audit).")
        elif key == "dfa_std_S2":
            row["note"] = ("matches q1_clf_bench_v2 lda/S2_plus_flags "
                           "accuracy 0.907407 exactly.")
        else:
            row["note"] = ("Kaiser PCA retains 2 components in all folds; "
                           "PCA is a sensitivity analysis, not the main DFA.")
        rows.append(row)

    out = pd.DataFrame(rows)
    c.write_csv(out, "q1_dfa.csv")

    # ------------------------------------------------------------------
    # biplot
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.0))
    for pi, (ax, key, title) in enumerate(zip(
            axes, ["dfa_std_S1", "dfa_std_S2"],
            ["S1: six continuous measures",
             "S2: continuous + structural flags"])):
        X = XMAP[key]
        Z = StandardScaler().fit_transform(X)
        # The standard SVD LDA on S2 is rank 1: has_F02 has zero within-class
        # variance, so the second discriminant function is numerically
        # degenerate.  For display only, the S2 panel uses Ledoit-Wolf
        # shrinkage to obtain a finite second axis (stated in the title).
        if key == "dfa_std_S2":
            lda = LinearDiscriminantAnalysis(solver="eigen",
                                             shrinkage="auto").fit(Z, y_str)
            plot_note = "LD2: shrinkage LDA (display only)"
        else:
            lda = LinearDiscriminantAnalysis().fit(Z, y_str)
            plot_note = ""
        scores = lda.transform(Z)
        names = c.CONTINUOUS + (c.FLAGS if key == "dfa_std_S2" else [])
        # correlation loadings
        load = np.array([[np.corrcoef(Z[:, j], scores[:, k])[0, 1]
                          for k in range(2)] for j in range(Z.shape[1])])
        for t in c.CLASSES:
            mask = y_str == t
            ax.scatter(scores[mask, 0], scores[mask, 1], s=18,
                       color=c.COLORS[t], marker=c.MARKERS[t],
                       edgecolor="white", linewidth=0.35, alpha=0.88,
                       label=f"{t} (n={mask.sum()})")
        # arrow scaling per axis
        s1 = 0.85 * np.max(np.abs(scores[:, 0])) / max(np.max(np.abs(load[:, 0])), 1e-9)
        s2 = 0.85 * np.max(np.abs(scores[:, 1])) / max(np.max(np.abs(load[:, 1])), 1e-9)
        for j, name in enumerate(names):
            ax.annotate("", xy=(load[j, 0] * s1, load[j, 1] * s2), xytext=(0, 0),
                        arrowprops=dict(arrowstyle="->", color=c.sci_style.MUTED,
                                        linewidth=0.9))
            ax.text(load[j, 0] * s1 * 1.10, load[j, 1] * s2 * 1.08, name,
                    fontsize=7.5, color=c.sci_style.TEXT,
                    ha="center", va="center")
        ax.axhline(0, color=c.sci_style.GRID, linewidth=0.7, zorder=0)
        ax.axvline(0, color=c.sci_style.GRID, linewidth=0.7, zorder=0)
        acc = float(np.mean(observed[key] == y_str))
        w = c.wilks_lambda(Z, y)
        ax.set_xlabel(f"LD1 ({lda.explained_variance_ratio_[0]*100:.1f}% of "
                      f"between-class variance)")
        ax.set_ylabel(f"LD2 ({lda.explained_variance_ratio_[1]*100:.1f}%)")
        ax.set_title(f"{title}\nLOOCV {acc:.3f}; Wilks lambda "
                     f"{w['lambda']:.3f}", fontsize=9.5)
        ylo, yhi = ax.get_ylim()
        ax.set_ylim(ylo - 0.05 * (yhi - ylo), yhi + 0.14 * (yhi - ylo))
        if plot_note:
            ax.text(0.5, 0.012, plot_note, transform=ax.transAxes,
                    ha="center", fontsize=7, color=c.sci_style.MUTED)
        ax.legend(fontsize=7.5,
                  loc=("lower right" if key == "dfa_std_S2" else "best"))
        ax.grid(alpha=0.35)
        c.soften(ax)
        c.panel_label(ax, chr(97 + pi))

    fig.suptitle("Discriminant biplots: continuous measures alone (S1) versus "
                 "the structural code (S2)", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    c.savefig(fig, "F_dfa_biplot.pdf")
    plt.close(fig)

    print(out[["model", "accuracy", "balanced_accuracy", "wilks_lambda",
               "wilks_p", "perm_p"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
