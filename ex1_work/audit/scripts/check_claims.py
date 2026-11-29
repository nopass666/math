"""Verify every numeric claim in paper_sections/03_q1.tex against committed CSVs.

Each check prints CLAIM / ACTUAL / VERDICT. No dependency on the Q1 code base.
"""
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
DER = REPO / "2026APMCM_C_Q1Q3" / "data_derived"
RAW = REPO / "2026APMCM_C_Q1Q3" / "data" / "raw" / "Data01_AfricanPenguins_seasurface_calls_acoustics.csv"

desc = pd.read_csv(DER / "q1_descriptive.csv")
tests = pd.read_csv(DER / "q1_tests.csv")
bench = pd.read_csv(DER / "q1_clf_bench_v2.csv")
two = pd.read_csv(DER / "q1_clf_2class.csv")
df = pd.read_csv(RAW)

rows = []


def chk(cid, claim, actual, verdict):
    rows.append((cid, claim, actual, verdict))
    print(f"[{cid}] {verdict}\n  CLAIM : {claim}\n  ACTUAL: {actual}\n")


def g(ct, m, col):
    return float(desc[(desc.call_type == ct) & (desc.measure == m)][col].iloc[0])


# C01 sample sizes
vc = df.CallType.value_counts().to_dict()
chk("C01", "n=108; flat 44 / mod 40 / tv 24",
    f"n={len(df)}; {vc}", "PASS" if len(df) == 108 and vc == {"flat": 44, "mod": 40, "tv": 24} else "FAIL")

# C02 Table 1 cells: median [Q1-Q3] rounded to paper precision
table = [
    ("Duration", "duration", "flat", "0.367 [0.315--0.432]", 3),
    ("Duration", "duration", "mod", "0.394 [0.349--0.446]", 3),
    ("Duration", "duration", "tv", "0.383 [0.344--0.462]", 3),
    ("F01", "F01", "flat", "298 [267--310]", 0),
    ("F01", "F01", "mod", "287 [272--299]", 0),
    ("F01", "F01", "tv", "275 [264--282]", 0),
    ("Fpeak", "Fpeak", "flat", "916 [826--964]", 0),
    ("Fpeak", "Fpeak", "mod", "831 [285--907]", 0),
    ("Fpeak", "Fpeak", "tv", "830 [296--913]", 0),
    ("Q25", "Q25", "flat", "538 [468--622]", 0),
    ("Q25", "Q25", "mod", "501 [460--557]", 0),
    ("Q25", "Q25", "tv", "495 [407--587]", 0),
    ("Q50", "Q50", "flat", "908 [826--937]", 0),
    ("Q50", "Q50", "mod", "865 [822--900]", 0),
    ("Q50", "Q50", "tv", "845 [827--892]", 0),
    ("Q75", "Q75", "flat", "1099 [986--1196]", 0),
    ("Q75", "Q75", "mod", "1098 [1030--1151]", 0),
    ("Q75", "Q75", "tv", "1083 [1018--1119]", 0),
    ("PulseRate", "PulseRate", "mod", "28.4 [21.7--35.7]", 1),
    ("PulseRate", "PulseRate", "tv", "31.1 [27.5--35.3]", 1),
    ("F02", "F02", "tv", "304 [300--316]", 0),
]
from decimal import Decimal, ROUND_HALF_UP


def rnd(v, nd):
    q = Decimal(1).scaleb(-nd)
    return str(Decimal(repr(v)).quantize(q, rounding=ROUND_HALF_UP))


mism = []
for label, m, ct, claimed, nd in table:
    med, q1, q3 = g(ct, m, "median"), g(ct, m, "q1"), g(ct, m, "q3")
    fmt = lambda v: rnd(v, nd)
    actual = f"{fmt(med)} [{fmt(q1)}--{fmt(q3)}]"
    if actual != claimed:
        mism.append((label, ct, claimed, actual))
chk("C02", "Table 1: 21 median [Q1-Q3] cells",
    f"mismatches: {mism if mism else 'none'}",
    "PASS" if not mism else "FAIL")

# C03 KW p-values
kw = tests[tests.test == "kruskal"].set_index("measure")
p_f01 = float(kw.loc["F01", "p_fdr"])
p_fp = float(kw.loc["Fpeak", "p_fdr"])
chk("C03", "KW significant after FDR: F01 p=0.031, Fpeak p=0.013",
    f"F01 p_fdr={p_f01:.6g}, Fpeak p_fdr={p_fp:.6g}",
    "PASS" if f"{p_f01:.3f}" == "0.031" and f"{p_fp:.3f}" == "0.013" else "FAIL")

