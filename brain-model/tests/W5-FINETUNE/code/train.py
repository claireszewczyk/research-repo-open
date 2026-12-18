"""train.py <setting> <fold> <arm> <size> <seed> [--dry]
arm: ft (fine-tune last block of pretrained encoder), pft (same from PERM seed-7 weights), cnn (scratch CNN,
matched trainable-parameter count). Resumable: a checkpoint (model, optimiser, scheduler, RNG, best state,
history) is written atomically after every training epoch to DATA_DIR/ckpt_w5ft (never uploaded).
Output: results/runs/<setting>_<fold>_<arm>_<size>_s<seed>.npz with val/test epoch probabilities,
tail features for test+val epochs (for lab-ID), and the training history."""
import json
import os
import sys
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data as Dm  # noqa: E402
import ftlib as F  # noqa: E402

CKPT = "DATA_DIR/ckpt_w5ft"
RUNS = f"{Dm.RES}/runs"
os.makedirs(CKPT, exist_ok=True); os.makedirs(RUNS, exist_ok=True)
# ---- pre-registered hyper-parameters ----
MAX_EPOCHS, PATIENCE, BATCH = 15, 4, 64
LR_TAIL, LR_HEAD, LR_CNN, WD = 1e-4, 1e-3, 1e-3, 0.01


def kappa(y, p):
    cm = np.bincount(y * 5 + p, minlength=25).reshape(5, 5)
    n = cm.sum(); po = np.trace(cm) / n; pe = (cm.sum(0) * cm.sum(1)).sum() / n ** 2
    return (po - pe) / (1 - pe)


def cnn_width(target):
    best = None
    for w in range(32, 400, 8):
        n = F.n_params(F.SmallCNN(w))
        if best is None or abs(n - target) < abs(best[1] - target):
            best = (w, n)
    return best


def build_model(arm, size):
    import w3lib as L
    enc = L.encoder(size, perm=(arm == "pft"))
    tail = F.Tail(enc, Dm.K_OF[size])
    if arm in ("ft", "pft"):
        return tail, F.n_params(tail)
    w, n = cnn_width(F.n_params(tail))
    return F.SmallCNN(w), n


