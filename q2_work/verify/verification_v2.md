# Q2-V independent verification — corrected Q2 package (model_v2)

Verifier: sub-agent **Q2-V** (independent; did not write the package).
Date: 2026-11-30. Repo: `C:\Users\admin\Desktop\亚太杯\math`.
Interpreter: `C:\ProgramData\Anaconda3\python.exe` (Python 3.14.6, numpy 2.4.6, pandas 3.0.3, scipy 1.18.0, statsmodels 0.14.6).
Scope: `q2_work/model_v2/` and `q2_work/audit2/q2_audit_v2.md` (BL1–BL6, M1–M10). The original `q2 yazeli/` and raw data were read only. No package file was modified; all verifier scripts/outputs are under `q2_work/verify/`.

**Bottom line.** The package reproduces in 166.9 s (exit 0) with numerically exact CSVs; the acoustic point fits, 256 m evidence, behavior ORs/slopes, BIC/CV table, linked-distance statuses and joint-bootstrap bookkeeping all check out. **One blocker remains: the mod k-profile upper bound (4.1487) is a local-minimum artifact; the correct profile is unbounded to at least k = 50, exactly like tv.** The "mod reaches k≈4.1; two-voice is unbounded" statement is false. A major residual remains in BL2: the joint bootstrap refits the acoustic curve but keeps it pinned to the point k branch, so the mod/tv ridge uncertainty is still outside the joint behavior CIs.

---

## 1. Reproduction

Command run in an isolated copy (`q2_work/verify/rerun/q2_work/model_v2`, with a copy of `2026APMCM_C_Q1Q3/data` and `data_derived/q3_logit.csv`):

```text
C:\ProgramData\Anaconda3\python.exe -I q2_work/model_v2/run_all.py
```

* **Exit code 0; wall time 166.9 s** (`q2_work/verify/rerun/run_stdout.log`, last line "All outputs regenerated in 166.9 s").
* Full run: 2,000 acoustic draws/type, 1,000 expID and 500 track joint-bootstrap draws; figures and notes rebuilt. Nothing was skipped.
* All 26 CSV outputs compared value-by-value: **max |numeric Δ| = 5.68e-14** (`q2_behavior_joint_summary_v2.csv`); 0 for 22 of 26 files, including the 18 MB joint bootstrap, the 2,000-draw acoustic bootstrap, the 2,610-row replicate fit and the distance table. Differences in the remaining files are last-digit float repr in JSON strings and NaN/blank parsing, not values (`q2_work/verify/q2v/rerun_compare.csv`).
* `q2_model_notes_v2.md` is **byte-identical**; PDFs differ only at byte level (metadata; not content-checked).
* **Caveat (new, minor–major for reproducibility):** `upstream_model_count_check()` reads `<repo>/q2 yazeli/q2_analysis/q2_model_comparison.csv` (`q2_acoustic_v2.py:564-566`), a path outside the copied tree that `check_inputs()` does not test (`run_all.py:36-50`). In the isolated copy the run therefore rewrote `q2_claim_checks.csv` to "upstream q2_model_comparison.csv not found / not checked" while leaving the copied `q2_upstream_model_count_check.csv` untouched (stale). The notes are still byte-identical because the "16 distinct models" prose is hard-coded in `q2_write_notes_v2.py` (e.g. line 669), not derived from that check. The package is reproducible in a full checkout, but the claim check silently degrades in a clean isolated copy.

---

## 2. Independent recomputation

All verifier code is in `q2_work/verify/q2v/` and does not import `model_v2` (except `bootstrap_diag.py`, which was a diagnostic and did not complete; not used).

### 2.1 Acoustic layer

Composite rebuilt from Data03–11 as `tanh(mean arctanh(v))`; weighted four-parameter logistic refit to the seven distance means with my own multistart `scipy.optimize.least_squares`; crossings from the analytic inverse.

