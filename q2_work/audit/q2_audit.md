# Q2 Audit — 2026 APMCM Problem C, Problem 2

Sub-agent: **Q2-A** (independent reproduction and audit)
Date: 2026-11-29
Repo root: `C:\Users\admin\Desktop\亚太杯\math`
Scope: the committed Q2 analysis in `q2 yazeli/` — `q2_model_compare.py`,
`q2_complete_analysis.py`, and `q2 yazeli/q2_analysis/` (20 CSVs, README, notes,
6 figures).

**Bottom line.** The model is numerically reproducible in substance: the
selected model (`logistic4` for all three call types), the flat/mod parameters,
the point distances and every qualitative conclusion reproduce. It is **not
bit-reproducible**: the tv parameters sit on a flat likelihood ridge, and the
uncertainty tables move by up to 2.35 m between runs. More importantly, the
audit found three substantive problems that are independent of reproducibility:
(i) the two-voice `>=256 m` upper bounds are an artifact of **missing 256 m
data**, not of observed high fidelity; (ii) the reported 95% intervals come
from a *different estimator* than the reported point estimates (for tv 0.5 the
point sits at the 13.8th percentile of the refit distribution); (iii) the tv
steepness is unidentifiable and the 5-decimal `k` is not a reproducible
quantity.

---

## 1. Reproduction verdict

Full per-file evidence is in `q2_work/audit/q2_repro_diff.md`.

| | Result |
|---|---|
| `q2_model_compare.py` (copy, `DATA_DIR` fixed) | **exit 0**, 4m01s, 11 CSVs + notes |
| `q2_complete_analysis.py` without reportlab | **exit 1**, `ModuleNotFoundError: No module named 'reportlab'` at line 9 |
| `q2_complete_analysis.py` with reportlab stub | **exit 0**, 20 CSVs + README + notes + 6 stub PDFs |
| `q2_complete_analysis.py` with reportlab 5.1.2 | **exit 0**, 1m39s, 20 CSVs + README + notes + 6 real PDFs |

- Runs 3 and 4 gave **bit-identical CSVs, README.md and notes** (all 22 files
  compared with `cmp`); only the PDFs differ. The retry with the real
  reportlab is the source of every output cited here.
- 7/20 CSVs are **exact**; 8 reproduce with ≤0.04 m / ≤1e-6 drift; 5 differ at
  the interval or rank level. No file has missing/extra rows or changed
  columns.
- Root cause of every non-exact result: the tv (d50, k) ridge. Four competent
  fits give SSE in [7.185609783113e-3, 7.185609785226e-3] with
  (d50, k) = (131.336, 0.4403), (131.311, 0.4436), (132.459, 0.3294),
  (132.53, 0.324): **ΔSSE ≤ 2.1e-12 for a 25% change in k**.
- One AICc rank flips because `logistic3_upper1` and `logistic3_anchor` are the
  same model (identical AICc to 6 dp) and are ordered by floating-point noise.

**Verdict: reproduces in substance, not bit-exact.** The committed values in
`q2_bootstrap_distances.csv`, `q2_distance_table.csv`, `q2_ranking.csv`,
`q2_model_comparison.csv`, `q2_model_global_summary.csv` and the tv row of
`q2_selected_parameters.csv` cannot be regenerated exactly on this environment.

---

## 2. Data-integrity audit

Independent of the authors' code (`q2_work/audit/independent_audit.py`).

### 2.1 Inventory

All nine files: **300 rows × 7 columns**, float64, columns
`4m, 8m, 16m, 32m, 64m, 128m, 256m`. Per-file ranges:

| File | min | max | NaN | NaN per distance |
|---|---:|---:|---:|---|
| Data03 flat spectrogram | 0.051 | 0.989 | 140 | 0,0,0,10,50,70,10 |
| Data04 mod spectrogram | 0.126 | 0.973 | 70 | 0,0,0,0,0,70,0 |
| Data05 tv spectrogram | 0.215 | 0.954 | 240 | 0,0,0,30,10,110,90 |
| Data06 flat amplitude | 0.059 | 0.995 | 140 | 0,0,0,10,50,70,10 |
| Data07 mod amplitude | 0.137 | 0.982 | 70 | 0,0,0,0,0,70,0 |
| Data08 tv amplitude | 0.248 | 0.957 | 240 | 0,0,0,30,10,110,90 |
| Data09 flat envelope | 0.090 | 0.946 | 140 | 0,0,0,10,50,70,10 |
| Data10 mod envelope | 0.099 | 0.908 | 70 | 0,0,0,0,0,70,0 |
| Data11 tv envelope | 0.083 | 0.855 | 240 | 0,0,0,30,10,110,90 |

