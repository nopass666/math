from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

import q2_model_compare as q2


OUT = Path(__file__).with_name("q2_analysis")
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

CALL_ORDER = ["flat", "mod", "tv"]
CALL_LABEL = {
    "flat": "Flat",
    "mod": "Modulated",
    "tv": "Two-voice",
}
FAMILY_ORDER = ["spectrogram", "amplitude", "envelope"]
FAMILY_LABEL = {
    "spectrogram": "Spectrogram",
    "amplitude": "Amplitude spectrum",
    "envelope": "Envelope",
}
COLORS = {
    "flat": HexColor("#D55E00"),
    "mod": HexColor("#0072B2"),
    "tv": HexColor("#009E73"),
}
SCHEME_LABEL = {
    "equal_fisher": "Equal-weight Fisher-z",
    "complete_fisher": "Complete-case Fisher-z",
    "info_fisher": "Q1-information Fisher-z",
    "critic_arithmetic": "CRITIC arithmetic",
    "entropy_geometric": "Entropy geometric",
    "spectrogram_only": "Spectrogram only",
    "amplitude_only": "Amplitude only",
    "envelope_only": "Envelope only",
}
SCHEME_SHORT = {
    "equal_fisher": "Equal Fz",
    "complete_fisher": "Complete Fz",
    "info_fisher": "Q1 info Fz",
    "critic_arithmetic": "CRITIC",
    "entropy_geometric": "Entropy",
    "spectrogram_only": "Spectrogram",
    "amplitude_only": "Amplitude",
    "envelope_only": "Envelope",
}


def build_long_table() -> pd.DataFrame:
    rows = []
    for call_type, files in q2.CALL_FILES.items():
        for family, path in files.items():
            frame = pd.read_csv(path)
            for rep_id, (_, record) in enumerate(frame.iterrows()):
                for distance, column in zip(q2.DISTANCES, frame.columns):
                    rows.append(
                        {
                            "call_type": call_type,
                            "corr_family": family,
                            "rep_id": rep_id,
                            "distance_m": int(distance),
                            "correlation": record[column],
                        }
                    )
    return pd.DataFrame(rows)


def add_scheme_fidelities(composite: pd.DataFrame, long: pd.DataFrame):
    pivot = (
        long.pivot_table(
            index=["call_type", "rep_id", "distance_m"],
            columns="corr_family",
            values="correlation",
            aggfunc="first",
        )
        .reset_index()
        .rename_axis(None, axis=1)
    )
    for family in FAMILY_ORDER:
        if family not in pivot.columns:
            pivot[family] = np.nan

    composite = composite[
        ["call_type", "rep_id", "distance_m", "fidelity"]
    ].copy()
    merged = pivot.merge(
        composite,
        on=["call_type", "rep_id", "distance_m"],
        how="left",
        validate="one_to_one",
    )

    complete = merged.dropna(subset=FAMILY_ORDER).copy()
    correlation_matrix = complete[FAMILY_ORDER].corr()
    standard_deviation = complete[FAMILY_ORDER].std(ddof=1)
    critic_raw = standard_deviation * (1.0 - correlation_matrix).sum()
    critic = critic_raw / critic_raw.sum()

    entropy_weights = {}
    entropy_scores = {}
    for family in FAMILY_ORDER:
        values = merged[family].dropna().to_numpy(dtype=float)
        values = np.clip(values, 1e-9, None)
        probabilities = values / values.sum()
        entropy = -np.sum(
            probabilities * np.log(probabilities)
        ) / np.log(len(probabilities))
        dispersion = 1.0 - entropy
        entropy_scores[family] = dispersion
    normalization = sum(entropy_scores.values())
    for family in FAMILY_ORDER:
        entropy_weights[family] = entropy_scores[family] / normalization

    def row_fisher(row, strict=False):
        values = row[FAMILY_ORDER]
        if strict and values.isna().any():
            return np.nan
        values = values.dropna()
        if values.empty:
            return np.nan
        clipped = np.clip(values.astype(float), 1e-6, 1 - 1e-6)
        return float(np.tanh(np.arctanh(clipped).mean()))

    def row_arithmetic(row):
        values = row[FAMILY_ORDER]
        available = values.notna()
        if not available.any():
            return np.nan
        weights = np.array([critic[f] for f in FAMILY_ORDER])
        return float(
            np.sum(values[available].to_numpy(dtype=float) * weights[available])
            / weights[available].sum()
        )

    def row_geometric(row):
        values = row[FAMILY_ORDER]
        available = values.notna()
        if not available.any():
            return np.nan
        weights = np.array([entropy_weights[f] for f in FAMILY_ORDER])
        logs = np.log(np.clip(values[available].to_numpy(dtype=float), 1e-9, None))
        return float(np.exp(np.sum(weights[available] * logs) / weights[available].sum()))

    info_weights = np.array([0.416, 0.371, 0.213], dtype=float)

    def row_info_fisher(row):
        values = row[FAMILY_ORDER]
        available = values.notna()
        if not available.any():
            return np.nan
        z = np.arctanh(
            np.clip(values[available].to_numpy(dtype=float), 1e-6, 1 - 1e-6)
        )
        return float(
            np.tanh(
                np.sum(info_weights[available] * z)
                / info_weights[available].sum()
            )
        )

    merged["equal_fisher"] = merged["fidelity"]
    merged["complete_fisher"] = merged.apply(
        lambda row: row_fisher(row, strict=True), axis=1
    )
    merged["info_fisher"] = merged.apply(row_info_fisher, axis=1)
    merged["critic_arithmetic"] = merged.apply(row_arithmetic, axis=1)
    merged["entropy_geometric"] = merged.apply(row_geometric, axis=1)
    merged["spectrogram_only"] = merged["spectrogram"]
    merged["amplitude_only"] = merged["amplitude"]
    merged["envelope_only"] = merged["envelope"]

    weights = pd.DataFrame(
        {
            "family": FAMILY_ORDER,
            "equal": [1.0 / 3.0] * 3,
            "q1_information": info_weights,
            "critic": [float(critic[f]) for f in FAMILY_ORDER],
            "entropy": [float(entropy_weights[f]) for f in FAMILY_ORDER],
        }
    )
    return merged, weights


