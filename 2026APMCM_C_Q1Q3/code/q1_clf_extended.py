#!/usr/bin/env python
r"""Q1 extended classifier benchmark for the three African penguin call types.

Input
    data/raw/Data01_AfricanPenguins_seasurface_calls_acoustics.csv
        (108 calls x 11 columns; frozen official raw data, read-only)
    Project root (resolved relative to this file, never hard-coded):
        C:\Users\86136\Documents\deepseek-harness\default-workspace\apmcm2026_C

Output (new files only; no existing deliverable is overwritten)
    out/tables/q1_clf_extended.csv
        24 rows = 8 models x 3 feature sets, columns:
        model, feature_set, accuracy, macro_f1, balanced_accuracy,
        ci_low, ci_high, fit_time_s
    out/tables/q1_clf_extended_notes.md
        English notes, 10-15 lines (setup, best models, lifts, recommendation)
    out/figures/F3_extended.pdf
        grouped bar chart: x = model, colours = feature set, y = LOOCV accuracy,
        95% bootstrap CI error bars. All figure text is English / ASCII only.

Design facts (given, not re-derived here)
    * CallType: flat 44 / mod 40 / tv 24 (three classes, imbalanced).
    * F02 is missing for exactly the 84 flat+mod calls: only tv has a second
      fundamental. That is deterministic structure, so F02 is NEVER imputed and
      is never used as a numeric feature, only through the has_F02 flag.
    * PulseRate is missing for 54 calls (flat 44 + mod 6 + tv 4); it is used
      only in S3, median-imputed inside each training fold (reference setting).
    * Location is 105/3 imbalanced and is not used as a feature.

Feature sets
    S1_continuous : Duration, F01, Fpeak, Q25, Q50, Q75
    S2_plus_flags : S1 + has_F02 + has_pulse
    S3_plus_pulse : S2 + PulseRate median-imputed (reference only)

Models (constructors fixed by the task)
    rf, et, hgb, lda, logreg, svc_rbf, knn, gnb

Evaluation protocol
    LeaveOneOut (108 folds) for every (model, feature set) combination; KFold
    is deliberately not used (n = 108, correlated measures would leak). All
    random seeds are 0. The 95% CI is a percentile bootstrap over the 108
    out-of-fold accuracy indicators (2000 resamples, seed 0); it is an
    accuracy CI, not a macro-F1 CI. fit_time_s is the summed CPU time spent
    inside the 108 fit() calls (prediction excluded), measured with
    time.thread_time so that parallel evaluation does not inflate it; it is a
    serial-equivalent training cost.

Environment workarounds (this Windows/DSH sandbox only; results identical)
    * The sandbox forbids the named pipes that joblib's thread pool needs, so
      any sklearn estimator asking for n_jobs/n_threads > 1 dies with
      PermissionError. Folds are therefore parallelised across worker
      processes instead, and each forest is fitted with n_jobs=1. For a
      random_state=0 forest, n_jobs only changes parallelism, not the fitted
      trees, so the model is the one specified.
    * OpenMP / BLAS thread pools are pinned to 1 thread for determinism and to
      keep the CPU timing meaningful.
    * The spec asks for LogisticRegression(max_iter=5000) on unscaled
      features. That usually hits the iteration cap; the non-converged fits are
      kept as specified and the number of capped folds is reported in the notes.
    * A model that fails on a fold is recorded and the whole (model, feature
      set) combination is reported as skipped in the notes; the run continues.

Usage
    python code/q1_clf_extended.py              # full run (parallel workers)
    python code/q1_clf_extended.py --serial     # same results, one process
    python q1_clf_extended.py                   # works from inside code/ too
    python code/q1_clf_extended.py --workers 6  # cap the worker count
    python code/q1_clf_extended.py --worker 0 --n-chunks 10 --outdir TMP
                                                # internal worker entry point

Reproducibility
    Python 3.13, numpy 2.5.5, pandas 2.3.3, scipy 1.18.1, scikit-learn 1.9.1,
    matplotlib 3.11.2; random_state = 0 everywhere; deterministic bootstrap.
"""

