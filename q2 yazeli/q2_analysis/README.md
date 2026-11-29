# Q2 Acoustic Fidelity and Effective Communication Range

This README contains the completed Q2 workflow, results, figure captions, and
paper-ready interpretation. All figures use English labels and are provided as
vector PDFs.

## 1. Scope

Q2 combines three monotonically related acoustic representations:

1. spectrogram correlation;
2. amplitude-spectrum correlation;
3. amplitude-envelope correlation.

The analysis estimates a composite fidelity function `F(d)`, fits separate
degradation curves for flat, modulated, and two-voice calls, and inverts the
curves at three operational recognition thresholds. The optimized extension
also links the fitted fidelity to paired playback/control behaviour through a
separate logistic layer.

The three thresholds are assumptions introduced for scenario analysis:

| Recognition state | Threshold |
|---|---:|
| Potential recognition | 0.50 |
| Recognition | 0.60 |
| Reliable recognition | 0.70 |

They are not directly measured perceptual thresholds.

## 2. Data processing

The nine source files were converted to a long table with 18,900 theoretical
rows. Every row is identified by call type, replicate, acoustic representation,
and distance. Missing correlations are retained rather than imputed.

### Missing-value audit

The counts below are missing observations within each call type at each
distance and per acoustic representation. The same missing pattern occurs for
the three representations.

| Call type | 4 m | 8 m | 16 m | 32 m | 64 m | 128 m | 256 m |
|---|---|---|---|---|---|---|---|
| Flat | 0 | 0 | 0 | 30 | 150 | 210 | 30 |
| Modulated | 0 | 0 | 0 | 0 | 0 | 210 | 0 |
| Two-voice | 0 | 0 | 0 | 90 | 30 | 330 | 270 |

## 3. Composite fidelity

For each replicate, distance, and available acoustic representation:

```text
z_j = arctanh(r_j)
F(d) = tanh(sum_j w_j z_j / sum_j w_j)
```

The primary equal-weight specification is complemented by the Q1-derived
information weights, CRITIC arithmetic, entropy-weighted geometric,
complete-case, and one-representation-only sensitivity analyses.

The derived family weights are:

| Family | Equal | Q1 information | CRITIC | Entropy |
|---|---|---|---|---|
| spectrogram | 0.3333 | 0.4160 | 0.2966 | 0.2949 |
| amplitude | 0.3333 | 0.3710 | 0.2702 | 0.2670 |
| envelope | 0.3333 | 0.2130 | 0.4331 | 0.4381 |

Fisher-z is our modeling choice, not an official requirement. It keeps `F(d)`
on the original `[0, 1]` correlation scale, so the recognition thresholds retain
their intended interpretation.

## 4. Candidate degradation models

Seventeen fixed-effect model variants were compared. The main families were:

- exponential;
- power law;
- exponential with a noise floor;
- stretched exponential or Weibull decay;
- logistic;
- Hill logistic;
- Gompertz.

Additional variants constrained the near-source plateau or the value at 1 m.
All final fits are bounded to `[0, 1]` and checked for monotonic decline.

Models were fitted to the seven distance-level means with weights proportional
to the number of valid replicates. Selection combined `R2`, distance-wise
leave-one-out RMSE, observation-level AICc, boundary behavior, monotonicity,
and stability of the inferred effective distances.

| Model | Parameters | Mean R2 | Minimum R2 | Mean LOO RMSE | Maximum LOO RMSE | Distance-mean AICc | Replicate-level AICc | Screen |
|---|---|---|---|---|---|---|---|---|
| logistic4 | 4 | 0.978 | 0.958 | 0.063 | 0.088 | -69.678 | -30258.313 | Pass |
| hill4 | 4 | 0.977 | 0.958 | 0.063 | 0.106 | -69.505 | -30230.518 | Not selected |
| weibull4 | 4 | 0.978 | 0.958 | 0.064 | 0.087 | -69.672 | -30235.626 | Pass |
| gompertz4 | 4 | 0.977 | 0.958 | 0.082 | 0.110 | -67.240 | -30218.354 | Not selected |
| logistic3_upper1 | 3 | 0.952 | 0.885 | 0.064 | 0.121 | -103.093 | -29591.139 | Not selected |
| exp2 | 2 | 0.903 | 0.792 | 0.090 | 0.138 | -105.964 | -28276.350 | Not selected |
| exp3_floor | 3 | 0.903 | 0.792 | 0.090 | 0.138 | -84.964 | -28270.332 | Not selected |
| power2 | 2 | 0.589 | 0.438 | 0.178 | 0.193 | -66.069 | -22644.552 | Not selected |

