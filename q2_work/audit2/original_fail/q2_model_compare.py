from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


DATA_DIR = Path(
    r"E:\数模\2026 APMCM Problems B&C&D\2026 APMCM Problems B&C&D"
    r"\2026 APMCM Problems\2026 APMCM Problem C\date"
)
OUT_DIR = Path(__file__).with_name("q2_analysis")
OUT_DIR.mkdir(parents=True, exist_ok=True)

CALL_FILES = {
    "flat": {
        "spectrogram": DATA_DIR / "Data03_correlation1m_flat_call_spectrogram.csv",
        "amplitude": DATA_DIR / "Data06_correlation1m_flat_call_amplitude_spectrum.csv",
        "envelope": DATA_DIR / "Data09_correlation1m_flat_call_envelope.csv",
    },
    "mod": {
        "spectrogram": DATA_DIR / "Data04_correlation1m_modulated_call_spectrogram.csv",
        "amplitude": DATA_DIR / "Data07_correlation1m_modulated_call_amplitude_spectrum.csv",
        "envelope": DATA_DIR / "Data10_correlation1m_modulated_call_envelope.csv",
    },
    "tv": {
        "spectrogram": DATA_DIR / "Data05_correlation1m_twovoice_call_spectrogram.csv",
        "amplitude": DATA_DIR / "Data08_correlation1m_twovoice_call_amplitude_spectrum.csv",
        "envelope": DATA_DIR / "Data11_correlation1m_twovoice_call_envelope.csv",
    },
}

DISTANCES = np.array([4, 8, 16, 32, 64, 128, 256], dtype=float)
THRESHOLDS = (0.50, 0.60, 0.70)


def sigmoid(x):
    x = np.clip(x, -50.0, 50.0)
    return 1.0 / (1.0 + np.exp(-x))


def unpack_floor(z_l):
    return 0.95 * sigmoid(z_l)


def unpack_limits(z_l, z_u):
    low = 0.95 * sigmoid(z_l)
    upper = low + (1.0 - low) * sigmoid(z_u)
    return low, upper


