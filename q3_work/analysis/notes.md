# Q3-B notes: response combinations and response intensity

2026 APMCM Problem C, Problem 3 (P3.4–P3.6). All models use the raw
`Data02_AfricanPenguins_playbacks_data.csv` (278 rows = 139 paired `expID`s).
No tracked file was modified; everything below is under `q3_work/analysis/`.
Every number is taken from the accompanying CSVs.

## 0. Outputs

Combination family: `q3_combo_desc.csv`, `q3_combo_model.csv`,
`q3_combo_tests.csv`, `q3_combo_model_fit.csv`, `q3_combo_pred.csv`,
`q3_combo_pred_grid.csv`, `q3_hurdle.csv`, `q3_hurdle_tests.csv`,
`q3_hurdle_pred.csv`, `q3_joint_binary.csv`, `q3_joint_binary_tests.csv`,
`q3_conditional_logit.csv`, `q3_distance_matching.csv`,
`q3_combo_model_matched.csv`, `figures/F_combo_model.pdf`.

Intensity family: `q3_intensity.csv`, `q3_intensity_fit.csv`,
`q3_intensity_checks.csv`, `q3_intensity_pred.csv`,
`q3_responder_definition.csv`, `q3_latency_clip_sensitivity.csv`,
`figures/F_intensity.pdf`.

Scripts: `scripts/q3_common.py` (Firth/ridge multinomial engine, cluster
sandwich), `scripts/q3_combo.py`, `scripts/q3_intensity.py`,
`scripts/q3_latency_clip.py`, `scripts/run_all.py`. Seed 20261126.

## 1. Data, definitions and estimator structure

### 1.1 Structure

278 rows, 139 `expID`s, each with one call and one control row. Distances are
the 13 observed playback levels **5–200 m** (not the 4–256 m Q4 grid); all
predictions below are restricted to the observed support. `PlaybackTrack` has
29 strings, of which one is the literal `"control"`; there are 28 genuine
natural-call tracks.

Eight combinations of (HeadsUp, Vocal, Approach), call/control counts:

| Combo | Label | call | control |
|---|---|---:|---:|
| C000 | none | 49 | 121 |
| C100 | heads-up only | 10 | 13 |
| C010 | vocal only | 29 | 5 |
| C001 | approach only | 1 | 0 |
| C110 | heads-up + vocal | 28 | 0 |
| C101 | heads-up + approach | 3 | 0 |
| C011 | vocal + approach | 5 | 0 |
| C111 | all three | 14 | 0 |

Component responses (call/control): any 90/18, heads-up 55/13, vocal 76/5,
approach 23/0. Five combinations have **zero control observations**; this is a
structural zero, not a sparse accident.

### 1.2 Responder definition (audit correction)

Primary intensity models select responders by the YesNo flag, not by a
non-missing latency. The difference is material
(`q3_responder_definition.csv`):

| Behaviour | YesNo==1 | latency non-missing | extra rows | what the extra rows are |
|---|---:|---:|---:|---|
| vocal | 81 | 85 | 4 (expID 34, 80, 136, 160) | `VocalYesNo=0` but `VocalNcalls` 1–4 |
| heads-up | 68 | 68 | 0 | definitions identical |
| approach | 23 | 28 | 5 (expID 25, 53, 80, 129, 130) | `ApproachYesNo=0`, `ApproachDuration=0` |

The 4 extra vocal rows all have positive call counts; the legacy latency set is
therefore exactly the `vocal_nb_plus_inconsistent` sensitivity model (n=85).
The 5 extra approach rows have zero duration and are **not** usable in a
duration model: including them would treat no-response as a zero duration,
which the problem statement forbids. They are excluded, and `q3_intensity_checks.csv`
records this explicitly. The corrected approach model has n=23, not 28.

### 1.3 Within-pair distance mismatch

Call and control distances differ in **90/139 pairs** (median absolute gap
20 m, maximum 150 m); 49 pairs are exactly matched, 60 within 10 m, 84 within
20 m; `Npenguins` differs in 2 pairs. The McNemar tests and the models are
therefore not distance-matched by design. Responses by stratum
(`q3_distance_matching.csv`):

| Stratum | n pairs | any diff (p) | heads-up diff (p) | vocal diff (p) | approach diff (p) |
|---|---:|---|---|---|---|
| all | 139 | +0.518 (7.75e-20) | +0.302 (1.31e-10) | +0.511 (1.51e-19) | +0.165 (2.38e-07) |
| exact match | 49 | +0.510 (1.62e-06) | +0.204 (6.35e-03) | +0.551 (1.12e-07) | +0.184 (3.91e-03) |
| mismatch | 90 | +0.522 (1.42e-14) | +0.356 (1.94e-08) | +0.489 (1.34e-12) | +0.156 (1.22e-04) |
| within 10 m | 60 | +0.533 (1.94e-08) | +0.250 (2.75e-04) | +0.550 (1.02e-08) | +0.200 (4.88e-04) |

The heads-up effect is visibly larger in the 90 mismatched pairs (+0.356) than
in the 49 matched pairs (+0.204). The direction survives matching, but the
heads-up effect size is distance-sensitive.

### 1.4 Zero and ceiling values

- No responder has a zero count/duration: among `VocalYesNo=1` (81),
  `HeadsUpYesNo=1` (68) and `ApproachYesNo=1` (23) the outcomes are strictly
  positive.
- `HeadsUpDuration` = 60 s in 4/55 call heads-up responders (0/13 controls).
- `ApproachDuration` = 60 s in 7/23 approach responders. This looks like an
  observation ceiling; every duration model is therefore also fitted with the
  60 s rows excluded (`q3_intensity_fit.csv`).
- Heads-up latency has 8 exact zeros among the 55 call responders; the
  clip-vs-exclude sensitivity is reported in §3.5.

## 2. Response-combination model

### 2.1 Estimator and why the unpenalized model cannot be used

The unpenalized 8-category multinomial logit (CallType4 + Context + Distance +
Npenguins) **fails**: 5 of the 7 non-reference combinations have no control
observation, the likelihood is maximized at the boundary, and statsmodels
overflows to NaN (`q3_combo_model_fit.csv`, row `combo8_full_unpenalized`).

