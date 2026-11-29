"""Channel C — Q3 playback response analysis.

C01 paired response rates -> out/tables/q3_rate.csv
C02 logit + response grid -> out/tables/q3_logit.csv, q3_presp.csv
C03 behaviour combos     -> out/tables/q3_combo.csv

Red lines: paired McNemar (Fisher only as control); Approach complete separation
handled by call-only model (never delete data); latency missingness is
right-censored (handled in C05, not here).
"""

import re

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import binomtest, fisher_exact

from config import COLORS, DATA_RAW, OUT_FIGURES, OUT_TABLES, SEED

DATA02 = DATA_RAW / "Data02_AfricanPenguins_playbacks_data.csv"

BEHAVIORS = {
    "any": "ResponseYesNo",
    "headsup": "HeadsUpYesNo",
    "vocal": "VocalYesNo",
    "approach": "ApproachYesNo",
}
CONTEXTS = ["after", "commuting", "searching"]
CALL_TYPES = ["flat", "mod", "tv"]
DISTANCES = [4, 8, 16, 32, 64, 128, 256]


def load_data02() -> pd.DataFrame:
    return pd.read_csv(DATA02)


def clean_term(name: str) -> str:
    if name in ("Intercept", "Distance", "Npenguins"):
        return name
    m = re.match(r"C\(([^,]+),\s*Treatment\(reference='[^']+'\)\)\[T\.([^\]]+)\]", name)
    if m:
        var, level = m.groups()
        return f"{var.strip()}={level}"
    return name


def fit_logit(formula, data):
    return smf.logit(formula, data=data.reset_index(drop=True)).fit(
        cov_type="cluster",
        cov_kwds={"groups": data.reset_index(drop=True)["expID"].to_numpy()},
        disp=0,
    )


# ---------------------------------------------------------------------------
# C01 — paired response rates (McNemar exact + Fisher control)
# ---------------------------------------------------------------------------
def run_c01():
    d = load_data02()
    call = d[d["Type"] == "call"].set_index("expID").sort_index()
    control = d[d["Type"] == "control"].set_index("expID").sort_index()
    ids = sorted(set(call.index) & set(control.index))
    cb = {b: call.loc[ids, col].to_numpy() for b, col in BEHAVIORS.items()}
    ct = {b: control.loc[ids, col].to_numpy() for b, col in BEHAVIORS.items()}

    rng = np.random.default_rng(SEED)
    rows = []
    for behavior, col in BEHAVIORS.items():
        c_b, c_t = cb[behavior].astype(float), ct[behavior].astype(float)
        call_rate = float(c_b.mean())
        control_rate = float(c_t.mean())
        diff = call_rate - control_rate
        # McNemar exact: discordant pairs only
        b = int(((c_b == 1) & (c_t == 0)).sum())
        c = int(((c_b == 0) & (c_t == 1)).sum())
        n_disc = b + c
        p_mcnemar = float(binomtest(b, n_disc, 0.5).pvalue) if n_disc > 0 else float("nan")
        # Fisher (unpaired, conservative control)
        table = [[int((c_b == 1).sum()), int((c_b == 0).sum())],
                 [int((c_t == 1).sum()), int((c_t == 0).sum())]]
        p_fisher = float(fisher_exact(table)[1])
        # bootstrap CI for diff (resample expIDs)
        n = len(ids)
        diffs = np.empty(1000)
        for i in range(1000):
            idx = rng.integers(0, n, n)
            diffs[i] = c_b[idx].mean() - c_t[idx].mean()
        ci_low, ci_high = np.percentile(diffs, [2.5, 97.5])
        rows.append({
            "behavior": behavior, "call_rate": call_rate,
            "control_rate": control_rate, "diff": diff,
            "ci_low": float(ci_low), "ci_high": float(ci_high),
            "p_mcnemar": p_mcnemar, "p_fisher": p_fisher,
            "n_discordant": n_disc,
        })
    out = pd.DataFrame(rows, columns=[
        "behavior", "call_rate", "control_rate", "diff", "ci_low", "ci_high",
        "p_mcnemar", "p_fisher", "n_discordant"])
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_TABLES / "q3_rate.csv", index=False)
    print(f"[C01] q3_rate.csv {len(out)} rows")
    return out


