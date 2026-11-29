# Q4 recommendations — quantified experimental improvements and conservation measures

- Problem: 2026 APMCM Problem C, Problem 4 (P4.5/P4.6)
- Agent: Q4-C, 2026-11-30
- Scope: `q4_work/analysis/` only. No tracked file was modified.
- Companion table: `q4_work/analysis/q4_recommendations.csv` (14 rows: 7 experiment, 7 conservation).
- Evidence base: Q4-B v2 tables (`q4_radius_v2.csv`, `q4_recognition_v2.csv`, `q4_sensitivity.csv`, `q4_scen_v2.csv`, `q4_scen_e_v2.csv`, `q4_responders_v2.csv`, `q4_index_v2.csv`) and the Q3 v2/analysis tables named per item. The raw playback and acoustic counts are read from `2026APMCM_C_Q1Q3/data/raw/Data02_*.csv` and `Data01_*.csv`.

## 0. Evidence policy and corrections to the old recommendations

The playback design is 139 expID pairs / 278 trials (`Data02`), with 139 call trials and 139 silent-control trials. Every number below is either copied from a named CSV or derived from counts in a named CSV. The only derived quantities are:

- the exact Clopper-Pearson 95% upper bound for 0/139, 2.62%, computed from `n_control_yes=0`, `n_control=139` in `q3_work/fix/q3_rate_v2.csv` (the bound itself is not a stored column; Q3 report A36 documents it from the same counts);
- context response rates, Npenguins quartiles, per-call-type approach counts and the 150/200 m cells, computed from `Data02_AfricanPenguins_playbacks_data.csv`;
- percentage changes (P decline 5 to 200 m, entropy radius cuts), computed from the P and radius columns of `q4_index_v2.csv` and `q4_sensitivity.csv`.

Three errors in the old recommendations are explicitly not repeated:

1. **150 m outcome.** The old text counted only a single heads-up event at 150 m and ignored the any-response outcome. The observed call cells are **8 trials, any response 6/8** (flat 2/3, mod 2/3, tv 2/2) and **heads-up 1/8** (flat 0/3, mod 0/3, tv 1/2). Only the conditional heads-up latency rests on one event.
2. **150 m and radii.** The point E=0.5 effectiveness radii end at 39.83/91.98/128.06 m, but that does not make 150 m a behavioural cut-off: 150 m is inside the observed 5-200 m response support, P at 150 m is 0.605/0.670/0.728, and the observed any-response rate is 6/8. The 150 m conclusion is "sparse sampling", not "communication stops".
3. **0/139.** The absence of control approach is a **sample zero**, not a logical impossibility. Its exact 95% upper bound is 2.62%. All text below uses "sample zero" and reports the bound.

Language rule: model outputs are described as "associated with", "scenario", "consistent with" or "index"; the recommendations do not assert measured causal effects of distance, noise or playback on fitness.

## 1. Summary

| ID | Type | Headline | Confidence |
| --- | --- | --- | --- |
| EXP1 | experiment | Add 150-200 m replication; report 6/8 any-response at 150 m honestly | high |
| EXP2 | experiment | Log the observation window per trial for a joint survival model | high |
| EXP3 | experiment | Balance call types and stratify by context and group size | high |
| EXP4 | experiment | Match call/control distances within pairs or randomise the gap | high |
| EXP5 | experiment | Record playback-track identity and model track clustering | moderate |
| EXP6 | experiment | Pre-register combination and latency analyses; increase per-cell n | moderate |
| EXP7 | experiment | Vary and report group size instead of fixing N=8 | high |
| CON1 | conservation | Use the E=0.5 or F=0.5 radii explicitly, according to the target | moderate |
| CON2 | conservation | Treat noise limits as an entropy/20%-decay scenario, not a dose-response | low |
| CON3 | conservation | Do not use playback as an approach-based deterrent | moderate |
| CON4 | conservation | Use paired playback for monitoring, not as a disturbance assay | moderate |
| CON5 | conservation | Restrict use to June 2022, three contexts, 5-200 m, N 1-40 | high |
| CON6 | conservation | Report the observational, model-dependent, weight-sensitive range | moderate |
| CON7 | conservation | Do not use E=0.6/0.7 as recognition thresholds; use F thresholds | moderate |

## 2. Experimental improvements

### EXP1 — Increase long-distance playback replication (150-200 m)

**What.** Add call and control trials at 150-200 m, increase per-cell n, and report raw any-response and heads-up rates per distance and call type next to the model predictions.

