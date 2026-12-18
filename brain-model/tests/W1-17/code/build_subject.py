"""One subject, fresh process: reference RR, quality, HAND/HRTWIN/FUSION-0, UBM+PERM embeddings for real, K2, K3 (X4) and X1.
Usage: build_subject.py <dataset_tag> <physio.tsv.gz> <physio.json> <out.npz> [--light]
--light: real X4 only (used for D2, where K2/K3/X1 are not pre-registered)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import ppglib as P  # noqa: E402

tag, tsv, js, out = sys.argv[1:5]
light = "--light" in sys.argv
SEEDS = [0, 1, 2]


def main():
    ppg, belt, info = P.load_physio(tsv, js)
    ppg, skew = P.fix_polarity(ppg)
    pk, tr, b = P.detect_beats(ppg)
    starts, rr, sp, keep, strict = P.reference(belt)
    L = int(P.SEG * P.FS)
    qual = np.array([P.ppg_quality(pk, np.std(ppg[s:s + L]), s, L) for s in starts], bool)
    use = keep & qual
    res = dict(tag=tag, starts=starts, rr=rr, rr_spec=sp, keep=keep, strict=strict, qual=qual, use=use,
               skew=skew, fs_orig=info["fs_orig"], n40=len(ppg))
    if use.sum() < 5:
        res["dropped"] = True
        save(res)
        return
    import common as C  # heavy import only when needed

    variants = {"real": ppg} if light else {
        "real": ppg,
        "k2": P.surrogate_beat_shuffle(ppg, tr),
        "k3": P.surrogate_template(ppg, pk),
    }
    s_use = starts[use]
    for vname, sig in variants.items():
        z = (sig - sig.mean()) / (sig.std() + 1e-12) * 1e-5
        # X4: declare 160 Hz, one 8-s window per 32-s segment
        raw = C.make_raw(z[None], P.FS * 4, ["Cz"])
        inp = C.preprocess(raw, s_use / P.FS / 4.0)
        res[f"gen9_{vname}"] = C.hand_features(inp["x"].numpy() if hasattr(inp["x"], "numpy") else inp["x"])
        res[f"ubm_{vname}"] = C.embed(inp)
        for sd in SEEDS:
            res[f"perm{sd}_{vname}"] = C.embed(inp, perm=sd)
        # HAND on this variant's own signal
        if vname == "real":
            vpk, vtr = pk, tr
        else:
            vpk, vtr, _ = P.detect_beats(sig)
        H, T, F = [], [], []
        for s in s_use:
            h, t, f = P.hand_ppg(sig, vpk, vtr, s, L)
            H.append(h), T.append(t), F.append(f)
        res[f"hand_{vname}"] = np.array(H)
        res[f"hrtwin_{vname}"] = np.array(T)
        res[f"fusion_{vname}"] = np.array(F)
        del raw, inp
    if not light:
        # X1: real time, 8-s windows tiling the recording; segment = 4 consecutive windows
        z = (ppg - ppg.mean()) / (ppg.std() + 1e-12) * 1e-5
        raw = C.make_raw(z[None], P.FS, ["Cz"])
        wst = np.arange(0, len(ppg) / P.FS - 8.0 + 1e-9, 8.0)
        inp = C.preprocess(raw, wst)
        need = (s_use / P.FS / 8.0).astype(int)
        assert need.max() + 3 < len(wst)
        for name, perm in [("ubm", None)] + [(f"perm{sd}", sd) for sd in SEEDS]:
            e = C.embed(inp, perm=perm)
            res[f"x1_{name}"] = np.concatenate([e[need + j] for j in range(4)], axis=1)
    save(res)


def save(res):
    tmp = out + ".tmp.npz"
    np.savez_compressed(tmp, **res)
    os.replace(tmp, out)


if __name__ == "__main__":
    main()
