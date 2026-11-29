# Revision note: Q2 v2 / Q4 v2 correction (2026-11-30)

This folder was built against the earlier Q2/Q4 outputs. The downstream packages
have since been revised; this note records which statements are superseded. The
numeric CSVs in this folder are **not rewritten**.

## 1. Withdrawn: "two-voice right-censored at 256 m"

The earlier claim that the two-voice $F=0.5$ endpoint is right-censored at
256 m (63 of 290 replicate curves never reaching 0.5) is withdrawn.

- Observed 256 m composite fidelity, from
  `q2_work/model_v2/q2_distance_table_v2.csv`: flat $n=290$, mean 0.176,
  max 0.317; modulated $n=300$, mean 0.251, max 0.386; two-voice $n=210$,
  mean 0.279, max 0.419. No observed value exceeds 0.5.
- The 63 refits previously called "censored" all lack a 256 m observation;
  they are extrapolations, not statistical censoring.
- Q2 v2 therefore treats every point estimate as observed at 256 m.

## 2. Q2 v2 point estimates and uncertainty

| Call | $F=0.5$ point (m) | Same-estimator 95% CI | $k$-profile range | Model-form range |
|---|---:|---:|---:|---:|
| flat | 92.46 | 90.52--94.50 | 84.68--106.81 | 89.41--92.45 |
| mod | 144.65 | 140.39--149.17 | 128.04--180.08 | 144.65--158.34 |
| tv | 131.77 | 131.68--131.86 | 128.06--204.09 | 131.76--173.05 |

The $k$-profile and model-form ranges are sensitivity profiles, not confidence
intervals. The narrow two-voice CI is the sampling uncertainty of the mean
curve; its steepness is not identified. The point ordering mod > tv is a
tendency, not a resolved result. The old replicate-bootstrap statement
(median tv$-$mod $+26.42$ m, $P(\mathrm{tv}>\mathrm{mod})=0.735$, interval
$-77.8$ to $+139.4$ m) is superseded and must not be quoted as current.

## 3. Q4 v2 effectiveness radii

Q4 v2 uses the equal-weight Fisher-$z$ composite and continuous solves on
5--200 m with the Q3 v2 response surface.

- $E=0.5$ point radii: flat **39.83 m**, mod **91.98 m**, tv **128.06 m**.
- Joint F/P upper envelope: **73.63/140.07/175.23 m**.
- The joint lower envelope never reaches 0.5, so `radius_low` is undefined,
  not zero. The range is an outer envelope, not a confidence interval.
- Weight sensitivity at $E=0.5$: equal 39.83/91.98/128.06 m; Q1-information
  47.09/100.39/128.91 m; entropy 18.79/66.50/92.65 m.
- At 20% correlation decay all point radii are below 0.5 (mod misses by
  0.00107); P-upper radii 36.50/82.08/126.77 m; joint F/P upper
  42.41/127.80/127.92 m. "All not crossed" is not uncertainty-robust.

Sources: `q4_work/analysis/q4_radius_v2.csv`, `q4_sensitivity.csv`,
`q4_scen_e_v2.csv`.

## 4. Status of the CSVs in this folder

| File | Status |
|---|---|
| `q1_curves.csv` | Unchanged; F and P point estimates rest on the unchanged Q2 fit. |
| `q1_crosswalk.csv` | Unchanged; F/P/E values rest on the unchanged Q2 point estimates. |
| `q1_radius.csv` | Unchanged; PCHIP reconstruction against the earlier `q4_radius.csv` (39.70/89.12/128.84 m). R6 now uses Q4 v2 values in §3. |
| `q1_ranking.csv` | Unchanged; retains the earlier Q4 radius values and the same rank flip. |
| `q1_crossings.csv` | Unchanged; the E-curve crossing at 27.76 m is from the Q1 reconstruction. |
| `validation.csv` | Unchanged; it validates F/P/E against `q4_index.csv` and radii against the earlier `q4_radius.csv`. It does not validate Q4 v2 radii. |

The F, P and E values in these CSVs remain valid because the Q2 point estimates
did not change. The radius differences (39.83 vs 39.70, 91.98 vs 89.12,
128.06 vs 128.84 m) come from Q4 v2's estimator and grid, not from changed Q2
point estimates.

## 5. Behaviour layer

Q2 v2 withdraws all vocal behaviour-linked distances; the heads-up/approach
projections are relabelled model-dependent. Q3's direct distance odds ratios
are null (any 0.997, vocal 1.005, heads-up 0.989, approach 0.988) and call
types do not differ (mod vs flat OR 1.17, $p=0.73$; tv vs flat OR 1.52,
$p=0.33$). The raw playback counts in `q1_playback_link.csv` remain descriptive
directional evidence only.
