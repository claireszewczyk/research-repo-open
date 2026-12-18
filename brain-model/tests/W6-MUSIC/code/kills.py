"""Kill tests K2, K3, K4, K6 and sensitivity checks, using the frozen selections in t1_primary.json.
Usage: kills.py [k2 k3a k3b k4 k6 sens audio]"""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import t1
from t1 import run_cv, arm_matrix, RES, D, REC, y_all, subj_all
from w6lib import atomic_json, zscore_by, CACHE
from w6data import HALF_A, HALF_B, folds_of, load_emb
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import balanced_accuracy_score
P = json.load(open(f"{RES}/t1_primary.json"))
DIRS = ["A->B", "B->A"]
half = lambda h: HALF_A if h == "A" else HALF_B
out = json.load(open(f"{RES}/t1_kills.json")) if os.path.exists(f"{RES}/t1_kills.json") else {}
mean = lambda ba: float(np.mean(list(ba.values())))
todo = sys.argv[1:] or ["k2", "k3a", "k3b", "k4", "k6", "sens", "audio"]


def best_clf(direction): return P[direction]["best_ubm"].split(":")[1]


def rec_level(F):
    """One row per file, 5-fold GroupKFold over all 20 participants, LR (C=0.1)."""
    y, g = REC["song"], REC["subj"]; pred = np.zeros(len(y), int)
    for f in folds_of(list(range(1, 21)), 5, seed=1):
        te = np.isin(g, f); sc = StandardScaler().fit(F[~te])
        pred[te] = LogisticRegression(C=0.1, max_iter=1000).fit(sc.transform(F[~te]), y[~te]).predict(sc.transform(F[te]))
    return float(np.mean([balanced_accuracy_score(y[g == s], pred[g == s]) for s in range(1, 21)]))


for direction in DIRS:
    conf = half(P[direction]["conf_half"]); bu = P[direction]["best_ubm"]; bh = P[direction]["best_hand"]; clf = best_clf(direction)
    o = out.setdefault(direction, {}); o["ubm"] = P[direction]["ubm"]; o["hand"] = P[direction]["hand"]; o["delta"] = P[direction]["delta"]
    if "k2" in todo:
        o["K2_loud"] = mean(run_cv("loud", clf, conf)[0])
    if "k3a" in todo:
        o["K3a_emg"] = mean(run_cv("emg", clf, conf)[0])
    if "k3b" in todo:
        ua, uc = bu.split(":"); ha, hc = bh.split(":")
        if os.path.exists(f"{CACHE}/emb_ft_sub-001_{'base' if 'base' in ua else 'small'}_None.npz") or "ubm" not in ua:
            u = mean(run_cv(ua, uc, conf, drop_ft=True, emb_tag="_ft")[0])
            h = mean(run_cv(ha, hc, conf, drop_ft=True)[0]) if ha != "trf" else mean(run_cv("trf", "lr", conf)[0])
            o["K3b_noFT"] = dict(ubm=u, hand=h, delta=u - h)
    if "k4" in todo:
        o["K4_drift_rec_BA"] = rec_level(REC["drift"])
        # drift regressed out of the best UBM arm (file-level drift broadcast to windows)
        R = np.zeros((len(y_all), REC["drift"].shape[1]), np.float32)
        for i, (s, k) in enumerate(zip(REC["subj"], REC["song"])): R[(subj_all == s) & (y_all == k)] = REC["drift"][i]
        ua, uc = bu.split(":")
        o["K4_ubm_drift_resid"] = mean(run_cv(ua, uc, conf, resid=R)[0])
    if "k6" in todo:
        o["K6_reclev_rec_BA"] = rec_level(REC["reclev"])
        ua, uc = bu.split(":"); X, ne = arm_matrix(ua)
        grp = subj_all * 100 + y_all  # per-file z (removes each file's mean: deletes sustained song effects)
        o["K6_ubm_perfile_z"] = mean(run_cv(ua, uc, conf, Xstatic=(zscore_by(X, grp), ne))[0])
    if "sens" in todo:
        ua, uc = bu.split(":"); X, ne = arm_matrix(ua); keep = D["wk"] > 0
        # drop k=0 windows: score only on k>0 windows by training/testing with k=0 rows' labels unchanged but excluded from BA
        ba, _, pred = run_cv(ua, uc, conf)
        o["sens_ubm_BA_k>0"] = float(np.mean([balanced_accuracy_score(y_all[(subj_all == s) & keep], pred[(subj_all == s) & keep]) for s in conf]))
        ha, hc = bh.split(":"); ba, _, pred = run_cv(ha, hc if ha != "trf" else "lr", conf)
        o["sens_hand_BA_k>0"] = float(np.mean([balanced_accuracy_score(y_all[(subj_all == s) & keep], pred[(subj_all == s) & keep]) for s in conf]))
    atomic_json(f"{RES}/t1_kills.json", out); print(direction, o, flush=True)

if "audio" in todo:
    a = np.load(f"{CACHE}/audio.npz"); L = np.stack([a[f"loud_{k}"][j] for k, j in zip(y_all, D["wk"])])
    ba, _, _ = run_cv("audio_loud", "lr", list(range(1, 21)), Xstatic=(L, False))
    out["audio_only_loud_tempo_BA"] = mean(ba); atomic_json(f"{RES}/t1_kills.json", out); print("audio", mean(ba))
