from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas


BASE = Path(__file__).with_name("q2_analysis")
FIG = BASE / "figures"
PNG = BASE / "docx_figures"
DATA_DIR = Path(
    r"E:\数模\2026 APMCM Problems B&C&D\2026 APMCM Problems B&C&D"
    r"\2026 APMCM Problems\2026 APMCM Problem C\date"
)
PLAYBACK_FILE = DATA_DIR / "Data02_AfricanPenguins_playbacks_data.csv"

CALL_ORDER = ["flat", "mod", "tv"]
CALL_LABEL = {
    "flat": "Flat",
    "mod": "Modulated",
    "tv": "Two-voice",
}
CONTEXT_ORDER = ["commuting", "searching", "after"]
CONTEXT_LABEL = {
    "commuting": "Commuting",
    "searching": "Searching",
    "after": "After feeding",
}
BEHAVIOR_ORDER = ["vocal", "head_up", "approach"]
BEHAVIOR_LABEL = {
    "vocal": "Vocal response",
    "head_up": "Heads-up",
    "approach": "Approach",
}
BEHAVIOR_COL = {
    "vocal": "VocalYesNo",
    "head_up": "HeadsUpYesNo",
    "approach": "ApproachYesNo",
}
COLORS = {
    "flat": HexColor("#1F77B4"),
    "mod": HexColor("#D97706"),
    "tv": HexColor("#16856B"),
    "vocal": HexColor("#2563EB"),
    "head_up": HexColor("#D97706"),
    "approach": HexColor("#DC2626"),
    "ink": HexColor("#111827"),
    "muted": HexColor("#6B7280"),
    "grid": HexColor("#E5E7EB"),
    "band": HexColor("#DBEAFE"),
}
RIDGE = 1.0e-5
BOOTSTRAP_DRAWS = 500
RANDOM_SEED = 20261129
RELATIVE_CRITERIA = [0.30, 0.50, 0.70]
GROUP_QUANTILES = (0.25, 0.50, 0.75)
PRIMARY_CANDIDATE = "F_group"


def sigmoid(value):
    value = np.clip(value, -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-value))


def normalize_text(value) -> str:
    return " ".join(str(value).split()).strip()


def read_logistic_parameters() -> pd.DataFrame:
    frame = pd.read_csv(BASE / "q2_selected_parameters.csv")
    frame["params"] = frame["parameters_json"].map(json.loads)
    return frame


def fidelity_from_parameters(params: dict, distance):
    distance = np.asarray(distance, dtype=float)
    low = float(params["L"])
    upper = float(params["U"])
    d50 = float(params["d50"])
    slope = float(params["k"])
    return low + (upper - low) / (
        1.0 + np.exp(np.clip(slope * (distance - d50), -50.0, 50.0))
    )


def distance_from_fidelity(params: dict, fidelity: float) -> float:
    low = float(params["L"])
    upper = float(params["U"])
    d50 = float(params["d50"])
    slope = float(params["k"])
    if not (low < fidelity < upper):
        return float("nan")
    ratio = (upper - fidelity) / (fidelity - low)
    if ratio <= 0.0:
        return float("nan")
    return d50 + np.log(ratio) / slope


def fit_logistic(design: np.ndarray, response: np.ndarray):
    design = np.asarray(design, dtype=float)
    response = np.asarray(response, dtype=float)
    beta = np.zeros(design.shape[1], dtype=float)
    penalty = RIDGE * np.eye(design.shape[1])
    penalty[0, 0] = 0.0
    converged = False
    iterations = 0
    information = None

    for iterations in range(1, 201):
        probability = sigmoid(design @ beta)
        weight = np.maximum(probability * (1.0 - probability), 1.0e-9)
        information = (
            design.T @ (weight[:, None] * design)
            + penalty
            + 1.0e-12 * np.eye(design.shape[1])
        )
        gradient = design.T @ (response - probability) - penalty @ beta
        try:
            step = np.linalg.solve(information, gradient)
        except np.linalg.LinAlgError:
            step = np.linalg.pinv(information) @ gradient
        beta = beta + step
        if float(np.max(np.abs(step))) < 1.0e-9:
            converged = True
            break

    probability = sigmoid(design @ beta)
    return {
        "beta": beta,
        "probability": probability,
        "information": information,
        "converged": converged,
        "iterations": iterations,
    }


def log_likelihood(response, probability) -> float:
    response = np.asarray(response, dtype=float)
    probability = np.clip(np.asarray(probability, dtype=float), 1.0e-12, 1 - 1.0e-12)
    return float(
        np.sum(
            response * np.log(probability)
            + (1.0 - response) * np.log(1.0 - probability)
        )
    )


def auc_score(response, probability) -> float:
    response = np.asarray(response, dtype=int)
    probability = np.asarray(probability, dtype=float)
    positives = probability[response == 1]
    negatives = probability[response == 0]
    if positives.size == 0 or negatives.size == 0:
        return float("nan")
    comparisons = positives[:, None] - negatives[None, :]
    return float(np.mean((comparisons > 0) + 0.5 * (comparisons == 0)))


def build_behavior_trials(parameters: pd.DataFrame) -> pd.DataFrame:
    frame = pd.read_csv(PLAYBACK_FILE)
    frame = frame.copy().reset_index(drop=True)
    parameter_map = parameters.set_index("call_type")["params"].to_dict()
    frame["fidelity"] = [
        (
            float(fidelity_from_parameters(parameter_map[call_type], distance))
            if treatment == "call"
            else 0.0
        )
        for call_type, distance, treatment in zip(
            frame["CallType"], frame["Distance"], frame["Type"]
        )
    ]
    frame["log_group"] = np.log1p(frame["Npenguins"].astype(float))
    frame["log_group_z"] = (
        frame["log_group"] - frame["log_group"].mean()
    ) / frame["log_group"].std(ddof=0)
    return frame