def fit_schemes(merged: pd.DataFrame):
    selected_params = pd.read_csv(OUT / "q2_selected_parameters.csv")
    base_theta = {}
    for _, row in selected_params.iterrows():
        params = json.loads(row["parameters_json"])
        low = params["L"]
        upper = params["U"]
        z_l = math.log((low / 0.95) / (1.0 - low / 0.95))
        fractional_upper = (upper - low) / (1.0 - low)
        z_u = math.log(fractional_upper / (1.0 - fractional_upper))
        z_k = math.log(params["k"])
        z_d = math.log(params["d50"] - 4.0)
        base_theta[row["call_type"]] = np.array([z_l, z_u, z_k, z_d])

    distance_rows = []
    parameter_rows = []
    for scheme in SCHEME_LABEL:
        for call_type in CALL_ORDER:
            subset = merged[merged["call_type"] == call_type]
            summary = (
                subset.groupby("distance_m")[scheme]
                .agg(["mean", "count"])
                .reindex(q2.DISTANCES)
            )
            valid = summary["mean"].notna().to_numpy()
            d = summary.index.to_numpy(dtype=float)[valid]
            y = summary["mean"].to_numpy(dtype=float)[valid]
            weights = summary["count"].to_numpy(dtype=float)[valid]
            weights = weights / weights.mean()
            fit = q2.fit_model(
                "logistic4",
                d,
                y,
                weights=weights,
                start_values=base_theta[call_type],
                n_random_starts=12,
                seed=55000 + int(sum(map(ord, scheme + call_type))),
            )
            parameter_rows.append(
                {
                    "scheme": scheme,
                    "call_type": call_type,
                    "parameters_json": json.dumps(
                        q2.parameter_dict("logistic4", fit["theta"]),
                        ensure_ascii=False,
                        sort_keys=True,
                    ),
                }
            )
            for threshold in q2.THRESHOLDS:
                distance, censored = q2.threshold_distance(
                    fit["theta"], "logistic4", threshold
                )
                distance_rows.append(
                    {
                        "scheme": scheme,
                        "call_type": call_type,
                        "threshold": threshold,
                        "distance_m": distance,
                        "right_censored": censored,
                    }
                )
    return pd.DataFrame(distance_rows), pd.DataFrame(parameter_rows)


def make_rank_stability(sensitivity_distances: pd.DataFrame):
    rows = []
    for (scheme, threshold), group in sensitivity_distances.groupby(
        ["scheme", "threshold"]
    ):
        ordered = group.sort_values("distance_m", ascending=False)
        ranks = {
            row.call_type: rank
            for rank, row in enumerate(ordered.itertuples(), start=1)
        }
        order_labels = [
            f"{row.call_type}[<4]" if pd.isna(row.distance_m) else row.call_type
            for row in ordered.itertuples()
        ]
        rows.append(
            {
                "scheme": scheme,
                "threshold": threshold,
                "first": (
                    ordered.iloc[0]["call_type"]
                    if pd.notna(ordered.iloc[0]["distance_m"])
                    else "unreachable"
                ),
                "order": " > ".join(order_labels),
                "flat_rank": ranks["flat"],
                "mod_rank": ranks["mod"],
                "tv_rank": ranks["tv"],
            }
        )
    return pd.DataFrame(rows)


def logistic_theta_from_params(parameters):
    low = float(parameters["L"])
    upper = float(parameters["U"])
    z_l = math.log((low / 0.95) / (1.0 - low / 0.95))
    fractional_upper = (upper - low) / (1.0 - low)
    z_u = math.log(fractional_upper / (1.0 - fractional_upper))
    return np.array(
        [
            z_l,
            z_u,
            math.log(float(parameters["k"])),
            math.log(float(parameters["d50"]) - 4.0),
        ]
    )


