"""Run the Q3-B combination, intensity and latency-sensitivity analyses."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import q3_combo
import q3_intensity
import q3_latency_clip

if __name__ == "__main__":
    q3_combo.main()
    q3_intensity.main()
    q3_latency_clip.main()
