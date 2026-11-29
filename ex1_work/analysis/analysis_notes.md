# Q1 award-level re-analysis - notes

**Scope.** 2026 APMCM Problem C, Problem 1 (sea-surface call acoustics).
Sub-agent B1, 2026-11-29. Input: the frozen 108-call Data01 table;
no file under `2026APMCM_C_Q1Q3/`, `q2 yazeli/` or the repo root was modified.

**Environment.** Python 3.14.6; numpy 2.4.6; pandas 3.0.3;
scipy 1.18.0; scikit-learn 1.9.0; matplotlib 3.11.0.
**Seeds.** model/classifier seed 0; permutation seed 20261129;
bootstrap seed 0. All random processes are seeded in `q1_common.py`.

**Traceability.** Every number below is read from a CSV in this
directory by `scripts/make_notes.py`. The only external numbers are the
committed benchmark accuracies that this package explicitly reproduces,
the audit's scikit-learn tie-break bound, and published meta-analysis
values; each is labelled at the point of use. Figures are PDFs produced
by the same scripts.

## 1. What changed versus the old Q1, and why

| Old Q1 element | Problem found by the audit | Corrected result in this package |
|---|---|---|
| "Flat calls have a substantially higher Fpeak" | The FDR-significant Fpeak difference was read as a location shift. | Fpeak is bimodal in all types. Low-Fpeak (<500 Hz) share: flat 9.09%, mod 37.5%, tv 37.5%; Fisher flat-mod p=0.003353 (BH 0.01006). High-mode medians: flat 929.5, mod 895, tv 895 Hz; high-mode MWU flat-mod p=0.1398 (BH 0.4193). The effect is a mixture proportion, not a shifted mode. |
| "Second harmonic" for F02 | F02/F01 is never near 2. | F02/F01 = 1.068-1.247 (median 1.11); 0 calls at or above 1.5. F02 is a **second fundamental**. |
| PulseRate described as absent only in flat calls | 6/40 mod and 4/24 tv calls also lack a value. | Only the 44 flat absences are structural (no AM); the other 10 are ordinary non-measurability. Reported as n=34/40 mod and n=20/24 tv, never imputed. |
| Chance level stated as 33.3% (balanced classes) | The observed classes are 44/40/24, so 1/3 is not the task's chance level. | Majority 40.74%; prior-expected 35.25%; 1000 label permutations through the same LOOCV pipeline. The permutation null mean is 36.57% (S1) and 36.55% (S2); 95th percentiles 45.37% and 44.44%. |
| F02 and PulseRate Kruskal-Wallis rows left blank | A 3-group rank test is not defined when a variable is structurally absent. | Presence/absence Fisher tests: F02 flat-tv p=6.65e-19, mod-tv p=3.99e-18; PulseRate flat-mod p=1.04e-17, flat-tv p=1.294e-13, mod-tv p=1. The one comparable numeric test is PulseRate mod vs tv: U=279, p=0.2785, Cliff delta=-0.1794. |
| tv F1 described as 0.98-1.00 on S2 | False for LDA. | In the formal DFA/LDA S2 model, tv recall is 1 but precision is 24/28=0.857, hence F1=0.9231. Range 0.92-1.00, not 0.98-1.00. |
| "Main influencing factors" only an in-sample RF rank | No definition, no uncertainty, F01 dropped despite FDR significance. | Four operationalisations (RF permutation log-loss, mutual information, PIC analogue, standardised multinomial coefficients). Ranking: has_F02 (1), has_pulse (2), Duration (3), F01 (3), Q50 (5), Fpeak (6), Q25 (7), Q75 (8). F01 is retained as a secondary continuous measure. |
| DFA not reported as DFA | LDA existed only as one benchmark row. | Formal DFA table with LOOCV, per-class recall + bootstrap CI, confusion matrix, Wilks lambda, and 1000-permutation p. |
| Date/session pseudo-replication unaddressed | 16 dates; 23.1% of calls on one date. | Leave-one-date-out CV: 91.67% (99/108) vs LOOCV 94.44%; difference -0.0278 (proportion units). |
| No calibration reporting | Accuracy alone hides posterior quality. | Multiclass Brier 0.1201, Brier skill 0.8145 over the prior model, ECE 0.03557; OOF probabilities saved for all 108 calls. |

