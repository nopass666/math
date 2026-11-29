# Q3 (channel C) notes

Method: paired McNemar exact test for response-rate comparison (Fisher as
unpaired control); cluster-robust (by expID) logistic regression for response
predictors; permutation test (10000 shuffles, (k+1)/(n+1) corrected) for
behaviour combinations; latency modelled **two-stage** — response probability
(Stage 1, `q3_presp.csv`) and latency **conditional on responding** (Stage 2,
Weibull AFT on responders only, lifelines 0.30.3, formula API).

## Key facts for Section 5

1. **Data02 vs Data01 CallType differ.** Data02's CallType is the playback
   *stimulus* type: 48 flat / 33 mod / 58 tv across 139 call trials. Data01 is
   the 108 *recorded* calls: 44 flat / 40 mod / 24 tv. Two different samples;
   Section 5 must say this so it does not contradict Section 3 Table 1.

2. **VR1 vs VocalYesNo discrepancy.** 4 rows have `VocalYesNo=0` but
   `VocalNcalls>=1` (2 control + 2 call-tv). A data-entry inconsistency; we use
   `VocalYesNo` as the authoritative "vocalised" flag (81 responses).

3. **Approach is completely separated.** control 0/139 vs call 23/139; modelled
   call-only (flat reference). No data deleted.

4. **Three call types do not differ among themselves, but all beat control.**
   B_flat_ref (any): mod vs flat OR 1.17 (p=0.73), tv vs flat OR 1.52 (p=0.34);
   versus control, flat/mod/tv ORs 13.1 / 15.3 / 19.9 (all p<0.001). The Q4
   narrative must be "fidelity F and response P are out of sync", NOT "tv is
   stronger overall".

5. **Latency: two-stage, conditional on responding.** Because non-responders'
   observation window is unknown, a censored AFT with a fabricated censoring time
   (max observed latency) systematically stretched the median (earlier tv@150m
   predicted 77.3 s > any observed value). We therefore model latency among
   responders only; the text must say "conditional on responding". This matches
   the problem's "no observed response = no response". HeadsUpLatency has 9
   zeros (immediate head-up), clipped to 0.5 s for the log transform.

6. **C06 support is thin at large distance.** At 150 m there are only 8 trials
   and 1 response event across the three call types (flat 3/0, mod 3/0, tv 2/1);
   the median at 150 m is therefore an extrapolation. The predicted medians stay
   within the observed range (1.7-3.1 s; heads-up max 10 s, global max 47.8 s).

7. **Response intensity (among call responders), median [Q1-Q3]:**
   HeadsUpDuration 22.0 [14.0-34.5] s (n=55); VocalNcalls 3 [2-5] calls (n=76);
   ApproachDuration 32.0 [26.0-60.0] s (n=23). This answers the
   response-intensity dimension that latency alone misses.

8. **Empirical KM median.** For cells with <50% censoring the KM median is
   reachable (e.g. flat@50m = 6.0 s); most 100/150 m cells are >50% censored, so
   the full-population KM median is not reached and is reported as
   ">50% censored" rather than a number. The `median_latency` in q3_latency.csv
   is the conditional median (among responders).

## Handoff to P1 (integration, Q4.1)

- **B's `q2_fit.csv` F(d) MUST be a 0-1 fidelity, NOT a z-score.** If B delivers
  z-scores, E = F x P goes negative and the index breaks. Validate at integration;
  if F(d) is on a z-score scale (or exceeds [0,1]), reject it back to B. Also
  confirm the Q2 distance grid matches `q3_presp.csv` (4, 8, 16, 32, 64, 128,
  256 m).
