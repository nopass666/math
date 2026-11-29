# Q1 crosswalk — information function (R6) and key measures (R7)

EX1 / 2026 APMCM Problem C, Problem 1. This folder joins three already-fitted
models into one quantitative crosswalk:

- **Q1** call-type characterisation from `Data01` (108 recorded calls);
- **Q2** propagation fidelity `F(d) = L + (U - L) / (1 + exp(k * (d - d50)))`,
  four-parameter logistic per call type (`q2_selected_parameters.csv`);
- **Q3** playback response probability `P(d)` for `context == "all"`
  (`q3_presp.csv`), the marginalised context that Q4 uses.

The communication-effectiveness index is `E(d) = F(d) * P(d)`.

All numbers below are written by `scripts/build_crosswalk.py` into the CSV files
in this folder; none are hand-entered. `scripts/make_figure.py` writes the
figure. Both scripts are deterministic (no random seed is needed).

> **Revision 2026-11-30 (Q2 v2 / Q4 v2).** Q2 v2 withdraws the old
> "two-voice right-censored at 256 m" claim: no observed 256 m fidelity
> exceeds 0.5 (flat/mod/tv $n$ = 290/300/210, means 0.176/0.251/0.279, maxima
> 0.317/0.386/0.419), and the 63 refits previously called censored all lack a
> 256 m observation. Q2 v2 replaces the old replicate-bootstrap interval with
> a same-estimator CI plus $k$-profile and model-form ranges. Q4 v2 uses an
> equal-weight Fisher-$z$ composite and continuous solves on 5--200 m, giving
> $E=0.5$ point radii 39.83/91.98/128.06 m, a joint F/P upper envelope
> 73.63/140.07/175.23 m, and no identified lower bound. The numeric CSVs in
> this folder are not rewritten: their F/P/E values rest on the unchanged Q2
> point estimates. See `README_revision.md`.

## 0. Provenance and scope

| Input | Role |
|---|---|
| `q2 yazeli/q2_analysis/q2_selected_parameters.csv` | Q2 `L, U, d50, k` per call type |
| `q2 yazeli/q2_analysis/q2_distance_table.csv` | Q2 fidelity-only effective distances at 0.5/0.6/0.7 |
| `2026APMCM_C_Q1Q3/data_derived/q3_presp.csv` | Q3 response probability, `context == "all"` |
| `2026APMCM_C_Q1Q3/data_derived/q4_index.csv` | Q4 validation target for F, P, E |
| `2026APMCM_C_Q1Q3/data_derived/q4_radius.csv` | Q4 validation target for the E=0.5 radius |
| `2026APMCM_C_Q1Q3/data/raw/Data01_...acoustics.csv` | Q1 descriptors (N, F01, Fpeak, duration, F02/pulse presence) |
| `2026APMCM_C_Q1Q3/data/raw/Data02_...playbacks_data.csv` | descriptive approach/vocal rates used only in §5 |

Outputs: `q1_curves.csv` (F, P, E at 4–256 m), `q1_crosswalk.csv` (one row per
call type), `q1_ranking.csv`, `q1_radius.csv`, `q1_crossings.csv`,
`q1_playback_link.csv`, `validation.csv`, `figures/F_crosswalk.pdf`.

## 1. Reconstruction and exact validation

`F(d)` uses the Q2 logistic with `P(resp)` taken from the 7-distance Q3 grid.
`q4_index.csv` stores every quantity rounded to 4 decimals, so agreement with
that file is bounded below by 5e-5; the P check is therefore also run against
the primary source, `q3_presp.csv`, where it is exact.