- **No value outside [0.051, 0.995]**, no negatives, **no exact 1.0**, no exact
  −1.0, no all-NaN row or column, **no duplicate full row** in any file.
  Consequently no Fisher-z is infinite; `arctanh` is bounded by the authors'
  clip at 7.2543 (`q2_model_compare.py:478`).
- Valid composite rows per call type: flat **1960**, mod **2030**, tv **1860**
  (total 5850). `q2_composite.csv` has 6300 rows because it retains the 450
  all-missing row-distance cells.
- Composite fidelity range: **0.0835–0.9856** (mean 0.6850); no value is 0, 1
  or negative, so no composite is on a Fisher-z boundary.

### 2.2 Missing counts and the README table

The per-representation missing counts are **identical in the three families at
every distance** (mask equality checked row by row; `rows_differing = 0` in all
21 call×distance cells). Per family:

- flat: 10, 50, 70, 10 missing at 32, 64, 128, 256 m;
- mod: 70 missing at 128 m only;
- tv: 30, 10, 110, 90 missing at 32, 64, 128, 256 m.

The README table (`q2 yazeli/q2_analysis/README.md:41-45`) lists
**flat 30/150/210/30, mod 210, tv 90/30/330/270**, which are exactly the sums
over the three representations (3× the per-family counts). The numbers are
correct as long-table counts, **but `README.md:37-39` says they are "missing
observations within each call type at each distance and per acoustic
representation"**. That caption is wrong: 330 missing out of 300 rows is
impossible for one representation, and 330 = 3×110. This is a factual error in
the data-audit section (major M4).

The value 330 also proves the table is a 3-family sum.

### 2.3 Are the rows independent? What is the 300-row unit?

**There is no replicate / recording identifier anywhere in the nine CSVs.**
The row unit therefore cannot be identified from the supplied data. What can
be measured:

- **Serial dependence across row order is strong.** Across all 63 file-column
  series, lag-1 autocorrelation is **mean 0.617, median 0.651** (90% of series
  > 0.2). The mean ACF is 0.617 (lag 1), 0.567 (2), 0.487 (3), 0.417 (4),
  0.405 (5), 0.595 (10), 0.240 (15), 0.519 (20), 0.466 (30): slow decay with
  local maxima at multiples of 10, i.e. a weak 10-periodic block structure on
  top of a smooth trend.
- **The three family files are row-aligned.** Same-row-index correlations
  between spectrogram and amplitude are 0.56–0.99 at most distances (e.g.
  mod 16 m 0.992), which would be impossible if the row order were arbitrary.
  So pairing by row index in `build_composite` is legitimate.
- At 256 m the envelope becomes nearly independent of the other families:
  spectrogram-envelope r = −0.028 (flat), −0.222 (mod), −0.081 (tv);
  amplitude-envelope −0.294 (mod). This is why the envelope-only sensitivity
  moves the distances so much (see G7).

**The "bootstrap" does not resample.** `bootstrap_selected()`
(`q2_model_compare.py:666-714`) loops over `rep_id in range(300)` and fits the
existing row; there is **no resampling of rows, of distances, or of blocks**.
The only use of a seed is the random starting points for the optimiser
(`:691`). The procedure is a replicate-level refit, not a bootstrap. The
README's phrase "300 replicate-level curve refits" (`:133-134`) is accurate;
the function name and the `n_bootstrap_fits` column are not.

**Implication.** The 300 rows are not exchangeable and `n_eff << 300`.
Every interval computed from 300 refits (`q2_model_compare.py:666-752`) and
the observation-level AICc with n_obs = 1860–2030
(`q2_model_compare.py:581-589`) treat them as independent draws. The README
limitations (`:349-368`) acknowledge the correlation, but the reported numbers
do not reflect it.

---

## 3. Code / statistical issues, ranked

Severity: **blocker** = a reported number or claim is wrong or unsupported as
stated; **major** = materially weakens an inference; **minor** = presentation.

### 3.1 Blockers

#### B1. The two-voice `>=256 m` upper bounds are an artifact of missing 256 m data

**Evidence.**

- `q2_distance_table.csv` rows tv 0.5/0.6/0.7 have `ci_high = 256.0`,
  `n_upper_censored = 63/63/54`, `ci_high_censored = True`. The README
  (`:144-146`) renders these as "130.1 to >=256", "127.5 to >=256",
  "69.6 to >=256".
- The raw tv 256 m fidelity has **210 observed values, range 0.191–0.419,
  mean 0.279**. **No replicate ever exceeds 0.5 at 256 m.**
- Mapping the authors' own censored refit rows back to the composite table:
  **63/63 at τ=0.5, 63/63 at τ=0.6, 54/54 at τ=0.7 are replicates with a
  missing 256 m observation. Zero have an observed 256 m value.**
  Across all tv refit rows, 180 have `distance_m == 256.0` and **none** has an
  observed 256 m value.
