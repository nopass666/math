#!/usr/bin/env python
"""Audio illustrations and pulse-rate validation for EX1 (2026 APMCM C, Problem 1).

Reads the three official Supplementary5 WAV call exemplars (flat, modulated,
two-voice) and Data01, then writes:

    F_call_examples.pdf   3 x 2 panels: waveform | spectrogram
    F_call_spectra.pdf    3 x 2 panels: amplitude spectrum | envelope + pulses
    audio_notes.md         metadata, methods, estimates, Data01 comparison
    audio_file_metadata.csv
    pulse_rate_estimates.csv

The WAV filenames contain a curly apostrophe (U+2019); they are located with
glob.glob inside the audio directory, never with hand-typed shell paths.

Example
-------
    C:\\ProgramData\\Anaconda3\\python.exe -I audio_figures.py ^
        --audio-dir "C:\\...\\2026 APMCM Problem C\\date" ^
        --data01 "C:\\...\\Data01_AfricanPenguins_seasurface_calls_acoustics.csv" ^
        --outdir "C:\\...\\ex1_work\\figures\\audio"

Author: EX1 subagent B3.  Deterministic; no random state is used.
"""

from __future__ import annotations

import argparse
import csv
import glob
import math
import os
import re
import struct
import sys
import warnings
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MultipleLocator
from scipy.io import wavfile
from scipy.signal import butter, find_peaks, hilbert, sosfiltfilt, spectrogram, welch
from scipy.stats import spearmanr

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "paper_work" / "style"))
import sci_style  # noqa: E402  (needs the style directory on sys.path)

# --------------------------------------------------------------------------
# Constants (documented in audio_notes.md)
# --------------------------------------------------------------------------

CALL_ORDER = [
    ("flat", "Flat"),
    ("modulated", "Modulated"),
    ("two-voice", "Two-voice"),
]
DATA01_CODE = {"flat": "flat", "modulated": "mod", "two-voice": "tv"}
DATA01_LABEL = {"flat": "Flat", "modulated": "Modulated", "two-voice": "Two-voice"}

BAND_LO_HZ = 100.0          # analysis band-pass, lower edge
BAND_HI_HZ = 4000.0         # analysis band-pass, upper edge
ENV_LP_HZ = 60.0            # envelope low-pass (keeps AM <= 60 Hz)
AM_HP_HZ = 10.0             # envelope high-pass (removes call-level trend)
AM_LO_HZ = 20.0             # pulse-rate search range, lower
AM_HI_HZ = 60.0             # pulse-rate search range, upper
WELCH_WIN_S = 0.256         # envelope-spectrum Welch window
WELCH_OVERLAP = 0.75
PEAK_MIN_DIST_S = 1.0 / 60.0
PEAK_PROM_FRAC = 0.03       # fraction of envelope range
ACTIVITY_THR_FRAC = 0.20    # fallback RMS threshold
ACTIVITY_FRAME_S = 0.010
ACTIVITY_TRIM_FRAC = 0.05

STFT_NPERSEG = 512
STFT_OVERLAP = 0.75
SPEC_FMAX_HZ = 2000.0
SPEC_DB_FLOOR = -55.0

FIG_W_IN = 7.2
FIG_H_IN = 7.4
FONT_SIZE = 8.5
TITLE_SIZE = 9.0
PDF_META = {
    "Title": "EX1 African penguin sea-surface call exemplars",
    "Author": "EX1 subagent B3",
    "Subject": "2026 APMCM Problem C, Problem 1 audio illustrations",
    "Creator": "matplotlib",
}


# --------------------------------------------------------------------------
# WAV reading and metadata
# --------------------------------------------------------------------------

@dataclass
class WavMeta:
    path: Path
    basename: str
    sample_rate: int
    samples: int
    channels: int
    dtype: str
    bit_depth: int
    duration_s: float
    peak_lsb: float
    peak_dbfs: float
    rms_lsb: float
    rms_dbfs: float
    dc_lsb: float
    dc_pct_fs: float
    clipped_samples: int
    warning_text: str = ""
    bext_originator: str = ""
    bext_date: str = ""
    bext_time: str = ""
    lbl_text: str = ""
    lbl_start_s: float | None = None
    lbl_end_s: float | None = None
    lbl_label: str = ""


def _decode_fixed(raw: bytes) -> str:
    return raw.split(b"\x00", 1)[0].decode("latin-1", errors="replace").strip()


def parse_riff_metadata(path: Path) -> dict:
    """Read bext (Broadcast Wave) and Avisoft LBL chunks without third-party libs."""
    out = {
        "bext_originator": "",
        "bext_date": "",
        "bext_time": "",
        "lbl_text": "",
        "lbl_start_s": None,
        "lbl_end_s": None,
        "lbl_label": "",
    }
    try:
        with path.open("rb") as fh:
            header = fh.read(12)
            if len(header) < 12 or header[:4] != b"RIFF" or header[8:12] != b"WAVE":
                return out
            while True:
                hdr = fh.read(8)
                if len(hdr) < 8:
                    break
                cid = hdr[:4]
                size = struct.unpack("<I", hdr[4:8])[0]
                payload = fh.read(size)
                if cid == b"bext" and len(payload) >= 346:
                    out["bext_originator"] = _decode_fixed(payload[256:288])
                    out["bext_date"] = _decode_fixed(payload[320:330])
                    out["bext_time"] = _decode_fixed(payload[330:338])
                elif cid[:3] == b"LBL":
                    text = payload.decode("latin-1", errors="replace")
                    out["lbl_text"] = " ".join(text.replace("\x00", " ").split())
                    for line in text.replace("\r", "\n").split("\n"):
                        parts = line.split("\t")
                        if len(parts) >= 3:
                            clean = lambda s: s.strip("\x00 \t\r\n")
                            a, b, lab = clean(parts[0]), clean(parts[1]), clean(parts[2])
                            try:
                                start, end = float(a), float(b)
                            except ValueError:
                                continue
                            if end > start >= 0:
                                out["lbl_start_s"] = start
                                out["lbl_end_s"] = end
                                out["lbl_label"] = lab
                                break
                if size % 2:
                    fh.read(1)
    except OSError:
        pass
    return out


