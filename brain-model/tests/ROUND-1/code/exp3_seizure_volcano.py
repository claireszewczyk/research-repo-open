"""Experiment 3 (H17): a seizure detector trained on neonatal EEG through UBM, applied zero-shot to volcano seismograms."""
import json
import os

import mne
import numpy as np
import pandas as pd
import torch

import common as C
import volcano_data as V

HEL = "DATA_DIR/data/neonatal_helsinki"
BABIES = [41, 5, 38, 69, 39, 19, 14, 78, 66, 67, 13, 75, 9, 4, 50, 73, 1, 20]  # pre-registered order (seizure time)
RENAME = {"T3": "T7", "T4": "T8", "T5": "P7", "T6": "P8"}
CAP = 150
N_PERM_TEST = 2000
OUT = "DATA_DIR/ubm-discovery/results"


def baby_windows(b):
    rng = np.random.default_rng(1000 + b)
    cache = f"{C.CACHE}/helsinki_{b}.npz"
    if os.path.exists(cache):
        d = np.load(cache, allow_pickle=True)
        return {k: d[k] for k in d.files}
    raw = mne.io.read_raw_edf(f"{HEL}/eeg{b}.edf", preload=True, verbose=False)
    eeg = [c for c in raw.ch_names if c.startswith("EEG ")]
    raw.pick(eeg)
    names = [c.replace("EEG ", "").split("-")[0].strip() for c in eeg]
    raw.rename_channels(dict(zip(eeg, [RENAME.get(n, n) for n in names])))
    raw.set_montage("standard_1020")
    ann = [pd.read_csv(f"{HEL}/annotations_2017_{k}.csv")[str(b)].values for k in ["A_fixed", "B", "C"]]
    ann = np.stack(ann)  # (3, seconds)
    n_sec = min(int(raw.n_times / raw.info["sfreq"]), ann.shape[1])
    allsz = (ann == 1).all(0)
    allno = (ann == 0).all(0)
    sz, no = [], []
    for s in range(0, n_sec - 8, 8):
        if allsz[s:s + 8].all():
            sz.append(s)
        elif allno[max(0, s - 30):min(n_sec, s + 38)].all() and s >= 30 and s + 38 <= n_sec:
            no.append(s)
    sz = sorted(rng.choice(sz, min(CAP, len(sz)), replace=False).tolist()) if sz else []
    no = sorted(rng.choice(no, min(CAP, len(no)), replace=False).tolist()) if no else []
    starts = sz + no
    inp = C.preprocess(raw, [float(s) for s in starts])
    out = dict(x=inp["x"].numpy(), pos=inp["channel_positions"].numpy(),
               y=np.array([1] * len(sz) + [0] * len(no)), ch=np.array(raw.ch_names))
    np.savez(cache, **out)
    return out


def single_channel_embed(x, pos, size, perm, key=None):
    """(W, C, T) -> (W, C, D): every channel embedded alone."""
    W, Cn, T = x.shape
    xi = torch.tensor(x.reshape(W * Cn, 1, T))
    pi = torch.tensor(pos.reshape(W * Cn, 1, -1))
    e = C.embed({"x": xi, "channel_positions": pi}, size, perm, batch=256, cache_key=key)
    return e.reshape(W, Cn, -1)


