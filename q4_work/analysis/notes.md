# Q4 v2 analysis notes — communication-effectiveness index on the corrected Q2/Q3

- Date: 2026-11-30
- Agent: Q4-B
- Environment: `C:/ProgramData/Anaconda3/python.exe` (Python 3.14.6; numpy 2.4.6,
  pandas 3.0.3, scipy 1.18.0, matplotlib 3.11.0).
- Scope: everything under `q4_work/analysis/`; no tracked file was modified.
- Reproduce: `C:/ProgramData/Anaconda3/python.exe q4_work/analysis/build_q4_v2.py`
  (deterministic; fixed fit seeds `20261128 + sum(ord(call_type + "logistic4"))`,
  no Monte Carlo in this script — the Q3 bootstrap CI is read from CSV).

## 0. Verdict

| Item | Result |
|---|---|
| Support | Index reported only on 5–200 m (13 Q3 v2 distances). No 4 m or 256 m index rows. |
| Primary index | `E(d,c) = F(d) × P(d,c)`, an **index, not a probability**. |
| Primary weights | Equal-weight Fisher-z composite of the three acoustic families (the Q2 v2 definition). |
| Radius at E=0.5 | flat **39.83 m**, mod **91.98 m**, tv **128.06 m** (point); upper outer bounds **73.6 / 140.1 / 175.2 m**; lower envelope not crossed for all three. |
| 20% decay | **All point radii not crossed** (old conclusion survives at the point estimate), but the F/P upper envelope still crosses E=0.5 (flat 42.4 m, mod 127.6 m, tv 127.9 m). |
| Weight ranking | tv > mod > flat at E=0.5 under all four weight schemes; at E=0.6 the tv/mod ordering flips under the replicate-level entropy scheme (tv not crossed, mod 26.1 m) and flat crosses only under Q1-information weights. |

## 1. What changed versus the old Q4

| Aspect | Old Q4 (`2026APMCM_C_Q1Q3/data_derived/q4_*.csv`) | This rebuild |
|---|---|---|
| Distance support | 4–256 m (4, 8, 16, 32, 64, 128, 256) | **5–200 m**, 13 observed distances; 4/256 m are outside support |
| F source | `q2_fit.csv` logistic4 (same functional form) | `q2_selected_parameters_v2.csv` (Q2 v2 weighted fit) |
| F uncertainty | none | pointwise **k-profile (95% profile) + model-form envelope** |
| P source | old `q3_presp.csv` context="all" | `q3_presp_v2.csv` context="all" (robust bootstrap; 50/100/150 m explicit) |
| P uncertainty | none | 2.5/97.5 percentile bootstrap CI per distance |
| Radius method | PCHIP interpolation of E on the 7-node 4–256 m grid | continuous `F(d)·P(d)` with P PCHIP on the 13-node 5–200 m grid |
| Radius output | point only | **point + lower/upper outer bounds + status** |
| Weights | text claimed entropy, code used equal | equal primary; Q1-information and entropy sensitivities reported |
| Responders | N=8 only | N∈{3,8,15} × q∈{0.3,0.5,0.7,1.0}; q is a scenario, not estimated |
| Scenarios | threshold 0.5 with decay only, point only | full 3×4 grid with ranges and not-crossed flags |

## 2. Index definition and data sources

**Index.** `E(d,c) = F(d) × P(d,c)`. Multiplication encodes the requirement that a
call must be both recognisable (F) and acted upon (P); neither factor alone is
communication. E is a dimensionless **index**, not a probability: it is the
product of a fidelity (0–1) and a response probability (0–1), so it lies in
[0,1], but it is not the probability of any event.

**F(d).** Q2 v2 four-parameter logistic
`F(d) = L + (U−L)/(1+exp(k(d−d50)))`, weighted least squares to the seven Q2
distance means (4–256 m). Parameters:

| call_type | L | U | k | d50 (m) | SSE (weighted) |
|---|---|---|---|---|---|
| flat | 0.16385 | 1.00000 | 0.02243 | 74.76 | 0.002568 |
| mod | 0.23002 | 0.84503 | 0.02783 | 135.84 | 0.005429 |
| tv | 0.27923 | 0.76720 | 0.44028 | 131.34 | 0.007186 |


