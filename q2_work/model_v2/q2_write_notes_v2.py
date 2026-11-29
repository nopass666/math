"""Generate q2_model_notes_v2.md from the v2 CSVs (README-ready summary)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import q2_v2_common as common  # noqa: E402

OUT = common.PACKAGE_DIR


def md(
    frame: pd.DataFrame,
    columns: list[str],
    rename: dict | None = None,
    disable_numparse: bool = False,
) -> str:
    subset = frame[columns].copy()
    if rename:
        subset = subset.rename(columns=rename)
    return subset.to_markdown(
        index=False, floatfmt=".3f", disable_numparse=disable_numparse
    )


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(OUT / name)


def fmt(value, digits=2):
    if value is None or (isinstance(value, float) and not np.isfinite(value)):
        return "NA"
    return f"{value:.{digits}f}"


def main():
    distance = read("q2_distance_table_v2.csv")
    params = read("q2_selected_parameters_v2.csv")
    observed_256 = json.loads((OUT / "q2_observed_256m.json").read_text())
    profile_ranges = read("q2_profile_distance_ranges.csv")
    model_summary = read("q2_behavior_model_summary.csv")
    effects = read("q2_behavior_effects.csv")
    linked = read("q2_behavior_linked_distances_v2.csv")
    reconciliation = read("q2_behavior_link_reconciliation.csv")
    data02_claims = read("q2_data02_claim_checks.csv")
    claim_checks = read("q2_claim_checks.csv")
    joint_summary = read("q2_behavior_joint_summary_v2.csv")
    gap = read("q2_distance_gap_sensitivity.csv")
    candidate_bic = read("q2_upstream_candidate_bic.csv")
    q3_all = pd.read_csv(common.DERIVED_DIR / "q3_logit.csv")
    q3_any = q3_all[(q3_all["model"] == "B_flat_ref") & (q3_all["behavior"] == "any")]
    q3_mod = q3_any[q3_any["term"] == "CallType=mod"].iloc[0]
    q3_tv = q3_any[q3_any["term"] == "CallType=tv"].iloc[0]
    model_forms = read("q2_model_form_distances_v2.csv")
    k_sensitivity = (
        read("q2_behavior_distance_k_sensitivity.csv")
        if (OUT / "q2_behavior_distance_k_sensitivity.csv").exists()
        else pd.DataFrame()
    )

    def effect_row(behavior, effect, model):
        row = effects[
            (effects["behavior"] == behavior)
            & (effects["effect"] == effect)
            & (effects["model"] == model)
        ]
        return row.iloc[0] if len(row) else None

    def or_ci(row):
        return (
            f"{np.exp(row['estimate']):.2f} "
            f"({np.exp(row['ci_low_expid']):.2f}-{np.exp(row['ci_high_expid']):.2f})"
        )

    lines = []
    lines.append("# Q2 model v2 - corrected acoustic and behavior-linked package")
    lines.append("")
    lines.append(
        "Sub-agent: Q2-F. Scope: fix the inference of the upstream behavior-linked "
        "Q2 package while keeping the four-parameter logistic as the primary acoustic "
        "model. The original `q2 yazeli/` scripts and the raw data are unmodified."
    )
    lines.append("")
    lines.append("## How to run")
    lines.append("")
    lines.append("```text")
    lines.append(
        "C:\\ProgramData\\Anaconda3\\python.exe -I "
        "<repo>/q2_work/model_v2/run_all.py"
    )
    lines.append("```")
    lines.append("")
    lines.append(
        "All paths are derived from `Path(__file__).resolve().parents[1]`; the package "
        "does not use the original hard-coded `E:\\...\\date` DATA_DIR. Inputs are "
        "`2026APMCM_C_Q1Q3/data/raw/Data03-11*.csv`, `Data02_*.csv`, and "
        "`2026APMCM_C_Q1Q3/data_derived/q3_logit.csv` (Q3, read-only)."
    )
    lines.append("")
    lines.append("## README-ready summary")
    lines.append("")
    # Key numbers pulled from the tables.
    d = {
        (r.call_type, round(r.threshold, 2)): r for r in distance.itertuples()
    }
    def dist_text(ct, th):
        r = d[(ct, th)]
        return (
            f"{r.point_distance_m:.1f} m (same-estimator 95% CI "
            f"{r.ci_low_m:.1f}-{r.ci_high_m:.1f}; k-profile "
            f"{r.profile_distance_low_m:.1f}-{r.profile_distance_high_m:.1f}; "
            f"model-form {r.model_form_low_m:.1f}-{r.model_form_high_m:.1f})"
        )
    lines.append(
        f"- **Acoustic distances (flat / modulated / two-voice, F=0.50):** "
        f"{dist_text('flat', 0.5)}; {dist_text('mod', 0.5)}; {dist_text('tv', 0.5)}. "
        "Point and CI come from the same weighted distance-mean fit; the k-profile and "
        "model-form columns are uncertainty ranges, not confidence intervals."
    )
    lines.append(
        "- **256 m evidence (withdraws README:153-155,305,373):** the three call types have observed 256 m composite "
        f"fidelity n={observed_256['flat']['n']}/{observed_256['mod']['n']}/"
        f"{observed_256['tv']['n']}, means "
        f"{observed_256['flat']['mean']:.3f}/{observed_256['mod']['mean']:.3f}/"
        f"{observed_256['tv']['mean']:.3f}, maxima "
        f"{observed_256['flat']['max']:.3f}/{observed_256['mod']['max']:.3f}/"
        f"{observed_256['tv']['max']:.3f}; no observed value exceeds 0.5. The old "
        "'≥256 m right-censored' interval is withdrawn."
    )
    vocal_call = effect_row("vocal", "call_vs_control", "call_indicator_group_noF")
    head_call = effect_row("head_up", "call_vs_control", "call_indicator_group_noF")
    vocal_f = effect_row("vocal", "within_call_fidelity", "call_only_F_group")
    head_f = effect_row("head_up", "within_call_fidelity", "call_only_F_group")
    appr_f = effect_row("approach", "within_call_fidelity", "call_only_F_group")
    lines.append(
        f"- **Behavior, identified:** call-vs-control odds ratios are "
        f"{or_ci(vocal_call)} (vocal) and {or_ci(head_call)} (heads-up); approach "
        "controls are all zero, so its call effect is structurally separated rather "
        "than a finite identified OR."
    )
    lines.append(
        f"- **Behavior, within-call fidelity:** vocal β_F = {vocal_f['estimate']:.2f} "
        f"(expID p={vocal_f['p_expid']:.3f}; track p={vocal_f['p_track']:.3f}); "
        f"heads-up β_F = {head_f['estimate']:.2f} (p={head_f['p_expid']:.3f}; "
        f"track p={head_f['p_track']:.3f}); approach β_F = {appr_f['estimate']:.2f} "
        f"(p={appr_f['p_expid']:.3f}; track p={appr_f['p_track']:.3f}). Only weak "
        "positive tendencies for heads-up/approach; no vocal fidelity effect."
    )
    lines.append(
        "- **Withdrawn:** all vocal behavior-linked distances; the shipped-model "
        "heads-up/approach distances are relabelled model-dependent and conditional "
        "on the F=0 control anchor. No behavior-linked distance is a primary result."
    )
    lines.append("")
    lines.append("## 1. Corrected acoustic distance table")
    lines.append("")
    show = distance.copy()
    show["threshold"] = show["threshold"].map(lambda v: f"{v:.2f}")
    show["point_support_state"] = show["point_support_state"].str.replace("_", " ")
    lines.append(
        md(
            show,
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
            ],
            {
                "call_type": "Call",
                "threshold": "F",
                "point_distance_m": "Point (m)",
                "ci_low_m": "CI low",
                "ci_high_m": "CI high",
                "profile_distance_low_m": "k-profile low",
                "profile_distance_high_m": "k-profile high",
                "model_form_low_m": "Model-form low",
                "model_form_high_m": "Model-form high",
                "point_support_state": "256 m support",
            },
        )
    )
    lines.append("")
    lines.append(
        "The point and interval use the same estimator: weighted least squares to the "
        "seven distance means, weights proportional to valid replicate counts, "
        "bootstrapped over replicates (2,000 draws per call type, fixed seed). The "
        "old package used the weighted fit for the point but unweighted per-replicate "
        "fits for the interval; that pair is now reported separately as "
        "`refit_median_m` / `refit_q025_m` / `refit_q975_m` and labelled a replicate "
        "spread, not a CI."
    )
    flat_example = distance[
        (distance["call_type"] == "flat") & np.isclose(distance["threshold"], 0.50)
    ].iloc[0]
    lines.append(
        "For flat at F=0.50 the old 33.1-132.7 m interval is the same kind of "
        "quantity as the replicate-refit spread (here q025-q975 "
        f"{flat_example['refit_q025_m']:.1f}-{flat_example['refit_q975_m']:.1f} m); "
        "the same-estimator CI is "
        f"{flat_example['ci_low_m']:.1f}-{flat_example['ci_high_m']:.1f} m."
    )
    lines.append("")
    lines.append(
        "The three-state 256 m flag is in `point_support_state`: "
        "`observed_at_256` (the fit has observed 256 m support), "
        "`extrapolated_no_256m_obs` (no 256 m observation), and `not_estimable`. "
        "Every point estimate is `observed_at_256`; the old upper bounds were driven "
        "by replicate refits without a 256 m observation. Evidence:"
    )
    lines.append("")
    refit_show = distance[
        [
            "call_type",
            "threshold",
            "refit_n_upper_boundary",
            "refit_n_upper_boundary_with_256_obs",
            "refit_n_upper_boundary_missing_256_obs",
            "refit_n_below_floor",
            "refit_n_above_ceiling",
            "refit_boundary_state",
            "refit_median_m",
        ]
    ].copy()
    lines.append(
        md(
            refit_show,
            list(refit_show.columns),
            {
                "call_type": "Call",
                "threshold": "F",
                "refit_n_upper_boundary": "Upper-boundary refits",
                "refit_n_upper_boundary_with_256_obs": "with 256 m",
                "refit_n_upper_boundary_missing_256_obs": "without 256 m",
                "refit_n_below_floor": "Below floor",
                "refit_n_above_ceiling": "Above ceiling",
                "refit_boundary_state": "Boundary state",
                "refit_median_m": "Refit median (m)",
            },
        )
    )
    lines.append("")
    lines.append(
        "`Refit median` is computed over interior refits only; the upper-boundary "
        "refits are counted in the adjacent columns rather than folded into the "
        "median. A capped all-finite median is also in the CSV."
    )
    lines.append("")
    lines.append("Observed 256 m composite fidelity (no value exceeds 0.5):")
    lines.append("")
    obs_table = pd.DataFrame(
        [
            {
                "Call": ct,
                "n": observed_256[ct]["n"],
                "mean": observed_256[ct]["mean"],
                "sd": observed_256[ct]["sd"],
                "min": observed_256[ct]["min"],
                "max": observed_256[ct]["max"],
                "n_above_0.5": observed_256[ct]["n_above_0p5"],
            }
            for ct in common.CALL_ORDER
        ]
    )
    lines.append(obs_table.to_markdown(index=False, floatfmt=".4f"))
    lines.append("")
    lines.append("## 2. Selected parameters and the k profile")
    lines.append("")
    param_show = params.copy()
    param_show["k_2sf"] = params["k_2sf"].map(lambda v: f"{float(v):.2g}")
    for column in ("L", "U", "d50_m"):
        param_show[column] = param_show[column].map(lambda v: f"{v:.4f}" if column != "d50_m" else f"{v:.2f}")
    lines.append(
        md(
            param_show,
            ["call_type", "L", "U", "k_2sf", "k_profile_interval", "d50_m", "delta_vs_committed_m"] if "delta_vs_committed_m" in param_show else ["call_type", "L", "U", "k_2sf", "k_profile_interval", "d50_m"],
            {
                "call_type": "Call",
                "k_2sf": "k (2 s.f.)",
                "k_profile_interval": "k profile 95%",
                "d50_m": "d50 (m)",
            },
            disable_numparse=True,
        )
    )
    lines.append("")
    max_distance_delta = float(distance["delta_vs_committed_m"].abs().max())
    max_d50_delta = float(params["delta_d50_vs_committed_m"].abs().max())
    max_k_delta = float(params["delta_k_vs_committed"].abs().max())
    lines.append(
        "Point estimates are unchanged from the committed logistic4 fit: maximum "
        f"|Δdistance| = {max_distance_delta:.4f} m, maximum |Δd50| = "
        f"{max_d50_delta:.5f} m, maximum |Δk| = {max_k_delta:.2e}. No numerical error "
        "was found. The upstream 5-decimal k values are not reproducible quantities "
        "on the mod/tv ridge; they are replaced by at most two significant figures "
        "and the extended profile interval. The profile grid runs k=0.002-50 "
        "(180 points) with the same F(1,3)=10.128 criterion used upstream. The "
        "fixed-k fits are global: L,U are solved linearly at each fixed k and d50 "
        "is re-optimized on a wide grid, so the profile is not trapped in the "
        "point-theta local minimum. Flat is bounded; both mod and two-voice are "
        "unbounded above (the profile stays inside the 95% criterion through the "
        "grid upper bound 50); the difference is only the lower bound and ridge "
        "geometry (mod 0.0082, two-voice 0.0062)."
    )
    lines.append("")
    prof = profile_ranges.copy()
    lines.append(
        md(
            prof,
            [
                "call_type",
                "threshold",
                "profile_low_m",
                "profile_high_m",
                "n_finite",
                "n_below_acoustic_floor",
            ],
            {
                "call_type": "Call",
                "threshold": "F",
                "profile_low_m": "Profile distance low (m)",
                "profile_high_m": "Profile distance high (m)",
                "n_finite": "Finite fits",
                "n_below_acoustic_floor": "Below floor",
            },
        )
    )
    lines.append("")
    lines.append(
        "Profile-implied ranges are much wider than the same-estimator CIs, "
        "especially for mod/tv. Model-form ranges include logistic4, hill4, weibull4, "
        "and the reference-anchored logistic3 (the AICc-best anchored form; "
        "`logistic3_anchor` and `logistic3_upper1` are the same curve family and are "
        "counted once). The anchored form is what extends the two-voice model-form "
        "range to 173.1 m at F=0.50 and 72.1 m at F=0.70; the three four-parameter "
        "forms span 131.8-138.7 m and 125.8-127.2 m respectively. The primary "
        "logistic4 is left unanchored because the task requires retaining the "
        "committed logistic4; the anchored 3-parameter form imposes F(1 m)=1 and is "
        "AICc-better at observation level, but its distance-mean weighted SSE is "
        "0.01983 for two-voice versus 0.00719 for the primary logistic4, so it is "
        "kept as a model-form sensitivity rather than adopted as primary. The "
        "selected unanchored curves give F(1 m)=0.866/0.831/0.767 (flat/mod/tv)."
    )
    lines.append("")
    lines.append("## 3. Behavior models: what the design can identify")
    lines.append("")
    model_show = model_summary.copy()
    model_show["model"] = model_show["model"].map(
        {
            "shipped_F_group": "shipped F+group",
            "call_indicator_F_group": "call ind. + F + group",
            "call_indicator_group_noF": "call ind. + group (no F)",
            "call_only_F_group": "call-only F+group",
        }
    )
    lines.append(
        md(
            model_show,
            [
                "behavior",
                "model",
                "n_rows",
                "n_parameters",
                "bic",
                "cv_log_loss",
                "cv_auc",
                "cv_auc_within_call",
            ],
            {
                "behavior": "Behavior",
                "model": "Model",
                "n_rows": "Rows",
                "n_parameters": "Params",
                "bic": "BIC",
                "cv_log_loss": "CV log-loss",
                "cv_auc": "CV AUC",
                "cv_auc_within_call": "CV AUC within call",
            },
        )
    )
    lines.append("")
    lines.append(
        "BIC for the call-only model (n=139) is not comparable with the 278-row "
        "models. The 278-row comparisons are the load-bearing ones: for vocal the "
        "no-F model has BIC 224.68 vs 252.05 for the shipped model (ΔBIC 27.37); for "
        "heads-up the shipped model has BIC 281.42 vs 284.43 (no F) and 286.78 "
        "(indicator+F); for approach 131.74 vs 137.81 and 136.38. BIC favours the "
        "pooled shipped model for heads-up/approach, but that does not make its β_F a "
        "fidelity effect: the coefficient is still identified by the F=0 control "
        "anchor. The identification statement comes from the call-only and "
        "indicator models, not from BIC alone. BIC uses the number of rows and "
        "`bic_cluster_expid` uses ln(G) as an approximation; neither is a full "
        "clustered/composite likelihood, so BIC and CV are selection diagnostics, "
        "not formal tests."
    )
    lines.append("")
    lines.append("### What is identified")
    lines.append("")
    rows = []
    for behavior in ("vocal", "head_up", "approach"):
        no_f = effect_row(behavior, "call_vs_control", "call_indicator_group_noF")
        ind = effect_row(behavior, "call_vs_control", "call_indicator_F_group")
        within = effect_row(behavior, "within_call_fidelity", "call_only_F_group")
        ind_f = effect_row(behavior, "within_call_fidelity", "call_indicator_F_group")
        ship = effect_row(behavior, "within_call_fidelity", "shipped_F_group")
        dist_row = linked[
            (linked["behavior"] == behavior)
            & (linked["model"] == "call_indicator_F_group")
            & (linked["call_type"] == "mod")
            & (linked["group_scenario"] == "median")
            & np.isclose(linked["relative_response_criterion"], 0.50)
        ].iloc[0]
        rows.append(
            {
                "Behavior": {"vocal": "Vocal", "head_up": "Heads-up", "approach": "Approach"}[behavior],
                "Call-vs-control (no F)": (
                    or_ci(no_f) if behavior != "approach" else "structurally separated"
                ),
                "Call-vs-control (ind.+F)": (
                    or_ci(ind) if behavior != "approach" else "ridge, not identified"
                ),
                "Within-call β_F (call-only)": (
                    f"{within['estimate']:.2f} (p={within['p_expid']:.3f}; "
                    f"track p={within['p_track']:.3f})"
                ),
                "Within-call β_F (ind.+F)": (
                    f"{ind_f['estimate']:.2f} (p={ind_f['p_expid']:.3f})"
                ),
                "Shipped β_F": (
                    f"{ship['estimate']:.2f} "
                    + ("(p<0.001)" if ship['p_expid'] < 0.001 else f"(p={ship['p_expid']:.3f})")
                    + " = control-anchored, not a fidelity effect"
                ),
                "Joint 50% distance (ind.+F, mod)": (
                    f"{dist_row['distance_m']:.1f} m" if np.isfinite(dist_row["distance_m"]) else "not estimable"
                ),
            }
        )
    lines.append(pd.DataFrame(rows).to_markdown(index=False))
    lines.append("")
    lines.append(
        "The core problem is unchanged from the audit: controls have F=0 and every "
        "call has F≥0.2114. A single β_F on all 278 rows therefore mixes the "
        "call-vs-control contrast with the within-call slope. The shipped β_F values "
        "(vocal 4.14, heads-up 2.71, approach 6.33) must not be read as fidelity "
        "effects. The identified call-vs-control contrasts come from the no-F model "
        "(vocal OR 48.1, heads-up 6.59); approach is structurally separated. The "
        "within-call slopes are identified on the 139 call trials only."
    )
    lines.append("")
    lines.append("## 4. Corrected behavior-linked distances")
    lines.append("")
    dist_show = linked[
        (linked["group_scenario"] == "median")
        & np.isclose(linked["relative_response_criterion"], 0.50)
    ].copy()
    lines.append(
        md(
            dist_show,
            [
                "behavior",
                "model",
                "call_type",
                "near_probability",
                "fidelity_threshold",
                "distance_m",
                "status",
                "presentation_status",
            ],
            {
                "behavior": "Behavior",
                "model": "Model",
                "call_type": "Call",
                "near_probability": "Near p",
                "fidelity_threshold": "F threshold",
                "distance_m": "Distance (m)",
                "status": "Status",
                "presentation_status": "Presentation status",
            },
        )
    )
    lines.append("")
    lines.append(
        "Vocal shipped distances (88.3/143.3/132.3 m) are withdrawn: they are the "
        "control-anchored β_F divided through the acoustic curve, and the within-call "
        "slope is negative. Vocal call-indicator distances are not estimable "
        "(nonpositive within-call slope), not merely uncertain. Heads-up/approach "
        "call-indicator distances are model-dependent projections from a weak "
        "positive within-call slope; they are not measured behavioral ranges."
    )
    lines.append("")
    lines.append("## 5. Joint bootstrap: acoustic uncertainty and status handling")
    lines.append("")
    lines.append(
        "The joint bootstrap resamples expID clusters (1,000 draws) or PlaybackTrack "
        "clusters (500 draws), refits the four-parameter logistic to a replicate "
        "bootstrap of the acoustic distance means inside every draw, remaps F, and "
        "refits the behavior models. All draws, including non-estimable ones, are in "
        "`q2_behavior_joint_bootstrap_v2.csv`. Explicit states are "
        "`below_acoustic_floor`, `above_acoustic_ceiling`, `distance_below_5m`, "
        "`distance_above_200m`, `not_estimable_nonpositive_fidelity_slope`, "
        "`not_estimable_no_fidelity_term`, and fit failures. In this run the "
        "non-zero states are estimated, `not_estimable_nonpositive_fidelity_slope`, "
        "`below_acoustic_floor` and `distance_above_200m`; the "
        "`above_acoustic_ceiling` and `distance_below_5m` columns are present but "
        "zero. Interval-censored quantiles place left-censored draws at 5 m and "
        "right-censored draws at 200 m; the in-range quantiles and valid fractions "
        "are also reported, so the CI is never silently truncated."
    )
    lines.append("")
    key = joint_summary[
        (
            (joint_summary["behavior"] == "head_up")
            & (joint_summary["model"] == "shipped_F_group")
            & (joint_summary["call_type"] == "mod")
            & np.isclose(joint_summary["relative_response_criterion"], 0.50)
        )
        | (
            (joint_summary["behavior"] == "vocal")
            & (joint_summary["model"] == "call_indicator_F_group")
            & (joint_summary["call_type"] == "flat")
            & np.isclose(joint_summary["relative_response_criterion"], 0.50)
        )
    ].copy()
    lines.append(
        md(
            key,
            [
                "bootstrap_unit",
                "behavior",
                "model",
                "call_type",
                "point_distance_m",
                "valid_fraction",
                "n_below_acoustic_floor",
                "n_distance_above_200m",
                "n_nonpositive_fidelity_slope",
                "ci_low_m",
                "ci_high_m",
                "ci_high_inrange_m",
                "ci_high_censored",
            ],
            {
                "bootstrap_unit": "Cluster",
                "behavior": "Behavior",
                "model": "Model",
                "call_type": "Call",
                "point_distance_m": "Point (m)",
                "valid_fraction": "Valid fraction",
                "n_below_acoustic_floor": "Below floor",
                "n_distance_above_200m": "Above 200 m",
                "n_nonpositive_fidelity_slope": "Nonpositive",
                "ci_low_m": "CI low",
                "ci_high_m": "CI high",
                "ci_high_inrange_m": "In-range high",
                "ci_high_censored": "High censored",
            },
        )
    )
    lines.append("")
    lines.append(
        "This replaces the old silent truncation: e.g. the shipped heads-up/mod "
        "summary now reports the above-200 m draws explicitly and the in-range high "
        "bound separately, instead of quoting 193.5 m as if it were the full 97.5th "
        "percentile (the audit's full value was 208.4 m)."
    )
    lines.append("")
    lines.append("## 5b. k-profile sensitivity for the behavior-linked distances")
    lines.append("")
    if len(k_sensitivity):
        ks = k_sensitivity[
            (k_sensitivity["group_size"] == 8)
            & np.isclose(k_sensitivity["relative_response_criterion"], 0.50)
        ].copy()
        lines.append(
            "The joint bootstrap refits the acoustic curve inside every draw but "
            "stays on the point-k branch (joint mod/tv k ranges are narrow). Its "
            "intervals are therefore conditional on that branch and are not fully "
            "acoustic-uncertainty-propagated; the behavior-distance CSV carries an "
            "`acoustic_conditioning` label. This table refits the behavior model at "
            "the profile bounds (k_low and k=50 for unbounded mod/tv) as an "
            "acoustic-mapping sensitivity."
        )
        lines.append("")
        lines.append(
            md(
                ks,
                [
                    "behavior",
                    "call_type",
                    "point_distance_m",
                    "k_low_distance_m",
                    "k_high_distance_m",
                    "range_low_m",
                    "range_high_m",
                    "range_high_censored",
                ],
                {
                    "behavior": "Behavior",
                    "call_type": "Call",
                    "point_distance_m": "Point branch (m)",
                    "k_low_distance_m": "k_low (m)",
                    "k_high_distance_m": "k_high (m)",
                    "range_low_m": "Range low",
                    "range_high_m": "Range high",
                    "range_high_censored": "High censored",
                },
            )
        )
        lines.append("")
        shifts = (ks["range_high_m"] - ks["range_low_m"]).dropna()
        censored = ks[ks["range_high_censored"]]
        lines.append(
            "Across the displayed 50% median scenarios the finite k-profile range is "
            f"{shifts.min():.1f}-{shifts.max():.1f} m wide. These ranges are larger "
            "than several of the point-branch bootstrap intervals; they are the "
            "missing ridge uncertainty."
        )
        if len(censored):
            lines.append("")
            label_map = {"vocal": "vocal", "head_up": "heads-up", "approach": "approach"}
            censored_labels = [
                f"{label_map.get(r.behavior, r.behavior)}/{r.call_type}"
                for r in censored.itertuples()
            ]
            if len(censored_labels) == 1:
                censored_text = censored_labels[0]
            else:
                censored_text = ", ".join(censored_labels[:-1]) + " and " + censored_labels[-1]
            lines.append(
                f"For {censored_text} the k=50 bound falls below the acoustic floor, "
                "so the true upper end is right-censored (>200 m) and the finite "
                "range shown is a lower bound."
            )
        lines.append("")
    lines.append("## 6. Reconciliation with Q3")
    lines.append("")
    rec_show = reconciliation.copy()
    lines.append(
        md(
            rec_show,
            [
                "behavior",
                "call_type",
                "q3_distance_or_per_m",
                "q3_distance_p",
                "q3_implied_50pct_distance_m",
                "q3_status",
                "q2_shipped_distance_m",
                "q2_call_indicator_distance_m",
                "q2_call_indicator_status",
            ],
            {
                "behavior": "Behavior",
                "call_type": "Call",
                "q3_distance_or_per_m": "Q3 distance OR/m",
                "q3_distance_p": "Q3 p",
                "q3_implied_50pct_distance_m": "Q3 50% distance (m)",
                "q3_status": "Q3 status",
                "q2_shipped_distance_m": "Q2 shipped (m)",
                "q2_call_indicator_distance_m": "Q2 ind.+F (m)",
                "q2_call_indicator_status": "Q2 status",
            },
        )
    )
    lines.append("")
    lines.append(
        "Q3's direct distance effects are null at the 5% level: OR per metre 0.9969 "
        "(any, p=0.46), 1.005 (vocal, p=0.22), 0.9893 (heads-up, p=0.065), 0.9881 "
        "(approach call-only, p=0.165). Q3 also finds no call-type differences among "
        f"calls (mod vs flat OR {q3_mod['odds_ratio']:.2f}, p={q3_mod['p_value']:.2f}; "
        f"tv vs flat OR {q3_tv['odds_ratio']:.2f}, p={q3_tv['p_value']:.2f}). "
        "Q2's behavior-linked distances are projections through a nonlinear "
        "fitted acoustic curve with a single within-call fidelity slope; they answer "
        "'where on the fitted fidelity curve does predicted response fall to 50% of "
        "its near-call value', not 'what is the direct distance effect'. The two "
        "differ because (i) Q3 is linear in distance while Q2 is nonlinear in F(d); "
        "(ii) Q2's vocal projection was driven by the F=0 anchor and is withdrawn, "
        "while Q3's vocal slope is positive and has no crossing; (iii) Q3's 50% "
        "crossings are extrapolations of a model whose distance term is not "
        "significant. For heads-up/approach the Q2 call-indicator projections and Q3 "
        "crossings differ by tens of metres (see the table), so neither should be "
        "reported as a measured behavioral distance."
    )
    lines.append("")
    lines.append("## 7. Call/control distance gap")
    lines.append("")
    lines.append(
        "- Distance-matched sensitivity fitted for "
        f"{int(gap[gap['model'] == 'call_indicator_F_group_distance_matched']['behavior'].nunique())} "
        "behaviors; pair structure: 90/139 pairs are not distance-matched, "
        "median |gap| = 20 m, maximum 150 m, 49 matched pairs."
    )
    gap_rows = gap[gap["term"] == "pair_abs_gap_per_10m"].copy()
    lines.append("")
    lines.append(
        md(
            gap_rows,
            ["behavior", "estimate", "se_expid", "p_expid", "n_rows"],
            {
                "behavior": "Behavior",
                "estimate": "Gap coefficient (per 10 m)",
                "se_expid": "SE (expID)",
                "p_expid": "p",
                "n_rows": "Rows",
            },
        )
    )
    lines.append("")
    matched = gap[gap["model"] == "call_indicator_F_group_distance_matched"].copy()
    matched = matched[matched["term"].isin(["call", "fidelity"])]
    lines.append(
        md(
            matched,
            ["behavior", "term", "estimate", "se_expid", "p_expid", "n_rows"],
            {
                "behavior": "Behavior",
                "term": "Term",
                "estimate": "Log-OR or slope",
                "se_expid": "SE (expID)",
                "p_expid": "p",
                "n_rows": "Rows",
            },
        )
    )
    lines.append("")
    lines.append(
        "The gap covariate is small and non-significant for all three behaviors. The "
        "distance-matched sensitivity (49 pairs) is fragile: the vocal within-call "
        "slope becomes more negative (−5.08, p=0.021), the heads-up slope changes "
        "sign and is non-significant, and the approach slope remains positive but "
        "imprecise. This reinforces that the behavior-linked distances are not robust "
        "to the unmatched design."
    )
    lines.append("")
    lines.append("## 8. Claim reconciliation (README fixes)")
    lines.append("")
    lines.append(
        "- **16 distinct models, not 17 (README:116):** the upstream comparison has 17 rows per "
        "call type but `logistic3_anchor` and `logistic3_upper1` are the same curve "
        "family with identical AICc; there are 16 distinct specifications. "
        "(On the two-voice ridge several four-parameter forms also have numerically "
        "tied AICc, so the distinct-AICc count there is 14; the distinct "
        "specification count is still 16.)"
    )
    lines.append(
        "- **Complete-case = equal-weight:** max |Δ| = 0.0 over the 5,850 comparable "
        "rows. Both variants are NaN on the same 450 whole-replicate rows (all three "
        "families missing together); there is no family-specific missingness. It is "
        "not a distinct sensitivity."
    )
    lines.append(
        "- **Paired experiments are administrative (README:344):** 90/139 pairs have different "
        "call and control distances (median gap 20 m, max 150 m); 49 pairs are "
        "matched. Context and date match in all 139 pairs; 2/139 pairs differ in "
        "group size (expID 42, 66)."
    )
    lines.append(
        "- **'All three select F+group' reworded (README:204):** among the original six "
        "candidates, BIC differences vs F are vocal −21.70 (clear support), heads-up "
        "−0.81 (tie), approach +0.81 (F alone slightly better). CV preferred F+group "
        "for all three, but BIC did not. Adding the call indicator changes the vocal "
        "conclusion: the no-F model is 27.37 BIC better than the shipped model."
    )
    lines.append(
        "- **Behavior layer is exploratory/model-dependent:** the joint distances "
        "are projections, not measured behavioral ranges; group size is an "
        "observational association and not causal."
    )
    lines.append("")
    lines.append("## 9. Corrected one-paragraph conclusion")
    lines.append("")
    lines.append(
        "Under the four-parameter logistic primary acoustic model, flat calls retain "
        f"50% of near-call fidelity to {d[('flat',0.5)].point_distance_m:.1f} m "
        f"(same-estimator 95% CI {d[('flat',0.5)].ci_low_m:.1f}-{d[('flat',0.5)].ci_high_m:.1f}), "
        f"modulated calls to {d[('mod',0.5)].point_distance_m:.1f} m "
        f"({d[('mod',0.5)].ci_low_m:.1f}-{d[('mod',0.5)].ci_high_m:.1f}), and two-voice "
        f"calls to {d[('tv',0.5)].point_distance_m:.1f} m "
        f"({d[('tv',0.5)].ci_low_m:.1f}-{d[('tv',0.5)].ci_high_m:.1f}); the two-voice "
        "interval is narrow because it is the sampling uncertainty of the mean curve, "
        f"while its k-profile range ({d[('tv',0.5)].profile_distance_low_m:.1f}-"
        f"{d[('tv',0.5)].profile_distance_high_m:.1f} m) and model-form range "
        f"({d[('tv',0.5)].model_form_low_m:.1f}-{d[('tv',0.5)].model_form_high_m:.1f} m) "
        "show that the steepness is not identified; replicate-level heterogeneity is "
        "much wider and is reported separately. No observed 256 m fidelity exceeds "
        "0.5 (n=210, mean 0.279, max 0.419), so the old '≥256 m right-censored' claim "
        "is withdrawn. Behaviorally, call trials elicit more response than controls "
        f"(vocal OR {np.exp(vocal_call['estimate']):.1f}, 95% CI "
        f"{np.exp(vocal_call['ci_low_expid']):.1f}-{np.exp(vocal_call['ci_high_expid']):.1f}; "
        f"heads-up OR {np.exp(head_call['estimate']):.2f}, "
        f"{np.exp(head_call['ci_low_expid']):.2f}-{np.exp(head_call['ci_high_expid']):.2f}); "
        "approach controls never approach, so its call effect is structurally "
        "separated rather than a finite OR. The within-call fidelity slope is "
        f"negative and non-significant for vocal ({vocal_f['estimate']:.2f}, "
        f"p={vocal_f['p_expid']:.2f}), and only a weak positive tendency for heads-up "
        f"({head_f['estimate']:.2f}, p={head_f['p_expid']:.3f}) and approach "
        f"({appr_f['estimate']:.2f}, p={appr_f['p_expid']:.3f}). A no-fidelity model "
        "beats the shipped vocal model by ΔBIC 27.4. The vocal behavior-linked "
        "distances are therefore withdrawn, and the heads-up/approach projections are "
        "labelled model-dependent; they are not behavioral measurements. Q3's direct "
        "distance odds ratios are null (0.997 any, 1.005 vocal, 0.989 heads-up, "
        "0.988 approach) and call types do not differ, so Q2's projections and Q3's "
        "direct estimates answer different questions and the behavior layer remains "
        "exploratory."
    )
    lines.append("")
    lines.append("## 10. Caveats and remaining ambiguity")
    lines.append("")
    lines.append(
        "- F is a generated regressor. The point behavior models are conditional on "
        "the point acoustic curve; the joint bootstrap refits the curve within each "
        "draw, but the reported point estimates and BIC/CV are not acoustic-"
        "uncertainty-adjusted."
    )
    lines.append(
        "- The mod and two-voice steepness is on a flat likelihood ridge. k is "
        "reported to two significant figures only; the profile and model-form ranges "
        "are the honest uncertainty statements, and they are much wider than the "
        "same-estimator CIs for two-voice."
    )
    lines.append(
        "- The acoustic unit has no replicate/recording identifier. The 300 rows are "
        "correlated; the same-estimator bootstrap treats replicates as exchangeable "
        "sampling units, which is the requested fix but is still an approximation."
    )
    lines.append(
        "- The behavior layer is observational. Group size is not randomised; the "
        "weak heads-up/approach slopes are tendencies, not causal fidelity effects. "
        "Approach has complete separation (zero controls) and no finite identified "
        "call OR."
    )
    lines.append(
        "- The joint behavior bootstrap refits the acoustic curve but remains on "
        "the point-k branch: its intervals are conditional on that branch, not fully "
        "acoustic-uncertainty-propagated. `q2_behavior_distance_k_sensitivity.csv` "
        "quantifies the k-profile-bound shift separately."
    )
    lines.append(
        "- The behavior model uses one within-call fidelity slope shared by flat, "
        "modulated and two-voice calls. The call-type ordering of the joint distances "
        "is therefore a modelling assumption (three acoustic curves times one "
        "behavioral slope), not a tested call-type effect. Q3 finds no call-type "
        "differences among calls, which reinforces that the Q2 ordering is not "
        "established."
    )
    lines.append(
        "- Q3's comparison uses the old `B_flat_ref` linear-distance logit. Its 50% "
        "crossings are extrapolations; its null distance effects are the direct "
        "evidence. Recomputing Q3 crossings with average predicted probability over "
        "the three observed contexts gives values within ~2 m of the audit's."
    )
    lines.append(
        "- The exact two-voice same-estimator CI is very narrow (<0.2 m) because the "
        "crossing is determined by two precise distance means. It is not a statement "
        "that the two-voice effective distance is known to 0.2 m; the k-profile and "
        "model-form ranges, and the replicate spread, are the relevant uncertainty."
    )
    lines.append("")
    lines.append("## 11. Output manifest")
    lines.append("")
    for name in [
        "q2_distance_table_v2.csv",
        "q2_selected_parameters_v2.csv",
        "q2_behavior_models.csv",
        "q2_behavior_model_terms.csv",
        "q2_behavior_distance_k_sensitivity.csv",
        "q2_behavior_effects.csv",
        "q2_behavior_link_reconciliation.csv",
        "q2_behavior_linked_distances_v2.csv",
        "q2_behavior_joint_bootstrap_v2.csv",
        "q2_behavior_joint_summary_v2.csv",
        "q2_behavior_effects_summary.csv",
        "q2_bootstrap_weighted_fit.csv",
        "q2_replicate_refit_spread.csv",
        "q2_profile_k_v2.csv",
        "q2_profile_distance_ranges.csv",
        "q2_model_form_distances_v2.csv",
        "q2_distance_gap_sensitivity.csv",
        "q2_data02_claim_checks.csv",
        "q2_claim_checks.csv",
        "figures/F5_v2.pdf",
        "figures/F6_v2.pdf",
        "figures/F_behavior_effects.pdf",
    ]:
        lines.append(f"- `{name}`")
    lines.append("")
    (OUT / "q2_model_notes_v2.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Wrote", OUT / "q2_model_notes_v2.md")


if __name__ == "__main__":
    main()
