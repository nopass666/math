"""Task 7 (R3/A3): the two-question decision key.

    if has_F02  -> two-voice
    elif has_pulse -> modulated
    else -> flat

Reports the 3x3 confusion matrix, overall accuracy, per-class
recall/precision/F1 with bootstrap CIs, and head-to-head comparison with the
best ML model (LOOCV logistic regression on S2) and the majority baseline.

Outputs
    q1_rule.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import q1_common as c


def main() -> int:
    df = c.load_data()
    y = df["CallType"].to_numpy()
    rule = np.where(df["has_F02"].to_numpy() == 1, "tv",
                    np.where(df["has_pulse"].to_numpy() == 1, "mod", "flat"))
    rule_correct = rule == y

    X2 = c.feature_sets(df)["S2"]
    logreg_pred, logreg_proba = c.sklearn_loocv(X2, y, model="logreg",
                                                return_proba=True)
    gnb = Pipeline([("clf", GaussianNB())])
    from sklearn.model_selection import LeaveOneOut
    gnb_pred = np.empty(len(y), dtype=object)
    for tr, te in LeaveOneOut().split(X2):
        gnb.fit(X2[tr], y[tr])
        gnb_pred[te[0]] = gnb.predict(X2[te])[0]

    rows = []

    def add(section, item, predicted="", true_class="", value="",
            ci_low="", ci_high="", note=""):
        rows.append({"section": section, "item": item, "predicted": predicted,
                     "true_class": true_class, "value": value,
                     "ci_low": ci_low, "ci_high": ci_high, "note": note})

    add("definition", "rule",
        note="if has_F02 -> tv; elif has_pulse -> mod; else flat")

    # confusion matrix
    for p in c.CLASSES:
        for t in c.CLASSES:
            add("confusion", "count", predicted=p, true_class=t,
                value=int(np.sum((rule == p) & (y == t))))

    acc = float(rule_correct.mean())
    lo, hi = c.bootstrap_ci(rule_correct.astype(float))
    add("metric", "accuracy", value=acc, ci_low=lo, ci_high=hi,
        note=f"{int(rule_correct.sum())}/{len(y)} calls")
    bal = float(np.mean([np.mean(rule_correct[y == t]) for t in c.CLASSES]))
    add("metric", "balanced_accuracy", value=bal,
        note="mean of the three per-class recalls")

    for t in c.CLASSES:
        tp = int(np.sum((rule == t) & (y == t)))
        fn = int(np.sum((rule != t) & (y == t)))
        fp = int(np.sum((rule == t) & (y != t)))
        rec = tp / (tp + fn)
        prec = tp / (tp + fp) if tp + fp else float("nan")
        f1 = 2 * prec * rec / (prec + rec) if tp + fp else 0.0
        correct_t = (rule[y == t] == t).astype(float)
        rlo, rhi = c.bootstrap_recall_ci(correct_t)
        add("class_metric", "recall", predicted=t, true_class=t, value=rec,
            ci_low=rlo, ci_high=rhi, note=f"{tp}/{tp + fn}")
        add("class_metric", "precision", predicted=t, true_class=t, value=prec,
            note=f"{tp}/{tp + fp}")
        add("class_metric", "f1", predicted=t, true_class=t, value=f1,
            note="harmonic mean of recall and precision")

    # comparisons
    logreg_correct = logreg_pred == y
    add("comparison", "rule_vs_logreg_S2_agreement",
        value=float(np.mean(rule == logreg_pred)),
        note="fraction of calls with identical predicted class")
    add("comparison", "logreg_S2_LOOCV_accuracy",
        value=float(logreg_correct.mean()),
        note=f"{int(logreg_correct.sum())}/108; scikit-learn multinomial "
             f"logit, in-fold scaler")
    add("comparison", "gnb_S2_LOOCV_accuracy",
        value=float(np.mean(gnb_pred == y)),
        note=f"{int(np.sum(gnb_pred == y))}/108; GaussianNB")
    add("comparison", "majority_baseline",
        value=44 / 108, note="always predict flat (44/108)")
    add("comparison", "rule_minus_majority_pp",
        value=100.0 * (acc - 44 / 108), note="percentage points")
    add("comparison", "rule_minus_logreg_pp",
        value=100.0 * (acc - float(logreg_correct.mean())),
        note="percentage points")
    add("comparison", "rule_minus_et_S1_pp",
        value=100.0 * (acc - 57 / 108),
        note="best S1 model (ExtraTrees, 57/108) from q1_clf_bench_v2.csv")

    # the six errors, with the logistic-regression posterior
    err_idx = np.where(~rule_correct)[0]
    for i in err_idx:
        add("error", f"call_{int(df.loc[i, 'call_index'])}",
            predicted=rule[i], true_class=y[i],
            value=int(df.loc[i, "call_index"]),
            note=f"Date {df.loc[i, 'Date'].date()}; has_F02=0, has_pulse=0; "
                 f"logreg P(flat)={logreg_proba[i, 0]:.3f}, "
                 f"P(mod)={logreg_proba[i, 1]:.3f}, "
                 f"P(tv)={logreg_proba[i, 2]:.3f}")

    out = pd.DataFrame(rows)
    c.write_csv(out, "q1_rule.csv")

    print(pd.crosstab(pd.Series(rule, name="predicted"),
                      pd.Series(y, name="true")))
    print(f"rule accuracy = {acc:.6f} ({int(rule_correct.sum())}/{len(y)}); "
          f"balanced = {bal:.6f}")
    print(f"rule vs logreg agreement = {np.mean(rule == logreg_pred):.6f}; "
          f"logreg acc = {logreg_correct.mean():.6f}; "
          f"gnb acc = {np.mean(gnb_pred == y):.6f}")
    for t in c.CLASSES:
        sub = out[(out["section"] == "class_metric") & (out["true_class"] == t)]
        print(t, {r["item"]: round(float(r["value"]), 6) for _, r in sub.iterrows()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
