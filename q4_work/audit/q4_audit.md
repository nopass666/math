# Q4 audit — 2026 APMCM Problem C, Problem 4

Audit date: 2026-11-30. Auditor: Q4-A. Scope: existing Q4 package
(`2026APMCM_C_Q1Q3/code/q4_index.py`, four `q4_*.csv` tables,
`q4_suggestions.md`, `paper_sections/06_q4.tex`) against Q2's current model and
Q3 v2. No tracked file was modified; all artifacts are under `q4_work/audit/`.

Companion document: `q4_work/audit/q4_repro_diff.md` (reproduction).
Computation log: `q4_work/audit/audit_calcs_out.txt`; script
`q4_work/audit/audit_calcs.py`.

## 0. Verdict

| Layer | Status |
|---|---|
| Arithmetic reproduction | PASS: all four CSVs reproduce exactly (21/21, 3/3, 21/21, 36/36) |
| Index formula E = F x P | PASS arithmetically; F provenance is misreported |
| F weighting | FAIL: paper says entropy, data/code use equal-weight Fisher; no Q4 sensitivity |
| P source | PASS on values; FAIL on support (4-256 m vs 5-200 m) and ignored CI |
| Radius method | PASS (PCHIP + Brent); FAIL on threshold semantics and missing uncertainty |
| Expected responders | FAIL: `N x P` is not expected individual responders; no q sensitivity |
| Scenarios | PARTIAL: full 3 x 4 grid exists, but 0.6/0.7 are applied to E not recognition, 0.7 is vacuous, 20% is fragile |
| Paper P4.1-P4.6 | 0/6 fully met; P4.3 absent; P4.1/2/4/5/6 partial with factual errors |
| Submission readiness | NOT READY: five blockers below |

## 1. Formula audit

### 1.1 E = F x P

`q4_index.py:54-58` computes `fid = L + (U-L)/(1+exp(k(d-d50)))`, then
`index = round(fid * p, 4)`. Independent check against the unrounded formula
gives `max |index - round(F_exact*P_exact,4)| = 0.0` over all 21 rows
(`audit_calcs_out.txt`, section D). E = F x P is exact at source precision.

Caveat: six rows do not equal `round(round(F,4)*round(P,4),4)` (max 3.3e-5;
e.g. flat@4 E=0.597143 vs rounded-column product 0.597152). This is not an
error, but a reader recomputing from the displayed columns will see last-digit
differences. The scenario table does use the rounded-column product
(`q4_index.py:95`), which creates a 0.06-0.11 m method difference at E=0.6.

### 1.2 Which F? Paper says entropy; code and data use equal-weight Fisher

- `q4_index.py:46` reads `q2_fit.csv`; `q2_fit.csv:2-4` carries the same four
  parameter values as `q2 yazeli/q2_analysis/q2_selected_parameters.csv:2-4`
  (max parameter difference 1.1e-16).
- Those parameters are the `equal_fisher` scheme in
  `q2 yazeli/q2_analysis/q2_sensitivity_parameters.csv` (differences <= 3.3e-5).
  They also agree with the newer Q2 v2 selected parameters
  (`q2_work/model_v2/q2_selected_parameters_v2.csv:2-4`) to at most 3.75e-7 in
  F over 4-256 m, so the F grid is numerically current; what Q4 does not carry
  over is v2's uncertainty.
