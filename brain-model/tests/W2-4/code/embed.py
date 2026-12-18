"""Concatenate all windows of one dataset in a label-blind random order (seed 7), run the UBM processor
in 300-window recordings, and embed with one encoder. usage: embed.py featdir kind arm outdir
arm in {real, perm7, perm8, perm9, scr_real}"""
import sys, os, glob, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import orca_common as oc
fd, kind, arm, out = sys.argv[1:5]
files = sorted(glob.glob(f'{fd}/{kind}_[0-9][0-9][0-9].npz'))
key = 'scr' if arm.startswith('scr') else 'win'
uids = np.concatenate([np.load(f, allow_pickle=True)['uid'] for f in files])
W = np.concatenate([np.load(f, allow_pickle=True)[key] for f in files])
order = np.random.default_rng(7).permutation(len(W))
cache = f'{out}/{kind}_{key}_proc.npz'
if os.path.exists(cache):
    z = np.load(cache); X, POS = z['x'], z['pos']
else:
    n = len(W); bounds = list(range(0, n, 300))
    if len(bounds) > 1 and n - bounds[-1] < 20:
        bounds = bounds[:-1]
    bounds.append(n)
    xs, ps = [], []
    for a, b in zip(bounds[:-1], bounds[1:]):
        o = oc.process_windows(W[order[a:b]])
        xs.append(o['x'].numpy()); ps.append(o['channel_positions'].numpy())
    Xo = np.concatenate(xs); Po = np.concatenate(ps)
    X = np.empty_like(Xo); POS = np.empty_like(Po); X[order] = Xo; POS[order] = Po   # back to file order
    np.savez(cache + '.tmp.npz', x=X, pos=POS); os.replace(cache + '.tmp.npz', cache)
import torch
perm = None if arm in ('real', 'scr_real') else int(arm[4:])
E = oc.embed({'x': torch.from_numpy(X), 'channel_positions': torch.from_numpy(POS)}, perm=perm)
np.save(f'{out}/{kind}_{arm}.tmp.npy', E); os.replace(f'{out}/{kind}_{arm}.tmp.npy', f'{out}/{kind}_{arm}.npy')
np.save(f'{out}/{kind}_uids.npy', uids)
print(kind, arm, E.shape, np.isfinite(E).all(), float(E.std(0).mean()), flush=True)
