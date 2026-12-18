# R3-46 Trance channeling through a human sleep probe

Round 3 next-wave run for the Universal Brain Model project (idea #46, W = 9, T = H). **Verdict: KILLED** by the pre-registered rules. The primary test was already null: no evidence that trance blocks look more N1/REM-like than rest to a human sleep probe on frozen UBM features. See `docs/07_verdict.md`.

## Layout
- `docs/00_hashes.txt`: SHA-256 of the pre-registration (hashed and committed before any EEG download)
- `docs/01_license_summary.md` ... `docs/07_verdict.md`
- `results/`: summary.json, per-medium differences, gate losses, mixed model, hypnosis, block scores, window-level scores
- `figures/`: per-medium paired plot, gate window loss, exploratory rating plot
- `code/`: `ubcore.py` (preprocessing, UBM/PERM/HAND features), `extract_human.py`, `extract_trance.py`, `analyze.py`
- `git_log.txt`: commit history (pre-registration commit first)

## Re-run
```
python3 -m venv ubenv && . ubenv/bin/activate
pip install torch universal-brain mne scikit-learn scipy pandas openpyxl eeglabio statsmodels matplotlib awscli
aws s3 sync --no-sign-request s3://openneuro.org/ds004040 data/ds004040
aws s3 sync --no-sign-request s3://openneuro.org/ds006437 data/ds006437
aws s3 sync --no-sign-request s3://openneuro.org/ds005555 data/ds005555 --exclude "*" --include "*acq-psg*" --include participants.tsv
# one process per recording
python code/extract_human.py sub-N data/ds005555 feats/human
python code/extract_trance.py trance sub-0XX ses-0Y data/ds004040 feats/trance
python code/extract_trance.py hyp sub-0XX ses-Z data/ds006437 feats/trance
python code/analyze.py feats .
```
Paths for participants.tsv and the ratings sheet are hard-coded in analyze.py (`DATA_DIR/data/...`, `DATA_DIR/dl/meta/...`).

Data: ds004040, ds006437, ds005555 (all CC0, OpenNeuro). UBM weights CC BY-NC 4.0: non-commercial research only. No content claims, no diagnosis, no re-identification.