def make_model_form_uncertainty(all_model_distances: pd.DataFrame):
    selected = ["logistic4", "hill4", "weibull4"]
    rows = []
    for (call_type, threshold), group in all_model_distances[
        all_model_distances["model"].isin(selected)
    ].groupby(["call_type", "threshold"]):
        main = group[group["model"] == "logistic4"]["distance_m"].iloc[0]
        valid = group["distance_m"].dropna()
        rows.append(
            {
                "call_type": call_type,
                "threshold": threshold,
                "logistic_distance_m": main,
                "range_low_m": float(valid.min()),
                "range_high_m": float(valid.max()),
                "models_compared": ", ".join(
                    sorted(group["model"].unique())
                ),
            }
        )
    return pd.DataFrame(rows).sort_values(
        ["threshold", "call_type"]
    ).reset_index(drop=True)


def make_transition_evidence(long: pd.DataFrame):
    rows = []
    for call_type in CALL_ORDER:
        subset = long[
            (long["call_type"] == call_type)
            & (long["distance_m"].isin([64, 128, 256]))
        ]
        values = (
            subset.groupby("distance_m")["correlation"]
            .agg(["mean", "std", "count"])
            .reindex([64, 128, 256])
        )
        for distance, row in values.iterrows():
            rows.append(
                {
                    "call_type": call_type,
                    "distance_m": distance,
                    "mean_correlation": row["mean"],
                    "sd_correlation": row["std"],
                    "n_correlation_values": int(row["count"]),
                }
            )
    return pd.DataFrame(rows)


def fit_logistic_fixed_logk(d, y, weights, theta, log_k, n_starts=4, seed=0):
    rng = np.random.default_rng(seed)
    free_indices = [0, 1, 3]
    base = theta.copy()
    base[2] = log_k
    starts = [base]
    for _ in range(n_starts):
        candidate = base.copy()
        candidate[free_indices] += rng.normal(scale=0.35, size=3)
        starts.append(candidate)

    best = None
    best_sse = np.inf
    for start in starts:
        current = start.copy()
        current[2] = log_k
        damping = 1e-2
        for _ in range(100):
            prediction = q2.model_predict("logistic4", current, d)
            residual = prediction - y
            sse = float(np.sum(weights * residual**2))
            jacobian = np.empty((len(d), len(free_indices)))
            for column, parameter_index in enumerate(free_indices):
                step = 1e-5 * (1 + abs(current[parameter_index]))
                plus = current.copy()
                minus = current.copy()
                plus[parameter_index] += step
                minus[parameter_index] -= step
                jacobian[:, column] = (
                    q2.model_predict("logistic4", plus, d)
                    - q2.model_predict("logistic4", minus, d)
                ) / (2 * step)
            jtw = jacobian.T @ (weights[:, None] * jacobian)
            gradient = jacobian.T @ (weights * residual)
            diagonal = np.maximum(np.diag(jtw), 1e-10)
            accepted = False
            for _ in range(12):
                try:
                    step_vector = np.linalg.solve(
                        jtw + damping * np.diag(diagonal), -gradient
                    )
                except np.linalg.LinAlgError:
                    step_vector = -gradient / diagonal
                candidate = current.copy()
                candidate[free_indices] += np.clip(step_vector, -2, 2)
                candidate[2] = log_k
                candidate_prediction = q2.model_predict(
                    "logistic4", candidate, d
                )
                candidate_sse = float(
                    np.sum(weights * (candidate_prediction - y) ** 2)
                )
                if candidate_sse < sse:
                    current = candidate
                    sse = candidate_sse
                    damping = max(damping / 3, 1e-10)
                    accepted = True
                    break
                damping *= 8
            if not accepted:
                break
        final_prediction = q2.model_predict("logistic4", current, d)
        final_sse = float(
            np.sum(weights * (final_prediction - y) ** 2)
        )
        if final_sse < best_sse:
            best_sse = final_sse
            best = current.copy()
    return best, best_sse


def make_profile_k_table(composite: pd.DataFrame, selected_parameters: pd.DataFrame):
    rows = []
    for _, parameter_row in selected_parameters.iterrows():
        call_type = parameter_row["call_type"]
        parameters = json.loads(parameter_row["parameters_json"])
        theta = logistic_theta_from_params(parameters)
        subset = composite[composite["call_type"] == call_type]
        summary = (
            subset.groupby("distance_m")["fidelity"]
            .agg(["mean", "count"])
            .reindex(q2.DISTANCES)
        )
        d = summary.index.to_numpy(dtype=float)
        y = summary["mean"].to_numpy(dtype=float)
        weights = summary["count"].to_numpy(dtype=float)
        weights = weights / weights.mean()

        logk_grid = np.linspace(math.log(0.005), math.log(2.0), 90)
        profile = []
        for index, log_k in enumerate(logk_grid):
            _, sse = fit_logistic_fixed_logk(
                d,
                y,
                weights,
                theta,
                log_k,
                n_starts=3,
                seed=71000 + index + int(sum(map(ord, call_type))),
            )
            profile.append(sse)
        profile = np.asarray(profile)
        min_index = int(np.argmin(profile))
        min_sse = float(profile[min_index])
        f_critical = 10.128
        criterion = min_sse * (1.0 + f_critical / (len(d) - 4))
        valid = logk_grid[profile <= criterion]
        rows.append(
            {
                "call_type": call_type,
                "k_mle": float(parameters["k"]),
                "k_low": float(np.exp(valid.min())),
                "k_high": float(np.exp(valid.max())),
                "min_sse": min_sse,
                "interval_criterion": criterion,
                "grid_low": 0.005,
                "grid_high": 2.0,
                "touches_grid_boundary": bool(
                    valid.min() <= logk_grid[0] + 1e-9
                    or valid.max() >= logk_grid[-1] - 1e-9
                ),
            }
        )
    return pd.DataFrame(rows)


