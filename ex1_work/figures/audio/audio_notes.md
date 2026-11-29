# EX1 audio illustrations and pulse-rate validation

**Task:** 2026 APMCM Problem C, Problem 1 (EX1).  
**Scope:** three official Supplementary5 sea-surface call exemplars (flat, modulated, two-voice) plus a pulse-rate comparison with Data01.  
**Author:** EX1 subagent B3, 2026-11-29.  
**Status:** complete; single-exemplar illustration, not a dataset-level analysis.

## 1. Inputs and software

- Audio directory: `C:\Users\admin\Desktop\亚太杯\题目\2026 APMCM Problem C\date`
- Data01: `C:\Users\admin\Desktop\亚太杯\math\2026APMCM_C_Q1Q3\data\raw\Data01_AfricanPenguins_seasurface_calls_acoustics.csv`
- Output directory: `C:\Users\admin\Desktop\亚太杯\math\ex1_work\figures\audio`
- Files were located with `glob.glob(os.path.join(audio_dir, '*Supplementary5*.wav'))` because the filenames contain the curly apostrophe U+2019.
- Interpreter: `C:\ProgramData\Anaconda3\python.exe` (Python 3.14.6); numpy 2.4.6, scipy 1.18.0, pandas 3.0.3, matplotlib 3.11.0.
- All figures use DejaVu Sans, TrueType embedding (`pdf.fonttype = 42`), font sizes >= 8 pt, and data-line widths >= 1 pt.

## 2. File metadata (measured)

All three files are mono PCM, 16-bit, 12,000 Hz. `peak` and `RMS` are in int16 least-significant-bit units; dBFS is relative to 32768. DC offset is the full-file mean. Clipping counts samples at the int16 rail. Full names are `Supplementary5_Audio_recordings_of_African_penguins’_sea-surfacecalls_<type>.wav`; the table uses a short alias.

| Call type | File | SR (Hz) | Duration (s) | Samples | Format | Peak (LSB) | Peak (dBFS) | RMS (dBFS) | DC (LSB) | Clipped |
|---|---|---|---|---|---|---|---|---|---|---|
| Flat | …_sea-surfacecalls_flat.wav | 12000 | 1.21125 | 14535 | int16, 16-bit, 1 ch | 2714 | -21.64 | -33.89 | -0.083 | 0 |
| Modulated | …_sea-surfacecalls_modulated.wav | 12000 | 1.00000 | 12000 | int16, 16-bit, 1 ch | 3611 | -19.16 | -31.81 | -0.054 | 0 |
| Two-voice | …_sea-surfacecalls_two-voice.wav | 12000 | 1.00000 | 12000 | int16, 16-bit, 1 ch | 4457 | -17.33 | -29.19 | +0.350 | 0 |

**Peak headroom and clipping.** The largest sample is 4457 LSB (-17.33 dBFS), so there is more than 17 dB of headroom and no clipping in any file. DC offsets are < 0.4 LSB (< 0.002% of full scale) and are removed before analysis.

**Embedded metadata.** The `bext` chunk identifies the recorder as `ZOOM Handy Recorder H4n`; the BEXT date is `2008-01-01` for all three files. That 2008-01-01 value is a recorder default and does not reflect the field season (the source paper reports recordings in July 2021 and June 2022). The Avisoft `LBL ` chunk contains the researchers' call selection:

| Call type | LBL label | Selection start (s) | Selection end (s) | Analysis window used (s) | Window source |
|---|---|---|---|---|---|
| Flat | call_flat | 0.270832 | 0.789333 | 0.271-0.789 | Avisoft LBL selection |
| Modulated | call_mod | 0.269920 | 0.777000 | 0.270-0.777 | Avisoft LBL selection |
| Two-voice | - | - | - | 0.231-0.789 | 20% RMS activity fallback (no LBL chunk) |

The two-voice file has **no LBL chunk**, so its analysis window is the longest 10-ms-RMS run above 20% of the peak RMS, trimmed by 5% at each end. The flat and modulated windows come directly from the Avisoft LBL selections; they select the high-SNR part of each call and, for flat, exclude the broadband transient at ~0.82 s.

**Issues found in the audio files.**

