"""Round 1 (run3-amber) shared machinery, reused verbatim where needed: processor/encoder loading,
the PERM scrambled-weight control (every parameter tensor's entries permuted with a fixed seed),
cluster bootstrap and Holm. Source: r1_common_reference.py in the #89 wave-1 folder (a copy of round 1's
code/common.py). Only the parts used here are kept."""
import copy

import numpy as np
import torch

from universal_brain import load_encoder, load_processor

_PROC, _ENC = {}, {}


def processor(size="small"):
    if size not in _PROC:
        _PROC[size] = load_processor(size, device="eeg")
    return _PROC[size]


def permuted(enc, seed):
    """Same architecture, every parameter tensor's entries randomly permuted (PERM control)."""
    e = copy.deepcopy(enc)
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            flat = p.data.view(-1)
            p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    return e


def encoder(size="small", perm=None):
    key = (size, perm)
    if key not in _ENC:
        base = _ENC.get((size, None)) or load_encoder(size, device="eeg", progress=False).eval()
        _ENC[(size, None)] = base
        _ENC[key] = base if perm is None else permuted(base, perm).eval()
    return _ENC[key]


def holm(pvals):
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0
    for rank, i in enumerate(order):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj
