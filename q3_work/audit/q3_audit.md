# Q3 Audit (2026 APMCM Problem C, Problem 3) — Q3-A

- Date: 2026-11-29
- Auditor: Q3-A (independent reproduction and method audit)
- Environment: `C:\ProgramData\Anaconda3\python.exe` (Python 3.14.6; numpy 2.4.6, pandas 3.0.3, scipy 1.18.0, statsmodels 0.14.6, matplotlib 3.11.0; **no lifelines**)
- Data: `2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv` (278 x 40)
- Code: `2026APMCM_C_Q1Q3/code/q3_response.py` (488 lines), `config.py`
- Committed outputs: `2026APMCM_C_Q1Q3/data_derived/q3_{rate,logit,presp,combo,latency,pred}.csv`
- Paper: `2026APMCM_C_Q1Q3/paper_sections/05_q3.tex`
- All audit artifacts are under `q3_work/audit/`; no tracked file was modified.

---

## 1. Verdict

**The committed Q3 numbers are numerically sound; the committed Q3 pipeline is not reproducible as shipped, and one committed table (`q3_latency.csv`) implements a different responder definition than the one stated in the notes and paper.**

- `q3_response.py` exits **1** in the stipulated environment, during the `q3_presp` bootstrap (`q3_response.py:192` -> `:49`), after writing only `q3_rate.csv` and `q3_logit.csv`.
- 8 of 200 bootstrap replicates produce a singular Hessian (first at the ninth replicate, 0-based index 8: all 36 resampled `searching` call trials responded, complete separation of the context coefficient). A BFGS fallback on those 8 replicates reproduces the committed `q3_presp.csv` to <5e-7 on `p_resp` and 2.1e-5 on `ci_low`: the committed values are correct, the code is brittle.
- `q3_rate`, `q3_logit`, `q3_combo` and `q3_latency` reproduce exactly (logit to 5e-13 float noise). `q3_pred` cannot run because `lifelines` is absent, but an independent Weibull AFT reproduces its medians to 6 ms.
- `q3_latency.csv` defines "responder" as latency non-missing, not `YesNo = 1`. It includes 5 approach non-responders and 2 vocal non-responders, contradicting `q3_notes.md` item 2 and the paper's "conditional on responding"; approach `n_events` is 28 instead of 23 and one cell median changes from 5.0 s to 19.5 s.
- The paper's key numbers (rates, McNemar p, pooled OR, call-type ORs, combo percentages, AFT table) are traceable and independently verified. The paper's Figure F7, however, uses an invented 10 s censoring time while the text explicitly says the censoring time is unknown.

Reproduction details: `q3_work/audit/q3_repro_diff.md`.

---

## 2. Data integrity

Source: `2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv`; script and full output: `q3_work/audit/scripts/data_integrity.py`, `q3_work/audit/logs/data_integrity.txt`.

### 2.1 Structure and coding

| Check | Result |
|---|---|
| Shape | 278 rows x 40 columns (matches task statement) |
| expID | 139 unique; exactly 2 rows per expID; 0 duplicate (`expID`, `Type`) |
| Pairing | 139 call + 139 control; every expID has exactly one of each |
| `Type` x `CallType` | call: 48 flat / 33 mod / 58 tv; control: 139 literal `"control"` |
| `Type` vs `CallType` | fully redundant for control rows (`CallType="control"`); do not enter both in one model (README lines 46-49 notes this) |
| Context | after 72 rows (36 expIDs), commuting 130 (65), searching 76 (38); matches paper `02_data.tex:69` |
| Distance | 13 levels 5-200 m (not 4-256; see issue M7) |
| Npenguins | 1-40, median 8, mean 10.76 |
| Key-column NaNs | none in `Type`, `CallType`, `Context`, `Distance`, `Npenguins`, `PlaybackTrack`, `Date`, four Yes/No columns |
| Response consistency | `ResponseYesNo == max(HeadsUpYesNo, VocalYesNo, ApproachYesNo)` in **278/278** rows |

Component response counts (call/control): any 90/18, heads-up 55/13, vocal 76/5, approach 23/0. These are the rates in `q3_rate.csv` (64.7/12.9, 39.6/9.4, 54.7/3.6, 16.5/0.0).

### 2.2 Response flags versus latency fields (a second inconsistency, beyond the 4 vocal rows)

| Behaviour | `YesNo=1` | latency non-missing | mismatch rows | What the mismatch is |
|---|---:|---:|---|---|
| Heads-up | 68 | 68 | 0 | consistent; 9 zeros (8 call + 1 control) |
| Vocal | 81 | 85 | 4 | `VocalYesNo=0` but `VocalNcalls>=1` and `VocalLatency` present |
| Approach | 23 | 28 | 5 | `ApproachYesNo=0`, `ApproachDuration=0`, `ApproachRelDist=0`, but `ApproachLatency` present (3-13 s) |

The 4 vocal rows are the ones already disclosed in `q3_notes.md:17-19`: expID 34 (control, searching 80 m, 2 calls), 80 (control, after 80 m, 4 calls), 136 (call tv, after 50 m, 1 call), 160 (call tv, searching 40 m, 2 calls). They are the only rows where `VR1` is non-null while `VocalYesNo=0` (85 VR1 non-null = 81 vocal responders + these 4).

The 5 approach rows are **not disclosed anywhere** in the package. They are all natural-call rows:

| expID | CallType | Context | Distance | ApproachLatency (s) | ApproachYesNo | ApproachDuration | ApproachRelDist |
|---:|---|---|---:|---:|---:|---:|---:|
| 25 | tv | commuting | 80 | 8.0 | 0 | 0 | 0.0 |
| 53 | tv | after | 20 | 5.0 | 0 | 0 | 0.0 |
| 80 | flat | after | 100 | 13.0 | 0 | 0 | 0.0 |
| 129 | tv | commuting | 20 | 3.0 | 0 | 0 | 0.0 |
| 130 | tv | commuting | 80 | 11.0 | 0 | 0 | 0.0 |

These are clearly non-approach trials (duration and relative distance are zero). `run_c05` nevertheless treats them as vocal/approach "events" because it selects on `~isna(latency)` (`q3_response.py:309`) rather than `YesNo==1`. Consequences are quantified in issue **B2**.

Heads-up zeros: `HeadsUpLatency==0` occurs 9 times (expIDs 15, 20, 33 call, 33 control, 46, 62, 67, 73, 150), i.e. 8 call zeros and 1 control zero. Only the 8 call zeros enter the C06 AFT; the control row is excluded by `Type=="call"`.

### 2.3 Pair covariates: Distance is not matched within 90/139 pairs

This is the largest undocumented data-integrity finding in Data02.

| Covariate | Pairs mismatching (call vs control) | Detail |
|---|---:|---|
| Context | 0 / 139 | identical |
| Date | 0 / 139 | identical |
| **Distance** | **90 / 139** | median absolute gap 20 m, max 150 m; 52 pairs call closer, 38 call farther, 49 equal |
| Npenguins | 2 / 139 | expID 42: 5 vs 3; expID 66: 6 vs 10 |

- Call mean distance 77.1 m (median 80); control mean 83.6 m (median 80). Paired t-test of the gap: p=0.076; KS test of the two marginal distance distributions: p=0.866.
- The mismatch is not a simple within-date permutation: per-date multisets of call and control distances differ on all 12 dates.
- It is not documented in `README.md` (the "两个陷阱" section, lines 46-49, does not mention it), in `q3_notes.md` items 1-8, or in `05_q3.tex`. `02_data.tex:67-72` instead describes the data as a paired design and says trials are "nested in ... distance", which is misleading for a within-pair comparison.
- Impact: the McNemar test and its paired bootstrap CI ignore distance. For heads-up, the pair-level response difference correlates with the call-minus-control distance gap (r=-0.187, p=0.027; any r=-0.109, p=0.204; vocal r=-0.109, p=0.202; approach r=-0.064, p=0.453).
- Split by pairing: in the 49 distance-matched pairs the any-response risk difference is +0.510 (McNemar p=1.6e-6), heads-up +0.204 (p=0.0064), vocal +0.551 (p=1.1e-7), approach +0.184 (p=0.0039). In the 90 mismatched pairs the corresponding differences are +0.522 (p=1.4e-14), +0.356 (p=1.9e-8), +0.489 (p=1.3e-12), +0.156 (p=1.2e-4). The heads-up effect is visibly inflated in mismatched pairs (+0.356 vs +0.204), consistent with the correlation above, but remains significant in matched pairs.
- A paired, distance-adjusted conditional logistic model (X = Type + Distance, groups = expID) still gives a strong Type effect: any OR 35.68 [8.75, 145.53], p=6.3e-7; heads-up 18.52 [4.43, 77.39], p=6.3e-5; vocal 35.50 [8.62, 146.24], p=7.7e-7. This is a conditional (discordant-pair) estimand, not directly comparable to the marginal pooled OR 16.05, but it shows the qualitative conclusion is robust.
- Verdict: **major** issue, not a blocker for the main conclusion, but the "paired design" claim and the heads-up effect size must be qualified, and a distance-adjusted sensitivity should be reported.

### 2.4 Missingness and zero-event cells

| Variable | Call NaN / observed | Control NaN / observed |
|---|---|---|
| `HeadsUpLatency` | 84 / 55 | 126 / 13 |
| `VocalLatency` | 61 / 78 | 132 / 7 |
| `ApproachLatency` | 111 / 28 | 139 / 0 |
| `HeadsUpDuration`, `VocalNcalls`, `ApproachDuration`, `ApproachRelDist` | 0 NaN (zero-filled for non-responders) | 0 NaN |

Heads-up events/trials at the three prediction distances (call trials only), from `logs/data_integrity.txt`:

| Call type | 50 m | 100 m | 150 m |
|---|---|---|---|
| flat | 3/4 | 5/14 | **0/3** |
| mod | 6/8 | **0/5** | **0/3** |
| tv | 3/9 | 4/11 | 1/2 |

The three zero-event cells in `q3_pred.csv` (flat 150 m, mod 100 m, mod 150 m; 3, 5, 3 trials) are exactly these cells. Across all call-type x distance cells there are 9 zero-event cells for heads-up, 5 for vocal, 17 for approach; approach is the most sparse behavior (23 events over 139 call trials).

`q3_latency.csv` is internally consistent with its own definition: `n_events + n_censored == n_trials` for all 27 behavior x call-type x context cells (max discrepancy 0). That does not validate the responder definition (B2).

### 2.5 Playback tracks, dates, distances

