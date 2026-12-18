"""Build per-recording features for every harmonisation config. Resumable: one checkpoint per (recording, config).
Usage: NTHREADS=2 python -I build.py <worker_index> <n_workers>
Raw files are deleted after the 180-s segment is saved (seg_*.npz, float32 volts at native fs)."""
import json, os, shutil, sys, time, traceback
sys.path.insert(0, "DATA_DIR/pc/code")
import numpy as np
import pclib as L

wi, nw = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
os.makedirs(L.WORK, exist_ok=True)
plan_path = f"{L.ROOT}/results/plan.json"
if os.path.exists(plan_path):
    plan = json.load(open(plan_path))
else:
    plan = [r for ds in L.DATASETS for r in L.plan_recordings(ds)]
    json.dump(plan, open(plan_path, "w"), indent=0)
mine = [r for i, r in enumerate(plan) if i % nw == wi]
log = open(f"{L.ROOT}/results/build_log_w{wi}.txt", "a")


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True); log.write(s + "\n"); log.flush()


for r in mine:
    rid = f"{r['ds']}_{r['sub']}"
    try:
        seg = f"{L.WORK}/seg_{rid}.npz"
        if not os.path.exists(seg):
            for k, s in r["files"]:
                L.download(k, s)
            x, fs, mp, info = L.load_18(f"{L.DATA}/{r['key']}")
            L.atomic_savez(seg, x=x.astype(np.float32), fs=fs, map=json.dumps(mp), info=json.dumps(info))
            shutil.rmtree(f"{L.DATA}/{r['ds']}/{r['sub']}", ignore_errors=True)
        z = np.load(seg)
        x, fs = z["x"].astype(np.float64), float(z["fs"])
        for cfg, steps in L.CONFIGS.items():
            out = f"{L.WORK}/feat_{rid}_{cfg}.npz"
            if os.path.exists(out):
                continue
            t = time.time()
            y = L.harmonise(x, fs, steps)
            H, names, lf = L.hand_qc(y)
            feats = dict(hand=H, hand_names=np.array(names), hand_lf=lf)
            models = [("base", False), ("base", True)] + ([("small", False), ("small", True)] if cfg == "FULL" else [])
            xi = {}
            for size, perm in models:
                if size not in xi:
                    xi[size] = L.ubm_inputs(y, size, zscored="z" in steps)
                e = L.embed(*xi[size], size=size, perm=perm)
                feats[f"{'perm' if perm else 'ubm'}_{size}"] = e.mean(0)
                feats[f"{'perm' if perm else 'ubm'}_{size}_nwin"] = len(e)
            L.atomic_savez(out, **feats)
            say(rid, cfg, f"{time.time() - t:.0f}s")
    except Exception:
        say("FAIL", rid, traceback.format_exc()[-800:])
say("worker done", wi)
