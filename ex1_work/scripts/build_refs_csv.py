import csv, json, re, os, sys

order = [
 "thiebault2026","favaro2014","favaro2015","favaro2023","osiecka2023",
 "pichegru2013","thiebault2019b","mcinnes2020","aubin2000","thiebault2019a",
 "kondo2009","marler2004","aubin2002","sugiura2007"
]

journal = {
 "thiebault2026":"Open Research Europe 6:343",
 "favaro2014":"PLoS ONE 9(7):e103460",
 "favaro2015":"Scientific Reports 5:17255",
 "favaro2023":"Proceedings of the Royal Society B 290(2008):20231029",
 "osiecka2023":"Scientific Reports 13:8623",
 "pichegru2013":"Endangered Species Research 19(3):255-264",
 "thiebault2019b":"Journal of Avian Biology 50(5):e02032",
 "mcinnes2020":"Ibis 162(3):1047-1059",
 "aubin2000":"Proceedings of the Royal Society of London B 267(1448):1081-1087",
 "thiebault2019a":"PeerJ 7:e8240",
 "kondo2009":"Japanese Psychological Research 51(3):197-208",
 "marler2004":"Annals of the New York Academy of Sciences 1016(1):31-44",
 "aubin2002":"Journal of Experimental Biology 205(24):3793-3798",
 "sugiura2007":"American Journal of Primatology 69(12):1412-1424",
}

pdf = {
 "thiebault2026":"ex1_work/research/downloads/thiebault2026_meta/paper.pdf",
 "favaro2014":"ex1_work/research/downloads/favaro2014/paper.pdf",
 "favaro2015":"ex1_work/research/downloads/favaro2015/paper.pdf",
 "favaro2023":"",
 "osiecka2023":"ex1_work/research/downloads/osiecka2023/paper.pdf",
 "pichegru2013":"ex1_work/research/downloads/pichegru2013/paper.pdf",
 "thiebault2019b":"",
 "mcinnes2020":"",
 "aubin2000":"",
 "thiebault2019a":"ex1_work/research/downloads/thiebault2019a/paper.pdf",
 "kondo2009":"",
 "marler2004":"",
 "aubin2002":"",
 "sugiura2007":"",
}

status = {
 "thiebault2026":"retrieved_pdf",
 "favaro2014":"retrieved_pdf",
 "favaro2015":"retrieved_pdf",
 "favaro2023":"retrieved_html (PMC full text; PDF blocked by PMC proof-of-work / Royal Society 403)",
 "osiecka2023":"retrieved_pdf",
 "pichegru2013":"retrieved_pdf",
 "thiebault2019b":"abstract_only (Wiley pdfdirect 403; HAL hal-02195038 bot challenge; Mandela item has no bitstream)",
 "mcinnes2020":"abstract_only (HAL hal-05429871 bot challenge)",
 "aubin2000":"abstract_only (PMC PMC1690651 proof-of-work; Royal Society PDF 403)",
 "thiebault2019a":"retrieved_pdf",
 "kondo2009":"not_retrieved (Wiley paywall)",
 "marler2004":"not_retrieved (Wiley paywall)",
 "aubin2002":"not_retrieved (JEB paywall)",
 "sugiura2007":"not_retrieved (Wiley paywall)",
}

relevance = {
 "thiebault2026":"CORE (v1 awaiting peer review): 3 sea-surface call types; acoustic definitions; Table 2; playback; degradation",
 "favaro2014":"CORE: African penguin repertoire; PCA+DFA 90.5%; contact/agonistic definitions",
 "favaro2015":"CORE: 31 acoustic parameters; PIC screening; stepwise LOOCV DFA",
 "favaro2023":"SUPPORT: vocal-tract/formant basis of spectral energy; body size not encoded",
 "osiecka2023":"CORE METHOD: PCA+DFA LOOCV + 1000 permutations; 61.7% vs 12.5%",
 "pichegru2013":"METHOD: 2-feature DFA 92% cross-validated in African penguin",
 "thiebault2019b":"PRECEDENT: RF classification of at-sea calls; temporal vs spectral features (abstract only)",
 "mcinnes2020":"CORE LABELS: defines flat/modulated/two-voice sea-surface call types (abstract only)",
 "aubin2000":"MECHANISM: two-voice beats, identity, degradation resistance (abstract only)",
 "thiebault2019a":"PERIPHERAL: underwater vocalisations in 3 penguin species; not African penguin",
 "kondo2009":"BACKGROUND: contact calls information and social function",
 "marler2004":"BACKGROUND: bird call repertoires and functions",
 "aubin2002":"BACKGROUND: two-voice + FM for localisation in noise",
 "sugiura2007":"BACKGROUND: proximity/context acoustic variation; cross-species analogue",
}

def clean(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = re.sub(r"\s+", " ", s).strip()
    return s

def initials(given):
    given = clean(given)
    if not given:
        return ""
    if len(given) <= 3 and given.isalpha() and given.isupper():
        return given
    toks = [t for t in re.split(r"[\s\-]+", given) if t]
    return "".join(t[0] for t in toks)

def fmt_authors(auths):
    out = []
    for a in auths:
        family = clean(a.get("family", ""))
        if len(family) > 2 and family.isupper():
            family = family.title()
        ini = initials(a.get("given", ""))
        out.append((family + (" " + ini if ini else "")).strip())
    return "; ".join(out)

rows = []
for key in order:
    d = json.load(open(os.path.join("crossref", key + ".json"), encoding="utf-8"))["message"]
    title = clean((d.get("title") or [""])[0])
    year = str(d.get("issued", {}).get("date-parts", [[None]])[0][0] or "")
    doi = d.get("DOI", "")
    rows.append({
        "key": key,
        "authors": fmt_authors(d.get("author", [])),
        "year": year,
        "title": title,
        "journal": journal[key],
        "doi": doi,
        "url": "https://doi.org/" + doi,
        "pdf_path": pdf[key],
        "retrieval_status": status[key],
        "relevance": relevance[key],
    })

rows.append({
    "key":"zenodo_dataset",
    "authors":"Thiebault A",
    "year":"2026",
    "title":"African penguins sea-surface vocalisations and playback experiment at sea",
    "journal":"Zenodo dataset (20 files; Data01 acoustic measurements, Data02 playback, Data03-11 degradation, Code1-2 R scripts)",
    "doi":"10.5281/zenodo.21376649",
    "url":"https://zenodo.org/records/21376649",
    "pdf_path":"",
    "retrieval_status":"metadata_only (dataset not downloaded; file list recorded in refs_digest.md)",
    "relevance":"DATA: Q1 source data and analysis code",
})

cols = ["key","authors","year","title","journal","doi","url","pdf_path","retrieval_status","relevance"]
with open("refs.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
print("wrote", len(rows), "rows")
for r in rows:
    print(r["key"], "|", r["authors"][:60], "|", r["year"], "|", r["title"][:60])