- The Q2 package's main analysis is explicitly equal-weight:
  `q2 yazeli/q2_analysis/README.md:35` ("The main analysis uses equal
  representation weights"); the current Q2 paper states
  `F_i(d)=tanh(sum_j w_j z_ij / sum_j w_j)` with `w_j=1/3`
  (`q2_work/q2_final/tex/04_q2_v2.tex:61`).
- Recomputation from the row-level composite confirms the stored fidelity is
  the equal-weight Fisher mean: e.g. flat rep 0 @ 4 m, components
  0.825/0.879/0.379, stored `fidelity=0.753429`; equal-z recomputation
  0.753429 (difference 0.0); entropy-geometric value 0.596781 (difference
  0.1566). The entropy weights are 0.2949/0.2670/0.4381
  (`q2 yazeli/q2_analysis/q2_weight_schemes.csv:2-4`).

The paper's claim (`06_q4.tex:18-19`) that "weights inside F(d) follow the
entropy weighting of Section 2; we repeat the analysis under equal weighting"
is therefore false in both directions: the implemented F is the equal-weight
main model of Q2, and no weighting sensitivity is run in Q4.

The choice is not innocuous. Q2's entropy scheme is a weighted geometric mean
of the three representations (`row_geometric` in
`q2 yazeli/q2_complete_analysis.py:146-153`), not a weighted Fisher-z mean, so
"entropy weighting" is itself underspecified in the Q4 sentence. Q2's own
weight-sensitivity table
(`q2 yazeli/q2_analysis/q2_sensitivity_distances.csv:38-46` and the
`info_fisher` rows) gives F-only E=0.5 distances:

| Scheme | flat | mod | tv | E=0.5 radius with Q3 P (flat/mod/tv) |
|---|---:|---:|---:|---|
| equal (used by Q4) | 92.5 | 144.6 | 131.8 | 39.7 / 89.1 / 128.8 |
| Q1-information | 100.3 | 149.7 | 132.3 | 46.8 / 96.4 / 141.1 |
| entropy | 71.0 | 129.3 | 171.1 | 18.8 / 66.5 / 91.6 |

The entropy alternative moves the flat index radius from 39.7 to 18.8 m and the
mod radius from 89.1 to 66.5 m, while tv moves from 128.8 to 91.6 m. The claim
that "conclusions do not hinge on this choice" is unsupported and, for the
radius ranking and magnitude, false.

### 1.3 P source and distance support

- `q4_index.py:47-48` reads `q3_presp.csv` and keeps `context == "all"`.
  All 21 `p_resp` cells equal the `context="all"` source values after rounding
  (max diff 5.0e-5 from exact source, 0.0 after 4 dp). The paper writes
  `P_resp(d,c)` but never states that the reported c is the context-free pooled
  "all" model; `2026APMCM_C_Q1Q3/README.md:307` already flags that this must be
  said explicitly.
- That source is Q3 v1 on the 4-256 m grid. `q3_response.py:178-186` predicts
  `ResponseYesNo` with `Npenguins` fixed at 8, so P is a group-level
  any-response probability for a group of eight, not an individual probability.
- Data02's observed playback distances are 5-200 m (13 distances); Q3 v2
  restricts its grid to exactly those values (`q3_work/fix/run_all.py:53-55`,
  `q3_presp_v2.csv` `in_support` column). Q4's 4 m and 256 m rows are model
  extrapolations outside behavioural support, and are not flagged in
  `q4_index.csv`, `q4_responders.csv` or Figure F8.
- The value impact of switching to Q3 v2 P is small because the radius
  crossings are interior: E=0.5 radii become flat 39.82, mod 91.89, tv 128.17 m
  (shift +0.12 / +2.77 / -0.67 m). Interpolating Q3 v1 P onto the v2 grid
  differs from v2 P by at most 0.0022 over 5-200 m. So G1 and G9 are real
  support/lineage issues, not a large numerical disagreement.

### 1.4 Radius method, 0.6/0.7 reporting, `not_crossed`

- The E=0.5 radius is solved correctly: monotone PCHIP on the seven-point E
  grid plus Brent root (`q4_index.py:63-75`); exact recomputation gives
  39.6972 / 89.1234 / 128.8397 m, matching the committed 39.7/89.1/128.8.
  Linear interpolation is a 0.23-2.40 m sensitivity.
- 0.6/0.7 radii are NOT in `q4_radius.csv`; they exist only as strings in
  `q4_scen.csv`. At E=0.6 the point results are flat `not_crossed`, mod 34.1,
  tv 51.5 m (exact PCHIP 34.04/51.61). At E=0.7 all three are `not_crossed`
  because the maximum index on the grid is only 0.5971/0.6243/0.6119, below
  0.7 at every distance. E=0.6 is also unreachable for flat (max 0.5971).
  Thus only 11 of the 36 scenario cells contain a radius; 25 are
  `not_crossed`.
- The conceptual problem is that `06_q4.tex:41-42` calls these "recognition
  threshold" changes. Q2 defines recognition-like effective distances on F
  (`q2_work/q2_final/tex/04_q2_v2.tex:169,202-210`) and explicitly says
  "Fidelity is a similarity to the 1 m reference, not a recognition
  probability" (`04_q2_v2.tex:15`). Q4 thresholds E, a product of similarity
  and response probability, not recognition. Applying 0.5/0.6/0.7 to F gives
  finite radii at all three levels (Q2: flat 92.5/70.9/48.9, mod
  144.6/121.0/93.6, tv 131.8/129.9/127.2 m), so the choice changes the
  qualitative answer (E-threshold: flat 0.6 and all 0.7 unreachable;
  F-threshold: all reachable).

### 1.5 Expected responders R = N x P

- `q4_index.py:80-85` computes `R = 8.0 * p_resp`; `q4_responders.csv` is
  exactly this (max diff 0.0). Group size 8 is the Data02 median: 139
  experiments, `Npenguins` median 8.0, quartiles 3/8/15 (computed from
  `data/raw/Data02_...csv`; also `04_q2_v2.tex:49-50`). So N=8 itself is
  defensible.
- But P is a trial-level `ResponseYesNo` probability: one binary per playback
  event, with Npenguins entered as a covariate and fixed at 8 for prediction
  (`q3_response.py:182,186`). It is the probability that the group responds at
  all, not the probability that a given bird responds. `N x P` is therefore an
  all-or-none upper bound ("all N respond whenever the group responds"), not
  the expected number of responding individuals.
- If individuals respond independently with per-bird probability q and the
  group responds with P = 1-(1-q)^N, the expected count is Nq, not NP. For
  flat at 4 m, P=0.6959, N=8 gives q=0.1383 and Nq=1.11, versus the reported
  R=5.57. Data02's VR1-VR19 columns are not individual counts (27/139 call
  rows have more VR entries than Npenguins), so no clean individual q is
  available; the assumption must be stated and bounded.
