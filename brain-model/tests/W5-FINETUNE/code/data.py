"""data.py: assemble cached nights, define the pre-registered splits, and cache frozen-encoder hidden states.
python data.py cache <size> [perm]   -> DATA_DIR/data/cache_w5ft/<size>[_perm]_hid.npy (N, 2, n_tok, D) fp16
                                        and <size>[_perm]_frozen.npy (N, D) frozen token mean (avg of 2 windows)
"""
import glob
import json
import os
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
WORK = "DATA_DIR/data/work_w5ft"
CACHE = os.environ.get("W5FT_CACHE", "DATA_DIR/data/cache_w5ft")
RES = os.path.join(os.path.dirname(HERE), "results")
LABS = ["BOAS", "HMC", "ZAN", "SURREY"]
K_OF = {"xtiny": 5, "tiny": 11, "small": 11}  # pre-registered: unfreeze the last block only
os.makedirs(CACHE, exist_ok=True)


def files():
    u = json.load(open(os.environ.get("W5FT_UNITS", f"{RES}/units.json")))["units"]
    return [f"{WORK}/{lab}/{unit}.npz" for lab, unit in u]


def load_meta():
    """Everything except the raw windows (small)."""
    cols = {k: [] for k in ("hand", "y", "t_frac")}
    lab, night, hmc_lp = [], [], []
    for f in files():
        z = np.load(f, allow_pickle=False)
        n = len(z["y"])
        for k in cols:
            cols[k].append(z[k])
        lab += [str(z["lab"])] * n
        night += [f"{z['lab']}/{z['unit']}"] * n
        hmc_lp += [str(z["hmc_lp"])] * n
    d = {k: np.concatenate(v) for k, v in cols.items()}
    d.update(lab=np.array(lab), night=np.array(night), hmc_lp=np.array(hmc_lp))
    return d


def load_windows():
    xs, pos = [], None
    for f in files():
        z = np.load(f, allow_pickle=False)
        xs.append(z["x"]); pos = z["pos"]
    return np.concatenate(xs), pos  # (N, 2, C, T) fp16


def _order(key, items):
    return sorted(items, key=lambda u: zlib.crc32(f"W5FT/{key}/{u}".encode()))


def val_nights(nights_by_lab, frac=0.2, key="val"):
    """Pre-registered: within each lab's training nights, the first ceil(20%) nights in crc32 order are validation."""
    val = []
    for lab, ns in nights_by_lab.items():
        o = _order(f"{key}/{lab}", sorted(ns))
        val += o[:max(1, int(np.ceil(frac * len(o))))]
    return set(val)


def splits(d):
    """Returns list of dicts: setting, fold, test_lab, idx_train, idx_val, idx_test (epoch row indices)."""
    nights = d["night"]
    labs_of = {n: n.split("/")[0] for n in np.unique(nights)}
    out = []
    # Setting B: leave-one-lab-out; validation from the training labs only
    for L_ in LABS:
        tr_n = {lab: [n for n, l in labs_of.items() if l == lab] for lab in LABS if lab != L_}
        vn = val_nights(tr_n, key=f"B/{L_}")
        te = np.where(d["lab"] == L_)[0]
        trall = np.where(d["lab"] != L_)[0]
        va = trall[np.isin(nights[trall], list(vn))]
        tr = trall[~np.isin(nights[trall], list(vn))]
        out.append(dict(setting="B", fold=L_, test_lab=L_, tr=tr, va=va, te=te))
    # Setting A: within lab, 3 folds by night (crc32 order, round robin), validation = 20% of training nights
    for L_ in LABS:
        ns = _order(f"A/{L_}", sorted(n for n, l in labs_of.items() if l == L_))
        for f in range(3):
            te_n = set(ns[f::3])
            tr_n = [n for n in ns if n not in te_n]
            vn = val_nights({L_: tr_n}, key=f"A/{L_}/{f}")
            rows = np.where(d["lab"] == L_)[0]
            te = rows[np.isin(nights[rows], list(te_n))]
            va = rows[np.isin(nights[rows], list(vn))]
            tr = rows[~np.isin(nights[rows], list(te_n | vn))]
            out.append(dict(setting="A", fold=f"{L_}{f}", test_lab=L_, tr=tr, va=va, te=te))
    for s in out:
        assert not set(nights[s["tr"]]) & set(nights[s["te"]]), "train/test night overlap"
        assert not set(nights[s["va"]]) & set(nights[s["te"]]), "val/test night overlap"
        assert not set(nights[s["tr"]]) & set(nights[s["va"]]), "train/val night overlap"
        if s["setting"] == "B":
            assert s["test_lab"] not in set(d["lab"][s["tr"]]) | set(d["lab"][s["va"]]), "held-out lab leaked"
    return out


def cache(size, perm=False):
    import torch
    torch.set_num_threads(int(os.environ.get("NTHREADS", "4")))
    import w3lib as L
    import ftlib as F
    tag = f"{size}{'_perm' if perm else ''}"
    p_h, p_f = f"{CACHE}/{tag}_hid.npy", f"{CACHE}/{tag}_frozen.npy"
    if os.path.exists(p_h) and os.path.exists(p_f):
        print("cached", tag); return
    x, pos = load_windows()
    N = len(x)
    enc = L.encoder(size, perm=perm)
    flat = x.reshape(N * 2, *x.shape[2:])
    hid, fm = F.cache_hidden(enc, flat, pos, K_OF[size])
    hid = hid.reshape(N, 2, *hid.shape[1:])
    fm = fm.reshape(N, 2, -1).mean(1)
    np.save(p_h + ".tmp.npy", hid); os.replace(p_h + ".tmp.npy", p_h)
    np.save(p_f + ".tmp.npy", fm.astype(np.float32)); os.replace(p_f + ".tmp.npy", p_f)
    print("cached", tag, hid.shape, fm.shape)


if __name__ == "__main__":
    if sys.argv[1] == "cache":
        cache(sys.argv[2], perm=len(sys.argv) > 3 and sys.argv[3] == "perm")
    elif sys.argv[1] == "splits":
        d = load_meta()
        for s in splits(d):
            print(s["setting"], s["fold"], len(s["tr"]), len(s["va"]), len(s["te"]),
                  len(np.unique(d["night"][s["tr"]])), len(np.unique(d["night"][s["va"]])), len(np.unique(d["night"][s["te"]])))