- `PlaybackTrack` has **29 unique strings**, but one is the literal `"control"` used on all 139 control rows. There are **28 genuine natural-call playback tracks**: 11 flat, 7 mod, 10 tv. No track spans more than one call type. Call trials per track range 1-10 (median 5); expIDs per track 1-10 (median 5). Thus the plan's "29 tracks" overstates the number of genuine playback tracks; track-level clustering has 28 clusters (G3).
- Dates: 12 dates (`06/06/2022` through `28/06/2022`), 4-20 expIDs per date (rows per date 8-40). Per-date expID counts, in calendar order: 9, 12, 7, 14, 4, 9, 14, 20, 16, 4, 16, 14 (sum 139). Each expID occurs on exactly one date. Track and date are partially crossed.
- Distance: 13 levels 5, 10, 20, 30, 40, 50, 60, 70, 80, 100, 120, 150, 200 m. Call/control counts differ at almost every level (e.g. 40 m: 12 call / 7 control; 100 m: 30 / 22; 150 m: 8 / 8; 200 m: 5 / 12). This is the same imbalance as 2.3. Call trials at 50/100/150 m are 21/30/8, with any-response events 15/16/6.

### 2.6 Other data-quality observations

- **Duration ceiling at 60 s:** `HeadsUpDuration` equals 60 s in 4/55 call heads-up responders and `ApproachDuration` equals 60 s in 7/23 call approach responders; both variables max out at exactly 60. This looks like an observation/recording cap. Any intensity model for durations (Q3-B G2) should treat 60 s as censored or test sensitivity; the existing notes treat durations as ordinary continuous summaries (`q3_notes.md:43-46`).
- **VR columns:** VR1-VR19 are non-null in 85 rows (81 vocal responders + the 4 inconsistent rows); counts decline from VR1=85 to VR19=1. No Q3 analysis uses them (G4).
- **Intensity summaries verified:** among call responders, `HeadsUpDuration` median 22.0 [14.0, 34.5] s (n=55), `VocalNcalls` median 3 [2, 5] (n=76), `ApproachDuration` median 32.0 [26.0, 60.0] s (n=23). These match `q3_notes.md:43-46` exactly. Control responders: heads-up n=13 median 12 s; vocal n=5 median 1 call; approach n=0.

---

## 3. Code and method audit

Line references are to `2026APMCM_C_Q1Q3/code/q3_response.py`.

### 3.1 McNemar exact test and risk-difference CI — correct

- Pairing: `call` and `control` are indexed by `expID`, intersected and sorted (`:61-63`). Here the intersection is all 139 pairs; the code would silently drop unpaired IDs if any existed (none here).
- Discordant pairs: `b = call yes & control no`, `c = call no & control yes` (`:75-76`); `n_disc = b + c` (`:77`).
- p-value: `binomtest(b, n_disc, 0.5)` (`:78`), i.e. exact two-sided binomial (McNemar exact). Correct.
- Risk difference: `call_rate - control_rate` (`:73`). CI: 1000 bootstrap resamples of expIDs, with both rates computed on the same resample (`:84-89`), so the CI is paired. Correct in construction (percentile, 1000 reps; not an exact CI).
- Independent recomputation matches to 2.6e-26 in p and 8.3e-17 in risk difference; discordant counts match exactly (Section 5).
- Caveat: the test ignores the within-pair distance gap (2.3), and 1000 bootstrap reps is modest. Neither changes the qualitative conclusion.

### 3.2 Cluster-robust logistic regression — correct, with sparse-data caveats

- `fit_logit` (`:48-53`) uses `cov_type="cluster"` with `groups = expID`. Each expID contributes both its call and control row, so both rows are in the same cluster. Correct for the paired design.
- Model A (`:132-133`) is `ResponseYesNo ~ Type + Context + Distance + Npenguins`, the formula the plan asks about. Model B (`:136-141`) replaces `Type` with 4-level `CallType` (control/flat/mod/tv); because control rows carry `CallType="control"`, this is an equivalent parameterisation that estimates call-type-specific contrasts vs control and vs flat. No redundant `Type + CallType` model is fitted (correct; they are collinear).
- All ten fitted logit models converged in the audit (`logs` from `scripts/check_models.py`; likelihood iterations 6-7). The one `ConvergenceWarning` in the end-to-end run came from a bootstrap replicate, not from a reported model.
- Cluster count is 139, not 278. `n_obs` is reported (`:120`) but the number of events is not, which matters for sparse outcomes.
- Sparse-data caveat: control events are 18 (any), 13 (heads-up), 5 (vocal). The vocal control-reference OR is 52.1 [14.9, 181.9] on 5 control events; no Firth/penalised logistic is used, so effect sizes may be biased away from 1. This is a minor/major reporting caveat, not an error.
- No interactions (e.g. Type x Distance, CallType x Distance) and no nested-model comparison are fitted (G7).

### 3.3 Approach complete separation — handled by call-only model, no Firth

- `ApproachYesNo` is 23/139 in call trials and 0/139 in controls, i.e. complete separation of `Type`.
- The code fits the approach model on call rows only (`:143-147`), with `CallType` (flat reference) + Context + Distance + Npenguins. No Firth/penalisation is used; the plan's risk table mentioned "Firth/惩罚" (`Q3_PLAN.md:121`) but the implementation chose the call-only route.
- In `q3_logit.csv` the separation is visible: approach appears only as `model=B_flat_ref`, `n_obs=139`; there are no `A_pooled` or `B_control_ref` approach rows. So the call-only model is clearly separated from the pooled models in the output.
- Caveat: the model name does not say `call_only`; a consumer filtering `model=="B_flat_ref"` gets 278-row models for any/headsup/vocal and a 139-row model for approach. An explicit flag/name would be safer.
- The call-only model has 23 events and 7 parameters (EPV ~3.3); it converged, but its ORs (mod vs flat 3.18, p=0.095; tv vs flat 2.54, p=0.140) are imprecise. The paper only uses this model to state that separation is handled (`05_q3.tex:28-32`), not for substantive claims. Acceptable.