- No q sensitivity exists anywhere in code or paper, contrary to P4.3 and plan
  gap G6. At the effective radii, R=5.42/5.69/5.93 under N x P, but
  1.63/1.71/1.78 under a q=0.3 scenario. `q4_responders.csv` also reports R
  only on the seven grid distances, not at d*, so even the file does not
  answer P4.2's "alongside d*".

### 1.6 Scenarios: implementation and the 20% claim

`q4_index.py:88-103` builds a 3 thresholds x 4 decay levels x 3 types = 36-row
grid; `scale = 1 - decay/100` multiplies F while P is unchanged
(`q4_index.py:95`). This is a defensible operational scenario, but three
problems:

1. The 0.6/0.7 levels are unreachable by construction for most types (section
   1.4), because the threshold is applied to E rather than F. A 0.7 "scenario"
   that no distance can satisfy is vacuous.
2. Scaling E by 0.8 is not the same as reducing every input correlation by
   20%. Recomputing the equal-weight Fisher composite from
   `r -> 0.8r` in `q2 yazeli/q2_analysis/q2_composite_weighted.csv` gives a
   mean F ratio of 0.785 (flat), 0.790 (mod), 0.788 (tv), i.e. F falls by
   21.0-21.5%, not 20%. The code is slightly optimistic, though the sign of
   the conclusion is unchanged.
3. The 20% "all not_crossed" result is arithmetically correct only for the
   point estimates: Emax x 0.8 = 0.4777 (flat), 0.4994 (mod), 0.4895 (tv),
   all below 0.5. The mod margin is 0.0006 - one part in 800. Using the Q3
   bootstrap P upper 95% bound, the same 20% scenario yields E=0.5 radii of
   36.7 (flat), 80.6 (mod), 111.4 (tv) m. The "all not_crossed" statement is
   therefore not robust and must be reported with uncertainty.

The paper's two equivalence claims are false:
- `06_q4.tex:49-50`: "A 20% decline in correlation shrinks the radius by XX%".
  Under the code's E threshold there is no radius at 20% for any type, so no
  percentage exists. At 10% the radius shrinks by 47.4% (flat), 25.6% (mod),
  23.8% (tv); at 5% by 21.4/10.9/11.1%.
- `06_q4.tex:72-73`: "a 20% loss of correlation is equivalent to raising the
  recognition threshold from 0.5 to 0.7". If "20%" means F -> 0.8F, the
  equivalent F threshold is 0.5/0.8 = 0.625, not 0.7. If it means the actual
  correlation rescaling, the equivalent F threshold is about 0.63. At the E
  threshold, 0.7 is unattainable even at 4 m, so the comparison is vacuous.
  Either way the claim is unsupported.

## 2. Data and claim checks

F, P and E at the four requested distances (all committed values; exact
agreement with Q2 `q2_selected_curve.csv` and Q3 `q3_presp.csv` context=all
after 4 dp):

| Type | F4 | F64 | F128 | F256 | P4 | P64 | P128 | P256 | E4 | E64 | E128 | E256 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| flat | 0.8581 | 0.6321 | 0.3582 | 0.1780 | 0.6959 | 0.6635 | 0.6203 | 0.5319 | 0.5971 | 0.4194 | 0.2222 | 0.0946 |
| mod | 0.8297 | 0.7717 | 0.5709 | 0.2510 | 0.7524 | 0.7253 | 0.6859 | 0.5924 | 0.6243 | 0.5597 | 0.3916 | 0.1487 |
| tv | 0.7672 | 0.7672 | 0.6759 | 0.2792 | 0.7976 | 0.7760 | 0.7420 | 0.6531 | 0.6119 | 0.5954 | 0.5015 | 0.1824 |

