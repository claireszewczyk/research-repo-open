#!/bin/bash
# One-shot rerun of the CHECK dataset pre-flight list.
# Needs: python3 -m venv DATA_DIR/ubenv && pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub eeglabio pymatreader zarr
# Reachable hosts used: s3.amazonaws.com/openneuro.org, huggingface.co. Nothing else.
set -e
cd "$(dirname "$0")/.."            # expects code/ results/ docs/ next to each other
mkdir -p results/spot data
PY=python
python3 code/s3list.py results/all_prefixes.json          # 1. list every OpenNeuro dataset (~1 min)
python3 code/survey1.py                                     # 2. modality of each (~5 min)
python3 code/survey2.py                                     # 3. README/events/sidecar/full listing for ephys sets (~5 min)
python3 code/hf_survey.py results/hf_cards.json braindecode/bcic2a braindecode/isruc-sleep Twu31/ssvep-jfpm-12target \
  dronefreak/HMC-Sleep-Staging dronefreak/Siena-Scalp-EEG dronefreak/EEG-Motor-Movement-Imagery   # HF cards (cards only)
python3 code/build_table.py                                 # 4. results/datasets_auto.csv
# 5. spot checks: one fresh process per dataset (PhysioNet/BNCI mirrors are NOT run: owner decision)
for k in ds000117 ds003392 ds007870 ds003876 ds004100 ds003029 ds005207 ds008446 ds004745 ds007823 ds005305 ds003061 \
         ds007056 ds007069 ds006366 ds005555 ds007181 braindecode/isruc-sleep ds007221 ds005342 ds004148 ds003478 \
         ds007558 ds006036 ds008081 Twu31/ssvep-jfpm-12target ds005873 ds001787 ds004784; do
  timeout 1800 $PY code/spotcheck.py "$k" || true
done
$PY code/analyze.py                                         # 6. spot_summary.csv, predictions_scored.json (Holm)
python3 code/explore_sanity.py                              # 7. exploratory normal-approx Holm
python3 code/build_final.py                                 # 8. datasets.csv
# 9. owner-approved HF mirrors (dedicated readers), then rescore
for k in dronefreak/HMC-Sleep-Staging dronefreak/EEG-Motor-Movement-Imagery dronefreak/Siena-Scalp-EEG \
         dronefreak/BIDMC-PPG-Respiration dronefreak/Sleep-Accel braindecode/arithmetic_zyma2019 braindecode/bcic2a; do
  [ "$k" = braindecode/bcic2a ] && { timeout 1800 $PY code/spotcheck.py "$k" || true; continue; }
  timeout 1800 $PY code/mirrorcheck.py "$k" || true
done
$PY code/analyze.py; python3 code/explore_sanity.py; python3 code/build_final.py
python3 code/licence_audit.py && python3 code/add_licence.py   # 10. licence columns (run after build_final)
