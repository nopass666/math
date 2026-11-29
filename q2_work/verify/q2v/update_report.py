"""Apply the post-fix targeted-recheck update to verification_v2.md."""
from pathlib import Path

p = Path(r"c:\Users\admin\Desktop\亚太杯\math\q2_work\verify\verification_v2.md")
text = p.read_text(encoding="utf-8")
lines = text.splitlines(keepends=True)


def replace_line_by_prefix(prefix, new_line):
    hit = False
    for i, ln in enumerate(lines):
        if ln.startswith(prefix):
            lines[i] = new_line if new_line.endswith("\n") else new_line + "\n"
            hit = True
            break
    assert hit, prefix


def insert_after_prefix(prefix, extra):
    hit = False
    for i, ln in enumerate(lines):
        if ln.startswith(prefix):
            extra_lines = extra if extra.endswith("\n") else extra + "\n"
            lines.insert(i + 1, extra_lines)
            hit = True
            break
    assert hit, prefix


def replace_section(start_marker, end_marker, new_text):
    full = "".join(lines)
    a = full.index(start_marker)
    b = full.index(end_marker, a)
    new_full = full[:a] + new_text + full[b:]
    lines[:] = new_full.splitlines(keepends=True)


# 1. Bottom line
new_bottom = (
    "**Bottom line (post-fix recheck, 2026-11-30).** Q2-F's corrections close the blocker and the BL2 documentation gap. "
    "The mod k profile is now 0.0082 to >50 and the former 4.39 discontinuity is gone; tv remains 0.0062 to >50; the notes say both mod and two-voice are unbounded above. "
    "The joint outputs carry `acoustic_conditioning = point_k_branch`, and the new `q2_behavior_distance_k_sensitivity.csv` (27 rows) quantifies the missing ridge uncertainty, with finite ranges marked lower bounds where k=50 is below the acoustic floor. "
    "The upstream CSV dependency is removed; withdrawn vocal rows carry `presentation_status=withdrawn`; M2/M9 caveats are in the notes. "
    "**All BL1-BL6 PASS; all 7 red lines PASS; verdict PASS.** Remaining items are minor: the k=50 profile-range endpoint is evaluated at the clipped k=7.389 (≤0.13 m effect, within the accepted ≤0.17 m), the tv same-estimator CI stays branch-conditional (disclosed), and the six-candidate CV claim was not independently re-run."
)
replace_line_by_prefix("**Bottom line.**", new_bottom)

