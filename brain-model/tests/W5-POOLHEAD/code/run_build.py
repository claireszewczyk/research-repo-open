"""run_build.py (W5th, adapted from W3): download -> size/header check -> build (fresh process per night) -> delete raw.
3 parallel workers (NTHREADS=2 each), at most one ZAN (1024 Hz, ~5.5 GB RAM) at a time.
HMC: one shard (8 recordings) is downloaded once and deleted after its recordings are built."""
import concurrent.futures as cf
import csv
import io
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import w3lib as L  # noqa: E402

D, S3, PY = L.DATA, L.S3, "DATA_DIR/ubenv/bin/python"
RES = os.path.join(os.path.dirname(HERE), "results")
LOG = open(f"{RES}/build_log.txt", "a")
lock_log, zan_lock = threading.Lock(), threading.Semaphore(1)
shard_lock = {}


def log(*a):
    with lock_log:
        print(time.strftime("%H:%M:%S"), *a, file=LOG, flush=True)


def listing(ds):
    rows = [l.rstrip("\n").split("\t") for l in open(f"{RES}/s3_{ds}.tsv")]
    return {k: int(s) for k, s in rows}


def fetch(url, path, size=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path) and (size is None or os.path.getsize(path) == size):
        return
    for attempt in range(4):
        tmp = path + ".part"
        r = subprocess.run(["curl", "-sSfL", "--retry", "3", "-o", tmp, url])
        if r.returncode == 0 and (size is None or os.path.getsize(tmp) == size):
            os.replace(tmp, path); return
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"download failed {url}")


def edf_ok(path):
    with open(path, "rb") as f:
        h = f.read(256)
        nhdr, nrec, ns = int(h[184:192]), int(h[236:244]), int(h[252:256])
        f.seek(256 + ns * 216)
        spr = [int(f.read(8)) for _ in range(ns)]
    return nhdr + nrec * sum(spr) * 2 == os.path.getsize(path)


def units():
    out = []
    # BOAS: first night per person
    P = pd.read_csv(io.StringIO(urllib.request.urlopen(f"{S3}/ds005555/participants.tsv").read().decode()), sep="\t")
    P["n"] = P.participant_id.str[4:].astype(int)
    boas = P.sort_values("n").groupby("pid").first().participant_id.tolist()
    lst = listing("ds005555")
    for u in boas:
        fs = [k for k in lst if k.startswith(f"ds005555/{u}/eeg/") and ("acq-psg_eeg.edf" in k or "acq-psg_events.tsv" in k)]
        out.append(("BOAS", u, fs))
    lst = listing("ds007181")
    for k in sorted(lst):
        if k.endswith("acq-PSG_eeg.edf"):
            u = k.split("/")[1]
            out.append(("ZAN", u, [k, k.replace("_eeg.edf", "_events.tsv")]))
    lst = listing("ds005207")
    for k in sorted(lst):
        if k.endswith("acq-PSG_eeg.set") and "/derivatives/" not in k and "/sourcedata/" not in k:
            u = k.split("/")[1]
            base = k[:-len("acq-PSG_eeg.set")]
            out.append(("SURREY", u, [k, k.replace(".set", ".fdt"), base + "acq-PSGScoring_events.tsv"]))
    import pyarrow.parquet as pq
    rec = pq.read_table(f"{D}/hmc_meta/train-00000-of-00001.parquet").to_pandas()
    for i, r in enumerate(rec.recording):
        out.append(("HMC", r, [f"data/train-{i // 8:05d}-of-00019.parquet"]))
    return out


def ensure_shard(rel):
    lk = shard_lock.setdefault(rel, threading.Lock())
    with lk:
        p = f"{D}/hmc/{os.path.basename(rel)}"
        if not os.path.exists(p):
            fetch(f"{L.HF_HMC}/{rel}", p)
            log("shard", rel, os.path.getsize(p))
        return p


def job(item, hmc_left):
    lab, unit, files = item
    out = f"{D}/work_w5th/{lab}/{unit}.npz"
    if os.path.exists(out):
        return lab, unit, "cached"
    t0 = time.time()
    try:
        if lab == "HMC":
            src = ensure_shard(files[0])
            args = [PY, f"{HERE}/build.py", lab, unit, src]
        else:
            ds = {"BOAS": "ds005555", "ZAN": "ds007181", "SURREY": "ds005207"}[lab]
            lst = listing(ds)
            for k in files:
                fetch(f"{S3}/{k}", f"{D}/{k}", lst[k])
                if k.endswith(".edf") and not edf_ok(f"{D}/{k}"):
                    raise RuntimeError(f"EDF header/payload mismatch {k}")
            args = [PY, f"{HERE}/build.py", lab, unit]
        env = dict(os.environ, NTHREADS="2", OMP_NUM_THREADS="2", MKL_NUM_THREADS="2")
        if lab == "ZAN":
            zan_lock.acquire()
        try:
            r = subprocess.run(args, capture_output=True, text=True, env=env, timeout=3600)
        finally:
            if lab == "ZAN":
                zan_lock.release()
        tail = [l for l in (r.stdout + r.stderr).splitlines() if "saved" in l or "Error" in l or "error" in l.lower()][-3:]
        status = "ok" if r.returncode == 0 else f"FAIL rc={r.returncode} {tail}"
    except Exception as e:  # noqa: BLE001
        status = f"FAIL {e}"
    finally:
        if lab != "HMC":
            for k in files:
                p = f"{D}/{k}"
                if os.path.exists(p) and not k.endswith(".tsv"):
                    os.remove(p)
        else:
            with lock_log:
                hmc_left[files[0]] -= 1
                done = hmc_left[files[0]] == 0
            if done:
                p = f"{D}/hmc/{os.path.basename(files[0])}"
                if os.path.exists(p):
                    os.remove(p)
    log(lab, unit, status, f"{time.time() - t0:.0f}s")
    return lab, unit, status


if __name__ == "__main__":
    items = units()
    only = sys.argv[1:]  # optional lab filter
    if only:
        items = [i for i in items if i[0] in only]
    json.dump([[a, b] for a, b, _ in items], open(f"{RES}/units.json", "w"))
    # interleave labs: SURREY, ZAN, BOAS, HMC round-robin; HMC kept in shard order
    by = {}
    for it in items:
        by.setdefault(it[0], []).append(it)
    order = []
    while any(by.values()):
        for lab in ("SURREY", "ZAN", "BOAS", "HMC", "HMC", "HMC"):
            if by.get(lab):
                order.append(by[lab].pop(0))
    hmc_left = {}
    for lab, u, f in order:
        if lab == "HMC":
            hmc_left[f[0]] = hmc_left.get(f[0], 0) + 1
    log("units", {k: sum(1 for i in items if i[0] == k) for k in ("BOAS", "HMC", "ZAN", "SURREY")})
    with cf.ThreadPoolExecutor(3) as ex:
        res = list(ex.map(lambda it: job(it, hmc_left), order))
    fails = [r for r in res if not r[2] in ("ok", "cached")]
    log("DONE", len(res), "fails", len(fails), fails[:20])