**Why (number).** At 150 m there are 8 call trials (flat 3, mod 3, tv 2): any response 6/8 (2/3, 2/3, 2/2) and heads-up 1/8 (0/3, 0/3, 1/2). At 200 m there are 5 call trials with 5/5 any response and 1/5 heads-up. The pooled distance OR for any response is 0.997 per m (95% CI 0.989-1.005, p=0.459), so the data do not show a decline over 5-200 m; what is missing is precision, not a known slope.

**Applies when.** Adding trials inside the observed 5-200 m support, with call type, context and group size balanced against the existing design, and keeping paired call/control trials.

**Does not apply when.** The 150 m raw rate (6/8) is treated as evidence that response is flat to 200 m; the distance slope is imprecise and the 200 m cell has only 5 trials. Long-distance trials remain observational unless distance is randomised.

**Uncertainty.** High confidence in the counts (directly observed). The 6/8 and 5/5 rates are compatible with both a shallow decline and no decline; only added replication can separate them.

### EXP2 — Log the observation window and non-responder censoring time

**What.** Record, for every trial, the scoring start and end, the maximum observation window, and the time at which a non-responder was last observed; adopt a fixed response-scoring rule so non-responders can enter a joint survival model.

**Why (number).** Data02 has no observation-window field, so latency exists only for responders. Heads-up: 55/139 call trials responded and 84 call non-responders have no event time (`n_events`/`n_nonresponders` in `q3_latency_v2.csv`); at 150 m the heads-up latency rests on 1/8 trials. Current latency medians are conditional on response, not population response times.

**Applies when.** Using the same YesNo==1 responder definitions and scoring protocol, and recording the window even when no response occurs.

**Does not apply when.** The window is short or inconsistently applied, or non-response is a scoring omission rather than true censoring; a survival model would then estimate an artefact.

**Uncertainty.** High confidence that the window is absent and that latency is conditional (both directly verifiable). The gain from a joint survival model is a design projection, not a result from the current data.

### EXP3 — Balance stimuli and stratify by context and group size

**What.** Balance playback stimuli across call types, stratify randomisation by behavioural context and group size, and report cell counts with every rate.

**Why (number).** Call trials are 48 flat / 33 mod / 58 tv, while the acoustic reference set is 44/40/24; the 28 tracks are 11/7/10 by type. Any-response rates by context are after 19/36 (52.8%), commuting 35/65 (53.8%) and searching 36/38 (94.7%). Npenguins has median 8 (quartiles 3/15, range 1-40) and OR 0.942 per bird (95% CI 0.903-0.983, p=0.005) for any response; Q3 predictions fix N=8.

**Applies when.** Working within the three observed contexts and 5-200 m, recording group size per trial, and keeping equal track representation where possible.

**Does not apply when.** Balancing is expected to remove track/date confounding: each track carries one call type and 21/28 tracks span 2-4 dates. Context is not randomised in the current data.

**Uncertainty.** High confidence in the imbalance counts and the context/N associations (directly observed). The design benefit of stratification is a projection; context and track effects remain observational.

### EXP4 — Match call and control distances within pairs

**What.** Match call and control distances within each pair, or randomise the call-control distance gap and pre-specify a distance-adjusted paired analysis.

**Why (number).** Distance differs in 90/139 pairs (median absolute gap 20 m, maximum 150 m; 49 exact matches). The heads-up risk difference is +0.204 in the 49 matched pairs versus +0.356 in the 90 mismatched pairs; the conditional-logit distance OR is 0.762 per 10 m (95% CI 0.568-1.022, p=0.070).

**Applies when.** Both arms use the same distance definition and calibration; if the gap is to be estimated rather than adjusted away, randomise it within pairs.

**Does not apply when.** The matched subset (49/139) is treated as a substitute for design: it is a selected subset, the distance coefficient is imprecise and not significant at 5%, and adjustment cannot repair a design in which distance and arm are correlated.

**Uncertainty.** High confidence in the mismatch counts and in the matched-versus-mismatched contrast (directly observed strata). The distance coefficient itself is imprecise (CI includes 1).

### EXP5 — Record playback-track identity and model track clustering

**What.** Record playback-track identity and metadata (stimulus exemplar, date, site, amplitude) and design and analyse with track as a clustering unit.

**Why (number).** The 139 call trials come from 28 tracks (1-10 trials each; median 5; 11 flat, 7 mod, 10 tv); track-level any-response rates span 0-100% (median 63.3%). The design effect for call-arm P(no response) is 1.13 (approximate 95% CI 0.70-2.09; about 25 effective tracks); paired rate-difference contrasts have DE 0.64-1.04.

**Applies when.** Track identity is unique per stimulus exemplar and carried into every trial; cluster-robust or track-bootstrap inference is used when the trial is the unit.

