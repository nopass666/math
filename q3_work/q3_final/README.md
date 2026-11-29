# Q3 final deliverables — 2026 APMCM Problem C, Problem 3

Award-level Q3 package built from the verified analyses in `q3_work/analysis/`
(Q3-B, Q3-C) and `q3_work/fix/` (Q3-F). No new analysis was run for this
package; every number is taken from those CSVs.

## Contents

| Path | Description |
|---|---|
| `Q3_REPORT.md` | Chinese academic report (~10,300 Chinese characters), sections 1–7 plus Appendix A (traceability), B (reproduction), C (file list) |
| `tex/main_q3.tex` | English section master file (abstract, contents, bibliography) |
| `tex/05_q3_v2.tex` | English section body: P3.1–P3.6, track clustering, VR, discussion, limitations, conclusion |
| `tex/main_q3.pdf` | Compiled PDF (10 pages total; 8 pages of body text from page 1 to page 8 of the body numbering) |
| `tex/apmcmthesis.cls`, `tex/apmcmthesis.cfg` | APMCM 2026 class and configuration, copied from the official template |
| `figures/F6_v2.pdf` | Response rate by context, call vs control, Wilson CI |
| `figures/F7_v2.pdf` | Heads-up latency among responders by distance (no censoring time imputed) |
| `figures/F_combo_model.pdf` | Observed profiles, Firth prediction, call-vs-control and within-call RRR forests |
| `figures/F_intensity.pdf` | VocalNcalls, NB2 IRRs, duration distributions and Gamma multipliers |
| `figures/F_cluster_sensitivity.pdf` | expID vs track bootstrap, pooled OR, design effects |
| `figures/F_vr.pdf` | VR1 3×3, matching rates vs chance, permutation null |

The Chinese report embeds all six figures. The English section embeds
`F_combo_model.pdf` (Fig. 1) and cites `F6_v2.pdf` (S1), `F_intensity.pdf`
(S2), `F7_v2.pdf` (S3), `F_cluster_sensitivity.pdf` (S4) and `F_vr.pdf`
(S5) as supporting figures; the complete numeric tables are in the CSVs
listed in Appendix A of the Chinese report.

Latency-table reconciliation: `q3_pred_v2.csv` carries `latency_median`
(200-replicate bootstrap median, used as the main column of the AFT table)
and `median_fullfit` (full-sample MLE). The superseded 2.36 at
two-voice/50 m is the old lifelines value 2.3559; the v2 values are 2.3498
(bootstrap; shown as 2.35) and 2.3789 (full fit; shown as 2.38).

## Compile the English section

TeX Live 2026 (`pdflatex` 3.141592653-2.6-1.40.29) was used. The class and
configuration are already in `tex/`; the figures are found via
`\graphicspath{{../figures/}}`.

```bash
cd q3_work/q3_final/tex
pdflatex main_q3.tex
pdflatex main_q3.tex
```

`main_q3.pdf` is produced with exit code 0 and no unresolved references.
The section deliberately uses `\linespread{1.05}` (set in `main_q3.tex`)
so that the body fits the requested 7–8 pages; with the class default
1.38 the same text runs to about 13 body pages.

## Reproduce the analyses

Environment: Windows 11; Anaconda Python 3.14.6 (numpy 2.4.6,
pandas 3.0.3, scipy 1.18.0, statsmodels 0.14.6, matplotlib 3.11.0).
**lifelines is not required**; the Weibull AFT is implemented directly
with `scipy.optimize`. The main pipeline uses fixed seed 20261126; the
track/VR seeds are documented in `q3_work/analysis/notes_q3c.md`.

Run from the repository root `c:\Users\admin\Desktop\亚太杯\math`:

```bash
# 1) Corrected pipeline: q3_rate_v2, q3_logit_v2, q3_presp_v2,
#    q3_latency_v2, q3_pred_v2, q3_combo_v2, q3_fix_sensitivity, F6_v2, F7_v2
C:/ProgramData/Anaconda3/python.exe q3_work/fix/run_all.py

# 2) Combination, intensity and zero-clip analyses:
#    q3_combo_*, q3_hurdle_*, q3_joint_binary, q3_conditional_logit,
#    q3_distance_matching, q3_combo_model_matched, q3_intensity_*,
#    q3_latency_clip_sensitivity, F_combo_model, F_intensity
C:/ProgramData/Anaconda3/python.exe q3_work/analysis/scripts/run_all.py
C:/ProgramData/Anaconda3/python.exe q3_work/analysis/scripts/q3_latency_clip.py

# 3) Track clustering and VR: q3_cluster_sensitivity, q3_vr*,
#    F_cluster_sensitivity, F_vr
C:/ProgramData/Anaconda3/python.exe q3_work/analysis/scripts/q3_cluster_bootstrap.py
C:/ProgramData/Anaconda3/python.exe q3_work/analysis/scripts/q3_vr_analysis.py
```

Expected runtime is about 35 s for step 1 and a few minutes in total.
`q3_work/fix/run_all_log.txt` is the complete log of the delivered run
(exit 0). The raw data are
`2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv`
(278 × 40). No tracked file under `2026APMCM_C_Q1Q3/` is modified by any
of these commands.

## Traceability

Appendix A of `Q3_REPORT.md` maps each headline number to its source CSV
and column/filter (35 rows: A1–A35). The main mappings:

- Response rates and McNemar: `q3_work/fix/q3_rate_v2.csv`
- Pooled and call-type logits: `q3_work/fix/q3_logit_v2.csv`
- Response-probability grid: `q3_work/fix/q3_presp_v2.csv`
- Combination counts, exact McNemar, BH: `q3_work/fix/q3_combo_v2.csv`
- Firth multinomial RRRs and tests: `q3_work/analysis/q3_combo_model.csv`,
  `q3_combo_tests.csv`, `q3_combo_model_matched.csv`
- Hurdle and joint binary: `q3_work/analysis/q3_hurdle*.csv`,
  `q3_joint_binary*.csv`
- Conditional logit and distance strata:
  `q3_work/analysis/q3_conditional_logit.csv`,
  `q3_distance_matching.csv`
- Intensity models: `q3_work/analysis/q3_intensity*.csv`
- Corrected latency and AFT: `q3_work/fix/q3_latency_v2.csv`,
  `q3_pred_v2.csv`; zero-clip sensitivity in
  `q3_latency_clip_sensitivity.csv` and `q3_fix_sensitivity.csv`
- Track clustering: `q3_work/analysis/q3_cluster_sensitivity.csv`
- VR: `q3_work/analysis/q3_vr.csv`, `q3_vr_contingency.csv`

## Caveats carried into both deliverables

- Firth RRRs for the five profiles with 0/139 control observations are
  penalised, not identified. These are sample zeros, not logical
  impossibilities: the exact 95% upper bound for a 0/139 proportion is
  2.62%, so finite RRRs are compatible with the data (C110 is heads-up +
  vocal and has no approach component). Exact McNemar is the valid
  marginal test.
- The vocal-plus-approach CallType signal (C011, n = 5) is exploratory;
  it is not robust to distance matching.
- VR matching is a weak, non-robust nominal excess; no same-type-reply
  claim is made.
- The latency model is conditional on responding, not a population
  survival model; the distance gradient is sensitive to zero-latency
  handling.
- The approach-duration type effect is confounded with the 60 s ceiling.
- Call/control distances differ in 90/139 pairs; matched and conditional
  analyses are reported alongside the as-recorded tests.
- Data02 (278 playback rows) and Data01 (108 calls) are different
  samples with no row-level link.