def main(setting, fold, arm, size, seed, dry=False):
    torch.set_num_threads(int(os.environ.get("NTHREADS", "2")))
    rid = f"{setting}_{fold}_{arm}_{size}_s{seed}" + ("_dry" if dry else "")
    out = f"{RUNS}/{rid}.npz"
    if os.path.exists(out):
        print("done", rid); return
    d = Dm.load_meta()
    sp = [s for s in Dm.splits(d) if s["setting"] == setting and s["fold"] == fold][0]
    y = d["y"].astype(np.int64)
    if dry:  # timing/plumbing check with shuffled labels
        rng0 = np.random.default_rng(0); y = rng0.permutation(y)
        sp = {k: (v[:: max(1, len(v) // 400)] if isinstance(v, np.ndarray) else v) for k, v in sp.items()}
    if arm == "cnn":
        X, _ = Dm.load_windows()
    else:
        X = np.load(f"{Dm.CACHE}/{size}{'_perm' if arm == 'pft' else ''}_hid.npy", mmap_mode="r")
    torch.manual_seed(seed); np.random.seed(seed)
    model, n_par = build_model(arm, size)
    if arm == "cnn":
        opt = torch.optim.AdamW(model.parameters(), lr=LR_CNN, weight_decay=WD)
    else:
        opt = torch.optim.AdamW([{"params": [p for n, p in model.named_parameters() if not n.startswith("head")], "lr": LR_TAIL},
                                 {"params": model.head.parameters(), "lr": LR_HEAD}], weight_decay=WD)
    tr = sp["tr"]
    steps_per_epoch = int(np.ceil(2 * len(tr) / BATCH))
    total = steps_per_epoch * MAX_EPOCHS
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / steps_per_epoch) *
                                              0.5 * (1 + np.cos(np.pi * min(1.0, s / total))))
    cw = np.bincount(y[tr], minlength=5).astype(float)
    cw = torch.tensor(cw.sum() / (5 * np.maximum(cw, 1)), dtype=torch.float32)
    ck = f"{CKPT}/{rid}.pt"
    state = dict(epoch=0, best=-np.inf, best_state=None, bad=0, hist=[])
    if os.path.exists(ck):
        c = torch.load(ck, weights_only=False)
        model.load_state_dict(c["model"]); opt.load_state_dict(c["opt"]); sched.load_state_dict(c["sched"])
        torch.set_rng_state(c["torch_rng"]); state = c["state"]; rng = c["np_rng"]
        print("resumed", rid, "at epoch", state["epoch"], flush=True)
    else:
        rng = np.random.default_rng(seed)

    def batch_x(rows, w):
        xb = np.asarray(X[rows, w], np.float32)
        return torch.from_numpy(xb)

    def predict(rows, feats=False):
        model.eval(); P, Fe = [], []
        with torch.no_grad():
            for i in range(0, len(rows), 128):
                r = rows[i:i + 128]
                ps, fs = 0, 0
                for w in (0, 1):
                    f = model.features(batch_x(r, w)); ps = ps + Fn.softmax(model.head(f), -1) / 2; fs = fs + f / 2
                P.append(ps.numpy()); Fe.append(fs.numpy())
        return np.concatenate(P), (np.concatenate(Fe) if feats else None)

    t0 = time.time()
    while state["epoch"] < MAX_EPOCHS and state["bad"] < PATIENCE:
        model.train()
        pairs = np.stack(np.meshgrid(tr, [0, 1], indexing="ij"), -1).reshape(-1, 2)
        pairs = pairs[rng.permutation(len(pairs))]
        tl = 0.0
        for i in range(0, len(pairs), BATCH):
            b = pairs[i:i + BATCH]
            xb = torch.from_numpy(np.stack([np.asarray(X[r, w], np.float32) for r, w in b]))
            loss = Fn.cross_entropy(model(xb), torch.from_numpy(y[b[:, 0]]), weight=cw)
            opt.zero_grad(); loss.backward(); opt.step(); sched.step(); tl += loss.item() * len(b)
        pv, _ = predict(sp["va"])
        kv = kappa(y[sp["va"]], pv.argmax(1))
        state["epoch"] += 1
        state["hist"].append(dict(epoch=state["epoch"], train_loss=tl / len(pairs), val_kappa=float(kv),
                                  t=round(time.time() - t0, 1)))
        if kv > state["best"]:
            state["best"], state["bad"] = float(kv), 0
            state["best_state"] = {k: v.clone() for k, v in model.state_dict().items()}
        else:
            state["bad"] += 1
        torch.save(dict(model=model.state_dict(), opt=opt.state_dict(), sched=sched.state_dict(),
                        torch_rng=torch.get_rng_state(), np_rng=rng, state=state), ck + ".tmp")
        os.replace(ck + ".tmp", ck)
        print(rid, state["hist"][-1], flush=True)
    model.load_state_dict(state["best_state"])
    pv, fv = predict(sp["va"], feats=True)
    pt, ft = predict(sp["te"], feats=True)
    np.savez_compressed(out + ".tmp.npz", va=sp["va"], te=sp["te"], p_va=pv, p_te=pt, f_va=fv.astype(np.float16),
                        f_te=ft.astype(np.float16), n_params=n_par, hist=json.dumps(state["hist"]),
                        best_val_kappa=state["best"])
    os.replace(out + ".tmp.npz", out)
    print("saved", rid, "params", n_par, "best val kappa", round(state["best"], 4), "test kappa",
          round(kappa(y[sp["te"]], pt.argmax(1)), 4), f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], a[2], a[3], int(a[4]), dry="--dry" in a)
