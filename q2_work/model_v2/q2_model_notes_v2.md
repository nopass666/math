# Q2 model v2 - corrected acoustic and behavior-linked package

Sub-agent: Q2-F. Scope: fix the inference of the upstream behavior-linked Q2 package while keeping the four-parameter logistic as the primary acoustic model. The original `q2 yazeli/` scripts and the raw data are unmodified.

## How to run

```text
C:\ProgramData\Anaconda3\python.exe -I <repo>/q2_work/model_v2/run_all.py
```

All paths are derived from `Path(__file__).resolve().parents[1]`; the package does not use the original hard-coded `E:\...\date` DATA_DIR. Inputs are `2026APMCM_C_Q1Q3/data/raw/Data03-11*.csv`, `Data02_*.csv`, and `2026APMCM_C_Q1Q3/data_derived/q3_logit.csv` (Q3, read-only).

## README-ready summary

- **Acoustic distances (flat / modulated / two-voice, F=0.50):** 92.5 m (same-estimator 95% CI 90.5-94.5; k-profile 84.7-106.8; model-form 89.4-92.5); 144.6 m (same-estimator 95% CI 140.4-149.2; k-profile 128.0-180.1; model-form 144.6-158.3); 131.8 m (same-estimator 95% CI 131.7-131.9; k-profile 128.1-204.1; model-form 131.8-173.1). Point and CI come from the same weighted distance-mean fit; the k-profile and model-form columns are uncertainty ranges, not confidence intervals.
- **256 m evidence (withdraws README:153-155,305,373):** the three call types have observed 256 m composite fidelity n=290/300/210, means 0.176/0.251/0.279, maxima 0.317/0.386/0.419; no observed value exceeds 0.5. The old '≥256 m right-censored' interval is withdrawn.
- **Behavior, identified:** call-vs-control odds ratios are 48.14 (17.13-135.30) (vocal) and 6.59 (3.55-12.22) (heads-up); approach controls are all zero, so its call effect is structurally separated rather than a finite identified OR.
- **Behavior, within-call fidelity:** vocal β_F = -1.61 (expID p=0.189; track p=0.263); heads-up β_F = 2.33 (p=0.068; track p=0.039); approach β_F = 4.98 (p=0.065; track p=0.084). Only weak positive tendencies for heads-up/approach; no vocal fidelity effect.
- **Withdrawn:** all vocal behavior-linked distances; the shipped-model heads-up/approach distances are relabelled model-dependent and conditional on the F=0 control anchor. No behavior-linked distance is a primary result.

## 1. Corrected acoustic distance table

| Call   |     F |   Point (m) |   CI low |   CI high |   k-profile low |   k-profile high |   Model-form low |   Model-form high | 256 m support   |
|:-------|------:|------------:|---------:|----------:|----------------:|-----------------:|-----------------:|------------------:|:----------------|
| flat   | 0.500 |      92.459 |   90.518 |    94.500 |          84.683 |          106.809 |           89.410 |            92.455 | observed at 256 |
| flat   | 0.600 |      70.902 |   69.121 |    72.793 |          70.634 |           79.499 |           67.265 |            70.900 | observed at 256 |
| flat   | 0.700 |      48.876 |   47.118 |    50.704 |          48.875 |           54.795 |           47.360 |            48.875 | observed at 256 |
| mod    | 0.500 |     144.650 |  140.390 |   149.172 |         128.036 |          180.079 |          144.645 |           158.335 | observed at 256 |
| mod    | 0.600 |     121.029 |  118.017 |   124.171 |         121.025 |          130.798 |          120.305 |           121.785 | observed at 256 |
| mod    | 0.700 |      93.588 |   89.693 |    97.516 |          77.096 |          127.847 |           81.960 |            93.585 | observed at 256 |
| tv     | 0.500 |     131.770 |  131.680 |   131.863 |         128.055 |          204.086 |          131.765 |           173.050 | observed at 256 |
| tv     | 0.600 |     129.856 |  129.729 |   129.986 |         127.941 |          164.294 |          124.725 |           133.145 | observed at 256 |
| tv     | 0.700 |     127.170 |  126.991 |   127.344 |          67.434 |          127.950 |           72.065 |           127.165 | observed at 256 |