def main():
    os.makedirs(f"{OUT}/exp3_parts", exist_ok=True)
    data = {b: baby_windows(b) for b in BABIES}
    sz_time = {b: int(data[b]["y"].sum()) for b in BABIES}
    # seeded split stratified by seizure time: sort by seizure windows, every 3rd baby (offset seeded) held out
    order = sorted(BABIES, key=lambda b: -sz_time[b])
    off = int(np.random.default_rng(0).integers(3))
    test_b = [b for i, b in enumerate(order) if i % 3 == off]
    train_b = [b for b in BABIES if b not in test_b]
    # volcano windows (both campaigns) at each of the training montage's 19 positions
    vd = [V.windows(c) for c in ["1995", "2009"]]
    vx = np.concatenate([d["x"] for d in vd])  # (N, 1, 1600)
    vy = np.concatenate([d["y"] for d in vd])
    vg = np.concatenate([np.char.add(d["campaign"].astype(str), d["fid"].astype(str)) for d in vd])
    ref_pos = data[BABIES[0]]["pos"][0]  # (19, 3)
    vx19 = np.repeat(vx, len(ref_pos), axis=1)
    vpos = np.broadcast_to(ref_pos, (len(vx), len(ref_pos), 3)).copy()

    res = {"train_babies": train_b, "test_babies": test_b,
           "n_windows": {str(b): [int((data[b]["y"] == 0).sum()), int(data[b]["y"].sum())] for b in BABIES},
           "models": {}}
    scores = {}
    for name, (size, perm) in {"UBM-small": ("small", None), "PERM0": ("small", 0), "PERM1": ("small", 1),
                               "PERM2": ("small", 2), "UBM-tiny": ("tiny", None), "HAND": (None, None)}.items():
        ck = f"{OUT}/exp3_parts/{name}"
        if os.path.exists(ck + ".json"):
            res["models"][name] = json.load(open(ck + ".json"))
            scores[name] = np.load(ck + ".npy")
            print(name, "(cached)", flush=True)
            continue

        def F(x, pos, key=None):
            if name == "HAND":  # per-channel handcrafted features, same single-channel logic
                W, Cn, T = x.shape
                return C.hand_features(x.reshape(W * Cn, 1, T)).reshape(W, Cn, -1)
            return single_channel_embed(x, pos, size, perm, key)
        Ftr = [F(data[b]["x"], data[b]["pos"], f"hel{b}") for b in train_b]
        Xtr = np.concatenate([f.reshape(-1, f.shape[-1]) for f in Ftr])
        ytr = np.concatenate([np.repeat(data[b]["y"], f.shape[1]) for b, f in zip(train_b, Ftr)])
        probe = C.make_probe(0).fit(Xtr, ytr)
        # S1: held-out babies, mean probability over channels
        s_te, y_te, per_baby = [], [], {}
        for b in test_b:
            f = F(data[b]["x"], data[b]["pos"], f"hel{b}")
            p = probe.predict_proba(f.reshape(-1, f.shape[-1]))[:, 1].reshape(f.shape[:2]).mean(1)
            s_te.append(p)
            y_te.append(data[b]["y"])
            if len(set(data[b]["y"])) == 2:
                per_baby[str(b)] = C.auc(data[b]["y"], p)
        s1 = C.auc(np.concatenate(y_te), np.concatenate(s_te))
        # zero-shot on volcano
        fv = F(vx19, vpos, "volc19")
        sv = probe.predict_proba(fv.reshape(-1, fv.shape[-1]))[:, 1].reshape(fv.shape[:2]).mean(1)
        scores[name] = sv
        ev = (vy != 2).astype(int)
        r = {"S1_heldout_baby_auc": s1, "S1_per_baby": per_baby,
             "zeroshot_auc_events_vs_noise": C.auc(ev, sv),
             "zeroshot_auc_LP_vs_VT": C.auc((vy[vy != 2] == 0).astype(int), sv[vy != 2]),
             "mean_score": {c: float(sv[vy == k].mean()) for k, c in enumerate(V.CLASSES)}}
        res["models"][name] = r
        json.dump(r, open(ck + ".json", "w"), default=float)
        np.save(ck + ".npy", sv)
        print(name, json.dumps(r, default=float), flush=True)

    ev = (vy != 2).astype(int)
    a = res["models"]["UBM-small"]["zeroshot_auc_events_vs_noise"]
    perm_rng = np.random.default_rng(1)
    null = [C.auc(perm_rng.permutation(ev), scores["UBM-small"]) for _ in range(N_PERM_TEST)]
    res["zeroshot_label_perm_p"] = float((np.sum(np.array(null) >= a) + 1) / (N_PERM_TEST + 1))
    best_perm = max(["PERM0", "PERM1", "PERM2"], key=lambda m: res["models"][m]["zeroshot_auc_events_vs_noise"])
    res["best_perm"] = best_perm
    for ctrl in [best_perm, "HAND"]:
        d, lo, hi, p = C.cluster_bootstrap_diff(ev, scores["UBM-small"], scores[ctrl], vg)
        res[f"UBM-small_vs_{ctrl}"] = {"diff": d, "ci95": [lo, hi], "p_one_sided": p}
    print(json.dumps({k: v for k, v in res.items() if k != "models"}, indent=1, default=float))
    json.dump(res, open(f"{OUT}/exp3_seizure_volcano.json", "w"), indent=1, default=float)
    np.savez(f"{OUT}/exp3_scores.npz", y=vy, g=vg, **scores)


if __name__ == "__main__":
    main()
