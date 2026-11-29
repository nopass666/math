# 2026 APMCM Problem C — Full Paper Package

Assembled from the four award-level sections plus the introduction, data and
reference material. Every scientific number is taken from the section sources;
only prose, float selection and layout were changed to meet the page limit.

## Build

```bash
cd paper_work/full
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

- Engine: pdfLaTeX (TeX Live 2026), official `apmcmthesis.cls` / `.cfg`.
- Body font: 11 pt / 13.2 pt leading, per the APMCM specification.
- Running header on every page: `Team # apmcm263XXXXX  Page N of 28`.
- Figures: `figures/` contains the final styled vector PDFs copied from
  `paper_figures/` (DejaVu Sans, fonttype 42).
- Exit code 0 on both passes; 0 undefined references/citations; 0 overfull
  boxes; 0 CJK characters in the PDF.

## Page allocation

| Part | PDF pages | Count |
| --- | --- | --- |
| Summary sheet / abstract | 1 | 1 |
| Contents | 2 | 1 |
| Body: Introduction through References | 3–26 | 24 |
| Appendix A: Supporting acoustic table | 26–27 | — |
| Appendix B: Experimental and conservation tables | 26–28 | — |
| Appendix C: Software and source-code inventory | 27–28 | — |
| **Total** | | **28** |

Body = 24 pages (limit 25); appendix = 3 pages including the partial start on
page 26; total = 28. Section starts: Introduction p3, Data p5, Q1 p6, Q2 p10,
Q3 p15, Q4 p20, Conclusions p24, Limitations p25, References p26, Appendix
p26.

## Section sources and edits

- `sections/01_intro.tex` — from `paper_work/intro/01_intro.tex`; background
  motivation condensed, contribution list converted to one compact paragraph.
  The final research-workflow figure (`fig0_flowchart.pdf`) is Fig. 1 at the
  end of the Introduction, width 0.9\textwidth, with the supplied caption.
- `sections/02_data.tex` — from `2026APMCM_C_Q1Q3/paper_sections/02_data.tex`;
  substance unchanged, labels aligned to the assembled sections.
- `sections/03_q1.tex` — condensed from `03_q1_compact.tex`. The descriptive
  table moved to Appendix A; the secondary $F_{\mathrm{peak}}$ figure and the
  per-section limitations/conclusions blocks were removed. Kept the
  classifier/two-question-key table, DFA biplot and crosswalk figure.
- `sections/04_q2.tex` — condensed from `04_q2_v2.tex`; uncertainty and
  behavioural-identifiability prose compressed, behavioural table removed
  (values in text), fidelity figure, distance figure and four-way distance
  table kept.
- `sections/05_q3.tex` — condensed from `05_q3_v2.tex`; response-rate table
  removed (values in text), latency table and supporting S1–S5 figures removed,
  per-section limitations compressed. Combination figure and profile table kept.
- `sections/06_q4.tex` — condensed from `06_q4_v2.tex`; P4.5/P4.6 prose merged,
  recommendation tables moved to Appendix B, redundant index/weights/radii/
  responder tables dropped (values in text and Figs. 7–8).
- `sections/07_conclusion.tex` — new: four-step chain, five findings,
  implications.
- `sections/08_limitations.tex` — new: data scope, version-1 preprint, sampling
  zeros, two-voice $k$ ridge, 5–200 m group-level support, model/weighting
  dependence, scope of inference.
- `sections/09_refs.tex` — unified bibliography following
  `ex1_work/research/refs.csv`. Corrections: `pichegru2013` now Endangered
  Species Research 19(3):255–264; `favaro2014` Favaro/Ozella/Pessani;
  `favaro2015` Favaro/Gamba/Alfieri/Pessani/McElligott; `thiebault2019`
  50(5):e02032; `thiebault2026` "Version 1; peer review awaiting". Journal DOIs
  omitted for the reference budget; preprint and Zenodo DOIs retained.
- `sections/10_appendix.tex` — new. Appendix A: descriptive acoustic table;
  Appendix B: EXP1–EXP7 and CON1–CON7 recommendation tables; Appendix C:
  software, script inventory and data citation.

## Figure mapping

| Paper figure | File | Original |
| --- | --- | --- |
| Fig. 1 workflow | `figures/fig0_flowchart.pdf` | `paper_work/style/fig0_flowchart.pdf` |
| Fig. 2 DFA biplot | `figures/q1_dfa.pdf` | `paper_figures/Q1/F_dfa_biplot.pdf` |
| Fig. 3 crosswalk | `figures/q1_crosswalk.pdf` | `paper_figures/Q1/F_crosswalk.pdf` |
| Fig. 4 fidelity | `figures/q2_f5.pdf` | `paper_figures/Q2/F5_v2.pdf` |
| Fig. 5 effective distances | `figures/q2_f6.pdf` | `paper_figures/Q2/F6_v2.pdf` |
| Fig. 6 response profiles | `figures/q3_combo.pdf` | `paper_figures/Q3/F_combo_model.pdf` |
| Fig. 7 effectiveness index | `figures/q4_index.pdf` | `paper_figures/Q4/F_index_v2.pdf` |
| Fig. 8 radii | `figures/q4_radius.pdf` | `paper_figures/Q4/F_radius_v2.pdf` |

No old teammate figures (F2/F3/F6/F7/F8) and no `F9_soundscape` are used; the
old 129/98 m soundscape claim does not appear.

## Verification

- `main.log`: 0 undefined references, 0 undefined citations, 0 overfull
  `\hbox` warnings, 0 rerun requests.
- All 8 figures and 9 tables (body + appendix) are referenced from the text.
- 13 citation keys used, 13 `\bibitem` entries, none missing or uncited.
- All key table numeric rows match the section sources; no value was
  recomputed or altered.
- `apmcm263XXXXX` appears in the running header and summary sheet; the body
  contains no other placeholder text.
