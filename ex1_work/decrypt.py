import sys
from pypdf import PdfReader, PdfWriter
src, dst = sys.argv[1], sys.argv[2]
r = PdfReader(src)
if r.is_encrypted:
    try:
        r.decrypt("")
    except Exception as e:
        print("DECRYPT_FAILED:", e); sys.exit(2)
w = PdfWriter()
for p in r.pages:
    w.add_page(p)
with open(dst, "wb") as f:
    w.write(f)
print(f"OK {len(r.pages)} pages -> {dst}")
