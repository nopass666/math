# EX1 independent verification — 2026 APMCM Problem C, Problem 1

> **ROUND 1 (superseded).** This is the round-1 report on the original package.
> The package was revised in response to it; the final status matrix, issue
> closure table and Q2-pending items are in **`verification_round2.md`**. The
> numerical layer verified here is unchanged and still valid.

**Verifier:** sub-agent V (did not write the analysis or the report).
**Date:** 2026-11-29.
**Authority:** `ex1_work/QUALITY_GATES.md` (G1–G7, A1–A12), `ex1_work/EX1_PLAN.md`,
the official Problem 1 text (read from `ex1_work/pdf/problem.pdf`).
**Environment:** `C:\ProgramData\Anaconda3\python.exe` (3.14.6), numpy 2.4.6,
pandas 3.0.3, scipy 1.18.0, scikit-learn 1.9.0.

**Method.** I read the raw `Data01` CSV and the Q2/Q3/Q4 source tables directly and
wrote independent code (`verify/scripts/recompute.py`) that does not import or copy
any module from `ex1_work/analysis/`. I re-derived the headline statistics, re-ran
the authors' pipeline inside an isolated copy under `verify/rerun/`, parsed all 80
Appendix A rows, and spot-checked 60 of them against the named CSVs
(`verify/scripts/spotcheck.py`, `verify/spotcheck.csv`). All commands ran with
`-I`; nothing outside `ex1_work/verify/` was written.

**Bottom line.** No headline number is fabricated or numerically wrong: 116/116
independent comparisons pass, 60/60 Appendix A spot checks pass, and the whole
analysis pipeline reproduces the 12 committed CSVs byte-for-byte. The deliverable
has **two material gate gaps** (R1 visualization coverage; pairwise effect sizes /
raw p-values promised but not delivered) and several minor wording/rounding issues.
There is **no blocker** in the sense of a wrong result or a red-line violation.

---

## 1. Gate status G1–G7

