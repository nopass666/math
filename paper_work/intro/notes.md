# Introduction (Section 1): citation map and writing notes

Deliverables in this directory:

| File | Role | Length |
| --- | --- | --- |
| `01_intro.tex` | English Section 1 source, to be `\input` into the full paper | 987 words (detex) |
| `tex/main_intro.tex` | Standalone APMCM-class driver; includes `../01_intro.tex` | 2 pages |
| `tex/main_intro.pdf` | Compiled output, `pdflatex` twice, exit 0 | 2 pages |
| `01_intro.md` | Chinese team-report version | 1,582 CJK characters |
| `notes.md` | This file | -- |

The standalone driver copies `apmcmthesis.cls` and `apmcmthesis.cfg` from
`q2_work/q2_final/tex/`. It overrides the class geometry (`24 mm` top/bottom,
`28 mm` left/right) and sets 10 pt body so that the 979-word section plus 11
references fit two pages. The full paper can include `01_intro.tex` under the
standard class layout without these overrides.

## 1. Citation map

Every empirical claim is tied to a source below. Locators refer to the
`refs_digest.md` page/section numbers.

| Claim in the Introduction | Citation key | Locator / basis |
| --- | --- | --- |
| African penguin is Critically Endangered | `iucn2024` | IUCN Red List (already in `09_refs.tex`) |
| Decline of about 8% per year; extinction in the wild by 2035 | problem statement only | `ex1_work/pdf/problem.pdf`, p.1. These numbers are **not** in any cited paper; the text attributes them to "the problem statement". Do not attach a literature citation. |
| Vision limited at sea by swell, waves and light; calls likely the main channel | `thiebault2026` | meta paper Introduction, p.2-3: "visual range at the sea surface is limited by swell and waves" |
| Contact calls maintain cohesion and allow reunion | `kondo2009`, `marler2004` | abstract-level only; general contact-call function, not African-penguin-specific |
| Three types (flat / modulated / two-voice) and their acoustic definitions | `mcinnes2020`, `thiebault2026` | McInnes abstract (labels from penguin-borne video); Thiebault p.3-4 (physical definitions) |
| 108 calls; 139 paired playback experiments; 4-256 m degradation | `thiebault2026` | Results p.7-8; Methods p.4-7; also Data01/Data02/Data03-11 |
| Broader vocal repertoire and contact/agonistic classes | `favaro2014` | colony repertoire, 6 call types, PCA+DFA 90.5% |
| Source and filter parameters carry individual cues | `favaro2015` | 31 parameters, PIC screening, stepwise LOOCV DFA |
| Two-voice mechanism: two independent voices, beat pattern, degradation resistance | `aubin2000` | abstract only. Study species are Emperor and King penguins, **not** African penguin; the text says "the avian syrinx" and "has been proposed", not that African penguins use it for identity. |
| Comparable classification workflows for seabird repertoires | `osiecka2023`, `thiebault2019` | Osiecka PCA+DFA+1000 permutations; Thiebault 2019 random forest (abstract-level) |
| No 256 m correlation reaches 0.5; decay steepness weakly constrained; two-voice range not identified | Q2 internal audit (`q2_work/audit2/q2_audit_v2.md`), qualitative | No separate literature citation: this is a statement about the available observations. The old ">=256 m right-censored" reading was withdrawn in Q2 v2. The text says published curve descriptions "can invite" this reading, without attributing the claim to a named paper. |
| 5-200 m behavioural support; 278 trials; three acoustic representations | `thiebault2026`, `zenodo` | Data02 distance range 5-200 m; Data03-11 seven distances |
| Structural-code result; two-question key matches best classifier | Q1 report, qualitative | `ex1_work/q1_final/EX1_REPORT.md`, Sections 4.4 and 5; no point estimates quoted beyond "almost all attainable accuracy" |
| Uncertainty split into sampling / model-form / identifiability | Q2 report, qualitative | `q2_work/q2_final/Q2_REPORT.md`, Sections 3.3-3.4 and 7 |
| Paired response-combination framework; sample zero for approach | Q3 report, qualitative | `q3_work/q3_final/Q3_REPORT.md`, Sections 4.4-4.6 and 7 |
| E = F*P index; threshold and correlation-loss scenarios | Q4 plan | `q4_work/Q4_PLAN.md`, Sections 0 and 2 |

