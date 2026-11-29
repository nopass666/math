"""Independent behavior-layer recomputation (Data02) for Q2-V.

Rebuilds F from my own acoustic point fit, fits the four behavior models with
an independent IRLS + expID cluster-robust CR1 covariance, recomputes BIC and
leave-one-expID-out CV, and checks the claim reconciliation numbers.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit, logit
from scipy.stats import norm

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
RAW = REPO / "2026APMCM_C_Q1Q3" / "data" / "raw"
OUT = REPO / "q2_work" / "verify" / "q2v"

# My independent acoustic point estimates (see acoustic_independent.out).
PARAMS = {
    "flat": dict(L=0.1638513848317701, U=0.9999999999030617, k=0.022432312429730504, d50=74.75917384263826),
    "mod": dict(L=0.23002186034586145, U=0.845032679586565, k=0.027829769521217105, d50=135.83554704801162),
    "tv": dict(L=0.2792297201057484, U=0.7672041675191246, k=0.4402793371867229, d50=131.3359949780732),
}


def fidelity(p, d):
    d = np.asarray(d, float)
    return p["L"] + (p["U"] - p["L"]) / (1 + np.exp(np.clip(p["k"] * (d - p["d50"]), -60, 60)))


def build_data():
    df = pd.read_csv(RAW / "Data02_AfricanPenguins_playbacks_data.csv").reset_index(drop=True)
    df["call"] = df["Type"].eq("call").astype(float)
    df["fidelity"] = 0.0
    for ct, p in PARAMS.items():
        mask = (df["CallType"] == ct) & (df["call"] == 1)
        df.loc[mask, "fidelity"] = fidelity(p, df.loc[mask, "Distance"].to_numpy(float))
    lg = np.log1p(df["Npenguins"].astype(float))
    df["group_z"] = (lg - lg.mean()) / lg.std(ddof=0)
    # track mapping: controls inherit the paired call's track
    call_track = df[df["call"] == 1].set_index("expID")["PlaybackTrack"].to_dict()
    df["track"] = [t if c else call_track.get(e, "control")
                   for t, e, c in zip(df["PlaybackTrack"], df["expID"], df["call"])]
    return df


MODELS = {
    "shipped_F_group": ["intercept", "fidelity", "group"],
    "call_indicator_F_group": ["intercept", "call", "fidelity", "group"],
    "call_indicator_group_noF": ["intercept", "call", "group"],
    "call_only_F_group": ["intercept", "fidelity", "group"],
}


def design(df, model):
    cols = [np.ones(len(df))]
    for term in MODELS[model][1:]:
        cols.append(df[{"fidelity": "fidelity", "call": "call", "group": "group_z"}[term]].to_numpy(float))
    return np.column_stack(cols)


def fit_irls(X, y, ridge=1e-5, max_iter=250):
    beta = np.zeros(X.shape[1])
    pen = ridge * np.eye(X.shape[1]); pen[0, 0] = 0.0
    for _ in range(max_iter):
        p = expit(np.clip(X @ beta, -40, 40))
        w = np.maximum(p * (1 - p), 1e-9)
        info = X.T @ (w[:, None] * X) + pen + 1e-12 * np.eye(X.shape[1])
        grad = X.T @ (y - p) - pen @ beta
        try:
            step = np.linalg.solve(info, grad)
        except np.linalg.LinAlgError:
            step = np.linalg.pinv(info) @ grad
        beta = beta + step
        if np.max(np.abs(step)) < 1e-10:
            break
    p = expit(np.clip(X @ beta, -40, 40))
    return beta, p


def ll(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))


def cr1(df, X, y, p, cluster_col="expID", ridge=1e-5):
    w = np.maximum(p * (1 - p), 1e-9)
    pen = ridge * np.eye(X.shape[1]); pen[0, 0] = 0.0
    bread = np.linalg.pinv(X.T @ (w[:, None] * X) + pen)
    score = X * (y - p)[:, None]
    labels = df[cluster_col].to_numpy()
    score_c = np.asarray([score[labels == g].sum(0) for g in pd.unique(labels)])
    G, k = score_c.shape
    meat = score_c.T @ score_c
    corr = G / max(G - 1, 1) * (len(df) - 1) / max(len(df) - k, 1)
    return corr * bread @ meat @ bread


def auc(y, p):
    y = np.asarray(y, int); p = np.asarray(p, float)
    pos = p[y == 1]; neg = p[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return np.nan
    comp = pos[:, None] - neg[None, :]
    return float(np.mean((comp > 0) + 0.5 * (comp == 0)))


def grouped_cv(df, model, response_col):
    X = design(df, model)
    y = df[response_col].to_numpy(float)
    preds = np.full(len(df), np.nan)
    exps = df["expID"].drop_duplicates().to_numpy()
    for e in exps:
        test = df["expID"].eq(e).to_numpy()
        beta, _ = fit_irls(X[~test], y[~test])
        preds[test] = expit(np.clip(X[test] @ beta, -40, 40))
    p = np.clip(preds, 1e-12, 1 - 1e-12)
    logloss = -float(np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
    call_mask = df["call"].to_numpy() == 1
    return dict(cv_log_loss=logloss, cv_brier=float(np.mean((y - preds) ** 2)),
                cv_auc=auc(y, preds), cv_auc_within_call=auc(y[call_mask], preds[call_mask]),
                cv_folds=len(exps), preds=preds)


def main():
    df = build_data()
    out = {}
    out["structure"] = {
        "rows": int(len(df)), "expids": int(df["expID"].nunique()),
        "call_rows": int((df["call"] == 1).sum()), "control_rows": int((df["call"] == 0).sum()),
        "call_types_call_rows": df[df["call"] == 1]["CallType"].value_counts().to_dict(),
        "contexts": df["Context"].value_counts().to_dict(),
        "tracks_call_rows": int(df[df["call"] == 1]["PlaybackTrack"].nunique()),
    }
    # pair distance mismatch
    pairs = df.pivot_table(index="expID", columns="Type", values="Distance", aggfunc="first").reset_index()
    pairs["gap"] = (pairs["control"] - pairs["call"]).abs()
    out["pairs"] = {
        "n": int(len(pairs)),
        "n_mismatch": int((pairs["gap"] > 0).sum()),
        "n_matched": int((pairs["gap"] == 0).sum()),
        "median_gap": float(pairs["gap"].median()),
        "max_gap": float(pairs["gap"].max()),
    }
    # group mismatches
    gp = df.pivot_table(index="expID", columns="Type", values="Npenguins", aggfunc="first").reset_index()
    out["pairs"]["n_group_mismatch"] = int((gp["call"] != gp["control"]).sum())
    out["pairs"]["group_mismatch_examples"] = [
        [int(r.expID), int(r.call), int(r.control)] for r in gp[gp["call"] != gp["control"]].itertuples()]

    # response rates and F support
    out["response_rates"] = {}
    for b, col in (("vocal", "VocalYesNo"), ("head_up", "HeadsUpYesNo"), ("approach", "ApproachYesNo")):
        out["response_rates"][b] = {
            "call": [int(df.loc[df.call == 1, col].sum()), int((df.call == 1).sum())],
            "control": [int(df.loc[df.call == 0, col].sum()), int((df.call == 0).sum())],
        }
    fc = df.loc[df.call == 1, "fidelity"]
    out["fidelity_support"] = {
        "min": float(fc.min()), "max": float(fc.max()), "n_distinct": int(fc.round(6).nunique()),
        "n_below_0p30": int((fc < 0.30).sum()),
        "n_below_0p2114": int((fc < 0.2114).sum()),
    }
    tv = df[(df.CallType == "tv") & (df.call == 1)]
    out["fidelity_support"]["tv_rows"] = int(len(tv))
    out["fidelity_support"]["tv_at_upper"] = int(np.isclose(tv["fidelity"], PARAMS["tv"]["U"], atol=1e-6).sum())
    out["fidelity_support"]["tv_distinct"] = int(tv["fidelity"].round(6).nunique())
    out["fidelity_support"]["tv_values"] = sorted(tv["fidelity"].round(6).unique().tolist())

    # model fits
    results = {}
    rows = []
    for behavior, col in (("vocal", "VocalYesNo"), ("head_up", "HeadsUpYesNo"), ("approach", "ApproachYesNo")):
        for model in MODELS:
            data = df[df.call == 1].reset_index(drop=True) if model == "call_only_F_group" else df
            y = data[col].to_numpy(float)
            X = design(data, model)
            beta, p = fit_irls(X, y)
            L = ll(y, p)
            k = X.shape[1]
            bic = math.log(len(data)) * k - 2 * L
            bic_cluster = math.log(data["expID"].nunique()) * k - 2 * L
            cov = cr1(data, X, y, p)
            se = np.sqrt(np.maximum(np.diag(cov), 0))
            names = MODELS[model]
            rec = {"behavior": behavior, "model": model, "n": int(len(data)), "k": int(k),
                   "loglik": L, "bic": bic, "bic_cluster": bic_cluster,
                   "terms": {}}
            for i, nm in enumerate(names):
                if nm == "intercept":
                    continue
                z = beta[i] / se[i] if se[i] > 0 else np.nan
                rec["terms"][nm] = {
                    "estimate": float(beta[i]), "se": float(se[i]),
                    "p": float(2 * (1 - norm.cdf(abs(z)))) if np.isfinite(z) else None,
                    "odds_ratio": float(np.exp(np.clip(beta[i], -40, 40))),
                    "ci_low_log": float(beta[i] - 1.96 * se[i]),
                    "ci_high_log": float(beta[i] + 1.96 * se[i]),
                    "ci_low_or": float(np.exp(np.clip(beta[i] - 1.96 * se[i], -40, 40))),
                    "ci_high_or": float(np.exp(np.clip(beta[i] + 1.96 * se[i], -40, 40))),
                }
            # store beta for distances
            rec["beta"] = beta.tolist(); rec["names"] = names
            results[(behavior, model)] = rec
            cv = grouped_cv(data, model, col)
            rec["cv"] = {kk: vv for kk, vv in cv.items() if kk != "preds"}
            rows.append({kk: rec[kk] for kk in ("behavior", "model", "n", "k", "loglik", "bic", "bic_cluster")}
                        | {f"cv_{kk}": vv for kk, vv in rec["cv"].items()})
    out["models"] = {f"{b}|{m}": {kk: vv for kk, vv in rec.items() if kk not in ("beta", "names")}
                     for (b, m), rec in results.items()}
    comp = pd.DataFrame(rows)

    # Compare to v2 wide model table
    v2 = pd.read_csv(REPO / "q2_work" / "model_v2" / "q2_behavior_models.csv")
    cmp_rows = []
    for _, r in v2.iterrows():
        key = f"{r['behavior']}|{r['model']}"
        mine = out["models"].get(key)
        if mine is None:
            continue
        cmp_rows.append({
            "behavior": r["behavior"], "model": r["model"],
            "bic_v2": r["bic"], "bic_mine": mine["bic"], "d_bic": mine["bic"] - r["bic"],
            "loglik_v2": np.nan, "loglik_mine": mine["loglik"],
            "cvll_v2": r["cv_log_loss"], "cvll_mine": mine["cv"]["cv_log_loss"],
            "d_cvll": mine["cv"]["cv_log_loss"] - r["cv_log_loss"],
            "auc_v2": r["cv_auc"], "auc_mine": mine["cv"]["cv_auc"],
            "d_auc": mine["cv"]["cv_auc"] - r["cv_auc"],
            "aucw_v2": r["cv_auc_within_call"], "aucw_mine": mine["cv"]["cv_auc_within_call"],
            "d_aucw": mine["cv"]["cv_auc_within_call"] - r["cv_auc_within_call"],
        })
    out["table_comparison"] = cmp_rows

    # Headline numbers
    out["headline"] = {
        "vocal_call_or_noF": out["models"]["vocal|call_indicator_group_noF"]["terms"]["call"],
        "headup_call_or_noF": out["models"]["head_up|call_indicator_group_noF"]["terms"]["call"],
        "vocal_within_call_F": out["models"]["vocal|call_only_F_group"]["terms"]["fidelity"],
        "headup_within_call_F": out["models"]["head_up|call_only_F_group"]["terms"]["fidelity"],
        "approach_within_call_F": out["models"]["approach|call_only_F_group"]["terms"]["fidelity"],
        "vocal_ind_F": out["models"]["vocal|call_indicator_F_group"]["terms"]["fidelity"],
        "headup_ind_F": out["models"]["head_up|call_indicator_F_group"]["terms"]["fidelity"],
        "approach_ind_F": out["models"]["approach|call_indicator_F_group"]["terms"]["fidelity"],
        "vocal_dBIC_noF_minus_shipped": out["models"]["vocal|call_indicator_group_noF"]["bic"] - out["models"]["vocal|shipped_F_group"]["bic"],
        "headup_dBIC_noF_minus_shipped": out["models"]["head_up|call_indicator_group_noF"]["bic"] - out["models"]["head_up|shipped_F_group"]["bic"],
        "approach_dBIC_noF_minus_shipped": out["models"]["approach|call_indicator_group_noF"]["bic"] - out["models"]["approach|shipped_F_group"]["bic"],
        "vocal_dBIC_indF_minus_shipped": out["models"]["vocal|call_indicator_F_group"]["bic"] - out["models"]["vocal|shipped_F_group"]["bic"],
    }

    # Independent statsmodels cross-check for the no-F call OR and call-only slopes
    try:
        import statsmodels.api as sm
        sm_rows = []
        for behavior, col in (("vocal", "VocalYesNo"), ("head_up", "HeadsUpYesNo"), ("approach", "ApproachYesNo")):
            d0 = df
            X0 = design(d0, "call_indicator_group_noF")
            fit0 = sm.GLM(d0[col].to_numpy(float), X0, family=sm.families.Binomial()).fit(
                cov_type="cluster", cov_kwds={"groups": d0["expID"].to_numpy()})
            sm_rows.append({"behavior": behavior, "model": "noF", "call_beta": float(fit0.params[1]),
                            "call_se": float(fit0.bse[1]),
                            "call_or": float(np.exp(fit0.params[1])),
                            "call_p": float(fit0.pvalues[1])})
            d1 = d0[d0.call == 1].reset_index(drop=True)
            X1 = design(d1, "call_only_F_group")
            fit1 = sm.GLM(d1[col].to_numpy(float), X1, family=sm.families.Binomial()).fit(
                cov_type="cluster", cov_kwds={"groups": d1["expID"].to_numpy()})
            sm_rows.append({"behavior": behavior, "model": "call_only", "F_beta": float(fit1.params[1]),
                            "F_se": float(fit1.bse[1]), "F_p": float(fit1.pvalues[1])})
        out["statsmodels_crosscheck"] = sm_rows
    except Exception as e:
        out["statsmodels_crosscheck"] = f"failed: {e}"

    # Q3 direct ORs
    q3 = pd.read_csv(REPO / "2026APMCM_C_Q1Q3" / "data_derived" / "q3_logit.csv")
    q3 = q3[q3["model"] == "B_flat_ref"]
    q3rows = []
    for b in ("any", "vocal", "headsup", "approach"):
        sub = q3[(q3.behavior == b) & (q3.term == "Distance")]
        if len(sub):
            q3rows.append({"behavior": b, "odds_ratio": float(sub["odds_ratio"].iloc[0]),
                           "p": float(sub["p_value"].iloc[0])})
    out["q3_distance"] = q3rows

    # Linked distance status checks
    linked = pd.read_csv(REPO / "q2_work" / "model_v2" / "q2_behavior_linked_distances_v2.csv")
    out["linked_status"] = {
        "vocal_shipped_presentations": linked[(linked.behavior == "vocal") & (linked.model == "shipped_F_group")]["presentation_status"].value_counts().to_dict(),
        "vocal_indicator_statuses": linked[(linked.behavior == "vocal") & (linked.model == "call_indicator_F_group")]["status"].value_counts().to_dict(),
        "headup_indicator_presentations": linked[(linked.behavior == "head_up") & (linked.model == "call_indicator_F_group")]["presentation_status"].value_counts().to_dict(),
        "approach_indicator_presentations": linked[(linked.behavior == "approach") & (linked.model == "call_indicator_F_group")]["presentation_status"].value_counts().to_dict(),
        "any_primary_word": int(linked["presentation_status"].astype(str).str.contains("primary").sum()),
    }

    # distance-gap sensitivity check
    gap = pd.read_csv(REPO / "q2_work" / "model_v2" / "q2_distance_gap_sensitivity.csv")
    out["gap_check"] = gap[gap.term == "pair_abs_gap_per_10m"][["behavior", "model", "estimate", "se_expid", "p_expid"]].to_dict("records")

    with open(OUT / "behavior_independent.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, default=float)

    print("structure:", out["structure"])
    print("pairs:", out["pairs"])
    print("response:", out["response_rates"])
    print("fidelity support:", out["fidelity_support"])
    print("\nmodel comparison (mine):")
    print(comp.to_string(index=False))
    print("\nv2 comparison:")
    print(pd.DataFrame(cmp_rows).to_string(index=False))
    print("\nheadline:")
    print(json.dumps(out["headline"], indent=2, default=float))
    print("\nstatsmodels crosscheck:")
    print(pd.DataFrame(out["statsmodels_crosscheck"]).to_string(index=False))
    print("\nQ3:", out["q3_distance"])
    print("\nlinked:", json.dumps(out["linked_status"], indent=2))
    print("\ngap:", out["gap_check"])


if __name__ == "__main__":
    main()