- An independent re-fit of all 290 analysable tv replicates finds 73/290
  curves ≥ 0.5 at 256 m; **all 73 are replicates missing the 256 m point**.
- The fit-quality filter is inert: `rmse < 0.20` (`q2_model_compare.py:699`),
  while the largest accepted refit RMSE is **0.108** (flat), 0.107 (mod),
  0.097 (tv). A 4-parameter logistic can therefore extrapolate above 0.5 at
  256 m with the last observation absent.

**Consequence.** The "≥256 m" interval upper bounds are not evidence that
two-voice fidelity remains above threshold at 256 m. They are an
extrapolation of an under-constrained 4-parameter curve beyond the data.
The README sentence "some fitted repeat curves remain above the threshold at
256 m" is literally true but materially misleading: none of those curves has a
256 m observation, and the observed 256 m fidelity is 0.279 ± 0.043.

**Fix.** (a) Do not treat a 256 m extrapolation as right-censoring. Either
report the interval conditional on having a 256 m observation, or censoring-
aware fit only to replicates with 256 m data. (b) Add a state
`extrapolated_no_256m_obs`. (c) Rewrite the sentence.

#### B2. The 95% intervals are not intervals around the reported point estimates

**Evidence.** The point estimate is a **weighted least-squares fit to the seven
distance means** (`q2_model_compare.py:521-650`, weights = valid counts,
`:540-541`). The interval is the 2.5/97.5 percentile of **unweighted 4-parameter
fits to each of the 300 replicate rows** (`:666-714`, `:731-742`). These are
different estimators. From the committed refit table:

| Call | τ | Point (m) | Refit median (m) | Refit mean (m) | Fraction of refits below point | n_upper_censored (256 m) | Left-unreachable (d = NaN) |
|---|---:|---:|---:|---:|---:|---:|---:|
| flat | 0.5 | 92.455 | 92.54 | 88.49 | 0.496 | 0 | 0 |
| flat | 0.6 | 70.900 | 72.94 | 71.85 | 0.464 | 0 | 0 |
| flat | 0.7 | 48.875 | 54.67 | 53.65 | 0.364 | 0 | 8 |
| mod | 0.5 | 144.645 | 133.73 | 148.09 | 0.610 | 0 | 0 |
| mod | 0.6 | 121.025 | 127.07 | 130.23 | 0.393 | 0 | 0 |
| mod | 0.7 | 93.585 | 109.66 | 109.66 | 0.407 | 0 | 0 |
| **tv** | **0.5** | **131.765** | **174.13** | **182.14** | **0.138** | **63** | **0** |
| **tv** | **0.6** | **129.855** | **149.36** | **171.57** | **0.166** | **63** | **0** |
| tv | 0.7 | 127.165 | 127.53 | 150.68 | 0.454 | 54 | 21 |

For tv 0.5 the reported point is at the **13.8th percentile** of the
distribution used to build its "95% interval"; for tv 0.6, the 16.6th.
The README §5 table presents the pair as one inference.

**Consequence.** A reader will read "131.8 m [130.1, ≥256]" as an estimate with
uncertainty, but the refit distribution has median 174 m. The point and the
interval answer different questions.

