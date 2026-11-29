import sys, os, traceback
CODE=r"c:/Users/admin/Desktop/亚太杯/math/q3_work/audit/code_copy/code"
sys.path.insert(0,CODE); os.chdir(CODE)
import q3_response as q3
for name,fn in [("c04_F6",q3.run_c04),("c07_F7",q3.run_c07)]:
    try:
        fn(); print(name,"OK")
    except Exception as e:
        print(name,"FAILED:",type(e).__name__,e)