| Check | Cells | Exact max abs difference | Criterion | Result |
|---|---:|---:|---|---|
| F(d) vs `q4_index.fidelity` | 21 | 4.897826128080762e-05 | < 1e-3 | PASS; 21/21 exact after rounding to 4 dp |
| P(d) vs `q3_presp.csv` (`context=all`) | 21 | 0.0 | < 1e-6 | PASS (identical source values) |
| P(d) vs `q4_index.p_resp` (4 dp file) | 21 | 4.991936234932659e-05 | 4-dp storage limit | 21/21 exact after rounding to 4 dp |
| E(d)=F*P vs `q4_index.index` | 21 | 4.991281388642965e-05 | < 1e-3 | PASS; 21/21 exact after rounding to 4 dp |
| Q2 threshold distances solve F(d)=threshold | 9 | 2.4428563985090523e-04 | < 1e-3 | PASS |
| E=0.5 radius vs earlier `q4_radius.csv` (legacy Q4) | 3 | 0.0 at 1 dp (0.0397 m at full precision) | exact at Q4 output precision | PASS (39.7 / 89.1 / 128.8 m); Q4 v2 radii use a different estimator, see §3.1 |

Context check: `q3_presp.csv` has 84 rows over contexts
`after, all, commuting, searching`; all 21 `q4_index.p_resp` cells equal the
`context == "all"` value at 4 dp. This matches `q4_index.py`, which filters
`presp["context"] == "all"` before building the index.

## 2. F, P and E at the three reporting distances

Full 7-distance curves are in `q1_curves.csv`; the figure shows all three
panels. Values at 64/128/256 m (from `q1_crosswalk.csv`):

| Type | F64 | F128 | F256 | P64 | P128 | P256 | E64 | E128 | E256 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| flat | 0.6321 | 0.3582 | 0.1780 | 0.6635 | 0.6203 | 0.5319 | 0.4194 | 0.2222 | 0.0946 |
| mod | 0.7717 | 0.5709 | 0.2510 | 0.7253 | 0.6859 | 0.5924 | 0.5597 | 0.3916 | 0.1487 |
| tv | 0.7672 | 0.6759 | 0.2792 | 0.7760 | 0.7420 | 0.6531 | 0.5954 | 0.5015 | 0.1824 |

The near-field rank is mod > tv > flat for F, but tv > mod > flat for P at every
distance. E is tv > mod > flat from 32 m onward.

## 3. Effective communication radius at E thresholds (Q1 PCHIP reconstruction)

Primary method: PCHIP interpolation of the 7-point E(d) grid plus Brent root
finding. Linear interpolation on the E(d) grid is reported as a sensitivity
check. `not crossed` means E never reaches the threshold on 4–256 m. These are
Q1's internal reconstruction values against the earlier Q4 radius file; R6
uses the Q4 v2 point estimates in §3.1.

| Type | E=0.5 (PCHIP) | E=0.5 (linear) | E=0.6 (PCHIP) | E=0.6 (linear) | E=0.7 |
|---|---:|---:|---:|---:|---:|
| flat | **39.70 m** | 39.33 m | not crossed | not crossed | not crossed |
| mod | **89.12 m** | 86.73 m | **34.04 m** | 33.61 m | not crossed |
| tv | **128.84 m** | 128.61 m | **51.61 m** | 48.80 m | not crossed |

Earlier Q4 reference at E=0.5: flat 39.7, mod 89.1, tv 128.8 m (all reproduced
from the legacy radius file). Q4 v2 values are in §3.1.
Max E on the grid: flat 0.5971, mod 0.6243, tv 0.6119, so **E=0.7 is unreachable
for all three types and E=0.6 is unreachable for flat**. Only E=0.5 gives a
radius for every call type.

Method sensitivity at E=0.5 is 0.36 m (flat), 2.40 m (mod), 0.23 m (tv).
At E=0.6, the earlier Q4 scenario table reports mod 34.1 and tv 51.5 m, 0.1 m
away from the PCHIP values here because it interpolates `round(F,4) *
round(P,4)` separately rather than the rounded product `round(F*P,4)`; this is
a minor legacy Q4 method difference, not a data disagreement.

### 3.1 Q4 v2 revision (used in R6)

