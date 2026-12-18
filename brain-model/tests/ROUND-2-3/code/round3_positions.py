"""Round 3 position audit (docs/10_preregistration_round3_position_audit.md).
Q1 within-site mouse EEG, Q2 within-site mouse EMG-as-EEG, Q3 zero-shot with human and mouse declared at the same position."""
import json, os, sys, time
import numpy as np
from sklearn.model_selection import GridSearchCV, GroupKFold
from r2lib import WORK, embed, hand_features, preprocess_1ch, probe, fit_probe, per_animal_auc

OUT = sys.argv[1]
POS = ["Fp1", "Fz", "Cz", "Pz", "Oz", "C3", "T7", "O1"]
T0 = time.time()
log = lambda *a: print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def cached(name, fn):
    p = f"{WORK}/{name}.npy"
    if os.path.exists(p): return np.load(p)
    v = fn(); np.save(p, v); log("embedded", name, v.shape); return v


def posvec(ch, n):
    _, p = preprocess_1ch(np.random.default_rng(1).standard_normal(128 * 40), 128, [0.0], ch=ch)
    return np.repeat(p[:1], n, 0)


def lolo(X, y, g, lab, seed=0):
    """Leave-one-lab-out predictions; C from inner GroupKFold(3) over mice on a fixed 12k-window subsample."""
    rng = np.random.default_rng(seed); sub = rng.choice(len(y), min(12000, len(y)), replace=False)
    gs = GridSearchCV(probe(), {"logisticregression__C": [1e-2, 1e-1, 1, 10]}, cv=GroupKFold(3), scoring="roc_auc_ovr", n_jobs=4)
    gs.fit(X[sub], y[sub], groups=g[sub]); C = gs.best_params_["logisticregression__C"]
    L = np.zeros((len(y), 3))
    for l in np.unique(lab):
        te = lab == l
        m = probe(C).fit(X[~te], y[~te]); L[te] = np.log(np.clip(m.predict_proba(X[te]), 1e-9, 1))
    return L, C


def tasks(L, y, g):
    return {"NREM_vs_W": per_animal_auc(y, L[:, 1] - L[:, 0], g, 1, 0), "REM_vs_NREM": per_animal_auc(y, L[:, 2] - L[:, 1], g, 2, 1)}


