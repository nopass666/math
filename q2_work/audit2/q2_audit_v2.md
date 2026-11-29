# Q2 Audit v2 — behavior-linked package (2026 APMCM Problem C, Problem 2)

Sub-agent: **Q2-A2** (independent reproduction and audit)
Date: 2026-11-29
Repo root: `C:\Users\admin\Desktop\亚太杯\math`
Scope: the current committed Q2 package in `q2 yazeli/` — `q2_model_compare.py`,
`q2_complete_analysis.py`, `q2_behavior_link_analysis.py`, and
`q2_analysis/` (26 CSVs, README, notes, figures), plus the raw Data02/Data03-11
files. The prior audit (`q2_work/audit/q2_audit.md`) covered the old acoustic
package; this audit adds the behavior layer and re-checks B1–B3.

**Bottom line.**

1. All three scripts run to completion (exit 0) in an isolated copy after the
   hard-coded `DATA_DIR` is fixed. The acoustic point estimates reproduce to
   ≤0.025 m and the behavior layer to ≤0.2 m / ≤1e-4 in coefficients, but the
   package is **not bit-reproducible**: the tv (and mod) steepness sits on a
   flat likelihood ridge, and 35/2610 replicate-level distances move by >1 m.
2. The new behavior layer is **not a fidelity-effect analysis**. Controls are
   assigned a placeholder `F=0`; the lowest call fidelity is 0.211 and there
   are no call observations below it. The headline `β_F` (vocal 4.144, head-up
   2.705, approach 6.332) is therefore a call-vs-control contrast plus a
   constrained within-call slope, not a within-call fidelity gradient. When a
   separate call indicator is allowed, the within-call slopes are −1.61
   (p=0.19), 2.33 (p=0.07) and 4.98 (p=0.065); for vocal the shipped model is
   decisively rejected (ΔBIC = +27.4 against it; grouped-CV AUC 0.844 vs 0.877
   for a model with no fidelity term at all).
3. The behavior-linked distances and CIs are **conditional on a fixed acoustic
   curve** whose mod/tv steepness is unidentifiable, and the bootstrap silently
   truncates draws outside 5–200 m. The reported 95% intervals therefore
   understate uncertainty; including only the acoustic profile range shifts
   mod distances by 15–33 m and tv distances by 1.5–9.5 m. The distances also
   disagree with the direct Q3 response model: Q3 finds no significant
   distance decline for vocal (point estimate positive), whereas Q2 reports a
   ​50%-retention distance of 88.3 m for vocal flat.
4. The old acoustic blockers **B1, B2 and B3 all persist unchanged**. The
   acoustic CSVs are byte-identical to commit `f47f470` (empty
   `git diff f47f470 HEAD -- "q2 yazeli/q2_analysis"`). B3 is stronger than
   reported: the tv curve's SSE is identical to 4e-10 for every `k` between
   0.25 and 2.0, and mod's profile also touches `k=2.0`.

---

## 1. Reproduction verdict

### 1.1 Environment and isolated copy

- Interpreter: `C:\ProgramData\Anaconda3\python.exe`, reportlab 5.1.2, Pillow
  13.0.0.
