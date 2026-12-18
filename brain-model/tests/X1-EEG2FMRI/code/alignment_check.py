"""Secondary sanity check (D1): does the HRF-convolved task-block regressor (from EEG S 2 markers,
aligned with the preregistered rule) fit somatomotor BOLD best at zero shift? Uses no EEG features.
Writes results/rennes_alignment_check.json."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import analysis as A


def main():
    runs, _ = A.load("rennes")
    shifts = range(-4, 5)
    res = {}
    for r in runs:
        if np.abs(r["task"]).sum() == 0: continue
        y = r["Y"]["primary"][:, A.NETS.index("somatomotor")]
        key = f"{r['cohort']}:{r['run'].split('_')[0]}"
        res.setdefault(key, []).append([float(np.corrcoef(np.roll(r["task"], s), y)[0, 1]) for s in shifts])
    out = {k: dict(n_runs=len(v), mean_r_by_shift_vols=dict(zip(map(str, shifts), np.mean(v, 0).round(4).tolist())),
                   best_shift=int(list(shifts)[int(np.argmax(np.mean(v, 0)))])) for k, v in res.items()}
    json.dump(out, open(A.RES / "rennes_alignment_check.json", "w"), indent=1)
    for k, v in out.items(): print(k, v)


if __name__ == "__main__":
    main()
