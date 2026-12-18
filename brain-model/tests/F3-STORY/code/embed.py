"""Stage 2 (resumable): story-locked 20-s windows (10-s stride) -> HAND / nuisance / UBM / PERM
features, one .npz per person.  No labels are used: the only 'target' is the window's story
time, which is fixed by the dataset's events.tsv onset and never enters any feature.

Window k covers story time tau_k = 20 + 10k .. tau_k + 20 s (first 20 s of the story dropped),
and reads BOLD at scan time onset + tau_k + 5 + j, j = 0..19 (UBM's +5 s offset, 1 Hz, linear
interpolation of the per-run-cleaned TR series).

usage: python -I code/embed.py <story> [--noaud]
"""
import sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from static import static

ROOT = Path(__file__).resolve().parents[1]
X, F = ROOT / "cache" / "x", ROOT / "cache" / "feat"
WIN, STRIDE, FIRST, OFFSET = 20, 10, 20, 5
AUD_NAMES = ["A1", "LBelt", "MBelt", "PBelt", "RI", "A4", "A5", "STSdp", "STSda", "STSvp", "STSva", "STGa", "TA2"]
SIZE = "small"


def aud_parcels():
    names = list(np.load(Path.home() / ".cache/torch/hub/hcp_utils/mmp_1.0.npz")["labels"])
    return np.array(sorted(i for i, n in enumerate(names) if n[:2] in ("L_", "R_") and n[2:] in AUD_NAMES))  # ids 1..360


def n_windows(dur):
    return int((dur - FIRST - WIN) // STRIDE) + 1


_ENC = {}
def encoders():
    if not _ENC:
        import torch, universal_brain as ub
        torch.set_num_threads(4)
        _ENC["ubm"] = ub.load_encoder(SIZE, device="fmri", progress=False).eval()
        perm = ub.load_encoder(SIZE, device="fmri", progress=False).eval()
        g = torch.Generator().manual_seed(7)
        with torch.no_grad():
            for _, p in perm.named_parameters():
                flat = p.data.view(-1)
                flat.copy_(flat[torch.randperm(flat.numel(), generator=g)])
        _ENC["perm"] = perm
    return _ENC


def readouts(enc, x, keep_space=None):
    """x (n, 91282, 20) -> pooled (n, D) and time (n, 10*D); tokens averaged over valid
    (non-zero) tokens, optionally only over spatial patches in keep_space."""
    import torch
    pooled, timer = [], []
    with torch.no_grad():
        for b in range(0, len(x), 4):
            tok = enc(torch.from_numpy(np.ascontiguousarray(x[b:b + 4]))).unflatten(1, (407, -1))  # (b, space, time, D)
            if keep_space is not None:
                tok = tok[:, keep_space]
            valid = (tok.abs().sum(-1) > 0).float().unsqueeze(-1)
            pooled.append(((tok * valid).sum((1, 2)) / valid.sum((1, 2)).clamp(min=1)).numpy())
            timer.append(((tok * valid).sum(1) / valid.sum(1).clamp(min=1)).flatten(1).numpy())
    return np.concatenate(pooled).astype(np.float32), np.concatenate(timer).astype(np.float32)


def person(story, s, st, noaud):
    out = F / story / f"{s}.npz"
    have = dict(np.load(out)) if out.exists() else None
    if have is not None and (not noaud or "noaud_pooled" in have):
        return "cached"
    d = np.load(X / story / f"{s}.npz")
    x = d["x"].astype(np.float32); TR, onset, dur, T = float(d["TR"]), float(d["onset"]), float(d["dur"]), int(d["T"])
    W = n_windows(dur)
    t = onset + FIRST + STRIDE * np.arange(W)[:, None] + OFFSET + np.arange(WIN)[None, :]  # (W, 20) scan seconds
    if t.max() > (T - 1) * TR:
        raise ValueError(f"run too short: needs {t.max():.1f}s, has {(T - 1) * TR:.1f}s")
    pos = t.ravel() / TR; lo = np.floor(pos).astype(int); w = (pos - lo).astype(np.float32)
    X1 = (x[:, lo] * (1 - w) + x[:, lo + 1] * w).reshape(x.shape[0], W, WIN).transpose(1, 0, 2)  # (W, 91282, 20)
    nuis = {k: (d[k][lo] * (1 - w) + d[k][lo + 1] * w).reshape(W, WIN) for k in ("fd", "gs")}
    labels = st["labels"]
    P = np.zeros((379, labels.size), np.float32); P[labels - 1, np.arange(labels.size)] = 1; P /= P.sum(1, keepdims=True)
    parcel_ts = np.einsum("pv,wvt->wpt", P, X1)                                              # (W, 379, 20)
    feats = dict(hand_ts=parcel_ts.astype(np.float32), fd_ts=nuis["fd"].astype(np.float32),
                 gs_ts=nuis["gs"].astype(np.float32), tau=(FIRST + STRIDE * np.arange(W)).astype(np.float32))
    if have is None:
        for name, enc in encoders().items():
            feats[f"{name}_pooled"], feats[f"{name}_time"] = readouts(enc, X1)
    else:
        feats.update({k: v for k, v in have.items() if k.startswith(("ubm_", "perm_"))})
    if noaud:
        aud = aud_parcels()
        Xn = X1.copy(); Xn[:, np.isin(labels, aud)] = 0
        keep = np.setdiff1d(np.arange(407), aud - 1)
        feats["noaud_pooled"], feats["noaud_time"] = readouts(encoders()["ubm"], Xn, keep)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out, **feats)
    return f"{W} windows"


def main(story, noaud, wait):
    st = static()
    done = set()
    while True:
        todo = sorted(p.stem for p in (X / story).glob("sub-*.npz") if p.stem not in done)
        if not todo:
            if not wait or (ROOT / "cache" / f"extract_done_{story}").exists():
                break
            time.sleep(30); continue
        for s in todo:
            t0 = time.time()
            try:
                msg = person(story, s, st, noaud)
            except Exception as e:
                msg = f"FAILED: {type(e).__name__}: {e}"
            done.add(s)
            if msg != "cached":
                with open(ROOT / "results" / f"embed_log_{story}.tsv", "a") as fh:
                    fh.write(f"{s}\t{msg}\t{time.time() - t0:.0f}s\n")
            print(story, s, msg, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], "--noaud" in sys.argv, "--wait" in sys.argv)