| Check | Result | Evidence |
|---|---|---|
| F vs Q2 selected curve, 21/21 | exact after 4 dp; max raw diff 4.9e-5 | `q2_selected_curve.csv`; `audit_calcs_out.txt` B |
| P vs Q3 `context=all`, 21/21 | exact after 4 dp; max raw diff 5.0e-5 | `q3_presp.csv:65-85`; audit C |
| E vs F*P, 21/21 | max diff 0.0 | audit D |
| Radii 39.7/89.1/128.8 | exact PCHIP/Brent 39.6972/89.1234/128.8397 | audit E |
| 20% scenario all `not_crossed` | true pointwise; mod margin 0.0006; not robust to P CI | `q4_scen.csv:29-37`; audit G; section 1.6 |
| N=8 median | Data02 median 8.0, quartiles 3/8/15 | Data02 computed; `04_q2_v2.tex:50` |

Behaviour and suggestion checks (Data02 has 139 call + 139 control rows):

| Claim | Independent value | Verdict |
|---|---|---|
| 64.7% call vs 12.9% control response | 90/139=0.6475 vs 18/139=0.1295 | correct (`q3_rate.csv:2`) |
| risk difference 51.8 pp | 0.5180 | correct |
| approach 0/139 control, 23/139 call | exact | correct; 0/139 exact 95% CI [0, 0.0262], 23/139 [0.1079, 0.2379] |
| Data02 stimuli flat/mod/tv 48/33/58 | exact | correct (`q3_notes.md:13`) |
| Data01 calls flat/mod/tv 44/40/24 | exact | correct (`q3_notes.md:13`) |
| tv vs flat OR 1.52, p=0.34 | 1.5214, p=0.3348 | correct (`q3_logit.csv:19`) |
| latency +30% from 50 to 150 m | +31.5% (flat), +28.2% (mod), +30.3% (tv), conditional predicted medians | correct as a model statement; 150 m has 0/0/1 heads-up events (`q3_pred.csv:2-10`) |
| response probability 0.73 at 50 m to 0.67 at 150 m | model mean 0.7288 -> 0.6683; raw rates 15/21=0.7143 -> 6/8=0.7500 | model-only claim; raw data do not decline |
| 150 m has "1 response event (flat 3/0, mod 3/0, tv 2/1)" | any-response 6/8 (2/3, 2/3, 2/2); heads-up 1/8 (0/3, 0/3, 1/2) | false as stated: the tuple is heads-up events, not responses |

## 3. `q4_suggestions.md` audit

Opening claim (`q4_suggestions.md:3-4`): "Each item carries a number from the
Q3 analysis and states its applicability conditions." Items 1, 3, 4, 5, 6 do
carry numbers; item 2 does not. All six do state applicability. The opener is
slightly overstated.

Item 1 (`:8-13`): "at 150 m there are only 8 trials and 1 response event ...
(flat 3/0, mod 3/0, tv 2/1), so the latency and response-rate estimates at
150 m are model-based extrapolations, not data." Data02 at 150 m has 8 call
trials and 6 any-responses; the 3/0, 3/0, 2/1 tuple is the heads-up event
count. The latency statement is right for heads-up (1 event), but the
response-rate statement is wrong: 6/8 responses are observed. The
recommendation (add long-distance trials) remains valid; the basis must be
corrected to "only one heads-up latency event".

Item 2 (`:15-20`): supported by Q3 notes; the observation window is absent
from Data02 (`q3_notes.md:30-36`). Good.

Item 3 (`:22-27`): counts and OR/p verified above. Good.

Item 4 (`:31-38`): 64.7% vs 12.9% and 51.8 pp are correct. The 0.73 -> 0.67
decline is the model average, not the raw rates (raw 0.714 -> 0.750). The
conclusion "the area within ~150 m is where acoustic contact is maintained"
is an overclaim: all Q4 E=0.5 radii are 39.7-128.8 m, so 150 m is outside
every effective radius, and Q3 P at 200 m is still 0.569-0.694. There is no
evidence of a 150 m contact boundary.

Item 5 (`:40-46`): the "recognition is the bottleneck" argument is supported
qualitatively by the F vs P contrast, and +30% latency is correct as a
conditional model prediction. But "The radius reduction is quantified in
Section 6.3" points to the threshold/decay scenarios, not to vessel noise;
the link from noise to the hypothetical correlation decay is assumed, not
measured. The 150 m latency is based on 0/0/1 events and is extrapolated.