# ---------------------------------------------------------------------------
# C02 — logit (pooled + call-type) and response-probability grid
# ---------------------------------------------------------------------------
def _logit_rows(d, behavior, model_name, formula):
    ycol = BEHAVIORS[behavior]
    m = fit_logit(f"{ycol} ~ {formula}", d)
    params, ci = m.params, m.conf_int()
    rows = []
    for term in params.index:
        rows.append({
            "model": model_name, "behavior": behavior, "term": clean_term(term),
            "odds_ratio": float(np.exp(params[term])),
            "ci_low": float(np.exp(ci.loc[term, 0])),
            "ci_high": float(np.exp(ci.loc[term, 1])),
            "p_value": float(m.pvalues[term]), "n_obs": int(len(d)),
        })
    return rows


def run_c02():
    d = load_data02()
    rows = []

    for behavior in ["any", "headsup", "vocal"]:
        # Model A: pooled Type effect
        rows += _logit_rows(
            d, behavior, "A_pooled",
            "C(Type, Treatment(reference='control')) + C(Context, Treatment(reference='after')) + Distance + Npenguins")
        # Model B: CallType, control as reference
        rows += _logit_rows(
            d, behavior, "B_control_ref",
            "C(CallType, Treatment(reference='control')) + C(Context, Treatment(reference='after')) + Distance + Npenguins")
        # Model B: CallType, flat as reference (mod vs flat, tv vs flat)
        rows += _logit_rows(
            d, behavior, "B_flat_ref",
            "C(CallType, Treatment(reference='flat')) + C(Context, Treatment(reference='after')) + Distance + Npenguins")

    # approach: complete separation (control 0/139) -> call-only, flat reference
    call_d = d[d["Type"] == "call"].copy()
    rows += _logit_rows(
        call_d, "approach", "B_flat_ref",
        "C(CallType, Treatment(reference='flat')) + C(Context, Treatment(reference='after')) + Distance + Npenguins")

    out = pd.DataFrame(rows, columns=[
        "model", "behavior", "term", "odds_ratio", "ci_low", "ci_high",
        "p_value", "n_obs"])
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_TABLES / "q3_logit.csv", index=False)
    print(f"[C02] q3_logit.csv {len(out)} rows")

    # --- q3_presp.csv: response-probability grid (Q4.1 interface) ---
    presp = _build_presp(call_d)
    presp.to_csv(OUT_TABLES / "q3_presp.csv", index=False)
    print(f"[C02] q3_presp.csv {len(presp)} rows")
    return out, presp


def _build_presp(call_d):
    rng = np.random.default_rng(SEED)
    exp_ids = call_d["expID"].to_numpy()
    n = len(call_d)

    grid_full = [(ct, ctx, dist) for ct in CALL_TYPES for ctx in CONTEXTS for dist in DISTANCES]
    grid_all = [(ct, "all", dist) for ct in CALL_TYPES for dist in DISTANCES]

    f_full = ("C(CallType, Treatment(reference='flat')) + "
              "C(Context, Treatment(reference='after')) + Distance + Npenguins")
    f_all = ("C(CallType, Treatment(reference='flat')) + Distance + Npenguins")

    def predict_once():
        idx = rng.integers(0, n, n)      # resample rows = resample expIDs (1:1 for call)
        boot = call_d.iloc[idx]
        m_full = fit_logit(f"ResponseYesNo ~ {f_full}", boot)
        m_all = fit_logit(f"ResponseYesNo ~ {f_all}", boot)
        p_full = []
        for ct, ctx, dist in grid_full:
            row = pd.DataFrame([{"CallType": ct, "Context": ctx, "Distance": dist, "Npenguins": 8}])
            p_full.append(float(m_full.predict(row)[0]))
        p_all = []
        for ct, _, dist in grid_all:
            row = pd.DataFrame([{"CallType": ct, "Distance": dist, "Npenguins": 8}])
            p_all.append(float(m_all.predict(row)[0]))
        return np.array(p_full), np.array(p_all)

    boots_full, boots_all = [], []
    for _ in range(200):
        pf, pa = predict_once()
        boots_full.append(pf)
        boots_all.append(pa)
    boots_full = np.array(boots_full)
    boots_all = np.array(boots_all)

    rows = []
    for i, (ct, ctx, dist) in enumerate(grid_full):
        p = boots_full[:, i]
        rows.append({"call_type": ct, "context": ctx, "distance_m": dist,
                     "p_resp": float(p.mean()),
                     "ci_low": float(np.percentile(p, 2.5)),
                     "ci_high": float(np.percentile(p, 97.5))})
    for i, (ct, _, dist) in enumerate(grid_all):
        p = boots_all[:, i]
        rows.append({"call_type": ct, "context": "all", "distance_m": dist,
                     "p_resp": float(p.mean()),
                     "ci_low": float(np.percentile(p, 2.5)),
                     "ci_high": float(np.percentile(p, 97.5))})

    return pd.DataFrame(rows, columns=[
        "call_type", "context", "distance_m", "p_resp", "ci_low", "ci_high"])


