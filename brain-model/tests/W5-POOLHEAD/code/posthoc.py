"""POST-HOC, EXPLORATORY (written after the preregistered results were seen; not part of the verdict).
Why does every learned stack lose ~0.03 kappa to GBM-HAND, even with PERM or HAND-MLP heads?
Arms: GBM-80 alone; learned stacker on GBM-80 alone; unbalanced stacker; equal-weight log-prob average."""
import sys, json, numpy as np
sys.argv = [sys.argv[0], "stats"]; sys.path.insert(0, "code")
import analyze as A
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

def stack(y_va, P_va, P_te, cw):
    Xv = np.log(np.concatenate(P_va, 1) + 1e-6); Xt = np.log(np.concatenate(P_te, 1) + 1e-6)
    m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, class_weight=cw, max_iter=2000)).fit(Xv, y_va)
    P = np.full((len(Xt), A.K), 1e-6); P[:, m.classes_] = m.predict_proba(Xt); return P.argmax(1)

d = A.Data(); R = {}
def put(n, f, p): R.setdefault(n, np.full(d.N, -1))[d.lab == f] = p
for f in range(4):
    _, tr, va, _ = A.fold_sets(d, f); gb = A.load(f"hand_gbm_f{f}")
    put("GBM-HAND", f, gb["p_full_te"].argmax(1)); put("GBM-80", f, gb["p_part_te"].argmax(1))
    put("Sbal-GBMonly", f, stack(d.y[va], [gb["p_part_va"]], [gb["p_part_te"]], "balanced"))
    put("Sunbal-GBMonly", f, stack(d.y[va], [gb["p_part_va"]], [gb["p_part_te"]], None))
    for h in ("UBMadv", "PERMadv", "MLPadv", "UBM"):
        pv, pt = A.head_probs(h, f)
        put(f"Sunbal-{h}", f, stack(d.y[va], [pv, gb["p_part_va"]], [pt, gb["p_part_te"]], None))
        put(f"AVG-{h}", f, (np.log(pt + 1e-6) + np.log(gb["p_part_te"] + 1e-6)).argmax(1))
cmp = A.Cmp(d, np.arange(d.N))
masks = {A.LABS[l]: d.night_lab[cmp.nights] == l for l in range(4)}
def re(a, b):
    pl = {u: cmp.delta(R[a], R[b], m) for u, m in masks.items()}
    r = A.re_hksj([pl[u]["d"] for u in pl], [pl[u]["se"] for u in pl])
    return dict(per_lab={u: round(pl[u]["d"], 4) for u in pl}, re_mu=round(r["mu"], 4), re_ci=[round(x, 4) for x in r["ci"]],
                p_one=round(r["p_one"], 4), pooled_d=round(cmp.delta(R[a], R[b])["d"], 4))
out = {"kappa_pooled": {k: round(float(A.kappa(d.y, v)), 4) for k, v in R.items()},
       "comparisons": {f"{a} vs {b}": re(a, b) for a, b in [
           ("GBM-80", "GBM-HAND"), ("Sbal-GBMonly", "GBM-HAND"), ("Sunbal-GBMonly", "GBM-HAND"),
           ("Sunbal-UBMadv", "GBM-HAND"), ("Sunbal-UBMadv", "Sunbal-PERMadv"), ("Sunbal-UBMadv", "Sunbal-MLPadv"),
           ("AVG-UBMadv", "GBM-HAND"), ("AVG-UBMadv", "AVG-PERMadv"), ("AVG-UBMadv", "AVG-MLPadv"), ("AVG-UBM", "GBM-HAND")]}}
json.dump(out, open("results/posthoc_stacker.json", "w"), indent=1); print(json.dumps(out, indent=1))
