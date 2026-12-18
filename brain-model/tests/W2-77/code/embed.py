"""Embed cached windows. usage: embed.py <worker_id> <n_workers>
Jobs: every unit x {ubm, perm0, perm1, perm2} with its pre-registered montage, plus macaque units x ubm x remaps r0..r19.
Writes $WORK/emb/<unit>__<model>__<map>.npy (W, 384) atomically. One thread per process."""
import glob, json, os, sys
import numpy as np
import torch
torch.set_num_threads(1)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w2lib as L  # noqa: E402

EMB = f"{L.WORK}/emb"; os.makedirs(EMB, exist_ok=True)
NREMAP = int(os.environ.get("NREMAP", 20))


def montage(npz, mapname):
    """-> (channel indices into npz['x'], slot labels)."""
    chans = list(npz["chans"])
    if str(npz["unit"]).startswith("mac_"):
        if mapname == "M0":
            return [chans.index(c) for c, _ in L.M0], [s for _, s in L.M0]
        rng = np.random.default_rng(int(mapname[1:]))
        idx = rng.choice(len(chans), 8, replace=False).tolist()
        slots = [L.M0[i][1] for i in rng.permutation(8)]
        return idx, slots
    return list(range(8)), list(npz["slots"])


_ENC = {}


def encoder(model):
    if model not in _ENC:
        from universal_brain import load_encoder
        base = _ENC.get("ubm") or load_encoder("small", device="eeg", progress=False).eval()
        _ENC["ubm"] = base
        if model.startswith("perm"):
            import common_r1
            torch.set_num_threads(1)  # common_r1 sets 4 on import
            _ENC[model] = common_r1.permuted(base, int(model[4:])).eval()
    return _ENC[model]


@torch.no_grad()
def run(unit_path, model, mapname, pos):
    out = f"{EMB}/{os.path.basename(unit_path)[:-4]}__{model}__{mapname}.npy"
    if os.path.exists(out):
        return
    z = np.load(unit_path)
    idx, slots = montage(z, mapname)
    x = torch.from_numpy(z["x"][:, idx, :])
    p = torch.from_numpy(np.stack([pos[s] for s in slots]))[None].repeat(len(x), 1, 1)
    enc = encoder(model)
    feats = [enc(x=x[i:i + 64], channel_positions=p[i:i + 64]).mean(dim=1).float().numpy() for i in range(0, len(x), 64)]
    tmp = out + ".tmp.npy"
    np.save(tmp, np.concatenate(feats)); os.replace(tmp, out)


if __name__ == "__main__":
    wid, nw = int(sys.argv[1]), int(sys.argv[2])
    pos = L.slot_positions()
    units = sorted(glob.glob(f"{L.WORK}/*.npz"))
    jobs = [(u, m, "M0") for u in units for m in ["ubm", "perm0", "perm1", "perm2"]]
    jobs += [(u, "ubm", f"r{i}") for u in units if os.path.basename(u).startswith("mac_") for i in range(NREMAP)]
    jobs.sort(key=lambda j: (j[1], j[2]))  # group by model to reuse loaded encoders
    for k, (u, m, mp) in enumerate(jobs):
        if k % nw == wid:
            run(u, m, mp, pos)
    print("worker", wid, "done", len(jobs))
