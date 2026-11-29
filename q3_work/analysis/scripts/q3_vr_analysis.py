"""Q3-C Part B -- VR1..VR19 response-call-type analysis.

Data facts established by inspection (not assumed):
  * VR1..VR19 hold the call type of successive *response* calls, one cell per
    call, values in {flat, mod, tv, modflat}; empty cells are NaN.
  * 85 rows have at least one VR cell (78 call trials, 7 control trials).
  * 316 recorded response-call cells in total; VocalNcalls sums to 320, so 4
    cells are missing (3 call trials with VocalNcalls=3 but 1-2 VR cells).
  * 4 rows have VocalYesNo=0 but VocalNcalls>0 (2 control, 2 call-tv); all 4
    have VR cells.  The main analysis uses the VR cells ("has a response call"
    = at least one recorded VR type), which coincides with VocalNcalls>0 for
    call trials; the VocalYesNo definition (n=76) is the sensitivity.

Analyses:
  * long response-call table
  * stimulus CallType (flat/mod/tv) x first response type (VR1), 3x3
  * stimulus x any response call matching the stimulus, 3x2 (strict and
    inclusive-of-modflat)
  * permutation tests (stimulus labels shuffled, margins preserved), Cramer's V,
    BH over the two pre-specified association tests
  * trial-level and call-level matching rates with expID- and track-cluster
    bootstrap CIs
  * sensitivity: VocalYesNo definition, modflat handling, missing VR cells

Outputs (q3_work/analysis/):
  q3_vr_long.csv
  q3_vr_trials.csv
  q3_vr_inconsistent.csv
  q3_vr_contingency.csv
  q3_vr.csv
  q3_vr_perm_null.csv
  figures/F_vr.pdf
"""

from __future__ import annotations

import argparse
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import chi2 as chi2_dist
from statsmodels.stats.multitest import multipletests

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
DATA = ROOT / "2026APMCM_C_Q1Q3" / "data" / "raw" / "Data02_AfricanPenguins_playbacks_data.csv"
OUT = ROOT / "q3_work" / "analysis"
FIG = OUT / "figures"

VR = [f"VR{i}" for i in range(1, 20)]
TYPES = ["flat", "mod", "tv"]          # stimulus / response call types
ALL_RESP = ["flat", "mod", "tv", "modflat"]
RESP_MAP = {t: i for i, t in enumerate(ALL_RESP)}
STIM_MAP = {t: i for i, t in enumerate(TYPES)}

SEED_PERM = 20261201
SEED_PERM_SENS = 20261202
SEED_BOOT_EXP = 20261203
SEED_BOOT_TRK = 20261204
B_PERM = 20000
B_BOOT = 5000

BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
GREY = "#6b6b6b"
INK = "#191919"
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]


# ---------------------------------------------------------------------------
# data preparation
# ---------------------------------------------------------------------------
def load_data():
    df = pd.read_csv(DATA)
    assert df.shape[0] == 278
    allowed = {"flat", "mod", "tv", "modflat"}
    bad = [
        v for v in pd.unique(df[VR].values.ravel())
        if not (isinstance(v, float) and np.isnan(v)) and v not in allowed
    ]
    assert not bad, f"unexpected VR values: {bad}"
    df["expID"] = df["expID"].astype(int)
    return df


def vr_sequence(row):
    return [row[c] for c in VR if isinstance(row[c], str)]


def build_long(df):
    rec = []
    for i in df.index:
        row = df.loc[i]
        for k, col in enumerate(VR, start=1):
            val = row[col]
            if isinstance(val, str):
                rec.append(
                    {
                        "expID": int(row["expID"]),
                        "Date": row["Date"],
                        "Type": row["Type"],
                        "StimulusCallType": row["CallType"],
                        "PlaybackTrack": row["PlaybackTrack"],
                        "CallIndex": k,
                        "ResponseType": val,
                        "IsModflat": int(val == "modflat"),
                        "VocalYesNo": int(row["VocalYesNo"]),
                        "VocalNcalls": int(row["VocalNcalls"]),
                    }
                )
    return pd.DataFrame(rec)


def build_trials(df):
    call = df[df["Type"] == "call"].copy()
    call["n_vr"] = call[VR].notna().sum(axis=1)
    sub = call[call["n_vr"] > 0].copy().reset_index(drop=True)
    seqs = sub.apply(vr_sequence, axis=1)
    sub["sequence"] = seqs.apply(lambda s: ";".join(s))
    sub["has_modflat"] = seqs.apply(lambda s: int("modflat" in s)).to_numpy()
    sub["n_match_strict"] = [
        int(sum(v == s for v in seq)) for seq, s in zip(seqs, sub["CallType"])
    ]
    sub["n_match_incl"] = [
        int(sum(v == s or (v == "modflat" and s in ("flat", "mod")) for v in seq))
        for seq, s in zip(seqs, sub["CallType"])
    ]
    sub["match_strict"] = (sub["n_match_strict"] > 0).astype(int)
    sub["match_incl"] = (sub["n_match_incl"] > 0).astype(int)
    sub["n_calls"] = sub["n_vr"]
    sub["stim_code"] = sub["CallType"].map(STIM_MAP)
    return sub


# ---------------------------------------------------------------------------
# contingency / permutation machinery
# ---------------------------------------------------------------------------
def chi2_fixed(O):
    """Pearson chi2 with fixed margins; returns (chi2, expected)."""
    O = np.asarray(O, dtype=float)
    rt = O.sum(axis=1, keepdims=True)
    ct = O.sum(axis=0, keepdims=True)
    n = O.sum()
    E = rt @ ct / n
    return float(((O - E) ** 2 / E).sum()), E


def cramers_v(chi2, n, n_rows, n_cols):
    return float(np.sqrt(chi2 / (n * (min(n_rows, n_cols) - 1))))


def pct_ci(x, lo=2.5, hi=97.5):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return float("nan"), float("nan")
    return float(np.percentile(x, lo)), float(np.percentile(x, hi))