The point and interval use the same estimator: weighted least squares to the seven distance means, weights proportional to valid replicate counts, bootstrapped over replicates (2,000 draws per call type, fixed seed). The old package used the weighted fit for the point but unweighted per-replicate fits for the interval; that pair is now reported separately as `refit_median_m` / `refit_q025_m` / `refit_q975_m` and labelled a replicate spread, not a CI.
For flat at F=0.50 the old 33.1-132.7 m interval is the same kind of quantity as the replicate-refit spread (here q025-q975 33.5-141.4 m); the same-estimator CI is 90.5-94.5 m.

The three-state 256 m flag is in `point_support_state`: `observed_at_256` (the fit has observed 256 m support), `extrapolated_no_256m_obs` (no 256 m observation), and `not_estimable`. Every point estimate is `observed_at_256`; the old upper bounds were driven by replicate refits without a 256 m observation. Evidence:

| Call   |     F |   Upper-boundary refits |   with 256 m |   without 256 m |   Below floor |   Above ceiling | Boundary state           |   Refit median (m) |
|:-------|------:|------------------------:|-------------:|----------------:|--------------:|----------------:|:-------------------------|-------------------:|
| flat   | 0.500 |                       0 |            0 |               0 |             0 |               0 | no_upper_boundary_refits |             92.830 |
| flat   | 0.600 |                       0 |            0 |               0 |             0 |               0 | no_upper_boundary_refits |             73.106 |
| flat   | 0.700 |                       0 |            0 |               0 |             0 |               6 | no_upper_boundary_refits |             54.874 |
| mod    | 0.500 |                       0 |            0 |               0 |             0 |               0 | no_upper_boundary_refits |            135.755 |
| mod    | 0.600 |                       0 |            0 |               0 |             0 |               0 | no_upper_boundary_refits |            126.373 |
| mod    | 0.700 |                       0 |            0 |               0 |             0 |               0 | no_upper_boundary_refits |            110.152 |
| tv     | 0.500 |                      50 |            0 |              50 |            49 |               0 | extrapolated_no_256m_obs |            150.146 |
| tv     | 0.600 |                      50 |            0 |              50 |            49 |               0 | extrapolated_no_256m_obs |            140.379 |
| tv     | 0.700 |                      43 |            0 |              43 |            43 |              20 | extrapolated_no_256m_obs |            126.785 |

`Refit median` is computed over interior refits only; the upper-boundary refits are counted in the adjacent columns rather than folded into the median. A capped all-finite median is also in the CSV.

Observed 256 m composite fidelity (no value exceeds 0.5):

| Call   |   n |   mean |     sd |    min |    max |   n_above_0.5 |
|:-------|----:|-------:|-------:|-------:|-------:|--------------:|
| flat   | 290 | 0.1763 | 0.0527 | 0.0835 | 0.3169 |             0 |
| mod    | 300 | 0.2513 | 0.0457 | 0.1654 | 0.3858 |             0 |
| tv     | 210 | 0.2792 | 0.0432 | 0.1909 | 0.4186 |             0 |

## 2. Selected parameters and the k profile

| Call   | L      | U      | k (2 s.f.)   | k profile 95%   | d50 (m)   |
|:-------|:-------|:-------|:-------------|:----------------|:----------|
| flat   | 0.1639 | 1.0000 | 0.022        | 0.016 to 0.045  | 74.76     |
| mod    | 0.2300 | 0.8450 | 0.028        | 0.0082 to >50   | 135.84    |
| tv     | 0.2792 | 0.7672 | 0.44         | 0.0062 to >50   | 131.34    |

Point estimates are unchanged from the committed logistic4 fit: maximum |Δdistance| = 0.0048 m, maximum |Δd50| = 0.00055 m, maximum |Δk| = 2.31e-06. No numerical error was found. The upstream 5-decimal k values are not reproducible quantities on the mod/tv ridge; they are replaced by at most two significant figures and the extended profile interval. The profile grid runs k=0.002-50 (180 points) with the same F(1,3)=10.128 criterion used upstream. The fixed-k fits are global: L,U are solved linearly at each fixed k and d50 is re-optimized on a wide grid, so the profile is not trapped in the point-theta local minimum. Flat is bounded; both mod and two-voice are unbounded above (the profile stays inside the 95% criterion through the grid upper bound 50); the difference is only the lower bound and ridge geometry (mod 0.0082, two-voice 0.0062).