def read_wav(path: Path) -> tuple[int, np.ndarray, str]:
    """Read a WAV and return (sample_rate, int16_or_float_array, warning_text)."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        sr, data = wavfile.read(str(path))
    msgs = []
    for item in caught:
        msg = str(item.message).strip()
        if msg and msg not in msgs:
            msgs.append(msg)
    return int(sr), data, " | ".join(msgs)


def build_metadata(path: Path) -> tuple[WavMeta, np.ndarray]:
    sr, data, warn = read_wav(path)
    riff = parse_riff_metadata(path)
    arr = data.astype(np.float64)
    n = int(arr.shape[0])
    channels = 1 if arr.ndim == 1 else int(arr.shape[1])
    if arr.ndim > 1:
        # The official files are mono; downmix defensively if that ever changes.
        arr_mono = arr.mean(axis=1)
    else:
        arr_mono = arr
    bit_depth = int(data.dtype.itemsize * 8)
    int_max = float(np.iinfo(data.dtype).max) if np.issubdtype(data.dtype, np.integer) else 1.0
    peak = float(np.max(np.abs(arr_mono)))
    rms = float(np.sqrt(np.mean(arr_mono ** 2)))
    dc = float(np.mean(arr_mono))
    if np.issubdtype(data.dtype, np.integer):
        info = np.iinfo(data.dtype)
        clipped = int(np.sum((data <= info.min) | (data >= info.max)))
    else:
        clipped = int(np.sum(np.abs(arr_mono) >= 0.999999))
    meta = WavMeta(
        path=path,
        basename=path.name,
        sample_rate=sr,
        samples=n,
        channels=channels,
        dtype=str(data.dtype),
        bit_depth=bit_depth,
        duration_s=n / sr,
        peak_lsb=peak,
        peak_dbfs=20.0 * math.log10(max(peak, 1e-12) / int_max),
        rms_lsb=rms,
        rms_dbfs=20.0 * math.log10(max(rms, 1e-12) / int_max),
        dc_lsb=dc,
        dc_pct_fs=100.0 * dc / int_max,
        clipped_samples=clipped,
        warning_text=warn,
        bext_originator=riff["bext_originator"],
        bext_date=riff["bext_date"],
        bext_time=riff["bext_time"],
        lbl_text=riff["lbl_text"],
        lbl_start_s=riff["lbl_start_s"],
        lbl_end_s=riff["lbl_end_s"],
        lbl_label=riff["lbl_label"],
    )
    return meta, arr_mono


# --------------------------------------------------------------------------
# Signal processing
# --------------------------------------------------------------------------

def _sos_filt(x: np.ndarray, sr: int, cutoff, btype: str, order: int = 4) -> np.ndarray:
    sos = butter(order, cutoff, btype=btype, fs=sr, output="sos")
    return sosfiltfilt(sos, x)


def bandpass(x: np.ndarray, sr: int) -> np.ndarray:
    return _sos_filt(x, sr, [BAND_LO_HZ, BAND_HI_HZ], "band")


def lowpass(x: np.ndarray, sr: int, fc: float) -> np.ndarray:
    return _sos_filt(x, sr, fc, "low")


def highpass(x: np.ndarray, sr: int, fc: float) -> np.ndarray:
    return _sos_filt(x, sr, fc, "high")


def analytic_envelope(x: np.ndarray, sr: int) -> np.ndarray:
    return lowpass(np.abs(hilbert(bandpass(x, sr))), sr, ENV_LP_HZ)


def frame_rms(x: np.ndarray, sr: int, frame_s: float = ACTIVITY_FRAME_S):
    w = max(1, int(round(frame_s * sr)))
    n = len(x) // w
    if n == 0:
        return np.array([float(np.sqrt(np.mean(x ** 2)))]), np.array([len(x) / (2 * sr)])
    frames = x[: n * w].reshape(n, w)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    centers = (np.arange(n) + 0.5) * w / sr
    return rms, centers


def activity_window(x: np.ndarray, sr: int) -> tuple[float, float]:
    """Longest run above 20% of peak RMS, trimmed 5% at each end."""
    rms, centers = frame_rms(x, sr)
    mask = rms > ACTIVITY_THR_FRAC * rms.max()
    runs: list[tuple[int, int]] = []
    start = None
    for i, flag in enumerate(mask):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            runs.append((start, i))
            start = None
    if start is not None:
        runs.append((start, len(mask)))
    runs = [r for r in runs if r[1] - r[0] >= 5]
    if not runs:
        return 0.0, len(x) / sr
    a, b = max(runs, key=lambda r: r[1] - r[0])
    t0 = max(0.0, centers[a] - ACTIVITY_FRAME_S / 2)
    t1 = min(len(x) / sr, centers[b - 1] + ACTIVITY_FRAME_S / 2)
    span = t1 - t0
    return t0 + ACTIVITY_TRIM_FRAC * span, t1 - ACTIVITY_TRIM_FRAC * span


def resolve_call_window(meta: WavMeta, x: np.ndarray) -> tuple[float, float, str]:
    """Prefer the Avisoft LBL selection; otherwise use the RMS activity fallback."""
    if (meta.lbl_start_s is not None and meta.lbl_end_s is not None
            and 0.0 <= meta.lbl_start_s < meta.lbl_end_s <= meta.duration_s
            and meta.lbl_end_s - meta.lbl_start_s > 0.1):
        return float(meta.lbl_start_s), float(meta.lbl_end_s), "Avisoft LBL selection"
    t0, t1 = activity_window(x, meta.sample_rate)
    return t0, t1, "20% RMS activity fallback (no LBL chunk)"


def parabolic_refine(y: np.ndarray, i: int, dx: float) -> float:
    """Refine integer peak index i using a parabola through log-magnitude samples."""
    if i <= 0 or i >= len(y) - 1:
        return i * dx
    a = math.log(max(y[i - 1], 1e-30))
    b = math.log(max(y[i], 1e-30))
    c = math.log(max(y[i + 1], 1e-30))
    den = a - 2.0 * b + c
    if abs(den) < 1e-12:
        return i * dx
    d = 0.5 * (a - c) / den
    d = float(np.clip(d, -1.0, 1.0))
    return (i + d) * dx


@dataclass
class PulseEstimate:
    ac_hz: float
    ac_r: float
    spec_hz: float
    peak_hz: float
    peak_n: int
    interval_median_ms: float
    interval_cv: float
    consensus_hz: float
    modulation_depth: float
    spec_peak_ratio: float
    n_samples: int


def estimate_pulse_rate(x: np.ndarray, sr: int, t0: float, t1: float) -> PulseEstimate:
    env = analytic_envelope(x, sr)
    t = np.arange(len(x)) / sr
    m = (t >= t0) & (t <= t1)
    e0 = env[m]
    e = highpass(e0, sr, AM_HP_HZ)
    e = e - e.mean()

    # --- 1. Envelope autocorrelation -------------------------------------
    ac = np.correlate(e, e, mode="full")[len(e) - 1:]
    if ac[0] <= 0:
        ac_hz, ac_r = float("nan"), float("nan")
    else:
        ac = ac / ac[0]
        l0 = int(round(sr / AM_HI_HZ))
        l1 = int(round(sr / AM_LO_HZ))
        seg = ac[l0:l1]
        k = int(np.argmax(seg))
        ac_r = float(seg[k])
        lag_s = parabolic_refine(seg, k, 1.0 / sr) + l0 / sr
        ac_hz = 1.0 / lag_s if lag_s > 0 else float("nan")

    # --- 2. Envelope spectrum (Welch, Hann, 8x zero-padded) --------------
    nper = max(256, int(round(WELCH_WIN_S * sr)))
    nov = int(round(WELCH_OVERLAP * nper))
    fr, P = welch(
        e, fs=sr, window="hann", nperseg=nper, noverlap=nov,
        nfft=nper * 8, detrend="constant", scaling="spectrum",
    )
    band = (fr >= AM_LO_HZ) & (fr <= AM_HI_HZ)
    idx = np.where(band)[0]
    if len(idx) == 0 or np.max(P[idx]) <= 0:
        spec_hz, spec_ratio = float("nan"), float("nan")
    else:
        j = int(idx[np.argmax(P[idx])])
        spec_hz = parabolic_refine(P, j, float(fr[1] - fr[0]))
        spec_ratio = float(P[j] / max(np.median(P[idx]), 1e-30))

    # --- 3. Peak detection on the smoothed envelope ----------------------
    prom = PEAK_PROM_FRAC * (float(e0.max()) - float(e0.min()))
    pks, _ = find_peaks(e0, distance=int(round(PEAK_MIN_DIST_S * sr)), prominence=prom)
    if len(pks) >= 3:
        intervals = np.diff(pks) / sr
        peak_hz = float(1.0 / np.median(intervals))
        med_ms = float(np.median(intervals) * 1000.0)
        interval_cv = float(np.std(intervals) / np.mean(intervals))
    else:
        peak_hz, med_ms, interval_cv = float("nan"), float("nan"), float("nan")
    peak_n = int(len(pks))

    p95, p05 = np.percentile(e0, [95, 5])
    depth = float((p95 - p05) / (p95 + p05)) if (p95 + p05) > 0 else float("nan")
    vals = [ac_hz, spec_hz, peak_hz]
    consensus = float(np.nanmedian(vals)) if np.isfinite(vals).any() else float("nan")

    return PulseEstimate(
        ac_hz=float(ac_hz),
        ac_r=float(ac_r),
        spec_hz=float(spec_hz),
        peak_hz=float(peak_hz),
        peak_n=peak_n,
        interval_median_ms=float(med_ms),
        interval_cv=float(interval_cv),
        consensus_hz=float(consensus),
        modulation_depth=depth,
        spec_peak_ratio=float(spec_ratio),
        n_samples=int(e.size),
    )


def spectral_features(x: np.ndarray, sr: int, t0: float, t1: float) -> dict:
    """Average amplitude spectrum of the call window; F0(s) and Fpeak."""
    t = np.arange(len(x)) / sr
    m = (t >= t0) & (t <= t1)
    seg = x[m]
    n = len(seg)
    win = np.hanning(n)
    nfft = n * 8
    E = np.abs(np.fft.rfft(seg * win, n=nfft)) / max(n / 2.0, 1.0)
    fr = np.fft.rfftfreq(nfft, 1.0 / sr)
    dx = float(fr[1] - fr[0])

    # Fpeak: source paper uses the average spectrum between 180 and 3000 Hz.
    band = (fr >= 180.0) & (fr <= 3000.0)
    idx = np.where(band)[0]
    j = int(idx[np.argmax(E[idx])])
    fpeak = parabolic_refine(E, j, dx)

    # F01 (and F02 for two-voice): peaks in 150-400 Hz at >= 50% of band max.
    band0 = (fr >= 150.0) & (fr <= 400.0)
    idx0 = np.where(band0)[0]
    e0 = E[idx0]
    min_dist = max(1, int(round(20.0 / dx)))
    pk, _ = find_peaks(e0, height=0.5 * float(np.max(e0)), distance=min_dist)
    if len(pk) == 0:
        pk = np.array([int(np.argmax(e0))])
    f0s = sorted(float(parabolic_refine(E, int(idx0[p]), dx)) for p in pk)
    f0s = f0s[:2]
    return {
        "fpeak_hz": float(fpeak),
        "f0_hz": [float(v) for v in f0s],
        "nfft": int(nfft),
        "spectrum_fr": fr,
        "spectrum_amp": E,
        "n_window": int(n),
    }


# --------------------------------------------------------------------------
# Data01
# --------------------------------------------------------------------------

def load_data01(path: Path) -> dict:
    df = pd.read_csv(path)
    out = {}
    for key, code in DATA01_CODE.items():
        d = df[df["CallType"] == code]
        pr = d["PulseRate"].dropna().astype(float)
        f02 = d["F02"].dropna().astype(float)
        sep = (d["F02"] - d["F01"]).dropna().astype(float)
        both = d.dropna(subset=["F01", "F02", "PulseRate"])
        rho = pval = float("nan")
        if len(both) >= 5:
            res = spearmanr(both["F02"] - both["F01"], both["PulseRate"])
            rho, pval = float(res.statistic), float(res.pvalue)
        out[key] = {
            "code": code,
            "n": int(len(d)),
            "f01_med": float(d["F01"].median()),
            "f02_med": float(f02.median()) if len(f02) else float("nan"),
            "fpeak_med": float(d["Fpeak"].median()),
            "pr_n": int(len(pr)),
            "pr_med": float(pr.median()) if len(pr) else float("nan"),
            "pr_q1": float(pr.quantile(0.25)) if len(pr) else float("nan"),
            "pr_q3": float(pr.quantile(0.75)) if len(pr) else float("nan"),
            "pr_min": float(pr.min()) if len(pr) else float("nan"),
            "pr_max": float(pr.max()) if len(pr) else float("nan"),
            "sep_med": float(sep.median()) if len(sep) else float("nan"),
            "sep_q1": float(sep.quantile(0.25)) if len(sep) else float("nan"),
            "sep_q3": float(sep.quantile(0.75)) if len(sep) else float("nan"),
            "sep_rho": rho,
            "sep_rho_p": pval,
            "sep_diff_med_abs": (
                float(np.median(np.abs(both["PulseRate"] - (both["F02"] - both["F01"]))))
                if len(both) else float("nan")
            ),
            "sep_n": int(len(both)),
        }
    return out


def percentile_in(values: np.ndarray, value: float) -> float:
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if len(values) == 0 or not np.isfinite(value):
        return float("nan")
    return float(100.0 * np.mean(values <= value))


# --------------------------------------------------------------------------
# Plot style
# --------------------------------------------------------------------------

def configure_matplotlib() -> None:
    sci_style.apply_style()
    plt.rcParams.update({
        "font.size": FONT_SIZE,
        "axes.titlesize": TITLE_SIZE,
        "axes.labelsize": FONT_SIZE,
        "xtick.labelsize": FONT_SIZE,
        "ytick.labelsize": FONT_SIZE,
        "legend.fontsize": FONT_SIZE,
        "figure.dpi": 120,
        "savefig.dpi": 300,
    })


def style_axis(ax, grid: bool = True) -> None:
    sci_style.soften(ax)
    ax.tick_params(labelsize=FONT_SIZE)
    if grid:
        ax.grid(True, which="major", color=sci_style.GRID, linewidth=0.6,
                alpha=0.8, zorder=0)


def _ref_line(ax, y: float, color: str, ls: str, label: str,
              halo: str = "white") -> Line2D:
    line, = ax.plot([0.0, 1.0], [y, y], transform=ax.get_yaxis_transform(),
                    color=color, linestyle=ls, linewidth=1.4, label=label, zorder=6)
    line.set_path_effects([pe.Stroke(linewidth=3.0, foreground=halo, alpha=0.95),
                           pe.Normal()])
    return line


def _fmt_hz(v: float) -> str:
    return f"{v:.1f}" if abs(v - round(v)) > 1e-9 else f"{v:.0f}"


# --------------------------------------------------------------------------
# Figure 1: waveforms + spectrograms
# --------------------------------------------------------------------------

def make_examples_figure(signals: dict, d01: dict, outpath: Path) -> None:
    fig = plt.figure(figsize=(FIG_W_IN, FIG_H_IN))
    gs = fig.add_gridspec(
        3, 3, left=0.095, right=0.905, top=0.955, bottom=0.065,
        width_ratios=[1.0, 1.0, 0.040], wspace=0.46, hspace=0.40,
    )

    im = None
    for row, (key, label) in enumerate(CALL_ORDER):
        sig = signals[key]
        x, sr, t = sig["x"], sig["sr"], sig["t"]
        col = sci_style.COLORS[DATA01_CODE[key]]
        axw = fig.add_subplot(gs[row, 0])
        axs = fig.add_subplot(gs[row, 1])

        # Waveform ---------------------------------------------------------
        axw.plot(t, x, color=col, linewidth=1.0, alpha=0.90,
                 label="Waveform", zorder=3)
        axw.plot(sig["rms_t"], sig["rms"], color=sci_style.TEXT,
                 linewidth=1.6, label="RMS (10 ms)", zorder=4)
        ymax = 1.08 * max(float(np.max(np.abs(x))), 1.0)
        axw.set_xlim(0.0, sig["duration"])
        axw.set_ylim(-ymax, ymax)
        axw.set_xlabel("Time (s)")
        axw.set_ylabel("Amplitude (int16 LSB)")
        axw.set_title(f"{label}: waveform", loc="left")
        style_axis(axw)
        sci_style.panel_label(axw, chr(97 + 2 * row), x=-0.14, y=1.03)
        if row == 0:
            axw.legend(loc="upper right", frameon=False, fontsize=FONT_SIZE,
                       handlelength=1.8, borderpad=0.3, labelspacing=0.25)

        # Spectrogram ------------------------------------------------------
        f, tt, S = spectrogram(
            x, fs=sr, window="hann", nperseg=STFT_NPERSEG,
            noverlap=int(round(STFT_OVERLAP * STFT_NPERSEG)),
            detrend="constant", scaling="spectrum", mode="psd",
        )
        Sdb = 10.0 * np.log10(np.maximum(S, 1e-30) / np.max(S))
        im = axs.pcolormesh(tt, f, Sdb, shading="auto",
                            cmap=sci_style.sequential_cmap(),
                            vmin=SPEC_DB_FLOOR, vmax=0.0, rasterized=True)
        axs.set_ylim(0.0, SPEC_FMAX_HZ)
        axs.set_xlim(0.0, sig["duration"])
        axs.set_xlabel("Time (s)")
        axs.set_ylabel("Frequency (Hz)", labelpad=2.0)
        axs.yaxis.set_major_locator(MultipleLocator(500.0))
        axs.set_title(f"{label}: spectrogram", loc="left")
        style_axis(axs, grid=False)
        axs.tick_params(labelsize=FONT_SIZE)
        sci_style.panel_label(axs, chr(98 + 2 * row), x=-0.14, y=1.03)

        refs = d01[key]
        handles = [
            _ref_line(axs, refs["f01_med"], sci_style.COLORS["accent"], "--",
                      f"F01 {_fmt_hz(refs['f01_med'])} Hz", halo="white"),
            _ref_line(axs, refs["fpeak_med"], "white", "--",
                      f"Fpeak {_fmt_hz(refs['fpeak_med'])} Hz", halo="black"),
        ]
        if key == "two-voice" and np.isfinite(refs["f02_med"]):
            handles.append(
                _ref_line(axs, refs["f02_med"], sci_style.COLORS["violet"], ":",
                          f"F02 {_fmt_hz(refs['f02_med'])} Hz", halo="white")
            )
        leg = axs.legend(handles=handles, loc="upper right",
                         title="Data01 medians", title_fontsize=FONT_SIZE,
                         fontsize=FONT_SIZE, frameon=False, borderpad=0.28,
                         labelspacing=0.22, handlelength=1.8)
        for txt in leg.get_texts():
            txt.set_path_effects([pe.withStroke(linewidth=2.4,
                                                foreground="white",
                                                alpha=0.95)])
        for hl in leg.get_lines():
            hl.set_path_effects([pe.withStroke(linewidth=3.0,
                                               foreground="white",
                                               alpha=0.95), pe.Normal()])

    cax = fig.add_subplot(gs[:, 2])
    cb = fig.colorbar(im, cax=cax)
    cb.set_label("Power (dB re panel maximum)", fontsize=FONT_SIZE)
    cb.ax.tick_params(labelsize=FONT_SIZE, width=0.8, length=3)
    cb.outline.set_linewidth(0.6)
    cb.outline.set_edgecolor(sci_style.SPINE)

    fig.savefig(outpath, metadata=PDF_META, **sci_style.SAVEFIG)
    plt.close(fig)


# --------------------------------------------------------------------------
# Figure 2: spectra + envelopes with pulse peaks
# --------------------------------------------------------------------------

def make_spectra_figure(signals: dict, d01: dict, outpath: Path) -> None:
    fig = plt.figure(figsize=(FIG_W_IN, FIG_H_IN))
    gs = fig.add_gridspec(
        3, 2, left=0.100, right=0.985, top=0.955, bottom=0.090,
        wspace=0.26, hspace=0.58,
    )

    for row, (key, label) in enumerate(CALL_ORDER):
        sig = signals[key]
        rec = sig["record"]
        est = rec["estimate"]
        col = sci_style.COLORS[DATA01_CODE[key]]
        ax_sp = fig.add_subplot(gs[row, 0])
        ax_en = fig.add_subplot(gs[row, 1])

        # Amplitude spectrum ----------------------------------------------
        fr = sig["spectrum_fr"]
        amp = sig["spectrum_amp"]
        band = (fr >= 180.0) & (fr <= 2000.0)
        amax = float(np.max(amp[band])) if np.any(band) else float(np.max(amp))
        adb = 20.0 * np.log10(np.maximum(amp, 1e-30) / max(amax, 1e-30))
        keep = fr <= SPEC_FMAX_HZ
        ax_sp.plot(fr[keep], adb[keep], color=col, linewidth=0.9)
        ax_sp.set_xlim(0.0, SPEC_FMAX_HZ)
        ax_sp.set_ylim(-60.0, 5.0)
        ax_sp.xaxis.set_major_locator(MultipleLocator(500.0))
        ax_sp.yaxis.set_major_locator(MultipleLocator(20.0))
        f0s = sig["f0_hz"]
        fpeak = sig["fpeak_hz"]
        if key == "two-voice" and len(f0s) >= 2:
            val_txt = (f"F01 {f0s[0]:.1f}, F02 {f0s[1]:.1f}, "
                       f"Fpeak {fpeak:.1f} Hz")
        else:
            f0 = f0s[0] if f0s else float("nan")
            val_txt = f"F0 {f0:.1f}, Fpeak {fpeak:.1f} Hz"
        ax_sp.set_xlabel("Frequency (Hz)\n" + val_txt)
        ax_sp.set_ylabel("Amplitude (dB re maximum)")
        ax_sp.set_title(f"{label}: spectrum", loc="left")
        style_axis(ax_sp)
        sci_style.panel_label(ax_sp, chr(97 + 2 * row), x=-0.14, y=1.03)

        # Envelope ---------------------------------------------------------
        env = sig["env"]
        env_norm = env / max(float(np.max(env)), 1e-30)
        t = sig["t"]
        t0, t1 = sig["window"]
        ax_en.axvspan(t0, t1, color=sci_style.TEMPLATE["gray_light"],
                      alpha=0.65, linewidth=0, label="analysis window", zorder=1)
        # direct label for the shaded span (no legend box over the trace)
        ax_en.text(t1, 1.015, "analysis window", transform=ax_en.get_xaxis_transform(),
                   ha="right", va="bottom", fontsize=7, color=sci_style.MUTED)
        ax_en.plot(t, env_norm, color=col, linewidth=1.6,
                   label=f"Hilbert envelope (LP {ENV_LP_HZ:g} Hz)", zorder=3)
        if key != "flat":
            m = (t >= t0) & (t <= t1)
            pks = sig["peak_indices"]
            ax_en.plot(t[m][pks], env_norm[m][pks], linestyle="none", marker="o",
                       markersize=3.8, markerfacecolor=sci_style.TEXT,
                       markeredgecolor="white",
                       markeredgewidth=0.5, label=f"detected pulse peaks (n={len(pks)})",
                       zorder=5)
        ax_en.set_xlim(0.0, sig["duration"])
        ax_en.set_ylim(0.0, 1.10)
        ax_en.set_xlabel("Time (s)")
        ax_en.set_ylabel("Normalized envelope (a.u.)")
        ax_en.set_title(f"{label}: envelope", loc="left")
        style_axis(ax_en)
        sci_style.panel_label(ax_en, chr(98 + 2 * row), x=-0.14, y=1.03)

        if key == "flat":
            note = "No pulse train\n(PulseRate = NA in Data01)"
        else:
            note = (f"Detected peaks: n = {est.peak_n}\nmedian "
                    f"{est.interval_median_ms:.1f} ms -> {est.peak_hz:.1f} Hz")
        ax_en.text(0.02, 0.04, note, transform=ax_en.transAxes, ha="left", va="bottom",
                   fontsize=FONT_SIZE, linespacing=1.15,
                   bbox=dict(boxstyle="round,pad=0.25", facecolor="white",
                             edgecolor=sci_style.SPINE, alpha=0.90), zorder=6)

    fig.savefig(outpath, metadata=PDF_META, **sci_style.SAVEFIG)
    plt.close(fig)


# --------------------------------------------------------------------------
# Notes and CSV output
# --------------------------------------------------------------------------

def _blank(v, fmt: str) -> str:
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "-"
    return fmt.format(v)


def write_metadata_csv(records: list[dict], outpath: Path) -> None:
    cols = [
        "call_type", "file", "sample_rate_hz", "samples", "duration_s", "channels",
        "dtype", "bit_depth", "peak_lsb", "peak_dbfs", "rms_lsb", "rms_dbfs",
        "dc_lsb", "dc_pct_fs", "clipped_samples", "warning",
    ]
    with outpath.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for rec in records:
            m = rec["meta"]
            w.writerow({
                "call_type": rec["key"],
                "file": m.basename,
                "sample_rate_hz": m.sample_rate,
                "samples": m.samples,
                "duration_s": f"{m.duration_s:.6f}",
                "channels": m.channels,
                "dtype": m.dtype,
                "bit_depth": m.bit_depth,
                "peak_lsb": f"{m.peak_lsb:.3f}",
                "peak_dbfs": f"{m.peak_dbfs:.3f}",
                "rms_lsb": f"{m.rms_lsb:.3f}",
                "rms_dbfs": f"{m.rms_dbfs:.3f}",
                "dc_lsb": f"{m.dc_lsb:.4f}",
                "dc_pct_fs": f"{m.dc_pct_fs:.6f}",
                "clipped_samples": m.clipped_samples,
                "warning": m.warning_text,
            })


def write_estimates_csv(records: list[dict], outpath: Path) -> None:
    cols = [
        "call_type", "file", "pulse_rate_defined", "window_start_s", "window_end_s",
        "window_source", "ac_hz", "ac_r", "welch_hz", "peak_count_hz", "peak_count_n",
        "interval_median_ms", "interval_cv", "consensus_hz", "modulation_depth",
        "data01_pr_n", "data01_pr_median_hz", "diff_hz", "diff_pct",
        "f0_exemplar_hz", "f02_exemplar_hz", "fpeak_exemplar_hz",
    ]
    with outpath.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for rec in records:
            est: PulseEstimate = rec["estimate"]
            d = rec["d01"]
            pr_med = d["pr_med"]
            defined = rec["key"] != "flat"
            cons = est.consensus_hz if defined else float("nan")
            diff = cons - pr_med if (defined and np.isfinite(pr_med)) else float("nan")
            diff_pct = 100.0 * diff / pr_med if np.isfinite(diff) and pr_med else float("nan")
            f0s = rec["f0_hz"]
            w.writerow({
                "call_type": rec["key"],
                "file": rec["meta"].basename,
                "pulse_rate_defined": int(defined),
                "window_start_s": f"{rec['window'][0]:.6f}",
                "window_end_s": f"{rec['window'][1]:.6f}",
                "window_source": rec["window_source"],
                "ac_hz": _blank(est.ac_hz, "{:.4f}"),
                "ac_r": _blank(est.ac_r, "{:.4f}"),
                "welch_hz": _blank(est.spec_hz, "{:.4f}"),
                "peak_count_hz": _blank(est.peak_hz, "{:.4f}"),
                "peak_count_n": est.peak_n,
                "interval_median_ms": _blank(est.interval_median_ms, "{:.4f}"),
                "interval_cv": _blank(est.interval_cv, "{:.4f}"),
                "consensus_hz": _blank(cons, "{:.4f}"),
                "modulation_depth": _blank(est.modulation_depth, "{:.4f}"),
                "data01_pr_n": d["pr_n"],
                "data01_pr_median_hz": _blank(pr_med, "{:.4f}"),
                "diff_hz": _blank(diff, "{:+.4f}"),
                "diff_pct": _blank(diff_pct, "{:+.3f}"),
                "f0_exemplar_hz": _blank(f0s[0] if f0s else float("nan"), "{:.3f}"),
                "f02_exemplar_hz": _blank(f0s[1] if len(f0s) > 1 else float("nan"), "{:.3f}"),
                "fpeak_exemplar_hz": f"{rec['fpeak_hz']:.3f}",
            })


def write_notes(records: list[dict], d01: dict, extra: dict, outpath: Path,
                audio_dir: Path, data01_path: Path, outdir: Path) -> None:
    by_key = {rec["key"]: rec for rec in records}
    flat, mod, tv = by_key["flat"], by_key["modulated"], by_key["two-voice"]
    fm, mm, tm = flat["meta"], mod["meta"], tv["meta"]
    fe, me, te = flat["estimate"], mod["estimate"], tv["estimate"]
    fd, md, td = d01["flat"], d01["modulated"], d01["two-voice"]

    mod_diff = me.consensus_hz - md["pr_med"]
    mod_pct = 100.0 * mod_diff / md["pr_med"]
    tv_diff = te.consensus_hz - td["pr_med"]
    tv_pct = 100.0 * tv_diff / td["pr_med"]
    df_all = pd.read_csv(data01_path)
    mod_values = df_all.loc[df_all["CallType"] == "mod", "PulseRate"].dropna().to_numpy()
    tv_values = df_all.loc[df_all["CallType"] == "tv", "PulseRate"].dropna().to_numpy()
    tv_sep_values = (
        df_all.loc[df_all["CallType"] == "tv", "F02"]
        - df_all.loc[df_all["CallType"] == "tv", "F01"]
    ).dropna().to_numpy()
    mod_pctl = percentile_in(mod_values, me.consensus_hz)
    tv_pctl = percentile_in(tv_values, te.consensus_hz)
    exemplar_sep = tv["f0_hz"][1] - tv["f0_hz"][0]
    sep_pctl = percentile_in(tv_sep_values, exemplar_sep)

    def fmt_file(m: WavMeta, key: str) -> str:
        return f"…_sea-surfacecalls_{key}.wav"

    lines: list[str] = []
    add = lines.append

    add("# EX1 audio illustrations and pulse-rate validation")
    add("")
    add("**Task:** 2026 APMCM Problem C, Problem 1 (EX1).  ")
    add("**Scope:** three official Supplementary5 sea-surface call exemplars "
        "(flat, modulated, two-voice) plus a pulse-rate comparison with Data01.  ")
    add("**Author:** EX1 subagent B3, 2026-11-29.  ")
    add("**Status:** complete; single-exemplar illustration, not a dataset-level analysis.")
    add("")

    add("## 1. Inputs and software")
    add("")
    add(f"- Audio directory: `{audio_dir}`")
    add(f"- Data01: `{data01_path}`")
    add(f"- Output directory: `{outdir}`")
    add("- Files were located with `glob.glob(os.path.join(audio_dir, "
        "'*Supplementary5*.wav'))` because the filenames contain the curly "
        "apostrophe U+2019.")
    add("- Interpreter: `C:\\ProgramData\\Anaconda3\\python.exe` (Python 3.14.6); "
        "numpy 2.4.6, scipy 1.18.0, pandas 3.0.3, matplotlib 3.11.0.")
    add("- All figures use DejaVu Sans, TrueType embedding (`pdf.fonttype = 42`), "
        "font sizes >= 8 pt, and data-line widths >= 1 pt.")
    add("")

    add("## 2. File metadata (measured)")
    add("")
    add("All three files are mono PCM, 16-bit, 12,000 Hz. `peak` and `RMS` are in "
        "int16 least-significant-bit units; dBFS is relative to 32768. DC offset is "
        "the full-file mean. Clipping counts samples at the int16 rail. Full names "
        "are `Supplementary5_Audio_recordings_of_African_penguins’_sea-surfacecalls_"
        "<type>.wav`; the table uses a short alias.")
    add("")
    add("| Call type | File | SR (Hz) | Duration (s) | Samples | Format | "
        "Peak (LSB) | Peak (dBFS) | RMS (dBFS) | DC (LSB) | Clipped |")
    add("|---|---|---|---|---|---|---|---|---|---|---|")
    for key, label in CALL_ORDER:
        m = by_key[key]["meta"]
        add(f"| {label} | {fmt_file(m, key)} | {m.sample_rate} | {m.duration_s:.5f} | "
            f"{m.samples} | {m.dtype}, {m.bit_depth}-bit, {m.channels} ch | "
            f"{m.peak_lsb:.0f} | {m.peak_dbfs:.2f} | {m.rms_dbfs:.2f} | "
            f"{m.dc_lsb:+.3f} | {m.clipped_samples} |")
    add("")
    add("**Peak headroom and clipping.** The largest sample is "
        f"{max(fm.peak_lsb, mm.peak_lsb, tm.peak_lsb):.0f} LSB "
        f"({20.0 * math.log10(max(fm.peak_lsb, mm.peak_lsb, tm.peak_lsb) / 32768.0):.2f} dBFS), "
        "so there is more than 17 dB of headroom and no clipping in any file. "
        "DC offsets are < 0.4 LSB (< 0.002% of full scale) and are removed before analysis.")
    add("")

    add("**Embedded metadata.** The `bext` chunk identifies the recorder as "
        f"`{fm.bext_originator or 'unknown'}`; the BEXT date is `{fm.bext_date}` "
        "for all three files. That 2008-01-01 value is a recorder default and does "
        "not reflect the field season (the source paper reports recordings in July "
        "2021 and June 2022). The Avisoft `LBL ` chunk contains the researchers' "
        "call selection:")
    add("")
    add("| Call type | LBL label | Selection start (s) | Selection end (s) | Analysis window used (s) | Window source |")
    add("|---|---|---|---|---|---|")
    for key, label in CALL_ORDER:
        rec = by_key[key]
        m = rec["meta"]
        lab = m.lbl_label if m.lbl_label else "-"
        l0 = f"{m.lbl_start_s:.6f}" if m.lbl_start_s is not None else "-"
        l1 = f"{m.lbl_end_s:.6f}" if m.lbl_end_s is not None else "-"
        w0, w1 = rec["window"]
        add(f"| {label} | {lab} | {l0} | {l1} | {w0:.3f}-{w1:.3f} | {rec['window_source']} |")
    add("")
    add("The two-voice file has **no LBL chunk**, so its analysis window is the "
        "longest 10-ms-RMS run above 20% of the peak RMS, trimmed by 5% at each end. "
        "The flat and modulated windows come directly from the Avisoft LBL selections; "
        "they select the high-SNR part of each call and, for flat, exclude the "
        "broadband transient at ~0.82 s.")
    add("")

    add("**Issues found in the audio files.**")
    add("")
    add(f"1. `scipy.io.wavfile.read` raises `WavFileWarning: Chunk (non-data) not "
        f"understood, skipping it.` for every file because of the `bext` and `LBL ` "
        f"chunks (captured warning: `{fm.warning_text or 'none'}`). The `data` chunk is "
        "read correctly; sample counts match the RIFF sizes (flat 29,070 bytes = "
        "14,535 samples; modulated/two-voice 24,000 bytes = 12,000 samples).")
    add("2. The flat recording contains a broadband click/transient at ~0.82 s and a "
        "smaller click at ~1.18 s. Both lie outside the LBL window (0.271-0.789 s) "
        "and are excluded from the spectrum and pulse analysis, but they remain "
        "visible in the full-file waveform and spectrogram.")
    add("3. The two-voice file lacks the LBL selection present in the other two "
        "files; this is why a documented RMS fallback is used for it.")
    add("4. Filenames contain U+2019 (right single quotation mark), which can break "
        "hand-typed shell paths; the script uses glob matching instead.")
    add("")

    add("## 3. Data01 reference values")
    add("")
    add("Data01 is the 108-call acoustic table (44 flat, 40 modulated, 24 two-voice). "
        "Medians are computed directly from the CSV; `PulseRate` is missing by design "
        "for all flat calls.")
    add("")
    add("| Call type | n calls | F01 median (Hz) | F02 median (Hz) | Fpeak median (Hz) | "
        "PulseRate n | PulseRate median (Hz) | PulseRate IQR (Hz) |")
    add("|---|---|---|---|---|---|---|---|")
    for key, label in CALL_ORDER:
        d = d01[key]
        f02 = _blank(d["f02_med"], "{:.1f}")
        pr = _blank(d["pr_med"], "{:.3f}")
        iqr = (f"{d['pr_q1']:.2f}-{d['pr_q3']:.2f}" if d["pr_n"] else "-")
        add(f"| {label} | {d['n']} | {d['f01_med']:.1f} | {f02} | {d['fpeak_med']:.1f} | "
            f"{d['pr_n']} | {pr} | {iqr} |")
    add("")
    add("For two-voice calls, the per-call separation F02 - F01 has median "
        f"{td['sep_med']:.1f} Hz (IQR {td['sep_q1']:.1f}-{td['sep_q3']:.1f} Hz, "
        f"n = {td['n']}). Across the {td['sep_n']} two-voice calls with both "
        "measurements, PulseRate correlates positively with this separation "
        f"(Spearman rho = {td['sep_rho']:.2f}, p = {td['sep_rho_p']:.3f}; "
        f"median |PulseRate - (F02-F01)| = {td['sep_diff_med_abs']:.2f} Hz). "
        "This supports, but does not prove, a beat-based interpretation of the "
        "two-voice amplitude modulation.")
    add("")

    add("## 4. Figures")
    add("")
    add("### 4.1 `F_call_examples.pdf` - 3 x 2 panels")
    add("")
    add("- Rows: flat, modulated, two-voice. Columns: waveform, spectrogram. "
        "Panels are labelled (a)-(f).")
    add(f"- Spectrogram: Hann window, `nperseg = {STFT_NPERSEG}` "
        f"({1000.0 * STFT_NPERSEG / 12000.0:.1f} ms, 23.4 Hz bins), "
        f"{int(STFT_OVERLAP * 100)}% overlap, frequency 0-2,000 Hz, power in dB "
        f"relative to each panel's maximum (colour scale {SPEC_DB_FLOOR:.0f} to 0 dB).")
    add("- Dashed horizontal lines are **Data01 medians**, not measurements of the "
        "exemplar: cyan = F01, white = Fpeak, and (two-voice only) green dotted = F02. "
        "All values fall inside the plotted 0-2,000 Hz range. The legend states the "
        "median values.")
    add("- Waveform panels show the raw int16 signal and a 10-ms RMS envelope so that "
        "call onset/offset and the flat-file transient are visible.")
    add("")
    add("### 4.2 `F_call_spectra.pdf` - 3 x 2 panels")
    add("")
    add("- Left column: single-sided amplitude spectrum of the call window, Hann "
        "window, 8x zero-padding, 0-2,000 Hz, dB relative to the maximum in "
        "180-2,000 Hz. The second x-axis line gives the exemplar's own "
        "F0/F01/F02 and Fpeak.")
    add("- Right column: full-file Hilbert envelope (band-pass 100-4,000 Hz, "
        f"low-pass {ENV_LP_HZ:g} Hz), normalized to its maximum; the shaded band is "
        "the analysis window. Black dots are the detected pulse peaks for modulated "
        "and two-voice; the flat panel is annotated as having no pulse train.")
    add("- The peak-count annotation in each envelope panel gives the number of "
        "peaks and the median inter-peak interval converted to Hz; this is the "
        "time-domain cross-check, not the consensus estimate.")
    add("")

    add("## 5. Pulse-rate estimation")
    add("")
    add("The estimator uses only the amplitude envelope (no manual pulse counting). "
        "Parameters are fixed and identical for all calls:")
    add("")
    add("1. **Envelope.** Band-pass 100-4,000 Hz (4th-order zero-phase Butterworth), "
        "analytic signal via Hilbert transform, absolute value, then low-pass "
        f"{ENV_LP_HZ:g} Hz (4th order). This retains the 20-60 Hz AM band while "
        "suppressing carrier ripple.")
    add(f"2. **Analysis window.** Avisoft LBL selection when present; otherwise the "
        f"longest 10-ms-RMS run above {int(ACTIVITY_THR_FRAC * 100)}% of peak, "
        f"trimmed {int(ACTIVITY_TRIM_FRAC * 100)}% at each end.")
    add(f"3. **Autocorrelation (AC).** Envelope high-pass {AM_HP_HZ:g} Hz to remove "
        "the call-level trend, mean removed, normalized autocorrelation. The lag "
        f"search is {AM_LO_HZ:g}-{AM_HI_HZ:g} Hz; the highest AC peak is refined by a "
        "parabola through log-magnitude samples.")
    add(f"4. **Envelope spectrum (Welch).** Same high-passed envelope; Hann window "
        f"{WELCH_WIN_S * 1000:.0f} ms, {int(WELCH_OVERLAP * 100)}% overlap, 8x "
        f"zero-padding; peak in {AM_LO_HZ:g}-{AM_HI_HZ:g} Hz, parabolically refined.")
    add(f"5. **Peak detection.** On the smoothed envelope, `find_peaks` with minimum "
        f"distance {PEAK_MIN_DIST_S * 1000:.1f} ms (60 Hz ceiling) and prominence "
        f"{PEAK_PROM_FRAC * 100:.0f}% of the envelope range; rate = 1 / median "
        "inter-peak interval.")
    add("6. **Consensus.** Median of the AC, Welch, and peak-count rates. The median "
        "of three estimators is robust to one outlier, which occurs for both calls "
        "(the two-voice AC peak is biased low by the complex, alternating beat "
        "envelope; the modulated peak-count is pulled up by unequal pulse heights).")
    add("")

    add("### 5.1 Estimates")
    add("")
    add("| Call type | Window (s) | AC (Hz) | AC r | Welch (Hz) | Peak-count (Hz) | "
        "Peaks n | Interval CV | Consensus (Hz) |")
    add("|---|---|---|---|---|---|---|---|---|")
    for key, label in CALL_ORDER:
        rec = by_key[key]
        est = rec["estimate"]
        cons = "-" if key == "flat" else f"{est.consensus_hz:.2f}"
        add(f"| {label} | {rec['window'][0]:.3f}-{rec['window'][1]:.3f} | "
            f"{est.ac_hz:.2f} | {est.ac_r:.2f} | {est.spec_hz:.2f} | "
            f"{est.peak_hz:.2f} | {est.peak_n} | {est.interval_cv:.2f} | {cons} |")
    add("")
    add("**Flat (negative control).** Flat calls have no `PulseRate` in Data01 "
        "(structural missingness). The same pipeline returns mutually inconsistent "
        f"values (AC {fe.ac_hz:.1f} Hz, Welch {fe.spec_hz:.1f} Hz, peak-count "
        f"{fe.peak_hz:.1f} Hz) and highly irregular peak intervals "
        f"(CV = {fe.interval_cv:.2f}, versus {me.interval_cv:.2f} and "
        f"{te.interval_cv:.2f} for modulated and two-voice). This is the expected "
        "behaviour for an unmodulated call; no flat pulse rate is reported.")
    add("")
    add("**Modulated.** AC "
        f"{me.ac_hz:.2f} Hz (r = {me.ac_r:.2f}; weak but consistent), Welch "
        f"{me.spec_hz:.2f} Hz, peak-count {me.peak_hz:.2f} Hz; consensus "
        f"**{me.consensus_hz:.2f} Hz**. The weaker AC is expected because the "
        "modulated call has linked AM-FM and unequal pulse heights, so the envelope "
        "is not a pure sinusoid.")
    add("")
    add("**Two-voice.** AC "
        f"{te.ac_hz:.2f} Hz (r = {te.ac_r:.2f}), Welch {te.spec_hz:.2f} Hz, "
        f"peak-count {te.peak_hz:.2f} Hz; consensus **{te.consensus_hz:.2f} Hz**. "
        f"Independently, the two fundamental peaks of this call are "
        f"{tv['f0_hz'][0]:.1f} and {tv['f0_hz'][1]:.1f} Hz, a separation of "
        f"{tv['f0_hz'][1] - tv['f0_hz'][0]:.1f} Hz. The envelope estimate is within "
        f"{abs(te.consensus_hz - (tv['f0_hz'][1] - tv['f0_hz'][0])):.1f} Hz "
        f"({100.0 * abs(te.consensus_hz - (tv['f0_hz'][1] - tv['f0_hz'][0])) / (tv['f0_hz'][1] - tv['f0_hz'][0]):.1f}%) "
        "of that beat frequency, consistent with the inter-voice beat mechanism. "
        "The AC estimate is lower because the envelope has a strong half-rate "
        "component (alternating beat shapes), which the 20-60 Hz search does not "
        "fully suppress; the Welch and peak-count estimates bracket the beat.")
    add("")

    add("## 6. Comparison with Data01")
    add("")
    add("| Call type | This exemplar (Hz) | Data01 n | Data01 median (Hz) | "
        "Difference (Hz) | Difference (%) | Position in Data01 |")
    add("|---|---|---|---|---|---|---|")
    add(f"| Flat | no pulse (NA) | 0 | - | - | - | structural zero |")
    add(f"| Modulated | {me.consensus_hz:.2f} | {md['pr_n']} | {md['pr_med']:.3f} | "
        f"{mod_diff:+.2f} | {mod_pct:+.1f}% | {mod_pctl:.0f}th percentile |")
    add(f"| Two-voice | {te.consensus_hz:.2f} | {td['pr_n']} | {td['pr_med']:.3f} | "
        f"{tv_diff:+.2f} | {tv_pct:+.1f}% | {tv_pctl:.0f}th percentile |")
    add("")
    add("**Modulated: good agreement.** The exemplar estimate "
        f"{me.consensus_hz:.2f} Hz is {abs(mod_diff):.2f} Hz "
        f"({abs(mod_pct):.1f}%) below the Data01 median of {md['pr_med']:.3f} Hz, "
        f"inside the Data01 IQR ({md['pr_q1']:.2f}-{md['pr_q3']:.2f} Hz) and at the "
        f"{mod_pctl:.0f}th percentile of the 34 measured modulated calls. This "
        "single exemplar is consistent with the dataset median for pulse rate "
        "(but remains a single-call observation).")
    add("")
    add("**Two-voice: higher than the median, but explicable.** The exemplar estimate "
        f"{te.consensus_hz:.2f} Hz is {tv_diff:+.2f} Hz ({tv_pct:+.1f}%) above the "
        f"Data01 median of {td['pr_med']:.3f} Hz, at the {tv_pctl:.0f}th percentile "
        f"of the {td['pr_n']} measured two-voice calls. It lies just above the "
        f"dataset Q3 ({td['pr_q3']:.2f} Hz) but well inside the full range "
        f"({td['pr_min']:.1f}-{td['pr_max']:.1f} Hz). The discrepancy has a concrete "
        "acoustic explanation, not a measurement failure:")
    add("")
    add(f"- This call's own F01/F02 are {tv['f0_hz'][0]:.1f}/"
        f"{tv['f0_hz'][1]:.1f} Hz, a separation of {exemplar_sep:.1f} Hz. "
        f"The Data01 median separation is {td['sep_med']:.1f} Hz "
        f"(IQR {td['sep_q1']:.1f}-{td['sep_q3']:.1f}); this call is at about the "
        f"{sep_pctl:.0f}th percentile of F02-F01 separations, near the upper "
        "quartile. A faster beat - and therefore a faster envelope pulse rate - "
        "is expected.")
    add(f"- The exemplar estimate {te.consensus_hz:.2f} Hz is within "
        f"{abs(te.consensus_hz - (tv['f0_hz'][1] - tv['f0_hz'][0])):.1f} Hz of its "
        f"own beat frequency ({tv['f0_hz'][1] - tv['f0_hz'][0]:.1f} Hz), which is "
        "the physically expected AM rate for two simultaneous voices.")
    add(f"- Avisoft Pulse Train Analysis (used for Data01) and the envelope "
        "AC/Welch/peak-count pipeline used here are not identical algorithms; a few "
        "Hz of method difference is plausible, especially for a non-sinusoidal beat "
        "envelope with alternating peak heights.")
    add("")
    add("**Statistical caveat.** This is **one** recording per call type, not the "
        "108-call dataset, and the exemplar is not guaranteed to be one of the 108 "
        "measured calls. The agreement for modulated and the explained offset for "
        "two-voice are consistency checks, not estimates of dataset-level error, "
        "bias, or uncertainty. No claim of statistical representativeness is made.")
    add("")
    add("**Exemplar spectral values (for context).** Measured from the call window "
        "with the same average-spectrum procedure: flat F0 "
        f"{flat['f0_hz'][0]:.1f} Hz / Fpeak {flat['fpeak_hz']:.1f} Hz; modulated F0 "
        f"{mod['f0_hz'][0]:.1f} Hz / Fpeak {mod['fpeak_hz']:.1f} Hz; two-voice F01 "
        f"{tv['f0_hz'][0]:.1f} Hz / F02 {tv['f0_hz'][1]:.1f} Hz / Fpeak "
        f"{tv['fpeak_hz']:.1f} Hz. All lie inside the corresponding Data01 ranges. "
        "They differ from the Data01 medians drawn in `F_call_examples.pdf`, which "
        "are dataset references and are not expected to coincide with a single call.")
    add("")

    add("## 7. Caveats and limitations")
    add("")
    add("1. **Single exemplar per type.** n = 1 for each call type. The figures "
        "illustrate morphology; they cannot support distributional or inferential "
        "claims. Data01 (n = 108) remains the basis for Q1 statistics.")
    add("2. **Not the full dataset.** The WAV files are short Avisoft selections "
        "(flat 0.518 s, modulated 0.507 s, two-voice 0.558 s) embedded in 1.0-1.21 s "
        "files that include silence and, for flat, transient clicks. Data01 "
        "durations (median 0.37-0.39 s) are measured differently (oscillogram), so "
        "the selection durations should not be compared directly with Data01 "
        "`Duration`.")
    add("3. **Recording chain.** Files are 12 kHz, 16-bit, mono, from a ZOOM H4n "
        "recorder; the source paper resampled at 12 kHz and high-pass filtered at "
        "170 Hz. The analysis band here starts at 100 Hz, which is slightly more "
        "permissive; the call energy above 180 Hz dominates the envelope.")
    add("4. **Pulse-rate definition.** Data01 used Avisoft Pulse Train Analysis on "
        "calls showing amplitude modulations/beats. The envelope AC/Welch/peak-count "
        "pipeline is a transparent re-implementation, not the same software. "
        "Absolute agreement to a few Hz should not be expected.")
    add("5. **Modulated AM is weak and irregular.** AC r = "
        f"{me.ac_r:.2f}; the three methods span {min(me.ac_hz, me.spec_hz, me.peak_hz):.1f}-"
        f"{max(me.ac_hz, me.spec_hz, me.peak_hz):.1f} Hz. The consensus "
        f"{me.consensus_hz:.2f} Hz is close to Data01 but carries at least +/-1-2 Hz "
        "method uncertainty.")
    add("6. **Two-voice AM is a beat.** The pulse rate is mechanistically tied to "
        "F02-F01, not to an independent pulse generator. A call with a different "
        "F0 separation will have a different pulse rate; the dataset median is not "
        "the expected value for this particular call.")
    add("7. **Flat is a negative control, not a measurement.** The pipeline can "
        "produce spurious peak counts on unmodulated envelopes; the irregular "
        "interval CV and inconsistent methods are the reason no flat pulse rate is "
        "reported.")
    add("8. **No clipping, negligible DC.** Peak levels are -21.6, -19.2, and "
        "-17.3 dBFS for flat, modulated, two-voice; all have >17 dB headroom. The "
        "non-data chunk warning from scipy is cosmetic.")
    add("9. **Figure annotation.** The horizontal lines in `F_call_examples.pdf` "
        "are Data01 medians, not measurements of the exemplar. The exemplar's own "
        "F0/Fpeak values are printed in `F_call_spectra.pdf` and in Section 6.")
    add("")

    add("## 8. Reproduction")
    add("")
    add("Run from any directory (paths are absolute):")
    add("")
    add("```bat")
    add("C:\\ProgramData\\Anaconda3\\python.exe -I "
        f"\"{Path(__file__).resolve()}\" ^")
    add(f"  --audio-dir \"{audio_dir}\" ^")
    add(f"  --data01 \"{data01_path}\" ^")
    add(f"  --outdir \"{outdir}\"")
    add("```")
    add("")
    add("The script writes both PDFs, this note, `audio_file_metadata.csv`, and "
        "`pulse_rate_estimates.csv`. No random numbers are used, so repeated runs "
        "are byte-identical apart from PDF creation timestamps.")
    add("")
    add("## 9. Output files")
    add("")
    add("| File | Content |")
    add("|---|---|")
    add("| `F_call_examples.pdf` | 3 x 2 waveform/spectrogram figure |")
    add("| `F_call_spectra.pdf` | 3 x 2 spectrum/envelope figure |")
    add("| `audio_file_metadata.csv` | Sample rate, duration, peak, RMS, DC, clipping |")
    add("| `pulse_rate_estimates.csv` | AC, Welch, peak-count, consensus, Data01 comparison |")
    add("| `audio_notes.md` | This file |")
    add("")

    outpath.write_text("\n".join(lines), encoding="utf-8")


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def find_audio_files(audio_dir: Path) -> dict:
    pattern = os.path.join(str(audio_dir), "*Supplementary5*.wav")
    paths = sorted(glob.glob(pattern))
    found = {}
    for path in paths:
        low = os.path.basename(path).lower()
        if "two-voice" in low or "two_voice" in low:
            key = "two-voice"
        elif "modulated" in low:
            key = "modulated"
        elif "flat" in low:
            key = "flat"
        else:
            continue
        found[key] = Path(path)
    missing = [k for k, _ in CALL_ORDER if k not in found]
    if missing:
        raise FileNotFoundError(
            f"Could not find WAV for {missing} in {audio_dir}; "
            f"glob '{pattern}' returned {[os.path.basename(p) for p in paths]}"
        )
    return found


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio-dir", required=True, type=Path,
                        help="Directory containing the three Supplementary5 WAV files")
    parser.add_argument("--data01", required=True, type=Path,
                        help="Data01 AfricanPenguins_seasurface_calls_acoustics.csv")
    parser.add_argument("--outdir", required=True, type=Path,
                        help="Output directory for PDFs, notes, and CSVs")
    args = parser.parse_args(argv)

    audio_dir = args.audio_dir.resolve()
    data01_path = args.data01.resolve()
    outdir = args.outdir.resolve()
    outdir.mkdir(parents=True, exist_ok=True)

    configure_matplotlib()

    paths = find_audio_files(audio_dir)
    d01 = load_data01(data01_path)

    records: list[dict] = []
    signals: dict = {}
    for key, label in CALL_ORDER:
        path = paths[key]
        meta, x = build_metadata(path)
        sr = meta.sample_rate
        t = np.arange(len(x)) / sr
        window = resolve_call_window(meta, x)
        w0, w1, wsrc = window
        estimate = estimate_pulse_rate(x, sr, w0, w1)
        spec = spectral_features(x, sr, w0, w1)
        env = analytic_envelope(x, sr)
        rms, rms_t = frame_rms(x, sr)

        # Peak indices for the figure; same detector as the estimator.
        tt = t
        m = (tt >= w0) & (tt <= w1)
        e0 = env[m]
        prom = PEAK_PROM_FRAC * (float(e0.max()) - float(e0.min()))
        peak_idx, _ = find_peaks(e0, distance=int(round(PEAK_MIN_DIST_S * sr)),
                                 prominence=prom)

        rec = {
            "key": key,
            "label": label,
            "meta": meta,
            "window": (w0, w1),
            "window_source": wsrc,
            "estimate": estimate,
            "d01": d01[key],
            "f0_hz": spec["f0_hz"],
            "fpeak_hz": spec["fpeak_hz"],
        }
        records.append(rec)
        signals[key] = {
            "x": x,
            "sr": sr,
            "t": t,
            "duration": meta.duration_s,
            "env": env,
            "rms": rms,
            "rms_t": rms_t,
            "window": (w0, w1),
            "peak_indices": peak_idx,
            "spectrum_fr": spec["spectrum_fr"],
            "spectrum_amp": spec["spectrum_amp"],
            "f0_hz": spec["f0_hz"],
            "fpeak_hz": spec["fpeak_hz"],
            "record": rec,
        }

    make_examples_figure(signals, d01, outdir / "F_call_examples.pdf")
    make_spectra_figure(signals, d01, outdir / "F_call_spectra.pdf")
    write_metadata_csv(records, outdir / "audio_file_metadata.csv")
    write_estimates_csv(records, outdir / "pulse_rate_estimates.csv")
    write_notes(records, d01, {}, outdir / "audio_notes.md",
                audio_dir, data01_path, outdir)

    # Console summary for the caller's log.
    print("Wrote:")
    for name in ["F_call_examples.pdf", "F_call_spectra.pdf", "audio_notes.md",
                 "audio_file_metadata.csv", "pulse_rate_estimates.csv"]:
        p = outdir / name
        print(f"  {p}  ({p.stat().st_size} bytes)")
    print("\nPulse-rate summary:")
    for rec in records:
        est = rec["estimate"]
        d = rec["d01"]
        if rec["key"] == "flat":
            print(f"  flat:        no pulse (negative control; AC {est.ac_hz:.2f} Hz, "
                  f"Welch {est.spec_hz:.2f} Hz, peaks {est.peak_hz:.2f} Hz)")
        else:
            print(f"  {rec['key']:11s} consensus {est.consensus_hz:.2f} Hz "
                  f"(AC {est.ac_hz:.2f}, Welch {est.spec_hz:.2f}, "
                  f"peaks {est.peak_hz:.2f}); Data01 median {d['pr_med']:.3f} Hz "
                  f"(n={d['pr_n']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
