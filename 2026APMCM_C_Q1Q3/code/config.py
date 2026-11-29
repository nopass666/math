"""Shared config for channel A (Q1 acoustics + Q4.1 index).

Single source of truth for paths, colours, seed, and measure->column mapping.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROC = ROOT / "data" / "processed"
OUT_TABLES = ROOT / "out" / "tables"
OUT_FIGURES = ROOT / "out" / "figures"
LOGS = ROOT / "logs"

SEED = 20261126

CALL_TYPES = ["flat", "mod", "tv"]
COLORS = {"flat": "#1f77b4", "mod": "#ff7f0e", "tv": "#2ca02c"}

# Canonical measure name -> Data01 column name.
# Note "duration" is lowercase per the frozen schema; the file column is "Duration".
MEASURES = {
    "duration": "Duration",
    "F01": "F01",
    "F02": "F02",
    "Fpeak": "Fpeak",
    "Q25": "Q25",
    "Q50": "Q50",
    "Q75": "Q75",
    "PulseRate": "PulseRate",
}

DATA01 = DATA_RAW / "Data01_AfricanPenguins_seasurface_calls_acoustics.csv"


def setup_mpl():
    """Agg backend + DejaVu Sans (no CJK) + true-type PDF. Returns pyplot."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = "DejaVu Sans"   # hard rule: no CJK in figures
    plt.rcParams["pdf.fonttype"] = 42
    return plt