Item 6 (`:48-53`): 0/139 and 23/139 are correct, but the inference is
overstated. Controls are silent (Q2: "no playback", `04_q2_v2.tex:53-55`), so
zero approach is expected by design and is not evidence that calls "lure birds
into unsafe areas". The exact 95% upper bound for 0/139 is 2.62%, so absence is
not structural impossibility. "Using them near ports or fishing gear risks
attracting rather than repelling" is a deterrent-failure claim with no
deterrent experiment behind it.

## 4. `paper_sections/06_q4.tex` audit

Placeholders and compile blockers:

| Location | Problem |
|---|---|
| `06_q4.tex:49` | `XX\%` placeholder; the surrounding claim is false (section 1.6) |
| `06_q4.tex:67` | `TODO~m` placeholder |
| `06_q4.tex:47` | references `figures/F9.pdf`; no F9.pdf exists in `2026APMCM_C_Q1Q3/figures/` and no Q4 script generates it (`q4_index.py` writes only F8, line 122). LaTeX compilation will fail. |
| `06_q4.tex:12,18` | references `sec:q2`; no `04_q2.tex` exists in `paper_sections/`, only in `q2_work/q2_final/tex/04_q2_v2.tex`. Will be unresolved unless sections are assembled externally. |

Unsupported or false claims:

- Entropy weighting and equal-weight repeat (`:18-19`): false; see 1.2.
- "recognition threshold" applied to E (`:41-42`, `:72-73`): conflates F
  similarity with E effectiveness; see 1.4 and 1.6.
- "20% loss ... equivalent to 0.5 -> 0.7" (`:72-73`): false; see 1.6.
- "distances stop at 256 m" (`:60`): playback distances stop at 200 m
  (Data02 max 200, 13 distances); 256 m is the acoustic degradation grid.
- "fitted curves suggest recognition may persist further" (`:60-61`):
  contradicted by Q2 v2: all observed 256 m fidelities are below 0.5
  (`04_q2_v2.tex:226-229`) and the F=0.5 distances are 92.5/144.6/131.8 m.
- "vessel traffic within that radius measurably degrades communication"
  (`:67-68`) and "pile driving and sonar raise the noise floor" (`:71-72`):
  no noise/vessel measurement or experiment is analysed; the scenario is a
  hypothetical correlation decay.
- "playback [is] a sensitive, low-cost monitoring tool for detecting local
  disturbance" (`:76-77`): the 64.7% vs 12.9% contrast measures response to
  playback vs silence, not sensitivity to disturbance.

The ecological rationale for multiplication (`:6-16`) is sound. The
applicability caveat for P4.6 (`:79-81`) is present but generic.

## 5. P4.1-P4.6 coverage

| Item | Status | Evidence |
|---|---|---|
| P4.1 index with ecological weighting explanation | PARTIAL | Multiplicative E and ecology are explained (`:6-16`); weighting is misreported and no weighting sensitivity exists |
| P4.2 effective radius / expected responders | PARTIAL | Equations at `:23-29`; no radius or responder number appears anywhere in the page (grep: no 39.7/89.1/128.8); R is misdefined (1.5); `q4_responders.csv` has no d* rows |
| P4.3 sensitivity to proportion responding | FAIL | No q or proportion sensitivity in `q4_index.py`, CSVs, suggestions or paper; plan G6 unaddressed |
| P4.4 noise/sea-state threshold and 5-20% decay | PARTIAL | 36-row grid exists (`q4_scen.csv`), but thresholds are applied to E not recognition, 0.7 is vacuous, 20% is fragile, no response-probability change is analysed, no CI, F9 missing, XX placeholder |
| P4.5 future playback improvements | PARTIAL | Three improvements at `:56-63`; contains the 256-vs-200 error and the unsupported "recognition may persist" claim; quantitative bases from `q4_suggestions.md` are not carried into the paper |
| P4.6 conservation recommendations with conditions/limits | PARTIAL | Three recommendations and an applicability paragraph (`:65-81`); TODO placeholder, unsupported noise/vessel causal claims, false 20%-vs-0.7 equivalence |

## 6. Q4_PLAN gaps G1-G9

