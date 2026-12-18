"""POST HOC (D-2). Not pre-registered; cannot change the verdict."""
import json, os, sys
import numpy as np
from scipy.stats import spearmanr
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A, s4lib as L

As = {l: A.load_lab(l) for l in A.LABS}
T = A.build_table(As)
R = json.load(open(f"{A.RES}/results.json")) if os.path.exists(f"{A.RES}/results.json") else \
    json.load(open(f"{A.RES}/partial_all.json"))
out = {"per_night": [], "s2_pair": {}}
# (a) + (c) per-night deltas, L0 LOLO
for tl in A.LABS:
    ti = T["lab"] == tl
    bs = R["primary"][tl]["best_sup"]; kind = bs.replace("_hand", "")
    E = A.experiment(T, ~ti, ti, knn_arms=("ubm",), sup_kinds=(kind,))
    arch_mix = np.bincount(E["ya"], minlength=5) / len(E["ya"])
    us, cu = A.cm_nights(E["yt"], E["preds"]["knn_ubm"].astype(int), E["ut"])
    _, cb = A.cm_nights(E["yt"], E["preds"][bs].astype(int), E["ut"])
    for u, a, b in zip(us, cu, cb):
        mix = a.sum(1) / a.sum()
        pred_mix = a.sum(0) / a.sum()
        out["per_night"].append(dict(lab=tl, night=str(u), k_knn=A.kappa_cm(a), k_sup=A.kappa_cm(b),
                                     wake_frac=float(mix[0]), tv_to_archive=float(0.5 * np.abs(mix - arch_mix).sum()),
                                     knn_pred_wake=float(pred_mix[0])))
pn = out["per_night"]; d = np.array([r["k_knn"] - r["k_sup"] for r in pn])
for key in ("wake_frac", "tv_to_archive"):
    x = np.array([r[key] for r in pn]); rho, p = spearmanr(d, x)
    out[f"spearman_delta_vs_{key}"] = dict(rho=float(rho), p=float(p))
    out[f"spearman_kknn_vs_{key}"] = dict(rho=float(spearmanr([r["k_knn"] for r in pn], x)[0]))
    out[f"spearman_ksup_vs_{key}"] = dict(rho=float(spearmanr([r["k_sup"] for r in pn], x)[0]))
out["nights_knn_ahead"] = f"{int((d > 0).sum())}/{len(d)}"
out["per_lab_night_sd"] = {l: dict(knn=float(np.std([r["k_knn"] for r in pn if r["lab"] == l])),
                                   sup=float(np.std([r["k_sup"] for r in pn if r["lab"] == l])),
                                   delta=float(np.std([r["k_knn"] - r["k_sup"] for r in pn if r["lab"] == l])))
                           for l in A.LABS}
# (b) S2 pair replication: Surrey -> BOAS, global std fitted on the UNION (S2 cross_lab), LR-HANDz comparator
from sklearn.linear_model import LogisticRegression
for sl, tl in (("surrey", "boas"), ("boas", "surrey")):
    mq, mp = (T["lab"] == tl) & (T["y"] >= 0), (T["lab"] == sl) & (T["y"] >= 0)
    r = {}
    for name, base in (("ubm", "ubm_base_ch"), ("perm", "ubm_base_perm_ch"), ("hand", "hand")):
        Z = np.vstack([T[base][mq], T[base][mp]]).astype(np.float64)
        Z = (Z - Z.mean(0)) / (Z.std(0) + 1e-8); n = mq.sum()
        nb, _ = A.topk(Z[:n], Z[n:], 20)
        yp = A.vote(nb, T["y"][mp])
        r[f"knn_{name}"] = A.kappa_cm(np.bincount(T["y"][mq] * 5 + yp, minlength=25).reshape(5, 5))
    Hq = T["hand"][mq].astype(np.float64); Hp = T["hand"][mp].astype(np.float64)
    Hq = (Hq - Hq.mean(0)) / (Hq.std(0) + 1e-8); Hp = (Hp - Hp.mean(0)) / (Hp.std(0) + 1e-8)   # S2: separate global_std
    lr = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(Hp, T["y"][mp])
    r["lr_handz_s2style"] = A.kappa_cm(np.bincount(T["y"][mq] * 5 + lr.predict(Hq), minlength=25).reshape(5, 5))
    out["s2_pair"][f"{sl}->{tl}"] = r
json.dump(out, open(f"{A.RES}/posthoc.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "per_night"}, indent=1))