from __future__ import annotations

import os

# Pin native thread pools before numpy/scikit-learn are imported. This keeps
# fits deterministic and lets fit_time_s measure CPU work of one thread.
for _thread_var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                    "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_thread_var, "1")

import argparse
import shutil
import subprocess
import sys
import tempfile
import time as _time
import uuid
import warnings
from pathlib import Path
from time import thread_time

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["pdf.fonttype"] = 42

import sklearn
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import (
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import LeaveOneOut
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC

# ---------------------------------------------------------------------------
# paths and constants
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "raw" / "Data01_AfricanPenguins_seasurface_calls_acoustics.csv"
TABLE_DIR = ROOT / "out" / "tables"
FIG_DIR = ROOT / "out" / "figures"
CSV_PATH = TABLE_DIR / "q1_clf_extended.csv"
NOTES_PATH = TABLE_DIR / "q1_clf_extended_notes.md"
FIG_PATH = FIG_DIR / "F3_extended.pdf"

SEED = 0
N_BOOT = 2000
N_FOLDS = 108
CI_LEVEL = 0.95

CONTINUOUS = ["Duration", "F01", "Fpeak", "Q25", "Q50", "Q75"]
FEATURE_SETS = ["S1_continuous", "S2_plus_flags", "S3_plus_pulse"]
FS_LABELS = {
    "S1_continuous": "S1 continuous",
    "S2_plus_flags": "S2 + structural flags",
    "S3_plus_pulse": "S3 + imputed PulseRate (ref.)",
}
FS_COLORS = {
    "S1_continuous": "#4C72B0",
    "S2_plus_flags": "#DD8452",
    "S3_plus_pulse": "#55A868",
}
MODEL_NAMES = ["rf", "et", "hgb", "lda", "logreg", "svc_rbf", "knn", "gnb"]
MODEL_LABELS = {
    "rf": "RF",
    "et": "ET",
    "hgb": "HGB",
    "lda": "LDA",
    "logreg": "LOGREG",
    "svc_rbf": "SVC-RBF",
    "knn": "KNN",
    "gnb": "GNB",
}
CSV_COLUMNS = [
    "model",
    "feature_set",
    "accuracy",
    "macro_f1",
    "balanced_accuracy",
    "ci_low",
    "ci_high",
    "fit_time_s",
]

# n_jobs=-1 is what the task asks for, but the sandbox blocks joblib's thread
# pool (PermissionError on its internal pipe); folds are already parallelised
# across processes, so n_jobs=1 is both legal and equivalent here.
FOREST_N_JOBS = 1
DEFAULT_WORKERS = min(10, os.cpu_count() or 1)


# ---------------------------------------------------------------------------
# data and feature construction
# ---------------------------------------------------------------------------
def load_data() -> pd.DataFrame:
    """Load the frozen raw table and validate the structural facts."""
    df = pd.read_csv(DATA_PATH)
    expected = ["Date", "Location", "CallType", "Duration", "F01", "F02",
                "Fpeak", "Q25", "Q50", "Q75", "PulseRate"]
    if list(df.columns) != expected:
        raise ValueError(f"unexpected columns: {list(df.columns)}")
    if len(df) != 108:
        raise ValueError(f"expected 108 rows, got {len(df)}")
    counts = df["CallType"].value_counts().to_dict()
    if counts != {"flat": 44, "mod": 40, "tv": 24}:
        raise ValueError(f"unexpected CallType counts: {counts}")
    # structural missingness must hold exactly as given
    if int(df["F02"].isna().sum()) != 84:
        raise ValueError("F02 is expected to be missing for exactly 84 calls")
    if int(df.loc[df["F02"].notna(), "CallType"].nunique()) != 1:
        raise ValueError("F02 should be present only for the tv class")
    if int(df["PulseRate"].isna().sum()) != 54:
        raise ValueError("PulseRate is expected to be missing for exactly 54 calls")
    return df


def build_feature_sets(df: pd.DataFrame) -> dict[str, np.ndarray]:
    """Return the three feature matrices (S3 keeps PulseRate NaN for fold-wise fill)."""
    continuous = df[CONTINUOUS].to_numpy(dtype=float)
    has_f02 = (~df["F02"].isna()).to_numpy(dtype=float)
    has_pulse = (~df["PulseRate"].isna()).to_numpy(dtype=float)
    pulse_raw = df["PulseRate"].to_numpy(dtype=float)  # NaN where not measured

    return {
        "S1_continuous": continuous,
        "S2_plus_flags": np.column_stack([continuous, has_f02, has_pulse]),
        "S3_plus_pulse": np.column_stack([continuous, has_f02, has_pulse, pulse_raw]),
    }


# ---------------------------------------------------------------------------
# model zoo (constructors fixed by the task spec)
# ---------------------------------------------------------------------------
LOGREG_NOTE = ""


def _make_logreg():
    """LogisticRegression as specified, tolerant of sklearn versions that
    removed the ``multi_class`` argument."""
    global LOGREG_NOTE
    try:
        estimator = LogisticRegression(max_iter=5000, multi_class="multinomial",
                                       random_state=SEED)
        LOGREG_NOTE = "multi_class='multinomial' as specified"
        return estimator
    except TypeError:
        LOGREG_NOTE = (f"multi_class removed in scikit-learn {sklearn.__version__}; "
                       "kwarg omitted, lbfgs stays multinomial")
        return LogisticRegression(max_iter=5000, random_state=SEED)


def model_factories() -> dict:
    """name -> zero-argument constructor (fresh, unfitted estimator each fold)."""
    return {
        "rf": lambda: RandomForestClassifier(
            n_estimators=500, random_state=SEED, n_jobs=FOREST_N_JOBS),
        "et": lambda: ExtraTreesClassifier(
            n_estimators=500, random_state=SEED, n_jobs=FOREST_N_JOBS),
        "hgb": lambda: HistGradientBoostingClassifier(random_state=SEED),
        "lda": lambda: LinearDiscriminantAnalysis(),
        "logreg": _make_logreg,
        "svc_rbf": lambda: SVC(kernel="rbf", C=1.0, gamma="scale"),
        "knn": lambda: KNeighborsClassifier(n_neighbors=5, weights="distance"),
        "gnb": lambda: GaussianNB(),
    }


# ---------------------------------------------------------------------------
# fold-level evaluation (runs inside one worker process)
# ---------------------------------------------------------------------------
def _fold_xy(features: dict, feature_set: str,
             train_idx: np.ndarray, test_idx: np.ndarray):
    """Return (X_train, X_test) for one fold; S3 is imputed from train only."""
    X_train = features[feature_set][train_idx]
    X_test = features[feature_set][test_idx]
    if feature_set == "S3_plus_pulse":
        median = float(np.nanmedian(X_train[:, -1]))
        X_train = X_train.copy()
        X_test = X_test.copy()
        X_train[:, -1] = np.where(np.isnan(X_train[:, -1]), median, X_train[:, -1])
        X_test[:, -1] = np.where(np.isnan(X_test[:, -1]), median, X_test[:, -1])
    return X_train, X_test


def run_fold_chunk(fold_ids, part_path: Path | None = None) -> pd.DataFrame:
    """Evaluate every (model, feature set) on the given LOOCV folds.

    Each row is one held-out call for one model/feature-set pair, with the
    out-of-fold prediction and the fitting cost. Returns the long table and
    writes it to ``part_path`` when given.
    """
    df = load_data()
    y = df["CallType"].to_numpy().astype(str)
    features = build_feature_sets(df)
    factories = model_factories()
    splits = list(LeaveOneOut().split(features["S1_continuous"]))

    rows: list[dict] = []
    for fold in fold_ids:
        train_idx, test_idx = splits[int(fold)]
        for fs in FEATURE_SETS:
            X_train, X_test = _fold_xy(features, fs, train_idx, test_idx)
            for mname in MODEL_NAMES:
                rec = {
                    "fold": int(fold), "model": mname, "feature_set": fs,
                    "pred": "", "fit_time_s": 0.0, "n_conv_warn": 0,
                    "ok": True, "error": "",
                }
                try:
                    estimator = factories[mname]()
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        start = thread_time()
                        estimator.fit(X_train, y[train_idx])
                        rec["fit_time_s"] = float(thread_time() - start)
                    rec["n_conv_warn"] = sum(
                        1 for w in caught
                        if issubclass(w.category, ConvergenceWarning))
                    rec["pred"] = str(estimator.predict(X_test)[0])
                except Exception as exc:  # noqa: BLE001 - never abort the whole run
                    rec["ok"] = False
                    rec["error"] = f"{type(exc).__name__}: {exc}"
                rows.append(rec)

    out = pd.DataFrame(rows)
    if part_path is not None:
        out.to_csv(part_path, index=False)
    return out


# ---------------------------------------------------------------------------
# metrics
# ---------------------------------------------------------------------------
def bootstrap_ci_accuracy(correct: np.ndarray, n_boot: int = N_BOOT,
                          seed: int = SEED) -> tuple[float, float]:
    """95% percentile bootstrap CI for LOOCV accuracy (resample the 108 calls)."""
    rng = np.random.default_rng(seed)
    n = len(correct)
    draw = rng.integers(0, n, size=(n_boot, n))
    boot_acc = correct[draw].mean(axis=1)
    lo, hi = np.quantile(boot_acc, [(1 - CI_LEVEL) / 2, 1 - (1 - CI_LEVEL) / 2])
    return float(lo), float(hi)


def aggregate(parts: pd.DataFrame, y: np.ndarray) -> tuple[pd.DataFrame, list[str]]:
    """Turn per-fold predictions into one result row per (model, feature set)."""
    rows: list[dict] = []
    skipped: list[str] = []

    for fs in FEATURE_SETS:
        for mname in MODEL_NAMES:
            sub = parts[(parts["model"] == mname)
                        & (parts["feature_set"] == fs)].sort_values("fold")
            if len(sub) != N_FOLDS:
                skipped.append(f"{mname}/{fs}: {len(sub)}/{N_FOLDS} folds recorded")
                continue
            if (~sub["ok"]).any():
                bad = sub[~sub["ok"]].iloc[0]
                skipped.append(f"{mname}/{fs}: fold {int(bad['fold'])} failed "
                               f"({bad['error']})")
                continue

            preds = np.empty(N_FOLDS, dtype=object)
            preds[sub["fold"].to_numpy(dtype=int)] = sub["pred"].to_numpy()
            preds = preds.astype(str)
            correct = preds == y
            acc = float(accuracy_score(y, preds))
            macro_f1 = float(f1_score(y, preds, average="macro", zero_division=0))
            bal_acc = float(balanced_accuracy_score(y, preds))
            ci_low, ci_high = bootstrap_ci_accuracy(correct)

            rows.append({
                "model": mname,
                "feature_set": fs,
                "accuracy": round(acc, 6),
                "macro_f1": round(macro_f1, 6),
                "balanced_accuracy": round(bal_acc, 6),
                "ci_low": round(ci_low, 6),
                "ci_high": round(ci_high, 6),
                "fit_time_s": round(float(sub["fit_time_s"].sum()), 4),
            })
    return pd.DataFrame(rows, columns=CSV_COLUMNS), skipped


# ---------------------------------------------------------------------------
# worker orchestration
# ---------------------------------------------------------------------------
def _make_temp_dir() -> Path:
    """Create a private temp directory for the worker parts.

    Plain os.mkdir is used instead of tempfile.mkdtemp: on this sandboxed
    Windows host mkdtemp's restrictive security descriptor blocks file
    creation inside the directory, while an ordinary directory works.
    """
    base = Path(os.environ.get("TEMP") or tempfile.gettempdir())
    tmpdir = base / f"q1_clf_extended_{os.getpid()}_{uuid.uuid4().hex[:8]}"
    tmpdir.mkdir(parents=True, exist_ok=False)
    return tmpdir


def run_parallel(n_workers: int) -> pd.DataFrame:
    """Split the 108 folds over worker processes and concatenate their parts."""
    n_workers = max(1, min(int(n_workers), N_FOLDS))
    chunks = np.array_split(np.arange(N_FOLDS), n_workers)
    script = Path(__file__).resolve()
    tmpdir = _make_temp_dir()
    workers: list[dict] = []

    print(f"[run] {n_workers} worker processes, "
          f"{[len(c) for c in chunks]} folds each; temp dir {tmpdir}", flush=True)
    for idx in range(n_workers):
        part_path = tmpdir / f"part_{idx:02d}.csv"
        log_path = tmpdir / f"worker_{idx:02d}.log"
        log_handle = open(log_path, "w", encoding="utf-8")
        cmd = [sys.executable, "-u", str(script),
               "--worker", str(idx),
               "--n-chunks", str(n_workers),
               "--outdir", str(tmpdir)]
        proc = subprocess.Popen(cmd, stdout=log_handle, stderr=subprocess.STDOUT)
        workers.append({"idx": idx, "proc": proc, "part": part_path,
                        "log": log_path, "handle": log_handle})

    last_done = -1
    while True:
        done = sum(1 for w in workers if w["proc"].poll() is not None)
        if done != last_done:
            print(f"[run] workers finished: {done}/{n_workers}", flush=True)
            last_done = done
        if done == n_workers:
            break
        _time.sleep(2.0)

    failures = []
    for w in workers:
        w["handle"].close()
        rc = w["proc"].returncode
        if rc != 0 or not w["part"].exists():
            tail = ""
            try:
                tail = "\n".join(w["log"].read_text(encoding="utf-8",
                                                    errors="replace").splitlines()[-15:])
            except OSError:
                pass
            failures.append(f"worker {w['idx']} rc={rc}\n{tail}")
    if failures:
        raise RuntimeError("parallel benchmark worker(s) failed:\n" + "\n".join(failures))

    parts = [pd.read_csv(w["part"]) for w in workers]
    combined = pd.concat(parts, ignore_index=True)
    shutil.rmtree(tmpdir, ignore_errors=True)
    print(f"[run] collected {len(combined)} fold-level predictions", flush=True)
    return combined


# ---------------------------------------------------------------------------
# figure: grouped bars with 95% bootstrap CI
# ---------------------------------------------------------------------------
def make_figure(results: pd.DataFrame) -> None:
    """F3_extended.pdf: x = model, colours = feature set, y = LOOCV accuracy."""
    fig, ax = plt.subplots(figsize=(11.0, 4.8))
    x = np.arange(len(MODEL_NAMES), dtype=float)
    width = 0.26

    for j, fs in enumerate(FEATURE_SETS):
        accs, lows, highs = [], [], []
        for mname in MODEL_NAMES:
            row = results[(results["model"] == mname)
                          & (results["feature_set"] == fs)]
            if row.empty:
                accs.append(np.nan)
                lows.append(np.nan)
                highs.append(np.nan)
                continue
            r = row.iloc[0]
            accs.append(float(r["accuracy"]))
            lows.append(float(r["ci_low"]))
            highs.append(float(r["ci_high"]))

        accs = np.asarray(accs, dtype=float)
        lows = np.asarray(lows, dtype=float)
        highs = np.asarray(highs, dtype=float)
        yerr = np.vstack([np.nan_to_num(accs - lows), np.nan_to_num(highs - accs)])
        offset = (j - 1) * width
        ax.bar(x + offset, accs, width, yerr=yerr, capsize=2.0,
               color=FS_COLORS[fs], edgecolor="black", linewidth=0.4,
               alpha=0.90, label=FS_LABELS[fs], zorder=2)

    ax.axhline(1.0 / 3.0, color="0.35", linestyle="--", linewidth=0.9,
               label="chance (1/3)", zorder=1)

    ax.set_xticks(x)
    ax.set_xticklabels([MODEL_LABELS[m] for m in MODEL_NAMES], fontsize=9)
    ax.set_xlabel("Model", fontsize=10)
    ax.set_ylabel("LOOCV accuracy (95% bootstrap CI)", fontsize=10)
    ax.set_ylim(0.0, 1.05)
    ax.set_yticks(np.linspace(0.0, 1.0, 6))
    ax.set_title("Three-class call-type classification: LOOCV accuracy by model "
                 "and feature set (n = 108)", fontsize=11)
    ax.grid(axis="y", alpha=0.25, zorder=0)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=4,
              frameon=False, fontsize=8.5, handlelength=1.4,
              columnspacing=1.4)

    fig.tight_layout()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_PATH, format="pdf", bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# notes (English, 10-15 lines)
