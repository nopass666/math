# EX1 independent verification — Round 2 (targeted re-verification of the revised package)

**Verifier:** sub-agent V. **Date:** 2026-11-29 (round 2).
**Basis:** round-1 report `ex1_work/verify/verification.md` (2 major + 13 minor issues).
**Environment:** `C:\ProgramData\Anaconda3\python.exe` 3.14.6; numpy 2.4.6,
pandas 3.0.3, scipy 1.18.0, scikit-learn 1.9.0; TeX Live 2026.
**Write policy:** only `ex1_work/verify/` was written; no deliverable was modified.

**Revision timeline (important).** The package was revised twice while this round
was running. The first revision (files dated ≈22:09–22:25) added the new figures,
tables, wrapper and dictionary. During my checks C made a second, final pass at
22:34:17–22:35:49 that fixed the five small defects I had just found (BH
0.0618156→0.0618154, 图 4a→图 5a, README 77→96, t14 manual reference row,
compact overfull) and added the discretised-MI sentence to `analysis_notes.md`.
**All results below refer to the final snapshot** (report mtime 22:34:22, tex
22:34:17/22:34:45, PDFs 22:35:42/22:35:49; stable for >1 min at the end of the
check). The one-command wrapper was exercised on the immediately preceding
snapshot; its tabular/audio outputs are identical to the final ones, and the
final tex sources were compiled separately (§3, §4).

**Verdict.** Both round-1 major issues are **CLOSED**; 12 of 13 minor issues are
**CLOSED**, the remaining one (figure embedding/scaling) is **PARTIAL**. The six
small defects introduced by the first revision were all fixed in the final pass
and are **CLOSED**. **No blocker.** R6 remains **PENDING Q2 REVISION** on the
two-voice 256 m censoring sentence, as instructed.

---

## 1. Round-1 issue closure table

