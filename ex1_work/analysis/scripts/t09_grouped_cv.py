"""Task 9: pseudo-replication sensitivity -- leave-one-recording-date-out CV.

The data contain only 16 recording dates; 25/108 calls (23.1%) come from one
date.  A leave-one-date-out (LOGO) CV asks whether the 94.4% LOOCV accuracy
survives when whole sessions, rather than single calls, are held out.

Outputs
    q1_grouped_cv.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import q1_common as c


def metrics(y_true, y_pred):
    correct = y_true == y_pred
    rec = {}
    for t in c.CLASSES:
        mask = y_true == t
        rec[t] = float(np.mean(y_pred[mask] == t)) if mask.any() else np.nan
    valid = [v for v in rec.values() if not np.isnan(v)]
    return {
        "n_calls": len(y_true),
        "n_correct": int(correct.sum()),
        "accuracy": float(correct.mean()) if len(y_true) else np.nan,
        "balanced_accuracy": float(np.mean(valid)) if valid else np.nan,
        "recall_flat": rec["flat"], "recall_mod": rec["mod"],
        "recall_tv": rec["tv"],
    }


def main() -> int:
    df = c.load_data()
    y = df["CallType"].to_numpy()
    X = c.feature_sets(df)["S2"]
    dates = df["Date"].dt.strftime("%Y-%m-%d").to_numpy()
    uniq = sorted(pd.unique(dates))

    rows = []
    logo_pred = np.empty(len(y), dtype=object)
    for d in uniq:
        te = dates == d
        tr = ~te
        est = Pipeline([("scaler", StandardScaler()),
                        ("clf", LogisticRegression(max_iter=5000,
                                                   random_state=c.SEED))])
        est.fit(X[tr], y[tr])
        logo_pred[te] = est.predict(X[te])
        m = metrics(y[te], logo_pred[te])
        comp = {t: int(((df["CallType"] == t) & te).sum()) for t in c.CLASSES}
        m.update({"scheme": "leave_one_date_out", "held_out": d,
                  "n_dates": "",
                  "note": (f"composition flat/mod/tv = {comp['flat']}/"
                           f"{comp['mod']}/{comp['tv']}; "
                           f"{100 * te.mean():.1f}% of calls")})
        rows.append(m)

    # pooled LOGO
    m = metrics(y, logo_pred)
    m.update({"scheme": "pooled_leave_one_date_out", "held_out": "ALL",
              "n_dates": len(uniq),
              "note": f"{len(uniq)} recording dates; largest date has "
                      f"{max(pd.Series(dates).value_counts() / len(y)) * 100:.1f}% "
                      f"of calls"})
    rows.append(m)

    # pooled LOOCV for comparison
    loo_pred = c.sklearn_loocv(X, y, model="logreg")
    m = metrics(y, loo_pred)
    m.update({"scheme": "pooled_loocv", "held_out": "ALL", "n_dates": len(uniq),
              "note": "108-fold LOOCV, same model and features"})
    rows.append(m)

    # effect of grouping
    logo_acc = float(np.mean(y == logo_pred))
    loo_acc = float(np.mean(y == loo_pred))
    m = metrics(y, logo_pred)
    m.update({"scheme": "comparison", "held_out": "ALL", "n_dates": len(uniq),
              "n_calls": len(y), "n_correct": int(np.sum(y == logo_pred)),
              "accuracy": logo_acc - loo_acc,
              "balanced_accuracy": "",
              "recall_flat": "", "recall_mod": "", "recall_tv": "",
              "note": "accuracy difference (LOGO - LOOCV) in proportion units"})
    rows.append(m)

    # date inventory rows (calls per date and type composition)
    for d in uniq:
        te = dates == d
        comp = {t: int(((df["CallType"] == t) & te).sum()) for t in c.CLASSES}
        rows.append({"scheme": "date_inventory", "held_out": d,
                     "n_dates": "", "n_calls": int(te.sum()),
                     "n_correct": "", "accuracy": "",
                     "balanced_accuracy": "", "recall_flat": "",
                     "recall_mod": "", "recall_tv": "",
                     "note": f"flat/mod/tv = {comp['flat']}/{comp['mod']}/"
                             f"{comp['tv']}"})

    # location inventory: Date is the session proxy, Location is a second one
    for loc in sorted(pd.unique(df["Location"])):
        mask = (df["Location"] == loc).to_numpy()
        comp = {t: int(((df["CallType"] == t) & mask).sum()) for t in c.CLASSES}
        rows.append({"scheme": "location_inventory", "held_out": loc,
                     "n_dates": "", "n_calls": int(mask.sum()),
                     "n_correct": "", "accuracy": "",
                     "balanced_accuracy": "", "recall_flat": "",
                     "recall_mod": "", "recall_tv": "",
                     "note": f"flat/mod/tv = {comp['flat']}/{comp['mod']}/"
                             f"{comp['tv']}"})

    out = pd.DataFrame(rows, columns=[
        "scheme", "held_out", "n_dates", "n_calls", "n_correct", "accuracy",
        "balanced_accuracy", "recall_flat", "recall_mod", "recall_tv", "note"])
    c.write_csv(out, "q1_grouped_cv.csv")

    print(f"dates: {len(uniq)}, calls/date range {min(pd.Series(dates).value_counts())}-"
          f"{max(pd.Series(dates).value_counts())}")
    print(f"LOGO accuracy = {logo_acc:.6f} ({int(np.sum(y == logo_pred))}/108); "
          f"LOOCV = {loo_acc:.6f} ({int(np.sum(y == loo_pred))}/108); "
          f"difference = {logo_acc - loo_acc:+.6f}")
    for t in c.CLASSES:
        m1 = metrics(y, logo_pred)[f"recall_{t}"]
        m2 = metrics(y, loo_pred)[f"recall_{t}"]
        print(f"  {t}: LOGO recall {m1:.4f} vs LOOCV {m2:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