def curve_from_parameters(model, parameters, grid):
    if model == "logistic4":
        return parameters["L"] + (
            parameters["U"] - parameters["L"]
        ) / (
            1
            + np.exp(
                np.clip(
                    parameters["k"] * (grid - parameters["d50"]),
                    -50,
                    50,
                )
            )
        )
    if model == "hill4":
        ratio = np.clip((grid - 4.0) / parameters["scale_from_4m"], 0, 1e12)
        return parameters["L"] + (
            parameters["U"] - parameters["L"]
        ) / (1 + ratio ** parameters["b"])
    if model == "weibull4":
        return parameters["L"] + (
            parameters["U"] - parameters["L"]
        ) * np.exp(
            -((grid - 4.0) / parameters["scale"]) ** parameters["b"]
        )
    raise ValueError(model)


def draw_axis(c, x0, y0, width, height):
    c.setStrokeColor(HexColor("#333333"))
    c.setLineWidth(0.8)
    c.line(x0, y0, x0, y0 + height)
    c.line(x0, y0, x0 + width, y0)


def y_map(value, y0, height, ymin=0.0, ymax=1.0):
    return y0 + (value - ymin) / (ymax - ymin) * height


def log_x_map(value, x0, width, dmin=4.0, dmax=256.0):
    return x0 + (
        math.log(value / dmin) / math.log(dmax / dmin)
    ) * width


def draw_errorbar(c, x, y, low, high, color, cap=3.0):
    c.setStrokeColor(color)
    c.setLineWidth(1.0)
    c.line(x, low, x, high)
    c.line(x - cap, low, x + cap, low)
    c.line(x - cap, high, x + cap, high)


def make_figure_f4(long: pd.DataFrame):
    path = FIG / "F4_signal_correlations.pdf"
    page_w, page_h = 10.2 * inch, 9.0 * inch
    c = canvas.Canvas(str(path), pagesize=(page_w, page_h))
    c.setTitle("F4 Signal correlations by call type and acoustic representation")

    left, right, bottom, top = 0.8 * inch, 0.35 * inch, 0.65 * inch, 0.63 * inch
    gap_x, gap_y = 0.26 * inch, 0.34 * inch
    panel_w = (page_w - left - right - 2 * gap_x) / 3
    panel_h = (page_h - bottom - top - 2 * gap_y) / 3

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(left, page_h - 0.35 * inch, "Correlation of calls at each recording distance")

    for row_idx, call_type in enumerate(CALL_ORDER):
        for col_idx, family in enumerate(FAMILY_ORDER):
            x0 = left + col_idx * (panel_w + gap_x)
            y0 = bottom + (2 - row_idx) * (panel_h + gap_y)
            draw_axis(c, x0, y0, panel_w, panel_h)

            for ytick in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
                y = y_map(ytick, y0, panel_h)
                c.setStrokeColor(HexColor("#E5E7EB"))
                c.setLineWidth(0.4)
                c.line(x0, y, x0 + panel_w, y)
                if col_idx == 0:
                    c.setFillColor(colors.black)
                    c.setFont("Helvetica", 7.5)
                    c.drawRightString(x0 - 5, y - 2, f"{ytick:.1f}")

            for dtick in (4, 16, 64, 256):
                x = log_x_map(dtick, x0, panel_w)
                c.setStrokeColor(HexColor("#D1D5DB"))
                c.setLineWidth(0.4)
                c.line(x, y0, x, y0 + panel_h)
                if row_idx == 2:
                    c.setFillColor(colors.black)
                    c.setFont("Helvetica", 7.5)
                    if dtick == 4:
                        c.drawString(x + 3, y0 - 12, str(dtick))
                    elif dtick == 256:
                        c.drawRightString(x - 3, y0 - 12, str(dtick))
                    else:
                        c.drawCentredString(x, y0 - 12, str(dtick))

            values = long[
                (long["call_type"] == call_type)
                & (long["corr_family"] == family)
            ]
            summary = values.groupby("distance_m")["correlation"].agg(
                ["mean", "std"]
            )
            color = COLORS[call_type]
            previous = None
            for distance, row in summary.iterrows():
                x = log_x_map(float(distance), x0, panel_w)
                y = y_map(float(row["mean"]), y0, panel_h)
                sd = float(row["std"])
                low = y_map(max(0.0, float(row["mean"]) - sd), y0, panel_h)
                high = y_map(min(1.0, float(row["mean"]) + sd), y0, panel_h)
                draw_errorbar(c, x, y, low, high, color)
                c.setFillColor(color)
                c.circle(x, y, 2.5, fill=1, stroke=0)
                if previous is not None:
                    c.setStrokeColor(color)
                    c.setLineWidth(1.2)
                    c.line(previous[0], previous[1], x, y)
                previous = (x, y)

            c.setFillColor(colors.black)
            c.setFont("Helvetica-Bold", 8.2)
            c.drawCentredString(
                x0 + panel_w / 2,
                y0 + panel_h + 8,
                f"{CALL_LABEL[call_type]} - {FAMILY_LABEL[family]}",
            )

    c.setFont("Helvetica", 9)
    c.saveState()
    c.translate(0.28 * inch, page_h / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "Correlation with 1 m reference")
    c.restoreState()
    c.drawCentredString(
        page_w / 2,
        0.25 * inch,
        "Distance (m, logarithmic scale)",
    )
    c.save()