| Call   |     F |   Profile distance low (m) |   Profile distance high (m) |   Finite fits |   Below floor |
|:-------|------:|---------------------------:|----------------------------:|--------------:|--------------:|
| flat   | 0.500 |                     84.683 |                     106.809 |            19 |             0 |
| flat   | 0.600 |                     70.634 |                      79.499 |            19 |             0 |
| flat   | 0.700 |                     48.875 |                      54.795 |            19 |             0 |
| mod    | 0.500 |                    128.036 |                     180.079 |           155 |             0 |
| mod    | 0.600 |                    121.025 |                     130.798 |           155 |             0 |
| mod    | 0.700 |                     77.096 |                     127.847 |           155 |             0 |
| tv     | 0.500 |                    128.055 |                     204.086 |           160 |             0 |
| tv     | 0.600 |                    127.941 |                     164.294 |           160 |             0 |
| tv     | 0.700 |                     67.434 |                     127.950 |           160 |             0 |

Profile-implied ranges are much wider than the same-estimator CIs, especially for mod/tv. Model-form ranges include logistic4, hill4, weibull4, and the reference-anchored logistic3 (the AICc-best anchored form; `logistic3_anchor` and `logistic3_upper1` are the same curve family and are counted once). The anchored form is what extends the two-voice model-form range to 173.1 m at F=0.50 and 72.1 m at F=0.70; the three four-parameter forms span 131.8-138.7 m and 125.8-127.2 m respectively. The primary logistic4 is left unanchored because the task requires retaining the committed logistic4; the anchored 3-parameter form imposes F(1 m)=1 and is AICc-better at observation level, but its distance-mean weighted SSE is 0.01983 for two-voice versus 0.00719 for the primary logistic4, so it is kept as a model-form sensitivity rather than adopted as primary. The selected unanchored curves give F(1 m)=0.866/0.831/0.767 (flat/mod/tv).

## 3. Behavior models: what the design can identify

| Behavior   | Model                    |   Rows |   Params |     BIC |   CV log-loss |   CV AUC |   CV AUC within call |
|:-----------|:-------------------------|-------:|---------:|--------:|--------------:|---------:|---------------------:|
| vocal      | shipped F+group          |    278 |        3 | 252.048 |         0.433 |    0.844 |                0.620 |
| vocal      | call ind. + F + group    |    278 |        4 | 228.601 |         0.386 |    0.880 |                0.715 |
| vocal      | call ind. + group (no F) |    278 |        3 | 224.677 |         0.385 |    0.877 |                0.702 |
| vocal      | call-only F+group        |    139 |        3 | 181.454 |         0.622 |    0.715 |                0.715 |
| head_up    | shipped F+group          |    278 |        3 | 281.419 |         0.487 |    0.736 |                0.647 |
| head_up    | call ind. + F + group    |    278 |        4 | 286.781 |         0.490 |    0.731 |                0.633 |
| head_up    | call ind. + group (no F) |    278 |        3 | 284.425 |         0.492 |    0.722 |                0.610 |
| head_up    | call-only F+group        |    139 |        3 | 188.331 |         0.646 |    0.644 |                0.644 |
| approach   | shipped F+group          |    278 |        3 | 131.737 |         0.220 |    0.852 |                0.674 |
| approach   | call ind. + F + group    |    278 |        4 | 136.376 |         0.220 |    0.848 |                0.667 |
| approach   | call ind. + group (no F) |    278 |        3 | 137.810 |         0.225 |    0.809 |                0.580 |
| approach   | call-only F+group        |    139 |        3 | 128.669 |         0.440 |    0.667 |                0.667 |