def model_predict(name: str, theta, d):
    d = np.asarray(d, dtype=float)
    if name == "exp1_anchor":
        slope = np.exp(np.clip(theta[0], -8.0, -1.0))
        return np.exp(-slope * (d - 1.0))

    if name == "power1_anchor":
        exponent = np.exp(np.clip(theta[0], -3.0, 3.0))
        return np.power(d, -exponent)

    if name == "exp2_floor_anchor":
        low = unpack_floor(theta[0])
        slope = np.exp(np.clip(theta[1], -10.0, -1.0))
        return low + (1.0 - low) * np.exp(-slope * (d - 1.0))

    if name == "weibull3_anchor":
        low = unpack_floor(theta[0])
        scale = np.exp(np.clip(theta[1], -2.0, 9.0))
        shape = np.exp(np.clip(theta[2], -2.0, 3.0))
        return low + (1.0 - low) * np.exp(
            -np.power((d - 1.0) / scale, shape)
        )

    if name == "logistic3_anchor":
        low = unpack_floor(theta[0])
        steepness = np.exp(np.clip(theta[1], -8.0, 2.0))
        distance50 = 1.0 + np.exp(np.clip(theta[2], -2.0, 9.0))
        exponent = np.clip(steepness * (d - distance50), -50.0, 50.0)
        return low + (1.0 - low) / (1.0 + np.exp(exponent))

    if name == "hill3_anchor":
        low = unpack_floor(theta[0])
        scale = np.exp(np.clip(theta[1], -2.0, 9.0))
        shape = np.exp(np.clip(theta[2], -2.0, 3.0))
        ratio = np.clip((d - 1.0) / scale, 0.0, 1e12)
        return low + (1.0 - low) / (1.0 + np.power(ratio, shape))

    if name == "gompertz3_anchor":
        low = unpack_floor(theta[0])
        slope = np.exp(np.clip(theta[1], -8.0, 1.0))
        shape = np.exp(np.clip(theta[2], -2.0, 2.0))
        exponential = np.exp(
            np.clip(
                shape * np.log(np.maximum(np.exp(slope * (d - 1.0)), 1e-12)),
                -50.0,
                50.0,
            )
        )
        return low + (1.0 - low) * np.exp(-(exponential - 1.0))

    if name == "exp2":
        upper = sigmoid(theta[0])
        slope = np.exp(np.clip(theta[1], -12.0, -1.0))
        return upper * np.exp(-slope * (d - 4.0))

    if name == "power2":
        upper = sigmoid(theta[0])
        exponent = np.exp(np.clip(theta[1], -3.0, 3.0))
        return upper * np.power(d / 4.0, -exponent)

    if name == "exp3_floor":
        low, upper = unpack_limits(theta[0], theta[1])
        slope = np.exp(np.clip(theta[2], -12.0, -1.0))
        return low + (upper - low) * np.exp(-slope * (d - 4.0))

    if name == "weibull4":
        low, upper = unpack_limits(theta[0], theta[1])
        scale = np.exp(np.clip(theta[2], -2.0, 9.0))
        shape = np.exp(np.clip(theta[3], -2.0, 3.0))
        return low + (upper - low) * np.exp(
            -np.power((d - 4.0) / scale, shape)
        )

    if name == "logistic4":
        low, upper = unpack_limits(theta[0], theta[1])
        steepness = np.exp(np.clip(theta[2], -8.0, 2.0))
        distance50 = 4.0 + np.exp(np.clip(theta[3], -2.0, 9.0))
        exponent = np.clip(steepness * (d - distance50), -50.0, 50.0)
        return low + (upper - low) / (1.0 + np.exp(exponent))

    if name == "hill4":
        low, upper = unpack_limits(theta[0], theta[1])
        scale = np.exp(np.clip(theta[2], -2.0, 9.0))
        shape = np.exp(np.clip(theta[3], -2.0, 3.0))
        ratio = np.clip((d - 4.0) / scale, 0.0, 1e12)
        return low + (upper - low) / (1.0 + np.power(ratio, shape))

    if name == "gompertz4":
        low, upper = unpack_limits(theta[0], theta[1])
        slope = np.exp(np.clip(theta[2], -8.0, 1.0))
        distance0 = 4.0 + np.exp(np.clip(theta[3], -2.0, 9.0))
        exponential = np.exp(np.clip(slope * (d - distance0), -50.0, 50.0))
        return low + (upper - low) * np.exp(-exponential)

    if name == "logistic3_upper1":
        low = unpack_floor(theta[0])
        steepness = np.exp(np.clip(theta[1], -8.0, 2.0))
        distance50 = np.exp(np.clip(theta[2], -2.0, 9.0))
        exponent = np.clip(steepness * (d - distance50), -50.0, 50.0)
        return low + (1.0 - low) / (1.0 + np.exp(exponent))

    if name == "weibull3_upper1":
        low = unpack_floor(theta[0])
        scale = np.exp(np.clip(theta[1], -2.0, 9.0))
        shape = np.exp(np.clip(theta[2], -2.0, 3.0))
        return low + (1.0 - low) * np.exp(
            -np.power(d / scale, shape)
        )

    if name == "hill3_upper1":
        low = unpack_floor(theta[0])
        scale = np.exp(np.clip(theta[1], -2.0, 9.0))
        shape = np.exp(np.clip(theta[2], -2.0, 3.0))
        return low + (1.0 - low) / (1.0 + np.power(d / scale, shape))

    raise ValueError(f"Unknown model: {name}")