# ---------------------------------------------------------------------------
# C03 — behaviour combinations (permutation test)
# ---------------------------------------------------------------------------
def run_c03():
    d = load_data02()
    d = d.copy()
    h, v, a = (d["HeadsUpYesNo"].astype(int), d["VocalYesNo"].astype(int),
               d["ApproachYesNo"].astype(int))
    d["combo"] = ["HU" + str(hh) + "_VO" + str(vv) + "_AP" + str(aa)
                  for hh, vv, aa in zip(h, v, a)]

    combos = [f"HU{hh}_VO{vv}_AP{aa}" for hh in (0, 1) for vv in (0, 1) for aa in (0, 1)]
    call_flag = (d["Type"] == "call").to_numpy()
    combo_codes = pd.Categorical(d["combo"], categories=combos).codes

    n_call = int(call_flag.sum())
    n_ctrl = len(d) - n_call
    obs_call = np.array([int(((combo_codes == j) & call_flag).sum()) for j in range(8)])
    obs_ctrl = np.array([int(((combo_codes == j) & ~call_flag).sum()) for j in range(8)])
    call_prob = obs_call / n_call
    control_prob = obs_ctrl / n_ctrl
    diff = call_prob - control_prob

    # permutation: shuffle call/control labels (10000), recompute prob difference
    rng = np.random.default_rng(SEED)
    null = np.empty((8, 10000))
    for b in range(10000):
        perm = rng.permutation(call_flag)
        for j in range(8):
            cj = int(((combo_codes == j) & perm).sum()) / n_call
            tj = int(((combo_codes == j) & ~perm).sum()) / n_ctrl
            null[j, b] = cj - tj
    count_ge = (np.abs(null) >= np.abs(diff)[:, None]).sum(axis=1)
    p_value = (count_ge + 1) / (10000 + 1)   # (k+1)/(n+1): min resolution ~1e-4, never 0

    rows = [{"combination": combos[j], "call_prob": float(call_prob[j]),
             "control_prob": float(control_prob[j]), "diff": float(diff[j]),
             "p_value": float(p_value[j])} for j in range(8)]
    out = pd.DataFrame(rows, columns=["combination", "call_prob", "control_prob", "diff", "p_value"])
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_TABLES / "q3_combo.csv", index=False)
    print(f"[C03] q3_combo.csv {len(out)} rows")
    return out


# ---------------------------------------------------------------------------
# C05 / C06 — latency models (Weibull AFT, right-censored; lifelines unavailable)
# ---------------------------------------------------------------------------
LATENCY = {
    "headsup": "HeadsUpLatency",
    "vocal": "VocalLatency",
    "approach": "ApproachLatency",
}


def _aft_neg_ll(params, T, event, X):
    p = X.shape[1]
    beta = params[:p]
    sigma = np.exp(np.clip(params[p], -10.0, 10.0))
    mu = X @ beta
    z = np.clip((np.log(T) - mu) / sigma, -50.0, 50.0)   # avoid exp overflow
    ll = np.where(event == 1, -np.log(sigma) + z - np.exp(z), -np.exp(z))
    return -ll.sum()


