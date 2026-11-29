# Q1 reproduction report — regenerated vs committed tables

Audit date: 2026-11-29. Sub-agent A, EX1 (2026 APMCM Problem C, Problem 1).

## 1. What was run

An isolated copy of the Q1 code and the 11 official CSVs was made so that nothing
under `2026APMCM_C_Q1Q3/` could be touched:

```text
ex1_work/audit/code_copy/
├── code/                 <- copy of 2026APMCM_C_Q1Q3/code/*.py
├── data/raw/             <- copy of the 11 official CSVs
└── out/tables, out/figures   <- created by the scripts
```

`config.py` and `q1_clf_bench_v2.py` both resolve the project root as
`Path(__file__).resolve().parents[1]`, so the copy is self-contained.

Input identity: SHA256 of `Data01_...csv` in the copy equals the original
(`1328f92601a84d81dbf8e1404fa0eeabc36cdf17a7626d9746aa62794827d02e`).

Interpreter (mandatory): `C:\ProgramData\Anaconda3\python.exe` — Python 3.14.6,
numpy 2.4.6, pandas 3.0.3, scipy 1.18.0, scikit-learn 1.9.0, matplotlib 3.11.0.
The scripts were run from the copied `code/` directory with the copy's `data/raw/`.

| script | exit | wall time | stdout | stderr |
|---|---|---|---|---|
| `q1_features.py` | 0 | 477.1 s | `ex1_work/audit/logs/q1_features.stdout.log` | `...stderr.log` (488,636 B) |
| `q1_clf_bench_v2.py` | 0 | 117.6 s (script reports 111.9 s) | `ex1_work/audit/logs/q1_clf_bench_v2.stdout.log` | empty |
| `q1_clf_extended.py` (extra, see §2) | 0 | 192.9 s | `ex1_work/audit/logs/q1_clf_extended.stdout.log` | empty |

`q1_features.py` prints nothing until the end because stdout is buffered when
redirected. Its stderr contains 1,618 lines / 488 KB of repeated
`sklearn.utils.parallel.delayed` `UserWarning`s caused by `RandomForestClassifier(n_jobs=-1)`
inside the LOOCV loop. This is noise, not a failure, but it makes the log hard to use.

`q1_clf_bench_v2.py` launched 10 worker processes (`[11,11,11,11,11,11,11,11,10,10]`
folds), collected 2,592 fold-level predictions, skipped 0 combinations.

`q1_clf_extended.py` was not required by the task, but `data_derived/q1_clf_extended.csv`
is a committed `q1_*` CSV, so it was run to quantify that file too.

## 2. Headline result

**The committed Q1 results reproduce.** Across the six tables produced by the two
required scripts, every descriptive statistic, every test statistic/p-value/FDR/effect
size, every accuracy, balanced accuracy, confidence bound, `n_correct`, and the
`f1_flat` column are identical (difference exactly 0.0). The committed RF S2
confusion matrix (42/2/0; 6/34/0; 0/0/24) also reproduces exactly.

The only non-timing numeric differences in the whole Q1 set are four cells of
per-class metrics for **LDA on S1** (one leave-one-out fold changes which *wrong*
class it predicts, with accuracy unchanged at 42/108):

| file | key | column | regenerated | committed | diff |
|---|---|---|---|---|---|
| `q1_clf.csv` | lda / S1_continuous | `macro_f1` | 0.3241490478 | 0.3246685147 | -5.195e-04 |
| `q1_clf_bench_v2.csv` | lda / S1_continuous | `macro_f1` | 0.324149 | 0.324669 | -5.200e-04 |
| `q1_clf_bench_v2.csv` | lda / S1_continuous | `f1_mod` | 0.342105 | 0.346667 | -4.562e-03 |
| `q1_clf_bench_v2.csv` | lda / S1_continuous | `f1_tv` | 0.111111 | 0.108108 | +3.003e-03 |
| `q1_clf_extended.csv` | lda / S1_continuous | `macro_f1` | 0.324149 | 0.324669 | -5.200e-04 |