**Fix.** Report the point estimate and the interval from the same estimator
(e.g., median of the refit distribution with its percentile interval), or
report both explicitly and label them ("distance-mean fit" vs "replicate-refit
spread"). Do not call the latter a confidence interval for the former.

#### B3. The tv steepness is unidentifiable; the 5-decimal `k` is not a reproducible quantity

**Evidence.**

- Committed: `k = 0.44027607729166646`, `d50 = 131.33601966197523`
  (`q2_selected_parameters.csv`, tv row).
- Rerun: `k = 0.44364340035707156`, `d50 = 131.31069681911316`, SSE
  +2.6e-15.
- Independent scipy fit (400 starts): `k = 0.32936263`, `d50 = 132.459430`,
  SSE +2.1e-12 (higher by 3e-10 relative).
- Profile likelihood: `k in [0.006119, 2.0]`; the upper grid boundary is hit
  (`q2_profile_k.csv`; `q2_complete_analysis.py:484` uses
  `linspace(log 0.005, log 2.0, 90)`). A high-effort independent check confirms
  the boundary touch: at k=2.0 the mod SSE is 7.0712e-3 (criterion 2.3758e-2)
  and the tv SSE is 7.1856e-3 (criterion 3.1444e-2), both inside the 95%
  profile set.
- Profile-implied effective-distance ranges (same 95% criterion): tv 0.5
  129.1–195.9 m, tv 0.6 128.5–164.5 m, **tv 0.7 70.7–141.5 m**;
  mod 0.5 128.2–167.1 m, mod 0.7 80.0–127.4 m; flat 0.5 86.4–108.0 m.

**Consequence.** The tv `k` has no meaningful 5-decimal value, and the tv 0.7
distance is ridge-dependent over a ~70 m span. The README already lists
"the steep two-voice curve is partly an identifiability problem"
(`:367-368`), but the parameter table (`:112-116`) and the distance table
(`:136-146`) present point values without any ridge range.

**Fix.** Report `k` to at most 2 significant figures with the profile interval,
add the profile-implied distance range to the distance table, and state that
the tv 0.5–0.7 estimates are conditional on the 4-parameter form.

### 3.2 Major issues

#### M1. The "model-form uncertainty" band omits the AICc-preferred anchored model

`q2_complete_analysis.py:346-368` builds the band from only
`logistic4, hill4, weibull4` (all 4-parameter, free upper asymptote). The
authors' own model set contains `logistic3_anchor` / `logistic3_upper1`
(3-parameter, upper asymptote 1, equivalent fits to 1e-10; AICc identical to
6 dp). From `q2_all_model_distances.csv`:

| Call | τ | selected logistic4 | reported band (README :244-254) | 3-param anchored model |
|---|---:|---:|---|---:|
| mod | 0.5 | 144.645 | 144.6–147.2 | **158.335** |
| mod | 0.7 | 93.585 | 92.8–93.6 | **81.960** |
| tv | 0.5 | 131.765 | 131.8–138.7 | **173.050** |
| tv | 0.7 | 127.165 | 125.8–127.2 | **72.065** |

The omitted model is not a straw man: AICc prefers it to logistic4 by
**+14.0 (flat), +12.5 (mod), +6.9 (tv)** (ΔAICc, 4-param minus 3-param), it is
ranked 1st–4th within each call type (best for mod), and it is the
physically motivated F(1)=1 variant (M8). The band therefore understates
model-form uncertainty by up to **55 m** for tv 0.7 and **41 m** for tv 0.5.

#### M2. The stated "primary" AICc contradicts the actual model selection

- README `:118-119`: "`Distance-mean AICc` is the primary small-sample
  model-selection diagnostic."
- In fact logistic4 ranks **10th (flat), 9th (mod), 8th (tv)** of 17 by
  distance-mean AICc (`q2_model_comparison.csv`, `aicc_rank_within_type`).
- The best-AICc model per call type is different for every call type:
  flat `exp2` (−42.356), mod `logistic3_upper1` (−34.654), tv `exp2`
  (−29.928), vs logistic4 (−27.374, −22.133, −20.171).
- The actual selection (`q2_model_compare.py:827-845`) requires
  `min_r2 >= 0.94` and `max_loo_rmse <= 0.10`, then picks the model within
  0.005 of the best mean LOO by the **observation-level AICc**. Only
  4-parameter forms pass `min_r2 >= 0.94` (logistic3_upper1 has min_r2 = 0.885).
  Among 4-parameter forms, logistic4 beats weibull4 by **0.006** on
  distance-mean AICc and by **22.7** on the observation-level AICc that is
  actually used as the tie-break.
- The AICc itself uses **n = 7** distance means, with k up to 4, leaving only
  2 residual degrees of freedom. The formula is the standard Gaussian AICc and
  is arithmetically correct (verified to 1e-13, section 4.5), but at n=7 its
  penalty is 28 for k=4 versus 14 for k=3 — a 14-point handicap that dominates
  the likelihood term.
- The deciding statistic, `sum_observation_aicc`, uses
  n_obs = 1960/2030/1860 **correlated rows** as if independent
  (`q2_model_compare.py:581-589`). The README itself says this is not a valid
  independent-likelihood AIC (`:118-124`), yet it is the tie-breaker.

**Consequence.** "Seventeen models were compared and logistic4 was selected" is
technically true but the selection is: "restrict to 4-parameter forms via an
R² screen, then take the marginally best of four near-equivalent forms using an
invalid replicate-level AICc." The 33-point AICc advantage of logistic3_upper1
in the README table (`:98`) is never explained to the reader.

#### M3. The "complete-case" sensitivity is a numerical no-op

The missing masks are identical across the three families at every distance
(section 2.2). Therefore `complete_fisher` (`q2_complete_analysis.py:125-134`,
`:173-175`) equals `equal_fisher` on every one of the 5850 rows:
max |mean difference| = **0.0**, and `n_complete == n_equal` at all 21
call×distance cells. `q2_composite_weighted.csv` has **zero** NaN in
`complete_fisher`.

**Consequence.** The "complete-case vs full-data" sensitivity (Q2-G5) does not
test missingness at all; it is the primary analysis relabelled. The real
missing-data issue — whole replicate rows absent at 32–256 m, 90/300 tv rows
missing at 256 m — is never varied.

#### M4. The README missing table is a 3-family sum captioned as per-representation

See section 2.2. 330 missing > 300 rows proves it. The table numbers are right
for the long table; the caption (`README.md:37-39`) is wrong.

#### M5. `right_censored` conflates three different states

`threshold_distance()` returns `(nan, True)` when the curve starts below the
threshold at 4 m (`q2_model_compare.py:657-659`) — a **left**-boundary failure —
and `(256.0, True)` when the curve is still above at 256 m (`:662`), a genuine
right-censoring. Both are written to a column named `right_censored`.

Concrete instances:

- `q2_distance_table.csv`: `right_censored` is **False for all 9 rows**;
  `ci_high_censored` is True for 3 tv rows. The two flags are not the same
  thing, and the main table never uses `right_censored`.
- `q2_bootstrap_distances.csv`: at flat 0.7 there are **8** rows with
  `distance_m = NaN` and `right_censored = True`; at tv 0.7 there are **21**.
  These are "threshold not reached at 4 m", not right-censored. They are
  excluded from `n_bootstrap_fits`, which is why flat 0.7 has 272 instead of
  the 280 accepted fits, and tv 0.7 has 269 instead of 290.
- `q2_sensitivity_distances.csv`: 4 `envelope_only` rows (`flat 0.7`,
  `mod 0.7`, `tv 0.6`, `tv 0.7`) have NaN distance and `right_censored = True`;
  the README renders them "<4".
- `q2_behavior_threshold_distances.csv`: tv/vocal has
  `status = not_estimable_near_noise_floor` **and** `right_censored = True`.

**Consequence.** The flag cannot be used to reconstruct what happened, and the
"Fit count" column in README §5 (`:136-146`) is the count of non-NaN distances,
not the number of accepted fits.

**Fix.** A single `status` field with values `estimated`, `right_censored_256`,
`below_threshold_at_4m`, `not_estimable_rule`.

#### M6. tv at 0.30 is declared "not estimable" by an arbitrary 5% rule

`q2_complete_analysis.py:322-330` sets the distance to NaN whenever
`(threshold - L)/(U - L) < 0.05`. For tv, (0.30 − 0.27923)/(0.76720 − 0.27923)
= **0.04256 < 0.05**, so the row is suppressed. But the selected logistic does
cross 0.30 at **138.41 m** (committed parameters; 141.91 m with the
independent parameters). The model is unimodal and monotone, so the crossing is
well defined within 4–256 m.

**Consequence.** A computable quantity is reported as "Not estimable". The 5%
cutoff is a modelling choice, not a property of the data, and it is not
justified anywhere.

#### M7. Row independence / effective sample size

See section 2.3. Lag-1 = 0.617, ACF 0.24 at lag 15, 10-periodic peaks, no ID
column. Observation-level AICc with n_obs 1860–2030 and percentile intervals
over 300 correlated refits both overstate precision. The README acknowledges
the correlation (`:349-368`) but no reported number is adjusted for it.

#### M8. The selected model violates the known 1 m boundary condition

Each input is a correlation against a **1 m reference** ("correlation1m" in
every filename). If that reference is the same signal at 1 m, then F(1) = 1
identically. The selected logistic predicts:

| Call | F(1 m) | U |
|---|---:|---:|
| flat | 0.865807 | 1.000000 |
| mod | 0.830935 | 0.845033 |
| tv | 0.767204 | 0.767204 |

The authors' own anchored variants (`logistic3_anchor`,
`q2_model_compare.py:77-82` with `distance50 = 1 + exp(z)`) impose F(1)=1
exactly, and are AICc-equivalent to / better than the selected model. They give
materially different distances (M1). The paper should either justify dropping
the 1 m anchor or report the anchored results as a primary sensitivity.

