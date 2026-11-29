# Q4 v2 analysis notes — effectiveness index, effectiveness radii, and recognition radii

- Date: 2026-11-30
- Agent: Q4-B (revision after Q4-A audit corrections)
- Environment: `C:/ProgramData/Anaconda3/python.exe` (Python 3.14.6; numpy 2.4.6,
  pandas 3.0.3, scipy 1.18.0, matplotlib 3.11.0).
- Scope: everything under `q4_work/analysis/`; no tracked file was modified.
- Reproduce: `C:/ProgramData/Anaconda3/python.exe q4_work/analysis/build_q4_v2.py`
  from any working directory (all paths are derived from `__file__`).
  Deterministic; fixed fit seeds `20261128 + sum(ord(call_type + "logistic4"))`;
  no Monte Carlo in this script — the Q3 bootstrap CI is read from CSV.

## 0. Verdict

| Item | Result |
|---|---|
| Support | Index, P and all E-based radii use only the observed 5–200 m playback support (13 Q3 v2 distances); 4 m and 256 m are outside the P support. F-only recognition radii use Q2's acoustic support 4–256 m. |
| Index | `E(d,c) = F(d) × P(d,c)`, an **index, not a probability**. |
| Primary F weighting | **Equal-weight Fisher-z** — this is what Q2 v2 and the old Q4 code actually use. |
| Weight sensitivities | Q1-information (weighted Fisher-z) and entropy (weighted geometric mean), using Q2's canonical weights; **the old paper's invariance claim is false.** |
| Effectiveness radius | E=0.5 only: flat **39.83 m**, mod **91.98 m**, tv **128.06 m** (point). |
| Recognition radii | F=0.5/0.6/0.7: flat 92.5/70.9/48.9 m; mod 144.6/121.0/93.6 m; tv 131.8/129.9/127.2 m (all finite). |
| 20% decay, E=0.5 | All **point** radii not crossed (mod misses by 0.0011 on 5–200 m; the old 4 m value was 0.0006). With the P upper CI the radii are 36.5 / 82.1 / 126.8 m; with the full F/P upper envelope 42.4 / 127.8 / 127.9 m. The blanket “all not_crossed” is **not** uncertainty-robust. |
| Responders | `N×P` is an **all-or-none upper bound**, not an expected count. At d*, N=8, q=1: 5.42 / 5.67 / 5.94; with q=0.3: 1.63 / 1.70 / 1.78; independent-bird conversion (N=8): 1.06 / 1.14 / 1.25. |

## 1. What the Q4-A audit changed in this revision

| Issue | Old Q4 | This rebuild |
|---|---|---|
| Threshold semantics | 0.5/0.6/0.7 applied to E, labelled “recognition” | 0.5/0.6/0.7 are **F recognition thresholds**; E=0.5 is kept as the **effectiveness radius** |
| Weighting | Paper claimed entropy, code used equal; no sensitivity | Equal-weight Fisher-z is primary; Q1-information and entropy are explicit sensitivities with Q2's canonical weights |
| P support | 4–256 m grid | **5–200 m only**, Q3 v2 `in_support` asserted |
| Responders | `N×P` called expected responders | `N×P` labelled all-or-none upper bound; `N×q×P` and independent-bird conversion reported at d* |
| Uncertainty | point only | P 95% CI and F k-profile/model-form intervals propagated; point vs range labelled |
| 20% decay | “all not_crossed” as a conclusion | point-only status plus P-upper and F/P-upper radii |
| 0.5→0.7 equivalence | claimed | deleted; under `F'=(1-decay)F`, 20% decay equals an **F threshold of 0.625** (≈0.63 if correlations themselves are rescaled) |

## 2. Index definition and data sources

**Index.** `E(d,c) = F(d) × P(d,c)`. Multiplication encodes the requirement that a
call must be both recognisable (F) and acted upon (P); neither factor alone is
communication. E is a dimensionless **index, not a probability**: it is the
product of a fidelity and a response probability, so it lies in [0,1], but it is
not the probability of any event. In particular, **0.6 and 0.7 are not
effectiveness thresholds**; they are recognition thresholds on F and are
reported on F only.

**F(d).** Q2 v2 four-parameter logistic
`F(d) = L + (U−L)/(1+exp(k(d−d50)))`, weighted least squares to the seven Q2
distance means (4–256 m). Parameters:

| call_type | L | U | k | d50 (m) | SSE (weighted) |
|---|---|---|---|---|---|
| flat | 0.16385 | 1.00000 | 0.02243 | 74.76 | 0.002568 |
| mod | 0.23002 | 0.84503 | 0.02783 | 135.84 | 0.005429 |
| tv | 0.27923 | 0.76720 | 0.44028 | 131.34 | 0.007186 |


