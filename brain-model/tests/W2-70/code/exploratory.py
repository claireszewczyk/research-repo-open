"""Exploratory checks, NOT pre-registered (added after primary ds003029 results were seen; labelled as such).
E1 difference-in-differences: chaotic Δ(orig−IAAFT) vs the same Δ for i.i.d./noise signals (surrogate-offset artefact).
E2 where synthetic logits sit relative to real windows (out-of-distribution check).
E3 how much of UBM's synthetic seizure logit a spectral-only HAND subset explains (R², grouped CV).
E4 correlation of UBM seizure logit with 1/f slope and spectral entropy across all synthetic windows."""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

RES = f"{lib.W2}/results"
S = dict(np.load(f"{lib.WORK}/synth_feats.npz", allow_pickle=True))
summ = json.load(open(f"{RES}/summary.json"))
out = {}
for ds in ["ds003029", "ds004100"]:
    d = dict(np.load(f"{lib.WORK}/{ds}_feats.npz", allow_pickle=True))
    C = summ[f"{ds}_synth"]["probes"]["ubm"]["C"]
    pr = lib.make_probe(C).fit(d["orig_ubm"], d["y"].astype(int))
    real_logit = pr.decision_function(d["orig_ubm"])
    o = {}
    # E1
    t = pd.read_csv(f"{RES}/{ds}_synthetic_recording_logits.tsv", sep="\t")
    for m in ["ubm", "perm0", "perm1", "perm2", "hand"]:
        a = t[(t.model == m) & (t.variant == "orig")].set_index(["sig", "level", "seed"])["mean_logit"]
        b = t[(t.model == m) & (t.variant == "iaaft")].set_index(["sig", "level", "seed"])["mean_logit"]
        dd = (a - b).reset_index()
        ch = dd[dd.sig.isin(["lorenz", "rossler", "logistic"])]["mean_logit"]
        iid = dd[dd.sig.isin(["pi", "prng", "pink"])]["mean_logit"]
        o[f"E1_{m}"] = dict(chaos_delta=float(ch.mean()), noise_delta=float(iid.mean()),
                            diff_in_diff=float(ch.mean() - iid.mean()),
                            mannwhitney_p_greater=float(stats.mannwhitneyu(ch, iid, alternative="greater").pvalue))
    # E2
    pct = {}
    for v in ["orig", "iaaft"]:
        z = pr.decision_function(S[f"{v}_ubm"])
        pct[v] = pd.Series(stats.percentileofscore(real_logit, z)).groupby(S["sig"]).median().to_dict()
    o["E2_median_percentile_of_real_logits"] = pct
    o["E2_real_logit_quantiles"] = dict(zip(["p1", "p50", "p99"], np.percentile(real_logit, [1, 50, 99]).tolist()))
    o["E2_real_seizure_logit_median"] = float(np.median(real_logit[d["y"] == 1]))
    # E3 / E4
    Vs = ["orig", "iaaft", "ft", "shuf", "slopenoise"]
    H = np.vstack([S[f"{v}_hand"] for v in Vs])
    Z = np.concatenate([pr.decision_function(S[f"{v}_ubm"]) for v in Vs])
    grp = np.tile(S["seed"], len(Vs))
    names = lib.HAND_NAMES
    spec = [i for i, n in enumerate(names) if n.startswith("rel_") or n in ("log_totpow", "slope", "offset", "sef90", "spec_entropy", "hj_mobility", "hj_complexity")]
    nonlin = [i for i, n in enumerate(names) if n.startswith("pe") or n.startswith("trev") or n in ("skew", "kurt", "maxabs_iqr")]
    for name, cols in [("all", list(range(H.shape[1]))), ("spectral_only", spec), ("nonlinear_only", nonlin)]:
        pred = np.zeros(len(Z))
        for tr, te in GroupKFold(5).split(H, Z, grp):
            pred[te] = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-3, 4, 15))).fit(H[tr][:, cols], Z[tr]).predict(H[te][:, cols])
        o[f"E3_r2_{name}"] = float(1 - ((Z - pred) ** 2).mean() / Z.var())
    o["E4_spearman_logit_vs_slope"] = float(stats.spearmanr(Z, H[:, names.index("slope")]).statistic)
    o["E4_spearman_logit_vs_spec_entropy"] = float(stats.spearmanr(Z, H[:, names.index("spec_entropy")]).statistic)
    o["E4_spearman_logit_vs_perm_entropy4"] = float(stats.spearmanr(Z, H[:, names.index("pe4")]).statistic)
    # same on real data: what predicts the real seizure logit?
    pred = np.zeros(len(real_logit))
    for tr, te in GroupKFold(5).split(d["orig_hand"], real_logit, d["patient"]):
        pred[te] = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-3, 4, 15))).fit(d["orig_hand"][tr][:, spec], real_logit[tr]).predict(d["orig_hand"][te][:, spec])
    o["E3_real_r2_spectral_only"] = float(1 - ((real_logit - pred) ** 2).mean() / real_logit.var())
    out[ds] = o
json.dump(out, open(f"{RES}/exploratory.json", "w"), indent=1)
print(json.dumps(out, indent=1))
