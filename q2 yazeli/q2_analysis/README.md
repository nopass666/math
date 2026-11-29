# Q2 acoustic fidelity and behavior consistency

This directory contains the current, complete Q2 output package. It accompanies
the main Chinese report in `../README.md` and the consolidated Word report in
the parent directory.

## Data

The acoustic model uses official Data03-11:

- three call types: flat, modulated, two-voice;
- three representations: spectrogram, amplitude spectrum, envelope;
- distances: 4, 8, 16, 32, 64, 128 and 256 m;
- 300 replicate rows per representation.

The behavior model uses Data02:

- 139 paired playback/control experiments;
- 278 observations;
- 28 playback tracks;
- playback distances from 5 to 200 m.

Controls receive zero acoustic input in the behavior model. Call trials receive
the fitted Q2 fidelity for their call type at the recorded distance.

## Acoustic model

For correlation `r_ij(d)`, Fisher-z aggregation is:

```text
z_ij(d) = atanh(r_ij(d))
F_i(d) = tanh(sum_j w_j z_ij(d) / sum_j w_j)
```

The main analysis uses equal representation weights and retains correlation
values on the original [0, 1] scale. Missing correlations are not imputed.

Each call type is summarized by a bounded four-parameter logistic curve:

```text
F_j(d) = L_j + (U_j - L_j) / (1 + exp(k_j * (d - d50_j)))
```

| Call type | L | U | d50 / m | k |
|---|---:|---:|---:|---:|
| flat | 0.1639 | 1.0000 | 74.76 | 0.02243 |
| mod | 0.2300 | 0.8450 | 135.84 | 0.02783 |
| tv | 0.2792 | 0.7672 | 131.34 | 0.44028 |

Seventeen model variants from seven model families were compared. Selection used
leave-one-distance-out RMSE, AICc, monotonicity, boundary plausibility and
weighting sensitivity.

## Operational effective distances

| Threshold | flat | mod | tv |
|---|---:|---:|---:|
| 0.50 | 92.5 m | 144.6 m | 131.8 m |
| 0.60 | 70.9 m | 121.0 m | 129.9 m |
| 0.70 | 48.9 m | 93.6 m | 127.2 m |

The two-voice upper uncertainty bounds may touch 256 m and remain right-censored.
The three thresholds are operational scenarios, not measured perceptual
thresholds.

## Behavior consistency model

All paired call and control rows are included. The selected model for each of
vocal response, heads-up and approach is:

```text
logit P_b(F) = beta0 + betaF * F + betaN * z(log(1 + N))
```

| Behavior | betaF | 95% cluster-robust CI | BIC | Grouped-CV AUC |
|---|---:|---:|---:|---:|
| vocal | 4.144 | 3.170 to 5.118 | 252.05 | 0.844 |
| head-up | 2.705 | 1.816 to 3.594 | 281.42 | 0.736 |
| approach | 6.332 | 3.030 to 9.634 | 131.74 | 0.852 |

Paired rows remain in the same `expID` cluster. Generalization is assessed by
leave-one-experiment-out cross-validation. The bootstrap resamples complete
experiments.

## Behavior-linked distance

At 5 m, the model defines near-call behavioral potential `Pmax`. The main
criterion retains 50% of `Pmax`, converts it to a fidelity threshold, and then
uses the Q2 curve to obtain distance.

| Behavior | flat | mod | tv |
|---|---:|---:|---:|
| vocal | 88.3 m | 143.3 m | 132.3 m |
| head-up | 103.8 m | 161.4 m | 134.1 m |
| approach | 45.4 m | 95.8 m | 129.0 m |

These are distances at which predicted behavioral potential retains half of its
near-call value. They are not 50% conscious-recognition probabilities.

## Figure inventory

- `figures/F4_signal_correlations.pdf`: three acoustic representations.
- `figures/F5_composite_fidelity_fit.pdf`: composite fidelity and logistic fit.
- `figures/F6_effective_distance_forest.pdf`: operational distances.
- `figures/F7_weight_sensitivity.pdf`: fidelity weighting sensitivity.
- `figures/F8_model_form_uncertainty.pdf`: logistic, Hill and Weibull ranges.
- `figures/F10_behavior_fidelity_relationship.pdf`: behavior versus fidelity.
- `figures/F11_joint_response_distance.pdf`: acoustic and behavior profiles.
- `figures/F12_behavior_linked_distance.pdf`: joint effective distances.

PNG versions used by Word are in `docx_figures/`.

## Data inventory

- `q2_long.csv`: 18,900-row long acoustic table.
- `q2_composite.csv`: replicate-level composite fidelity.
- `q2_composite_weighted.csv`: all weighting schemes.
- `q2_model_comparison.csv`: 17 candidate models by call type.
- `q2_selected_parameters.csv`: selected logistic parameters.
- `q2_distance_table.csv`: operational distances and intervals.
- `q2_sensitivity_distances.csv`: weight-scheme sensitivity.
- `q2_model_uncertainty.csv`: model-form uncertainty.
- `q2_behavior_linked_trials.csv`: 278 rows mapped to fidelity.
- `q2_behavior_model_comparison.csv`: behavior-model comparison.
- `q2_behavior_parameters.csv`: behavior coefficients and clustered intervals.
- `q2_behavior_joint_curves.csv`: behavioral profiles at group-size scenarios.
- `q2_behavior_joint_thresholds.csv`: all criterion scenarios.
- `q2_behavior_joint_bootstrap.csv`: 500 complete-experiment resamples.
- `q2_behavior_joint_summary.csv`: estimates, intervals and validity fractions.
- `q2_analysis_notes.md`: concise machine-readable interpretation.

## Reproduction

Run from `q2 yazeli`:

```powershell
python q2_model_compare.py
python q2_complete_analysis.py
python q2_behavior_link_analysis.py
python generate_q2_equations.py
python generate_q2_report.py
```

Random seeds are fixed. The official source data are external to the repository
and are identified in the parent README.

## Figure captions

**F4.** Correlations for the three call types and three acoustic
representations across recording distances.

**F5.** Composite acoustic fidelity and fitted four-parameter logistic curves.

**F6.** Operational effective communication distances with bootstrap intervals.

**F7.** Sensitivity of operational distances to fidelity weighting schemes.

**F8.** Model-form uncertainty among logistic, Hill and Weibull fits.

**F10.** Predicted behavior-response probability as a function of acoustic
fidelity, with paired control and call observations.

**F11.** Joint distance profiles showing acoustic fidelity and behavior
probability at the median group size.

**F12.** Behavior-linked distances at which predicted behavioral potential
retains 50% of its near-call value.