### 3.4 Behaviour combinations — counts correct; inference limited

- Eight combinations generated in fixed order `HU0_VO0_AP0` ... `HU1_VO1_AP1` (`:222-229`). Observed call/control counts:

| Combination | call n | control n | call prob | control prob |
|---|---:|---:|---:|---:|
| HU0_VO0_AP0 | 49 | 121 | 0.3525 | 0.8705 |
| HU0_VO0_AP1 | 1 | 0 | 0.0072 | 0.0000 |
| HU0_VO1_AP0 | 29 | 5 | 0.2086 | 0.0360 |
| HU0_VO1_AP1 | 5 | 0 | 0.0360 | 0.0000 |
| HU1_VO0_AP0 | 10 | 13 | 0.0719 | 0.0935 |
| HU1_VO0_AP1 | 3 | 0 | 0.0216 | 0.0000 |
| HU1_VO1_AP0 | 28 | 0 | 0.2014 | 0.0000 |
| HU1_VO1_AP1 | 14 | 0 | 0.1007 | 0.0000 |

- Test statistic (only in code, not in the notes/paper): two-sided absolute difference of proportions per combination, `|p_call - p_control|` (`:247-248`). Permutation: 10000 global shuffles of the 278 `Type` labels (`:240-247`), p = (k+1)/(10000+1) (`:249`). Zero cells are handled numerically (control probability 0) but every p-value is floored at 1e-4.
- The global shuffle is not a within-pair permutation. Under the paired design, the exact paired test is McNemar per combination. Exact McNemar p-values versus the committed permutation p-values:

| Combination | b | c | exact McNemar p | permutation p | BH(exact) |
|---|---:|---:|---:|---:|---:|
| HU0_VO0_AP0 | 2 | 74 | 7.75e-20 | 1.0e-4 | 6.20e-19 |
| HU0_VO0_AP1 | 1 | 0 | 1.00 | 1.00 | 1.00 |
| HU0_VO1_AP0 | 27 | 3 | 8.43e-6 | 1.0e-4 | 2.25e-5 |
| HU0_VO1_AP1 | 5 | 0 | 0.0625 | 0.0643 | 0.100 |
| HU1_VO0_AP0 | 8 | 11 | 0.648 | 0.670 | 0.740 |
| HU1_VO0_AP1 | 3 | 0 | 0.250 | 0.246 | 0.333 |
| HU1_VO1_AP0 | 28 | 0 | 7.45e-9 | 1.0e-4 | 2.98e-8 |
| HU1_VO1_AP1 | 14 | 0 | 1.22e-4 | 1.0e-4 | 2.44e-4 |

The permutation test is therefore resolution-limited, not wrong in direction: for the three dominant non-response/vocal-only/HU+VO cells the exact p is 7.7e-20 to 7.5e-9, while the paper reports "p=10^-4" (`05_q3.tex:64`). For HU1_VO1_AP1 the permutation p (1.0e-4) is slightly smaller than the exact paired p (1.22e-4), i.e. mildly anti-conservative. No BH correction is applied to the 8 tests.

### 3.5 Latency models — conditional AFT is correct; the empirical latency table is not

**C05 / `q3_latency.csv` (the blocker).** `run_c05` builds `sub = d[~d[col].isna()]` (`:309`) and then computes medians within call type x context. This defines "responder" as "latency recorded", not `YesNo==1`, and it does not restrict to call rows explicitly (control rows are excluded only because their `CallType="control"` is not in the loop). Consequences:

| Cell | Committed `n_events` | `YesNo==1` n | Committed median (s) | Median using `YesNo==1` (s) |
|---|---:|---:|---:|---:|
| approach, flat, after | 3 | 2 | 9.0 | 8.0 |
| approach, tv, after | 3 | 2 | 5.0 | 19.5 |
| approach, tv, commuting | 8 | 5 | 8.5 | 9.0 |
| vocal, tv, after | 6 | 5 | 7.15 | 8.9 |
| vocal, tv, searching | 16 | 15 | 2.40 | 2.7 |

All other 22 cells are unchanged. Total `n_events` is 28 for approach (vs 23 `ApproachYesNo=1`) and 78 for vocal (vs 76 `VocalYesNo=1`). The notes' statement that `median_latency` is "the conditional median (among responders)" (`q3_notes.md:48-52`) is therefore false for these five cells. The paper's "conditional on responding" claim (`05_q3.tex:74-79`) is true of the C06 AFT, which is correctly coded, but not of this table (the paper does not cite `q3_latency.csv`). The reproduction is exact because the bug is deterministic; reproducing a wrong definition is still a blocker for the table's validity.

**C06 / `q3_pred.csv`.** `run_c06` (`:341-394`) fits a lifelines `WeibullAFTFitter` to call rows with `HeadsUpLatency` present, i.e. exactly the 55 heads-up responders, with all `event=1`; zeros are clipped to 0.5 s (`:350`). This is genuinely conditional on responding and is correctly labelled. The Weibull parameterisation (log T = X beta + sigma W; median = exp(X beta)(ln2)^sigma) is correct: an independent reimplementation reproduces the 9 medians to max 0.0061 s and the CI endpoints to max 0.038 s (`logs/aft_check.txt`). It models only heads-up latency; vocal and approach latencies have no AFT (only C05 empirical medians).