CANDIDATES = {
    "F": {
        "label": "Fidelity only",
        "context": False,
        "call_type": False,
        "group": False,
        "interaction": False,
    },
    "F_context": {
        "label": "Fidelity + context",
        "context": True,
        "call_type": False,
        "group": False,
        "interaction": False,
    },
    "F_group": {
        "label": "Fidelity + group size",
        "context": False,
        "call_type": False,
        "group": True,
        "interaction": False,
    },
    "F_context_group": {
        "label": "Fidelity + context + group size",
        "context": True,
        "call_type": False,
        "group": True,
        "interaction": False,
    },
    "F_context_group_type": {
        "label": "Fidelity + context + group size + call type",
        "context": True,
        "call_type": True,
        "group": True,
        "interaction": False,
    },
    "F_full": {
        "label": "Fidelity + context x call type + group size",
        "context": True,
        "call_type": True,
        "group": True,
        "interaction": True,
    },
}


def behavior_design(frame: pd.DataFrame, candidate: str):
    spec = CANDIDATES[candidate]
    columns = [np.ones(len(frame), dtype=float), frame["fidelity"].to_numpy(float)]
    names = ["intercept", "fidelity"]
    if spec["context"]:
        for context in ("searching", "after"):
            columns.append((frame["Context"] == context).to_numpy(float))
            names.append(f"context_{context}")
    if spec["call_type"]:
        for call_type in ("mod", "tv"):
            columns.append((frame["CallType"] == call_type).to_numpy(float))
            names.append(f"call_type_{call_type}")
    if spec["group"]:
        columns.append(frame["log_group_z"].to_numpy(float))
        names.append("group_log_z")
    if spec["interaction"]:
        for call_type in ("mod", "tv"):
            for context in ("searching", "after"):
                columns.append(
                    (
                        (frame["CallType"] == call_type)
                        & (frame["Context"] == context)
                    ).to_numpy(float)
                )
                names.append(f"call_type_{call_type}_x_context_{context}")
    return np.column_stack(columns), names


def group_cross_validation(frame, response, candidate):
    design, _ = behavior_design(frame, candidate)
    predictions = np.full(len(frame), np.nan, dtype=float)
    for experiment in frame["expID"].drop_duplicates():
        test_mask = frame["expID"].eq(experiment).to_numpy()
        train_mask = ~test_mask
        fit = fit_logistic(design[train_mask], response[train_mask])
        predictions[test_mask] = sigmoid(design[test_mask] @ fit["beta"])
    probability = np.clip(predictions, 1.0e-12, 1.0 - 1.0e-12)
    log_loss = -float(
        np.mean(
            response * np.log(probability)
            + (1.0 - response) * np.log(1.0 - probability)
        )
    )
    brier = float(np.mean((response - predictions) ** 2))
    return {
        "grouped_cv_log_loss": log_loss,
        "grouped_cv_brier": brier,
        "grouped_cv_auc": auc_score(response, predictions),
    }


def cluster_robust_covariance(frame, design, response, probability, beta):
    weight = np.maximum(probability * (1.0 - probability), 1.0e-9)
    penalty = RIDGE * np.eye(design.shape[1])
    penalty[0, 0] = 0.0
    bread = np.linalg.pinv(design.T @ (weight[:, None] * design) + penalty)
    score = design * (response - probability)[:, None]
    scores = []
    for _, index in frame.groupby("expID").groups.items():
        scores.append(score[np.asarray(list(index), dtype=int)].sum(axis=0))
    scores = np.asarray(scores)
    group_count, parameter_count = scores.shape
    meat = scores.T @ scores
    correction = group_count / max(group_count - 1, 1)
    correction *= (len(frame) - 1) / max(len(frame) - parameter_count, 1)
    return correction * bread @ meat @ bread


def behavior_model_comparison(frame: pd.DataFrame):
    rows = []
    fitted = {}
    for behavior in BEHAVIOR_ORDER:
        response = frame[BEHAVIOR_COL[behavior]].to_numpy(float)
        for candidate, spec in CANDIDATES.items():
            design, names = behavior_design(frame, candidate)
            fit = fit_logistic(design, response)
            probability = fit["probability"]
            parameter_count = design.shape[1]
            ll = log_likelihood(response, probability)
            cv = group_cross_validation(frame, response, candidate)
            rows.append(
                {
                    "behavior": behavior,
                    "candidate": candidate,
                    "label": spec["label"],
                    "n_observations": int(len(frame)),
                    "n_experiment_clusters": int(frame["expID"].nunique()),
                    "n_parameters": int(parameter_count),
                    "log_likelihood": ll,
                    "aic": 2 * parameter_count - 2 * ll,
                    "bic": np.log(len(frame)) * parameter_count - 2 * ll,
                    "converged": fit["converged"],
                    "fidelity_coefficient": float(fit["beta"][1]),
                    **cv,
                }
            )
            fitted[(behavior, candidate)] = {
                "fit": fit,
                "design": design,
                "names": names,
            }
    comparison = pd.DataFrame(rows)
    comparison["bic_rank"] = comparison.groupby("behavior")["bic"].rank(method="min")
    return comparison, fitted


