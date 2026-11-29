# Q4.3 — experimental improvements and conservation suggestions

Each item carries a number from the Q3 analysis and states its applicability
conditions (the problem explicitly requires this).

## Experimental improvements

1. **Add playback trials at long distances (100-200 m).**
   Basis: at 150 m there are only 8 trials and 1 response event across the three
   call types (flat 3/0, mod 3/0, tv 2/1), so the latency and response-rate
   estimates at 150 m are model-based extrapolations, not data.
   Applicability: field playback experiments in open-water foraging areas;
   not applicable to captive or very nearshore settings.

2. **Record the observation window per trial.**
   Basis: the censoring time of non-responders is not in Data02, so a censored
   survival model cannot be identified; we were forced to model latency
   conditional on responding. A per-trial observation duration would let a
   censored AFT estimate both the response probability and the latency jointly.
   Applicability: any playback design; requires a fixed or logged cut-off time.

3. **Balance the playback design across call types.**
   Basis: Data02's playback stimuli are 48 flat / 33 mod / 58 tv, whereas the
   acoustic sample (Data01) is 44/40/24; the imbalance weakens call-type
   contrasts (tv vs flat OR 1.52, p = 0.34).
   Applicability: new recordings; not applicable when stimuli are constrained
   by field availability.

## Conservation suggestions

4. **Protect foraging habitat within the effective communication range of a
   colony.**
   Basis: natural calls elicit a response in 64.7% of trials versus 12.9% for
   control (risk difference 51.8 pp), and response probability declines with
   distance (0.73 at 50 m to 0.67 at 150 m), so the area within ~150 m is where
   acoustic contact is maintained.
   Applicability: nearshore foraging grounds during the breeding season; not
   applicable to pelagic or non-breeding areas.

5. **Limit vessel and industrial noise near breeding colonies.**
   Basis: recognition is the bottleneck — distance has a weak effect on whether
   and how fast birds respond (latency +30% over 50-150 m) but a strong effect on
   signal fidelity (Section 4), so masking noise cuts communication before it
   changes behaviour. The radius reduction is quantified in Section 6.3.
   Applicability: shipping lanes and coastal industry within a few hundred
   metres of colonies; not applicable far offshore.

6. **Avoid playback-based deterrents that exploit approach behaviour.**
   Basis: approach is completely absent in controls (0/139) but present in
   23/139 call trials, so acoustic cues can lure birds into unsafe areas; using
   them near ports or fishing gear risks attracting rather than repelling.
   Applicability: management near foraging aggregations; not applicable as a
   general deterrent.