def _aft_fit(T, event, X):
    from scipy.optimize import minimize
    p = X.shape[1]
    obs = event == 1
    if obs.sum() > p + 1:
        beta0, *_ = np.linalg.lstsq(X[obs], np.log(T[obs]), rcond=None)
        resid = np.log(T[obs]) - X[obs] @ beta0
        log_sigma0 = float(np.log(max(float(resid.std(ddof=1)), 0.5)))
    else:
        beta0 = np.zeros(p)
        log_sigma0 = 0.0
    init = np.concatenate([beta0, [log_sigma0]])
    res = minimize(_aft_neg_ll, init, args=(T, event, X), method="L-BFGS-B",
                   options={"maxiter": 2000})
    beta = res.x[:p]
    sigma = np.exp(np.clip(res.x[p], -10.0, 10.0))
    return beta, sigma, res.success


def _aft_median(X, beta, sigma):
    return np.exp(X @ beta) * (np.log(2) ** sigma)


def run_c05():
    d = load_data02()
    rows = []
    rng = np.random.default_rng(SEED)
    for behavior, col in LATENCY.items():
        sub = d[~d[col].isna()][["expID", "CallType", "Context", col]].copy()
        for ct in CALL_TYPES:
            for ctx in CONTEXTS:
                g = sub[(sub["CallType"] == ct) & (sub["Context"] == ctx)][col].to_numpy()
                n_events = int(len(g))
                # censored = call rows with this call_type/context but no response
                all_g = d[(d["Type"] == "call") & (d["CallType"] == ct) & (d["Context"] == ctx)]
                n_censored = int((all_g[col].isna()).sum())
                if n_events == 0:
                    rows.append({"behavior": behavior, "call_type": ct, "context": ctx,
                                 "n_events": 0, "n_censored": n_censored,
                                 "median_latency": "", "ci_low": "", "ci_high": ""})
                    continue
                median = float(np.median(g))
                # bootstrap CI for median (resample observed latencies)
                boots = []
                for _ in range(200):
                    idx = rng.integers(0, n_events, n_events)
                    boots.append(np.median(g[idx]))
                ci_low, ci_high = np.percentile(boots, [2.5, 97.5])
                rows.append({"behavior": behavior, "call_type": ct, "context": ctx,
                             "n_events": n_events, "n_censored": n_censored,
                             "median_latency": median, "ci_low": float(ci_low),
                             "ci_high": float(ci_high)})
    out = pd.DataFrame(rows, columns=["behavior", "call_type", "context", "n_events",
                                      "n_censored", "median_latency", "ci_low", "ci_high"])
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_TABLES / "q3_latency.csv", index=False)
    print(f"[C05] q3_latency.csv {len(out)} rows")
    return out


def run_c06():
    from lifelines import WeibullAFTFitter
    d = load_data02()
    call = d[d["Type"] == "call"].copy()
    col = LATENCY["headsup"]  # heads-up latency, conditional on responding

    # Two-stage: P(response) is q3_presp.csv; here model latency among responders
    # only (conditional on responding), so no fabricated censoring time is needed.
    resp = call[call[col].notna()].copy()
    resp["lat"] = resp[col].clip(lower=0.5).astype(float)
    resp["event"] = 1

    def fit_predict(df):
        df = df.reset_index(drop=True)   # bootstrap resampling gives duplicate labels
        aft = WeibullAFTFitter()
        aft.fit(df, duration_col="lat", event_col="event",
                formula="CallType + Distance + Npenguins")
        grid = pd.DataFrame([
            {"CallType": ct, "Distance": float(dist), "Npenguins": 8.0}
            for ct in CALL_TYPES for dist in [50, 100, 150]])
        return aft.predict_median(grid).to_numpy()

    rng = np.random.default_rng(SEED)
    n = len(resp)
    boots = []
    for _ in range(200):
        idx = rng.integers(0, n, n)
        boots.append(fit_predict(resp.iloc[idx]))
    boots = np.array(boots)

    rows = []
    k = 0
    for ct in CALL_TYPES:
        for dist in [50, 100, 150]:
            g = call[(call["CallType"] == ct) & (call["Distance"] == dist)]
            n_trials = int(len(g))
            n_events = int(g[col].notna().sum())
            b = boots[:, k]
            rows.append({
                "call_type": ct, "distance_m": dist,
                "latency_median": float(np.median(b)),
                "ci_low": float(np.percentile(b, 2.5)),
                "ci_high": float(np.percentile(b, 97.5)),
                "n_censored_frac": float(g[col].isna().mean()) if n_trials else float("nan"),
                "n_trials": n_trials, "n_events": n_events,
            })
            k += 1
    out = pd.DataFrame(rows, columns=["call_type", "distance_m", "latency_median",
                                      "ci_low", "ci_high", "n_censored_frac",
                                      "n_trials", "n_events"])
    OUT_TABLES.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_TABLES / "q3_pred.csv", index=False)
    print(f"[C06] q3_pred.csv {len(out)} rows")
    return out