| Quantity | v2 | Independent | Δ / verdict |
|---|---|---|---|
| Composite fidelity, 6,300 cells | `q2_composite_v2.csv` | rebuilt | max |Δ| = **1.11e-16**, 0 NaN-mask mismatches |
| flat L / k / d50 | 0.1638513848 / 0.02243231243 / 74.75917384 | 0.1638513870 / 0.02243231270 / 74.75917333 | 2.1e-9 / 2.7e-10 / -5.1e-7 |
| mod L / k / d50 | 0.2300218603 / 0.02782976952 / 135.83554705 | 0.2300218602 / 0.02782976948 / 135.83556194 | -1.1e-7 / -3.8e-8 / **1.49e-5** |
| tv L / k / d50 | 0.2792297201 / 0.4402793372 / 131.33599498 | 0.2792297201 / 0.4402793378 / 131.33599029 | -7.3e-10 / 6.2e-7 / -4.7e-6 |
| 9 point distances (thresholds 0.5/0.6/0.7) | `q2_distance_table_v2.csv` | recomputed | max |Δ| = **2.50e-5 m** |
| Observed 256 m, flat | n=290, mean 0.176337, max 0.316886, >0.5 = 0 | identical | PASS |
| Observed 256 m, mod | n=300, mean 0.251254, max 0.385785, >0.5 = 0 | identical | PASS |
| Observed 256 m, tv | n=210, mean 0.279230, max **0.418639**, >0.5 = 0 | identical | PASS |
| flat k profile | 0.01622–0.04491 (grid points) | global fixed-k: 0.01565–0.04517 | consistent (grid-conservative) |
| **mod k profile** | **0.00823–4.1487** | **0.00826–>50** | **FAIL — see Blocker B1** |
| tv k profile | 0.00620–>50 | 0.00612–>50 | consistent; unbounded confirmed |
| Point support states | 9/9 `interior`, `observed_at_256`; `ci_high_censored` False 9/9; max point 144.65 m | replicated | no point row uses a 256 m bound |
| Acoustic bootstrap | 18,000/18,000 `interior`, `observed_at_256` | 18,000/18,000 | no out-of-range/failed draw |
| Same-estimator CI (2,000 v2 draws) | table equals percentiles of own CSV | exact for all 9 rows (Δ=0) | internally consistent |
| Same-estimator CI (my 1,000 draws) | see table below | endpoints within 0.33 m (flat/mod), 0.11 m (tv) | PASS with tv-width note |

Same-estimator 95% CI endpoints (percentile bootstrap, v2 2,000 draws vs my 1,000 draws, different seeds):

| Call/τ | v2 low | mine low | v2 high | mine high |
|---|---:|---:|---:|---:|
| flat 0.5 | 90.518 | 90.329 | 94.500 | 94.270 |
| flat 0.6 | 69.121 | 68.979 | 72.793 | 72.588 |
| flat 0.7 | 47.118 | 47.053 | 50.704 | 50.697 |
| mod 0.5 | 140.390 | 140.723 | 149.172 | 149.398 |
| mod 0.6 | 118.017 | 118.039 | 124.171 | 124.265 |
| mod 0.7 | 89.693 | 89.563 | 97.516 | 97.441 |
| tv 0.5 | 131.680 | 131.598 | 131.863 | 131.973 |
| tv 0.6 | 129.729 | 129.686 | 129.986 | 130.042 |
| tv 0.7 | 126.991 | 126.995 | 127.344 | 127.330 |

TV 0.5 width is 0.183 m (v2) vs 0.375 m (mine). The v2 width is consistent with a delta-method calculation from the 128 m mean sampling SE (0.00269 / |dF/dd| = 0.0505 m → 0.198 m interval), so the v2 interval is plausible; my free-k refit drifts slightly along the exactly flat ridge (k range 0.4387–0.4418), which inflates my width. Endpoints still agree within 0.11 m. The mechanism was not fully verified (diagnostic aborted, see §7), so this is a note, not a finding against v2.

### 2.2 Behavior layer

F rebuilt from my own acoustic point estimates; controls F=0; `group_z = z(log(1+N))` over all 278 rows; IRLS with ridge 1e-5 and CR1 covariance by expID, independently implemented and cross-checked with `statsmodels.GLM(...).fit(cov_type="cluster", groups=expID)`.

