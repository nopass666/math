"""Compare regenerated Q1 tables (isolated copy) with committed data_derived CSVs.

Usage:
  python compare_q1.py REGEN_TABLE_DIR COMMITTED_DIR OUT_MD

Writes a markdown table: rows, cols, key match, per-column max abs numeric diff,
and any missing/extra keys.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SPECS = {
    "q1_descriptive.csv": ["call_type", "measure"],
    "q1_tests.csv": ["measure", "test", "group_a", "group_b"],
    "q1_clf.csv": ["model", "feature_set"],
    "q1_clf_2class.csv": ["model"],
    "q1_key_measures.csv": ["measure"],
    "q1_clf_bench_v2.csv": ["model", "feature_set"],
    "q1_clf_extended.csv": ["model", "feature_set"],
}

# columns that are environment-dependent by construction, reported separately
TIMING_COLS = {"fit_time_s"}


def numify(s):
    if s.dtype == bool:
        return s.astype(float)
    return pd.to_numeric(s.map(lambda x: int(x) if isinstance(x, (bool, np.bool_)) else x),
                         errors="coerce")


def compare(regen_path: Path, com_path: Path, keys: list[str]) -> dict:
    r = pd.read_csv(regen_path, keep_default_na=True)
    c = pd.read_csv(com_path, keep_default_na=True)
    out = {"file": regen_path.name, "regen_rows": len(r), "com_rows": len(c),
           "regen_cols": len(r.columns), "com_cols": len(c.columns),
           "colset_same": list(r.columns) == list(c.columns), "cols": []}

    for k in keys:
        r[k] = r[k].fillna("")
        c[k] = c[k].fillna("")
    r["_key"] = r[keys].astype(str).agg("|".join, axis=1)
    c["_key"] = c[keys].astype(str).agg("|".join, axis=1)
    rs, cs = set(r["_key"]), set(c["_key"])
    out["matched"] = len(rs & cs)
    out["only_regen"] = sorted(rs - cs)
    out["only_committed"] = sorted(cs - rs)

    common_cols = [x for x in r.columns if x in c.columns and x != "_key"]
    out["extra_in_regen"] = sorted(set(r.columns) - set(c.columns) - {"_key"})
    out["extra_in_com"] = sorted(set(c.columns) - set(r.columns) - {"_key"})

    for col in common_cols:
        rn, cn = numify(r[col]), numify(c[col])
        if rn.notna().any() or cn.notna().any():
            both = rn.notna() & cn.notna()
            d = (rn[both] - cn[both]).abs()
            n_diff = int((d > 1e-12).sum())
            out["cols"].append(dict(col=col, kind="num",
                                    n_cmp=int(both.sum()),
                                    maxdiff=float(d.max()) if len(d) else 0.0,
                                    n_diff=n_diff,
                                    timing=col in TIMING_COLS))
        else:
            eq = (r[col].fillna("").astype(str) == c[col].fillna("").astype(str))
            out["cols"].append(dict(col=col, kind="str",
                                    n_cmp=int(len(eq)), n_eq=int(eq.sum()),
                                    n_diff=int((~eq).sum()), timing=False))
    return out


def fmt(x):
    if x == 0:
        return "0"
    return f"{x:.3e}"


def main():
    regen_dir, com_dir, out_md = map(Path, sys.argv[1:4])
    lines = ["# Regenerated vs committed Q1 tables", "",
             f"Regenerated: `{regen_dir}`", f"Committed: `{com_dir}`", ""]
    summary = []
    for fname, keys in SPECS.items():
        rp, cp = regen_dir / fname, com_dir / fname
        if not rp.exists() or not cp.exists():
            summary.append(f"| {fname} | MISSING | {'regen' if not rp.exists() else ''}"
                           f"{'/' if not rp.exists() and not cp.exists() else ''}"
                           f"{'committed' if not cp.exists() else ''} | | | | |")
            continue
        res = compare(rp, cp, keys)
        summary.append(
            f"| {fname} | {res['regen_rows']} / {res['com_rows']} | "
            f"{'yes' if res['colset_same'] else 'NO'} | {res['matched']} | "
            f"{len(res['only_regen'])} / {len(res['only_committed'])} | "
            f"{max([c.get('maxdiff', 0) for c in res['cols'] if c['kind']=='num' and not c['timing']] or [0]):.3e} | "
            f"{sum(c.get('n_diff', 0) for c in res['cols'] if c['kind']=='num' and not c['timing'])} |")
        lines += [f"## {fname}", "",
                  f"- rows: regenerated {res['regen_rows']} / committed {res['com_rows']}",
                  f"- columns identical: {res['colset_same']}"
                  f"{'' if res['colset_same'] else ' (extra regen=' + str(res['extra_in_regen']) + ', extra committed=' + str(res['extra_in_com']) + ')'}",
                  f"- matched keys: {res['matched']}; only regenerated: {res['only_regen'] or 'none'}; only committed: {res['only_committed'] or 'none'}",
                  "",
                  "| column | kind | compared | max abs diff | cells differing |",
                  "|---|---|---|---|---|"]
        for c in res["cols"]:
            if c["kind"] == "num":
                lines.append(f"| {c['col']} | numeric{' (timing)' if c['timing'] else ''} | "
                             f"{c['n_cmp']} | {fmt(c['maxdiff'])} | {c['n_diff']} |")
            else:
                lines.append(f"| {c['col']} | string | {c['n_cmp']} | - | {c['n_diff']} |")
        lines.append("")
    header = ["| file | rows regen/committed | colset same | matched keys | only regen/committed | max abs numeric diff (excl. timing) | numeric cells differing |",
              "|---|---|---|---|---|---|---|"]
    text = "\n".join(lines[:4] + ["## Summary", ""] + header + summary + [""] + lines[4:])
    out_md.write_text(text, encoding="utf-8")
    print(text[:4000])
    print(f"\nwrote {out_md}")


if __name__ == "__main__":
    main()