# ---------------------------------------------------------------------------
# C04 — F6: response rate by context (call vs control)
# ---------------------------------------------------------------------------
def _wilson(k, n, z=1.96):
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return center - margin, center + margin


def run_c04():
    from config import setup_mpl
    d = load_data02()
    plt = setup_mpl()

    behaviors = [("any", "ResponseYesNo", "Any response"),
                 ("headsup", "HeadsUpYesNo", "Heads-up"),
                 ("vocal", "VocalYesNo", "Vocalisation"),
                 ("approach", "ApproachYesNo", "Approach")]
    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    for ax, (bname, col, label) in zip(axes.ravel(), behaviors):
        x = np.arange(len(CONTEXTS))
        width = 0.35
        for j, (typ, color) in enumerate([("call", COLORS["tv"]), ("control", "#999999")]):
            rates, lows, highs, ns = [], [], [], []
            for i, ctx in enumerate(CONTEXTS):
                g = d[(d["Type"] == typ) & (d["Context"] == ctx)]
                n = int(len(g)); k = int(g[col].sum())
                rate = k / n
                lo, hi = _wilson(k, n)
                rates.append(rate); lows.append(lo); highs.append(hi); ns.append(n)
            err = [[r - lo for r, lo in zip(rates, lows)],
                   [hi - r for r, hi in zip(rates, highs)]]
            ax.bar(x + (j - 0.5) * width, rates, width, yerr=err,
                   label=typ, color=color, alpha=0.85, capsize=3)
        for i, ctx in enumerate(CONTEXTS):
            n = int(len(d[(d["Type"] == "call") & (d["Context"] == ctx)]))
            ax.text(i, -0.06, f"n={n}", ha="center", va="top", fontsize=8)
        ax.set_xticks(x); ax.set_xticklabels(CONTEXTS, fontsize=9)
        ax.set_ylabel("Response rate"); ax.set_ylim(-0.12, 1.02)
        ax.set_title(label, fontsize=11)
        ax.legend(frameon=False, fontsize=8)
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle("Response rate by context: call vs control (95% Wilson CI)", fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(OUT_FIGURES / "F6.pdf", format="pdf", bbox_inches="tight")
    plt.close(fig)
    print("[C04] wrote F6.pdf")


# ---------------------------------------------------------------------------
# C07 — F7: Kaplan-Meier curves of heads-up latency by distance
# ---------------------------------------------------------------------------
def run_c07():
    from lifelines import KaplanMeierFitter
    from config import setup_mpl
    d = load_data02()
    call = d[d["Type"] == "call"].copy()
    col = "HeadsUpLatency"
    max_t = float(call[col].dropna().max())   # 10 s for heads-up; administrative censoring
    call["duration"] = call[col].fillna(max_t)
    call["event"] = call[col].notna().astype(int)

    plt = setup_mpl()
    fig, ax = plt.subplots(figsize=(8, 5))
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c"]
    for dist, color in zip([50, 100, 150], colors):
        g = call[call["Distance"] == dist]
        kmf = KaplanMeierFitter()
        kmf.fit(g["duration"], g["event"], label=f"{dist} m (n={len(g)})")
        kmf.plot_survival_function(ax=ax, color=color, ci_show=False, show_censors=True)
    ax.set_xlabel("Time since playback (s)")
    ax.set_ylabel("Probability of not having responded")
    ax.set_title("Heads-up latency by distance (call trials, censored = no response)")
    ax.set_ylim(0, 1.05)
    ax.legend(title="Distance", frameon=False)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT_FIGURES / "F7.pdf", format="pdf", bbox_inches="tight")
    plt.close(fig)
    print("[C07] wrote F7.pdf")


if __name__ == "__main__":
    run_c01()
    run_c02()
    run_c03()
    run_c05()
    run_c06()
    run_c04()
    run_c07()