**F interval.** At every distance, `F_low`/`F_high` are the pointwise minimum and
maximum over 23/159/164
curves (flat/mod/tv): the primary curve, the three alternative model forms
(hill4, weibull4, anchored logistic3), and every k-profile refit inside the 95%
profile (19/155/160
profile fits). This is a **plausibility interval, not a CI**. It mixes a
profile-likelihood range (k) with a model-selection range (form). The same
envelope, solved at F=0.5/0.6/0.7, defines the recognition-radius range.

**P(d).** `q3_presp_v2.csv`, `context="all"`. That context is the **context-free
logit** `ResponseYesNo ~ CallType + Distance + Npenguins` with `Npenguins=8`,
i.e. a model-based marginalisation over contexts (context is dropped, not
averaged with observed context weights). `p_resp` is the mean over 200 robust
bootstrap fits; `ci_low`/`ci_high` are the 2.5/97.5 percentiles. P is claimed
only on the observed playback support 5–200 m; the `in_support` flag is
asserted for every row used.

**E envelope.** `E_low = F_low × P_low`, `E_high = F_high × P_high`, pointwise.
This is an **outer envelope, not a joint 95% CI**: F and P are independent data
sources, and the envelope pairs the low (high) end of each at every distance.
It is deliberately conservative. The narrower P-only propagation (F point,
P CI) is reported separately.

### 2.1 Input snapshot

The Q2 v2 profile files were regenerated at 00:36 during this build; the
numbers below are from the files as read by this run. `q4_input_snapshot.csv`
records the same hashes for audit.

| file | mtime | SHA-256 (16) | rows |
|---|---|---|---|
| q2_work/model_v2/q2_distance_table_v2.csv | 2026-11-30 00:36:29 | 44fbc80bca7a58d3 | 9 |
| q2_work/model_v2/q2_selected_parameters_v2.csv | 2026-11-30 00:36:24 | 4a59ebec43cf0582 | 3 |
| q2_work/model_v2/q2_model_form_distances_v2.csv | 2026-11-30 00:36:29 | 3f7793cb43c30463 | 15 |
| q2_work/model_v2/q2_profile_k_detail.csv | 2026-11-30 00:36:24 | f2139adee26f2e40 | 540 |
| q2_work/model_v2/q2_profile_distance_ranges.csv | 2026-11-30 00:36:24 | 5af79834b9f8059b | 9 |
| q2_work/model_v2/q2_composite_v2.csv | 2026-11-30 00:30:40 | 8d13e1c1c1a14695 | 6300 |
| q3_work/fix/q3_presp_v2.csv | 2026-11-29 23:14:31 | 06b2ab1a4d918c30 | 156 |
| q2 yazeli/q2_analysis/q2_weight_schemes.csv | 2026-11-29 14:32:05 | a16e9963ca4d17ee | 3 |
| q2 yazeli/q2_analysis/q2_sensitivity_parameters.csv | 2026-11-29 14:32:05 | 1e565b42adeb9f73 | 24 |
| q2 yazeli/q2_analysis/q2_sensitivity_distances.csv | 2026-11-29 14:32:05 | 1ddd1f625fcbe7c8 | 72 |


## 3. Support: 5–200 m for P/E; 4–256 m for F-only recognition

| Distance | Status | Reason |
|---|---|---|
| 4 m | **outside P support** | Below the minimum observed playback distance (5 m); Q3 v2 has no 4 m response prediction. No index or E radius is reported there. |
| 5–200 m | in support | 13 observed distances with Q3 v2 predictions and CIs; used for E and all P-based quantities. |
| 256 m | **outside P support** | Q2 has observed 256 m fidelity means (0.176 / 0.251 / 0.279 for flat/mod/tv), but Q3 v2 has no 256 m response prediction. |

`q4_index_v2.csv` contains 3 × 13 = 39 rows, all `support_status="in_support"`.
The old 4 m and 256 m index rows are withdrawn. The F-only recognition radii
(`q4_recognition_v2.csv`) use Q2's acoustic support 4–256 m because they do not
involve P; the tv F=0.5 upper range reaches 204 m, which is an F uncertainty
statement, not a response-supported index distance.

## 4. Index values (selected distances; full table in `q4_index_v2.csv`)

