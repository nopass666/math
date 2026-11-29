"""Acoustic k-profile sensitivity for the behavior-linked distances.

The joint behavior bootstrap refits the acoustic curve but stays on the
point-k branch.  This script quantifies the missing ridge uncertainty by
refitting the behavior model with fixed-k acoustic curves at the profile
bounds (k_low and the grid upper bound k=50 for unbounded mod/tv), then
recomputing the 30/50/70%-of-near distances.  It is an acoustic-mapping
sensitivity, not a replacement for the cluster bootstrap.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import q2_acoustic_v2 as acoustic  # noqa: E402
import q2_behavior_v2 as behavior  # noqa: E402
import q2_v2_common as common  # noqa: E402

OUT = common.PACKAGE_DIR


def fixed_params(composite, k, call_type):
    d, y, w = common.summary_arrays(composite, call_type)
    theta, sse = acoustic.fit_fixed_k_global(d, y, w, k)
    if theta is None:
        return None
    return common.logistic4_params(theta)


def scenario_params(composite, profile, scenario):
    params = {}
    for call_type in common.CALL_ORDER:
        row = profile[profile["call_type"] == call_type].iloc[0]
        if scenario == "point":
            primary = common.fit_primary_acoustics(composite)
            params[call_type] = primary[call_type]["params"]
        elif scenario == "k_low":
            params[call_type] = fixed_params(composite, float(row["k_low"]), call_type)
        else:
            k_high = (
                float(row["grid_high"])
                if bool(row["k_high_unbounded"])
                else float(row["k_high"])
            )
            params[call_type] = fixed_params(composite, k_high, call_type)
    return params


def main():
    common.ensure_dirs()
    composite = common.build_composite()
    profile = pd.read_csv(OUT / "q2_profile_k_v2.csv")
    primary = common.fit_primary_acoustics(composite)
    point_params = {ct: primary[ct]["params"] for ct in common.CALL_ORDER}

    scenarios = {
        "point": point_params,
        "k_low": scenario_params(composite, profile, "k_low"),
        "k_high": scenario_params(composite, profile, "k_high"),
    }
    # Reuse the primary point fit for the point scenario (scenario_params refits).
    scenarios["point"] = point_params

    trials_by_scenario = {}
    fits_by_scenario = {}
    for label, params in scenarios.items():
        trials, _ = behavior.build_trials(params)
        trials_by_scenario[label] = trials
        fits_by_scenario[label] = {}
        for behavior_name, column, _ in behavior.BEHAVIORS:
            data = trials.reset_index(drop=True)
            response = data[column].to_numpy(float)
            design, names = behavior.design_for(data, "call_indicator_F_group")
            fit = behavior.fit_logistic(design, response)
            fits_by_scenario[label][behavior_name] = {
                "beta": fit["beta"],
                "names": names,
            }

    rows = []
    point_trials = trials_by_scenario["point"]
    group_mean = float(point_trials["group_mean_log"].iloc[0])
    group_sd = float(point_trials["group_sd_log"].iloc[0])
    group_size = int(round(float(point_trials["Npenguins"].median())))
    for behavior_name, _, _ in behavior.BEHAVIORS:
        for call_type in common.CALL_ORDER:
            for criterion in (0.30, 0.50, 0.70):
                values = {}
                statuses = {}
                near_probability = {}
                for label in ("point", "k_low", "k_high"):
                    fit = fits_by_scenario[label][behavior_name]
                    result = behavior.behavior_distance(
                        fit["beta"],
                        fit["names"],
                        scenarios[label][call_type],
                        call_type,
                        group_size,
                        group_mean,
                        group_sd,
                        criterion,
                        has_call_indicator=True,
                    )
                    values[label] = result["distance_m"]
                    statuses[label] = result["status"]
                    near_probability[label] = result["near_probability"]
                finite = [v for v in values.values() if np.isfinite(v)]
                rows.append(
                    {
                        "behavior": behavior_name,
                        "model": "call_indicator_F_group",
                        "call_type": call_type,
                        "group_size": group_size,
                        "relative_response_criterion": criterion,
                        "point_distance_m": values["point"],
                        "k_low_distance_m": values["k_low"],
                        "k_high_distance_m": values["k_high"],
                        "range_low_m": min(finite) if finite else np.nan,
                        "range_high_m": max(finite) if finite else np.nan,
                        "point_status": statuses["point"],
                        "k_low_status": statuses["k_low"],
                        "k_high_status": statuses["k_high"],
                        "range_low_censored": statuses["k_low"] in (
                            "above_acoustic_ceiling",
                            "distance_below_5m",
                        ),
                        "range_high_censored": statuses["k_high"] in (
                            "below_acoustic_floor",
                            "distance_above_200m",
                        ),
                        "point_near_probability": near_probability["point"],
                        "note": (
                            "Acoustic k-profile sensitivity only: behavior model refitted "
                            "with fixed-k curves at k_low and k=50 (grid upper bound) for "
                            "unbounded mod/tv; joint-bootstrap sampling is not included."
                        ),
                    }
                )
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT / "q2_behavior_distance_k_sensitivity.csv", index=False)
    print("Wrote", OUT / "q2_behavior_distance_k_sensitivity.csv")
    selected = frame[
        (frame.group_size == 8) & np.isclose(frame.relative_response_criterion, 0.50)
    ]
    print(
        selected[
            [
                "behavior",
                "call_type",
                "point_distance_m",
                "k_low_distance_m",
                "k_high_distance_m",
                "range_low_m",
                "range_high_m",
                "range_high_censored",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
