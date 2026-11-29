"""Shared helpers for the EX1 / Q1 award-level re-analysis.

Everything here is deterministic: every random process takes an explicit seed.
Paths are resolved from this file, never hard-coded, so the analysis can be
re-run from any checkout location.
"""

from __future__ import annotations

import os

# Pin native thread pools before numpy/scikit-learn are imported.  This keeps
# fits deterministic and makes process-level parallelism scale.
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

SCRIPT_DIR = Path(__file__).resolve().parent
ANALYSIS_DIR = SCRIPT_DIR.parent
REPO_ROOT = ANALYSIS_DIR.parents[1]
DATA_PATH = (REPO_ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw"
             / "Data01_AfricanPenguins_seasurface_calls_acoustics.csv")
FIG_DIR = ANALYSIS_DIR / "figures"

# Unified "Sea Salt Coral" figure style (paper_work/style/sci_style.py).
STYLE_DIR = REPO_ROOT / "paper_work" / "style"
if str(STYLE_DIR) not in sys.path:
    sys.path.insert(0, str(STYLE_DIR))
import sci_style  # noqa: E402  (needs STYLE_DIR on sys.path first)

# ---------------------------------------------------------------------------
# fixed design constants
# ---------------------------------------------------------------------------
CLASSES = ["flat", "mod", "tv"]
COLORS = dict(sci_style.COLORS)
FILLS = dict(sci_style.FILLS)
MARKERS = {"flat": "o", "mod": "s", "tv": "^"}
LINESTYLES = {"flat": "-", "mod": "--", "tv": ":"}
SEED = 0                 # model-level randomness (scikit-learn random_state)
PERM_SEED = 20261129     # label permutations
N_PERM = 1000
N_BOOT = 2000
CI_LEVEL = 0.95
LOW_FPEAK_HZ = 500.0     # a-priori threshold: lower mode of the Fpeak mixture
FUNDAMENTAL_TOL = 0.05   # |Fpeak/F01 - 1| <= 5% => strongest peak is fundamental
CONTINUOUS = ["Duration", "F01", "Fpeak", "Q25", "Q50", "Q75"]
FLAGS = ["has_F02", "has_pulse"]
MEASURES8 = ["Duration", "F01", "F02", "Fpeak", "Q25", "Q50", "Q75", "PulseRate"]
FEATURE_GROUP = {
    "Duration": "temporal",
    "F01": "source",
    "F02": "source",
    "Fpeak": "source",
    "Q25": "filter",
    "Q50": "filter",
    "Q75": "filter",
    "PulseRate": "temporal",
    "has_F02": "structure",
    "has_pulse": "structure",
}


# ---------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------
def load_data() -> pd.DataFrame:
    """Load Data01 and add the derived structural/shape columns used here."""
    df = pd.read_csv(DATA_PATH)
    df["Date"] = pd.to_datetime(df["Date"], dayfirst=True)
    df["call_index"] = np.arange(1, len(df) + 1)
    df["has_F02"] = df["F02"].notna().astype(int)
    df["has_pulse"] = df["PulseRate"].notna().astype(int)
    df["fpeak_ratio"] = df["Fpeak"] / df["F01"]
    df["fundamental_peak"] = (df["fpeak_ratio"] - 1.0).abs() <= FUNDAMENTAL_TOL
    df["low_fpeak"] = df["Fpeak"] < LOW_FPEAK_HZ

    counts = df["CallType"].value_counts().to_dict()
    assert counts == {"flat": 44, "mod": 40, "tv": 24}, counts
    assert len(df) == 108
    assert int(df["F02"].isna().sum()) == 84
    assert int(df["PulseRate"].isna().sum()) == 54
    return df


def feature_sets(df: pd.DataFrame) -> dict[str, np.ndarray]:
    """S1 = six continuous; S2 = S1 + has_F02 + has_pulse."""
    X1 = df[CONTINUOUS].to_numpy(dtype=float)
    flags = df[FLAGS].to_numpy(dtype=float)
    return {"S1": X1, "S2": np.column_stack([X1, flags])}


def class_codes(df: pd.DataFrame) -> np.ndarray:
    return pd.Categorical(df["CallType"], categories=CLASSES).codes.astype(int)


# ---------------------------------------------------------------------------
# statistics helpers
# ---------------------------------------------------------------------------
def bh_adjust(pvals) -> np.ndarray:
    """Benjamini-Hochberg FDR, NaNs passed through."""
    p = np.asarray(pvals, dtype=float)
    out = np.full(p.shape, np.nan)
    ok = ~np.isnan(p)
    m = int(ok.sum())
    if m == 0:
        return out
    idx = np.where(ok)[0]
    order = idx[np.argsort(p[idx])]
    ranked = p[order]
    adj = ranked * m / np.arange(1, m + 1)
    adj = np.minimum.accumulate(adj[::-1])[::-1]
    out[order] = np.clip(adj, 0.0, 1.0)
    return out