| Quantity | v2 | Independent | Verdict |
|---|---|---|---|
| Structure | 278 rows / 139 expIDs; 139 call + 139 control; tv 58 / flat 48 / mod 33; 28 tracks; contexts 130/76/72 | identical | PASS |
| Response rates call vs control | vocal 76/139 vs 5/139; head-up 55 vs 13; approach 23 vs 0 | identical | PASS |
| Call F support | min 0.211358, max 0.855388, 23 distinct; tv 52/58 at 0.767204, 3 distinct | identical | PASS |
| Vocal call-vs-control OR (no-F) | **48.1362 [17.1259, 135.2975]** | 48.1362 [17.1259, 135.2975]; statsmodels 48.1367 | PASS |
| Head-up call-vs-control OR (no-F) | **6.586996 [3.5498, 12.2227]** | 6.586996 [3.5498, 12.2227]; statsmodels 6.587011 | PASS |
| Vocal within-call β_F | **-1.606709 (SE 1.222444, p 0.188731)** | -1.606709 (1.222444, 0.188731); statsmodels -1.606734 | PASS |
| Head-up within-call β_F | **2.325405 (SE 1.271940, p 0.067514)** | 2.325405 (1.271940, 0.067514); statsmodels 2.325440 | PASS |
| Approach within-call β_F | **4.980332 (SE 2.696061, p 0.064709)** | 4.980332 (2.696061, 0.064709); statsmodels 4.980579 | PASS |
| BIC, 12 model rows | `q2_behavior_models.csv` | recomputed | max |ΔBIC| **4.0e-11** |
| CV log-loss / AUC, 12 rows | `q2_behavior_models.csv` | LOEO by expID recomputed | max |Δlog-loss| **1.2e-13**; AUC Δ exactly 0 |
| Vocal no-F vs shipped | ΔBIC **-27.371070** (224.6771 vs 252.0482) | -27.371070 | PASS |
| Vocal indicator+F vs shipped | ΔBIC -23.447025 (228.6011 vs 252.0482) | -23.447025 | PASS |
| Head-up / approach no-F vs shipped | +3.006061 / +6.073649 | identical | PASS |
| Distance-matched sensitivity | 49 pairs / 98 rows; vocal F slope -5.0806 p=0.0211; head-up -0.4660 p=0.8013; approach 3.9438 p=0.3840 | identical | PASS |
| Pair distance mismatch | **90/139** differ, 49 matched, median gap 20 m, max 150 m | identical | PASS |
| Pair group mismatch | 2/139 (expID 42, 66) | identical | PASS |

### 2.3 Linked-distance statuses and joint bootstrap

* Vocal: 27/27 shipped rows `presentation_status = withdrawn_vocal_control_anchor`; 27/27 call-indicator rows `status = not_estimable_nonpositive_fidelity_slope`, `presentation_status = not_estimable_within_call_model`. Head-up and approach call-indicator rows: 27/27 each `model_dependent_weak_within_call_fidelity_association`. No presentation status contains "primary".
* Joint bootstrap CSV: **81,000 rows** = 108 groups × (1,000 expID draws or 500 track draws). Every group contains every draw ID 0..n-1 exactly once (`groups_with_missing_or_dup_draws = []`).
* State totals sum to 81,000: estimated 56,166; `not_estimable_nonpositive_fidelity_slope` 12,267; `below_acoustic_floor` 10,601; `distance_above_200m` 1,966; `above_acoustic_ceiling` 0; `distance_below_5m` 0; fit failures 0.
* All 108 summary rows: `n_draws`, `valid_fraction`, all state counts, `ci_low/high`, in-range bounds and censored flags independently recomputed with the stated interval-censored rule — **0 mismatches**. `q2_draws` are never silently dropped; non-estimable states are counted and the exclusion is documented in `ci_rule` (notes line 142).
* Summary point distances equal the linked-table median rows for all 108 groups (0 mismatches).
* Acoustic draws are shared within a draw (one per call type) and their k is **branch-pinned**: tv 0.4115–0.4625, mod 0.0211–0.0360, flat 0.0214–0.0242 (expID unit). This is the BL2 residual below.

### 2.4 Claim reconciliation

