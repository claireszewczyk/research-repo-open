"""Embed one feature file with one arm, cached. Fresh process per call keeps memory flat.
Usage: python embed.py <feat.npz> <arm> <outdir> [filenames_subset.txt]
arm in {ubm, perm, pr, routeA}. Output <outdir>/<arm>/<tag>.npz: filename, z (n_clips, 768) mean over 7 windows,
plus zs (per-window std over windows, n_clips, 768) not used in the primary analysis.
"""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ubm


def main():
    src, arm, outdir = sys.argv[1:4]
    subset = set(open(sys.argv[4]).read().split()) if len(sys.argv) > 4 else None
    tag = os.path.basename(src).replace(".npz", "")
    od = os.path.join(outdir, arm); os.makedirs(od, exist_ok=True)
    dst = os.path.join(od, tag + ".npz")
    if os.path.exists(dst):
        return
    d = np.load(src, allow_pickle=False)
    meta = json.loads(str(d["meta"]))
    fns = [m["filename"] for m in meta]
    idx = [i for i, f in enumerate(fns) if subset is None or f in subset]
    Z = []
    import zlib
    # PERM shares route-B processed inputs with UBM: compute it in the same pass for primary clips
    pdst = os.path.join(outdir, "perm", tag + ".npz")
    also_perm = arm == "ubm" and not os.path.exists(pdst)
    prim = set(open("work/primary_filenames.txt").read().split()) | {f for f in fns if f.startswith("moreton")}
    ZP, FP = [], []
    B = 8  # clips per processor/encoder call
    for b0 in range(0, len(idx), B):
        bi = idx[b0:b0 + B]
        if arm == "routeA":
            inps = [ubm.to_inputs(ubm.robust_scale(d["routeA"][i].astype(np.float64)[:, None, :]), 160.0, ubm.CH_A) for i in bi]
            kind = "real"
        else:
            ws = []
            for i in bi:
                w = ubm.env_windows(d["env"][i])
                if arm == "pr":
                    w = ubm.phase_randomise(w, np.random.default_rng(zlib.crc32(fns[i].encode())))
                ws.append(ubm.robust_scale(w))
            # processor runs per clip (no filter ringing across clips); only the encoder is batched
            inps = [ubm.to_inputs(w, 200.0, ubm.CH_B) for w in ws]; kind = "perm" if arm == "perm" else "real"
        import torch
        inp = {k: torch.cat([q[k] for q in inps], 0) for k in inps[0]}
        z = ubm.embed(inp, kind)
        if also_perm:
            pm = [j for j, i in enumerate(bi) if fns[i] in prim]
            if pm:
                zp = ubm.embed({k: v.reshape(len(bi), 7, *v.shape[1:])[pm].reshape(-1, *v.shape[1:]) for k, v in inp.items()}, "perm")
                ZP += list(zp.reshape(len(pm), 7, -1).mean(1)); FP += [fns[bi[j]] for j in pm]
        if not np.isfinite(z).all():
            raise RuntimeError(f"non-finite embedding in batch at {fns[bi[0]]}")
        nw = z.shape[0] // len(bi)
        assert nw * len(bi) == z.shape[0] == 7 * len(bi), z.shape
        Z += list(z.reshape(len(bi), nw, -1).mean(1))
    np.savez(dst + ".tmp.npz", filename=np.array([fns[i] for i in idx]), z=np.array(Z, np.float32))
    os.replace(dst + ".tmp.npz", dst)
    if also_perm:
        os.makedirs(os.path.dirname(pdst), exist_ok=True)
        np.savez(pdst + ".tmp.npz", filename=np.array(FP), z=np.array(ZP, np.float32).reshape(len(FP), 768))
        os.replace(pdst + ".tmp.npz", pdst)
    print(tag, arm, len(idx), "perm" if also_perm else "", flush=True)


if __name__ == "__main__":
    import logging, warnings
    warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
    main()