BIC for the call-only model (n=139) is not comparable with the 278-row models. The 278-row comparisons are the load-bearing ones: for vocal the no-F model has BIC 224.68 vs 252.05 for the shipped model (ΔBIC 27.37); for heads-up the shipped model has BIC 281.42 vs 284.43 (no F) and 286.78 (indicator+F); for approach 131.74 vs 137.81 and 136.38. BIC favours the pooled shipped model for heads-up/approach, but that does not make its β_F a fidelity effect: the coefficient is still identified by the F=0 control anchor. The identification statement comes from the call-only and indicator models, not from BIC alone. BIC uses the number of rows and `bic_cluster_expid` uses ln(G) as an approximation; neither is a full clustered/composite likelihood, so BIC and CV are selection diagnostics, not formal tests.

### What is identified

| Behavior   | Call-vs-control (no F)   | Call-vs-control (ind.+F)   | Within-call β_F (call-only)    | Within-call β_F (ind.+F)   | Shipped β_F                                              | Joint 50% distance (ind.+F, mod)   |
|:-----------|:-------------------------|:---------------------------|:-------------------------------|:---------------------------|:---------------------------------------------------------|:-----------------------------------|
| Vocal      | 48.14 (17.13-135.30)     | 139.68 (20.85-935.62)      | -1.61 (p=0.189; track p=0.263) | -1.60 (p=0.190)            | 4.14 (p<0.001) = control-anchored, not a fidelity effect | not estimable                      |
| Heads-up   | 6.59 (3.55-12.22)        | 1.59 (0.31-8.17)           | 2.33 (p=0.068; track p=0.039)  | 2.12 (p=0.080)             | 2.71 (p<0.001) = control-anchored, not a fidelity effect | 193.4 m                            |
| Approach   | structurally separated   | ridge, not identified      | 4.98 (p=0.065; track p=0.084)  | 4.98 (p=0.064)             | 6.33 (p<0.001) = control-anchored, not a fidelity effect | 105.7 m                            |

The core problem is unchanged from the audit: controls have F=0 and every call has F≥0.2114. A single β_F on all 278 rows therefore mixes the call-vs-control contrast with the within-call slope. The shipped β_F values (vocal 4.14, heads-up 2.71, approach 6.33) must not be read as fidelity effects. The identified call-vs-control contrasts come from the no-F model (vocal OR 48.1, heads-up 6.59); approach is structurally separated. The within-call slopes are identified on the 139 call trials only.

## 4. Corrected behavior-linked distances

| Behavior   | Model                  | Call   |   Near p |   F threshold |   Distance (m) | Status                                   | Presentation status                                   |
|:-----------|:-----------------------|:-------|---------:|--------------:|---------------:|:-----------------------------------------|:------------------------------------------------------|
| vocal      | shipped_F_group        | flat   |    0.670 |         0.519 |         88.293 | estimated                                | withdrawn                                             |
| vocal      | shipped_F_group        | mod    |    0.646 |         0.506 |        143.309 | estimated                                | withdrawn                                             |
| vocal      | shipped_F_group        | tv     |    0.585 |         0.471 |        132.320 | estimated                                | withdrawn                                             |
| vocal      | call_indicator_F_group | flat   |    0.461 |       nan     |        nan     | not_estimable_nonpositive_fidelity_slope | not_estimable_within_call_model                       |
| vocal      | call_indicator_F_group | mod    |    0.472 |       nan     |        nan     | not_estimable_nonpositive_fidelity_slope | not_estimable_within_call_model                       |
| vocal      | call_indicator_F_group | tv     |    0.497 |       nan     |        nan     | not_estimable_nonpositive_fidelity_slope | not_estimable_within_call_model                       |
| head_up    | shipped_F_group        | flat   |    0.498 |         0.450 |        103.843 | estimated                                | model_dependent_conditional_on_F0_control_anchor      |
| head_up    | shipped_F_group        | mod    |    0.481 |         0.433 |        161.392 | estimated                                | model_dependent_conditional_on_F0_control_anchor      |
| head_up    | shipped_F_group        | tv     |    0.439 |         0.389 |        134.146 | estimated                                | model_dependent_conditional_on_F0_control_anchor      |
| head_up    | call_indicator_F_group | flat   |    0.478 |         0.351 |        130.148 | estimated                                | model_dependent_weak_within_call_fidelity_association |
| head_up    | call_indicator_F_group | mod    |    0.464 |         0.333 |        193.422 | estimated                                | model_dependent_weak_within_call_fidelity_association |
| head_up    | call_indicator_F_group | tv     |    0.431 |         0.289 |        140.195 | estimated                                | model_dependent_weak_within_call_fidelity_association |
| approach   | shipped_F_group        | flat   |    0.304 |         0.715 |         45.412 | estimated                                | model_dependent_conditional_on_F0_control_anchor      |
| approach   | shipped_F_group        | mod    |    0.270 |         0.693 |         95.801 | estimated                                | model_dependent_conditional_on_F0_control_anchor      |
| approach   | shipped_F_group        | tv     |    0.200 |         0.639 |        128.988 | estimated                                | model_dependent_conditional_on_F0_control_anchor      |
| approach   | call_indicator_F_group | flat   |    0.274 |         0.682 |         53.105 | estimated                                | model_dependent_weak_within_call_fidelity_association |
| approach   | call_indicator_F_group | mod    |    0.249 |         0.659 |        105.714 | estimated                                | model_dependent_weak_within_call_fidelity_association |
| approach   | call_indicator_F_group | tv     |    0.196 |         0.605 |        129.752 | estimated                                | model_dependent_weak_within_call_fidelity_association |