**Does not apply when.** A stable population track-variance component is claimed from 28 tracks: the DE intervals include 1, track is fully confounded with call type, and the control arm has no track ID.

**Uncertainty.** Moderate. The track count and per-type counts are directly observed; the design effect is a bootstrap estimate with an imprecise variance component.

### EXP6 — Pre-register the combination and latency analyses

**What.** Pre-register the response-combination family and latency hypotheses, increase per-cell n before testing, and use exact paired tests with the full combination family reported.

**Why (number).** There are 8 response combinations; five have 0/139 control events (sample zeros; exact 95% upper bound 2.62%) and cell sizes are C001 1, C101 3, C011 5, C110 28, C111 14. The C011 cell has 5 call and 0 control events (exact p=0.0625, BH q=0.100), and the C011 mod-vs-flat contrast in matched samples has p=0.242/0.075/0.178. Heads-up latency has 8 zeros among 55 responders; excluding them moves tv at 50 m from 2.379 s to 3.220 s.

**Applies when.** The combination family and the latency zero rule are specified before data collection, the paired call/control design is retained, and exact McNemar inference is used for sample zeros.

**Does not apply when.** More trials are expected to create control-arm approach events if controls remain silent; exact tests remain the valid marginal inference for sample zeros, and the finite Firth estimates are not identified parameters.

**Uncertainty.** Moderate. The sparsity and fragility are directly observed; the value of pre-registration is a methodological judgement.

### EXP7 — Vary and report group size

**What.** Vary and record group size deliberately (at least N=3, 8 and 15) and report N-conditional response predictions instead of fixing N=8.

**Why (number).** Npenguins has median 8 (quartiles 3/15, range 1-40); the any-response model gives OR 0.942 per additional bird (95% CI 0.903-0.983, p=0.005), while Q3 predictions fix N=8. At d*, Q4 responder scenarios span 1.63-1.78 (q=0.3) to 5.42-5.94 (all-or-none) for N=8.

**Applies when.** Blocking or randomising on N, keeping call type and context comparable, and using N as a design factor rather than a post-hoc covariate.

**Does not apply when.** N is treated as assigned in the current data: it is observed, the OR is associational, and predictions outside the observed 1-40 range are unsupported.

**Uncertainty.** High for the N distribution and the OR (directly estimated). The design recommendation assumes N can be manipulated or blocked; that is a field-design issue, not a result from Data02.

## 3. Conservation recommendations

### CON1 — Use the effectiveness or recognition radii explicitly

**What.** Protect foraging habitat used for acoustic communication within the E=0.5 effectiveness radii of 39.83/91.98/128.06 m (flat/mod/tv), or, if the target is signal recognition, within the F=0.5 recognition radii of 92.5/144.6/131.8 m. State both and do not interchange them.

**Why (number).** E=0.5 point radii are 39.83/91.98/128.06 m; the joint F/P upper envelope is 73.6/140.1/175.2 m and the lower E envelope never reaches 0.5 (E_low at 5 m = 0.411/0.423/0.472). F=0.5 radii are 92.5/144.6/131.8 m.

**Applies when.** The primary equal-weight Fisher-z model is used, P is at N=8 on 5-200 m, and F recognition is on the 4-256 m acoustic support. Apply only to the same population, season and contexts as the playback data.

**Does not apply when.** A radius is treated as a measured habitat-use boundary or as a causal fitness threshold; E and F answer different questions (effectiveness versus similarity to the 1 m reference) and must not be substituted for each other.

**Uncertainty.** Moderate. Radii are model-dependent indices. The joint E upper range is 73.6-175.2 m; F ranges are wide (e.g. mod 128.0-180.1 m, tv 128.1-204.1 m); no causal link to fitness is established.

### CON2 — Treat noise limits as a precautionary scenario

**What.** Treat vessel and industrial-noise limits near colonies as a precautionary scenario, not a measured dose-response: assess the radii under the entropy weighting and a 20% correlation-decay stress case, and always state the weighting used.

**Why (number).** At E=0.5, entropy weighting gives 18.8/66.5/92.7 m versus equal-weight 39.8/92.0/128.1 m (cuts of 52.8%/27.7%/27.7%). A 20% correlation decay leaves all point E(5 m) below 0.5 (0.4759/0.4989/0.4894; the mod margin is 0.00107), but P-upper radii are 36.5/82.1/126.8 m and joint F/P-upper radii 42.4/127.8/127.9 m.

**Applies when.** Only under the scenario that noise acts through reduced cross-representation correlation; the 20% level is a stress test, not an estimated noise effect.

