"""Post-hoc K1 (D10/D15): retention = AUC(IAAFT ictal vs non-seizure)/AUC(orig ictal vs non-seizure), held-out patient folds,
same per-fold C as the main run. usage: chaos_k1.py ENC READOUT   (READOUT a or b; linear probe)"""
import sys, os, json, numpy as np, pandas as pd
from sklearn.model_selection import GroupKFold
sys.path.insert(0, "DATA_DIR/w2/code"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, ubmtok
OUT = "DATA_DIR/data/check/chaos"; RES = "DATA_DIR/check/results/chaos"
T7 = np.array([-0.08416110277175903, -0.016018718481063843, -0.009345999918878078], np.float32)
enc, ro = sys.argv[1], sys.argv[2]; size = enc.split("_")[0]; perm = 0 if "perm" in enc else None
M = dict(np.load(f"{OUT}/real_meta.npz")); y = M["y"].astype(int); g = M["patient"]; win = M["win"]; sz = np.where(y == 1)[0]
xs = np.load(f"{OUT}/real_iaaft_x.npy")
Ti = ubmtok.tokens_to_memmap(xs[:, None, :], np.broadcast_to(T7, (len(xs), 1, 3)), f"{OUT}/real_iaaft_{enc}.npy", size, perm, batch=256)
def feat(T):
    p = ubmtok.pooled(T, 1); return p["mean"] if ro == "a" else np.hstack([p["mean"], p["std"], p["max"]])
X = feat(np.load(f"{OUT}/real_{enc}.npy", mmap_mode="r")); XI = feat(Ti)
Cs = json.load(open(f"{RES}/{enc}_{ro}.json"))["C_per_fold"]
pos = {i: k for k, i in enumerate(sz)}; p = np.zeros(len(y)); ps = np.zeros(len(sz))
for (tr, te), C in zip(GroupKFold(5).split(X, y, g), Cs):
    m = lib.make_probe(C).fit(X[tr], y[tr]); p[te] = m.predict_proba(X[te])[:, 1]
    k = [pos[i] for i in te if i in pos]; ps[k] = m.predict_proba(XI[k])[:, 1]
s = pd.DataFrame({"w": win, "p": p, "y": y}).groupby("w", sort=False).agg(p=("p", "mean"), y=("y", "first"))
neg = s.p.values[s.y.values == 0]; a0 = lib.auc(s.y.values, s.p.values)
ss = pd.DataFrame({"w": win[sz], "p": ps}).groupby("w", sort=False)["p"].mean().values
a1 = lib.auc(np.r_[np.ones(len(ss)), np.zeros(len(neg))], np.r_[ss, neg])
out = dict(enc=enc, readout=ro, auc_orig=a0, auc_iaaft_ictal_vs_nonseizure=a1, retention=a1 / a0, K1_fires=bool(a1 / a0 >= 0.95))
print(out, flush=True); json.dump(out, open(f"{RES}/posthoc_K1_{enc}_{ro}.json", "w"), indent=1, default=float)