def primary_parameter_table(frame, fitted):
    rows = []
    for behavior in BEHAVIOR_ORDER:
        response = frame[BEHAVIOR_COL[behavior]].to_numpy(float)
        model = fitted[(behavior, PRIMARY_CANDIDATE)]
        fit = model["fit"]
        names = model["names"]
        covariance = cluster_robust_covariance(
            frame,
            model["design"],
            response,
            fit["probability"],
            fit["beta"],
        )
        standard_errors = np.sqrt(np.maximum(np.diag(covariance), 0.0))
        for index, name in enumerate(names):
            estimate = float(fit["beta"][index])
            standard_error = float(standard_errors[index])
            rows.append(
                {
                    "behavior": behavior,
                    "term": name,
                    "estimate": estimate,
                    "cluster_robust_se": standard_error,
                    "ci_low": estimate - 1.96 * standard_error,
                    "ci_high": estimate + 1.96 * standard_error,
                    "odds_ratio": float(np.exp(np.clip(estimate, -40.0, 40.0))),
                }
            )
    return pd.DataFrame(rows)


def scenario_group_size(frame: pd.DataFrame) -> dict[str, int]:
    quantiles = frame["Npenguins"].quantile(GROUP_QUANTILES)
    return {
        "q25": int(round(float(quantiles.loc[0.25]))),
        "median": int(round(float(quantiles.loc[0.50]))),
        "q75": int(round(float(quantiles.loc[0.75]))),
    }


def predict_behavior_for_rows(fit_beta, names, frame):
    design, _ = behavior_design(frame, PRIMARY_CANDIDATE)
    return sigmoid(design @ fit_beta)


def make_behavior_curve_table(frame, fitted, parameters):
    group_sizes = scenario_group_size(frame)
    group_mean = float(frame["log_group"].mean())
    group_sd = float(frame["log_group"].std(ddof=0))
    parameter_map = parameters.set_index("call_type")["params"].to_dict()
    distances = np.arange(5.0, 201.0, 1.0)
    rows = []
    for group_label, group_size in group_sizes.items():
        for call_type in CALL_ORDER:
            scenario = pd.DataFrame(
                {
                    "CallType": [call_type] * len(distances),
                    "Context": ["pooled"] * len(distances),
                    "Distance": distances,
                    "Npenguins": [group_size] * len(distances),
                }
            )
            scenario["fidelity"] = fidelity_from_parameters(
                parameter_map[call_type], distances
            )
            scenario["log_group"] = np.log1p(scenario["Npenguins"].astype(float))
            scenario["log_group_z"] = (scenario["log_group"] - group_mean) / group_sd
            for behavior in BEHAVIOR_ORDER:
                fit = fitted[(behavior, PRIMARY_CANDIDATE)]["fit"]
                scenario[f"p_{behavior}"] = predict_behavior_for_rows(
                    fit["beta"], fitted[(behavior, PRIMARY_CANDIDATE)]["names"], scenario
                )
            scenario["context"] = "pooled"
            scenario["group_scenario"] = group_label
            scenario["group_size"] = group_size
            scenario["call_type"] = call_type
            rows.append(scenario)
    combined = pd.concat(rows, ignore_index=True)
    return combined[
        [
            "call_type",
            "context",
            "group_scenario",
            "group_size",
            "Distance",
            "fidelity",
            "p_vocal",
            "p_head_up",
            "p_approach",
        ]
    ].rename(columns={"Distance": "distance_m"})


def infer_fidelity_at_probability(
    beta,
    names,
    group_log_z,
    target_probability,
):
    index = {name: i for i, name in enumerate(names)}
    beta_fidelity = float(beta[index["fidelity"]])
    if beta_fidelity <= 0.0:
        return float("nan"), "nonpositive_fidelity_relation"
    eta_without_fidelity = float(beta[index["intercept"]])
    if "group_log_z" in index:
        eta_without_fidelity += float(beta[index["group_log_z"]]) * group_log_z
    target_logit = np.log(target_probability / (1.0 - target_probability))
    fidelity_threshold = (target_logit - eta_without_fidelity) / beta_fidelity
    return float(fidelity_threshold), "estimated"


def make_joint_threshold_table(frame, fitted, parameters):
    group_sizes = scenario_group_size(frame)
    group_mean = float(frame["log_group"].mean())
    group_sd = float(frame["log_group"].std(ddof=0))
    parameter_map = parameters.set_index("call_type")["params"].to_dict()
    rows = []
    for behavior in BEHAVIOR_ORDER:
        fit = fitted[(behavior, PRIMARY_CANDIDATE)]["fit"]
        names = fitted[(behavior, PRIMARY_CANDIDATE)]["names"]
        for group_label, group_size in group_sizes.items():
            group_z = (np.log1p(group_size) - group_mean) / group_sd
            for call_type in CALL_ORDER:
                params = parameter_map[call_type]
                near_fidelity = float(fidelity_from_parameters(params, 5.0))
                near_design, _ = behavior_design(
                    pd.DataFrame(
                        {
                            "CallType": [call_type],
                            "Context": ["pooled"],
                            "Distance": [5.0],
                            "Npenguins": [group_size],
                            "fidelity": [near_fidelity],
                            "log_group": [np.log1p(group_size)],
                            "log_group_z": [group_z],
                        }
                    ),
                    PRIMARY_CANDIDATE,
                )
                near_p = float(sigmoid(near_design[0] @ fit["beta"]))
                for criterion in RELATIVE_CRITERIA:
                    target_p = criterion * near_p
                    fidelity_threshold, status = infer_fidelity_at_probability(
                        fit["beta"],
                        names,
                        group_z,
                        target_p,
                    )
                    distance = distance_from_fidelity(params, fidelity_threshold)
                    if not np.isfinite(fidelity_threshold):
                        distance = float("nan")
                    elif fidelity_threshold > 1.0:
                        status = "fidelity_threshold_above_one"
                        distance = float("nan")
                    elif fidelity_threshold < 0.0:
                        status = "fidelity_threshold_below_zero"
                        distance = float("nan")
                    elif not np.isfinite(distance) or distance > 200.0:
                        status = "outside_behavior_distance_range"
                        distance = (
                            float("nan") if not np.isfinite(distance) else distance
                        )
                    rows.append(
                        {
                            "behavior": behavior,
                            "call_type": call_type,
                            "context": "pooled",
                            "group_scenario": group_label,
                            "group_size": group_size,
                            "relative_response_criterion": criterion,
                            "near_fidelity": near_fidelity,
                            "near_behavior_probability": near_p,
                            "target_behavior_probability": target_p,
                            "fidelity_threshold": fidelity_threshold,
                            "distance_m": distance,
                            "status": status,
                        }
                    )
    return pd.DataFrame(rows)