def boot(a, b, n=2000, seed=0):
    rng = np.random.default_rng(seed); k = sorted(set(a) & set(b)); d = np.array([a[i] - b[i] for i in k])
    bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)]
    return [float(d.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]


def call(ubm, hand):
    """Pre-registered rule: R = range of UBM AUC; S = positions where sign(UBM-HAND) disagrees with the majority."""
    R = max(ubm.values()) - min(ubm.values())
    signs = [np.sign(ubm[p] - hand) for p in ubm]; maj = 1 if sum(signs) >= 0 else -1
    S = int(sum(s != maj for s in signs))
    verdict = "ROBUST" if (R <= 0.05 and S == 0) else ("FRAGILE" if (R > 0.10 or S >= 2) else "INTERMEDIATE")
    return dict(R=float(R), S=S, majority_ubm_vs_hand="UBM higher" if maj > 0 else "HAND higher", call=verdict)


def main():
    M = np.load(f"{WORK}/mouse.npz"); y, g, lab = M["y"], M["g"], M["lab"]
    E = np.load(f"{WORK}/mouse_emg.npz")
    assert (E["y"] == y).all() and (E["g"] == g).all(), "EMG windows must match EEG windows"
    H = np.load(f"{WORK}/human.npz")
    res = {"Q1_within_site_EEG": {}, "Q2_within_site_EMG": {}, "Q3_zero_shot_matched": {}}

    # HAND (position-free)
    hand_eeg = np.load(f"{WORK}/emb_mouse_HAND.npy")
    hand_emg = cached("emb_mouse_emg_HAND", lambda: hand_features(E["x"]))
    for q, Hf in [("Q1_within_site_EEG", hand_eeg), ("Q2_within_site_EMG", hand_emg)]:
        L, C = lolo(Hf, y, g, lab); t = tasks(L, y, g)
        res[q]["HAND"] = {k: v[0] for k, v in t.items()}; res[q]["_hand_per_mouse"] = {k: v[1] for k, v in t.items()}
        log(q, "HAND", res[q]["HAND"])
    hand_human = hand_features(H["x"])
    mh, _ = fit_probe(hand_human, H["y"], H["g"])
    Lh = np.log(np.clip(mh.predict_proba(hand_eeg), 1e-9, 1)); th = tasks(Lh, y, g)
    res["Q3_zero_shot_matched"]["HAND"] = {k: v[0] for k, v in th.items()}

    for ch in POS:
        pm = posvec(ch, len(y))
        # Q1
        ue = cached(f"emb_mouse_pos{ch}_UBM", lambda: embed(M["x"], pm))
        pe = cached(f"emb_mouse_pos{ch}_PERM0", lambda: embed(M["x"], pm, perm=0))
        r = {}
        for f, X in [("UBM", ue), ("PERM0", pe)]:
            L, C = lolo(X, y, g, lab); t = tasks(L, y, g)
            r[f] = {k: v[0] for k, v in t.items()}; r[f + "_C"] = C
            if f == "UBM": r["UBM_minus_HAND_ci"] = {k: boot(t[k][1], res["Q1_within_site_EEG"]["_hand_per_mouse"][k]) for k in t}
        res["Q1_within_site_EEG"][ch] = r; log("Q1", ch, r["UBM"], "PERM0", r["PERM0"])
        # Q2
        um = cached(f"emb_mouse_emg_pos{ch}_UBM", lambda: embed(E["x"], posvec(ch, len(y))))
        L, C = lolo(um, y, g, lab); t = tasks(L, y, g)
        res["Q2_within_site_EMG"][ch] = {"UBM": {k: v[0] for k, v in t.items()}, "UBM_C": C,
                                         "UBM_minus_HAND_ci": {k: boot(t[k][1], res["Q2_within_site_EMG"]["_hand_per_mouse"][k]) for k in t}}
        log("Q2", ch, res["Q2_within_site_EMG"][ch]["UBM"])
        # Q3
        hu = cached(f"emb_human_pos{ch}_UBM", lambda: embed(H["x"], posvec(ch, len(H["y"]))))
        m, C = fit_probe(hu, H["y"], H["g"])
        L = np.log(np.clip(m.predict_proba(ue), 1e-9, 1)); t = tasks(L, y, g)
        res["Q3_zero_shot_matched"][ch] = {"UBM": {k: v[0] for k, v in t.items()}, "C": C, "share_called_wake": float((L.argmax(1) == 0).mean())}
        log("Q3", ch, res["Q3_zero_shot_matched"][ch]["UBM"])

    summary = {}
    for q in res:
        summary[q] = {}
        for task in ["NREM_vs_W", "REM_vs_NREM"]:
            ubm = {p: res[q][p]["UBM"][task] for p in POS}
            summary[q][task] = dict(ubm_by_position=ubm, hand=res[q]["HAND"][task], **call(ubm, res[q]["HAND"][task]))
    for q in ["Q1_within_site_EEG", "Q2_within_site_EMG"]: res[q].pop("_hand_per_mouse")
    head = summary["Q2_within_site_EMG"]["NREM_vs_W"]["call"]
    answer = {"FRAGILE": "yes: round 1 needs a position sweep before its results mean anything",
              "ROBUST": "mostly protected: train and test sharing the position absorbs it",
              "INTERMEDIATE": "re-run recommended, lower priority"}[head]
    json.dump(dict(summary=summary, detail=res, headline_rule="Q2 NREM_vs_W", headline_call=head, does_round1_need_rerun=answer,
                   runtime_s=time.time() - T0), open(OUT, "w"), indent=1, default=float)
    log("HEADLINE", head, answer)


if __name__ == "__main__":
    main()
