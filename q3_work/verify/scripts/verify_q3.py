"""Independent verification of Q3 headline numbers.

Written from scratch for Q3-V. Does not import or call any q3_work analysis
code. All inputs are the raw Data02 CSV; committed CSVs are read only for
comparison.

Run: C:/ProgramData/Anaconda3/python.exe -I q3_work/verify/scripts/verify_q3.py
"""
from __future__ import annotations

import math
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from scipy.optimize import minimize

warnings.filterwarnings("ignore")

ROOT = Path(r"c:\Users\admin\Desktop\亚太杯\math")
RAW = ROOT / "2026APMCM_C_Q1Q3/data/raw/Data02_AfricanPenguins_playbacks_data.csv"
FIX = ROOT / "q3_work/fix"
ANA = ROOT / "q3_work/analysis"

SEP = "=" * 78


def hdr(t):
    print("\n" + SEP + "\n" + t + "\n" + SEP)


def mcnemar_exact(b, c):
    """Exact two-sided McNemar p = binomial(b; b+c, 0.5), two-sided."""
    n = b + c
    if n == 0:
        return 1.0
    return float(stats.binomtest(int(b), int(n), 0.5, alternative="two-sided").pvalue)


def bh(pvals):
    p = np.asarray(pvals, float)
    n = len(p)
    order = np.argsort(p)
    q = np.empty(n)
    prev = 1.0
    for rank in range(n - 1, -1, -1):
        i = order[rank]
        val = min(prev, p[i] * n / (rank + 1))
        q[i] = val
        prev = val
    return q


