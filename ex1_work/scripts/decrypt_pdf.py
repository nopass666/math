import sys
from pypdf import PdfReader, PdfWriter
src, dst = sys.argv[1], sys.argv[2]
r = PdfReader(src)
if r.is_encrypted:
    r.decrypt("")
w = PdfWriter()
for p in r.pages:
    w.add_page(p)
with open(dst, "wb") as f:
    w.write(f)
print("OK", len(r.pages), "pages ->", dst)