def wilson(k, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return float(c - h), float(c + h)


def onehot(codes, k=3):
    out = np.zeros((len(codes), k))
    out[np.arange(len(codes)), codes] = 1.0
    return out


def permutation_suite(stim_codes, vr1_codes, R, Mi, match_strict, match_incl,
                      Cmat, n_calls, B, seed):
    """Stimulus-label permutations, two statistics per draw.

    Association statistics (standard conditional test; both table margins held
    fixed): the realised VR1 / match status travels with its trial and only the
    stimulus label is shuffled, so the column totals are preserved.

    Chance statistics (sharp null: the stimulus label has no effect on the
    whole response-call set): the response set is held fixed and the match
    indicator is recomputed for the shuffled label.

    R[i, t]    = trial i has at least one response of type t (strict)
    Mi[i, t]   = same, with modflat counted as a flat/mod response
    Cmat[i, t] = number of recorded response calls of type t in trial i
    """
    n = len(stim_codes)
    V1 = onehot(vr1_codes)
    idx = np.arange(n)
    nc_total = n_calls.sum()

    def association_stats(perm):
        Sp = onehot(perm)
        O = Sp.T @ V1
        chi_vr1 = chi2_fixed(O)[0]
        counts = np.bincount(perm, minlength=3).astype(float)
        O_ms = np.column_stack([
            np.bincount(perm, weights=match_strict, minlength=3),
            counts,
        ])
        O_ms[:, 1] = counts - O_ms[:, 0]
        O_mi = np.column_stack([
            np.bincount(perm, weights=match_incl, minlength=3),
            counts,
        ])
        O_mi[:, 1] = counts - O_mi[:, 0]
        return chi_vr1, chi2_fixed(O_ms)[0], chi2_fixed(O_mi)[0]

    def chance_stats(perm):
        mv = R[idx, perm]
        mi = Mi[idx, perm]
        return float(mv.mean()), float(Cmat[idx, perm].sum() / nc_total)

    def all_stats(perm):
        return (*association_stats(perm), *chance_stats(perm))

    obs = all_stats(stim_codes)
    null = np.empty((B, 5))
    rng = np.random.default_rng(seed)
    for b in range(B):
        null[b] = all_stats(rng.permutation(stim_codes))
    return obs, null


def perm_p(null, obs):
    return float((1 + np.sum(null >= obs)) / (len(null) + 1))


def subset_match_summary(dsub, B, seed):
    """Match-rate and association-test summary for a sensitivity subset."""
    n = len(dsub)
    sc = dsub["stim_code"].to_numpy()
    vc = np.array([STIM_MAP[s] for s in dsub["VR1"]])
    R = np.zeros((n, 3))
    Mi = np.zeros((n, 3))
    C = np.zeros((n, 3))
    for t in range(3):
        R[:, t] = (dsub[VR].values == TYPES[t]).any(axis=1).astype(float)
        Mi[:, t] = R[:, t]
    Mi[:, 0] = np.maximum(Mi[:, 0], dsub["has_modflat"].to_numpy())
    Mi[:, 1] = np.maximum(Mi[:, 1], dsub["has_modflat"].to_numpy())
    for t, typ in enumerate(TYPES):
        C[:, t] = (dsub[VR].values == typ).sum(axis=1)
    obs, null = permutation_suite(
        sc, vc, R, Mi,
        dsub["match_strict"].to_numpy().astype(float),
        dsub["match_incl"].to_numpy().astype(float),
        C, dsub["n_vr"].to_numpy(), B, seed,
    )
    ms = dsub["match_strict"].to_numpy()
    O = np.column_stack([
        [int(np.sum((sc == a) & (ms == 1))) for a in range(3)],
        [int(np.sum((sc == a) & (ms == 0))) for a in range(3)],
    ])
    chi2, _ = chi2_fixed(O)
    return {
        "n": n,
        "k": int(ms.sum()),
        "rate": float(ms.mean()),
        "rate_incl": float(dsub["match_incl"].mean()),
        "chi2": chi2,
        "V": cramers_v(chi2, n, 3, 2),
        "p": perm_p(null[:, 1], chi2),
        "n_calls": int(dsub["n_vr"].sum()),
    }


# ---------------------------------------------------------------------------
# bootstrap
# ---------------------------------------------------------------------------
def boot_rates(sub, positions, match_col, nmatch_col, ncall_col, B, seed):
    """Percentile bootstrap over a set of clusters given as position lists."""
    rng = np.random.default_rng(seed)
    K = len(positions)
    trial = np.full(B, np.nan)
    call = np.full(B, np.nan)
    m = sub[match_col].to_numpy()
    nm = sub[nmatch_col].to_numpy()
    nc = sub[ncall_col].to_numpy()
    for b in range(B):
        picks = rng.integers(0, K, K)
        pos = np.concatenate([positions[k] for k in picks])
        if pos.size == 0:
            continue
        trial[b] = m[pos].mean()
        tot = nc[pos].sum()
        call[b] = nm[pos].sum() / tot if tot > 0 else np.nan
    return trial, call


def expid_positions(sub):
    return [np.array([i]) for i in range(len(sub))]


def track_positions(sub, frame_tracks):
    return [
        np.where(sub["PlaybackTrack"].to_numpy() == t)[0] for t in frame_tracks
    ]


# ---------------------------------------------------------------------------
# main analysis
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    B_perm = 2000 if args.quick else B_PERM
    B_boot = 500 if args.quick else B_BOOT

    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)

    df = load_data()
    long = build_long(df)
    long.to_csv(OUT / "q3_vr_long.csv", index=False)
    print(f"[table] q3_vr_long.csv rows={len(long)}")

    call = df[df["Type"] == "call"]
    ctrl = df[df["Type"] == "control"]

    sub_all = build_trials(df)                       # 78 call trials with >=1 VR cell
    sub_all["responder"] = (sub_all["ResponseYesNo"] == 1).astype(int)
    # Q3-A definition: a response exists only if the YesNo flag is 1.  One call
    # trial (expID 136) has a VR cell but ResponseYesNo=0; it is excluded from
    # the primary analysis and kept in the as-recorded sensitivity.
    sub = sub_all[sub_all["responder"] == 1].reset_index(drop=True)
    assert (sub["ResponseYesNo"] == 1).all()
    assert len(sub) == 77 and len(sub_all) == 78

    n_call_resp = int((call["ResponseYesNo"] == 1).sum())
    n_call_resp_no_vr = int(
        ((call["ResponseYesNo"] == 1) & (call["VocalNcalls"] == 0)).sum()
    )
    n_ctrl_resp = int((ctrl["ResponseYesNo"] == 1).sum())
    ctrl_has_vr = ctrl[VR].notna().sum(axis=1) > 0
    n_ctrl_vr_rows = int(ctrl_has_vr.sum())
    n_ctrl_vr_resp = int((ctrl_has_vr & (ctrl["ResponseYesNo"] == 1)).sum())
    df_has_vr = df[VR].notna().sum(axis=1) > 0
    n_vr_nonresp_rows = int((df_has_vr & (df["ResponseYesNo"] == 0)).sum())
    n_vr_cells_nonresp = int(df.loc[df["ResponseYesNo"] == 0, VR].notna().sum().sum())
    assert n_vr_nonresp_rows == 3 and n_vr_cells_nonresp == 7
    assert n_call_resp == 90 and n_call_resp_no_vr == 13

    trial_out = sub_all[
        ["expID", "Date", "CallType", "PlaybackTrack", "VR1", "sequence",
         "n_calls", "VocalNcalls", "VocalYesNo", "ResponseYesNo", "responder",
         "has_modflat", "n_match_strict", "n_match_incl", "match_strict", "match_incl"]
    ].rename(columns={"CallType": "StimulusCallType"})
    trial_out["used_in_primary"] = trial_out["responder"]
    trial_out.to_csv(OUT / "q3_vr_trials.csv", index=False)
    print(f"[table] q3_vr_trials.csv rows={len(trial_out)}")

    # inconsistent rows -----------------------------------------------------
    inc = df[(df["VocalYesNo"] == 0) & (df["VocalNcalls"] > 0)].copy()
    inc["vr_sequence"] = inc.apply(vr_sequence, axis=1).apply(lambda s: ";".join(s))
    inc_out = inc[
        ["expID", "Date", "Type", "CallType", "PlaybackTrack", "ResponseYesNo",
         "VocalYesNo", "VocalNcalls", "VocalLatency", "vr_sequence"]
    ].rename(columns={"CallType": "StimulusCallType"})
    inc_out["used_in_primary"] = (
        (inc_out["Type"] == "call") & (inc_out["ResponseYesNo"] == 1)
        & (inc_out["vr_sequence"] != "")
    ).astype(int)
    inc_out.to_csv(OUT / "q3_vr_inconsistent.csv", index=False)
    print(f"[table] q3_vr_inconsistent.csv rows={len(inc_out)}")

    # response-call coverage ------------------------------------------------
    n_call_with_vr = len(sub)                        # 77 responder-restricted
    n_call_with_vr_asrec = len(sub_all)              # 78 as recorded
    n_call_vv = int((call["VocalYesNo"] == 1).sum())
    n_ctrl_with_vr = n_ctrl_vr_rows
    n_vr_cells_call = int(sub[VR].notna().sum().sum())          # 291 primary
    n_vr_cells_call_asrec = int(len(long[long["Type"] == "call"]))  # 292
    n_vr_cells_all = len(long)
    vocal_sum_call = int(sub["VocalNcalls"].sum())              # 295 primary
    vocal_sum_all = int(df["VocalNcalls"].sum())
    n_missing_cells = vocal_sum_all - n_vr_cells_all
    assert n_missing_cells == 4
    assert n_vr_cells_call == 291 and n_vr_cells_call_asrec == 292
    assert vocal_sum_call == 295

    # ------------------------------------------------------------------
    # contingency tables
    # ------------------------------------------------------------------
    stim = sub["CallType"].to_numpy()
    stim_codes = sub["stim_code"].to_numpy()
    vr1 = sub["VR1"].to_numpy()
    vr1_codes = np.array([STIM_MAP[s] for s in vr1])
    n = len(sub)

    O_vr1 = np.zeros((3, 3), dtype=int)
    for a in range(3):
        for b in range(3):
            O_vr1[a, b] = int(np.sum((stim_codes == a) & (vr1_codes == b)))
    chi_vr1, E_vr1 = chi2_fixed(O_vr1)
    V_vr1 = cramers_v(chi_vr1, n, 3, 3)

    R = np.zeros((n, 3))
    Mi = np.zeros((n, 3))
    Cmat = np.zeros((n, 3))
    for t in range(3):
        R[:, t] = (sub[VR].values == TYPES[t]).any(axis=1).astype(float)
        Mi[:, t] = R[:, t]
    Mi[:, 0] = np.maximum(Mi[:, 0], sub["has_modflat"].to_numpy())
    Mi[:, 1] = np.maximum(Mi[:, 1], sub["has_modflat"].to_numpy())
    for t, typ in enumerate(TYPES):
        Cmat[:, t] = (sub[VR].values == typ).sum(axis=1)
    # denominator for call-level rates = every recorded response call,
    # including the compound 'modflat' code
    n_calls = sub["n_vr"].to_numpy()
    assert int(n_calls.sum()) == n_vr_cells_call
    assert np.array_equal(n_calls, (sub[VR].notna().sum(axis=1)).to_numpy())

    O_ms = np.column_stack([
        [int(np.sum((stim_codes == a) & (sub["match_strict"].to_numpy() == 1))) for a in range(3)],
        [int(np.sum((stim_codes == a) & (sub["match_strict"].to_numpy() == 0))) for a in range(3)],
    ])
    O_mi = np.column_stack([
        [int(np.sum((stim_codes == a) & (sub["match_incl"].to_numpy() == 1))) for a in range(3)],
        [int(np.sum((stim_codes == a) & (sub["match_incl"].to_numpy() == 0))) for a in range(3)],
    ])
    chi_ms, E_ms = chi2_fixed(O_ms)
    chi_mi, E_mi = chi2_fixed(O_mi)
    V_ms = cramers_v(chi_ms, n, 3, 2)
    V_mi = cramers_v(chi_mi, n, 3, 2)

    # call-level 3x4 table (descriptive)
    O_calls = np.zeros((3, 4), dtype=int)
    for a, s in enumerate(TYPES):
        mask = sub["CallType"].to_numpy() == s
        for b, r in enumerate(ALL_RESP):
            O_calls[a, b] = int((sub.loc[mask, VR].values == r).sum())
    chi_calls, E_calls = chi2_fixed(O_calls)

    # ------------------------------------------------------------------
    # permutation tests
    # ------------------------------------------------------------------
    print(f"Permutation suite (B={B_perm}) ...")
    obs, null = permutation_suite(
        stim_codes, vr1_codes, R, Mi,
        sub["match_strict"].to_numpy().astype(float),
        sub["match_incl"].to_numpy().astype(float),
        Cmat, n_calls, B_perm, SEED_PERM,
    )
    chi_vr1_p, chi_ms_p, chi_mi_p, rate_p, callrate_p = obs
    # closed-form checks
    assert abs(chi_vr1_p - chi_vr1) < 1e-9
    assert abs(chi_ms_p - chi_ms) < 1e-9
    assert abs(chi_mi_p - chi_mi) < 1e-9
    assert abs(rate_p - sub["match_strict"].mean()) < 1e-12
    assert abs(callrate_p - sub["n_match_strict"].sum() / n_calls.sum()) < 1e-12

    p_vr1 = perm_p(null[:, 0], chi_vr1)
    p_ms = perm_p(null[:, 1], chi_ms)
    p_mi = perm_p(null[:, 2], chi_mi)
    p_rate = perm_p(null[:, 3], sub["match_strict"].mean())
    p_callrate = perm_p(null[:, 4], sub["n_match_strict"].sum() / n_calls.sum())

    # Cramer's V under the same permutation null (calibration reference: with
    # sparse / multi-type response sets the null V is much larger than the
    # asymptotic sqrt(df/(n*(k-1))) benchmark)
    null_v_vr1 = np.sqrt(null[:, 0] / (n * 2))
    null_v_ms = np.sqrt(null[:, 1] / n)
    null_v_mi = np.sqrt(null[:, 2] / n)

    # BH over the two pre-specified association tests
    q = multipletests([p_vr1, p_ms], method="fdr_bh")[1]

    null_df = pd.DataFrame({
        "test": np.repeat(
            ["vr1_assoc_chi2", "match_strict_assoc_chi2",
             "match_inclusive_assoc_chi2", "match_strict_rate_sharpnull",
             "match_strict_calllevel_rate_sharpnull"], B_perm),
        "draw": np.tile(np.arange(1, B_perm + 1), 5),
        "statistic": null.T.ravel(),
    })
    null_df.to_csv(OUT / "q3_vr_perm_null.csv", index=False)
    print(f"[table] q3_vr_perm_null.csv rows={len(null_df)}")

    # ------------------------------------------------------------------
    # matching-rate bootstrap CIs
    # ------------------------------------------------------------------
    print(f"Bootstrap CIs (B={B_boot}) ...")
    tracks_call = sorted(call["PlaybackTrack"].unique())        # 28 tracks
    pos_exp = expid_positions(sub)
    pos_trk_all = track_positions(sub, tracks_call)
    boot = {}
    for key, mask in [
        ("strict", np.ones(n, dtype=bool)),
        ("incl", np.ones(n, dtype=bool)),
    ]:
        b_exp = boot_rates(sub, pos_exp, f"match_{key}", f"n_match_{key}",
                           "n_calls", B_boot, SEED_BOOT_EXP)
        b_trk = boot_rates(sub, pos_trk_all, f"match_{key}", f"n_match_{key}",
                           "n_calls", B_boot, SEED_BOOT_TRK)
        boot[key] = (b_exp, b_trk)

    # per-stimulus strict rates (expID and track-within-stimulus)
    per = {}
    for s in TYPES:
        m = sub["CallType"].to_numpy() == s
        ssub = sub[m].reset_index(drop=True)
        tracks_s = sorted(call[call["CallType"] == s]["PlaybackTrack"].unique())
        b_exp = boot_rates(ssub, expid_positions(ssub), "match_strict",
                           "n_match_strict", "n_calls", B_boot, SEED_BOOT_EXP)
        b_trk = boot_rates(ssub, track_positions(ssub, tracks_s), "match_strict",
                           "n_match_strict", "n_calls", B_boot, SEED_BOOT_TRK)
        per[s] = {
            "n": int(m.sum()),
            "k": int(sub.loc[m, "match_strict"].sum()),
            "rate": float(sub.loc[m, "match_strict"].mean()),
            "exp": pct_ci(b_exp[0]), "trk": pct_ci(b_trk[0]),
            "wilson": wilson(int(sub.loc[m, "match_strict"].sum()), int(m.sum())),
            "K": len(tracks_s),
            "boot_exp": b_exp, "boot_trk": b_trk,
        }

    # sensitivity: as-recorded VR definition (n=78) vs VocalYesNo definition (n=76)
    sens_asrec = subset_match_summary(sub_all, B_perm, SEED_PERM_SENS)
    sub76 = sub_all[sub_all["VocalYesNo"] == 1].reset_index(drop=True)
    sens_vv = subset_match_summary(sub76, B_perm, SEED_PERM_SENS + 1)

    # sensitivity: adjust the match association for number of response calls
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m_full = smf.logit(
            "match_strict ~ C(CallType, Treatment(reference='flat')) + n_calls",
            data=sub,
        ).fit(disp=0)
        m_red = smf.logit("match_strict ~ n_calls", data=sub).fit(disp=0)
    lr = 2 * (m_full.llf - m_red.llf)
    p_adj = float(chi2_dist.sf(lr, 2))
    or_terms = [k for k in m_full.params.index if k.startswith("C(CallType")]
    adj_or_txt = ", ".join(
        f"{k.split('[T.')[-1].rstrip(']')} vs flat OR {np.exp(m_full.params[k]):.2f}"
        for k in or_terms
    )

    # ------------------------------------------------------------------
    # assemble q3_vr.csv
    # ------------------------------------------------------------------
    rows = []

    def add(estimand, value=np.nan, nv=np.nan, nce=np.nan, nct=np.nan,
            eci=(np.nan, np.nan), tci=(np.nan, np.nan),
            wci=(np.nan, np.nan), p=np.nan, qv=np.nan, chi2v=np.nan,
            dof=np.nan, vv=np.nan, minexp=np.nan, nlt5=np.nan,
            nullmean=np.nan, nullq95=np.nan, note=""):
        rows.append({
            "estimand": estimand, "value": value, "n": nv,
            "n_clusters_expID": nce, "n_clusters_track": nct,
            "expID_ci_low": eci[0], "expID_ci_high": eci[1],
            "track_ci_low": tci[0], "track_ci_high": tci[1],
            "wilson_low": wci[0], "wilson_high": wci[1],
            "p_value": p, "p_bh": qv, "chi2": chi2v, "dof": dof,
            "cramers_v": vv, "min_expected": minexp,
            "n_cells_expected_lt5": nlt5,
            "null_mean": nullmean, "null_q95": nullq95, "notes": note,
        })

    add("n_call_trials", value=139, nv=139,
        note="Call trials in Data02 (139 expIDs, one call + one control each).")
    add("n_call_responders_yesno", value=n_call_resp, nv=n_call_resp,
        note="ResponseYesNo==1 (Q3-A definition). Latency non-missing is never used.")
    add("n_call_responders_without_vr", value=n_call_resp_no_vr, nv=n_call_resp_no_vr,
        note="Responders (ResponseYesNo==1) with VocalNcalls==0, i.e. head-up/approach only; no response-call type exists.")
    add("n_control_responders_yesno", value=n_ctrl_resp, nv=n_ctrl_resp,
        note=f"Control-arm responders by ResponseYesNo; only {n_ctrl_vr_resp} of the {n_ctrl_vr_rows} control VR rows are responders.")
    add("n_call_trials_with_response_vr", value=n_call_with_vr, nv=n_call_with_vr,
        note="PRIMARY: ResponseYesNo==1 AND at least one VR cell; 77 of the 90 responders (13 responders had head-up/approach only).")
    add("n_call_trials_with_vr_asrecorded", value=n_call_with_vr_asrec, nv=n_call_with_vr_asrec,
        note="As-recorded VR cells (78); adds expID 136, which has VR='flat' but ResponseYesNo=0 (all three YesNo flags 0).")
    add("n_call_trials_with_response_vocalyesno", value=n_call_vv, nv=n_call_vv,
        note="VocalYesNo==1; excludes expID 136 (non-responder) and expID 160 (responder but VocalYesNo=0).")
    add("n_control_trials_with_response_vr", value=n_ctrl_with_vr, nv=n_ctrl_with_vr,
        note=f"Control trials with VR cells: {n_ctrl_vr_resp} responders + {n_ctrl_vr_rows - n_ctrl_vr_resp} non-responders. Controls have no stimulus call type and are excluded from the contingency tables.")
    add("n_vr_rows_on_nonresponders", value=n_vr_nonresp_rows, nv=n_vr_nonresp_rows,
        note="Rows with VR cells but ResponseYesNo=0: expID 34 and 80 (control) and expID 136 (call-tv).")
    add("n_vr_cells_on_nonresponders", value=n_vr_cells_nonresp, nv=n_vr_cells_nonresp,
        note="6 control VR cells + 1 call VR cell on non-responders; only the 1 call cell is excluded from the primary analysis.")
    add("n_response_calls_call", value=n_vr_cells_call, nv=n_vr_cells_call,
        note="PRIMARY: recorded VR cells on the 77 responder call trials (291).")
    add("n_response_calls_call_asrecorded", value=n_vr_cells_call_asrec,
        nv=n_vr_cells_call_asrec,
        note="As recorded on all 78 call trials with a VR cell (292); difference = expID 136.")
    add("n_response_calls_all", value=n_vr_cells_all, nv=n_vr_cells_all,
        note="Recorded VR cells on all 278 rows.")
    add("n_vr_cells_missing_vs_vocalncalls", value=n_missing_cells, nv=n_missing_cells,
        note="VocalNcalls sums to 320 but only 316 VR cells exist; 3 call trials report 3 calls with 1-2 VR cells. No imputation.")
    add("n_modflat_cells", value=int((long["ResponseType"] == "modflat").sum()),
        nv=int((long["ResponseType"] == "modflat").sum()),
        note="Ambiguous/compound response code; never occurs in VR1 (first response).")
    add("n_tracks_all", value=28, nv=28,
        note="28 real playback tracks; the literal PlaybackTrack='control' is an arm label, not a track.")
    add("n_tracks_with_response_vr", value=int(sub["PlaybackTrack"].nunique()),
        nv=int(sub["PlaybackTrack"].nunique()),
        note="Distinct tracks contributing at least one call trial with a VR response.")

    for key, lab in [("strict", "strict"), ("incl", "inclusive_modflat")]:
        exp_b, trk_b = boot[key]
        val = float(sub[f"match_{key}"].mean())
        add(f"match_rate_trial_{lab}", value=val, nv=n,
            nce=len(sub), nct=len(tracks_call),
            eci=pct_ci(exp_b[0]), tci=pct_ci(trk_b[0]),
            wci=wilson(int(sub[f"match_{key}"].sum()), n),
            nullmean=float(null[:, 3].mean()),
            nullq95=float(np.percentile(null[:, 3], 95)),
            note="Trial-level: at least one recorded response call equals the stimulus type ("
                 + ("modflat counts as a match for flat/mod)." if key == "incl"
                    else "modflat is a non-match).")
                 + " null_mean/q95 = sharp-null label permutation.")

    # call-level rates
    for key, lab, denom in [
        ("strict", "strict_recorded_denom", "recorded VR cells"),
        ("incl", "inclusive_modflat_recorded_denom", "recorded VR cells"),
    ]:
        exp_b, trk_b = boot[key]
        k = int(sub[f"n_match_{key}"].sum())
        tot = int(sub["n_calls"].sum())
        add(f"match_rate_call_{lab}", value=k / tot, nv=tot,
            nce=n, nct=len(tracks_call),
            eci=pct_ci(exp_b[1]), tci=pct_ci(trk_b[1]),
            wci=wilson(k, tot),
            note=f"Call-weighted: {k}/{tot} recorded response calls match; bootstrap clusters are trials (expID) / tracks.")
    # VocalNcalls denominator (missing VR cells counted as non-matches)
    k_strict = int(sub["n_match_strict"].sum())
    add("match_rate_call_strict_vocalncalls_denom", value=k_strict / vocal_sum_call,
        nv=vocal_sum_call, nce=n, nct=len(tracks_call),
        note=f"Conservative: {k_strict}/{vocal_sum_call} (4 report cells have no VR type; treated as non-match).")
    add("match_rate_call_inclusive_vocalncalls_denom",
        value=int(sub["n_match_incl"].sum()) / vocal_sum_call,
        nv=vocal_sum_call, nce=n, nct=len(tracks_call),
        note="Inclusive modflat, VocalNcalls denominator.")

    for s in TYPES:
        p_ = per[s]
        baseline = float(R[:, STIM_MAP[s]].mean())
        add(f"match_rate_trial_strict_{s}", value=p_["rate"], nv=p_["n"],
            nce=p_["n"], nct=p_["K"],
            eci=p_["exp"], tci=p_["trk"], wci=p_["wilson"],
            nullmean=baseline,
            note=f"{p_['k']}/{p_['n']} trials; track frame = {p_['K']} {s} tracks. "
                 f"null_mean = P({s} anywhere in the response set) over all 78 trials, "
                 "the sharp-null expectation of this group's match rate.")

    add("test_vr1_stimulus_association", value=V_vr1, nv=n,
        p=p_vr1, qv=q[0], chi2v=chi_vr1, dof=4, vv=V_vr1,
        minexp=float(E_vr1.min()), nlt5=int((E_vr1 < 5).sum()),
        nullmean=float(null_v_vr1.mean()),
        nullq95=float(np.percentile(null_v_vr1, 95)),
        note="3x3 stimulus x VR1, stimulus labels permuted with the VR1 margin fixed "
             "(20000 draws). null_mean/q95 are the Cramer's V null, not the asymptotic sqrt(4/156).")
    add("test_match_strict_stimulus_association", value=V_ms, nv=n,
        p=p_ms, qv=q[1], chi2v=chi_ms, dof=2, vv=V_ms,
        minexp=float(E_ms.min()), nlt5=int((E_ms < 5).sum()),
        nullmean=float(null_v_ms.mean()),
        nullq95=float(np.percentile(null_v_ms, 95)),
        note="3x2 stimulus x any-match (strict), match margin fixed. Primary association test; "
             "BH family = this test + VR1. null_mean/q95 are the V null.")
    add("test_match_inclusive_stimulus_association", value=V_mi, nv=n,
        p=p_mi, qv=np.nan, chi2v=chi_mi, dof=2, vv=V_mi,
        minexp=float(E_mi.min()), nlt5=int((E_mi < 5).sum()),
        nullmean=float(null_v_mi.mean()),
        nullq95=float(np.percentile(null_v_mi, 95)),
        note="Sensitivity (modflat counts as flat/mod); not in the BH family.")
    add("test_match_strict_vs_chance", value=float(sub["match_strict"].mean()), nv=n,
        p=p_rate, nullmean=float(null[:, 3].mean()),
        nullq95=float(np.percentile(null[:, 3], 95)),
        note="Sharp null: response set held fixed and the match recomputed for the shuffled label. "
             "Observed overall match rate vs this null; exploratory, one-sided, not in the BH family.")
    add("test_match_strict_calllevel_vs_chance",
        value=k_strict / int(sub["n_calls"].sum()), nv=int(sub["n_calls"].sum()),
        p=p_callrate, nullmean=float(null[:, 4].mean()),
        nullq95=float(np.percentile(null[:, 4], 95)),
        note="Call-weighted match rate under the same sharp null; exploratory, one-sided.")
    add("sensitivity_match_rate_trial_strict_asrecorded_vr", value=sens_asrec["rate"],
        nv=sens_asrec["n"], p=sens_asrec["p"], chi2v=sens_asrec["chi2"], dof=2,
        vv=sens_asrec["V"],
        note="As-recorded VR definition (n=78): adds expID 136, a non-responder with one VR cell. "
             "Not the primary; shows the result is not driven by the responder restriction.")
    add("sensitivity_match_rate_trial_inclusive_asrecorded_vr",
        value=sens_asrec["rate_incl"], nv=sens_asrec["n"],
        note="Inclusive modflat, as-recorded VR definition.")
    add("sensitivity_match_rate_trial_strict_vocalyesno", value=sens_vv["rate"],
        nv=sens_vv["n"], p=sens_vv["p"], chi2v=sens_vv["chi2"], dof=2, vv=sens_vv["V"],
        note="VocalYesNo definition (n=76); excludes expID 136 (non-responder) and expID 160 "
             "(responder, VocalYesNo=0). Association p from the same margin-preserving permutation.")
    add("sensitivity_match_rate_trial_inclusive_vocalyesno",
        value=sens_vv["rate_incl"], nv=sens_vv["n"],
        note="Inclusive modflat, VocalYesNo definition.")
    add("sensitivity_match_strict_adjusted_ncalls", value=float(lr),
        nv=n, p=p_adj, chi2v=float(lr), dof=2,
        note="LR test (2 df) for stimulus in logit(match_strict ~ stimulus + n_calls), "
             "adjusting for the number of response calls; " + adj_or_txt + ".")

    out = pd.DataFrame(rows, columns=[
        "estimand", "value", "n", "n_clusters_expID", "n_clusters_track",
        "expID_ci_low", "expID_ci_high", "track_ci_low", "track_ci_high",
        "wilson_low", "wilson_high", "p_value", "p_bh", "chi2", "dof",
        "cramers_v", "min_expected", "n_cells_expected_lt5", "null_mean",
        "null_q95", "notes",
    ])
    # Post-hoc BH across all five permutation tests (three association + two
    # chance tests) for transparency; the pre-specified family is the two
    # association tests in p_bh.
    family5 = [
        "test_vr1_stimulus_association",
        "test_match_strict_stimulus_association",
        "test_match_inclusive_stimulus_association",
        "test_match_strict_vs_chance",
        "test_match_strict_calllevel_vs_chance",
    ]
    p5 = out.set_index("estimand").loc[family5, "p_value"].to_numpy()
    q5 = multipletests(p5, method="fdr_bh")[1]
    out["p_bh_all5_posthoc"] = np.nan
    for est, qv in zip(family5, q5):
        out.loc[out["estimand"] == est, "p_bh_all5_posthoc"] = qv
    out["excess_vs_null"] = out["value"] - out["null_mean"]
    first = [c for c in out.columns
             if c not in ("notes", "excess_vs_null", "p_bh_all5_posthoc")]
    out = out[first + ["excess_vs_null", "p_bh_all5_posthoc", "notes"]]
    out.to_csv(OUT / "q3_vr.csv", index=False)
    print(f"[table] q3_vr.csv rows={len(out)}")

    # contingency long table ------------------------------------------------
    cont_rows = []

    def cont(table, unit, stim_lab, resp_lab, count, expected, nrow, ncol):
        cont_rows.append({
            "table": table, "unit": unit, "stim_type": stim_lab,
            "resp_type": resp_lab, "count": int(count),
            "expected": float(expected),
            "row_pct": float(count / nrow) if nrow else np.nan,
            "row_total": int(nrow), "col_total": int(ncol),
        })

    for a, s in enumerate(TYPES):
        for b, r in enumerate(TYPES):
            cont("vr1", "trials", s, r, O_vr1[a, b], E_vr1[a, b],
                 O_vr1[a].sum(), O_vr1[:, b].sum())
    for a, s in enumerate(TYPES):
        for b, r in enumerate(["match", "no_match"]):
            cont("match_strict", "trials", s, r, O_ms[a, b], E_ms[a, b],
                 O_ms[a].sum(), O_ms[:, b].sum())
    for a, s in enumerate(TYPES):
        for b, r in enumerate(["match", "no_match"]):
            cont("match_inclusive_modflat", "trials", s, r, O_mi[a, b], E_mi[a, b],
                 O_mi[a].sum(), O_mi[:, b].sum())
    for a, s in enumerate(TYPES):
        for b, r in enumerate(ALL_RESP):
            cont("all_response_calls", "calls", s, r, O_calls[a, b], E_calls[a, b],
                 O_calls[a].sum(), O_calls[:, b].sum())
    cont_out = pd.DataFrame(cont_rows)
    cont_out.to_csv(OUT / "q3_vr_contingency.csv", index=False)
    print(f"[table] q3_vr_contingency.csv rows={len(cont_out)}")

    # console summary
    print("\nObserved tables")
    print("VR1 x stimulus (rows=stimulus):\n", O_vr1)
    print("strict match x stimulus:\n", O_ms)
    print("inclusive match x stimulus:\n", O_mi)
    print("all response calls x stimulus:\n", O_calls)
    print(f"\nchi2/V: VR1 {chi_vr1:.3f}/{V_vr1:.3f} p={p_vr1:.4f} q={q[0]:.4f}")
    print(f"        match strict {chi_ms:.3f}/{V_ms:.3f} p={p_ms:.4f} q={q[1]:.4f}")
    print(f"        match incl   {chi_mi:.3f}/{V_mi:.3f} p={p_mi:.4f}")
    print(f"overall match strict {sub['match_strict'].mean():.4f} "
          f"(null mean {null[:,3].mean():.4f}, p={p_rate:.4f})")
    print(f"call-level strict {k_strict}/{int(sub['n_calls'].sum())}="
          f"{k_strict/sub['n_calls'].sum():.4f} (null mean {null[:,4].mean():.4f}, p={p_callrate:.4f})")
    print(f"As-recorded VR sensitivity n={sens_asrec['n']}: {sens_asrec['rate']:.4f}, "
          f"p={sens_asrec['p']:.4f}")
    print(f"VocalYesNo sensitivity n={sens_vv['n']}: {sens_vv['rate']:.4f}, "
          f"p={sens_vv['p']:.4f}")
    print(f"adjusted for n_calls: LR={lr:.3f}, p={p_adj:.4f}")

    make_figure(out, cont_out, null_df)