# 2. Insert section 0 after the bottom line
sec0 = """
## 0. Post-fix targeted recheck (Q2-F fixes, 2026-11-30)

Per instruction, the fixed package was rechecked against the committed post-fix CSVs; the 2,000-draw acoustic and 1,000/500 joint bootstraps were **not** re-run. Evidence: `q2_work/verify/q2v/postfix_check.json`.

| Requested check | Result | Evidence |
|---|---|---|
| BL6 mod interval is now 0.0082 to >50 | **PASS** | `q2_selected_parameters_v2.csv:3` `k_profile_interval = 0.0082 to >50`, `k_high=50`, `k_high_unbounded=True`; `q2_profile_k_v2.csv:3` 155 grid points inside |
| BL6 no SSE jump at 4.1487/4.39017/50 | **PASS** | `q2_profile_k_detail.csv:317` k=4.1487 SSE 0.007071; `:318` k=4.39017 SSE 0.007071; `:361` k=50 SSE 0.007071; all inside criterion 0.023766. The largest adjacent jump 0.00825 occurs only in the outside low-k region (k 0.0044-0.0059); there is no jump in the inside region |
| BL6 tv remains 0.0062 to >50 | **PASS** | `q2_profile_k_v2.csv:4` k_high=50, unbounded=True; `q2_profile_k_detail.csv:541` tv k=50 SSE 0.007186 inside |
| BL6 wording | **PASS** | `q2_model_notes_v2.md:70` "The fixed-k fits are global ... Flat is bounded; both mod and two-voice are unbounded above ... (mod 0.0082, two-voice 0.0062)"; the old "mod reaches k≈4.1" phrase is absent |
| BL6 profile ranges | **PASS** | mod 0.50 128.036-180.079, 0.60 121.025-130.798, 0.70 77.096-127.847; tv 0.50 128.055-204.086; `q2_distance_table_v2.csv` profile columns match `q2_profile_distance_ranges.csv` exactly. Against exact k=50 global extremes the largest effect is 0.127 m (mod 0.70 high 127.847 vs 127.974), within the accepted 0.17 m |
| BL2 conditioning labels | **PASS** | `q2_behavior_linked_distances_v2.csv`: 162/162 `acoustic_conditioning = point_k_branch`; `q2_behavior_joint_summary_v2.csv`: 108/108 carry "point_k_branch; k-profile uncertainty is not fully propagated by the joint bootstrap, see q2_behavior_distance_k_sensitivity.csv" |
| BL2 k-sensitivity table | **PASS** | `q2_behavior_distance_k_sensitivity.csv` exists, 27 rows (9 per behavior, call_indicator model), 5 right-censored high ends; head-up mod/tv 0.50 have `k_high_status = below_acoustic_floor` and `range_high_censored = True`; the note says joint-bootstrap sampling is not included |
| BL2 notes statements | **PASS** | notes `:155` "intervals ... conditional on that branch and are not fully acoustic-uncertainty-propagated"; `:169` "they are the missing ridge uncertainty"; `:171` "the finite range shown is a lower bound"; `:229` repeats the caveat |
| Isolated-copy upstream dependency removed | **PASS** | no `q2 yazeli/q2_analysis` path and no `upstream_model_count_check` in `q2_acoustic_v2.py`, `run_all.py`, `q2_k_sensitivity_v2.py`; old `q2_upstream_model_count_check.csv` is gone; `q2_claim_checks.csv` status "16 distinct models; self-contained claim (no upstream CSV dependency)" |
| Withdrawn vocal rows | **PASS** | 27/27 vocal shipped rows `presentation_status = withdrawn` (27/27 call-indicator rows `not_estimable_within_call_model`) |
| M2/M9 caveats in notes | **PASS** | notes `:103` BIC/`bic_cluster_expid` approximation caveat; notes `:84` unanchored-primary justification (committed logistic4 retained; anchored model kept as model-form sensitivity; tv distance-mean SSE 0.01983 vs 0.00719) |

**Post-fix limitation (minor).** The profile-detail `parameters_json` still clips k at exp(2) = 7.389 (`q2_v2_common.py:96-103`), so the profile-distance range at the unbounded end is evaluated at k = 7.389 rather than 50. The effect is ≤0.127 m (mod 0.50 low 128.036 vs 128.007; mod 0.70 high 127.847 vs 127.974), inside the accepted ≤0.17 m; the k interval itself is correct.
"""
# The section must sit after the bottom line and before the existing '---'
for i, ln in enumerate(lines):
    if ln.startswith("**Bottom line (post-fix"):
        lines.insert(i + 1, sec0)
        break
else:
    raise AssertionError("bottom line not found for section 0")

# 3. Post-fix reproduction note after the caveat bullet
insert_after_prefix(
    "* **Caveat (new, minor–major for reproducibility):**",
    "* **Post-fix note:** the 166.9 s full-run reproduction above was for the pre-fix package. Q2-F's fixes were applied at 00:27-00:38 (file timestamps); this recheck compares the committed post-fix CSVs and does **not** re-run the 2,000-draw acoustic or 1,000/500 joint bootstrap (per instruction). The acoustic point estimates and same-estimator CIs in the post-fix distance table are unchanged (values in §2.1); the profile, claim and k-sensitivity outputs are the new ones checked in §0."
)

# 4. Acoustic table: mod k profile and new profile-range row
replace_line_by_prefix(
    "| **mod k profile**",
    "| mod k profile | **0.00823–>50 (post-fix; 155/180 grid points inside)** | 0.00826–>50 | **PASS** |"
)
insert_after_prefix(
    "| tv k profile",
    "| mod profile distance range, F=0.50 | 128.036–180.079 (post-fix) | global 128.007–180.079 | ≤0.03 m at the high-k end (k>7.389 clip), within accepted ≤0.17 m |"
)

