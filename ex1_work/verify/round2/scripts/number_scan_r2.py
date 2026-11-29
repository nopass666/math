"""Scan EX1_REPORT.md body for numeric tokens not present in Appendix A or any CSV.

Not a pass/fail gate by itself: the output is a review list.  Numbers that are
derived arithmetic (e.g. +41.7 pp), literature values, or design constants are
classified by the verifier.

Run: C:/ProgramData/Anaconda3/python.exe -I ex1_work/verify/scripts/number_scan.py
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

REPO = Path(r"c:\Users\admin\Desktop\亚太杯\math")
REPORT = REPO / "ex1_work/q1_final/EX1_REPORT.md"
OUT = REPO / "ex1_work/verify/round2/number_scan.txt"

text = REPORT.read_text(encoding="utf-8")
lines = text.splitlines()
# body = after abstract up to references; appendix starts at "## 附录 A"
body_start = next(i for i, l in enumerate(lines) if l.startswith("## 1 "))
body_end = next(i for i, l in enumerate(lines) if l.startswith("## 参考文献"))
app_start = next(i for i, l in enumerate(lines) if l.startswith("## 附录 A"))
refs_start = body_end
refs_end = app_start
body = "\n".join(lines[body_start:refs_start])
appendix = "\n".join(lines[app_start:])

# corpus of CSV values
corpus = []
for p in list((REPO / "ex1_work").rglob("*.csv")):
    try:
        df = pd.read_csv(p)
    except Exception:
        continue
    corpus.append(" ".join(str(x) for x in df.columns))
    corpus.append(" ".join(str(x) for x in df.values.ravel()))
corpus_text = " ".join(corpus)

num_re = re.compile(r"(?<![\w.])[-+]?\d+(?:,\d{3})*(?:\.\d+)?(?:[eE][-+]?\d+)?%?")


def norm(tok: str) -> list[str]:
    t = tok.replace(",", "")
    out = [t]
    if t.endswith("%"):
        t2 = t[:-1]
        try:
            v = float(t2)
            out += [t2, f"{v/100:.6g}", f"{v:.6g}"]
        except ValueError:
            pass
    else:
        try:
            v = float(t)
            out += [f"{v:.6g}", f"{v:g}", f"{v:.4f}", f"{v:.3f}",
                    f"{v:.2f}", f"{v:.1f}", f"{v*100:.4f}", f"{v*100:.2f}"]
        except ValueError:
            pass
    return out


seen = {}
for m in num_re.finditer(body):
    tok = m.group(0)
    s = m.start()
    line_no = body.count("\n", 0, s) + body_start + 1
    seen.setdefault(tok, []).append(line_no)

appendix_nums = set(num_re.findall(appendix))
leftover = []
for tok, ln in sorted(seen.items()):
    variants = norm(tok)
    in_app = any(v in appendix for v in variants) or tok in appendix_nums
    in_csv = any(v in corpus_text for v in variants)
    if not (in_app or in_csv):
        leftover.append((tok, sorted(set(ln)), "in_appendix" if in_app else ("in_csv" if in_csv else "NEITHER")))

with OUT.open("w", encoding="utf-8") as f:
    f.write(f"body lines {body_start+1}-{refs_start}; appendix lines {app_start+1}-{len(lines)}\n")
    f.write(f"{len(seen)} unique numeric tokens in body; {len(leftover)} not found in appendix/CSV\n\n")
    for tok, ln, why in leftover:
        f.write(f"{tok!r:>16}  lines {ln}  {why}\n")
print(f"[write] {OUT}")
print(f"{len(seen)} unique tokens, {len(leftover)} leftovers")