# ---------------------------------------------------------------------------
# figure
# ---------------------------------------------------------------------------
def setup_mpl():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "font.size": 9,
            "axes.titlesize": 10,
            "axes.labelsize": 9,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 7.5,
            "legend.frameon": False,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linewidth": 0.6,
            "axes.axisbelow": True,
            "axes.edgecolor": "#4d4d4d",
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": "#4d4d4d",
            "ytick.color": "#4d4d4d",
        }
    )
    return plt


def make_figure(vr, cont, null):
    from matplotlib.colors import LinearSegmentedColormap

    plt = setup_mpl()
    import matplotlib.gridspec as gridspec

    v = vr.set_index("estimand")
    cmap = LinearSegmentedColormap.from_list("seq_blue", BLUE_RAMP)

    fig = plt.figure(figsize=(10.8, 7.8))
    gs = gridspec.GridSpec(
        2, 2, height_ratios=[1.35, 1.0], width_ratios=[1.0, 1.0],
        wspace=0.38, hspace=0.50, figure=fig,
    )
    axA = fig.add_subplot(gs[0, 0])
    axB = fig.add_subplot(gs[0, 1])
    axC = fig.add_subplot(gs[1, :])

    # ---- (a) heatmap -------------------------------------------------------
    tab = cont[(cont["table"] == "vr1")].pivot(
        index="stim_type", columns="resp_type", values="count"
    ).reindex(index=TYPES, columns=TYPES)
    nrow = tab.sum(axis=1).to_numpy()
    pct = tab.to_numpy() / nrow[:, None]
    vmax = max(0.55, float(pct.max()))
    x_edges = np.arange(4) - 0.5
    y_edges = np.arange(4) - 0.5
    im = axA.pcolormesh(
        x_edges, y_edges, pct, cmap=cmap, vmin=0, vmax=vmax,
        shading="flat", edgecolors="white", linewidth=1.0,
    )
    axA.invert_yaxis()
    for a in range(3):
        for b in range(3):
            txt = f"{int(tab.iloc[a, b])}\n{pct[a, b]*100:.0f}%"
            axA.text(
                b, a, txt, ha="center", va="center", fontsize=8.5,
                color="white" if pct[a, b] > 0.72 * vmax else INK,
            )
    axA.set_xticks(range(3))
    axA.set_xticklabels([f"{t} response" for t in TYPES])
    axA.set_yticks(range(3))
    axA.set_yticklabels([f"{s} (n={int(nrow[i])})" for i, s in enumerate(TYPES)])
    axA.set_xlabel("First response call type (VR1)")
    axA.set_ylabel("Playback stimulus type")
    axA.set_title("(a) Stimulus $\\times$ first response call\n(cell shading = row %; counts and % printed)")
    axA.grid(False)

    # ---- (b) matching rates ------------------------------------------------
    groups = []
    for s in TYPES:
        row = v.loc[f"match_rate_trial_strict_{s}"]
        groups.append((s, int(row["n"]), row))
    overall = v.loc["match_rate_trial_strict"]
    groups.append(("Overall", int(overall["n"]), overall))
    y = np.arange(len(groups))[::-1].astype(float)
    for i, (lab, nn, row) in enumerate(groups):
        yy = y[i]
        base = float(row["null_mean"])
        axB.plot([base, row["value"]], [yy, yy], color="#b9b9b9", lw=0.9, zorder=1)
        axB.plot(base, yy, marker="D", ms=4.4, mfc="white", mec=GREY,
                 mew=1.0, ls="none", zorder=2,
                 label="chance baseline" if i == 0 else None)
        axB.errorbar(
            row["value"], yy + 0.14,
            xerr=[[row["value"] - row["expID_ci_low"]], [row["expID_ci_high"] - row["value"]]],
            fmt="o", color=BLUE, ms=6.2, lw=1.6, capsize=3,
            markeredgecolor="white", markeredgewidth=0.9, zorder=3,
            label="expID cluster" if i == 0 else None,
        )
        axB.errorbar(
            row["value"], yy - 0.14,
            xerr=[[row["value"] - row["track_ci_low"]], [row["track_ci_high"] - row["value"]]],
            fmt="s", color=ORANGE, ms=5.5, lw=1.6, capsize=3,
            markeredgecolor="white", markeredgewidth=0.9, zorder=3,
            label="track cluster" if i == 0 else None,
        )
    axB.set_yticks(y)
    axB.set_yticklabels([
        f"{lab} ({int(round(row['value'] * nn))}/{nn})"
        for lab, nn, row in groups
    ])
    axB.set_xlim(0.0, 1.0)
    axB.set_xlabel("Trial-level matching rate (strict)")
    axB.set_title("(b) Matching rate vs its group-specific chance baseline")
    axB.legend(loc="lower left", handletextpad=0.4, borderaxespad=0.2)
    axB.grid(axis="y", visible=False)

    # ---- (c) permutation null ---------------------------------------------
    nulls = null[null["test"] == "match_strict_rate_sharpnull"]["statistic"].to_numpy()
    axC.hist(nulls, bins=48, color=BLUE_RAMP[1], edgecolor="white", linewidth=0.5)
    obs = float(v.loc["match_rate_trial_strict", "value"])
    pval = float(v.loc["test_match_strict_vs_chance", "p_value"])
    axC.axvline(obs, color=ORANGE, lw=2.0, label=f"observed = {obs:.3f}")
    axC.axvline(nulls.mean(), color=GREY, lw=1.1, ls="--",
                label=f"null mean = {nulls.mean():.3f}")
    axC.annotate(
        f"permutation p = {pval:.3f}",
        xy=(obs, axC.get_ylim()[1] * 0.72),
        xytext=(obs + 0.045, axC.get_ylim()[1] * 0.82),
        fontsize=8.5, color=INK,
        arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8),
    )
    axC.set_xlabel("Overall matching rate under shuffled stimulus labels")
    axC.set_ylabel("Permutation draws")
    axC.set_title(
        f"(c) Chance baseline: {len(nulls):,} label permutations "
        "(response sets and call counts held fixed)"
    )
    axC.legend(loc="upper left", handletextpad=0.4, borderaxespad=0.3)
    axC.grid(axis="x", visible=False)

    fig.suptitle(
        "Response-call types: sparse data, no differential matching by stimulus type",
        fontsize=10.5, color=INK, y=0.985,
    )
    fig.savefig(FIG / "F_vr.pdf", format="pdf", bbox_inches="tight",
                metadata={"Creator": "matplotlib"})
    plt.close(fig)
    print("[fig] wrote", FIG / "F_vr.pdf")


if __name__ == "__main__":
    main()
