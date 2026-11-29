import sys, traceback, json, os
CODE = r"c:/Users/admin/Desktop/亚太杯/math/q3_work/audit/code_copy/code"
sys.path.insert(0, CODE)
os.chdir(CODE)
import q3_response as q3

results = {}
for name, fn in [("c01", q3.run_c01), ("c03", q3.run_c03), ("c05", q3.run_c05)]:
    try:
        out = fn()
        results[name] = {"status": "ok", "rows": int(len(out))}
    except Exception as e:
        results[name] = {"status": "error", "error": repr(e), "tb": traceback.format_exc()}
        print(f"[{name}] FAILED {e!r}")
print(json.dumps(results, indent=2))