MODELS = {
    "exp1_anchor": {
        "label": "Reference-anchored exponential (1 parameter)",
        "k": 1,
        "start": np.array([-4.60]),
        "jitter": np.array([0.55]),
    },
    "power1_anchor": {
        "label": "Reference-anchored power law (1 parameter)",
        "k": 1,
        "start": np.array([-0.45]),
        "jitter": np.array([0.55]),
    },
    "exp2_floor_anchor": {
        "label": "Reference-anchored exponential with noise floor (2 parameters)",
        "k": 2,
        "start": np.array([-2.40, -3.20]),
        "jitter": np.array([0.55, 0.55]),
    },
    "weibull3_anchor": {
        "label": "Reference-anchored Weibull decay with noise floor (3 parameters)",
        "k": 3,
        "start": np.array([-2.40, np.log(60.0), np.log(1.5)]),
        "jitter": np.array([0.55, 0.70, 0.55]),
    },
    "logistic3_anchor": {
        "label": "Reference-anchored logistic (3 parameters)",
        "k": 3,
        "start": np.array([-2.40, np.log(0.025), np.log(90.0)]),
        "jitter": np.array([0.55, 0.55, 0.70]),
    },
    "hill3_anchor": {
        "label": "Reference-anchored Hill logistic (3 parameters)",
        "k": 3,
        "start": np.array([-2.40, np.log(80.0), np.log(1.5)]),
        "jitter": np.array([0.55, 0.70, 0.55]),
    },
    "gompertz3_anchor": {
        "label": "Reference-anchored Gompertz (3 parameters)",
        "k": 3,
        "start": np.array([-2.40, np.log(0.03), np.log(1.2)]),
        "jitter": np.array([0.55, 0.55, 0.55]),
    },
    "exp2": {
        "label": "Exponential fitted on 4-256 m (2 parameters)",
        "k": 2,
        "start": np.array([1.70, -4.60]),
        "jitter": np.array([0.55, 0.55]),
    },
    "power2": {
        "label": "Power law fitted on 4-256 m (2 parameters)",
        "k": 2,
        "start": np.array([1.70, -0.45]),
        "jitter": np.array([0.55, 0.55]),
    },
    "exp3_floor": {
        "label": "Exponential with noise floor fitted on 4-256 m (3 parameters)",
        "k": 3,
        "start": np.array([-2.40, 1.85, -4.60]),
        "jitter": np.array([0.55, 0.55, 0.55]),
    },
    "weibull4": {
        "label": "Stretched exponential with noise floor fitted on 4-256 m (4 parameters)",
        "k": 4,
        "start": np.array([-2.40, 1.85, np.log(60.0), np.log(1.5)]),
        "jitter": np.array([0.55, 0.55, 0.70, 0.55]),
    },
    "logistic4": {
        "label": "Logistic fitted on 4-256 m (4 parameters)",
        "k": 4,
        "start": np.array([-2.40, 1.85, np.log(0.025), np.log(90.0)]),
        "jitter": np.array([0.55, 0.55, 0.55, 0.70]),
    },
    "hill4": {
        "label": "Hill logistic fitted on 4-256 m (4 parameters)",
        "k": 4,
        "start": np.array([-2.40, 1.85, np.log(80.0), np.log(1.5)]),
        "jitter": np.array([0.55, 0.55, 0.70, 0.55]),
    },
    "gompertz4": {
        "label": "Gompertz fitted on 4-256 m (4 parameters)",
        "k": 4,
        "start": np.array([-2.40, 1.85, np.log(0.03), np.log(40.0)]),
        "jitter": np.array([0.55, 0.55, 0.55, 0.70]),
    },
    "logistic3_upper1": {
        "label": "Logistic with upper plateau 1 (3 parameters)",
        "k": 3,
        "start": np.array([-2.40, np.log(0.025), np.log(90.0)]),
        "jitter": np.array([0.55, 0.55, 0.70]),
    },
    "weibull3_upper1": {
        "label": "Weibull decay with upper plateau 1 (3 parameters)",
        "k": 3,
        "start": np.array([-2.40, np.log(80.0), np.log(1.5)]),
        "jitter": np.array([0.55, 0.70, 0.55]),
    },
    "hill3_upper1": {
        "label": "Hill logistic with upper plateau 1 (3 parameters)",
        "k": 3,
        "start": np.array([-2.40, np.log(90.0), np.log(1.5)]),
        "jitter": np.array([0.55, 0.70, 0.55]),
    },
}


def weighted_sse(theta, model_name, d, y, weights):
    pred = model_predict(model_name, theta, d)
    residual = pred - y
    return float(np.sum(weights * residual * residual))


def fit_model(
    model_name,
    d,
    y,
    weights=None,
    start_values=None,
    n_random_starts=10,
    seed=20261128,
):
    d = np.asarray(d, dtype=float)
    y = np.asarray(y, dtype=float)
    if weights is None:
        weights = np.ones_like(y)
    weights = np.asarray(weights, dtype=float)
    weights = weights / np.mean(weights)

    spec = MODELS[model_name]
    rng = np.random.default_rng(seed)
    starts = []
    if start_values is not None:
        starts.append(np.asarray(start_values, dtype=float))
    starts.append(spec["start"].copy())
    for _ in range(n_random_starts):
        starts.append(
            spec["start"]
            + rng.normal(scale=spec["jitter"], size=len(spec["start"]))
        )

    best_theta = None
    best_sse = np.inf

    for start in starts:
        theta = np.asarray(start, dtype=float)
        pred = model_predict(model_name, theta, d)
        residual = pred - y
        sse = float(np.sum(weights * residual * residual))
        damping = 1e-2

        for _ in range(160):
            pred = model_predict(model_name, theta, d)
            residual = pred - y
            current_sse = float(np.sum(weights * residual * residual))

            jacobian = np.empty((len(d), len(theta)), dtype=float)
            for j in range(len(theta)):
                step = 1e-5 * (1.0 + abs(theta[j]))
                theta_plus = theta.copy()
                theta_minus = theta.copy()
                theta_plus[j] += step
                theta_minus[j] -= step
                pred_plus = model_predict(model_name, theta_plus, d)
                pred_minus = model_predict(model_name, theta_minus, d)
                jacobian[:, j] = (pred_plus - pred_minus) / (2.0 * step)

            jtw = jacobian.T @ (weights[:, None] * jacobian)
            gradient = jacobian.T @ (weights * residual)
            diagonal = np.maximum(np.diag(jtw), 1e-10)

            accepted = False
            for _ in range(14):
                system = jtw + damping * np.diag(diagonal)
                try:
                    step_vector = np.linalg.solve(system, -gradient)
                except np.linalg.LinAlgError:
                    step_vector = -gradient / diagonal
                step_vector = np.clip(step_vector, -2.5, 2.5)
                candidate = theta + step_vector
                candidate_sse = weighted_sse(
                    candidate, model_name, d, y, weights
                )

                if np.isfinite(candidate_sse) and candidate_sse < current_sse:
                    theta = candidate
                    damping = max(damping / 3.0, 1e-10)
                    accepted = True
                    break
                damping *= 8.0

            if not accepted:
                break
            if current_sse - candidate_sse < 1e-11 * (1.0 + current_sse):
                break

        final_sse = weighted_sse(theta, model_name, d, y, weights)
        if np.isfinite(final_sse) and final_sse < best_sse:
            best_sse = final_sse
            best_theta = theta.copy()

    if best_theta is None:
        raise RuntimeError(f"Failed to fit {model_name}")

    pred = model_predict(model_name, best_theta, d)
    return {
        "theta": best_theta,
        "sse": best_sse,
        "predict": pred,
        "success": True,
    }