- Zero-event cells: flat 150 m, mod 100 m, mod 150 m (3/5/3 trials) receive model predictions and CIs. The CSV carries `n_events=0` but no explicit zero-event flag; the paper marks them with a dagger (`05_q3.tex:95-111`). Partially addressed.
- Zero count: 9 zeros overall, but only 8 are on call rows and enter C06; the 9th is a control row. C05 reports raw zeros without clipping; C06 clips at 0.5 s (`:350`). The note's "9 zeros ... clipped to 0.5 s for the log transform" (`q3_notes.md:30-36`) is therefore only true for C06, and only for 8 of the 9 zeros.
- Zero-clip sensitivity (not done in the package, but requested by G5/T4): using an independent full-fit AFT, excluding the 8 zero-latency responders changes predicted medians by up to **0.84 s** (tv 50 m: 2.38 -> 3.22 s); clipping at 0.1 s changes them by up to 0.40 s; clipping at 1.0 s by 0.24 s. The implied 50->150 m latency increase is +27% under the shipped 0.5 s clip, but only +4.2% if zeros are excluded, and +35% under a 0.1 s clip. The paper's "rises by only about 30%" (`05_q3.tex:117-119`) is therefore dependent on the arbitrary 0.5 s clip and is not robust to excluding zero-latency responders. Full output: `logs/zero_clip_sensitivity.txt`.
- Point estimate: `latency_median` is the median of the 200 bootstrap predictions (`:381`), not the full-sample fitted median. Full-fit medians differ by up to 0.15 s (tv 100 m: 2.68 vs 2.83 s). Minor, but the table caption does not say it is a bootstrap median.

**C07 / F7 (blocker for the figure).** `run_c07` sets `max_t` to the maximum observed heads-up latency (10 s, `:457`) and fills every non-responder's missing latency with 10 s and `event=0` (`:458-459`). This is an invented censoring time. The paper states the opposite: "the observation window of a non-responder is not recorded in the data, so a censored survival model cannot be identified without inventing a censoring time" (`05_q3.tex:74-79`), then presents a KM curve built on exactly such an invented time (`05_q3.tex:81-88`). The trial durations reach 60 s (2.6), so 10 s is not even a plausible observation window. Either the window is known (then the text is wrong) or it is unknown (then F7 is unsupported). This internal contradiction must be resolved before the figure is used.

**Dead code/documentation.** `_aft_neg_ll`, `_aft_fit` and `_aft_median` (`:271-301`) are never called. The section header says "lifelines unavailable" (`:262`) while C06/C07 import lifelines (`:342`, `:452`). The plan's claim that lifelines is not needed because "the code has its own AFT" (`Q3_PLAN.md:62`) is false.

### 3.6 Multiple comparisons — none

There is no `multipletests`, BH, Holm or Bonferroni call anywhere in `q3_response.py`. Tests reported without correction include: 4 McNemar tests, 73 logit rows (63 non-intercept terms), 8 combination tests, and 27 latency cells. BH sensitivity computed during the audit:

- Across all 73 logit p-values, every effect the paper reports remains significant (e.g. any-response `Npenguins` p=0.0065 -> BH 0.021; `Type=call` p=6.5e-17 -> BH 4.7e-15).
- Within the vocal family, the `Npenguins` term (p=0.034, q=0.083) loses significance, but the paper does not report that term.
- Across the 8 combination tests, BH on exact McNemar p leaves the four strong cells significant (q=6.2e-19, 2.25e-5, 2.98e-8, 2.44e-4).
- Across the 4 McNemar tests all p are <1e-6.

So the substantive conclusions survive, but G6 is confirmed as an incompletely implemented requirement: raw p-values are reported throughout with no declared family or adjusted values.

### 3.7 Response intensity — only descriptive

`VocalNcalls`, `HeadsUpDuration` and `ApproachDuration` are never modelled in `q3_response.py`. They appear only as medians/IQRs in `q3_notes.md:43-46` (verified correct). There is no count model (negative binomial/Poisson), no duration model (log-normal/Gamma), no effect size or CI. G2 is confirmed. If these models are added, the 60 s ceiling (2.6) and the zero-inflation at non-responders must be handled.

### 3.8 Model selection, interactions, track clustering, VR

- **G7:** one formula per model, no AIC/BIC/LOO comparison, no nested models, no interactions. The additive model cannot detect, e.g., a Type x Distance interaction, although P3.2 asks how response differences relate to Context, CallType, Distance and Npenguins. Confirmed gap.
- **G3:** clustering is by expID only; no track-level cluster bootstrap or mixed model. There are 28 genuine call tracks (plus the literal `"control"` pseudo-track), so the effective track-level sample is small. Confirmed gap; the plan's "29 tracks" should be corrected to 28.
- **G4:** VR1-VR19 are not analysed at all, and the VR columns are not mentioned in `q3_notes.md`, `05_q3.tex` or the README Q3 section. Confirmed gap.

### 3.9 Reproducibility and dependency robustness

- `q3_response.py` cannot run end-to-end in the stated environment (exit 1 at `_build_presp`; then lifelines missing for C06/C07). The MLE Hessian is singular in 8/200 bootstrap replicates; the code does not catch it.
- A one-line BFGS fallback on the singular replicates reproduces committed `q3_presp.csv` exactly (<5e-7 on `p_resp`), which identifies the failure as robustness/environment, not a wrong committed value.
- The committed README environment is different (Python 3.13, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, lifelines 0.30.3; `README.md:315-317`). The package should pin an environment or remove the lifelines dependency by wiring in the already-present internal AFT.
- Function ordering in `__main__` (`:481-488`) means a C02 or C06 failure prevents C04 (F6) from running; F6 does run when called standalone.

---

## 4. Ranked issue list