The selected form is a four-parameter logistic model applied separately to each
call type:

```text
F(d) = L + (U - L) / (1 + exp(k * (d - d50)))
```

### Selected parameters

| Call type | L | U | d50 (m) | k |
|---|---|---|---|---|
| Flat | 0.1639 | 1.0000 | 74.76 | 0.02243 |
| Modulated | 0.2300 | 0.8450 | 135.84 | 0.02783 |
| Two-voice | 0.2792 | 0.7672 | 131.34 | 0.44028 |

`Distance-mean AICc` is the primary small-sample model-selection diagnostic
based on the seven distance-level means. `Replicate-level AICc` is a secondary
tie-breaker based on the available replicate-level fidelity rows; it is not
treated as an independent-likelihood AIC because the replicate rows are
correlated. The original independent recording-unit identifiers were not
available, so a formal 63-unit AICc cannot be reconstructed without inventing
group labels.

## 5. Effective distance and uncertainty

For each call type and threshold, the effective distance is the furthest
distance in the observed 4-256 m range for which `F(d)` remains at or above the
threshold.

The 95% intervals are percentile intervals from 300 replicate-level curve
refits. The interval for two-voice calls at high thresholds is right-censored
because some fitted repeat curves remain above the threshold at 256 m.

| Call type | Threshold | Distance (m) | 95% interval (m) | Fit count |
|---|---|---|---|---|
| Flat | 0.50 | 92.5 | 33.1 to 132.7 | 280 |
| Flat | 0.60 | 70.9 | 31.9 to 110.5 | 280 |
| Flat | 0.70 | 48.9 | 19.4 to 83.3 | 272 |
| Modulated | 0.50 | 144.6 | 105.1 to 233.4 | 300 |
| Modulated | 0.60 | 121.0 | 78.8 to 229.1 | 300 |
| Modulated | 0.70 | 93.6 | 50.7 to 225.4 | 300 |
| Two-voice | 0.50 | 131.8 | 130.1 to >=256 | 290 |
| Two-voice | 0.60 | 129.9 | 127.5 to >=256 | 290 |
| Two-voice | 0.70 | 127.2 | 69.6 to >=256 | 269 |

### Behavior-calibrated threshold scenario

As a secondary, non-primary scenario we map the playback behaviors to the
behavior-derived thresholds shown on the video pages: vocal = 0.30, head-up =
0.44, and approach = 0.69. The 0.30 threshold is close to the two-voice noise
floor and is therefore not estimated for that call type.

| Call type | Behavior | Threshold | Distance (m) | Relative height above floor |
|---|---|---|---|---|
| Flat | vocal | 0.30 | 147.7 | 0.163 |
| Flat | head up | 0.44 | 106.3 | 0.330 |
| Flat | approach | 0.69 | 51.2 | 0.629 |
| Modulated | vocal | 0.30 | 209.6 | 0.114 |
| Modulated | head up | 0.44 | 159.4 | 0.341 |
| Modulated | approach | 0.69 | 96.8 | 0.748 |
| Two-voice | vocal | 0.30 | Not estimable | 0.043 |
| Two-voice | head up | 0.44 | 132.9 | 0.329 |
| Two-voice | approach | 0.69 | 127.5 | 0.842 |

## 6. Comparison among call types

Pairwise differences were calculated across repeat-level fitted distances. A
positive difference means that the first call type has the longer effective
range.

| Threshold | Difference | Median difference (m) | 95% interval (m) | P(first > second) |
|---|---|---|---|---|
| 0.50 | tv-mod | 26.4 | -77.8 to 139.4 | 0.735 |
| 0.50 | tv-flat | 87.5 | 4.8 to 195.5 | 0.985 |
| 0.50 | mod-flat | 54.1 | -12.2 to 154.9 | 0.953 |
| 0.60 | tv-mod | 30.6 | -78.1 to 162.9 | 0.790 |
| 0.60 | tv-flat | 84.1 | 24.2 to 211.6 | 0.988 |
| 0.60 | mod-flat | 54.7 | -13.8 to 159.8 | 0.949 |
| 0.70 | tv-mod | 31.3 | -101.8 to 188.5 | 0.728 |
| 0.70 | tv-flat | 78.5 | -5.4 to 228.1 | 0.971 |
| 0.70 | mod-flat | 54.7 | -18.9 to 173.2 | 0.919 |

The evidence is strongest for:

- two-voice calls exceeding flat calls at all thresholds;
- modulated calls exceeding flat calls in most threshold scenarios;
- flat calls having the shortest range.

The ordering between modulated and two-voice calls is threshold-dependent and
is not consistently decisive. At the strict 0.70 threshold, the best-fitting
logistic, Hill, and Weibull models all place two-voice calls farther than
modulated calls, while their bootstrap win probabilities remain modest.

## 7. Sensitivity analysis

The selected logistic form was refitted under equal Fisher-z weighting,
complete-case Fisher-z, Q1-information Fisher-z, CRITIC arithmetic aggregation,
entropy-weighted geometric aggregation, and each single-representation analysis.

| Threshold | Weighting scheme | Flat (m) | Mod (m) | TV (m) |
|---|---|---|---|---|
| 0.5 | Amplitude only | 113.5 | 162.8 | 133.7 |
| 0.5 | Complete-case Fisher-z | 92.5 | 144.6 | 131.8 |
| 0.5 | CRITIC arithmetic | 79.8 | 136.6 | 181.0 |
| 0.5 | Entropy geometric | 71.0 | 129.3 | 171.1 |
| 0.5 | Envelope only | 39.5 | 80.9 | 94.8 |
| 0.5 | Equal-weight Fisher-z | 92.5 | 144.6 | 131.8 |
| 0.5 | Q1-information Fisher-z | 100.3 | 149.7 | 132.3 |
| 0.5 | Spectrogram only | 110.4 | 150.8 | 132.7 |
| 0.6 | Amplitude only | 90.3 | 143.9 | 131.8 |
| 0.6 | Complete-case Fisher-z | 70.9 | 121.0 | 129.9 |
| 0.6 | CRITIC arithmetic | 56.2 | 106.7 | 141.6 |
| 0.6 | Entropy geometric | 48.4 | 99.1 | 129.5 |
| 0.6 | Envelope only | 19.5 | 44.1 | <4 |
| 0.6 | Equal-weight Fisher-z | 70.9 | 121.0 | 129.9 |
| 0.6 | Q1-information Fisher-z | 79.0 | 127.9 | 130.5 |
| 0.6 | Spectrogram only | 92.3 | 131.7 | 131.0 |
| 0.7 | Amplitude only | 66.8 | 123.7 | 129.9 |
| 0.7 | Complete-case Fisher-z | 48.9 | 93.6 | 127.2 |
| 0.7 | CRITIC arithmetic | 32.0 | 70.4 | 63.7 |
| 0.7 | Entropy geometric | 25.2 | 62.4 | 34.7 |
| 0.7 | Equal-weight Fisher-z | 48.9 | 93.6 | 127.2 |
| 0.7 | Q1-information Fisher-z | 57.2 | 103.3 | 128.2 |
| 0.7 | Spectrogram only | 73.3 | 110.8 | 129.0 |

### Number of schemes in which each call type ranks first

| Threshold | Flat first | Mod first | TV first | Unreachable |
|---|---|---|---|---|
| 0.50 | 0 | 5 | 3 | 0 |
| 0.60 | 0 | 3 | 5 | 0 |
| 0.70 | 0 | 2 | 5 | 1 |

Model-form sensitivity is also reported in `q2_all_model_distances.csv`.

### Model-form uncertainty

Instead of WAIC-averaging curves, the main logistic distance is compared with
the corresponding Hill and Weibull distances. The range is an uncertainty
band, not a new averaged model.

| Call type | Threshold | Logistic | Model range |
|---|---|---|---|
| Flat | 0.50 | 92.5 | 89.4-92.5 |
| Modulated | 0.50 | 144.6 | 144.6-147.2 |
| Two-voice | 0.50 | 131.8 | 131.8-138.7 |
| Flat | 0.60 | 70.9 | 67.3-70.9 |
| Modulated | 0.60 | 121.0 | 120.3-121.0 |
| Two-voice | 0.60 | 129.9 | 129.9-133.1 |
| Flat | 0.70 | 48.9 | 47.4-48.9 |
| Modulated | 0.70 | 93.6 | 92.8-93.6 |
| Two-voice | 0.70 | 127.2 | 125.8-127.2 |

### Two-voice transition-band evidence

The strongest change in two-voice fidelity lies in the unsampled interval
between 64 and 128 m. The profile-likelihood interval for the logistic
steepness parameter is reported to make this identifiability issue explicit.