1. `scipy.io.wavfile.read` raises `WavFileWarning: Chunk (non-data) not understood, skipping it.` for every file because of the `bext` and `LBL ` chunks (captured warning: `Chunk (non-data) not understood, skipping it.`). The `data` chunk is read correctly; sample counts match the RIFF sizes (flat 29,070 bytes = 14,535 samples; modulated/two-voice 24,000 bytes = 12,000 samples).
2. The flat recording contains a broadband click/transient at ~0.82 s and a smaller click at ~1.18 s. Both lie outside the LBL window (0.271-0.789 s) and are excluded from the spectrum and pulse analysis, but they remain visible in the full-file waveform and spectrogram.
3. The two-voice file lacks the LBL selection present in the other two files; this is why a documented RMS fallback is used for it.
4. Filenames contain U+2019 (right single quotation mark), which can break hand-typed shell paths; the script uses glob matching instead.

## 3. Data01 reference values

Data01 is the 108-call acoustic table (44 flat, 40 modulated, 24 two-voice). Medians are computed directly from the CSV; `PulseRate` is missing by design for all flat calls.

| Call type | n calls | F01 median (Hz) | F02 median (Hz) | Fpeak median (Hz) | PulseRate n | PulseRate median (Hz) | PulseRate IQR (Hz) |
|---|---|---|---|---|---|---|---|
| Flat | 44 | 298.0 | - | 916.0 | 0 | - | - |
| Modulated | 40 | 287.0 | - | 831.0 | 34 | 28.358 | 21.72-35.73 |
| Two-voice | 24 | 274.5 | 303.5 | 829.5 | 20 | 31.072 | 27.46-35.27 |

For two-voice calls, the per-call separation F02 - F01 has median 29.5 Hz (IQR 26.5-36.8 Hz, n = 24). Across the 20 two-voice calls with both measurements, PulseRate correlates positively with this separation (Spearman rho = 0.47, p = 0.036; median |PulseRate - (F02-F01)| = 3.88 Hz). This supports, but does not prove, a beat-based interpretation of the two-voice amplitude modulation.

## 4. Figures

### 4.1 `F_call_examples.pdf` - 3 x 2 panels

- Rows: flat, modulated, two-voice. Columns: waveform, spectrogram. Panels are labelled (a)-(f).
- Spectrogram: Hann window, `nperseg = 512` (42.7 ms, 23.4 Hz bins), 75% overlap, frequency 0-2,000 Hz, power in dB relative to each panel's maximum (colour scale -55 to 0 dB).
- Dashed horizontal lines are **Data01 medians**, not measurements of the exemplar: cyan = F01, white = Fpeak, and (two-voice only) green dotted = F02. All values fall inside the plotted 0-2,000 Hz range. The legend states the median values.
- Waveform panels show the raw int16 signal and a 10-ms RMS envelope so that call onset/offset and the flat-file transient are visible.

### 4.2 `F_call_spectra.pdf` - 3 x 2 panels

- Left column: single-sided amplitude spectrum of the call window, Hann window, 8x zero-padding, 0-2,000 Hz, dB relative to the maximum in 180-2,000 Hz. The second x-axis line gives the exemplar's own F0/F01/F02 and Fpeak.
- Right column: full-file Hilbert envelope (band-pass 100-4,000 Hz, low-pass 60 Hz), normalized to its maximum; the shaded band is the analysis window. Black dots are the detected pulse peaks for modulated and two-voice; the flat panel is annotated as having no pulse train.
- The peak-count annotation in each envelope panel gives the number of peaks and the median inter-peak interval converted to Hz; this is the time-domain cross-check, not the consensus estimate.

## 5. Pulse-rate estimation

The estimator uses only the amplitude envelope (no manual pulse counting). Parameters are fixed and identical for all calls:

1. **Envelope.** Band-pass 100-4,000 Hz (4th-order zero-phase Butterworth), analytic signal via Hilbert transform, absolute value, then low-pass 60 Hz (4th order). This retains the 20-60 Hz AM band while suppressing carrier ripple.
2. **Analysis window.** Avisoft LBL selection when present; otherwise the longest 10-ms-RMS run above 20% of peak, trimmed 5% at each end.
3. **Autocorrelation (AC).** Envelope high-pass 10 Hz to remove the call-level trend, mean removed, normalized autocorrelation. The lag search is 20-60 Hz; the highest AC peak is refined by a parabola through log-magnitude samples.
4. **Envelope spectrum (Welch).** Same high-passed envelope; Hann window 256 ms, 75% overlap, 8x zero-padding; peak in 20-60 Hz, parabolically refined.
5. **Peak detection.** On the smoothed envelope, `find_peaks` with minimum distance 16.7 ms (60 Hz ceiling) and prominence 3% of the envelope range; rate = 1 / median inter-peak interval.
6. **Consensus.** Median of the AC, Welch, and peak-count rates. The median of three estimators is robust to one outlier, which occurs for both calls (the two-voice AC peak is biased low by the complex, alternating beat envelope; the modulated peak-count is pulled up by unequal pulse heights).