| # | Round-1 issue | Status | Evidence (final snapshot) |
|---|---|---|---|
| **Major 1** | R1 had no visualization for Duration, F01, Q25, Q50, Q75 (5/8 measures) | **CLOSED** | `analysis/figures/F_descriptive.pdf` exists (1 page, 902×545 pt, 123,483 B) and is byte-identical to `q1_final/figures/F_descriptive.pdf`. Rendered at 110 dpi: **8 panels** — Duration, F01, F02, Fpeak, Q25, Q50, Q75, PulseRate; x-axis `flat (44)`, `mod (40)`, `tv (24)` on every panel; F02 flat/mod empty with "absent 0/44" / "absent 0/40"; PulseRate flat empty with "no AM 0/44"; violin + box + jittered points; units s/Hz. Embedded in `EX1_REPORT.md` line 124 (图 1, caption line 126), `03_q1_v2.tex` line 169 (`width=0.95\textwidth`, label `fig:desc`), `03_q1_compact.tex` line 127 (`width=0.85\textwidth`). In the compiled PDFs, Figure 1 is on main PDF page 7 (body p. 5) and compact PDF page 5 (body p. 3), inside the text block. `t11_descriptive_figure.py` plots only non-null values (`dropna`) and annotates structural cells — no imputation. |
| **Major 2** | Pairwise Cliff's δ and raw MWU p promised but absent; Fisher effect sizes missing | **CLOSED** | `analysis/q1_pairwise_effects.csv`: **22 rows** (19 `continuous_19` + 3 `fpeak_high_3`), columns `measure, subset, group_a, group_b, n_a, n_b, U, p_raw, p_bh, cliff_delta, direction, family`. Six rows independently recomputed from `Data01` (Duration flat–mod, F01 flat–tv, Fpeak flat–mod, Q50 flat–tv, PulseRate mod–tv, high-mode Fpeak flat–mod): U, p_raw, δ and n match; all 18 continuous rows reconcile with `q1_tests.csv` (max |ΔU| = 0, max |Δp_raw| = 0, max |Δδ| = 3.3×10⁻⁷). BH over the 19- and 3-test families independently recomputed from full-precision p and matches. `analysis/q1_structural_or.csv`: 6 rows, Haldane–Anscombe OR, Woolf 95 % CI and Fisher p all independently reproduced from the 2×2 tables (e.g. F02 flat–tv OR_HA 0.000229 [4.41×10⁻⁶, 0.011919]; PulseRate mod–tv 1.133333 [0.284992, 4.506953]); the F02 flat–mod row is correctly "not interpretable" and shown as "—" in the report. 131 independent checks, 0 FAIL (`verify/round2/round2_checks.csv`). |
| Minor 3 | Report said F02 flat–tv/mod–tv Fisher p "均在 10⁻¹⁷ 量级" | **CLOSED** | Report line 264 gives exact values: flat–tv p = 6.65×10⁻¹⁹ (BH 3.99×10⁻¹⁸), mod–tv p = 3.99×10⁻¹⁸ (BH 1.20×10⁻¹⁷), PulseRate flat–mod 1.04×10⁻¹⁷ (BH 2.08×10⁻¹⁷), flat–tv 1.294×10⁻¹³ (BH 1.941×10⁻¹³). Tex line 380 uses the correct 10⁻¹⁷–10⁻¹⁹ range. |
| Minor 4 | "Near-field" wording (flat is highest at 4–8 m) | **CLOSED** | Report line 270: "F 在 4–8 m 以 flat 最高（0.858、0.847，对 modulated 0.830、0.828），从 16 m 起 modulated 略高（0.824 对 0.823）"; discussion line 323 "modulated 在 16 m 之后保真度最高". Tex lines 396–398 and compact lines 281–283 match. Verified against `q1_curves.csv` (T64b). |
| Minor 5 | Only 3 of 8 figures embedded; embedded panels ~4 pt | **PARTIAL** | Package now has 9 figures; the full paper embeds **5** (F_descriptive, F_call_examples, F_fpeak_mixture, F_dfa_biplot, F_crosswalk) and the compact embeds **3** (F_descriptive, F_fpeak_mixture, F_dfa_biplot). F_beat, F_importance, F_calibration and F_call_spectra remain outside the paper. F_descriptive is embedded in both tex versions as required. The scaling issue remains: 0.95×\textwidth on a 902 pt-wide figure is ≈0.48×, so 9 pt source text prints at ≈4.3 pt (sharp but small). |
| Minor 6 | Report/tex said F/E reconstruction error 4.9×10⁻⁵ (E is 4.9913×10⁻⁵) | **CLOSED** | Report line 95: F max 4.8978×10⁻⁵, E max 4.9913×10⁻⁵; tex Table 3 caption states both; Appendix T77/T77a split them. Re-verified against the current Q2/Q3/Q4 files: max |F−Q4| = 4.897826×10⁻⁵, max |E−Q4| = 4.991281×10⁻⁵. |
| Minor 7 | Appendix T42 mean 1.12295 vs CSV 1.122955 | **CLOSED** | Appendix T42 (report line 429) now reads 1.122955. |
| Minor 8 | Teammate README's 33.3 % baseline and tv F1 0.98–1.00 not reconciled | **CLOSED** | Report §2.3 paragraph (line 51) names root `README.md` line 60 and `2026APMCM_C_Q1Q3/README.md` lines 89/92, explains why 33.33 % is not the task baseline (40.74 %/35.25 % are) and corrects the tv F1 to LDA 0.9231 (range 0.92–1.00). I verified LDA S2 tv precision 24/28 = 0.8571 → F1 0.9231 from `q1_dfa.csv`. |
| Minor 9 | No per-column unit/row data dictionary | **CLOSED** | `analysis/data_dictionary.md` documents all 16 analysis CSVs (column meaning, units, row count, missingness conventions) plus the crosswalk/audio CSVs. Counts match the actual files. |
| Minor 10 | Literature numbers without inline locators | **CLOSED** | Report line 75 adds "(Results, p. 4)" for Favaro 2014's 90.5 %; report line 288 and tex add "p. 11" for the model-adjusted approach rates. Residual only: Favaro 2015's "31 parameters" still lacks an inline page (refs_digest has Table 4, p. 8) — cosmetic. |
| Minor 11 | Exemplar described as "about 30 Hz" vs 36.1 Hz | **CLOSED** | Report line 134: 36.1 Hz for the exemplar, 29.5 Hz median across the 20 calls; tex lines 138–139; compact line 277. |
| Minor 12 | tex Table 3 omitted E256 while caption said three distances | **CLOSED** | `03_q1_v2.tex` line 418 now has the E256 column; values 0.0946/0.1487/0.1824 match `q1_crosswalk.csv` (Appendix T86). The table on main PDF page 13 fits. |
| Minor 13 | ET permutation approximation; rule CI ignored date clustering | **CLOSED** | ET caveat retained (report 230/241/345; tex). New `q1_rule_cluster_ci.csv`: date-cluster bootstrap, 10,000 draws, 16 dates, seed 20261129, CI [0.910111, 0.987346]; independently reproduced exactly; reported in report line 248, tex line 340, compact line 242. |