The primary model is a **Firth (Jeffreys-prior) penalized multinomial logit**
with the same 8 categories (C000 reference), 56 parameters, and cluster-robust
sandwich SE by `expID` (139 clusters) at the penalized estimate. The Jeffreys
penalty is analytic; the Hessian is a central finite difference of the analytic
penalized gradient. The implementation was validated against an independent
binary Firth logistic fit (max absolute coefficient difference < 1e-5 on the
vocal model). Convergence: 64 BFGS iterations, gradient max 1.15e-07,
unpenalized log-likelihood −267.677, penalty 28.052, penalized objective
295.729.

**Parameterization.** `Type` (call/control) and `CallType` (flat/mod/tv) are
algebraically collinear because call = flat+mod+tv. The identified
parameterization is a 4-level `CallType4` factor with control as reference.
"Call vs control" is therefore reported as (i) flat/mod/tv vs control and
(ii) their equal-weighted average; "CallType" is reported as within-call
contrasts (mod vs flat, tv vs flat, tv vs mod). Fitting both `Type` and
`CallType` in one additive model would be rank-deficient.

### 2.2 Call-vs-control and CallType effects

Average call-vs-control RRR per combination, relative to **no response**
(`q3_combo_model.csv`, term `call_vs_control_avg`):

| Combo | RRR | 95% CI | p | BH q | status |
|---|---:|---|---:|---:|---|
| C100 heads-up only | 2.196 | 0.871–5.532 | 0.095 | 0.095 | identified |
| C010 vocal only | 17.34 | 5.111–58.82 | 4.70e-06 | 5.48e-06 | identified |
| C001 approach only | 15.85 | 7.007–35.87 | 3.28e-11 | 7.65e-11 | Firth, structural zero |
| C110 heads-up+vocal | 183.6 | 98.93–340.9 | 2.69e-61 | 1.88e-60 | Firth, structural zero |
| C101 heads-up+approach | 17.99 | 6.593–49.07 | 1.67e-08 | 2.33e-08 | Firth, structural zero |
| C011 vocal+approach | 31.39 | 10.87–90.69 | 1.92e-10 | 3.36e-10 | Firth, structural zero |
| C111 all three | 108.5 | 51.76–227.6 | 2.38e-35 | 8.31e-35 | Firth, structural zero |

For the five structural-zero combinations the true RRR is infinite (0 control
events); the Firth value is a finite penalized estimate, **not an identified
parameter**, and its model-based p is not a valid test of the infinite truth.
The valid marginal test for those combinations is the exact paired McNemar in
§2.3. C100 and C010 are the only non-reference combinations observed in both
arms; C010 is strongly elevated, C100 is not (p=0.095).

The C100 RRR deserves care: it is >1 relative to *no response*, while the
absolute probability of heads-up-only is **lower** on call trials
(predicted 0.049 flat, 0.100 control) because the no-response probability
collapses much more (0.363 flat vs 0.837 control). RRRs in a multinomial logit
are relative to the baseline category and must not be read as risk differences;
the predicted probabilities in §2.6 are the right scale for that comparison.

Within-call CallType contrasts (`q3_combo_model.csv`, family
`calltype_within`):

| Combo | Contrast | RRR | 95% CI | p | BH q |
|---|---|---:|---|---:|---:|
| C011 | mod vs flat | 9.822 | 2.866–33.67 | 2.78e-04 | 5.84e-03 |
| C011 | tv vs flat | 4.726 | 1.310–17.05 | 0.0177 | 0.186 |
| C001 | tv vs flat | 2.757 | 1.005–7.559 | 0.0488 | 0.342 |
| all others | — | — | — | >0.05 | >0.34 |

Global tests (`q3_combo_tests.csv`): all 21 call-vs-control coefficients
χ²=565.26, df=21, p<1e-10; all 14 within-call contrasts χ²=31.20, df=14,
p=0.0052. The global within-call signal is dominated by C011 (χ²=15.84) and,
to a lesser extent, C001 (χ²=4.32).

**C011 is sparse and the CallType signal is not robust.** C011 has n=5 overall
(flat 0, mod 3, tv 2; 0 controls). The full-sample mod-vs-flat estimate
9.82 [2.87, 33.67] is based on 3 mod events and 0 flat events. In
distance-matched subsamples (`q3_combo_model_matched.csv`) the same contrast is
36.2 [0.089, 14836] p=0.242 (49 exact-match pairs), 13.8 [0.765, 249.5]
p=0.075 (60 pairs within 10 m), and 8.23 [0.384, 176.3] p=0.178 (84 pairs
within 20 m). The collapsed profile model and the exact paired test also do not
confirm it (below). We therefore report the C011 result as **exploratory**: a
nominal, sparse signal that modulated calls produce the vocal+approach
combination more often than flat calls, not a confirmed effect.

### 2.3 Exact paired tests replace the 1e-4 permutation floor

The shipped `q3_combo.csv` used a global label permutation with a (k+1)/(n+1)
floor of 1e-4. That test ignores pairing and cannot resolve the strong cells.
`q3_combo_desc.csv` uses the exact two-sided paired McNemar (binomial on the
discordant pairs), with BH across the 8 combinations:

| Combo | call-only / control-only discordant | exact p | BH q |
|---|---:|---:|---:|
| C000 none | 2 / 74 | 7.748e-20 | 6.198e-19 |
| C100 heads-up only | 8 / 11 | 0.648 | 0.740 |
| C010 vocal only | 27 / 3 | 8.430e-06 | 2.248e-05 |
| C001 approach only | 1 / 0 | 1.000 | 1.000 |
| C110 heads-up+vocal | 28 / 0 | 7.451e-09 | 2.980e-08 |
| C101 heads-up+approach | 3 / 0 | 0.250 | 0.333 |
| C011 vocal+approach | 5 / 0 | 0.0625 | 0.100 |
| C111 all three | 14 / 0 | 1.221e-04 | 2.441e-04 |

The exact p for no-response is 7.75e-20, matching the audit's independent
recomputation. The strong cells are C000, C010, C110 and C111; C011 is
suggestive but not significant after BH (q=0.100); C100/C101 are not.

### 2.4 Sensitivity: hurdle decomposition

To separate "whether to respond" from "which profile", the response is
decomposed as P(combo) = P(any response) × P(profile | any response)
(`q3_hurdle.csv`, `q3_hurdle_tests.csv`).

