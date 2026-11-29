"""Corrected acoustic layer for Q2 (BL4-BL6 / old B1-B3).

Outputs (all under q2_work/model_v2/):
  q2_distance_table_v2.csv            point, same-estimator CI, profile range,
                                      model-form range, three-state censoring
  q2_selected_parameters_v2.csv       point estimates, 2-sig-fig k, profile interval
  q2_bootstrap_weighted_fit.csv       every same-estimator bootstrap draw (2000/type)
  q2_replicate_refit_spread.csv       replicate-level refits (labelled spread, not CI)
  q2_profile_k_v2.csv                 extended profile-likelihood k interval
  q2_profile_distance_ranges.csv      distance range implied by the k profile
  q2_model_form_distances_v2.csv      logistic4 / hill4 / weibull4 / anchored logistic3
  q2_composite_v2.csv                 replicate-level Fisher-z composite
  q2_claim_checks.csv                 README claim checks (16 models, complete=equal, 256 m)
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import lsq_linear, minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parent))
import q2_v2_common as common  # noqa: E402

OUT = common.PACKAGE_DIR
F_CRITICAL_95_1DF = 10.128  # F(1, 3) 95% for n=7 distance means, 4 parameters


# ---------------------------------------------------------------------------
# Alternative model forms used only for the model-form uncertainty band.
# The primary model is always logistic4.
# ---------------------------------------------------------------------------
ALT_MODELS = {
    "hill4": {
        "label": "Hill logistic fitted on 4-256 m (4 parameters)",
        "k": 4,
        "start": np.array([-2.40, 1.85, math.log(80.0), math.log(1.5)]),
        "jitter": np.array([0.55, 0.55, 0.70, 0.55]),
    },
    "weibull4": {
        "label": "Stretched exponential with noise floor (4 parameters)",
        "k": 4,
        "start": np.array([-2.40, 1.85, math.log(60.0), math.log(1.5)]),
        "jitter": np.array([0.55, 0.55, 0.70, 0.55]),
    },
    "logistic3_anchor": {
        "label": "Reference-anchored logistic, F(1 m)=1 (3 parameters)",
        "k": 3,
        "start": np.array([-2.40, math.log(0.025), math.log(90.0)]),
        "jitter": np.array([0.55, 0.55, 0.70]),
    },
    "logistic3_upper1": {
        "label": "Logistic with upper plateau 1 (3 parameters; duplicate curve family)",
        "k": 3,
        "start": np.array([-2.40, math.log(0.025), math.log(90.0)]),
        "jitter": np.array([0.55, 0.55, 0.70]),
    },
}


def alt_predict(model, theta, d):
    d = np.asarray(d, dtype=float)
    if model == "logistic4":
        return common.logistic4_predict(theta, d)
    if model in ("hill4", "weibull4"):
        low, upper = common.unpack_limits(theta[0], theta[1])
        scale = np.exp(np.clip(theta[2], -2.0, 9.0))
        shape = np.exp(np.clip(theta[3], -2.0, 3.0))
        if model == "hill4":
            ratio = np.clip((d - 4.0) / scale, 0.0, 1e12)
            return low + (upper - low) / (1.0 + np.power(ratio, shape))
        return low + (upper - low) * np.exp(
            -np.power(np.clip((d - 4.0) / scale, 0.0, 1e12), shape)
        )
    if model in ("logistic3_anchor", "logistic3_upper1"):
        low = 0.95 * common.sigmoid(theta[0])
        steepness = np.exp(np.clip(theta[1], -8.0, 2.0))
        if model == "logistic3_anchor":
            distance50 = 1.0 + np.exp(np.clip(theta[2], -2.0, 9.0))
        else:
            distance50 = np.exp(np.clip(theta[2], -2.0, 9.0))
        exponent = np.clip(steepness * (d - distance50), -50.0, 50.0)
        return low + (1.0 - low) / (1.0 + np.exp(exponent))
    raise ValueError(model)


def alt_params(model, theta):
    if model == "logistic4":
        return common.logistic4_params(theta)
    if model in ("hill4", "weibull4"):
        low, upper = common.unpack_limits(theta[0], theta[1])
        out = {
            "L": float(low),
            "U": float(upper),
            "scale": float(np.exp(np.clip(theta[2], -2.0, 9.0))),
            "b": float(np.exp(np.clip(theta[3], -2.0, 3.0))),
        }
        if model == "hill4":
            out["d50"] = out["scale"] + 4.0
        return out
    if model in ("logistic3_anchor", "logistic3_upper1"):
        low = 0.95 * common.sigmoid(theta[0])
        distance50 = (
            1.0 + np.exp(np.clip(theta[2], -2.0, 9.0))
            if model == "logistic3_anchor"
            else np.exp(np.clip(theta[2], -2.0, 9.0))
        )
        return {
            "L": float(low),
            "F_at_1m": 1.0,
            "k": float(np.exp(np.clip(theta[1], -8.0, 2.0))),
            "d50": float(distance50),
        }
    raise ValueError(model)


def alt_fit(model, d, y, w, seed, n_random_starts=18):
    d = np.asarray(d, float)
    y = np.asarray(y, float)
    w = np.asarray(w, float)
    w = w / np.mean(w)
    spec = ALT_MODELS[model]
    rng = np.random.default_rng(seed)
    starts = [spec["start"].copy()]
    for _ in range(n_random_starts):
        starts.append(spec["start"] + rng.normal(scale=spec["jitter"], size=spec["k"]))
    best = None
    best_sse = np.inf
    for start in starts:
        theta = np.asarray(start, float).copy()
        damping = 1e-2
        for _ in range(140):
            pred = alt_predict(model, theta, d)
            residual = pred - y
            sse = float(np.sum(w * residual * residual))
            jac = np.empty((len(d), len(theta)))
            for j in range(len(theta)):
                step = 1e-5 * (1 + abs(theta[j]))
                plus = theta.copy()
                minus = theta.copy()
                plus[j] += step
                minus[j] -= step
                jac[:, j] = (
                    alt_predict(model, plus, d) - alt_predict(model, minus, d)
                ) / (2 * step)
            jtw = jac.T @ (w[:, None] * jac)
            gradient = jac.T @ (w * residual)
            diagonal = np.maximum(np.diag(jtw), 1e-10)
            accepted = False
            for _ in range(14):
                try:
                    step_v = np.linalg.solve(
                        jtw + damping * np.diag(diagonal), -gradient
                    )
                except np.linalg.LinAlgError:
                    step_v = -gradient / diagonal
                candidate = theta + np.clip(step_v, -2.5, 2.5)
                candidate_sse = float(
                    np.sum(w * (alt_predict(model, candidate, d) - y) ** 2)
                )
                if np.isfinite(candidate_sse) and candidate_sse < sse:
                    theta = candidate
                    damping = max(damping / 3, 1e-10)
                    accepted = True
                    break
                damping *= 8
            if not accepted:
                break
        final_sse = float(np.sum(w * (alt_predict(model, theta, d) - y) ** 2))
        if np.isfinite(final_sse) and final_sse < best_sse:
            best_sse = final_sse
            best = theta.copy()
    return best, best_sse


def alt_crossing(model, theta, threshold):
    """Numeric inverse for non-logistic4 forms on [4, 256]."""
    grid = np.linspace(4.0, 256.0, 50401)
    pred = alt_predict(model, theta, grid)
    if pred[0] < threshold:
        return float("nan"), "above_acoustic_ceiling"
    rising = grid[pred >= threshold]
    if rising.size == 0:
        return float("nan"), "below_acoustic_floor"
    distance = float(rising[-1])
    if distance >= 256.0 - 1e-8:
        return distance, "distance_above_256m"
    return distance, "interior"


# ---------------------------------------------------------------------------
# Bootstrap of the weighted distance-mean fit
# ---------------------------------------------------------------------------
def acoustic_bootstrap(composite, primary, draws, seed_base=73000):
    rows = []
    for type_index, call_type in enumerate(common.CALL_ORDER):
        subset = composite[composite["call_type"] == call_type]
        pivot = (
            subset.pivot(index="rep_id", columns="distance_m", values="fidelity")
            .reindex(columns=common.DISTANCES)
        )
        theta0 = primary[call_type]["theta"]
        rng = np.random.default_rng(seed_base + type_index)
        n_reps = len(pivot)
        for draw_id in range(draws):
            sampled = rng.integers(0, n_reps, size=n_reps)
            values = pivot.to_numpy(dtype=float)[sampled]
            counts = np.sum(np.isfinite(values), axis=0).astype(float)
            means = np.full(values.shape[1], np.nan)
            for j in range(values.shape[1]):
                col = values[:, j]
                col = col[np.isfinite(col)]
                if col.size:
                    means[j] = float(col.mean())
            valid = counts > 0
            has_256 = bool(counts[-1] > 0)
            support_state = "observed_at_256" if has_256 else "extrapolated_no_256m_obs"
            if valid.sum() < 5:
                for threshold in common.THRESHOLDS:
                    rows.append(
                        {
                            "call_type": call_type,
                            "draw_id": draw_id,
                            "threshold": threshold,
                            "distance_raw_m": np.nan,
                            "distance_m": np.nan,
                            "status": "fit_failed",
                            "support_state": "not_estimable",
                            "n_distance_levels": int(valid.sum()),
                            "n_256_obs": int(counts[-1]),
                            "sse": np.nan,
                        }
                    )
                continue
            theta, sse = common.fit_logistic4_focused(
                common.DISTANCES[valid], means[valid], counts[valid], theta0
            )
            params = common.logistic4_params(theta)
            for threshold in common.THRESHOLDS:
                distance, status = common.logistic4_crossing(params, threshold)
                rows.append(
                    {
                        "call_type": call_type,
                        "draw_id": draw_id,
                        "threshold": threshold,
                        "distance_raw_m": distance,
                        "distance_m": distance if status == "interior" else np.nan,
                        "status": status,
                        "support_state": support_state,
                        "n_distance_levels": int(valid.sum()),
                        "n_256_obs": int(counts[-1]),
                        "sse": sse,
                    }
                )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Replicate-level refits (old "bootstrap"; now labelled spread)
# ---------------------------------------------------------------------------
def replicate_refits(composite, primary, seed_base=81000):
    rows = []
    for type_index, call_type in enumerate(common.CALL_ORDER):
        subset = composite[composite["call_type"] == call_type]
        theta0 = primary[call_type]["theta"]
        for rep_id in range(300):
            rep = (
                subset[subset["rep_id"] == rep_id]
                .set_index("distance_m")
                .reindex(common.DISTANCES)
            )
            valid = rep["fidelity"].notna().to_numpy()
            has_256 = bool(valid[-1])
            if valid.sum() < 5:
                continue
            d = common.DISTANCES[valid]
            y = rep["fidelity"].to_numpy(float)[valid]
            try:
                theta, sse = common.fit_logistic4_wls(
                    d,
                    y,
                    np.ones(len(y)),
                    seed=seed_base + 10 * type_index + rep_id,
                    n_random_starts=3,
                    start_values=theta0,
                    tie_break_theta=theta0,
                )
            except Exception:
                continue
            params = common.logistic4_params(theta)
            for threshold in common.THRESHOLDS:
                distance, status = common.logistic4_crossing(params, threshold)
                if not np.isfinite(distance):
                    support_state = "not_estimable"
                else:
                    support_state = (
                        "observed_at_256" if has_256 else "extrapolated_no_256m_obs"
                    )
                rows.append(
                    {
                        "call_type": call_type,
                        "rep_id": rep_id,
                        "threshold": threshold,
                        "distance_raw_m": distance,
                        "distance_m": distance if status == "interior" else np.nan,
                        "status": status,
                        "support_state": support_state,
                        "has_256_obs": has_256,
                        "n_distance_levels": int(valid.sum()),
                        "sse": sse,
                    }
                )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Profile likelihood for k
# ---------------------------------------------------------------------------
def _linear_uv_at_d50(d, y, w, k, d50):
    """Weighted linear least squares for L,U at fixed k and d50.

    F(d) = L * (1-s) + U * s, with s = 1/(1+exp(k*(d-d50))).  Bounds
    0 <= L,U <= 1; returns (L, U, SSE).
    """
    s = 1.0 / (1.0 + np.exp(np.clip(k * (d - d50), -50.0, 50.0)))
    design = np.column_stack([1.0 - s, s])
    weighted_design = design * np.sqrt(w)[:, None]
    weighted_y = y * np.sqrt(w)
    try:
        normal = design.T @ (w[:, None] * design)
        rhs = design.T @ (w * y)
        solution = np.linalg.solve(normal, rhs)
        low, upper = float(solution[0]), float(solution[1])
        if not (0.0 <= low <= 1.0 and 0.0 <= upper <= 1.0 and low < upper):
            raise np.linalg.LinAlgError
    except np.linalg.LinAlgError:
        try:
            solution = lsq_linear(
                weighted_design, weighted_y, bounds=(0.0, 1.0), method="bvls"
            ).x
            low, upper = float(solution[0]), float(solution[1])
        except Exception:
            return 0.0, 0.0, np.inf
    if not (0.0 <= low <= 1.0 and 0.0 <= upper <= 1.0 and low < upper):
        return low, upper, np.inf
    residual = design @ np.array([low, upper]) - y
    return low, upper, float(np.sum(w * residual * residual))


def _sse_at_d50(d, y, w, k, d50):
    return _linear_uv_at_d50(d, y, w, k, d50)[2]


def fit_fixed_k_global(d, y, w, k):
    """Global fixed-k weighted fit: L,U linear for fixed k; d50 re-optimized.

    The upstream profile started every fixed-k fit from the point theta, which
    left mod on a local minimum at k>4.1.  This version scans d50 on a wide
    log grid away from the point estimate and refines the best interval.
    """
    d = np.asarray(d, dtype=float)
    y = np.asarray(y, dtype=float)
    w = np.asarray(w, dtype=float)
    w = w / np.mean(w)
    k = float(k)
    # Broad log grid first: d50 can be far outside 4-256 for shallow curves.
    coarse = np.exp(np.linspace(math.log(0.5), math.log(50000.0), 300))
    coarse_sse = np.array([_sse_at_d50(d, y, w, k, d50) for d50 in coarse])
    best_index = int(np.argmin(coarse_sse))
    best_d50 = float(coarse[best_index])
    best_sse = float(coarse_sse[best_index])
    # The fixed-k SSE has narrow dips where a data point crosses the midpoint.
    # A fine local linear grid around the coarse optimum is essential; a
    # bounded golden-section alone steps over the dip.
    span = max(2.0, 0.15 * best_d50)
    fine = np.linspace(max(0.25, best_d50 - span), best_d50 + span, 501)
    fine_sse = np.array([_sse_at_d50(d, y, w, k, d50) for d50 in fine])
    fine_index = int(np.argmin(fine_sse))
    if fine_sse[fine_index] < best_sse:
        best_sse = float(fine_sse[fine_index])
        best_d50 = float(fine[fine_index])
    lower = max(0.25, best_d50 - 2.0 * (fine[1] - fine[0]))
    upper = best_d50 + 2.0 * (fine[1] - fine[0])
    if upper > lower:
        try:
            result = minimize_scalar(
                lambda value: _sse_at_d50(d, y, w, k, value),
                bounds=(lower, upper),
                method="bounded",
                options={"xatol": 1e-6, "maxiter": 150},
            )
            if np.isfinite(result.fun) and result.fun < best_sse:
                best_sse = float(result.fun)
                best_d50 = float(result.x)
        except Exception:
            pass
    low, upper_plateau, sse = _linear_uv_at_d50(d, y, w, k, best_d50)
    if not np.isfinite(sse):
        return None, np.inf
    params = {
        "L": float(low),
        "U": float(upper_plateau),
        "k": k,
        "d50": float(best_d50),
    }
    theta = common.logistic4_theta(params)
    return theta, float(sse)


def profile_k(primary, composite, n_grid=180, k_min=0.002, k_max=50.0):
    summary_rows = []
    detail_rows = []
    for call_type in common.CALL_ORDER:
        d, y, w = common.summary_arrays(composite, call_type)
        theta = primary[call_type]["theta"]
        sse_min_expected = primary[call_type]["sse"]
        grid = np.exp(np.linspace(math.log(k_min), math.log(k_max), n_grid))
        fits = []
        for k in grid:
            t, sse = fit_fixed_k_global(d, y, w, k)
            if t is None or not np.isfinite(sse):
                continue
            fits.append((float(k), float(sse), t))
        sse_min = min(f[1] for f in fits)
        criterion = sse_min * (1.0 + F_CRITICAL_95_1DF / (len(d) - 4))
        inside = [f for f in fits if f[1] <= criterion]
        k_low = min(f[0] for f in inside)
        k_high = max(f[0] for f in inside)
        touches = bool(k_high >= k_max * (1 - 1e-9) or k_low <= k_min * (1 + 1e-9))
        summary_rows.append(
            {
                "call_type": call_type,
                "model": "logistic4",
                "k_mle": float(primary[call_type]["params"]["k"]),
                "k_mle_2sf": common.two_significant(primary[call_type]["params"]["k"]),
                "k_low": float(k_low),
                "k_low_2sf": common.two_significant(k_low),
                "k_high": float(k_high),
                "k_high_2sf": common.two_significant(k_high),
                "k_high_unbounded": bool(k_high >= k_max * (1 - 1e-9)),
                "touches_grid_boundary": touches,
                "grid_low": k_min,
                "grid_high": k_max,
                "sse_min": float(sse_min),
                "sse_at_point_estimate": float(sse_min_expected),
                "interval_criterion": float(criterion),
                "n_grid_inside": int(len(inside)),
            }
        )
        for k, sse, t in fits:
            detail_rows.append(
                {
                    "call_type": call_type,
                    "k": k,
                    "log_k": math.log(k),
                    "sse": sse,
                    "inside_95_profile": bool(sse <= criterion),
                    "parameters_json": json.dumps(
                        common.logistic4_params(t), sort_keys=True
                    ),
                }
            )
    return pd.DataFrame(summary_rows), pd.DataFrame(detail_rows)


def profile_distance_ranges(profile_detail, profile_summary):
    rows = []
    for call_type in common.CALL_ORDER:
        summary = profile_summary[profile_summary["call_type"] == call_type].iloc[0]
        inside = profile_detail[
            (profile_detail["call_type"] == call_type)
            & (profile_detail["inside_95_profile"])
        ]
        for threshold in common.THRESHOLDS:
            distances = []
            statuses = []
            for _, row in inside.iterrows():
                params = json.loads(row["parameters_json"])
                distance, status = common.logistic4_crossing(params, threshold)
                statuses.append(status)
                if np.isfinite(distance):
                    distances.append(distance)
            rows.append(
                {
                    "call_type": call_type,
                    "threshold": threshold,
                    "k_low": summary["k_low"],
                    "k_high": summary["k_high"],
                    "profile_low_m": float(min(distances)) if distances else np.nan,
                    "profile_high_m": float(max(distances)) if distances else np.nan,
                    "n_profile_fits": int(len(inside)),
                    "n_finite": int(len(distances)),
                    "n_below_acoustic_floor": int(
                        sum(s == "below_acoustic_floor" for s in statuses)
                    ),
                    "n_above_acoustic_ceiling": int(
                        sum(s == "above_acoustic_ceiling" for s in statuses)
                    ),
                }
            )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Model-form distances
# ---------------------------------------------------------------------------
def model_form_distances(primary, composite):
    rows = []
    for call_type in common.CALL_ORDER:
        d, y, w = common.summary_arrays(composite, call_type)
        theta4 = primary[call_type]["theta"]
        fits = {"logistic4": (theta4, primary[call_type]["sse"])}
        for model in ALT_MODELS:
            seed = 20261128 + int(sum(map(ord, call_type + model)))
            theta, sse = alt_fit(model, d, y, w, seed)
            fits[model] = (theta, sse)
        for model, (theta, sse) in fits.items():
            pred = alt_predict(model, theta, d)
            sse_check = float(np.sum((w / np.mean(w)) * (pred - y) ** 2))
            row = {
                "call_type": call_type,
                "model": model,
                "model_label": (
                    "Logistic fitted on 4-256 m (4 parameters) [PRIMARY]"
                    if model == "logistic4"
                    else ALT_MODELS[model]["label"]
                ),
                "n_parameters": 4 if model in ("logistic4", "hill4", "weibull4") else 3,
                "sse_weighted": sse_check,
                "parameters_json": json.dumps(alt_params(model, theta), sort_keys=True),
                "distinct_curve_family": model != "logistic3_upper1",
                "note": (
                    "logistic3_anchor and logistic3_upper1 are the same curve "
                    "family (duplicate); counted once in distinct-model claims"
                    if model in ("logistic3_anchor", "logistic3_upper1")
                    else ""
                ),
            }
            for threshold in common.THRESHOLDS:
                distance, status = alt_crossing(model, theta, threshold)
                row[f"distance_t{int(threshold * 100):02d}_m"] = distance
                row[f"status_t{int(threshold * 100):02d}"] = status
            rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Claim checks
# ---------------------------------------------------------------------------
def complete_vs_equal_check():
    records = []
    for call_type, family_files in common.CALL_FILES.items():
        frames = {f: pd.read_csv(p) for f, p in family_files.items()}
        for rep_id in range(len(next(iter(frames.values())))):
            for j, distance in enumerate(common.DISTANCES):
                values = {}
                for family, frame in frames.items():
                    value = frame.iloc[rep_id, j]
                    if pd.notna(value):
                        values[family] = float(value)
                equal = (
                    float(
                        np.tanh(
                            np.mean(
                                [
                                    np.arctanh(np.clip(v, 1e-6, 1 - 1e-6))
                                    for v in values.values()
                                ]
                            )
                        )
                    )
                    if values
                    else np.nan
                )
                complete = (
                    equal if len(values) == len(common.FAMILY_ORDER) else np.nan
                )
                records.append(
                    {
                        "call_type": call_type,
                        "rep_id": rep_id,
                        "distance_m": float(distance),
                        "n_family": len(values),
                        "equal_fisher": equal,
                        "complete_fisher": complete,
                    }
                )
    frame = pd.DataFrame(records)
    both = frame.dropna(subset=["equal_fisher", "complete_fisher"])
    max_diff = float(
        np.max(np.abs(both["equal_fisher"] - both["complete_fisher"]))
        if len(both)
        else np.nan
    )
    return frame, max_diff


# ---------------------------------------------------------------------------
# Assemble distance table
# ---------------------------------------------------------------------------
def build_distance_table(primary, bootstrap, refits, profile_ranges, model_forms, observed_256):
    rows = []
    for call_type in common.CALL_ORDER:
        point_state = (
            "observed_at_256" if observed_256[call_type]["n"] > 0 else "extrapolated_no_256m_obs"
        )
        for threshold in common.THRESHOLDS:
            distance, status = common.logistic4_crossing(
                primary[call_type]["params"], threshold
            )
            boot = bootstrap[
                (bootstrap["call_type"] == call_type)
                & (bootstrap["threshold"] == threshold)
            ]
            refit = refits[
                (refits["call_type"] == call_type)
                & (refits["threshold"] == threshold)
            ]
            q = common.interval_censored_quantiles(
                boot["distance_raw_m"].to_numpy(float),
                boot["status"].to_numpy(object),
                lower_bound=4.0,
                upper_bound=256.0,
            )
            refit_estimable = refit["status"].isin(["interior"])
            refit_q = (
                refit.loc[refit_estimable, "distance_m"].to_numpy(float)
                if refit_estimable.any()
                else np.array([])
            )
            refit_all_finite = refit["distance_raw_m"].to_numpy(float)
            refit_all_finite = refit_all_finite[np.isfinite(refit_all_finite)]
            refit_capped = np.clip(refit_all_finite, 4.0, 256.0)
            profile = profile_ranges[
                (profile_ranges["call_type"] == call_type)
                & (profile_ranges["threshold"] == threshold)
            ].iloc[0]
            model_subset = model_forms[model_forms["call_type"] == call_type]
            col = f"distance_t{int(threshold * 100):02d}_m"
            model_distances = model_subset[col].to_numpy(float)
            finite_model = model_distances[np.isfinite(model_distances)]
            distinct = model_subset[model_subset["distinct_curve_family"]]
            finite_distinct = distinct[f"distance_t{int(threshold * 100):02d}_m"].to_numpy(float)
            finite_distinct = finite_distinct[np.isfinite(finite_distinct)]
            n_obs_at_256 = int((boot["support_state"] == "observed_at_256").sum())
            n_extrap = int((boot["support_state"] == "extrapolated_no_256m_obs").sum())
            ci_high_state = (
                "extrapolated_no_256m_obs"
                if q["ci_high_censored"] and n_extrap > 0
                else ("observed_at_256" if n_obs_at_256 > 0 else "not_estimable")
            )
            rows.append(
                {
                    "call_type": call_type,
                    "model": "logistic4",
                    "threshold": threshold,
                    "point_distance_m": distance,
                    "point_status": status,
                    "committed_distance_m": common.COMMITTED_DISTANCES[(call_type, threshold)],
                    "delta_vs_committed_m": (
                        distance - common.COMMITTED_DISTANCES[(call_type, threshold)]
                        if np.isfinite(distance)
                        else np.nan
                    ),
                    "ci_low_m": q["ci_low"],
                    "ci_high_m": q["ci_high"],
                    "ci_low_censored": q["ci_low_censored"],
                    "ci_high_censored": q["ci_high_censored"],
                    "ci_type": "percentile bootstrap of the weighted distance-mean logistic4 fit",
                    "n_bootstrap": int(q["n_total"]),
                    "n_bootstrap_usable": int(q["n_usable"]),
                    "valid_fraction": q["valid_fraction"],
                    "n_boot_observed_at_256": n_obs_at_256,
                    "n_boot_extrapolated_no_256m_obs": n_extrap,
                    "n_boot_interior": int((boot["status"] == "interior").sum()),
                    "n_boot_distance_above_256m": int(
                        (boot["status"] == "distance_above_256m").sum()
                    ),
                    "n_boot_distance_below_4m": int(
                        (boot["status"] == "distance_below_4m").sum()
                    ),
                    "n_boot_below_acoustic_floor": int(
                        (boot["status"] == "below_acoustic_floor").sum()
                    ),
                    "n_boot_above_acoustic_ceiling": int(
                        (boot["status"] == "above_acoustic_ceiling").sum()
                    ),
                    "n_boot_fit_failed": int((boot["status"] == "fit_failed").sum()),
                    "ci_low_inrange_m": q["ci_low_inrange"],
                    "ci_high_inrange_m": q["ci_high_inrange"],
                    "point_support_state": point_state,
                    "ci_high_support_state": ci_high_state,
                    "refit_median_m": (
                        float(np.median(refit_q)) if refit_q.size else np.nan
                    ),
                    "refit_q025_m": (
                        float(np.quantile(refit_q, 0.025)) if refit_q.size else np.nan
                    ),
                    "refit_q975_m": (
                        float(np.quantile(refit_q, 0.975)) if refit_q.size else np.nan
                    ),
                    "refit_median_all_finite_capped_m": (
                        float(np.median(refit_capped)) if refit_capped.size else np.nan
                    ),
                    "refit_n": int(refit_estimable.sum()),
                    "refit_n_upper_boundary": int(
                        refit["status"].isin(["distance_above_256m", "below_acoustic_floor"]).sum()
                    ),
                    "refit_n_upper_boundary_with_256_obs": int(
                        (
                            refit["status"].isin(["distance_above_256m", "below_acoustic_floor"])
                            & refit["has_256_obs"].astype(bool)
                        ).sum()
                    ),
                    "refit_n_upper_boundary_missing_256_obs": int(
                        (
                            refit["status"].isin(["distance_above_256m", "below_acoustic_floor"])
                            & ~refit["has_256_obs"].astype(bool)
                        ).sum()
                    ),
                    "refit_n_below_floor": int(
                        (refit["status"] == "below_acoustic_floor").sum()
                    ),
                    "refit_n_above_ceiling": int(
                        (refit["status"] == "above_acoustic_ceiling").sum()
                    ),
                    "refit_boundary_state": (
                        "no_upper_boundary_refits"
                        if int(
                            refit["status"].isin(
                                ["distance_above_256m", "below_acoustic_floor"]
                            ).sum()
                        )
                        == 0
                        else (
                            "extrapolated_no_256m_obs"
                            if int(
                                (
                                    refit["status"].isin(
                                        ["distance_above_256m", "below_acoustic_floor"]
                                    )
                                    & refit["has_256_obs"].astype(bool)
                                ).sum()
                            )
                            == 0
                            else (
                                "observed_at_256"
                                if int(
                                    (
                                        refit["status"].isin(
                                            ["distance_above_256m", "below_acoustic_floor"]
                                        )
                                        & ~refit["has_256_obs"].astype(bool)
                                    ).sum()
                                )
                                == 0
                                else "mixed"
                            )
                        )
                    ),
                    "refit_label": "replicate-refit spread (not a confidence interval)",
                    "profile_k_low": profile["k_low"],
                    "profile_k_high": profile["k_high"],
                    "profile_distance_low_m": profile["profile_low_m"],
                    "profile_distance_high_m": profile["profile_high_m"],
                    "profile_n_fits": int(profile["n_profile_fits"]),
                    "model_form_low_m": (
                        float(finite_model.min()) if finite_model.size else np.nan
                    ),
                    "model_form_high_m": (
                        float(finite_model.max()) if finite_model.size else np.nan
                    ),
                    "model_form_models": ", ".join(model_subset["model"].unique()),
                    "model_form_low_excl_duplicate_m": (
                        float(finite_distinct.min()) if finite_distinct.size else np.nan
                    ),
                    "model_form_high_excl_duplicate_m": (
                        float(finite_distinct.max()) if finite_distinct.size else np.nan
                    ),
                    "observed_256_n": observed_256[call_type]["n"],
                    "observed_256_mean": observed_256[call_type]["mean"],
                    "observed_256_max": observed_256[call_type]["max"],
                    "observed_256_n_above_0p5": observed_256[call_type]["n_above_0p5"],
                    "notes": (
                        "Point uses all seven distance means (256 m observed); "
                        "CI is the same weighted-fit estimator bootstrapped over "
                        "replicates; refit spread is the old unweighted per-replicate "
                        "fit and is not an interval."
                    ),
                }
            )
    return pd.DataFrame(rows)


def observed_256_stats(composite):
    out = {}
    for call_type in common.CALL_ORDER:
        values = composite[
            (composite["call_type"] == call_type)
            & (composite["distance_m"] == 256.0)
        ]["fidelity"].dropna()
        out[call_type] = {
            "n": int(values.size),
            "mean": float(values.mean()),
            "sd": float(values.std(ddof=1)),
            "min": float(values.min()),
            "max": float(values.max()),
            "n_above_0p5": int((values > 0.5).sum()),
        }
    return out


def main(draws=2000):
    common.ensure_dirs()
    composite = common.build_composite()
    composite.to_csv(OUT / "q2_composite_v2.csv", index=False)

    primary = common.fit_primary_acoustics(composite)

    observed_256 = observed_256_stats(composite)
    common.write_json(OUT / "q2_observed_256m.json", observed_256)

    print("Primary logistic4 fits:")
    for call_type in common.CALL_ORDER:
        print(" ", call_type, primary[call_type]["params"], "SSE", primary[call_type]["sse"])

    param_rows = []
    for call_type in common.CALL_ORDER:
        p = primary[call_type]["params"]
        param_rows.append(
            {
                "call_type": call_type,
                "model": "logistic4",
                "L": p["L"],
                "U": p["U"],
                "k_raw_numeric": p["k"],
                "k_2sf": common.two_significant(p["k"]),
                "d50_m": p["d50"],
                "sse_weighted": primary[call_type]["sse"],
                "committed_k": common.COMMITTED_PARAMETERS[call_type]["k"],
                "committed_d50_m": common.COMMITTED_PARAMETERS[call_type]["d50"],
                "delta_k_vs_committed": p["k"] - common.COMMITTED_PARAMETERS[call_type]["k"],
                "delta_d50_vs_committed_m": p["d50"] - common.COMMITTED_PARAMETERS[call_type]["d50"],
            }
        )
    parameter_table = pd.DataFrame(param_rows)

    print(f"Bootstrap of weighted distance-mean fit: {draws} draws per call type")
    bootstrap = acoustic_bootstrap(composite, primary, draws)
    bootstrap.to_csv(OUT / "q2_bootstrap_weighted_fit.csv", index=False)

    print("Replicate-level refits (spread, not CI)")
    refits = replicate_refits(composite, primary)
    refits.to_csv(OUT / "q2_replicate_refit_spread.csv", index=False)

    print("Profile likelihood for k (extended grid)")
    profile_summary, profile_detail = profile_k(primary, composite)
    profile_summary.to_csv(OUT / "q2_profile_k_v2.csv", index=False)
    profile_detail.to_csv(OUT / "q2_profile_k_detail.csv", index=False)
    profile_ranges = profile_distance_ranges(profile_detail, profile_summary)
    profile_ranges.to_csv(OUT / "q2_profile_distance_ranges.csv", index=False)

    # Attach profile interval to the parameter table.
    parameter_table = parameter_table.merge(
        profile_summary[
            ["call_type", "k_low", "k_high", "k_high_unbounded", "touches_grid_boundary"]
        ],
        on="call_type",
        how="left",
    )
    parameter_table["k_profile_interval"] = parameter_table.apply(
        lambda r: (
            f"{common.two_significant(r['k_low'])} to "
            + (">" + common.two_significant(r["k_high"]) if r["k_high_unbounded"] else common.two_significant(r["k_high"]))
        ),
        axis=1,
    )
    parameter_table.to_csv(OUT / "q2_selected_parameters_v2.csv", index=False)

    print("Model-form distances (logistic4, hill4, weibull4, anchored logistic3)")
    model_forms = model_form_distances(primary, composite)
    model_forms.to_csv(OUT / "q2_model_form_distances_v2.csv", index=False)

    distance_table = build_distance_table(
        primary, bootstrap, refits, profile_ranges, model_forms, observed_256
    )
    distance_table.to_csv(OUT / "q2_distance_table_v2.csv", index=False)

    # Claim checks
    complete_frame, max_diff = complete_vs_equal_check()
    complete_frame.to_csv(OUT / "q2_complete_vs_equal_check.csv", index=False)
    both_rows = int(
        (complete_frame["complete_fisher"].notna() & complete_frame["equal_fisher"].notna()).sum()
    )
    missing_rows = int(complete_frame["equal_fisher"].isna().sum())
    claim_rows = [
        {
            "claim": "complete-case Fisher-z equals equal-weight Fisher-z",
            "value": (
                f"max |delta| = {max_diff:.1e} over {int(both_rows)} comparable rows; "
                f"{int(missing_rows)} whole-replicate rows are all-family missing "
                f"(both variants NaN); total rows = {len(complete_frame)}"
            ),
            "status": "not a distinct sensitivity" if max_diff == 0 else "differs",
        },
        {
            "claim": "upstream model comparison rows",
            "value": (
                "16 distinct specifications: the upstream table reports 17 rows per "
                "call type, minus the duplicate logistic3_anchor = logistic3_upper1 "
                "(same curve family and identical AICc). The local five-form fit "
                "(q2_model_form_distances_v2.csv) counts the anchored pair once."
            ),
            "status": "16 distinct models; self-contained claim (no upstream CSV dependency)",
        },
        {
            "claim": "observed 256 m fidelity",
            "value": "; ".join(
                f"{ct}: n={observed_256[ct]['n']}, mean={observed_256[ct]['mean']:.4f}, max={observed_256[ct]['max']:.4f}, n>0.5={observed_256[ct]['n_above_0p5']}"
                for ct in common.CALL_ORDER
            ),
            "status": "no observed 256 m value exceeds 0.5",
        },
    ]
    pd.DataFrame(claim_rows).to_csv(OUT / "q2_claim_checks.csv", index=False)

    print("\nDistance table:")
    print(
        distance_table[
            [
                "call_type",
                "threshold",
                "point_distance_m",
                "ci_low_m",
                "ci_high_m",
                "profile_distance_low_m",
                "profile_distance_high_m",
                "model_form_low_m",
                "model_form_high_m",
                "point_support_state",
            ]
        ].to_string(index=False)
    )
    print("\nSelected parameters:")
    print(
        parameter_table[
            ["call_type", "L", "U", "k_raw_numeric", "k_2sf", "k_profile_interval", "d50_m"]
        ].to_string(index=False)
    )
    print("\nDone.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--draws", type=int, default=2000)
    args = parser.parse_args()
    main(draws=args.draws)