Cause: the committed run used a different scikit-learn patch level than this audit
(header says 1.9.1; this environment has 1.9.0). LDA's discriminant scores for one
sample are effectively tied, and the tie breaks to a different wrong class. No
accuracy, CI, or conclusion changes. All other models (RF, ET, HGB, LOGREG, SVC-RBF,
KNN, GNB) reproduce exactly in all three feature sets.

Timing columns are environment-dependent and do not reproduce: `fit_time_s` differs in
22/24 rows of `q1_clf_bench_v2.csv` (max |Δ| 29.5 s, ET on S3: 109.0 vs 138.5) and
23/24 rows of `q1_clf_extended.csv` (max |Δ| 17.8 s). This is expected for CPU-time
columns but means the committed `fit_time_s` cannot be used as a stable result.

## 3. Per-file comparison

Rows, column sets and keys match for every file. "Numeric cells differing" excludes
`fit_time_s`; exact per-column tables follow the summary.

| file | rows regen/committed | colset same | matched keys | only regen/committed | max abs numeric diff (excl. timing) | numeric cells differing |
|---|---|---|---|---|---|---|
| q1_descriptive.csv | 24 / 24 | yes | 24 | 0 / 0 | 0.000e+00 | 0 |
| q1_tests.csv | 32 / 32 | yes | 32 | 0 / 0 | 0.000e+00 | 0 |
| q1_clf.csv | 6 / 6 | yes | 6 | 0 / 0 | 5.195e-04 | 1 |
| q1_clf_2class.csv | 2 / 2 | yes | 2 | 0 / 0 | 0.000e+00 | 0 |
| q1_key_measures.csv | 8 / 8 | yes | 8 | 0 / 0 | 0.000e+00 | 0 |
| q1_clf_bench_v2.csv | 24 / 24 | yes | 24 | 0 / 0 | 4.562e-03 | 3 |
| q1_clf_extended.csv | 24 / 24 | yes | 24 | 0 / 0 | 5.200e-04 | 1 |

Independent re-implementation cross-check (not using the Q1 code at all;
`ex1_work/audit/scripts/indep_q1.py`): descriptive medians/IQRs/means/SDs recomputed
from `Data01` match `q1_descriptive.csv` to 5.6e-17; Kruskal-Wallis, Mann-Whitney,
BH-FDR and Cliff's delta match `q1_tests.csv` to <= 1.1e-06 (6-significant-digit
rounding in the committed file). So the committed statistics are also correct
against a second implementation, not merely reproducible from the same code.

## 4. Per-file detail

## q1_descriptive.csv

- rows: regenerated 24 / committed 24
- columns identical: True
- matched keys: 24; only regenerated: none; only committed: none

| column | kind | compared | max abs diff | cells differing |
|---|---|---|---|---|
| call_type | string | 24 | - | 0 |
| measure | string | 24 | - | 0 |
| n | numeric | 24 | 0 | 0 |
| n_missing | numeric | 24 | 0 | 0 |
| median | numeric | 21 | 0 | 0 |
| q1 | numeric | 21 | 0 | 0 |
| q3 | numeric | 21 | 0 | 0 |
| mean | numeric | 21 | 0 | 0 |
| sd | numeric | 21 | 0 | 0 |

## q1_tests.csv

- rows: regenerated 32 / committed 32
- columns identical: True
- matched keys: 32; only regenerated: none; only committed: none

| column | kind | compared | max abs diff | cells differing |
|---|---|---|---|---|
| measure | string | 32 | - | 0 |
| test | string | 32 | - | 0 |
| group_a | string | 32 | - | 0 |
| group_b | string | 32 | - | 0 |
| statistic | numeric | 25 | 0 | 0 |
| p_raw | numeric | 25 | 0 | 0 |
| p_fdr | numeric | 25 | 0 | 0 |
| effect_size | numeric | 19 | 0 | 0 |
| effect_name | string | 32 | - | 0 |

## q1_clf.csv

- rows: regenerated 6 / committed 6
- columns identical: True
- matched keys: 6; only regenerated: none; only committed: none