| Gap | Status | Evidence |
|---|---|---|
| G1 P grid 4-256 vs Q3 v2 5-200 | CONFIRMED | Data02 5-200; `q3_work/fix/run_all.py:53-55`; `q3_presp_v2.csv` `in_support`; radius impact <=2.8 m |
| G2 F uncertainty not propagated | CONFIRMED | Q2 v2 same-estimator/k-profile/model-form table `04_q2_v2.tex:202-210`; `q4_radius.csv` has point values only |
| G3 P uncertainty not propagated | CONFIRMED | `q3_presp.csv` has `ci_low/ci_high`; Q4 ignores them. With P lower CI, E=0.5 is never reached (radius unbounded below); with P upper CI, radii are 66.4/123.9/174.0 m |
| G4 F weighting inconsistency | CONFIRMED | Paper says entropy (`06_q4.tex:18`); data/code are equal Fisher (`q2 yazeli/q2_analysis/README.md:35`, `04_q2_v2.tex:61`, `q2_fit.csv`); entropy changes E radii to 18.8/66.5/91.6 m |
| G5 placeholders | CONFIRMED | `06_q4.tex:49` (`XX%`), `:67` (`TODO m`) |
| G6 responder definition and q sensitivity | CONFIRMED and EXTENDED | R=N x P is group-level any-response; N=8 verified; no q; independent-bird conversion gives 1.11 vs 5.57 at flat 4 m |
| G7 scenario coverage | PARTIALLY CONFIRMED | The plan's premise that only 0.5/decay exists is wrong: `q4_scen.csv` already has all 12 threshold x decay combinations. Confirmed parts: 0.6/0.7 are mostly/vacuously `not_crossed`, no radii intervals, 20% not robust |
| G8 suggestions lack quantification/conditions | CONFIRMED WITH QUALIFICATION | All items have applicability conditions; items 1, 4 and 6 have wrong or overclaimed quantitative bases; items 2/5 have weaker quantitative support than the opener claims |
| G9 Q3 lineage conflict | CONFIRMED NARROWLY | Q4 uses Q3 v1 4-256; current Q3 v2 is 5-200. Values differ by <=0.0022 over the overlap and radii shift <=2.8 m, so this is a support/uncertainty issue, not a value conflict. Note: Q3 pooled distance OR is 0.997/m, p=0.46 (`q3_logit.csv:6`), but cumulative over 250 m is not negligible; Q3 v2 P drops 18.2/15.8/13.0% from 5 to 200 m |

## 7. Ranked issues

### Blockers (must fix before submission)

B1. **F weighting is misreported and the claimed sensitivity does not exist.**
The paper says entropy with an equal-weight repeat; the implementation is
equal-weight Fisher with no repeat. Entropy changes the E=0.5 radii from
39.7/89.1/128.8 to 18.8/66.5/91.6 m, so the conclusions do hinge on the
choice. Evidence: `06_q4.tex:18-19`; `q4_index.py:46`; `q2_fit.csv`;
`q2 yazeli/q2_analysis/README.md:35`; `q2_work/q2_final/tex/04_q2_v2.tex:61`;
`q2_sensitivity_distances.csv:38-46`.

B2. **P4.4 threshold semantics are wrong and the 20%-vs-0.7 equivalence is
false.** Thresholds are applied to E but described as recognition thresholds
on F. At E=0.7 no distance can cross (max E 0.5971/0.6243/0.6119); at E=0.6
flat cannot cross. F thresholds 0.6/0.7 do have finite radii
(70.9/121.0/129.9 and 48.9/93.6/127.2 m). A 20% correlation reduction is
equivalent to an F threshold near 0.63, not 0.7. Evidence: `q4_index.py:92-99`;
`q4_scen.csv`; `06_q4.tex:41-42,48-50,72-73`;
`q2_work/q2_final/tex/04_q2_v2.tex:15,202-210`.

B3. **P4.3 is entirely missing.** There is no sensitivity to the proportion of
the group responding. `q4_responders.csv` is only 8 x P. Plan G6 is
unaddressed. Evidence: grep of `q4_index.py`, `06_q4.tex`, `q4_suggestions.md`;
`q4_index.py:80-85`.

B4. **Expected responders are misdefined.** P is a group-level any-response
probability from a trial-level `ResponseYesNo` model (`q3_response.py:178-186`),
so N x P is an all-or-none upper bound, not the expected count of responding
individuals. At flat 4 m, R=5.57 but the independent-bird conversion is 1.11.
No assumption statement, no q. Evidence: `q4_index.py:83`;
`q4_responders.csv`; `q3_response.py:182,186`; Data02.

