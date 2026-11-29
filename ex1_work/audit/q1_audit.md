# Q1 deliverable audit — 2026 APMCM Problem C, Problem 1

Sub-agent A, 2026-11-29. Scope: independently reproduce and audit the existing Q1
work in `2026APMCM_C_Q1Q3/` (code, tables, figures, `paper_sections/03_q1.tex`,
`README.md`). Nothing under `2026APMCM_C_Q1Q3/`, `q2 yazeli/` or the repo root was
modified. All artefacts of this audit live under `ex1_work/audit/`.

Inputs audited:

- `2026APMCM_C_Q1Q3/code/q1_features.py`, `q1_clf_bench_v2.py` (+ `q1_clf_extended.py`)
- `2026APMCM_C_Q1Q3/data_derived/q1_*.csv`, `q1_notes.md`, `q1_clf_bench_v2_notes.md`
- `2026APMCM_C_Q1Q3/figures/F2.pdf`, `F3.pdf`, `F3_bench_v2.pdf`
- `2026APMCM_C_Q1Q3/paper_sections/03_q1.tex` (Q1 chapter), `02_data.tex`, `05_q3.tex`
- `2026APMCM_C_Q1Q3/README.md`, root `README.md`, `manifest.csv`

Reproduction details and per-file diffs are in `ex1_work/audit/repro_diff.md`.
Both required scripts exit 0. The committed tables reproduce; the only non-timing
numeric difference is LDA-on-S1 per-class F1 (<= 4.6e-3, accuracy unchanged).

## 0. Verdict in one paragraph

The Q1 package is a competent, mostly reproducible descriptive + benchmark study.
R1 (descriptives/figures), R2 (comparison), R4 (three-class classifier) are met. R3
(influencing factors) and R5 (nonparametric coverage) are partial; R7 (key-measure
hand-off) is partial and its cross-reference to Q2 is factually unsupported; R6
(combining classification with propagation/playback to discuss information function
and transmission robustness) is absent. The strongest new finding is that the single
FDR-significant continuous difference in the whole analysis — `Fpeak` flat vs mod —
is a **mixture-proportion effect**, not a location shift: 9.1% of flat calls but 37.5%
of mod and 37.5% of tv calls have `Fpeak < 500` Hz, and 21 of those 28 low calls have
`Fpeak` within 5% of `F01` (i.e. the strongest spectral peak is the fundamental).
The paper reads this as "flat calls have a substantially higher peak frequency".

## 1. R1–R7 checklist

Status key: PASS = requirement met with verifiable evidence; PARTIAL = some required
content exists but a material part is missing or unsupported; GAP = not done.

| # | Requirement | Status | Primary evidence | What is missing |
|---|---|---|---|---|
| R1 | Descriptive statistics + visualisations for duration, F01/F02, Fpeak, Q25/Q50/Q75, PulseRate | **PASS** | `q1_descriptive.csv` 24 rows (3 types x 8 measures) with `n, n_missing, median, q1, q3, mean, sd`; `figures/F2.pdf` 4x2 violin panels covering all 8 measures; `03_q1.tex` Table 1 (lines 24–42) matches the CSV to rounding (21/21 cells, half-up) | Per-cell n for PulseRate (mod 34/40, tv 20/24) is not shown in Table 1; the text calls the table's three empty cells "two cells" |
| R2 | Compare principal differences among flat / modulated / two-voice | **PASS** | Table 1; `q1_tests.csv` KW rows 2/4 (F01 p_fdr=0.0310061, Fpeak p_fdr=0.0129572); MWU row 18 (Fpeak flat–mod δ=0.409091, p_fdr=0.0243571); F02 presence 24/24 tv vs 0/84 flat+mod; `F2.pdf` | The *explanation* of the only significant continuous difference is wrong (see §6, N1): it is a mixture proportion, not a location shift. No multivariate/ordination comparison and no date/session adjustment |
| R3 | Identify the main influencing factors | **PARTIAL** | `q1_key_measures.csv`: RF importance rank has_F02=1, PulseRate=2, Fpeak=3, duration=4, F01=5, Q25=6, Q50=7, Q75=8; kept = has_F02, PulseRate, Fpeak; `03_q1.tex` lines 121–126 | No definition of "influencing factor"; one in-sample RF impurity-importance fit (500 trees, SEED=20261126), no permutation importance, mutual information, CV stability, or multivariate coefficients; F01 is FDR-significant (p_fdr=0.031) yet dropped by the arbitrary "rank <= 3" rule (rank 5) with no sensitivity analysis |
| R4 | Build a three-class classifier | **PASS** | `q1_clf_bench_v2.csv` 24 rows = 8 models x 3 feature sets, LOOCV 108 folds, in-fold StandardScaler for LDA/LOGREG/SVC/KNN; best S2 0.944444 (logreg, GNB), S1 max 0.527778 (ET), random baseline 0.3333; `F3_bench_v2.pdf`; confusion matrix in `F3.pdf` (42/2/0; 6/34/0; 0/0/24) | Paper's chosen figure `F3_bench_v2.pdf` has no confusion matrix; paper says "we do not rank them" while the notes recommend logreg; the caption "close to the 33.3% chance level" is statistically imprecise (§1.1 R4, N5) |
| R5 | At least two nonparametric tests for differences among call types | **PARTIAL** | `q1_tests.csv` 32 rows: 8 Kruskal–Wallis + 24 Mann–Whitney, BH-FDR, Cliff's delta; KW significant for F01/Fpeak; MWU localises Fpeak flat–mod | F02: KW row 3 blank and all three MWU rows 15–17 blank; PulseRate: KW row 8 blank and MWU rows 30–31 blank; no presence/absence Fisher test; MWU is the post-hoc of KW, so there is no independent second test family (no permutation/KS robustness test) |
| R6 | Combine classification results with propagation and playback data; discuss information function and transmission robustness | **GAP** | `03_q1.tex` lines 121–126 contain one sentence: retained measures "enter the degradation models of Section q2"; `05_q3.tex` lines 117–124 mention that Q1/Q2/Q3 "meet" but use no Q1 result; Q2 `README.md` states it does not use Q1 classifier outputs | No quantitative combination of classifier output (per-class F1, confusion structure, structural flags) with Q2 F(d) or Q3 P(d); no information-function argument; no robustness ranking of the three call types |
| R7 | Select key acoustic measures for subsequent signal-degradation and behavioural-response models | **PARTIAL** | `q1_key_measures.csv` keeps has_F02, PulseRate, Fpeak with a stated rule; `03_q1.tex` lines 121–126 list them | Hand-off is asserted, not implemented: Q2 uses correlation curves by official call-type label (Q2 README: "Q2 直接使用官方文件标签，不使用 Q1 分类器的预测类别"), and neither `q2 yazeli/*.py` nor `q3_response.py` mentions F02/Fpeak/PulseRate/key measures. Selection stability is untested (R3) |