def parameter_dict(model_name, theta):
    if model_name == "exp1_anchor":
        return {"k": float(np.exp(np.clip(theta[0], -8.0, -1.0)))}
    if model_name == "power1_anchor":
        return {"b": float(np.exp(np.clip(theta[0], -3.0, 3.0)))}

    if model_name == "exp2":
        return {
            "U_at_4m": float(sigmoid(theta[0])),
            "k": float(np.exp(np.clip(theta[1], -12.0, -1.0))),
        }
    if model_name == "power2":
        return {
            "U_at_4m": float(sigmoid(theta[0])),
            "b": float(np.exp(np.clip(theta[1], -3.0, 3.0))),
        }

    is_anchored = model_name.endswith("_anchor")
    low = float(unpack_floor(theta[0])) if is_anchored else None
    if not is_anchored:
        low, upper = unpack_limits(theta[0], theta[1])

    result = {"L": float(low)}
    if is_anchored:
        result["F_at_1m"] = 1.0
    else:
        result["U"] = float(upper)
    if model_name == "exp2_floor_anchor":
        result["k"] = float(np.exp(np.clip(theta[1], -10.0, -1.0)))
    elif model_name == "weibull3_anchor":
        result["scale"] = float(np.exp(np.clip(theta[1], -2.0, 9.0)))
        result["b"] = float(np.exp(np.clip(theta[2], -2.0, 3.0)))
    elif model_name == "logistic3_anchor":
        result["k"] = float(np.exp(np.clip(theta[1], -8.0, 2.0)))
        result["d50"] = float(1.0 + np.exp(np.clip(theta[2], -2.0, 9.0)))
    elif model_name == "hill3_anchor":
        result["scale_from_1m"] = float(
            np.exp(np.clip(theta[1], -2.0, 9.0))
        )
        result["d50"] = result["scale_from_1m"] + 1.0
        result["b"] = float(np.exp(np.clip(theta[2], -2.0, 3.0)))
    elif model_name == "gompertz3_anchor":
        result["k"] = float(np.exp(np.clip(theta[1], -8.0, 1.0)))
        result["b"] = float(np.exp(np.clip(theta[2], -2.0, 2.0)))
    elif model_name == "exp3_floor":
        result["k"] = float(np.exp(np.clip(theta[2], -12.0, -1.0)))
    elif model_name == "weibull4":
        result["scale"] = float(np.exp(np.clip(theta[2], -2.0, 9.0)))
        result["b"] = float(np.exp(np.clip(theta[3], -2.0, 3.0)))
    elif model_name == "logistic4":
        result["k"] = float(np.exp(np.clip(theta[2], -8.0, 2.0)))
        result["d50"] = float(4.0 + np.exp(np.clip(theta[3], -2.0, 9.0)))
    elif model_name == "hill4":
        result["scale_from_4m"] = float(
            np.exp(np.clip(theta[2], -2.0, 9.0))
        )
        result["d50"] = result["scale_from_4m"] + 4.0
        result["b"] = float(np.exp(np.clip(theta[3], -2.0, 3.0)))
    elif model_name == "gompertz4":
        result["k"] = float(np.exp(np.clip(theta[2], -8.0, 1.0)))
        result["d0"] = float(4.0 + np.exp(np.clip(theta[3], -2.0, 9.0)))
    elif model_name == "logistic3_upper1":
        result["k"] = float(np.exp(np.clip(theta[1], -8.0, 2.0)))
        result["d50"] = float(np.exp(np.clip(theta[2], -2.0, 9.0)))
    elif model_name == "weibull3_upper1":
        result["scale"] = float(np.exp(np.clip(theta[1], -2.0, 9.0)))
        result["b"] = float(np.exp(np.clip(theta[2], -2.0, 3.0)))
    elif model_name == "hill3_upper1":
        result["scale"] = float(np.exp(np.clip(theta[1], -2.0, 9.0)))
        result["b"] = float(np.exp(np.clip(theta[2], -2.0, 3.0)))
    return result


