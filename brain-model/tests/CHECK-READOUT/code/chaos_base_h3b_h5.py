"""D17 post-hoc: H3b and H5 for chaos base-(a) (original W2 70 definitions)."""
import sys, os, json, numpy as np, pandas as pd
from scipy import stats
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
sys.path.insert(0, "DATA_DIR/w2/code"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, ubmtok
OUT = "DATA_DIR/data/check/chaos"; RES = "DATA_DIR/check/results/chaos"; CHAOS = ["lorenz", "rossler", "logistic"]
M = dict(np.load(f"{OUT}/real_meta.npz")); y = M["y"].astype(int); SM = dict(np.load(f"{OUT}/synth_meta.npz")); S = np.load("DATA_DIR/data/work/synth.npz")
def mean_feat(path): return ubmtok.pooled(np.load(path, mmap_mode="r"), 1)["mean"]
def rec(vals): return pd.DataFrame({"sig": SM["sig"], "level": SM["level"], "seed": SM["seed"], "v": vals}).groupby(["sig", "level", "seed"])["v"].mean()
out, D = {}, {}
for enc in ["base", "base_perm0"]:
    C = json.load(open(f"{RES}/{enc}_a.json"))["H3"]["C_full"]
    m = lib.make_probe(C).fit(mean_feat(f"{OUT}/real_{enc}.npy"), y)
    Z = {v: m.decision_function(mean_feat(f"{OUT}/synth_{v}_{enc}.npy")) for v in ["orig", "iaaft"]}
    dd = (rec(Z["orig"]) - rec(Z["iaaft"])).reset_index(); dd = dd[dd.sig.isin(CHAOS)]
    D[enc] = dd["v"].values
    out[f"{enc}_per_level"] = dd.groupby("level")["v"].mean().to_dict()
    if enc == "base":
        H = np.vstack([lib.hand_features(S["orig"]), lib.hand_features(S["iaaft"])]); Zc = np.concatenate([Z["orig"], Z["iaaft"]])
        grp = np.tile(SM["seed"], 2); pred = np.zeros(len(Zc))
        for tr, te in GroupKFold(5).split(H, Zc, grp):
            pred[te] = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-3, 4, 15))).fit(H[tr], Zc[tr]).predict(H[te])
        r = Zc - pred; n = len(SM["sig"]); dr = (rec(r[:n]) - rec(r[n:])).reset_index(); dr = dr[dr.sig.isin(CHAOS)]["v"].values
        out["H5_base_a"] = dict(r2_hand_to_ubm_logit=float(1 - r.var() / Zc.var()), mean_resid_delta=float(dr.mean()),
                                p=float(stats.wilcoxon(dr, alternative="greater").pvalue), note="original H5 used 5 synthetic variants; here orig+IAAFT only")
d = D["base"] - D["base_perm0"]
out["H3b_base_a_minus_base_perm0_a"] = dict(mean=float(d.mean()), wilcoxon_p=float(stats.wilcoxon(d, alternative="greater").pvalue))
print(json.dumps(out, indent=1, default=float)); json.dump(out, open(f"{RES}/posthoc_D17_base_a.json", "w"), indent=1, default=float)