| call_type | d (m) | F | F range | P | P range | E | E range |
|---|---|---|---|---|---|---|---|
| flat | 5 | 0.855 | 0.827–0.856 | 0.695 | 0.497–0.862 | 0.595 | 0.411–0.738 |
| flat | 50 | 0.695 | 0.687–0.725 | 0.672 | 0.519–0.818 | 0.467 | 0.356–0.593 |
| flat | 100 | 0.467 | 0.401–0.525 | 0.640 | 0.497–0.795 | 0.299 | 0.199–0.417 |
| flat | 150 | 0.294 | 0.249–0.354 | 0.605 | 0.356–0.802 | 0.178 | 0.088–0.284 |
| flat | 200 | 0.211 | 0.207–0.231 | 0.569 | 0.235–0.832 | 0.120 | 0.049–0.192 |
| mod | 5 | 0.829 | 0.809–0.846 | 0.752 | 0.523–0.905 | 0.624 | 0.423–0.765 |
| mod | 50 | 0.793 | 0.745–0.814 | 0.732 | 0.577–0.873 | 0.581 | 0.430–0.711 |
| mod | 100 | 0.679 | 0.656–0.814 | 0.704 | 0.559–0.849 | 0.478 | 0.367–0.691 |
| mod | 150 | 0.478 | 0.251–0.562 | 0.670 | 0.441–0.862 | 0.320 | 0.111–0.484 |
| mod | 200 | 0.318 | 0.251–0.459 | 0.633 | 0.334–0.888 | 0.202 | 0.084–0.408 |
| tv | 5 | 0.767 | 0.767–0.804 | 0.797 | 0.615–0.926 | 0.612 | 0.472–0.744 |
| tv | 50 | 0.767 | 0.722–0.767 | 0.782 | 0.651–0.896 | 0.600 | 0.470–0.687 |
| tv | 100 | 0.767 | 0.649–0.767 | 0.758 | 0.619–0.885 | 0.582 | 0.402–0.679 |
| tv | 150 | 0.279 | 0.279–0.637 | 0.728 | 0.531–0.876 | 0.203 | 0.148–0.558 |
| tv | 200 | 0.279 | 0.279–0.506 | 0.694 | 0.402–0.892 | 0.194 | 0.112–0.452 |


At the point estimate E crosses 0.5 at
39.8 / 92.0 / 128.1 m
(flat/mod/tv). By 150 m E is
0.178 /
0.320 /
0.203.
The lower envelope is below 0.5 everywhere on the support.

### 4.1 Which curves drive the F interval

| call_type | d (m) | F_low | driver of F_low | F_high | driver of F_high |
|---|---|---|---|---|---|
| flat | 5 | 0.827 | profile k=0.0162219 | 0.856 | profile k=0.0227781 |
| flat | 50 | 0.687 | model form hill4 | 0.725 | profile k=0.044911 |
| flat | 100 | 0.401 | profile k=0.044911 | 0.525 | profile k=0.0162219 |
| flat | 150 | 0.249 | profile k=0.044911 | 0.354 | profile k=0.0162219 |
| flat | 200 | 0.207 | profile k=0.0285625 | 0.231 | profile k=0.0162219 |
| mod | 5 | 0.809 | profile k=0.00822749 | 0.846 | model form logistic3_anchor |
| mod | 50 | 0.745 | profile k=0.00822749 | 0.814 | profile k=0.117499 |
| mod | 100 | 0.656 | model form logistic3_anchor | 0.814 | profile k=50 |
| mod | 150 | 0.251 | profile k=30.05 | 0.562 | profile k=0.00822749 |
| mod | 200 | 0.251 | profile k=30.05 | 0.459 | profile k=0.00822749 |
| tv | 5 | 0.767 | profile k=47.2499 | 0.804 | model form logistic3_anchor |
| tv | 50 | 0.722 | profile k=0.0062004 | 0.767 | profile k=0.139233 |
| tv | 100 | 0.649 | model form logistic3_anchor | 0.767 | profile k=28.3972 |
| tv | 150 | 0.279 | profile k=47.2499 | 0.637 | profile k=0.0203413 |
| tv | 200 | 0.279 | profile k=47.2499 | 0.506 | profile k=0.0062004 |


The upper envelope at long range is often driven by the anchored logistic3,
which has no fitted noise floor (U=1). For tv that form has weighted SSE
0.01983 versus 0.00719 for logistic4, so the tv upper envelope is a
conservative model-form bound rather than an equally good fit. The tv
k-profile also touches the grid ceiling (k_high = 50; the fitted curve is
clipped at k=exp(2)=7.389 by the parameter transform), i.e. tv steepness is not
identified above that value.

## 5. Effectiveness radius: E=0.5 (the only E threshold used)

`q4_radius_v2.csv`. All radii solve the relevant curve on 5 ≤ d ≤ 200 m; the
largest crossing is used (some pointwise P CI bounds are not monotone). Only
the E=0.5 row is an effectiveness radius; the E=0.6/0.7 rows are kept only as
a supplementary E-level diagnostic and are not recognition thresholds.