## 2. Results

### 2.1 Fpeak is a two-mode mixture (task 1)

`q1_fpeak_mixture.csv`, `q1_fpeak_per_call.csv` (per-call ratios), `figures/F_fpeak_mixture.pdf`. With the a-priori threshold Fpeak < 500 Hz:

| type | n | low mode | high-mode median [IQR] | fundamental-peak |
|---|---|---|---|---|
| flat | 44 | 4/44 (9.09%) | 929.5 [874.8, 969] | 2 (4.55%) |
| mod | 40 | 15/40 (37.5%) | 895 [840, 931] | 14 (35%) |
| tv | 24 | 9/24 (37.5%) | 895 [842, 949.5] | 5 (20.8%) |

Fisher exact on low-mode proportions: flat-mod p=0.003353 (BH 0.01006), flat-tv p=0.008221 (BH 0.01233), mod-tv p=1 (BH 1). On the high mode only, MWU flat-mod p=0.1398 (BH 0.4193) and flat-tv p=0.3593 (BH 0.539).

**Writing-ready conclusion.** The significant Fpeak result is a difference in the proportion of calls whose strongest spectral peak collapses onto the fundamental (flat 9.1% vs mod/tv 37.5%), not a graded shift of the high-frequency mode (flat 929.5 Hz vs mod/tv 895 Hz, p=0.1398). A total of 21/108 calls have |Fpeak/F01-1| <= 5%. The old sentence "flat calls have a substantially higher Fpeak" should be replaced by this mixture statement.

### 2.2 F02 is a second fundamental; the two-voice pulse rate is consistent with a beat (task 2)

`q1_beat.csv`, `figures/F_beat.pdf`. In the 24 two-voice calls, F02/F01 ranges 1.068-1.247 (median 1.11, mean 1.123); no call approaches 2.0. For the 20 tv calls with both F02 and PulseRate, Delta=F02-F01 has median 29.5 Hz [26.5-35.25], range 17-60; PulseRate has median 31.07 Hz [27.46-35.27].

Agreement: mean |Delta-PulseRate| = 7.663 Hz, median 3.877 Hz, max 30 Hz; 12/20 calls agree within 5 Hz. Spearman rho=0.472 (asymptotic p=0.03564; 10,000-permutation p=0.0194), mean-absolute-difference permutation p=0.0484. The linear fit is weak: slope 0.2798 Hz/Hz (95% CI -0.2149 to 0.7746, p=0.2502), R2=0.07273 [bootstrap 0.0006689-0.4902], R2 permutation p=0.2356. Delta is not distinguishable from the mod PulseRate distribution (MWU p=0.3379); the paired Delta vs tv PulseRate difference is not significant (Wilcoxon p=0.8124).

**Conclusion (hypothesis, not proof).** Two-voice calls carry two fundamentals separated by 17-60 Hz, and their pulse rate sits on the same scale as that separation. The rank association and the better-than-random absolute agreement are consistent with the AM envelope being a beat between the two close fundamentals, but the slope CI includes zero, R2 is small, and n=20. This is a candidate physical link between the two structural markers and a candidate information function, to be tested against Q2/Q3 data - not an established mechanism.

### 2.3 Correct chance baselines (task 3)

`q1_baselines.csv`. Class sizes are flat 44, mod 40, tv 24. Majority baseline 40.74%; prior-expected sum p_i^2 = 35.25%; balanced 1/3 = 33.33% (reference only). The 1000 group-size-preserving permutations use an in-fold-standardised multinomial logistic regression (Newton/IRLS) that agrees with scikit-learn's LOOCV predictions on every S2 call and differs by one S1 call (43/108 vs 42/108); both observed values are reported.

