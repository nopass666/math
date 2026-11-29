import sys
from pypdf import PdfReader
src, out = sys.argv[1], sys.argv[2]
r = PdfReader(src)
parts = []
for i, p in enumerate(r.pages, 1):
    t = p.extract_text() or ""
    parts.append(f"\n\n===== PAGE {i} =====\n" + t)
open(out, "w", encoding="utf-8").write("".join(parts))
print("pages:", len(r.pages), "chars:", sum(len(x) for x in parts))