def bootstrap_joint_thresholds(frame, fitted, parameters):
    rng = np.random.default_rng(RANDOM_SEED)
    group_sizes = scenario_group_size(frame)
    group_mean = float(frame["log_group"].mean())
    group_sd = float(frame["log_group"].std(ddof=0))
    parameter_map = parameters.set_index("call_type")["params"].to_dict()
    experiments = frame["expID"].drop_duplicates().to_numpy()
    indices_by_experiment = {
        experiment: frame.index[frame["expID"] == experiment].to_numpy()
        for experiment in experiments
    }
    rows = []

    for draw_id in range(BOOTSTRAP_DRAWS):
        sampled_experiments = rng.choice(
            experiments, size=len(experiments), replace=True
        )
        sampled_index = np.concatenate(
            [
                indices_by_experiment[experiment]
                for experiment in sampled_experiments
            ]
        )
        sample = frame.loc[sampled_index].copy()

        for behavior in BEHAVIOR_ORDER:
            response = sample[BEHAVIOR_COL[behavior]].to_numpy(float)
            design, names = behavior_design(sample, PRIMARY_CANDIDATE)
            fit = fit_logistic(design, response)
            if not fit["converged"]:
                continue
            for group_label, group_size in group_sizes.items():
                group_z = (np.log1p(group_size) - group_mean) / group_sd
                for call_type in CALL_ORDER:
                    params = parameter_map[call_type]
                    near_fidelity = float(fidelity_from_parameters(params, 5.0))
                    near_design, _ = behavior_design(
                        pd.DataFrame(
                            {
                                "CallType": [call_type],
                                "Context": ["pooled"],
                                "Distance": [5.0],
                                "Npenguins": [group_size],
                                "fidelity": [near_fidelity],
                                "log_group": [np.log1p(group_size)],
                                "log_group_z": [group_z],
                            }
                        ),
                        PRIMARY_CANDIDATE,
                    )
                    near_p = float(sigmoid(near_design[0] @ fit["beta"]))
                    for criterion in RELATIVE_CRITERIA:
                        target_p = criterion * near_p
                        fidelity_threshold, status = infer_fidelity_at_probability(
                            fit["beta"],
                            names,
                            group_z,
                            target_p,
                        )
                        distance = distance_from_fidelity(params, fidelity_threshold)
                        if status == "estimated" and not (
                            0.0 < fidelity_threshold <= 1.0
                        ):
                            status = "fidelity_threshold_out_of_domain"
                        if status == "estimated" and (
                            not np.isfinite(distance)
                            or distance < 5.0
                            or distance > 200.0
                        ):
                            status = "outside_behavior_distance_range"
                        rows.append(
                            {
                                "draw_id": draw_id,
                                "behavior": behavior,
                                "call_type": call_type,
                                "context": "pooled",
                                "group_scenario": group_label,
                                "group_size": group_size,
                                "relative_response_criterion": criterion,
                                "fidelity_threshold": fidelity_threshold,
                                "distance_m": (
                                    distance if status == "estimated" else np.nan
                                ),
                                "status": status,
                            }
                        )
    return pd.DataFrame(rows)


def make_bootstrap_summary(bootstrap, primary):
    rows = []
    for row in primary.itertuples():
        subset = bootstrap[
            bootstrap["behavior"].eq(row.behavior)
            & bootstrap["call_type"].eq(row.call_type)
            & bootstrap["context"].eq(row.context)
            & bootstrap["group_scenario"].eq(row.group_scenario)
            & bootstrap["relative_response_criterion"].eq(
                row.relative_response_criterion
            )
        ]
        valid = subset[subset["status"].eq("estimated")]["distance_m"].dropna()
        valid_for_interval = valid if row.status == "estimated" else valid.iloc[0:0]
        rows.append(
            {
                "behavior": row.behavior,
                "call_type": row.call_type,
                "context": row.context,
                "group_scenario": row.group_scenario,
                "group_size": row.group_size,
                "relative_response_criterion": row.relative_response_criterion,
                "fidelity_threshold": row.fidelity_threshold,
                "distance_m": row.distance_m,
                "status": row.status,
                "ci_low": (
                    float(valid_for_interval.quantile(0.025))
                    if len(valid_for_interval)
                    else np.nan
                ),
                "ci_high": (
                    float(valid_for_interval.quantile(0.975))
                    if len(valid_for_interval)
                    else np.nan
                ),
                "n_bootstrap_valid": int(len(valid)),
                "valid_fraction": float(len(valid) / len(subset)) if len(subset) else 0.0,
            }
        )
    return pd.DataFrame(rows)