S1 best model (ExtraTrees) 52.778% = 57/108: +12.0 pp over majority (exact binomial p=0.007597), +17.5 pp over prior-expected (p=0.0001438), and permutation p=0.000999 against the S1 null (approximate: the null is simulated with logistic regression, not ExtraTrees). Logistic regression on S1 is only 38.889% (permutation p=0.4006), i.e. at chance.

S2 logistic regression 94.444% = 102/108: +53.7 pp over majority and +59.2 pp over prior-expected (exact binomial p=1.442e-32); permutation p=0.000999. GaussianNB also reaches 94.444%. Thus the old "close to 33.3%" framing is wrong in both directions: S1 is +12.0 pp above the majority baseline for the best model but at chance for logistic regression, while S2 is far above every baseline. The permutation null mean is below the majority baseline because a model trained on permuted labels spreads its predictions across all three classes instead of always predicting flat.

### 2.4 Structural tests (task 4)

`q1_structural_tests.csv`. F02 presence: 24/24 tv vs 0/84 flat+mod; flat-tv p=6.65e-19 (BH 3.99e-18), mod-tv p=3.99e-18 (BH 1.197e-17); flat-mod p=1 (both absent). PulseRate presence: flat 0/44 vs mod 34/40 (p=1.04e-17) vs tv 20/24 (p=1.294e-13); mod vs tv presence p=1. The only comparable numeric test, PulseRate mod vs tv, is not significant (p=0.2785, legacy 19-test BH p=0.481, Cliff delta=-0.1794). A three-group Kruskal-Wallis on F02 or PulseRate is undefined because the missingness is structural; no value was imputed. F02 in tv: median 303.5 Hz, IQR 16 Hz.

### 2.5 Formal DFA (task 5)

`q1_dfa.csv`, `figures/F_dfa_biplot.pdf`. All models use LOOCV and
in-fold standardisation; PCA models choose the number of components
inside each fold (Kaiser eigenvalue > 1, which always retained 2 PCs).

| model | accuracy | balanced | Wilks lambda | Wilks p | permutation p |
|---|---|---|---|---|---|
| dfa_std_S1 | 0.3889 | 0.3407 | 0.8022 | 0.031384 | 0.3796 |
| dfa_pca_S1 | 0.4259 | 0.3614 | 0.8505 | 0.00200673 | 0.1628 |
| dfa_std_S2 | 0.9074 | 0.9167 | 0 | -- | 0.000999 |
| dfa_pca_S2 | 0.7593 | 0.749 | 0.3408 | 2.13066e-23 | 0.000999 |

Per-class recalls with 95% bootstrap CI are in the CSV. For LDA S1 (dfa_std_S1) the six continuous measures reach 38.889% and permutation p=0.3796; tv recall is only 0.0833. For LDA S2 (dfa_std_S2) accuracy is 90.741% (98/108) and permutation p=0.000999; recall flat/mod/tv = 1/0.75/1. Wilks lambda is 0 for S2 because has_F02 has zero within-class variance: W is singular and the chi-square approximation is undefined, so the permutation p is the valid test. The PCA sensitivity is informative: 2 PCs give 42.593% on S1 but only 75.926% on S2, so the structural flags should enter the DFA directly rather than through PCA.

Comparison with the committed benchmark: dfa_std_S1 reproduces the `lda`/S1_continuous accuracy 0.388889 exactly and dfa_std_S2 reproduces `lda`/S2_plus_flags 0.907407 exactly. This is the same model family, now reported under the field-standard DFA protocol (Wilks lambda, per-class CI, permutation p). Per-class F1 may differ by <=0.005 from the committed run because of the scikit-learn 1.9.0 vs 1.9.1 tie-break documented in the audit; accuracy is unchanged.

