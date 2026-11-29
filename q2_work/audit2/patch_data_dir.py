from pathlib import Path
import re

copy = Path(__file__).with_name("code_copy")
replacement = (
    'DATA_DIR = Path(__file__).resolve().parents[2] / "2026APMCM_C_Q1Q3" / "data" / "raw"'
)
pattern = re.compile(r'DATA_DIR = Path\(\s*\n(?:.*\n)*?\)')
for name in ["q2_model_compare.py", "q2_behavior_link_analysis.py"]:
    p = copy / name
    s = p.read_text(encoding="utf-8")
    s2, n = pattern.subn(replacement, s, count=1)
    assert n == 1, (name, n)
    p.write_text(s2, encoding="utf-8")
    print(name, "patched")