| Call type | Distance (m) | Mean correlation | SD | N |
|---|---|---|---|---|
| Flat | 64 | 0.596 | 0.200 | 750 |
| Flat | 128 | 0.359 | 0.130 | 690 |
| Flat | 256 | 0.176 | 0.068 | 870 |
| Modulated | 64 | 0.767 | 0.137 | 900 |
| Modulated | 128 | 0.553 | 0.175 | 690 |
| Modulated | 256 | 0.250 | 0.071 | 900 |
| Two-voice | 64 | 0.752 | 0.142 | 870 |
| Two-voice | 128 | 0.654 | 0.151 | 570 |
| Two-voice | 256 | 0.276 | 0.112 | 630 |

| Call type | k MLE | Profile range | Touches grid |
|---|---|---|---|
| Flat | 0.0224 | 0.0157 to 0.0431 | No |
| Modulated | 0.0278 | 0.0086 to >=2.0 | Yes |
| Two-voice | 0.4403 | 0.0061 to >=2.0 | Yes |

## 8. Figures

### F4. Signal correlations by call type and acoustic representation

File: `figures/F4_signal_correlations.pdf`

Caption: Mean correlation with the 1 m reference across seven recording
distances. Rows show flat, modulated, and two-voice calls; columns show
spectrogram, amplitude-spectrum, and envelope correlations. Error bars show one
standard deviation across available replicate observations. Distance is shown
on a logarithmic scale.

### F5. Composite fidelity and fitted degradation models

File: `figures/F5_composite_fidelity_fit.pdf`

Caption: Composite acoustic fidelity and fitted four-parameter logistic
degradation curves for the three call types. Points and vertical bars show the
mean and one standard deviation of replicate fidelity at each distance. Dashed
horizontal lines mark the 0.50, 0.60, and 0.70 operational recognition
thresholds.

### F6. Effective distance with uncertainty

File: `figures/F6_effective_distance_forest.pdf`

Caption: Estimated effective communication distance under potential,
recognition, and reliable-recognition thresholds. Points show the fitted
distance and horizontal lines show the 95% bootstrap uncertainty interval.
Arrows marked `>=256` indicate right-censored intervals within the observed
distance range.

### F7. Weighting-scheme sensitivity

File: `figures/F7_weight_sensitivity.pdf`

Caption: Effective-distance sensitivity to the fidelity aggregation scheme at
the three recognition thresholds. Each panel compares equal-weight Fisher-z,
complete-case Fisher-z, CRITIC arithmetic, entropy geometric, and
single-representation fidelity definitions.

### F8. Model-form uncertainty

File: `figures/F8_model_form_uncertainty.pdf`

Caption: Logistic, Hill, and Weibull fidelity curves for each call type. The
logistic curve is the selected main model, and the shaded region spans the
minimum-to-maximum fitted fidelity among the three plausible model forms.

### F9. Behavior-calibrated threshold scenario

File: `figures/F9_behavior_calibrated_thresholds.pdf`

Caption: Fitted logistic curves with secondary behavior-calibrated thresholds
for vocalization, head-up, and approach. The two-voice noise floor is shown
because the 0.30 vocalization threshold is too close to that floor for a stable
distance inversion.

## 9. Paper-ready conclusion

The data support a bounded logistic degradation model with a low-distance
plateau, an intermediate transition, and a persistent noise floor. Flat calls
consistently have the shortest effective range. Modulated calls provide a
longer range at the lower recognition threshold, whereas two-voice calls retain
greater fidelity in the far-distance tail and have the clearest advantage under
the strictest recognition criterion. The latter distinction should be described
as a robust tendency rather than a conclusive ranking because the uncertainty
intervals for modulated and two-voice calls overlap.

## 10. Limitations

- The distance experiment covers only 4-256 m; estimates outside this range are
  extrapolations.
- The thresholds are scenario definitions, not measured perceptual thresholds.
- The 300 rows are correlated reproducibility or bootstrap repetitions and are
  not 300 independent field experiments.
- AICc based on seven distance means is used as a comparative diagnostic, not
  as formal evidence from independent observations. A replicate-level AICc is
  used only as a secondary tie-breaker because independent unit labels are not
  available.
- Some replicate curves are right-censored at 256 m; interval upper endpoints
  must retain this censoring flag.
- Behavioral response probability is estimated separately in Q3 and is not
  treated as a substitute for acoustic fidelity.
- The behavior-calibrated thresholds are a secondary scenario, not the primary
  definition. The 0.30 threshold has a circularity risk because it was derived
  near the estimated noise floor.
- The steep two-voice curve is partly an identifiability problem caused by the
  missing observations between 64 and 128 m.