- The original `DATA_DIR` in both `q2_model_compare.py:10-13` and
  `q2_behavior_link_analysis.py:18-21` is
  `E:\数模\...\2026 APMCM Problem C\date`, which **does not exist** on this
  machine (`E:\` is absent). Exact unmodified failures (captured in
  `q2_work/audit2/original_fail/`): `q2_model_compare.py` and
  `q2_complete_analysis.py` exit 1 with
  `FileNotFoundError: ... E:\...\date\Data03_correlation1m_flat_call_spectrogram.csv`;
  `q2_behavior_link_analysis.py` in a bare copy exits 1 first on the missing
  `q2_analysis/q2_selected_parameters.csv` (it would then fail on
  `E:\...\date\Data02_AfricanPenguins_playbacks_data.csv`).
- Isolated copy: `q2_work/audit2/code_copy/`, with `DATA_DIR` changed to
  `Path(__file__).resolve().parents[3] / "2026APMCM_C_Q1Q3" / "data" / "raw"`.
  No tracked file was modified.
- Logs and exit codes: `q2_work/audit2/logs/*.log`, `*.exit`.

| Script | Exit | Approx. runtime | Outputs |
|---|---:|---:|---|
| `q2_model_compare.py` | 0 | ~3 min | 10 CSVs + notes (bootstrap is the slow part) |
| `q2_complete_analysis.py` | 0 | ~5 min | 9 CSVs + 5 PDFs; runs on plain interpreter (reportlab available) |
| `q2_behavior_link_analysis.py` | 0 | ~4 min | 7 CSVs + 3 PDFs + notes; 500 bootstrap draws |

All three exit 0. The only failure encountered was the unmodified `E:` path
(and the first patched attempt used one too few `parents[]` levels; corrected
before the recorded run).

### 1.2 Per-file comparison

All 26 committed CSVs were regenerated and compared row-by-row (numeric max
absolute difference; strings/bools by equality). Full table:
`q2_work/audit2/repro_compare.json`.

**Numerically exact (max |Δ| = 0):** `q2_composite.csv`,
`q2_composite_weighted.csv`, `q2_distance_summary.csv`, `q2_long.csv`,
`q2_rank_stability.csv`, `q2_transition_evidence.csv`,
`q2_weight_schemes.csv`.

**Materially exact (≤1e-7):** `q2_selected_curve.csv` (6.4e-8),
`q2_selected_parameters.csv` for flat/mod (≤1.8e-9; tv `d50` −0.0253 m,
`k` +0.00337), `q2_sensitivity_parameters.csv` JSON (≤0.029 in `d50`, tv
amplitude-only), `q2_model_comparison.csv` AICc (7.3e-12; two rank swaps
between the duplicate `logistic3_anchor`/`logistic3_upper1`).

**Drift from the ridge / replicate refits:**

| File | Max |Δ| | Rows changed | Note |
|---|---:|---:|---|
| `q2_distance_table.csv` | 2.18 m | 4/9 CIs | tv point ≤0.025 m; mod CI high 233.39→231.27, 229.09→226.91, 225.36→223.73 |
| `q2_bootstrap_distances.csv` | 155.0 m | 551/2610 >1e-9; 35 >1 m | tv rep 297 finite 102.8→256.0; tv rep 265 256.0→148.7; `right_censored` flips on 6 rows |
| `q2_ranking.csv` | 2.35 m | 8/9 medians, 9/9 CI lows | tv/mod replicate quantiles |
| `q2_model_global_summary.csv` | 0.333 rank | 2/17 | duplicate-pair mean rank |
| `q2_model_uncertainty.csv` | 0.025 m | 3/9 | ridge |
| `q2_profile_k.csv` | 0.00337 | 1/3 | tv `k_mle` 0.44028→0.44364 |

**Behavior-layer outputs** (regenerated from the regenerated acoustic
parameters) differ from the committed ones only by the inherited tv parameter
drift:

| File | Max |Δ| |
|---|---:|
| `q2_behavior_linked_trials.csv` | 9.4e-6 (F) |
| `q2_behavior_parameters.csv` | 5.7e-6 (β), 8.3e-7 (SE), 7.7e-4 (OR) |
| `q2_behavior_model_comparison.csv` | 1.4e-4 (AIC/BIC), <1e-9 (CV AUC) |
| `q2_behavior_joint_curves.csv` | 1.8e-3 (probability) |
| `q2_behavior_joint_thresholds.csv` | 7.1e-2 m |
| `q2_behavior_joint_summary.csv` | 1.2e-1 m (CI bound) |
| `q2_behavior_joint_bootstrap.csv` | 1.8e-1 m |

**Verdict: reproduces in substance, not bit-exact.** The acoustic point curves
(flat/mod) are stable; the tv/mod steepness and all replicate-level spread
statistics move. The behavior layer reproduces to well below its own
uncertainty, but only because it inherits a small perturbation of the acoustic
parameters; the committed behavior numbers are not independently reproducible
from raw Data02 alone without the committed `q2_selected_parameters.csv`.
The regenerated `q2_analysis_notes.md` differs only in the tv `k`/`d50` and
the drifted mod/tv CI bounds (`logs` diff).

---

## 2. Data02 audit

### 2.1 Structure (independent tabulation)

| Item | Value |
|---|---|
| Rows / expIDs | 278 / 139 |
| Call / control rows | 139 / 139 |
| Call types (call rows) | flat 48, mod 33, tv 58 |
| Distances (m) | 5, 10, 20, 30, 40, 50, 60, 70, 80, 100, 120, 150, 200 |
| Group size `Npenguins` | min 1, max 40; quartiles 3 / 8 / 15 |
| Contexts | commuting 130, searching 76, after 72 |
| Playback tracks (call rows) | 28 (29 including the literal `control` track) |
| Dates | 12 |

Response rates:

| Behavior | Call | Control |
|---|---:|---:|
| `VocalYesNo` | 76/139 = 0.547 | 5/139 = 0.036 |
| `HeadsUpYesNo` | 55/139 = 0.396 | 13/139 = 0.094 |
| `ApproachYesNo` | 23/139 = 0.165 | 0/139 = 0.000 |

The loudest structural fact for the behavior layer: **Approach has zero
control responses** (Q3 explicitly treats this as complete separation and fits
approach call-only; Q2 instead fits controls with a ridge and a group
covariate).

### 2.2 The call/control pairs are not distance-matched

- **90/139 pairs (65%) have a different `Distance` in the call and control
  rows**; e.g. expID 10 call 100 m / control 200 m, expID 12 call 80 m /
  control 60 m, expID 93 call 80 m / control 5 m. Full list:
  `summary_tables.json → pair_mismatch`, examples in
  `independent_behavior_results.json → paired_structure`.
- 2/139 pairs have a different `Npenguins` (expID 42: call 5 / control 3;
  expID 66: call 6 / control 10).
- Context and Date match in all 139 pairs.
- The model assigns control `F=0` and does **not use the control distance**, so
  this does not directly bias the fitted probabilities. But the README's
  “139 paired experiments” and “paired rows remain in the same `expID`
  cluster” overstate a pairing that is administrative (same day) rather than
  matched on distance; the control distance field is either meaningless or
  contradicts the “no playback” interpretation and should be documented or
  set missing.

### 2.3 Fidelity mapping and support

Rebuilding the trials from raw Data02 + committed `q2_selected_parameters.csv`
reproduces `q2_behavior_linked_trials.csv` to **5.6e-17**. However:

- Control `F=0` is a **placeholder for “no playback”**, not a measured or
  model-predicted fidelity. The acoustic model's own fidelity floor at 256 m is
  0.176 (flat), 0.251 (mod), 0.279 (tv); the lowest call trial in Data02 is
  `F=0.2114` (flat, 200 m). There is a **0.211-wide gap** with no call
  observations.
- Among the 139 call rows there are only **23 distinct F values** (10 flat,
  10 mod, **3 tv**). For tv, **52/58 rows sit at the upper asymptote
  F=0.7672**; the other 6 are at 0.2792/0.2794. The “dose-response” is
  effectively a small set of discrete levels, not a continuous covariate.
- 10 call rows have F < 0.30; all are at 150–200 m, and 9/10 vocalised. This
  single far-distance cell drives the within-call vocal slope (see §3.3).
- Data-quality note: 4 rows (2 control, 2 call-tv) have `VocalYesNo=0` but
  `VocalNcalls≥1` (Q3 documents this). Recoding them to vocal=1 changes
  `β_F` from 4.1443 to 4.1404, so it is immaterial to the headline.

---

## 3. Behavior-layer methods and validity

### 3.1 What the code fits

For each behavior `b` and trial `i` (all 278 rows):

```text
logit P_b = β0 + βF * F_i + βG * z(log(1 + N_i))
F_i = F_j(d_i)  for call trials (j = call type)
F_i = 0         for control trials
```

- `F` assignment: `q2_behavior_link_analysis.py:170-179`; the `else 0.0` is
  line 174.
- Design: intercept, fidelity, optional context/call-type/group/interactions
  (`:233-258`). **No candidate contains a call/control indicator separate
  from F.**
- Fit: IRLS with a ridge of 1e-5 on non-intercept terms (`RIDGE` line 59,
  `fit_logistic` 106-141).
- Cluster-robust covariance: CR1 sandwich by `expID`, both rows per cluster
  (`:284-298`). Verified correct to 1e-9 against an independent
  implementation.
- LOEO CV: held-out `expID`, both rows together, AUC computed out-of-fold
  (`:261-281`). Verified 139 folds, all converged.
- Model comparison: 6 candidates, AIC/BIC on 278 rows, grouped CV log-loss /
  Brier / AUC (`:301-336`); `bic` uses `np.log(len(frame))` = log(278) at
  line 323.
- Primary model is **hard-coded** `PRIMARY_CANDIDATE = "F_group"` (line 64)
  and used everywhere downstream (lines 343, 381, 408, 458, 548, 569).
- Joint thresholds: `P_max = P_b(F_j(5 m))`; target = criterion × `P_max` with
  criterion ∈ {0.30, 0.50, 0.70}; solve for `F*`; map through `F_j^{-1}`
  (`:433-518`).
- Bootstrap: 500 draws resampling `expID` clusters with replacement
  (`:521-544`); behavior model refitted per draw; **acoustic parameters held
  fixed** (`parameter_map` line 526, used at 556); percentile intervals over
  draws with `status == "estimated"` (`:610-649`).

### 3.2 Headline reproduction

The committed headline values reproduce exactly (independent implementation,
no authors' code imported):

| Behavior | β_F | cluster SE | 95% CI | grouped-CV AUC | CV log-loss |
|---|---:|---:|---|---:|---:|
| vocal | 4.144319 | 0.496995 | 3.170–5.118 | 0.8443 | 0.4326 |
| head-up | 2.705388 | 0.453574 | 1.816–3.594 | 0.7361 | 0.4873 |
| approach | 6.331796 | 1.684736 | 3.030–9.634 | 0.8517 | 0.2197 |

All 81 joint-threshold rows reproduce to **3.5e-8 m**. The 9 main-table
distances reproduce exactly (88.29/143.31/132.32; 103.84/161.39/134.15;
45.41/95.80/128.99). The model-comparison table reproduces to 4e-9 in β, 5e-13
in AIC/BIC and 0 in CV AUC. The implementation is not the problem.

### 3.3 The central issue: β_F is not a fidelity effect

**The design cannot separate “call vs control” from “fidelity.”** `F=0` is
assigned only to controls, and every call has `F ≥ 0.2114`. The model forces a
single straight line in F from the control intercept at F=0 through the call
points; there is no call/control main effect and no call-only intercept. β_F is
therefore identified by (i) the 0→0.21 extrapolation and (ii) the between-call
F variation that remains after that constraint.

Independent decompositions (all with `expID`-clustered SEs):

| Model | vocal β_F (SE, p) | head-up β_F (SE, p) | approach β_F (SE, p) |
|---|---:|---:|---:|
| Shipped `F + group` (all 278) | **4.144** (0.497, <0.001) | **2.705** (0.454, <0.001) | **6.332** (1.685, <0.001) |
| Call-only `F + group` (139) | **−1.607** (1.222, 0.189) | 2.325 (1.272, 0.068) | 4.981 (2.696, 0.065) |
| All rows, call indicator + F + group | **−1.605** (1.226, 0.190) | 2.122 (1.214, 0.080) | 4.981 (2.691, 0.064) |

The implied call-vs-control coefficients in the indicator models are 4.94
(SE 0.97) for vocal, 0.46 (0.84) for head-up, and 9.18 (1.79) for approach.
For approach all 139 controls are zeros, so the b0/b_call split sits on a
ridge and its SE should not be trusted; the call-side F slope (4.98, p=0.065)
is unaffected. For vocal, the naive likelihood-ratio test of the constraint
`b_call = 0` (the shipped model) is **29.07 on 1 df, p = 3e-8** (not
cluster-adjusted; the cluster-aware BIC/CV comparisons below are the
load-bearing evidence).

Model comparison with the indicator extension (same 278 rows):

| Behavior | Model | k | BIC | CV log-loss | CV AUC |
|---|---|---:|---:|---:|---:|
| vocal | shipped F+group | 3 | 252.05 | 0.4326 | 0.844 |
| vocal | call indicator + F + group | 4 | 228.60 | 0.3858 | 0.880 |
| vocal | **call indicator + group (no F)** | 3 | **224.68** | **0.3850** | **0.877** |
| head-up | shipped F+group | 3 | **281.42** | **0.4873** | **0.736** |
| head-up | call indicator + F + group | 4 | 286.78 | 0.4903 | 0.731 |
| head-up | call indicator + group (no F) | 3 | 284.43 | 0.4924 | 0.722 |
| approach | shipped F+group | 3 | **131.74** | **0.2197** | **0.852** |
| approach | call indicator + F + group | 4 | 136.38 | 0.2200 | 0.848 |
| approach | call indicator + group (no F) | 3 | 137.81 | 0.2254 | 0.809 |

For **vocal**, a model with no fidelity term at all beats the shipped model on
BIC by **27.4**, on CV log-loss by 0.048, and on CV AUC by 0.033. The fidelity
term is not supported for vocal; the positive `β_F` is the control contrast.

Raw response by fidelity bin (calls) makes the same point:

| F bin | n | vocal | head-up | approach |
|---|---:|---:|---:|---:|
| 0.21–0.30 | 10 | **0.90** (9/10) | 0.20 | 0.10 |
| 0.30–0.50 | 17 | 0.65 (11/17) | 0.29 | 0.06 |
| 0.50–0.65 | 14 | 0.50 (7/14) | 0.57 | 0.00 |
| 0.65–0.78 | 79 | 0.47 (37/79) | 0.34 | 0.18 |
| 0.78–0.86 | 19 | 0.63 (12/19) | 0.68 | 0.37 |
| control F=0 | 139 | 0.036 (5/139) | 0.094 | 0.000 |

Vocal response is **highest at the lowest call fidelity** (0.21–0.30), not
monotone increasing. Head-up and approach increase overall but with a dip.

Distance calibration of the shipped model on call rows:

| Behavior | 5–40 m | 40–80 m | 80–120 m | 120–160 m | 160–200 m |
|---|---|---|---|---|---|
| vocal observed / predicted | 0.462 / 0.610 | 0.538 / 0.583 | 0.525 / 0.462 | 0.600 / 0.312 | **1.000 / 0.278** (5/5) |
| head-up observed / predicted | 0.692 / 0.471 | 0.365 / 0.443 | 0.407 / 0.367 | 0.200 / 0.256 | 0.200 / 0.218 |
| approach observed / predicted | 0.154 / 0.262 | 0.269 / 0.209 | 0.085 / 0.134 | 0.100 / 0.039 | 0.200 / 0.017 |

The model is close on the **overall** call means (vocal 0.547 vs 0.503,
head-up 0.396 vs 0.392, approach 0.165 vs 0.163) but not on the distance
profile: it
predicts 0.278 for the 160–200 m vocal cell where 5/5 responded, and 0.017 for
the 160–200 m approach cell where 1/5 responded. The likelihood decomposition
confirms that the control anchor costs real call fit:

| Behavior | shipped total ll | shipped call-row ll | call-only F ll | call-row gap |
|---|---:|---:|---:|---:|
| vocal | −117.58 | −95.56 | −83.33 | **−12.23** |
| head-up | −132.27 | −87.50 | −86.76 | −0.74 |
| approach | −57.43 | −57.10 | −56.93 | −0.17 |

So the anchor is damaging for vocal, tolerable for head-up/approach. The
correct conclusion is not “higher fidelity causes higher response”; it is
“call trials elicit more response than controls, and the within-call fidelity
gradient is not identified (vocal: negative and insignificant; head-up and
approach: positive but only p≈0.07/0.06).”

### 3.4 Cluster-robust SE and LOEO — implementation is correct, inference is limited

- The sandwich is the standard CR1 estimator; independent reproduction matches
  the committed SEs to 1e-9. Both call and control rows are in the same
  `expID` cluster. Clustering by `expID` is the right first-order choice.
- **Generated regressor:** `F_i` is not measured; it is the fitted acoustic
  curve evaluated at distance. The acoustic parameters are estimated and
  uncertain (especially mod/tv `k`). Neither the cluster-robust SE nor the
  bootstrap includes this first-stage uncertainty, so the behavior
  coefficients are too precise as reported.
- **Second clustering level:** 28 playback tracks are reused across 139
  trials. Call-only cluster-robust SE by track instead of `expID` gives
  vocal β_F −1.607 (SE 1.435, p=0.263), head-up 2.325 (SE 1.127, p=0.039),
  approach 4.981 (SE 2.881, p=0.084). Conclusions are unchanged, but the
  track dependence is not modelled.
- **LOEO:** both rows of each `expID` are held out together; AUC is
  out-of-fold; all 139 folds converge. No outcome leakage was found. The
  full-data standardization `z(log(1+N))` is an affine rescaling that a
  logistic fit absorbs, so it is harmless. The same CV is used to select the
  model, so the reported winner's AUC is optimistically biased by selection
  over six candidates; no CV uncertainty (fold-to-fold) is reported.
- **Within-call discrimination:** LOEO AUC restricted to call rows is 0.620
  (vocal), 0.647 (head-up), 0.674 (approach) for the shipped model — far below
  the reported 0.844/0.736/0.852, which are dominated by call-vs-control
  separation. For vocal, the call-indicator model without F achieves 0.702
  within calls, better than the shipped model's 0.620.

### 3.5 Model comparison and the “selection”

- The six candidates are nested (F ⊂ F+context/group ⊂ +call type ⊂
  +call-type×context), and AIC/BIC/CV are computed. That part is sound.
- **The primary model is hard-coded, not selected.** `PRIMARY_CANDIDATE =
  "F_group"` (line 64); the comparison table is post hoc. Among the six,
  grouped CV prefers F+group for all three behaviors, but BIC does not:
  - vocal: ΔBIC(F+group − F) = **−21.70** (clear support);
  - head-up: **−0.81** (a tie);
  - approach: **+0.81** (F alone is better by 0.81).
  The README's “three behaviors all select F + group” should be reworded to
  “pre-specified; CV prefers it; BIC ties for head-up and slightly favours F
  for approach.” The README acknowledges the approach tie but not the
  head-up tie.
- **The candidate set omits the call indicator**, which is the one term that
  would test the central confound. Adding it changes the conclusion for vocal
  (§3.3).
- The BIC uses n=278 rows; the effective independent units are 139 clusters
  (and arguably 28 tracks for the stimulus). The table reports
  `n_experiment_clusters = 139`, but BIC does not use it. No cluster-adjusted
  BIC is reported. With 139 units the penalty `ln(139)` is smaller than
  `ln(278)`, so the ranking could shift; in any case the current BIC is not a
  valid clustered likelihood.

### 3.6 Joint bootstrap and conditional CIs

The bootstrap itself is implemented correctly: 500 draws × 81 scenarios =
40,500 rows, each behavior has 500 draws and 13,500 rows, all fits converge,
and the number of unique clusters per draw is 74–101 (mean 88.2, expected
88.05). Both rows of a cluster are resampled together. **But**:

- **The acoustic curve is held fixed at the committed point estimate**
  (`parameter_map` at line 526; used at 556). The intervals are conditional on
  the acoustic model and do not include its uncertainty. The parent README
  §6.2 says “条件于主 logistic 声学曲线” (conditional), but
  `q2_analysis/README.md` omits the caveat and `q2_analysis_notes.md` lists
  the intervals without it.
- This omission is large because the mod and tv steepness is unidentifiable
  (B3). Holding everything else fixed and moving `k` only within the committed
  95% profile:

| Behavior | Call | Reported distance | Reported CI width | Acoustic-only range over k | Acoustic range |
|---|---|---:|---:|---:|---:|
| vocal | mod | 143.31 | 25.05 | 128.22–143.31 | **15.09** |
| head_up | mod | 161.39 | 54.29 | 128.50–161.39 | **32.89** |
| approach | mod | 95.80 | 48.04 | 95.80–127.48 | **31.68** |
| vocal | tv | 132.32 | 2.12 | 128.95–135.61 | **6.66** |
| head_up | tv | 134.15 | 7.87 | 129.35–138.82 | **9.47** |
| approach | tv | 128.99 | 3.93 | 128.22–129.74 | **1.52** |

  For approach/mod the acoustic range extends to **127.5 m, outside the
  reported 95% CI of 66.0–114.1 m**. For vocal on tv the acoustic range is 3×
  the reported CI width; for head-up on tv it is 1.2×. (Fixed-k fits are all
  inside the committed profile criterion; details in
  `acoustic_k_sensitivity.json`.)
- **The bootstrap silently truncates out-of-range draws.** The summary uses
  only draws with `status == "estimated"` (`:622-642`); `valid_fraction` is
  reported in the CSV but not in the README/notes. For the median/50% rows:
  - head-up mod: 23/500 draws >200 m; the reported upper bound 193.5 m is the
    97.5th percentile of the in-range draws; including the out-of-range draws
    gives 208.4 m.
  - head-up tv: 28/500 draws have a fidelity threshold below the acoustic
    floor (distance undefined/>200); the reported upper bound 140.0 m cannot
    be a 97.5th percentile of the full sampling distribution.
  - For the 0.30 criterion rows, mean `valid_fraction` is 0.626; 25% of rows
    have ≤0.115. CIs there are severely truncated or blank.
- All 72 estimated point distances lie in 27.5–196.2 m and all reported CIs in
  17.1–198.9 m, by construction; the intervals can never extend outside
  5–200 m.

### 3.7 Threshold math, status rules, group scenarios

- The algebra is correct: solving `logit(target) = β0 + βF F + βG z` for F and
  then `D = d50 + log((U−F)/(F−L))/k` reproduces all 81 committed rows to
  3.5e-8 m.
- Group scenarios are the observed quartiles 3/8/15 (raw quantiles 3, 8, 15);
  the observed range is 1–40. The scenario values are within range.
- **Status rules are misleading.** Of the 9 non-estimable rows, 8 are below
  the acoustic lower asymptote `L` (the required fidelity is lower than the
  curve can produce), not “outside the 5–200 m behavior range”:
  - vocal mod/tv q25 0.3, head-up flat q25 0.3, head-up mod q25/median 0.3,
    head-up tv q25/median/q75 0.3 have `fidelity_threshold` 0.109–0.234 with
    `L` 0.164–0.279.
  - Only head-up mod q75 0.3 gives a true distance >200 m (319.06 m); that
    value is retained in the CSV while the CI is blank.
  The label should distinguish `below_acoustic_floor`, `above_acoustic_ceiling`,
  `distance_below_5m`, `distance_above_200m`. The point table and bootstrap
  also use different status vocabularies (`fidelity_threshold_above_one` vs
  `fidelity_threshold_out_of_domain`).
- One point estimate (319.06 m) lies outside the acoustic range 4–256 m. All
  estimated/CI bounds otherwise lie within 5–200 m (§3.6 truncation).

### 3.8 Consistency with Q3

The README does not use Q3's fixed thresholds; the old 0.30/0.44/0.69
fidelity constants are gone. The new layer uses relative criteria 30/50/70% of
the near-call probability. **However, the new distances are not consistent
with the direct Q3 response model.** Q3 fits cluster-robust logits to the same
Data02 (vocal/head-up all rows; approach call-only because controls are all
zero). Its distance terms are not significant:

| Q3 model | Behavior | Distance OR per m | p |
|---|---|---:|---:|
| `B_flat_ref` | any | 0.9969 | 0.458 |
| `B_flat_ref` | head-up | 0.9893 | 0.065 |
| `B_flat_ref` | vocal | 1.0050 | 0.204 |
| `B_flat_ref` call-only | approach | 0.9881 | 0.165 |

For the any-response model, Q3's call-type contrasts among calls are null
(mod vs flat OR 1.17, p=0.73; tv vs flat OR 1.52, p=0.33). Using Q3's own
coefficients at N=8 and
context-weighted over the observed call contexts, the 50%-of-near response
distances are:

| Behavior | Q3 flat | Q3 mod | Q3 tv | Q2 flat | Q2 mod | Q2 tv |
|---|---:|---:|---:|---:|---:|---:|
| vocal | **no crossing** (p rises) | **no crossing** | **no crossing** | 88.3 | 143.3 | 132.3 |
| head-up | 131.0 | 132.3 | 112.0 | 103.8 | 161.4 | 134.1 |
| approach | 71.2 | 88.1 | 84.0 | 45.4 | 95.8 | 129.0 |

Q3's vocal probability *increases* with distance for flat calls (0.49 at 4 m
→ 0.63 at 128 m → 0.76 at 256 m), while Q2 reports a steep decline. Q3's
head-up and approach
crossings differ from Q2 by 8–45 m and rank the call types differently (Q3
head-up: flat ≈ mod > tv; Q2: mod > tv > flat; Q3 approach: mod > tv > flat;
Q2: tv > mod > flat). Caveats: Q3 uses a linear-distance specification, and
its crossing distances are extrapolations; but the null distance effects and
the vocal direction are direct properties of the same data. The Q2
behavior-linked distances are therefore model-dependent projections, not a
robust behavioral finding, and the paper cannot present them as “the”
behavior-linked distances without reconciling Q3.

### 3.9 What is salvageable

- The behavior-model code is correct: IRLS, cluster CR1, LOEO grouping and the
  cluster bootstrap all reproduce independently.
- Head-up and approach show a weak positive within-call fidelity association
  (β_F 2.33/4.98, cluster p 0.068/0.065; track-cluster p 0.039/0.084). A
  weaker claim (“the data are consistent with a modest positive fidelity
  association for attention/approach, but not for vocal”) is defensible.
- Vocal should be reported as a call-vs-control effect, not a fidelity effect.
  The joint vocal distances should be withdrawn or marked non-estimable under
  the within-call model.
- The group-size association is negative and consistent with Q3's
  `Npenguins` OR ≈0.94, but remains non-causal.

---

## 4. Acoustic layer: B1–B3 status

The acoustic outputs and all three scripts are unchanged since commit
`f47f470`: `git diff f47f470 HEAD` is empty for `q2 yazeli/q2_analysis` and
for `q2_model_compare.py`, `q2_complete_analysis.py` and
`q2_behavior_link_analysis.py`. (The prior audit's code copy is an older
variant that still contained a behavior-calibrated table/F9; the current
`q2_complete_analysis.py` no longer has it. The committed acoustic CSVs are
the same.) Therefore the old acoustic blockers apply verbatim; below is the
current-file evidence.

### B1 — CONFIRMED: the tv “≥256 m” upper bounds are a missing-data artifact

- `q2_distance_table.csv` tv rows: `ci_high = 256.0`,
  `n_upper_censored = 63` (0.5), 63 (0.6), 54 (0.7),
  `ci_high_censored = True`, `right_censored = False`.
- Raw tv 256 m: 300 rows, 210 with at least one family observed, 90 with all
  three missing. Observed composite fidelity at 256 m: min 0.1909, max
  **0.4186**, mean 0.2792; **0 values above 0.5**.
- Mapping `q2_bootstrap_distances.csv` back to the composite table: at each
  threshold, **all** censored refits (63/63/54) are replicates with a missing
  256 m observation; **none** of the censored refits has a 256 m observation.
  Conversely, 210/193 finite refits have the 256 m observation.
- The `rmse < 0.20` acceptance filter is inert (largest accepted RMSE 0.108
  flat, 0.107 mod, 0.097 tv), so a 4-parameter curve can extrapolate above
  0.5 at 256 m with no 256 m point.
- README claims to fix: `q2 yazeli/README.md:153-155`, `:305`, `:373`;
  `q2 yazeli/q2_analysis/README.md:62`;
  `q2_analysis_notes.md:48-50` (renders 256.0 as a literal bound).

### B2 — CONFIRMED: point and interval come from different estimators

- Point: weighted least squares to the seven distance means, weights = valid
  counts (`q2_model_compare.py:521-650`, weights `:540-541`).
- Interval: 2.5/97.5 percentiles of **unweighted per-replicate 4-parameter
  fits** (`bootstrap_selected` `:666-714`; `make_distance_table` `:717-752`).
- Current committed table:

| Call | τ | Point | Refit median | Refit mean | Fraction of refits below point | n |
|---|---:|---:|---:|---:|---:|---:|
| flat | 0.5 | 92.455 | 92.54 | 88.49 | 0.496 | 280 |
| flat | 0.6 | 70.900 | 72.94 | 71.85 | 0.464 | 280 |
| flat | 0.7 | 48.875 | 54.67 | 53.65 | 0.364 | 272 |
| mod | 0.5 | 144.645 | 133.73 | 148.09 | 0.610 | 300 |
| mod | 0.6 | 121.025 | 127.07 | 130.23 | 0.393 | 300 |
| mod | 0.7 | 93.585 | 109.66 | 109.66 | 0.407 | 300 |
| **tv** | **0.5** | **131.765** | **174.12** | **182.14** | **0.138** | **290** |
| **tv** | **0.6** | **129.855** | **149.36** | **171.57** | **0.166** | **290** |
| tv | 0.7 | 127.165 | 127.53 | 150.68 | 0.454 | 269 |

  The tv 0.5 point sits at the **13.8th percentile** of the distribution used
  to build its “95% interval”; tv 0.6 at the 16.6th. The README presents the
  pair as one inference.

### B3 — CONFIRMED and STRENGTHENED: tv and mod k are unidentifiable

- `q2_profile_k.csv`: mod `k_high = 2.0`, tv `k_high = 2.0`,
  `touches_grid_boundary = True`; the grid is capped at 2.0
  (`q2_complete_analysis.py:446`). flat is bounded (0.0157–0.0431).
- Re-fitting the tv curve with `k` fixed at 0.25, 0.30, 0.329, 0.36, 0.40,
  0.4403, 0.50, 0.60, 0.80, 1.0, 1.5 and 2.0 and optimizing `L, U, d50` gives
  **SSE = 0.0071856097831 for every k (spread 4e-10)**. An independent
  unconstrained weighted fit finds `k = 1.669`, `d50 = 128.88` with the same
  SSE as the committed `k = 0.44028`, `d50 = 131.336`.
- Mod is equally affected: fixed-k fits from 0.0278 to 2.0 all have
  SSE ≤ the committed 95% profile criterion 0.023772. The mod curve fit is
  under-constrained because there are only two transition-region points
  (128 and 256 m).
- The committed 5-decimal `k` values are not reproducible quantities; the
  README's model table (`:108-112`) should report 2 significant figures with
  the profile interval, and the distance table should carry profile-implied
  distance ranges.

### Other old acoustic issues — status

| Old issue | Status now |
|---|---|
| O-M1 model-form band omits the AICc-best 3-parameter anchored model | **Persists.** `q2_complete_analysis.py:308-330` uses only `logistic4, hill4, weibull4`. `q2_all_model_distances.csv`: tv 0.5 anchored 173.05 vs logistic 131.76; tv 0.7 anchored 72.06 vs 127.16; mod 0.5 158.34 vs 144.65; mod 0.7 81.96 vs 93.59. The band 131.8–138.7 (tv 0.5) excludes 173. |
| O-M3 complete-case is a no-op | **Persists.** `complete_fisher == equal_fisher` on all 5850 rows; max |Δ| = 0.0; zero NaN in `q2_composite_weighted.csv`. |
| O-M5 `right_censored` conflates below-at-4 m and right-censoring | **Persists.** `q2_bootstrap_distances.csv`: 8 flat 0.7 + 21 tv 0.7 rows have `distance_m = NaN` and `right_censored = True`; distance table has `right_censored = False` while `ci_high_censored = True` for 3 tv rows; 4 envelope-only sensitivity rows. |
| O-M7 acoustic “bootstrap” does not resample | **Persists.** `bootstrap_selected` loops `rep_id in range(300)` (`q2_model_compare.py:666-714`); no rng resampling. Observation-level AICc still uses n_obs = 1860–2030 correlated rows; mean lag-1 autocorrelation 0.616, median 0.651, 92% of 63 series >0.2. |
| O-M8 F(1)=1 boundary violated | **Persists.** Selected curves predict F(1) = 0.866 (flat), 0.831 (mod), 0.767 (tv); the anchored variants impose F(1)=1 and are AICc-better. |
| O-M2 observation-AICc tie-break / R² screen | **Partially softened.** The README no longer calls distance-mean AICc “primary,” but the selection still screens `min_r2 ≥ 0.94` and `max_loo ≤ 0.10`, excludes the AICc-best anchored models, and breaks the 0.005-LOO tie with an invalid replicate-level AICc (`q2_model_compare.py:827-845`). |
| O-M4 missing table sums | **Resolved in the READMEs** (the table was removed). |
| O-M6 tv 0.30 5% suppression rule | **Resolved** (the old behavior-calibrated table was removed). |
| O-M9 old 0.30/0.44/0.69 behavior thresholds | **Resolved** (removed; replaced by relative 30/50/70% criteria). |

---

## 5. README / CSV claim check

| Claim | Verdict | Evidence |
|---|---|---|
| 278 observations / 139 clusters | **True** | raw Data02; `q2_behavior_model_comparison.csv` |
| 300 acoustic rows are correlated replicates | **True as stated** | `q2 yazeli/README.md:50`; lag-1 0.616/0.651 |
| Behavior range 5–200 m | **True** | 13 distances; `q2_behavior_joint_curves.csv` 5–200 |
| “tv bounds touch 256 m and remain right-censored” | **Wrong** | B1: no observed 256 m above 0.5; all 63/63/54 censored refits lack 256 m (§4) |
| “17 models” | **17 rows, 16 distinct** | `logistic3_anchor` and `logistic3_upper1` are the same fitted curve family (anchor uses `d50 = 1 + exp(z)`, upper1 uses `exp(z)`; the optimum lies in the overlap); AICc identical to 6+ dp |
| “complete-case” sensitivity | **No-op** | max |Δ| = 0.0; zero NaN |
| Missing table sums | **Not present in current READMEs** | old M4 removed |
| “28 playback tracks” | **True** | 28 call tracks + literal `control` track |
| “Three behaviors all select F + group” | **Overstated** | BIC favours F for approach (+0.81) and ties for head-up (−0.81); only vocal clearly supports F+group |
| “Positive β_F means higher fidelity → higher response” | **Unsupported for vocal** | within-call β_F = −1.61 (p=0.19); call-indicator model without F is 27.4 BIC better |
| “95% bootstrap intervals” (acoustic) | **Mislabel** | replicate-level refits, no resampling |
| Behavior CIs “conditional on the acoustic curve” | **Parent README says so; `q2_analysis/README.md` and notes do not** | §3.6; acoustic omission 1.5–33 m |
| “Paired call/control experiments” | **Administrative pairing only** | 90/139 distance mismatches, 2/139 group mismatches |
| Behavior data / acoustic data ranges not extrapolated | **Main table yes; one 319 m row and truncated CIs** | §3.7, §3.6 |

---

## 6. Ranked issues

Severity: **blocker** = a reported number/claim is wrong or unsupported as
stated; **major** = materially weakens an inference; **minor** = presentation.

### Blockers

**BL1. β_F is not a fidelity effect; the F=0 control anchor drives it.**
`q2_behavior_link_analysis.py:170-179` assigns `F=0` to controls only. There
are no call observations below F=0.2114; tv has only 3 F levels and 52/58 rows
at 0.7672. Call-only/call-indicator models give vocal β_F = −1.61 (p=0.19),
head-up 2.33 (p=0.07), approach 4.98 (p=0.065). For vocal, a
call-indicator + group model with **no F** beats the shipped model by ΔBIC
27.4, CV log-loss 0.048 and CV AUC 0.033. The raw vocal response is 9/10 at
F 0.21–0.30 and 37/79 at 0.65–0.78. The README's §5.4 interpretation is
unsupported for vocal and only marginal for the other two.

**BL2. Joint behavior-linked distances/CIs omit acoustic uncertainty and are
truncated.** The bootstrap holds the acoustic curve fixed
(`q2_behavior_link_analysis.py:526,556`). Mod/tv `k` is unidentifiable (B3);
moving `k` only within the committed 95% profile shifts distances by 15.1/32.9/
31.7 m for vocal/head-up/approach on mod, and 6.7/9.5/1.5 m for the same three
behaviors on tv, versus reported CI widths 25.1/54.3/48.0 and 2.1/7.9/3.9. For
approach/mod the acoustic range (to 127.5 m) lies outside the reported CI
(66.0–114.1). The tv joint distances themselves (129–134 m) sit in the
128–256 m acoustic sampling gap, so they are not directly supported by
acoustic observations. Bootstrap draws outside 5–200 m or below the
acoustic floor are silently dropped (`:622-642`); head-up mod reports 193.5 m
where the full 97.5th percentile is 208.4 m, and head-up tv reports 140.0 m
with 28/500 draws undefined/>200 m.

**BL3. The behavior-linked distances conflict with the direct Q3 model.**
Q3's cluster-robust distance ORs are 0.997 (any, p=0.46), 1.005 (vocal,
p=0.20), 0.989 (head-up, p=0.065), 0.988 (approach call-only, p=0.165); call
types do not differ among calls. Q3's 50%-of-near distances are 131.0/132.3/
112.0 m (head-up flat/mod/tv) and 71.2/88.1/84.0 m (approach), versus Q2's
103.8/161.4/134.1 and 45.4/95.8/129.0. For vocal, Q3's probability rises with
distance (0.49→0.63→0.76 at 4/128/256 m) and has no 50% crossing; Q2 reports
88.3/143.3/132.3 m. The distances are model-dependent projections, not a
robust behavioral result.

**BL4. The tv “≥256 m” intervals are a missing-256 m extrapolation artifact
(old B1).** See §4 B1: 210 observed 256 m values, max 0.4186, mean 0.2792;
all 63/63/54 censored refits lack the 256 m observation; none with a 256 m
observation is censored. `q2_distance_table.csv` reports `ci_high=256`,
`ci_high_censored=True`; README lines 153–155, 305, 373 repeat the
right-censoring claim.

**BL5. The acoustic point and interval are different estimators (old B2).**
Point = weighted fit to seven distance means; interval = percentiles of
unweighted per-replicate fits. tv 0.5 point is at the 13.8th percentile of the
interval distribution (median 174.1 m); tv 0.6 at the 16.6th; mod 0.5 at the
61.0th; flat 0.7 at the 36.4th. See §4 B2 table.

**BL6. tv and mod k are unidentifiable (old B3, stronger).** Profile
`k_high=2.0` at the grid boundary for both; tv SSE is constant to 4e-10 over
k=0.25–2.0; an independent fit finds k=1.669 with the same SSE as the
committed k=0.4403. The 5-decimal k values and the distances conditioned on
them are not reproducible quantities. See §4 B3.

### Major

**M1. Hard-coded “selected” behavior model.** `PRIMARY_CANDIDATE = "F_group"`
(line 64) overrides the comparison; BIC prefers F for approach and ties for
head-up. The README's “three behaviors all select F+group” is criterion-
dependent. Fix: select by a pre-declared criterion or report the pre-specified
model explicitly; add the call-indicator model to the candidate set.

**M2. Cluster structure ignored in behavior AIC/BIC.** BIC uses n=278
(`:323`) while the design has 139 expID clusters and 28 playback tracks.
Cluster-robust SEs and LOEO are correct, but BIC is not. Track-cluster SEs
change 1.22→1.44 (vocal), 1.27→1.13 (head-up), 2.70→2.88 (approach); no
conclusion flips, but the dependence is unmodelled.

**M3. The 90/139 control-distance mismatches are undocumented.** The model
ignores control distance, which is defensible for a no-playback control, but
the README's “paired” language and the LOEO “paired rows” should state that
pairing is by expID/date, not by distance; the control-distance field should
be explained or set missing.

**M4. Status labels conflate failure modes.** 8/9 non-estimable rows are
below the acoustic floor, not “outside_behavior_distance_range”; only one is a
true >200 m (319.06 m). The point table and bootstrap use different status
vocabularies. Fix: distinct statuses and keep the 319 m value marked
out-of-acoustic-range.

**M5. Acoustic model-form uncertainty band omits the AICc-best anchored
model.** `q2_complete_analysis.py:308-330` uses only logistic4/hill4/weibull4;
the anchored 3-parameter model gives 173.05 m (tv 0.5), 72.06 m (tv 0.7),
158.34 m (mod 0.5), 81.96 m (mod 0.7), outside the reported bands. Include it
or justify its exclusion explicitly.

**M6. Complete-case sensitivity is a numerical no-op.** `complete_fisher`
equals `equal_fisher` on all 5850 rows (max |Δ|=0.0); the missing masks are
identical across families. The real missingness is whole replicate rows at
32–256 m. This sensitivity does not test missingness.

**M7. `right_censored` flag conflation.** 8 flat 0.7 and 21 tv 0.7 refits with
NaN distance are flagged right-censored (they are “below threshold at 4 m”);
the main distance table has `right_censored=False` while `ci_high_censored=True`
for 3 tv rows; 4 envelope-only sensitivity rows have NaN + true. Use one
status field.

**M8. The acoustic “bootstrap” does not resample.** `bootstrap_selected`
refits each existing replicate; no rows/distances are resampled. The README
calls these “95% bootstrap intervals.” Rename to “replicate-level refit
spread”; the observation-level AICc also treats 1860–2030 correlated rows as
independent.

**M9. The selected logistic violates the 1 m boundary condition.** F(1) =
0.866/0.831/0.767, while the anchored variants impose F(1)=1 and are
AICc-better. Either justify dropping the anchor or report the anchored model
as a primary sensitivity.

**M10. The fidelity slope is forced equal across call types.** All six
candidates use a single `β_F`; call type appears only as a main effect (and as
context×call-type interactions in `F_full`). No candidate contains an
`F × call type` interaction, so the joint distances for flat/mod/tv inherit
one behavioral slope and three different acoustic curves. The call-type
ranking is therefore a modelling assumption, not a tested effect. State this
explicitly (the tv-only F support is 3 levels, so a heterogeneous-slope test
would be weak, but it should be attempted or acknowledged).

### Minor

- **m1. “17 models” includes a duplicate.** `logistic3_anchor` and
  `logistic3_upper1` are the same curve with a 1 m shift in d50; identical
  AICc to 6+ dp. Report 16 distinct specifications.
- **m2. `q2_analysis_notes.md` is written by two scripts.** `q2_model_compare.py:973`
  and `q2_behavior_link_analysis.py:1119` both write the same path; running
  the documented order leaves only the behavior notes, silently discarding the
  acoustic notes. Use distinct filenames.
- **m3. Odds ratios per unit F are misleading.** exp(β_F)=63/15/562 per one
  unit of F, but F spans 0.21–0.86 among calls. Report effects over the
  observed F range or standardize F.
- **m4. The behavior bootstrap and point table use different status words.**
  `fidelity_threshold_above_one` vs `fidelity_threshold_out_of_domain`.
- **m5. The full-data `log_group_z` standardization is harmless but
  undocumented.** Logistic fits are invariant to the affine rescaling; no
  leakage, but note it.
- **m6. The vocal coding inconsistency is immaterial but undocumented.**
  4 rows with `VocalYesNo=0`/`VocalNcalls≥1`; recoding changes β_F by 0.004.
- **m7. The original scripts are not runnable out of the box.** `DATA_DIR`
  points to `E:\...\date`, which does not exist here; the README mentions the
  directory but gives no environment variable/CLI. The three scripts also
  depend on each other's outputs with no checks.

---

## 7. What a fixer must change

1. **Separate “call vs control” from “fidelity.”** Add a call/control
   indicator (or fit the fidelity slope on call trials only) to the behavior
   model and the comparison table. Report the call contrast and the
   within-call slope separately. For vocal, use call indicator + group (no F)
   and mark the joint vocal distances non-estimable; for head-up/approach,
   report both the constrained and indicator models and the resulting distance
   shift. Add the indicator model to `q2_behavior_model_comparison.csv`.
2. **Propagate acoustic uncertainty into the behavior distances.** Refit or
   resample the acoustic curve in each bootstrap draw, or at minimum report
   the joint distances as ranges over the committed `k` profile and the
   anchored 3-parameter model. Do not report the current 95% CIs as if they
   covered acoustic uncertainty; either widen them or label them conditional.
3. **Fix B1/B2/B3.** (a) Stop calling missing-256 extrapolations
   “right-censored”; add `extrapolated_no_256m_obs` and report the observed
   256 m fidelity (mean 0.279, SD 0.043, n=210). (b) Use the same estimator for the point
   and interval (e.g. bootstrap the weighted distance-mean fit, or report the
   refit median with its percentile interval) and label them. (c) Report `k`
   to 2 significant figures with its profile interval and add profile-implied
   distance ranges; include the anchored 3-parameter model in the model-form
   band.
4. **Fix the joint-threshold status/CI machinery.** Distinguish
   `below_acoustic_floor`, `above_acoustic_ceiling`, `distance_below_5m`,
   `distance_above_200m`; do not silently drop out-of-range bootstrap draws.
   Report `valid_fraction` and use interval-censored quantiles (or state the
   CI is truncated). Move the 319.06 m row to an explicit out-of-acoustic-range
   status.
5. **Reconcile the READMEs and Q3.** Remove the “tv right-censored at 256”
   claims; say 16 distinct models, not 17; state that the complete-case
   sensitivity equals equal-weight; state that 90/139 control distances
   differ; reword “all three select F+group” to match BIC/CV; and add a
   paragraph comparing the behavior-linked distances with Q3's direct
   response/distance model (Q3's distance effects are null at the 5% level —
   head-up p=0.065 — and its 50% distances differ by 8–45 m or do not exist
   for vocal). Present the behavior
   layer as exploratory and model-dependent, not as a measured behavioral
   range.

---

## 8. Artifacts

All under `q2_work/audit2/`:

- `code_copy/` — isolated scripts and regenerated `q2_analysis/`.
- `original_fail/` — unmodified scripts and their exact `E:`/missing-input
  failure logs and `.exit` codes.
- `logs/` — raw stdout/stderr and `.exit` codes for all three patched runs.
- `repro_compare.json` / `logs/compare_outputs.out` — 26-file comparison.
- `independent_behavior_audit.py`, `independent_behavior_results.json` —
  trial rebuild, model reproduction, identification models, AUC decomposition,
  penalty sensitivity, joint reproduction, bootstrap structure, Q3 check.
- `behavior_identification_extra.py`, `identification_extra_results.json` —
  call-indicator comparisons, within-call gradients, bootstrap tails.
- `acoustic_recheck.py`, `acoustic_recheck_results.json` — B1–B3 evidence.
- `acoustic_k_sensitivity.py`, `acoustic_k_sensitivity.json` — mod/tv joint
  distance ranges over the profile.
- `summary_tables.py`, `summary_tables.json` — consolidated headline, F-bin,
  calibration, Q3 marginal and track-cluster tables.
- `q2_audit_v2.md` — this report.

---

## 9. Caveats

- The 300-row acoustic unit has no replicate/recording identifier. The
  “correlated rows” statement rests on serial autocorrelation (lag-1 0.616
  mean, 0.651 median over 63 series) and cross-family row alignment, not known
  IDs.
- The Q3 comparison uses Q3's `B_flat_ref` coefficients (cluster-robust
  logits) at N=8, context-weighted over the observed call contexts; Q3's
  linear-distance specification differs from Q2's F-based one. The crossing
  distances are extrapolations. The null distance effects and the vocal
  direction are direct properties of the same data and are the load-bearing
  part of the comparison.
- The vocal call-only negative slope is driven by the 10 far trials at
  F<0.30 (9/10 vocalised). The magnitude is fragile; the conclusion that the
  pooled positive β_F is not identified as a within-call fidelity effect does
  not depend on that magnitude.
- The acoustic fixed-k sensitivity uses the committed 95% profile criterion
  and the profile grid capped at k=2.0; the true acoustic uncertainty may be
  larger, so the reported omitted-uncertainty ranges are lower bounds.
- The behavior bootstrap is conditional on the committed acoustic point
  estimate; the acoustic sensitivity is a separate fixed-k propagation, not a
  full joint bootstrap.
- `F` is assigned by call-type label (flat/mod/tv) and recorded distance; the
  28 playback tracks are not linked to the Data03–11 recordings, so the model
  assumes the population-level acoustic curve of that call type applies to
  every playback stimulus. Track-level acoustic differences are not modelled.