Q4 v2 uses the equal-weight Fisher-$z$ composite and continuous solves on
5--200 m with the Q3 v2 response surface. Point radii at $E=0.5$ are flat
**39.83 m**, mod **91.98 m** and tv **128.06 m**. The joint F/P upper envelope
is **73.63/140.07/175.23 m**; the joint lower envelope never reaches 0.5 on
the support, so `radius_low` is undefined rather than zero. The range is an
outer envelope, not a joint 95 % CI (F and P are independent data sources).

Weight sensitivity at $E=0.5$ (Q2's canonical schemes, full table in
`q4_sensitivity.csv`): equal weights 39.83/91.98/128.06 m; Q1-information
weights 47.09/100.39/128.91 m; entropy weights 18.79/66.50/92.65 m. Entropy
cuts the flat radius by 53 % and the tv radius by 28 %. At 20 % correlation
decay all three point radii fall below 0.5 (mod misses by 0.00107); P-upper
radii are 36.50/82.08/126.77 m and joint F/P upper radii are
42.41/127.80/127.92 m, so "all not crossed" is not uncertainty-robust.

Sources: `q4_work/analysis/q4_radius_v2.csv`, `q4_sensitivity.csv`,
`q4_scen_e_v2.csv`.

## 4. Ranking and the mod/tv rank flip

| Type | Q2 F=0.5 distance (m) | Q2 rank | Q4 v2 E=0.5 radius (m) | Q4 rank | Change (Q4 − Q2) |
|---|---:|---:|---:|---:|---:|
| flat | 92.455 | 3 | 39.83 | 3 | 0 |
| mod | 144.645 | 1 | 91.98 | 2 | +1 |
| tv | 131.765 | 2 | 128.06 | 1 | −1 |

- **Q2 v2 fidelity-only point ordering (threshold 0.5): mod > tv > flat.**
- **Q4 v2 effectiveness point ordering (E = 0.5): tv > mod > flat.**
- **Flip: mod and tv swap ranks 1 and 2; flat stays third.** The flip is stated
  in `q1_ranking.csv` (`q2_order`, `q4_order`, `rank_flip`); that CSV retains
  the earlier Q4 radius values (39.70/89.12/128.84 m). Both orderings are
  point-estimate tendencies, not resolved results.

### Why the flip happens

1. **P favours tv at every distance and decays more slowly.** P(4) and P(256)
   are 0.7524/0.5924 for mod and 0.7976/0.6531 for tv: over 4→256 m, mod loses
   21.27 % of P and tv 18.12 %; per decade the declines are 12.40 % (mod) versus
   10.48 % (tv). Flat is lower still and decays fastest (0.6959→0.5319,
   13.83 % per decade), so it stays last.
2. **The E=0.5 contour sits on the shoulder of F, where the two curves have
   different shapes.** E=0.5 requires F = 0.5/P, i.e. roughly 0.67–0.74 on the
   crossing shoulder, not F=0.5. Mod's shallow logistic (k=0.0278,
   d50=135.8 m) covers ~52.7 m between F≈0.705 (92.0 m, where E=0.5) and F=0.5
   (144.6 m), so multiplying by P moves its contour far inward. tv's curve
   (k=0.44, d50=131.3 m) is a plateau then a cliff: F=0.676 at 128 m and F=0.5
   at 131.8 m, so its 0.5 contour moves inward by only ~3.7 m (131.8→128.1 m).
   The fidelity-only radius therefore rewards mod's gradual tail, while the E
   radius rewards tv's plateau.
3. **The E curves cross early.** E(mod) − E(tv) changes sign at **27.76 m**
   (`q1_crossings.csv`). At 32 m fidelity still favours mod (0.8126 vs 0.7672),
   yet E already favours tv (0.6051 vs 0.6021) because P is higher for tv
   (0.7887 vs 0.7410). At 64 m E is 0.5954 (tv) vs 0.5597 (mod); at 128 m it is
   0.5015 vs 0.3916.