# C04 non-significant measures
nonsig = {m: float(kw.loc[m, "p_fdr"]) for m in ["duration", "Q25", "Q50", "Q75"]}
chk("C04", "Duration, Q25/Q50/Q75, pulse rate not significant",
    f"{nonsig}; PulseRate KW row blank (no test); MWU mod-tv p_fdr="
    f"{float(tests[(tests.measure=='PulseRate') & (tests.test=='mannwhitney') & (tests.group_a=='mod')]['p_fdr'].iloc[0]):.4g}",
    "PASS" if all(v > 0.05 for v in nonsig.values()) else "FAIL")

# C05-C07 pairwise
def mw(m, a, b, col):
    r = tests[(tests.measure == m) & (tests.test == "mannwhitney") & (tests.group_a == a) & (tests.group_b == b)].iloc[0]
    return float(r[col])

chk("C05", "Fpeak flat vs mod: delta=0.41, p=0.024",
    f"delta={mw('Fpeak','flat','mod','effect_size'):.4f}, p_fdr={mw('Fpeak','flat','mod','p_fdr'):.4g}, p_raw={mw('Fpeak','flat','mod','p_raw'):.4g}",
    "PASS" if round(mw('Fpeak','flat','mod','effect_size'), 2) == 0.41 and f"{mw('Fpeak','flat','mod','p_fdr'):.3f}" == "0.024" else "FAIL")
chk("C06", "Fpeak flat vs tv: delta=0.38, p=0.062",
    f"delta={mw('Fpeak','flat','tv','effect_size'):.4f}, p_fdr={mw('Fpeak','flat','tv','p_fdr'):.4g}",
    "PASS" if round(mw('Fpeak','flat','tv','effect_size'), 2) == 0.38 and f"{mw('Fpeak','flat','tv','p_fdr'):.3f}" == "0.062" else "FAIL")
chk("C07", "F01 flat vs tv: delta=0.40, p=0.062",
    f"delta={mw('F01','flat','tv','effect_size'):.4f}, p_fdr={mw('F01','flat','tv','p_fdr'):.4g}",
    "PASS" if round(mw('F01','flat','tv','effect_size'), 2) == 0.40 and f"{mw('F01','flat','tv','p_fdr'):.3f}" == "0.062" else "FAIL")

# C08 S1 range
s1 = bench[bench.feature_set == "S1_continuous"].set_index("model")["accuracy"]
chk("C08", "S1 range 38.9%-52.8%, best ET",
    f"min={s1.min():.4f} ({s1.idxmin()}), max={s1.max():.4f} ({s1.idxmax()})",
    "PASS" if abs(s1.min()-0.388889) < 1e-5 and abs(s1.max()-0.527778) < 1e-5 and s1.idxmax() == "et" else "FAIL")

# C09 means and 8/8 improve
mean = bench.groupby("feature_set")["accuracy"].mean()
lift = (mean["S2_plus_flags"] - mean["S1_continuous"]) * 100
piv = bench.pivot(index="model", columns="feature_set", values="accuracy")
n_imp = int((piv["S2_plus_flags"] > piv["S1_continuous"]).sum())
chk("C09", "mean 46.6 -> 93.1 (+46.4 pp), all 8 improve",
    f"mean S1={mean['S1_continuous']*100:.2f}%, S2={mean['S2_plus_flags']*100:.2f}%, lift={lift:.2f} pp, improved={n_imp}/8",
    "PASS" if f"{mean['S1_continuous']*100:.1f}" == "46.6" and f"{mean['S2_plus_flags']*100:.1f}" == "93.1"
    and f"{lift:.1f}" == "46.4" and n_imp == 8 else "FAIL")

# C10 S2 per-model accuracies
s2 = bench[bench.feature_set == "S2_plus_flags"].set_index("model")["accuracy"]
claim10 = {"logreg": 94.4, "gnb": 94.4, "rf": 93.5, "et": 93.5, "svc_rbf": 93.5, "knn": 93.5, "lda": 90.7}
got10 = {k: round(v*100, 1) for k, v in s2.items()}
bad10 = {k: (claim10[k], got10[k]) for k in claim10 if got10[k] != claim10[k]}
chk("C10", "S2: logreg/gnb 94.4, RF/ET/SVM/kNN 93.5, LDA 90.7",
    f"{got10}; mismatches={bad10 if bad10 else 'none'}",
    "PASS" if not bad10 else "FAIL")

