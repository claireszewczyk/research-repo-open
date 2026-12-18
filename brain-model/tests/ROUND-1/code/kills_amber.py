"""Addendum 2 (K13, K14): a movement-artifact probe trained on real human EEG (AMBER, C3/C4),
applied zero-shot to ivy rain vs dry windows. Block boundaries follow Deviation 8.
Sanity check S3: UBM AUC on held-out participants P8-P10 >= 0.80."""
import glob
import json
import os

import mne
import numpy as np
import torch
from scipy import stats

import common as C
import plants_data as P

AMB = "DATA_DIR/data/amber"
CACHE = f"{C.CACHE}/kills"
OUT = "DATA_DIR/ubm-discovery/results"
ENC = {"UBM-small": ("small", None), "PERM0": ("small", 0), "PERM1": ("small", 1), "PERM2": ("small", 2)}
MOVE, STILL, TALK = ["X3", "X4", "X7", "X8"], ["B1", "X1", "X2"], ["X5", "X6"]
TEST_P = ["P8", "P9", "P10"]


def amber_windows():
    path = f"{CACHE}/amber_windows.npz"
    if os.path.exists(path):
        z = np.load(path)
        return z["x"], z["pos"], z["blk"], z["part"]
    xs, ps, blks, parts = [], [], [], []
    for f in sorted(glob.glob(f"{AMB}/P*/Session-*/Data/*-eeg.edf")):
        name = os.path.basename(f)
        part, _, blk = name.split("-")[:3]
        if blk not in MOVE + STILL + TALK:
            continue
        raw = mne.io.read_raw_edf(f, preload=True, verbose=False)
        ev = [o for o, d in zip(raw.annotations.onset, raw.annotations.description) if "EventCode 16" in d]
        first, last = min(ev), max(ev)
        starts = list(np.arange(first + 5, last - 5 - 8 + 1e-9, 8.0))
        v = raw.get_data(picks=["EEG C3-CPz", "EEG C4-CPz"])
        inp = C.preprocess(C.make_raw(v, raw.info["sfreq"], ["C3", "C4"]), starts)
        xs.append(inp["x"].numpy())
        ps.append(inp["channel_positions"].numpy())
        blks += [blk] * len(starts)
        parts += [part] * len(starts)
    x, pos = np.concatenate(xs), np.concatenate(ps)
    blk, part = np.array(blks), np.array(parts)
    np.savez(path, x=x, pos=pos, blk=blk, part=part)
    return x, pos, blk, part


def main():
    X, POS, BLK, PART = amber_windows()
    print("windows", len(X), {b: int((BLK == b).sum()) for b in np.unique(BLK)}, flush=True)
    inp = {"x": torch.from_numpy(X.astype(np.float32)), "channel_positions": torch.from_numpy(POS.astype(np.float32))}
    Fa = {m: C.embed(inp, s, p, cache_key="amber") for m, (s, p) in ENC.items()}
    Fa["HAND"] = C.hand_features(X)

    d = P.ivy_windows()
    mask, y = P.ivy_labels(d)["T2_rain"]
    Fi = {m: np.load(f"{C.CACHE}/emb_ivy_{s}_{p}.npy")[mask] for m, (s, p) in ENC.items()}
    Fi["HAND"] = C.hand_features(d["x"][mask])
    yi = y[mask]
    clu = np.char.add(d["plant"].astype(str), d["fname"].astype(str))[mask]
    pops = np.load(f"{CACHE}/pop_feats.npy")[mask, 0]

    test = np.isin(PART, TEST_P)
    res = {"n_windows": {b: int((BLK == b).sum()) for b in np.unique(BLK)}}
    for task, pos_blocks in [("movement", MOVE), ("talking", TALK)]:
        use = np.isin(BLK, pos_blocks + STILL)
        lab = np.isin(BLK, pos_blocks).astype(int)
        tr, te = use & ~test, use & test
        r = {"S3_heldout_auc": {}, "ivy_rain_auc": {}}
        scores = {}
        for m in Fa:
            probe = C.make_probe().fit(Fa[m][tr], lab[tr])
            r["S3_heldout_auc"][m] = C.auc(lab[te], probe.predict_proba(Fa[m][te])[:, 1])
            scores[m] = probe.predict_proba(Fi[m])[:, 1]
            r["ivy_rain_auc"][m] = C.auc(yi, scores[m])
            print(task, m, r["S3_heldout_auc"][m], r["ivy_rain_auc"][m], flush=True)
        best = max(["PERM0", "PERM1", "PERM2"], key=lambda m: r["ivy_rain_auc"][m])
        dd, lo, hi, p = C.cluster_bootstrap_diff(yi, scores["UBM-small"], scores[best], clu)
        r["ubm_vs_best_perm"] = dict(best_perm=best, diff=dd, ci95=[lo, hi], p_one_sided=max(p, 1 / 2000))
        dd, lo, hi, p = C.cluster_bootstrap_diff(yi, scores["UBM-small"], np.zeros(len(yi)), clu)
        r["ubm_auc_vs_half"] = dict(diff=dd, ci95=[lo, hi], p_one_sided=max(p, 1 / 2000))
        rng = np.random.default_rng(0)
        obs = r["ivy_rain_auc"]["UBM-small"]
        null = np.array([C.auc(rng.permutation(yi), scores["UBM-small"]) for _ in range(2000)])
        r["ubm_label_permutation_p"] = float((1 + (null >= obs).sum()) / 2001)
        rho, prho = stats.spearmanr(scores["UBM-small"], pops)
        r["spearman_ubm_score_vs_pop_count"] = dict(rho=float(rho), p=float(prho))
        r["S3_pass"] = bool(r["S3_heldout_auc"]["UBM-small"] >= 0.80)
        res[task] = r
        np.savez(f"{OUT}/kills_amber_{task}_scores.npz", **scores, y=yi)

    mv = res["movement"]
    raw = [mv["ubm_vs_best_perm"]["p_one_sided"], mv["ubm_auc_vs_half"]["p_one_sided"]]
    adj = C.holm(raw)
    res["holm"] = {"K13_ubm_vs_best_perm": dict(p_raw=raw[0], p_holm=adj[0], significant=bool(adj[0] < 0.05)),
                   "K14_ubm_auc_gt_half": dict(p_raw=raw[1], p_holm=adj[1], significant=bool(adj[1] < 0.05))}
    if not mv["S3_pass"]:
        res["holm"]["note"] = "S3 failed, so K13 and K14 are uninterpretable by the pre-registered rule"
    json.dump(res, open(f"{OUT}/kills_K13_K14_amber.json", "w"), indent=1, default=float)
    print(json.dumps(res, indent=1, default=float), flush=True)


if __name__ == "__main__":
    main()