### 2.6 Main influencing factors (task 6)

`q1_importance.csv`, `figures/F_importance.pdf`. Definition used: a
feature whose value or presence changes the class posterior / separates
the classes. Four operationalisations:

- RF permutation importance (single stratified 75/25 fit, increase in held-out log loss): has_F02 0.525, has_pulse 0.4767, Q50 0.02871, F01 0.02344, Duration 0.02007, Fpeak 0.01507. Held-out accuracy 0.9259.
- Mutual information (nats): has_F02 0.5297, has_pulse 0.4365, F01 0.1328, Duration 0.07873, Fpeak 0.009058. PulseRate's numeric MI is 0 on the 54 mod+tv calls (two-class, not comparable to the three-class values).
- Mutual information after quartile discretisation (`q1_information.csv`): F01 0.090849, Fpeak 0.078681, Duration 0.013927 nats, with H(C) = 1.067939 nats. The values are lower than the continuous kNN estimates above because four-bin discretisation discards within-bin variation; the ordering is unchanged and the two tables are reported as mutual robustness checks.
- PIC analogue (between-type CV / within-type CV): F01 0.4235, Fpeak 0.3876, Q50 0.2574, Duration 0.2332. It is undefined for F02 (one group) and for the binary flags.
- Standardised multinomial coefficients: the structural flags carry the largest |coefficient| (has_F02 2.072, has_pulse 1.628); among continuous measures Duration 0.3718 and F01 0.1925 lead.

Composite rank (mean of RF/MI/|coefficient| ranks): has_F02 (1), has_pulse (2), Duration (3), F01 (3), Q50 (5), Fpeak (6), Q25 (7), Q75 (8). PulseRate numeric is not globally ranked because it is not defined in flat and is not significant mod vs tv; its PIC rank is 4 among the seven continuous measures. F02 is represented by has_F02 and is not imputed.

**Why the flags dominate.** has_F02 is present in 24/24 tv and 0/84 flat+mod, and has_pulse in 34/40 mod but 0/44 flat. These are near-deterministic class membership indicators, so every method ranks them first. **Why F01 is not dropped.** F01 remains FDR-significant in the Kruskal-Wallis analysis (p_BH=0.0310061) and has the highest MI among continuous measures (0.1328 nats), even though has_F02 absorbs most of its classification value. Fpeak's KW significance is the mixture effect described above: its PIC is high (0.3876) but its unique multivariate contribution is small (0.07464).

### 2.7 Two-question decision key (task 7)

`q1_rule.csv`. Rule: if has_F02 -> tv; elif has_pulse -> mod; else flat. Confusion matrix (rows predicted, columns true):

| predicted \ true | flat | mod | tv |
|---|---|---|---|
| flat | 44 | 6 | 0 |
| mod | 0 | 34 | 0 |
| tv | 0 | 0 | 24 |

Overall accuracy 94.4444% (102/108), 95% bootstrap CI [89.81%, 98.15%]; balanced accuracy 0.95. Per class: flat recall 1 / precision 0.88 / F1 0.936; mod 0.85 / 1 / 0.919; tv 1 / 1 / 1. The 6 errors are all mod calls without a measurable pulse, predicted flat.

The rule reproduces the best ML model exactly: accuracy 94.4444% for S2 logistic regression, prediction agreement 1 (108/108 calls). GaussianNB also reaches 94.4444%. The rule is +53.7 pp above the majority baseline and +41.7 pp above the best S1 model. On this data set the "best model" and the two-question structural key are the same classifier in all but name.

### 2.8 Calibration and uncertainty (task 8)

