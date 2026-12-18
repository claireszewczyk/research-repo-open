"""Addendum K7: a 'pop probe' trained on human EEG (Helsinki neonatal, C3/C4) with synthetic electrode pops,
applied zero-shot to ivy rain vs dry windows. Sanity check S2: held-out-baby AUC >= 0.80 for UBM."""
import json
import os

import mne
import numpy as np
import pandas as pd
import torch

import common as C
import plants_data as P

HEL = "DATA_DIR/data/neonatal_helsinki"
BABIES = [41, 5, 38, 69, 39, 19, 14, 78, 66, 67, 13, 75, 9, 4, 50, 73, 1, 20]
TEST_B = [38, 19, 66, 75, 73, 20]  # the Exp 3 held-out babies
ENC = {"UBM-small": ("small", None), "PERM0": ("small", 0), "PERM1": ("small", 1), "PERM2": ("small", 2)}
OUT = "DATA_DIR/ubm-discovery/results"
CACHE = f"{C.CACHE}/kills"


def baby_stretches(b):
    path = f"{CACHE}/synthpop_{b}.npz"
    if os.path.exists(path):
        z = np.load(path)
        return z["x"], z["pos"], z["y"]
    rng = np.random.default_rng(2000 + b)
    raw = mne.io.read_raw_edf(f"{HEL}/eeg{b}.edf", preload=True, verbose=False)
    names = {c: c.replace("EEG ", "").split("-")[0].strip() for c in raw.ch_names}
    pick = [c for c in raw.ch_names if names[c] in ("C3", "C4")]
    pick = sorted(pick, key=lambda c: names[c])
    sf = raw.info["sfreq"]
    v = raw.get_data(picks=pick)
    ann = np.stack([pd.read_csv(f"{HEL}/annotations_2017_{k}.csv")[str(b)].values for k in ["A_fixed", "B", "C"]])
    n_sec = min(int(v.shape[1] / sf), ann.shape[1])
    allno = (ann[:, :n_sec] == 0).all(0)
    cand = [s for s in range(0, n_sec - 40, 40) if allno[s:s + 40].all()]
    cand = sorted(rng.choice(cand, min(100, len(cand)), replace=False).tolist())
    lab = rng.permutation(np.arange(len(cand)) % 2)
    xs, ps = [], []
    for s, yv in zip(cand, lab):
        seg = v[:, int(s * sf):int((s + 40) * sf)].copy()
        if yv:
            t = np.arange(seg.shape[1]) / sf
            for _ in range(rng.integers(1, 4)):
                t0 = rng.uniform(16.2, 23.5)
                chans = [0, 1] if rng.random() < 0.3 else [int(rng.integers(2))]
                tau = rng.uniform(0.2, 2.0)
                sign = rng.choice([-1, 1])
                for c in chans:
                    sd = 1.4826 * np.median(np.abs(seg[c] - np.median(seg[c])))
                    seg[c] += sign * rng.uniform(5, 20) * sd * np.exp(-(t - t0) / tau) * (t >= t0)
        inp = C.preprocess(C.make_raw(seg, sf, ["C3", "C4"]), [16.0])
        xs.append(inp["x"].numpy())
        ps.append(inp["channel_positions"].numpy())
    if not xs:  # no 40-s consensus non-seizure stretch for this baby
        x, pos, y = np.zeros((0, 2, 1600), np.float32), np.zeros((0, 2, 3), np.float32), np.zeros(0, int)
    else:
        x, pos, y = np.concatenate(xs), np.concatenate(ps), np.array(lab)
    np.savez(path, x=x, pos=pos, y=y)
    print("baby", b, len(y), "picked", pick, flush=True)
    return x, pos, y


def main():
    data = {b: baby_stretches(b) for b in BABIES}
    X = np.concatenate([data[b][0] for b in BABIES])
    POS = np.concatenate([data[b][1] for b in BABIES])
    Y = np.concatenate([data[b][2] for b in BABIES])
    B = np.concatenate([[b] * len(data[b][2]) for b in BABIES])
    inp = {"x": torch.from_numpy(X), "channel_positions": torch.from_numpy(POS)}
    Fh = {m: C.embed(inp, s, p, cache_key="synthpop") for m, (s, p) in ENC.items()}
    Fh["HAND"] = C.hand_features(X)
    d = P.ivy_windows()
    mask, y = P.ivy_labels(d)["T2_rain"]
    Fi = {m: np.load(f"{C.CACHE}/emb_ivy_{s}_{p}.npy")[mask] for m, (s, p) in ENC.items()}
    Fi["HAND"] = C.hand_features(d["x"][mask])
    yi = y[mask]
    clu = np.char.add(d["plant"].astype(str), d["fname"].astype(str))[mask]
    tr, te = ~np.isin(B, TEST_B), np.isin(B, TEST_B)
    res = {"n_stretches": int(len(Y)), "n_pop": int(Y.sum()), "S2_heldout_baby_auc": {}, "zero_shot_ivy_rain_auc": {}}
    scores = {}
    for m in Fh:
        probe = C.make_probe().fit(Fh[m][tr], Y[tr])
        res["S2_heldout_baby_auc"][m] = C.auc(Y[te], probe.predict_proba(Fh[m][te])[:, 1])
        scores[m] = probe.predict_proba(Fi[m])[:, 1]
        res["zero_shot_ivy_rain_auc"][m] = C.auc(yi, scores[m])
        print(m, res["S2_heldout_baby_auc"][m], res["zero_shot_ivy_rain_auc"][m], flush=True)
    res["S2_pass"] = bool(res["S2_heldout_baby_auc"]["UBM-small"] >= 0.80)
    best = max(["PERM0", "PERM1", "PERM2"], key=lambda m: res["zero_shot_ivy_rain_auc"][m])
    dd, lo, hi, p = C.cluster_bootstrap_diff(yi, scores["UBM-small"], scores[best], clu)
    res["K7_ubm_vs_best_perm"] = dict(best_perm=best, diff=dd, ci95=[lo, hi], p_one_sided=p)
    rng = np.random.default_rng(0)
    obs = res["zero_shot_ivy_rain_auc"]["UBM-small"]
    null = np.array([C.auc(rng.permutation(yi), scores["UBM-small"]) for _ in range(2000)])
    res["ubm_label_permutation_p"] = float((1 + (null >= obs).sum()) / 2001)
    json.dump(res, open(f"{OUT}/kills_K7_synthpop.json", "w"), indent=1, default=float)
    np.savez(f"{OUT}/kills_K7_scores.npz", **scores, y=yi)
    print(json.dumps(res, indent=1, default=float), flush=True)


if __name__ == "__main__":
    main()