Severity: **blocker** = prevents reproduction or invalidates a committed table/figure; **major** = materially weakens a reported claim or a problem requirement; **minor** = reporting/naming/robustness detail.

| ID | Severity | Issue | Evidence | Impact / required fix |
|---|---|---|---|---|
| B1 | **Blocker** | End-to-end script fails: singular Hessian in `_build_presp` (8/200 replicates, no fallback), then missing `lifelines` for C06/C07 | exit 1; `q3_response.py:178-179,192,48-53`; first failure replicate 8 (all 36 `searching` trials responded); `ModuleNotFoundError` at `:342,:452`; `logs/q3_run_stderr.txt` | Committed `q3_presp`/`q3_pred` cannot be produced as shipped. Catch `LinAlgError` (pinv/ridge/BFGS fallback) and install/vendor lifelines or wire in the internal AFT; pin the environment. BFGS fallback reproduces `q3_presp`; independent AFT reproduces `q3_pred`. |
| B2 | **Blocker** | `q3_latency.csv` uses latency non-missing, not `YesNo=1`, as responder | `q3_response.py:309`; approach 28 vs 23 events; vocal 78 vs 76; 5 cell medians change (max 5.0 -> 19.5 s); `q3_notes.md:48-52`; `05_q3.tex:74-79` | Filter to `YesNo==1` (and call rows) before medians; regenerate; state the definition. |
| B3 | **Blocker (figure)** | F7 invents a 10 s censoring time for all non-responders, contradicting the paper text | `q3_response.py:457-459`; `05_q3.tex:74-79` vs `:81-88`; trial durations reach 60 s | Remove F7, or label it as an assumed 10 s window and justify it; do not present it as data-identified censoring. |
| M1 | **Major** | Distance is not matched within 90/139 call-control pairs (Npenguins in 2/139); undocumented | Section 2.3; `02_data.tex:67-72`; README 1.2 has no mention | Disclose; add distance-matched subset and paired distance-adjusted conditional logit (both done here and significant, but heads-up effect is inflated in mismatched pairs). |
| M2 | **Major** | Combination inference: permutation p-values floored at 1e-4, global (not within-pair) shuffles, no BH; paper reports "p=10^-4" for cells whose exact paired p is 7.7e-20 to 7.5e-9 | `q3_response.py:240-249`; Section 3.4; `05_q3.tex:64` | Report exact McNemar per combination or a within-pair permutation with more replicates; add BH; state the statistic. |
| M3 | **Major** | No unified combination model (P3.5 / G1) | `q3_response.py` C03 is descriptive + permutation only; no model with Type/CallType/Distance/Npenguins | Fit multinomial/conditional logit or joint binary model with cluster SE; test call type effects on specific combinations. |
| M4 | **Major** | Response-intensity measures are only summarised, never modelled (P3.6 / G2) | no model code; `q3_notes.md:43-46` only | Add negative-binomial/Poisson for `VocalNcalls`, log-normal/Gamma (or censored at 60 s) for durations, conditional on responders, with effect sizes/CIs. |
| M5 | **Major** | No multiplicity control (G6) | no BH/FDR code; Section 3.6 | Pre-specify families and report raw + BH; conclusions survive but reporting is incomplete. |
| M6 | **Major** | No model selection, no interactions, no AIC/BIC/LOO (G7) | `q3_response.py:129-147` | Add nested comparisons and Type x Distance / CallType x Distance tests; P3.2 asks about relations, not only main effects. |
| M7 | **Major** | `q3_presp` grid is 4-256 m, outside the playback support (5-200 m) and does not contain the problem's 50/100/150 m; paper's 0.73->0.67 is interpolated from this grid | `q3_response.py:31,168-169`; `q3_presp.csv`; `05_q3.tex:119-120` | Document the Q4 interface intent; mark 4 m and 256 m as extrapolations; add 50/100/150 m rows or state the interpolation. |
| M8 | **Major** | Zero-latency handling is arbitrary and materially changes the latency table: excluding the 8 zeros changes medians by up to 0.84 s and the 50->150 m increase from +27% to +4.2% | `q3_response.py:350`; `logs/zero_clip_sensitivity.txt`; `05_q3.tex:117-119` | Report the clip sensitivity (0.1/0.5/1.0 s and exclude); qualify the "~30%" claim. |
| M9 | **Major** | Duration ceiling at 60 s (4/55 heads-up, 7/23 approach responders) is unaddressed | Section 2.6; raw `HeadsUpDuration`/`ApproachDuration` | Treat 60 s as censored in intensity models or run sensitivity. |
| m1 | Minor | Notes say 9 zeros are clipped; only 8 call zeros enter C06 and C05 reports raw zeros | `q3_notes.md:30-36`; `q3_response.py:322,350` | Correct the note; state which stage clips. |
| m2 | Minor | Dead internal AFT code; header says lifelines unavailable while C06/C07 import it | `q3_response.py:262,271-301,342,452` | Wire in the internal AFT or delete it; fix the docstring. |
| m3 | Minor | Approach call-only model is not labelled as such; reuses `B_flat_ref` with n_obs=139 | `q3_response.py:143-147`; `q3_logit.csv` | Add a `call_only` flag/model name. |
| m4 | Minor | Sparse control events (vocal 5, heads-up 13) and no Firth/penalised logistic; effect sizes may be inflated | `q3_logit.csv` B models | Add Firth/penalised sensitivity for sparse outcomes; report event counts. |
| m5 | Minor | `q3_logit.csv` reports `n_obs` but not `n_events`/AIC | `q3_response.py:114-121` | Add events; useful for sparse-model assessment. |
| m6 | Minor | `q3_pred` point estimate is the median of the bootstrap distribution, not the full-fit median (up to 0.15 s difference) | `q3_response.py:381`; `logs/aft_check.txt` | Report full-fit point estimate or label the bootstrap median. |
| m7 | Minor | `q3_rate` CI uses 1000 percentile-bootstrap reps, not an exact paired CI | `q3_response.py:84-89` | Increase reps or add an exact/Newcombe paired CI; current values match the paper. |
| m8 | Minor | `q3_latency` zero-event branch writes blank strings and is untested (all 27 cells have events) | `q3_response.py:317-321` | Add a test/fixture for zero-event cells. |

