"""Secondary: cross-subject (leave-one-subject-out within each half). Features z-scored per subject on ALL of that
subject's trials (label-free). usage: xsub.py ARM[,ARM...] -> results/xsub.json"""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tcommon as T
import analyze as A


def main():
    import torch; torch.set_num_threads(4)
    arms = sys.argv[1].split(",")
    tg = np.load(f"{T.CACHE}/targets.npz"); Yall = tg["clip"].astype(np.float64); r = {c: i for i, c in enumerate(tg["concepts"])}
    path = f"{A.RES}/xsub.json"
    out = json.load(open(path)) if os.path.exists(path) else {}
    for arm in arms:
        for h, subs in (("A", T.HALF_A), ("B", T.HALF_B)):
            key = f"{h}|{arm}"
            if key in out: continue
            F, E = {}, {}
            for s in subs:
                x = A.load_arm(s, arm)
                F[s] = ((x - x.mean(0)) / (x.std(0) + 1e-6)).astype(np.float32)  # per-subject, label-free, all trials
                E[s] = dict(np.load(f"{T.CACHE}/sub-{s}_meta.npz"))
            test_concepts = np.unique(E[subs[0]]["concept"][E[subs[0]]["is_test"]])
            res = {}
            for s in subs:
                tr_s = [t for t in subs if t != s]
                masks = {t: (~E[t]["is_test"]) & ~np.isin(E[t]["concept"], test_concepts) for t in tr_s}
                Xtr = np.concatenate([F[t][masks[t]] for t in tr_s]); ctr = np.concatenate([E[t]["concept"][masks[t]] for t in tr_s])
                Yr = Yall[[r[c] for c in ctr]]; mu, sd = Yr.mean(0), Yr.std(0) + 1e-6; Ytr = (Yr - mu) / sd
                rng = np.random.default_rng(0); trc = np.unique(ctr); valc = rng.choice(trc, int(0.2 * len(trc)), replace=False)
                isv = np.isin(ctr, valc)
                m = A.EigRidge(Xtr[~isv]); Zv = m.transform(Xtr[isv])
                sc = [float(A.rowcorr(Zv @ m.coef(Ytr[~isv], a * m.n), Ytr[isv]).mean()) for a in A.ALPHAS_REL]
                a_best = A.ALPHAS_REL[int(np.argmax(sc))]
                del m, Zv
                m = A.EigRidge(Xtr); B = m.coef(Ytr, a_best * m.n)
                te = E[s]["is_test"]; ev_te = {k: v[te] for k, v in E[s].items()}
                Ycand = (Yall[[r[c] for c in test_concepts]] - mu) / sd
                o, _ = A.evaluate(m.transform(F[s][te]) @ B, ev_te, Ycand, test_concepts)
                res[s] = {k: o[k] for k in ("avg_top5_N200", "avg_top1_N200", "st_top5_N200")}
                print(h, arm, s, res[s], flush=True)
                del m, Xtr
            out[key] = res
            json.dump(out, open(path + ".tmp", "w"), indent=1); os.replace(path + ".tmp", path)


if __name__ == "__main__":
    main()