| call_type | radius | radius_low | radius_high | status | P-only low | P-only high | F-only low | F-only high | E(5 m) | E_low(5 m) | E_high(5 m) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| flat | 39.83 | — | 73.6 | crossed | — | 66.5 | 38.8 | 46.3 | 0.595 | 0.411 | 0.738 |
| mod | 91.98 | — | 140.1 | crossed | — | 125.0 | 78.7 | 127.8 | 0.624 | 0.423 | 0.765 |
| tv | 128.06 | — | 175.2 | crossed | 49.2 | 130.5 | 95.4 | 131.5 | 0.612 | 0.472 | 0.744 |


Key facts:

- Point radii at E=0.5: flat 39.83 m, mod 91.98 m,
  tv 128.06 m.
- **The lower bound is not identified.** `E_low(5 m)` is
  0.411 / 0.423 /
  0.472 (flat/mod/tv), all below 0.5, so the joint
  lower envelope never reaches 0.5 on the support and `radius_low` is undefined
  (`radius_low_status = not_crossed`). The F-only ranges are finite and much
  narrower: flat 38.8–46.3 m,
  mod 78.7–127.8 m,
  tv 95.4–131.5 m.
- **P-only upper bounds** (F at its point curve): flat 66.5 m,
  mod 125.0 m, tv 130.5 m.
  **Joint F/P upper bounds:** flat 73.6 m,
  mod 140.1 m, tv 175.2 m.
  The audit's 66.4/123.9/174.0 m are reproduced **exactly** as the old 7-node
  PCHIP interpolation of `E = F_point × P_high` (66.36/123.89/173.95; the
  `radius_p_high_oldgrid` column of `q4_radius_v2.csv`). They are
  coarse-grid interpolation artifacts: the continuous P-only solve gives
  66.5/125.0/
  130.5 m, and a 13-node PCHIP gives
  66.5/125.1/133.0. The tv value is the largest artifact (174.0 vs 130.5)
  because the old grid jumps from 128 m to 256 m while F drops sharply just
  after 131 m. The joint F/P upper envelope is 73.6/140.1/175.2 m. Both
  decompositions are in the CSV, so the range is not hidden.
- The P-only lower bound is below 0.5 at the support endpoints for flat and mod
  and only touches 0.5 in a non-monotone pocket for tv
  (largest crossing 49.2 m); the joint lower
  envelope never reaches 0.5. The honest statement is “lower bound not
  identified”, not “radius = 0”.

### 5.1 Supplementary E=0.6/0.7 rows (not recognition thresholds)

| E threshold | call_type | radius | F/P upper | status | E(5 m) |
|---|---|---|---|---|---|
| 0.6 | flat | — | 48.4 | not_crossed | 0.595 |
| 0.6 | mod | 34.1 | 127.8 | crossed | 0.624 |
| 0.6 | tv | 49.7 | 128.3 | crossed | 0.612 |
| 0.7 | flat | — | 19.6 | not_crossed | 0.595 |
| 0.7 | mod | — | 63.7 | not_crossed | 0.624 |
| 0.7 | tv | — | 30.0 | not_crossed | 0.612 |


E=0.6 is unreachable for flat (E(5 m)=0.595 on 5–200 m; the old 4 m value was
0.597). E=0.7 is unreachable for all three call types at the point estimate
(max E = 0.595 /
0.624 /
0.612
at 5 m; the old 4 m values were 0.597/0.624/0.612). These rows are retained
only to make the unreachability explicit; they must not be described as
recognition thresholds.

## 6. Recognition radii: F=0.5/0.6/0.7

`q4_recognition_v2.csv` solves F(d)=0.5/0.6/0.7 on the **Q2 acoustic support
4–256 m** (recognition is an F quantity; the index and P remain restricted to
5–200 m). `radius_low`/`radius_high` are the min/max over the k-profile refits
and the distinct model forms; `ci_low`/`ci_high` are Q2 v2's same-estimator
bootstrap CI. These are the radii that answer the problem's “recognition
threshold” scenarios. Point radii are all inside 200 m; the tv F=0.5 upper
range reaches 204.1 m,
which is an F-only uncertainty range, not a P-supported index distance.

| F threshold | call_type | radius | range low | range high | same-estimator 95% CI | low driver | high driver |
|---|---|---|---|---|---|---|---|
| 0.5 | flat | 92.5 | 84.7 | 106.8 | 90.5–94.5 | profile k=0.044911 | profile k=0.0162219 |
| 0.5 | mod | 144.6 | 128.0 | 180.1 | 140.4–149.2 | profile k=50 | profile k=0.00822749 |
| 0.5 | tv | 131.8 | 128.1 | 204.1 | 131.7–131.9 | profile k=50 | profile k=0.0062004 |
| 0.6 | flat | 70.9 | 67.3 | 79.5 | 69.1–72.8 | model form hill4 | profile k=0.0162219 |
| 0.6 | mod | 121.0 | 120.3 | 130.8 | 118.0–124.2 | model form hill4 | profile k=0.00822749 |
| 0.6 | tv | 129.9 | 124.7 | 164.3 | 129.7–130.0 | model form logistic3_anchor | profile k=0.0203413 |
| 0.7 | flat | 48.9 | 47.4 | 54.8 | 47.1–50.7 | model form hill4 | profile k=0.0424407 |
| 0.7 | mod | 93.6 | 77.1 | 127.8 | 89.7–97.5 | profile k=0.00822749 | profile k=7.72995 |
| 0.7 | tv | 127.2 | 67.4 | 127.9 | 127.0–127.3 | profile k=0.0062004 | profile k=7.30478 |