#### M9. The behaviour thresholds 0.30/0.44/0.69 have no traceable source

They are hard-coded at `q2_complete_analysis.py:309-313`
(`("vocal", 0.30), ("head_up", 0.44), ("approach", 0.69)`) and
`:1095` (figure labels). The only justification is the generated README
sentence at `q2_complete_analysis.py:1575-1577` / `README.md:150-153`:
"behavior-derived thresholds shown on the video pages". **No file in this
repository derives them.** The Q3 derived tables were checked: `q3_rate.csv`
response rates are 0.547 (vocal), 0.396 (head-up), 0.165 (approach);
`q3_presp.csv` has no values at 0.30/0.44/0.69 (nearest p_resp to 0.30 is
0.417). There is no exact match anywhere in the Q3 outputs.

**Consequence.** The values are untraceable prose, not a reproducible
calibration. They should be labelled as an external/assumed scenario, with the
source of "video pages" cited or the numbers removed.

### 3.3 Minor issues

| # | Issue | Evidence |
|---|---|---|
| m1 | Two duplicate models inflate the "17 variants": `logistic3_upper1` ≡ `logistic3_anchor` (identical AICc to 6 dp, identical distances to 5 dp, ranks 2/3 swap between runs); `exp2` and `exp3_floor` give identical distances (92.97/64.38/40.21 for flat). | `q2_model_comparison.csv`, `q2_all_model_distances.csv` |
| m2 | `monotonic_violation = 0.0` and `boundary_ok = True` for **all 17 models**, because every model form is monotone by construction and `unpack_limits` keeps predictions in [0,1]. "Boundary behavior" is therefore not screened; meanwhile flat `U = 0.9999999999956` is pinned at the upper bound. | `q2_model_compare.py:44-51`, `:616-621`; `q2_model_global_summary.csv` |
| m3 | The tv lower asymptote equals the single 256 m mean to 11 decimal places (L = 0.2792297188113486 vs mean 0.27922971881098374; Δ = 3.6e-13), so the "noise floor" is the last observation, not an independently estimated plateau. | `q2_selected_parameters.csv`, `q2_distance_summary.csv` |
| m4 | README "Distance-mean AICc" values are **sums over the three call types** (e.g. −27.374 −22.133 −20.171 = −69.678), not AICc for one model nor a mean. | `q2_model_global_summary.csv` column `sum_aicc`; `README.md:92-101` |
| m5 | Systematic near-field misfit: the monotone logistic cannot represent the non-monotone 8 m bump. Max residuals 0.0376 (flat), 0.0511 (mod, 8 m), 0.0561 (tv, 8 m); in-sample RMSE 0.0186/0.0274/0.0304. | independent recomputation, section 4.3 |
| m6 | `q2_composite_weighted.csv` has 5850 rows vs 6300 in `q2_composite.csv`: `pivot_table` drops the 450 all-missing row-distance cells before the left merge. | `q2_complete_analysis.py:80-102` |
| m7 | The clip `[1e-6, 1-1e-6]` (`q2_model_compare.py:478`) maps any **negative** r to z ≈ 0 rather than −|z|. Inert here (no negative values), but silently wrong if the data change. | raw-data audit |
| m8 | Committed files are LF; regenerated files are CRLF. PDFs are not byte-identical (reportlab timestamp; tv curve). Sizes within 0.4%. | `cmp`, `diff --strip-trailing-cr` |

