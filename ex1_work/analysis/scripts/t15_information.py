"""Task 15: information-theoretic contribution of each feature to call type.

For the six continuous measures and the two structural flags we report
    H(C)            entropy of the class distribution (nats),
    MI(X;C)         mutual information with call type (nats),
    H(C|X)          conditional entropy H(C) - MI,
    NMI             MI / H(C)  (fraction of class entropy explained).

Binning: continuous features are discretised into quartiles with
pandas.qcut (4 bins; duplicate edges dropped when ties require it).  The
structural flags use their 0/1 values.  Everything is computed on the 108
calls for which all eight features are defined; numeric F02 (two-voice only)
and numeric PulseRate (flat structurally absent) are not global features and
are not included here.

Output
    q1_information.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from sklearn.metrics import mutual_info_score

import q1_common as c


def entropy_nats(labels: np.ndarray) -> float:
    _, counts = np.unique(labels, return_counts=True)
    p = counts / counts.sum()
    return float(-np.sum(p * np.log(p)))


def main() -> int:
    df = c.load_data()
    y = c.class_codes(df)
    h_c = entropy_nats(y)

    rows = []
    for feat in c.CONTINUOUS + c.FLAGS:
        if feat in c.FLAGS:
            x = df[feat].to_numpy(dtype=int)
            binning = "0/1 flag"
        else:
            x = pd.qcut(df[feat], 4, labels=False, duplicates="drop")
            x = np.asarray(x, dtype=int)
            binning = "quartiles (qcut, 4 bins, duplicate edges dropped)"
        mi = float(mutual_info_score(y, x))
        rows.append({
            "feature": feat,
            "feature_group": c.FEATURE_GROUP[feat],
            "n": len(df),
            "n_bins": int(len(np.unique(x))),
            "binning": binning,
            "H_C_nats": round(h_c, 6),
            "MI_nats": round(mi, 6),
            "H_C_given_X_nats": round(h_c - mi, 6),
            "NMI": round(mi / h_c, 6),
            "note": "",
        })

    out = pd.DataFrame(rows).sort_values("MI_nats", ascending=False)
    c.write_csv(out, "q1_information.csv")
    print(f"H(C) = {h_c:.6f} nats over {len(df)} calls")
    print(out[["feature", "n_bins", "MI_nats", "H_C_given_X_nats",
               "NMI"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