`q1_calibration.csv`, `q1_oof_predictions.csv`, `figures/F_calibration.pdf`. OOF probabilities come from the 108-fold logistic regression on S2 with in-fold scaling. Multiclass Brier 0.1201 [0.05664, 0.1932]; prior-model Brier 0.6475; Brier skill score 0.8145. Log loss 0.2298 [0.1348, 0.3403]. One-vs-rest Brier: flat 0.05993, mod 0.05924, tv 0.0009291. Confidence ECE 0.03557; MCE 0.4471 is driven by one 4-call low-confidence bin (all correct). The model is well calibrated overall but its errors are confident flat predictions for the 6 pulse-less mod calls.

### 2.9 Pseudo-replication sensitivity (task 9)

`q1_grouped_cv.csv`. The data contain 16 recording dates; the largest date contributes 23.1% of calls. Leave-one-date-out CV (same logistic regression and features): 91.667% (99/108), balanced 0.9265, recalls flat/mod/tv 0.955/0.825/1. LOOCV: 94.444% (102/108), balanced 0.95, recalls 1/0.85/1. The date-blocked estimate is -2.8 pp lower, i.e. the structural result survives session blocking, with a modest cost. Location inventory: FalseBay 105 calls (flat/mod/tv 44/40/21) and Seapoint 3 calls (flat/mod/tv 0/0/3). Location is not used as a feature.

### 2.10 Extended descriptive table (task 10)

`q1_descriptive_extended.csv` has 8 measures x 3 types (plus three low-Fpeak proportion rows), with mean +- SD [min-max], median [IQR], per-cell n and n_missing, KW p raw and BH, epsilon-squared, pairwise BH-adjusted MWU p, and structural cells marked "--" with reasons. The table reproduces every non-blank test of the committed `q1_tests.csv` to 6-significant-digit rounding. KW results: Duration p_raw=0.283229, p_BH=0.408052; F01 p_raw=0.0103354, p_BH=0.0310061; Fpeak p_raw=0.00215953, p_BH=0.0129572; Q25 p_raw=0.340044, p_BH=0.408052; Q50 p_raw=0.0402475, p_BH=0.0804951; Q75 p_raw=0.771175, p_BH=0.771175. F02 is absent by design in 84 calls and PulseRate is structurally absent in 44; neither is imputed.

## 3. Award-level narrative

**The three call types are a structural code, not a continuum.** The
single most useful result is that two binary presence/absence features
- has_F02 and has_pulse - separate the classes almost completely. Six continuous measures reach at best 52.778% (ExtraTrees) and a formal DFA on them reaches 38.889%; adding the two flags lifts the best model to 94.444% and the DFA to 90.741%. A two-question key reproduces the best model exactly, with 108/108 identical predictions. This is a stronger and more interpretable statement than "a classifier reaches 94.4%".

**The only FDR-significant continuous difference is a mixture, not a
shift.** Fpeak is bimodal in every type. Flat calls differ from
modulated calls in how often the strongest peak collapses onto the
fundamental (9.1% vs 37.5%), not in where the high-frequency mode
sits (929.5 vs 895 Hz, p=0.1398). The old location-shift reading should be
retired. The low-mode share behaves like a quality/voice-coupling
descriptor: it records which harmonic dominates the spectrum.

**F02 is a second fundamental, and the two-voice pulse rate is
consistent with a beat.** F02/F01 is 1.07-1.25, so the two voices are
two close fundamentals, not a fundamental plus a harmonic. In
two-voice calls the separation Delta (median 29.5 Hz) and the
pulse rate (median 31.07 Hz) are on the same scale; rank
association rho=0.472 (permutation p=0.0194) and absolute
agreement (mean |diff| 7.663 Hz, permutation p=0.0484)
both point the same way. The linear slope is not significant, so this
is a hypothesis with a plausible physical mechanism (AM beat between
two close fundamentals), not a demonstrated mechanism. If it survives
Q2/Q3 testing it supplies the missing information-function argument:
the beat envelope is a low-frequency, slowly varying code that could
carry individual identity and resist degradation.