Stage 1, binary any-response logit (n=278, 139 clusters): ORs vs control are
flat 13.07 [6.161, 27.71], mod 15.30 [6.154, 38.05], tv 19.88 [8.507, 46.45]
(p=2.1e-11, 4.4e-9, 5.1e-12); commuting 0.849 [0.348, 2.077], searching 1.794 [0.666, 4.833],
Distance per 10 m 0.970 [0.894, 1.052], Npenguins 0.942 [0.903, 0.983]
(p=0.0054). Cluster-robust Wald tests: CallType 3 df χ²=68.87, p<1e-10;
within-call 2 df χ²=0.937, p=0.626; Context 2 df χ²=3.349, p=0.187; Distance
1 df χ²=0.550, p=0.458. The three call types do not differ for engagement.

Stage 2, conditional profile among the 90 call responders (4 profiles: HU
only reference, vocal only, HU+vocal, any approach; cluster by expID, 90
clusters): no mod/tv coefficient survives BH (per-profile Wald p=0.237,
0.338, 0.849; global 6 df χ²=9.329, p=0.156). The collapsed "any approach"
category dilutes the specific C011 signal; this is evidence against
over-interpreting C011, consistent with §2.2.

### 2.5 Sensitivity: three separate binary logits

`q3_joint_binary.csv` fits heads-up, vocal and approach separately with the
same covariates (CallType4 + Context + Distance + Npenguins; cluster by expID;
approach uses Firth because control is 0/139).

| Behavior | flat vs control OR | mod vs control OR | tv vs control OR | within-call p | method |
|---|---|---|---|---|---|
| heads-up | 8.038 [3.663, 17.64] | 8.301 [3.429, 20.10] | 5.030 [2.321, 10.90] | 0.454 | logit |
| vocal | 52.13 [14.93, 181.9] | 41.07 [11.05, 152.6] | 61.08 [18.23, 204.6] | 0.709 | logit |
| approach | 28.35 [11.40, 70.52] | 82.60 [37.57, 181.6] | 66.02 [34.17, 127.6] | 0.194 | Firth |

All call-vs-control effects are large; within-call differences are not
significant for any behaviour. The approach ORs are Firth-penalized with a
structural zero (0/139 control approaches); their true values are infinite.
Npenguins is negatively associated with heads-up (OR 0.9415 [0.9036, 0.9811],
p=0.0041) and vocal (0.9454 [0.8976, 0.9958], p=0.0340).

### 2.6 Predicted probabilities and distance support