| column | kind | compared | max abs diff | cells differing |
|---|---|---|---|---|
| model | string | 6 | - | 0 |
| feature_set | string | 6 | - | 0 |
| accuracy | numeric | 6 | 0 | 0 |
| ci_low | numeric | 6 | 0 | 0 |
| ci_high | numeric | 6 | 0 | 0 |
| n_correct | numeric | 6 | 0 | 0 |
| n_total | numeric | 6 | 0 | 0 |
| macro_f1 | numeric | 6 | 5.195e-04 | 1 |

## q1_clf_2class.csv

- rows: regenerated 2 / committed 2
- columns identical: True
- matched keys: 2; only regenerated: none; only committed: none

| column | kind | compared | max abs diff | cells differing |
|---|---|---|---|---|
| model | string | 2 | - | 0 |
| accuracy | numeric | 2 | 0 | 0 |
| ci_low | numeric | 2 | 0 | 0 |
| ci_high | numeric | 2 | 0 | 0 |
| n_correct | numeric | 2 | 0 | 0 |
| n_total | numeric | 2 | 0 | 0 |

## q1_key_measures.csv

- rows: regenerated 8 / committed 8
- columns identical: True
- matched keys: 8; only regenerated: none; only committed: none

| column | kind | compared | max abs diff | cells differing |
|---|---|---|---|---|
| measure | string | 8 | - | 0 |
| kw_p_fdr | numeric | 6 | 0 | 0 |
| rf_importance_rank | numeric | 8 | 0 | 0 |
| kept | numeric | 8 | 0 | 0 |

## q1_clf_bench_v2.csv

- rows: regenerated 24 / committed 24
- columns identical: True
- matched keys: 24; only regenerated: none; only committed: none

| column | kind | compared | max abs diff | cells differing |
|---|---|---|---|---|
| model | string | 24 | - | 0 |
| feature_set | string | 24 | - | 0 |
| accuracy | numeric | 24 | 0 | 0 |
| macro_f1 | numeric | 24 | 5.200e-04 | 1 |
| balanced_accuracy | numeric | 24 | 0 | 0 |
| f1_flat | numeric | 24 | 0 | 0 |
| f1_mod | numeric | 24 | 4.562e-03 | 1 |
| f1_tv | numeric | 24 | 3.003e-03 | 1 |
| ci_low | numeric | 24 | 0 | 0 |
| ci_high | numeric | 24 | 0 | 0 |
| fit_time_s | numeric (timing) | 24 | 2.952e+01 | 22 |

## q1_clf_extended.csv

- rows: regenerated 24 / committed 24
- columns identical: True
- matched keys: 24; only regenerated: none; only committed: none

| column | kind | compared | max abs diff | cells differing |
|---|---|---|---|---|
| model | string | 24 | - | 0 |
| feature_set | string | 24 | - | 0 |
| accuracy | numeric | 24 | 0 | 0 |
| macro_f1 | numeric | 24 | 5.200e-04 | 1 |
| balanced_accuracy | numeric | 24 | 0 | 0 |
| ci_low | numeric | 24 | 0 | 0 |
| ci_high | numeric | 24 | 0 | 0 |
| fit_time_s | numeric (timing) | 24 | 1.780e+01 | 23 |

## 5. Notes / markdown files

| file | result |
|---|---|
| `q1_notes.md` | byte-identical after normalising CRLF (reproduced exactly) |
| `q1_clf_bench_v2_notes.md` | identical except `1.4 CPU-s` -> `1.1 CPU-s` on 2 lines (timing) |
| `q1_clf_extended_notes.md` | identical accuracy statements; differs in `fit_time` (208.47 -> 217.70 s), ET cost (114 -> 122 CPU-s, 26% -> 25%), and LOGREG iteration-cap count (73 -> 83 of 108 on S1) |

All conclusions in the notes (best models, per-set ranking, recommendation
`logreg + S2`, 8/8 improvement, S3 ~= S2) reproduce unchanged.

## 6. Figures