---

## 4. Independent recomputation

All numbers below are from `q2_work/audit/independent_audit.py` and
`independent_profile.py`, using scipy `least_squares`/`brentq` and a separate
composite implementation; the authors' code is not imported.

### 4.1 Composite and distance means

- Independent `F = tanh(mean_j arctanh(r_j))` vs `q2_composite.csv`:
  **max |Δ| = 1.11e-16** over 6300 rows; identical `n_family` and NaN pattern.
- Independent distance means/SDs vs `q2_distance_summary.csv`:
  **max |Δmean| = 5.6e-17**, max |Δsd| = 9.0e-17, zero n mismatches.

### 4.2 Selected logistic parameters (weighted LS on the seven distance means)

Weights = number of valid replicates per distance, as in
`q2_model_compare.py:540-541`.

| Call | L (indep.) | L (committed) | U (indep.) | U (committed) | d50 (indep.) | d50 (committed) | k (indep.) | k (committed) | SSE (indep.) | SSE (committed) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| flat | 0.16385139 | 0.16385139 | 1.00000000 | 1.00000000 | 74.759173 | 74.759174 | 0.02243231 | 0.02243231 | 2.568087921620e-3 | 2.568087921633e-3 |
| mod | 0.23002173 | 0.23002128 | 0.84503280 | 0.84503323 | 135.835564 | 135.835625 | 0.02782973 | 0.02782957 | 5.428983838814e-3 | 5.428983838910e-3 |
| tv | 0.27922972 | 0.27922972 | 0.76720417 | 0.76720417 | **132.459430** | **131.336020** | **0.32936263** | **0.44027608** | 7.185609785226e-3 | 7.185609783113e-3 |

flat and mod reproduce to ≤5e-7 (worst is mod L, 4.6e-7). tv differs by
**+1.123 m in d50 (+0.86%)** and **−0.111 in k (−25%)** with a **+2.1e-12**
SSE penalty (3e-10 relative). The flat 4-parameter fit is numerically identical
to the 3-parameter U=1 fit (SSE difference **−2.2e-18**), confirming that the
fourth parameter is unidentified for flat.

### 4.3 Bootstrap-free sanity checks

Predicted F(d) from the independent parameters vs the observed distance means:

| Call | d | F(d) indep. | F(d) committed curve | Observed mean | Residual (indep.) |
|---|---:|---:|---:|---:|---:|
| flat | 64 | 0.632134 | 0.632134 | 0.625418 | +0.0067 |
| flat | 128 | 0.358246 | 0.358246 | 0.363931 | −0.0057 |
| flat | 256 | 0.177951 | 0.177951 | 0.176337 | +0.0016 |
| mod | 64 | 0.771668 | 0.771667 | 0.791225 | −0.0196 |
| mod | 128 | 0.570923 | 0.570923 | 0.568125 | +0.0028 |
| mod | 256 | 0.250986 | 0.250986 | 0.251254 | −0.0003 |
| tv | 64 | 0.767204 | 0.767204 | 0.779516 | −0.0123 |
| tv | 128 | 0.675890 | 0.675890 | 0.675890 | 5.6e-16 |
| tv | 256 | 0.279230 | 0.279230 | 0.279230 | 0.0 |

In-sample unweighted RMSE over the seven means: **0.018582 (flat), 0.027386
(mod), 0.030353 (tv)**; maximum absolute residual 0.0376/0.0511/0.0561 (all at
8 m for mod and tv). The model fits the 128 m and 256 m points essentially
exactly for tv (residual < 1e-9), demonstrating that those two points dominate
the fit.

### 4.4 Effective distances (brentq on the monotone curve; no grid)

| Call | τ | Independent (m) | From committed params | Committed table (m) | Δ (indep. − table) |
|---|---:|---:|---:|---:|---:|
| flat | 0.5 | 92.4593 | 92.4593 | 92.455 | +0.0043 |
| flat | 0.6 | 70.9023 | 70.9023 | 70.900 | +0.0023 |
| flat | 0.7 | 48.8756 | 48.8756 | 48.875 | +0.0006 |
| mod | 0.5 | 144.6498 | 144.6499 | 144.645 | +0.0048 |
| mod | 0.6 | 121.0294 | 121.0294 | 121.025 | +0.0044 |
| mod | 0.7 | 93.5884 | 93.5883 | 93.585 | +0.0034 |
| tv | 0.5 | **133.0390** | 131.7696 | 131.765 | **+1.2740** |
| tv | 0.6 | **130.4813** | 129.8562 | 129.855 | **+0.6263** |
| tv | 0.7 | 126.8900 | 127.1697 | 127.165 | −0.2750 |

The flat/mod differences (≤0.005 m) are exactly the authors' 0.005 m
`threshold_distance` grid (`q2_model_compare.py:654`). The tv differences are
the ridge (B3).

### 4.5 Additional independent checks

| Check | Result |
|---|---|
| Weight schemes | CRITIC 0.296634/0.270224/0.433141 and entropy 0.294869/0.267045/0.438086 reproduce exactly from the long table; all schemes sum to 1.0. Fit weights are normalized to mean 1 (`q2_model_compare.py:298`), and the information weights are renormalized over the available families per row (`q2_complete_analysis.py:162-169`). |
| Transition evidence | Recomputes exactly (e.g. tv 128 m mean 0.653853, SD 0.151034, n=570). Note n is the count of correlation values pooled over the 3 families, i.e. 3× the number of replicates. |
| Model-form uncertainty | Recomputes exactly from `q2_all_model_distances.csv` for the 3 selected forms. |
| Behaviour distances | flat/mod within 0.004 m of the committed table; tv head-up 132.95 vs 134.62 with the independent params; tv approach 127.54 vs 127.38; tv vocal: 138.41 m (committed params) or 141.91 m (independent params), both suppressed by the 5% rule. |
| Profile k | The authors' `>=2.0` boundary claim is confirmed by a high-effort independent profile: at k=2.0, mod SSE 7.0712e-3 < 2.3758e-2 and tv SSE 7.1856e-3 < 3.1444e-2. My first coarse pass wrongly returned 0.59 for mod because of insufficient multi-starts; the corrected check agrees with the authors. |
| Complete-case | Identical to equal-weight; max mean difference 0.0; n unchanged (M3). |
| LOO/AICc arithmetic | `n ln(SSE/n) + 2k + 2k(k+1)/(n-k-1)` reproduces every committed AICc to 1e-13 (n=7); the observation-level AICc reproduces to 1e-12 with n_obs 1960/2030/1860. The formula is correct; its use at n=7 (penalty 28 for k=4) and with pseudo-replicated n_obs is the problem. |

---

## 5. Q2_PLAN items G1–G8