def draw_axes(c, left, bottom, width, height):
    c.setStrokeColor(COLORS["ink"])
    c.setLineWidth(0.8)
    c.line(left, bottom, left, bottom + height)
    c.line(left, bottom, left + width, bottom)


def draw_hline(c, left, right, y, dash=(3, 3)):
    c.setStrokeColor(COLORS["grid"])
    c.setLineWidth(0.6)
    c.setDash(*dash)
    c.line(left, y, right, y)
    c.setDash()


def draw_vline(c, x, bottom, top, dash=(3, 3)):
    c.setStrokeColor(COLORS["grid"])
    c.setLineWidth(0.6)
    c.setDash(*dash)
    c.line(x, bottom, x, top)
    c.setDash()


def draw_broken_polyline(c, x_values, y_values, color, line_width=1.8, dash=None):
    c.setStrokeColor(color)
    c.setLineWidth(line_width)
    if dash:
        c.setDash(*dash)
    path = c.beginPath()
    started = False
    for x, y in zip(x_values, y_values):
        if not np.isfinite(x) or not np.isfinite(y):
            started = False
            continue
        if not started:
            path.moveTo(float(x), float(y))
            started = True
        else:
            path.lineTo(float(x), float(y))
    c.drawPath(path)
    if dash:
        c.setDash()


def map_linear(value, source_low, source_high, target_low, target_high):
    return target_low + (value - source_low) / (source_high - source_low) * (
        target_high - target_low
    )


def map_log_distance(distance, left, width):
    return left + np.log(distance / 4.0) / np.log(256.0 / 4.0) * width


def make_figure_f10(frame, fitted):
    path = FIG / "F10_behavior_fidelity_relationship.pdf"
    page_w, page_h = 10.2 * inch, 6.5 * inch
    c = canvas.Canvas(str(path), pagesize=(page_w, page_h))
    c.setTitle("F10 Behavior response as a function of acoustic fidelity")
    c.setFont("Helvetica-Bold", 12)
    c.drawString(0.55 * inch, page_h - 0.30 * inch, "Behavioral consistency of acoustic fidelity")

    top = page_h - 0.95 * inch
    bottom = 0.80 * inch
    panel_gap = 0.26 * inch
    panel_width = (page_w - 1.10 * inch - 2 * panel_gap) / 3.0
    panel_height = top - bottom
    group_scenarios = [
        ("q25", COLORS["muted"], (4, 3)),
        ("median", COLORS["vocal"], None),
        ("q75", COLORS["approach"], (2, 2)),
    ]
    group_sizes = scenario_group_size(frame)
    group_mean = float(frame["log_group"].mean())
    group_sd = float(frame["log_group"].std(ddof=0))
    grid_fidelity = np.linspace(0.0, 1.0, 260)

    for panel_index, behavior in enumerate(BEHAVIOR_ORDER):
        left = 0.55 * inch + panel_index * (panel_width + panel_gap)
        draw_axes(c, left, bottom, panel_width, panel_height)
        for tick in (0.0, 0.25, 0.5, 0.75, 1.0):
            y = map_linear(tick, 0, 1, bottom, top)
            draw_hline(c, left, left + panel_width, y)
            c.setFillColor(COLORS["ink"])
            c.setFont("Helvetica", 7)
            c.drawRightString(left - 5, y - 2, f"{tick:.2f}")
        for tick in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
            x = map_linear(tick, 0.0, 1.0, left, left + panel_width)
            draw_vline(c, x, bottom, top)
            c.setFillColor(COLORS["ink"])
            c.setFont("Helvetica", 7)
            c.drawCentredString(x, bottom - 13, f"{tick:.1f}")

        data = frame
        marker_shapes = {
            "control": "diamond",
            "flat": "circle",
            "mod": "square",
            "tv": "triangle",
        }
        point_colors = {
            "control": COLORS["muted"],
            "flat": COLORS["flat"],
            "mod": COLORS["mod"],
            "tv": COLORS["tv"],
        }
        for call_type in ["control", *CALL_ORDER]:
            subset = data[data["CallType"].eq(call_type)]
            for row in subset.itertuples():
                x = map_linear(row.fidelity, 0.0, 1.0, left, left + panel_width)
                y = map_linear(
                    getattr(row, BEHAVIOR_COL[behavior]), 0, 1, bottom, top
                )
                c.setFillColor(point_colors[call_type])
                c.setFillAlpha(0.35)
                if marker_shapes[call_type] == "circle":
                    c.circle(x, y, 1.7, fill=1, stroke=0)
                elif marker_shapes[call_type] == "square":
                    c.rect(x - 1.5, y - 1.5, 3.0, 3.0, fill=1, stroke=0)
                elif marker_shapes[call_type] == "triangle":
                    marker_path = c.beginPath()
                    marker_path.moveTo(x, y + 2.0)
                    marker_path.lineTo(x - 1.8, y - 1.5)
                    marker_path.lineTo(x + 1.8, y - 1.5)
                    marker_path.close()
                    c.drawPath(marker_path, fill=1, stroke=0)
                else:
                    marker_path = c.beginPath()
                    marker_path.moveTo(x, y + 2.2)
                    marker_path.lineTo(x + 2.2, y)
                    marker_path.lineTo(x, y - 2.2)
                    marker_path.lineTo(x - 2.2, y)
                    marker_path.close()
                    c.drawPath(marker_path, fill=1, stroke=0)
        c.setFillAlpha(1.0)

        fit = fitted[(behavior, PRIMARY_CANDIDATE)]["fit"]
        for group_label, line_color, line_dash in group_scenarios:
            group_size = group_sizes[group_label]
            group_z = (np.log1p(group_size) - group_mean) / group_sd
            scenario = pd.DataFrame(
                {
                    "CallType": ["flat"] * len(grid_fidelity),
                    "Context": ["pooled"] * len(grid_fidelity),
                    "Distance": [50.0] * len(grid_fidelity),
                    "Npenguins": [group_size] * len(grid_fidelity),
                    "fidelity": grid_fidelity,
                    "log_group": [np.log1p(group_size)] * len(grid_fidelity),
                    "log_group_z": [group_z] * len(grid_fidelity),
                }
            )
            probability = predict_behavior_for_rows(
                fit["beta"], fitted[(behavior, PRIMARY_CANDIDATE)]["names"], scenario
            )
            x_values = [
                map_linear(v, 0.0, 1.0, left, left + panel_width)
                for v in grid_fidelity
            ]
            y_values = [
                map_linear(v, 0, 1, bottom, top) for v in probability
            ]
            draw_broken_polyline(
                c,
                x_values,
                y_values,
                line_color,
                line_width=2.1 if group_label == "median" else 1.3,
                dash=line_dash,
            )

        coefficient = float(fit["beta"][1])
        c.setFillColor(COLORS["ink"])
        c.setFont("Helvetica-Bold", 9)
        c.drawString(left, top + 14, BEHAVIOR_LABEL[behavior])
        c.setFont("Helvetica", 7.2)
        status = "positive F association" if coefficient > 0 else "nonpositive F association"
        c.drawString(left, top + 3, f"{status}; betaF={coefficient:+.2f}")

    c.setFillColor(COLORS["ink"])
    c.setFont("Helvetica", 8)
    c.drawCentredString(page_w / 2, 0.28 * inch, "Composite acoustic fidelity F(d)")
    c.saveState()
    c.translate(0.20 * inch, bottom + panel_height / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "Predicted behavior-response probability")
    c.restoreState()
    c.setFont("Helvetica", 7)
    c.drawString(0.55 * inch, 0.50 * inch, "Lines: fitted F + group-size model at group quartiles; solid = median group.")
    c.drawString(0.55 * inch, 0.38 * inch, "Points: paired control and call trials; control is assigned zero acoustic input, F=0.")
    c.save()