| Claim | Verdict | Computed evidence |
|---|---|---|
| 16 distinct models, not 17 | **PASS (precise wording needed)** | Upstream file has 17 rows and 17 model names per call type; flat/mod have 16 unique AICc curves, tv 14. `logistic3_anchor` and `logistic3_upper1` are the same functional form `L+(1-L)/(1+exp(k(d-d50)))`, differing only in `d50=1+exp(·)` vs `exp(·)`; identical SSE/AICc to 1e-12 (flat AICc -41.37352663783516 both; mod -34.65391829571914 vs -144; tv -27.065413892385 vs -381). 16 distinct fitted families is defensible. |
| Complete-case = equal-weight | **PASS** | 6,300 rows; 450 all-family-missing; 5,850 comparable; max |Δ| = **0.0**; NaN masks identical (`q2_complete_vs_equal_check.csv`; independently rebuilt). Not a distinct sensitivity. |
| 90/139 distance mismatches | **PASS** | 90 differ, 49 matched, median 20 m, max 150 m. |
| Q3 direct distance ORs | **PASS** | any 0.996924 (p 0.4584); vocal 1.004953 (p 0.2240); head-up 0.989279 (p 0.0651); approach 0.988143 (p 0.1653). Matches 0.997/1.005/0.989/0.988. |
| Q3 call-type nulls | **PASS** | Among calls (any): mod vs flat OR 1.1713 p 0.7321; tv vs flat 1.5214 p 0.3348. Notes quote 1.17/0.73 and 1.52/0.33. |
| Six-candidate CV "CV preferred F+group for all three" | **UNVERIFIED** | The v2 CSV only stores BIC for the six upstream candidates; I did not re-run the six-candidate CV. Not load-bearing for any headline. |

---

## 3. BL / M closure table

Severity as in the audit: blocker = a reported number/claim is wrong or unsupported as stated.

| ID | Audit issue | Status in v2 | Verdict | Evidence |
|---|---|---|---|---|
| **BL1** | β_F is not a fidelity effect; F=0 control anchor | Call indicator + call-only models added; no-F ORs reported; vocal distances withdrawn; shipped β_F explicitly relabelled | **PASS** | ORs 48.14/6.59 and slopes -1.61/2.33/4.98 verified; ΔBIC 27.37; `q2_behavior_models.csv:2-13`; notes 109-113 |
| **BL2** | Joint distances omit acoustic uncertainty; silent truncation | Truncation fixed (all draws kept, explicit states). Acoustic curve is refitted in each joint draw, **but** the focused fit is pinned to the point k branch, so the mod/tv ridge is not propagated; joint CIs remain branch-conditional. | **PARTIAL** | `q2_behavior_v2.py:513-545`, `q2_v2_common.py:256-284`; joint acoustic k ranges tv 0.4115-0.4625, mod 0.0211-0.0360 vs profiles 0.0062->50 / 0.0082->50. Notes §5 does not state the branch condition; §10 only says the profile/model-form ranges are the honest acoustic statements. |
| **BL3** | Distances conflict with Q3 direct model | Reconciliation table added; Q3 ORs/p-values quoted; Q2 distances labelled projections/model-dependent; vocal withdrawn/not estimable | **PASS** | notes 155-168, 201, 209; `q2_behavior_link_reconciliation.csv` |
| **BL4** | tv "≥256 m" interval is a missing-256 extrapolation artifact | Withdrawn; 256 m observed n=210, max 0.419, no value >0.5; point support `observed_at_256`; refit extrapolations labelled separately | **PASS** | notes 16, 38-60; `q2_distance_table_v2.csv` lines 8-10; observed stats reproduced |
| **BL5** | Point and interval from different estimators | Same weighted distance-mean estimator for point and CI; old per-replicate refits relabelled a spread | **PASS** | notes 35; table CI equals own bootstrap percentiles exactly (9/9); independent endpoints agree ≤0.33 m |
| **BL6** | tv and mod k unidentifiable | tv handled (0.0062->>50). **mod upper bound 4.1487 is a local-minimum artifact; correct profile is 0.0082->>50.** | **FAIL (blocker)** | `q2_profile_k_detail.csv:317-318`: at k=4.1487 SSE=0.007071 (inside); at the very next grid k=4.39017 SSE jumps to 0.048494 (outside criterion 0.023766). Independent global fixed-k fit at k=4.39017 gives SSE 0.007072; at k=50 gives 0.007533 (inside). `q2_selected_parameters_v2.csv:3` and notes 67/70 claim "0.0082 to 4.1"/"mod reaches k≈4.1". |
| M1 | Hard-coded primary behavior model | 4 models fitted, BIC/CV and identification statuses reported; shipped model no longer presented as the identified fidelity model | **PASS** | `q2_behavior_models.csv`; notes 88-113 |
| M2 | Cluster structure ignored in BIC | `bic_cluster_expid` (ln 139 penalty) reported alongside row BIC; likelihood still row-level | **PARTIAL (minor)** | `q2_behavior_v2.py:271-274`; notes do not discuss the approximation |
| M3 | 90/139 distance mismatches undocumented | Documented in §7 and claim checks | **PASS** | notes 172, 195; `q2_data02_claim_checks.csv` |
| M4 | Status labels conflate failure modes | Distinct `below_acoustic_floor`, `above_acoustic_ceiling`, `distance_below_5m`, `distance_above_200m`, `not_estimable_nonpositive...` | **PASS** | `q2_behavior_v2.py:395-437`; joint summary 28 columns |
| M5 | Model-form band omits AICc-best anchored model | Anchored logistic3 included in `q2_model_form_distances_v2.csv` and in model-form ranges (tv 173.05, mod 158.335, flat 92.455) | **PASS** | notes 84; model-form table rows |
| M6 | Complete-case sensitivity is a no-op | Reported as "not a distinct sensitivity", max |Δ|=0 | **PASS** | `q2_claim_checks.csv:2`; notes 194 |
| M7 | `right_censored` flag conflates failure modes | Old flag gone; point support state and refit boundary state separated | **PASS** | `q2_distance_table_v2.csv` headers/rows |
| M8 | Acoustic "bootstrap" does not resample | True replicate-level resampling for the same-estimator CI; per-replicate refits relabelled a spread | **PASS** | `q2_acoustic_v2.py:199-260`, `:266-318`; notes 35 |
| M9 | F(1)=1 boundary violated | Primary logistic4 still has F(1)=0.858/0.847/0.823, but the anchored model is reported as a sensitivity inside the model-form band; no explicit justification of the primary choice | **PARTIAL (minor)** | notes 84; model-form table |
| M10 | Fidelity slope forced equal across call types | Explicitly stated as a modelling assumption; Q3 call-type nulls cited | **PASS** | notes 209 |

