# #85: Does propofol pass through a REM-like region of UBM space on the way down but not up?

One of six parallel sessions spun off from "UBM discovery round 2". It owns idea #85 only and touches nothing from #38 or its mouse kill tests.

**Verdict: NULL** by the pre-registered rule. The effect went the wrong way and stayed within what meaningless readouts produce. **Round 3? No, not for #85 as stated.** Two things are worth carrying into any round-3 idea that reads brain states across conditions: the K4 check (look at what the probe calls deep anesthesia) and the PERM control.

## Where to start

1. `docs/verdict.md` is one paragraph.
2. `docs/results.md` has every number, the kill-test table, and the weird findings ranked by danger.
3. `figures/rem_score_down_vs_up.png` shows the result in one picture. The REM score climbs at induction and stays up while the drug is on.
4. `docs/dinner_version.md` is the version for a friend.

Then, if you want to audit:
- `docs/preregistration.md` and `.sha256` (hashed 02:18 UTC, before any primary download)
- `docs/boring_twins.md`, `docs/premortem.md`
- `docs/deviations.md` (D0-D4; nothing pre-registered was changed or skipped)

## Layout

```
README.md
docs/      preregistration.md(+.sha256)  boring_twins.md  premortem.md  deviations.md  results.md  verdict.md  dinner_version.md
results/   main_results.json  s1_probe_validity.json  shuffled_label_null.json  timecourses_ds004541.json
           exploratory_followups.json  analysis_log.txt  build_meta/*.json (channel picks, QC, events per recording)
figures/   rem_score_down_vs_up.png  test_summary.png
code/      run_all.sh   <- reruns everything (fetch, build, analysis, figures, exploratory)
           lib85.py (UBM / PERM / HAND, probe inputs)  build85.py (one recording per process)
           analysis85.py (all pre-registered stats)  figures85.py  explore85.py (post-hoc, labelled)
           s3list.py  fetch.sh (size-checked S3 downloads)
```

## Rerun

```
python3 -m venv DATA_DIR/ubenv
pip install torch universal-brain mne scikit-learn scipy pandas matplotlib eeglabio pymatreader
bash code/run_all.sh                 # about 45 GB download, about 1.5 h of builds, about 30 min of analysis on 4 CPUs
bash code/run_all.sh  # with SKIP_FETCH=1 if data is already in DATA_DIR/data
```

A synthetic dry run is included, with a positive control where a REM-like rhythm is injected around LOC and AUC comes out 1.0. Run `python code/build85.py synth psgsynthA` (and B, C), then `synthpos1..5`, then `analysis85.py --synth --nnull 6` with `WORK` pointing elsewhere.

All three datasets are public and come from `s3.amazonaws.com/openneuro.org`.
- ds005207 (Surrey PSG, CC0): probe training
- ds004541 (propofol, endoscopy patients, CC0): primary
- ds005620 (Oslo propofol sedation, CC0/CC-BY): second

## Changes from the brief (all logged before primary data)

- **Probe training set: ds005207, not ds006695.** The forehead patch is the eye-movement twin itself, and its positions don't exist on a scalp cap.
- **ds005620 kept, as a partial replication only.** It has no continuous induction/emergence. An S3 scan of 2,583 OpenNeuro datasets found no other public human propofol EEG set.
- **ds004541 sub-11 dropped.** Its two sessions are byte-identical and have no LOC/ROC markers. That leaves 7 patients.
- **Round 1's zip wasn't usable here.** At 6.9 MB, the Drive connector can't hand it to the container. PERM, HAND and the probe were rebuilt from round 2's written description, so they aren't verified line by line against round 1's `common.py`.

## Still open

- No drug concentration is logged in ds004541, so the concentration twin is matched with EEG depth (SEF95), not drug level.
- A real hysteresis test needs a public, continuous, stepped-concentration induction-and-emergence set, like Purdon et al. 2013 (PNAS), which is not on OpenNeuro.
- Embedding caches (311 MB, `DATA_DIR/data/work`) live only in this container and aren't in the zip.

## By-hand checklist

- [ ] Optional. Ask the ds004541 authors (via OpenNeuro, not by me) what `end` means and what co-medication was given. That would tighten the time-on-drug twin.
- [ ] Optional. If you want round 1's exact PERM/HAND code compared, unzip `ubm-discovery-outputs-run3-amber.zip` somewhere this container can read (for example a public S3 or Hugging Face path), or paste `common.py`.
- [ ] Nothing was emailed, submitted or posted. No registration forms. No blocked hosts were needed.

Ethics and scope. Public, consented, de-identified data only. No re-identification, no diagnosis, and no claims about anyone's dreams or experience. "REM-like" means a probe output. UBM weights are CC BY-NC 4.0, and this is non-commercial research. CPU only, $0 GPU.