def main():
    df = pd.read_csv(RAW)
    df["expID"] = df["expID"].astype(int)
    call = df[df.Type == "call"].set_index("expID").sort_index()
    ctrl = df[df.Type == "control"].set_index("expID").sort_index()

    # ------------------------------------------------------------------
    hdr("A. DATA INTEGRITY")
    print(f"shape={df.shape}; expIDs={df.expID.nunique()}; "
          f"rows/expID max={df.groupby('expID').size().max()}")
    print("Type x CallType:", df.groupby(["Type", "CallType"]).size().to_dict())
    print("Context pairs:", call.Context.value_counts().to_dict())
    print(f"Distance levels={sorted(df.Distance.unique())}")
    print(f"Distance call mean={call.Distance.mean():.4f} "
          f"control mean={ctrl.Distance.mean():.4f}")
    print(f"Npenguins min={df.Npenguins.min()} max={df.Npenguins.max()} "
          f"median={df.Npenguins.median()} mean={df.Npenguins.mean():.4f}")
    union = ((df.HeadsUpYesNo == 1) | (df.VocalYesNo == 1) |
             (df.ApproachYesNo == 1)).astype(int)
    print("ResponseYesNo == union of 3 flags:",
          bool((union == df.ResponseYesNo).all()))
    tracks = call.PlaybackTrack.value_counts()
    print(f"call tracks={tracks.size}; per-type tracks:",
          call.groupby("CallType").PlaybackTrack.nunique().to_dict())
    print(f"trials/track min={tracks.min()} median={tracks.median()} "
          f"max={tracks.max()}")
    print("control track values:", df[df.Type == "control"].PlaybackTrack.unique())

    dd = (call.Distance - ctrl.Distance).abs()
    print(f"distance mismatch={int((dd > 0).sum())}/139; exact={int((dd == 0).sum())}; "
          f"<=10m={int((dd <= 10).sum())}; <=20m={int((dd <= 20).sum())}; "
          f"median={dd.median()} max={dd.max()}")
    print(f"call closer={int(((call.Distance - ctrl.Distance) < 0).sum())}; "
          f"farther={int(((call.Distance - ctrl.Distance) > 0).sum())}")
    nd = (call.Npenguins != ctrl.Npenguins)
    print("Npenguins mismatch expIDs:", list(nd[nd].index),
          [(int(call.loc[i, 'Npenguins']), int(ctrl.loc[i, 'Npenguins']))
           for i in nd[nd].index])
    voc = df[(df.VocalYesNo == 0) & (df.VocalNcalls >= 1)]
    print("VocalYesNo=0 & VocalNcalls>=1:", list(voc.expID),
          voc[["Type", "VocalNcalls", "VocalLatency"]].values.tolist())
    app = df[(df.ApproachYesNo == 0) & df.ApproachLatency.notna()]
    print("ApproachYesNo=0 & latency present:", list(app.expID),
          app[["Type", "CallType", "ApproachLatency"]].values.tolist())
    hu60 = df[(df.Type == "call") & (df.HeadsUpYesNo == 1) &
              (df.HeadsUpDuration == 60)]
    ap60 = df[(df.Type == "call") & (df.ApproachYesNo == 1) &
              (df.ApproachDuration == 60)]
    print(f"60s ceiling call: headsup {len(hu60)}/{int(((df.Type=='call')&(df.HeadsUpYesNo==1)).sum())}, "
          f"approach {len(ap60)}/{int(((df.Type=='call')&(df.ApproachYesNo==1)).sum())}")
    print("max HeadUpDuration/ApproachDuration:",
          df.HeadsUpDuration.max(), df.ApproachDuration.max())
    print("HeadsUpLatency zeros:", int((df.HeadsUpLatency == 0).sum()),
          "call zeros:", int(((df.Type == 'call') & (df.HeadsUpLatency == 0)).sum()))

    # ------------------------------------------------------------------
    hdr("B. RESPONSE RATES AND EXACT McNEMAR")
    rows = []
    rate_csv = pd.read_csv(FIX / "q3_rate_v2.csv").set_index("behavior")
    for beh, col in [("any", "ResponseYesNo"), ("headsup", "HeadsUpYesNo"),
                     ("vocal", "VocalYesNo"), ("approach", "ApproachYesNo")]:
        yc = call[col].values
        yk = ctrl[col].values
        b = int(((yc == 1) & (yk == 0)).sum())
        c = int(((yc == 0) & (yk == 1)).sum())
        p = mcnemar_exact(b, c)
        rc, rk = yc.mean(), yk.mean()
        rows.append((beh, int(yc.sum()), int(yk.sum()), rc, rk, rc - rk, b, c, p,
                     rate_csv.loc[beh, "p_mcnemar"]))
        print(f"{beh:9s} call {int(yc.sum())}/139={rc:.6f} ctrl {int(yk.sum())}/139={rk:.6f} "
              f"RD={rc-rk:+.6f} b={b} c={c} p={p:.6e} "
              f"(csv p={rate_csv.loc[beh,'p_mcnemar']:.6e})")
    print("max |p - csv|:", max(abs(r[8] - r[9]) for r in rows))
    print("max |RD - csv|:",
          max(abs(r[5] - (rate_csv.loc[r[0], 'diff'])) for r in rows))

    # ------------------------------------------------------------------
    hdr("C. CLUSTER-ROBUST LOGIT: pooled Type OR and CallType")
    f_pool = "ResponseYesNo ~ C(Type, Treatment(reference='control')) + C(Context, Treatment(reference='after')) + Distance + Npenguins"
    m_pool = smf.logit(f_pool, data=df).fit(
        disp=0, cov_type="cluster", cov_kwds={"groups": df.expID}, maxiter=200)
    term = [t for t in m_pool.params.index if t.startswith("C(Type")][0]
    ci = m_pool.conf_int().loc[term]
    print(f"Type=call OR={math.exp(m_pool.params[term]):.6f} "
          f"CI=[{math.exp(ci[0]):.6f},{math.exp(ci[1]):.6f}] p={m_pool.pvalues[term]:.6e}")
    print("Context commuting OR=%.6f p=%.6f" % (
        math.exp(m_pool.params["C(Context, Treatment(reference='after'))[T.commuting]"]),
        m_pool.pvalues["C(Context, Treatment(reference='after'))[T.commuting]"]))
    print("Distance OR=%.6f p=%.6f; Npenguins OR=%.6f p=%.6f" % (
        math.exp(m_pool.params["Distance"]), m_pool.pvalues["Distance"],
        math.exp(m_pool.params["Npenguins"]), m_pool.pvalues["Npenguins"]))

    df["CallType4"] = df["CallType"]
    f_ct = ("ResponseYesNo ~ C(CallType4, Treatment(reference='control')) + "
            "C(Context, Treatment(reference='after')) + Distance + Npenguins")
    m_ct = smf.logit(f_ct, data=df).fit(
        disp=0, cov_type="cluster", cov_kwds={"groups": df.expID}, maxiter=200)
    for lv in ["flat", "mod", "tv"]:
        t = f"C(CallType4, Treatment(reference='control'))[T.{lv}]"
        ci = m_ct.conf_int().loc[t]
        print(f"{lv} vs control OR={math.exp(m_ct.params[t]):.6f} "
              f"[{math.exp(ci[0]):.6f},{math.exp(ci[1]):.6f}] p={m_ct.pvalues[t]:.3e}")
    R = np.zeros((2, len(m_ct.params)))
    names = list(m_ct.params.index)
    fname = "C(CallType4, Treatment(reference='control'))[T.flat]"
    mname = "C(CallType4, Treatment(reference='control'))[T.mod]"
    tname = "C(CallType4, Treatment(reference='control'))[T.tv]"
    R[0, names.index(mname)] = 1
    R[0, names.index(fname)] = -1
    R[1, names.index(tname)] = 1
    R[1, names.index(fname)] = -1
    w = m_ct.wald_test(R, scalar=True)
    print(f"within-call 2df Wald (mod=flat, tv=flat): chi2={w.statistic:.6f} df={w.df_denom} p={w.pvalue:.6f}")

    # call-only within-call test (no control arm), flat reference
    call_lt = call.reset_index()
    f_co = "ResponseYesNo ~ C(CallType, Treatment(reference='flat'))"
    m_co = smf.logit(f_co, data=call_lt).fit(
        disp=0, cov_type="cluster", cov_kwds={"groups": call_lt.expID}, maxiter=200)
    wc = m_co.wald_test("(C(CallType, Treatment(reference='flat'))[T.mod] = 0), "
                        "(C(CallType, Treatment(reference='flat'))[T.tv] = 0)",
                        scalar=True)
    print(f"call-only CallType 2df Wald: chi2={wc.statistic:.6f} p={wc.pvalue:.6f}")

    # ------------------------------------------------------------------
    hdr("D. EXACT McNEMAR FOR COMBINATIONS")
    combo = pd.DataFrame({
        "HU": call.HeadsUpYesNo.values, "VO": call.VocalYesNo.values,
        "AP": call.ApproachYesNo.values}, index=call.index)
    combok = pd.DataFrame({
        "HU": ctrl.HeadsUpYesNo.values, "VO": ctrl.VocalYesNo.values,
        "AP": ctrl.ApproachYesNo.values}, index=ctrl.index)
    combo_csv = pd.read_csv(FIX / "q3_combo_v2.csv").set_index("combination")
    names8 = ["C000", "C100", "C010", "C001", "C110", "C101", "C011", "C111"]
    maps = {"C000": (0, 0, 0), "C100": (1, 0, 0), "C010": (0, 1, 0),
            "C001": (0, 0, 1), "C110": (1, 1, 0), "C101": (1, 0, 1),
            "C011": (0, 1, 1), "C111": (1, 1, 1)}
    csv_name = {"C000": "HU0_VO0_AP0", "C100": "HU1_VO0_AP0",
                "C010": "HU0_VO1_AP0", "C001": "HU0_VO0_AP1",
                "C110": "HU1_VO1_AP0", "C101": "HU1_VO0_AP1",
                "C011": "HU0_VO1_AP1", "C111": "HU1_VO1_AP1"}
    got = {}
    for nm in names8:
        hu, vo, ap = maps[nm]
        a = ((combo.HU == hu) & (combo.VO == vo) & (combo.AP == ap)).values
        b_ = ((combok.HU == hu) & (combok.VO == vo) & (combok.AP == ap)).values
        bb = int((a & ~b_).sum())
        cc = int((~a & b_).sum())
        p = mcnemar_exact(bb, cc)
        got[nm] = p
        print(f"{nm}: call n={int(a.sum())} ctrl n={int(b_.sum())} b={bb} c={cc} "
              f"p={p:.6e} (csv {combo_csv.loc[csv_name[nm],'p_exact']:.6e})")
    print("BH over 8 (independent):",
          {nm: f"{q:.4e}" for nm, q in zip(names8, bh([got[n] for n in names8]))})
    print("csv p_bh:",
          combo_csv.loc[[csv_name[n] for n in names8], "p_bh"].to_dict())

    # ------------------------------------------------------------------
    hdr("E. GAMMA DURATION MODELS")
    hue = df[(df.HeadsUpYesNo == 1)].copy()
    print(f"heads-up responders n={len(hue)}, clusters={hue.expID.nunique()}")
    g1 = smf.glm("HeadsUpDuration ~ C(CallType4, Treatment(reference='control')) + Distance + Npenguins",
                 data=hue, family=sm.families.Gamma(sm.families.links.Log())).fit(
        cov_type="cluster", cov_kwds={"groups": hue.expID}, maxiter=200)
    phi1 = float(np.sum(g1.resid_pearson ** 2) / g1.df_resid)
    print(f"heads-up Gamma phi(Pearson)={phi1:.4f}")
    for lv in ["flat", "mod", "tv"]:
        t = f"C(CallType4, Treatment(reference='control'))[T.{lv}]"
        ci = g1.conf_int().loc[t]
        print(f"  {lv} x={math.exp(g1.params[t]):.4f} "
              f"[{math.exp(ci[0]):.4f},{math.exp(ci[1]):.4f}] p={g1.pvalues[t]:.5f}")
    for v in ["Distance", "Npenguins"]:
        ci = g1.conf_int().loc[v]
        print(f"  {v} x={math.exp(g1.params[v]):.4f} "
              f"[{math.exp(ci[0]):.4f},{math.exp(ci[1]):.4f}] p={g1.pvalues[v]:.5f}")
    hue60 = hue[hue.HeadsUpDuration < 60]
    g1b = smf.glm("HeadsUpDuration ~ C(CallType4, Treatment(reference='control')) + Distance + Npenguins",
                  data=hue60, family=sm.families.Gamma(sm.families.links.Log())).fit(
        cov_type="cluster", cov_kwds={"groups": hue60.expID}, maxiter=200)
    tm = "C(CallType4, Treatment(reference='control'))[T.mod]"
    tt = "C(CallType4, Treatment(reference='control'))[T.tv]"
    print(f"  excl60 n={len(hue60)}; mod={math.exp(g1b.params[tm]):.4f} "
          f"p={g1b.pvalues[tm]:.4f}; tv={math.exp(g1b.params[tt]):.4f} "
          f"p={g1b.pvalues[tt]:.4f}")

    ape = df[(df.ApproachYesNo == 1)].copy()
    print(f"approach responders n={len(ape)}, clusters={ape.expID.nunique()}")
    g2 = smf.glm("ApproachDuration ~ C(CallType, Treatment(reference='flat')) + Distance + Npenguins",
                 data=ape, family=sm.families.Gamma(sm.families.links.Log())).fit(
        cov_type="cluster", cov_kwds={"groups": ape.expID}, maxiter=200)
    phi2 = float(np.sum(g2.resid_pearson ** 2) / g2.df_resid)
    for lv in ["mod", "tv"]:
        t = f"C(CallType, Treatment(reference='flat'))[T.{lv}]"
        ci = g2.conf_int().loc[t]
        print(f"  {lv} x={math.exp(g2.params[t]):.4f} "
              f"[{math.exp(ci[0]):.4f},{math.exp(ci[1]):.4f}] p={g2.pvalues[t]:.5f}")
    print(f"  approach phi(Pearson)={phi2:.4f}")
    ape60 = ape[ape.ApproachDuration < 60]
    g2b = smf.glm("ApproachDuration ~ C(CallType, Treatment(reference='flat')) + Distance + Npenguins",
                  data=ape60, family=sm.families.Gamma(sm.families.links.Log())).fit(
        cov_type="cluster", cov_kwds={"groups": ape60.expID}, maxiter=200)
    t = "C(CallType, Treatment(reference='flat'))[T.tv]"
    print(f"  excl60 n={len(ape60)}; tv x={math.exp(g2b.params[t]):.4f} "
          f"[{math.exp(g2b.conf_int().loc[t,0]):.4f},{math.exp(g2b.conf_int().loc[t,1]):.4f}] "
          f"p={g2b.pvalues[t]:.5f}")

    # ------------------------------------------------------------------
    hdr("F. CORRECTED CONDITIONAL LATENCY MEDIANS (YesNo==1)")
    lat_csv = pd.read_csv(FIX / "q3_latency_v2.csv")
    recs = []
    for beh, yn, col in [("headsup", "HeadsUpYesNo", "HeadsUpLatency"),
                         ("vocal", "VocalYesNo", "VocalLatency"),
                         ("approach", "ApproachYesNo", "ApproachLatency")]:
        sub = call[call[yn] == 1]
        for (ct, ctx), g in sub.groupby(["CallType", "Context"]):
            recs.append((beh, ct, ctx, len(g), int(g[col].notna().sum()),
                         float(g[col].median())))
    mine = pd.DataFrame(recs, columns=["behavior", "call_type", "context",
                                       "n_trials", "n_lat", "median_mine"])
    merged = lat_csv.merge(mine, on=["behavior", "call_type", "context"],
                           suffixes=("_csv", "_mine"))
    print(f"cells compared={len(merged)} of {len(lat_csv)}")
    print("max |median diff| =",
          float((merged.median_latency - merged.median_mine).abs().max()))
    bad = merged[(merged.median_latency - merged.median_mine).abs() > 1e-9]
    print("mismatching cells:\n", bad[["behavior", "call_type", "context",
                                       "n_events", "n_lat", "median_latency",
                                       "median_mine"]].to_string())
    tot = merged.groupby("behavior")[["n_events", "n_lat"]].sum()
    print("event totals:", tot.to_dict())
    for key in [("approach", "tv", "after"), ("approach", "flat", "after"),
                ("vocal", "tv", "after")]:
        r = merged[(merged.behavior == key[0]) & (merged.call_type == key[1]) &
                   (merged.context == key[2])]
        print(f"  {key}: csv median={float(r.median_latency.iloc[0])} "
              f"n={int(r.n_events.iloc[0])}; legacy-era median in notes: see text")

    # ------------------------------------------------------------------
    hdr("G. WEIBULL AFT FULL FIT (conditional on HeadsUpYesNo==1)")
    aft = call[call.HeadsUpYesNo == 1].copy()
    t = aft.HeadsUpLatency.astype(float).values.copy()
    t[t == 0] = 0.5
    aft["logt"] = np.log(t)
    x = np.column_stack([
        np.ones(len(aft)),
        (aft.CallType == "mod").astype(float),
        (aft.CallType == "tv").astype(float),
        aft.Distance.astype(float) / 100.0,
        aft.Npenguins.astype(float),
    ])

    def negll(par):
        beta, ls = par[:5], par[5]
        sigma = math.exp(ls)
        z = (aft.logt.values - x @ beta) / sigma
        return -np.sum(-math.log(sigma) + z - np.exp(z))

    res = minimize(negll, np.r_[np.zeros(5), math.log(0.7)], method="L-BFGS-B")
    beta, sigma = res.x[:5], math.exp(res.x[5])
    print(f"converged={res.success}; sigma={sigma:.6f} (target 0.704788)")
    print("beta=", np.round(beta, 6))
    for ct in ["flat", "mod", "tv"]:
        vals = []
        for d in [50, 100, 150]:
            xx = np.array([1.0, 1.0 * (ct == "mod"), 1.0 * (ct == "tv"),
                           d / 100.0, 8.0])
            vals.append(math.exp(xx @ beta) * (math.log(2) ** sigma))
        print(f"  {ct}: full-fit medians 50/100/150 = " +
              " / ".join(f"{v:.4f}" for v in vals))
    pred = pd.read_csv(FIX / "q3_pred_v2.csv")
    print("q3_pred_v2 median_fullfit:")
    print(pred[["call_type", "distance_m", "latency_median", "median_fullfit",
                "n_trials", "n_events", "zero_event"]].to_string(index=False))

    # ------------------------------------------------------------------
    hdr("H. VR STRICT MATCH AND BH")
    vrcols = [f"VR{i}" for i in range(1, 20)]
    cdf = call.copy()
    cdf["has_vr"] = cdf[vrcols].notna().any(axis=1)
    prim = cdf[(cdf.ResponseYesNo == 1) & cdf.has_vr]
    print(f"primary VR trials: {len(prim)}")
    hits = []
    for _, r in prim.iterrows():
        vals = set(str(r[c]) for c in vrcols if pd.notna(r[c]))
        hits.append(1 if r.CallType in vals else 0)
    print(f"strict match = {sum(hits)}/{len(hits)} = {sum(hits)/len(hits):.6f}")
    inc = []
    for _, r in prim.iterrows():
        vals = set(str(r[c]) for c in vrcols if pd.notna(r[c]))
        ok = r.CallType in vals or ("modflat" in vals and r.CallType in ("flat", "mod"))
        inc.append(1 if ok else 0)
    print(f"inclusive match = {sum(inc)}/{len(inc)} = {sum(inc)/len(inc):.6f}")
    # group rates
    for ct in ["flat", "mod", "tv"]:
        n = int((prim.CallType == ct).sum())
        k = int(sum(h for h, x in zip(hits, prim.CallType) if x == ct))
        print(f"  {ct}: {k}/{n} = {k/n:.6f}")
    # own sharp-null permutation for the overall strict rate
    rng = np.random.default_rng(20261129)
    stim = prim.CallType.values.copy()
    resp_sets = []
    for _, r in prim.iterrows():
        resp_sets.append(set(str(r[c]) for c in vrcols if pd.notna(r[c])))
    def stat(labels):
        return np.mean([1.0 if lab in s else 0.0
                        for lab, s in zip(labels, resp_sets)])
    obs = stat(stim)
    B = 20000
    null = np.empty(B)
    for i in range(B):
        null[i] = stat(rng.permutation(stim))
    p_perm = (1 + int((null >= obs).sum())) / (B + 1)
    print(f"sharp-null mean={null.mean():.6f} q95={np.quantile(null, .95):.6f} "
          f"obs={obs:.6f} one-sided p={p_perm:.6f} (csv 0.030698)")
    vr = pd.read_csv(ANA / "q3_vr.csv").set_index("estimand")
    p5 = [
        float(vr.loc["test_vr1_stimulus_association", "p_value"]),
        float(vr.loc["test_match_strict_stimulus_association", "p_value"]),
        float(vr.loc["test_match_inclusive_stimulus_association", "p_value"]),
        float(vr.loc["test_match_strict_vs_chance", "p_value"]),
        float(vr.loc["test_match_strict_calllevel_vs_chance", "p_value"]),
    ]
    print("5 permutation p:", [f"{v:.6f}" for v in p5])
    print("BH over 5:", [f"{v:.6f}" for v in bh(p5)])
    print("csv post-hoc BH strict-vs-chance:",
          float(vr.loc["test_match_strict_vs_chance", "p_bh_all5_posthoc"]))

    # ------------------------------------------------------------------
    hdr("I. MISC CROSS-CHECKS: presp grid, combo pred, hurdle")
    presp = pd.read_csv(FIX / "q3_presp_v2.csv")
    sel = presp[(presp.context == "all") & (presp.distance_m.isin([50, 100, 150]))]
    print(sel[["call_type", "distance_m", "p_resp"]].to_string(index=False))
    print("grid distances:", sorted(presp.distance_m.unique()))
    cp = pd.read_csv(ANA / "q3_combo_pred.csv")
    print("combo_pred marginal_standardized (control/flat/tv, C000 & C100):")
    print(cp[(cp.prob_type == "marginal_standardized") &
             (cp.combo.isin(["C000", "C100"])) &
             (cp.call_type.isin(["control", "flat", "tv"]))][
                 ["call_type", "combo", "prob", "observed_prob"]].to_string(index=False))


if __name__ == "__main__":
    main()