---

## 5. Independent recomputation

All values below were computed by audit code that does not call the Q3 functions (except where explicitly noted), from the raw CSV.

### 5.1 McNemar exact p-values and risk differences

| Behaviour | b (call yes / control no) | c (call no / control yes) | Committed p | Independent p | Committed risk diff | Independent risk diff |
|---|---:|---:|---:|---:|---:|---:|
| any | 74 | 2 | 7.747704489e-20 | 7.747704e-20 | 0.5179856115 | 0.5179856115 |
| headsup | 45 | 3 | 1.312585596e-10 | 1.312586e-10 | 0.3021582734 | 0.3021582734 |
| vocal | 73 | 2 | 1.509306833e-19 | 1.509307e-19 | 0.5107913669 | 0.5107913669 |
| approach | 23 | 0 | 2.384185791e-07 | 2.384186e-07 | 0.1654676259 | 0.1654676259 |

Max p difference 2.6e-26; max risk-difference difference 8.3e-17. Discordant counts match `q3_rate.csv` exactly.

### 5.2 Pooled odds ratio for Type = call

Independent IRLS logistic regression with a hand-built cluster sandwich (139 expID clusters, statsmodels small-sample correction) gives exactly the committed values:

| Term | Committed OR [95% CI], p | Independent OR [95% CI], p |
|---|---|---|
| Type=call | 16.05178051 [8.37102325, 30.77994765], 6.455555e-17 | 16.051781 [8.371023, 30.779948], 6.455555e-17 |
| Context=commuting | 0.8373169 [0.3468257, 2.0214750], 0.6930 | identical |
| Context=searching | 1.8331297 [0.6842423, 4.9110737], 0.2281 | identical |
| Distance (per m) | 0.9969935 [0.9890715, 1.0049791], 0.4595 | identical |
| Npenguins (per bird) | 0.9436227 [0.9050080, 0.9838850], 0.00649 | identical |

Max OR difference 1.4e-14; CI differences below 1e-13.

### 5.3 Eight-combination distribution

Independent pivot by expID gives call counts [49, 1, 29, 5, 10, 3, 28, 14] and control counts [121, 0, 5, 0, 13, 0, 0, 0]; probabilities match `q3_combo.csv` to 7e-17. Exact McNemar p per combination and BH values are in Section 3.4.

### 5.4 Conditional median latency among responders

- Heads-up: the code's latency-non-missing definition equals `HeadsUpYesNo==1` exactly (55 call responders), so all 9 heads-up cells in `q3_latency.csv` reproduce and the overall call median is 2.0 s (n=55), matching the paper and README. Flat at 50 m: latencies [6.0, 1.0, 6.0], median 6.0 s (3 responders), matching `05_q3.tex:112-114`.
- Vocal: `YesNo==1` gives 76 call responders, not 78. The two extra rows are expID 136 (tv, after) and 160 (tv, searching); medians change in those two cells (7.15 -> 8.9 s; 2.40 -> 2.7 s).
- Approach: `YesNo==1` gives 23 call responders, not 28. The five extra rows are those in 2.2; medians change in flat/after (9.0 -> 8.0), tv/after (5.0 -> 19.5), tv/commuting (8.5 -> 9.0).
- The mismatch is visible directly in `q3_latency.csv` totals: approach `n_events` sums to 28, while `ApproachYesNo` sums to 23.

### 5.5 q3_pred Weibull AFT

Independent AFT medians match the committed values to max 0.0061 s, and CI endpoints to max 0.038 s (tv 150 m lower bound; CI width 4.7 s). The three zero-event cells (flat 150, mod 100, mod 150) are reproduced to <0.001 s. The Weibull parameterisation and the conditional-on-responders specification are correct; the only failure is the absent lifelines dependency.

### 5.6 Sensitivity analyses not present in the package

| Analysis | Result |
|---|---|
| McNemar in 49 distance-matched pairs | any RD +0.510 (p=1.6e-6); heads-up +0.204 (p=0.0064); vocal +0.551 (p=1.1e-7); approach +0.184 (p=0.0039) |
| McNemar in 90 mismatched pairs | any +0.522 (p=1.4e-14); heads-up +0.356 (p=1.9e-8); vocal +0.489 (p=1.3e-12); approach +0.156 (p=1.2e-4) |
| Paired distance-adjusted conditional logit, Type=call | any OR 35.68 [8.75, 145.53], p=6.3e-7; heads-up 18.52 [4.43, 77.39], p=6.3e-5; vocal 35.50 [8.62, 146.24], p=7.7e-7 |
| AFT zero-latency sensitivity | clip 0.5 s (shipped): 50->150 m +27%; clip 0.1 s: +35%; clip 1.0 s: +22.5%; exclude zeros: +4.2% (max median change 0.84 s) |
| BH across logit p-values | all paper-reported effects survive (any Npenguins q=0.021); vocal Npenguins q=0.083 (not reported in paper) |