**Implications for R6 and R7 (stated as candidates, not as claims that
Q2/Q3 already used them).**
- Hand off has_F02 and has_pulse as the primary structural predictors;
  F01 and Duration as secondary continuous measures; Fpeak as a
  mixture/quality descriptor, not a location shift; PulseRate numeric
  only within mod/tv, never as a global three-class feature.
- Q2 (propagation): test whether has_pulse, rather than the numeric
  pulse rate, predicts slower spectral degradation. The published
  curves put flat's 50% correlation loss at 64-128 m and mod/tv at
  128-256 m, which is consistent with the AM/structure contrast.
- Q3 (playback): test whether the structural flags predict approach
  (recruitment) versus vocal response; the published approach
  probabilities are 1-3% flat, 5-30% mod and 7-10% tv.
- The old Q1 sentence that the key measures "enter the degradation
  models of Q2" is not supported by the Q2 code. This package does not
  repeat that claim; it supplies the candidate variables and the
  explicit test for the downstream work.

## 4. Five conclusions for an award-level paper

1. **Structure, not gradation.** The three call types are separated primarily by the presence/absence of a second fundamental (has_F02) and of amplitude modulation (has_pulse). Six continuous measures reach 52.778% at best and a formal DFA 38.889%; adding the two flags lifts the best model to 94.444% and the DFA to 90.741%.
2. **A two-question key is the best model.** has_F02 -> tv, else has_pulse -> mod, else flat gives 94.4444% (102/108, 95% CI 89.81%-98.15%), identical predictions to the best logistic regression; its only errors are 6 mod calls without a measurable pulse.
3. **Fpeak is a mixture proportion, not a location shift.** Low-Fpeak share is 9.1% in flat vs 37.5% in mod/tv (Fisher p=0.003353), while high-mode medians are 929.5 vs 895 Hz (p=0.1398); 21/108 peaks coincide with F01.
4. **F02 is a second fundamental and the two-voice pulse rate is consistent with a beat.** F02/F01=1.068-1.247 (never ~2); Delta has median 29.5 Hz vs PulseRate median 31.07 Hz, rho=0.472 (permutation p=0.0194), mean |diff| 7.663 Hz (permutation p=0.0484). The slope CI includes zero, so this remains a hypothesis with a clear test.
5. **The accuracy is not an imbalance or session artefact.** Majority 40.74%, prior-expected 35.25%, permutation null mean 36.57%/36.55% (S1/S2) with 95th percentiles 45.37%/44.44%; S2 p=0.000999, S1 ET is +12.0 pp above majority (p=0.007597) but S1 logistic regression is at chance (p=0.4006). Leave-one-date-out CV gives 91.667% vs 94.444% LOOCV (-2.8 pp).

## 5. Caveats and limitations

- n=108 calls from 16 recording dates; one date contributes 23.1%. Date-blocked CV is reported, but the data are still one species, one sea-surface context and one measurement protocol. Location is also confounded: FalseBay contributes 105 calls and Seapoint 3, and all 3 Seapoint calls are tv.
- The beat analysis uses 20 two-voice calls. F02 and PulseRate were
  measured by different tools (harmonic cursor vs pulse-train
  analysis), and their measurement precision is not reported. The
  slope and R2 are not significant; the rank and absolute-agreement
  tests are suggestive only.
- has_F02 and has_pulse are close to the definitions of the three types (two-voice = second fundamental; modulated = AM). The 94.4% therefore validates the structural coding of the labels rather than demonstrating prediction from unrelated acoustic measures; the continuous-only results (S1 52.8%, DFA 38.9%) are the independent test, and they are much weaker.
- F02 is defined only for tv. No value was imputed for the 84 flat+mod
  calls; has_F02 is the structural feature. PulseRate is undefined by
  design in flat and unmeasurable in 6 mod + 4 tv calls.
- In the S2 DFA, Wilks lambda is 0 because has_F02 has zero
  within-class variance; the chi-square approximation is undefined and
  the permutation p is the valid test. The S2 biplot's second axis uses
  shrinkage LDA for display only.
