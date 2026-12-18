#!/bin/bash
# Reruns round 2 from scratch: public downloads -> windows -> embeddings -> all tests -> figures.
# Usage: bash code/run_all.sh   (needs ~25 GB disk, 4 CPUs, ~2-3 h; no GPU)
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python}
export DATA=${DATA:-DATA_DIR/data} WORK=${WORK:-DATA_DIR/data/work}
# 0. environment: pip install torch universal-brain==0.1.1 mne scikit-learn scipy pandas matplotlib pymatreader
python3 hypotheses.py ..                                     # docs/02_hypotheses.md (150 ideas, cuts)
python3 rank_top10.py ../results/hypotheses_table.json ../results/ranking.json
[ -f ../results/novelty_api_log.json ] || python3 novelty_search.py ../results/novelty_api_log.json
sha256sum -c ../docs/04_preregistration.sha256 --status -w || { echo "pre-registration hash mismatch"; exit 1; }
bash fetch.sh                                                # OpenNeuro S3: ds006695, ds006366, ds004784, rat headers
$PY build_windows.py human phantom
./build_mice.sh 0 1                                          # one process per mouse (memory)
$PY build_windows.py mousemerge rat                          # rat .eeg files stream one at a time
$PY analysis.py ../results
$PY exploratory_positions.py ../results/exploratory_position_sweep.json   # round 2 post hoc
./build_mice_emg.sh 0 1 && $PY build_windows.py mouseemgmerge      # round 3
$PY round3_positions.py ../results/round3_position_audit.json
$PY figures.py ../results ../figures
$PY make_pdf.py "$(cd .. && pwd)" ../results/UBM_round2_results.pdf
echo done > ../results/run_all.done
