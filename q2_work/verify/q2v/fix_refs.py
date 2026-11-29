"""Update stale post-fix line references in verification_v2.md."""
from pathlib import Path

p = Path(r"c:\Users\admin\Desktop\亚太杯\math\q2_work\verify\verification_v2.md")
s = p.read_text(encoding="utf-8")

reps = [
    ("* Vocal: 27/27 shipped rows `presentation_status = withdrawn_vocal_control_anchor`;",
     "* Vocal: 27/27 shipped rows `presentation_status = withdrawn`;"),
    ("| M3 | 90/139 distance mismatches undocumented | Documented in §7 and claim checks | **PASS** | notes 172, 195; `q2_data02_claim_checks.csv` |",
     "| M3 | 90/139 distance mismatches undocumented | Documented in §7 and claim checks | **PASS** | notes 192, 215; `q2_data02_claim_checks.csv` |"),
    ("| M6 | Complete-case sensitivity is a no-op | Reported as \"not a distinct sensitivity\", max |Δ|=0 | **PASS** | `q2_claim_checks.csv:2`; notes 194 |",
     "| M6 | Complete-case sensitivity is a no-op | Reported as \"not a distinct sensitivity\", max |Δ|=0 | **PASS** | `q2_claim_checks.csv:2`; notes 214 |"),
    ("`q2_acoustic_v2.py:199-260`, `:266-318`; notes 35",
     "`q2_acoustic_v2.py:200-260`, `:267-318`; notes 35"),
    ("| M10 | Fidelity slope forced equal across call types | Explicitly stated as a modelling assumption; Q3 call-type nulls cited | **PASS** | notes 209 |",
     "| M10 | Fidelity slope forced equal across call types | Explicitly stated as a modelling assumption; Q3 call-type nulls cited | **PASS** | notes 230 |"),
    ("`q2_model_notes_v2.md:16` \"The old '≥256 m right-censored' interval is withdrawn.\"; `:201` \"so the old '≥256 m right-censored' claim is withdrawn.\"; `q2_write_notes_v2.py:133,717`.",
     "`q2_model_notes_v2.md:16` \"The old '≥256 m right-censored' interval is withdrawn.\"; `:221` \"so the old '≥256 m right-censored' claim is withdrawn.\"; `q2_write_notes_v2.py:134,799`."),
    ("CSV: 27/27 vocal shipped rows `withdrawn_vocal_control_anchor`; 27/27 vocal call-indicator rows `not_estimable_within_call_model`. Post-fix: 27/27 withdrawn vocal rows now carry `presentation_status=withdrawn`; resolved.",
     "CSV (post-fix): 27/27 vocal shipped rows `presentation_status=withdrawn`; 27/27 vocal call-indicator rows `not_estimable_within_call_model`."),
    ("Notes `:19` \"No behavior-linked distance is a primary result.\"; `:138` \"model-dependent projections ... not measured behavioral ranges\"; `:197` \"joint distances are projections, not measured behavioral ranges\".",
     "Notes `:19` \"No behavior-linked distance is a primary result.\"; `:138` \"model-dependent projections ... not measured behavioral ranges\"; `:217` \"joint distances are projections, not measured behavioral ranges\"."),
    ("Notes `:168` \"Q3 also finds no call-type differences among calls (mod vs flat OR 1.17, p=0.73; tv vs flat OR 1.52, p=0.33)\"; `:209` \"The call-type ordering ... is therefore a modelling assumption ..., not a tested call-type effect.\"",
     "Notes `:188` \"Q3 also finds no call-type differences among calls (mod vs flat OR 1.17, p=0.73; tv vs flat OR 1.52, p=0.33)\"; `:230` \"The call-type ordering ... is therefore a modelling assumption ..., not a tested call-type effect.\""),
    ("Notes `:193` \"16 distinct models, not 17\"; `:194` \"It is not a distinct sensitivity.\"; `q2_claim_checks.csv:2` complete-case status \"not a distinct sensitivity\"; `:3` \"17 rows = 16 distinct models (logistic3_anchor = logistic3_upper1)\". Independently verified.",
     "Notes `:213` \"16 distinct models, not 17\"; `:214` \"It is not a distinct sensitivity.\"; `q2_claim_checks.csv:2` complete-case status \"not a distinct sensitivity\"; `:3` status \"16 distinct models; self-contained claim (no upstream CSV dependency)\", value \"...minus the duplicate logistic3_anchor = logistic3_upper1 (same curve family and identical AICc)...\". Independently verified: 17 named rows, 16 distinct fitted families."),
    ("(`q2_behavior_v2.py:823-828`), so not silent.",
     "(`q2_behavior_v2.py:834-839`), so not silent."),
    ("| **BL3** | Distances conflict with Q3 direct model | Reconciliation table added; Q3 ORs/p-values quoted; Q2 distances labelled projections/model-dependent; vocal withdrawn/not estimable | **PASS** | notes 155-168, 201, 209; `q2_behavior_link_reconciliation.csv` |",
     "| **BL3** | Distances conflict with Q3 direct model | Reconciliation table added; Q3 ORs/p-values quoted; Q2 distances labelled projections/model-dependent; vocal withdrawn/not estimable | **PASS** | notes 155-171, 188, 221, 230; `q2_behavior_link_reconciliation.csv` |"),
    ("| M4 | Status labels conflate failure modes | Distinct `below_acoustic_floor`, `above_acoustic_ceiling`, `distance_below_5m`, `distance_above_200m`, `not_estimable_nonpositive...` | **PASS** | `q2_behavior_v2.py:395-437`; joint summary 28 columns |",
     "| M4 | Status labels conflate failure modes | Distinct `below_acoustic_floor`, `above_acoustic_ceiling`, `distance_below_5m`, `distance_above_200m`, `not_estimable_nonpositive...` | **PASS** | `q2_behavior_v2.py:364-438`; joint summary 28 columns |"),
]
for old, new in reps:
    assert old in s, old[:80]
    s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")
print("updated", len(reps), "references")