### Issues introduced by the first revision — all fixed in the final pass

| # | Defect found at 22:30 | Final status | Evidence |
|---|---|---|---|
| 14 | Report Table 2b / Appendix T79/T79b / tex lines 212/214 said BH = 0.0618156 while the cited `q1_pairwise_effects.csv` has 0.0618154 (0.0618156 was the legacy `q1_tests.csv` p_fdr) | **CLOSED** | Final report lines 164–166, 471–472 and tex lines 212/214 now say **0.0618154**; grep for "0.0618156" returns 0 hits in the report and both tex files. |
| 15 | Report line 41 cited "图 4a" for the F02/F01 panel after inserting F_descriptive as 图 1 (correct is 图 5a) | **CLOSED** | Final report line 41 reads "（图 5a）"; 图 5 is `F_beat.pdf` (caption line 198). |
| 16 | `q1_final/README.md` line 140 said Appendix A has "77 条" | **CLOSED** | Final README lines 9 and 140 both say **96 条**. |
| 17 | `t14_rule_cluster_ci.py` hard-coded the call-level reference CI | **CLOSED** | Final script (mtime 22:34:29) reads `q1_rule.csv` metric row (comment: "read from q1_rule.csv, never re-typed"); `q1_rule_cluster_ci.csv` regenerated at 22:34:40 with note "from q1_rule.csv"; values unchanged and identical to my independent reproduction. |
| 18 | Compact build had a 10.63 pt overfull hbox | **CLOSED** | `03_q1_compact.tex` now wraps the paragraph in `{\sloppy ... \par}` (line 73); recompiled final compact has **3** overfull boxes (3.62, 6.39, 2.41 pt), the 10.63 pt box is gone. |
| 19 | `analysis_notes.md` §2.6 reported only kNN MI without the new discretised MI | **CLOSED** | Final `analysis_notes.md` line 95 added: "Mutual information after quartile discretisation (`q1_information.csv`): F01 0.090849 ... H(C) = 1.067939 nats ... the ordering is unchanged and the two tables are reported as mutual robustness checks." |

---

## 2. New artifact checks

### 2.1 `q1_pairwise_effects.csv`, `q1_structural_or.csv`, `q1_information.csv`, `q1_rule_cluster_ci.csv`

`verify/round2/round2_checks.py` recomputed, without importing the authors' code:

| Check | Result |
|---|---|
| 22 rows; family counts 19 + 3 | PASS |
| Required columns present | PASS (+ `subset`, `family`) |
| 6 spot-check rows: U, p_raw, δ, n_a, n_b vs `Data01` | PASS (exact / < 1×10⁻⁶) |
| Same 6 rows vs `q1_tests.csv` (U, p_raw, δ) | PASS (max Δδ 3.3×10⁻⁷) |
| BH over the 19-test and 3-test families from full-precision p | PASS (6-sig-fig agreement) |
| Direction sign consistent with δ on all 22 rows | PASS |
| `q1_structural_or.csv`: OR_HA, Woolf CI, Fisher p on all 6 rows | PASS (OR to 6 dp, CI to 8 dp) |
| `q1_information.csv`: H(C) = 1.067939, MI, H(C\|X), NMI for all 8 features | PASS (recomputed with qcut 4 bins + `mutual_info_score`) |
| `q1_rule_cluster_ci.csv`: point estimate and date-cluster percentile CI | PASS (exact reproduction, [0.910111, 0.987346]) |

**Total: 131 checks, 0 FAIL** (`verify/round2/round2_checks.csv`).

### 2.2 The six spot-checked pairwise rows

| Measure / pair | n | U (indep.) | p_raw (indep.) | δ (indep.) | CSV |
|---|---|---|---|---|---|
| Duration flat–mod | 44/40 | 721.0 | 0.155733 | −0.180682 | matches |
| F01 flat–tv | 44/24 | 737.5 | 0.00729473 | 0.396780 | matches |
| Fpeak flat–mod | 44/40 | 1240.0 | 0.00128195 | 0.409091 | matches |
| Q50 flat–tv | 44/24 | 701.5 | 0.0263935 | 0.328598 | matches |
| PulseRate mod–tv | 34/20 | 279.0 | 0.278497 | −0.179412 | matches |
| Fpeak high-mode flat–mod | 40/25 | 610.0 | 0.139767 | 0.220000 | matches |

### 2.3 Other new files

| File | Result |
|---|---|
| `q1_information.csv` | H(C) = 1.067939 nats (exact from 44/40/24); has_F02 MI 0.529706 / NMI 0.496008; has_pulse 0.436464 / 0.408697; F01 0.090849, Fpeak 0.078681, Q50 0.059314, Q75 0.047109, Q25 0.042373, Duration 0.013927. H(C\|X) = H(C) − MI and NMI = MI/H(C) hold exactly. Report §4.3 / tex R3 explain that these discretised values differ from the kNN MI in `q1_importance.csv` (F01 0.1328) and that the ordering agrees. |
| `q1_rule_cluster_ci.csv` | 3 rows; date-cluster CI reproduced exactly; the call-level reference now comes from `q1_rule.csv`. |
| `analysis/data_dictionary.md` | Covers all 16 analysis CSVs plus crosswalk/audio; units and missingness conventions stated; counts match. |
| `ex1_work/run_ex1.py` | One-command wrapper: run_all → crosswalk → figure → audio → pdflatex (main + compact, two passes each). Tested end-to-end (§3). |

---

## 3. One-command reproduction (`run_ex1.py`) — isolated test

A complete copy of `ex1_work/` plus the Q2/Q3/Q4 inputs and the three
Supplementary5 WAVs was assembled under `verify/round2/wrapper/` with the same
relative layout as the repo. `python -I ex1_work/run_ex1.py` ran there:

- **exit 0**, "All requested steps completed"; 17 analysis steps (sum of step
  times 282 s = 4.7 min) + crosswalk, crosswalk figure, audio and four pdflatex
  passes (≈6 min total).
- **16/16 analysis CSVs byte-identical** to the committed ones (SHA-256 match),
  including all four new CSVs.
- **7/7 crosswalk CSVs identical**; `validation.csv` 9/9 PASS.
- **2/2 audio CSVs identical**; audio PDFs same size.
- The wrapper compiled the pre-final tex snapshot: its `main_q1.pdf` differs
  from the final committed PDF only in the two BH strings (0.0618156 vs
  0.0618154), and its compact PDF differs only in paragraph line wrapping (the
  final `{\sloppy}` edit). **The final tex sources were recompiled separately
  (§4) and produce text identical to the committed PDFs.**