**Does not apply when.** It is presented as evidence that a specific vessel or industrial source degrades communication: no noise, vessel or sea-state measurement enters the data. Colony buffers and at-sea playback radii are also different contexts.

**Uncertainty.** Low. The entropy weighting is an alternative model, not a noise dose; the point all-below-0.5 result is not robust to P uncertainty; the entire noise link is hypothetical.

### CON3 — Do not use playback as an approach-based deterrent

**What.** Do not deploy playback as an approach-based deterrent near colonies, ports or fishing gear. If playback is used, treat approach as a possible unintended outcome and monitor it.

**Why (number).** Approach occurred in 23/139 call trials and 0/139 control trials (risk difference +16.5 pp; exact McNemar p=2.38e-7); the exact 95% upper bound for 0/139 is 2.62%, so zero control approach is a sample zero, not impossibility. Approach occurred in trials of all three call types (flat 4, mod 8, tv 11); within-call differences are not significant (p=0.194).

**Applies when.** Playback is used at 5-200 m with silent controls. A deterrent use would require a dedicated avoidance experiment with an active control.

**Does not apply when.** It is inferred that calls lure birds into unsafe areas. Controls are silent by design, so 0/139 is expected; no deterrent experiment exists; approach is a coarse flag, not a hazard-exposure measure.

**Uncertainty.** Moderate. The call-versus-control association is directly observed and strong; the deterrent-failure recommendation is a precautionary inference from an experiment that did not test deterrence.

### CON4 — Use paired playback for monitoring, not as a disturbance assay

**What.** Use paired call/control playback as a standardised monitoring tool for call responsiveness, fixing distance, context and call-type composition. Do not interpret the response contrast as sensitivity to disturbance.

**Why (number).** Any response occurred in 90/139 call trials (64.7%) versus 18/139 control trials (12.9%): risk difference +51.8 pp (95% CI 43.2-60.4), exact McNemar p=7.75e-20. Vocal was 54.7% vs 3.6%, heads-up 39.6% vs 9.4% and approach 16.5% vs 0%. P falls only 18.2%/15.8%/13.0% from 5 to 200 m (0.695 to 0.569, 0.752 to 0.633, 0.797 to 0.694), while E falls through F.

**Applies when.** Paired call and control trials are run at the same distance where possible, with the same three contexts and call types, N recorded, and all distances within 5-200 m.

**Does not apply when.** The contrast is read as sensitivity to anthropogenic disturbance, or as a population trend. It measures response to playback versus silence.

**Uncertainty.** Moderate. The response contrast is directly observed; the monitoring use is an extrapolation. 90/139 pairs have a distance mismatch; there are 28 tracks and tiny 150 m cells; no detectability or power analysis exists.

### CON5 — Restrict use to the observed scope

**What.** Restrict inference and management use to the observed scope: June 2022, the after/commuting/searching contexts, 5-200 m and group sizes 1-40. Do not extrapolate to non-breeding, nearshore versus pelagic, or other colonies without new data.

**Why (number).** Data02 covers 12 dates from 2022-06-06 to 2022-06-28 only; 3 contexts; 13 distances from 5 to 200 m; Npenguins 1-40 (median 8, quartiles 3/15). Predictions fix N=8; any-response rates are 52.8%/53.8%/94.7% for after/commuting/searching.

**Applies when.** The season, habitat and social context match the 2022 June playback trial set.

**Does not apply when.** The data are used to infer breeding versus non-breeding differences, nearshore versus pelagic differences, or colony-specific baselines: none of these strata are identified.

**Uncertainty.** High confidence in the observed scope (dates, distances, contexts, N range are direct). The restriction itself means that seasonal and habitat generality is unknown, not merely uncertain.

### CON6 — Report the observational, model-dependent range

**What.** State in every management application that the radii and responder counts are observational, model-dependent and weight-sensitive, and report the sensitivity range rather than a single number.

**Why (number).** E=0.5 radii across weight schemes span 18.8-128.9 m (flat 18.8-47.1, mod 66.5-100.4, tv 92.7-128.9; equal primary 39.8/92.0/128.1). The lower E envelope is not identified; the 20% decay point result is not robust (P-upper 36.5/82.1/126.8 m); responders at d* are 5.42/5.67/5.94 (all-or-none) versus 1.63/1.70/1.78 (q=0.3) and 1.06/1.14/1.25 (independent-bird).

**Applies when.** Any use of the index or radii: pair each headline number with its weighting scheme, threshold and N assumption.

**Does not apply when.** The ranges are presented as confidence intervals or as a single best estimate. They mix alternative model structures and a stress scenario.

