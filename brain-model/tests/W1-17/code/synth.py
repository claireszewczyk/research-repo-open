"""Synthetic dry-run data in the same file format as the real physio files (prereg section 9).
Planted: per-subject breathing rate with slow drift; RSA (RIFV), RIAV and RIIV modulations; belt = breathing.
Usage: synth.py <outdir> <n_subjects> <fs> <seed>"""
import gzip
import json
import os
import sys

import numpy as np

out, n, fs, seed = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
rng = np.random.default_rng(seed)
os.makedirs(out, exist_ok=True)
T = 600.0
for i in range(n):
    t = np.arange(0, T, 1 / fs)
    base = rng.uniform(9, 20)
    rr = base + 3 * np.sin(2 * np.pi * t / rng.uniform(120, 300) + rng.uniform(0, 6))  # bpm
    phi = 2 * np.pi * np.cumsum(rr / 60.0) / fs
    hr0 = rng.uniform(55, 85)
    hr = hr0 + rng.uniform(2, 6) * np.sin(phi)
    beat_phase = np.cumsum(hr / 60.0) / fs
    k = np.floor(beat_phase)
    frac = beat_phase - k
    shape = np.exp(-((frac - 0.25) / 0.07) ** 2) + 0.35 * np.exp(-((frac - 0.55) / 0.08) ** 2)
    ppg = (1 + 0.15 * np.sin(phi + 0.5)) * shape + 0.2 * np.sin(phi + 1.0) + 0.05 * rng.standard_normal(len(t))
    belt = np.sin(phi) + 0.1 * rng.standard_normal(len(t))
    sub = f"sub-{i + 1:03d}"
    with gzip.open(f"{out}/{sub}_physio.tsv.gz", "wt") as f:
        np.savetxt(f, np.c_[ppg * 100, belt * 500 + 2000, np.zeros(len(t))], fmt="%.4f", delimiter="\t")
    json.dump({"SamplingFrequency": fs, "StartTime": 0, "Columns": ["cardiac", "respiratory", "trigger"]},
              open(f"{out}/{sub}_physio.json", "w"))
print("ok")