- The wrapper's `analysis_notes.md` predates the final make_notes edit; running
  the **final** `make_notes.py` on the final CSVs in a copy reproduces the final
  `analysis_notes.md` **byte-identically** (`verify/round2/notes_check/`).

---

## 4. Recompilation of the final sources

Both papers were recompiled twice from a fresh copy of the **final** `tex/` +
`figures/` tree (no stale .aux).

| Check | Result |
|---|---|
| `main_q1.pdf` | exit 0 both passes; **18 pages**, **785,844 bytes** — exactly the committed size; `pdftotext` content **identical** to the committed PDF; 0 undefined references; 3 overfull hboxes (3.62, 6.39, 2.41 pt) |
| `main_q1_compact.pdf` | exit 0 both passes; **12 pages**, **493,454 bytes** — exactly the committed size; `pdftotext` content **identical** to the committed PDF; 0 undefined references; 3 overfull hboxes (max 6.39 pt; the previous 10.63 pt box is gone); body ends on numbered page 9, references start there |
| `F_descriptive` in PDFs | main PDF page 7 (Figure 1, body p. 5) and compact PDF page 5 (Figure 1, body p. 3); 8 panels legible; structural panels annotated; no overflow |
| Tables | Table 1 (main p. 6), Table 2 (p. 8), Table 3 with E256 (p. 13) fit inside the text block |
| Other figures | call examples, Fpeak mixture, DFA biplot and crosswalk fit; captions/axis labels legible |
| Figure cross-references | tex uses `\ref{fig:desc}`, `\ref{fig:examples}`, `\ref{fig:fpeak}`, `\ref{fig:dfa}`, `\ref{fig:cross}`; all labels defined |

---

## 5. Traceability of the final package

- **Appendix A has exactly 96 data rows** (T01–T86 with lettered sub-IDs); 9
  figures.
- **14 new-row spot checks** against the final report
  (`verify/round2/spotcheck_r2.csv`): T64b, T77a, T78, T79, T80, T81, T81b,
  T81c, T82, T83, T84, T85, T85a, T86 — **14/14 PASS** (T79/T79b now state
  0.0618154, matching the cited CSV).
- **Report number scan** (543 unique tokens in the body): 10 not literally in
  Appendix A or any CSV — +19.4/+41.7/+59.2 pp (arithmetic), 92.5/131.8/28.4/
  31.1/1118.8 (rounding), 12 kHz/512 = 23.4 Hz, and section number 5.1. No new
  untraceable result number.
- **Tex number scan** (371 unique tokens): 9 leftovers, all range hyphens
  (−2022, −3000, −95, −98.15, −98.73), rounded values (1118.8, 131.8, 27.76,
  38.89); no new untraceable value.

---

## 6. Updated gate and requirement matrix (final snapshot)

### G gates