def build_composite():
    records = []
    for call_type, family_files in CALL_FILES.items():
        family_frames = {}
        for family, path in family_files.items():
            frame = pd.read_csv(path)
            family_frames[family] = frame

        n_rows = len(next(iter(family_frames.values())))
        if any(len(frame) != n_rows for frame in family_frames.values()):
            raise ValueError(f"Row counts differ for {call_type}")

        for rep_id in range(n_rows):
            for col_idx, distance in enumerate(DISTANCES):
                col = f"{int(distance)}m"
                r_values = {}
                z_values = []
                for family, frame in family_frames.items():
                    value = frame.iloc[rep_id, col_idx]
                    if pd.notna(value):
                        r_values[family] = float(value)
                        clipped = min(max(float(value), 1e-6), 1.0 - 1e-6)
                        z_values.append(float(np.arctanh(clipped)))

                if z_values:
                    fidelity = float(np.tanh(np.mean(z_values)))
                else:
                    fidelity = np.nan

                records.append(
                    {
                        "call_type": call_type,
                        "rep_id": rep_id,
                        "distance_m": float(distance),
                        "r_spectrogram": r_values.get("spectrogram", np.nan),
                        "r_amplitude": r_values.get("amplitude", np.nan),
                        "r_envelope": r_values.get("envelope", np.nan),
                        "n_family": len(z_values),
                        "fidelity": fidelity,
                    }
                )

    return pd.DataFrame.from_records(records)


def summarize_distances(composite):
    rows = []
    for (call_type, distance), group in composite.groupby(
        ["call_type", "distance_m"], sort=True
    ):
        values = group["fidelity"].dropna()
        rows.append(
            {
                "call_type": call_type,
                "distance_m": distance,
                "n_valid": int(values.size),
                "mean_fidelity": float(values.mean()),
                "sd_fidelity": float(values.std(ddof=1)) if values.size > 1 else np.nan,
                "median_fidelity": float(values.median()),
            }
        )
    return pd.DataFrame(rows)