def make_figure_f11(curves, parameters, fitted):
    path = FIG / "F11_joint_response_distance.pdf"
    page_w, page_h = 10.2 * inch, 7.7 * inch
    c = canvas.Canvas(str(path), pagesize=(page_w, page_h))
    c.setTitle("F11 Joint acoustic-fidelity and behavioral response curves")
    c.setFont("Helvetica-Bold", 12)
    c.drawString(0.55 * inch, page_h - 0.30 * inch, "Joint distance profiles: acoustic fidelity and behavior")

    left_margin = 0.88 * inch
    right_margin = 0.32 * inch
    top = page_h - 0.82 * inch
    bottom = 0.88 * inch
    col_gap = 0.20 * inch
    row_gap = 0.30 * inch
    panel_width = (page_w - left_margin - right_margin - 2 * col_gap) / 3
    panel_height = (top - bottom - 2 * row_gap) / 3
    primary = curves[
        curves["context"].eq("pooled") & curves["group_scenario"].eq("median")
    ]
    parameter_map = parameters.set_index("call_type")["params"].to_dict()

    for row_index, behavior in enumerate(BEHAVIOR_ORDER):
        row_top = top - row_index * (panel_height + row_gap)
        row_bottom = row_top - panel_height
        for col_index, call_type in enumerate(CALL_ORDER):
            left = left_margin + col_index * (panel_width + col_gap)
            draw_axes(c, left, row_bottom, panel_width, panel_height)
            for tick in (0.0, 0.5, 1.0):
                y = map_linear(tick, 0, 1, row_bottom, row_top)
                draw_hline(c, left, left + panel_width, y)
                c.setFillColor(COLORS["ink"])
                c.setFont("Helvetica", 6.5)
                c.drawRightString(left - 4, y - 2, f"{tick:.1f}")
            for tick in (4, 16, 64, 256):
                x = map_log_distance(tick, left, panel_width)
                draw_vline(c, x, row_bottom, row_top)
                c.setFillColor(COLORS["ink"])
                c.setFont("Helvetica", 6.5)
                c.drawCentredString(x, row_bottom - 11, str(tick))

            panel = primary[primary["call_type"].eq(call_type)]
            distances = panel["distance_m"].to_numpy(float)
            fidelity = panel["fidelity"].to_numpy(float)
            behavior_probability = panel[f"p_{behavior}"].to_numpy(float)
            x_values = [map_log_distance(v, left, panel_width) for v in distances]
            draw_broken_polyline(
                c,
                x_values,
                [map_linear(v, 0, 1, row_bottom, row_top) for v in fidelity],
                COLORS[call_type],
                line_width=2.0,
            )
            draw_broken_polyline(
                c,
                x_values,
                [
                    map_linear(v, 0, 1, row_bottom, row_top)
                    for v in behavior_probability
                ],
                COLORS[behavior],
                line_width=1.8,
                dash=(4, 2),
            )
            end_200 = map_log_distance(200.0, left, panel_width)
            draw_vline(c, end_200, row_bottom, row_top, dash=(2, 3))

            c.setFillColor(COLORS["ink"])
            c.setFont("Helvetica-Bold", 7.5)
            c.drawString(left + 3, row_top - 10, CALL_LABEL[call_type])

        c.saveState()
        c.setFillColor(COLORS["ink"])
        c.setFont("Helvetica-Bold", 8.5)
        c.translate(0.22 * inch, row_bottom + panel_height / 2)
        c.rotate(90)
        c.drawCentredString(0, 0, BEHAVIOR_LABEL[behavior])
        c.restoreState()

    c.setFillColor(COLORS["ink"])
    c.setFont("Helvetica", 8)
    c.drawCentredString(page_w / 2, 0.24 * inch, "Distance (m, logarithmic scale)")
    c.setFont("Helvetica", 7)
    c.drawString(0.55 * inch, 0.52 * inch, "Solid: Q2 acoustic fidelity. Dashed: behavior probability at the median group size.")
    c.drawString(0.55 * inch, 0.40 * inch, "Vertical dotted line: 200 m horizon of the playback data; Q2 fidelity is shown to 256 m.")
    c.save()


