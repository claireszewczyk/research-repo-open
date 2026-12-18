# Methods as run

Container: 4 CPUs, 16 GB RAM, no GPU. Python 3.13 venv; torch 2.15 from PyPI (the CPU wheel index is blocked), universal-brain 0.1.1, mne 1.13, scikit-learn 1.10. Encoder `small`, device `eeg`, frozen.

## Pipeline (code/)

1. `extract.py`: streams one year file at a time and keeps P-5 s..P+3 s (800 samples at 100 Hz) for every trace that passes inclusion (P pick, >=5 s pre-P, distance <=150 km, Z snr >=2, velocity family HH/BH/EH/EL, unit 1e-6 m/s). The year file is deleted afterwards (`run_extract.sh`).
2. `embed.py`: per trace, demean, upsample to 200 Hz, mirror-pad 16 s each side with window samples only, MAD-scale, official UBM processor, window at 16 s. Token mean (384-d) for the real encoder and for PERM (seed 7). Z-only at Cz (primary), Z at C3 (position check), and E/N/Z at C3/C4/Cz with two position shuffles (3-component traces). HAND features from Z (tau_c, Pd, peak velocity, corner ratio, spectral slope, snr, distance).
3. `analysis.py`: ridge with nested alpha (inner GroupKFold(3) by station), 5x5 station x day CV grid (D5), cluster bootstrap over events (2,000), 200-rep shuffled-magnitude null, SNR-tertile refits, distance and magnitude strata, position checks, NC -> SC transfer, K6 depth (ridge-logistic).
4. `bb_transfer.py`: D6 check, trained on NC broadband (HH/BH 2005-2006) and tested on SC.
5. `figures.py`.

## What went in

| Set | Traces | Events | Stations | Instruments | Magnitude |
|---|---|---|---|---|---|
| NC primary (Z only), 1993-2003 | 35,973 | 17,613 | 478 | EH 31,047, EL 4,520, HH 297, BH 109 | Md (D) |
| NC 3-component secondary | 17,460 | 8,355 | 44 | EL 10,018, EH 6,512, HH 667, BH 263 | Md |
| SC test, 2004-2008 | 19,744 | 6,589 | - | HH 17,644, BH 2,100 | ML (l) |
| NC broadband (D6), 2005-2006 | 1,609 | 1,528 | 38 | HH 1,572, BH 37 | Md |

Downloads: NC 1993-2003 (19.3 GB), SC 2004-2008 (10.4 GB), NC 2005-2006 (5.2 GB): about 35 GB, under the 40 GB budget. One transfer (NC 2003) was cut off by the peer and was resumed with `curl -C -`. Hugging Face showed an anonymous-download quota warning; nothing was throttled.

## Timeline (UTC, 16 Dec 2026)

03:33 pre-registration hashed and committed. 03:33-04:07 downloads and windowing. 03:40-04:16 deviations D1-D10 logged (D9 records a dry-run exposure). 04:50 embedding finished. 04:51-05:15 analyses. No analysis choice changed after the main results were seen.