# 5. §2.3 branch-pinned sentence + labels bullet
old_branch = "Acoustic draws are shared within a draw (one per call type) and their k is **branch-pinned**: tv 0.4115–0.4625, mod 0.0211–0.0360, flat 0.0214–0.0242 (expID unit). This is the BL2 residual below."
new_branch = ("Acoustic draws are shared within a draw (one per call type) and their k is **branch-pinned**: tv 0.4115–0.4625, mod 0.0211–0.0360, flat 0.0214–0.0242 (expID unit). "
              "Post-fix this is explicitly labelled `acoustic_conditioning = point_k_branch` in both CSVs and quantified by the new k-sensitivity table; BL2 is now PASS with the residual branch condition disclosed.")
full = "".join(lines)
assert old_branch in full
full = full.replace(old_branch, new_branch)
lines[:] = full.splitlines(keepends=True)
insert_after_prefix(
    "* Acoustic draws are shared within a draw",
    "* Post-fix labels: 162/162 linked-distance rows and 108/108 joint-summary rows carry `acoustic_conditioning`; `q2_behavior_distance_k_sensitivity.csv` has 27 rows (9 per behavior, call_indicator model), 5 right-censored high ends; 27/27 withdrawn vocal rows carry `presentation_status=withdrawn`."
)

# 6. BL2 and BL6 rows
replace_line_by_prefix(
    "| **BL2**",
    "| **BL2** | Joint distances omit acoustic uncertainty; silent truncation | Truncation fixed; joint CSVs now carry `acoustic_conditioning = point_k_branch` and the joint summary states the k-profile uncertainty is not fully propagated; new `q2_behavior_distance_k_sensitivity.csv` (27 rows) refits the behavior model at the profile bounds, with right-censored high ends flagged and finite ranges labelled lower bounds. | **PASS (post-fix; the CIs themselves remain branch-conditional, now explicitly disclosed)** | linked 162/162 `point_k_branch`; joint 108/108 long label; notes 155, 169, 171, 229; sensitivity 27 rows, 5 range-high censored, head-up mod/tv 0.50 k=50 below floor; `q2_k_sensitivity_v2.py` |"
)
replace_line_by_prefix(
    "| **BL6**",
    "| **BL6** | tv and mod k unidentifiable | **Post-fix PASS.** Both mod (0.0082->>50) and tv (0.0062->>50) are unbounded above; the former mod 4.39 discontinuity is gone. | **PASS** | `q2_selected_parameters_v2.csv:3` \"0.0082 to >50\"; `q2_profile_k_v2.csv:3` k_high=50, unbounded=True; `q2_profile_k_detail.csv:317-318` both SSE 0.007071 inside (no jump), `:361` k=50 SSE 0.007071 inside; notes 70 \"both mod and two-voice are unbounded above\"; profile ranges mod 0.50 128.036-180.079 etc. |"
)

# 7. M2 and M9 rows
replace_line_by_prefix(
    "| M2 |",
    "| M2 | Cluster structure ignored in BIC | Post-fix notes caveat added | **PASS (post-fix)** | notes 103: \"BIC uses the number of rows and `bic_cluster_expid` uses ln(G) as an approximation; neither is a full clustered/composite likelihood, so BIC and CV are selection diagnostics, not formal tests.\" |"
)
replace_line_by_prefix(
    "| M9 |",
    "| M9 | F(1)=1 boundary violated | Post-fix notes justify the unanchored primary | **PASS (post-fix)** | notes 84: primary logistic4 retained per the task; the anchored 3-parameter form imposes F(1 m)=1 and is AICc-better at observation level, but its distance-mean weighted SSE is 0.01983 for tv vs 0.00719 for the primary, so it is kept as a model-form sensitivity; F(1 m)=0.866/0.831/0.767. |"
)

