"""Task 3 (A5): correct chance baselines for the three-class task.

Baselines
    majority class            44/108 = 40.74%
    prior-expected accuracy   sum_i p_i^2 = 35.25%
    balanced 1/3              33.33% (reference only; not the task's balance)
    1000 group-size-preserving label permutations through the same 108-fold
    LOOCV pipeline, with a fast multinomial logistic regression as classifier.

The permutation classifier is a Newton/IRLS multinomial logit with in-fold
standardisation and L2 penalty.  It reproduces scikit-learn's LOOCV
predictions on 108/108 S2 folds and 107/108 S1 folds; both observed values are
reported so the comparison is transparent.

Outputs
    q1_baselines.csv
    cache/q1_baselines_perm_null.csv
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from scipy import stats

import q1_common as c

import os
N_PERM_BASE = int(os.environ.get("Q1_N_PERM_BASE", "1000"))
WORKERS = int(os.environ.get("Q1_WORKERS", "10"))
CACHE_DIR = c.ANALYSIS_DIR / "cache"
CACHE_PATH = CACHE_DIR / "q1_baselines_perm_null.csv"

_W = {}


def _init_worker(X1, X2, y):
    _W["X"] = {"S1": X1, "S2": X2}
    _W["y"] = y


def _perm_job(job):
    fs, i = job
    rng = np.random.default_rng(c.PERM_SEED + int(i))
    yp = rng.permutation(_W["y"])
    pred = c.fast_mnl_loocv(_W["X"][fs], yp)
    return fs, int(i), float(np.mean(pred == yp))


def main() -> int:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    df = c.load_data()
    y = df["CallType"].to_numpy()
    yc = c.class_codes(df)
    X1, X2 = c.feature_sets(df)["S1"], c.feature_sets(df)["S2"]

    n = len(y)
    counts = {t: int((y == t).sum()) for t in c.CLASSES}
    majority = max(counts.values()) / n
    priors = np.array([counts[t] / n for t in c.CLASSES])
    prior_expected = float(np.sum(priors ** 2))
    balanced = 1.0 / 3.0

    # observed accuracies
    p1_fast = c.fast_mnl_loocv(X1, yc)
    p2_fast = c.fast_mnl_loocv(X2, yc)
    obs_fast = {"S1": float(np.mean(p1_fast == yc)),
                "S2": float(np.mean(p2_fast == yc))}
    p1_sk = c.sklearn_loocv(X1, y, model="logreg")
    p2_sk = c.sklearn_loocv(X2, y, model="logreg")
    obs_sk = {"S1": float(np.mean(p1_sk == y)), "S2": float(np.mean(p2_sk == y))}

    bench = pd.read_csv(c.REPO_ROOT / "2026APMCM_C_Q1Q3" / "data_derived"
                        / "q1_clf_bench_v2.csv")
    def bench_acc(model, fs):
        r = bench[(bench["model"] == model) & (bench["feature_set"] == fs)].iloc[0]
        return float(r["accuracy"]), int(round(float(r["accuracy"]) * n))
    et_s1_acc, et_s1_n = bench_acc("et", "S1_continuous")
    lr_s2_acc, lr_s2_n = bench_acc("logreg", "S2_plus_flags")
    gnb_s2_acc, gnb_s2_n = bench_acc("gnb", "S2_plus_flags")
    lr_s1_acc, lr_s1_n = bench_acc("logreg", "S1_continuous")

    # ------------------------------------------------------------------
    # permutation null, cached and resumable
    # ------------------------------------------------------------------
    done = {}
    if CACHE_PATH.exists():
        cache = pd.read_csv(CACHE_PATH)
        done = {(r["feature_set"], int(r["perm_index"])): float(r["accuracy"])
                for _, r in cache.iterrows()}
        print(f"resuming from cache: {len(done)} results")
    jobs = [(fs, i) for fs in ["S1", "S2"] for i in range(N_PERM_BASE)
            if (fs, i) not in done]
    print(f"permutation jobs to run: {len(jobs)}")

    if jobs:
        results = dict(done)
        n_done = 0
        with ProcessPoolExecutor(max_workers=WORKERS,
                                 initializer=_init_worker,
                                 initargs=(X1, X2, yc)) as ex:
            futures = {ex.submit(_perm_job, j): j for j in jobs}
            for fut in as_completed(futures):
                fs, i, acc = fut.result()
                results[(fs, i)] = acc
                n_done += 1
                if n_done % 250 == 0:
                    print(f"  {n_done}/{len(jobs)} permutations done")
                    out = pd.DataFrame(
                        [{"feature_set": fs, "perm_index": i, "accuracy": v}
                         for (fs, i), v in sorted(results.items())])
                    out.to_csv(CACHE_PATH, index=False, float_format="%.17g")
        out = pd.DataFrame([{"feature_set": fs, "perm_index": i, "accuracy": v}
                            for (fs, i), v in sorted(results.items())])
        out.to_csv(CACHE_PATH, index=False, float_format="%.17g")
        done = results
    null = {fs: np.array([done[(fs, i)] for i in range(N_PERM_BASE)])
            for fs in ["S1", "S2"]}

    def p_from_null(observed, fs):
        return c.permutation_p(float(observed), null[fs], greater=True)

    rows = []

    def add(comparison, fs, classifier, n_correct, acc, reference,
            ref_acc, p_perm="", p_binom="", note=""):
        rows.append({
            "comparison": comparison, "feature_set": fs,
            "classifier": classifier,
            "observed_n_correct": n_correct,
            "observed_accuracy": round(float(acc), 6),
            "reference": reference,
            "reference_accuracy": (round(float(ref_acc), 6)
                                   if ref_acc != "" else ""),
            "diff_pp": (round(100.0 * (float(acc) - float(ref_acc)), 4)
                        if ref_acc != "" else ""),
            "null_mean": round(float(null[fs].mean()), 6) if fs in null else "",
            "null_q95": round(float(np.quantile(null[fs], 0.95)), 6)
                        if fs in null else "",
            "null_q99": round(float(np.quantile(null[fs], 0.99)), 6)
                        if fs in null else "",
            "p_perm": round(float(p_perm), 6) if p_perm != "" else "",
            "n_perm": N_PERM_BASE if fs in null else "",
            "p_exact_binom": (float(f"{float(p_binom):.6g}")
                              if p_binom != "" else ""),
            "seed": c.PERM_SEED, "note": note,
        })

    # baseline reference rows
    add("reference_level", "", "", "", majority, "majority class (flat)",
        majority, note=f"flat {counts['flat']}/{n}")
    add("reference_level", "", "", "", prior_expected,
        "prior-expected sum p_i^2", prior_expected,
        note="(44^2+40^2+24^2)/108^2")
    add("reference_level", "", "", "", balanced, "balanced three-class 1/3",
        balanced, note="reference only; the task's classes are 44/40/24")

    # model vs baselines
    add("S1_best_vs_majority", "S1", "et", et_s1_n, et_s1_acc,
        "majority class", majority,
        p_binom=stats.binomtest(et_s1_n, n, majority,
                                alternative="greater").pvalue,
        note="best S1 model from q1_clf_bench_v2.csv")
    add("S2_logreg_vs_majority", "S2", "logreg", lr_s2_n, lr_s2_acc,
        "majority class", majority,
        p_binom=stats.binomtest(lr_s2_n, n, majority,
                                alternative="greater").pvalue,
        note="best S2 model from q1_clf_bench_v2.csv")
    add("S1_best_vs_prior", "S1", "et", et_s1_n, et_s1_acc,
        "prior-expected", prior_expected,
        p_binom=stats.binomtest(et_s1_n, n, prior_expected,
                                alternative="greater").pvalue)
    add("S2_logreg_vs_prior", "S2", "logreg", lr_s2_n, lr_s2_acc,
        "prior-expected", prior_expected,
        p_binom=stats.binomtest(lr_s2_n, n, prior_expected,
                                alternative="greater").pvalue)

    # permutation null rows
    for fs in ["S1", "S2"]:
        p, n_ext = p_from_null(obs_fast[fs], fs)
        add(f"{fs}_permutation", fs, "fast_mnl", int(round(obs_fast[fs] * n)),
            obs_fast[fs], "group-size-preserving permutation null", "",
            p_perm=p,
            note=f"observed fast-MNL accuracy; {n_ext} null accuracies >= "
                 f"observed; sklearn logreg observed {obs_sk[fs]:.6f}")
    # percentile positions of the reported benchmark accuracies
    p, n_ext = p_from_null(obs_sk["S1"], "S1")
    add("S1_logreg_permutation_reference", "S1", "logreg", lr_s1_n,
        obs_sk["S1"], "S1 permutation null", "", p_perm=p,
        note=f"scikit-learn logreg observed; {n_ext} null >= observed")
    p, n_ext = p_from_null(et_s1_acc, "S1")
    add("S1_et_permutation_reference", "S1", "et", et_s1_n, et_s1_acc,
        "S1 permutation null (MNL reference)", "", p_perm=p,
        note=f"APPROXIMATE: ET accuracy placed against the MNL null; "
             f"{n_ext} null >= observed")
    p, n_ext = p_from_null(lr_s2_acc, "S2")
    add("S2_logreg_permutation", "S2", "logreg", lr_s2_n, lr_s2_acc,
        "S2 permutation null", "", p_perm=p,
        note=f"scikit-learn logreg observed; {n_ext} null >= observed")
    add("S2_gnb_vs_majority", "S2", "gnb", gnb_s2_n, gnb_s2_acc,
        "majority class", majority,
        p_binom=stats.binomtest(gnb_s2_n, n, majority,
                                alternative="greater").pvalue,
        note="GaussianNB, from q1_clf_bench_v2.csv")

    out = pd.DataFrame(rows)
    c.write_csv(out, "q1_baselines.csv")

    print(f"majority={majority:.6f}; prior_expected={prior_expected:.6f}; "
          f"balanced={balanced:.6f}")
    print(f"fast MNL observed: S1={obs_fast['S1']:.6f}, S2={obs_fast['S2']:.6f}; "
          f"sklearn logreg: S1={obs_sk['S1']:.6f}, S2={obs_sk['S2']:.6f}")
    for fs in ["S1", "S2"]:
        print(f"{fs} null: mean={null[fs].mean():.6f}, "
              f"q95={np.quantile(null[fs],0.95):.6f}, "
              f"q99={np.quantile(null[fs],0.99):.6f}, "
              f"max={null[fs].max():.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