B5. **The paper does not contain its own results and cannot compile as
delivered.** No radius or responder number appears in `06_q4.tex`; F9.pdf is
referenced but absent and is not generated by any Q4 code; TODO/XX
placeholders remain. Evidence: `06_q4.tex:47,49,67`;
`2026APMCM_C_Q1Q3/figures/` contains F8 but no F9; `q4_index.py:122` writes
only F8.

### Major

M1. **No uncertainty propagation.** Q2 supplies same-estimator/k-profile/
model-form intervals and Q3 supplies bootstrap P intervals; Q4 reports points
only. Using the pointwise Q3 P lower bound, E=0.5 is never reached for any type
(radius unbounded below); using the upper bound gives 66.4/123.9/174.0 m.
The 20% scenario with P upper bounds gives 36.7/80.6/111.4 m, contradicting a
blanket "all not_crossed". Evidence: `q3_presp.csv` ci columns;
`04_q2_v2.tex:202-210`; `q4_radius.csv`; computed in audit.

M2. **P grid exceeds behavioural support.** 4 m and 256 m are outside Data02's
5-200 m range and outside Q3 v2's declared support; they are model
extrapolations and are not flagged. Radius impact is small (<=2.8 m), but the
index and responder rows at the endpoints are unsupported. Evidence: Data02
min/max; `q3_work/fix/run_all.py:53-55`; `q3_presp_v2.csv`.

M3. **`q4_suggestions.md` item 1 mislabels the outcome variable.** It reports
1 "response event" from the tuple flat 3/0, mod 3/0, tv 2/1; those are heads-up
events. Data02 has 6/8 any-responses at 150 m. The response-rate estimate is
observed, not extrapolated; only the conditional heads-up latency is based on
one event. Evidence: Data02 rows at Distance=150; `q3_pred.csv:2-10`;
`q4_suggestions.md:8-13`; the same conflation appears in `q3_notes.md:38-41`.

M4. **`q4_suggestions.md` item 4 overclaims a 150 m contact boundary.** All
E=0.5 radii are 39.7-128.8 m, so 150 m is outside every effective radius. The
0.73 -> 0.67 "decline" is a model average; raw call response rates are 0.714 at
50 m and 0.750 at 150 m. Q3 P at 200 m is still 0.569-0.694. Evidence:
`q4_suggestions.md:31-38`; computed from `q3_presp.csv` and Data02.

M5. **`q4_suggestions.md` item 6 treats statistical separation as structural
impossibility and extrapolates to deterrent failure.** Controls are silent by
design, and 0/139 has a 95% upper bound of 2.62%. No deterrent experiment
exists. Evidence: `q4_suggestions.md:48-53`; `04_q2_v2.tex:53-55`;
`q3_rate.csv:5`; exact binomial CI computed.

M6. **Paper P4.5 contains a factual error about distance support and an
unsupported recognition claim.** Playback distances stop at 200 m, not 256 m;
all observed 256 m fidelities are below 0.5 and F=0.5 distances are 92.5-144.6
m, so "recognition may persist further" is contradicted by Q2 v2, which
explicitly says a "tv >= 256 m" claim must be withdrawn and that only the
uncertainty layer, not the point estimates, changed. Evidence:
`06_q4.tex:60-61`; Data02; `04_q2_v2.tex:49,226-229,359-366`.

M7. **Paper P4.6 states unsupported causal effects of vessel/noise exposure.**
No vessel, noise-floor or sea-state measurement enters Q4; the decay scenario
is hypothetical. The recommendations must be framed as conditional hypotheses
with the evidence gap stated. Evidence: `06_q4.tex:67-74`; `q4_scen.csv`
columns contain only threshold/decay/radius.

### Minor

m1. Scenario radii use `round(F,4)*round(P,4)` while the radius table uses the
rounded exact product; E=0.6 differs by 0.06-0.11 m (34.1 vs 34.04, 51.5 vs
51.61). `q4_index.py:95`; `ex1_work/crosswalk/notes.md:88`.

m2. Six of 21 `index` cells differ from the naive rounded-column product by
<=3.3e-5. Correct at source precision, but document it. `q4_index.py:56-58`.

m3. Output/input paths do not match the handover layout: code reads/writes
`out/tables` and `out/figures`, package stores `data_derived`; no `makedirs`.
The documented command exits 1. `q4_index.py:28-30,46,122`;
`2026APMCM_C_Q1Q3/README.md:322`.

m4. Committed F8.pdf is not byte/geometry reproducible from the tracked code
(17,781 vs 56,736 bytes; MediaBox 568.3x352.6 vs 576x360; content identical).
`2026APMCM_C_Q1Q3/figures/F8.pdf`; `manifest.csv:48`.