# 8. Replace the "New issues found" section
residual = """### Residual issues after the fixes

| ID | Severity | Status |
|---|---|---|
| N1 | Blocker (old) | **Resolved.** Mod k profile is 0.0082->>50; the 4.39 discontinuity is gone; notes wording corrected. |
| N2 | Major (old) | **Resolved as a disclosure issue.** Joint outputs carry `acoustic_conditioning`, and `q2_behavior_distance_k_sensitivity.csv` quantifies the k-profile shift, with right-censored ends flagged. The CIs remain branch-conditional, but this is now explicit and bounded. |
| N3 | Minor-major (old) | **Resolved.** No upstream CSV dependency in the code; old `q2_upstream_model_count_check.csv` removed; claim is self-contained. |
| N4 | Minor | Remains: the tv same-estimator CI is very narrow and branch-conditional. Disclosed in notes §10; endpoints agree with my independent bootstrap within 0.11 m; v2 width is consistent with the 128 m delta-method (0.198 m). |
| N5 | Minor | Remains but reduced: the k>7.389 clip makes the unbounded-end profile-range value use k=7.389; effect ≤0.127 m, within the accepted ≤0.17 m. |
| N6 | Minor | **Resolved.** 27/27 withdrawn vocal rows now carry `presentation_status=withdrawn`. |
| N7 | Minor | **Resolved** by notes 103 (cluster-BIC caveat). |
| N8 | Minor | **Resolved** by notes 84 (anchoring justification). |

---

"""
replace_section("### New issues found", "## 4. Red-line table", residual)

# 9. Red-line row 3 caveat
full = "".join(lines)
old_cav = "Minor caveat N6 (raw status column says `estimated` but presentation status is withdrawn)."
new_cav = "Post-fix: 27/27 withdrawn vocal rows now carry `presentation_status=withdrawn`; resolved."
assert old_cav in full
full = full.replace(old_cav, new_cav)
lines[:] = full.splitlines(keepends=True)

# 10. Replace §5
sec5 = """## 5. Prioritized issue list (post-fix)

### Blockers
None. The former BL6 blocker is resolved and independently confirmed.

### Major
None. The former BL2 major is resolved as a disclosure issue: the branch-conditional CIs are labelled in the CSV and quantified by the new 27-row k-sensitivity table, with right-censored ends flagged.

### Minor
1. **k>7.389 clip in the profile-detail JSON.** The unbounded-end profile-range value is computed at k=7.389, not 50; effect ≤0.127 m (mod 0.50 low 128.036 vs 128.007; mod 0.70 high 127.847 vs 127.974), inside the accepted ≤0.17 m. The k interval itself is correct.
2. **tv same-estimator CI remains branch-conditional** and 0.18 m wide; disclosed in notes §10; my independent endpoints agree within 0.11 m.
3. **Six-candidate CV claim UNVERIFIED** (not re-run; no six-candidate CV output in v2).

---

"""
replace_section("## 5. Prioritized issue list", "## 6. Acceptance checklist", sec5)

# 11. Replace §6
sec6 = """## 6. Acceptance checklist (post-fix)

* **≥8 headline numbers independently recomputed:** yes — 24+ (composite, 3 parameter sets, 9 crossings, observed 256 ×3, k-profile boundaries, 9 CI endpoints, 2 ORs, 3 within-call slopes, 12-row BIC/CV table, ΔBIC, 90/139, complete-case, Q3 ORs).
* **BL1–BL6 explicitly adjudicated:** **all PASS** (BL2 and BL6 re-adjudicated after the Q2-F fixes).
* **Red lines explicitly PASS/FAIL:** all 7 PASS, with quotes/file:line.
* **Verdict: PASS.** No blockers. The former biggest discrepancy (mod k upper bound 4.1487 vs >50) is fixed and independently confirmed; the remaining items are minor/clip/disclosure.

---

"""
replace_section("## 6. Acceptance checklist", "## 7. Artifacts", sec6)

# 12. Artifacts bullet
insert_after_prefix(
    "* `q2_work/verify/q2v/compare_rerun.py/.out`, `rerun_compare.csv`",
    "* `q2_work/verify/q2v/postfix_check.py/.out/.json` — targeted post-fix recheck: k profile, labels, sensitivity table, notes flags, upstream dependency."
)

p.write_text("".join(lines), encoding="utf-8")
print("updated verification_v2.md, lines:", len(lines))