### 5.1 Estimates

| Call type | Window (s) | AC (Hz) | AC r | Welch (Hz) | Peak-count (Hz) | Peaks n | Interval CV | Consensus (Hz) |
|---|---|---|---|---|---|---|---|---|
| Flat | 0.271-0.789 | 25.07 | 0.22 | 22.89 | 30.46 | 11 | 0.58 | - |
| Modulated | 0.270-0.777 | 27.49 | 0.13 | 27.72 | 31.37 | 13 | 0.29 | 27.72 |
| Two-voice | 0.231-0.789 | 33.20 | 0.41 | 38.78 | 35.82 | 18 | 0.27 | 35.82 |

**Flat (negative control).** Flat calls have no `PulseRate` in Data01 (structural missingness). The same pipeline returns mutually inconsistent values (AC 25.1 Hz, Welch 22.9 Hz, peak-count 30.5 Hz) and highly irregular peak intervals (CV = 0.58, versus 0.29 and 0.27 for modulated and two-voice). This is the expected behaviour for an unmodulated call; no flat pulse rate is reported.

**Modulated.** AC 27.49 Hz (r = 0.13; weak but consistent), Welch 27.72 Hz, peak-count 31.37 Hz; consensus **27.72 Hz**. The weaker AC is expected because the modulated call has linked AM-FM and unequal pulse heights, so the envelope is not a pure sinusoid.

**Two-voice.** AC 33.20 Hz (r = 0.41), Welch 38.78 Hz, peak-count 35.82 Hz; consensus **35.82 Hz**. Independently, the two fundamental peaks of this call are 282.3 and 318.5 Hz, a separation of 36.1 Hz. The envelope estimate is within 0.3 Hz (0.8%) of that beat frequency, consistent with the inter-voice beat mechanism. The AC estimate is lower because the envelope has a strong half-rate component (alternating beat shapes), which the 20-60 Hz search does not fully suppress; the Welch and peak-count estimates bracket the beat.

## 6. Comparison with Data01

| Call type | This exemplar (Hz) | Data01 n | Data01 median (Hz) | Difference (Hz) | Difference (%) | Position in Data01 |
|---|---|---|---|---|---|---|
| Flat | no pulse (NA) | 0 | - | - | - | structural zero |
| Modulated | 27.72 | 34 | 28.358 | -0.63 | -2.2% | 47th percentile |
| Two-voice | 35.82 | 20 | 31.072 | +4.75 | +15.3% | 75th percentile |

**Modulated: good agreement.** The exemplar estimate 27.72 Hz is 0.63 Hz (2.2%) below the Data01 median of 28.358 Hz, inside the Data01 IQR (21.72-35.73 Hz) and at the 47th percentile of the 34 measured modulated calls. This single exemplar is consistent with the dataset median for pulse rate (but remains a single-call observation).

**Two-voice: higher than the median, but explicable.** The exemplar estimate 35.82 Hz is +4.75 Hz (+15.3%) above the Data01 median of 31.072 Hz, at the 75th percentile of the 20 measured two-voice calls. It lies just above the dataset Q3 (35.27 Hz) but well inside the full range (17.6-60.0 Hz). The discrepancy has a concrete acoustic explanation, not a measurement failure:

- This call's own F01/F02 are 282.3/318.5 Hz, a separation of 36.1 Hz. The Data01 median separation is 29.5 Hz (IQR 26.5-36.8); this call is at about the 75th percentile of F02-F01 separations, near the upper quartile. A faster beat - and therefore a faster envelope pulse rate - is expected.
- The exemplar estimate 35.82 Hz is within 0.3 Hz of its own beat frequency (36.1 Hz), which is the physically expected AM rate for two simultaneous voices.
- Avisoft Pulse Train Analysis (used for Data01) and the envelope AC/Welch/peak-count pipeline used here are not identical algorithms; a few Hz of method difference is plausible, especially for a non-sinusoidal beat envelope with alternating peak heights.