**Uncertainty.** Moderate. The sensitivity calculations are deterministic model outputs; their interpretation as a plausible range is a judgement. q is a scenario, not an estimated proportion.

### CON7 — Do not use E=0.6/0.7 as recognition thresholds

**What.** Do not use E=0.6 or E=0.7 as recognition thresholds. If a regulation is written in recognition terms, use the F-threshold radii (F=0.5/0.6/0.7) and label them as similarity thresholds.

**Why (number).** At E=0.6 flat is never crossed (maximum E at 5 m = 0.595), while mod gives 34.1 m and tv 49.7 m; at E=0.7 no call type is crossed (maxima 0.595/0.624/0.612). At F=0.6/0.7 all are finite: flat 70.9/48.9 m, mod 121.0/93.6 m, tv 129.9/127.2 m.

**Applies when.** The target is recognition (similarity to the 1 m reference), not effectiveness (recognition multiplied by response).

**Does not apply when.** F is called a recognition probability. It is a spectral-similarity score; F radii use 4-256 m acoustic support and have wide model-form ranges (e.g. tv F=0.5 128.1-204.1 m); 0.5/0.6/0.7 are conventions, not measured perceptual thresholds.

**Uncertainty.** Moderate. The unreachability of E=0.6/0.7 is a deterministic model output; the semantic correction is model-based, and the F thresholds carry model-form uncertainty.

## 4. Traceability map

| ID | Primary CSV evidence |
| --- | --- |
| EXP1 | `Data02_AfricanPenguins_playbacks_data.csv` (150/200 m cells); `q3_logit_v2.csv` (distance OR); `q3_presp_v2.csv` (5-200 m support) |
| EXP2 | `Data02` header (no window); `q3_latency_v2.csv` (55 events, 84 non-responders); `q3_rate_v2.csv` (55/139) |
| EXP3 | `Data02` (48/33/58; contexts; N); `Data01` (44/40/24); `q3_track_inventory.csv` (11/7/10); `q3_logit_v2.csv` (N OR) |
| EXP4 | `q3_distance_matching.csv` (90/139; matched strata); `q3_conditional_logit.csv` (distance OR 0.762) |
| EXP5 | `q3_track_inventory.csv` (28 tracks; rates); `q3_cluster_sensitivity.csv` (DE 1.13; paired DE) |
| EXP6 | `q3_combo_desc.csv` (cell counts; C011 p/q); `q3_combo_model_matched.csv` (matched p); `q3_fix_sensitivity.csv` (zeros; 2.379/3.220) |
| EXP7 | `Data02` (N median/quartiles/range); `q3_logit_v2.csv` (N OR); `q4_responders_v2.csv` (d* scenarios) |
| CON1 | `q4_radius_v2.csv` (E radii; envelopes); `q4_recognition_v2.csv` (F radii) |
| CON2 | `q4_sensitivity.csv` (entropy radii); `q4_scen_e_v2.csv` (20% decay) |
| CON3 | `q3_rate_v2.csv` (23/139; 0/139); `q3_joint_binary_tests.csv` (within-call p); `Data02` (approach by type) |
| CON4 | `q3_rate_v2.csv` (rates; RD; CI); `q4_index_v2.csv` (P 5-200 m) |
| CON5 | `Data02` (dates; contexts; distances; N); `q3_track_inventory.csv` (12 dates); `q3_presp_v2.csv` (5-200 m grid) |
| CON6 | `q4_sensitivity.csv`; `q4_radius_v2.csv`; `q4_scen_e_v2.csv`; `q4_responders_v2.csv` |
| CON7 | `q4_radius_v2.csv` (E=0.6/0.7); `q4_recognition_v2.csv` (F=0.6/0.7); `q4_scen_v2.csv` |

All paths are relative to the repository root `c:/Users/admin/Desktop/亚太杯/math`. The seven Q4-B CSVs are under `q4_work/analysis/`; the Q3 tables are under `q3_work/fix/` or `q3_work/analysis/`.

## 5. What the recommendations do not say

- They do not say that 150 m is a communication boundary. The point E radii stop at 128.06 m, but 150 m is inside the sampled 5-200 m support, P(150 m) is 0.605-0.728, and any response was observed in 6/8 trials.
- They do not say that control birds can never approach. The observation is 0/139 with an exact 95% upper bound of 2.62%; it is a sample zero.
- They do not say that noise, vessels or playback cause fitness changes. Those links are scenarios or associations, and the data contain no noise or vessel measurement.
- They do not say that the weight sensitivity is a confidence interval. It is a set of alternative model structures; the envelopes are plausibility bounds, not joint CIs.
