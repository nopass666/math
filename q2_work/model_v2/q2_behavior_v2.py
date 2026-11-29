"""Corrected behavior layer for Q2 (BL1-BL3).

Identification models fitted for each behavior (vocal, head-up, approach):
  shipped_F_group              F + group                       (278 rows)
  call_indicator_F_group       call indicator + F + group      (278 rows)
  call_indicator_group_noF     call indicator + group          (278 rows)
  call_only_F_group            F + group                       (139 call rows)

Cluster-robust SEs by expID (primary) and by PlaybackTrack (sensitivity);
leave-one-expID-out CV log-loss / AUC; BIC on the fitted rows.

Outputs
  q2_behavior_models.csv                  coefficients, SE, p, BIC, CV (tidy)
  q2_behavior_effects.csv                 identified call-vs-control and
                                          within-call fidelity effects + status
  q2_behavior_linked_distances_v2.csv     corrected behavior-linked distances
  q2_behavior_effects_bootstrap.csv       all cluster-bootstrap effect draws
  q2_behavior_joint_bootstrap_v2.csv      all joint-bootstrap distance draws
                                          (no silent dropping; explicit states)
  q2_behavior_joint_summary_v2.csv        interval-censored summaries
  q2_behavior_effects_summary.csv         effect bootstrap summaries
  q2_behavior_link_reconciliation.csv     Q2 projections vs Q3 direct estimates
  q2_distance_gap_sensitivity.csv         call/control distance-gap analysis
  q2_data02_claim_checks.csv              Data02 structural claims
  q2_upstream_candidate_bic.csv           original six-candidate BIC check
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit, logit
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parent))
import q2_v2_common as common  # noqa: E402

OUT = common.PACKAGE_DIR
RIDGE = 1.0e-5
BEHAVIORS = [
    ("vocal", "VocalYesNo", "Vocal response"),
    ("head_up", "HeadsUpYesNo", "Heads-up"),
    ("approach", "ApproachYesNo", "Approach"),
]
BEHAVIOR_COL = {b: c for b, c, _ in BEHAVIORS}
BEHAVIOR_LABEL = {b: lab for b, _, lab in BEHAVIORS}

MODEL_LABELS = {
    "shipped_F_group": "Shipped: F + group (278 rows)",
    "call_indicator_F_group": "Call indicator + F + group (278 rows)",
    "call_indicator_group_noF": "Call indicator + group, no F (278 rows)",
    "call_only_F_group": "Call-only: F + group (139 rows)",
}


# ---------------------------------------------------------------------------
# Data preparation
# ---------------------------------------------------------------------------
def build_trials(acoustic_params):
    frame = pd.read_csv(common.PLAYBACK_FILE).reset_index(drop=True)
    frame["call"] = frame["Type"].eq("call").astype(float)
    frame["fidelity"] = [
        (
            float(common.fidelity_from_params(acoustic_params[call_type], distance))
            if is_call
            else 0.0
        )
        for call_type, distance, is_call in zip(
            frame["CallType"], frame["Distance"], frame["call"]
        )
    ]
    frame["log_group"] = np.log1p(frame["Npenguins"].astype(float))
    group_mean = float(frame["log_group"].mean())
    group_sd = float(frame["log_group"].std(ddof=0))
    frame["log_group_z"] = (frame["log_group"] - group_mean) / group_sd
    frame["group_mean_log"] = group_mean
    frame["group_sd_log"] = group_sd

    # Track used for the stimulus-level cluster sensitivity.  Controls are
    # paired administratively with the call row of the same expID.
    call_track = (
        frame[frame["call"] == 1].set_index("expID")["PlaybackTrack"].to_dict()
    )
    frame["track"] = [
        track if is_call else call_track.get(exp, "control")
        for track, exp, is_call in zip(frame["PlaybackTrack"], frame["expID"], frame["call"])
    ]

    # Pair-level distance gap (control distance - call distance).
    pairs = (
        frame.pivot_table(index="expID", columns="Type", values="Distance", aggfunc="first")
        .reset_index()
    )
    pairs["pair_signed_gap_m"] = pairs["control"] - pairs["call"]
    pairs["pair_abs_gap_m"] = pairs["pair_signed_gap_m"].abs()
    frame = frame.merge(
        pairs[["expID", "pair_signed_gap_m", "pair_abs_gap_m"]], on="expID", how="left"
    )
    frame["pair_abs_gap_10m"] = frame["pair_abs_gap_m"] / 10.0
    return frame, pairs


# ---------------------------------------------------------------------------
# Logistic fit and cluster-robust covariance
# ---------------------------------------------------------------------------
def fit_logistic(design, response, ridge=RIDGE, max_iter=250):
    design = np.asarray(design, dtype=float)
    response = np.asarray(response, dtype=float)
    beta = np.zeros(design.shape[1], dtype=float)
    penalty = ridge * np.eye(design.shape[1])
    penalty[0, 0] = 0.0
    converged = False
    information = None
    probability = None
    for _ in range(max_iter):
        probability = expit(np.clip(design @ beta, -40.0, 40.0))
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
        if float(np.max(np.abs(step))) < 1.0e-10:
            converged = True
            break
    probability = expit(np.clip(design @ beta, -40.0, 40.0))
    return {
        "beta": beta,
        "probability": probability,
        "information": information,
        "converged": converged,
    }


def cluster_robust_covariance(frame, design, response, probability, beta, cluster_col):
    weight = np.maximum(probability * (1.0 - probability), 1.0e-9)
    penalty = RIDGE * np.eye(design.shape[1])
    penalty[0, 0] = 0.0
    bread = np.linalg.pinv(design.T @ (weight[:, None] * design) + penalty)
    score = design * (response - probability)[:, None]
    labels = frame[cluster_col].to_numpy()
    scores = []
    for label in pd.unique(labels):
        scores.append(score[labels == label].sum(axis=0))
    scores = np.asarray(scores)
    group_count, parameter_count = scores.shape
    meat = scores.T @ scores
    correction = group_count / max(group_count - 1, 1)
    correction *= (len(frame) - 1) / max(len(frame) - parameter_count, 1)
    return correction * bread @ meat @ bread


def log_likelihood(response, probability):
    response = np.asarray(response, float)
    probability = np.clip(np.asarray(probability, float), 1e-12, 1 - 1e-12)
    return float(
        np.sum(
            response * np.log(probability)
            + (1.0 - response) * np.log(1.0 - probability)
        )
    )


def auc_score(response, probability):
    response = np.asarray(response, int)
    probability = np.asarray(probability, float)
    valid = np.isfinite(probability)
    response = response[valid]
    probability = probability[valid]
    positives = probability[response == 1]
    negatives = probability[response == 0]
    if positives.size == 0 or negatives.size == 0:
        return float("nan")
    comparisons = positives[:, None] - negatives[None, :]
    return float(np.mean((comparisons > 0) + 0.5 * (comparisons == 0)))


# ---------------------------------------------------------------------------
# Designs
# ---------------------------------------------------------------------------
def design_for(frame, model):
    columns = [np.ones(len(frame), dtype=float)]
    names = ["intercept"]
    if model in ("call_indicator_F_group", "call_indicator_group_noF"):
        columns.append(frame["call"].to_numpy(float))
        names.append("call")
    if model in ("shipped_F_group", "call_indicator_F_group", "call_only_F_group"):
        columns.append(frame["fidelity"].to_numpy(float))
        names.append("fidelity")
    if model in ("shipped_F_group", "call_indicator_F_group", "call_indicator_group_noF", "call_only_F_group"):
        columns.append(frame["log_group_z"].to_numpy(float))
        names.append("group_log_z")
    if model == "call_indicator_F_group_plus_gap":
        columns.append(frame["call"].to_numpy(float))
        columns.append(frame["fidelity"].to_numpy(float))
        columns.append(frame["log_group_z"].to_numpy(float))
        columns.append(frame["pair_abs_gap_10m"].to_numpy(float))
        names = ["intercept", "call", "fidelity", "group_log_z", "pair_abs_gap_per_10m"]
    return np.column_stack(columns), names


def model_frame(frame, model):
    if model == "call_only_F_group":
        return frame[frame["call"] == 1].reset_index(drop=True)
    return frame.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Cross-validation (leave-one-expID-out)
# ---------------------------------------------------------------------------
def grouped_cv(frame, response, model):
    design, _ = design_for(frame, model)
    predictions = np.full(len(frame), np.nan)
    folds_converged = 0
    experiments = frame["expID"].drop_duplicates().to_numpy()
    for experiment in experiments:
        test_mask = frame["expID"].eq(experiment).to_numpy()
        train_mask = ~test_mask
        fit = fit_logistic(design[train_mask], response[train_mask])
        folds_converged += int(fit["converged"])
        predictions[test_mask] = expit(
            np.clip(design[test_mask] @ fit["beta"], -40.0, 40.0)
        )
    probability = np.clip(predictions, 1e-12, 1 - 1e-12)
    log_loss = -float(
        np.mean(
            response * np.log(probability)
            + (1.0 - response) * np.log(1.0 - probability)
        )
    )
    brier = float(np.mean((response - predictions) ** 2))
    call_mask = frame["call"].to_numpy() == 1
    return {
        "cv_log_loss": log_loss,
        "cv_brier": brier,
        "cv_auc": auc_score(response, predictions),
        "cv_auc_within_call": auc_score(response[call_mask], predictions[call_mask]),
        "cv_folds": int(len(experiments)),
        "cv_folds_converged": int(folds_converged),
    }


# ---------------------------------------------------------------------------
# Point model table
# ---------------------------------------------------------------------------
def fit_all_models(trials):
    rows = []
    summaries = []
    for behavior, column, _ in BEHAVIORS:
        for model in MODEL_LABELS:
            data = model_frame(trials, model)
            response = data[column].to_numpy(float)
            design, names = design_for(data, model)
            fit = fit_logistic(design, response)
            beta = fit["beta"]
            probability = fit["probability"]
            ll = log_likelihood(response, probability)
            k = design.shape[1]
            bic = math.log(len(data)) * k - 2.0 * ll
            n_expid = data["expID"].nunique()
            n_track = data["track"].nunique()
            bic_cluster = math.log(n_expid) * k - 2.0 * ll
            cov_expid = cluster_robust_covariance(
                data, design, response, probability, beta, "expID"
            )
            cov_track = cluster_robust_covariance(
                data, design, response, probability, beta, "track"
            )
            se_expid = np.sqrt(np.maximum(np.diag(cov_expid), 0.0))
            se_track = np.sqrt(np.maximum(np.diag(cov_track), 0.0))
            cv = grouped_cv(data, response, model)
            summaries.append(
                {
                    "behavior": behavior,
                    "model": model,
                    "model_label": MODEL_LABELS[model],
                    "comparison_set": (
                        "call_rows_139" if model == "call_only_F_group" else "all_rows_278"
                    ),
                    "n_rows": int(len(data)),
                    "n_parameters": int(k),
                    "n_expid_clusters": int(n_expid),
                    "n_track_clusters": int(n_track),
                    "log_likelihood": ll,
                    "aic": 2 * k - 2 * ll,
                    "bic": bic,
                    "bic_cluster_expid": bic_cluster,
                    "converged": bool(fit["converged"]),
                    **cv,
                }
            )
            for index, name in enumerate(names):
                estimate = float(beta[index])
                se_exp = float(se_expid[index])
                se_trk = float(se_track[index])
                z_exp = estimate / se_exp if se_exp > 0 else np.nan
                z_trk = estimate / se_trk if se_trk > 0 else np.nan
                status = "identified"
                if model == "shipped_F_group" and name == "fidelity":
                    status = "not_identified_as_fidelity_effect_control_anchor"
                if (
                    behavior == "approach"
                    and model in ("call_indicator_F_group", "call_indicator_group_noF")
                    and name in ("intercept", "call")
                ):
                    status = "separation_ridge_unreliable"
                elif name == "call" and model == "call_indicator_F_group":
                    status = "identified_but_requires_F_extrapolation"
                rows.append(
                    {
                        "behavior": behavior,
                        "behavior_label": BEHAVIOR_LABEL[behavior],
                        "model": model,
                        "model_label": MODEL_LABELS[model],
                        "comparison_set": (
                            "call_rows_139" if model == "call_only_F_group" else "all_rows_278"
                        ),
                        "term": name,
                        "estimate": estimate,
                        "se_expid": se_exp,
                        "se_track": se_trk,
                        "p_expid": (
                            float(2 * (1 - norm.cdf(abs(z_exp)))) if np.isfinite(z_exp) else np.nan
                        ),
                        "p_track": (
                            float(2 * (1 - norm.cdf(abs(z_trk)))) if np.isfinite(z_trk) else np.nan
                        ),
                        "ci_low_expid": estimate - 1.96 * se_exp,
                        "ci_high_expid": estimate + 1.96 * se_exp,
                        "ci_low_track": estimate - 1.96 * se_trk,
                        "ci_high_track": estimate + 1.96 * se_trk,
                        "odds_ratio": float(np.exp(np.clip(estimate, -40, 40))),
                        "n_rows": int(len(data)),
                        "n_expid_clusters": int(n_expid),
                        "n_track_clusters": int(n_track),
                        "log_likelihood": ll,
                        "aic": 2 * k - 2 * ll,
                        "bic": bic,
                        "bic_cluster_expid": bic_cluster,
                        "cv_log_loss": cv["cv_log_loss"],
                        "cv_auc": cv["cv_auc"],
                        "cv_auc_within_call": cv["cv_auc_within_call"],
                        "status": status,
                    }
                )
    return pd.DataFrame(rows), pd.DataFrame(summaries)


# ---------------------------------------------------------------------------
# Joint distance helper
# ---------------------------------------------------------------------------
def behavior_distance(
    beta,
    names,
    params,
    call_type,
    group_size,
    group_mean,
    group_sd,
    criterion,
    has_call_indicator,
):
    index = {name: i for i, name in enumerate(names)}
    beta_f = float(beta[index["fidelity"]]) if "fidelity" in index else np.nan
    group_z = (math.log1p(group_size) - group_mean) / group_sd
    near_fidelity = float(common.fidelity_from_params(params, 5.0))
    eta_near = float(beta[index["intercept"]])
    if has_call_indicator:
        eta_near += float(beta[index["call"]])
    if beta_f == beta_f:
        eta_near += beta_f * near_fidelity
    eta_near += float(beta[index["group_log_z"]]) * group_z
    near_probability = float(expit(eta_near))
    target = criterion * near_probability
    if not np.isfinite(beta_f):
        return {
            "near_probability": near_probability,
            "fidelity_threshold": np.nan,
            "distance_raw_m": np.nan,
            "distance_m": np.nan,
            "status": "not_estimable_no_fidelity_term",
        }
    if beta_f <= 0.0:
        return {
            "near_probability": near_probability,
            "fidelity_threshold": np.nan,
            "distance_raw_m": np.nan,
            "distance_m": np.nan,
            "status": "not_estimable_nonpositive_fidelity_slope",
        }
    eta_without_f = eta_near - beta_f * near_fidelity
    fidelity_threshold = (float(logit(target)) - eta_without_f) / beta_f
    low = float(params["L"])
    upper = float(params["U"])
    if fidelity_threshold <= low:
        return {
            "near_probability": near_probability,
            "fidelity_threshold": float(fidelity_threshold),
            "distance_raw_m": np.nan,
            "distance_m": np.nan,
            "status": "below_acoustic_floor",
        }
    if fidelity_threshold >= upper:
        return {
            "near_probability": near_probability,
            "fidelity_threshold": float(fidelity_threshold),
            "distance_raw_m": np.nan,
            "distance_m": np.nan,
            "status": "above_acoustic_ceiling",
        }
    distance = float(params["d50"]) + math.log(
        (upper - fidelity_threshold) / (fidelity_threshold - low)
    ) / float(params["k"])
    if distance < 5.0:
        status = "distance_below_5m"
    elif distance > 200.0:
        status = "distance_above_200m"
    else:
        status = "estimated"
    return {
        "near_probability": near_probability,
        "fidelity_threshold": float(fidelity_threshold),
        "distance_raw_m": distance,
        "distance_m": distance if status == "estimated" else np.nan,
        "status": status,
    }


def point_distance_table(trials, model_table, acoustic_params):
    """Point behavior-linked distances at group quartiles and 3 criteria."""
    rows = []
    group_mean = float(trials["group_mean_log"].iloc[0])
    group_sd = float(trials["group_sd_log"].iloc[0])
    group_sizes = {
        "q25": int(round(float(trials["Npenguins"].quantile(0.25)))),
        "median": int(round(float(trials["Npenguins"].quantile(0.50)))),
        "q75": int(round(float(trials["Npenguins"].quantile(0.75)))),
    }
    for behavior, _, _ in BEHAVIORS:
        for model in ("shipped_F_group", "call_indicator_F_group"):
            data = model_frame(trials, model)
            response = data[BEHAVIOR_COL[behavior]].to_numpy(float)
            design, names = design_for(data, model)
            fit = fit_logistic(design, response)
            beta = fit["beta"]
            has_call = "call" in names
            for group_label, group_size in group_sizes.items():
                for call_type in common.CALL_ORDER:
                    params = acoustic_params[call_type]
                    for criterion in (0.30, 0.50, 0.70):
                        result = behavior_distance(
                            beta,
                            names,
                            params,
                            call_type,
                            group_size,
                            group_mean,
                            group_sd,
                            criterion,
                            has_call,
                        )
                        if model == "shipped_F_group" and behavior == "vocal":
                            presentation = "withdrawn"
                        elif model == "shipped_F_group":
                            presentation = "model_dependent_conditional_on_F0_control_anchor"
                        elif behavior == "vocal":
                            presentation = "not_estimable_within_call_model"
                        else:
                            presentation = "model_dependent_weak_within_call_fidelity_association"
                        rows.append(
                            {
                                "behavior": behavior,
                                "behavior_label": BEHAVIOR_LABEL[behavior],
                                "model": model,
                                "model_label": MODEL_LABELS[model],
                                "call_type": call_type,
                                "group_scenario": group_label,
                                "group_size": group_size,
                                "relative_response_criterion": criterion,
                                "near_probability": result["near_probability"],
                                "fidelity_threshold": result["fidelity_threshold"],
                                "distance_m": result["distance_m"],
                                "distance_raw_m": result["distance_raw_m"],
                                "status": result["status"],
                                "presentation_status": presentation,
                                "withdrawal_reason": (
                                    "Vocal shipped distances use the F=0 control anchor "
                                    "and a within-call slope that is negative; withdrawn."
                                    if model == "shipped_F_group" and behavior == "vocal"
                                    else ""
                                ),
                                "acoustic_conditioning": "point_k_branch",
                                "note": (
                                    "Shipped model distances are conditional on the F=0 "
                                    "control anchor; vocal shipped distances are withdrawn."
                                    if model == "shipped_F_group"
                                    else "Call-indicator model distances; vocal has a "
                                    "nonpositive within-call fidelity slope, so not estimable."
                                ),
                            }
                        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Shared-cluster bootstrap machinery
# ---------------------------------------------------------------------------
def acoustic_draw(composite, primary, call_type, rng):
    subset = composite[composite["call_type"] == call_type]
    pivot = (
        subset.pivot(index="rep_id", columns="distance_m", values="fidelity")
        .reindex(columns=common.DISTANCES)
    )
    values = pivot.to_numpy(float)
    sampled = rng.integers(0, len(values), size=len(values))
    values = values[sampled]
    counts = np.sum(np.isfinite(values), axis=0).astype(float)
    means = np.full(values.shape[1], np.nan)
    for j in range(values.shape[1]):
        column = values[:, j]
        column = column[np.isfinite(column)]
        if column.size:
            means[j] = float(column.mean())
    valid = counts > 0
    if valid.sum() < 5:
        return None
    try:
        theta, sse = common.fit_logistic4_focused(
            common.DISTANCES[valid], means[valid], counts[valid], primary[call_type]["theta"]
        )
    except Exception:
        return None
    if not np.all(np.isfinite(theta)) or not np.isfinite(sse):
        return None
    return {
        "params": common.logistic4_params(theta),
        "sse": sse,
        "has_256": bool(counts[-1] > 0),
        "n_256": int(counts[-1]),
    }


def sample_indices(trials, unit, rng):
    if unit == "expID":
        experiments = trials["expID"].drop_duplicates().to_numpy()
        chosen = rng.choice(experiments, size=len(experiments), replace=True)
        indices_by_exp = {
            exp: trials.index[trials["expID"] == exp].to_numpy() for exp in experiments
        }
        return np.concatenate([indices_by_exp[exp] for exp in chosen])
    tracks = np.array([t for t in trials["track"].unique() if t != "control"])
    chosen = rng.choice(tracks, size=len(tracks), replace=True)
    indices_by_track = {
        track: trials.index[trials["track"] == track].to_numpy() for track in tracks
    }
    return np.concatenate([indices_by_track[track] for track in chosen])


def behavior_bootstrap_draw(
    trials,
    sample_index,
    acoustic_draws,
    group_mean,
    group_sd,
    draw_id,
    unit,
):
    sample = trials.loc[sample_index].reset_index(drop=True)
    # Map fidelity with the acoustic draw of the corresponding call type.
    fidelity = sample["fidelity"].to_numpy(float).copy()
    for call_type in common.CALL_ORDER:
        mask = sample["CallType"].eq(call_type).to_numpy() & sample["call"].eq(1).to_numpy()
        if not mask.any():
            continue
        draw = acoustic_draws.get(call_type)
        if draw is None:
            fidelity[mask] = np.nan
            continue
        fidelity[mask] = common.fidelity_from_params(
            draw["params"], sample.loc[mask, "Distance"].to_numpy(float)
        )
    sample["fidelity"] = fidelity
    return sample


def fit_bootstrap_models(sample):
    fits = {}
    for behavior, column, _ in BEHAVIORS:
        for model in MODEL_LABELS:
            data = model_frame(sample, model)
            if data["fidelity"].isna().any():
                fits[(behavior, model)] = None
                continue
            response = data[column].to_numpy(float)
            design, names = design_for(data, model)
            if len(np.unique(response)) < 2:
                fits[(behavior, model)] = None
                continue
            try:
                fit = fit_logistic(design, response)
            except Exception:
                fits[(behavior, model)] = None
                continue
            fits[(behavior, model)] = {
                "beta": fit["beta"],
                "names": names,
                "converged": fit["converged"],
            }
    return fits


def joint_bootstrap(
    composite,
    trials,
    primary,
    acoustic_params,
    n_expid=1000,
    n_track=500,
    seed=20261130,
):
    rng = np.random.default_rng(seed)
    group_mean = float(trials["group_mean_log"].iloc[0])
    group_sd = float(trials["group_sd_log"].iloc[0])
    group_size = int(round(float(trials["Npenguins"].median())))
    distance_rows = []
    effect_rows = []
    units = [("expID", n_expid), ("PlaybackTrack", n_track)]
    for unit, draws in units:
        for draw_id in range(draws):
            acoustic_draws = {
                call_type: acoustic_draw(composite, primary, call_type, rng)
                for call_type in common.CALL_ORDER
            }
            acoustic_ok = all(v is not None for v in acoustic_draws.values())
            sample_index = sample_indices(trials, unit, rng)
            sample = behavior_bootstrap_draw(
                trials, sample_index, acoustic_draws, group_mean, group_sd, draw_id, unit
            )
            fits = fit_bootstrap_models(sample)
            for behavior, _, _ in BEHAVIORS:
                for model in MODEL_LABELS:
                    fit = fits.get((behavior, model))
                    if fit is None:
                        if model in ("shipped_F_group", "call_indicator_F_group"):
                            for call_type in common.CALL_ORDER:
                                params = acoustic_params[call_type] if acoustic_draws[call_type] is None else acoustic_draws[call_type]["params"]
                                for criterion in (0.30, 0.50, 0.70):
                                    distance_rows.append(
                                        {
                                            "bootstrap_unit": unit,
                                            "draw_id": draw_id,
                                            "behavior": behavior,
                                            "model": model,
                                            "call_type": call_type,
                                            "group_size": group_size,
                                            "relative_response_criterion": criterion,
                                            "near_probability": np.nan,
                                            "fidelity_threshold": np.nan,
                                            "distance_raw_m": np.nan,
                                            "distance_m": np.nan,
                                            "status": "behavior_fit_failed",
                                            "acoustic_fit_ok": acoustic_ok,
                                            "acoustic_256_support": (
                                                "observed_at_256"
                                                if acoustic_draws[call_type] is not None
                                                and acoustic_draws[call_type]["has_256"]
                                                else "extrapolated_no_256m_obs"
                                            ),
                                            "acoustic_k": params["k"],
                                            "acoustic_d50": params["d50"],
                                            "acoustic_L": params["L"],
                                            "acoustic_U": params["U"],
                                        }
                                    )
                        continue
                    beta = fit["beta"]
                    names = fit["names"]
                    index = {name: i for i, name in enumerate(names)}
                    for term in ("call", "fidelity", "group_log_z", "pair_abs_gap_per_10m"):
                        if term in index:
                            effect_rows.append(
                                {
                                    "bootstrap_unit": unit,
                                    "draw_id": draw_id,
                                    "behavior": behavior,
                                    "model": model,
                                    "term": term,
                                    "estimate": float(beta[index[term]]),
                                }
                            )
                    if model not in ("shipped_F_group", "call_indicator_F_group"):
                        continue
                    has_call = "call" in names
                    for call_type in common.CALL_ORDER:
                        params = acoustic_params[call_type] if acoustic_draws[call_type] is None else acoustic_draws[call_type]["params"]
                        acoustic_k = params["k"]
                        acoustic_d50 = params["d50"]
                        acoustic_L = params["L"]
                        acoustic_U = params["U"]
                        for criterion in (0.30, 0.50, 0.70):
                            if acoustic_draws[call_type] is None:
                                result = {
                                    "near_probability": np.nan,
                                    "fidelity_threshold": np.nan,
                                    "distance_raw_m": np.nan,
                                    "distance_m": np.nan,
                                    "status": "acoustic_fit_failed",
                                }
                            else:
                                result = behavior_distance(
                                    beta,
                                    names,
                                    params,
                                    call_type,
                                    group_size,
                                    group_mean,
                                    group_sd,
                                    criterion,
                                    has_call,
                                )
                            distance_rows.append(
                                {
                                    "bootstrap_unit": unit,
                                    "draw_id": draw_id,
                                    "behavior": behavior,
                                    "model": model,
                                    "call_type": call_type,
                                    "group_size": group_size,
                                    "relative_response_criterion": criterion,
                                    "near_probability": result["near_probability"],
                                    "fidelity_threshold": result["fidelity_threshold"],
                                    "distance_raw_m": result["distance_raw_m"],
                                    "distance_m": result["distance_m"],
                                    "status": result["status"],
                                    "acoustic_fit_ok": acoustic_ok,
                                    "acoustic_256_support": (
                                        "observed_at_256"
                                        if acoustic_draws[call_type] is not None
                                        and acoustic_draws[call_type]["has_256"]
                                        else "extrapolated_no_256m_obs"
                                    ),
                                    "acoustic_k": acoustic_k,
                                    "acoustic_d50": acoustic_d50,
                                    "acoustic_L": acoustic_L,
                                    "acoustic_U": acoustic_U,
                                }
                            )
    return pd.DataFrame(distance_rows), pd.DataFrame(effect_rows)


def summarize_joint_bootstrap(bootstrap, point_distances):
    rows = []
    for unit, group in bootstrap.groupby("bootstrap_unit"):
        for (behavior, model, call_type, criterion), subset in group.groupby(
            ["behavior", "model", "call_type", "relative_response_criterion"]
        ):
            q = common.interval_censored_quantiles(
                subset["distance_raw_m"].to_numpy(float),
                subset["status"].to_numpy(object),
                lower_bound=5.0,
                upper_bound=200.0,
            )
            point = point_distances[
                (point_distances["behavior"] == behavior)
                & (point_distances["model"] == model)
                & (point_distances["call_type"] == call_type)
                & (point_distances["group_scenario"] == "median")
                & np.isclose(
                    point_distances["relative_response_criterion"], criterion
                )
            ]
            point_row = point.iloc[0] if len(point) else None
            status_counts = subset["status"].value_counts().to_dict()
            rows.append(
                {
                    "bootstrap_unit": unit,
                    "behavior": behavior,
                    "model": model,
                    "call_type": call_type,
                    "relative_response_criterion": criterion,
                    "group_size": int(subset["group_size"].iloc[0]),
                    "point_distance_m": (
                        float(point_row["distance_m"]) if point_row is not None else np.nan
                    ),
                    "point_status": (
                        str(point_row["status"]) if point_row is not None else ""
                    ),
                    "point_presentation_status": (
                        str(point_row["presentation_status"]) if point_row is not None else ""
                    ),
                    "n_draws": q["n_total"],
                    "n_usable": q["n_usable"],
                    "valid_fraction": q["valid_fraction"],
                    "estimated_fraction": float(
                        (subset["status"] == "estimated").mean()
                    ),
                    "n_estimated": int((subset["status"] == "estimated").sum()),
                    "n_below_acoustic_floor": int(status_counts.get("below_acoustic_floor", 0)),
                    "n_above_acoustic_ceiling": int(status_counts.get("above_acoustic_ceiling", 0)),
                    "n_distance_below_5m": int(status_counts.get("distance_below_5m", 0)),
                    "n_distance_above_200m": int(status_counts.get("distance_above_200m", 0)),
                    "n_nonpositive_fidelity_slope": int(
                        status_counts.get("not_estimable_nonpositive_fidelity_slope", 0)
                    ),
                    "n_no_fidelity_term": int(
                        status_counts.get("not_estimable_no_fidelity_term", 0)
                    ),
                    "n_fit_failed": int(
                        status_counts.get("behavior_fit_failed", 0)
                        + status_counts.get("acoustic_fit_failed", 0)
                    ),
                    "ci_low_m": q["ci_low"],
                    "ci_high_m": q["ci_high"],
                    "ci_low_censored": q["ci_low_censored"],
                    "ci_high_censored": q["ci_high_censored"],
                    "ci_low_inrange_m": q["ci_low_inrange"],
                    "ci_high_inrange_m": q["ci_high_inrange"],
                    "acoustic_conditioning": (
                        "point_k_branch; k-profile uncertainty is not fully propagated "
                        "by the joint bootstrap, see q2_behavior_distance_k_sensitivity.csv"
                    ),
                    "ci_rule": (
                        "All draws retained in the audit CSV. Quantiles: left-censored "
                        "draws placed at 5 m, right-censored draws at 200 m; "
                        "non-estimable states (nonpositive slope, no fidelity term, "
                        "fit failures) are counted but excluded from the quantile."
                    ),
                }
            )
    return pd.DataFrame(rows)


def summarize_effect_bootstrap(effect_bootstrap, model_table):
    rows = []
    for (unit, behavior, model, term), group in effect_bootstrap.groupby(
        ["bootstrap_unit", "behavior", "model", "term"]
    ):
        values = group["estimate"].to_numpy(float)
        values = values[np.isfinite(values)]
        point = model_table[
            (model_table["behavior"] == behavior)
            & (model_table["model"] == model)
            & (model_table["term"] == term)
        ]
        rows.append(
            {
                "bootstrap_unit": unit,
                "behavior": behavior,
                "model": model,
                "term": term,
                "point_estimate": float(point["estimate"].iloc[0]) if len(point) else np.nan,
                "mean_draw": float(np.mean(values)) if values.size else np.nan,
                "sd_draw": float(np.std(values, ddof=1)) if values.size > 1 else np.nan,
                "ci_low": float(np.quantile(values, 0.025)) if values.size else np.nan,
                "ci_high": float(np.quantile(values, 0.975)) if values.size else np.nan,
                "n_draws": int(len(group)),
                "n_finite": int(values.size),
                "valid_fraction": float(values.size / len(group)) if len(group) else 0.0,
                "note": (
                    "cluster bootstrap including acoustic-curve refitting in each draw"
                ),
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Effects table
# ---------------------------------------------------------------------------
def build_effects_table(model_table, trials):
    f_min = float(trials.loc[trials["call"] == 1, "fidelity"].min())
    f_max = float(trials.loc[trials["call"] == 1, "fidelity"].max())
    rows = []
    for behavior, _, _ in BEHAVIORS:
        for model in MODEL_LABELS:
            subset = model_table[
                (model_table["behavior"] == behavior) & (model_table["model"] == model)
            ]
            for _, row in subset.iterrows():
                term = row["term"]
                if term == "intercept":
                    continue
                if term == "call":
                    effect = "call_vs_control"
                    status = row["status"]
                    if status == "identified":
                        status = "identified_call_vs_control"
                    elif status == "identified_but_requires_F_extrapolation":
                        status = "identified_call_vs_control_F_extrapolated"
                elif term == "fidelity":
                    effect = "within_call_fidelity"
                    status = row["status"]
                    if status == "identified":
                        status = "identified_within_call"
                elif term == "group_log_z":
                    effect = "group_size_association"
                    status = "identified_observational"
                else:
                    effect = term
                    status = row["status"]
                or_range = np.nan
                if term == "fidelity":
                    or_range = float(
                        np.exp(np.clip(row["estimate"] * (f_max - f_min), -40, 40))
                    )
                rows.append(
                    {
                        "behavior": behavior,
                        "behavior_label": BEHAVIOR_LABEL[behavior],
                        "effect": effect,
                        "model": model,
                        "model_label": MODEL_LABELS[model],
                        "term": term,
                        "estimate": row["estimate"],
                        "se_expid": row["se_expid"],
                        "p_expid": row["p_expid"],
                        "ci_low_expid": row["ci_low_expid"],
                        "ci_high_expid": row["ci_high_expid"],
                        "se_track": row["se_track"],
                        "p_track": row["p_track"],
                        "ci_low_track": row["ci_low_track"],
                        "ci_high_track": row["ci_high_track"],
                        "odds_ratio": row["odds_ratio"],
                        "or_over_observed_F_range": or_range,
                        "observed_F_min": f_min if term == "fidelity" else np.nan,
                        "observed_F_max": f_max if term == "fidelity" else np.nan,
                        "n_rows": row["n_rows"],
                        "status": status,
                        "note": {
                            "shipped_F_group": (
                                "beta_F mixes call-vs-control with the within-call slope; "
                                "not a fidelity effect"
                                if term == "fidelity"
                                else ""
                            ),
                            "call_indicator_F_group": (
                                "call term is identified only by extrapolating the "
                                "fidelity line to F=0 (controls only)"
                                if term == "call"
                                else "within-call fidelity slope conditional on the call indicator"
                            ),
                            "call_indicator_group_noF": (
                                "clean call-vs-control contrast; no fidelity extrapolation"
                                if term == "call"
                                else ""
                            ),
                            "call_only_F_group": (
                                "within-call fidelity slope on 139 call trials"
                            ),
                        }[model],
                    }
                )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Distance-gap models
# ---------------------------------------------------------------------------
def distance_gap_models(trials):
    rows = []
    matched_exp = trials.groupby("expID")["pair_abs_gap_m"].first()
    matched_ids = matched_exp[matched_exp == 0].index
    for behavior, column, _ in BEHAVIORS:
        # Gap covariate on all 278 rows.
        data = trials.reset_index(drop=True)
        response = data[column].to_numpy(float)
        design, names = design_for(data, "call_indicator_F_group_plus_gap")
        fit = fit_logistic(design, response)
        cov = cluster_robust_covariance(
            data, design, response, fit["probability"], fit["beta"], "expID"
        )
        se = np.sqrt(np.maximum(np.diag(cov), 0))
        for index, name in enumerate(names):
            rows.append(
                {
                    "behavior": behavior,
                    "model": "call_indicator_F_group_plus_gap",
                    "term": name,
                    "estimate": float(fit["beta"][index]),
                    "se_expid": float(se[index]),
                    "p_expid": (
                        float(2 * (1 - norm.cdf(abs(fit["beta"][index] / se[index]))))
                        if se[index] > 0
                        else np.nan
                    ),
                    "n_rows": int(len(data)),
                    "n_expid_clusters": int(data["expID"].nunique()),
                    "note": "pair-level |control distance - call distance| per 10 m",
                }
            )
        # Distance-matched sensitivity: 49 pairs with equal call/control distance.
        matched = data[data["expID"].isin(matched_ids)].reset_index(drop=True)
        matched_response = matched[column].to_numpy(float)
        design_m, names_m = design_for(matched, "call_indicator_F_group")
        fit_m = fit_logistic(design_m, matched_response)
        cov_m = cluster_robust_covariance(
            matched,
            design_m,
            matched_response,
            fit_m["probability"],
            fit_m["beta"],
            "expID",
        )
        se_m = np.sqrt(np.maximum(np.diag(cov_m), 0))
        for index, name in enumerate(names_m):
            rows.append(
                {
                    "behavior": behavior,
                    "model": "call_indicator_F_group_distance_matched",
                    "term": name,
                    "estimate": float(fit_m["beta"][index]),
                    "se_expid": float(se_m[index]),
                    "p_expid": (
                        float(2 * (1 - norm.cdf(abs(fit_m["beta"][index] / se_m[index]))))
                        if se_m[index] > 0
                        else np.nan
                    ),
                    "n_rows": int(len(matched)),
                    "n_expid_clusters": int(matched["expID"].nunique()),
                    "note": "49 distance-matched pairs (98 rows); call/control distances equal",
                }
            )
    return pd.DataFrame(rows), matched_ids


# ---------------------------------------------------------------------------
# Q3 reconciliation
# ---------------------------------------------------------------------------
def q3_reconciliation(trials, point_distances):
    q3_path = common.DERIVED_DIR / "q3_logit.csv"
    q3 = pd.read_csv(q3_path)
    q3 = q3[q3["model"] == "B_flat_ref"]
    contexts = ["commuting", "searching", "after"]
    rows = []
    mapping = [("vocal", "vocal"), ("head_up", "headsup"), ("approach", "approach")]
    for behavior, q3_behavior in mapping:
        subset = q3[q3["behavior"] == q3_behavior]
        if subset.empty:
            continue
        beta = dict(zip(subset["term"], np.log(subset["odds_ratio"].to_numpy(float))))
        b0 = beta["Intercept"]
        b_distance = beta["Distance"]
        b_group = beta["Npenguins"]
        p_value = float(subset.loc[subset["term"] == "Distance", "p_value"].iloc[0])
        odds_ratio = float(
            subset.loc[subset["term"] == "Distance", "odds_ratio"].iloc[0]
        )
        if behavior == "approach":
            call_types = ["flat", "mod", "tv"]
        else:
            call_types = ["flat", "mod", "tv"]
        for call_type in call_types:
            if call_type == "flat":
                b_type = 0.0
            else:
                b_type = beta.get(f"CallType={call_type}", 0.0)
            # Average predicted probability over the three observed call contexts
            # (unweighted), N=8, near distance 5 m.
            def mean_probability(distance):
                values = []
                for context in contexts:
                    values.append(
                        float(
                            expit(
                                b0
                                + b_type
                                + beta.get(f"Context={context}", 0.0)
                                + b_group * 8.0
                                + b_distance * distance
                            )
                        )
                    )
                return float(np.mean(values))

            near_probability = mean_probability(5.0)
            target = 0.5 * near_probability
            if b_distance >= 0:
                q3_status = "no_crossing_probability_rises_with_distance"
                q3_distance = np.nan
            else:
                grid = np.arange(4.0, 1000.0, 0.1)
                probabilities = np.array([mean_probability(d) for d in grid])
                below = np.where(probabilities <= target)[0]
                if below.size:
                    q3_distance = float(grid[below[0]])
                    q3_status = "estimated_linear_distance_extrapolation"
                else:
                    q3_distance = np.nan
                    q3_status = "no_crossing_within_1000m"
            shipped = point_distances[
                (point_distances["behavior"] == behavior)
                & (point_distances["model"] == "shipped_F_group")
                & (point_distances["call_type"] == call_type)
                & (point_distances["group_scenario"] == "median")
                & np.isclose(point_distances["relative_response_criterion"], 0.50)
            ]
            callind = point_distances[
                (point_distances["behavior"] == behavior)
                & (point_distances["model"] == "call_indicator_F_group")
                & (point_distances["call_type"] == call_type)
                & (point_distances["group_scenario"] == "median")
                & np.isclose(point_distances["relative_response_criterion"], 0.50)
            ]
            shipped_distance = float(shipped["distance_m"].iloc[0]) if len(shipped) else np.nan
            shipped_status = str(shipped["presentation_status"].iloc[0]) if len(shipped) else ""
            callind_distance = float(callind["distance_m"].iloc[0]) if len(callind) else np.nan
            callind_status = str(callind["status"].iloc[0]) if len(callind) else ""
            rows.append(
                {
                    "behavior": behavior,
                    "call_type": call_type,
                    "q3_model": "B_flat_ref",
                    "q3_source_file": str(q3_path.relative_to(common.REPO_ROOT)),
                    "q3_distance_or_per_m": odds_ratio,
                    "q3_distance_p": p_value,
                    "q3_near_probability_at_5m_N8": near_probability,
                    "q3_implied_50pct_distance_m": q3_distance,
                    "q3_status": q3_status,
                    "q2_shipped_distance_m": shipped_distance,
                    "q2_shipped_presentation_status": shipped_status,
                    "q2_call_indicator_distance_m": callind_distance,
                    "q2_call_indicator_status": callind_status,
                    "q2_minus_q3_call_indicator_m": (
                        callind_distance - q3_distance
                        if np.isfinite(callind_distance) and np.isfinite(q3_distance)
                        else np.nan
                    ),
                    "note": (
                        "Q2 is a model-based projection through the fitted acoustic "
                        "fidelity curve and a within-call fidelity slope; Q3 is a direct "
                        "linear-distance logit. Q3 distance effects are null at 5%; "
                        "for vocal Q3 rises with distance and Q2 within-call slope is "
                        "negative, so both reject a vocal decline."
                    ),
                }
            )
    # Add the any-response row as a reference (no Q2 projection).
    subset = q3[q3["behavior"] == "any"]
    if len(subset):
        beta = dict(zip(subset["term"], np.log(subset["odds_ratio"].to_numpy(float))))
        rows.append(
            {
                "behavior": "any",
                "call_type": "all",
                "q3_model": "B_flat_ref",
                "q3_source_file": str(q3_path.relative_to(common.REPO_ROOT)),
                "q3_distance_or_per_m": float(
                    subset.loc[subset["term"] == "Distance", "odds_ratio"].iloc[0]
                ),
                "q3_distance_p": float(
                    subset.loc[subset["term"] == "Distance", "p_value"].iloc[0]
                ),
                "q3_near_probability_at_5m_N8": np.nan,
                "q3_implied_50pct_distance_m": np.nan,
                "q3_status": "reference_only",
                "q2_shipped_distance_m": np.nan,
                "q2_shipped_presentation_status": "",
                "q2_call_indicator_distance_m": np.nan,
                "q2_call_indicator_status": "",
                "q2_minus_q3_call_indicator_m": np.nan,
                "note": "Any-response direct distance OR reference; no Q2 behavior projection.",
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Claim checks and original candidate BIC
# ---------------------------------------------------------------------------
def data02_claim_checks(trials, pairs):
    rows = []
    rows.append(
        {
            "claim": "call/control pairs are distance-matched",
            "value": (
                f"{int((pairs['pair_abs_gap_m'] > 0).sum())}/{len(pairs)} pairs differ; "
                f"median |gap| = {float(pairs['pair_abs_gap_m'].median()):.0f} m; "
                f"max |gap| = {float(pairs['pair_abs_gap_m'].max()):.0f} m; "
                f"{int((pairs['pair_abs_gap_m'] == 0).sum())} matched pairs"
            ),
            "status": "administrative pairing by expID/date, not distance-matched",
        }
    )
    group_gap = (
        trials.pivot_table(index="expID", columns="Type", values="Npenguins", aggfunc="first")
        .reset_index()
    )
    group_gap["gap"] = group_gap["call"] - group_gap["control"]
    rows.append(
        {
            "claim": "call/control pairs have equal group size",
            "value": (
                f"{int((group_gap['gap'] != 0).sum())}/{len(group_gap)} pairs differ: "
                + ", ".join(
                    f"expID {int(r.expID)} ({int(r.call)} vs {int(r.control)})"
                    for r in group_gap[group_gap["gap"] != 0].itertuples()
                )
            ),
            "status": "2 minor mismatches documented",
        }
    )
    rows.append(
        {
            "claim": "call fidelity support",
            "value": (
                f"min call F = {float(trials.loc[trials['call'] == 1, 'fidelity'].min()):.4f}; "
                f"max call F = {float(trials.loc[trials['call'] == 1, 'fidelity'].max()):.4f}; "
                f"{int(trials.loc[trials['call'] == 1, 'fidelity'].round(6).nunique())} distinct F values"
            ),
            "status": "no call observation below F=0.2114; controls are the only F=0 rows",
        }
    )
    tv = trials[(trials["CallType"] == "tv") & (trials["call"] == 1)]
    upper = float(tv["fidelity"].max())
    rows.append(
        {
            "claim": "tv fidelity support",
            "value": (
                f"{int(np.isclose(tv['fidelity'], upper, atol=1e-6).sum())}/{len(tv)} tv call rows "
                f"at the upper asymptote F={upper:.4f}; "
                f"{int(tv['fidelity'].round(6).nunique())} distinct tv F values"
            ),
            "status": "discrete dose-response, not a continuous covariate",
        }
    )
    rows.append(
        {
            "claim": "response rates (call vs control)",
            "value": "; ".join(
                f"{label}: {int(trials.loc[(trials['call'] == 1), column].sum())}/"
                f"{int((trials['call'] == 1).sum())} vs "
                f"{int(trials.loc[(trials['call'] == 0), column].sum())}/"
                f"{int((trials['call'] == 0).sum())}"
                for _, column, label in BEHAVIORS
            ),
            "status": "approach has zero control responses (structural separation)",
        }
    )
    return pd.DataFrame(rows)


CANDIDATES = {
    "F": {"context": False, "call_type": False, "group": False, "interaction": False},
    "F_context": {"context": True, "call_type": False, "group": False, "interaction": False},
    "F_group": {"context": False, "call_type": False, "group": True, "interaction": False},
    "F_context_group": {"context": True, "call_type": False, "group": True, "interaction": False},
    "F_context_group_type": {"context": True, "call_type": True, "group": True, "interaction": False},
    "F_full": {"context": True, "call_type": True, "group": True, "interaction": True},
}


def candidate_design(frame, candidate):
    spec = CANDIDATES[candidate]
    columns = [np.ones(len(frame))]
    names = ["intercept", "fidelity"]
    columns.append(frame["fidelity"].to_numpy(float))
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


def upstream_candidate_bic(trials):
    rows = []
    for behavior, column, _ in BEHAVIORS:
        response = trials[column].to_numpy(float)
        fits = {}
        for candidate in CANDIDATES:
            design, _ = candidate_design(trials, candidate)
            fit = fit_logistic(design, response)
            ll = log_likelihood(response, fit["probability"])
            k = design.shape[1]
            fits[candidate] = math.log(len(trials)) * k - 2 * ll
            rows.append(
                {
                    "behavior": behavior,
                    "candidate": candidate,
                    "n_parameters": int(k),
                    "bic": fits[candidate],
                    "bic_minus_F": fits[candidate] - fits["F"],
                    "fidelity_coefficient": float(fit["beta"][1]),
                }
            )
        for row in rows:
            if row["behavior"] == behavior:
                row["bic_rank"] = sorted(fits.values()).index(fits[row["candidate"]]) + 1
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def wide_model_table(summary, terms):
    """One row per behavior x model (12 rows) with key coefficients and BIC/CV."""
    rows = []
    for record in summary.itertuples():
        subset = terms[
            (terms["behavior"] == record.behavior) & (terms["model"] == record.model)
        ]
        def term_value(term, column):
            row = subset[subset["term"] == term]
            if row.empty or column not in row:
                return np.nan
            value = row.iloc[0][column]
            return value
        coefficients = {}
        statuses = {}
        for row in subset.itertuples():
            coefficients[row.term] = {
                "estimate": float(row.estimate),
                "se_expid": float(row.se_expid),
                "p_expid": float(row.p_expid) if np.isfinite(row.p_expid) else None,
                "se_track": float(row.se_track),
                "p_track": float(row.p_track) if np.isfinite(row.p_track) else None,
                "status": row.status,
            }
            statuses[row.term] = row.status
        rows.append(
            {
                "behavior": record.behavior,
                "model": record.model,
                "model_label": record.model_label,
                "comparison_set": record.comparison_set,
                "n_rows": int(record.n_rows),
                "n_parameters": int(record.n_parameters),
                "bic": float(record.bic),
                "bic_cluster_expid": float(record.bic_cluster_expid),
                "cv_log_loss": float(record.cv_log_loss),
                "cv_auc": float(record.cv_auc),
                "cv_auc_within_call": float(record.cv_auc_within_call),
                "call_estimate": term_value("call", "estimate"),
                "call_se_expid": term_value("call", "se_expid"),
                "call_p_expid": term_value("call", "p_expid"),
                "call_se_track": term_value("call", "se_track"),
                "call_p_track": term_value("call", "p_track"),
                "fidelity_estimate": term_value("fidelity", "estimate"),
                "fidelity_se_expid": term_value("fidelity", "se_expid"),
                "fidelity_p_expid": term_value("fidelity", "p_expid"),
                "fidelity_se_track": term_value("fidelity", "se_track"),
                "fidelity_p_track": term_value("fidelity", "p_track"),
                "group_estimate": term_value("group_log_z", "estimate"),
                "group_se_expid": term_value("group_log_z", "se_expid"),
                "group_p_expid": term_value("group_log_z", "p_expid"),
                "fidelity_status": statuses.get("fidelity", ""),
                "call_status": statuses.get("call", ""),
                "coefficients_json": json.dumps(coefficients, sort_keys=True),
            }
        )
    return pd.DataFrame(rows)


def main(n_expid=1000, n_track=500):
    common.ensure_dirs()
    composite = pd.read_csv(OUT / "q2_composite_v2.csv")
    primary = common.fit_primary_acoustics(composite)
    acoustic_params = {call_type: primary[call_type]["params"] for call_type in common.CALL_ORDER}

    trials, pairs = build_trials(acoustic_params)
    trials.to_csv(OUT / "q2_behavior_trials_v2.csv", index=False)

    model_table, model_summary = fit_all_models(trials)
    model_table.to_csv(OUT / "q2_behavior_model_terms.csv", index=False)
    wide_models = wide_model_table(model_summary, model_table)
    wide_models.to_csv(OUT / "q2_behavior_models.csv", index=False)
    model_summary.to_csv(OUT / "q2_behavior_model_summary.csv", index=False)

    effects = build_effects_table(model_table, trials)
    gap_table, matched_ids = distance_gap_models(trials)
    gap_effects = []
    for row in gap_table.itertuples():
        if row.term == "intercept":
            continue
        effect = {
            "call": "call_vs_control",
            "fidelity": "within_call_fidelity",
            "group_log_z": "group_size_association",
            "pair_abs_gap_per_10m": "call_control_distance_gap_covariate",
        }.get(row.term, row.term)
        gap_effects.append(
            {
                "behavior": row.behavior,
                "behavior_label": BEHAVIOR_LABEL[row.behavior],
                "effect": effect,
                "model": row.model,
                "model_label": row.model,
                "term": row.term,
                "estimate": row.estimate,
                "se_expid": row.se_expid,
                "p_expid": row.p_expid,
                "ci_low_expid": row.estimate - 1.96 * row.se_expid,
                "ci_high_expid": row.estimate + 1.96 * row.se_expid,
                "se_track": np.nan,
                "p_track": np.nan,
                "ci_low_track": np.nan,
                "ci_high_track": np.nan,
                "odds_ratio": float(np.exp(np.clip(row.estimate, -40, 40))),
                "or_over_observed_F_range": np.nan,
                "observed_F_min": np.nan,
                "observed_F_max": np.nan,
                "n_rows": row.n_rows,
                "status": (
                    "identified_sensitivity"
                    if row.model.endswith("distance_matched")
                    else "identified_covariate"
                ),
                "note": row.note,
            }
        )
    effects = pd.concat([effects, pd.DataFrame(gap_effects)], ignore_index=True)
    effects.to_csv(OUT / "q2_behavior_effects.csv", index=False)

    gap_table.to_csv(OUT / "q2_distance_gap_sensitivity.csv", index=False)

    point_distances = point_distance_table(trials, model_table, acoustic_params)
    point_distances.to_csv(OUT / "q2_behavior_linked_distances_v2.csv", index=False)

    print(f"Joint cluster bootstrap: expID {n_expid} draws, track {n_track} draws")
    distance_boot, effect_boot = joint_bootstrap(
        composite,
        trials,
        primary,
        acoustic_params,
        n_expid=n_expid,
        n_track=n_track,
    )
    distance_boot.to_csv(OUT / "q2_behavior_joint_bootstrap_v2.csv", index=False)
    effect_boot.to_csv(OUT / "q2_behavior_effects_bootstrap.csv", index=False)

    joint_summary = summarize_joint_bootstrap(distance_boot, point_distances)
    joint_summary.to_csv(OUT / "q2_behavior_joint_summary_v2.csv", index=False)
    effect_summary = summarize_effect_bootstrap(effect_boot, model_table)
    effect_summary.to_csv(OUT / "q2_behavior_effects_summary.csv", index=False)

    reconciliation = q3_reconciliation(trials, point_distances)
    reconciliation.to_csv(OUT / "q2_behavior_link_reconciliation.csv", index=False)

    claims = data02_claim_checks(trials, pairs)
    claims.to_csv(OUT / "q2_data02_claim_checks.csv", index=False)
    candidate_bic = upstream_candidate_bic(trials)
    candidate_bic.to_csv(OUT / "q2_upstream_candidate_bic.csv", index=False)

    print("\nModel summary:")
    print(
        model_summary[
            ["behavior", "model", "n_rows", "n_parameters", "bic", "cv_log_loss", "cv_auc", "cv_auc_within_call"]
        ].to_string(index=False)
    )
    print("\nEffects (expID-clustered):")
    print(
        effects[
            [
                "behavior",
                "effect",
                "model",
                "estimate",
                "se_expid",
                "p_expid",
                "se_track",
                "p_track",
                "status",
            ]
        ]
        .dropna(subset=["estimate"])
        .to_string(index=False)
    )
    print("\nQ3 reconciliation:")
    print(
        reconciliation[
            [
                "behavior",
                "call_type",
                "q3_distance_or_per_m",
                "q3_distance_p",
                "q3_implied_50pct_distance_m",
                "q2_shipped_distance_m",
                "q2_call_indicator_distance_m",
                "q2_call_indicator_status",
            ]
        ].to_string(index=False)
    )
    print("\nDone.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--expid-draws", type=int, default=1000)
    parser.add_argument("--track-draws", type=int, default=500)
    args = parser.parse_args()
    main(n_expid=args.expid_draws, n_track=args.track_draws)