def fit_all_models(composite):
    rows = []
    grouped_fits = {}
    for call_type in CALL_FILES:
        subset = composite[composite["call_type"] == call_type]
        distance_summary = (
            subset.groupby("distance_m", sort=True)["fidelity"]
            .agg(["mean", "count"])
            .reindex(DISTANCES)
        )
        observation_mask = subset["fidelity"].notna()
        observation_d = subset.loc[observation_mask, "distance_m"].to_numpy(
            dtype=float
        )
        observation_y = subset.loc[observation_mask, "fidelity"].to_numpy(
            dtype=float
        )
        d = distance_summary.index.to_numpy(dtype=float)
        y = distance_summary["mean"].to_numpy(dtype=float)
        weights = distance_summary["count"].to_numpy(dtype=float)
        weights = weights / np.nanmean(weights)

        y_mean = np.sum(weights * y) / np.sum(weights)
        total_ss = np.sum(weights * (y - y_mean) ** 2)

        for model_name, model_spec in MODELS.items():
            fit = fit_model(
                model_name,
                d,
                y,
                weights=weights,
                n_random_starts=18,
                seed=20261128 + int(sum(map(ord, call_type + model_name))),
            )
            pred = fit["predict"]
            residual = pred - y
            sse = float(np.sum(weights * residual * residual))
            rmse = float(np.sqrt(sse / np.sum(weights)))
            r2 = float(1.0 - sse / total_ss) if total_ss > 0 else np.nan
            n = len(d)
            k = model_spec["k"]
            if n - k - 1 > 0:
                aicc = float(
                    n * np.log(max(sse / n, 1e-15))
                    + 2 * k
                    + 2 * k * (k + 1) / (n - k - 1)
                )
            else:
                aicc = np.inf

            observation_pred = model_predict(
                model_name, fit["theta"], observation_d
            )
            observation_residual = observation_pred - observation_y
            observation_sse = float(
                np.sum(observation_residual * observation_residual)
            )
            observation_rmse = float(
                np.sqrt(observation_sse / len(observation_y))
            )
            n_obs = len(observation_y)
            if n_obs - k - 1 > 0:
                observation_aicc = float(
                    n_obs * np.log(max(observation_sse / n_obs, 1e-15))
                    + 2 * k
                    + 2 * k * (k + 1) / (n_obs - k - 1)
                )
            else:
                observation_aicc = np.inf

            loo_errors = []
            loo_weights = []
            for hold_idx in range(n):
                train_mask = np.arange(n) != hold_idx
                loo_fit = fit_model(
                    model_name,
                    d[train_mask],
                    y[train_mask],
                    weights=weights[train_mask],
                    start_values=fit["theta"],
                    n_random_starts=5,
                    seed=9100 + hold_idx + int(sum(map(ord, call_type + model_name))),
                )
                pred_hold = float(
                    model_predict(model_name, loo_fit["theta"], d[hold_idx : hold_idx + 1])[0]
                )
                loo_errors.append((pred_hold - y[hold_idx]) ** 2)
                loo_weights.append(weights[hold_idx])
            loo_rmse = float(
                np.sqrt(
                    np.sum(np.asarray(loo_weights) * np.asarray(loo_errors))
                    / np.sum(loo_weights)
                )
            )

            grid = np.linspace(4.0, 256.0, 25201)
            grid_pred = model_predict(model_name, fit["theta"], grid)
            monotonic_violation = float(max(0.0, np.max(np.diff(grid_pred))))
            boundary_ok = bool(
                np.all(grid_pred >= -1e-8) and np.all(grid_pred <= 1.0 + 1e-8)
            )

            row = {
                "call_type": call_type,
                "model": model_name,
                "model_label": model_spec["label"],
                "n_parameters": k,
                "sse": sse,
                "rmse": rmse,
                "r2": r2,
                "aicc": aicc,
                "observation_aicc": observation_aicc,
                "observation_rmse": observation_rmse,
                "loo_rmse": loo_rmse,
                "monotonic_violation": monotonic_violation,
                "boundary_ok": boundary_ok,
                "parameters_json": json.dumps(
                    parameter_dict(model_name, fit["theta"]),
                    ensure_ascii=False,
                    sort_keys=True,
                ),
            }
            rows.append(row)
            grouped_fits[(call_type, model_name)] = fit

    comparison = pd.DataFrame(rows)
    comparison["aicc_rank_within_type"] = comparison.groupby("call_type")[
        "aicc"
    ].rank(method="min")
    return comparison, grouped_fits


def threshold_distance(theta, model_name, threshold):
    grid = np.linspace(4.0, 256.0, 50401)
    pred = model_predict(model_name, theta, grid)
    if pred[0] < threshold:
        return np.nan, True
    valid = grid[pred >= threshold]
    if valid.size == 0:
        return np.nan, True
    distance = float(valid[-1])
    right_censored = bool(distance >= 256.0 - 1e-8)
    return distance, right_censored


def bootstrap_selected(composite, selected_model_by_type, main_theta_by_type):
    rows = []
    rep_distances = []
    for call_type in CALL_FILES:
        model_name = selected_model_by_type[call_type]
        base_theta = main_theta_by_type[call_type]
        subset = composite[composite["call_type"] == call_type]
        for rep_id in range(300):
            rep = (
                subset[subset["rep_id"] == rep_id]
                .set_index("distance_m")
                .reindex(DISTANCES)
            )
            valid = rep["fidelity"].notna().to_numpy()
            if valid.sum() < 5:
                continue
            d = DISTANCES[valid]
            y = rep["fidelity"].to_numpy(dtype=float)[valid]
            try:
                fit = fit_model(
                    model_name,
                    d,
                    y,
                    start_values=base_theta,
                    n_random_starts=5,
                    seed=43000 + rep_id + int(sum(map(ord, call_type))),
                )
            except Exception:
                continue
            pred_grid = model_predict(model_name, fit["theta"], DISTANCES)
            finite_ok = np.all(np.isfinite(pred_grid))
            monotonic_ok = np.all(np.diff(pred_grid) <= 1e-6)
            rmse = float(np.sqrt(np.mean((fit["predict"] - y) ** 2)))
            if finite_ok and monotonic_ok and rmse < 0.20:
                for threshold in THRESHOLDS:
                    distance, censored = threshold_distance(
                        fit["theta"], model_name, threshold
                    )
                    rep_distances.append(
                        {
                            "call_type": call_type,
                            "rep_id": rep_id,
                            "threshold": threshold,
                            "distance_m": distance,
                            "right_censored": censored,
                            "fit_rmse": rmse,
                        }
                    )
    return pd.DataFrame(rep_distances)