def make_figure_f12(summary):
    path = FIG / "F12_behavior_linked_distance.pdf"
    page_w, page_h = 9.4 * inch, 6.3 * inch
    c = canvas.Canvas(str(path), pagesize=(page_w, page_h))
    c.setTitle("F12 Behavior-linked effective distance")
    c.setFont("Helvetica-Bold", 12)
    c.drawString(0.65 * inch, page_h - 0.34 * inch, "Behavior-linked effective distance at retained behavioral potential")

    primary = summary[
        summary["context"].eq("pooled")
        & summary["group_scenario"].eq("median")
        & np.isclose(summary["relative_response_criterion"], 0.50)
    ].copy()
    primary["display"] = primary.apply(
        lambda row: f"{BEHAVIOR_LABEL[row['behavior']]} | {CALL_LABEL[row['call_type']]}",
        axis=1,
    )

    left, right, bottom, top = 2.20 * inch, 0.45 * inch, 0.72 * inch, 0.70 * inch
    width = page_w - left - right
    height = page_h - bottom - top
    xmin, xmax = 0.0, 220.0

    for tick in range(0, 221, 20):
        x = map_linear(tick, xmin, xmax, left, left + width)
        draw_vline(c, x, bottom, bottom + height, dash=(2, 3))
        c.setFillColor(COLORS["ink"])
        c.setFont("Helvetica", 7)
        c.drawCentredString(x, bottom - 13, str(tick))
    c.setStrokeColor(COLORS["ink"])
    c.setLineWidth(0.8)
    c.line(left, bottom, left, bottom + height)

    ordered = []
    for behavior in ("head_up", "approach", "vocal"):
        for call_type in CALL_ORDER:
            subset = primary[
                primary["behavior"].eq(behavior)
                & primary["call_type"].eq(call_type)
            ]
            if len(subset):
                ordered.append(subset.iloc[0])
    row_gap = height / (len(ordered) + 0.5)
    for index, row in enumerate(ordered):
        y = bottom + height - (index + 0.8) * row_gap
        c.setFillColor(COLORS["ink"])
        c.setFont("Helvetica", 7.5)
        c.drawRightString(
            left - 8,
            y - 2,
            f"{BEHAVIOR_LABEL[row['behavior']]} | {CALL_LABEL[row['call_type']]}",
        )
        c.setStrokeColor(COLORS["grid"])
        c.line(left, y, left + width, y)
        if row["status"] != "estimated" or not np.isfinite(row["distance_m"]):
            c.setFillColor(COLORS["muted"])
            c.setFont("Helvetica-Oblique", 7.2)
            status_text = str(row["status"]).replace("_", " ")
            c.drawString(left + 6, y - 2, f"not estimable: {status_text}")
            continue
        color = COLORS[row["call_type"]]
        x_mid = map_linear(row["distance_m"], xmin, xmax, left, left + width)
        if np.isfinite(row["ci_low"]) and np.isfinite(row["ci_high"]):
            x_low = map_linear(max(xmin, row["ci_low"]), xmin, xmax, left, left + width)
            x_high = map_linear(min(xmax, row["ci_high"]), xmin, xmax, left, left + width)
            c.setStrokeColor(color)
            c.setLineWidth(1.8)
            c.line(x_low, y, x_high, y)
            c.line(x_low, y - 3, x_low, y + 3)
            c.line(x_high, y - 3, x_high, y + 3)
        c.setFillColor(color)
        c.circle(x_mid, y, 4, fill=1, stroke=0)

    c.setFillColor(COLORS["ink"])
    c.setFont("Helvetica", 8)
    c.drawCentredString(page_w / 2, 0.28 * inch, "Behavior-linked distance (m)")
    c.setFont("Helvetica", 7)
    c.drawString(0.65 * inch, 0.48 * inch, "Scenario: median group size; criterion: 50% of near-call behavioral potential.")
    c.drawString(0.65 * inch, 0.36 * inch, "Intervals: 95% experiment-cluster bootstrap, conditional on the main Q2 logistic curve.")
    c.save()


def to_png(pdf_name, png_name):
    # The PDF remains the paper-quality artifact. CI rendering is performed separately.
    if not (FIG / pdf_name).exists():
        raise FileNotFoundError(pdf_name)
    return PNG / png_name