All nine recognition radii are finite; unlike E=0.6/0.7, the F thresholds are
reachable for every call type. The recognition ranges are wide where the
k-profile or model-form uncertainty is large (e.g. tv F=0.5 spans
128.1–204.1 m).

## 7. Expected responders: group-level upper bound and q scenarios

Primary definition and interpretation:

- `P(d)` is a **group-level any-response probability** from a trial-level
  `ResponseYesNo` model with `Npenguins=8`. Therefore `R = N × P` is an
  **all-or-none upper bound** (“all N respond whenever the group responds”),
  **not** the expected number of responding individuals.
- Expected individuals are reported as `R = N × q × P` with
  N∈{3,8,15} and q∈{0.3,0.5,0.7,1.0}. **q is a scenario for the
  responding proportion, not an estimated parameter**; Data02 does not provide
  clean individual counts.
- An independent-bird alternative uses `q = 1 − (1 − P)^(1/N)`, which is the
  per-bird probability implied by independent responses and a group-level
  any-response probability P; then the expected count is Nq. This is an
  assumption, not a measurement.

N=8 is the Data02 median group size (quartiles 3 and 15; mean 10.8; 139
experiments).

The CSV carries a `formula` column: scenario rows use `N*q*P`; the
independent-bird rows use `N*q` with `q=1-(1-P)^(1/N)` (so their `expected`
is not `N*q*P`). `at_d_star` marks the rows evaluated at the E=0.5 radius
(36 d* scenario rows plus 9 independent-bird rows). At d*:

| call_type | d* (m) | P(d*) | N×P (upper bound, N=8) | N×q×P (q=0.3) | independent q (N=8) | independent Nq |
|---|---|---|---|---|---|---|
| flat | 39.8 | 0.678 | 5.42 | 1.63 | 0.132 | 1.06 |
| mod | 92.0 | 0.709 | 5.67 | 1.70 | 0.143 | 1.14 |
| tv | 128.1 | 0.742 | 5.94 | 1.78 | 0.156 | 1.25 |


Across the N×q scenario grid at d*:

| call_type | min expected | max expected | min low | max high |
|---|---|---|---|---|
| flat | 0.61 | 10.16 | 0.46 | 12.41 |
| mod | 0.64 | 10.64 | 0.51 | 12.76 |
| tv | 0.67 | 11.13 | 0.52 | 13.21 |


The old file reported only eight grid distances and only N×P; it did not answer
“alongside d*” and mislabelled the upper bound as an expected count.

## 8. Scenario A: recognition threshold × correlation decay (F thresholds)

`q4_scen_v2.csv`. Definition: `F'(d) = (1 − decay/100) × F(d)`; thresholds
0.5/0.6/0.7 are **F recognition thresholds**. Cell format: point radius
(recognition range low–high); `NC` = point curve never reaches the threshold
on the 4–256 m acoustic support. The `scaled_threshold` column is
`threshold/(1−decay)`; e.g. at
20% decay and threshold 0.5 it is 0.625, which is the correct F-threshold
equivalent of a 20% correlation loss (not 0.7). When the point curve is not
crossed but some profile/model-form curves are (e.g. tv F=0.7 at 10% decay),
`low`/`high` refer to those alternative curves' near-colony crossings; they do
not create a point radius.

| F threshold | decay % | flat | mod | tv |
|---|---|---|---|---|
| 0.5 | 0 | 92.5 (84.7–106.8) | 144.6 (128.0–180.1) | 131.8 (128.1–204.1) |
| 0.5 | 5 | 86.7 (81.0–99.6) | 138.5 (128.0–167.3) | 131.3 (128.0–188.4) |
| 0.5 | 10 | 80.4 (76.7–91.7) | 131.6 (128.0–153.0) | 130.7 (128.0–179.3) |
| 0.5 | 20 | 65.5 (62.2–72.6) | 114.8 (112.3–127.9) | 129.3 (112.2–154.9) |
| 0.6 | 0 | 70.9 (67.3–79.5) | 121.0 (120.3–130.8) | 129.9 (124.7–164.3) |
| 0.6 | 5 | 64.1 (60.9–70.7) | 113.1 (109.8–127.9) | 129.2 (108.8–152.2) |
| 0.6 | 10 | 56.4 (53.9–60.9) | 103.7 (95.8–127.9) | 128.3 (90.4–136.3) |
| 0.6 | 20 | 36.8 (34.5–44.4) | 74.8 (46.5–127.8) | 123.8 (26.9–127.7) |
| 0.7 | 0 | 48.9 (47.4–54.8) | 93.6 (77.1–127.8) | 127.2 (67.4–127.9) |
| 0.7 | 5 | 40.1 (38.9–47.4) | 80.3 (54.9–127.8) | 125.2 (38.0–127.8) |
| 0.7 | 10 | 29.5 (24.7–37.0) | 60.5 (27.8–127.7) | NC |
| 0.7 | 20 | NC | NC | NC |


