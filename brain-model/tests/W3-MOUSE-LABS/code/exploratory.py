"""EXPLORATORY (not pre-registered; written after seeing that UBM+HAND >> HAND but UBM+HANDz << HANDz).
E1 within-lab CV (GroupKFold(5) over mice inside each lab) vs leave-one-lab-out, for the key feature sets.
E2 paired UBM+HAND vs HANDz (is UBM+HAND better than simply dropping raw level from HAND?).
E3 UBM z-scored per recording (removes per-recording offsets, like HANDz) + HANDz, leave-one-lab-out.
E4 HAND kappa per lab and the gain in the lowest-HAND-kappa third of mice (premortem item 1).
Fixed C = 0.1 everywhere (no tuning) to keep it cheap. Usage: exploratory.py OUT.json"""
import json, os, sys, time
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import cohen_kappa_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3lib import WORK, zscore_by
T0 = time.time(); log = lambda *a: print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)
lr = lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000))


def kap_per_mouse(y, p, g):
    return {s: float(cohen_kappa_score(y[g == s], p[g == s])) if len(set(y[g == s]) | set(p[g == s])) > 1 else 0.0 for s in np.unique(g)}


def boot(a, b, n=2000):
    k = sorted(a); d = np.array([a[i] - b[i] for i in k]); r = np.random.default_rng(0)
    bs = [d[r.integers(0, len(d), len(d))].mean() for _ in range(n)]
    return dict(diff=float(d.mean()), ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], n=len(d))


M = np.load(f"{WORK}/mouse.npz"); y, g, lab = M["y"], M["sub"], M["lab"]
rec = np.array([f"{a}_{b}" for a, b in zip(g, M["run"])])
he, hm = np.load(f"{WORK}/mouse_hand_eeg.npy"), np.load(f"{WORK}/mouse_hand_emg.npy")
Hr = np.hstack([he, hm]); Hz = zscore_by(Hr, rec); HAND = np.hstack([Hr, Hz])
U = np.load(f"{WORK}/emb_mouse_ubm_Cz.npy"); P = np.load(f"{WORK}/emb_mouse_perm_Cz.npy"); Uz = zscore_by(U, rec); Pz = zscore_by(P, rec)
HEz = zscore_by(he, rec)
SETS2 = {"HANDeegz": HEz, "UBMz+HANDeegz": np.hstack([Uz, HEz]), "PERMz+HANDeegz": np.hstack([Pz, HEz]), "UBM+HANDeegz": np.hstack([U, HEz])}
sets = SETS2 if "--eeg-only" in sys.argv else {"HAND": HAND, "HANDz": Hz, "UBM": U, "UBM+HAND": np.hstack([U, HAND]), "UBM+HANDz": np.hstack([U, Hz]),
        "UBMz": Uz, "UBMz+HANDz": np.hstack([Uz, Hz]), "PERMz+HANDz": np.hstack([Pz, Hz])}
R = {"lolo": {}, "within_lab": {}}; pm = {"lolo": {}, "within_lab": {}}
for name, X in sets.items():
    p = np.zeros(len(y), int)
    for l in np.unique(lab):
        te = lab == l; p[te] = lr().fit(X[~te], y[~te]).predict(X[te])
    pm["lolo"][name] = kap_per_mouse(y, p, g)
    q = np.zeros(len(y), int)
    for l in np.unique(lab):
        idx = np.where(lab == l)[0]
        for tr, te in GroupKFold(min(5, len(set(g[idx])))).split(idx, groups=g[idx]):
            q[idx[te]] = lr().fit(X[idx[tr]], y[idx[tr]]).predict(X[idx[te]])
    pm["within_lab"][name] = kap_per_mouse(y, q, g)
    for k in pm:
        v = pm[k][name]
        R[k][name] = dict(kappa=float(np.mean(list(v.values()))),
                          per_lab={str(l): float(np.mean([v[s] for s in set(g[lab == l])])) for l in np.unique(lab)})
    log(name, "lolo", round(R["lolo"][name]["kappa"], 4), "within-lab", round(R["within_lab"][name]["kappa"], 4))
C = {}
for k in pm:
    pairs = [("UBMz+HANDeegz", "HANDeegz"), ("PERMz+HANDeegz", "HANDeegz"), ("UBMz+HANDeegz", "PERMz+HANDeegz"), ("UBM+HANDeegz", "HANDeegz")] if "--eeg-only" in sys.argv else None
    for a, b in pairs or [("UBM+HAND", "HAND"), ("UBM+HANDz", "HANDz"), ("UBM+HAND", "HANDz"), ("UBMz+HANDz", "HANDz"), ("PERMz+HANDz", "HANDz"),
                 ("UBMz+HANDz", "PERMz+HANDz"), ("HANDz", "HAND")]:
        C[f"{k}:{a}_vs_{b}"] = boot(pm[k][a], pm[k][b])
if "--eeg-only" in sys.argv: R["paired"] = C; json.dump(R, open(sys.argv[1], "w"), indent=1); [print(k, v) for k, v in C.items()]; sys.exit()
lowest = sorted(pm["lolo"]["HANDz"], key=pm["lolo"]["HANDz"].get)[:len(pm["lolo"]["HANDz"]) // 3]
C["lolo:lowest_third_HANDz:UBMz+HANDz_vs_HANDz"] = boot({s: pm["lolo"]["UBMz+HANDz"][s] for s in lowest}, pm["lolo"]["HANDz"])
R["paired"] = C
json.dump(R, open(sys.argv[1], "w"), indent=1); log("done")
for k, v in C.items(): print(k, v)