def cliffs_delta(a, b) -> float:
    """Cliff's delta = 2*U/(n_a*n_b) - 1 (positive => a values larger)."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if len(a) == 0 or len(b) == 0:
        return float("nan")
    u = stats.mannwhitneyu(a, b, alternative="two-sided").statistic
    return float(2.0 * u / (len(a) * len(b)) - 1.0)


def epsilon_squared(h: float, n: int, k: int) -> float:
    """Kruskal-Wallis epsilon-squared effect size, clipped at zero."""
    return float(max(0.0, (h - k + 1.0) / (n - k)))


def bootstrap_ci(values, stat=np.mean, n_boot: int = N_BOOT,
                 seed: int = SEED, alpha: float = 0.05):
    """Percentile bootstrap of a statistic over independent units."""
    x = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    n = len(x)
    draws = rng.integers(0, n, size=(n_boot, n))
    boot = np.array([stat(x[d]) for d in draws])
    lo, hi = np.quantile(boot, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def bootstrap_recall_ci(correct: np.ndarray, n_boot: int = N_BOOT,
                        seed: int = SEED, alpha: float = 0.05):
    """Percentile CI for a class recall from its 0/1 correctness vector."""
    return bootstrap_ci(correct, stat=np.mean, n_boot=n_boot, seed=seed,
                        alpha=alpha)


def permutation_p(observed: float, null, greater: bool = True,
                  tol: float = 1e-9) -> tuple[float, int]:
    """(1 + #extreme)/(n_perm + 1) permutation p-value.

    ``tol`` absorbs the 8-decimal rounding of permutation accuracies stored in
    the cache: an accuracy exactly equal to the observed value must count as a
    tie, not as a miss.  The tolerance is far smaller than the 1/108 = 0.00926
    resolution of an accuracy.
    """
    null = np.asarray(null, dtype=float)
    if greater:
        n_ext = int(np.sum(null >= observed - tol))
    else:
        n_ext = int(np.sum(null <= observed + tol))
    return float((1 + n_ext) / (len(null) + 1)), n_ext


def wilks_lambda(X: np.ndarray, y: np.ndarray, n_classes: int = 3) -> dict:
    """Wilks' lambda for one-way MANOVA / DFA.

    Returns the overall lambda, chi-square approximation, df, p, and the
    per-discriminant-function lambdas (Rencher's formulation).  If the
    within-class scatter W is singular and the between-class scatter has
    variance in the null space of W, separation is perfect and lambda = 0.
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    n, p = X.shape
    k = n_classes
    means = np.array([X[y == c].mean(axis=0) for c in range(k)])
    priors = np.array([(y == c).mean() for c in range(k)])
    grand = X.mean(axis=0)
    W = np.zeros((p, p))
    B = np.zeros((p, p))
    for c in range(k):
        Xc = X[y == c] - means[c]
        W += Xc.T @ Xc
        d = means[c] - grand
        B += len(Xc) * np.outer(d, d)

    # perfect separation in the null space of W?
    wvals, wvecs = np.linalg.eigh(W)
    tol = max(wvals.max(), 1.0) * 1e-10
    null_vecs = wvecs[:, wvals <= tol]
    perfect = False
    if null_vecs.shape[1] > 0:
        proj = null_vecs.T @ B @ null_vecs
        perfect = bool(np.max(np.diag(proj)) > 1e-8 * max(np.trace(B), 1.0))

    if perfect:
        return {"lambda": 0.0, "chi2": float("inf"), "df": p * (k - 1),
                "p": 0.0, "perfect_separation": True,
                "eigenvalues": None, "functions": []}

    Wp = np.linalg.pinv(W, rcond=tol / max(wvals.max(), 1.0))
    ev = np.linalg.eigvals(Wp @ B).real
    ev = np.sort(ev)[::-1]
    ev = np.clip(ev, 0.0, None)
    ev = ev[ev > 1e-10]
    s = len(ev)
    lam = float(np.prod([1.0 / (1.0 + e) for e in ev]))
    df = p * (k - 1)
    chi2 = float(-(n - 1 - (p + k) / 2.0) * np.log(max(lam, 1e-300)))
    pval = float(stats.chi2.sf(chi2, df))
    functions = []
    for j in range(1, s + 1):
        lam_j = float(np.prod([1.0 / (1.0 + e) for e in ev[j - 1:]]))
        df_j = (p - j + 1) * (k - j)
        chi_j = float(-(n - 1 - (p + k) / 2.0) * np.log(max(lam_j, 1e-300)))
        p_j = float(stats.chi2.sf(chi_j, df_j))
        functions.append({"function": j, "lambda": lam_j, "chi2": chi_j,
                          "df": df_j, "p": p_j})
    return {"lambda": lam, "chi2": chi2, "df": df, "p": pval,
            "perfect_separation": False, "eigenvalues": ev,
            "functions": functions}


# ---------------------------------------------------------------------------
# fast classifiers used for permutation nulls
# ---------------------------------------------------------------------------
def _mnl_fit_predict(Xtr, ytr, Xte, C=1.0, max_iter=100, tol=1e-9):
    """Reference-coded multinomial logistic regression fitted by Newton/IRLS.

    Objective: C * sum_i NLL_i + 0.5 * ||w||^2 (intercept unpenalised).
    Validated against scikit-learn LogisticRegression in LOOCV: identical
    predictions on 108/108 S2 folds and 107/108 S1 folds.
    """
    K = 3
    p = Xtr.shape[1] + 1
    A = np.column_stack([Xtr, np.ones(len(Xtr))])
    B = np.column_stack([Xte, np.ones(len(Xte))])
    Y = np.zeros((len(ytr), K - 1))
    for c in range(K - 1):
        Y[:, c] = (ytr == c).astype(float)
    W = np.zeros((p, K - 1))
    for _ in range(max_iter):
        Z = A @ W
        Z = np.column_stack([Z, np.zeros(len(A))])
        Z -= Z.max(axis=1, keepdims=True)
        E = np.exp(Z)
        P = E / E.sum(axis=1, keepdims=True)
        G = C * (A.T @ (P[:, :K - 1] - Y))
        G[:-1] += W[:-1]
        H = np.zeros((p * (K - 1), p * (K - 1)))
        for k in range(K - 1):
            hk = k * p
            for l in range(K - 1):
                wgt = P[:, k] * ((k == l) - P[:, l])
                H[hk:hk + p, l * p:l * p + p] = C * (A.T @ (wgt[:, None] * A))
            H[hk:hk + p - 1, hk:hk + p - 1] += np.eye(p - 1)
        g = G.ravel(order="F")
        try:
            delta = np.linalg.solve(H, g)
        except np.linalg.LinAlgError:
            delta = np.linalg.lstsq(H, g, rcond=None)[0]
        W -= delta.reshape(K - 1, p).T
        if np.max(np.abs(delta)) < tol:
            break
    Z = B @ W
    Z = np.column_stack([Z, np.zeros(len(B))])
    Z -= Z.max(axis=1, keepdims=True)
    E = np.exp(Z)
    P = E / E.sum(axis=1, keepdims=True)
    return P


def fast_mnl_loocv(X: np.ndarray, y_codes: np.ndarray,
                   return_proba: bool = False):
    """LOOCV with in-fold standardisation for the fast multinomial logit."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y_codes, dtype=int)
    n = len(y)
    pred = np.empty(n, dtype=int)
    proba = np.zeros((n, 3))
    for i in range(n):
        tr = np.arange(n) != i
        mu = X[tr].mean(axis=0)
        sd = X[tr].std(axis=0)
        sd[sd == 0] = 1.0
        Xtr = (X[tr] - mu) / sd
        Xte = (X[~tr] - mu) / sd
        P = _mnl_fit_predict(Xtr, y[tr], Xte)
        pred[i] = int(P.argmax(axis=1)[0])
        proba[i] = P[0]
    if return_proba:
        return pred, proba
    return pred


def _lda_svd_predict(Xtr, ytr, Xte, tol=1e-4):
    """Exact re-implementation of sklearn's SVD-solver LDA decision rule."""
    K = 3
    n, p = Xtr.shape
    means = np.array([Xtr[ytr == c].mean(axis=0) for c in range(K)])
    priors = np.array([(ytr == c).mean() for c in range(K)])
    Xc = np.vstack([Xtr[ytr == c] - means[c] for c in range(K)])
    xbar = priors @ means
    std = Xc.std(axis=0)
    std[std == 0] = 1.0
    Xs = np.sqrt(1.0 / (n - K)) * (Xc / std)
    _, S, Vt = np.linalg.svd(Xs, full_matrices=False)
    rank = int((S > tol).sum())
    scalings = (Vt[:rank, :] / std).T / S[:rank]
    fac = 1.0 / (K - 1)
    Xb = (np.sqrt((n * priors) * fac) * (means - xbar).T).T @ scalings
    _, S2, Vt2 = np.linalg.svd(Xb, full_matrices=False)
    rank2 = int((S2 > tol * S2[0]).sum()) if S2.size else 0
    scalings = scalings @ Vt2.T[:, :rank2]
    coef = (means - xbar) @ scalings
    coef_ = coef @ scalings.T
    intercept = (-0.5 * np.sum(coef ** 2, axis=1) + np.log(priors)
                 - xbar @ coef_.T)
    return (Xte @ coef_.T + intercept).argmax(axis=1)


def fast_lda_loocv(X: np.ndarray, y_codes: np.ndarray) -> np.ndarray:
    """LOOCV for standardised LDA; predictions identical to sklearn LDA."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y_codes, dtype=int)
    n = len(y)
    pred = np.empty(n, dtype=int)
    for i in range(n):
        tr = np.arange(n) != i
        mu = X[tr].mean(axis=0)
        sd = X[tr].std(axis=0)
        sd[sd == 0] = 1.0
        Xtr = (X[tr] - mu) / sd
        Xte = (X[~tr] - mu) / sd
        pred[i] = int(_lda_svd_predict(Xtr, y[tr], Xte)[0])
    return pred


def fast_pca_lda_loocv(X: np.ndarray, y_codes: np.ndarray,
                       eigenvalue_threshold: float = 1.0) -> np.ndarray:
    """LOOCV for standardise -> Kaiser PCA (eigenvalue > 1) -> LDA.

    The number of components is chosen inside every training fold.  Predictions
    are identical to sklearn Pipeline(StandardScaler, PCA(k), LDA) with the
    same per-fold k.
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y_codes, dtype=int)
    n = len(y)
    pred = np.empty(n, dtype=int)
    for i in range(n):
        tr = np.arange(n) != i
        mu = X[tr].mean(axis=0)
        sd = X[tr].std(axis=0)
        sd[sd == 0] = 1.0
        Xtr = (X[tr] - mu) / sd
        Xte = (X[~tr] - mu) / sd
        xm = Xtr.mean(axis=0)
        Xc = Xtr - xm
        _, S, Vt = np.linalg.svd(Xc, full_matrices=False)
        ev = S ** 2 / max(len(Xtr) - 1, 1)
        k = max(int(np.sum(ev > eigenvalue_threshold)), 1)
        k = min(k, len(y) - 1)
        Ztr = Xc @ Vt[:k].T
        Zte = (Xte - xm) @ Vt[:k].T
        pred[i] = int(_lda_svd_predict(Ztr, y[tr], Zte)[0])
    return pred


def sklearn_loocv(X: np.ndarray, y: np.ndarray, model: str = "logreg",
                  return_proba: bool = False):
    """LOOCV with in-fold scaling using the scikit-learn benchmark models."""
    from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import LeaveOneOut
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    X = np.asarray(X, dtype=float)
    y = np.asarray(y)
    if model == "logreg":
        est_fn = lambda: LogisticRegression(max_iter=5000, random_state=SEED)
    elif model == "lda":
        est_fn = lambda: LinearDiscriminantAnalysis()
    else:
        raise ValueError(model)
    pred = np.empty(len(y), dtype=object)
    proba = np.zeros((len(y), 3))
    for tr, te in LeaveOneOut().split(X):
        est = Pipeline([("scaler", StandardScaler()), ("clf", est_fn())])
        est.fit(X[tr], y[tr])
        pred[te[0]] = est.predict(X[te])[0]
        if return_proba:
            proba[te[0]] = est.predict_proba(X[te])[0]
    if return_proba:
        return pred, proba
    return pred


# ---------------------------------------------------------------------------
# output helpers
# ---------------------------------------------------------------------------
def write_csv(df: pd.DataFrame, name: str) -> Path:
    ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
    path = ANALYSIS_DIR / name
    df.to_csv(path, index=False)
    print(f"[write] {path}  ({len(df)} rows x {df.shape[1]} cols)")
    return path


def savefig(fig, name: str) -> Path:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    path = FIG_DIR / name
    fig.savefig(path, format="pdf", **sci_style.SAVEFIG)
    print(f"[write] {path}")
    return path


def apply_style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sci_style.apply_style()
    plt.rcParams.update({"figure.dpi": 150})
    return plt


def panel_label(ax, letter: str, x: float = -0.12, y: float = 1.05) -> None:
    sci_style.panel_label(ax, letter, x=x, y=y)


def soften(ax) -> None:
    sci_style.soften(ax)


def fmt_p(p) -> str:
    """Compact p-value formatting for notes/tables."""
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return "--"
    if p < 1e-4:
        return f"{p:.2e}"
    return f"{p:.4f}"