The tv F plateau is actually the **lowest** near-field fidelity of the three
(U_tv = 0.7672 vs mod 0.8450 and flat 1.0000); tv wins on E because its response
probability is highest and its P decline is slowest, and because its F stays on
the plateau out to ~128 m. Robustness on E is therefore not the same as
robustness on spectral fidelity alone.

### Q2 v2 uncertainty (revised; supersedes the old replicate bootstrap)

Q2 v2 gives F=0.5 point estimates flat 92.46 m [90.52, 94.50], mod 144.65 m
[140.39, 149.17] and tv 131.77 m [131.68, 131.86], where the intervals are
same-estimator percentile bootstraps of the weighted distance-mean logistic4
fit (2,000 draws). The $k$-profile ranges are flat 84.68–106.81, mod
128.04–180.08 and tv 128.06–204.09 m; the model-form ranges are flat
89.41–92.45, mod 144.65–158.34 and tv 131.76–173.05 m. These ranges are
sensitivity profiles, not confidence intervals: the narrow tv interval is the
sampling uncertainty of the mean curve, while the tv steepness is not
identified.

The Q2 point ordering mod > tv is therefore a **point-estimate tendency**, not
a resolved result. The old replicate-bootstrap statement (median tv−mod
+26.42 m, P(tv>mod)=0.735, 95 % interval −77.8 to +139.4 m) is superseded, as
is the 256 m right-censoring: no observed 256 m fidelity exceeds 0.5 (tv
n=210, mean 0.279, max 0.419), and the 63 refits previously called censored
all lack a 256 m observation. The Q4 flip to tv > mod is likewise a
weight- and model-form-dependent point-estimate tendency, not a contradiction
of Q2's data.

## 5. Information function: contact shared, recruitment for mod/tv

All three sea-surface call types are **contact calls**: they elicit vocal
responses and maintain group contact. The 2026 meta-paper states explicitly that
all sea-surface calls are contact calls, with recruitment (approach) carried
only by modulated and two-voice calls (Thiebault et al. 2026 p.14; refs_digest
§1.3). McInnes et al. 2020 (Abstract) is the source of the three-type
classification and reports no significant relationship between call type and
behavioural mode, so call type is not a proxy for context (refs_digest §8.2).

Q3 playback data (`q1_playback_link.csv`, raw rates from Data02) agree:

| Stimulus | Trials | Approach | Any response | Vocal |
|---|---:|---:|---:|---:|
| control | 139 | 0 (0.0 %) | 18 (12.95 %) | 5 (3.60 %) |
| flat | 48 | 4 (8.33 %) | 29 (60.42 %) | 26 (54.17 %) |
| mod | 33 | 8 (24.24 %) | 21 (63.64 %) | 16 (48.48 %) |
| tv | 58 | 11 (18.97 %) | 40 (68.97 %) | 34 (58.62 %) |

All three call types raise vocal/any response far above the wave control;
approach is concentrated in mod/tv, while flat's approach rate is low. This is
the behavioural counterpart of the meta-paper's model-adjusted approach rates
(flat 1–3 %, mod 5–30 %, tv 7–10 %; p.11, refs_digest §1.3). The raw rates here
are descriptive and unadjusted for context/group size, so they are used only as
a directional Q1→Q3 link.

**Structural analogy is not functional equivalence.** The meta-paper notes that
flat is structurally similar to colony contact calls and mod/tv to agonistic
calls (p.4), but this is an analogy of acoustic structure, not of function: the
same paper concludes that all three sea-surface calls are contact calls
(p.14). This caveat is recorded in refs_digest §1.3 and §12 (row 9); do not
write "mod/tv are agonistic".