**F envelope.** At every distance, `F_low`/`F_high` are the pointwise minimum and
maximum over 23/115/164
curves (flat/mod/tv): the primary curve, the three alternative model forms
(hill4, weibull4, anchored logistic3; the model-form logistic4 row duplicates
the primary and is not double-counted), and every k-profile refit inside the
95% profile (19/111/160
profile fits). This is a **plausibility envelope, not a confidence interval**.
It mixes a profile-likelihood range (k) with a model-selection range (form).

**P(d).** `q3_presp_v2.csv`, `context="all"`. That context is the **context-free
logit** `ResponseYesNo ~ CallType + Distance + Npenguins` with `Npenguins=8`,
i.e. a model-based marginalisation over contexts (context is dropped, not
averaged with observed context weights). `p_resp` is the mean over 200 robust
bootstrap fits; `ci_low`/`ci_high` are the 2.5/97.5 percentiles. P is claimed
only on the observed playback support 5–200 m.

**E envelope.** `E_low = F_low × P_low`, `E_high = F_high × P_high`, evaluated
pointwise. This is an **outer envelope, not a joint 95% CI**: F and P are
independent data sources, and the envelope pairs the low (high) end of each at
every distance. It is deliberately conservative.

## 3. Support: 5–200 m only

| Distance | Status | Reason |
|---|---|---|
| 4 m | **outside support** | Below the minimum observed playback distance (5 m); Q3 v2 has no 4 m prediction. No index is reported. |
| 5–200 m | in support | 13 observed distances with Q3 v2 predictions and CIs. |
| 256 m | **outside support** | Q2 has observed 256 m fidelity means (0.176 / 0.251 / 0.279 for flat/mod/tv), but Q3 v2 has no 256 m response prediction. No index is reported. |

`q4_index_v2.csv` therefore contains 3 × 13 = 39 rows, all
`support_status="in_support"`; the old 4 m and 256 m rows are withdrawn.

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
39.8 /
92.0 /
128.1 m
(flat/mod/tv); by 150 m E is
0.178 /
0.320 /
0.203.
The lower envelope is below 0.5 everywhere on the support (see §5).

### 4.1 Which curves drive the F envelope

| call_type | d (m) | F_low | driver of F_low | F_high | driver of F_high |
|---|---|---|---|---|---|
| flat | 5 | 0.827 | profile k=0.0162219 | 0.856 | profile k=0.0227781 |
| flat | 50 | 0.687 | model form hill4 | 0.725 | profile k=0.044911 |
| flat | 100 | 0.401 | profile k=0.044911 | 0.525 | profile k=0.0162219 |
| flat | 150 | 0.249 | profile k=0.044911 | 0.354 | profile k=0.0162219 |
| flat | 200 | 0.207 | profile k=0.0285625 | 0.231 | profile k=0.0162219 |
| mod | 5 | 0.809 | profile k=0.00822749 | 0.846 | model form logistic3_anchor |
| mod | 50 | 0.745 | profile k=0.00822749 | 0.814 | profile k=0.117499 |
| mod | 100 | 0.656 | model form logistic3_anchor | 0.814 | profile k=1.0672 |
| mod | 150 | 0.251 | profile k=1.0672 | 0.562 | profile k=0.00822749 |
| mod | 200 | 0.251 | profile k=0.385472 | 0.459 | profile k=0.00822749 |
| tv | 5 | 0.767 | profile k=3.70487 | 0.804 | model form logistic3_anchor |
| tv | 50 | 0.722 | profile k=0.0062004 | 0.767 | profile k=0.139233 |
| tv | 100 | 0.649 | model form logistic3_anchor | 0.767 | profile k=2.79207 |
| tv | 150 | 0.279 | profile k=2.79207 | 0.637 | profile k=0.0203413 |
| tv | 200 | 0.279 | profile k=2.79207 | 0.506 | profile k=0.0062004 |


The upper envelope at long range is often driven by the anchored logistic3,
which has no fitted noise floor (U=1). For tv that form has weighted SSE
0.01983 versus 0.00719 for logistic4, so the tv upper envelope is a
conservative model-form bound rather than an equally good fit. The tv
k-profile also touches the grid ceiling (k_high = 50; the fitted curve is
clipped at k=exp(2)=7.389 by the parameter transform), i.e. tv steepness is not
identified above that value.

## 5. Effective radius with uncertainty

