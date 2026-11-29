"""Q3-B Task B: response-intensity models, conditional on responding.

VocalNcalls            : negative-binomial (NB2) log-link, IRR
HeadsUpDuration        : Gamma GLM log-link, mean multiplier (log-normal sensitivity)
ApproachDuration       : Gamma GLM log-link, mean multiplier (log-normal sensitivity)

All models condition on the corresponding response flag; no non-responder is
coded as zero.  Cluster-robust SE by expID throughout.

Outputs:
  q3_intensity.csv        effects (IRR / multiplier) with 95% CI, p, BH q
  q3_intensity_fit.csv    per-model diagnostics (alpha, dispersion, LR, n)
  q3_intensity_checks.csv zero / ceiling / inconsistency audit
  q3_intensity_pred.csv   observed vs model-predicted group means
  figures/F_intensity.pdf
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from scipy.stats import chi2
import statsmodels.api as sm
import statsmodels.formula.api as smf

from q3_common import (
    PALETTE, INK, INK2, CONTROL_GRAY, SEED, OUT, FIG, ensure_dirs,
    load_data, clean_term, bh, setup_mpl, save_pdf, fmt_rrr,
)
import sci_style  # noqa: E402  (style path inserted by q3_common)

warnings.filterwarnings("ignore")
ensure_dirs()

F_VOCAL = "VocalNcalls ~ C(CallType4, Treatment(reference='control')) + Distance + Npenguins"
F_VOCAL_CALL = "VocalNcalls ~ C(CallType, Treatment(reference='flat')) + Distance + Npenguins"
F_HU = "HeadsUpDuration ~ C(CallType4, Treatment(reference='control')) + Distance + Npenguins"
F_HU_CALL = "HeadsUpDuration ~ C(CallType, Treatment(reference='flat')) + Distance + Npenguins"
F_HU_LOG = "np.log(HeadsUpDuration) ~ C(CallType4, Treatment(reference='control')) + Distance + Npenguins"
F_AP = "ApproachDuration ~ C(CallType, Treatment(reference='flat')) + Distance + Npenguins"
F_AP_LOG = "np.log(ApproachDuration) ~ C(CallType, Treatment(reference='flat')) + Distance + Npenguins"


# ---------------------------------------------------------------------------
def effect_table(res, model, outcome, effect_type, n_events, note,
                 has_control, data, definition, drop_alpha=True, use_t=False):
    rows = []
    for term in res.params.index:
        if term == "Intercept" or (drop_alpha and term == "alpha"):
            continue
        lab = clean_term(term)
        if lab in ("flat", "mod", "tv"):
            if has_control:
                tname = f"{lab}_vs_control"
                group = "Type (call vs control)"
                scale = "vs control"
            else:
                tname = f"{lab}_vs_flat"
                group = "CallType (within call)"
                scale = "vs flat"
        elif lab in ("commuting", "searching"):
            tname, group, scale = f"{lab}_vs_after", "Context", "vs after"
        elif lab == "Distance":
            tname, group, scale = "Distance", "Distance", "per 10 m"
        elif lab == "Npenguins":
            tname, group, scale = "Npenguins", "Npenguins", "per penguin"
        else:
            continue
        mult = 10.0 if lab == "Distance" else 1.0
        b = float(res.params[term]) * mult
        se = float(res.bse[term]) * mult
        p = float(res.pvalues[term])
        rows.append({
            "model": model, "outcome": outcome, "definition": definition,
            "term": tname, "term_group": group, "scale": scale,
            "effect_type": effect_type,
            "effect": float(np.exp(b)),
            "ci_low": float(np.exp(b - 1.96 * se)),
            "ci_high": float(np.exp(b + 1.96 * se)),
            "p_value": p,
            "n_obs": int(res.nobs), "n_events": int(n_events),
            "n_clusters": int(data["expID"].nunique()),
            "note": note,
        })
    out = pd.DataFrame(rows)
    out["p_bh"] = bh(out["p_value"].to_numpy())
    return out


def cluster_n(res, data):
    # groups were passed in cov_kwds; recompute from the analysis frame
    return int(data["expID"].nunique())


def fit_nb(formula, data, outcome, model, note):
    groups = data["expID"].to_numpy()
    m = smf.negativebinomial(formula, data=data).fit(
        cov_type="cluster", cov_kwds={"groups": groups}, disp=0, maxiter=1500)
    # Poisson reference for overdispersion
    mp = smf.poisson(formula, data=data).fit(disp=0)
    mu = mp.predict(data).to_numpy(float)
    y = data[outcome].to_numpy(float)
    disp = float(np.sum((y - mu) ** 2 / mu) / (len(y) - len(mp.params)))
    lr = 2.0 * (m.llf - mp.llf)
    p_lr = float(0.5 * chi2.sf(max(lr, 0.0), 1))   # boundary-corrected
    fit = {
        "model": model, "outcome": outcome, "family": "negative binomial (NB2, log link)",
        "formula": formula, "n_obs": int(len(data)),
        "n_clusters": int(data["expID"].nunique()),
        "n_events": int(len(data)),
        "n_zeros": int((y == 0).sum()),
        "n_at_ceiling": 0,
        "alpha": float(m.params["alpha"]),
        "alpha_se": float(m.bse["alpha"]),
        "phi": np.nan,
        "poisson_dispersion": disp,
        "lr_nb_vs_poisson": float(lr),
        "p_lr": p_lr,
        "loglik": float(m.llf), "aic": float(m.aic), "bic": float(m.bic),
        "converged": bool(m.mle_retvals.get("converged", True)),
        "note": note,
    }
    return m, fit


def fit_gamma(formula, data, outcome, model, note):
    groups = data["expID"].to_numpy()
    m = smf.glm(formula, data=data,
                family=sm.families.Gamma(sm.families.links.Log())).fit(
        cov_type="cluster", cov_kwds={"groups": groups}, disp=0, maxiter=500)
    fit = {
        "model": model, "outcome": outcome, "family": "Gamma GLM (log link)",
        "formula": formula, "n_obs": int(len(data)),
        "n_clusters": int(data["expID"].nunique()),
        "n_events": int(len(data)),
        "n_zeros": int((data[outcome].to_numpy(float) == 0).sum()),
        "n_at_ceiling": int((data[outcome].to_numpy(float) == 60).sum()),
        "alpha": np.nan, "alpha_se": np.nan,
        "phi": float(m.scale),
        "poisson_dispersion": np.nan,
        "lr_nb_vs_poisson": np.nan, "p_lr": np.nan,
        "loglik": float(m.llf), "aic": float(m.aic), "bic": float(m.bic),
        "converged": bool(m.converged),
        "note": note,
    }
    return m, fit


def fit_lognormal(formula, data, outcome, model, note):
    groups = data["expID"].to_numpy()
    m = smf.ols(formula, data=data).fit(
        cov_type="cluster", cov_kwds={"groups": groups}, use_t=False)
    sigma = float(np.sqrt(m.mse_resid))
    fit = {
        "model": model, "outcome": outcome, "family": "log-normal OLS",
        "formula": formula, "n_obs": int(len(data)),
        "n_clusters": int(data["expID"].nunique()),
        "n_events": int(len(data)),
        "n_zeros": int((data[outcome].to_numpy(float) == 0).sum()),
        "n_at_ceiling": int((data[outcome].to_numpy(float) == 60).sum()),
        "alpha": np.nan, "alpha_se": np.nan,
        "phi": sigma ** 2,
        "poisson_dispersion": np.nan,
        "lr_nb_vs_poisson": np.nan, "p_lr": np.nan,
        "loglik": float(m.llf), "aic": float(m.aic), "bic": float(m.bic),
        "converged": True,
        "note": note + f"; residual sigma={sigma:.3f}; R2={m.rsquared:.3f}; "
                          "exp(beta) is a median multiplier",
    }
    return m, fit


def intensity_checks(d, resp_v, resp_v_plus, resp_h, resp_a):
    bad = d[(d["VocalYesNo"] == 0) & (d["VocalNcalls"] >= 1)]
    ap_bad = d[(d["ApproachYesNo"] == 0) & (d["ApproachLatency"].notna())]
    rows = [
        ("vocal_responders", len(resp_v),
         "VocalYesNo=1; all VocalNcalls>=1"),
        ("vocal_zeros_among_responders", int((resp_v["VocalNcalls"] == 0).sum()),
         "none: counts are strictly positive by construction"),
        ("vocal_inconsistent_flag0_but_ncalls", len(bad),
         "VocalYesNo=0 but VocalNcalls>=1; excluded from primary, included in sensitivity"),
        ("vocal_control_responders", int((resp_v["Type"] == "control").sum()),
         "very small control cell; call-vs-control IRRs are imprecise"),
        ("vocal_plus_sensitivity_n", len(resp_v_plus),
         "primary responders plus the 4 inconsistent rows = legacy latency definition"),
        ("headsup_responders", len(resp_h), "HeadsUpYesNo=1; legacy latency set is identical"),
        ("headsup_zeros_among_responders", int((resp_h["HeadsUpDuration"] == 0).sum()),
         "none"),
        ("headsup_at_60s", int((resp_h["HeadsUpDuration"] == 60).sum()),
         "4/55 call + 0/13 control; possible observation ceiling"),
        ("headsup_at_60s_call", int(((resp_h["Type"] == "call") &
                                    (resp_h["HeadsUpDuration"] == 60)).sum()),
         "4/55 call responders at exactly 60 s"),
        ("headsup_control_responders", int((resp_h["Type"] == "control").sum()),
         "control cell is small"),
        ("approach_responders", len(resp_a), "ApproachYesNo=1; all call trials"),
        ("approach_control_responders", int((resp_a["Type"] == "control").sum()),
         "structural zero: no control approach"),
        ("approach_zeros_among_responders", int((resp_a["ApproachDuration"] == 0).sum()),
         "none"),
        ("approach_at_60s", int((resp_a["ApproachDuration"] == 60).sum()),
         "7/23 call responders at exactly 60 s; sensitivity excludes these"),
        ("approach_legacy_extra_zero_duration", len(ap_bad),
         "latency non-missing adds 5 ApproachYesNo=0 rows with ApproachDuration=0; "
         "a duration model cannot use them without treating no-response as zero"),
        ("vocal_legacy_extra_positive", len(bad),
         "the 4 extra vocal rows all have VocalNcalls>=1; legacy latency set = plus model"),
    ]
    out = pd.DataFrame(rows, columns=["check", "n", "detail"])
    out.to_csv(OUT / "q3_intensity_checks.csv", index=False)
    print(f"[B0] q3_intensity_checks.csv {len(out)} rows")
    print("     inconsistent rows:",
          bad[["expID", "Type", "CallType", "VocalNcalls"]].to_dict("records"))
    return out


def responder_definition_table(d):
    specs = [("vocal", "VocalYesNo", "VocalLatency", "VocalNcalls"),
             ("heads_up", "HeadsUpYesNo", "HeadsUpLatency", "HeadsUpDuration"),
             ("approach", "ApproachYesNo", "ApproachLatency", "ApproachDuration")]
    rows = []
    for beh, flag, lat, outcome in specs:
        yn = d[flag] == 1
        lm = d[lat].notna()
        extra = d[lm & ~yn]
        rows.append({
            "behavior": beh,
            "corrected_definition": f"{flag}==1",
            "legacy_definition": f"{lat} not missing",
            "yesno_n": int(yn.sum()),
            "latency_n": int(lm.sum()),
            "extra_by_latency_n": int(len(extra)),
            "extra_zero_outcome_n": int((extra[outcome] == 0).sum()) if len(extra) else 0,
            "extra_positive_outcome_n": int((extra[outcome] > 0).sum()) if len(extra) else 0,
            "missed_by_latency_n": int((yn & ~lm).sum()),
            "extra_ids": ",".join(str(x) for x in extra["expID"].tolist()),
            "note": {
                "vocal": "legacy latency set equals the plus-inconsistent sensitivity "
                         "(n=85); all 4 extra rows have VocalNcalls>=1",
                "heads_up": "legacy and corrected sets are identical (n=68)",
                "approach": "legacy latency set adds 5 non-responders with "
                            "ApproachDuration=0; not usable for a duration model",
            }[beh],
        })
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "q3_responder_definition.csv", index=False)
    print(f"[B0] q3_responder_definition.csv {len(out)} rows")
    return out


# ---------------------------------------------------------------------------
def main():
    d = load_data()
    resp_v = d[d["VocalYesNo"] == 1].copy()
    resp_v_plus = d[(d["VocalYesNo"] == 1) |
                    ((d["VocalYesNo"] == 0) & (d["VocalNcalls"] >= 1))].copy()
    resp_h = d[d["HeadsUpYesNo"] == 1].copy()
    resp_a = d[d["ApproachYesNo"] == 1].copy()
    checks = intensity_checks(d, resp_v, resp_v_plus, resp_h, resp_a)
    responder_definition_table(d)

    effects = []
    fits = []
    models = {}

    note_v = "conditional on VocalYesNo=1; cluster-robust by expID"
    # ---- VocalNcalls ----
    m, f = fit_nb(F_VOCAL, resp_v, "VocalNcalls", "vocal_nb_all", note_v)
    models["vocal_nb_all"] = (m, resp_v, "VocalNcalls")
    effects.append(effect_table(m, "vocal_nb_all", "VocalNcalls", "IRR",
                                len(resp_v), note_v, has_control=True, data=resp_v, definition="YesNo==1 (corrected)"))
    fits.append(f)

    note_vc = "conditional on VocalYesNo=1; call trials only; cluster by expID"
    m, f = fit_nb(F_VOCAL_CALL, resp_v[resp_v["Type"] == "call"],
                  "VocalNcalls", "vocal_nb_call", note_vc)
    models["vocal_nb_call"] = (m, resp_v[resp_v["Type"] == "call"], "VocalNcalls")
    effects.append(effect_table(m, "vocal_nb_call", "VocalNcalls", "IRR",
                                int((resp_v["Type"] == "call").sum()), note_vc,
                                has_control=False, data=resp_v[resp_v["Type"] == "call"], definition="YesNo==1, call-only (corrected)"))
    fits.append(f)

    note_vp = ("conditional on responding; includes 4 rows with VocalYesNo=0 but "
               "VocalNcalls>=1; cluster by expID")
    m, f = fit_nb(F_VOCAL, resp_v_plus, "VocalNcalls", "vocal_nb_plus_inconsistent",
                  note_vp)
    models["vocal_nb_plus_inconsistent"] = (m, resp_v_plus, "VocalNcalls")
    effects.append(effect_table(m, "vocal_nb_plus_inconsistent", "VocalNcalls",
                                "IRR", len(resp_v_plus), note_vp, has_control=True, data=resp_v_plus, definition="latency non-missing (legacy) = YesNo==1 + 4 inconsistent"))
    fits.append(f)

    # ---- HeadsUpDuration ----
    note_h = "conditional on HeadsUpYesNo=1; cluster-robust by expID"
    m, f = fit_gamma(F_HU, resp_h, "HeadsUpDuration", "headsup_gamma_all", note_h)
    models["headsup_gamma_all"] = (m, resp_h, "HeadsUpDuration")
    effects.append(effect_table(m, "headsup_gamma_all", "HeadsUpDuration",
                                "mean multiplier", len(resp_h), note_h,
                                has_control=True, data=resp_h, definition="YesNo==1 (corrected)"))
    fits.append(f)

    note_hc = "conditional on HeadsUpYesNo=1; call trials only; cluster by expID"
    m, f = fit_gamma(F_HU_CALL, resp_h[resp_h["Type"] == "call"],
                     "HeadsUpDuration", "headsup_gamma_call", note_hc)
    models["headsup_gamma_call"] = (m, resp_h[resp_h["Type"] == "call"],
                                    "HeadsUpDuration")
    effects.append(effect_table(m, "headsup_gamma_call", "HeadsUpDuration",
                                "mean multiplier",
                                int((resp_h["Type"] == "call").sum()), note_hc,
                                has_control=False, data=resp_h[resp_h["Type"] == "call"], definition="YesNo==1, call-only (corrected)"))
    fits.append(f)

    note_hl = ("conditional on HeadsUpYesNo=1; log-normal OLS; exp(beta) is a "
               "median multiplier; cluster by expID")
    m, f = fit_lognormal(F_HU_LOG, resp_h, "HeadsUpDuration",
                         "headsup_lognormal_all", note_hl)
    effects.append(effect_table(m, "headsup_lognormal_all", "HeadsUpDuration",
                                "median multiplier", len(resp_h), note_hl,
                                has_control=True, data=resp_h, definition="YesNo==1 (corrected)"))
    fits.append(f)

    hu_ex = resp_h[resp_h["HeadsUpDuration"] < 60].copy()
    note_hx = ("conditional on HeadsUpYesNo=1; excludes 60 s ceiling; "
               "cluster by expID")
    m, f = fit_gamma(F_HU, hu_ex, "HeadsUpDuration", "headsup_gamma_excl60", note_hx)
    effects.append(effect_table(m, "headsup_gamma_excl60", "HeadsUpDuration",
                                "mean multiplier", len(hu_ex), note_hx,
                                has_control=True, data=hu_ex, definition="YesNo==1, duration<60 (corrected)"))
    fits.append(f)

    hu_call_ex = resp_h[(resp_h["Type"] == "call") &
                        (resp_h["HeadsUpDuration"] < 60)].copy()
    note_hcx = ("conditional on HeadsUpYesNo=1; call trials only; excludes "
                "60 s ceiling; cluster by expID")
    m, f = fit_gamma(F_HU_CALL, hu_call_ex, "HeadsUpDuration",
                     "headsup_gamma_call_excl60", note_hcx)
    effects.append(effect_table(m, "headsup_gamma_call_excl60", "HeadsUpDuration",
                                "mean multiplier", len(hu_call_ex), note_hcx,
                                has_control=False, data=hu_call_ex,
                                definition="YesNo==1, call-only, duration<60 (corrected)"))
    fits.append(f)

    # ---- ApproachDuration ----
    note_a = ("conditional on ApproachYesNo=1; call trials only (0 control "
              "responders); cluster by expID")
    m, f = fit_gamma(F_AP, resp_a, "ApproachDuration", "approach_gamma_call", note_a)
    models["approach_gamma_call"] = (m, resp_a, "ApproachDuration")
    effects.append(effect_table(m, "approach_gamma_call", "ApproachDuration",
                                "mean multiplier", len(resp_a), note_a,
                                has_control=False, data=resp_a, definition="YesNo==1, call-only (corrected)"))
    fits.append(f)

    note_al = ("conditional on ApproachYesNo=1; log-normal OLS; exp(beta) is a "
               "median multiplier; cluster by expID")
    m, f = fit_lognormal(F_AP_LOG, resp_a, "ApproachDuration",
                         "approach_lognormal_call", note_al)
    effects.append(effect_table(m, "approach_lognormal_call", "ApproachDuration",
                                "median multiplier", len(resp_a), note_al,
                                has_control=False, data=resp_a, definition="YesNo==1, call-only (corrected)"))
    fits.append(f)

    ap_ex = resp_a[resp_a["ApproachDuration"] < 60].copy()
    note_ax = ("conditional on ApproachYesNo=1; excludes 60 s ceiling; "
               "cluster by expID")
    m, f = fit_gamma(F_AP, ap_ex, "ApproachDuration", "approach_gamma_excl60", note_ax)
    effects.append(effect_table(m, "approach_gamma_excl60", "ApproachDuration",
                                "mean multiplier", len(ap_ex), note_ax,
                                has_control=False, data=ap_ex, definition="YesNo==1, call-only, duration<60 (corrected)"))
    fits.append(f)

    eff = pd.concat(effects, ignore_index=True)
    eff = eff[["model", "outcome", "definition", "term", "term_group", "scale",
               "effect_type", "effect", "ci_low", "ci_high", "p_value", "p_bh",
               "n_obs", "n_events", "n_clusters", "note"]]
    eff.to_csv(OUT / "q3_intensity.csv", index=False)
    print(f"[B1] q3_intensity.csv {len(eff)} rows")

    DEFS = {
        "vocal_nb_all": "YesNo==1 (corrected)",
        "vocal_nb_call": "YesNo==1, call-only (corrected)",
        "vocal_nb_plus_inconsistent": "latency non-missing (legacy) = YesNo==1 + 4 inconsistent",
        "headsup_gamma_all": "YesNo==1 (corrected)",
        "headsup_gamma_call": "YesNo==1, call-only (corrected)",
        "headsup_lognormal_all": "YesNo==1 (corrected)",
        "headsup_gamma_excl60": "YesNo==1, duration<60 (corrected)",
        "headsup_gamma_call_excl60": "YesNo==1, call-only, duration<60 (corrected)",
        "approach_gamma_call": "YesNo==1, call-only (corrected)",
        "approach_lognormal_call": "YesNo==1, call-only (corrected)",
        "approach_gamma_excl60": "YesNo==1, call-only, duration<60 (corrected)",
    }
    for f in fits:
        f["definition"] = DEFS[f["model"]]
    fitdf = pd.DataFrame(fits)
    fitdf = fitdf[["model", "outcome", "definition", "family", "formula",
                   "n_obs", "n_clusters", "n_events", "n_zeros", "n_at_ceiling",
                   "alpha", "alpha_se", "phi", "poisson_dispersion",
                   "lr_nb_vs_poisson", "p_lr", "loglik", "aic", "bic",
                   "converged", "note"]]
    fitdf.to_csv(OUT / "q3_intensity_fit.csv", index=False)
    print(f"[B2] q3_intensity_fit.csv {len(fitdf)} rows")

    # ---- group-level observed vs predicted means ----
    pred_rows = []
    for model, (m, data, outcome) in models.items():
        for g in ["control", "flat", "mod", "tv"]:
            sub = data[data["CallType4"] == g]
            if len(sub) == 0:
                continue
            pred_rows.append({
                "model": model, "outcome": outcome, "call_type": g,
                "n": int(len(sub)),
                "observed_mean": float(sub[outcome].mean()),
                "observed_median": float(sub[outcome].median()),
                "observed_sd": float(sub[outcome].std(ddof=1)),
                "predicted_mean": float(m.predict(sub).mean()),
            })
    pred = pd.DataFrame(pred_rows)
    pred.to_csv(OUT / "q3_intensity_pred.csv", index=False)
    print(f"[B3] q3_intensity_pred.csv {len(pred)} rows")

    make_figure(d, resp_v, resp_h, resp_a, eff, pred, fitdf)
    print("[B4] figures/F_intensity.pdf")
    print("[B5] done")


# ---------------------------------------------------------------------------
def make_figure(d, resp_v, resp_h, resp_a, eff, pred, fitdf):
    plt = setup_mpl()
    fig = plt.figure(figsize=(13.2, 11.0))
    gs = fig.add_gridspec(2, 2, hspace=0.42, wspace=0.30,
                          left=0.075, right=0.985, top=0.94, bottom=0.08)

    groups = ["control", "flat", "mod", "tv"]
    glabels = {"control": "Control", "flat": "Flat", "mod": "Modulated",
               "tv": "Two-voice"}

    # (A) VocalNcalls distributions + NB predicted means
    axA = fig.add_subplot(gs[0, 0])
    vals = [resp_v.loc[resp_v["CallType4"] == g, "VocalNcalls"].to_numpy(float)
            for g in groups]
    bp = axA.boxplot(vals, positions=np.arange(len(groups)), widths=0.52,
                     patch_artist=True, showfliers=False,
                     medianprops=dict(color=INK, linewidth=1.2),
                     whiskerprops=dict(color=INK2, linewidth=0.9),
                     capprops=dict(color=INK2, linewidth=0.9),
                     boxprops=dict(edgecolor=INK2, linewidth=0.9))
    for i, patch in enumerate(bp["boxes"]):
        patch.set_facecolor(sci_style.FILLS["control"] if groups[i] == "control"
                            else sci_style.FILLS["flat"])
        patch.set_alpha(1.0)
    rng = np.random.default_rng(SEED)
    for i, g in enumerate(groups):
        y = resp_v.loc[resp_v["CallType4"] == g, "VocalNcalls"].to_numpy(float)
        axA.scatter(i + rng.uniform(-0.13, 0.13, len(y)), y, s=9,
                    color=sci_style.COLORS["control"] if g == "control"
                    else sci_style.COLORS["flat"],
                    alpha=0.55, linewidths=0, zorder=3)
    pv = pred[pred["model"] == "vocal_nb_all"].set_index("call_type")
    for i, g in enumerate(groups):
        axA.plot(i, pv.loc[g, "predicted_mean"], marker="D", markersize=6,
                 markerfacecolor=INK, markeredgecolor="white", markeredgewidth=0.6,
                 zorder=5)
    axA.set_xticks(np.arange(len(groups)))
    axA.set_xticklabels([f"{glabels[g]}\nn={int(pv.loc[g,'n'])}" for g in groups])
    axA.set_ylabel("Vocal calls (count)")
    axA.set_title("VocalNcalls among responders", loc="left")
    axA.grid(axis="y", alpha=0.6)
    axA.set_axisbelow(True)
    sci_style.panel_label(axA, "A")
    sci_style.soften(axA)
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    axA.legend(handles=[
        Patch(facecolor=sci_style.FILLS["flat"], edgecolor=INK2,
              label="Observed IQR"),
        Line2D([], [], marker="D", color=INK, linestyle="", markersize=5,
               label="NB predicted mean"),
    ], frameon=False, loc="upper right")

    # (B) VocalNcalls IRR forest
    axB = fig.add_subplot(gs[0, 1])
    sel_all = ["flat_vs_control", "mod_vs_control", "tv_vs_control",
               "Distance", "Npenguins"]
    sel_call = ["mod_vs_flat", "tv_vs_flat"]
    labels = {
        "flat_vs_control": "Flat vs ctrl", "mod_vs_control": "Mod vs ctrl",
        "tv_vs_control": "TV vs ctrl", "Distance": "Distance /10 m",
        "Npenguins": "Colony size",
        "mod_vs_flat": "Mod vs flat (call)", "tv_vs_flat": "TV vs flat (call)",
    }
    rows = []
    for t in sel_all:
        r = eff[(eff["model"] == "vocal_nb_all") & (eff["term"] == t)].iloc[0]
        rows.append((t, r, PALETTE[0], "o"))
    for t in sel_call:
        r = eff[(eff["model"] == "vocal_nb_call") & (eff["term"] == t)].iloc[0]
        rows.append((t, r, PALETTE[1], "s"))
    ypos = np.arange(len(rows))[::-1]
    for y, (t, r, col, mk) in zip(ypos, rows):
        axB.plot([r["ci_low"], r["ci_high"]], [y, y], color=col, linewidth=1.6,
                 solid_capstyle="round")
        axB.plot(r["effect"], y, marker=mk, markersize=6.5, markerfacecolor=col,
                 markeredgecolor="white", markeredgewidth=0.6, zorder=3)
        axB.text(8.5, y, f"{fmt_rrr(r['effect'])} [{fmt_rrr(r['ci_low'])}, "
                         f"{fmt_rrr(r['ci_high'])}]",
                 ha="left", va="center", fontsize=7.2, color=INK)
    axB.axvline(1.0, color=INK, linewidth=0.8)
    axB.set_xscale("log")
    axB.set_yticks(ypos)
    axB.set_yticklabels([labels[t] for t, *_ in rows], fontsize=8)
    axB.set_xlabel("Incidence-rate ratio (log scale)")
    axB.set_title("VocalNcalls: negative binomial\n"
                  "first five rows: all responders vs control; last two: call-only",
                  loc="left", fontsize=10)
    axB.grid(axis="x", alpha=0.6)
    axB.set_axisbelow(True)
    axB.set_xlim(0.1, 70)
    sci_style.panel_label(axB, "B")
    sci_style.soften(axB)

    # (C) Duration distributions
    axC = fig.add_subplot(gs[1, 0])
    width = 0.34
    for i, g in enumerate(groups):
        for dx, data_, col, mk in [(-0.18, resp_h, PALETTE[0], "o"),
                                   (0.18, resp_a, PALETTE[1], "s")]:
            y = data_.loc[data_["CallType4"] == g, "ApproachDuration" if col == PALETTE[1]
                          else "HeadsUpDuration"].to_numpy(float)
            if len(y) == 0:
                axC.text(i + dx, 2, "n=0", ha="center", va="bottom", fontsize=7,
                         color=INK2, rotation=90)
                continue
            bp = axC.boxplot([y], positions=[i + dx], widths=width,
                             patch_artist=True, showfliers=False,
                             medianprops=dict(color=INK, linewidth=1.1),
                             whiskerprops=dict(color=INK2, linewidth=0.8),
                             capprops=dict(color=INK2, linewidth=0.8),
                             boxprops=dict(edgecolor=INK2, linewidth=0.8))
            bp["boxes"][0].set_facecolor(sci_style.FILLS["mod"] if col == PALETTE[1]
                                         else sci_style.FILLS["flat"])
            bp["boxes"][0].set_alpha(1.0)
            axC.scatter(i + dx + rng.uniform(-0.05, 0.05, len(y)), y, s=6,
                        color=col, alpha=0.5, linewidths=0, zorder=3)
    axC.axhline(60, color=INK2, linewidth=0.8)
    axC.text(3.42, 61, "60 s ceiling", va="bottom", ha="right", fontsize=7,
             color=INK2)
    axC.set_xticks(np.arange(len(groups)))
    n_h = [int((resp_h["CallType4"] == g).sum()) for g in groups]
    n_a = [int((resp_a["CallType4"] == g).sum()) for g in groups]
    axC.set_xticklabels([f"{glabels[g]}\nH{n_h[i]} / A{n_a[i]}"
                         for i, g in enumerate(groups)], fontsize=8)
    axC.set_ylabel("Duration (s)")
    axC.set_ylim(0, 68)
    axC.set_xlim(-0.6, 3.5)
    axC.set_title("Response durations (H = heads-up, A = approach)", loc="left")
    axC.grid(axis="y", alpha=0.6)
    axC.set_axisbelow(True)
    sci_style.panel_label(axC, "C")
    sci_style.soften(axC)

    # (D) Duration multiplier forest
    axD = fig.add_subplot(gs[1, 1])
    hu_terms = ["flat_vs_control", "mod_vs_control", "tv_vs_control",
                "Distance", "Npenguins"]
    ap_terms = ["mod_vs_flat", "tv_vs_flat", "Distance", "Npenguins"]
    labels_d = {
        "flat_vs_control": "Flat vs ctrl", "mod_vs_control": "Mod vs ctrl",
        "tv_vs_control": "TV vs ctrl", "Distance": "Distance /10 m",
        "Npenguins": "Colony size",
        "mod_vs_flat": "Mod vs flat", "tv_vs_flat": "TV vs flat",
    }
    rows = []
    for t in hu_terms:
        r = eff[(eff["model"] == "headsup_gamma_all") & (eff["term"] == t)].iloc[0]
        rows.append((f"HU {labels_d[t]}", r, PALETTE[0], "o"))
    for t in ap_terms:
        r = eff[(eff["model"] == "approach_gamma_call") & (eff["term"] == t)].iloc[0]
        rows.append((f"AP {labels_d[t]}", r, PALETTE[1], "s"))
    ypos = np.arange(len(rows))[::-1]
    for y, (t, r, col, mk) in zip(ypos, rows):
        axD.plot([r["ci_low"], r["ci_high"]], [y, y], color=col, linewidth=1.6,
                 solid_capstyle="round")
        axD.plot(r["effect"], y, marker=mk, markersize=6.5, markerfacecolor=col,
                 markeredgecolor="white", markeredgewidth=0.6, zorder=3)
        axD.text(2.75, y, f"{fmt_rrr(r['effect'])} [{fmt_rrr(r['ci_low'])}, "
                         f"{fmt_rrr(r['ci_high'])}]",
                 ha="left", va="center", fontsize=7.2, color=INK)
    axD.axvline(1.0, color=INK, linewidth=0.8)
    axD.set_xscale("log")
    axD.set_yticks(ypos)
    axD.set_yticklabels([t for t, *_ in rows], fontsize=7.8)
    axD.set_xlabel("Multiplicative effect on the mean (log scale)")
    axD.set_title("Duration models (HU = heads-up, AP = approach)", loc="left")
    axD.grid(axis="x", alpha=0.6)
    axD.set_axisbelow(True)
    axD.set_xlim(0.4, 22)
    sci_style.panel_label(axD, "D")
    sci_style.soften(axD)

    save_pdf(fig, "F_intensity.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