def update_notes(
    parameters,
    distance_table,
    model_comparison,
    behavior_parameters,
    joint_summary,
):
    lines = [
        "# Q2 behavior-linked analysis: machine-readable notes",
        "",
        "This file is generated by `q2_behavior_link_analysis.py`.",
        "",
        "## Main acoustic model",
        "",
        "The original four-parameter logistic fidelity model is retained:",
        "",
        "```text",
        "F_j(d) = L_j + (U_j - L_j) / (1 + exp(k_j * (d - d50_j)))",
        "```",
        "",
        "The operational thresholds remain 0.50, 0.60, and 0.70.",
        "",
        "## Behavior link",
        "",
        "Data02 contains paired call and control trials. Each call is mapped to the",
        "fitted fidelity of its call type at the recorded distance; controls receive",
        "zero acoustic input (F=0). The selected behavior model is:",
        "",
        "```text",
        "logit P_b(F) = beta0 + betaF * F + beta_group * z(log(1+N))",
        "```",
        "",
        "It is evaluated by leave-one-experiment-out cross-validation, keeping the",
        "paired call and control rows together. Confidence intervals use an",
        "experiment-clustered bootstrap.",
        "",
        "A behavior-specific fidelity threshold is reported only if betaF is positive",
        "and the relative 50% behavioral-potential threshold lies in the observed",
        "fidelity domain and maps to 5-200 m. Otherwise the threshold is explicitly",
        "marked as non-estimable.",
        "",
        "## Selected values",
        "",
    ]
    for row in parameters.itertuples():
        lines.append(
            f"- {row.call_type}: L={row.params['L']:.4f}, "
            f"U={row.params['U']:.4f}, d50={row.params['d50']:.2f}, "
            f"k={row.params['k']:.5f}"
        )
    lines += ["", "## Operational distances", ""]
    for row in distance_table.itertuples():
        lines.append(
            f"- {row.call_type}, F={row.threshold:.2f}: "
            f"{row.distance_m:.1f} m "
            f"[{row.ci_low:.1f}, {row.ci_high:.1f}]"
        )
    lines += ["", "## Primary behavior-model fit", ""]
    for behavior in BEHAVIOR_ORDER:
        fid = behavior_parameters[
            behavior_parameters["behavior"].eq(behavior)
            & behavior_parameters["term"].eq("fidelity")
        ].iloc[0]
        lines.append(
            f"- {behavior}: betaF={fid['estimate']:.4f}, "
            f"cluster-robust 95% CI [{fid['ci_low']:.4f}, {fid['ci_high']:.4f}]"
        )
    lines += ["", "## Joint behavior-linked distances", ""]
    primary = joint_summary[
        joint_summary["context"].eq("pooled")
        & joint_summary["group_scenario"].eq("median")
        & np.isclose(joint_summary["relative_response_criterion"], 0.50)
    ]
    for row in primary.itertuples():
        if row.status == "estimated" and np.isfinite(row.distance_m):
            lines.append(
                f"- {row.behavior}, {row.call_type}: {row.distance_m:.1f} m "
                f"[{row.ci_low:.1f}, {row.ci_high:.1f}], "
                f"F threshold={row.fidelity_threshold:.3f}"
            )
        else:
            lines.append(
                f"- {row.behavior}, {row.call_type}: non-estimable "
                f"({row.status})"
            )
    lines += [
        "",
        "## Interpretation boundary",
        "",
        "- Fidelity is not perception probability.",
        "- A behavioral association does not establish that one penguin consciously",
        "  decodes F(d).",
        "- The behavior-linked layer is exploratory and constrained to the observed",
        "  5-200 m playback range.",
        "- Operational Q2 thresholds remain the primary acoustic scenarios because",
        "  fidelity is a similarity score rather than a measured perceptual threshold.",
        "- The behavior-linked result asks where predicted behavioral potential retains",
        "  50% of its near-call value; it does not imply a 50% conscious recognition rate.",
    ]
    (BASE / "q2_analysis_notes.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    BASE.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    PNG.mkdir(parents=True, exist_ok=True)

    parameters = read_logistic_parameters()
    distance_table = pd.read_csv(BASE / "q2_distance_table.csv")
    trials = build_behavior_trials(parameters)
    comparison, fitted = behavior_model_comparison(trials)
    parameter_table = primary_parameter_table(trials, fitted)
    curves = make_behavior_curve_table(trials, fitted, parameters)
    thresholds = make_joint_threshold_table(trials, fitted, parameters)
    bootstrap = bootstrap_joint_thresholds(trials, fitted, parameters)
    summary = make_bootstrap_summary(bootstrap, thresholds)

    compact_trials = trials[
        [
            "expID",
            "Context",
            "CallType",
            "PlaybackTrack",
            "Distance",
            "Npenguins",
            "fidelity",
            "VocalYesNo",
            "HeadsUpYesNo",
            "ApproachYesNo",
        ]
    ].rename(columns={"Distance": "distance_m", "Npenguins": "n_penguins"})

    compact_trials.to_csv(BASE / "q2_behavior_linked_trials.csv", index=False)
    comparison.to_csv(BASE / "q2_behavior_model_comparison.csv", index=False)
    parameter_table.to_csv(BASE / "q2_behavior_parameters.csv", index=False)
    curves.to_csv(BASE / "q2_behavior_joint_curves.csv", index=False)
    thresholds.to_csv(BASE / "q2_behavior_joint_thresholds.csv", index=False)
    bootstrap.to_csv(BASE / "q2_behavior_joint_bootstrap.csv", index=False)
    summary.to_csv(BASE / "q2_behavior_joint_summary.csv", index=False)

    make_figure_f10(trials, fitted)
    make_figure_f11(curves, parameters, fitted)
    make_figure_f12(summary)
    update_notes(
        parameters,
        distance_table,
        comparison,
        parameter_table,
        summary,
    )

    print("Generated behavior-linked Q2 outputs")
    print(
        f"Trials: {len(trials)}; experiment clusters: {trials['expID'].nunique()}"
    )
    print(f"Bootstrap draws: {BOOTSTRAP_DRAWS}")
    print(f"Output directory: {BASE}")


if __name__ == "__main__":
    main()
