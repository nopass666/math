# Q4 final deliverables — 2026 APMCM Problem C, Problem 4

Award-level Q4 package built from the corrected Q4-B analysis (`q4_work/analysis/`,
Q4-B) and the quantified Q4-C recommendations (`q4_recommendations.md` / `.csv`).
No new analysis was run for this package; every number is taken from the Q4
analysis CSVs, with Q2 v2 / Q3 v2 tables where a recommendation cites them.

## Contents

| Path | Description |
|---|---|
| `Q4_REPORT.md` | Chinese academic report (~9,600 Chinese characters): title, abstract, keywords, sections 1–7, Appendix A (traceability A1–A31), B (reproduction commands), C (file list). Embeds all four Q4 figures and the context-sensitivity table (Table 4a). |
| `tex/main_q4.tex` | English section master file (abstract, contents, bibliography) |
| `tex/06_q4_v2.tex` | English section body: data/index construction, methods, P4.1–P4.6, discussion, limitations, conclusion |
| `tex/main_q4.pdf` | Compiled PDF: 10 pages total, **8 body pages** (body page numbers 1–8; front matter 2 pages) |
| `tex/apmcmthesis.cls`, `tex/apmcmthesis.cfg` | APMCM 2026 class and configuration, copied from the official template |
| `figures/F_index_v2.pdf` | F(d), E(d)=F×P, envelopes, E=0.5 and unreachable 0.6/0.7 E levels |
| `figures/F_radius_v2.pdf` | (a) E=0.5 effectiveness radius with P-only and F/P upper bounds; (b) F=0.5/0.6/0.7 recognition radii |
| `figures/F_scen_v2.pdf` | Recognition radius vs correlation decay, 3 F thresholds × 3 call types |
| `figures/F_scen_e_v2.pdf` | E=0.5 effectiveness radius vs decay (point, P-upper, F/P upper) |
| `q4_context_sensitivity.csv` | Context-stratified E=0.5 sensitivity (after/commuting/searching/all), from Q3 v2 context-specific P at N=8 and the Q2 point F curve |

The Chinese report embeds all four figures. The English section embeds
`F_index_v2.pdf` (Fig. 1) and `F_radius_v2.pdf` (Fig. 2) and cites
`F_scen_v2.pdf` and `F_scen_e_v2.pdf` as supporting Figs. S1 and S2 in P4.4.

## Compile the English section

TeX Live 2026 (`pdflatex` 3.141592653-2.6-1.40.29) was used. The class and
configuration are already in `tex/`; figures are found via
`\graphicspath{{../figures/}}`.

```bash
cd q4_work/q4_final/tex
pdflatex main_q4.tex
pdflatex main_q4.tex
```

`main_q4.pdf` is produced with exit code 0, no undefined references and no
unresolved citations. The largest overfull box is 5.2pt (inside a table cell).
The body uses `\fontsize{10.5}{12.4}` with `\linespread{1.0}` so that the
section fits the requested 7–8 body pages; at the class default 12pt/1.38 the
same text runs much longer.

## Key results in the package

- **Index**: `E(d) = F(d) × P(d)`, an index, not a probability. Primary F is
  equal-weight Fisher-z; Q1-information and entropy are sensitivities.
- **Effectiveness radius (E=0.5)**: flat 39.83 m, mod 91.98 m, tv 128.06 m.
  P-only upper 66.5/125.0/130.5 m; joint F/P upper 73.6/140.1/175.2 m. The joint
  lower envelope never reaches 0.5 (E_low(5 m) = 0.411/0.423/0.472), so the
  lower bound is not identified.
- **Recognition radii (F=0.5/0.6/0.7)**: flat 92.5/70.9/48.9 m, mod
  144.6/121.0/93.6 m, tv 131.8/129.9/127.2 m (all finite).
- **Responders at d\***: N=8, all-or-none upper bound 5.42/5.67/5.94; q=0.3
  1.63/1.70/1.78; independent-bird inversion 1.06/1.14/1.25. q is a scenario.
- **Weight sensitivity (E=0.5)**: equal 39.83/91.98/128.06 m; Q1-information
  47.09/100.39/128.91 m; entropy 18.79/66.50/92.65 m (flat cut 52.8%, tv cut
  27.7%). At F=0.7 the ranking flips under entropy.
- **Context sensitivity (E=0.5)**: flat NC/22.81/82.15 m, mod
  32.03/65.05/134.26 m, tv 52.68/120.95/131.13 m (after/commuting/searching).
  Q3's stage-1 context Wald test is not significant (p=0.187), so
  context="all" remains the primary marginalisation and these are sensitivities.