### New issues found

| ID | Severity | Issue |
|---|---|---|
| **N1** | **Blocker** | Mod k-profile upper bound is a local-minimum artifact (BL6). The reported k interval and "mod reaches k≈4.1; tv unbounded" contrast are wrong; correct mod profile is 0.0082 to >50. Practical distance-range impact is small (mod 0.5 low 128.117 vs true 128.007; mod 0.7 high 127.730 vs true 127.974), but the stated uncertainty quantity is wrong. |
| **N2** | **Major** | BL2 residual: joint-bootstrap acoustic refit is branch-pinned; joint CIs do not include the mod/tv k-ridge uncertainty. The tv joint CIs remain very narrow (e.g. shipped flat expID [131.39, 133.58]) while the tv acoustic k profile alone spans 128.2-204.1 at F=0.5. The notes do not state that the joint CIs are conditional on the chosen k branch. |
| **N3** | **Minor–major** | Isolated-copy reproduction cannot regenerate the upstream-model claim; the missing path is not in `check_inputs()`, and a copied stale `q2_upstream_model_count_check.csv` remains. Notes are static templates, so they stayed byte-identical even though the check was skipped. In a full checkout this self-heals; in a clean copy it does not. |
| **N4** | **Minor** | The 9 same-estimator acoustic CIs use an estimator defined by tie-breaking to the old committed k branch. The tv interval (0.18 m wide) is a branch-conditional interval, not a statement of total uncertainty; notes §10 does caveat this and reports the k-profile/model-form ranges. |
| **N5** | **Minor** | Profile-implied distance ranges inherit the mod k bug: mod 0.5 low 128.117 vs global 128.007; mod 0.7 high 127.730 vs global 127.974 (≤0.25 m). The acoustic point distances themselves are unaffected (≤2.5e-5 m). |
| **N6** | **Minor** | `q2_behavior_linked_distances_v2.csv` raw `status` says `estimated` for the 27 withdrawn vocal shipped rows; only `presentation_status` says withdrawn. The text is clear, but a reader extracting the status column alone could misread it. |
| **N7** | **Minor** | M2: `bic_cluster_expid` uses ln(139) as the penalty but still treats 278 correlated rows as independent in the likelihood; the approximation is not described in the notes. |
| **N8** | **Minor** | M9: the primary model's F(1)=0.858/0.847/0.823 remains below the anchoring reference; the anchored model is included as a sensitivity, but the primary choice is not explicitly justified. |