**Two-voice mechanism.** Aubin et al. 2000 (Abstract) describe the two-voice
syrinx producing a beat pattern that carries identity information and resists
sound degradation; suppressing one voice removes the response (refs_digest
§9.2). This is a **mechanism hypothesis** for the tv plateau/robustness seen
here. It must not be promoted to African-penguin evidence: Aubin's playback
species were Emperor/King penguins, and the paper itself reports that two-voice
structure is not obvious in 14 nesting penguin species, including African
penguins (refs_digest §9.3). The African-penguin evidence is the Q2 degradation
curve (meta p.13), not Aubin 2000.

## 6. Transmission robustness (summary)

- **flat** is the least robust on both F and E: no AM/FM structure, fastest
  spectral decay (F 0.632→0.178 between 64 and 256 m), lowest P, and E=0.5 at
  only 39.83 m. The meta-paper's independent degradation result — flat loses 50 %
  correlation at 64–128 m, whereas mod/tv do so at 128–256 m (p.13, refs_digest
  §1.4) — points the same way.
- **mod** holds fidelity best in the near field (U=0.845) but its shallow decay
  and faster P decline collapse E early (E=0.5 at 91.98 m).
- **tv** has the lowest fidelity plateau but the highest and most slowly
  declining P, and its plateau-then-cliff F keeps F≈0.68 at 128 m; it therefore
  has the largest E point radius (128.06 m at E=0.5).

Ordering for transmission robustness (E-based point estimates):
**tv > mod > flat**, with weight and model-form sensitivity (equal-weight
39.83/91.98/128.06 m; entropy 18.79/66.50/92.65 m). The Q4 v2 range is an
envelope, not a CI.

## 7. Key acoustic measures passed downstream (R7)

Recommended hand-off set: **`has_pulse`, `has_F02`, `Fpeak`, `F01`,
`duration`**. `PulseRate` is kept only as an internal mod-vs-tv variable.

| Measure | Evidence in this crosswalk / Q1 | Destination and role |
|---|---|---|
| `has_pulse` | flat 0/44 (0 %), mod 34/40 (85 %), tv 20/24 (83.3 %); the presence/absence flag, not its value, separates flat from mod/tv | **Q2**: primary structural predictor of degradation robustness; **Q3**: explains approach/recruitment |
| `has_F02` | tv 24/24 (100 %), flat/mod 0 %; structural, never imputed | **Q3**: tv-specific identity/complexity marker; **Q2**: structural covariate |
| `Fpeak` | medians 916 Hz (flat) vs 831 Hz (mod) / 829.5 Hz (tv); the only robust continuous contrast is flat vs mod (Q1 tests) | **Q2**: spectral-shape covariate; **Q3**: spectral covariate |
| `F01` | medians 298 / 287 / 274.5 Hz; overall KW FDR p=0.031, but pairwise FDR ≈0.062 for both tv contrasts (marginal) | **Q2/Q3**: continuous source-frequency covariate |
| `duration` | medians 0.367 / 0.394 / 0.383 s; not significant across types | **Q2/Q3**: temporal covariate / control |
| `PulseRate` (numeric) | mod median 28.358 Hz (n=34), tv 31.072 Hz (n=20); mod vs tv not significant (Q1 notes, p=0.278) | **Internal mod-vs-tv only**; not a three-class discriminator, not a main Q2/Q3 predictor |

Rationale: the structural flags carry the classification signal (Q1 loop:
continuous-only best 52.78 %, adding `has_F02`+`has_pulse` 94.44 %,
`q1_clf_bench_v2.csv`). The crosswalk shows the same structural split governs
propagation and response: `has_pulse` indexes the AM/FM structure that separates
flat's fast decay from mod/tv's slower decay, and `has_F02` is the tv-specific
complexity marker behind tv's distinct P and F shape. `PulseRate` adds no
three-group information and is therefore restricted to the mod/tv sub-analysis.

Note: `q1_key_measures.csv` currently lists `has_F02`, `PulseRate`, `Fpeak` as
kept. R7 refines that list to `has_F02`, `has_pulse`, `Fpeak`, plus `F01` and
`duration` as secondary covariates; `PulseRate` should be replaced by
`has_pulse` in the main models.