`q4_radius_v2.csv`. All radii solve the relevant curve on 5 ≤ d ≤ 200 m; the
largest crossing is used (some pointwise CI bounds are not monotone, see §10
item 8).
`radius_low`/`radius_high` are the crossings of `E_low`/`E_high`.

| t | call_type | radius | radius_low | radius_high | status | low status | high status | F-only low | F-only high | P-only low | P-only high |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.5 | flat | 39.8 | — | 73.6 | crossed | not_crossed | crossed | 38.8 | 46.3 | — | 66.5 |
| 0.5 | mod | 92.0 | — | 140.1 | crossed | not_crossed | crossed | 78.7 | 127.6 | — | 125.0 |
| 0.5 | tv | 128.1 | — | 175.2 | crossed | not_crossed | crossed | 95.4 | 131.5 | 49.2 | 130.5 |
| 0.6 | flat | — | — | 48.4 | not_crossed | not_crossed | crossed | — | — | — | 42.3 |
| 0.6 | mod | 34.1 | — | 127.7 | crossed | not_crossed | crossed | 11.3 | 40.3 | — | 91.9 |
| 0.6 | tv | 49.7 | — | 128.3 | crossed | not_crossed | crossed | 20.8 | 49.7 | — | 127.8 |
| 0.7 | flat | — | — | 19.6 | not_crossed | not_crossed | crossed | — | — | — | 17.0 |
| 0.7 | mod | — | — | 63.7 | not_crossed | not_crossed | crossed | — | — | — | 44.9 |
| 0.7 | tv | — | — | 30.0 | not_crossed | not_crossed | crossed | — | — | — | 27.5 |


Key facts:

- At E=0.5 the point radii are flat 39.83 m,
  mod 91.98 m,
  tv 128.06 m.
- **The lower bound is not identified**: `E_low(5 m)` is
  0.411 /
  0.423 /
  0.472
  (flat/mod/tv), all below 0.5, so no `radius_low` exists on the support. This is
  driven mainly by the P lower CI (P_low(5 m) =
  0.497/0.523/0.615)
  combined with the F lower envelope, not by F alone: the F-only ranges are finite
  and much narrower (e.g. flat 38.8–46.3 m).
- The upper bounds at E=0.5 are
  73.6 /
  140.1 /
  175.2 m
  (flat/mod/tv). The mod and tv upper bounds are inflated by the anchored
  logistic3 form; they are outer bounds, not expected values.
- At E=0.6 only mod (34.1 m)
  and tv (49.7 m)
  cross at the point estimate; flat does not (E(5 m)=
  0.595 < 0.6).
- At E=0.7 **no call type crosses** at the point estimate (maximum E on the
  support is below 0.7); the upper envelopes do cross near the colony
  (flat 19.6 m,
  mod 63.7 m,
  tv 30.0 m).

## 6. Expected responders

Primary definition: `R(d) = N × P(d)` with `N = 8`, the **median** group size in
Data02 (quartiles 3 and 15; mean 10.8). The same table also reports
`R = N × q × P` with N∈{3,8,15} and q∈{0.3,0.5,0.7,1.0}. **q is a scenario
for the proportion of a group that responds (e.g. because of individual
heterogeneity or partial group attendance); it is not an estimated parameter**
and multiplying by q is not a substitute for a group-level response model.

Primary values (N=8, q=1.0; full grid in `q4_responders_v2.csv`):

| call_type | d (m) | P | expected | expected range |
|---|---|---|---|---|
| flat | 5 | 0.695 | 5.56 | 3.98–6.89 |
| flat | 50 | 0.672 | 5.37 | 4.15–6.54 |
| flat | 100 | 0.640 | 5.12 | 3.98–6.36 |
| flat | 150 | 0.605 | 4.84 | 2.85–6.41 |
| flat | 200 | 0.569 | 4.55 | 1.88–6.66 |
| mod | 5 | 0.752 | 6.02 | 4.18–7.24 |
| mod | 50 | 0.732 | 5.86 | 4.62–6.99 |
| mod | 100 | 0.704 | 5.63 | 4.48–6.80 |
| mod | 150 | 0.670 | 5.36 | 3.53–6.90 |
| mod | 200 | 0.633 | 5.07 | 2.67–7.11 |
| tv | 5 | 0.797 | 6.38 | 4.92–7.41 |
| tv | 50 | 0.782 | 6.26 | 5.21–7.16 |
| tv | 100 | 0.758 | 6.07 | 4.96–7.08 |
| tv | 150 | 0.728 | 5.82 | 4.25–7.01 |
| tv | 200 | 0.694 | 5.55 | 3.22–7.14 |