Vocal shipped distances (88.3/143.3/132.3 m) are withdrawn: they are the control-anchored β_F divided through the acoustic curve, and the within-call slope is negative. Vocal call-indicator distances are not estimable (nonpositive within-call slope), not merely uncertain. Heads-up/approach call-indicator distances are model-dependent projections from a weak positive within-call slope; they are not measured behavioral ranges.

## 5. Joint bootstrap: acoustic uncertainty and status handling

The joint bootstrap resamples expID clusters (1,000 draws) or PlaybackTrack clusters (500 draws), refits the four-parameter logistic to a replicate bootstrap of the acoustic distance means inside every draw, remaps F, and refits the behavior models. All draws, including non-estimable ones, are in `q2_behavior_joint_bootstrap_v2.csv`. Explicit states are `below_acoustic_floor`, `above_acoustic_ceiling`, `distance_below_5m`, `distance_above_200m`, `not_estimable_nonpositive_fidelity_slope`, `not_estimable_no_fidelity_term`, and fit failures. In this run the non-zero states are estimated, `not_estimable_nonpositive_fidelity_slope`, `below_acoustic_floor` and `distance_above_200m`; the `above_acoustic_ceiling` and `distance_below_5m` columns are present but zero. Interval-censored quantiles place left-censored draws at 5 m and right-censored draws at 200 m; the in-range quantiles and valid fractions are also reported, so the CI is never silently truncated.

| Cluster       | Behavior   | Model                  | Call   |   Point (m) |   Valid fraction |   Below floor |   Above 200 m |   Nonpositive |   CI low |   CI high |   In-range high | High censored   |
|:--------------|:-----------|:-----------------------|:-------|------------:|-----------------:|--------------:|--------------:|--------------:|---------:|----------:|----------------:|:----------------|
| PlaybackTrack | head_up    | shipped_F_group        | mod    |     161.392 |            1.000 |             0 |            13 |             0 |  137.808 |   200.000 |         188.633 | True            |
| PlaybackTrack | vocal      | call_indicator_F_group | flat   |     nan     |            0.176 |            82 |             2 |           412 |  141.079 |   200.000 |         155.339 | True            |
| expID         | head_up    | shipped_F_group        | mod    |     161.392 |            1.000 |             6 |            49 |             0 |  136.027 |   200.000 |         191.967 | True            |
| expID         | vocal      | call_indicator_F_group | flat   |     nan     |            0.108 |           107 |             0 |           892 |  200.000 |   200.000 |         147.695 | True            |

