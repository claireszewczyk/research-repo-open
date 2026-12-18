#!/bin/bash
# One-shot rerun of the CHECK preprocessing session. CPU only, ~3.5 h on 4 CPUs / 16 GB (most of it orca 16-channel embeddings).
# Needs: huggingface.co, pypi.org. Expects the three past-run zips unpacked under DATA_DIR/past/{orca,reef,batt}
# (Drive: "W2 4 orca dialects/W2_4_orca_dialects.zip", "R3-1 reef soundscapes/R3-1_reef_soundscapes.zip",
#  "idea30_battery_voltage_as_EEG/idea30_battery_voltage_as_EEG.zip"), because it re-uses their own front-end code.
set -euo pipefail
H=$(cd "$(dirname "$0")/.." && pwd); PY=python; cd $H
export HF_HUB_DISABLE_PROGRESS_BARS=1 ORCA_RES=DATA_DIR/past/orca/results
[ -x "$PY" ] || { python3 -m venv DATA_DIR/ubenv; pip install -q torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub soundfile librosa; }
mkdir -p logs results DATA_DIR/data/{hust,dclde,win,aalborg,ofeat,oab,bab}
# 0. processor config dump + equivalence of the switchable copy with the official processor
$PY code/dump_proc.py > logs/proc_config.txt 2>&1
$PY code/verify_equiv.py
# 1. Part A + C3 synthetic (dry run first)
$PY code/synth_audit.py results/dryrun --dry > logs/synth_dry.log 2>&1
NT=2 $PY code/synth_audit.py results/synthetic > logs/synth_audit.log 2>&1 &
# 2. data
[ -f DATA_DIR/data/hust/our_data.zip ] || curl -sL -o DATA_DIR/data/hust/our_data.zip https://huggingface.co/datasets/bsebench-org/hust-lfp-health-2022-raw/resolve/main/raw/our_data.zip
test "$(stat -c %s DATA_DIR/data/hust/our_data.zip)" = "1188136932"
$PY DATA_DIR/past/orca/code/fetch.py ivangtorre/dclde2027-cuts $ORCA_RES/dclde_sample.csv repo_path DATA_DIR/data/dclde 12
bash code/build_battery.sh
NPAR=2 bash code/build_orca.sh
# 3. embeddings (fresh process per variant) + LOPO
bash code/run_battery_embeds.sh
bash code/run_orca.sh
wait
# 4. analyses and summary
OMP_NUM_THREADS=2 $PY code/orca_ab.py analyse results
OMP_NUM_THREADS=2 $PY code/battery_ab.py analyse results
$PY code/make_results.py results
