import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
ORIG = REPO / "q2_work" / "model_v2"
RERUN = REPO / "q2_work" / "verify" / "rerun" / "q2_work" / "model_v2"
OUT = REPO / "q2_work" / "verify" / "q2v"

rows = []
for orig in sorted(ORIG.iterdir()):
    if not orig.is_file():
        continue
    name = orig.name
    rer = RERUN / name
    if not rer.exists():
        rows.append({"file": name, "status": "MISSING_IN_RERUN"})
        continue
    if orig.suffix == ".csv":
        a = pd.read_csv(orig)
        b = pd.read_csv(rer)
        same_cols = list(a.columns) == list(b.columns)
        same_shape = a.shape == b.shape
        if same_cols and same_shape:
            num = a.select_dtypes(include=[np.number]).columns
            maxd = 0.0
            for c in a.columns:
                if c in num:
                    x = a[c].to_numpy(float); y = b[c].to_numpy(float)
                    both = np.isfinite(x) & np.isfinite(y)
                    if both.any():
                        maxd = max(maxd, float(np.max(np.abs(x[both] - y[both]))))
            strdiff = 0
            for c in a.columns:
                if c not in num:
                    strdiff += int((a[c].astype(str) != b[c].astype(str)).sum())
            rows.append({"file": name, "status": "csv", "same_cols": same_cols,
                         "shape_orig": str(a.shape), "shape_rerun": str(b.shape),
                         "max_abs_numeric_diff": maxd, "string_cell_diffs": strdiff})
        else:
            rows.append({"file": name, "status": "csv", "same_cols": same_cols,
                         "shape_orig": str(a.shape), "shape_rerun": str(b.shape)})
    elif orig.suffix in (".md", ".py"):
        same = orig.read_bytes() == rer.read_bytes()
        rows.append({"file": name, "status": "text", "byte_identical": bool(same),
                     "size_orig": orig.stat().st_size, "size_rerun": rer.stat().st_size})
    else:
        h1 = hashlib.sha256(orig.read_bytes()).hexdigest()
        h2 = hashlib.sha256(rer.read_bytes()).hexdigest()
        rows.append({"file": name, "status": "other", "byte_identical": bool(h1 == h2),
                     "size_orig": orig.stat().st_size, "size_rerun": rer.stat().st_size})

df = pd.DataFrame(rows)
df.to_csv(OUT / "rerun_compare.csv", index=False)
print(df.to_string(index=False))

# Notes diff if any
a = (ORIG / "q2_model_notes_v2.md").read_text(encoding="utf-8").splitlines()
b = (RERUN / "q2_model_notes_v2.md").read_text(encoding="utf-8").splitlines()
diff = [(i + 1, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]
print("\nnotes lines:", len(a), len(b), "differing lines:", len(diff))
for d in diff[:20]:
    print(d)

# claim checks side by side
ca = pd.read_csv(ORIG / "q2_claim_checks.csv")
cb = pd.read_csv(RERUN / "q2_claim_checks.csv")
print("\nclaim checks orig:\n", ca.to_string(index=False))
print("\nclaim checks rerun:\n", cb.to_string(index=False))

# upstream model count check
print("\nmodel count orig:\n", pd.read_csv(ORIG / "q2_upstream_model_count_check.csv").to_string(index=False))
print("\nmodel count rerun:\n", pd.read_csv(RERUN / "q2_upstream_model_count_check.csv").to_string(index=False))