def make_figure_f5(distance_summary: pd.DataFrame, selected_parameters: pd.DataFrame):
    path = FIG / "F5_composite_fidelity_fit.pdf"
    page_w, page_h = 9.2 * inch, 6.4 * inch
    c = canvas.Canvas(str(path), pagesize=(page_w, page_h))
    c.setTitle("F5 Composite acoustic fidelity and fitted degradation models")

    left, right, bottom, top = 0.9 * inch, 0.35 * inch, 0.75 * inch, 0.92 * inch
    width = page_w - left - right
    height = page_h - bottom - top
    draw_axis(c, left, bottom, width, height)

    for ytick in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        y = y_map(ytick, bottom, height)
        c.setStrokeColor(HexColor("#E5E7EB"))
        c.setLineWidth(0.5)
        c.line(left, y, left + width, y)
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 8)
        c.drawRightString(left - 7, y - 2, f"{ytick:.1f}")

    for dtick in (4, 8, 16, 32, 64, 128, 256):
        x = log_x_map(dtick, left, width)
        c.setStrokeColor(HexColor("#E5E7EB"))
        c.setLineWidth(0.4)
        c.line(x, bottom, x, bottom + height)
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 8)
        c.drawCentredString(x, bottom - 15, str(dtick))

    threshold_labels = {0.50: "Potential", 0.60: "Recognition", 0.70: "Reliable"}
    for threshold in q2.THRESHOLDS:
        y = y_map(threshold, bottom, height)
        c.setStrokeColor(HexColor("#6B7280"))
        c.setDash(4, 3)
        c.setLineWidth(0.8)
        c.line(left, y, left + width, y)
        c.setDash()
        c.setFillColor(HexColor("#4B5563"))
        c.setFont("Helvetica", 7.5)
        c.drawRightString(
            left + width - 4,
            y + 4,
            f"{threshold:.2f} {threshold_labels[threshold]}",
        )

    grid = np.linspace(4.0, 256.0, 400)
    legend_y = page_h - 0.62 * inch
    legend_x = left
    for idx, call_type in enumerate(CALL_ORDER):
        params = json.loads(
            selected_parameters.loc[
                selected_parameters["call_type"] == call_type, "parameters_json"
            ].iloc[0]
        )
        low = params["L"]
        upper = params["U"]
        d50 = params["d50"]
        slope = params["k"]
        values = (
            1.0
            + np.exp(np.clip(slope * (grid - d50), -50.0, 50.0))
        )
        prediction = low + (upper - low) / values

        color = COLORS[call_type]
        c.setStrokeColor(color)
        c.setLineWidth(2.0)
        path_obj = c.beginPath()
        path_obj.moveTo(
            log_x_map(grid[0], left, width),
            y_map(prediction[0], bottom, height),
        )
        for distance, value in zip(grid[1:], prediction[1:]):
            path_obj.lineTo(
                log_x_map(distance, left, width),
                y_map(value, bottom, height),
            )
        c.drawPath(path_obj)

        observed = distance_summary[
            distance_summary["call_type"] == call_type
        ].sort_values("distance_m")
        for row in observed.itertuples():
            x = log_x_map(row.distance_m, left, width)
            y = y_map(row.mean_fidelity, bottom, height)
            low_y = y_map(
                max(0.0, row.mean_fidelity - row.sd_fidelity),
                bottom,
                height,
            )
            high_y = y_map(
                min(1.0, row.mean_fidelity + row.sd_fidelity),
                bottom,
                height,
            )
            draw_errorbar(c, x, y, low_y, high_y, color)
            c.setFillColor(colors.white)
            c.setStrokeColor(color)
            c.setLineWidth(1.0)
            c.circle(x, y, 3.2, fill=1, stroke=1)

        c.setFillColor(color)
        c.rect(legend_x, legend_y, 12, 5, fill=1, stroke=0)
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 8)
        c.drawString(legend_x + 16, legend_y - 1, CALL_LABEL[call_type])
        legend_x += 1.35 * inch

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(left, page_h - 0.28 * inch, "Composite acoustic fidelity and fitted logistic curves")
    c.setFont("Helvetica", 9)
    c.saveState()
    c.translate(0.3 * inch, bottom + height / 2)
    c.rotate(90)
    c.drawCentredString(0, 0, "Composite acoustic fidelity")
    c.restoreState()
    c.drawCentredString(page_w / 2, 0.27 * inch, "Distance (m, logarithmic scale)")
    c.save()


