"""Independent playback-track cluster bootstrap (Q3-V).

Estimands: 4 paired response-rate differences, pooled Type OR, and
P(no response) in each arm.  expID bootstrap vs track bootstrap
(resample the 28 call tracks, carrying matched controls).  DE = var_track /
var_expID (log scale for the OR).  Own seeds; does not use the authors' code.
"""
from __future__ import annotations

import math
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

warnings.filterwarnings("ignore")

ROOT = Path(r"c:\Users\admin\Desktop\亚太杯\math")
RAW = ROOT / "2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv"
OUT = ROOT / "q3_work/analysis/q3_cluster_sensitivity.csv"

FORMULA = ("ResponseYesNo ~ C(Type, Treatment(reference='control')) + "
           "C(Context, Treatment(reference='after')) + Distance + Npenguins")
BEH = {"any": "ResponseYesNo", "headsup": "HeadsUpYesNo",
       "vocal": "VocalYesNo", "approach": "ApproachYesNo"}


def fit_or(frame):
    m = smf.logit(FORMULA, data=frame).fit(disp=0, maxiter=200)
    key = [k for k in m.params.index if k.startswith("C(Type")][0]
    return math.exp(m.params[key])


def frame_for(call, ctrl, pos):
    c = call.iloc[pos]
    k = ctrl.iloc[pos]
    return pd.DataFrame({
        "ResponseYesNo": np.r_[c.ResponseYesNo.values, k.ResponseYesNo.values].astype(int),
        "Type": np.r_[np.full(len(c), "call"), np.full(len(k), "control")],
        "Context": np.r_[c.Context.values, k.Context.values],
        "Distance": np.r_[c.Distance.values, k.Distance.values].astype(float),
        "Npenguins": np.r_[c.Npenguins.values, k.Npenguins.values].astype(float),
    })


def main():
    df = pd.read_csv(RAW)
    call = df[df.Type == "call"].set_index("expID").sort_index()
    ctrl = df[df.Type == "control"].set_index("expID").sort_index()
    n = len(call)
    tracks = sorted(call.PlaybackTrack.unique())
    assert len(tracks) == 28 and "control" not in tracks
    members = [np.where(call.PlaybackTrack.values == t)[0] for t in tracks]
    print("tracks:", len(tracks), "sizes:", [len(m) for m in members])

    yc = {b: call[c].values.astype(float) for b, c in BEH.items()}
    yk = {b: ctrl[c].values.astype(float) for b, c in BEH.items()}
    nc = ((call.HeadsUpYesNo == 0) & (call.VocalYesNo == 0) &
          (call.ApproachYesNo == 0)).values.astype(float)
    nk = ((ctrl.HeadsUpYesNo == 0) & (ctrl.VocalYesNo == 0) &
          (ctrl.ApproachYesNo == 0)).values.astype(float)

    B = 1000
    rng_e = np.random.default_rng(777)
    rng_t = np.random.default_rng(888)
    res = {}
    for kind, rng in [("expID", rng_e), ("track", rng_t)]:
        r = {k: np.full(B, np.nan) for k in list(BEH) + ["p_none_call",
                                                          "p_none_ctrl", "or"]}
        fails = 0
        for b in range(B):
            if kind == "expID":
                pos = rng.integers(0, n, n)
            else:
                picks = rng.integers(0, len(tracks), len(tracks))
                pos = np.concatenate([members[k] for k in picks])
            for beh in BEH:
                r[beh][b] = yc[beh][pos].mean() - yk[beh][pos].mean()
            r["p_none_call"][b] = nc[pos].mean()
            r["p_none_ctrl"][b] = nk[pos].mean()
            try:
                r["or"][b] = fit_or(frame_for(call, ctrl, pos))
            except Exception:
                fails += 1
        print(f"{kind}: {fails}/{B} OR failures")
        res[kind] = r

    csv = pd.read_csv(OUT).set_index("estimand")
    keymap = {"any": "response_rate_diff_any",
              "headsup": "response_rate_diff_headsup",
              "vocal": "response_rate_diff_vocal",
              "approach": "response_rate_diff_approach",
              "p_none_call": "p_none_call", "p_none_ctrl": "p_none_control",
              "or": "pooled_type_or_any"}
    print(f"\n{'estimand':22s} {'DE_mine':>9s} {'DE_csv':>9s} "
          f"{'sd_expID':>10s} {'sd_track':>10s} {'ci_track_mine':>24s} {'ci_track_csv':>24s}")
    for k, name in keymap.items():
        xe = res["expID"][k]
        xt = res["track"][k]
        if k == "or":
            ve = np.nanvar(np.log(xe), ddof=1)
            vt = np.nanvar(np.log(xt), ddof=1)
            ci_t = np.exp(np.nanpercentile(np.log(xt), [2.5, 97.5]))
        else:
            ve = np.nanvar(xe, ddof=1)
            vt = np.nanvar(xt, ddof=1)
            ci_t = np.nanpercentile(xt, [2.5, 97.5])
        de = vt / ve
        row = csv.loc[name]
        print(f"{name:22s} {de:9.4f} {row.design_effect:9.4f} "
              f"{math.sqrt(ve):10.5f} {math.sqrt(vt):10.5f} "
              f"[{ci_t[0]:.4f},{ci_t[1]:.4f}]".ljust(60) +
              f" [{row.track_ci_low:.4f},{row.track_ci_high:.4f}]")
    des = []
    for k in keymap:
        xe, xt = res["expID"][k], res["track"][k]
        if k == "or":
            des.append(np.nanvar(np.log(xt), ddof=1) / np.nanvar(np.log(xe), ddof=1))
        else:
            des.append(np.nanvar(xt, ddof=1) / np.nanvar(xe, ddof=1))
    print(f"\nDE range mine = {min(des):.4f} .. {max(des):.4f}")
    print("DE range csv  = 0.5447 .. 1.1257")


if __name__ == "__main__":
    main()
