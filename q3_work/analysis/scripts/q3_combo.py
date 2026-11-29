"""Q3-B Task A: response-combination and response-profile models.

Outputs (all under q3_work/analysis/):
  q3_combo_desc.csv        observed 8-combination distribution, paired tests
  q3_combo_model.csv       Firth-penalised 8-category multinomial logit effects
  q3_combo_model_fit.csv   nested-model comparison (AIC/BIC/grouped CV) + diagnostics
  q3_combo_tests.csv       Wald tests (call-vs-control, CallType) with BH
  q3_combo_pred.csv        observed vs model-predicted combination probabilities
  q3_hurdle.csv            two-part (hurdle) model effects
  q3_hurdle_pred.csv       hurdle-model predicted probabilities
  q3_hurdle_tests.csv      hurdle-model joint tests
  q3_joint_binary.csv      separate logits for heads-up / vocal / approach
  q3_joint_binary_tests.csv
  figures/F_combo_model.pdf
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from scipy.stats import binomtest, chi2, fisher_exact, norm
from sklearn.metrics import roc_auc_score
import statsmodels.api as sm
import statsmodels.formula.api as smf

from q3_common import (
    COMBOS, COMBO_LABELS, CALLTYPE_LEVELS, PALETTE, INK, INK2, GRID,
    CONTROL_GRAY, SEED, OUT, FIG, ensure_dirs, load_data, design_calltype4,
    fit_mnlogit, firth_inference, coef_index, wald_single, wald_joint, bh,
    sample_coef, softmax_ref, clean_term, setup_mpl, save_pdf, fmt_rrr,
)
import sci_style  # noqa: E402  (style path inserted by q3_common)

warnings.filterwarnings("ignore")
ensure_dirs()

P_TERMS = ["flat", "mod", "tv", "commuting", "searching",
           "Distance_z", "Npenguins_z"]
TERM_IDX = {t: i for i, t in enumerate(["Intercept"] + P_TERMS)}
STRUCTURAL_ZERO = {"C001", "C011", "C101", "C110", "C111"}  # 0 control obs


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def sm_wald_specs(res, specs):
    """Cluster-robust Wald test from a statsmodels result.

    specs: list of linear combinations; each is a list of (term_name, coef).
    """
    terms = list(res.params.index)
    C = np.zeros((len(specs), len(terms)))
    for r, spec in enumerate(specs):
        for term, coef in spec:
            C[r, terms.index(term)] = coef
    b = np.asarray(res.params, dtype=float)
    V = np.asarray(res.cov_params(), dtype=float)
    return wald_joint(b, V, C)


def sm_find_term(res, label):
    for t in res.params.index:
        if clean_term(t) == label:
            return t
    raise KeyError(label)


def paired_bootstrap_diff(call_j, ctrl_j, rng, n_boot=2000):
    n = len(call_j)
    out = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        out[b] = call_j[idx].mean() - ctrl_j[idx].mean()
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


def run_descriptive(d):
    call = d[d["Type"] == "call"].set_index("expID").sort_index()
    control = d[d["Type"] == "control"].set_index("expID").sort_index()
    ids = sorted(set(call.index) & set(control.index))
    assert len(ids) == 139
    cc = call.loc[ids, "combo_code"].to_numpy()
    tc = control.loc[ids, "combo_code"].to_numpy()
    rng = np.random.default_rng(SEED)
    rows = []
    for j, combo in enumerate(COMBOS):
        a = (cc == j).astype(float)
        b = (tc == j).astype(float)
        both_off = int(((a == 1) & (b == 0)).sum())
        ctrl_only = int(((a == 0) & (b == 1)).sum())
        p_mc = (float(binomtest(both_off, both_off + ctrl_only, 0.5).pvalue)
                if both_off + ctrl_only > 0 else 1.0)
        lo, hi = paired_bootstrap_diff(a, b, rng)
        tab = [[int(a.sum()), int(139 - a.sum())],
               [int(b.sum()), int(139 - b.sum())]]
        p_f = float(fisher_exact(tab)[1])
        rows.append({
            "combo": combo, "combo_label": COMBO_LABELS[combo],
            "call_n": int(a.sum()), "call_prob": float(a.mean()),
            "control_n": int(b.sum()), "control_prob": float(b.mean()),
            "diff": float(a.mean() - b.mean()),
            "ci_low": lo, "ci_high": hi,
            "discordant_call_only": both_off, "discordant_control_only": ctrl_only,
            "p_mcnemar": p_mc, "p_fisher": p_f,
        })
    out = pd.DataFrame(rows)
    out["p_mcnemar_bh"] = bh(out["p_mcnemar"])
    out["p_fisher_bh"] = bh(out["p_fisher"])
    out["p_mcnemar_sci"] = out["p_mcnemar"].map(lambda v: f"{v:.3e}")
    out["p_mcnemar_bh_sci"] = out["p_mcnemar_bh"].map(lambda v: f"{v:.3e}")
    out["p_fisher_sci"] = out["p_fisher"].map(lambda v: f"{v:.3e}")
    out["test_method"] = ("exact paired McNemar (two-sided); BH over the 8 "
                          "combinations; supersedes the 1e-4 permutation floor")
    out = out[["combo", "combo_label", "call_n", "call_prob", "control_n",
               "control_prob", "diff", "ci_low", "ci_high",
               "discordant_call_only", "discordant_control_only",
               "p_mcnemar", "p_mcnemar_sci", "p_mcnemar_bh", "p_mcnemar_bh_sci",
               "p_fisher", "p_fisher_sci", "p_fisher_bh", "test_method"]]
    out.to_csv(OUT / "q3_combo_desc.csv", index=False)
    print(f"[A1] q3_combo_desc.csv  {len(out)} rows")
    return out


def unpenalized_mnlogit_attempt(d):
    """Document the failure of the unpenalised 8-category MNLogit."""
    dd = d.copy()
    dd["y"] = dd["combo_code"]
    formula = ("y ~ C(CallType4, Treatment(reference='control')) + "
               "C(Context, Treatment(reference='after')) + Distance + Npenguins")
    rec = {"model": "unpenalized_mnlogit", "n_obs": len(dd), "n_params": 56,
           "n_clusters": int(dd["expID"].nunique())}
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = smf.mnlogit(formula, data=dd).fit(disp=0, maxiter=500,
                                                  method="newton")
        finite = bool(np.isfinite(np.asarray(m.params, dtype=float)).all())
        rec.update({"converged": finite, "loglik": float(m.llf),
                    "message": "overflow/NaN in fitted probabilities; "
                               "likelihood maximised at the boundary"})
    except Exception as exc:  # noqa: BLE001
        rec.update({"converged": False, "loglik": np.nan,
                    "message": f"{type(exc).__name__}: {str(exc)[:160]}"})
    return rec


# ---------------------------------------------------------------------------
# Firth 8-category model
# ---------------------------------------------------------------------------
def run_firth_combo(d):
    X, names, meta = design_calltype4(d, standardize=True)
    p = X.shape[1]
    y = d["combo_code"].to_numpy(int)
    print("[A2] fitting Firth-penalised 8-category multinomial logit ...")
    fit = fit_mnlogit(y, X, kind="firth", verbose=True)
    inf = firth_inference(fit, y, X, d["expID"].to_numpy(), correction=True)
    beta = fit["beta"].ravel()
    V = inf["V"]
    print(f"     converged={fit['converged']} params={fit['n_params']} "
          f"clusters={inf['G']} ll={fit['ll']:.3f} penalty={fit['penalty']:.3f}")

    sd_d = meta["sd_distance"]
    sd_n = meta["sd_npenguins"]
    n_obs = len(d)
    G = inf["G"]
    rows = []
    combo_counts = d["combo"].value_counts().to_dict()
    combo_ctrl_counts = d.loc[d["Type"] == "control", "combo"].value_counts().to_dict()

    def add(combo_k, term, term_group, scale, est, se, pval, family,
            estimable, note):
        combo = COMBOS[combo_k]
        n_combo = int(combo_counts.get(combo, 0))
        n_ctrl = int(combo_ctrl_counts.get(combo, 0))
        if n_combo < 6:
            note = ((note + " ") if note else "") + \
                f"Sparse cell: n={n_combo} overall; prior-dominated estimate."
        rows.append({
            "model": "firth_mnlogit_8cat", "outcome": "combination",
            "combo": combo, "combo_label": COMBO_LABELS[combo],
            "term": term, "term_group": term_group, "scale": scale,
            "rrr": float(np.exp(est)),
            "ci_low": float(np.exp(est - 1.96 * se)),
            "ci_high": float(np.exp(est + 1.96 * se)),
            "p_value": float(pval), "family": family,
            "estimable": estimable, "combo_n": n_combo,
            "combo_n_control": n_ctrl, "n_obs": n_obs, "n_clusters": G,
            "note": note,
        })

    for k in range(1, 8):
        combo = COMBOS[k]
        ident = combo not in STRUCTURAL_ZERO
        est_type = ("identified (both arms observed)" if ident else
                    "Firth-penalised: 0 control observations in this combination")
        note_type = ("" if ident else
                     "Structural zero: control has no event in this combination; "
                     "the true call-vs-control RRR is infinite. The value shown is "
                     "a finite penalised estimate, not an identified parameter.")
        # call-type level vs control
        for lev in ["flat", "mod", "tv"]:
            c = np.zeros(fit["n_params"])
            c[coef_index(k, TERM_IDX[lev], p)] = 1.0
            w = wald_single(beta, V, c)
            add(k, f"{lev}_vs_control", "Type (call vs control)", "vs control",
                w["estimate"], w["se"], w["p"], "calltype_vs_control",
                est_type, note_type)
        # context
        for lev, lab in [("commuting", "commuting_vs_after"),
                         ("searching", "searching_vs_after")]:
            c = np.zeros(fit["n_params"])
            c[coef_index(k, TERM_IDX[lev], p)] = 1.0
            w = wald_single(beta, V, c)
            add(k, lab, "Context", "vs after", w["estimate"], w["se"], w["p"],
                "context", "model-based", "")
        # continuous
        c = np.zeros(fit["n_params"])
        c[coef_index(k, TERM_IDX["Distance_z"], p)] = 1.0
        w = wald_single(beta, V, c)
        add(k, "Distance", "Distance", "per 10 m",
            w["estimate"] * 10.0 / sd_d, w["se"] * 10.0 / sd_d, w["p"],
            "continuous", "model-based", "")
        c = np.zeros(fit["n_params"])
        c[coef_index(k, TERM_IDX["Npenguins_z"], p)] = 1.0
        w = wald_single(beta, V, c)
        add(k, "Npenguins", "Npenguins", "per penguin",
            w["estimate"] / sd_n, w["se"] / sd_n, w["p"],
            "continuous", "model-based", "")
        # average call effect
        c = np.zeros(fit["n_params"])
        for lev in ["flat", "mod", "tv"]:
            c[coef_index(k, TERM_IDX[lev], p)] = 1.0 / 3.0
        w = wald_single(beta, V, c)
        add(k, "call_vs_control_avg", "Type (call vs control)",
            "average of flat/mod/tv", w["estimate"], w["se"], w["p"],
            "call_vs_control_avg", est_type, note_type)
        # within-call contrasts
        for a_, b_, lab in [("mod", "flat", "mod_vs_flat"),
                            ("tv", "flat", "tv_vs_flat"),
                            ("tv", "mod", "tv_vs_mod")]:
            c = np.zeros(fit["n_params"])
            c[coef_index(k, TERM_IDX[a_], p)] = 1.0
            c[coef_index(k, TERM_IDX[b_], p)] = -1.0
            w = wald_single(beta, V, c)
            add(k, lab, "CallType (within call)", "vs flat" if lab != "tv_vs_mod" else "tv vs mod",
                w["estimate"], w["se"], w["p"], "calltype_within",
                "identified within call trials", "")

    out = pd.DataFrame(rows)
    out["p_bh"] = np.nan
    for fam, idx in out.groupby("family").groups.items():
        out.loc[idx, "p_bh"] = bh(out.loc[idx, "p_value"].to_numpy())
    out = out[["model", "outcome", "combo", "combo_label", "term", "term_group",
               "scale", "rrr", "ci_low", "ci_high", "p_value", "p_bh",
               "family", "estimable", "combo_n", "combo_n_control",
               "n_obs", "n_clusters", "note"]]
    out.to_csv(OUT / "q3_combo_model.csv", index=False)
    print(f"[A2] q3_combo_model.csv  {len(out)} rows")

    # ---- joint Wald tests ----
    test_rows = []
    np_ = fit["n_params"]
    for k in range(1, 8):
        # all three call-type deviations
        C = np.zeros((3, np_))
        for r, lev in enumerate(["flat", "mod", "tv"]):
            C[r, coef_index(k, TERM_IDX[lev], p)] = 1.0
        w = wald_joint(beta, V, C)
        test_rows.append({"model": "firth_mnlogit_8cat", "test": "call_vs_control_joint",
                          "combo": COMBOS[k], "chi2": w["chi2"], "df": w["df"],
                          "p_value": w["p"], "n_obs": n_obs, "n_clusters": G,
                          "note": "Wald test flat=mod=tv=0 for this combination"})
        # within-call mod/tv vs flat
        C = np.zeros((2, np_))
        C[0, coef_index(k, TERM_IDX["mod"], p)] = 1.0
        C[0, coef_index(k, TERM_IDX["flat"], p)] = -1.0
        C[1, coef_index(k, TERM_IDX["tv"], p)] = 1.0
        C[1, coef_index(k, TERM_IDX["flat"], p)] = -1.0
        w = wald_joint(beta, V, C)
        test_rows.append({"model": "firth_mnlogit_8cat", "test": "calltype_within_joint",
                          "combo": COMBOS[k], "chi2": w["chi2"], "df": w["df"],
                          "p_value": w["p"], "n_obs": n_obs, "n_clusters": G,
                          "note": "Wald test mod=flat and tv=flat within call trials"})
        # average call effect single df
        c = np.zeros(np_)
        for lev in ["flat", "mod", "tv"]:
            c[coef_index(k, TERM_IDX[lev], p)] = 1.0 / 3.0
        w1 = wald_single(beta, V, c)
        test_rows.append({"model": "firth_mnlogit_8cat", "test": "call_vs_control_avg",
                          "combo": COMBOS[k], "chi2": float(w1["z"] ** 2), "df": 1,
                          "p_value": w1["p"], "n_obs": n_obs, "n_clusters": G,
                          "note": "average of flat/mod/tv vs control"})
    # global
    C = np.zeros((21, np_))
    r = 0
    for k in range(1, 8):
        for lev in ["flat", "mod", "tv"]:
            C[r, coef_index(k, TERM_IDX[lev], p)] = 1.0
            r += 1
    w = wald_joint(beta, V, C)
    test_rows.append({"model": "firth_mnlogit_8cat", "test": "global_call_vs_control",
                      "combo": "ALL", "chi2": w["chi2"], "df": w["df"],
                      "p_value": w["p"], "n_obs": n_obs, "n_clusters": G,
                      "note": "all 21 call-type-vs-control coefficients = 0"})
    C = np.zeros((14, np_))
    r = 0
    for k in range(1, 8):
        for a_, b_ in [("mod", "flat"), ("tv", "flat")]:
            C[r, coef_index(k, TERM_IDX[a_], p)] = 1.0
            C[r, coef_index(k, TERM_IDX[b_], p)] = -1.0
            r += 1
    w = wald_joint(beta, V, C)
    test_rows.append({"model": "firth_mnlogit_8cat", "test": "global_calltype_within",
                      "combo": "ALL", "chi2": w["chi2"], "df": w["df"],
                      "p_value": w["p"], "n_obs": n_obs, "n_clusters": G,
                      "note": "all 14 within-call CallType contrasts = 0"})

    tests = pd.DataFrame(test_rows)
    tests["p_bh"] = np.nan
    for tname, idx in tests.groupby("test").groups.items():
        tests.loc[idx, "p_bh"] = bh(tests.loc[idx, "p_value"].to_numpy())
    tests = tests[["model", "test", "combo", "chi2", "df", "p_value", "p_bh",
                   "n_obs", "n_clusters", "note"]]
    tests.to_csv(OUT / "q3_combo_tests.csv", index=False)
    print(f"[A2] q3_combo_tests.csv  {len(tests)} rows")

    # ---- predictions ----
    pred = predict_combo(fit, inf, X, d, beta, V, p)
    pred.to_csv(OUT / "q3_combo_pred.csv", index=False)
    print(f"[A2] q3_combo_pred.csv  {len(pred)} rows")

    grid = predict_combo_grid(fit, d, beta, V, p)
    grid.to_csv(OUT / "q3_combo_pred_grid.csv", index=False)
    print(f"[A2] q3_combo_pred_grid.csv  {len(grid)} rows")

    diag = {
        "converged": fit["converged"], "nit": fit["nit"],
        "seconds": fit["seconds"], "loglik": fit["ll"],
        "penalty": fit["penalty"], "objective": fit["objective"],
        "grad_max": fit["grad_max"], "n_params": fit["n_params"],
        "n_clusters": inf["G"], "correction": inf["correction"],
        "eig_min_H": inf["eig_min_H"], "eig_min_V": inf["eig_min_V"],
        "message": fit["message"],
    }
    return fit, inf, pred, tests, diag


def predict_combo(fit, inf, X, d, beta, V, p, n_draws=1500):
    groups = ["control", "flat", "mod", "tv"]
    obs_masks = {g: (d["CallType4"] == g).to_numpy() for g in groups}
    P_hat = fit["P"]
    # reference profile: after, 50 m, 10 penguins
    mu_d = float(d["Distance"].mean())
    mu_n = float(d["Npenguins"].mean())
    sd_d = float(d["Distance"].std(ddof=1))
    sd_n = float(d["Npenguins"].std(ddof=1))
    Xref = np.column_stack([
        np.ones(4),
        [1.0 if g == "flat" else 0.0 for g in groups],
        [1.0 if g == "mod" else 0.0 for g in groups],
        [1.0 if g == "tv" else 0.0 for g in groups],
        np.zeros(4), np.zeros(4),
        np.full(4, (50.0 - mu_d) / sd_d),
        np.full(4, (10.0 - mu_n) / sd_n),
    ])
    P_ref = softmax_ref(Xref @ fit["beta"].T)

    draws = sample_coef(beta, V, n_draws)
    marg = np.empty((n_draws, 4, 8))
    ref = np.empty((n_draws, 4, 8))
    for b in range(n_draws):
        bd = draws[b].reshape(-1, p)
        Pb = softmax_ref(X @ bd.T)
        for gi, g in enumerate(groups):
            marg[b, gi] = Pb[obs_masks[g]].mean(axis=0)
        ref[b] = softmax_ref(Xref @ bd.T)

    rows = []
    for gi, g in enumerate(groups):
        n_g = int(obs_masks[g].sum())
        obs = np.bincount(d.loc[obs_masks[g], "combo_code"].to_numpy(int),
                          minlength=8) / n_g
        for j, combo in enumerate(COMBOS):
            rows.append({
                "model": "firth_mnlogit_8cat", "prob_type": "marginal_standardized",
                "call_type": g, "combo": combo, "combo_label": COMBO_LABELS[combo],
                "prob": float(P_hat[obs_masks[g], j].mean()),
                "ci_low": float(np.percentile(marg[:, gi, j], 2.5)),
                "ci_high": float(np.percentile(marg[:, gi, j], 97.5)),
                "observed_prob": float(obs[j]), "n_group": n_g,
                "note": "prediction averaged over the observed covariate mix of this group",
            })
            rows.append({
                "model": "firth_mnlogit_8cat", "prob_type": "reference_profile",
                "call_type": g, "combo": combo, "combo_label": COMBO_LABELS[combo],
                "prob": float(P_ref[gi, j]),
                "ci_low": float(np.percentile(ref[:, gi, j], 2.5)),
                "ci_high": float(np.percentile(ref[:, gi, j], 97.5)),
                "observed_prob": np.nan, "n_group": n_g,
                "note": "Context=after, Distance=50 m, Npenguins=10",
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Hurdle model: binary any-response + conditional profile among call responders
# ---------------------------------------------------------------------------
def predict_combo_grid(fit, d, beta, V, p, n_draws=1500):
    """Predicted combination probabilities at 50/100/150 m (playback support 5-200 m)."""
    groups = ["control", "flat", "mod", "tv"]
    distances = [50.0, 100.0, 150.0]
    mu_d, sd_d = float(d["Distance"].mean()), float(d["Distance"].std(ddof=1))
    mu_n, sd_n = float(d["Npenguins"].mean()), float(d["Npenguins"].std(ddof=1))
    draws = sample_coef(beta, V, n_draws)
    rows = []
    for g in groups:
        for dist in distances:
            Xrow = np.array([[
                1.0,
                1.0 if g == "flat" else 0.0,
                1.0 if g == "mod" else 0.0,
                1.0 if g == "tv" else 0.0,
                0.0, 0.0,
                (dist - mu_d) / sd_d,
                (10.0 - mu_n) / sd_n,
            ]], dtype=float)
            P = softmax_ref(Xrow @ fit["beta"].T)[0]
            Pd = np.vstack([
                softmax_ref(Xrow @ draws[b].reshape(-1, p).T)[0]
                for b in range(n_draws)
            ])
            if g == "control":
                support = int(((d["Type"] == "control") &
                               (d["Distance"] == dist)).sum())
            else:
                support = int(((d["Type"] == "call") & (d["CallType"] == g) &
                               (d["Distance"] == dist)).sum())
            for j, combo in enumerate(COMBOS):
                rows.append({
                    "model": "firth_mnlogit_8cat", "call_type": g,
                    "distance_m": dist, "context": "after", "npenguins": 10,
                    "combo": combo, "combo_label": COMBO_LABELS[combo],
                    "prob": float(P[j]),
                    "ci_low": float(np.percentile(Pd[:, j], 2.5)),
                    "ci_high": float(np.percentile(Pd[:, j], 97.5)),
                    "support_n": support,
                    "note": ("Context=after, Npenguins=10; playback distances are "
                             "5-200 m; support_n is the number of observed trials "
                             "at this call type x distance"),
                })
    return pd.DataFrame(rows)


def run_hurdle(d):
    rows = []
    test_rows = []
    # ---- stage 1: any response ----
    f1 = ("ResponseYesNo ~ C(CallType4, Treatment(reference='control')) + "
          "C(Context, Treatment(reference='after')) + Distance + Npenguins")
    m1 = smf.logit(f1, data=d).fit(
        cov_type="cluster", cov_kwds={"groups": d["expID"].to_numpy()},
        disp=0, maxiter=200)
    params, ci, pvals = m1.params, m1.conf_int(), m1.pvalues
    for term in params.index:
        if term == "Intercept":
            continue
        lab = clean_term(term)
        if lab in ("flat", "mod", "tv"):
            term_name, group, scale = f"{lab}_vs_control", "Type (call vs control)", "vs control"
        elif lab in ("commuting", "searching"):
            term_name, group, scale = f"{lab}_vs_after", "Context", "vs after"
        elif lab == "Distance":
            term_name, group, scale = "Distance", "Distance", "per 10 m"
        elif lab == "Npenguins":
            term_name, group, scale = "Npenguins", "Npenguins", "per penguin"
        else:
            continue
        mult = 10.0 if lab == "Distance" else 1.0
        rows.append({
            "model": "hurdle_stage1_any", "outcome": "any response",
            "definition": "all 278 trials",
            "part": "stage1_binary", "term": term_name, "term_group": group,
            "scale": scale,
            "effect": float(np.exp(params[term] * mult)),
            "ci_low": float(np.exp(ci.loc[term, 0] * mult)),
            "ci_high": float(np.exp(ci.loc[term, 1] * mult)),
            "p_value": float(pvals[term]), "n_obs": int(len(d)),
            "n_clusters": int(d["expID"].nunique()),
            "method": "logit, cluster by expID", "note": "",
        })
    # joint tests: cluster-robust Wald (not LR, which ignores clustering)
    tflat = sm_find_term(m1, "flat")
    tmod = sm_find_term(m1, "mod")
    ttv = sm_find_term(m1, "tv")
    tcomm = sm_find_term(m1, "commuting")
    tsearch = sm_find_term(m1, "searching")
    tdist = sm_find_term(m1, "Distance")
    specs = {
        "calltype_3df": [[(tflat, 1.0)], [(tmod, 1.0)], [(ttv, 1.0)]],
        "within_call_2df": [[(tmod, 1.0), (tflat, -1.0)],
                            [(ttv, 1.0), (tflat, -1.0)]],
        "context_2df": [[(tcomm, 1.0)], [(tsearch, 1.0)]],
        "distance_1df": [[(tdist, 1.0)]],
    }
    notes = {
        "calltype_3df": "flat=mod=tv=0 (cluster-robust Wald)",
        "within_call_2df": "flat=mod=tv, common call effect retained (cluster-robust Wald)",
        "context_2df": "commuting=searching=0 (cluster-robust Wald)",
        "distance_1df": "Distance coefficient = 0 (cluster-robust Wald)",
    }
    for name, sp in specs.items():
        w = sm_wald_specs(m1, sp)
        test_rows.append({"model": "hurdle_stage1_any", "test": name,
                          "combo": "ALL", "chi2": w["chi2"], "df": w["df"],
                          "p_value": w["p"], "note": notes[name]})

    # ---- stage 2: conditional profile among call responders ----
    call = d[d["Type"] == "call"].copy()
    resp = call[call["ResponseYesNo"] == 1].copy()
    prof = np.where(resp["ApproachYesNo"] == 1, "anyAP",
                    np.where((resp["HeadsUpYesNo"] == 1) & (resp["VocalYesNo"] == 1),
                             "HU_VO",
                             np.where(resp["HeadsUpYesNo"] == 1, "HU_only", "VO_only")))
    resp["profile"] = prof
    resp["profile_code"] = resp["profile"].map(
        {"HU_only": 0, "VO_only": 1, "HU_VO": 2, "anyAP": 3})
    counts = resp["profile"].value_counts()
    print(f"[A3] conditional profile model: n={len(resp)} "
          f"counts={counts.to_dict()}")
    f2 = ("profile_code ~ C(CallType, Treatment(reference='flat')) + "
          "C(Context, Treatment(reference='after')) + Distance + Npenguins")
    m2 = smf.mnlogit(f2, data=resp).fit(
        cov_type="cluster", cov_kwds={"groups": resp["expID"].to_numpy()},
        disp=0, maxiter=1000, method="newton")
    prof_labels = ["VO_only", "HU_VO", "anyAP"]  # equations 0,1,2
    term_list = list(m2.params.index)
    for e, plab in enumerate(prof_labels):
        for term in term_list:
            if term == "Intercept":
                continue
            lab = clean_term(term)
            if lab in ("mod", "tv"):
                tname, group, scale = f"{lab}_vs_flat", "CallType (within call)", "vs flat"
            elif lab in ("commuting", "searching"):
                tname, group, scale = f"{lab}_vs_after", "Context", "vs after"
            elif lab == "Distance":
                tname, group, scale = "Distance", "Distance", "per 10 m"
            elif lab == "Npenguins":
                tname, group, scale = "Npenguins", "Npenguins", "per penguin"
            else:
                continue
            mult = 10.0 if lab == "Distance" else 1.0
            b = float(m2.params.loc[term, e] * mult)
            se = float(m2.bse.loc[term, e] * mult)
            pv = float(m2.pvalues.loc[term, e])
            rows.append({
                "model": "hurdle_stage2_profile", "outcome": f"profile={plab}",
                "definition": "ResponseYesNo==1 (call responders)",
                "part": "stage2_conditional", "term": tname, "term_group": group,
                "scale": scale,
                "effect": float(np.exp(b)),
                "ci_low": float(np.exp(b - 1.96 * se)),
                "ci_high": float(np.exp(b + 1.96 * se)),
                "p_value": pv, "n_obs": int(len(resp)),
                "n_clusters": int(resp["expID"].nunique()),
                "method": "multinomial logit, cluster by expID",
                "note": "conditional on any response; reference profile = heads-up only",
            })
        # per-profile CallType Wald
        terms = [t for t in term_list if "CallType" in t]
        keys = [(str(e + 1), t) for t in terms]
        cp = m2.cov_params()
        bvec = m2.params.loc[terms, e].to_numpy()
        Vsub = cp.loc[keys, keys].to_numpy()
        w = wald_joint(bvec, Vsub, np.eye(len(terms)))
        test_rows.append({"model": "hurdle_stage2_profile",
                          "test": "calltype_2df", "combo": plab,
                          "chi2": w["chi2"], "df": w["df"], "p_value": w["p"],
                          "note": "mod=flat and tv=flat for this profile"})
    # global CallType test across all three profile equations (cluster-robust)
    ct_terms = [t for t in term_list if "CallType" in t]
    keys, bvec = [], []
    for e in range(3):
        for t in ct_terms:
            keys.append((str(e + 1), t))
            bvec.append(float(m2.params.loc[t, e]))
    Vsub = m2.cov_params().loc[keys, keys].to_numpy()
    w = wald_joint(np.array(bvec), Vsub, np.eye(len(bvec)))
    test_rows.append({"model": "hurdle_stage2_profile",
                      "test": "calltype_global", "combo": "ALL",
                      "chi2": w["chi2"], "df": w["df"],
                      "p_value": w["p"],
                      "note": "all 6 CallType coefficients across the three profile equations = 0 (cluster-robust Wald)"})

    out = pd.DataFrame(rows)
    out["p_bh"] = np.nan
    for mdl, idx in out.groupby("model").groups.items():
        out.loc[idx, "p_bh"] = bh(out.loc[idx, "p_value"].to_numpy())
    out = out[["model", "outcome", "definition", "part", "term", "term_group",
               "scale", "effect", "ci_low", "ci_high", "p_value", "p_bh",
               "n_obs", "n_clusters", "method", "note"]]
    out.to_csv(OUT / "q3_hurdle.csv", index=False)

    tests = pd.DataFrame(test_rows)
    tests["p_bh"] = np.nan
    for mdl, idx in tests.groupby("model").groups.items():
        tests.loc[idx, "p_bh"] = bh(tests.loc[idx, "p_value"].to_numpy())
    tests = tests[["model", "test", "combo", "chi2", "df", "p_value", "p_bh", "note"]]
    tests.to_csv(OUT / "q3_hurdle_tests.csv", index=False)
    print(f"[A3] q3_hurdle.csv {len(out)} rows; q3_hurdle_tests.csv {len(tests)} rows")

    # ---- combined predictions ----
    pred_rows = []
    groups = ["control", "flat", "mod", "tv"]
    for g in groups:
        mask = (d["CallType4"] == g).to_numpy()
        p_any = float(m1.predict(d.loc[mask]).mean())
        if g == "control":
            # empirical conditional profile among 18 control responders
            ctrl_resp = d[(d["Type"] == "control") & (d["ResponseYesNo"] == 1)]
            n_cr = len(ctrl_resp)
            emp = {"HU_only": (ctrl_resp["HeadsUpYesNo"].to_numpy() * (1 - ctrl_resp["VocalYesNo"].to_numpy()) * (1 - ctrl_resp["ApproachYesNo"].to_numpy())).sum(),
                   "VO_only": ((1 - ctrl_resp["HeadsUpYesNo"].to_numpy()) * ctrl_resp["VocalYesNo"].to_numpy() * (1 - ctrl_resp["ApproachYesNo"].to_numpy())).sum(),
                   "HU_VO": (ctrl_resp["HeadsUpYesNo"].to_numpy() * ctrl_resp["VocalYesNo"].to_numpy() * (1 - ctrl_resp["ApproachYesNo"].to_numpy())).sum(),
                   "anyAP": ctrl_resp["ApproachYesNo"].to_numpy().sum()}
            cond = {k: v / n_cr for k, v in emp.items()}
            note = "conditional profile is empirical for control (n=18 responders)"
        else:
            sub = resp[resp["CallType"] == g]
            pp = m2.predict(sub)
            # predict() returns one column per outcome level, including the
            # reference (HU_only) in column 0
            cond = {"HU_only": float(pp.iloc[:, 0].mean())}
            cond.update({plab: float(pp.iloc[:, e + 1].mean())
                         for e, plab in enumerate(prof_labels)})
            note = "model-based conditional profile"
        pred_rows.append({"call_type": g, "outcome": "none",
                          "prob": 1.0 - p_any,
                          "n_trials": int(mask.sum()),
                          "n_responders": int(d.loc[mask, "ResponseYesNo"].sum()),
                          "note": "1 - P(any response)"})
        for plab in ["HU_only", "VO_only", "HU_VO", "anyAP"]:
            pred_rows.append({"call_type": g, "outcome": plab,
                              "prob": p_any * cond[plab],
                              "n_trials": int(mask.sum()),
                              "n_responders": int(d.loc[mask, "ResponseYesNo"].sum()),
                              "note": note})
    pred = pd.DataFrame(pred_rows)
    pred.to_csv(OUT / "q3_hurdle_pred.csv", index=False)
    print(f"[A3] q3_hurdle_pred.csv {len(pred)} rows")
    return out, tests, pred, m1, m2


# ---------------------------------------------------------------------------
# Separate binary models (joint-binary sensitivity)
# ---------------------------------------------------------------------------
def run_joint_binary(d):
    rows = []
    test_rows = []
    # regular logits
    for ycol, lab in [("HeadsUpYesNo", "heads_up"), ("VocalYesNo", "vocal")]:
        f = (f"{ycol} ~ C(CallType4, Treatment(reference='control')) + "
             "C(Context, Treatment(reference='after')) + Distance + Npenguins")
        m = smf.logit(f, data=d).fit(
            cov_type="cluster", cov_kwds={"groups": d["expID"].to_numpy()},
            disp=0, maxiter=200)
        for term in m.params.index:
            if term == "Intercept":
                continue
            tl = clean_term(term)
            if tl in ("flat", "mod", "tv"):
                tname, group, scale = f"{tl}_vs_control", "Type (call vs control)", "vs control"
            elif tl in ("commuting", "searching"):
                tname, group, scale = f"{tl}_vs_after", "Context", "vs after"
            elif tl == "Distance":
                tname, group, scale = "Distance", "Distance", "per 10 m"
            else:
                tname, group, scale = "Npenguins", "Npenguins", "per penguin"
            mult = 10.0 if tl == "Distance" else 1.0
            rows.append({
                "model": f"binary_{lab}", "outcome": lab, "term": tname,
                "term_group": group, "scale": scale,
                "or": float(np.exp(m.params[term] * mult)),
                "ci_low": float(np.exp(m.conf_int().loc[term, 0] * mult)),
                "ci_high": float(np.exp(m.conf_int().loc[term, 1] * mult)),
                "p_value": float(m.pvalues[term]), "n_obs": int(len(d)),
                "n_clusters": int(d["expID"].nunique()),
                "method": "logit, cluster by expID", "note": "",
            })
        # joint tests: cluster-robust Wald
        tf = sm_find_term(m, "flat")
        tm = sm_find_term(m, "mod")
        ttv_ = sm_find_term(m, "tv")
        specs = [
            ("calltype_3df", [[(tf, 1.0)], [(tm, 1.0)], [(ttv_, 1.0)]],
             "flat=mod=tv=0 (cluster-robust Wald)"),
            ("within_call_2df", [[(tm, 1.0), (tf, -1.0)],
                                 [(ttv_, 1.0), (tf, -1.0)]],
             "flat=mod=tv, common call effect retained (cluster-robust Wald)"),
        ]
        for tname, sp, note in specs:
            w = sm_wald_specs(m, sp)
            test_rows.append({"model": f"binary_{lab}", "test": tname,
                              "chi2": w["chi2"], "df": w["df"],
                              "p_value": w["p"], "note": note})

    # Firth approach
    X, names, meta = design_calltype4(d, standardize=True)
    p = X.shape[1]
    y = d["ApproachYesNo"].to_numpy(int)
    fit = fit_mnlogit(y, X, kind="firth")
    inf = firth_inference(fit, y, X, d["expID"].to_numpy())
    beta, V = fit["beta"].ravel(), inf["V"]
    sd_d, sd_n = meta["sd_distance"], meta["sd_npenguins"]
    for lev in ["flat", "mod", "tv"]:
        c = np.zeros(fit["n_params"])
        c[coef_index(1, TERM_IDX[lev], p)] = 1.0
        w = wald_single(beta, V, c)
        rows.append({
            "model": "binary_approach", "outcome": "approach",
            "term": f"{lev}_vs_control", "term_group": "Type (call vs control)",
            "scale": "vs control", "or": float(np.exp(w["estimate"])),
            "ci_low": float(np.exp(w["ci_low"])), "ci_high": float(np.exp(w["ci_high"])),
            "p_value": w["p"], "n_obs": int(len(d)),
            "n_clusters": inf["G"], "method": "Firth logit, cluster by expID",
            "note": "0/139 control events; Firth-penalised lower bound",
        })
    for lev, lab, scale, mult in [("commuting", "commuting_vs_after", "vs after", 1.0),
                                  ("searching", "searching_vs_after", "vs after", 1.0),
                                  ("Distance_z", "Distance", "per 10 m", 10.0 / sd_d),
                                  ("Npenguins_z", "Npenguins", "per penguin", 1.0 / sd_n)]:
        c = np.zeros(fit["n_params"])
        c[coef_index(1, TERM_IDX[lev], p)] = 1.0
        w = wald_single(beta, V, c)
        group = "Context" if "commuting" in lev or "searching" in lev else (
            "Distance" if lev == "Distance_z" else "Npenguins")
        rows.append({
            "model": "binary_approach", "outcome": "approach", "term": lab,
            "term_group": group, "scale": scale,
            "or": float(np.exp(w["estimate"] * mult)),
            "ci_low": float(np.exp(w["ci_low"] * mult)),
            "ci_high": float(np.exp(w["ci_high"] * mult)),
            "p_value": w["p"], "n_obs": int(len(d)),
            "n_clusters": inf["G"], "method": "Firth logit, cluster by expID",
            "note": "",
        })
    # AP joint tests
    C = np.zeros((3, fit["n_params"]))
    for r, lev in enumerate(["flat", "mod", "tv"]):
        C[r, coef_index(1, TERM_IDX[lev], p)] = 1.0
    w = wald_joint(beta, V, C)
    test_rows.append({"model": "binary_approach", "test": "calltype_3df",
                      "chi2": w["chi2"], "df": w["df"], "p_value": w["p"],
                      "note": "Firth Wald; flat=mod=tv=0"})
    C = np.zeros((2, fit["n_params"]))
    C[0, coef_index(1, TERM_IDX["mod"], p)] = 1.0
    C[0, coef_index(1, TERM_IDX["flat"], p)] = -1.0
    C[1, coef_index(1, TERM_IDX["tv"], p)] = 1.0
    C[1, coef_index(1, TERM_IDX["flat"], p)] = -1.0
    w = wald_joint(beta, V, C)
    test_rows.append({"model": "binary_approach", "test": "within_call_2df",
                      "chi2": w["chi2"], "df": w["df"], "p_value": w["p"],
                      "note": "Firth Wald; mod=flat and tv=flat"})

    out = pd.DataFrame(rows)
    out["p_bh"] = np.nan
    for mdl, idx in out.groupby("model").groups.items():
        out.loc[idx, "p_bh"] = bh(out.loc[idx, "p_value"].to_numpy())
    out = out[["model", "outcome", "term", "term_group", "scale", "or",
               "ci_low", "ci_high", "p_value", "p_bh", "n_obs", "n_clusters",
               "method", "note"]]
    out.to_csv(OUT / "q3_joint_binary.csv", index=False)

    tests = pd.DataFrame(test_rows)
    tests["p_bh"] = np.nan
    for tname, idx in tests.groupby("test").groups.items():
        tests.loc[idx, "p_bh"] = bh(tests.loc[idx, "p_value"].to_numpy())
    tests = tests[["model", "test", "chi2", "df", "p_value", "p_bh", "note"]]
    tests.to_csv(OUT / "q3_joint_binary_tests.csv", index=False)
    print(f"[A4] q3_joint_binary.csv {len(out)} rows; "
          f"q3_joint_binary_tests.csv {len(tests)} rows")
    return out, tests, fit, inf


# ---------------------------------------------------------------------------
# Distance sensitivity: conditional (paired) logit and matched-sample Firth
# ---------------------------------------------------------------------------
def run_conditional_logit(d):
    """Conditional (fixed-effects) logit: the pair is the stratum.

    Concordant pairs contribute no information; the Type coefficient is a
    within-pair (discordant-pair) estimand and is adjusted for the within-pair
    distance gap.  This addresses the 90/139 pairs whose call and control
    distances differ.
    """
    from statsmodels.discrete.conditional_models import ConditionalLogit

    dd = d.copy()
    dd["call"] = (dd["Type"] == "call").astype(float)
    dd["dist"] = dd["Distance"].astype(float)
    dd["np"] = dd["Npenguins"].astype(float)
    rows = []
    specs = [("ResponseYesNo", "any"), ("HeadsUpYesNo", "heads_up"),
             ("VocalYesNo", "vocal")]
    for ycol, lab in specs:
        y = dd[ycol].to_numpy(int)
        groups = dd["expID"].to_numpy()
        pairs = dd.pivot(index="expID", columns="Type", values=ycol)
        n_disc = int((((pairs["call"] == 1) & (pairs["control"] == 0)) |
                      ((pairs["call"] == 0) & (pairs["control"] == 1))).sum())
        # Npenguins is omitted: only 2/139 pairs differ within pair, so the
        # conditional likelihood cannot identify it (the model is singular).
        for model, cols in [
            ("type_only", ["call"]),
            ("type_distance", ["call", "dist"]),
        ]:
            X = dd[cols].to_numpy(float)
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    m = ConditionalLogit(y, X, groups=groups).fit(disp=0)
            except Exception as exc:  # noqa: BLE001
                rows.append({
                    "model": model, "behavior": lab, "term": "call_vs_control",
                    "scale": "vs control", "or": np.nan, "ci_low": np.nan,
                    "ci_high": np.nan, "p_value": np.nan, "p_sci": "",
                    "n_pairs": int(len(pairs)), "n_discordant": n_disc,
                    "method": "conditional (fixed-effects) logit",
                    "estimable": False, "note": f"{type(exc).__name__}: {exc}",
                })
                continue
            for j, col in enumerate(cols):
                if col == "call":
                    term, scale, mult = "call_vs_control", "vs control", 1.0
                elif col == "dist":
                    term, scale, mult = "Distance", "per 10 m", 10.0
                else:
                    term, scale, mult = "Npenguins", "per penguin", 1.0
                b = float(m.params[j]) * mult
                se = float(m.bse[j]) * mult
                pv = float(2.0 * norm.sf(abs(b / se))) if se > 0 else np.nan
                rows.append({
                    "model": model, "behavior": lab, "term": term, "scale": scale,
                    "or": float(np.exp(b)),
                    "ci_low": float(np.exp(b - 1.96 * se)),
                    "ci_high": float(np.exp(b + 1.96 * se)),
                    "p_value": pv, "p_sci": f"{pv:.3e}" if np.isfinite(pv) else "",
                    "n_pairs": int(len(pairs)), "n_discordant": n_disc,
                    "method": "conditional (fixed-effects) logit, groups=expID",
                    "estimable": True,
                    "note": "concordant pairs contribute no information; "
                            "within-pair estimand, not the marginal pooled OR",
                })
    # approach: all discordant pairs favour call -> conditional MLE at infinity
    pairs_a = dd.pivot(index="expID", columns="Type", values="ApproachYesNo")
    b_a = int(((pairs_a["call"] == 1) & (pairs_a["control"] == 0)).sum())
    c_a = int(((pairs_a["call"] == 0) & (pairs_a["control"] == 1)).sum())
    p_exact = float(binomtest(b_a, b_a + c_a, 0.5).pvalue) if b_a + c_a else 1.0
    rows.append({
        "model": "type_only", "behavior": "approach", "term": "call_vs_control",
        "scale": "vs control", "or": np.inf, "ci_low": np.nan,
        "ci_high": np.nan, "p_value": p_exact, "p_sci": f"{p_exact:.3e}",
        "n_pairs": int(len(pairs_a)), "n_discordant": b_a + c_a,
        "method": "conditional (fixed-effects) logit",
        "estimable": False,
        "note": ("all 23 discordant pairs favour call; conditional MLE at "
                 "infinity; exact paired McNemar p reported"),
    })
    out = pd.DataFrame(rows)
    out = out[["model", "behavior", "term", "scale", "or", "ci_low", "ci_high",
               "p_value", "p_sci", "n_pairs", "n_discordant", "method",
               "estimable", "note"]]
    out.to_csv(OUT / "q3_conditional_logit.csv", index=False)
    print(f"[A8] q3_conditional_logit.csv {len(out)} rows")
    return out


def run_distance_matching(d, thresholds=(0, 10, 20)):
    call = d[d["Type"] == "call"].set_index("expID").sort_index()
    ctrl = d[d["Type"] == "control"].set_index("expID").sort_index()
    ids = np.array(sorted(set(call.index) & set(ctrl.index)))
    gap = (call.loc[ids, "Distance"].to_numpy(float) -
           ctrl.loc[ids, "Distance"].to_numpy(float))
    absgap = np.abs(gap)
    npgap = (call.loc[ids, "Npenguins"].to_numpy(float) -
             ctrl.loc[ids, "Npenguins"].to_numpy(float))
    rows = []
    for metric, value in [
        ("n_pairs", len(ids)),
        ("n_distance_mismatch", int((absgap > 0).sum())),
        ("median_abs_gap_m", float(np.median(absgap))),
        ("max_abs_gap_m", float(absgap.max())),
        ("n_exact_match", int((absgap == 0).sum())),
        ("n_within_10m", int((absgap <= 10).sum())),
        ("n_within_20m", int((absgap <= 20).sum())),
        ("n_npenguins_mismatch", int((npgap != 0).sum())),
        ("max_abs_npenguins_gap", float(np.abs(npgap).max())),
    ]:
        rows.append({"record_type": "pair_structure", "metric": metric,
                     "value": value, "behavior": "", "stratum": "",
                     "n_pairs": np.nan, "call_rate": np.nan,
                     "control_rate": np.nan, "diff": np.nan, "b_call_only": np.nan,
                     "c_control_only": np.nan, "p_mcnemar": np.nan,
                     "p_bh": np.nan, "note": ""})
    strata = {
        "all": np.ones(len(ids), bool),
        "exact_match": absgap == 0,
        "mismatch": absgap > 0,
        "within_10m": absgap <= 10,
    }
    behaviors = [("any", "ResponseYesNo"), ("heads_up", "HeadsUpYesNo"),
                 ("vocal", "VocalYesNo"), ("approach", "ApproachYesNo")]
    for s, mask in strata.items():
        for beh, col in behaviors:
            a = call.loc[ids, col].to_numpy(float)[mask]
            b = ctrl.loc[ids, col].to_numpy(float)[mask]
            b_only = int(((a == 1) & (b == 0)).sum())
            c_only = int(((a == 0) & (b == 1)).sum())
            p = (float(binomtest(b_only, b_only + c_only, 0.5).pvalue)
                 if b_only + c_only > 0 else 1.0)
            rows.append({
                "record_type": "stratum_response", "metric": "mcnemar",
                "value": np.nan, "behavior": beh, "stratum": s,
                "n_pairs": int(mask.sum()),
                "call_rate": float(a.mean()), "control_rate": float(b.mean()),
                "diff": float(a.mean() - b.mean()),
                "b_call_only": b_only, "c_control_only": c_only,
                "p_mcnemar": p, "p_bh": np.nan,
                "note": "exact paired McNemar; distance strata are defined by |call-control|",
            })
    out = pd.DataFrame(rows)
    m = out["record_type"] == "stratum_response"
    for s, idx in out[m].groupby("stratum").groups.items():
        out.loc[idx, "p_bh"] = bh(out.loc[idx, "p_mcnemar"].to_numpy())
    out["p_mcnemar_sci"] = out["p_mcnemar"].map(
        lambda v: "" if pd.isna(v) else f"{v:.3e}")
    out["p_bh_sci"] = out["p_bh"].map(
        lambda v: "" if pd.isna(v) else f"{v:.3e}")
    out.to_csv(OUT / "q3_distance_matching.csv", index=False)
    print(f"[A9] q3_distance_matching.csv {len(out)} rows")

    # matched-sample Firth sensitivity for the 8-category model
    match_rows = []
    for thr in thresholds:
        sel = ids[absgap <= thr]
        dm = d[d["expID"].isin(sel)].copy()
        X, names, meta = design_calltype4(dm, standardize=True)
        y = dm["combo_code"].to_numpy(int)
        p = X.shape[1]
        fitm = fit_mnlogit(y, X, kind="firth", maxiter=3000)
        infm = firth_inference(fitm, y, X, dm["expID"].to_numpy())
        bvec, V = fitm["beta"].ravel(), infm["V"]
        sample = "distance_exact" if thr == 0 else f"distance_le{thr}m"
        for k in range(1, 8):
            c = np.zeros(fitm["n_params"])
            for lev in ["flat", "mod", "tv"]:
                c[coef_index(k, TERM_IDX[lev], p)] = 1.0 / 3.0
            w = wald_single(bvec, V, c)
            match_rows.append({
                "sample": sample, "threshold_m": thr, "n_pairs": int(len(sel)),
                "n_obs": int(len(dm)), "n_clusters": int(infm["G"]),
                "combo": COMBOS[k], "term": "call_vs_control_avg",
                "rrr": float(np.exp(w["estimate"])),
                "ci_low": float(np.exp(w["ci_low"])),
                "ci_high": float(np.exp(w["ci_high"])),
                "p_value": float(w["p"]), "converged": bool(fitm["converged"]),
                "note": "Firth-penalised; matched on within-pair distance",
            })
        for term, a_, b_ in [("mod_vs_flat", "mod", "flat"),
                             ("tv_vs_flat", "tv", "flat")]:
            c = np.zeros(fitm["n_params"])
            c[coef_index(6, TERM_IDX[a_], p)] = 1.0
            c[coef_index(6, TERM_IDX[b_], p)] = -1.0
            w = wald_single(bvec, V, c)
            match_rows.append({
                "sample": sample, "threshold_m": thr, "n_pairs": int(len(sel)),
                "n_obs": int(len(dm)), "n_clusters": int(infm["G"]),
                "combo": "C011", "term": term,
                "rrr": float(np.exp(w["estimate"])),
                "ci_low": float(np.exp(w["ci_low"])),
                "ci_high": float(np.exp(w["ci_high"])),
                "p_value": float(w["p"]), "converged": bool(fitm["converged"]),
                "note": "Firth-penalised; matched on within-pair distance",
            })
    match = pd.DataFrame(match_rows)
    match.to_csv(OUT / "q3_combo_model_matched.csv", index=False)
    print(f"[A9] q3_combo_model_matched.csv {len(match)} rows")
    return out, match


# ---------------------------------------------------------------------------
# Model comparison
# ---------------------------------------------------------------------------
def grouped_folds(groups, n_splits=10, seed=SEED):
    ug = np.unique(groups).copy()
    rng = np.random.default_rng(seed)
    rng.shuffle(ug)
    fold_of = {g: i % n_splits for i, g in enumerate(ug)}
    return np.array([fold_of[g] for g in groups])


def cv_binary(formula, data, target, n_splits=10):
    folds = grouped_folds(data["expID"].to_numpy(), n_splits)
    lls, aucs = [], []
    for k in range(n_splits):
        train, test = data[folds != k], data[folds == k]
        try:
            m = smf.logit(formula, data=train).fit(disp=0, maxiter=300)
            p = m.predict(test)
        except Exception:
            p = np.full(len(test), float(train[target].mean()))
        y = test[target].to_numpy()
        p = np.clip(p, 1e-12, 1 - 1e-12)
        lls.append(float(-np.mean(np.where(y == 1, np.log(p), np.log(1 - p)))))
        aucs.append(float(roc_auc_score(y, p)) if len(np.unique(y)) > 1 else np.nan)
    return float(np.mean(lls)), float(np.std(lls, ddof=1) / np.sqrt(n_splits)), \
        float(np.nanmean(aucs))


def cv_mnlogit(formula, data, target, n_splits=10):
    folds = grouped_folds(data["expID"].to_numpy(), n_splits)
    lls = []
    ok = 0
    for k in range(n_splits):
        train, test = data[folds != k], data[folds == k]
        try:
            m = smf.mnlogit(formula, data=train).fit(disp=0, maxiter=1000,
                                                     method="newton")
            pred = m.predict(test)
            y = test[target].to_numpy(int)
            p = np.clip(pred.to_numpy()[np.arange(len(test)), y], 1e-12, 1.0)
            lls.append(float(-np.mean(np.log(p))))
            ok += 1
        except Exception:
            lls.append(np.nan)
    arr = np.array(lls, float)
    fin = np.isfinite(arr)
    if fin.sum() == 0:
        return np.nan, np.nan, 0
    return float(np.nanmean(arr)), float(np.nanstd(arr, ddof=1) / np.sqrt(fin.sum())), ok


def run_model_comparison(d, firth_diag):
    rows = []

    def add_row(family, model, formula, res, lr_chi2=np.nan, lr_df=np.nan,
                lr_p=np.nan, cv=np.nan, cv_se=np.nan, cv_extra=np.nan,
                note="", converged=True, n_clusters=None):
        if n_clusters is None:
            n_clusters = int(d["expID"].nunique())
        rows.append({
            "family": family, "model": model, "formula": formula,
            "n_obs": int(res.nobs) if hasattr(res, "nobs") else len(d),
            "n_params": int(np.size(res.params)),
            "n_clusters": int(n_clusters),
            "loglik": float(res.llf), "aic": float(res.aic),
            "bic": float(res.bic),
            "lr_chi2_vs_prev": lr_chi2, "lr_df": lr_df, "lr_p": lr_p,
            "cv_logloss": cv, "cv_logloss_se": cv_se, "cv_extra": cv_extra,
            "converged": converged, "note": note,
        })

    # ---- binary any-response nested sequence ----
    bin_forms = [
        ("M1_type_only", "ResponseYesNo ~ C(Type, Treatment(reference='control'))"),
        ("M2_plus_context", "ResponseYesNo ~ C(Type, Treatment(reference='control')) + C(Context, Treatment(reference='after'))"),
        ("M3_plus_distance", "ResponseYesNo ~ C(Type, Treatment(reference='control')) + C(Context, Treatment(reference='after')) + Distance"),
        ("M4_plus_npenguins", "ResponseYesNo ~ C(Type, Treatment(reference='control')) + C(Context, Treatment(reference='after')) + Distance + Npenguins"),
        ("M5_plus_calltype", "ResponseYesNo ~ C(CallType4, Treatment(reference='control')) + C(Context, Treatment(reference='after')) + Distance + Npenguins"),
    ]
    prev = None
    for name, form in bin_forms:
        res = smf.logit(form, data=d).fit(disp=0, maxiter=300)
        lr_chi2 = lr_df = lr_p = np.nan
        if prev is not None:
            lr_chi2 = 2.0 * (res.llf - prev.llf)
            lr_df = float(np.size(res.params) - np.size(prev.params))
            lr_p = float(chi2.sf(lr_chi2, lr_df))
        cv, cvse, auc = cv_binary(form, d, "ResponseYesNo")
        add_row("binary_any_response", name, form, res, lr_chi2, lr_df, lr_p,
                cv, cvse, auc,
                note="nested binary logit; CV = 10-fold grouped by expID; cv_extra = CV AUC")
        prev = res

    # ---- conditional profile among call responders ----
    call = d[d["Type"] == "call"].copy()
    resp = call[call["ResponseYesNo"] == 1].copy()
    prof = np.where(resp["ApproachYesNo"] == 1, "anyAP",
                    np.where((resp["HeadsUpYesNo"] == 1) & (resp["VocalYesNo"] == 1),
                             "HU_VO",
                             np.where(resp["HeadsUpYesNo"] == 1, "HU_only", "VO_only")))
    resp["profile_code"] = prof.tolist()
    resp["profile_code"] = resp["profile_code"].map(
        {"HU_only": 0, "VO_only": 1, "HU_VO": 2, "anyAP": 3})
    prof_forms = [
        ("M1_calltype_only", "profile_code ~ C(CallType, Treatment(reference='flat'))"),
        ("M2_plus_context", "profile_code ~ C(CallType, Treatment(reference='flat')) + C(Context, Treatment(reference='after'))"),
        ("M3_plus_distance", "profile_code ~ C(CallType, Treatment(reference='flat')) + C(Context, Treatment(reference='after')) + Distance"),
        ("M4_plus_npenguins", "profile_code ~ C(CallType, Treatment(reference='flat')) + C(Context, Treatment(reference='after')) + Distance + Npenguins"),
    ]
    prev = None
    for name, form in prof_forms:
        res = smf.mnlogit(form, data=resp).fit(disp=0, maxiter=1000, method="newton")
        lr_chi2 = lr_df = lr_p = np.nan
        if prev is not None:
            lr_chi2 = 2.0 * (res.llf - prev.llf)
            lr_df = float(np.size(res.params) - np.size(prev.params))
            lr_p = float(chi2.sf(lr_chi2, lr_df))
        cv, cvse, ok = cv_mnlogit(form, resp, "profile_code")
        add_row("combo4_call_responders", name, form, res, lr_chi2, lr_df, lr_p,
                cv, cvse, float(ok),
                note="conditional on any response; 4 profiles; CV = 10-fold grouped by expID; cv_extra = successful folds",
                n_clusters=int(resp["expID"].nunique()))
        prev = res

    # ---- Firth full model summary ----
    rows.append({
        "family": "combo8_full_firth", "model": "Firth_8cat_full",
        "formula": "8-category MNLogit; CallType4 + Context + Distance + Npenguins",
        "n_obs": 278, "n_params": firth_diag["n_params"],
        "n_clusters": firth_diag["n_clusters"],
        "loglik": firth_diag["loglik"], "aic": np.nan, "bic": np.nan,
        "lr_chi2_vs_prev": np.nan, "lr_df": np.nan, "lr_p": np.nan,
        "cv_logloss": np.nan, "cv_logloss_se": np.nan, "cv_extra": np.nan,
        "converged": firth_diag["converged"],
        "note": ("Firth-penalised; AIC/BIC not reported because 5/7 non-reference "
                 "combinations have zero control support (boundary likelihood); "
                 f"penalty={firth_diag['penalty']:.3f}; "
                 f"objective={firth_diag['objective']:.3f}; "
                 f"grad_max={firth_diag['grad_max']:.2e}"),
    })
    att = unpenalized_mnlogit_attempt(d)
    rows.append({
        "family": "combo8_full_unpenalized", "model": "MNLogit_8cat_unpenalized",
        "formula": "8-category MNLogit; CallType4 + Context + Distance + Npenguins",
        "n_obs": att["n_obs"], "n_params": att["n_params"],
        "n_clusters": att["n_clusters"], "loglik": att.get("loglik", np.nan),
        "aic": np.nan, "bic": np.nan, "lr_chi2_vs_prev": np.nan,
        "lr_df": np.nan, "lr_p": np.nan, "cv_logloss": np.nan,
        "cv_logloss_se": np.nan, "cv_extra": np.nan,
        "converged": att["converged"],
        "note": ("FAILS: complete separation. " + str(att["message"])),
    })

    out = pd.DataFrame(rows)
    out.to_csv(OUT / "q3_combo_model_fit.csv", index=False)
    print(f"[A5] q3_combo_model_fit.csv  {len(out)} rows")
    return out


# ---------------------------------------------------------------------------
# Figure
# ---------------------------------------------------------------------------
def make_figure():
    plt = setup_mpl()
    pred = pd.read_csv(OUT / "q3_combo_pred.csv")
    model = pd.read_csv(OUT / "q3_combo_model.csv")
    desc = pd.read_csv(OUT / "q3_combo_desc.csv")

    groups = ["control", "flat", "mod", "tv"]
    g_labels = {"control": "Control", "flat": "Flat", "mod": "Modulated",
                "tv": "Two-voice"}
    # Sea Salt Coral encoding for the eight response profiles: no response =
    # neutral control, single behaviours = saturated data colours, two-way
    # profiles = matching pastel fills, all three = the validated violet slot.
    combo_colors = [
        sci_style.COLORS["control"],   # C000 No response
        sci_style.COLORS["flat"],      # C100 Heads-up only
        sci_style.COLORS["mod"],       # C010 Vocal only
        sci_style.COLORS["tv"],        # C001 Approach only
        sci_style.FILLS["flat"],       # C110 Heads-up + vocal
        sci_style.FILLS["tv"],         # C101 Heads-up + approach
        sci_style.FILLS["mod"],        # C011 Vocal + approach
        sci_style.COLORS["violet"],    # C111 All three
    ]
    fig = plt.figure(figsize=(13.2, 10.8))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1.0], hspace=0.42,
                          wspace=0.32, left=0.08, right=0.985, top=0.93,
                          bottom=0.15)

    # (A) observed stacked distribution
    axA = fig.add_subplot(gs[0, 0])
    bottom = np.zeros(len(groups))
    for j, combo in enumerate(COMBOS):
        vals = []
        for g in groups:
            row = desc[desc["combo"] == combo]
            if g == "control":
                vals.append(float(row["control_prob"].iloc[0]))
            elif g == "flat":
                vals.append(float(pred[(pred["prob_type"] == "marginal_standardized") &
                                       (pred["call_type"] == g) & (pred["combo"] == combo)]["observed_prob"].iloc[0]))
            else:
                vals.append(float(pred[(pred["prob_type"] == "marginal_standardized") &
                                       (pred["call_type"] == g) & (pred["combo"] == combo)]["observed_prob"].iloc[0]))
        axA.bar(np.arange(len(groups)), vals, bottom=bottom, width=0.68,
                color=combo_colors[j], edgecolor="white", linewidth=0.9,
                label=COMBO_LABELS[combo])
        bottom += np.array(vals)
    axA.set_xticks(np.arange(len(groups)))
    axA.set_xticklabels([g_labels[g] for g in groups])
    for i, g in enumerate(groups):
        n = int(pred[(pred["prob_type"] == "marginal_standardized") &
                     (pred["call_type"] == g)]["n_group"].iloc[0])
        axA.text(i, 1.015, f"n={n}", ha="center", va="bottom", fontsize=8,
                 color=INK2)
    axA.set_ylim(0, 1.08)
    axA.set_ylabel("Probability")
    axA.set_title("Observed combination distribution", loc="left")
    axA.grid(axis="y", alpha=0.6)
    axA.set_axisbelow(True)
    sci_style.panel_label(axA, "A")
    sci_style.soften(axA)

    # (B) predicted stacked distribution
    axB = fig.add_subplot(gs[0, 1])
    bottom = np.zeros(len(groups))
    for j, combo in enumerate(COMBOS):
        vals = [float(pred[(pred["prob_type"] == "marginal_standardized") &
                            (pred["call_type"] == g) & (pred["combo"] == combo)]["prob"].iloc[0])
                for g in groups]
        axB.bar(np.arange(len(groups)), vals, bottom=bottom, width=0.68,
                color=combo_colors[j], edgecolor="white", linewidth=0.9)
        bottom += np.array(vals)
    axB.set_xticks(np.arange(len(groups)))
    axB.set_xticklabels([g_labels[g] for g in groups])
    axB.set_ylim(0, 1.08)
    axB.set_ylabel("Probability")
    axB.set_title("Firth multinomial-logit prediction", loc="left")
    axB.grid(axis="y", alpha=0.6)
    axB.set_axisbelow(True)
    sci_style.panel_label(axB, "B")
    sci_style.soften(axB)

    # (C) forest: average call vs control
    axC = fig.add_subplot(gs[1, 0])
    combos_c = [c for c in COMBOS if c != "C000"]
    ypos = np.arange(len(combos_c))[::-1]
    for y, combo in zip(ypos, combos_c):
        row = model[(model["term"] == "call_vs_control_avg") &
                    (model["combo"] == combo)].iloc[0]
        structural = combo in STRUCTURAL_ZERO
        col = sci_style.COLORS["accent"]
        axC.plot([row["ci_low"], row["ci_high"]], [y, y], color=col,
                 linewidth=1.6, solid_capstyle="round", alpha=0.9)
        axC.plot(row["rrr"], y, marker="s" if structural else "o",
                 markersize=6.5 if structural else 7,
                 markerfacecolor="white" if structural else col,
                 markeredgecolor=col, markeredgewidth=1.4, zorder=3)
        axC.text(430, y, f"{fmt_rrr(row['rrr'])} [{fmt_rrr(row['ci_low'])}, "
                         f"{fmt_rrr(row['ci_high'])}]",
                 va="center", ha="left", fontsize=7.4, color=INK)
    axC.axvline(1.0, color=sci_style.MUTED, linewidth=0.8, zorder=1)
    axC.set_xscale("log")
    axC.set_yticks(ypos)
    axC.set_yticklabels([COMBO_LABELS[c] for c in combos_c], fontsize=8.5)
    axC.set_xlabel("Relative risk ratio vs no response (log scale)")
    axC.set_title("Call vs control, average over call types", loc="left")
    axC.grid(axis="x", alpha=0.6)
    axC.set_axisbelow(True)
    axC.set_xlim(0.4, 3200)
    sci_style.panel_label(axC, "C")
    sci_style.soften(axC)
    axC.text(0.0, -0.24,
             "filled = identified; open = sample zero (0/139)\n"
             "exact 95% upper bound 2.62%; Firth-penalised, not identified",
             transform=axC.transAxes, fontsize=6.8, color=INK2, va="top")

    # (D) forest: within-call contrasts
    axD = fig.add_subplot(gs[1, 1])
    off = 0.16
    for y, combo in zip(ypos, combos_c):
        for dx, term, col, mk in [(-off, "mod_vs_flat", sci_style.COLORS["mod"], "o"),
                                  (off, "tv_vs_flat", sci_style.COLORS["tv"], "s")]:
            row = model[(model["term"] == term) & (model["combo"] == combo)].iloc[0]
            axD.plot([row["ci_low"], row["ci_high"]], [y + dx, y + dx],
                     color=col, linewidth=1.4, solid_capstyle="round", alpha=0.9)
            axD.plot(row["rrr"], y + dx, marker=mk, markersize=5.5,
                     markerfacecolor=col, markeredgecolor="white",
                     markeredgewidth=0.6, zorder=3)
    axD.axvline(1.0, color=sci_style.MUTED, linewidth=0.8, zorder=1)
    axD.set_xscale("log")
    axD.set_yticks(ypos)
    axD.set_yticklabels([COMBO_LABELS[c] for c in combos_c], fontsize=8.5)
    axD.set_xlabel("Relative risk ratio vs flat call (log scale)")
    axD.set_title("CallType contrasts within call trials", loc="left")
    axD.grid(axis="x", alpha=0.6)
    axD.set_axisbelow(True)
    axD.set_xlim(0.1, 120)
    sci_style.panel_label(axD, "D")
    sci_style.soften(axD)
    # annotate the BH-significant mod-vs-flat contrast
    row_sig = model[(model["term"] == "mod_vs_flat") & (model["combo"] == "C011")].iloc[0]
    y_sig = ypos[list(combos_c).index("C011")]
    axD.text(38, y_sig + 0.06,
             f"{fmt_rrr(row_sig['rrr'])} [{fmt_rrr(row_sig['ci_low'])}, "
             f"{fmt_rrr(row_sig['ci_high'])}]\nBH q = {row_sig['p_bh']:.4f}",
             fontsize=7.0, color=INK, va="center", ha="left")
    from matplotlib.lines import Line2D
    axD.legend(handles=[
        Line2D([], [], marker="o", color=sci_style.COLORS["mod"], linestyle="-",
               markersize=5, label="Modulated vs flat"),
        Line2D([], [], marker="s", color=sci_style.COLORS["tv"], linestyle="-",
               markersize=5, label="Two-voice vs flat"),
    ], frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2)

    # shared legend for combos
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=combo_colors[j], edgecolor="white")
               for j in range(8)]
    labels = [COMBO_LABELS[c] for c in COMBOS]
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.015), fontsize=8.2,
               handlelength=1.1, columnspacing=1.6)

    save_pdf(fig, "F_combo_model.pdf")
    plt.close(fig)
    print("[A6] figures/F_combo_model.pdf")


# ---------------------------------------------------------------------------
def main():
    d = load_data()
    print(f"[A0] data {d.shape}; expIDs={d['expID'].nunique()}; "
          f"tracks={d['PlaybackTrack'].nunique()}")
    desc = run_descriptive(d)
    fit, inf, pred, tests, diag = run_firth_combo(d)
    hurdle, ht, hpred, m1, m2 = run_hurdle(d)
    joint, jt, apfit, apinf = run_joint_binary(d)
    cond = run_conditional_logit(d)
    dist, matched = run_distance_matching(d)
    comp = run_model_comparison(d, diag)
    make_figure()
    print("[A7] done")


if __name__ == "__main__":
    main()