def make_figure_f6(distance_table: pd.DataFrame):
    path = FIG / "F6_effective_distance_forest.pdf"
    page_w, page_h = 9.2 * inch, 6.8 * inch
    c = canvas.Canvas(str(path), pagesize=(page_w, page_h))
    c.setTitle("F6 Effective communication distance with uncertainty")

    left, right, bottom, top = 1.55 * inch, 0.45 * inch, 0.7 * inch, 0.65 * inch
    width = page_w - left - right
    height = page_h - bottom - top
    xmin, xmax = 0.0, 270.0

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(left, page_h - 0.35 * inch, "Effective communication distance by recognition threshold")

    for xtick in range(0, 251, 50):
        x = left + (xtick - xmin) / (xmax - xmin) * width
        c.setStrokeColor(HexColor("#E5E7EB"))
        c.setLineWidth(0.5)
        c.line(x, bottom, x, bottom + height)
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 8)
        c.drawCentredString(x, bottom - 15, str(xtick))

    ordered_rows = []
    for threshold in (0.7, 0.6, 0.5):
        for call_type in CALL_ORDER:
            row = distance_table[
                (distance_table["threshold"] == threshold)
                & (distance_table["call_type"] == call_type)
            ].iloc[0]
            ordered_rows.append(row)

    row_gap = height / (len(ordered_rows) + 0.4)
    for index, row in enumerate(ordered_rows):
        y = bottom + height - (index + 0.75) * row_gap
        color = COLORS[row.call_type]
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 8.0)
        c.drawRightString(
            left - 8,
            y - 2,
            f"{CALL_LABEL[row.call_type]} | {row.threshold:.2f}",
        )
        c.setStrokeColor(HexColor("#D1D5DB"))
        c.setLineWidth(0.5)
        c.line(left, y, left + width, y)

        x_low = left + (row.ci_low - xmin) / (xmax - xmin) * width
        x_high = left + (min(row.ci_high, 256.0) - xmin) / (xmax - xmin) * width
        x_mid = left + (row.distance_m - xmin) / (xmax - xmin) * width
        c.setStrokeColor(color)
        c.setLineWidth(1.8)
        c.line(x_low, y, x_high, y)
        c.line(x_low, y - 4, x_low, y + 4)
        if row.ci_high_censored:
            arrow_x = left + (260.0 - xmin) / (xmax - xmin) * width
            c.line(x_high, y, arrow_x, y)
            c.setFillColor(color)
            c.setFont("Helvetica-Bold", 8)
            c.drawString(arrow_x + 2, y - 2, ">=256")
        else:
            c.line(x_high, y - 4, x_high, y + 4)
        c.setFillColor(color)
        c.circle(x_mid, y, 4.0, fill=1, stroke=0)

    c.setFont("Helvetica", 9)
    c.drawCentredString(page_w / 2, 0.27 * inch, "Effective distance (m)")
    c.save()


