"""attn.py: pre-registered secondary S7. Attention pooling (CHECK readout recipe, readouts.fit_attn, unchanged settings)
on UBM-base and PERM-base tokens, N in {1, 2, 4, all}, first 10 draws, compared with UBM-base token mean on the same draws.
Resumable per (task, tokens, N, draw). Output: results/attn/<task>__<tok>.npz and results/attn_summary.json."""
import glob, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A

TOKD = "DATA_DIR/data/work_w4"
OUT = f"{A.RES}/attn"; os.makedirs(OUT, exist_ok=True)
NS_ATT = [1, 2, 4, "all"]; ND = 10


def fit_attn(T, y, idx_tr, seed=0, epochs=30, batch=256, heads=4, lr=1e-3, wd=1e-2):
    """Copied from CHECK readout readouts.fit_attn (unchanged hyperparameters)."""
    import torch, torch.nn as nn
    torch.manual_seed(seed); torch.set_num_threads(int(os.environ.get("ATTN_THREADS", "4")))
    D = T.shape[2]; classes = np.unique(y[idx_tr]); K = int(y.max()) + 1
    class Head(nn.Module):
        def __init__(s):
            super().__init__(); s.ln = nn.LayerNorm(D); s.q = nn.Parameter(torch.randn(heads, D) * D ** -0.5)
            s.drop = nn.Dropout(0.1); s.out = nn.Linear(heads * D, K)
        def forward(s, t):
            t = s.ln(t); a = torch.softmax(torch.einsum("ntd,hd->nht", t, s.q) * D ** -0.5, -1)
            return s.out(s.drop(torch.einsum("nht,ntd->nhd", a, t).reshape(len(t), -1)))
    net = Head(); opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=wd)
    cnt = np.bincount(y[idx_tr], minlength=K).astype(float); w = np.where(cnt > 0, len(idx_tr) / (len(classes) * np.maximum(cnt, 1)), 0)
    lossf = nn.CrossEntropyLoss(weight=torch.tensor(w, dtype=torch.float32))
    rng = np.random.default_rng(seed); idx_tr = np.sort(np.asarray(idx_tr))
    Xtr = torch.from_numpy(np.asarray(T[idx_tr], np.float32)); ytr = torch.from_numpy(y[idx_tr].astype(np.int64))
    net.train()
    for ep in range(epochs):
        order = rng.permutation(len(Xtr))
        for i in range(0, len(order), batch):
            b = order[i:i + batch]; opt.zero_grad(); loss = lossf(net(Xtr[b]), ytr[b]); loss.backward(); opt.step()
    net.eval(); del Xtr
    def f(idx):
        out = []
        with torch.no_grad():
            for i in range(0, len(idx), 1024):
                out.append(torch.log_softmax(net(torch.from_numpy(np.asarray(T[idx[i:i + 1024]], np.float32))), -1).numpy())
        L = np.concatenate(out)
        return L[:, 1] - L[:, 0] if K == 2 else np.exp(L)
    return f


def token_memmap(task, key, units):
    p = f"{TOKD}/{task}_{key}_all.npy"
    if os.path.exists(p):
        return np.load(p, mmap_mode="r")
    parts = [np.load(f"{TOKD}/{task}_tok/{u}_{key}.npy", mmap_mode="r") for u in units]
    n = sum(len(x) for x in parts)
    mm = np.lib.format.open_memmap(p + ".tmp.npy", mode="w+", dtype=np.float16, shape=(n,) + parts[0].shape[1:])
    i = 0
    for x in parts:
        mm[i:i + len(x)] = x; i += len(x)
    mm.flush(); del mm; os.replace(p + ".tmp.npy", p)
    return np.load(p, mmap_mode="r")


def main():
    for task in A.RUN_TASKS:
        Bk, y, g, units, test, pool, draws = A.task_data(task)
        te = np.where(np.isin(g, test))[0]
        for key, name in (("tok_b", "ATT-b"), ("tok_pb", "ATT-pb")):
            out_p = f"{OUT}/{task}__{name}.npz"
            if os.path.exists(out_p):
                continue
            T = token_memmap(task, key, units)
            assert len(T) == len(y), (task, key, T.shape, len(y))
            res = {}
            for N in NS_ATT:
                dl = draws[N][:ND]
                preds = []
                for di, d in enumerate(dl):
                    tr = np.where(np.isin(g, d))[0]
                    f = fit_attn(T, y, tr, seed=0)
                    P = f(te)
                    preds.append(P.astype(np.float32) if task != "sleep" else A.conf_per_person(y[te], P, g[te], test))
                    print(task, name, N, di, flush=True)
                res[str(N)] = np.stack(preds)
            np.savez(out_p + ".tmp.npz", **res); os.replace(out_p + ".tmp.npz", out_p)
    summarize()


def summarize():
    rng = np.random.default_rng(777); B = 2000
    import boot as BT
    out = {}
    for task in A.TASKS:
        Bk, y, g, units, test, pool, draws = A.task_data(task)
        te = np.isin(g, test); yte = y[te]; pidx = np.searchsorted(test, g[te])
        Wp = np.stack([np.bincount(rng.integers(0, len(test), len(test)), minlength=len(test)) for _ in range(B)]).astype(float)
        didx = {N: rng.integers(0, ND if N != "all" else 1, (B, ND if N != "all" else 1)) for N in NS_ATT}
        srcs = {"ATT-b": f"{OUT}/{task}__ATT-b.npz", "ATT-pb": f"{OUT}/{task}__ATT-pb.npz",
                "UBM-b (mean)": f"{A.RES}/fits/{task}__UBM-b__C0.1.npz", "PERM-b (mean)": f"{A.RES}/fits/{task}__PERM-b__C0.1.npz"}
        boots = {}
        out[task] = {}
        for nm, p in srcs.items():
            if not os.path.exists(p):
                continue
            d = np.load(p); out[task][nm] = {}; boots[nm] = {}
            for N in NS_ATT:
                P = d[str(N)][:ND] if N != "all" else d["all"]
                if task == "sleep":
                    pt = A.kappa_from_conf(P.sum(1))
                    flat = P.reshape(len(P), len(test), -1).astype(float)
                    M = np.stack([A.kappa_from_conf((Wp @ flat[k]).reshape(B, 5, 5)) for k in range(len(P))], 1)
                else:
                    pt = np.array([A.auc(yte, p) for p in P])
                    M = np.stack([BT.weighted_auc(yte, p, Wp[:, pidx]) for p in P], 1)
                bt = np.take_along_axis(M, didx[N], 1).mean(1); boots[nm][N] = bt
                out[task][nm][str(N)] = dict(mean=float(pt.mean()), ci95=[float(x) for x in np.percentile(bt, [2.5, 97.5])])
        for a, b in (("ATT-b", "UBM-b (mean)"), ("ATT-b", "ATT-pb")):
            if a in boots and b in boots:
                da = A.aulc(*[boots[a][N] for N in (1, 2, 4)]) - A.aulc(*[boots[b][N] for N in (1, 2, 4)])
                pa = A.aulc(*[out[task][a][str(N)]["mean"] for N in (1, 2, 4)]) - A.aulc(*[out[task][b][str(N)]["mean"] for N in (1, 2, 4)])
                out[task][f"dAULC {a} - {b}"] = dict(delta=float(pa), ci95=[float(x) for x in np.percentile(da, [2.5, 97.5])])
    json.dump(out, open(f"{A.RES}/attn_summary.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    summarize() if "--summary" in sys.argv else main()