Across the N×q grid the expected responder count spans:

| call_type | d (m) | min expected | max expected | min low | max high |
|---|---|---|---|---|---|
| flat | 5 | 0.63 | 10.43 | 0.45 | 12.93 |
| flat | 50 | 0.60 | 10.08 | 0.47 | 12.27 |
| flat | 200 | 0.51 | 8.54 | 0.21 | 12.48 |
| mod | 5 | 0.68 | 11.28 | 0.47 | 13.57 |
| mod | 50 | 0.66 | 10.99 | 0.52 | 13.10 |
| mod | 200 | 0.57 | 9.50 | 0.30 | 13.33 |
| tv | 5 | 0.72 | 11.96 | 0.55 | 13.89 |
| tv | 50 | 0.70 | 11.73 | 0.59 | 13.43 |
| tv | 200 | 0.62 | 10.40 | 0.36 | 13.38 |


## 7. Threshold × correlation-decay scenarios

Scenario definition: `F'(d) = (1 − decay/100) × F(d)` applied to the point
curve and to both envelope ends; thresholds 0.5/0.6/0.7; decay 0/5/10/20%.
`q4_scen_v2.csv` has 36 rows. Cell format below: point radius (upper outer
bound); `NC` means the point curve never reaches the threshold on 5–200 m.

| threshold | decay % | flat | mod | tv |
|---|---|---|---|---|
| 0.5 | 0 | flat: 39.8 (≤73.6) | mod: 92.0 (≤140.1) | tv: 128.1 (≤175.2) |
| 0.5 | 5 | flat: 31.2 (≤64.7) | mod: 81.0 (≤127.9) | tv: 126.8 (≤164.4) |
| 0.5 | 10 | flat: 20.9 (≤57.5) | mod: 66.4 (≤127.9) | tv: 124.3 (≤151.2) |
| 0.5 | 20 | flat: NC (≤42.4) | mod: NC (≤127.6) | tv: NC (≤127.9) |
| 0.6 | 0 | flat: NC (≤48.4) | mod: 34.1 (≤127.7) | tv: 49.7 (≤128.3) |
| 0.6 | 5 | flat: NC (≤40.7) | mod: NC (≤127.6) | tv: NC (≤127.9) |
| 0.6 | 10 | flat: NC (≤31.9) | mod: NC (≤127.4) | tv: NC (≤127.7) |
| 0.6 | 20 | flat: NC (≤—) | mod: NC (≤11.9) | tv: NC (≤—) |
| 0.7 | 0 | flat: NC (≤19.6) | mod: NC (≤63.7) | tv: NC (≤30.0) |
| 0.7 | 5 | flat: NC (≤5.3) | mod: NC (≤18.1) | tv: NC (≤9.9) |
| 0.7 | 10 | flat: NC (≤—) | mod: NC (≤—) | tv: NC (≤—) |
| 0.7 | 20 | flat: NC (≤—) | mod: NC (≤—) | tv: NC (≤—) |


**Does the old “20% decay → all not crossed” conclusion survive?**
At the point estimate, **yes**: with a 20% correlation loss the maximum index on
the support is 0.476 /
0.499 /
0.489
(flat/mod/tv), all below 0.5. With uncertainty, **no**: the upper envelope still
reaches 0.5 (flat 42.4 m,
mod 127.6 m,
tv 127.9 m).
The honest statement is therefore: *a 20% loss puts every point estimate below
the 0.5 threshold, but the data uncertainty does not exclude a usable radius at
the upper envelope.* At 0.6 with 20% decay only mod has an upper-bound crossing
(11.9 m);
at 0.7, 10% decay already leaves no crossing even at the upper envelope.

## 8. F-composite weighting sensitivity

Primary: equal-weight Fisher-z composite across the three acoustic families
(spectrogram, amplitude, envelope), exactly as Q2 v2. Alternative schemes:

- **q1_information**: weight each family by the sum of Q1 mutual information
  (quartile-discretised, `ex1_work/analysis/q1_information.csv`) over the
  continuous features mapped to it: source (F01, Fpeak) → spectrogram;
  filter (Q25, Q50, Q75) → amplitude; temporal (Duration) → envelope. Raw
  sums 0.169530 / 0.148796 / 0.013927,
  normalised 0.510 / 0.448 /
  0.042.
- **entropy_distance_means**: entropy-weight method on the seven family
  distance means (min–max scaled per family), per call type.
- **entropy_replicate_level**: entropy-weight method on all valid replicate ×
  distance values per family (min–max scaled), per call type; this is the more
  stable entropy variant.

The equal-weight refit reproduces the shipped Q2 v2 parameters (max parameter
difference < 1e-6), confirming the composite reconstruction.

| scheme | call_type | w_spec | w_amp | w_env | d50 (m) | r(0.5) | r(0.6) | r(0.7) |
|---|---|---|---|---|---|---|---|---|
| equal | flat | 0.333 | 0.333 | 0.333 | 74.8 | 39.8 | NC | NC |
| equal | mod | 0.333 | 0.333 | 0.333 | 135.8 | 92.0 | 34.1 | NC |
| equal | tv | 0.333 | 0.333 | 0.333 | 131.3 | 128.1 | 49.7 | NC |
| q1_information | flat | 0.510 | 0.448 | 0.042 | 93.5 | 56.4 | 19.0 | NC |
| q1_information | mod | 0.510 | 0.448 | 0.042 | 143.7 | 110.5 | 66.5 | NC |
| q1_information | tv | 0.510 | 0.448 | 0.042 | 131.8 | 130.0 | 124.3 | NC |
| entropy_distance_means | flat | 0.282 | 0.276 | 0.442 | 66.8 | 33.0 | NC | NC |
| entropy_distance_means | mod | 0.308 | 0.298 | 0.394 | 133.4 | 87.0 | 25.4 | NC |
| entropy_distance_means | tv | 0.327 | 0.326 | 0.347 | 131.3 | 127.9 | 41.9 | NC |
| entropy_replicate_level | flat | 0.258 | 0.250 | 0.492 | 62.9 | 29.7 | NC | NC |
| entropy_replicate_level | mod | 0.319 | 0.293 | 0.389 | 133.5 | 87.3 | 26.1 | NC |
| entropy_replicate_level | tv | 0.299 | 0.264 | 0.437 | 131.2 | 127.1 | NC | NC |


**Ranking.** At E=0.5 the order **tv > mod > flat** holds under all four
schemes (tv 127.1–130.0 m,
mod 87.0–110.5 m,
flat 29.7–56.4 m).
But magnitudes move a lot: the flat point radius at 0.5 ranges from
29.7 m
(replicate-level entropy, which up-weights the envelope family to
0.492
and lowers the flat curve) to
56.4 m
(Q1-information, which down-weights the envelope family to
0.042
and raises the fitted flat upper plateau to U =
1.000).
At E=0.6 the tv/mod ordering **flips** under
`entropy_replicate_level` (tv not crossed; mod
26.1 m),
and flat crosses only under `q1_information`
(19.0 m).
So the qualitative headline (two-voice longest, flat shortest at 0.5) is robust,
but the 0.6 threshold statements are weight-dependent.

## 9. Comparison with the old Q4 radii

The committed old radii were 39.7 / 89.1 / 128.8 m (flat/mod/tv) at E=0.5.
Reproducing the old method (PCHIP interpolation of E on the old 4–256 m,
7-node grid with the old `q2_fit` and `q3_presp`) gives
39.697 / 89.123 / 128.840 m, confirming the
comparison baseline.

| call_type | old published (m) | old method reproduced (m) | new point (m) | new upper bound (m) | new lower status |
|---|---|---|---|---|---|
| flat | 39.7 | 39.697 | 39.83 | 73.6 | not_crossed |
| mod | 89.1 | 89.123 | 91.98 | 140.1 | not_crossed |
| tv | 128.8 | 128.840 | 128.06 | 175.2 | not_crossed |


New point radii differ from the old by
+0.13 /
+2.88 /
-0.74 m
(flat/mod/tv). The causes, in order of size:

1. **Grid/interpolation.** The old radius interpolated E with PCHIP on only
   seven nodes (4, 8, …, 256); the new radius evaluates the continuous
   F(d)·P(d) with P PCHIP on 13 nodes (5–200). The old grid's largest gap is
   64→128 m, exactly where the mod crossing lies; PCHIP through that gap bends
   the curve and moves the mod crossing by ~2.9 m. Re-solving with the old
   E-grid interpolation reproduces 89.1 m; the new continuous solve gives
   91.98 m.
2. **P source.** Old and new context="all" P curves agree to <0.004 at shared
   distances (max |Δ| ≈ 0.0022 at 200 m), so P source is a minor contributor;
   the new grid adds 50/100/150 m and removes 4/256 m.
3. **F source.** The old `q2_fit` and Q2 v2 logistic4 parameters are
   numerically identical (committed vs v2 delta ~1e-9), so F is not a source
   of the difference.

## 10. Estimability and caveats

1. **P(d) is identified only on 5–200 m.** No statement is made beyond 200 m,
   and no index is reported at 4 m or 256 m. The 256 m Q2 fidelity means exist,
   but without a Q3 response support there is no defensible E(256).
2. **“context=all” is a context-free model**, not an average over the observed
   context mix. It answers a marginal call-type/distance question. Context-specific
   radii are out of scope here.
3. **F and P envelopes are not CIs and cannot be combined into one.** `E_low`/
   `E_high` are pointwise outer bounds; no joint coverage is claimed. The F part
   mixes a 95% profile-likelihood range in k with a model-form range; the P part
   is a 95% bootstrap CI. `E_low` is especially conservative because it pairs
   the lowest F with the lowest P at every distance.
4. **tv steepness is not identified.** The k profile touches the grid ceiling
   (k_high = 50; the curve transform clips k at exp(2) = 7.389). The near-field
   tv index is bounded by U, but the transition location is uncertain, which is
   why the tv F band is wide at 100–200 m.
5. **The anchored logistic3 upper envelope is conservative for tv.** Its
   weighted SSE is 0.01983 versus 0.00719 for logistic4; it is included because
   Q2 v2 reports it as a distinct model form, not because it fits equally well.
6. **Radius lower bound not identified.** At every threshold considered, the
   lower envelope never reaches the threshold on 5–200 m, so `radius_low` is
   undefined and the lower status is `not_crossed`. Reporting a point radius
   without this caveat would overstate precision.
7. **N and q are scenarios.** N=8 is the sample median group size; q is an
   assumed responding proportion, not estimated from Data02. Neither enters the
   index E itself; they only scale expected responders.
8. **Non-monotone CI bounds.** Some P CI endpoints are not monotone in distance
   (sampling noise), so an envelope can have more than one crossing. The radius
   is defined as the **largest** crossing (last distance at which the curve is
   at or above the threshold). This affects only a few P-only crossings, not the
   joint point/upper radii.
9. **Q3 bootstrap size.** P CIs use 200 bootstrap replicates (Q3 v2 convention);
   Monte Carlo error in the CI endpoints is not propagated separately.
10. **E is an index, not a probability.** Its scale is the product of two
    bounded factors; comparisons are meaningful, absolute probability
    statements are not.

## 11. File manifest

| File | Rows | Content |
|---|---|---|
| `q4_index_v2.csv` | 39 | call_type × 13 distances; F/F_low/F_high, P/P_low/P_high, E/E_low/E_high, support_status |
| `q4_radius_v2.csv` | 9 | threshold × call_type; point radius, joint lower/upper, statuses, F-only/P-only decomposition |
| `q4_responders_v2.csv` | 468 | call_type × 13 distances × N{3,8,15} × q{0.3,0.5,0.7,1.0}; P, expected and CI range |
| `q4_scen_v2.csv` | 36 | threshold × decay × call_type; point radius, low/high, statuses |
| `q4_sensitivity.csv` | 36 | weight scheme × threshold × call_type; radius, weights, fitted parameters |
| `figures/F_index_v2.pdf` | — | F(d) and E(d) with envelopes and thresholds |
| `figures/F_radius_v2.pdf` | — | point radius, upper bound, NC, old 0.5 radius |
| `figures/F_scen_v2.pdf` | — | radius vs decay for 3 thresholds × 3 call types |
| `build_q4_v2.py` | — | deterministic build script |
| `notes.md` | — | this file |

All figures are vector PDFs with DejaVu Sans and `pdf.fonttype=42`.
