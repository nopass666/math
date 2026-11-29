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