`q3_combo_pred.csv` gives observed and Firth-predicted marginal probabilities
by arm/type (averaged over each group's covariate mix) and at a reference
profile (Context=after, 50 m, 10 penguins). The fit is good in the well
supported cells: e.g. control no-response 0.837 predicted vs 0.871 observed;
control vocal-only 0.040 vs 0.036; flat no-response 0.363 vs 0.396; flat
HU+vocal 0.295 vs 0.312; tv vocal-only 0.285 vs 0.310. Firth spreads ~0.004–
0.005 probability to each never-observed control approach combination, whereas
the observed value is exactly 0; this is the expected effect of the penalty,
not evidence that controls approach.

`q3_combo_pred_grid.csv` reports predicted probabilities at **50/100/150 m**
(Context=after, Npenguins=10), all within the 5–200 m support. Support counts
at 50/100/150 m are: control 19/22/8, flat 4/14/3, mod 8/5/3, tv 9/11/2. The
150 m cells are sparse (flat n=3, mod n=3, tv n=2) and the intervals there
should be read as wide; no extrapolation beyond 5–200 m is made.

### 2.7 Model comparison

`q3_combo_model_fit.csv` reports AIC/BIC and 10-fold grouped-by-expID CV
log-loss (binary models also CV AUC). The full 8-category Firth model has no
interpretable AIC/BIC because the likelihood is at the boundary; the nested
comparison is therefore run on the two regular sub-models.

Binary any-response (n=278):

| Model | AIC | BIC | CV log-loss | CV AUC | LR vs previous |
|---|---:|---:|---:|---:|---:|
| M1 Type only | 291.57 | 298.82 | 0.5232 | 0.781 | — |
| M2 + Context | 280.72 | 295.23 | 0.5063 | 0.829 | χ²=14.85, df=2, p=0.0006 |
| M3 + Distance | 282.37 | 300.51 | 0.5101 | 0.821 | χ²=0.351, df=1, p=0.554 |
| M4 + Npenguins | 275.28 | 297.05 | 0.5020 | 0.846 | χ²=9.085, df=1, p=0.0026 |
| M5 + CallType4 | 278.35 | 307.37 | 0.5089 | 0.836 | χ²=0.940, df=2, p=0.625 |

M4 is best by AIC and CV; M2 is best by BIC. Adding CallType4 (M5) does not
improve any criterion, confirming that the three call types do not differ in
engagement probability. Distance does not improve the model (p=0.554); colony
size does (p=0.0026).

Conditional 4-profile model among 90 call responders:

| Model | AIC | BIC | CV log-loss | LR vs previous |
|---|---:|---:|---:|---:|
| M1 CallType only | 240.31 | 262.81 | 1.352 | — |
| M2 + Context | 247.67 | 285.17 | 1.701 | χ²=4.642, df=6, p=0.590 |
| M3 + Distance | 246.42 | 291.42 | 1.731 | χ²=7.250, df=3, p=0.064 |
| M4 + Npenguins | 250.99 | 303.49 | 1.773 | χ²=1.427, df=3, p=0.699 |

M1 is best by AIC, BIC and CV. The profile model has weak predictive power
(CV log-loss 1.35 vs ln 4 = 1.386 for a uniform forecast), which is expected
for a 4-category profile among only 90 responders.

### 2.8 Distance-matched and conditional-logit sensitivity

Two paired analyses address the 90/139 distance mismatches.

**Conditional (fixed-effects) logit** (`q3_conditional_logit.csv`), groups =
expID; concordant pairs contribute no information; Npenguins is omitted
because only 2/139 pairs differ within pair.

| Behavior | Model | Type OR [95% CI] | p | Distance OR per 10 m [95% CI] | discordant pairs |
|---|---|---|---:|---|---:|
| any | Type only | 37.00 [9.083, 150.7] | 4.68e-07 | — | 76 |
| any | + Distance | 35.68 [8.746, 145.5] | 6.26e-07 | 0.934 [0.655, 1.334] | 76 |
| heads-up | Type only | 15.00 [4.661, 48.25] | 5.58e-06 | — | 48 |
| heads-up | + Distance | 18.52 [4.431, 77.39] | 6.33e-05 | 0.762 [0.568, 1.022] | 48 |
| vocal | Type only | 36.50 [8.958, 148.7] | 5.19e-07 | — | 75 |
| vocal | + Distance | 35.50 [8.619, 146.2] | 7.72e-07 | 0.966 [0.693, 1.347] | 75 |
| approach | Type only | ∞ (not estimable) | 2.38e-07 (exact McNemar) | — | 23 |

The conditional OR is a within-pair (discordant-pair) estimand, not the
marginal pooled OR (16.05 in the old logit). It adjusts for the within-pair
distance gap: the heads-up distance coefficient is OR 0.762 per 10 m
(p=0.070), consistent with the distance mismatch inflating the marginal
heads-up effect. All three estimable behaviours retain a strong Type effect.

**Distance-matched Firth models** (`q3_combo_model_matched.csv`): refitting the
8-category Firth model to exact-match (49 pairs), ≤10 m (60 pairs) and ≤20 m
(84 pairs) subsamples gives the following average call-vs-control RRRs:

| Combo | Full sample | exact match | ≤10 m | ≤20 m |
|---|---:|---:|---:|---:|
| C100 | 2.196 | 1.034 | 0.996 | 0.991 |
| C010 | 17.34 | 28.59 | 16.27 | 12.46 |
| C001 | 15.85 | 20.01 | 15.17 | 14.52 |
| C110 | 183.6 | 54.85 | 61.61 | 82.06 |
| C101 | 17.99 | 12.24 | 17.76 | 15.07 |
| C011 | 31.39 | 30.24 | 22.36 | 21.04 |
| C111 | 108.5 | 70.42 | 57.69 | 58.91 |

The qualitative conclusion (call ≫ control for all combos except C100) is
robust. The magnitudes are not: C100 collapses to ~1, and C110 falls from 184
to 55–82. The C011 mod-vs-flat contrast is not robust (p=0.242/0.075/0.178 in
the three matched samples, §2.2). Report matched-sample estimates when
magnitudes matter; use the full-sample Firth model only with the caveat that
the distance imbalance is not adjusted away by the covariates.

## 3. Response-intensity models

All models are conditioned on the corresponding YesNo flag; no non-responder
is coded as zero. SEs are cluster-robust by expID. `definition` in
`q3_intensity.csv`/`q3_intensity_fit.csv` distinguishes corrected and legacy
definitions.

### 3.1 VocalNcalls (negative binomial, log link)

Primary: `VocalNcalls ~ CallType4 + Distance + Npenguins`, responders n=81,
78 clusters. NB2 alpha=0.291 (SE 0.089); Poisson Pearson dispersion 2.757;
LR vs Poisson 37.08, boundary-corrected p=5.68e-10. Overdispersion is strong;
the NB2 is appropriate and the Poisson would be anti-conservative. No zeros
among responders.

| Term | IRR | 95% CI | p | BH q |
|---|---:|---|---:|---:|
| flat vs control | 0.971 | 0.286–3.302 | 0.963 | 0.963 |
| mod vs control | 1.562 | 0.446–5.466 | 0.486 | 0.963 |
| tv vs control | 1.089 | 0.378–3.139 | 0.874 | 0.963 |
| Distance (per 10 m) | 1.005 | 0.977–1.035 | 0.711 | 0.963 |
| Npenguins (per bird) | 0.985 | 0.961–1.009 | 0.218 | 0.963 |

Call-vs-control IRRs are imprecise because there are only 5 control vocal
responders. The call-only model (n=76, 76 clusters) is the cleaner CallType
comparison: mod vs flat 1.596 [0.966, 2.638] p=0.068 (BH 0.273), tv vs flat
1.122 [0.753, 1.673] p=0.571; Distance 1.003 [0.974, 1.033]; Npenguins 0.985
[0.961, 1.009]. No vocal-count effect is significant. Including the 4
inconsistent vocal rows (n=85, 79 clusters) gives mod vs control 1.647
[0.618, 4.388] and the same qualitative picture.

### 3.2 HeadsUpDuration (Gamma GLM, log link)

Primary: n=68, 58 clusters, Gamma dispersion φ=0.339. Multipliers are effects
on the mean.

| Term | Multiplier | 95% CI | p | BH q |
|---|---:|---|---:|---:|
| flat vs control | 1.243 | 0.799–1.932 | 0.335 | 0.385 |
| mod vs control | 1.720 | 1.115–2.652 | 0.0142 | 0.0236 |
| tv vs control | 1.810 | 1.168–2.805 | 0.0080 | 0.0199 |
| Distance (per 10 m) | 1.016 | 0.980–1.054 | 0.385 | 0.385 |
| Npenguins (per bird) | 0.965 | 0.946–0.984 | 4.3e-04 | 0.0021 |

Heads-up bouts are longer after modulated and two-voice calls than after
control, and shorter in larger colonies. The call-only model (n=55, 55
clusters) gives mod vs flat 1.334 [0.959, 1.857] p=0.087 and tv vs flat 1.537
[1.050, 2.251] p=0.027 (BH 0.054), i.e. the within-call tv-vs-flat contrast is
borderline. The log-normal sensitivity (n=68) gives mod 1.868 [1.224, 2.851],
tv 1.875 [1.176, 2.990], Npenguins 0.964 [0.944, 0.985]; consistent.

Ceiling sensitivity: excluding the 4 rows at 60 s (n=64) preserves the
effects (mod 1.584 [1.061, 2.366] p=0.024; tv 1.743 [1.131, 2.684] p=0.012;
Npenguins 0.973 [0.955, 0.991] p=0.0042). The call-only model excluding 60 s
(n=51) gives tv vs flat 1.500 [1.022, 2.204] p=0.039 (BH 0.077), mod vs flat
1.268 [0.925, 1.738] p=0.140. The duration effect is therefore robust in the
all-responder model and borderline within call types.

### 3.3 ApproachDuration (Gamma GLM, log link)

Primary: n=23 (all call; 0 control responders), 23 clusters, φ=0.171.

| Term | Multiplier | 95% CI | p | BH q |
|---|---:|---|---:|---:|
| mod vs flat | 1.453 | 0.922–2.291 | 0.107 | 0.215 |
| tv vs flat | 1.869 | 1.330–2.627 | 3.1e-04 | 0.00125 |
| Distance (per 10 m) | 1.000 | 0.937–1.067 | 0.999 | 0.999 |
| Npenguins (per bird) | 0.995 | 0.983–1.008 | 0.455 | 0.607 |

The log-normal sensitivity (n=23) gives tv vs flat 1.842 [1.216, 2.788]
p=0.0039, consistent. **However, 7/23 approach durations are exactly 60 s.
Excluding them (n=16) gives tv vs flat 1.360 [0.922, 2.008] p=0.121 and mod vs
flat 1.147 [0.733, 1.795] p=0.549.** The apparent tv effect is driven by the
ceiling observations. Treat the approach-duration result as suggestive only;
n=23 is small, 7 are censored at the ceiling, and the model has 4 slopes.

### 3.4 Zero / implausible values and n

`q3_intensity_checks.csv` records: 0 zeros among responders for all three
outcomes; 4/55 call heads-up at 60 s; 7/23 approach at 60 s; 4 vocal rows with
`VocalYesNo=0` but `VocalNcalls≥1`; 5 approach rows with a latency but
`ApproachYesNo=0` and `ApproachDuration=0`. The latter are not durations and
are excluded. The 4 vocal rows are included only in the plus-inconsistent
sensitivity. All models report n and cluster count in `q3_intensity.csv`.

### 3.5 Latency zero-clip sensitivity (supplementary, not an intensity model)

Heads-up latency among the 55 call responders has 8 exact zeros. A Weibull
AFT (no censoring, conditional on responding; same design as the audit) gives
(`q3_latency_clip_sensitivity.csv`): primary clip 0.5 s median at 50/100/150 m
= 1.87/2.11/2.37 s (flat), 1.71/1.93/2.17 s (mod), 2.38/2.68/3.02 s (tv).
Excluding the zeros (n=47) increases the tv@50 m median to 3.22 s
(+0.841 s); clip 0.1 s changes it by −0.402 s; clip 1.0 s by +0.236 s. The
latency model is sensitive to the zero handling at the level of <1 s; this
does not affect the intensity models, which do not use latency.

## 4. What is estimable and what is not

1. **Approach call-vs-control is a structural zero**: 0/139 control
   approaches. The Firth OR is finite (28.35–82.60) but the true OR is
   infinite; the conditional logit is not estimable (all 23 discordant pairs
   favour call; exact McNemar p=2.38e-07). Do not report a finite CI as if it
   covered the truth.
2. **Five combinations have zero control support** (C001, C011, C101, C110,
   C111). The Firth MNLogit gives finite penalized RRRs (15.9–183.6) but these
   are not identified parameters. The exact paired McNemar p is the valid
   marginal test; C110 (7.45e-09) and C111 (1.22e-04) are strong, C011
   (0.0625) and C101 (0.25) are not.
3. **Sparse cells**: C001 n=1, C101 n=3, C011 n=5, C110 n=28, C111 n=14. The
   `combo_n` and `combo_n_control` columns flag this. C001's estimates are
   entirely prior-dominated; C011's mod-vs-flat signal is exploratory.
4. **The C100 RRR vs no-response is not a risk difference**. The absolute
   probability of heads-up-only is lower on call trials; the RRR exceeds 1
   because no-response collapses more. Use predicted probabilities.
5. **Distance mismatch**: 90/139 pairs differ (median 20 m, max 150 m). The
   conditional logit and matched Firth models are the appropriate
   sensitivity. The full-sample C110 magnitude (183.6) falls to 55–82 in
   matched samples; C100 falls to ~1. The heads-up marginal effect is
   inflated in mismatched pairs (+0.356 vs +0.204).
6. **Vocal control cell is tiny (n=5)**; call-vs-control vocal IRRs are
   imprecise. The call-only model is the meaningful CallType comparison.
7. **ApproachDuration is ceiling-limited**: 7/23 at 60 s; the tv effect
   (1.87) attenuates to 1.36 (p=0.12) when those rows are removed. n=23.
8. **Clustering**: all SEs cluster by expID (139 clusters; 90 for the
   conditional profile; 23 for approach duration). The 28 natural
   `PlaybackTrack` values are not modelled here; track-level clustering is
   the separate Q3-C task.
9. **Distance support**: 5–200 m only. The 50/100/150 m grid is inside the
   support, but 150 m has only 8 call trials (flat 3, mod 3, tv 2), so those
   cells are sparse extrapolations within range, not outside it.
10. **No-response is never treated as zero** in any intensity model. The
    legacy latency-based definition would add 5 zero-duration approach rows;
    that is rejected and documented.

## 5. Reproducibility

Python 3.14.6, numpy 2.4.6, pandas 3.0.3, scipy 1.18.0, statsmodels 0.14.6,
matplotlib 3.11.0. Seed 20261126 for all bootstrap/simulation/CV splits.
Run:

```
python q3_combo.py
python q3_intensity.py
python q3_latency_clip.py
```

(or `python run_all.py`). Figure PDFs use DejaVu Sans and fonttype 42
(TrueType embedded; verified with `pdffonts`). The Firth engine is in
`q3_common.py`; its gradient was validated against an independent binary
Firth Newton implementation to <1e-5. All tables are written by the scripts;
the numbers in this note are copied from those CSVs.


---

# Q3-C notes: playback-track clustering (G3) and VR1–VR19 response calls (G4)

Version: 2026-11-29. Scope: two gaps left by the shipped Q3 package —
(1) the 139 call trials come from 28 playback tracks but only expID clustering was
used; (2) the VR1–VR19 response-call columns were never analysed. All numbers
below come from the CSV files in this directory. Nothing in
`2026APMCM_C_Q1Q3/` was modified.

## 0. Files and reproduction

| File | What it is |
|---|---|
| `q3_cluster_bootstrap.py` | Part A analysis + `F_cluster_sensitivity.pdf` |
| `q3_vr_analysis.py` | Part B analysis + `F_vr.pdf` |
| `q3_track_inventory.csv` | one row per call track (28) + ALL_CALL + control |
| `q3_track_dates.csv` | per-date trial/track counts (date-confound check) |
| `q3_pair_balance.csv` | one row per expID: call/control distance, Npenguins, context, response |
| `q3_cluster_sensitivity.csv` | main estimands, expID CI, track CI, DE, n_eff; distance-matched rows |
| `q3_vr_long.csv` | long response-call table (one row per recorded VR cell, 316 rows) |
| `q3_vr_trials.csv` | one row per call trial with a VR cell (78), with responder/primary flags |
| `q3_vr_inconsistent.csv` | the 4 rows with `VocalYesNo=0` but `VocalNcalls>0` |
| `q3_vr_contingency.csv` | VR1 3x3, strict/inclusive match 3x2, all-response 3x4 |
| `q3_vr.csv` | estimands, rates, CIs, permutation tests, sensitivity rows |
| `q3_vr_perm_null.csv` | 100,000 null draws (5 tests x 20,000) |

Seeds: expID bootstrap 20261129, track bootstrap 20261130,
unpaired-control bootstrap 20261131; VR permutation 20261201, VR sensitivity
permutation 20261202, VR bootstraps 20261203/20261204. B = 2000 (Part A
bootstraps), 20,000 (VR permutations), 5000 (VR bootstraps). Figures are PDFs
with DejaVu Sans, `pdf.fonttype=42`.

Commands:

```bash
python q3_work/analysis/scripts/q3_cluster_bootstrap.py
python q3_work/analysis/scripts/q3_vr_analysis.py
```

## 1. Definitions and reconciliation with the Q3-A audit

1. **Responder = `ResponseYesNo==1`.** Every response outcome used here is a
   YesNo flag (`ResponseYesNo`, `HeadsUpYesNo`, `VocalYesNo`,
   `ApproachYesNo`). Latency non-missing is never used to define a response, so
   the Q3-A finding (5 approach and 2 vocal non-responders in the shipped
   latency table) does not propagate into these estimates. `ResponseYesNo` is
   exactly the union of the three behaviour flags in all 278 rows (asserted in
   the script).
2. **VR cells are not automatically responses.** Three rows carry VR cells but
   have all YesNo flags 0: expID 34 and 80 (control) and expID 136 (call-tv,
   one `flat` cell). The primary VR analysis is therefore restricted to
   `ResponseYesNo==1`: **77 call trials**, not 78. The as-recorded 78-trial
   version is reported as a sensitivity; the conclusions do not change.
3. **Distance mismatch.** Call and control trials have different `Distance` in
   **90/139 pairs** (median absolute difference 20 m, max 150 m); `Npenguins`
   differs in 2 pairs; `Context` never differs (`q3_pair_balance.csv`). The
   primary contrast is the as-randomised paired contrast. A distance-matched
   sensitivity (49 pairs, 21 tracks) is reported in
   `q3_cluster_sensitivity.csv`; the any-response difference there is 0.510,
   close to the full-sample 0.518, so the mismatch is not driving the effect.
4. **F7 is not used.** The shipped F7 (KM with an invented 10 s censoring time)
   is not cited or reused here.
5. **Control arm has no track ID.** All 139 control rows have
   `PlaybackTrack='control'`. Track-level clustering is identified only in the
   call arm. The primary track bootstrap carries each drawn call track's paired
   control trials with it, which is the only feasible way to preserve the
   pairing; a control-i.i.d. variant is a secondary check.

## 2. Part A — playback-track inventory

- 278 rows = 139 `expID` x (one call, one control), one matched control per
  call trial.
- `PlaybackTrack` has 29 distinct values: **28 real call tracks** plus the
  literal `control` label shared by all 139 control rows. The correct count of
  playback tracks is **28**, not 29.
- Trials per track: min 1, median 5, mean 4.96, max 10. By stimulus:
  flat 11 tracks / 48 trials; mod 7 / 33; tv 10 / 58.
- **Date confound.** 12 recording dates, 2-8 tracks per date. Tracks span 1-4
  dates: 7 tracks (20/139 call trials, 14.4%) are single-date; the other 21
  tracks (119 trials, 85.6%) appear on 2-4 dates. Track and date are crossed,
  not nested (`q3_track_dates.csv`, `q3_track_inventory.csv`).
- **Track = stimulus identity.** Each track carries exactly one `CallType`
  (flat, mod or tv), so any CallType contrast is also a between-track contrast.
- Track-level any-response rates range from 0% (2 tracks, 4 trials) to 100%
  (7 tracks, 24 trials), quartiles 43/65/88%. The call arm is heterogeneous at
  the track level; this is why marginal call-arm quantities can have a design
  effect above 1.

## 3. Part A — bootstrap design and results

Two resampling units, same estimands:

- **expID bootstrap**: resample the 139 pairs with replacement (paired).
- **track bootstrap**: resample the 28 call tracks with replacement and keep
  every call trial in a drawn track together with its matched control
  (pair-bundle). A secondary variant resamples controls i.i.d. and is reported
  only for the rate differences.
- Design effect: DE = Var_track / Var_expID (log scale for the OR).
  Approximate 95% interval from the between-track variance, chi-square with
  27 df; it ignores the much more precise denominator and is a guide, not an
  exact interval. Effective tracks = 28/DE (can exceed 28 when DE < 1 in this
  sample; that is not a claim of more than 28 independent tracks).

Main results (`q3_cluster_sensitivity.csv`; point estimates are identical
across designs by construction):

| estimand | point | expID 95% CI | track 95% CI | DE (approx 95% CI) | n_eff tracks |
|---|---|---|---|---|---|
| any-response difference | 0.518 | 0.424, 0.604 | 0.446, 0.586 | 0.64 (0.40, 1.18) | 43.8 |
| heads-up difference | 0.302 | 0.216, 0.388 | 0.220, 0.391 | 1.04 (0.65, 1.92) | 27.1 |
| vocal difference | 0.511 | 0.424, 0.597 | 0.426, 0.597 | 1.01 (0.63, 1.86) | 27.8 |
| approach difference | 0.165 | 0.108, 0.230 | 0.116, 0.225 | 0.79 (0.49, 1.46) | 35.4 |
| pooled Type OR (any) | 16.05 | 9.17, 35.56 | 11.15, 31.08 | 0.54 (0.34, 1.01) | 51.4 |
| P(no response), call | 0.353 | 0.273, 0.432 | 0.271, 0.438 | 1.13 (0.70, 2.09) | 24.9 |
| P(no response), control | 0.871 | 0.813, 0.921 | 0.819, 0.921 | 0.82 (0.51, 1.51) | 34.3 |

Validation anchors: the point estimates reproduce the shipped package exactly
(any difference 0.517986, OR 16.0518, combo call probability 0.352518); the
analytic expID-cluster Wald CI for the OR reproduces [8.371, 30.780]. The
independent 2000-rep expID bootstrap CI for the any difference, [0.424, 0.604],
is consistent with the shipped 1000-rep [0.432, 0.604].

Analytic cross-check for the OR: expID-cluster robust Wald [8.371, 30.780];
track-cluster robust Wald [10.098, 25.515]; DE_wald = 0.507. The track-robust
variance is smaller, not larger, consistent with the bootstrap.

**Interpretation.** For the paired call-control contrasts, track clustering
does **not** widen the intervals. The contrast is identified within pairs, and
the between-track component largely cancels; the point estimates and the
substantive conclusions (call >> control; flat/mod/tv do not differ) are
unchanged. The one estimand where track clustering adds variance is the
call-arm marginal probability of no response (DE 1.13, about 25 effective
tracks rather than 28). DE point estimates below 1 are imprecise with K=28;
their approximate 95% intervals all include 1 (the OR's upper bound is 1.01),
so they should not be read as evidence that track clustering reduces
uncertainty in the population.

**Distance-matched sensitivity** (49/139 pairs, 21 tracks): any-response
difference 0.510 (expID 0.347-0.673; track 0.370-0.667), P(no response|call)
0.327 (expID 0.204-0.469; track 0.186-0.451), OR 14.0. The matched OR interval
is very wide (expID 5.89-85.25; track 7.33-73.09), so the matched OR is not
informative about the design effect; one of 2000 track OR replicates was
singular. The direction and magnitude of the rate difference match the full
sample; the CIs are wider because only 49 pairs remain. Because the matched
subset is a selected 35% of pairs, this is a sensitivity, not a substitute for a
distance-adjusted model.

**Unpaired-control sensitivity** (call tracks + i.i.d. controls, 2000 reps):
any difference 0.420-0.625, heads-up 0.204-0.402, vocal 0.419-0.610, approach
0.114-0.226. It ignores the pairing and is wider than the paired intervals; it
is a bound, not a design-based CI.

## 4. Part B — VR1–VR19: structure and sparsity

- VR1..VR19 hold the call type of successive response calls, one cell per call;
  observed values: flat, mod, tv, modflat; empty cells are NaN. There are
  **316 recorded cells** (all rows), of which **291** are on the 77 primary
  responder call trials and 25 on excluded rows (24 control + 1 non-responder
  call cell). `modflat` is a compound/ambiguous code: 20 cells in 15 rows, never
  in VR1.
- Response-call coverage: 90/139 call trials are responders; **77/90 (85.6%)
  responders and 77/139 (55.4%) of all call trials have at least one recorded
  response call**. The other 13 responders had head-up/approach only. The
  analysis is conditional on vocalising, and response propensity differs by
  stimulus: flat 26/48, mod 16/33, tv 35/58.
- Missingness: `VocalNcalls` sums to 320 but only 316 VR cells exist — 3 call
  trials report 3 calls with 1-2 VR cells (4 missing cells total; no
  imputation). The call-level rate with `VocalNcalls` as denominator (97/295 =
  0.329) is the conservative version of 97/291 = 0.333.
- The 19-column cap means more than 19 calls per trial cannot be represented;
  the maximum observed is 19, so there is no evidence of truncation, but the
  design cannot record more.
- Sparsity of the tables: VR1 3x3 has minimum expected count 1.66 and 3 cells
  with expected < 5; the strict match 3x2 has minimum expected 6.44 (0 cells
  < 5); the descriptive 3x4 all-response table has minimum expected 4.56. The
  maximum estimable analysis is the 3x3 VR1 test and the 3x2 match test under
  permutation; the 3x4 table is descriptive only.

## 5. Part B — results

**Contingency tables** (`q3_vr_contingency.csv`, primary 77 trials):

VR1 (rows = stimulus, columns = first response):

| | flat | mod | tv |
|---|---|---|---|
| flat (n=26) | 12 | 12 | 2 |
| mod (n=16) | 6 | 8 | 2 |
| tv (n=35) | 10 | 21 | 4 |

Strict any-match: flat 16/26, mod 12/16, tv 18/35; overall 46/77. Inclusive
(modflat counts as a flat/mod match): 47/77; only the mod cell changes (12 -> 13).

**Association tests** (stimulus labels permuted with the table margin fixed;
20,000 draws; BH over the two pre-specified association tests):

| test | Cramer's V | permutation p | BH q | null V mean |
|---|---|---|---|---|
| VR1 3x3 | 0.118 | 0.733 | 0.733 | 0.153 |
| strict any-match 3x2 | 0.183 | 0.280 | 0.560 | 0.144 |
| inclusive any-match (sensitivity) | 0.231 | 0.133 | not in family | 0.144 |

Null V means are given because with 77 trials and multi-type response sets the
null V is not the asymptotic sqrt(df/n) benchmark; the observed V is close to
the null mean in every case (within 0.09).

**Matching rates** (95% percentile bootstrap; expID = 77 trials, track = 28
tracks):

| rate | estimate | expID CI | track CI | Wilson CI |
|---|---|---|---|---|
| trial-level strict | 46/77 = 0.597 | 0.494, 0.701 | 0.511, 0.683 | 0.486, 0.700 |
| trial-level inclusive | 47/77 = 0.610 | 0.506, 0.714 | 0.519, 0.699 | 0.499, 0.712 |
| call-level strict | 97/291 = 0.333 | 0.259, 0.413 | 0.267, 0.410 | 0.282, 0.389 |
| call-level, VocalNcalls denom. | 97/295 = 0.329 | — | — | — |

Per stimulus (strict): flat 0.615 (expID 0.423-0.808; track 0.444-0.762;
11 tracks), mod 0.750 (0.563-0.938; 0.636-0.882; 7 tracks), tv 0.514
(0.343-0.686; 0.393-0.625; 10 tracks).

**Chance baseline.** Under the sharp null (response sets and call counts held
fixed, stimulus labels shuffled), the overall trial-level match rate has null
mean 0.504 (95th percentile 0.584). The observed 0.597 exceeds it by 9.3 pp;
one-sided permutation p = 0.031. Per-stimulus baselines are flat 0.545,
mod 0.714, tv 0.377, so the excesses are +7.0, +3.6 and +13.8 pp respectively
(the raw rates overstate matching for flat/mod because those response types are
common). The call-level rate 0.333 vs null 0.292 is not significant (p = 0.189).
The nominal 0.031 is exploratory and is **not** robust to a post-hoc BH across
the five permutation tests (q = 0.153); it is not a pre-specified primary test.

**Sensitivities:**

- As-recorded VR definition (78 trials, adds non-responder expID 136):
  strict 0.590, association p = 0.235, V = 0.195.
- `VocalYesNo==1` definition (76 trials): strict 0.605, association p = 0.350,
  V = 0.171; inclusive 0.618. The two excluded rows (expID 136, non-responder;
  expID 160, responder but VocalYesNo=0) are both non-matches, so the numerator
  stays 46.
- Adjusting the match association for the number of response calls
  (logit(match ~ stimulus + n_calls), LR 2-df test): p = 0.512; adjusted ORs
  mod vs flat 1.16, tv vs flat 0.58. Mod trials have more calls on average
  (5.2 vs 3.3 flat, 3.4 tv), so this adjustment matters for interpretation.
- `VocalNcalls>0` and the as-recorded VR definition coincide for call trials
  (both 78); the responder restriction removes only expID 136.

## 6. What can and cannot be inferred

### Part A (track clustering)

Can be inferred:

- The 139 call trials come from 28 playback tracks (1-10 trials each); the
  control arm has no track identifier.
- The paired call-control estimates are robust to track-level resampling:
  any-response difference 0.518 (track CI 0.446-0.586 vs expID 0.424-0.604),
  pooled OR 16.05 (track CI 11.1-31.1 vs expID 9.2-35.6), P(no response|call)
  0.353 (track CI 0.271-0.438 vs expID 0.273-0.432). The substantive Q3
  conclusions are unchanged.
- The call-arm marginal P(no response) is less precise under track clustering
  (DE 1.13, about 25 effective tracks); the paired contrasts are not.
- The distance-matched subset gives a similar any-response difference (0.510
  vs 0.518), so the 90/139 distance mismatch is unlikely to explain the call
  effect.

Cannot be inferred:

- A stable population track-variance component or a precise design effect from
  28 tracks; DE estimates are imprecise and several are below 1.
- Track-level clustering of the control arm; the control track CI is defined
  only by inheriting the paired call trial's track.
- Separation of track from call type: each track is one stimulus type, so
  CallType is a between-track variable.
- Date effects: track and date are crossed, and 7 tracks (20 trials) are
  single-date.
- A causal distance effect: distance differs in 90/139 pairs and the
  distance-matched sensitivity is a 49-pair selected subset.

### Part B (VR response calls)

Can be inferred:

- Among call trials that produced at least one response call (77/139 = 55.4% of
  call trials; 85.6% of responders), the trial-level strict match rate is 59.7%
  (95% CI 49.4-70.1 expID; 51.1-68.3 track); the call-weighted rate is 33.3%
  (25.9-41.3 expID; 26.7-41.0 track).
- There is no evidence that the matching rate differs among flat, mod and tv
  stimuli: VR1 V = 0.118 (p = 0.733; BH q = 0.733); strict any-match V = 0.183
  (p = 0.280; BH q = 0.560); inclusive V = 0.231 (p = 0.133). The adjusted
  (number-of-calls) test is also null (p = 0.512).
- The raw trial-level excess over the label-permutation baseline is 9.3 pp
  (nominal one-sided p = 0.031), driven mostly by tv (+13.8 pp); flat and mod
  excesses are +7.0 and +3.6 pp. This is weak, exploratory evidence at best.
- The robustness checks (as-recorded 78; VocalYesNo 76; missing-cell
  denominator; modflat inclusive) leave the match-rate estimate within about
  1-2 pp and the association tests null.

Cannot be inferred:

- That penguins "reply with the same call type" or recognise the stimulus. The
  association tests are null; the nominal overall excess is not robust to
  multiplicity (post-hoc q = 0.153) and is absent at the call level (p = 0.189).
- Population-level matching rates by stimulus type: n = 26/16/35, the mod group
  has only 7 tracks and its track CI spans 0.64-0.88; the estimates are
  conditional on vocalising, and response propensity differs by stimulus.
- The response types of the 62 call trials without a response call, or of the
  13 responders that only looked/approached.
- The 4 missing VR cells (3 trials report more calls than VR types); no
  imputation was made. The 19-column cap cannot represent >19 calls.
- A clean interpretation of `modflat`: it is a compound/ambiguous code. The
  primary treats it as a non-match; the inclusive sensitivity treats it as a
  flat/mod match and gives V = 0.231 (p = 0.133).
- A control-stimulus comparison of response types: controls have no call type,
  and their 7 VR rows (5 responders + 2 non-responders) are excluded from the
  contingency tables.
- Causal effects of call type: stimulus type is confounded with playback track,
  and distance/context are not randomised.

## 7. Cautions for the writer / integrator

- Say **28 playback tracks**, not 29. The 29th `PlaybackTrack` value is the
  literal `control` arm label.
- Do not describe the VR result as "penguins match the playback type". Use:
  "no differential matching by stimulus type; a weak, non-robust nominal excess
  in overall trial-level matching".
- The primary VR n is **77**, not 78: expID 136 has a VR cell but all YesNo
  flags are 0 (Q3-A responder definition). The 78 and 76 variants are
  sensitivities.
- The track-cluster CIs are not wider than the expID CIs for the paired
  contrasts. Do not claim that clustering was ignored and inflated significance;
  the honest statement is that the paired design removes most of the
  between-track component, while the call-arm marginal P(no response) does have
  a modest design effect (1.13).
- Distance differs in 90/139 pairs; the matched sensitivity supports the main
  conclusion. F7's invented 10 s censoring time is not to be cited.
- Every number quoted here is in a CSV in this directory; the figures read the
  CSVs directly.
