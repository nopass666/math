import json, sys, urllib.parse
digest_path, zenodo_path = sys.argv[1], sys.argv[2]
d = json.load(open(zenodo_path, encoding="utf-8"))
files = d.get("files", [])
def human(n):
    n = int(n)
    if n < 1024: return f"{n} B"
    if n < 1024**2: return f"{n/1024:.1f} KB"
    return f"{n/1024**2:.1f} MB"
lines = []
lines.append("| # | File | Size | Download |")
lines.append("|---|---|---|---|")
for i, f in enumerate(files, 1):
    key = f.get("key", "")
    size = human(f.get("size", 0))
    url = "https://zenodo.org/records/21376649/files/" + urllib.parse.quote(key, safe="") + "?download=1"
    # escape pipe characters in key (none expected) and brackets
    key_md = key.replace("|", "\|")
    lines.append(f"| {i} | `{key_md}` | {size} | [download]({url}) |")
table = "\n".join(lines)
txt = open(digest_path, encoding="utf-8").read()
if "<!--ZENODO_FILE_TABLE-->" not in txt:
    print("placeholder not found"); sys.exit(1)
txt = txt.replace("<!--ZENODO_FILE_TABLE-->", table)
open(digest_path, "w", encoding="utf-8").write(txt)
print("injected", len(files), "files; digest chars", len(txt))