| Gate | Round 1 | Round 2 | Evidence |
|---|---|---|---|
| G1 Reproducibility | PASS | **PASS** | Round-1 byte-identical re-runs plus the final wrapper test: 16/16 analysis CSVs byte-identical, 7/7 crosswalk, 2/2 audio; final tex sources compile to PDFs text-identical to the committed ones. |
| G2 Traceability | PASS | **PASS** | 96-row appendix; 14/14 new-row checks; number scan clean. |
| G3 Statistical validity | PARTIAL | **PASS** | Pairwise raw p + BH p + Cliff's δ in `q1_pairwise_effects.csv`; Fisher ORs + CI in `q1_structural_or.csv`; date-cluster CI added; BH prose now matches the CSV. |
| G4 Requirement coverage | PARTIAL | **PASS** (R6 pending Q2) | R1 complete (Table 1 + F_descriptive); R2–R5, R7 complete; R6 F/P/E/radii internally consistent, but the tv 256 m censoring sentence is **PENDING Q2 REVISION** (§7). |
| G5 External consistency | PASS | **PASS** (R6 pending Q2) | F/P/E and radii re-verified against the current Q2/Q3/Q4 sources: max |F−Q4| = 4.8978×10⁻⁵, max |P−Q4| = 4.9919×10⁻⁵, max |E−Q4| = 4.9913×10⁻⁵; radii 39.6972/89.1234/128.8397 vs Q4 39.7/89.1/128.8. Q2 bootstrap caveat still stated; censoring sentence awaits Q2. |
| G6 Independent verification | PARTIAL (open) | **PASS** | Both majors closed; 131 new-table checks and 14 appendix checks run; only the figure-scaling minor and the Q2-pending sentence remain. |
| G7 Writing quality | PASS (minor) | **PASS** (minor) | Style/limitations/analogy handling unchanged; F_descriptive caption complete; the stale figure reference and compact overfull are fixed. Residual: figure scaling/embedding (minor 5). |

### A-series

| # | Round 1 | Round 2 | Evidence |
|---|---|---|---|
| A1 Scientific narrative | PASS | **PASS** | Unchanged. |
| A2 Information-theoretic quantification | PARTIAL | **PASS** | `q1_information.csv` provides H(C) = 1.067939, MI, H(C\|X), NMI for all 8 features; report §4.3 and tex R3 discuss them. |
| A3 Two-question key | PASS | **PASS** | `q1_rule.csv` unchanged; verified in round 1. |
| A4 Field-standard DFA | PASS | **PASS** | `q1_dfa.csv` unchanged; Wilks λ independently confirmed in round 1. |
| A5 Correct nulls | PASS | **PASS** | `q1_baselines.csv` unchanged. |
| A6 Calibration and uncertainty | PASS | **PASS** | `q1_calibration.csv` unchanged; plus the new date-cluster CI. |
| A7 Audio figures | PASS | **PASS** | Audio CSVs/figures unchanged; wrapper re-ran the audio step. |
| A8 Crosswalk | PASS | **PASS** | Unchanged; re-verified against current Q2/Q3/Q4. |
| A9 Ecological interpretation | PASS | **PASS** | Unchanged. |
| A10 One-command reproduction | PARTIAL | **PASS** | `ex1_work/run_ex1.py` exits 0 and runs analysis + crosswalk + audio + both tex builds; 16/16 analysis CSVs byte-identical (§3). |
| A11 Publication-grade figures | PASS (minor) | **PASS** (minor) | 9 vector PDFs; F_descriptive added; still 4 figures outside the paper and ~4 pt effective panel text. |
| A12 Paper-level writing | PASS | **PASS** | Both final PDFs recompile exactly (18/12 pages, 0 undefined refs); Chinese report 554 lines with 96-row appendix. |

### R requirements

| # | Round 1 | Round 2 | Evidence |
|---|---|---|---|
| R1 Descriptive stats + visualizations | PARTIAL | **PASS** | F_descriptive covers all 8 measures with per-group n and empty/annotated structural cells; Table 1 unchanged. |
| R2 Principal differences | PASS | **PASS** | Table 2 + Table 2b (pairwise U, raw/BH p, δ, direction). |
| R3 Main influencing factors | PASS | **PASS** | Table 3 + information decomposition §4.3. |
| R4 Three-class classifier | PASS | **PASS** | Unchanged; plus date-cluster CI for the key. |
| R5 ≥2 nonparametric tests | PARTIAL | **PASS** | KW/MWU with BH, ε², δ (22-row table); Fisher presence tests with OR + CI; exact p values. |
| R6 Quantitative crosswalk | PASS | **PENDING Q2 REVISION** | F/P/E/radii internally consistent and re-verified; the tv 256 m "right-censored" sentence is a known Q2 missing-data artifact and must be rewritten after Q2's corrected inference. |
| R7 Key measures + selection rule | PASS | **PASS** | Table 6 unchanged; old "enters Q2" claim explicitly corrected. |

