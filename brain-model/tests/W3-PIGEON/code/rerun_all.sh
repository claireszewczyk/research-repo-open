#!/bin/bash
# One-shot rerun of W3 #62 (pigeons asleep in the scanner). CPU only, ~15 min.
# Needs: python3 -m venv DATA_DIR/ubenv; pip install torch universal-brain mne scikit-learn scipy pandas nibabel
set -e
cd "$(dirname "$0")/.."; PY=python; D=DATA_DIR/data/pigeon; mkdir -p $D/meta $D/bold $D/h3768
# 1. ds004465 label/metadata files (small)
curl -s "https://s3.amazonaws.com/openneuro.org?list-type=2&prefix=ds004465/&max-keys=1000" -o $D/list1.xml
python3 - "$D" <<'P'
import re,subprocess,sys
D=sys.argv[1]; x=open(f'{D}/list1.xml').read()
for k in re.findall(r'<Key>(.*?)</Key>',x):
    if k.endswith(('.txt','.json','README','CHANGES')) and 'physiological' not in k:
        subprocess.run(['curl','-s','-o',f"{D}/meta/"+k.replace('ds004465/','').replace('/','__'),'https://s3.amazonaws.com/openneuro.org/'+k])
P
# 2. ds003768 stage files (labels only)
for i in $(seq -w 1 33); do curl -s -o $D/h3768/sub-$i.tsv https://s3.amazonaws.com/openneuro.org/ds003768/sourcedata/sub-$i-sleep-stage.tsv; done
# 3. label census + power gate (binding)
$PY code/label_census.py $D/meta results/label_census.json
code/run_gate.sh
# 4. technical dry run on one session (no labels)
curl -s -o $D/bold/sub-29_ses-01_bold.nii.gz https://s3.amazonaws.com/openneuro.org/ds004465/sub-29/ses-01/func/sub-29_ses-01_task-sleep_bold.nii.gz
$PY code/build_session.py $D/bold/sub-29_ses-01_bold.nii.gz /tmp/dryrun_S6.npz 6
# 5. label audits (sound phase-locking, duplicate label files)
$PY code/label_audit.py $D/meta results/label_audit.json