The old claim “a 20% loss of correlation is equivalent to raising the
recognition threshold from 0.5 to 0.7” is **deleted**. Under the stated
operational scaling the equivalent F threshold is exactly **0.625**; if the
underlying correlations are rescaled as r→0.8r before recomputing the Fisher
composite, F falls by about 21–21.5%, giving an equivalent threshold near
**0.63**. Either way it is not 0.7. The old equivalence also compared an
F threshold with an E quantity, which is a category error.

## 9. Scenario B: effectiveness E=0.5 under correlation decay

`q4_scen_e_v2.csv`. The effectiveness index is scaled as `E' = (1−decay) × E`
and solved at E=0.5. This is a separate question from the recognition
scenarios: it asks when the product of recognition and response crosses the
effectiveness criterion.

| decay % | flat | mod | tv |
|---|---|---|---|
| 0 | 39.8 (P-up 66.5; F/P-up 73.6) | 92.0 (P-up 125.0; F/P-up 140.1) | 128.1 (P-up 130.5; F/P-up 175.2) |
| 5 | 31.2 (P-up 60.0; F/P-up 64.7) | 81.0 (P-up 117.2; F/P-up 128.0) | 126.8 (P-up 129.9; F/P-up 164.4) |
| 10 | 20.9 (P-up 53.1; F/P-up 57.5) | 66.4 (P-up 107.5; F/P-up 127.9) | 124.3 (P-up 129.2; F/P-up 151.2) |
| 20 | NC (P-up 36.5; F/P-up 42.4) | NC (P-up 82.1; F/P-up 127.8) | NC (P-up 126.8; F/P-up 127.9) |


