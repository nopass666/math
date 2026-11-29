"""Run the complete Q1 award-level analysis pipeline.

Usage
    C:\\ProgramData\\Anaconda3\\python.exe -I ex1_work/analysis/scripts/run_all.py
    ... --quick     # 20 permutations instead of 1000 (smoke test only)

All random seeds are fixed in q1_common.py (model seed 0, permutation seed
20261129).  The two permutation scripts cache every individual permutation in
analysis/cache/ and resume if interrupted, so re-running is cheap.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PY = sys.executable

QUICK = [
    "t01_fpeak_mixture.py",
    "t02_beat.py",
    "t04_structural.py",
    "t10_descriptive.py",
    "t11_descriptive_figure.py",
    "t12_pairwise_effects.py",
    "t13_structural_or.py",
    "t14_rule_cluster_ci.py",
    "t15_information.py",
    "t06_importance.py",
    "t07_rule.py",
    "t08_calibration.py",
    "t09_grouped_cv.py",
]
HEAVY = ["t03_baselines.py", "t05_dfa.py"]


def run(script: str, args: list[str] | None = None) -> None:
    cmd = [PY, "-I", str(SCRIPT_DIR / script)] + (args or [])
    print("\n" + "=" * 78)
    print("RUN", script)
    print("=" * 78, flush=True)
    started = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(SCRIPT_DIR.parents[2]))
    elapsed = time.perf_counter() - started
    if proc.returncode != 0:
        raise SystemExit(f"{script} failed with exit code {proc.returncode}")
    print(f"[done] {script} in {elapsed:.1f} s")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true",
                        help="20 permutations per test (smoke test only)")
    parser.add_argument("--no-notes", action="store_true",
                        help="skip analysis_notes.md generation")
    args = parser.parse_args()

    # quick mode is implemented by writing a temporary override module that
    # the heavy scripts import after q1_common; simplest is to pass env vars
    # and let the scripts honour them when present.
    import os
    env_backup = {}
    if args.quick:
        env_backup = {k: os.environ.get(k) for k in
                      ("Q1_N_PERM_BASE", "Q1_N_PERM_DFA", "Q1_WORKERS")}
        os.environ["Q1_N_PERM_BASE"] = "20"
        os.environ["Q1_N_PERM_DFA"] = "20"
        os.environ["Q1_WORKERS"] = "4"

    try:
        for s in QUICK:
            run(s)
        for s in HEAVY:
            run(s)
        if not args.no_notes:
            run("make_notes.py")
        run("check_outputs.py")
    finally:
        for k, v in env_backup.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    print("\nAll Q1 analysis outputs are in ex1_work/analysis/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