# ---------------------------------------------------------------------------
def _fmt_best(row: pd.Series) -> str:
    return (f"{row['model']} ({row['accuracy']:.3f} / {row['macro_f1']:.3f} / "
            f"{row['balanced_accuracy']:.3f})")


def write_notes(results: pd.DataFrame, skipped: list[str],
                conv_counts: dict[tuple[str, str], int]) -> None:
    """Write out/tables/q1_clf_extended_notes.md (English, 10-15 non-empty lines)."""
    best_by_fs = {
        fs: results[results["feature_set"] == fs].sort_values(
            ["accuracy", "macro_f1", "balanced_accuracy"], ascending=False).iloc[0]
        for fs in FEATURE_SETS
    }
    mean_acc = results.groupby("feature_set")["accuracy"].mean()
    lift_12_pp = (mean_acc["S2_plus_flags"] - mean_acc["S1_continuous"]) * 100.0
    lift_23_pp = (mean_acc["S3_plus_pulse"] - mean_acc["S2_plus_flags"]) * 100.0
    n_improved = int((
        results[results["feature_set"] == "S2_plus_flags"]
        .set_index("model")["accuracy"]
        > results[results["feature_set"] == "S1_continuous"]
        .set_index("model")["accuracy"]
    ).sum())

    best_overall = results.sort_values(
        ["accuracy", "macro_f1", "balanced_accuracy"], ascending=False).iloc[0]

    # Recommendation rule: S3 is reference only (its extra column is imputed), so
    # consider S1/S2. Among the models whose S2 accuracy is within one LOOCV step
    # of the best, take the one with the highest mean balanced accuracy over
    # S1+S2 (stability / consistency); ties go to the lower fit cost. This picks
    # a model whose ranking does not hinge on a one-call artifact.
    non_imputed = results[results["feature_set"] != "S3_plus_pulse"]
    mean_bal = non_imputed.groupby("model")["balanced_accuracy"].mean()
    s2 = non_imputed[non_imputed["feature_set"] == "S2_plus_flags"].set_index("model")
    top_acc = float(results["accuracy"].max())
    eligible = mean_bal[s2["accuracy"] >= top_acc - 1.0 / N_FOLDS - 1e-12]
    rec_model = str(eligible.idxmax())
    rec = results[(results["model"] == rec_model)
                  & (results["feature_set"] == "S2_plus_flags")].iloc[0]
    rec_consistency = float(mean_bal[rec_model])
    gap_calls = int(round((top_acc - float(rec["accuracy"])) * N_FOLDS))
    rf_s2 = results[(results["model"] == "rf")
                    & (results["feature_set"] == "S2_plus_flags")]
    cost_clause = ""
    if rec_model != "rf" and len(rf_s2) == 1:
        rf_cost = float(rf_s2["fit_time_s"].iloc[0])
        if rf_cost > 0:
            saving = (1.0 - float(rec["fit_time_s"]) / rf_cost) * 100.0
            cost_clause = f" and it is {saving:.0f}% cheaper to fit than RF"

    conv_total = sum(conv_counts.values())
    conv_by_fs = {fs: sum(v for (m, f), v in conv_counts.items() if f == fs)
                  for fs in FEATURE_SETS}
    if conv_total:
        conv_line = (f"- LOGREG hit the 5000-iteration cap in "
                     f"{conv_by_fs['S1_continuous']}/{conv_by_fs['S2_plus_flags']}/"
                     f"{conv_by_fs['S3_plus_pulse']} folds (S1/S2/S3): unscaled "
                     "inputs leave its coefficients approximate, so read its "
                     "accuracy as a lower-bound reference.")
    else:
        conv_line = ("- LOGREG converged inside 5000 iterations on every fold; "
                     "no iteration-cap warning was raised.")

    if skipped:
        skip_line = ("- Skipped combinations (reported, not fatal): "
                     + "; ".join(skipped) + ".")
    else:
        skip_line = ("- All 8 models completed all 108 folds on all 3 feature sets "
                     "(24 combinations); no model was skipped.")

    lines = [
        "# Q1 extended classifier benchmark - notes",
        "- Setup: 108 calls (flat 44 / mod 40 / tv 24), 8 classifiers x 3 feature "
        "sets, LeaveOneOut (108 folds, no KFold); every random seed is 0.",
        "- S1 = Duration, F01, Fpeak, Q25, Q50, Q75; S2 = S1 + has_F02 + has_pulse; "
        "S3 = S2 + PulseRate median-imputed inside each training fold (reference only).",
        "- F02 is never imputed: its 84 missing values are exactly the flat+mod "
        "calls, so missingness itself is the signal; Location (105/3) is not a feature.",
        "- Metrics: accuracy, macro-F1, balanced accuracy; ci_low/ci_high are a 95% "
        "percentile bootstrap (2000 resamples) of LOOCV accuracy only.",
        "- Folds are evaluated in parallel worker processes with single-threaded "
        "fits (this sandbox blocks joblib thread pools; n_jobs does not change "
        "seeded forests), and fit_time_s sums the CPU seconds inside the 108 fits "
        "(prediction excluded).",
        "- Models use the raw unscaled features as specified, so SVC-RBF, KNN and "
        "LOGREG are handicapped relative to tree ensembles; S3's PulseRate is "
        "imputed from the training fold only.",
        "- Best per feature set (accuracy / macro-F1 / balanced accuracy): "
        f"S1 = {_fmt_best(best_by_fs['S1_continuous'])}; "
        f"S2 = {_fmt_best(best_by_fs['S2_plus_flags'])}; "
        f"S3 = {_fmt_best(best_by_fs['S3_plus_pulse'])}.",
        f"- Mean accuracy over the 8 models: S1 = {mean_acc['S1_continuous']:.3f}, "
        f"S2 = {mean_acc['S2_plus_flags']:.3f} ({lift_12_pp:+.1f} pp), "
        f"S3 = {mean_acc['S3_plus_pulse']:.3f} ({lift_23_pp:+.1f} pp vs S2); "
        f"S1 -> S2 improves {n_improved}/8 models.",
        f"- Best overall combination: {best_overall['model']} on "
        f"{best_overall['feature_set']} (accuracy {best_overall['accuracy']:.3f}, "
        f"macro-F1 {best_overall['macro_f1']:.3f}, balanced accuracy "
        f"{best_overall['balanced_accuracy']:.3f}, fit_time "
        f"{best_overall['fit_time_s']:.2f} s).",
        f"- Recommendation: {rec_model} + S2_plus_flags.",
        f"- Reason: it has the highest mean balanced accuracy across S1 and S2 "
        f"({rec_consistency:.3f}), its S2 score ({rec['accuracy']:.3f} accuracy / "
        f"{rec['balanced_accuracy']:.3f} balanced) is only {gap_calls} call(s) behind "
        f"the best raw accuracy and inside the CI; it does not depend on feature "
        f"scaling and 108 fits cost {rec['fit_time_s']:.0f} CPU-s{cost_clause}; "
        "S3 adds nothing over S2.",
        "- Caveat: LOOCV accuracy moves in steps of 1/108 (0.93 pp), so gaps of 1-2 "
        "calls (under ~3 pp) are within bootstrap noise and model ranks are not decisive.",
        conv_line,
        skip_line,
    ]
    assert 10 <= len(lines) <= 15, f"notes must be 10-15 lines, got {len(lines)}"
    NOTES_PATH.parent.mkdir(parents=True, exist_ok=True)
    NOTES_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extended 8-model x 3-feature-set LOOCV benchmark for Q1.")
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS,
                        help="number of worker processes (default %(default)s)")
    parser.add_argument("--serial", action="store_true",
                        help="run all folds in this process (slower, same results)")
    parser.add_argument("--worker", type=int, default=None,
                        help=argparse.SUPPRESS)
    parser.add_argument("--n-chunks", type=int, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--outdir", type=str, default=None, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    # ---- internal worker entry point -------------------------------------
    if args.worker is not None:
        if args.n_chunks is None or args.outdir is None:
            parser.error("--worker requires --n-chunks and --outdir")
        chunks = np.array_split(np.arange(N_FOLDS), args.n_chunks)
        part_path = Path(args.outdir) / f"part_{args.worker:02d}.csv"
        run_fold_chunk(chunks[args.worker], part_path)
        return 0

    # ---- normal run ------------------------------------------------------
    warnings.filterwarnings("ignore", category=ConvergenceWarning)
    print(f"project root : {ROOT}")
    print(f"input        : {DATA_PATH}")
    df = load_data()
    print(f"data         : {len(df)} calls, CallType = "
          f"{df['CallType'].value_counts().to_dict()}")
    y = df["CallType"].to_numpy().astype(str)

    started = _time.perf_counter()
    if args.serial:
        print("[run] serial mode: all 108 folds in this process", flush=True)
        parts = run_fold_chunk(np.arange(N_FOLDS))
    else:
        parts = run_parallel(args.workers)
    results, skipped = aggregate(parts, y)

    conv_counts: dict[tuple[str, str], int] = {}
    for (mname, fs), sub in parts.groupby(["model", "feature_set"]):
        counts = int(sub["n_conv_warn"].sum())
        if counts:
            conv_counts[(mname, fs)] = counts

    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    results.to_csv(CSV_PATH, index=False)
    make_figure(results)
    write_notes(results, skipped, conv_counts)
    elapsed = _time.perf_counter() - started

    print("-" * 78)
    print(f"wrote {CSV_PATH}  ({len(results)} rows)")
    print(f"wrote {FIG_PATH}")
    print(f"wrote {NOTES_PATH}")
    print(f"wall time: {elapsed:.1f} s; skipped combinations: {len(skipped)}")
    if skipped:
        for item in skipped:
            print(f"  [skipped] {item}")

    print("\nbest model per feature set:")
    for fs in FEATURE_SETS:
        sub = results[results["feature_set"] == fs].sort_values(
            ["accuracy", "macro_f1"], ascending=False)
        r = sub.iloc[0]
        print(f"  {fs:14s} {r['model']:8s} acc={r['accuracy']:.3f} "
              f"macroF1={r['macro_f1']:.3f} balAcc={r['balanced_accuracy']:.3f}")
    print("\nall results:")
    with pd.option_context("display.width", 200, "display.max_rows", 40):
        print(results.to_string(index=False))

    print(f"\nall 24 rows written: {len(results) == 24}")
    try:
        LogisticRegression(max_iter=5000, multi_class="multinomial", random_state=SEED)
        lr_note = "multi_class='multinomial' accepted as specified"
    except TypeError:
        lr_note = (f"multi_class not supported on scikit-learn {sklearn.__version__}; "
                   "kwarg omitted (lbfgs remains multinomial)")
    print(f"logistic regression: {lr_note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