| Item | Status | Evidence |
|---|---|---|
| **G1** Reproducibility: hard-coded path, reportlab, no one command | **CONFIRMED** | `q2_model_compare.py:10-13` E: path; `q2_complete_analysis.py:9-12` reportlab (exit 1 before install); no `run_all`. Fixed only in the audit copy. After reportlab 5.1.2 install, both scripts run (exit 0), but the repo still has the E: path. |
| **G2** Flag contradiction (`right_censored=False`, `ci_high_censored=True`) | **CONFIRMED, broader than stated** | 3 tv rows have `ci_high_censored=True` and `right_censored=False`; `right_censored` also means "below threshold at 4 m" in 8 flat-0.7 and 21 tv-0.7 refits, 4 sensitivity rows and the tv-vocal behaviour row. See M5. |
| **G3** Pseudo-independence of the 300 rows | **CONFIRMED** | Lag-1 0.617/median 0.651; ACF 0.24 at lag 15; 10-periodic peaks; no ID column; observation AICc with n_obs 1860–2030; percentile intervals over 300 correlated refits. See 2.3, M7. |
| **G4** tv k unidentifiable, touches profile boundary, 64–128 m gap | **CONFIRMED** | `q2_profile_k.csv` mod/tv `k_high = 2.0`, `touches_grid_boundary = True`; independent ΔSSE ≤2.1e-12 for k 0.33–0.59; profile-implied 0.7 range 70.7–141.5 m. See B3. |
| **G5** Non-random missingness | **CONFIRMED, and stronger** | Masks identical across families; complete-case == equal-weight (0 rows dropped); README table sums to 330 > 300; 20 flat / 10 tv reps dropped from refits for <5 distances; **all 63/63/54 tv censored refits lack the 256 m observation**. See 2.2, B1, M3, M4. |
| **G6** Threshold provenance | **CONFIRMED** | 0.5/0.6/0.7 are explicitly labelled assumptions (`README.md:19-27`); 0.30/0.44/0.69 are hard-coded (`q2_complete_analysis.py:309-313`, `:1095`) with only a prose "video pages" reference (`:1575-1577`), not derivable from Q3 files. See M6, M9. |
| **G7** Weight sensitivity is large | **CONFIRMED** | At 0.5: flat 39.5 (envelope) vs 92.5 (equal); tv 94.8 (envelope) vs 131.8 (equal) vs 181.0 (CRITIC). At 256 m the envelope is nearly independent of the spectral families (r −0.03 to −0.29), so this is not a nuisance weighting choice but a different information channel. | 
| **G8** Presentation / paper integration | **NEED MORE WORK / not numerically testable** | 6 PDF figures + README regenerate; no Q2 tex/chapter is in this repo; the docx figures are generated by a third script outside the two-script scope. The audit cannot pass judgement on publication quality. |

---

## 6. Acceptance checklist

| Requirement | Status |
|---|---|
| Isolated copy created, `DATA_DIR` fixed, `OUT_DIR` relative | done (`q2_work/audit/code_copy/`) |
| `q2_model_compare.py` exits 0 | **yes** |
| `q2_complete_analysis.py` tried; reportlab failure recorded; retried after install | **yes** (exit 1 → exit 0) |
| Every committed CSV compared (rows, columns, keys, max diff, missing/extra) | **yes, 20/20** (`q2_repro_diff.md`) |
| Data integrity audit (shape, dtype, ranges, NaN, duplicates, ±1, all-NaN) | done (section 2) |
| Code/statistical audit with file:line | done (section 3) |
| Independent recomputation (parameters, distances, ≥3 sanity checks) | done (section 4) |
| G1–G8 assessment | done (section 5) |

Artifacts produced under `q2_work/audit/`:

- `q2_repro_diff.md` — reproduction diff, 20 CSVs + per-column appendix.
- `q2_audit.md` — this document.
- `independent_audit.py`, `independent_profile.py`, `compare_outputs.py` — independent code.
- `logs/` — raw stdout/stderr, exit codes, JSON summaries, diff tables.
- `code_copy/` — isolated scripts and regenerated `q2_analysis/`;
  `code_copy/q2_analysis_stubrun/` — the reportlab-stub run (bit-identical CSVs).

---

## 7. Caveats

- The 300-row unit cannot be identified from the supplied files; the
  independence statements are based on serial correlation and cross-family
  alignment, not on known recording IDs.
- The F(1)=1 argument (M8) assumes the files are correlations against the same
  1 m signal. If "correlation1m" means something else, the constraint weakens;
  the numerical fact that the selected model predicts 0.77–0.87 at 1 m stands.
- The tv censoring mechanism is proven for the committed refit rows by mapping
  `rep_id` to the composite table: all 63/63/54 censored rows are missing-256
  replicates. The exact count under a different optimizer would differ (my
  independent refits give 73), but the mechanism is structural.
- The `>=256` critique does not apply to the flat/mod intervals, which are
  finite and supported by data.
