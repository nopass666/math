"""Task 14: date-cluster bootstrap CI for the two-question decision key.

The call-level bootstrap in q1_rule.csv treats the 108 calls as independent.
Because the calls come from 16 recording dates, we add a cluster bootstrap:
resample the 16 dates with replacement, pool every call from the sampled
dates (duplicating dates that are drawn more than once), and recompute the
rule accuracy.  The percentile interval is reported alongside the point
estimate.

Output
    q1_rule_cluster_ci.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd

import q1_common as c

N_BOOT = 10000
SEED = 20261129


def rule_predict(df: pd.DataFrame) -> np.ndarray:
    return np.where(df["has_F02"] == 1, "tv",
                    np.where(df["has_pulse"] == 1, "mod", "flat"))


def main() -> int:
    df = c.load_data()
    pred = rule_predict(df)
    correct = (pred == df["CallType"].to_numpy()).astype(float)
    acc = float(correct.mean())

    dates = df["Date"].to_numpy()
    unique_dates = np.unique(dates)
    by_date = {d: correct[dates == d] for d in unique_dates}
    rng = np.random.default_rng(SEED)
    boot = np.empty(N_BOOT)
    for b in range(N_BOOT):
        draw = rng.choice(unique_dates, size=len(unique_dates), replace=True)
        pooled = np.concatenate([by_date[d] for d in draw])
        boot[b] = pooled.mean()
    lo, hi = np.quantile(boot, [0.025, 0.975])

    # call-level reference interval is read from q1_rule.csv, never re-typed
    rule_csv = pd.read_csv(c.ANALYSIS_DIR / "q1_rule.csv")
    acc_row = rule_csv[(rule_csv["section"] == "metric")
                       & (rule_csv["item"] == "accuracy")].iloc[0]
    call_lo = float(acc_row["ci_low"])
    call_hi = float(acc_row["ci_high"])

    rows = [
        {
            "scheme": "point_estimate",
            "accuracy": round(acc, 6),
            "ci_low": "",
            "ci_high": "",
            "n_boot": "",
            "n_dates": len(unique_dates),
            "n_calls": len(df),
            "seed": SEED,
            "note": "rule: has_F02 -> tv, else has_pulse -> mod, else flat",
        },
        {
            "scheme": "date_cluster_bootstrap",
            "accuracy": round(acc, 6),
            "ci_low": round(float(lo), 6),
            "ci_high": round(float(hi), 6),
            "n_boot": N_BOOT,
            "n_dates": len(unique_dates),
            "n_calls": len(df),
            "seed": SEED,
            "note": ("percentile CI; dates resampled with replacement, all "
                     "calls of a sampled date pooled and duplicated"),
        },
        {
            "scheme": "call_level_bootstrap_reference",
            "accuracy": round(acc, 6),
            "ci_low": round(call_lo, 6),
            "ci_high": round(call_hi, 6),
            "n_boot": 2000,
            "n_dates": len(unique_dates),
            "n_calls": len(df),
            "seed": 0,
            "note": "from q1_rule.csv; treats calls as independent",
        },
    ]
    out = pd.DataFrame(rows)
    c.write_csv(out, "q1_rule_cluster_ci.csv")
    print(f"accuracy = {acc:.6f} ({int(round(acc*len(df)))}/{len(df)})")
    print(f"date-cluster 95% CI = [{lo:.6f}, {hi:.6f}]  "
          f"({N_BOOT} draws over {len(unique_dates)} dates)")
    print(f"bootstrap mean = {boot.mean():.6f}, sd = {boot.std(ddof=1):.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
