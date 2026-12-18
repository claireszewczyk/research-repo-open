"""POST HOC: paired subject bootstrap for cross-lab sleep retrieval, UBM* (base_ch|z) vs HAND z vs PERM*."""
import json, sys, numpy as np
sys.path.insert(0, "."); import analyze as A, w6lib as L
Da, Db = A.dataset("D1_hmc"), A.dataset("D2_zan")
ya, yb = Da["y"][Da["mask"]], Db["y"][Db["mask"]]; sa, sb = Da["subj"][Da["mask"]], Db["subj"][Db["mask"]]
def vecs(base):
    Za = L.unit_z(Da["raw"][base], Da["zunit"])[Da["mask"]]; Zb = L.unit_z(Db["raw"][base], Db["zunit"])[Db["mask"]]
    X = L.l2n(np.nan_to_num(L.global_std(np.vstack([Za, Zb])))); na = len(Za); o = {}
    for d, (q, p, yq, yp) in {"hmc->zan": (slice(0, na), slice(na, None), ya, yb), "zan->hmc": (slice(na, None), slice(0, na), yb, ya)}.items():
        nb = np.argsort(-(X[q] @ X[p].T), 1)[:, :5]; o[d] = (yp[nb] == yq[:, None]).mean(1)
    return o
U, H, P = vecs("ubm_base_ch"), vecs("hand"), vecs("ubm_base_perm_ch"); out = {}
for d, (yq, sq) in {"hmc->zan": (ya, sa), "zan->hmc": (yb, sb)}.items():
    bd = A.paired_boot(U[d], H[d], yq, sq); bp = A.paired_boot(U[d], P[d], yq, sq, seed=3)
    out[d] = dict(ubm=L.macro(U[d], yq), hand=L.macro(H[d], yq), perm=L.macro(P[d], yq),
                  delta=L.macro(U[d], yq) - L.macro(H[d], yq), ci=[float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))],
                  ubm_minus_perm_ci=[float(np.percentile(bp, 2.5)), float(np.percentile(bp, 97.5))],
                  per_class_delta={int(c): float(U[d][yq == c].mean() - H[d][yq == c].mean()) for c in np.unique(yq)})
print(json.dumps(out, indent=1)); json.dump(out, open(f"{A.RES}/posthoc_crosslab_boot.json", "w"), indent=1)