- The PCA-DFA is a sensitivity analysis: Kaiser PCA retains 2
  components in every fold. It improves S1 slightly but loses much of
  the S2 signal; the main DFA keeps the flags as features.
- Calibration CIs are wide (Brier 95% CI 0.05664-0.1932); MCE is driven by a
  4-call bin. LOOCV folds share 107/108 training calls, so bootstrap
  intervals on LOOCV accuracy are optimistic; the date-blocked CV is
  the better check.
- Permutation p-values have resolution 1/1001 = 0.001. The S1
  ExtraTrees p-value uses the logistic-regression null as an
  approximation (the exact ET null was not simulated; ET LOOCV is too
  slow for 1000 permutations).
- The committed benchmark used scikit-learn 1.9.1; this environment has
  1.9.0. One LDA-S1 fold changes its wrong-class assignment, moving
  per-class F1 by <=0.005 with accuracy unchanged. All accuracies here
  reproduce exactly.
- The source data are the Zenodo extended data accompanying a version-1
  preprint (peer review pending). The 500 Hz low-mode threshold was
  fixed a priori for description; it was not estimated from the data.

## 6. File manifest

| file | rows | role |
|---|---|---|
| `q1_fpeak_mixture.csv` | 9 | Fpeak mixture summary, Fisher and high-mode MWU tests |
| `q1_fpeak_per_call.csv` | 108 | per-call Fpeak/F01 ratio and classifications |
| `q1_beat.csv` | 37 | F02/F01 ratio, Delta vs PulseRate, permutations |
| `q1_baselines.csv` | 13 | majority, prior, permutation null baselines |
| `q1_structural_tests.csv` | 10 | presence/absence Fisher tests, PulseRate MWU |
| `q1_dfa.csv` | 4 | formal DFA: accuracy, CIs, confusion, Wilks, permutation p |
| `q1_importance.csv` | 10 | RF permutation, MI, PIC analogue, coefficients, ranks |
| `q1_rule.csv` | 34 | two-question key confusion and metrics |
| `q1_calibration.csv` | 30 | Brier, log loss, ECE, reliability bins |
| `q1_oof_predictions.csv` | 108 | out-of-fold probabilities for all 108 calls |
| `q1_grouped_cv.csv` | 37 | per-date and pooled leave-one-date-out CV |
| `q1_descriptive_extended.csv` | 27 | 8 measures x 3 types extended descriptives |
| `q1_pairwise_effects.csv` | 22 | 22 pairwise MWU: U, raw/BH p, Cliff's delta |
| `q1_structural_or.csv` | 6 | Fisher presence ORs with 95% CI |
| `q1_rule_cluster_ci.csv` | 3 | date-cluster bootstrap CI for the rule |
| `q1_information.csv` | 8 | H(C), MI, H(C|X), NMI per feature |

Figures (PDF, DejaVu Sans, fonttype 42):
`figures/F_descriptive.pdf`, `F_fpeak_mixture.pdf`, `F_beat.pdf`,
`F_dfa_biplot.pdf`, `F_importance.pdf`, `F_calibration.pdf`.

Scripts (run in this order; `run_all.py` does it in one command):
`q1_common.py`, `t01_fpeak_mixture.py`, `t02_beat.py`, `t03_baselines.py`,
`t04_structural.py`, `t05_dfa.py`, `t06_importance.py`, `t07_rule.py`,
`t08_calibration.py`, `t09_grouped_cv.py`, `t10_descriptive.py`,
`t11_descriptive_figure.py`, `t12_pairwise_effects.py`,
`t13_structural_or.py`, `t14_rule_cluster_ci.py`, `t15_information.py`,
`make_notes.py`, `check_outputs.py`, `run_all.py`.

Permutation nulls are cached per permutation in `cache/` and the two
heavy scripts resume from the cache; the cache is an audit trail, not
a substitute for the CSVs above.
