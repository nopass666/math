"""Compare regenerated Q2 CSVs against the committed q2_analysis/ outputs.

Generic: matches rows on explicit key columns, reports row/column set changes,
max absolute numeric difference per shared numeric column, and text mismatches.
Writes a markdown table to q2_work/audit/logs/repro_diff_table.md.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(r"C:\Users\admin\Desktop\亚太杯\math")
A = ROOT / "q2 yazeli" / "q2_analysis"
B = ROOT / "q2_work" / "audit" / "code_copy" / "q2_analysis"
OUT = ROOT / "q2_work" / "audit" / "logs"

KEYS = {
    "q2_composite.csv": ["call_type", "rep_id", "distance_m"],
    "q2_composite_weighted.csv": ["call_type", "rep_id", "distance_m"],
    "q2_distance_summary.csv": ["call_type", "distance_m"],
    "q2_long.csv": ["call_type", "corr_family", "rep_id", "distance_m"],
    "q2_model_comparison.csv": ["call_type", "model"],
    "q2_model_global_summary.csv": ["model"],
    "q2_selected_parameters.csv": ["call_type"],
    "q2_distance_table.csv": ["call_type", "threshold"],
    "q2_ranking.csv": ["threshold", "comparison"],
    "q2_all_model_distances.csv": ["call_type", "model", "threshold"],
    "q2_weight_schemes.csv": ["family"],
    "q2_sensitivity_distances.csv": ["scheme", "call_type", "threshold"],
    "q2_sensitivity_parameters.csv": ["scheme", "call_type"],
    "q2_rank_stability.csv": ["scheme", "threshold"],
    "q2_behavior_threshold_distances.csv": ["call_type", "behavior"],
    "q2_model_uncertainty.csv": ["call_type", "threshold"],
    "q2_transition_evidence.csv": ["call_type", "distance_m"],
    "q2_profile_k.csv": ["call_type"],
    "q2_selected_curve.csv": ["call_type", "distance_m"],
    "q2_bootstrap_distances.csv": ["call_type", "rep_id", "threshold"],
}

# columns that are free text / containers and need special handling
JSON_COLS = {"parameters_json"}
TEXT_IGNORE = {"model_label", "status", "order", "first", "model"}


def load(p):
    return pd.read_csv(p)


def canon_keys(df, keys):
    out = []
    for _, r in df.iterrows():
        parts = []
        for k in keys:
            v = r[k]
            if isinstance(v, (float, np.floating)) and float(v).is_integer():
                v = int(v)
            parts.append(str(v))
        out.append("|".join(parts))
    return out


def compare(name, a, b):
    res = {"file": name, "auth_rows": len(a), "rerun_rows": len(b),
           "auth_cols": len(a.columns), "rerun_cols": len(b.columns)}
    res["same_columns"] = list(a.columns) == list(b.columns)
    res["missing_cols"] = [c for c in a.columns if c not in b.columns]
    res["extra_cols"] = [c for c in b.columns if c not in a.columns]

    keys = KEYS.get(name)
    if keys is None or any(k not in a.columns or k not in b.columns for k in keys):
        keys = [c for c in a.columns if a[c].dtype == object and c not in JSON_COLS
                and c not in TEXT_IGNORE]
    res["keys"] = keys

    if keys and all(k in a.columns for k in keys) and all(k in b.columns for k in keys):
        ka, kb = canon_keys(a, keys), canon_keys(b, keys)
        sa, sb = set(ka), set(kb)
        res["missing_rows"] = len(sa - sb)
        res["extra_rows"] = len(sb - sa)
        dup_a = len(ka) - len(sa)
        res["duplicate_keys_auth"] = dup_a
        # align on keys where possible
        aa = a.assign(_k=ka).drop_duplicates("_k").set_index("_k")
        bb = b.assign(_k=kb).drop_duplicates("_k").set_index("_k")
        common = [k for k in aa.index if k in bb.index]
        res["matched_rows"] = len(common)
        aa = aa.loc[common]
        bb = bb.loc[common]
    else:
        res["missing_rows"] = res["extra_rows"] = np.nan
        res["matched_rows"] = min(len(a), len(b))
        aa, bb = a.iloc[: len(a)], b.iloc[: len(b)]

    num_cols = [c for c in aa.columns
                if c in bb.columns and c != "_k"
                and pd.api.types.is_numeric_dtype(aa[c])
                and pd.api.types.is_numeric_dtype(bb[c])]
    per_col = {}
    for c in num_cols:
        x = aa[c].to_numpy(float)
        y = bb[c].to_numpy(float)
        d = np.abs(x - y)
        finite = np.isfinite(d)
        per_col[c] = float(np.max(d[finite])) if finite.any() else 0.0
    res["num_cols"] = per_col
    res["max_num_diff"] = max(per_col.values()) if per_col else 0.0
    res["worst_num_col"] = max(per_col, key=per_col.get) if per_col else ""

    text_cols = [c for c in aa.columns if c in bb.columns and c not in num_cols
                 and c != "_k"]
    tm = {}
    for c in text_cols:
        if c in JSON_COLS:
            mism = 0
            maxd = 0.0
            for x, y in zip(aa[c], bb[c]):
                try:
                    jx, jy = json.loads(x), json.loads(y)
                except Exception:
                    mism += int(str(x) != str(y))
                    continue
                keys_j = set(jx) | set(jy)
                d = 0.0
                for k in keys_j:
                    vx, vy = jx.get(k), jy.get(k)
                    if isinstance(vx, (int, float)) and isinstance(vy, (int, float)):
                        d = max(d, abs(vx - vy))
                    elif str(vx) != str(vy):
                        mism += 1
                maxd = max(maxd, d)
                if d > 1e-12:
                    mism += 1
            tm[c] = {"mismatch_cells": mism, "max_json_num_diff": maxd}
        else:
            tm[c] = {"mismatch_cells": int((aa[c].astype(str) != bb[c].astype(str)).sum())}
    res["text"] = tm
    res["max_json_num_diff"] = max(
        [v["max_json_num_diff"] for v in tm.values() if "max_json_num_diff" in v] or [0.0])
    return res


def verdict(res):
    if res["missing_cols"] or res["extra_cols"]:
        return "DIFFERS (schema)"
    if res.get("missing_rows", 0) or res.get("extra_rows", 0):
        return "DIFFERS (rows)"
    if res["max_num_diff"] == 0.0 and all(v["mismatch_cells"] == 0 for v in res["text"].values()):
        return "exact"
    if res["max_num_diff"] < 1e-6 and all(v["mismatch_cells"] == 0 for v in res["text"].values()):
        return "reproduces (<=1e-6)"
    if res["max_num_diff"] < 1e-3:
        return "reproduces (<=1e-3)"
    return "DIFFERS"


def main():
    files = sorted(p.name for p in A.glob("*.csv"))
    rows = []
    details = []
    for name in files:
        pa, pb = A / name, B / name
        if not pb.exists():
            rows.append({"file": name, "verdict": "NOT REGENERATED",
                         "auth_rows": len(load(pa)) if pa.exists() else 0,
                         "rerun_rows": 0, "max_num_diff": None,
                         "worst_num_col": "", "missing_rows": None,
                         "extra_rows": None, "notes": "missing in rerun dir"})
            continue
        a, b = load(pa), load(pb)
        r = compare(name, a, b)
        r["verdict"] = verdict(r)
        rows.append({"file": name, "verdict": r["verdict"],
                     "auth_rows": r["auth_rows"], "rerun_rows": r["rerun_rows"],
                     "max_num_diff": r["max_num_diff"],
                     "worst_num_col": r["worst_num_col"],
                     "missing_rows": r["missing_rows"],
                     "extra_rows": r["extra_rows"],
                     "same_columns": r["same_columns"],
                     "missing_cols": ",".join(map(str, r["missing_cols"])),
                     "extra_cols": ",".join(map(str, r["extra_cols"])),
                     "max_json_num_diff": r["max_json_num_diff"]})
        details.append(r)

    table = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 60)
    print(table.to_string(index=False))
    print("\n--- per-column numeric max differences (>1e-9) ---")
    for r in details:
        bad = {c: v for c, v in r["num_cols"].items() if v > 1e-9}
        if bad:
            print(r["file"])
            for c, v in sorted(bad.items(), key=lambda kv: -kv[1]):
                print(f"   {c:28s} {v:.6e}")
    print("\n--- text/JSON differences ---")
    for r in details:
        t = {c: v for c, v in r["text"].items()
             if v["mismatch_cells"] or v.get("max_json_num_diff", 0) > 1e-12}
        if t:
            print(r["file"], t)

    # markdown
    md = ["| File | Committed rows | Rerun rows | Missing rows | Extra rows | Max abs numeric diff | Worst column | JSON max diff | Same columns | Verdict |",
          "|---|---:|---:|---:|---:|---:|---|---:|---|---|"]
    for _, r in table.iterrows():
        mnd = "" if pd.isna(r["max_num_diff"]) else f"{r['max_num_diff']:.3e}"
        jnd = f"{r['max_json_num_diff']:.3e}" if pd.notna(r["max_json_num_diff"]) else ""
        md.append(f"| {r['file']} | {r['auth_rows']} | {r['rerun_rows']} | "
                  f"{r['missing_rows']} | {r['extra_rows']} | {mnd} | {r['worst_num_col']} | "
                  f"{jnd} | {r['same_columns']} | {r['verdict']} |")
    (OUT / "repro_diff_table.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    table.to_csv(OUT / "repro_diff_table.csv", index=False)
    with open(OUT / "repro_diff_details.json", "w", encoding="utf-8") as fh:
        json.dump(details, fh, ensure_ascii=False, indent=1, default=str)
    print("\nWrote", OUT / "repro_diff_table.md")


if __name__ == "__main__":
    main()