| Gate | Status | Evidence |
|---|---|---|
| G1 Reproducibility | **PASS** | Isolated copy of `analysis/` ran `run_all.py` with exit 0 in 192.5 s (3.2 min); all 12 CSVs regenerate **byte-identically** (SHA-256 match), `analysis_notes.md` byte-identical, the 5 figure PDFs have identical sizes. `build_crosswalk.py` re-ran (exit 0, 4.6 s) and all 7 crosswalk CSVs are **byte-identical** (rebuild written to `verify/ex1_work/crosswalk/` because the script resolves ROOT four levels up); `make_figure.py` re-ran (exit 0) and the rebuilt `F_crosswalk.pdf` has the same 60,721 bytes as the committed figure. `audio_figures.py` re-ran (exit 0) and both audio CSVs are identical. `main_q1.tex` was recompiled twice from a copied `tex/` + `figures/` tree (pdflatex exit 0 both passes): 16 pages, 600,360 bytes (same as committed; 74 bytes differ in PDF metadata), exactly 3 overfull hboxes ≤ 6.39 pt as the README states. Seeds are explicit in `q1_common.py` (model 0, permutation 20261129, bootstrap 0); `ENV.md` matches the actual interpreter. Caveat: `run_all.py` covers only `analysis/`; crosswalk, audio and the PDF need 3 further documented commands. |
| G2 Traceability | **PASS** | Appendix A has exactly 80 data rows (T01–T77 + T71a/b/c). 60 rows spot-checked against the named CSV: 0 FAIL (`verify/spotcheck.csv`). A scan of all 462 numeric tokens in the report body found 10 not literally present in Appendix A or any CSV; all 10 are derived arithmetic (+19.4, +41.7, +59.2 pp), rounded values (92.5, 131.8, 28.4, 31.1, 1118.8), 12 kHz/512 = 23.4 Hz, or a section number (5.1). `verify/number_scan.txt`. Minor: no per-column unit/row data dictionary (analysis_notes §6 gives rows/role only). |
| G3 Statistical validity | **PARTIAL** | Correct nulls (40.74 % majority, 35.25 % prior, 1000 group-size-preserving permutations), BH on KW/Fisher/fpeak, no imputation of F02/PulseRate, bootstrap CIs, fixed seeds — all verified. **Gap:** §3.1 (report line 61) and the tex (lines 63–64, 327) say every pairwise MWU reports Cliff's δ, and report line 65 says raw and adjusted p are both reported; in fact `q1_descriptive_extended.csv` contains only `posthoc_vs_*_bh` (no raw p, no δ) for the 18 continuous pairwise tests. δ exists only for the PulseRate mod–tv test and the high-mode Fpeak test; Fisher `effect_size` columns are blank (odds ratio appears only in a free-text note for the fpeak tests). |
| G4 Requirement coverage | **PARTIAL** | Chinese report §4.1–4.7 and English tex 1.3.1–1.3.7 each have a dedicated subsection for every R. R2/R3/R4/R6/R7 are substantively complete (see §3 below). **Gap:** R1 has complete descriptive statistics (Table 1, 8 measures × 3 types, per-cell n) but **no visualization for Duration, F01, Q25, Q50 or Q75**; the package's 8 figures cover call exemplars, Fpeak, F02/PulseRate, DFA, importance, calibration and F/P/E. The problem explicitly asks for visualizations of duration, spectral quartiles and characteristic frequencies; R5 is also PARTIAL for the effect-size gap in G3. |
| G5 External consistency | **PASS** | Independently rebuilt F(d) from `q2_selected_parameters.csv`, P(d) from `q3_presp.csv` (context = all), E = F·P and PCHIP+Brent radii: F/E match `q4_index.csv` to ≤ 4.99×10⁻⁵ (4-dp storage limit), P is exact, radii give 39.70/89.12/128.84 m vs `q4_radius.csv` 39.7/89.1/128.8 m, F = 0.5 distances match `q2_distance_table.csv` (92.455/144.645/131.765). The Q2 bootstrap caveat (P(tv>mod) = 0.735, median +26.42 m, CI [−77.8, +139.4] crossing 0, 63/290 right-censored at 256 m) is stated exactly where the ranking flip is discussed (report line 247; tex 382–388; conclusion line 320). Descriptive values match the meta-paper Table 2 to rounding. **Minor:** the final report does not explicitly name the teammate README's still-standing "33.3 % baseline" and "tv F1 0.98–1.00" claims (the corrections are in `analysis_notes.md` §1, and the report's §2.3 explains the correct null). |
| G6 Independent verification | **PARTIAL (open)** | This document. Verifier re-ran every pipeline in an isolated copy, spot-checked 60/80 traceability rows and 116 independent values. The numerical layer is clean. The open items are the PARTIAL gates G3/G4 above, which the G6 "FAIL items cleared before delivery" rule does not yet satisfy. |
| G7 Writing quality | **PASS (minor)** | Abstract and conclusions use the same 15 headline numbers as the results (checked item by item); strength matches evidence (94.44 % explicitly framed as validating the label's structural coding, not expert-level classification); limitations cover n/date/location, label circularity, beat CI, Wilks singularity, calibration width, Q2 censoring, preprint status, version drift; structural analogy vs functional equivalence is handled correctly; terminology flat/mod/two-voice consistent. `main_q1.pdf` is 16 A4 pages with 3 figures and 3 tables that do not overflow; all 12 DOIs match `refs.csv` and the local Crossref cache (no live network resolution attempted). **Minor:** only 3 of the 8 package figures are embedded in the paper; the embedded panels are scaled to ~0.4–0.5× natural size, so 9 pt source text prints at roughly 4 pt (sharp but small on paper); "near-field" wording and the "10⁻¹⁷ 量级" sentence are imprecise (§5). |

---

## 2. Award-level criteria A1–A12

| # | Status | Evidence |
|---|---|---|
| A1 Scientific narrative | **PASS** | "Structural code, not a continuum" is stated as a testable hypothesis in the abstract, §1.2–1.3 (report lines 23–29) and conclusion (1); it organises R1–R7. |
| A2 Information-theoretic quantification | **PARTIAL** | Mutual information per feature (nats) is in `q1_importance.csv` (`mi_mean_nats`, kNN estimator, 5 seeds): has_F02 0.5297, has_pulse 0.4365, F01 0.1328, Duration 0.0787, Fpeak 0.00906, Q25/Q75 0, PulseRate 0 over mod+tv. No conditional entropy or information gain, and the gate's named `q1_information.csv` does not exist (content is in `q1_importance.csv`). |
| A3 Two-question key | **PASS** | `q1_rule.csv`: confusion 44/6/0, 0/34/0, 0/0/24; accuracy 0.944444 [0.898148, 0.981481]; balanced 0.95; 108/108 agreement with S2 logreg. Independently reproduced. |
| A4 Field-standard DFA | **PASS** | `q1_dfa.csv`: LOOCV S1 0.388889, S2 0.907407; Wilks λ S1 = 0.802180, χ² = 22.5933, df 12, p = 0.031384 (independently recomputed from det W/det T); S2 λ = 0 (singular, permutation p = 0.000999); per-class recall with 95 % bootstrap CI; discriminant biplot with correlation-loading arrows. Structure coefficients are visualised, not tabulated — minor. |
| A5 Correct nulls | **PASS** | `q1_baselines.csv`: 44/108 = 0.407407, Σpᵢ² = 0.352538, 1000 permutations group-size-preserving (null means 0.365704/0.365537, q95 0.453704/0.444444). 33.33 % appears only as a labelled reference. Cache recomputation confirms the p-values ((1+n_ge)/1001). |
| A6 Calibration and uncertainty | **PASS** | `q1_calibration.csv`: Brier 0.120095 (CI 0.0566–0.1932), prior Brier 0.647462, skill 0.814514, log loss 0.229785 (0.1348–0.3403), ECE 0.035566, MCE 0.447095, per-class Brier and reliability bins; independently reproduced Brier/skill/log-loss from my own OOF probabilities. |
| A7 Audio figures | **PASS** | `figures/audio/F_call_examples.pdf` (3×2 waveform+spectrogram), `F_call_spectra.pdf` (spectrum+Hilbert envelope), `pulse_rate_estimates.csv`, `audio_file_metadata.csv`, `audio_notes.md`. Re-ran `audio_figures.py` on the official Supplementary5 WAVs: both CSVs regenerate identically. |
| A8 Crosswalk | **PASS** | `crosswalk/q1_crosswalk.csv` (F/P/E at 4–256 m, radii), `q1_curves.csv` (21 rows), `q1_ranking.csv` (Q2 vs Q4 ranks), `q1_crossings.csv`, `validation.csv` (9/9 checks pass); all rebuilt identically from Q2/Q3/Q4 sources. |
| A9 Ecological interpretation | **PASS** | Discussion §5.1 and tex Discussion: contact shared by all three, recruitment mainly modulated/two-voice; explicit warning that the flat≈contact / mod,tv≈agonistic parallel is structural analogy, not functional equivalence (report line 276; tex 434–439). |
| A10 One-command reproduction | **PARTIAL** | `run_all.py` reproduces the 12 analysis CSVs and 5 figures in one command, byte-identically. Crosswalk (`build_crosswalk.py` + `make_figure.py`) and audio (`audio_figures.py`) are separate commands, and the PDF needs two `pdflatex` runs; Appendix B lists all of them. "One command for the whole EX1 package" is therefore not literally true. |
| A11 Publication-grade figures | **PASS (minor)** | All 8 figures are vector PDFs, DejaVu Sans, fonttype 42, ≥ 8 pt at source; rendered at 140 dpi and checked: axes, units, legend and panel labels legible; the ±5 % band, 500 Hz threshold, E = 0.5 line and sample sizes are annotated. Minor: only 3 are embedded in `main_q1.pdf`, and at 0.68–0.82\textwidth the panels shrink ~2–2.5× (source 9 pt → ~4 pt effective). |
| A12 Paper-level writing | **PASS** | English `main_q1.tex` + `03_q1_v2.tex` recompiled twice from a copied tree (exit 0 both passes) to the same 16-page, 600,360-byte PDF; no undefined citations; 3 overfull hboxes ≤ 6.39 pt, none visible in the tables. Chinese report has abstract, 7 sections, 5 conclusions, 80-row appendix, reproduction appendix. |

---

## 3. Requirement coverage R1–R7

| # | Status | Chinese report | English tex | Comment |
|---|---|---|---|---|
| R1 Descriptive statistics + visualizations (8 measures) | **PARTIAL** | §4.1 (lines 103–131), Table 1, Fig 1–3 | 1.3.1 (lines 124–173), Table 1, Fig 1–2 | Statistics complete for all 8 measures with per-cell n and honest structural cells. Visualizations: exemplar waveform/spectrogram (Fig 1), exemplar spectra/envelopes (Fig 2), Fpeak mixture (Fig 3), F02/F01 and pulse scale (Fig 4). **No distribution plot for Duration, F01, Q25, Q50, Q75** — 5 of 8 measures have no descriptive visualization, contrary to the problem's "descriptive statistics and visualizations for ... duration ... spectral quartiles". The old teammate figure `2026APMCM_C_Q1Q3/figures/F2.pdf` (rendered and checked: a 4×2 violin panel for all 8 measures) would satisfy this, but it is neither referenced nor carried into the EX1 package. |
| R2 Principal differences (direction + size + significance) | **PASS** | §4.2, Table 2 | 1.3.2, Table 2 | KW F01 p = 0.01034 (BH 0.03101, ε² = 0.0680), Fpeak p = 0.00216 (BH 0.01296, ε² = 0.0979); Q50 marginal; directions given by medians; structural contrasts 0/84 vs 24/24, 0/44 vs 34/40 vs 20/24 with Fisher p. |
| R3 Main influencing factors (definition + ranking + method) | **PASS** | §4.3, Table 3 | 1.3.3 | Definition given ("a feature whose value or presence changes the posterior or separates classes"); four operationalisations (RF permutation log-loss, MI, PIC analogue, standardised multinomial |coef|), rank-averaged; ranking has_F02 1, has_pulse 2, Duration/F01 3, Q50 5, Fpeak 6, Q25 7, Q75 8; F01 retained despite rank rule because it is FDR-significant and has the highest continuous MI. |
| R4 Three-class classifier (baseline, CV, confusion, per-class) | **PASS** | §4.4, Table 4 | 1.3.4, Table 2 | 8 models × 3 feature sets, 108-fold LOOCV with in-fold scaling, majority/prior/permutation baselines, confusion matrix, per-class recall/precision/F1, DFA and calibration. |
| R5 ≥2 nonparametric tests (correction + effect sizes) | **PARTIAL** | §3.2, §4.5 | 1.2, 1.3.5 | Two independent families: KW+MWU (BH over 19, ε², Cliff's δ) and Fisher exact presence/absence (BH over 3 or 6). The tests and correction are real. **But** pairwise δ is reported only for PulseRate mod–tv and high-mode Fpeak; the 18 continuous MWU tests have no δ in any package CSV and only BH p (no raw p), while the methods text promises both. |
| R6 Quantitative crosswalk with Q2/Q3 (F, P, E, ranking) | **PASS** | §3.9, §4.6, Table 5, Fig 8 | 1.2 (lines 112–120), 1.3.6, Table 3 | F/P/E at 4–256 m, E = 0.5 radii, ranking flip mod↔tv, crosswalk validated cell-by-cell against `q4_index.csv`/`q4_radius.csv`; Q2 bootstrap uncertainty explicitly carried. Not narrative-only. |
| R7 Key measures with selection rule and downstream destination | **PASS** | §4.7, Table 6 | 1.3.7 | Three tiers with explicit evidence per variable and proposed Q2/Q3 roles. The old unsupported claim that PulseRate et al. "enter Q2's degradation model" is removed and explicitly corrected (report line 266; tex 416–419): "Q2's code and documentation show that it uses the official labels and none of the Q1 outputs... candidate variables with explicit tests." |

---

## 4. Reproducibility (G1) — commands, exit codes, timings

| Run | Exit | Wall time | Result |
|---|---|---|---|
| `analysis/scripts/check_outputs.py` (original tree) | 0 | < 10 s | 46/46 checks PASS |
| `analysis/scripts/run_all.py` (isolated copy `verify/rerun/analysis`) | 0 | 192.5 s (sum of steps) | 12/12 CSVs **byte-identical**; `analysis_notes.md` identical; 5 figure PDFs same size, only 4–6 bytes (PDF metadata) differ |
| `crosswalk/scripts/build_crosswalk.py` (isolated copy; output at `verify/ex1_work/crosswalk/`) | 0 | 4.6 s | 7/7 CSVs **byte-identical** (including `validation.csv`, 9/9 PASS) |
| `crosswalk/scripts/make_figure.py` (isolated copy) | 0 | < 5 s | `F_crosswalk.pdf` rebuilt, same 60,721 bytes (metadata hash differs) |
| `scripts/audio_figures.py` (outdir under `verify/rerun/audio`) | 0 | ~ 10 s | `pulse_rate_estimates.csv` and `audio_file_metadata.csv` identical; 2 PDFs same size |
| `pdflatex main_q1.tex` ×2 (copied `tex/` + `figures/` under `verify/rerun/`) | 0 / 0 | < 20 s | 16 pages, 600,360 bytes, same as committed; 3 overfull ≤ 6.39 pt |

Note: the first two copy-based attempts failed with `FileNotFoundError` because
`q1_common.REPO_ROOT` / `build_crosswalk.ROOT` resolve relative to the script's
location; once the input tree was placed at the repo-relative path the copy
expects, every run succeeded. This is expected path resolution, not a script
defect, but it means the package is only one-command reproducible inside the repo
layout (see A10).

---

## 5. Traceability spot-check (excerpt; full 60 rows in `verify/spotcheck.csv`)

| T | Report claim | Value read from the named CSV | Status |
|---|---|---|---|
| T01 | 108 calls; 44/40/24 | 44/40/24 from `q1_descriptive_extended.n` | PASS |
| T04 | F02 tv 24/24, flat+mod 0/84 | present tv = 24, flat = 0 | PASS |
| T05 | PulseRate 0/44, 34/40, 20/24 | (0,34), (0,20), (34,20) | PASS |
| T06 | F02 missing 84 | 44 + 40 = 84 | PASS |
| T07 | majority 0.407407 | 0.407407 | PASS |
| T10 | null means 0.365704/0.365537 | 0.365704/0.365537 | PASS |
| T12 | S1 best 0.527778 (57) | 0.527778 (57) | PASS |
| T15 | S2 best 0.944444 | 0.944444 | PASS |
| T17 | rule 0.944444; CI 0.898148/0.981481 | same | PASS |
| T19 | confusion 44/6/0; 0/34/0; 0/0/24 | same | PASS |
| T23 | DFA S1 0.388889; λ 0.8021799; p 0.37962 | same | PASS |
| T24 | DFA S2 0.907407; λ 0; p 0.000999 | same | PASS |
| T26 | low Fpeak 4/44, 15/40, 9/24 | 9.0909 %, 37.5 %, 37.5 % | PASS |
| T28 | Fisher flat–mod 0.00335329 (BH 0.0100599) | same | PASS |
| T31 | high-mode MWU flat–mod 0.139767 (BH 0.419301) | same | PASS |
| T34 | Duration KW 0.283229/0.408052/ε² 0.00498095 | same | PASS |
| T39 | PulseRate mod 28.358 (n=34), tv 31.072 (n=20) | same | PASS |
| T42 | F02/F01 1.06796–1.24691, median 1.11011, mean 1.12295 | 1.06796, 1.24691, 1.11011, **1.122955** | PASS (6-sig-fig rounding; mean truncated by 5×10⁻⁶) |
| T47 | ρ 0.471961; p 0.0356398; perm 0.0193981 | same | PASS |
| T53 | MI 0.529706/0.436464/0.132802 | same | PASS |
| T58 | LOGO 0.916667 vs LOOCV 0.944444, −0.0277778 | same | PASS |
| T60 | Brier 0.120095 [0.0566357, 0.193200], skill 0.814514 | same | PASS |
| T67 | radii 39.6972/89.1234/128.8397 | same | PASS |
| T71 | Q2 bootstrap 0.734678; +26.42; [−77.835, 139.435] | same | PASS |
| T74 | audio mod 27.7249 vs 28.3580 (−2.233 %) | same | PASS |

All 80 appendix rows were read; the remaining 20 (T03, T27, T32, T37, T38, T41,
T43, T45, T48, T50, T51, T54, T56, T57, T61, T63, T65, T69, T71a/b/c) were
cross-checked by eye against the same CSVs and agree.

---

## 6. Independent recomputation (excerpt; full 116 rows in `verify/recompute.csv`)

Tolerances applied: counts exact; proportions 1×10⁻⁶; p-values 1×10⁻³ relative;
accuracy 0.1 pp; 4-dp stored Q4 values 5×10⁻⁵.

| Item | Independent | Reported | Diff | Status |
|---|---:|---:|---:|---|
| n calls / flat / mod / tv | 108 / 44 / 40 / 24 | same | 0 | PASS |
| F02 missing / PulseRate missing | 84 / 54 | 84 / 54 | 0 | PASS |
| Two-question rule accuracy | 94.4444 % | 94.4444 % | 0 | PASS |
| Rule confusion matrix | 44/6/0; 0/34/0; 0/0/24 | same | 0 | PASS |
| Rule 95 % CI | [0.898148, 0.981481] | [89.81, 98.15] % | < 5×10⁻¹¹ | PASS |
| Rule vs S2 logreg agreement | 108/108 | 108/108 | 0 | PASS |
| S2 logistic LOOCV (in-fold scaling) | 102/108 = 94.4444 % | 94.4444 % | 0 | PASS |
| S1 logistic LOOCV | 38.8889 % | 38.8889 % | 0 | PASS |
| Majority / prior baseline | 0.407407 / 0.352538 | same | < 1×10⁻¹¹ | PASS |
| sklearn LDA S1 LOOCV | 42/108 = 38.8889 % | 38.8889 % | 0 | PASS |
| sklearn LDA S2 LOOCV | 98/108 = 90.7407 % | 90.7407 % | 0 | PASS |
| DFA S2 per-class recall | 1.00 / 0.75 / 1.00 | same | 0 | PASS |
| Wilks λ S1 (det W / det T) | 0.80217990 | 0.8021799 | 1.6×10⁻⁹ | PASS |
| Wilks χ² S1 | 22.593294 | 22.593294 | 4×10⁻⁸ | PASS |
| Fpeak low mode 4/44, 15/40, 9/24 | 4, 15, 9 | same | 0 | PASS |
| Fisher flat–mod p | 0.0033532862905291 | 0.0033532862905291 | 1.7×10⁻¹⁷ | PASS |
| Fisher flat–tv p | 0.0082205509 | 0.0082205509 | 0 | PASS |
| High-mode medians 929.5/895/895 Hz | same | same | 0 | PASS |
| Fundamental-peak count | 21 (2/14/5) | 21 (2/14/5) | 0 | PASS |
| F02/F01 min–max | 1.067961–1.246914 | 1.068–1.247 | ≤ 4×10⁻⁷ | PASS |
| Spearman ρ (Δ vs PulseRate) | 0.4719612 | 0.471961 | 1.6×10⁻⁷ | PASS |
| ρ permutation p (own seed) | 0.01740 | 0.01940 | 0.0020 | PASS (seed-dependent; consistency band 0.005) |
| Mean absolute Δ–PulseRate | 7.66315 Hz | 7.66315 Hz | 0 | PASS |
| OLS slope / R² | 0.279810 / 0.072729 | 0.2798 / 0.0727 | ≤ 1×10⁻⁶ | PASS |
| Brier multiclass / prior / skill | 0.1200950 / 0.6474623 / 0.8145142 | same | 0 | PASS |
| Leave-one-date-out accuracy | 99/108 = 91.6667 % | 91.67 % | 0 | PASS |
| LOGO per-class recall | 0.954545 / 0.825 / 1.0 | same | 0 | PASS |
| F64/F128/F256 (3 types) | see `recompute.csv` | Table 5 | ≤ 5×10⁻⁵ | PASS |
| P64/P128/P256 (3 types) | see `recompute.csv` | Table 5 | ≤ 4.3×10⁻⁵ | PASS |
| E64/E128/E256 (3 types) | see `recompute.csv` | Table 5 | ≤ 5×10⁻⁵ | PASS |
| E = 0.5 radii | 39.697158 / 89.123384 / 128.839668 m | 39.6972 / 89.1234 / 128.8397 | < 5×10⁻⁵ | PASS |
| Q4 1-dp radii | 39.7 / 89.1 / 128.8 | same | 0 | PASS |
| F = 0.5 distances (own root) | 92.4593 / 144.6499 / 131.7696 m | 92.455 / 144.645 / 131.765 | 0.0043–0.0049 m | PASS (Q2 root tolerance; EX1 cites Q2's table unchanged) |
| E_mod = E_tv crossing | 27.75711 m | 27.7571 m | 1.1×10⁻⁵ | PASS |
| Playback approach / any-response rates | 0, .0833, .2424, .1897 / .1295, .6042, .6364, .6897 | same | 0 | PASS |

**Result: 116/116 PASS, 0 FAIL, 0 MISSING.** The pipeline's numbers are fully
reproducible from the raw CSV and the Q2/Q3/Q4 source tables.

---

## 7. Statistical red lines (G3 / A-series red lines)

| Red line | Status | Evidence |
|---|---|---|
| "33.3" used as chance level | **PASS** | The report uses it only as a labelled reference: line 47 ("仅作为参照列出，不用于任何显著性判断"), line 199 (table row "不用于检验"), T09; tex lines 52, 256, 267 ("labelled reference only; never used for inference"). No inference is based on 1/3. |
| "second harmonic" | **PASS** | Only negated: report line 41 ("F02 不是 F01 的谐波...不使用'二次谐波'"), tex lines 36–38 ("F02 is not a harmonic... a second fundamental"). The measurement tool name "harmonic cursor" is unrelated. |
| "98 %–100 %" / "0.98–1.00" for tv F1 | **PASS** | Absent from both deliverables. The only tv F1 values given are rule F1 = 1.000 (a single computed value) and the DFA S2 tv F1 implied by recall 1.00 / precision 24/28 = 0.857 → 0.923 (analysis_notes states 0.9231). The old 0.98–1.00 claim survives only in `2026APMCM_C_Q1Q3/README.md` (teammate file) and is flagged as false in `analysis_notes.md` §1. |
| Claim that Q2/Q3 already use Q1 key measures | **PASS** | Only corrective statements: report lines 93, 247, 266, 284; tex 118–120, 416–419. "Q2 and Q3 use the official labels, not Q1 outputs... candidate variables and explicit tests." |
| Imputation of F02/PulseRate as a main result | **PASS** | Report line 43 and tex 45: nothing imputed; F02 analysed only in tv (n=24); PulseRate only in measurable mod (34) / tv (20). Median-imputed PulseRate appears only in S3 as a sensitivity set and is explicitly "not a main result". |
| Beat hypothesis stated as proven | **PASS** | Report line 157 ("尚不构成机制证明"), line 318 ("与拍频假说一致但未获证明"), §5.2, limitations; tex line 512 ("consistent with a beat but does not prove one"). Slope CI includes 0 and n = 20 are stated every time. |

---

## 8. External consistency (G5) detail

| Check | Result |
|---|---|
| F(d) vs `q4_index.csv` (21 cells) | max abs diff 4.98×10⁻⁵ (4-dp limit); 21/21 exact after rounding |
| P(d) vs `q3_presp.csv` context = "all" | exact (0.0) |
| E(d) vs `q4_index.index` | max abs diff 4.99×10⁻⁵; 21/21 exact after rounding |
| E = 0.5 radius vs `q4_radius.csv` | 39.70/89.12/128.84 vs 39.7/89.1/128.8; full-precision max 0.0397 m (acknowledged in report §6) |
| Q2 F = 0.5 distances vs `q2_distance_table.csv` | 92.455/144.645/131.765 exact (my root find differs by 0.0043–0.0049 m, i.e. Q2's own numeric tolerance) |
| Q2 bootstrap caveat | P(tv>mod) = 0.734678, median +26.42 m, CI [−77.835, +139.435], 63/290 censored — all match `q2_ranking.csv`/`q2_distance_table.csv` and are stated where the flip is discussed |
| Meta-paper Table 2 descriptives | Duration 0.37±0.09, F01 289±27, Fpeak 869±206, Q25 557±150, Q50 889±103, Q75 1089±126, PulseRate mod 29±12 / tv 33±9 match the computed mean±SD to rounding |
| Teammate README | Root README still lists "Q1 随机基线 33.3 %" and `2026APMCM_C_Q1Q3/README.md` still lists "tv F1 0.98–1.00"; both are superseded by the EX1 report's 40.74 %/35.25 %/permutation null and F1 0.923–1.000. The final report corrects the substance but does not cite the old README lines; `analysis_notes.md` §1 does. |

---

## 9. Document quality (G7/A11) detail

- `q1_final/tex/main_q1.pdf`: **16 pages**, A4, pdfTeX, all fonts embedded; 1
  summary page + 1 contents + 12 body + 2 references. `pdftotext` shows resolved
  references [1]–[12]; all 12 DOIs match `research/refs.csv` and the Crossref cache.
- Figures in the PDF: 3 (call examples, Fpeak mixture, DFA biplot). All legible at
  100 dpi; captions state n, methods and the "illustrative only" caveat. The other
  5 package figures (beat, importance, calibration, crosswalk, call spectra) are
  vector PDFs but are **not embedded** in the paper.
- Tables 1–3 fit inside the A4 text block; no column overflows in the rendered
  pages (checked pages 4, 7, 9). Table 3 in the tex omits the E256 column although
  its caption says E at "three distances" (minor).
- Chinese report abstract vs conclusions: all shared numbers agree (52.78, 38.89,
  94.44, 90.74, 89.81–98.15, 0.003353, 1.068–1.247, 0.472, 0.0194, 91.67, 39.7,
  89.1, 128.8). No contradiction found.
- `q1_final/README.md` and `ENV.md` match the delivered files (including the
  compact edition `main_q1_compact.pdf`, 12 pages, 3 figures, which exists).

---

## 10. Auxiliary artifacts

- **`audit/repro_diff.md` + `audit/q1_audit.md`.** The audit's input-identity claim
  is exact: SHA-256 of `Data01` = `1328f92601a84d81dbf8e1404fa0eeabc36cdf17a7626d9746aa62794827d02e`.
  Its reproduction conclusion is consistent with my independent read of the old
  tables (`q1_descriptive.csv` medians, e.g. Fpeak flat 916 [825.5, 964.25] Hz,
  match the raw data). Its three High findings on the old Q1 — Fpeak misread as a
  location shift, the unsupported Q2 hand-off, and the missing R6 — are each
  explicitly corrected or supplied in the new report (§4.2, §3.9/§4.7, §4.6).
- **`crosswalk/notes.md`.** Its F/P/E and radius tables match `q1_crosswalk.csv`,
  `q1_radius.csv` and the Q4 sources; §4 states the Q2 bootstrap caveat correctly.
  One wording slip inherited by the report: "mod holds fidelity best in the near
  field (U = 0.845)" — at 4–8 m flat has the higher F (0.858/0.847) because its
  upper asymptote is 1.0; mod leads only from ~16 m.
- **`figures/audio/audio_notes.md`.** Its pulse-rate table matches
  `pulse_rate_estimates.csv` exactly. Its two-voice Δ summary uses all 24 calls
  (median 29.5, IQR 26.5–36.8), while `q1_beat.csv` uses the 20 calls with both
  measurements (IQR 26.5–35.25); the two are different subsets, not a
  contradiction.

---

## 11. Prioritized issue list

### Blockers
**None.** No fabricated or unreproducible number was found; every headline result
was independently reproduced; none of the six red lines in `QUALITY_GATES.md` is
crossed by the two final deliverables.

### Major

1. **R1 visualization coverage (G4).** The problem asks for visualizations of call
   duration, characteristic frequencies, peak frequency, spectral quartiles and
   pulse rate. The package has no distribution plot for Duration, F01, Q25, Q50 or
   Q75 (5 of 8 measures). Table 1 covers the statistics, but the visualization
   requirement is only half met. Evidence: report §4.1 (lines 103–131), figure
   list in `q1_final/figures/`; the old team figure `2026APMCM_C_Q1Q3/figures/F2.pdf`
   (verified: a 4×2 violin panel covering all 8 measures) is not referenced or
   carried into the EX1 package.
2. **Pairwise effect sizes and raw p-values promised but absent (G3/R5).** Methods
   say every pairwise MWU reports Cliff's δ and both raw and BH p (report lines
   61, 65; tex 63–64, 327), but `q1_descriptive_extended.csv` has only
   `posthoc_vs_*_bh` for the 18 continuous comparisons — no δ and no raw p. δ is
   present only for PulseRate mod–tv and high-mode Fpeak; Fisher `effect_size`
   cells are blank (odds ratio only in a note for the fpeak tests). This is an
   internal methods-vs-deliverable inconsistency and a G3 gate item.

### Minor

3. Report line 225 says F02's flat–tv and mod–tv Fisher p are "均在 10⁻¹⁷ 量级";
   actual p = 6.65×10⁻¹⁹ and 3.99×10⁻¹⁸ (BH 3.99×10⁻¹⁸ and 1.20×10⁻¹⁷). The tex
   handles this with a 10⁻¹⁷–10⁻¹⁹ range.
4. "Near-field" wording (report line 231 and 284; tex 346): at 4–8 m flat has the
   highest fidelity (0.858/0.847 vs mod 0.830/0.828); modulated is highest only
   from ~16 m. The 64 m ranking quoted is correct; the label is misleading and
   contradicts the F(d) panel of Fig 8.
5. `main_q1.pdf` embeds only 3 of the 8 package figures; R3, R5 and R6 have no
   figure in the paper, although all 8 exist as vector PDFs. The embedded panels
   are scaled to ~0.4–0.5× their natural size (source 9 pt text → ~4 pt on the
   page), so they are sharp but small on A4 paper.
6. Report line 93 and tex caption say the F/E reconstruction error is 4.9×10⁻⁵;
   the E-cell maximum is 4.9913×10⁻⁵ (≈5.0×10⁻⁵). T77 certifies only the F row
   (4.8978×10⁻⁵).
7. T42/Appendix A "mean 1.12295" truncates the CSV value 1.122955 (5×10⁻⁶); the
   other three ratios are correctly rounded.
8. Teammate README contradictions not named in the final report: root
   `README.md` line 60 still says "Q1 随机基线 33.3 %", and
   `2026APMCM_C_Q1Q3/README.md` lines 89/92 still say 33.3 % and "tv F1 0.98–1.00".
   The EX1 report corrects both in substance; `analysis_notes.md` §1 documents the
   tv-F1 correction, but the final report does not explicitly reconcile the old
   README lines (G5's "写明原因" is met only indirectly).
9. No per-column unit/row data dictionary for the CSVs; `analysis_notes.md` §6
   gives row counts and roles only. Units are stated in report §2.2.
10. Literature locators: the Favaro 2014 "90.5 %" and the approach-rate ranges
    (flat 1–3 %, mod 5–30 %, tv 7–10 %) are cited without inline page/table
    numbers in the Chinese report (the tex gives p. 11 for the latter; the
    refs_digest carries the locators).
11. The two-voice audio exemplar is described as two ridges "about 30 Hz" apart
    (report §4.1; tex line 136), while the exemplar's own F02−F01 is 36.1 Hz
    (correctly stated in §4.5).
12. tex Table 3 caption says F/P/E at three distances but the E256 column is
    omitted from the table (values are in the report's Table 5).
13. The S1 ExtraTrees permutation p uses a logistic-regression null as an
    approximation (disclosed in report §3.5/§6); the rule's 95 % CI ignores date
    clustering (disclosed only implicitly via the LOGO sensitivity).

---

## 12. Files produced by this verification

| File | Content |
|---|---|
| `ex1_work/verify/verification.md` | This report |
| `ex1_work/verify/recompute.csv` | 116 independent-vs-reported comparisons (0 FAIL) |
| `ex1_work/verify/independent_raw.csv` | Raw independent values from `recompute.py` |
| `ex1_work/verify/spotcheck.csv` | 60 Appendix A rows vs named CSVs (0 FAIL) |
| `ex1_work/verify/number_scan.txt` | Numeric-token scan of the report body |
| `ex1_work/verify/scripts/recompute.py` | Independent recomputation (raw data + Q2/Q3/Q4) |
| `ex1_work/verify/scripts/make_recompute_table.py` | Comparison-table builder |
| `ex1_work/verify/scripts/spotcheck.py` | Appendix A spot-checker |
| `ex1_work/verify/scripts/number_scan.py` | Report number scanner |
| `ex1_work/verify/rerun/` | Isolated analysis/audio copies, full pipeline logs, regenerated CSVs/figures |
| `ex1_work/verify/ex1_work/crosswalk/` | Crosswalk outputs actually rebuilt by the isolated copy (byte-identical to the committed CSVs) |
| `ex1_work/verify/render/` | Rendered PDF pages and figures used for the legibility check |