At 20% decay **all point radii are not crossed**, but the margin for mod is
only 0.0011 on 5–200 m (E(5 m)=
0.49893; the old 4 m value was
0.49943, a margin of 0.0006, which is
the audit's 0.0006). With the P upper CI the radii are
36.5 / 82.1 /
126.8 m; with the full F/P upper envelope they are
42.4 / 127.8 /
127.9 m. The audit's 36.7/80.6/111.4 m are reproduced
**exactly** as the old 7-node PCHIP interpolation of
`0.8 × F_point × P_high` (36.67/80.59/111.37; the `radius_p_high_oldgrid`
column of `q4_scen_e_v2.csv`). They are coarse-grid artifacts; the continuous
solve gives
36.5/82.1/
126.8 m. The tv difference (111.4 vs 126.8)
comes from the old grid's 128→256 m gap: F is still ~0.77 at 120 m and P_high
is ~0.88, so the continuous crossing is 126.8 m, while PCHIP through the 128
and 256 nodes bends the curve to 111.4 m. Both P-only and joint-upper values
are in the CSV, so the conclusion does not depend on which one is quoted:
**the blanket “all not_crossed” is not robust once P uncertainty is included.**

## 10. F-composite weighting sensitivity (canonical Q2 schemes)

The primary F is the **equal-weight Fisher-z** composite
(`tanh(mean_j arctanh r_j)`), exactly as Q2 v2 and the old Q4 code. The two
sensitivity schemes are Q2's own:

- **q1_information**: weighted Fisher-z with weights
  0.416/0.371/0.213 (spectrogram/amplitude/envelope).
- **entropy**: weighted **geometric** mean of the raw family correlations with
  weights 0.2949/0.2670/0.4381. This is not a weighted
  Fisher-z mean; the distinction matters, because the geometric mean is much
  lower in the near field.

The equal-weight refit reproduces the shipped Q2 v2 parameters (max parameter
difference < 1e-6). Results with Q3 v2 P (full table in `q4_sensitivity.csv`):

| scheme | call_type | w_spec | w_amp | w_env | mode | E=0.5 radius | F=0.5 | F=0.6 | F=0.7 |
|---|---|---|---|---|---|---|---|---|---|
| equal | flat | 0.333 | 0.333 | 0.333 | fisher | 39.8 | 92.5 | 70.9 | 48.9 |
| equal | mod | 0.333 | 0.333 | 0.333 | fisher | 92.0 | 144.6 | 121.0 | 93.6 |
| equal | tv | 0.333 | 0.333 | 0.333 | fisher | 128.1 | 131.8 | 129.9 | 127.2 |
| q1_information | flat | 0.416 | 0.371 | 0.213 | fisher | 47.1 | 100.3 | 79.0 | 57.2 |
| q1_information | mod | 0.416 | 0.371 | 0.213 | fisher | 100.4 | 149.7 | 127.9 | 103.3 |
| q1_information | tv | 0.416 | 0.371 | 0.213 | fisher | 128.9 | 132.4 | 130.5 | 128.2 |
| entropy | flat | 0.295 | 0.267 | 0.438 | geometric | 18.8 | 71.0 | 48.4 | 25.2 |
| entropy | mod | 0.295 | 0.267 | 0.438 | geometric | 66.5 | 129.3 | 99.1 | 62.4 |
| entropy | tv | 0.295 | 0.267 | 0.438 | geometric | 92.7 | 171.1 | 129.5 | 34.7 |


Old-versus-new (old = old Q2 sensitivity fit + old Q3 P on the 4–256 m grid;
new = Q2 v2 composite + Q3 v2 P; E radii solved continuously on 5–200 m, F
radii on 4–256 m):

| scheme | call_type | new E=0.5 | old E=0.5 | new F=0.5 | old F=0.5 |
|---|---|---|---|---|---|
| equal | flat | 39.83 | 39.7 | 92.5 | 92.5 |
| equal | mod | 91.98 | 89.1 | 144.6 | 144.6 |
| equal | tv | 128.06 | 128.8 | 131.8 | 131.8 |
| q1_information | flat | 47.09 | 46.8 | 100.3 | 100.3 |
| q1_information | mod | 100.39 | 96.4 | 149.7 | 149.7 |
| q1_information | tv | 128.91 | 141.1 | 132.4 | 132.3 |
| entropy | flat | 18.79 | 18.8 | 71.0 | 71.0 |
| entropy | mod | 66.50 | 66.5 | 129.3 | 129.3 |
| entropy | tv | 92.65 | 91.6 | 171.1 | 171.1 |


**The old paper's invariance claim is false.** At E=0.5 the ordering
tv > mod > flat happens to survive all three schemes, but the magnitudes do
not: flat moves from 39.8 m (equal) to
18.8 m (entropy), a 53% reduction;
tv moves from 128.1 to
92.7 m; Q1-information moves flat to
47.1 m and mod to
100.4 m. At high recognition
thresholds the **ranking flips**: at F=0.7, equal gives tv
127.2 > mod 93.6
> flat 48.9; entropy gives mod
62.4 > tv
34.7 > flat
25.2. At E=0.6, the entropy scheme
has E(5 m) = 0.540 /
0.591 / 0.566 and no
crossing for any call type, whereas equal gives crossings for mod and tv and
Q1-information gives crossings for all three (`e_0p6_status` in
`q4_sensitivity.csv`). The choice of weighting must therefore be stated and
the sensitivity reported; it cannot be dismissed as invariant.

One numerical correction to the audit's old sensitivity table: the old
q1-information tv E=0.5 radius of 141.1 m is a **coarse-grid PCHIP artifact**.
The q1-information tv logistic drops sharply just after 128 m; solving the
continuous curve gives 128.91 m.
The old entropy and Q1-information flat/mod values are reproduced by our
implementation, so this is a grid effect, not a scheme difference.

## 11. Comparison with the old Q4 radii (equal weight)

The committed old radii were 39.7 / 89.1 / 128.8 m (flat/mod/tv) at E=0.5.
Reproducing the old method (PCHIP interpolation of E on the old 4–256 m,
7-node grid with the old `q2_fit` and `q3_presp`) gives
39.697 / 89.123 / 128.840 m.

| call_type | old published | old method reproduced | new E=0.5 point | P-only upper | F/P upper | new lower status |
|---|---|---|---|---|---|---|
| flat | 39.7 | 39.697 | 39.83 | 66.5 | 73.6 | not_crossed |
| mod | 89.1 | 89.123 | 91.98 | 125.0 | 140.1 | not_crossed |
| tv | 128.8 | 128.840 | 128.06 | 130.5 | 175.2 | not_crossed |


New point radii differ from the old by
+0.13 /
+2.88 /
-0.74 m (flat/mod/tv). Causes:

1. **Grid/interpolation.** The old radius interpolated E with PCHIP on seven
   nodes (4, 8, …, 256); the new radius evaluates the continuous F(d)·P(d) with
   P PCHIP on 13 nodes (5–200). The old grid's largest gap is 64→128 m, exactly
   where the mod crossing lies; PCHIP through that gap moves the mod crossing
   by about 2.9 m.
2. **P source.** Old and new context="all" P curves agree to <0.004 at shared
   distances (max |Δ| ≈ 0.0022 at 200 m), so P source is a minor contributor;
   the new grid adds 50/100/150 m and removes 4/256 m.
3. **F source.** The old `q2_fit` and Q2 v2 logistic4 parameters are
   numerically identical (delta ~1e-9), so F is not a source of the difference.

## 12. Estimability and caveats

1. **P(d) is identified only on 5–200 m.** No statement is made beyond 200 m,
   and no index or radius is reported at 4 m or 256 m. The 256 m Q2 fidelity
   means exist, but without Q3 response support there is no defensible E(256).
2. **“context=all” is a context-free model**, not an average over the observed
   context mix. It answers a marginal call-type/distance question.
3. **F and P envelopes are not CIs and cannot be combined into one.** `E_low`/
   `E_high` are pointwise outer bounds; no joint coverage is claimed. The F part
   mixes a 95% profile-likelihood range in k with a model-form range; the P part
   is a 95% bootstrap CI. `E_low` pairs the lowest F with the lowest P at every
   distance, which is why the joint lower bound is not identified.
4. **tv steepness is not identified.** The k profile touches the grid ceiling
   (k_high = 50; the curve transform clips k at exp(2) = 7.389). The near-field
   tv index is bounded by U, but the transition location is uncertain.
5. **The anchored logistic3 upper envelope is conservative for tv.** Its
   weighted SSE is 0.01983 versus 0.00719 for logistic4; it is included because
   Q2 v2 reports it as a distinct model form, not because it fits equally well.
6. **Threshold semantics.** 0.5/0.6/0.7 are recognition thresholds on F. Only
   E=0.5 is an effectiveness radius. Reporting E=0.6/0.7 as “recognition
   scenarios” is wrong; E=0.7 is unreachable at the point estimate for all
   call types, and E=0.6 is unreachable for flat.
7. **Responders.** `N×P` is an all-or-none upper bound, not an expected count.
   N=8 is the sample median group size; q is a scenario, not an estimate.
   Data02 does not provide clean individual responder counts (the VR columns
   do not match Npenguins in 27/139 call rows), so the independent-bird
   conversion is an assumption, not a measurement.
8. **Non-monotone CI bounds.** Some P CI endpoints are not monotone in
   distance, so an envelope can have more than one crossing. Radii are defined
   as the **largest** crossing. This affects only a few P-only crossings.
9. **Q3 bootstrap size.** P CIs use 200 bootstrap replicates; Monte Carlo error
   in the CI endpoints is not propagated separately.
10. **E is an index, not a probability.** Its scale is the product of two
    bounded factors; comparisons are meaningful, absolute probability
    statements are not.

## 13. File manifest

| File | Rows | Content |
|---|---|---|
| `q4_index_v2.csv` | 39 | call_type × 13 distances; F/F_low/F_high, P/P_low/P_high, E/E_low/E_high, support_status |
| `q4_radius_v2.csv` | 9 | E thresholds 0.5/0.6/0.7; point radius, joint lower/upper, statuses, P-only/F-only decomposition |
| `q4_recognition_v2.csv` | 9 | F=0.5/0.6/0.7 recognition radius, k-profile/model-form range, same-estimator CI |
| `q4_responders_v2.csv` | 513 | grid (468) + d* scenario rows (36) + d* independent-bird rows (9) |
| `q4_scen_v2.csv` | 36 | F-threshold × decay × call_type; point radius, range, statuses, scaled threshold |
| `q4_scen_e_v2.csv` | 12 | E=0.5 × decay × call_type; point, P-only and F/P upper radii |
| `q4_sensitivity.csv` | 36 | canonical equal/Q1-information/entropy schemes; E=0.5 and F=0.5/0.6/0.7 radii; old references |
| `q4_input_snapshot.csv` | 10 | input file, mtime, size, SHA-256 prefix, row count |
| `figures/F_index_v2.pdf` | — | F(d), E(d), envelopes, E=0.5 and unreachable 0.6/0.7 levels |
| `figures/F_radius_v2.pdf` | — | (a) E=0.5 effectiveness radius with ranges; (b) F recognition radii 0.5/0.6/0.7 |
| `figures/F_scen_v2.pdf` | — | recognition radius vs decay for 3 F thresholds × 3 call types |
| `figures/F_scen_e_v2.pdf` | — | E=0.5 effectiveness radius vs decay (point, P-upper, F/P upper) |
| `build_q4_v2.py` | — | deterministic, repo-relative build script |
| `notes.md` | — | this file |

All figures are vector PDFs with DejaVu Sans and `pdf.fonttype=42`.
