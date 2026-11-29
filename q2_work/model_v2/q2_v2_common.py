"""Shared utilities for the corrected Q2 package (model_v2).

All paths are repo-relative and derived from this file's location:
    <repo>/q2_work/model_v2/q2_v2_common.py
so the package is runnable from any working directory and does not depend on
the original scripts' hard-coded ``E:\\...`` DATA_DIR.

The acoustic primary model is the four-parameter logistic
    F(d) = L + (U - L) / (1 + exp(k * (d - d50))),   L < U, k > 0
fitted by weighted least squares to the seven distance-level means, with
weights proportional to the number of valid replicate observations.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

PACKAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_DIR.parents[1]
RAW_DIR = REPO_ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw"
DERIVED_DIR = REPO_ROOT / "2026APMCM_C_Q1Q3" / "data_derived"
FIGURE_DIR = PACKAGE_DIR / "figures"

DISTANCES = np.array([4, 8, 16, 32, 64, 128, 256], dtype=float)
THRESHOLDS = (0.50, 0.60, 0.70)
CALL_ORDER = ["flat", "mod", "tv"]
FAMILY_ORDER = ["spectrogram", "amplitude", "envelope"]

CALL_FILES = {
    "flat": {
        "spectrogram": RAW_DIR / "Data03_correlation1m_flat_call_spectrogram.csv",
        "amplitude": RAW_DIR / "Data06_correlation1m_flat_call_amplitude_spectrum.csv",
        "envelope": RAW_DIR / "Data09_correlation1m_flat_call_envelope.csv",
    },
    "mod": {
        "spectrogram": RAW_DIR / "Data04_correlation1m_modulated_call_spectrogram.csv",
        "amplitude": RAW_DIR / "Data07_correlation1m_modulated_call_amplitude_spectrum.csv",
        "envelope": RAW_DIR / "Data10_correlation1m_modulated_call_envelope.csv",
    },
    "tv": {
        "spectrogram": RAW_DIR / "Data05_correlation1m_twovoice_call_spectrogram.csv",
        "amplitude": RAW_DIR / "Data08_correlation1m_twovoice_call_amplitude_spectrum.csv",
        "envelope": RAW_DIR / "Data11_correlation1m_twovoice_call_envelope.csv",
    },
}
PLAYBACK_FILE = RAW_DIR / "Data02_AfricanPenguins_playbacks_data.csv"

# Committed upstream point estimates (q2 yazeli/q2_analysis/q2_selected_parameters.csv)
# used only for the "delta vs committed" audit column.
COMMITTED_PARAMETERS = {
    "flat": {"L": 0.16385, "U": 1.00000, "k": 0.02243, "d50": 74.759},
    "mod": {"L": 0.23002, "U": 0.84503, "k": 0.02783, "d50": 135.835},
    "tv": {"L": 0.27923, "U": 0.76720, "k": 0.44028, "d50": 131.336},
}
COMMITTED_DISTANCES = {
    ("flat", 0.50): 92.455,
    ("flat", 0.60): 70.900,
    ("flat", 0.70): 48.875,
    ("mod", 0.50): 144.645,
    ("mod", 0.60): 121.025,
    ("mod", 0.70): 93.585,
    ("tv", 0.50): 131.765,
    ("tv", 0.60): 129.855,
    ("tv", 0.70): 127.165,
}


# ---------------------------------------------------------------------------
# Four-parameter logistic
# ---------------------------------------------------------------------------
def sigmoid(x):
    x = np.clip(x, -50.0, 50.0)
    return 1.0 / (1.0 + np.exp(-x))


def unpack_limits(z_l, z_u):
    low = 0.95 * sigmoid(z_l)
    upper = low + (1.0 - low) * sigmoid(z_u)
    return low, upper


def logistic4_predict(theta, d):
    d = np.asarray(d, dtype=float)
    low, upper = unpack_limits(theta[0], theta[1])
    steepness = np.exp(np.clip(theta[2], -8.0, 2.0))
    distance50 = 4.0 + np.exp(np.clip(theta[3], -2.0, 9.0))
    exponent = np.clip(steepness * (d - distance50), -50.0, 50.0)
    return low + (upper - low) / (1.0 + np.exp(exponent))


def logistic4_params(theta):
    low, upper = unpack_limits(theta[0], theta[1])
    return {
        "L": float(low),
        "U": float(upper),
        "k": float(np.exp(np.clip(theta[2], -8.0, 2.0))),
        "d50": float(4.0 + np.exp(np.clip(theta[3], -2.0, 9.0))),
    }


def logistic4_theta(params):
    low = min(max(float(params["L"]), 1e-9), 0.95 - 1e-9)
    upper = min(float(params["U"]), 1.0 - 1e-9)
    z_l = math.log((low / 0.95) / (1.0 - low / 0.95))
    fractional = (upper - low) / (1.0 - low)
    fractional = min(max(fractional, 1e-9), 1.0 - 1e-9)
    z_u = math.log(fractional / (1.0 - fractional))
    return np.array(
        [z_l, z_u, math.log(float(params["k"])), math.log(float(params["d50"]) - 4.0)],
        dtype=float,
    )


def fidelity_from_params(params, distance):
    distance = np.asarray(distance, dtype=float)
    low = float(params["L"])
    upper = float(params["U"])
    d50 = float(params["d50"])
    slope = float(params["k"])
    return low + (upper - low) / (
        1.0 + np.exp(np.clip(slope * (distance - d50), -50.0, 50.0))
    )


def logistic4_crossing(params, threshold):
    """Exact inverse of the four-parameter logistic.

    Returns (distance, status).  Status vocabulary:
      interior                crossing inside the observed 4-256 m range
      distance_below_4m       mathematical crossing below 4 m (extrapolation)
      distance_above_256m     mathematical crossing above 256 m (extrapolation)
      above_acoustic_ceiling  threshold >= U: curve never reaches it (distance < 4 m)
      below_acoustic_floor     threshold <= L: curve never falls to it (distance -> inf)
    """
    low = float(params["L"])
    upper = float(params["U"])
    d50 = float(params["d50"])
    slope = float(params["k"])
    if threshold >= upper:
        return float("nan"), "above_acoustic_ceiling"
    if threshold <= low:
        return float("nan"), "below_acoustic_floor"
    distance = d50 + math.log((upper - threshold) / (threshold - low)) / slope
    if distance < 4.0 - 1e-9:
        return float(distance), "distance_below_4m"
    if distance > 256.0 + 1e-9:
        return float(distance), "distance_above_256m"
    return float(distance), "interior"


# ---------------------------------------------------------------------------
# Weighted least squares fitting (deterministic multistart, upstream design)
# ---------------------------------------------------------------------------
def _gauss_newton_logistic4(d, y, w, start, max_iter=160):
    theta = np.asarray(start, dtype=float).copy()
    current_sse = float(np.sum(w * (logistic4_predict(theta, d) - y) ** 2))
    damping = 1e-2
    for _ in range(max_iter):
        pred = logistic4_predict(theta, d)
        residual = pred - y
        current_sse = float(np.sum(w * residual * residual))
        jac = np.empty((len(d), 4), dtype=float)
        for j in range(4):
            step = 1e-5 * (1.0 + abs(theta[j]))
            plus = theta.copy()
            minus = theta.copy()
            plus[j] += step
            minus[j] -= step
            jac[:, j] = (
                logistic4_predict(plus, d) - logistic4_predict(minus, d)
            ) / (2.0 * step)
        jtw = jac.T @ (w[:, None] * jac)
        gradient = jac.T @ (w * residual)
        diagonal = np.maximum(np.diag(jtw), 1e-10)
        accepted = False
        for _ in range(14):
            try:
                step_vector = np.linalg.solve(
                    jtw + damping * np.diag(diagonal), -gradient
                )
            except np.linalg.LinAlgError:
                step_vector = -gradient / diagonal
            step_vector = np.clip(step_vector, -2.5, 2.5)
            candidate = theta + step_vector
            candidate_sse = float(
                np.sum(w * (logistic4_predict(candidate, d) - y) ** 2)
            )
            if np.isfinite(candidate_sse) and candidate_sse < current_sse:
                theta = candidate
                damping = max(damping / 3.0, 1e-10)
                accepted = True
                break
            damping *= 8.0
        if not accepted:
            break
        if current_sse - candidate_sse < 1e-12 * (1.0 + current_sse):
            break
    return theta, float(np.sum(w * (logistic4_predict(theta, d) - y) ** 2))


DEFAULT_START = np.array([-2.40, 1.85, math.log(0.025), math.log(90.0)])
DEFAULT_JITTER = np.array([0.55, 0.55, 0.55, 0.70])


def fit_logistic4_wls(
    d,
    y,
    weights,
    seed,
    n_random_starts=18,
    start_values=None,
    tie_break_theta=None,
    tie_tolerance=1e-8,
):
    """Fit the weighted four-parameter logistic.

    Deterministic multistart Gauss-Newton.  When the objective has a flat
    ridge (tv/mod steepness), all near-tied solutions within ``tie_tolerance``
    (relative SSE) are considered; the one closest to ``tie_break_theta`` is
    returned, which makes the estimator deterministic and continuous.
    """
    d = np.asarray(d, dtype=float)
    y = np.asarray(y, dtype=float)
    weights = np.asarray(weights, dtype=float)
    weights = weights / np.mean(weights)
    rng = np.random.default_rng(seed)
    starts = []
    if start_values is not None:
        starts.append(np.asarray(start_values, dtype=float))
    starts.append(DEFAULT_START.copy())
    for _ in range(n_random_starts):
        starts.append(DEFAULT_START + rng.normal(scale=DEFAULT_JITTER, size=4))

    results = []
    for start in starts:
        theta, sse = _gauss_newton_logistic4(d, y, weights, start)
        if np.isfinite(sse):
            results.append((sse, theta))
    if not results:
        raise RuntimeError("logistic4 fit failed")
    best_sse = min(r[0] for r in results)
    tied = [r for r in results if r[0] <= best_sse + tie_tolerance * (1.0 + best_sse)]
    if tie_break_theta is not None and len(tied) > 1:
        ref = np.asarray(tie_break_theta, dtype=float)
        tied.sort(key=lambda r: float(np.sum((r[1] - ref) ** 2)))
    else:
        tied.sort(key=lambda r: r[0])
    return tied[0][1], tied[0][0]


def fit_logistic4_focused(d, y, weights, theta0, n_starts=4):
    """Fast local WLS fit for bootstrap/profile loops.

    Starts from ``theta0`` with steepness multipliers (0.5, 1, 2) and keeps the
    near-tied solution closest to ``theta0``.  This fixes the estimator branch
    on the flat ridge; ridge uncertainty is reported separately by the k
    profile.
    """
    d = np.asarray(d, dtype=float)
    y = np.asarray(y, dtype=float)
    weights = np.asarray(weights, dtype=float)
    weights = weights / np.mean(weights)
    theta0 = np.asarray(theta0, dtype=float)
    starts = [theta0.copy()]
    for factor in (0.5, 2.0, 4.0):
        candidate = theta0.copy()
        candidate[2] = math.log(max(float(np.exp(theta0[2])) * factor, 1e-4))
        starts.append(candidate)
    results = []
    for start in starts[:n_starts]:
        theta, sse = _gauss_newton_logistic4(d, y, weights, start, max_iter=100)
        if np.isfinite(sse):
            results.append((sse, theta))
    if not results:
        return theta0.copy(), float("nan")
    best_sse = min(r[0] for r in results)
    tied = [r for r in results if r[0] <= best_sse + 1e-8 * (1.0 + best_sse)]
    tied.sort(key=lambda r: float(np.sum((r[1] - theta0) ** 2)))
    return tied[0][1], tied[0][0]


# ---------------------------------------------------------------------------
# Composite fidelity construction
# ---------------------------------------------------------------------------
def build_composite():
    records = []
    for call_type, family_files in CALL_FILES.items():
        frames = {family: pd.read_csv(path) for family, path in family_files.items()}
        n_rows = len(next(iter(frames.values())))
        if any(len(frame) != n_rows for frame in frames.values()):
            raise ValueError(f"Row counts differ for {call_type}")
        for rep_id in range(n_rows):
            for col_idx, distance in enumerate(DISTANCES):
                values = {}
                z_values = []
                for family, frame in frames.items():
                    value = frame.iloc[rep_id, col_idx]
                    if pd.notna(value):
                        values[family] = float(value)
                        z_values.append(
                            float(np.arctanh(np.clip(float(value), 1e-6, 1 - 1e-6)))
                        )
                fidelity = float(np.tanh(np.mean(z_values))) if z_values else np.nan
                records.append(
                    {
                        "call_type": call_type,
                        "rep_id": rep_id,
                        "distance_m": float(distance),
                        "n_family": len(z_values),
                        "fidelity": fidelity,
                    }
                )
    return pd.DataFrame.from_records(records)


def distance_summary(composite):
    rows = []
    for (call_type, distance), group in composite.groupby(
        ["call_type", "distance_m"], sort=True
    ):
        values = group["fidelity"].dropna()
        rows.append(
            {
                "call_type": call_type,
                "distance_m": float(distance),
                "n_valid": int(values.size),
                "mean_fidelity": float(values.mean()) if values.size else np.nan,
                "sd_fidelity": float(values.std(ddof=1)) if values.size > 1 else np.nan,
            }
        )
    return pd.DataFrame(rows)


def summary_arrays(composite, call_type):
    subset = composite[composite["call_type"] == call_type]
    summary = (
        subset.groupby("distance_m")["fidelity"]
        .agg(["mean", "count"])
        .reindex(DISTANCES)
    )
    d = summary.index.to_numpy(dtype=float)
    y = summary["mean"].to_numpy(dtype=float)
    w = summary["count"].to_numpy(dtype=float)
    return d, y, w


def fit_primary_acoustics(composite):
    """Deterministic primary logistic4 fit for each call type.

    Seeds match the upstream script's deterministic multistart, so the point
    estimates reproduce the committed package (tv steepness is a ridge point;
    see the k profile).
    """
    fits = {}
    for call_type in CALL_ORDER:
        d, y, w = summary_arrays(composite, call_type)
        seed = 20261128 + int(sum(map(ord, call_type + "logistic4")))
        # The committed start is used only to select one branch of the
        # statistically tied ridge for mod/tv steepness, keeping the point
        # estimates numerically comparable with the upstream package.  The
        # optimum is still determined by the data (same weighted SSE).
        committed_theta = logistic4_theta(COMMITTED_PARAMETERS[call_type])
        theta, sse = fit_logistic4_wls(
            d,
            y,
            w,
            seed,
            n_random_starts=18,
            start_values=committed_theta,
            tie_break_theta=committed_theta,
        )
        fits[call_type] = {
            "theta": theta,
            "sse": sse,
            "params": logistic4_params(theta),
            "d": d,
            "y": y,
            "w": w,
        }
    return fits


def has_256_observation(composite, call_type, rep_id):
    row = composite[
        (composite["call_type"] == call_type)
        & (composite["rep_id"] == rep_id)
        & (composite["distance_m"] == 256.0)
    ]
    return bool(len(row) and pd.notna(row["fidelity"].iloc[0]))


# ---------------------------------------------------------------------------
# Interval-censored quantiles for bootstrap draws
# ---------------------------------------------------------------------------
def interval_censored_quantiles(values, states, lower_bound, upper_bound, q_low=0.025, q_high=0.975):
    """Quantiles that do not silently discard out-of-range draws.

    ``states`` must contain one of:
      interior, distance_below_<lower>, distance_above_<upper>,
      above_acoustic_ceiling (left-censored at lower bound),
      below_acoustic_floor (right-censored at upper bound),
      not_estimable_nonpositive_slope (right-censored: no declining crossing),
      fit_failed / not_estimable (excluded, counted separately).

    Left-censored draws are placed at the lower bound and right-censored draws
    at the upper bound when forming the quantiles.  A returned bound equal to
    the lower/upper bound is flagged as censored when the corresponding
    censored fraction is at least the tail probability.
    """
    values = np.asarray(values, dtype=float)
    states = np.asarray(states, dtype=object)
    n_total = len(values)
    left_tokens = {"above_acoustic_ceiling", f"distance_below_{int(lower_bound)}m"}
    right_tokens = {
        "below_acoustic_floor",
        f"distance_above_{int(upper_bound)}m",
    }
    excluded = np.isin(
        states,
        [
            "fit_failed",
            "behavior_fit_failed",
            "acoustic_fit_failed",
            "not_estimable",
            "not_estimable_nonpositive_slope",
            "not_estimable_no_fidelity_term",
        ],
    )
    left = (~excluded) & np.isin(states, list(left_tokens))
    right = (~excluded) & np.isin(states, list(right_tokens))
    interior = (~excluded) & ~left & ~right & np.isfinite(values)
    usable = interior | left | right
    mapped = values.copy()
    mapped[left] = lower_bound
    mapped[right] = upper_bound
    usable_values = mapped[usable]
    result = {
        "n_total": int(n_total),
        "n_usable": int(usable_values.size),
        "n_interior": int(interior.sum()),
        "n_left_censored": int(left.sum()),
        "n_right_censored": int(right.sum()),
        "n_excluded": int(n_total - usable_values.size),
        "valid_fraction": float(usable_values.size / n_total) if n_total else 0.0,
        "ci_low": np.nan,
        "ci_high": np.nan,
        "ci_low_censored": False,
        "ci_high_censored": False,
        "ci_low_inrange": np.nan,
        "ci_high_inrange": np.nan,
    }
    if usable_values.size:
        low_value = float(np.quantile(usable_values, q_low))
        high_value = float(np.quantile(usable_values, q_high))
        left_fraction = float(left.sum() / usable_values.size)
        right_fraction = float(right.sum() / usable_values.size)
        if left_fraction >= q_low:
            low_value = float(lower_bound)
        if right_fraction >= (1.0 - q_high):
            high_value = float(upper_bound)
        result["ci_low"] = low_value
        result["ci_high"] = high_value
        result["ci_low_censored"] = bool(left_fraction >= q_low)
        result["ci_high_censored"] = bool(right_fraction >= (1.0 - q_high))
        finite_only = values[interior]
        if finite_only.size:
            result["ci_low_inrange"] = float(np.quantile(finite_only, q_low))
            result["ci_high_inrange"] = float(np.quantile(finite_only, q_high))
    return result


def two_significant(value):
    if value is None or not np.isfinite(value):
        return ""
    return f"{float(value):.2g}"


def write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=float), encoding="utf-8")


def ensure_dirs():
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