def make_figure_f7(sensitivity_distances: pd.DataFrame):
    path = FIG / "F7_weight_sensitivity.pdf"
    page_w, page_h = 10.4 * inch, 7.4 * inch
    c = canvas.Canvas(str(path), pagesize=(page_w, page_h))
    c.setTitle("F7 Sensitivity of effective distance to fidelity weighting")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(0.65 * inch, page_h - 0.35 * inch, "Sensitivity to the fidelity weighting scheme")

    legend_x = 0.65 * inch
    for call_type in CALL_ORDER:
        c.setFillColor(COLORS[call_type])
        c.circle(legend_x, page_h - 0.62 * inch, 3.5, fill=1, stroke=0)
        c.setFillColor(colors.black)
        c.setFont("Helvetica", 8)
        c.drawString(legend_x + 7, page_h - 0.64 * inch, CALL_LABEL[call_type])
        legend_x += 1.35 * inch

    panel_left, panel_right = 1.2 * inch, 0.25 * inch
    panel_bottom, panel_top = 0.6 * inch, 0.95 * inch
    gap = 0.22 * inch
    panel_w = (page_w - panel_left - panel_right - 2 * gap) / 3
    panel_h = page_h - panel_bottom - panel_top
    schemes = list(SCHEME_LABEL)

    for panel_index, threshold in enumerate(q2.THRESHOLDS):
        x0 = panel_left + panel_index * (panel_w + gap)
        y0 = panel_bottom
        draw_axis(c, x0, y0, panel_w, panel_h)
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 10)
        c.drawCentredString(x0 + panel_w / 2, y0 + panel_h + 8, f"Threshold = {threshold:.2f}")

        for xtick in (0, 100, 200):
            x = x0 + xtick / 270.0 * panel_w
            c.setStrokeColor(HexColor("#E5E7EB"))
            c.setLineWidth(0.5)
            c.line(x, y0, x, y0 + panel_h)
            c.setFillColor(colors.black)
            c.setFont("Helvetica", 7)
            c.drawCentredString(x, y0 - 12, str(xtick))

        for scheme_index, scheme in enumerate(schemes):
            y_row = y0 + panel_h - (scheme_index + 0.8) * (
                panel_h / (len(schemes) + 0.2)
            )
            c.setStrokeColor(HexColor("#E5E7EB"))
            c.setLineWidth(0.4)
            c.line(x0, y_row, x0 + panel_w, y_row)
            if panel_index == 0:
                c.setFillColor(colors.black)
                c.setFont("Helvetica", 7)
                c.drawRightString(x0 - 6, y_row - 2, SCHEME_SHORT[scheme])

            for type_index, call_type in enumerate(CALL_ORDER):
                value = sensitivity_distances[
                    (sensitivity_distances["scheme"] == scheme)
                    & (sensitivity_distances["threshold"] == threshold)
                    & (sensitivity_distances["call_type"] == call_type)
                ]["distance_m"].iloc[0]
                y = y_row + (1 - type_index) * 2.0
                if pd.isna(value):
                    marker_x = x0 + 4.0 + type_index * 5.5
                    c.setStrokeColor(COLORS[call_type])
                    c.setLineWidth(1.4)
                    c.line(marker_x - 2.5, y - 2.5, marker_x + 2.5, y + 2.5)
                    c.line(marker_x - 2.5, y + 2.5, marker_x + 2.5, y - 2.5)
                    if panel_index == len(q2.THRESHOLDS) - 1 and type_index == 0:
                        c.setFillColor(HexColor("#4B5563"))
                        c.setFont("Helvetica", 6.5)
                        c.drawString(x0 + 25, y - 2, "<4")
                    continue
                x = x0 + min(float(value), 270.0) / 270.0 * panel_w
                c.setFillColor(COLORS[call_type])
                c.circle(x, y, 2.8, fill=1, stroke=0)

    c.setFont("Helvetica", 8)
    c.drawCentredString(page_w / 2, 0.23 * inch, "Effective distance (m)")
    c.setFont("Helvetica", 6.8)
    c.drawRightString(
        page_w - 0.25 * inch,
        0.23 * inch,
        "X = threshold not reached at 4 m",
    )
    c.save()