- **20% decay**: all point E values below 0.5 (E(5 m) = 0.4759/0.4989/0.4894;
  mod margin 0.00107); P-upper radii 36.5/82.1/126.8 m; joint F/P upper
  42.4/127.8/127.9 m. Point-only, not uncertainty-robust.
- **E=0.6/0.7** are supplementary E levels, not recognition thresholds:
  E=0.6 is unreachable for flat (max 0.595); E=0.7 is unreachable for all
  (maxima 0.595/0.624/0.612). A 20% decay equals an F threshold of 0.625, not
  0.7.
- **Recommendations**: 7 experiments + 7 conservation measures, each with a
  numeric basis, applicability conditions and limitations.

## Reproduce the analyses

Environment: Windows 11; Anaconda Python 3.14.6 (numpy 2.4.6, pandas 3.0.3,
scipy 1.18.0, matplotlib 3.11.0). Run from the repository root
`c:\Users\admin\Desktop\亚太杯\math`:

```bash
# Rebuild all Q4 v2 CSVs and the four figures (deterministic; fixed fit seeds;
# no Monte Carlo in this script — the Q3 bootstrap CI is read from CSV)
C:/ProgramData/Anaconda3/python.exe q4_work/analysis/build_q4_v2.py

# Compile the English section (twice)
cd q4_work/q4_final/tex
pdflatex main_q4.tex
pdflatex main_q4.tex
```

Input file names, mtimes and SHA-256 prefixes are recorded in
`q4_work/analysis/q4_input_snapshot.csv`. No tracked file under
`2026APMCM_C_Q1Q3/` is modified.

## Traceability

Appendix A of `Q4_REPORT.md` maps 30 headline numbers/conclusions to source
files and columns (A1–A30). The main mappings:

- Index values and envelopes: `q4_work/analysis/q4_index_v2.csv`
- E=0.5 radii, P-only and F/P upper bounds, lower status:
  `q4_work/analysis/q4_radius_v2.csv`
- F=0.5/0.6/0.7 recognition radii and ranges:
  `q4_work/analysis/q4_recognition_v2.csv`
- Responders at d\*: `q4_work/analysis/q4_responders_v2.csv`
  (`at_d_star=True`)
- F-threshold × decay scenarios: `q4_work/analysis/q4_scen_v2.csv`
- E=0.5 × decay scenarios: `q4_work/analysis/q4_scen_e_v2.csv`
- Weight sensitivity: `q4_work/analysis/q4_sensitivity.csv`
- Recommendations: `q4_work/analysis/q4_recommendations.csv`
- Input hashes: `q4_work/analysis/q4_input_snapshot.csv`
- Context-stratified E=0.5 sensitivity: `q4_work/q4_final/q4_context_sensitivity.csv`

## Caveats carried into both deliverables

- **E is not a probability.** It is the product of a similarity and a
  group-level response probability; E=0.5 is an effectiveness criterion, not a
  success rate.
- **The index is an any-response index.** Using all eight response-combination
  probabilities would require a behaviour-weighting rule (e.g. whether approach
  and vocalisation count equally), which is outside the present definition; the
  combination evidence is used only in the design recommendations.
- **The lower bound is not identified.** The joint lower envelope is below 0.5
  at 5 m for all call types and never crosses; the lower radius is undefined,
  not zero.
- **Weighting matters.** Entropy gives 18.79/66.50/92.65 m at E=0.5 and flips
  the F=0.7 ranking; equal Fisher-z remains primary.
- **tv's steepness is a ridge.** k touches the grid ceiling; tv's transition is
  a region (F=0.5 range 128.1–204.1 m), not a precise point.
- **0/139 control approach is a sample zero**, exact 95% upper bound 2.62%;
  it is not structural impossibility and does not establish a deterrent effect.
- **Behavioural support is 5–200 m.** 4 m and 256 m have no Q3 response
  prediction; F-only recognition radii use the 4–256 m acoustic support.
- **The analysis is observational.** No noise, vessel or sea-state measurement
  enters the data; 20% decay is a stress scenario, and E'=(1−δ)E is slightly
  optimistic relative to rescaling correlations (F falls 21.0–21.6%;
  per-distance 20.1–22.3%).
- **Envelopes are not joint CIs.** F mixes a profile-likelihood range with a
  model-form range; P is a 200-replicate bootstrap interval; the outer envelope
  claims no joint coverage.
- **Responder counts are assumption-driven.** NP is an all-or-none upper bound;
  q is a scenario; the independent-bird inversion is an assumption. Data02's VR
  columns are not individual counts (27/139 call rows have more VR entries than
  Npenguins).