The scripts regenerated `F2.pdf`, `F3.pdf` and `F3_bench_v2.pdf`. PDF byte sizes
differ (F2 114,848 vs 75,793 B; F3 67,890 vs 24,412 B; F3_bench_v2 68,255 vs
22,669 B) because of font embedding/compression differences between matplotlib
versions, not content. Each pair was rendered to PNG at 80 dpi and compared:

- `F2`: same 4x2 violin panels, same medians, same jitter positions, same axis limits.
- `F3` (v1): same bars and the same S2-RF confusion matrix 42/2/0; 6/34/0; 0/0/24.
- `F3_bench_v2`: same 8 models x 3 feature sets bars and error bars.

Mean absolute grey-level difference over the overlapping render: 5.59 (F2) and
2.60 (F3_bench_v2), concentrated on text anti-aliasing and a 1-pixel bounding-box
offset. Figure content reproduces.

## 7. Provenance / reproducibility caveats

1. **The scripts do not write `data_derived/`.** Both write `out/tables/` and
   `out/figures/` relative to the project root. The committed `data_derived/q1_*.csv`
   files are therefore copies of an earlier run, with no recorded command, version or
   checksum tying them to a script execution. A one-command pipeline from raw data to
   the committed deliverables does not exist.
2. **Environment claims are inconsistent and unverified.** `q1_clf_bench_v2.py`
   header says Python 3.13 / numpy 2.5.5 / pandas 2.3.3 / scipy 1.18.1 /
   scikit-learn 1.9.1 / matplotlib 3.11.2; `README.md` §9 says Python 3.13 /
   numpy 2.5.5 / pandas 3.1.1 / scipy 1.18.1 / scikit-learn 1.9.1 /
   matplotlib 3.11.2 / lifelines 0.30.3; this audit ran 3.14.6 / 2.4.6 / 3.0.3 /
   1.18.0 / 1.9.0 / 3.11.0. Three different sets; the committed one cannot be
   re-created from the repo (no lockfile/requirements).
3. **`manifest.csv` integrity check fails on the checked-out repo.** Sizes/hashes
   were computed on CRLF files, but `.gitattributes` sets `*.csv text eol=lf`.
   Example: `q1_descriptive.csv` manifest 1,654 B / `7FE5CE63BCD4`; actual file
   1,629 B / `780DA2263823`. Every manifest SHA256 is therefore stale.
4. **Timing columns are not reproducible** (see §2); do not quote `fit_time_s` as a
   result.
5. **`q1_refs_abstracts.csv` / `q1_refs_meta.csv`** are literature metadata, not
   outputs of either analysis script: `q1_refs_meta.csv` is 83 x 6
   (`n, doi, first_author, year, title, journal`), `q1_refs_abstracts.csv` is 83 x 7
   (same + `abstract`). They come from the reference-gathering pipeline
   (`ex1_work/scripts/build_refs_csv.py`), not from `2026APMCM_C_Q1Q3/code/`, so there
   is no regeneration path inside the Q1 package. They are excluded from the numeric
   comparison for that reason; their row counts and column sets were verified only.
6. `q1_clf_extended.csv` is a committed third benchmark (unscaled models) that is not
   cited in `03_q1.tex` or listed in either README's Q1 deliverables. It reproduces,
   but it is an ungoverned artifact whose LOGREG numbers depend on iteration-cap
   behaviour (73 vs 83 capped folds) and should not be mixed with the v2 table.

## 8. Verdict

The committed Q1 numerical results **do reproduce** from the raw data under the
specified interpreter, to within one LDA-S1 tie-break in per-class F1 (<= 4.6e-3)
and non-reproducible CPU timings. Every number used in `03_q1.tex` (medians/IQRs,
KW/MWU p-values, Cliff's delta, accuracies, macro-F1, per-class F1 ranges, binary
accuracy) is reproducible except the single claim "tv F1 0.98-1.00 on S2", which is
not a reproduction failure but a mis-reading of the committed table (LDA gives
0.9231; see `q1_audit.md`).
