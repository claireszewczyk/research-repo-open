# W2 4 orca dialects — a human brain model as a killer-whale ecotype detector

Wave 2, idea scout #4. Run on 16 Dec 2026 in one cloud session (4 CPUs, 16 GB, CPU only, $0 GPU). Non-commercial research only (UBM weights CC BY-NC 4.0; DORI audio CC BY-NC-SA 4.0).

**Verdict: KILLED.** UBM separates resident / transient / offshore calls within a site above chance (0.606) and above scrambled weights (0.53–0.56), but a duration+pitch twin nearly matches it (0.594) and recorder identity leaks into within-site contrasts. The bioacoustic HAND features beat UBM (0.638, primary test null), and UBM adds nothing to HAND. The Orcasound transfer is uninformative, because resident and background segments come from different hydrophones. **Another round: no.**

## Read in this order
1. `verdict.md`: one paragraph.
2. `dinner_version.md`: plain English.
3. `docs/results.md`: every number, kill tests, and the danger-ranked list of weird things.
4. `docs/preregistration.md` and `docs/00_hashes.txt` (SHA-256 written before any audio was downloaded), `docs/premortem.md` (boring twins and the 5 ranked failure modes), `docs/deviations.md` (D0–D10, each marked before or after results).

## What was done
- **Primary:** `ivangtorre/dclde2027-cuts` (CC BY 4.0). 9,128 clips subsampled with a fixed rule (≤60 per day, ≤400 per site×ecotype). Ecotypes: R = SRKW+NRKW+SAR, T = TKW, O = OKW. Everything resampled to 16 kHz.
- **Input route (pre-registered):** 16 log-spaced band envelopes (250–7,800 Hz, 5-ms frames) used as 16 EEG channels, in 2-s windows, so the processor's 50/60 Hz notch only touches envelope modulation, never audio frequency. Windows were concatenated in a label-blind random order before the processor, because the processor robust-scales over the whole recording and needs ≥33 s.
- **Arms:** UBM (frozen small/eeg encoder, token mean+SD), PERM (3 seeds), HAND (≈135 bioacoustic features: YIN f0 and peak-frequency contours, duration, bandwidth/centroid/roll-off/flatness, 20 MFCC means/SDs/deltas, energy envelope and modulation, band levels, SNR), UBM+HAND, and TWIN-FD (duration plus two pitch medians).
- **Splits:** leave-one-provider-out, so provider, site and day are never on both sides. The metric is computed only within sites holding two ecotypes (18 cells). The shuffled-label null (200 reps) permutes labels at day level within site. Holm correction over 5 tests.
- **Second dataset:** `DORI-SRKW/DORI-Orcasound` (CC BY-NC-SA 4.0), 1,100 human-labelled segments. Trained only on DCLDE, with DCLDE's own OrcaSound provider excluded because it uses the same hydrophones.

## Folder
- `code/`: `run_all.sh` (the single rerun script), `select.py`, `fetch.py`, `build_features.py`, `embed.py`, `analysis.py`, `orca_common.py`.
- `results/`: `summary.json` (every pre-registered number), `primary_per_cell.csv`, `primary_cells.csv`, `k2_within_day.csv`, `null_distributions.csv` (+ `.npy`), `pred_*.npz` (out-of-provider probabilities per arm), `exploratory_posthoc.json` (post hoc, flagged), `dclde_sample.csv`, `dori_segments.csv`, `sample_counts.csv`.
- No audio and no audio-derived arrays are included. DORI is ShareAlike, and everything can be re-downloaded.

## Rerun
`bash code/run_all.sh /path/to/data` takes about 1.5 h on 4 CPUs. It needs `huggingface.co` and PyPI. Run encoders one at a time: three in parallel thrashed the CPUs about 40×.

## Environment notes for the next session
- Both datasets were reachable on Hugging Face. Anonymous DCLDE downloads hit HTTP 429 after about 6k files; the retries handled it, but the download slowed to about 10 files/s.
- No blocked host was needed.
- The UBM processor: RobustScaler per channel over the whole recording, clamp ±20, FIR band-pass 0.1–75 Hz (33-s high-pass, so recordings must be ≥33 s), and a 50/60 Hz notch.
- pandas 3's `groupby().apply()` drops the grouping column (D5).

## By-hand checklist (optional, nothing blocks this verdict)
- [ ] Get a free Hugging Face token (read-only) to avoid anonymous-download throttling.
- [ ] Confirm from NOAA's DCLDE 2027 documentation that `SAR` means Southern Alaska Resident. It doesn't affect the within-site metric.
- [ ] If anyone wants a fair Orcasound detector test, ask the DORI authors whether "no species" segments are confirmed negatives, and draw resident and background segments from the same hydrophone-days.
- [ ] Round 1's zip wasn't unpacked here (D0). Its shared code was read from Drive's standalone copies instead.
