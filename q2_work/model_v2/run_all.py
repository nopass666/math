"""One-command regeneration of the corrected Q2 package.

Usage (from anywhere):
    C:\\ProgramData\\Anaconda3\\python.exe -I <repo>/q2_work/model_v2/run_all.py

Options:
    --acoustic-draws N   bootstrap draws for the weighted distance-mean fit (default 2000)
    --expid-draws N      joint bootstrap draws, expID clusters (default 1000)
    --track-draws N      joint bootstrap draws, PlaybackTrack clusters (default 500)
    --quick              small draws for a smoke test

All input paths are repo-relative, derived from this file's location:
    <repo>/q2_work/model_v2/run_all.py -> <repo>
The original ``q2 yazeli/`` package and ``2026APMCM_C_Q1Q3/`` data are read-only
inputs and are never modified.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))

import q2_acoustic_v2  # noqa: E402
import q2_behavior_v2  # noqa: E402
import q2_figures_v2  # noqa: E402
import q2_k_sensitivity_v2  # noqa: E402
import q2_v2_common as common  # noqa: E402
import q2_write_notes_v2  # noqa: E402


def check_inputs():
    missing = []
    for family_files in common.CALL_FILES.values():
        for path in family_files.values():
            if not path.exists():
                missing.append(path)
    if not common.PLAYBACK_FILE.exists():
        missing.append(common.PLAYBACK_FILE)
    q3_file = common.DERIVED_DIR / "q3_logit.csv"
    if not q3_file.exists():
        missing.append(q3_file)
    if missing:
        raise FileNotFoundError(
            "Missing required input files:\n  " + "\n  ".join(str(p) for p in missing)
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--acoustic-draws", type=int, default=2000)
    parser.add_argument("--expid-draws", type=int, default=1000)
    parser.add_argument("--track-draws", type=int, default=500)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument(
        "--skip-acoustic",
        action="store_true",
        help="reuse existing acoustic v2 CSVs (for a fast figures/notes rebuild)",
    )
    parser.add_argument(
        "--skip-behavior",
        action="store_true",
        help="reuse existing behavior v2 CSVs (for a fast figures/notes rebuild)",
    )
    args = parser.parse_args()
    if args.quick:
        args.acoustic_draws = 50
        args.expid_draws = 30
        args.track_draws = 15

    check_inputs()
    common.ensure_dirs()
    start = time.time()
    print("Repo root:", REPO)
    print("Raw data :", common.RAW_DIR)
    print("Output   :", HERE)
    print()
    if args.skip_acoustic:
        print("== 1/4 acoustic layer: skipped (reusing existing CSVs) ==")
    else:
        print("== 1/4 acoustic layer ==")
        q2_acoustic_v2.main(draws=args.acoustic_draws)
    print()
    if args.skip_behavior:
        print("== 2/4 behavior layer: skipped (reusing existing CSVs) ==")
    else:
        print("== 2/4 behavior layer ==")
        q2_behavior_v2.main(n_expid=args.expid_draws, n_track=args.track_draws)
    print()
    print("== 2b/4 k-profile sensitivity for behavior distances ==")
    q2_k_sensitivity_v2.main()
    print()
    print("== 3/4 figures ==")
    q2_figures_v2.main()
    print()
    print("== 4/4 notes ==")
    q2_write_notes_v2.main()
    print()
    print(f"All outputs regenerated in {time.time() - start:.1f} s under {HERE}")


if __name__ == "__main__":
    main()