m5. "The nine combinations" (`06_q4.tex:42-43`) excludes the three baseline
decay-0 cells that the CSV also reports (3 thresholds x 4 decay levels = 12
rows), including the only E=0.6 crossings (mod 34.1, tv 51.5 m). Cosmetic, but
the text and table scope should be made consistent.

m6. `sec:q2` is unresolved in the Q1Q3 package because `04_q2.tex` lives only
in `q2_work/q2_final/tex/`. Integration issue.

m7. The suggestions opener claims every item carries a Q3 number; item 2 has
none, and item 5 points to a section that does not quantify vessel noise.
`q4_suggestions.md:3-4,44`.

m8. The decay scenario scales E by `1-decay` rather than recomputing F from
`r -> (1-decay)r`; the actual F ratio at 20% is 0.785-0.790, so the code
understates the F loss by 1.0-1.5 percentage points. `q4_index.py:95`; computed
from `q2_composite_weighted.csv`.

m9. R uses N=8 for all groups, but the Q3 P model already conditions on
Npenguins=8; a genuine N sensitivity would need P recomputed at each N (N OR
0.942 per bird, p=0.005; `q3_logit.csv:7`). `q4_index.py:38,83`.

m10. README language "20% noise makes communication fail" (`README.md:331`)
conflates correlation decay with noise and ignores the point-estimate caveat.
Not in the paper section, but it propagates the overclaim.

## 8. Top fixes, in order

1. **State the true F weighting and run the sensitivity.** Either keep the
   equal-weight Fisher main model (matching Q2) and add entropy/Q1-info
   sensitivities with the E radii 18.8/66.5/91.6 and 46.8/96.4/141.1 m, or
   switch the main model to entropy and refit everything. Delete the
   "conclusions do not hinge" sentence.
2. **Separate recognition from effectiveness.** Keep E=0.5 as the
   effectiveness radius; for the problem's 0.5/0.6/0.7 recognition scenario,
   threshold F and report Q2's 92.5/70.9/48.9, 144.6/121.0/93.6 and
   131.8/129.9/127.2 m, or explicitly define reachable E thresholds
   (e.g. 0.4/0.5/0.6). Remove the 20%-vs-0.7 equivalence; replace XX% with
   "undefined at 20%; at 10% the E radius falls 47/26/24%".
3. **Implement P4.3.** Report R=N x q x P for q in {0.3,0.5,0.7,1.0}, plus the
   independent-bird conversion q=1-(1-P)^(1/N); report R at d* (5.42/5.69/5.93
   under all-N; 1.63/1.71/1.78 at q=0.3) and state the all-or-none assumption.
4. **Propagate uncertainty.** Carry Q3 P CI and Q2 F intervals into E, radius,
   R and every scenario cell; label 20% `not_crossed` as point-only and report
   the P-upper radii 36.7/80.6/111.4 m.
5. **Fill the paper results and remove placeholders.** Report d*=39.7/89.1/128.8
   m and the E=0.6 values; replace TODO m with 40-130 m (E radii); generate F9
   or drop the reference; fix 256->200 m; delete the recognition-persistence
   claim.
6. **Correct the suggestions.** Item 1: 6/8 any-responses vs 1/8 heads-up
   events; item 4: remove the 150 m boundary and use 40-130 m, flag model vs
   raw; item 6: report 0/139's CI and the silent-control design, and remove the
   deterrent-failure inference.
7. **Reframe P4.6.** Present vessel/noise effects as untested hypotheses with
   explicit conditions and limitations; do not claim measured degradation.
8. **Restrict P to 5-200 m or flag 4/256 as extrapolation**, and use Q3 v2 P
   (radii 39.8/91.9/128.2 m) with its `in_support` field.
9. **Fix reproducibility plumbing.** Point `q4_index.py` at `data_derived/` (or
   document staging), create output directories, and regenerate F8 from the
   tracked code.

## 9. Audit artifacts

| Path | Content |
|---|---|
| `q4_work/audit/code_copy/` | isolated code + staged inputs |
| `q4_work/audit/repro_stdout.log`, `repro_stderr.log`, `repro_exit_code.txt` | run logs, exit 0 |
| `q4_work/audit/audit_calcs.py`, `audit_calcs_out.txt` | independent formula/radius/scenario checks |
| `q4_work/audit/package_layout_test/run.log` | documented-layout failure (FileNotFoundError) |
| `q4_work/audit/q4_repro_diff.md` | reproduction diff |
| `q4_work/audit/pdf_png/F8_committed.png`, `F8_repro.png` | rendered F8 comparison |