def make_figure_f8(distance_summary: pd.DataFrame, comparison: pd.DataFrame):
    path = FIG / "F8_model_form_uncertainty.pdf"
    page_w, page_h = 10.2 * inch, 7.1 * inch
    c = canvas.Canvas(str(path), pagesize=(page_w, page_h))
    c.setTitle("F8 Model-form uncertainty in telemetry decay")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(0.65 * inch, page_h - 0.34 * inch, "Model-form uncertainty in fidelity decay")

    panel_left, panel_right = 0.65 * inch, 0.25 * inch
    panel_bottom, panel_top = 0.65 * inch, 0.8 * inch
    gap = 0.24 * inch
    panel_w = (page_w - panel_left - panel_right - 2 * gap) / 3
    panel_h = page_h - panel_bottom - panel_top
    grid = np.linspace(4.0, 256.0, 500)
    models = ["logistic4", "hill4", "weibull4"]

    for panel_index, call_type in enumerate(CALL_ORDER):
        x0 = panel_left + panel_index * (panel_w + gap)
        y0 = panel_bottom
        draw_axis(c, x0, y0, panel_w, panel_h)
        color = COLORS[call_type]

        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 9.5)
        c.drawCentredString(
            x0 + panel_w / 2,
            y0 + panel_h + 9,
            CALL_LABEL[call_type],
        )

        for ytick in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
            y = y_map(ytick, y0, panel_h)
            c.setStrokeColor(HexColor("#E5E7EB"))
            c.setLineWidth(0.4)
            c.line(x0, y, x0 + panel_w, y)
            if panel_index == 0:
                c.setFillColor(colors.black)
                c.setFont("Helvetica", 7)
                c.drawRightString(x0 - 5, y - 2, f"{ytick:.1f}")

        for dtick in (4, 16, 64, 256):
            x = log_x_map(dtick, x0, panel_w)
            c.setStrokeColor(HexColor("#E5E7EB"))
            c.setLineWidth(0.4)
            c.line(x, y0, x, y0 + panel_h)
            c.setFillColor(colors.black)
            c.setFont("Helvetica", 6.8)
            c.drawCentredString(x, y0 - 12, str(dtick))

        for threshold in q2.THRESHOLDS:
            y = y_map(threshold, y0, panel_h)
            c.setStrokeColor(HexColor("#9CA3AF"))
            c.setDash(3, 3)
            c.line(x0, y, x0 + panel_w, y)
            c.setDash()

        curves = {}
        for model in models:
            row = comparison[
                (comparison["call_type"] == call_type)
                & (comparison["model"] == model)
            ].iloc[0]
            curves[model] = curve_from_parameters(
                model, json.loads(row["parameters_json"]), grid
            )
        low_curve = np.minimum.reduce(list(curves.values()))
        high_curve = np.maximum.reduce(list(curves.values()))

        c.setFillColor(color)
        c.setFillAlpha(0.13)
        band = c.beginPath()
        band.moveTo(
            log_x_map(grid[0], x0, panel_w),
            y_map(low_curve[0], y0, panel_h),
        )
        for distance, value in zip(grid[1:], low_curve[1:]):
            band.lineTo(
                log_x_map(distance, x0, panel_w),
                y_map(value, y0, panel_h),
            )
        for distance, value in zip(grid[::-1], high_curve[::-1]):
            band.lineTo(
                log_x_map(distance, x0, panel_w),
                y_map(value, y0, panel_h),
            )
        band.close()
        c.drawPath(band, fill=1, stroke=0)
        c.setFillAlpha(1)

        styles = {
            "logistic4": (1.8, None),
            "hill4": (1.0, (5, 3)),
            "weibull4": (1.0, (2, 2)),
        }
        for model in models:
            c.setStrokeColor(color)
            c.setLineWidth(styles[model][0])
            if styles[model][1] is not None:
                c.setDash(*styles[model][1])
            curve = curves[model]
            line = c.beginPath()
            line.moveTo(
                log_x_map(grid[0], x0, panel_w),
                y_map(curve[0], y0, panel_h),
            )
            for distance, value in zip(grid[1:], curve[1:]):
                line.lineTo(
                    log_x_map(distance, x0, panel_w),
                    y_map(value, y0, panel_h),
                )
            c.drawPath(line, fill=0, stroke=1)
            c.setDash()

        observed = distance_summary[
            distance_summary["call_type"] == call_type
        ]
        for row in observed.itertuples():
            x = log_x_map(row.distance_m, x0, panel_w)
            y = y_map(row.mean_fidelity, y0, panel_h)
            c.setFillColor(color)
            c.circle(x, y, 2.4, fill=1, stroke=0)

    c.setFont("Helvetica", 8)
    c.drawCentredString(page_w / 2, 0.23 * inch, "Distance (m, logarithmic scale)")
    c.setFont("Helvetica", 7)
    c.setFillColor(colors.black)
    c.drawString(panel_left, page_h - 0.55 * inch, "Solid: logistic (main); dashed: Hill; dotted: Weibull; band: min-max range")
    c.save()


def main():
    composite = q2.build_composite()
    long = build_long_table()
    long.to_csv(OUT / "q2_long.csv", index=False)

    merged, weights = add_scheme_fidelities(composite, long)
    merged.to_csv(OUT / "q2_composite_weighted.csv", index=False)
    weights.to_csv(OUT / "q2_weight_schemes.csv", index=False)

    sensitivity_distances, sensitivity_parameters = fit_schemes(merged)
    sensitivity_distances.to_csv(
        OUT / "q2_sensitivity_distances.csv", index=False
    )
    sensitivity_parameters.to_csv(
        OUT / "q2_sensitivity_parameters.csv", index=False
    )
    rank_stability = make_rank_stability(sensitivity_distances)
    rank_stability.to_csv(OUT / "q2_rank_stability.csv", index=False)

    distance_summary = pd.read_csv(OUT / "q2_distance_summary.csv")
    model_summary = pd.read_csv(OUT / "q2_model_global_summary.csv")
    comparison = pd.read_csv(OUT / "q2_model_comparison.csv")
    params = pd.read_csv(OUT / "q2_selected_parameters.csv")
    distance_table = pd.read_csv(OUT / "q2_distance_table.csv")
    ranking = pd.read_csv(OUT / "q2_ranking.csv")
    all_model_distances = pd.read_csv(OUT / "q2_all_model_distances.csv")

    model_uncertainty = make_model_form_uncertainty(all_model_distances)
    model_uncertainty.to_csv(OUT / "q2_model_uncertainty.csv", index=False)
    transition_evidence = make_transition_evidence(long)
    transition_evidence.to_csv(
        OUT / "q2_transition_evidence.csv", index=False
    )
    profile_k = make_profile_k_table(composite, params)
    profile_k.to_csv(OUT / "q2_profile_k.csv", index=False)

    make_figure_f4(long)
    make_figure_f5(distance_summary, params)
    make_figure_f6(distance_table)
    make_figure_f7(sensitivity_distances)
    make_figure_f8(distance_summary, comparison)
    print("Q2 complete analysis generated.")
    print(sensitivity_distances.to_string(index=False))


if __name__ == "__main__":
    main()