## 8. Caveats

1. **Meta-paper status.** Thiebault et al. 2026 is version 1, peer review
   awaiting (refs_digest §12 row 10). All literature numbers above are from
   that version.
2. **Q2 v2 uncertainty; old censoring withdrawn.** The earlier "tv
   right-censored at 256 m" statement is withdrawn: no observed 256 m fidelity
   exceeds 0.5 (tv n=210, mean 0.279, max 0.419), and the 63 refits previously
   called censored all lack a 256 m observation. Q2 v2 reports a same-estimator
   95 % CI (tv 131.68–131.86 m) plus k-profile (128.06–204.09 m) and
   model-form (131.76–173.05 m) ranges. The latter are sensitivity profiles,
   not CIs; mod vs tv remains a point-estimate tendency.
3. **Q3 context marginalisation.** P(d) uses `context = "all"`, a model without
   a Context term (marginalised over after/commuting/searching) at
   `Npenguins = 8`. Q4 uses the same column; this crosswalk is internally
   consistent but the P values are not context-specific. Q3's direct distance
   odds ratios are null (0.9969 any, 1.005 vocal, 0.9893 heads-up, 0.9881
   approach) and call types do not differ (mod vs flat OR 1.17, p=0.73; tv vs
   flat OR 1.52, p=0.33), so P(d) is a fitted response surface, not an
   established distance effect. Q2's behaviour-linked distances are withdrawn
   or model-dependent.
4. **Q2 parameters use the official type labels**, not Q1 classifier
   predictions: Q2 fits the degradation experiment's `flat/mod/tv` files
   directly. Classification error from Q1 is not propagated into F or E.
5. **F is a correlation composite, not a probability.** F is Q2's Fisher-z
   spectral-correlation fidelity on 0–1. E = F·P assumes the two are on a
   common 0–1 scale and conditionally independent given distance; it is an
   index, not a fitted probability of successful communication.
6. **P exists only on 7 distances** (4, 8, 16, 32, 64, 128, 256 m). Radii are
   interpolation within that range; no extrapolation is attempted. E=0.7 is
   unreachable for all types and E=0.6 for flat, so those cells are `not
   crossed`, not zero.
7. **q4_index.csv is rounded to 4 decimals.** The P < 1e-6 criterion is met
   against `q3_presp.csv` exactly; against `q4_index.csv` the best possible
   agreement is 5e-5, and the check is 21/21 exact at 4 dp.
8. **Q2 v2 mod/tv ordering.** See §4: the point-estimate mod > tv ordering
   is a tendency, not resolved. The same-estimator CIs are narrow, but the
   k-profile and model-form ranges overlap and the tv steepness is not
   identified; the old replicate bootstrap and 256 m censoring are
   superseded. The Q4 E ordering is also weight- and model-form-dependent,
   and its range is an envelope, not a CI.
9. **Sample mismatch.** Q1 descriptors use Data01 (108 recorded calls:
   44/40/24). Q2 and Q3 use the playback/degradation experiments, whose
   stimulus counts differ (Data02 call trials: 48/33/58). The crosswalk maps
   types, not individual calls.
10. **Figure palette.** The mandated colours `#1f77b4 / #ff7f0e / #2ca02c` are
    not CVD-separable (orange vs green, protan ΔE ≈ 0.7), so the figure also
    encodes identity by marker shape (circle/square/triangle), line style
    (solid/dashed/dash-dot) and the legend.

## 9. Reproduction

```bash
"C:/ProgramData/Anaconda3/python.exe" -I ex1_work/crosswalk/scripts/build_crosswalk.py
"C:/ProgramData/Anaconda3/python.exe" -I ex1_work/crosswalk/scripts/make_figure.py
```

`build_crosswalk.py` writes all CSVs and prints the validation table;
`make_figure.py` reads `q1_curves.csv` and writes
`figures/F_crosswalk.pdf` (DejaVu Sans, PDF fonttype 42).