**Statistical caveat.** This is **one** recording per call type, not the 108-call dataset, and the exemplar is not guaranteed to be one of the 108 measured calls. The agreement for modulated and the explained offset for two-voice are consistency checks, not estimates of dataset-level error, bias, or uncertainty. No claim of statistical representativeness is made.

**Exemplar spectral values (for context).** Measured from the call window with the same average-spectrum procedure: flat F0 325.6 Hz / Fpeak 978.4 Hz; modulated F0 256.6 Hz / Fpeak 792.4 Hz; two-voice F01 282.3 Hz / F02 318.5 Hz / Fpeak 845.3 Hz. All lie inside the corresponding Data01 ranges. They differ from the Data01 medians drawn in `F_call_examples.pdf`, which are dataset references and are not expected to coincide with a single call.

## 7. Caveats and limitations

1. **Single exemplar per type.** n = 1 for each call type. The figures illustrate morphology; they cannot support distributional or inferential claims. Data01 (n = 108) remains the basis for Q1 statistics.
2. **Not the full dataset.** The WAV files are short Avisoft selections (flat 0.518 s, modulated 0.507 s, two-voice 0.558 s) embedded in 1.0-1.21 s files that include silence and, for flat, transient clicks. Data01 durations (median 0.37-0.39 s) are measured differently (oscillogram), so the selection durations should not be compared directly with Data01 `Duration`.
3. **Recording chain.** Files are 12 kHz, 16-bit, mono, from a ZOOM H4n recorder; the source paper resampled at 12 kHz and high-pass filtered at 170 Hz. The analysis band here starts at 100 Hz, which is slightly more permissive; the call energy above 180 Hz dominates the envelope.
4. **Pulse-rate definition.** Data01 used Avisoft Pulse Train Analysis on calls showing amplitude modulations/beats. The envelope AC/Welch/peak-count pipeline is a transparent re-implementation, not the same software. Absolute agreement to a few Hz should not be expected.
5. **Modulated AM is weak and irregular.** AC r = 0.13; the three methods span 27.5-31.4 Hz. The consensus 27.72 Hz is close to Data01 but carries at least +/-1-2 Hz method uncertainty.
6. **Two-voice AM is a beat.** The pulse rate is mechanistically tied to F02-F01, not to an independent pulse generator. A call with a different F0 separation will have a different pulse rate; the dataset median is not the expected value for this particular call.
7. **Flat is a negative control, not a measurement.** The pipeline can produce spurious peak counts on unmodulated envelopes; the irregular interval CV and inconsistent methods are the reason no flat pulse rate is reported.
8. **No clipping, negligible DC.** Peak levels are -21.6, -19.2, and -17.3 dBFS for flat, modulated, two-voice; all have >17 dB headroom. The non-data chunk warning from scipy is cosmetic.
9. **Figure annotation.** The horizontal lines in `F_call_examples.pdf` are Data01 medians, not measurements of the exemplar. The exemplar's own F0/Fpeak values are printed in `F_call_spectra.pdf` and in Section 6.

## 8. Reproduction

Run from any directory (paths are absolute):

```bat
C:\ProgramData\Anaconda3\python.exe -I "C:\Users\admin\Desktop\亚太杯\math\ex1_work\scripts\audio_figures.py" ^
  --audio-dir "C:\Users\admin\Desktop\亚太杯\题目\2026 APMCM Problem C\date" ^
  --data01 "C:\Users\admin\Desktop\亚太杯\math\2026APMCM_C_Q1Q3\data\raw\Data01_AfricanPenguins_seasurface_calls_acoustics.csv" ^
  --outdir "C:\Users\admin\Desktop\亚太杯\math\ex1_work\figures\audio"
```

The script writes both PDFs, this note, `audio_file_metadata.csv`, and `pulse_rate_estimates.csv`. No random numbers are used, so repeated runs are byte-identical apart from PDF creation timestamps.

## 9. Output files

| File | Content |
|---|---|
| `F_call_examples.pdf` | 3 x 2 waveform/spectrogram figure |
| `F_call_spectra.pdf` | 3 x 2 spectrum/envelope figure |
| `audio_file_metadata.csv` | Sample rate, duration, peak, RMS, DC, clipping |
| `pulse_rate_estimates.csv` | AC, Welch, peak-count, consensus, Data01 comparison |
| `audio_notes.md` | This file |
