# W3 drowsy driving

Idea scout #37 ("N1 before lane departures"), run as "drowsy before you drift". One parallel test in
the UBM discovery project, round 2.

**Question.** Do frozen UBM features of the EEG in the 30 s before a lane departure predict that
departure better than a fatigue expert's handcrafted features (blink rate and duration, eye-closure
proxies, alpha, theta, theta/alpha, steering and lane variability), with whole drivers held out?

**Answer. NULL.** UBM-small + HANDz 0.833 vs HANDz 0.845 (Δ −0.012, CI −0.028 to +0.001, Holm p 1.0).
UBM-base Δ −0.011. Sleep-probe N1 score Δ +0.001. No encoder beat its scrambled twin. Second dataset
Δ +0.000. In this simulator almost every departure follows a lateral push, and push timing alone scores
0.843. One verdict paragraph is in verdict.md, every number in docs/04_results.md and results/tables.md.

**Another round?** No. This data can't separate drowsy drifting from failed corrections of a push.

## What was done

1. Read the Drive verdicts named in the brief (home-turf scorecard, readout and model setup,
   preprocessing, W3 mouse sleep, dataset pre-flight, known_bad_v3) and the scout's feasibility notes.
2. Surveyed every events.tsv in ds004120, ds004121 and ds004118 (label counts only). Site T2 of
   ds004120 and all of ds004121 have a departure every ~7-15 s, so no clean 30-s pre-window exists
   there. The second dataset therefore became ds004118 Calibration.
3. Wrote docs/01_premortem.md (skeptic's demands, boring twins, premortem, kill tests) and
   docs/02_preregistration.md, then hashed both with all code at 02:31 UTC (docs/00_hashes_at_preregistration.txt).
   The pre-registration is also on Drive with its creation time.
4. Downloaded 22 primary drivers (8 T1 64-ch, 14 T3 BioSemi 256 with the biosemi256 montage) and 20
   Calibration recordings one at a time from OpenNeuro S3, flat-screened each, kept 19 10-20 channels,
   EOG and lane/steering/speed at 200 Hz, then deleted the raw file. About 62 GB streamed, 3 h of CPU.
5. Embedded 4 × 8-s windows per 30-s window with UBM-small, UBM-base, their PERM twins (seed 7),
   an EOG-regressed copy and a 6-channel sleep copy. Trained a BOAS sleep probe (ds005555, 20 people).
6. Ran the pre-registered analysis, kill tests, 200-rep shuffled null, within-driver secondary and
   the second dataset, then two exploratory follow-ups, marked post hoc.

## Where to look

- `verdict.md`: one paragraph. `dinner_version.md`: plain-language version.
- `docs/00_hashes.txt`: SHA-256 of every file at the end; `docs/00_hashes_at_preregistration.txt`:
  the hashes taken before any analysis.
- `docs/01_premortem.md`, `docs/02_preregistration.md`, `docs/03_deviations.md` (D1-D4),
  `docs/04_results.md`.
- `results/`: `analysis.json` (every model, per-driver AUC, comparisons, kill tests, null),
  `tables.md`, `key_numbers.json`, `second_ds004118.json`, `sleep_probe.json`, `exploratory*.json`,
  `null_all.npy`, `selection.json` and `manifest.tsv` (the seeded sample), `label_survey_*.json`,
  `per_recording_build.json` (flat screen and channel picks for every file).
- `code/rerun_all.sh`: one script that reruns everything (resumable). The other files are what it calls.

## Deviations (full text in docs/03_deviations.md)

- D1, before results: blink polarity fixed by electrode convention after a label-blind check showed
  skewness flipped it in one driver.
- D2, before results: the shuffled null ran in 4 shards with per-rep seeds.
- D3, operational: editing a running shell script produced two spurious failure lines; no data affected.
- D4, after results: two exploratory scripts (window position; perturbation context).

## Not done, and why

- Embeddings and windows (~2 GB) are not uploaded (Drive connector cap ~7 MB). `code/rerun_all.sh` rebuilds them.
- The attention-pooling readout from the readout CHECK was not added. The token-mean readout was pre-registered,
  and with UBM adding nothing over push timing a richer readout couldn't change the verdict.
- Site T2 and ds004121 were left out for the label reason above.

## By-hand items for the project owner

None needed. Nothing was emailed, submitted or posted, no blocked host was worked around and no form was
filled in. A free Hugging Face token would silence the anonymous-download warnings (no throttling was hit).

## Ground rules

Public, consented, de-identified OpenNeuro data (ds004120, ds004118, ds005555, all CC0; ds004121 used for
label counts only). Driver-fatigue research, not a medical or safety claim about anyone. No
re-identification. UBM weights are CC BY-NC 4.0, so non-commercial research only. CPU only, $0 GPU.