---

## 4. Red-line table

| # | Red line | Verdict | Evidence (file:line + quote / computed value) |
|---|---|---|---|
| 1 | Any "≥256 m" right-censoring claim | **PASS** | The phrase appears only in withdrawal statements: `q2_model_notes_v2.md:16` "The old '≥256 m right-censored' interval is withdrawn."; `:201` "so the old '≥256 m right-censored' claim is withdrawn."; `q2_write_notes_v2.py:133,717`. No active claim. `q2_distance_table_v2.csv` 9/9 point rows `point_status=interior`, `point_support_state=observed_at_256`, `ci_high_censored=False`; max point 144.65 m; acoustic bootstrap 18,000/18,000 `interior`/`observed_at_256`. |
| 2 | Treating β_F as a fidelity effect without a call indicator | **PASS** | `q2_behavior_models.csv:2,6,10` fidelity status `not_identified_as_fidelity_effect_control_anchor`; notes `:113` "The shipped β_F values (vocal 4.14, heads-up 2.71, approach 6.33) must not be read as fidelity effects." Identified within-call slopes come from call-only/indicator models (`q2_behavior_models.csv:5,9,13`). |
| 3 | Presenting vocal linked distances as estimable | **PASS** | Notes `:19` "Withdrawn: all vocal behavior-linked distances"; `:138` "Vocal call-indicator distances are not estimable (nonpositive within-call slope), not merely uncertain." CSV: 27/27 vocal shipped rows `withdrawn_vocal_control_anchor`; 27/27 vocal call-indicator rows `not_estimable_within_call_model`. Minor caveat N6 (raw status column says `estimated` but presentation status is withdrawn). |
| 4 | Presenting head-up/approach linked distances as primary | **PASS** | Notes `:19` "No behavior-linked distance is a primary result."; `:138` "model-dependent projections ... not measured behavioral ranges"; `:197` "joint distances are projections, not measured behavioral ranges". 0/162 CSV rows have "primary" in `presentation_status`. |
| 5 | Claiming call-type differences that Q3 does not support | **PASS** | Notes `:168` "Q3 also finds no call-type differences among calls (mod vs flat OR 1.17, p=0.73; tv vs flat OR 1.52, p=0.33)"; `:209` "The call-type ordering ... is therefore a modelling assumption ..., not a tested call-type effect." Verified Q3 values 1.1713/0.7321 and 1.5214/0.3348. |
| 6 | Claiming 17 models or complete-case as a distinct sensitivity | **PASS** | Notes `:193` "16 distinct models, not 17"; `:194` "It is not a distinct sensitivity."; `q2_claim_checks.csv:2` complete-case status "not a distinct sensitivity"; `:3` "17 rows = 16 distinct models (logistic3_anchor = logistic3_upper1)". Independently verified. |
| 7 | Silently dropping out-of-range bootstrap draws | **PASS** | `q2_behavior_joint_bootstrap_v2.csv` 81,000/81,000 rows; every group has all draw IDs exactly once; state total 81,000; summary reports `n_draws`, `valid_fraction`, all state counts and interval-censored bounds/flags, independently reproduced with 0 mismatches. Notes `:142` "All draws, including non-estimable ones, are in ...; ... the CI is never silently truncated." The nonpositive-slope draws are excluded from quantiles but explicitly counted and documented (`q2_behavior_v2.py:823-828`), so not silent. |

---

## 5. Prioritized issue list

### Blocker
1. **N1 / BL6 — mod k-profile upper bound is wrong.** `q2_selected_parameters_v2.csv:3` says `k_profile_interval = 0.0082 to 4.1`; `q2_profile_k_v2.csv:3` says `k_high=4.148700895706621`, `k_high_unbounded=False`; notes `:67` repeats "0.0082 to 4.1" and `:70` says "mod reaches k≈4.1; two-voice is unbounded above". The v2 profile's own detail shows a discontinuity at the next grid point: `q2_profile_k_detail.csv:317` (k=4.1487) SSE 0.007071 inside, `:318` (k=4.39017) SSE 0.048494 outside. An independent global fixed-k weighted fit (linear in L,U for fixed k, 18,500-point d50 grid) gives SSE 0.007072 at k=4.39017 and 0.007533 at k=50, both well inside the 0.023766 criterion. Correct statement: **mod k profile 0.0082 to >50 (unbounded at the grid boundary), like tv.** Cause: `fit_fixed_k` (`q2_acoustic_v2.py:324-375`) starts every k at the point-estimate theta and never restarts d50, so it flips to a worse local minimum at k≈4.39.

