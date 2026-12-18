"""Conditional K3 (pre-registered): regress FD, its temporal derivative and the global signal
out of every grayordinate (per run, at TR resolution, after cleaning), re-z-score, then rebuild
HAND and the selected UBM readout for story 1.  Writes cache/feat_k3/<story>/<sub>.npz.
usage: python -I code/embed_k3.py <story>"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import embed
from static import static
ROOT = Path(__file__).resolve().parents[1]

def main(story):
    st = static()
    embed.F = ROOT / "cache" / "feat_k3"
    src = ROOT / "cache" / "x"
    tmp = ROOT / "cache" / "x_k3"
    for f in sorted((src / story).glob("sub-*.npz")):
        out = embed.F / story / f.name
        if out.exists():
            continue
        d = dict(np.load(f)); x = d["x"].astype(np.float32)
        fd = d["fd"]; gs = d["gs"]
        C = np.c_[np.ones_like(fd), fd, np.r_[0, np.diff(fd)], (gs - gs.mean()) / gs.std()]
        beta = np.linalg.lstsq(C, x.T, rcond=None)[0]
        x = x - (C @ beta).T
        sd = x.std(1, keepdims=True); x = np.where(sd > 0, (x - x.mean(1, keepdims=True)) / np.where(sd > 0, sd, 1), 0)
        d["x"] = x.astype(np.float16)
        (tmp / story).mkdir(parents=True, exist_ok=True); np.savez(tmp / story / f.name, **d)
        embed.X = tmp
        print(story, f.stem, embed.person(story, f.stem, st, False), flush=True)
        (tmp / story / f.name).unlink()

if __name__ == "__main__":
    main(sys.argv[1])
