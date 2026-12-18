#!/bin/bash
# One-shot rerun of CHECK readout-and-model (CPU only, 4 CPUs / 16 GB; about 6-7 h wall time if run serially).
# Needs: s3.amazonaws.com/openneuro.org and huggingface.co. Past runs' code unpacked from their Drive zips to:
#   DATA_DIR/w2   (W2 70 chaos vs seizure; build_all.sh edited: ds003029 only, ubenv python, scratch path -> DATA_DIR/data/work)
#   DATA_DIR/orca (W2 4 orca dialects)
#   DATA_DIR/hyp  (#89: lib.py, s3.py, results/ds004572_conditions.csv) + build_inputs.py from this folder
# This folder lives at DATA_DIR/check. queues/ holds the exact queue scripts that were run (with the D-numbered changes).
set -e
PY=python; C=DATA_DIR/check/code
[ -x $PY ] || { python3 -m venv DATA_DIR/ubenv; pip install torch universal-brain mne scikit-learn scipy pandas pyarrow h5py huggingface_hub soundfile librosa openpyxl mpmath; }
$PY $C/bench.py small base                                                   # encoder speed / memory

# ---- 1. rebuild each past run's data with its own code (same subjects, splits, seeds)
B=https://s3.amazonaws.com/openneuro.org
grep -E "(_events.tsv|_ieeg.json|_channels.tsv)" DATA_DIR/w2/results/ds003029_keys.tsv | cut -f1 | grep -v sourcedata | \
  xargs -P 16 -I{} sh -c 'mkdir -p DATA_DIR/data/meta/$(dirname {}) && curl -s -o DATA_DIR/data/meta/{} '$B'/{}'
mkdir -p DATA_DIR/data/clin DATA_DIR/data/work DATA_DIR/data/boas
curl -s -o DATA_DIR/data/clin/clin.xlsx $B/ds003029/sourcedata/clinical_data_summary.xlsx
(cd DATA_DIR/w2/code && bash build_all.sh && $PY synth.py)
(cd DATA_DIR/orca && $PY code/fetch.py ivangtorre/dclde2027-cuts results/dclde_sample.csv repo_path DATA_DIR/data/orca/dclde 16 && \
  seq 0 11 | xargs -P 3 -I{} $PY code/build_features.py dclde results/dclde_sample.csv {} 12 DATA_DIR/data/orca/feat DATA_DIR/data/orca/dclde)
curl -s $B/ds005555/participants.tsv > DATA_DIR/data/boas/participants.tsv
$PY - <<'P'
import csv
seen, sel = set(), []
for r in csv.DictReader(open('DATA_DIR/data/boas/participants.tsv'), delimiter='\t'):
    if r['pid'] not in seen: seen.add(r['pid']); sel.append(r['participant_id'])
open('DATA_DIR/data/boas/selected.txt', 'w').write('\n'.join(sel[:48]) + '\n')
P
cp $C/build_inputs.py DATA_DIR/hyp/
(cd DATA_DIR/hyp && cat DATA_DIR/data/boas/selected.txt | xargs -P 2 -I{} $PY build_inputs.py boas {} && \
  seq -f "sub-%02g" 1 52 | xargs -P 2 -I{} $PY build_inputs.py h4572 {})

# ---- 2. tokens (fp16 memmaps under DATA_DIR/data/check), one encoder at a time
export UBM_THREADS=4
$PY $C/orca_check.py proc
for e in small small_perm0 base base_perm0; do $PY $C/chaos_tokens.py $e; done
for e in small small_perm7 base base_perm7; do $PY $C/orca_check.py tokens $e; done
for e in small small_perm0 base; do $PY $C/hyp_check.py tokens $e; done        # hypnosis base_perm0 only if a base cell passes (D8)

# ---- 3. readouts. Chaos nulls: D6 extension (2000 reps if first batch p <= 0.05); base cells: D12 (extend only if Wilcoxon p < 0.003);
#         PERM cells: NO_EXT (D11/D16). Best-of-(b)-(d) for base (D7): chaos b, orca c, hypnosis b (results/best_readouts.json).
export OMP_NUM_THREADS=1 ATTN_THREADS=4
$PY $C/chaos_check.py hand a 0
for e in small small_perm0; do for r in a b; do $PY $C/chaos_check.py $e $r 200; done; for r in c d; do $PY $C/chaos_check.py $e $r 50; done; done
EXT_IF_WIL_BELOW=0.003 $PY $C/chaos_check.py base a 200; EXT_IF_WIL_BELOW=0.003 $PY $C/chaos_check.py base b 200
NO_EXT=1 $PY $C/chaos_check.py base_perm0 a 200; NO_EXT=1 $PY $C/chaos_check.py base_perm0 b 200
for a in hand hand_full; do $PY $C/orca_check.py lopo $a a; done; $PY $C/orca_check.py lopo hand d
for e in small small_perm7; do for r in a b c d; do $PY $C/orca_check.py lopo $e $r; done; done
for e in base base_perm7; do for r in a c; do $PY $C/orca_check.py lopo $e $r; done; done
$PY $C/orca_check.py summary
$PY $C/hyp_check.py run hand a; $PY $C/hyp_check.py run ta a; $PY $C/hyp_check.py run hand d
for r in a b c d; do $PY $C/hyp_check.py run small $r; done
for r in a b d; do $PY $C/hyp_check.py run small_perm0 $r; done                 # D14: no PERM-(c), no (c')
for r in a b; do $PY $C/hyp_check.py run base $r; done

# ---- 4. post-hoc chaos checks (D9, D10, D15, D17; labelled post hoc in docs)
$PY $C/chaos_posthoc.py
for x in "small b" "small_perm0 b" "base a" "base_perm0 a" "base b" "base_perm0 b"; do $PY $C/chaos_k1.py $x; done
$PY $C/chaos_base_h3b_h5.py

# ---- 5. collect
$PY $C/summarize.py && $PY $C/fill_results.py