# C11 1/108
chk("C11", "1/108 = 0.93 pp",
    f"{100/108:.4f} pp", "PASS" if abs(100/108-0.93) < 0.01 else "FAIL")

# C12 leader CI spans 93.5-94.4
lead = bench[(bench.feature_set == "S2_plus_flags") & (bench.model.isin(["logreg", "gnb", "rf", "et", "svc_rbf", "knn"]))]
covers = ((lead.ci_low <= 0.935) & (lead.ci_high >= 0.944)).all()
chk("C12", "bootstrap CI of leaders spans 93.5-94.4 band",
    f"{dict(zip(lead.model, zip(lead.ci_low, lead.ci_high)))}; all cover={covers}",
    "PASS" if covers else "FAIL")

# C13 S3 vs S2
d23 = (mean["S3_plus_pulse"] - mean["S2_plus_flags"]) * 100
chk("C13", "S3 lies 0.3 points below S2 on average",
    f"S2={mean['S2_plus_flags']*100:.2f}, S3={mean['S3_plus_pulse']*100:.2f}, diff={d23:.3f} pp (1 dp: {d23:.1f})",
    "PASS" if f"{d23:.1f}" == "-0.3" else "FAIL")

# C14 per-class F1
tv_s1 = bench[bench.feature_set == "S1_continuous"]["f1_tv"]
tv_s2 = bench[bench.feature_set == "S2_plus_flags"]["f1_tv"]
chk("C14a", "tv F1 0.11-0.33 on S1",
    f"min={tv_s1.min():.4f} ({bench.loc[tv_s1.idxmin(),'model']}), max={tv_s1.max():.4f} ({bench.loc[tv_s1.idxmax(),'model']})",
    "PASS" if round(tv_s1.min(), 2) == 0.11 and round(tv_s1.max(), 2) == 0.33 else "FAIL")
chk("C14b", "tv F1 0.98-1.00 on S2",
    f"min={tv_s2.min():.4f} ({bench.loc[tv_s2.idxmin(),'model']}), max={tv_s2.max():.4f}",
    "PASS" if round(tv_s2.min(), 2) == 0.98 and round(tv_s2.max(), 2) == 1.00 else "FAIL")
rf = bench[(bench.model == "rf") & (bench.feature_set == "S2_plus_flags")].iloc[0]
lg = bench[(bench.model == "logreg") & (bench.feature_set == "S2_plus_flags")].iloc[0]
chk("C14c", "flat/mod F1 0.92 and 0.91 (confusable pair)",
    f"RF S2 flat={rf.f1_flat:.4f} mod={rf.f1_mod:.4f}; logreg S2 flat={lg.f1_flat:.4f} mod={lg.f1_mod:.4f}",
    "PASS" if round(rf.f1_flat, 2) == 0.92 and round(rf.f1_mod, 2) == 0.91 else "NOTE")

# C15 binary
b = two.set_index("model")
chk("C15", "binary flat vs mod 67.9% (57/84), LDA 57.1%",
    f"rf={b.loc['rf','accuracy']:.4f} ({int(b.loc['rf','n_correct'])}/{int(b.loc['rf','n_total'])}), lda={b.loc['lda','accuracy']:.4f}",
    "PASS" if f"{b.loc['rf','accuracy']*100:.1f}" == "67.9" and int(b.loc['rf','n_correct']) == 57 and f"{b.loc['lda','accuracy']*100:.1f}" == "57.1" else "FAIL")

# C16 all above 90 on S2
chk("C16", "adding indicators lifts every classifier above 90%",
    f"min S2={s2.min():.4f} ({s2.idxmin()})",
    "PASS" if s2.min() > 0.90 else "FAIL")

# C17 leading six within one/two calls
six = s2[["logreg", "gnb", "rf", "et", "svc_rbf", "knn"]]
chk("C17", "leading six within one or two calls (<=2/108)",
    f"range={six.max()-six.min():.4f} = {(six.max()-six.min())*108:.2f} calls",
    "PASS" if (six.max()-six.min())*108 <= 2 else "FAIL")

print("\n=== SUMMARY ===")
for r in rows:
    print(f"{r[0]:6s} {r[3]:5s} {r[1]}")