def make_distance_table(selected_model_by_type, main_theta_by_type, replicate_distances):
    main_rows = []
    for call_type in CALL_FILES:
        model_name = selected_model_by_type[call_type]
        theta = main_theta_by_type[call_type]
        for threshold in THRESHOLDS:
            distance, censored = threshold_distance(theta, model_name, threshold)
            replicate_subset = replicate_distances[
                (replicate_distances["call_type"] == call_type)
                & (replicate_distances["threshold"] == threshold)
            ]
            valid_replicates = replicate_subset[
                replicate_subset["distance_m"].notna()
            ]
            draws = valid_replicates["distance_m"]
            upper_censor_count = int(
                valid_replicates["right_censored"].sum()
            )
            main_rows.append(
                {
                    "call_type": call_type,
                    "model": model_name,
                    "threshold": threshold,
                    "distance_m": distance,
                    "ci_low": float(draws.quantile(0.025)) if len(draws) else np.nan,
                    "ci_high": float(draws.quantile(0.975)) if len(draws) else np.nan,
                    "n_bootstrap_fits": int(len(draws)),
                    "n_upper_censored": upper_censor_count,
                    "ci_high_censored": bool(
                        upper_censor_count > 0
                        and np.isclose(draws.quantile(0.975), 256.0)
                    ),
                    "right_censored": censored,
                }
            )
    return pd.DataFrame(main_rows)


def make_rank_table(replicate_distances):
    rows = []
    for threshold in THRESHOLDS:
        data = replicate_distances[
            (replicate_distances["threshold"] == threshold)
            & replicate_distances["distance_m"].notna()
        ]
        for left, right in (("tv", "mod"), ("tv", "flat"), ("mod", "flat")):
            left_values = data[data["call_type"] == left]["distance_m"].to_numpy()
            right_values = data[data["call_type"] == right]["distance_m"].to_numpy()
            if not len(left_values) or not len(right_values):
                continue
            differences = (
                left_values[:, None] - right_values[None, :]
            ).ravel()
            rows.append(
                {
                    "threshold": threshold,
                    "comparison": f"{left}-{right}",
                    "median_difference_m": float(np.median(differences)),
                    "ci_low_m": float(np.quantile(differences, 0.025)),
                    "ci_high_m": float(np.quantile(differences, 0.975)),
                    "probability_left_greater": float(np.mean(differences > 0)),
                    "n_left": int(len(left_values)),
                    "n_right": int(len(right_values)),
                }
            )
    return pd.DataFrame(rows)