## 2. Deliberately qualitative

The following are intentionally **not** quantified in the Introduction:

- All Q2 point estimates (effective distances, confidence intervals, k-profile
  bounds). Q2 is being revised; the text only states the inferential structure
  and the non-identifiability of the published two-voice range reading.
- All Q4 point estimates (radii, expected responders, scenario percentages).
  Q4 is still a plan; only the index form and the scenario design are stated.
- Q3 response rates and odds ratios. The text mentions only the stable design
  facts (139 pairs, 278 trials) and the qualitative sample zero (no control
  trial elicited approach).
- Q1 accuracy values. The text says "almost all of the attainable accuracy"
  rather than quoting 94.4%/90.7%; these are stable in the Q1 report but are
  not needed in the Introduction.
- The 8%/2035 figures are attributed to the problem statement, because no
  cited paper contains them.

## 3. Keys not in `09_refs.tex`

The following keys are used in `01_intro.tex` and are **not** present in
`2026APMCM_C_Q1Q3/paper_sections/09_refs.tex`; they are defined in
`tex/main_intro.tex` with the exact data from `refs.csv`:

- `mcinnes2020` -- Ibis 162(3):1047-1059, 2020, doi:10.1111/ibi.12806
- `aubin2000` -- Proc. R. Soc. Lond. B 267(1448):1081-1087, 2000, doi:10.1098/rspb.2000.1112
- `kondo2009` -- Japanese Psychological Research 51(3):197-208, 2009, doi:10.1111/j.1468-5884.2009.00399.x
- `marler2004` -- Annals of the New York Academy of Sciences 1016(1):31-44, 2004, doi:10.1196/annals.1298.034
- `osiecka2023` -- Scientific Reports 13:8623, 2023, doi:10.1038/s41598-023-35857-3
- `zenodo` -- Zenodo data set, doi:10.5281/zenodo.21376649

`thiebault2026` is in `09_refs.tex`, but its entry there lacks the required
version/review status. The Introduction uses: "Open Research Europe 6:343,
2026. Version 1; peer review awaiting." Do not shorten this to a
peer-reviewed citation.

## 4. Discrepancies found in `09_refs.tex` (not fixed here, flagged for the team)

These do not affect the Introduction's bibliography, which follows `refs.csv`,
but they should be corrected before the final paper is assembled:

1. `favaro2014`: `09_refs.tex` lists "Favaro L., Gamba M., Gili C., et al.";
   `refs.csv` lists Favaro L., Ozella L., Pessani D. Use the `refs.csv` authors.
2. `favaro2015`: `09_refs.tex` lists "Favaro L., Briefer E. F., Gamba M.,
   et al."; `refs.csv` lists Favaro L., Gamba M., Alfieri C., Pessani D.,
   McElligott A. G. Use the `refs.csv` authors.
3. `pichegru2013`: `09_refs.tex` gives a different paper (Marine Ecology
   Progress Series 493:231-243, "Foraging behaviour of African penguins in
   relation to prey availability"), while `refs.csv` gives Endangered Species
   Research 19(3):255-264, "Sex-specific foraging behaviour and a field sexing
   technique for Endangered African penguins". This is a title/journal mismatch
   and must be resolved. Pichegru is not cited in this Introduction.
4. `thiebault2019`: `09_refs.tex` gives 50(8):e02032; `refs.csv` gives
   50(5):e02032. The Introduction follows `refs.csv` (50(5)); verify against
   the publisher record.
5. `thiebault2026`: add "Version 1; peer review awaiting" to the
   `09_refs.tex` entry.

## 5. Wording safeguards

- The three types are never called "species-specific", "dialects" or
  "agonistic calls". The text says the labels are defined by physical acoustic
  properties, and treats contact/agonistic in Favaro 2014 as the colony
  repertoire context, not as the function of the sea-surface types.
- Aubin 2000 is used only for the mechanism hypothesis ("has been proposed"),
  not as evidence that African penguin two-voice calls encode identity.
- The two-voice range statement is phrased as "published descriptions ... can
  invite a reading ... that the observations do not identify", not as a claim
  that a named paper is wrong.
- No causal claim links noise to population decline. The conservation framing
  is left to Section 6 and the final discussion, consistent with Q4.
