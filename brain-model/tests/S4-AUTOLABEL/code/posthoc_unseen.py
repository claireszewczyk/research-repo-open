"""POST HOC (D-4): split by pretraining exposure. HMC (Alvarez2022Haaglanden) is in UBM EEG pretraining
(universal_brain/configs/eeg.yaml L106); BOAS, Surrey, ZAN are not. Unseen-only: HMC dropped from archive and targets."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A
UNSEEN = ["boas", "surrey", "zan"]
As = {l: A.load_lab(l) for l in A.LABS}
T = A.build_table(As)
out = {"evidence": "universal_brain/configs/eeg.yaml line 106: '- Alvarez2022Haaglanden' (EEG pretraining corpus-scaling additions); BOAS/Surrey/ZAN absent from all configs",
       "unseen_only": {}}
for tl in UNSEEN:
    ti = T["lab"] == tl; ai = np.isin(T["lab"], [l for l in UNSEEN if l != tl])
    E = A.experiment(T, ai, ti)
    kp = A.kappas(E); bs = A.best_sup(E)
    r = dict(kappa=kp, best_sup=bs, P=A.paired(E["cms"]["knn_ubm"], E["cms"][bs], seed=110),
             ubm_vs_perm=A.paired(E["cms"]["knn_ubm"], E["cms"]["knn_perm"], seed=120, n_swap=10))
    ua = T["unit"][ai][np.isin(T["y"][ai], A.CL5)]
    ln = A.label_null_knn(E["nb"]["ubm"], E["ya"], ua, E["yt"], E["ut"], seed=130)
    r["label_null_p"] = float((1 + (ln >= kp["knn_ubm"]).sum()) / (1 + len(ln)))
    E4 = A.experiment(T, ai, ti, knn_arms=("ubm", "perm"), classes=np.arange(1, 5)); b4 = A.best_sup(E4)
    r["noW"] = A.paired(E4["cms"]["knn_ubm"], E4["cms"][b4], seed=140, n_swap=10); r["noW_best_sup"] = b4
    out["unseen_only"][tl] = r
    print(tl, round(r["P"]["delta"], 3), r["P"]["ci"], "noW", round(r["noW"]["delta"], 3), r["noW"]["ci"], flush=True)
adj = A.holm([out["unseen_only"][l]["P"]["p"] for l in UNSEEN])
for l, a in zip(UNSEEN, adj):
    r = out["unseen_only"][l]; r["holm"] = float(a)
    r["pass_before_kills"] = bool(r["P"]["delta"] >= A.BAR and a < 0.05 and r["label_null_p"] < 0.05 and r["ubm_vs_perm"]["ci"][0] > 0)
    r["noW_kill"] = bool(r["noW"]["ci"][0] <= 0)
R = json.load(open(f"{A.RES}/results.json"))
out["hmc_seen_target_primary"] = dict(delta=R["primary"]["hmc"]["P"]["delta"], ci=R["primary"]["hmc"]["P"]["ci"],
                                      noW=R["K_WAKE"]["hmc"]["P"]["delta"])
out["lolo_primary_unseen_targets_with_hmc_in_archive"] = {l: R["primary"][l]["P"]["delta"] for l in UNSEEN}
json.dump(A.strip(out), open(f"{A.RES}/posthoc_unseen.json", "w"), indent=1, default=float)
print(json.dumps({l: {k: out["unseen_only"][l][k] for k in ("holm", "pass_before_kills", "noW_kill")} for l in UNSEEN}))