def main():
    composite = build_composite()
    composite.to_csv(OUT_DIR / "q2_composite.csv", index=False)
    distance_summary = summarize_distances(composite)
    distance_summary.to_csv(OUT_DIR / "q2_distance_summary.csv", index=False)

    comparison, fits = fit_all_models(composite)

    global_rows = []
    for model_name, group in comparison.groupby("model"):
        max_loo_rmse = float(group["loo_rmse"].max())
        global_rows.append(
            {
                "model": model_name,
                "model_label": MODELS[model_name]["label"],
                "n_parameters": MODELS[model_name]["k"],
                "sum_aicc": float(group["aicc"].sum()),
                "sum_observation_aicc": float(
                    group["observation_aicc"].sum()
                ),
                "mean_aicc_rank": float(group["aicc_rank_within_type"].mean()),
                "mean_r2": float(group["r2"].mean()),
                "min_r2": float(group["r2"].min()),
                "mean_loo_rmse": float(group["loo_rmse"].mean()),
                "max_loo_rmse": max_loo_rmse,
                "mean_observation_rmse": float(
                    group["observation_rmse"].mean()
                ),
                "max_monotonic_violation": float(
                    group["monotonic_violation"].max()
                ),
                "all_boundaries_ok": bool(group["boundary_ok"].all()),
            }
        )
    global_summary = pd.DataFrame(global_rows)
    global_summary["global_rank"] = global_summary["sum_aicc"].rank(
        method="min"
    )
    global_summary = global_summary.sort_values(
        ["mean_loo_rmse", "sum_observation_aicc", "sum_aicc"]
    ).reset_index(drop=True)

    eligible = global_summary[
        global_summary["all_boundaries_ok"]
        & (global_summary["max_monotonic_violation"] <= 1e-5)
        & (global_summary["min_r2"] >= 0.94)
        & (global_summary["max_loo_rmse"] <= 0.10)
    ]
    if eligible.empty:
        eligible = global_summary[
            global_summary["all_boundaries_ok"]
            & (global_summary["max_monotonic_violation"] <= 1e-5)
        ]
    best_loo = float(eligible["mean_loo_rmse"].min())
    finalists = eligible[
        eligible["mean_loo_rmse"] <= best_loo + 0.005
    ].sort_values(["sum_observation_aicc", "sum_aicc"])
    selected_model = str(finalists.iloc[0]["model"])
    global_summary["global_rank"] = global_summary["mean_loo_rmse"].rank(
        method="min"
    )

    comparison["selected_global_model"] = comparison["model"] == selected_model
    comparison = comparison.sort_values(["call_type", "aicc"])
    comparison.to_csv(OUT_DIR / "q2_model_comparison.csv", index=False)
    global_summary.to_csv(OUT_DIR / "q2_model_global_summary.csv", index=False)

    all_model_distance_rows = []
    for (call_type, model_name), fit in fits.items():
        for threshold in THRESHOLDS:
            distance, censored = threshold_distance(
                fit["theta"], model_name, threshold
            )
            all_model_distance_rows.append(
                {
                    "call_type": call_type,
                    "model": model_name,
                    "threshold": threshold,
                    "distance_m": distance,
                    "right_censored": censored,
                }
            )
    pd.DataFrame(all_model_distance_rows).to_csv(
        OUT_DIR / "q2_all_model_distances.csv", index=False
    )

    main_theta_by_type = {}
    selected_rows = []
    for call_type in CALL_FILES:
        fit = fits[(call_type, selected_model)]
        main_theta_by_type[call_type] = fit["theta"]
        for distance, pred in zip(DISTANCES, fit["predict"]):
            selected_rows.append(
                {
                    "call_type": call_type,
                    "model": selected_model,
                    "distance_m": distance,
                    "fitted_fidelity": float(pred),
                }
            )
    pd.DataFrame(selected_rows).to_csv(
        OUT_DIR / "q2_selected_curve.csv", index=False
    )

    selected_param_rows = []
    for call_type in CALL_FILES:
        selected_param_rows.append(
            {
                "call_type": call_type,
                "model": selected_model,
                "parameters_json": json.dumps(
                    parameter_dict(selected_model, main_theta_by_type[call_type]),
                    ensure_ascii=False,
                    sort_keys=True,
                ),
            }
        )
    pd.DataFrame(selected_param_rows).to_csv(
        OUT_DIR / "q2_selected_parameters.csv", index=False
    )

    selected_model_by_type = {call_type: selected_model for call_type in CALL_FILES}
    replicate_distances = bootstrap_selected(
        composite, selected_model_by_type, main_theta_by_type
    )
    replicate_distances.to_csv(
        OUT_DIR / "q2_bootstrap_distances.csv", index=False
    )
    distance_table = make_distance_table(
        selected_model_by_type, main_theta_by_type, replicate_distances
    )
    distance_table.to_csv(OUT_DIR / "q2_distance_table.csv", index=False)
    rank_table = make_rank_table(replicate_distances)
    rank_table.to_csv(OUT_DIR / "q2_ranking.csv", index=False)

    best_by_type = (
        comparison.sort_values(["call_type", "aicc"])
        .groupby("call_type", as_index=False)
        .first()
    )
    notes = [
        "# Q2 model comparison",
        "",
        f"Global selected model: {selected_model}",
        "",
        "## Global model ranking",
        "",
        global_summary[
            [
                "global_rank",
                "model",
                "n_parameters",
                "sum_aicc",
                "sum_observation_aicc",
                "mean_aicc_rank",
                "mean_r2",
                "min_r2",
                "mean_loo_rmse",
                "max_loo_rmse",
                "mean_observation_rmse",
                "max_monotonic_violation",
                "all_boundaries_ok",
            ]
        ].to_string(index=False),
        "",
        "## Best AICc model within each call type",
        "",
        best_by_type[
            ["call_type", "model", "aicc", "r2", "loo_rmse"]
        ].to_string(index=False),
        "",
        "## Selected-model distance estimates",
        "",
        distance_table.to_string(index=False),
        "",
        "## Pairwise ranking",
        "",
        rank_table.to_string(index=False),
        "",
        "The comparison uses equal-weight Fisher-z composite fidelity.",
        "Distance models are fitted to seven distance-level means with weights",
        "proportional to the number of valid replicate observations.",
        "AICc and leave-one-distance-out RMSE are selection diagnostics, not",
        "formal significance tests for correlated bootstrap observations.",
        "The final selection requires minimum R2 >= 0.94 and maximum",
        "leave-one-distance-out RMSE <= 0.10. Among models within 0.005",
        "of the best mean LOO RMSE, observation-level AICc breaks the tie.",
    ]
    (OUT_DIR / "q2_analysis_notes.md").write_text(
        "\n".join(notes), encoding="utf-8"
    )

    print(json.dumps(
        {
            "selected_model": selected_model,
            "global_summary": global_summary.to_dict(orient="records"),
            "distance_table": distance_table.to_dict(orient="records"),
            "rank_table": rank_table.to_dict(orient="records"),
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