### 1.1 Requirement-by-requirement detail

**R1 — PASS.** `q1_descriptive.csv` has the full 3 x 8 grid. Rows 3 and 11 (F02 for
flat/mod) and row 8 (PulseRate for flat) carry `n=0` and blank statistics, which is
honest. `F2.pdf` has one panel per measure; the F02 panel shows only tv and the
PulseRate panel has no flat violin, both correct. The paper's Table 1 reproduces all
21 median[IQR] cells under round-half-up (C02 in `logs/check_claims.log`). The only
transparency defect is that Table 1 does not print per-cell n, so a reader cannot see
that the PulseRate summaries for mod and tv are based on 34/40 and 20/24 calls, not
40/24 (see N4).

**R2 — PASS (descriptive), with a major interpretive error in the principal
continuous finding.** All eight measures are compared, the structural F02 difference
is correctly identified, and the tests/effect sizes are correct. But the paper's
headline continuous claim ("flat calls have a substantially higher Fpeak", "Peak
frequency separates flat calls from modulated and two-voice calls", F2 caption) is
not supported as stated:
- low-`Fpeak` (<500 Hz) share: flat 4/44 = 9.1%, mod 15/40 = 37.5%, tv 9/24 = 37.5%
  (Fisher exact flat–mod p=0.0034; flat–tv p=0.0082; mod–tv p=1.0);
- among high-mode calls (Fpeak >= 500), medians are flat 929.5, mod 895.0, tv 895.0
  Hz, and flat–mod Mann–Whitney p=0.140, flat–tv p=0.359.
So the FDR-significant flat–mod difference is a difference in the *proportion of
calls whose strongest peak collapses onto the fundamental*, not a shift of the
high-frequency mode (the exploratory Fisher tests are uncorrected; the high-mode MWU
tests are the relevant location check). The paper reports the Cliff's delta correctly
but misreads its mechanism. This also means the F2 caption's "separates flat from ... two-voice" is an
overstatement (flat–tv p_fdr=0.0618, high-mode p=0.359).

**R3 — PARTIAL.** The words "factor", "influence", "importance" and "important" do
not occur anywhere in `03_q1.tex` or `README.md` (grep), so the paper never presents an
influencing-factor analysis; the only evidence is `q1_key_measures.csv`, a
two-criterion filter (FDR-significant AND RF rank <= 3). The RF importance
comes from a single full-data fit, not from held-out folds, so it is an in-sample
impurity importance with no uncertainty. It ranks F01 fifth even though F01 is the
second-most-significant KW measure (p_fdr=0.0310 vs Fpeak 0.0130), and Q50 seventh
although Q50 has raw KW p=0.0402 (FDR 0.0805). The rule then drops F01. There is no
permutation importance, no mutual information, no logistic/LDA coefficient table, no
decision-rule summary, and no sensitivity of the kept set to the rank threshold. The
paper's claim that has_F02/PulseRate/Fpeak are "both informative and highly ranked"
is therefore only half-verified.

**R4 — PASS.** The benchmark is well constructed: LOOCV (108 folds), scaling and
median imputation inside the training fold, three feature sets, 8 models, random
baseline, per-class F1, bootstrap interval. Accuracy reproduces exactly. Caveats:
1. The paper's caption "no classifier exceeds 52.8%, close to the 33.3% chance level"
   is statistically imprecise in both directions. Against 1/3, ET's 57/108 is
   p=2.46e-5 (95% CI 42.9–62.5%), so 52.8% is not "close" to 33.3%. But the classes
   are imbalanced (44/40/24), so the majority-class baseline is 40.7%: against that,
   ET p=0.0076, SVC (56/108) p=0.013 and RF (54/108) p=0.032 are above baseline, while
   HGB p=0.19, GNB p=0.072 and KNN p=0.10 are not, and LDA/logreg (42/108) are *below*
   the majority baseline. The honest statement is: S1 carries a modest but real
   signal for the best models (<= +12.0 pp over the majority baseline), far below the
   93–94% reached with structural flags. The paper should state which baseline it
   uses; "33.3% chance for three balanced classes" is not the task's class balance.
2. The paper says "we do not rank them" but `q1_clf_bench_v2_notes.md` recommends
   `logreg + S2` and the README bolds logreg/GNB at 0.944. Minor narrative
   inconsistency.
3. No confusion matrix in the cited figure; the v1 `F3.pdf` does contain one
   (S2 RF, 42/2/0; 6/34/0; 0/0/24), so the capability exists but was dropped from the
   paper figure.
4. The bootstrap CI resamples the 108 LOOCV correctness indicators as if independent;
   LOOCV folds share 107/108 training samples, so the interval is not a valid
   generalisation CI. Wilson CI in `q1_features.py` has the same issue.

**R5 — PARTIAL.** Two named nonparametric tests are present and correctly applied:
Kruskal–Wallis (3 groups) and Mann–Whitney U (pairwise), with BH-FDR and Cliff's
delta. That satisfies the letter of "at least two". The coverage is incomplete:
`q1_tests.csv` has 7 blank rows — F02 KW (row 3), the three F02 MWU rows (15–17),
PulseRate KW (row 8), and the two PulseRate MWU rows with an empty flat group
(rows 30–31). The one PulseRate test that is possible,
mod vs tv, exists (row 32: U=279, p_raw=0.278497, p_fdr=0.48104). No presence/absence
test is used for F02/has_pulse even though a Fisher exact test is natural and would be
significant. The paper then writes "pulse rate do[es] not reach significance", which
implies a test was run across call types; only one pairwise comparison was run.
Additionally, KW and MWU are the same rank-based family; the internal EX1 plan's
"at least one robustness test" (permutation/KS) is not met.

**R6 — GAP.** There is no Q1-level synthesis. `03_q1.tex` ends with a single sentence
claiming the retained measures enter Q2. `05_q3.tex` has one paragraph saying distance
affects recognition (Q2 fidelity) more than response (Q3), and that this is where the
three analyses meet — but it never uses Q1's classification results, per-class
performance, or key measures. Q4's index E=F·P uses only Q2 and Q3. The required
"information function" discussion (what the structural difference — second fundamental,
pulse — is *for*) and the "transmission robustness" ranking are absent. The closest
available material would be Q2's call-type-specific F(d) and Q3's call-type response
probabilities, neither of which is joined to Q1's classifier output anywhere in the
repo.

**R7 — PARTIAL.** A selection exists and is documented, but the "for subsequent
models" half is not true. Q2 models the fidelity of the whole signal per official
call-type file (spectrogram/amplitude/envelope correlations), not Fpeak/F02/PulseRate;
its README explicitly says it does not use Q1 outputs. Q3 uses `CallType`, distance,
context and group size, not the key measures. Grep across `q2 yazeli/*.py` and
`2026APMCM_C_Q1Q3/code/q3_response.py` finds no reference to `F02`, `Fpeak`,
`PulseRate` or `q1_key_measures`. The sentence "These enter the degradation models of
Section q2" is therefore an unsupported cross-reference. The selection itself is also
unstable (R3).

## 2. Numeric claims in `03_q1.tex` vs the CSVs

Every numeric claim in the Q1 chapter was checked with
`ex1_work/audit/scripts/check_claims.py` (log: `ex1_work/audit/logs/check_claims.log`)
against the committed CSVs. Separately, `ex1_work/audit/scripts/indep_q1.py`
re-implements the statistics from the raw CSV without importing the Q1 code: it
matches `q1_descriptive.csv` to 5.6e-17 and `q1_tests.csv` to 1.1e-6 (6-significant-
digit rounding), so the tables are correct as well as reproducible.
Result: 18 of 19 checks pass; one fails (C14b).

| ID | Claim (03_q1.tex) | Actual (committed CSV) | Verdict |
|---|---|---|---|
| C01 | n=108; flat 44 / mod 40 / tv 24 | 108; 44/40/24 | PASS |
| C02 | Table 1, 21 median[IQR] cells | all 21 match with round-half-up (e.g. F01 mod 287[272–298.5→299]; Q50 mod 864.5→865; Q50 tv 844.5→845; F01 tv 274.5→275) | PASS |
| C03 | KW F01 p=0.031, Fpeak p=0.013 | 0.0310061, 0.0129572 | PASS |
| C04 | duration/Q25/Q50/Q75 not significant | 0.408052 / 0.408052 / 0.0804951 / 0.771175 | PASS |
| C05 | Fpeak flat–mod δ=0.41, p=0.024 | 0.409091, p_fdr=0.0243571 (raw 0.001282) | PASS |
| C06 | Fpeak flat–tv δ=0.38, p=0.062 | 0.378788, p_fdr=0.0618156 | PASS |
| C07 | F01 flat–tv δ=0.40, p=0.062 | 0.396780, p_fdr=0.0618156 | PASS |
| C08 | S1 range 38.9–52.8%, best ET | 0.388889 (LDA), 0.527778 (ET) | PASS |
| C09 | mean 46.6 → 93.1 (+46.4 pp), 8/8 improve | 46.64 → 93.06, +46.41 pp, 8/8 | PASS |
| C10 | S2 logreg/GNB 94.4, RF/ET/SVM/kNN 93.5, LDA 90.7 | exactly these (HGB also 90.7, omitted from the sentence) | PASS |
| C11 | 1/108 ≈ 0.93 pp | 0.9259 | PASS |
| C12 | leader bootstrap CI spans 93.5–94.4 band | all six CIs cover the band | PASS |
| C13 | S3 0.3 points below S2 | 93.06 vs 92.71 = −0.347 pp | PASS (1 dp) |
| C14a | tv F1 0.11–0.33 on S1 | 0.1081 (LDA) – 0.3256 (GNB) | PASS |
| C14b | tv F1 0.98–1.00 on S2 | **0.9231 (LDA) – 1.0000** | **FAIL** |
| C14c | flat/mod F1 0.92 and 0.91 | RF S2: 0.9247 / 0.9067 (logreg: 0.9362 / 0.9189) | PASS for RF; ambiguous model attribution |
| C15 | binary flat–mod 67.9% (57/84), LDA 57.1% | 0.678571 (57/84), 0.571429 | PASS |
| C16 | every classifier >90% on S2 | min 0.907407 (HGB, LDA) | PASS |
| C17 | leading six within 1–2 calls | range 0.00926 = 1.00 call | PASS |

**The one numeric mismatch:** "its F1 rises from 0.11–0.33 on S1 to 0.98–1.00 on S2"
is false for LDA, whose S2 tv F1 is 0.9231. The 0.98–1.00 range is true for 7 of 8
models (SVC 0.9787, the rest 1.0000) and for the six-model leading group, but not for
all eight classifiers as the sentence implies. Correct range: 0.92–1.00.

### 2.1 Non-numeric / interpretive claims that the CSVs contradict

These are not "wrong arithmetic"; they are statements the data do not support. They
matter more than the F1 rounding.

1. **"Two cells are structurally empty"** (line 9). Table 1 has three empty cells:
   F02 flat, F02 mod, PulseRate flat. It also implies PulseRate is complete for
   mod/tv, which it is not.
2. **"pulse rate is absent in flat calls, whereas modulated and two-voice calls do
   [carry pulse rate]"** (lines 17–19). Data: PulseRate is missing for 44 flat **plus
   6 mod and 4 tv** calls (`q1_descriptive.csv` rows 16 and 24: n=34/40 and 20/24).
   Only the flat absence is structural; the other 10 are ordinary missing data. The
   F2 title "F02/PulseRate missing by design" repeats the overstatement.
3. **"Duration, the spectral quartiles Q25/Q50/Q75, and pulse rate do not reach
   significance"** (lines 63–64). No Kruskal–Wallis test was run for PulseRate
   (`q1_tests.csv` row 8 is blank). The only PulseRate test is mod vs tv
   (row 32: p_raw=0.278497, p_fdr=0.48104). "Does not reach significance" is true of
   that one test but should not be phrased as a three-group result.
4. **"the second harmonic is present only there"** (line 70). F02 is not a harmonic:
   F02/F01 ranges 1.068–1.247 (median 1.110, mean 1.123, n=24); no tv call has
   F02 > 1.5·F01. The correct term is second fundamental, as `02_data.tex` uses. The
   two fundamentals differ by 17–60 Hz (median 29.5 Hz), which is close to the
   tv PulseRate range (17.6–60 Hz) — see N2.
5. **"no classifier exceeds 52.8%, close to the 33.3% chance level"** (lines 89–90).
   57/108 vs 1/3 is exact-binomial p=2.46e-5 (95% CI 42.9–62.5%). Against 1/3 the
   best S1 model is significantly above chance; against the task's majority baseline
   (44/108 = 40.7%) it is +12.0 pp (p=0.0076). Either way, S1 is far below S2, not at
   chance; see N5 for the baseline choice.
6. **"Peak frequency separates flat calls from modulated and two-voice calls"** (F2
   caption). flat–tv p_fdr=0.0618 and high-mode flat–tv p=0.359; "separates" is only
   defensible for flat–mod, and there it is a mixture-proportion effect (§6, N1).
7. **"We do not rank them"** (line 101–102) vs the notes' explicit
   "Recommendation: logreg + S2_plus_flags" and the README's bold 0.944 cells. Minor
   inconsistency, not a data error.

### 2.2 README claims (Q1 part)

`2026APMCM_C_Q1Q3/README.md` §1.1 correctly reports the 44/6/4 PulseRate breakdown,
so it is *more* accurate than `03_q1.tex` on that point. Its remaining Q1 claims were
checked against the CSVs:

- §1.1 F02 84 = flat 44 + mod 40; PulseRate 54 = flat 44 + mod 6 + tv 4: **true**.
- §2.3 classifier table (logreg 0.389/0.944/0.944; GNB 0.481/0.944/0.944; RF
  0.500/0.935/0.935; ET 0.528/0.935/0.935; SVC 0.519/0.935/0.935; kNN
  0.472/0.935/0.926; LDA 0.389/0.907/0.889; HGB 0.454/0.907/0.907): **true**, matches
  `q1_clf_bench_v2.csv`.
- §2.3 "S1 最好 52.8%；S2 平均 +46.4 pp；8/8 全部提升；S2→S3 −0.3 pp": **true**
  (46.64 -> 93.06, +46.41; −0.347 pp).
- §2.3 "其余 6 项不显著": **misleading** — F02 and PulseRate were not tested at all
  (KW rows blank); only 4 of the 6 were tested and non-significant.
- §2.3 "tv 从 S1 的 0.11–0.33 升到 S2 的 0.98–1.00": **false for LDA**
  (S2 tv F1 = 0.9231), same as C14b.
- §2.4 / root README §6 "八个分类器都停在 39–53%（接近 33.3% 的随机基线）":
  **imprecise framing** — 57/108 vs 1/3 has p=2.46e-5, but the task's classes are
  44/40/24, so the majority baseline is 40.7%: ET is +12.0 pp above it (p=0.0076),
  HGB/KNN/GNB are not significant, and LDA/logreg are below it. S1 is far below S2,
  not at chance (see N5).
- §2.3 binary 67.9% [57.3, 76.9], LDA 57.1%: **true** (`q1_clf_2class.csv`).
- §2.3 "flat 0.92、mod 0.91 是主要混淆对": **true for RF** (0.9247/0.9067); not the
  leading model (logreg 0.9362/0.9189), but the numbers are in the table.
- §6 "三分类准确率（S2 最佳）0.944"; "二分类 0.679 [0.573, 0.769]": **true**.

## 3. Data-integrity checks on Data01

File: `2026APMCM_C_Q1Q3/data/raw/Data01_AfricanPenguins_seasurface_calls_acoustics.csv`
(identical SHA256 in the audit copy: `1328f926...7d02e`).

| Check | Expected | Observed | Verdict |
|---|---|---|---|
| Shape | 108 x 11 | 108 x 11 | OK |
| Call-type counts | 44 / 40 / 24 | flat 44, mod 40, tv 24 | OK |
| F02 missing | 84, flat+mod only | 84 = flat 44 + mod 40; present 24/24 tv; 0 present outside tv | OK |
| PulseRate missing | 54 | 54 = flat 44 + mod 6 + tv 4; present mod 34, tv 20, flat 0 | OK |
| Duplicate rows | none | 0 full-row, 0 ignoring Date | OK |
| Negative/zero/non-finite values | none | 0 in all 8 numeric columns | OK |
| Duration range | plausible | 0.1835–0.6506 s | OK |
| Quartile ordering | Q25<=Q50<=Q75 | 0 violations | OK |
| F02 > F01 | expected | 0 violations; ratio 1.068–1.247 | OK, but not a harmonic |
| Fpeak < F01 | impossible? | 14 rows (12.9%); 21/108 have Fpeak within 5% of F01 | **Data-structure issue** (N2) |
| PulseRate = 60.0 | — | exactly one tv call; next highest 52.8 | Possible cap/rounding (N12) |
| Location | 105/3 | FalseBay 105, Seapoint 3 (all 3 are tv) | OK, excluded from models |
| Date | 16 sessions | 16 distinct dates; 25/108 calls on 2022-06-28; 4 dates have all 3 types | **Pseudo-replication risk** (N8) |

No missing, duplicated or impossible values were found. The integrity problems are
structural/interpretive, not corrupt data: the Fpeak bimodality, the non-harmonic F02,
the 10 non-flat PulseRate gaps, and the date/session clustering.

## 4. Code and environment issues

1. **Seeds.** `q1_features.py` uses `SEED=20261126`, `q1_clf_bench_v2.py` uses
   `SEED=0`. They are hard-coded and documented only in the v2 header. The audit
   confirms determinism: RF/ET/HGB/LOGREG/SVC/KNN/GNB predictions reproduce exactly.
2. **LDA version sensitivity.** One LDA-S1 fold changes its wrong-class
   assignment between scikit-learn 1.9.1 (committed) and 1.9.0 (audit), changing
   per-class F1 by <= 4.6e-3 with accuracy fixed at 42/108. This is a version
   sensitivity, not a random seed issue.
3. **Global-median leakage in v1.** `q1_features.py` A03 builds `S3_plus_pulse` with
   `df["PulseRate"].fillna(df["PulseRate"].median())` computed on all 108 calls before
   LOOCV. That leaks test-fold information into the imputation. `q1_clf_bench_v2.py`
   fixes this by imputing from the training fold only. The paper uses v2, so the
   paper's S3 result is clean; the committed `q1_clf.csv` S3 row is not. Do not cite
   `q1_clf.csv` as a leakage-free result.
4. **Hard-coded paths.** None effective: both scripts use
   `Path(__file__).resolve().parents[1]`. The docstrings mention
   `C:\Users\86136\...` and the console prints mojibake for the Chinese path, but
   execution is path-independent. `config.py` is consistent.
5. **Performance/logging.** `q1_features.py` takes 477 s and emits 488 KB / 1,618
   repeated joblib `UserWarning`s because RF is fit with `n_jobs=-1` inside the LOOCV
   loop; stdout is buffered, so there is no progress output. `q1_clf_bench_v2.py`
   completes in 118 s with clean stderr by parallelising folds and using
   `n_jobs=1`. The v1 script is functionally correct but operationally poor.
6. **Environment provenance.** Three incompatible version sets are claimed or used
   (v2 header: Python 3.13 / numpy 2.5.5 / pandas 2.3.3; README §9: Python 3.13 /
   numpy 2.5.5 / pandas 3.1.1; audit: 3.14.6 / 2.4.6 / 3.0.3). There is no
   `requirements.txt`, lockfile or container. The committed run cannot be recreated
   from the repo; only the algorithm-level result can.
7. **`manifest.csv` is stale for the CSV/MD deliverables.** It records CRLF
   sizes/hashes, but `.gitattributes` normalises `*.csv` to LF on checkout. Example:
   `q1_descriptive.csv` manifest 1,654 B / `7FE5CE63BCD4`, actual 1,629 B /
   `780DA2263823`; `q1_notes.md` manifest `E794797A094C`, actual `E68622ECDEE0`.
   Binary (`.pdf`, `.png`) and `.py` entries still match. The manifest therefore
   cannot be used as an integrity check for the data tables.
8. **No pipeline to the deliverable.** Both scripts write `out/tables/` and
   `out/figures/`; the committed `data_derived/q1_*.csv` are manual copies of an
   earlier run. There is no command, log or checksum connecting raw data to the
   committed tables.
9. **Figures.** Regenerated PDFs differ in byte size (matplotlib/font embedding) but
   render identically: F2 8 panels, F3 confusion matrix 42/2/0; 6/34/0; 0/0/24,
   F3_bench_v2 bars. Figure reproducibility is visual, not byte-level.
10. **`q1_clf_extended.csv` is an uncited third benchmark.** It uses unscaled
    features (LOGREG capped in 73–83/108 folds, SVC/KNN at 50%), is not cited in
    `03_q1.tex` or the README delivery list, and should not be mixed with the v2
    table. It reproduces except the same LDA-S1 F1 cell.

## 5. The expected gaps G1–G6: confirmed or refuted

| ID | Expected gap | Verdict | Evidence |
|---|---|---|---|
| G1 | No formal "main influencing factors" analysis | **CONFIRMED (PARTIAL)** | Only `q1_key_measures.csv` RF ranks; single in-sample fit; no permutation/MI/coefficients/stability; F01 dropped despite FDR significance (R3) |
| G2 | F02/PulseRate between-group tests are blank rows | **CONFIRMED, with nuance** | `q1_tests.csv` row 3 (F02 KW), rows 15–17 (F02 MWU), row 8 (PulseRate KW), rows 30–31 (PulseRate flat–mod/flat–tv) are blank. But row 32 (PulseRate mod–tv) exists: U=279, p_raw=0.278497, p_fdr=0.48104. So "blank" is not total for PulseRate; and no presence/absence Fisher test was used for F02 |
| G3 | Domain-standard DFA not in the benchmark | **PARTIALLY REFUTED** | LDA *is* in the benchmark (S1 0.3889, S2 0.9074, S3 0.8889), and LDA is discriminant-function analysis. What is missing is the domain protocol (stepwise variable selection + permutation test as in Favaro 2014/2015, Osiecka 2023) and the paper never labels the LDA as DFA. Downgrade to a method-framing gap, not a missing method |
| G4 | No confusion-matrix figure | **PARTIALLY REFUTED** | `figures/F3.pdf` contains an S2-RF confusion matrix (42/2/0; 6/34/0; 0/0/24), reproduced exactly. The *paper* cites `F3_bench_v2.pdf`, which has no confusion matrix, and there is no per-class error analysis beyond F1. So the package has one; the paper does not use it |
| G5 | Cross-question synthesis with Q2/Q3 only one sentence | **CONFIRMED** | `03_q1.tex` lines 121–126: one sentence. `05_q3.tex` lines 117–124 has a decoupling paragraph, but it uses neither Q1 classification results nor Q1 key measures. Q4 uses Q2+Q3 only |
| G6 | Reproducibility unverified | **RESOLVED by this audit** | Both required scripts exit 0; all tables reproduce except LDA-S1 per-class F1 and timings; see `repro_diff.md`. Provenance caveats remain (§4.6–4.8) |

## 6. New issues found (beyond G1–G6)

Severity in brackets.

- **N1 [High] Fpeak is bimodal in all three call types, and the only significant
  continuous difference is a mixture-proportion effect.** Low-Fpeak (<500 Hz) shares:
  flat 9.1%, mod 37.5%, tv 37.5% (Fisher flat–mod p=0.0034, flat–tv p=0.0082,
  mod–tv p=1.0). High-mode medians: flat 929.5, mod 895.0, tv 895.0 Hz (flat–mod
  MWU p=0.140, flat–tv p=0.359). The paper's "flat calls have a substantially higher
  Fpeak" (δ=0.41) is a statement about the mixture weight, not about the position of
  the high-frequency mode.
  `02_data.tex` compounds this by calling the bimodality a property of modulated
  calls only; tv has the same 37.5% low share.
- **N2 [High] Fpeak often equals F01, and PulseRate is close to F02−F01.** 21/108
  calls (all in the low-Fpeak cluster) have |Fpeak−F01|/F01 <= 5%; the high cluster
  has none. For the 20 tv calls with both F02 and PulseRate, F02−F01 has median
  29.5 Hz and PulseRate median 31.07 Hz; mean |difference| = 7.66 Hz; Spearman
  rho=0.472 (p=0.036), Pearson r=0.270 (p=0.250). This suggests the two-voice pulse
  rate is the beat between two close fundamentals — a physical link between the two
  "structural" markers that the Q1 analysis treats as independent and never tests.
  It is the most promising route to the missing "information function" discussion
  (R6), and it also strengthens R3.
- **N3 [High] Q2 hand-off claim is unsupported.** `03_q1.tex` line 125 says the key
  measures "enter the degradation models of Section q2". Q2's README says it uses
  the official file labels and not Q1's classifier; its code has no F02/Fpeak/
  PulseRate. This is a factual cross-reference error, not just an omission (R7).
- **N4 [Medium] PulseRate missingness is over-attributed to call-type design.**
  6/40 mod and 4/24 tv calls also lack PulseRate. `03_q1.tex` lines 17–19 and the F2
  title imply only flat lacks it. Only the flat absence is structural; the other 10
  are ordinary missing data and should be reported as such.
- **N5 [Medium] The chance baseline is mis-specified.** The paper uses 33.3%
  ("three balanced classes"), but the data are 44/40/24, so the majority-class
  baseline is 40.7%. Against 1/3, ET 57/108 gives p=2.46e-5; against 40.7% it gives
  p=0.0076, and only ET, SVC (p=0.013) and RF (p=0.032) beat the majority baseline
  (HGB p=0.19, GNB p=0.072, KNN p=0.10; LDA/logreg are below it). So "close to the
  33.3% chance level" is wrong, but the 33.3% baseline also flatters the weaker S1
  models. Report both baselines.
- **N6 [Medium] tv F1 range claim is wrong for LDA.** S2 tv F1: LDA 0.9231, SVC
  0.9787, the rest 1.0000. "0.98–1.00" should be "0.92–1.00" (C14b).
- **N7 [Medium] "Second harmonic" terminology is wrong.** F02/F01 = 1.068–1.247,
  never 2x. Use "second fundamental" (as `02_data.tex` does) consistently.
- **N8 [Medium] Date/session pseudo-replication is unaddressed.** Only 16 recording
  dates; 25/108 calls (23%) on 2022-06-28; 17 on 2022-06-09; all 3 Sea Point calls
  are tv. The models and tests treat the 108 calls as independent. Session/date
  effects could inflate significance and classifier accuracy. At minimum this needs
  a limitation statement; ideally a date-blocked CV or mixed effect.
- **N9 [Medium] `q1_features.py` S3 global-median leakage** (v1 only; v2 is clean).
  See §4.3. The committed `q1_clf.csv` should not be cited as leakage-free.
- **N10 [Medium] Environment/provenance unverifiable** (three version sets, no
  lockfile, stale manifest). See §4.6–4.8.
- **N11 [Low] Timing columns are not reproducible** (`fit_time_s` differs in 22/24
  and 23/24 rows; up to 29.5 s). The notes quote CPU-s values as if stable.
- **N12 [Low] PulseRate has one exact 60.0 value** (tv), well above the rest of the
  distribution (next 52.8, 75th pct 35.9). Possible cap or rounding; worth checking
  against the source.
- **N13 [Low] Table 1 hides per-cell n** and says "two cells" when there are three
  empty cells; a reader cannot tell that PulseRate mod/tv use 34/20 calls.
- **N14 [Low] "We do not rank them" vs the notes' explicit logreg recommendation**
  and the README's bold 0.944 cells. Pick one narrative.
- **N15 [Low] Bootstrap/Wilson intervals on LOOCV accuracy treat correlated folds as
  iid.** Not fatal, but the interval is optimistic; a repeated-CV or corrected
  interval would be more defensible.

## 7. Gaps ranked by severity

1. **R6 is absent (High).** No combination of classification results with Q2/Q3, no
   information-function argument, no transmission-robustness ranking. The only
   cross-reference is one sentence, and it points at an analysis that does not use
   Q1 outputs.
2. **R7 hand-off is not real (High).** The key-measure list exists but no downstream
   model uses it; the Q2 claim is false. Either implement the hand-off or rewrite the
   claim.
3. **Fpeak mixture misread (High).** The single FDR-significant continuous difference
   is a proportion effect, and `Fpeak` sometimes equals `F01`. This changes the
   scientific story of R2/R3 and should be fixed before any resubmission.
4. **R3 lacks a formal influencing-factor analysis (High/Medium).** Add permutation
   importance with CV, mutual information, multivariate coefficients, and a
   sensitivity analysis of the kept set; explain why F01 is dropped despite FDR
   significance.
5. **Date/session confounding (Medium).** 25/108 calls from one date; no adjustment
   or limitation. At minimum report it; ideally use date-blocked CV.
6. **R5 coverage and wording (Medium).** Add a presence/absence Fisher test for
   F02/has_pulse, report the already-computed PulseRate mod–tv MWU (row 32) as the
   only pulse-rate test, and add an
   independent robustness test (permutation/KS). Fix "pulse rate does not reach
   significance".
7. **R4 interpretation (Medium).** Fix "close to chance" (p=2.46e-5); fix the tv F1
   range; use the existing confusion matrix in the paper figure or add per-class
   error analysis.
8. **R1 transparency (Medium/Low).** Show per-cell n in Table 1; correct "two cells";
   state that only flat PulseRate missingness is structural.
9. **G3 DFA framing (Low/Medium).** LDA is already there; either label it as DFA and
   add stepwise/permutation, or drop the claim that DFA is missing.
10. **Provenance/reproducibility (Medium).** Add a lockfile, a one-command pipeline
    writing `data_derived/`, and regenerate `manifest.csv` after LF normalisation.
11. **G4 confusion matrix (Low).** Already exists in `F3.pdf`; decide which figure
    the paper uses.
12. **Timing/logging (Low).** Do not publish `fit_time_s` as a result; suppress the
    joblib warnings or use `n_jobs=1` in `q1_features.py`.

## 8. Bottom line

- Reproducible: **yes**, at the accuracy/statistic level, with one LDA-S1 F1 cell and
  timing columns as the only differences.
- R1 PASS, R2 PASS (interpretation flawed), R3 PARTIAL, R4 PASS, R5 PARTIAL,
  R6 GAP, R7 PARTIAL.
- The three findings that most affect the paper's correctness are: the Fpeak
  mixture/proportion issue (N1–N2), the unsupported Q2 hand-off (N3/R7), and the
  missing Q1-level synthesis (R6). The "close to chance" and tv-F1 statements are
  smaller but should be corrected because they are checkable against the committed
  tables.