## 11. Output inventory

- `q2_long.csv`: 18,900-row long table of the three correlation families.
- `q2_composite.csv`: replicate-level primary composite fidelity.
- `q2_composite_weighted.csv`: replicate-level fidelity under every weighting scheme.
- `q2_distance_summary.csv`: mean and standard deviation by call type and distance.
- `q2_model_comparison.csv`: performance metrics for every call-type/model pair.
- `q2_model_global_summary.csv`: model-family comparison across call types.
- `q2_selected_parameters.csv`: final logistic parameters.
- `q2_distance_table.csv`: effective distances and uncertainty intervals.
- `q2_ranking.csv`: pairwise distance differences and win probabilities.
- `q2_all_model_distances.csv`: model-form sensitivity.
- `q2_weight_schemes.csv`: equal, Q1-information, CRITIC, and entropy weights.
- `q2_sensitivity_distances.csv`: weighting-scheme sensitivity.
- `q2_sensitivity_parameters.csv`: fitted parameters under each weighting scheme.
- `q2_rank_stability.csv`: call-type ordering under each weighting scheme.
- `q2_behavior_threshold_distances.csv`: behavior-calibrated secondary scenario.
- `q2_model_uncertainty.csv`: logistic, Hill, and Weibull distance range.
- `q2_transition_evidence.csv`: observed correlations at 64, 128, and 256 m.
- `q2_profile_k.csv`: profile-likelihood range for logistic steepness.

## 12. Reproduction

Run from the project root:

```powershell
python q2_model_compare.py
python q2_complete_analysis.py
python q2_behavior_link_analysis.py
```

The analysis uses the bundled Python environment with NumPy, pandas, and
ReportLab. Random seeds are fixed in all scripts.

## 13. Optimized behaviour-linked extension

The earlier `q2_behavior_threshold_distances.csv` table and F9 figure are
retained as version-1 diagnostics only. The final behaviour layer is generated
by `q2_behavior_link_analysis.py`.

The final layer uses all 278 paired playback/control rows. For a call trial,
`F` is the fitted Q2 fidelity of its call type at the recorded distance. A
control trial is assigned zero acoustic input, `F=0`. The selected model is:

```text
logit P_b(F) = beta0 + betaF * F + beta_group * z(log(1+N))
```

The paired call/control rows remain in the same experiment cluster.
Generalization is assessed with leave-one-experiment-out cross-validation and
interval estimation uses an experiment-clustered bootstrap.

| Behaviour | betaF | Cluster-robust 95% CI | Grouped-CV AUC |
|---|---:|---:|---:|
| Vocal | 4.144 | 3.170 to 5.118 | 0.844 |
| Heads-up | 2.705 | 1.816 to 3.594 | 0.736 |
| Approach | 6.332 | 3.030 to 9.634 | 0.852 |

The new joint distance is the distance at which the predicted behavioural
potential retains 50% of its 5 m near-call value. It is not a 50% conscious
recognition probability. For median group size:

| Behaviour | Flat | Modulated | Two-voice |
|---|---:|---:|---:|
| Vocal | 88.3 m | 143.3 m | 132.3 m |
| Heads-up | 103.8 m | 161.4 m | 134.1 m |
| Approach | 45.4 m | 95.8 m | 129.0 m |

New outputs:

- `q2_behavior_linked_trials.csv`
- `q2_behavior_model_comparison.csv`
- `q2_behavior_parameters.csv`
- `q2_behavior_joint_curves.csv`
- `q2_behavior_joint_thresholds.csv`
- `q2_behavior_joint_bootstrap.csv`
- `q2_behavior_joint_summary.csv`
- `figures/F10_behavior_fidelity_relationship.pdf`
- `figures/F11_joint_response_distance.pdf`
- `figures/F12_behavior_linked_distance.pdf`

### Figure captions

**F10.** Behaviour response probabilities as functions of the fitted acoustic
fidelity. Control trials are assigned zero acoustic input, and call trials are
coloured by flat, modulated and two-voice call type. Curves show group-size
quartiles; the solid curve is the median group size.

**F11.** Joint distance profiles. Solid curves show Q2 acoustic fidelity and
dashed curves show the predicted behaviour probability at the median group
size. The dotted vertical line marks the 200 m playback-data horizon.

**F12.** Behaviour-linked effective distances at which predicted behavioural
potential retains 50% of its near-call value. Intervals are 95% experiment-
cluster bootstrap intervals, conditional on the fitted Q2 logistic curve.