---

## 7. Q2 revision — exact remaining items (R6 pending)

The coordinator states that the tv "≥256 m" censoring claim is a missing-data
artifact: **63/63 censored refits at 0.5/0.6 have no 256 m observation, and the
observed 256 m fidelity maximum is 0.419**. The following Q1 passages still
assert "right-censored at 256 m" and must be revised once Q2's corrected
inference lands (final-snapshot line numbers):

| Location | Current text |
|---|---|
| `EX1_REPORT.md` line 286 (§4.6) | "two-voice 的上端点还在 256 m 处右删失（290 条重复曲线中 63 条在 4–256 m 内从未降到 0.5）" |
| `EX1_REPORT.md` line 343 (§6, limitation 6) | "Q2 的 two-voice 上端点在 256 m 右删失（63/290 条重复曲线未穿越 0.5）"; heading "版本与删失" |
| `EX1_REPORT.md` line 460 (Appendix T71a) | maps the 63/290 "right-censored" claim to `q2_distance_table.csv` |
| `03_q1_v2.tex` lines 448–449 (R6) | "two-voice's upper endpoint is right-censored at 256 m (63 of 290 replicate curves never reach 0.5)" |
| `03_q1_v2.tex` line 548 (limitations) | "the Q2 two-voice endpoint is right-censored at 256 m" |
| `03_q1_compact.tex` line 294 (R6) | "is right-censored at 256 m (63 of 290 replicate curves never reach 0.5)" |
| `03_q1_compact.tex` line 355 (limitations) | "Q2 two-voice endpoint is right-censored at 256 m" |
| `crosswalk/notes.md` lines 140–142, 236–241 | Q2 internal-tension and caveat text built on the 63/290 censoring |
| `q1_final/README.md` lines 63, 152 | "Q2 右删失" / "63/290 条重复曲线未穿越 0.5" |

Also to re-check after Q2's correction: the bootstrap caveat itself
(P(tv>mod) = 0.735, median +26.42 m, CI [−77.8, +139.4]) in report line 286,
tex 446–448 and compact 291–293, since it is derived from the current Q2
bootstrap. The F/P/E/radii block itself is consistent with the current Q2 point
estimates and the Q4 files and needs no change unless Q2's point estimates move.

---

## 8. Remaining issues

### Blockers
**None.**

### Remaining minor
5. **Figure embedding/scaling (PARTIAL).** 5 of 9 figures are in the full paper
   (3 of 9 in the compact); F_beat, F_importance, F_calibration and
   F_call_spectra remain outside the paper, and embedded panels print at ~4 pt.
   F_descriptive itself is embedded everywhere as required.

### Pending external dependency
- The R6 two-voice 256 m censoring sentence (§7) — must be rewritten after Q2's
  corrected inference. This is the only outstanding substantive change for the
  Q1 package.

All other round-1 and round-2 defects are closed.

---

## 9. Files produced in round 2

| File | Content |
|---|---|
| `ex1_work/verify/verification_round2.md` | This report |
| `ex1_work/verify/round2/round2_checks.csv` | 131 independent checks of the new tables (0 FAIL) |
| `ex1_work/verify/round2/spotcheck_r2.csv` | 14 final Appendix A rows vs CSVs (14/14 PASS) |
| `ex1_work/verify/round2/number_scan.txt` | Final report number scan |
| `ex1_work/verify/round2/scripts/round2_checks.py`, `spotcheck_r2.py`, `number_scan_r2.py` | Round-2 check code |
| `ex1_work/verify/round2/tex_final/` | Isolated recompilation of the final sources + logs + text comparisons |
| `ex1_work/verify/round2/render/` | Rendered F_descriptive and PDF pages |
| `ex1_work/verify/round2/wrapper/` | Isolated full-tree run of `run_ex1.py` + log |