This replaces the old silent truncation: e.g. the shipped heads-up/mod summary now reports the above-200 m draws explicitly and the in-range high bound separately, instead of quoting 193.5 m as if it were the full 97.5th percentile (the audit's full value was 208.4 m).

## 5b. k-profile sensitivity for the behavior-linked distances

The joint bootstrap refits the acoustic curve inside every draw but stays on the point-k branch (joint mod/tv k ranges are narrow). Its intervals are therefore conditional on that branch and are not fully acoustic-uncertainty-propagated; the behavior-distance CSV carries an `acoustic_conditioning` label. This table refits the behavior model at the profile bounds (k_low and k=50 for unbounded mod/tv) as an acoustic-mapping sensitivity.

| Behavior   | Call   |   Point branch (m) |   k_low (m) |   k_high (m) |   Range low |   Range high | High censored   |
|:-----------|:-------|-------------------:|------------:|-------------:|------------:|-------------:|:----------------|
| vocal      | flat   |            nan     |     nan     |      nan     |     nan     |      nan     | False           |
| vocal      | mod    |            nan     |     nan     |      nan     |     nan     |      nan     | False           |
| vocal      | tv     |            nan     |     nan     |      nan     |     nan     |      nan     | False           |
| head_up    | flat   |            130.148 |      86.730 |      135.790 |      86.730 |      135.790 | False           |
| head_up    | mod    |            193.422 |     149.586 |      nan     |     149.586 |      193.422 | True            |
| head_up    | tv     |            140.195 |     177.720 |      nan     |     140.195 |      177.720 | True            |
| approach   | flat   |             53.105 |      43.650 |       69.701 |      43.650 |       69.701 | False           |
| approach   | mod    |            105.714 |      72.267 |      127.956 |      72.267 |      127.956 | False           |
| approach   | tv     |            129.752 |      81.781 |      128.009 |      81.781 |      129.752 | False           |

Across the displayed 50% median scenarios the finite k-profile range is 26.1-55.7 m wide. These ranges are larger than several of the point-branch bootstrap intervals; they are the missing ridge uncertainty.

For heads-up/mod and heads-up/tv the k=50 bound falls below the acoustic floor, so the true upper end is right-censored (>200 m) and the finite range shown is a lower bound.

## 6. Reconciliation with Q3

| Behavior   | Call   |   Q3 distance OR/m |   Q3 p |   Q3 50% distance (m) | Q3 status                                   |   Q2 shipped (m) |   Q2 ind.+F (m) | Q2 status                                |
|:-----------|:-------|-------------------:|-------:|----------------------:|:--------------------------------------------|-----------------:|----------------:|:-----------------------------------------|
| vocal      | flat   |              1.005 |  0.224 |               nan     | no_crossing_probability_rises_with_distance |           88.293 |         nan     | not_estimable_nonpositive_fidelity_slope |
| vocal      | mod    |              1.005 |  0.224 |               nan     | no_crossing_probability_rises_with_distance |          143.309 |         nan     | not_estimable_nonpositive_fidelity_slope |
| vocal      | tv     |              1.005 |  0.224 |               nan     | no_crossing_probability_rises_with_distance |          132.320 |         nan     | not_estimable_nonpositive_fidelity_slope |
| head_up    | flat   |              0.989 |  0.065 |               131.000 | estimated_linear_distance_extrapolation     |          103.843 |         130.148 | estimated                                |
| head_up    | mod    |              0.989 |  0.065 |               132.400 | estimated_linear_distance_extrapolation     |          161.392 |         193.422 | estimated                                |
| head_up    | tv     |              0.989 |  0.065 |               112.400 | estimated_linear_distance_extrapolation     |          134.146 |         140.195 | estimated                                |
| approach   | flat   |              0.988 |  0.165 |                72.700 | estimated_linear_distance_extrapolation     |           45.412 |          53.105 | estimated                                |
| approach   | mod    |              0.988 |  0.165 |                89.800 | estimated_linear_distance_extrapolation     |           95.801 |         105.714 | estimated                                |
| approach   | tv     |              0.988 |  0.165 |                85.200 | estimated_linear_distance_extrapolation     |          128.988 |         129.752 | estimated                                |
| any        | all    |              0.997 |  0.458 |               nan     | reference_only                              |          nan     |         nan     | nan                                      |

Q3's direct distance effects are null at the 5% level: OR per metre 0.9969 (any, p=0.46), 1.005 (vocal, p=0.22), 0.9893 (heads-up, p=0.065), 0.9881 (approach call-only, p=0.165). Q3 also finds no call-type differences among calls (mod vs flat OR 1.17, p=0.73; tv vs flat OR 1.52, p=0.33). Q2's behavior-linked distances are projections through a nonlinear fitted acoustic curve with a single within-call fidelity slope; they answer 'where on the fitted fidelity curve does predicted response fall to 50% of its near-call value', not 'what is the direct distance effect'. The two differ because (i) Q3 is linear in distance while Q2 is nonlinear in F(d); (ii) Q2's vocal projection was driven by the F=0 anchor and is withdrawn, while Q3's vocal slope is positive and has no crossing; (iii) Q3's 50% crossings are extrapolations of a model whose distance term is not significant. For heads-up/approach the Q2 call-indicator projections and Q3 crossings differ by tens of metres (see the table), so neither should be reported as a measured behavioral distance.

## 7. Call/control distance gap

- Distance-matched sensitivity fitted for 3 behaviors; pair structure: 90/139 pairs are not distance-matched, median |gap| = 20 m, maximum 150 m, 49 matched pairs.

| Behavior   |   Gap coefficient (per 10 m) |   SE (expID) |     p |   Rows |
|:-----------|-----------------------------:|-------------:|------:|-------:|
| vocal      |                        0.013 |        0.061 | 0.826 |    278 |
| head_up    |                        0.036 |        0.055 | 0.517 |    278 |
| approach   |                       -0.049 |        0.084 | 0.559 |    278 |

| Behavior   | Term     |   Log-OR or slope |   SE (expID) |     p |   Rows |
|:-----------|:---------|------------------:|-------------:|------:|-------:|
| vocal      | call     |             7.398 |        1.742 | 0.000 |     98 |
| vocal      | fidelity |            -5.081 |        2.203 | 0.021 |     98 |
| head_up    | call     |             1.560 |        1.185 | 0.188 |     98 |
| head_up    | fidelity |            -0.466 |        1.852 | 0.801 |     98 |
| approach   | call     |             9.079 |        2.927 | 0.002 |     98 |
| approach   | fidelity |             3.944 |        4.530 | 0.384 |     98 |

The gap covariate is small and non-significant for all three behaviors. The distance-matched sensitivity (49 pairs) is fragile: the vocal within-call slope becomes more negative (−5.08, p=0.021), the heads-up slope changes sign and is non-significant, and the approach slope remains positive but imprecise. This reinforces that the behavior-linked distances are not robust to the unmatched design.

## 8. Claim reconciliation (README fixes)

- **16 distinct models, not 17 (README:116):** the upstream comparison has 17 rows per call type but `logistic3_anchor` and `logistic3_upper1` are the same curve family with identical AICc; there are 16 distinct specifications. (On the two-voice ridge several four-parameter forms also have numerically tied AICc, so the distinct-AICc count there is 14; the distinct specification count is still 16.)
- **Complete-case = equal-weight:** max |Δ| = 0.0 over the 5,850 comparable rows. Both variants are NaN on the same 450 whole-replicate rows (all three families missing together); there is no family-specific missingness. It is not a distinct sensitivity.
- **Paired experiments are administrative (README:344):** 90/139 pairs have different call and control distances (median gap 20 m, max 150 m); 49 pairs are matched. Context and date match in all 139 pairs; 2/139 pairs differ in group size (expID 42, 66).
- **'All three select F+group' reworded (README:204):** among the original six candidates, BIC differences vs F are vocal −21.70 (clear support), heads-up −0.81 (tie), approach +0.81 (F alone slightly better). The six-candidate CV comparison was not re-run in v2, so the earlier "CV preferred F+group" statement remains unverified; only the BIC result above is supported. Adding the call indicator changes the vocal conclusion: the no-F model is 27.37 BIC better than the shipped model.
- **Behavior layer is exploratory/model-dependent:** the joint distances are projections, not measured behavioral ranges; group size is an observational association and not causal.

## 9. Corrected one-paragraph conclusion

Under the four-parameter logistic primary acoustic model, flat calls retain 50% of near-call fidelity to 92.5 m (same-estimator 95% CI 90.5-94.5), modulated calls to 144.6 m (140.4-149.2), and two-voice calls to 131.8 m (131.7-131.9); the two-voice interval is narrow because it is the sampling uncertainty of the mean curve, while its k-profile range (128.1-204.1 m) and model-form range (131.8-173.1 m) show that the steepness is not identified; replicate-level heterogeneity is much wider and is reported separately. No observed 256 m fidelity exceeds 0.5 (n=210, mean 0.279, max 0.419), so the old '≥256 m right-censored' claim is withdrawn. Behaviorally, call trials elicit more response than controls (vocal OR 48.1, 95% CI 17.1-135.3; heads-up OR 6.59, 3.55-12.22); approach controls never approach, so its call effect is structurally separated rather than a finite OR. The within-call fidelity slope is negative and non-significant for vocal (-1.61, p=0.19), and only a weak positive tendency for heads-up (2.33, p=0.068) and approach (4.98, p=0.065). A no-fidelity model beats the shipped vocal model by ΔBIC 27.4. The vocal behavior-linked distances are therefore withdrawn, and the heads-up/approach projections are labelled model-dependent; they are not behavioral measurements. Q3's direct distance odds ratios are null (0.997 any, 1.005 vocal, 0.989 heads-up, 0.988 approach) and call types do not differ, so Q2's projections and Q3's direct estimates answer different questions and the behavior layer remains exploratory.

## 10. Caveats and remaining ambiguity

- F is a generated regressor. The point behavior models are conditional on the point acoustic curve; the joint bootstrap refits the curve within each draw, but the reported point estimates and BIC/CV are not acoustic-uncertainty-adjusted.
- The mod and two-voice steepness is on a flat likelihood ridge. k is reported to two significant figures only; the profile and model-form ranges are the honest uncertainty statements, and they are much wider than the same-estimator CIs for two-voice.
- The acoustic unit has no replicate/recording identifier. The 300 rows are correlated; the same-estimator bootstrap treats replicates as exchangeable sampling units, which is the requested fix but is still an approximation.
- The behavior layer is observational. Group size is not randomised; the weak heads-up/approach slopes are tendencies, not causal fidelity effects. Approach has complete separation (zero controls) and no finite identified call OR.
- The joint behavior bootstrap refits the acoustic curve but remains on the point-k branch: its intervals are conditional on that branch, not fully acoustic-uncertainty-propagated. `q2_behavior_distance_k_sensitivity.csv` quantifies the k-profile-bound shift separately.
- The behavior model uses one within-call fidelity slope shared by flat, modulated and two-voice calls. The call-type ordering of the joint distances is therefore a modelling assumption (three acoustic curves times one behavioral slope), not a tested call-type effect. Q3 finds no call-type differences among calls, which reinforces that the Q2 ordering is not established.
- Q3's comparison uses the old `B_flat_ref` linear-distance logit. Its 50% crossings are extrapolations; its null distance effects are the direct evidence. Recomputing Q3 crossings with average predicted probability over the three observed contexts gives values within ~2 m of the audit's.
- The exact two-voice same-estimator CI is very narrow (<0.2 m) because the crossing is determined by two precise distance means. It is not a statement that the two-voice effective distance is known to 0.2 m; the k-profile and model-form ranges, and the replicate spread, are the relevant uncertainty.

## 11. Output manifest

- `q2_distance_table_v2.csv`
- `q2_selected_parameters_v2.csv`
- `q2_behavior_models.csv`
- `q2_behavior_model_terms.csv`
- `q2_behavior_distance_k_sensitivity.csv`
- `q2_behavior_effects.csv`
- `q2_behavior_link_reconciliation.csv`
- `q2_behavior_linked_distances_v2.csv`
- `q2_behavior_joint_bootstrap_v2.csv`
- `q2_behavior_joint_summary_v2.csv`
- `q2_behavior_effects_summary.csv`
- `q2_bootstrap_weighted_fit.csv`
- `q2_replicate_refit_spread.csv`
- `q2_profile_k_v2.csv`
- `q2_profile_distance_ranges.csv`
- `q2_model_form_distances_v2.csv`
- `q2_distance_gap_sensitivity.csv`
- `q2_data02_claim_checks.csv`
- `q2_claim_checks.csv`
- `figures/F5_v2.pdf`
- `figures/F6_v2.pdf`
- `figures/F_behavior_effects.pdf`