---

## 6. Q3_PLAN gaps G1-G10: confirmed / refuted

| Gap | Status | Evidence |
|---|---|---|
| G1 unified combination model | **Confirmed (open)** | C03 is descriptive + permutation only (`q3_response.py:219-258`); no model with Type/CallType/Distance/Npenguins, no cluster SE, no test of call type on specific combinations. P3.5 unmet. |
| G2 response-intensity models | **Confirmed (open)** | No model of `VocalNcalls`/`HeadsUpDuration`/`ApproachDuration`; only medians in `q3_notes.md:43-46`. P3.6 partly unmet. |
| G3 track-level clustering | **Confirmed (open)** | Only expID clusters (`q3_response.py:48-53`); no track bootstrap/mixed model. Note: 28 genuine call tracks, not 29 (the 29th unique value is the literal `"control"`). |
| G4 VR1-VR19 analysis | **Confirmed (open)** | No VR analysis in code; VR1 non-null in 85 rows (81 vocal responders + 4 inconsistent). |
| G5 data-consistency sensitivity | **Confirmed (open, understated)** | The 4-row vocal inconsistency is noted (`q3_notes.md:17-19`) but no sensitivity. The larger approach-latency inconsistency (5 rows) is not noted at all. Zero-clip and responder-definition sensitivities are absent. |
| G6 multiple comparisons | **Confirmed (open)** | No BH/FDR anywhere in `q3_response.py`. Conclusions survive BH for reported effects, but raw p-values are presented as if no family exists. |
| G7 model selection | **Confirmed (open)** | One formula per model; no AIC/BIC/LOO, no nested comparisons, no interactions. |
| G8 latency uncertainty | **Partially addressed; plan evidence partly refuted** | `q3_latency.csv` and `q3_pred.csv` do have bootstrap CIs, so the plan's premise "预测表无 CI" is refuted. Zero-event cells are not explicitly flagged in the CSV (only `n_events=0`; paper daggers), and the conditional-on-responders scope is stated. The zero-clip sensitivity (T4/G5) is missing and material. |
| G9 paper section too thin | **Confirmed** | `05_q3.tex` is 6,663 bytes; it covers rates, one logit decomposition, combos, and heads-up latency; no intensity model, no VR, no unified combination model, no mention of the distance mismatch. |
| G10 insufficient figures | **Confirmed** | Only F6 (response rate by context) and F7 (KM) come from Q3; F7 is methodologically unsupported (B3). No combination/intensity/VR figures. |

---

## 7. What is trustworthy, and what must change

**Trustworthy (verified independently):**
- Response rates and paired McNemar p-values / risk differences (`q3_rate.csv`).
- Pooled and call-type cluster-robust logistic ORs (`q3_logit.csv`); all models converged; cluster structure is correct.
- Eight-combination counts and probabilities (but not the reported p-value precision).
- The heads-up Weibull AFT predictions (`q3_pred.csv`), conditional on responding, subject to the zero-clip caveat.
- The response-probability grid values (`q3_presp.csv`), subject to the brittle bootstrap and the 4-256 m extrapolation.
- Intensity medians in `q3_notes.md:43-46`.

**Must change before the package is award-level:**
1. Fix the bootstrap fragility (B1) and pin/vendor the environment (lifelines).
2. Regenerate `q3_latency.csv` with `YesNo==1` (B2); align C05 and C06 definitions.
3. Remove or re-label F7 and resolve the censoring-time contradiction (B3).
4. Disclose the within-pair distance mismatch and add the distance-matched / conditional-logit sensitivity (M1).
5. Replace the floored combination permutation p-values with exact paired tests and BH, and state the statistic (M2).
6. Implement the P3.5 unified combination model and the P3.6 intensity models (M3, M4), with BH (M5) and model comparison/interactions (M6).
7. Report the zero-latency sensitivity and soften the "~30%" latency claim (M8); handle the 60 s duration ceiling (M9).
8. Document the Q4 4-256 m interface grid and its extrapolation (M7).

---

## 8. Artifacts

All under `q3_work/audit/`:

- `q3_repro_diff.md` — six-CSV reproduction diff and end-to-end failure.
- `q3_audit.md` — this file.
- `code_copy/` — isolated copy of `code/` and the two raw CSVs; regenerated `out/tables/`.
- `logs/q3_run_stdout.txt`, `q3_run_stderr.txt`, `q3_run_exitcode.txt` — exact shipped-script run (exit 1).
- `logs/stages_stdout.txt`, `stages_stderr.txt` — C01/C03/C05 run individually.
- `logs/data_integrity.txt` — data audit output.
- `logs/patched_presp.txt` — BFGS-fallback reproduction of `q3_presp.csv` (8/200 fallbacks).
- `logs/aft_check.txt` — independent Weibull AFT vs `q3_pred.csv`.
- `logs/recompute_core.txt` — McNemar, pooled OR, combos, exact McNemar/BH.
- `logs/distance_confound.txt` — conditional logit and standardization.
- `logs/latency_check.txt` — responder-definition comparison.
- `logs/zero_clip_sensitivity.txt` — zero-latency clip sensitivity.
- `scripts/` — all audit scripts (`data_integrity.py`, `compare_tables.py`, `run_stages.py`, `patched_presp.py`, `aft_check.py`, `recompute_core.py`, `distance_confound.py`, `latency_check.py`, `zero_clip_sensitivity.py`, `diag_presp.py`, `check_models.py`, `run_fig_stages.py`).