### Major
2. **N2 / BL2 — joint behavior CIs remain conditional on the acoustic k branch.** `acoustic_draw` (`q2_behavior_v2.py:513-545`) calls `fit_logistic4_focused` with the point theta; that estimator (`q2_v2_common.py:256-284`) tie-breaks to the closest-to-theta solution on the exact ridge. Joint acoustic k ranges are tv 0.4115-0.4625, mod 0.0211-0.0360, vs acoustic profiles 0.0062->50 and 0.0082->50. The truncation problem is fixed, but the dominant acoustic uncertainty for mod/tv is not in the joint CIs; notes §5 does not state this condition (only §10 mentions the ridge for the acoustic distances).

### Minor
3. **N3 — isolated reproduction of the upstream-model claim.** `q2_acoustic_v2.py:564-566` reads `q2 yazeli/q2_analysis/q2_model_comparison.csv`; `run_all.py:36-50` does not check it. In the isolated copy `q2_claim_checks.csv` says "not checked" and the copied `q2_upstream_model_count_check.csv` is stale. Notes are static templates and stay byte-identical.
4. **N4 — tv same-estimator CI is branch-conditional and very narrow (0.18 m).** Disclosed in notes §10; endpoints match my independent bootstrap within 0.11 m; width difference is a note, not a proven defect.
5. **N5 — profile distance ranges inherit the mod k bug** by ≤0.25 m at the affected bounds.
6. **N6 — raw `status=estimated` on withdrawn vocal shipped rows**; presentation status is explicit.
7. **N7 — cluster BIC approximation** (ln 139 penalty on a row-level likelihood).
8. **N8 — anchored-model justification** (M9) not explicit.

### UNVERIFIED
* The six-candidate CV claim "CV preferred F+group for all three" (no six-candidate CV output in v2).
* The detailed mechanism of the tv same-estimator width difference (diagnostic did not complete; delta-method check supports v2's width).

---

## 6. Acceptance checklist

* **≥8 headline numbers independently recomputed:** yes — 24+ (composite, 3 parameter sets, 9 crossings, observed 256 ×3, 4 k-profile boundaries, 9 CI endpoints, 2 ORs, 3 within-call slopes, 12-row BIC/CV table, ΔBIC, 90/139, complete-case, Q3 ORs).
* **BL1–BL6 explicitly adjudicated:** PASS, PARTIAL, PASS, PASS, PASS, **FAIL** (BL6).
* **Red lines explicitly PASS/FAIL:** all 7 PASS, with quotes/file:line.
* **Blockers:** 1 (mod k-profile upper bound). **Biggest discrepancy:** reported mod k upper bound 4.1487 vs true >50; the package's own profile detail proves the discontinuity, and a global fixed-k refit proves the better solution exists.

---

## 7. Artifacts

* `q2_work/verify/rerun/` — isolated full run; `run_stdout.log` (exit 0, 166.9 s), regenerated `q2_work/model_v2/`.
* `q2_work/verify/q2v/acoustic_independent.py/.out/.json` — composite, point fit, k profile, 1,000-draw bootstrap, censoring checks.
* `q2_work/verify/q2v/profile_global2.py/.out/.json` — global fixed-k profile with constraint handling (mod/tv unbounded).
* `q2_work/verify/q2v/behavior_independent.py/.out/.json` — F rebuild, ORs/slopes, BIC/CV, linked statuses, statsmodels cross-check.
* `q2_work/verify/q2v/joint_check.py/.out/.json` — 81,000-row joint-bootstrap integrity and independent interval-censored quantiles.
* `q2_work/verify/q2v/claims_check.py/.out/.json` — 16 models, complete-case, pair mismatch, Q3.
* `q2_work/verify/q2v/compare_rerun.py/.out`, `rerun_compare.csv` — reproduction comparison.
* `q2_work/verify/q2v/inspect_v2.py/.out` — v2 table summary.
* `q2_work/verify/q2v/bootstrap_diag.py/.out` — aborted diagnostic (no result; not used).
