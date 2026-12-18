# W4 sleep at the edges of life

One of the parallel round-2 sessions in the UBM discovery project. The question is whether frozen UBM (Meta's Universal Brain Model) adds to expert handcrafted sleep features at the age edges, meaning infants or children and adults over 65. Hand-tuned sleep features are calibrated on young adults.

**Result: WEAK** (verdict.md).
- UBM-base adds +0.024 and +0.059 kappa to z-scored expert features in two older-adult datasets. Both pass Holm, and no kill test fires.
- Younger adults in the same labs gain about as much, so there's no age-edge effect.
- Against a baseline that keeps both raw and z-scored features, the gain is about +0.03 at every age.
- The infant/child arm is BLOCKED for lack of data.
- An exploratory per-night z-scored UBM arm (UBMz, D11) helps in three of the four groups. It makes BOAS older adults gain more than young ones (+0.105 vs +0.048) but not ds007181 (+0.017 vs +0.032 mid-age), so the labs disagree.

**Another round?** Not as framed. The only lead is UBMz in BOAS older adults, to be tested pre-registered on a larger independent older-adult set (NSRR MrOS/SOF/SHHS). Infants and children are worth one more try only if one of the by-hand datasets below becomes available.

## What was run

- **Data.** Two CC0 OpenNeuro datasets, both read from s3.amazonaws.com. Each is analysed on its own, with people held out.
  - ds007181: 22 people aged 65-70, plus 37 aged 44-64 as a same-lab reference.
  - ds005555 BOAS: 12 people aged 65-82 over 27 nights, plus 32 people aged 18-34 as the young-adult reference.
  - Stages in both are a 3-scorer majority. Six EEG channels (F3, F4, C3, C4, O1, O2) go to both HAND and UBM.
- **Arms.**
  - HAND: home-turf spectral, Hjorth and coherence features plus slow-oscillation and spindle features. 206 features on the µV signal.
  - HANDz: HAND z-scored per night over all scored epochs.
  - UBM-small, UBM-base, and PERM versions of each (weights permuted within each tensor, seed 7).
  - UBM+HANDz.
  - EOG/EMG-only, and a time-of-night twin.
- **Readout.** Logistic regression, with C tuned by inner person-grouped CV.
- **Tasks.** AASM 5-stage kappa (primary). N1 vs rest and wake-after-sleep-onset vs sleep (AUC) for older adults.
- **Statistics.**
  - Primary is κ(UBM-base+HANDz) − κ(HANDz) per older dataset.
  - p comes from 200 within-person UBM-row shuffles, with Holm over the two datasets.
  - A 200-rep shuffled-label null and person-cluster bootstrap CIs are reported alongside.
  - Kill tests and secondary analyses were pre-registered before any score was seen.

## Layout

- `verdict.md` is one paragraph. `dinner_version.md` is the plain-language version.
- `docs/preregistration.md`, with its SHA-256 in `docs/00_hashes.txt`. Later code hashes are appended there.
- `docs/premortem.md` has the skeptic's demands, the boring twins and the premortem.
- `docs/deviations.md` has D1-D10, each with when it was logged and whether results had been seen.
- `docs/results.md` has every number with CIs, the kill-test table, the age-edge contrast and the exploratory N3 analysis.
- `results/`
  - `summary.json`: every pre-registered statistic.
  - `arms_table.csv`: every arm × group × task.
  - `tests.csv`: secondary contrasts.
  - `young_sub.json`: 20 size-matched young subsamples.
  - `exploratory_hand_plus_handz.json`, `exploratory_per_stage.txt`, `exploratory_ubmz.json` and `exploratory_ubmz_edge.txt`: post-hoc checks, labelled as such.
  - `recordings.csv`: the 118 recordings used.
  - The zip also holds `cells/`, the out-of-fold predictions for every stage5 cell, and `null_*.npz`. The N1 and WASO prediction files were left out to stay under the upload cap. Their scores are in `arms_table.csv`, and `rerun_all.sh` regenerates them.
- `code/`
  - `rerun_all.sh` is the single rerun script. It handles the venv, list, S3 download, a fresh process per recording, analysis, nulls and summary, and it can resume.
  - The parts it calls are `make_lists.py`, `s3keys.py`, `fetch.sh`, `build.py` with `lib.py`, `run_build.sh` and `run_build2.sh`, `analyze.py` (with `--dry`), `summarize.py`, `exploratory.py` and `exploratory_ubmz.py`.
  - A full rerun takes about 5 h on 4 CPUs and downloads about 35 GB.
- `W4_sleep_edges.zip` holds all of the above. Raw EDFs and cached embeddings (`DATA_DIR/w4edges/work/emb`) are left out because of the upload cap.

## By-hand list: where infant, child and older-adult sleep data with stage labels lives

None of these were used. They need registration, a data-use agreement, a blocked host, or a licence decision from you. I didn't fill in any forms or work around any host.

1. **NSRR (sleepdata.org), registration plus data-use agreement.**
   - CHAT (Childhood Adenotonsillectomy Trial) has paediatric PSG for ages 5-10, with stages.
   - The NCH Sleep DataBank is paediatric PSG from Nationwide Children's. A copy is also on PhysioNet as credentialed access.
   - CFS (Cleveland Family Study) includes children.
   - SHHS, MrOS (men 65+) and SOF (women 65+) are large older-adult PSG cohorts with stages. These are the right way to power an older-adult test at +0.02.
2. **PhysioNet (blocked here).** Sleep-EDF Expanded SC covers ages 25-101 with stages. The CAP Sleep Database covers ages 14-82.
3. **Hugging Face `maia-grupo25/sleep-edfx-data`.** This is a full raw mirror of Sleep-EDF Expanded (SC and ST EDFs plus hypnograms) and is reachable from here. The card has no licence, and known_bad_v3 says not to use it until that's clarified. PhysioNet ships Sleep-EDF under an attribution licence, so if you approve the mirror, its 65+ people would give a third older-adult set.
4. **MASS (Montreal Archive of Sleep Studies).** Includes older adults. Registration required.
5. **Neonatal and infant sleep-state EEG.** Neonatal sleep-state datasets have been published by groups such as Helsinki's BABA Center and KU Leuven. I found no copy on OpenNeuro S3 or Hugging Face, and Zenodo is blocked here, so check Zenodo by hand.
   - OpenNeuro ds004577 (103 infants, UNAM, CC0) is mostly sleep, but it has no stage labels. Expert scoring would turn it into the test this session wanted.

## Rules followed

- Public, consented, de-identified CC0 data only.
- No blocked host was used or worked around, and no registration form was filled in.
- CPU only, at $0. UBM weights are CC BY-NC, so this is non-commercial method research.
- No medical or developmental claims about anyone. ds007181's patient/control labels were never used as a target.
- I stayed in my lane. This isn't a cross-lab test, adult wake-vs-N1 onset or label efficiency, and nothing from results_registry was redone.
