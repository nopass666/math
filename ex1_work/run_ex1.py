"""One-command EX1 / Q1 pipeline.

Runs, in order:
    1. analysis/scripts/run_all.py          (tables, figures, notes)
    2. crosswalk/scripts/build_crosswalk.py (F/P/E crosswalk tables)
    3. crosswalk/scripts/make_figure.py     (F_crosswalk.pdf)
    4. scripts/audio_figures.py             (audio exemplars, pulse validation)
    5. pdflatex twice for main_q1.tex and main_q1_compact.tex

Usage
    C:\\ProgramData\\Anaconda3\\python.exe -I ex1_work/run_ex1.py
    ... --quick          # 20 permutations in run_all.py (smoke test)
    ... --skip-audio     # skip the Supplementary5 audio step
    ... --skip-tex       # skip the two PDF builds

Paths are derived from this file; nothing is hard-coded to a checkout.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

EX1 = Path(__file__).resolve().parent
REPO = EX1.parent
PY = sys.executable
AUDIO_DIR = REPO.parent / "题目" / "2026 APMCM Problem C" / "date"
DATA01 = (REPO / "2026APMCM_C_Q1Q3" / "data" / "raw"
          / "Data01_AfricanPenguins_seasurface_calls_acoustics.csv")


def run(cmd: list[str], cwd: Path | None = None, label: str = "") -> None:
    print("\n" + "=" * 78)
    print("RUN", label or " ".join(str(c) for c in cmd))
    print("=" * 78, flush=True)
    proc = subprocess.run([str(c) for c in cmd], cwd=str(cwd) if cwd else None)
    if proc.returncode != 0:
        raise SystemExit(f"FAILED ({proc.returncode}): {label or cmd}")


def compile_tex(tex_dir: Path, name: str) -> None:
    pdflatex = shutil.which("pdflatex")
    if pdflatex is None:
        raise SystemExit("pdflatex not found on PATH; install TeX Live or use "
                         "--skip-tex")
    for pass_no in (1, 2):
        run([pdflatex, "-interaction=nonstopmode", "-halt-on-error", name],
            cwd=tex_dir, label=f"pdflatex pass {pass_no}: {name}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true",
                    help="20 permutations in run_all.py (smoke test)")
    ap.add_argument("--skip-audio", action="store_true")
    ap.add_argument("--skip-tex", action="store_true")
    args = ap.parse_args()

    run_all = [PY, "-I", EX1 / "analysis" / "scripts" / "run_all.py"]
    if args.quick:
        run_all.append("--quick")
    run(run_all, label="analysis pipeline (run_all.py)")

    run([PY, "-I", EX1 / "crosswalk" / "scripts" / "build_crosswalk.py"],
        label="crosswalk tables")
    run([PY, "-I", EX1 / "crosswalk" / "scripts" / "make_figure.py"],
        label="crosswalk figure")

    if not args.skip_audio:
        if not AUDIO_DIR.is_dir():
            print(f"[warn] audio directory not found: {AUDIO_DIR}; "
                  f"skipping audio step")
        elif not DATA01.is_file():
            print(f"[warn] Data01 not found: {DATA01}; skipping audio step")
        else:
            run([PY, "-I", EX1 / "scripts" / "audio_figures.py",
                 "--audio-dir", AUDIO_DIR,
                 "--data01", DATA01,
                 "--outdir", EX1 / "figures" / "audio"],
                label="audio exemplars and pulse validation")

    if not args.skip_tex:
        tex_dir = EX1 / "q1_final" / "tex"
        compile_tex(tex_dir, "main_q1.tex")
        compile_tex(tex_dir, "main_q1_compact.tex")

    print("\nAll requested steps completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
