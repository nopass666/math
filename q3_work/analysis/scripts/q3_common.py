"""Q3-B shared utilities.

- Data loading and combination coding for the African penguin playback data.
- Multinomial-logit engine with Firth (Jeffreys-prior) or ridge penalisation.
  The Firth gradient is analytic; the Hessian is obtained by central finite
  differences of that analytic gradient.  Validated against an independent
  Firth logistic implementation (max abs difference < 1e-5 on the vocal model).
- Cluster-robust (by expID) sandwich covariance at the penalised estimate.
- Wald contrasts, Benjamini-Hochberg correction, plotting defaults.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import logsumexp
from scipy.stats import chi2, norm

# ---------------------------------------------------------------------------
# Paths / constants
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw" / "Data02_AfricanPenguins_playbacks_data.csv"
OUT = ROOT / "q3_work" / "analysis"
FIG = OUT / "figures"
LOGS = OUT / "logs"
SEED = 20261126

COMBOS = ["C000", "C100", "C010", "C001", "C110", "C101", "C011", "C111"]
COMBO_LABELS = {
    "C000": "No response",
    "C100": "Heads-up only",
    "C010": "Vocal only",
    "C001": "Approach only",
    "C110": "Heads-up + vocal",
    "C101": "Heads-up + approach",
    "C011": "Vocal + approach",
    "C111": "All three",
}
CALLTYPE_LEVELS = ["control", "flat", "mod", "tv"]

# Validated categorical palette (dataviz skill reference instance, light mode)
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600",
           "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK = "#191919"
INK2 = "#5f5f5f"
GRID = "#d9d9d9"
CONTROL_GRAY = "#8c8c8c"


def ensure_dirs():
    for p in (OUT, FIG, LOGS):
        p.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load_data() -> pd.DataFrame:
    d = pd.read_csv(RAW)
    d["Type"] = d["Type"].astype(str)
    d["CallType"] = d["CallType"].astype(str)
    d["Context"] = d["Context"].astype(str)
    d["CallType4"] = np.where(d["Type"] == "control", "control", d["CallType"])
    d["combo"] = [
        "C%d%d%d" % (h, v, a)
        for h, v, a in zip(d["HeadsUpYesNo"], d["VocalYesNo"], d["ApproachYesNo"])
    ]
    d["combo_code"] = d["combo"].map({c: i for i, c in enumerate(COMBOS)})
    return d


def design_calltype4(d: pd.DataFrame, standardize: bool = True):
    """[Intercept, flat, mod, tv, commuting, searching, Distance_z, Npenguins_z]."""
    if standardize:
        mu_d, sd_d = d["Distance"].mean(), d["Distance"].std(ddof=1)
        mu_n, sd_n = d["Npenguins"].mean(), d["Npenguins"].std(ddof=1)
        dist = (d["Distance"] - mu_d) / sd_d
        npeng = (d["Npenguins"] - mu_n) / sd_n
    else:
        sd_d = sd_n = 1.0
        dist, npeng = d["Distance"] * 1.0, d["Npenguins"] * 1.0
    X = np.column_stack([
        np.ones(len(d)),
        (d["CallType4"] == "flat").astype(float),
        (d["CallType4"] == "mod").astype(float),
        (d["CallType4"] == "tv").astype(float),
        (d["Context"] == "commuting").astype(float),
        (d["Context"] == "searching").astype(float),
        dist.to_numpy(float),
        npeng.to_numpy(float),
    ])
    names = ["Intercept", "flat", "mod", "tv", "commuting", "searching",
             "Distance_z", "Npenguins_z"]
    meta = {"sd_distance": float(sd_d), "sd_npenguins": float(sd_n),
            "mu_distance": float(d["Distance"].mean()),
            "mu_npenguins": float(d["Npenguins"].mean())}
    return X, names, meta


def design_calltype3(d: pd.DataFrame, call_only: pd.DataFrame):
    """For call-only models: [Intercept, mod, tv, commuting, searching, Distance_z, Npenguins_z]."""
    mu_d, sd_d = call_only["Distance"].mean(), call_only["Distance"].std(ddof=1)
    mu_n, sd_n = call_only["Npenguins"].mean(), call_only["Npenguins"].std(ddof=1)
    X = np.column_stack([
        np.ones(len(d)),
        (d["CallType"] == "mod").astype(float),
        (d["CallType"] == "tv").astype(float),
        (d["Context"] == "commuting").astype(float),
        (d["Context"] == "searching").astype(float),
        (d["Distance"] - mu_d) / sd_d,
        (d["Npenguins"] - mu_n) / sd_n,
    ])
    names = ["Intercept", "mod", "tv", "commuting", "searching",
             "Distance_z", "Npenguins_z"]
    meta = {"sd_distance": float(sd_d), "sd_npenguins": float(sd_n)}
    return X, names, meta


# ---------------------------------------------------------------------------
# Multinomial logit engine
# ---------------------------------------------------------------------------
def softmax_ref(eta: np.ndarray) -> np.ndarray:
    """eta (n, K-1) -> probabilities (n, K) with category 0 as reference."""
    n, k1 = eta.shape
    full = np.column_stack([np.zeros(n), eta])
    full = full - full.max(axis=1, keepdims=True)
    e = np.exp(full)
    return e / e.sum(axis=1, keepdims=True)


def _loglik(y: np.ndarray, P: np.ndarray) -> float:
    return float(np.log(np.clip(P[np.arange(len(y)), y], 1e-300, None)).sum())


def _onehot(y: np.ndarray, K: int) -> np.ndarray:
    Y = np.zeros((len(y), K - 1))
    for k in range(1, K):
        Y[:, k - 1] = (y == k).astype(float)
    return Y


def _score(y: np.ndarray, P: np.ndarray, X: np.ndarray) -> np.ndarray:
    K = P.shape[1]
    return (_onehot(y, K) - P[:, 1:]).T @ X


def _info(P: np.ndarray, X: np.ndarray) -> np.ndarray:
    K = P.shape[1]
    k1, p = K - 1, X.shape[1]
    I = np.zeros((k1 * p, k1 * p))
    for m in range(k1):
        pm = P[:, m + 1]
        for nn in range(k1):
            w = pm * ((1.0 if m == nn else 0.0) - P[:, nn + 1])
            I[m * p:(m + 1) * p, nn * p:(nn + 1) * p] = X.T @ (w[:, None] * X)
    return I


def _firth_penalty_grad(beta: np.ndarray, P: np.ndarray, X: np.ndarray):
    """Jeffreys-prior penalty 0.5*log|I(beta)| and its analytic gradient.

    Returns (penalty, grad, A, Q):
      A = I^{-1}; Q[i,m] is used to attribute the penalty score to observation i.
    """
    K = P.shape[1]
    k1, p = K - 1, X.shape[1]
    I = _info(P, X)
    I = I + 1e-10 * np.eye(k1 * p)          # numerical stabiliser, negligible
    sign, logdet = np.linalg.slogdet(I)
    if sign <= 0:
        raise np.linalg.LinAlgError("information matrix not positive definite")
    A = np.linalg.inv(I)
    Ab = A.reshape(k1, p, k1, p)
    diagA = Ab[np.arange(k1), :, np.arange(k1), :]
    quad1 = np.einsum("ia,mab,ib->im", X, diagA, X)
    B = np.einsum("in,manb->imab", P[:, 1:], Ab)
    quad2 = np.einsum("ia,imab,ib->im", X, B, X)
    Q = quad1 - 2.0 * quad2
    grad = np.zeros((k1, p))
    for k in range(k1):
        d = P[:, k + 1][:, None] * ((np.arange(k1)[None, :] == k) - P[:, 1:])
        s = (d * Q).sum(axis=1)
        grad[k] = 0.5 * X.T @ s
    return 0.5 * logdet, grad, A, Q


def fit_mnlogit(y, X, kind="firth", lam=1.0, start=None, maxiter=3000,
                gtol=1e-7, verbose=False):
    """Fit a (penalised) multinomial logit with category 0 as reference.

    kind='firth' : Jeffreys-prior penalised likelihood (finite under separation)
    kind='ridge' : L2 penalty on slopes (intercepts unpenalised); used as a
                   warm start and as a robustness check.
    """
    y = np.asarray(y, dtype=int)
    K = int(y.max()) + 1
    k1, p = K - 1, X.shape[1]
    mask = np.ones(p)
    mask[0] = 0.0                     # do not penalise intercepts

    def obj(flat):
        beta = flat.reshape(k1, p)
        eta = X @ beta.T
        P = softmax_ref(eta)
        ll = _loglik(y, P)
        val = -ll
        grad = -_score(y, P, X)
        if kind == "firth":
            pen, pg, _, _ = _firth_penalty_grad(beta, P, X)
            val -= pen
            grad = grad - pg
        elif kind == "ridge":
            val += 0.5 * lam * float(np.sum((beta * mask[None, :]) ** 2))
            grad = grad + lam * beta * mask[None, :]
        else:
            raise ValueError(kind)
        return val, grad.ravel()

    if start is None:
        if kind == "firth":
            r0 = fit_mnlogit(y, X, kind="ridge", lam=1.0, maxiter=maxiter)
            start = r0["beta"].ravel()
        else:
            start = np.zeros(k1 * p)

    import time
    t0 = time.time()
    res = minimize(obj, start, jac=True, method="BFGS",
                   options={"maxiter": maxiter, "gtol": gtol})
    secs = time.time() - t0
    beta = res.x.reshape(k1, p)
    P = softmax_ref(X @ beta.T)
    ll = _loglik(y, P)
    pen = 0.0
    if kind == "firth":
        pen, _, _, _ = _firth_penalty_grad(beta, P, X)
    elif kind == "ridge":
        pen = 0.5 * lam * float(np.sum((beta * mask[None, :]) ** 2))
    gmax = float(np.max(np.abs(res.jac))) if res.jac is not None else np.nan
    ok = bool(np.isfinite(res.fun)) and (bool(res.success) or gmax < 1e-3)
    out = {
        "beta": beta, "P": P, "res": res, "kind": kind, "lam": lam,
        "ll": ll, "penalty": float(pen), "objective": float(-ll + pen),
        "grad_max": gmax, "converged": ok, "nit": int(res.nit),
        "seconds": float(secs), "n_params": k1 * p, "K": K,
        "message": str(res.message), "obj_grad": obj,
    }
    if verbose:
        print(f"  fit {kind}: converged={ok} nit={res.nit} "
              f"obj={out['objective']:.4f} grad={gmax:.2e} {secs:.2f}s")
    return out


def hessian_fd(grad, x, eps=1e-4):
    n = len(x)
    H = np.zeros((n, n))
    for j in range(n):
        e = np.zeros(n)
        e[j] = eps
        H[:, j] = (grad(x + e) - grad(x - e)) / (2.0 * eps)
    return (H + H.T) / 2.0


def firth_inference(fit, y, X, groups, correction=True, hess_eps=1e-4):
    """Cluster-robust sandwich at the penalised estimate.

    psi_i includes the per-observation attribution of the Jeffreys score, so
    the estimating equation is the full penalised score.
    """
    y = np.asarray(y, dtype=int)
    beta, P = fit["beta"], fit["P"]
    K = P.shape[1]
    k1, p = K - 1, X.shape[1]
    npar = k1 * p

    def grad(flat):
        return fit["obj_grad"](flat)[1]

    H = hessian_fd(grad, beta.ravel(), eps=hess_eps)
    evals = np.linalg.eigvalsh(H)
    if evals.min() <= 1e-10:
        H = H + (1e-6 - evals.min()) * np.eye(npar)
    Hinv = np.linalg.inv(H)

    Y = _onehot(y, K)
    psi = np.zeros((len(y), npar))
    if fit["kind"] == "firth":
        _, _, _, Q = _firth_penalty_grad(beta, P, X)
        for k in range(k1):
            d = P[:, k + 1][:, None] * ((np.arange(k1)[None, :] == k) - P[:, 1:])
            s = (d * Q).sum(axis=1)
            psi[:, k * p:(k + 1) * p] = (
                (Y[:, k] - P[:, k + 1])[:, None] + 0.5 * s[:, None]
            ) * X
    else:
        for k in range(k1):
            psi[:, k * p:(k + 1) * p] = (Y[:, k] - P[:, k + 1])[:, None] * X

    groups = np.asarray(groups)
    ug = np.unique(groups)
    S = np.zeros((len(ug), npar))
    for gi, g in enumerate(ug):
        S[gi] = psi[groups == g].sum(axis=0)
    meat = S.T @ S
    G = len(ug)
    c = 1.0
    if correction:
        c = (G / (G - 1.0)) * ((len(y) - 1.0) / (len(y) - npar))
    V = c * Hinv @ meat @ Hinv
    V = (V + V.T) / 2.0
    return {"V": V, "H": H, "Hinv": Hinv, "G": int(G), "correction": float(c),
            "n_params": npar, "eig_min_H": float(np.linalg.eigvalsh(H).min()),
            "eig_min_V": float(np.linalg.eigvalsh(V).min())}


# ---------------------------------------------------------------------------
# Contrasts and tests
# ---------------------------------------------------------------------------
def coef_index(k, term_idx, p):
    """Flat index of coefficient for outcome block k (1..K-1) and term column."""
    return (k - 1) * p + term_idx


def wald_single(beta, V, c):
    est = float(c @ beta)
    se = float(np.sqrt(max(c @ V @ c, 0.0)))
    z = est / se if se > 0 else np.nan
    p = 2.0 * norm.sf(abs(z)) if np.isfinite(z) else np.nan
    return {"estimate": est, "se": se, "z": z,
            "ci_low": est - 1.96 * se, "ci_high": est + 1.96 * se, "p": p}


def wald_joint(beta, V, C):
    """C: (q, npar). Returns chi2, df, p, rank."""
    est = C @ beta
    Vc = C @ V @ C.T
    Vc = (Vc + Vc.T) / 2.0
    rank = int(np.linalg.matrix_rank(Vc, tol=1e-10))
    if rank == 0:
        return {"chi2": np.nan, "df": 0, "p": np.nan, "rank": 0}
    chi2v = float(est @ np.linalg.pinv(Vc, rcond=1e-10) @ est)
    p = float(chi2.sf(chi2v, rank))
    return {"chi2": chi2v, "df": rank, "p": p, "rank": rank}


def bh(pvals):
    """Benjamini-Hochberg q-values; NaNs are kept and ignored in the ranking."""
    p = np.asarray(pvals, dtype=float)
    q = np.full(p.shape, np.nan)
    ok = np.isfinite(p)
    if ok.sum() == 0:
        return q
    pv = p[ok]
    order = np.argsort(pv)
    m = len(pv)
    ranked = pv[order] * m / np.arange(1, m + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    qv = np.empty(m)
    qv[order] = np.minimum(ranked, 1.0)
    q[ok] = qv
    return q


def sample_coef(beta, V, n_draws, seed=SEED):
    """Gaussian draws from N(beta, V), robust to a near-singular V."""
    rng = np.random.default_rng(seed)
    w, Q = np.linalg.eigh((V + V.T) / 2.0)
    w = np.clip(w, 0.0, None)
    L = Q * np.sqrt(w)[None, :]
    Z = rng.standard_normal((n_draws, len(beta)))
    return beta[None, :] + Z @ L.T


def clean_term(t: str) -> str:
    if t in ("Intercept", "Distance", "Npenguins"):
        return t
    m = re.match(
        r"C\((?:CallType4?|Type|Context), Treatment\(reference='[^']+'\)\)"
        r"\[T\.([^\]]+)\]", t)
    if m:
        return m.group(1)
    return t


# ---------------------------------------------------------------------------
# Plotting
# ---------------------------------------------------------------------------
def setup_mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.size": 9,
        "axes.titlesize": 11,
        "axes.labelsize": 9.5,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8,
        "axes.edgecolor": "#5f5f5f",
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "grid.alpha": 0.7,
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "axes.unicode_minus": False,
    })
    return plt


def save_pdf(fig, name):
    ensure_dirs()
    path = FIG / name
    fig.savefig(path, format="pdf", bbox_inches="tight")
    return path


def fmt_rrr(x):
    if not np.isfinite(x):
        return "NA"
    if x >= 1000:
        return f"{x:,.0f}"
    if x >= 10:
        return f"{x:.1f}"
    return f"{x:.2f}"
