"""run_build.py: pre-registered night selection -> download -> size/header check -> build.py (fresh process
per night) -> delete raw. Adapted from W3 run_build.py. 3 workers, at most one ZAN night (1024 Hz) at a time.
Night selection (pre-registered): per lab, order units by crc32("W5FT/<lab>/<unit>") and take the first
BOAS 30 (first night per person, as W3), ZAN 30, SURREY all; HMC: order the 19 shards by crc32("W5FT/HMC/<i>")
and take every recording in the first 4 shards. A night that fails its download/header check is replaced by
the next in order (logged)."""
import concurrent.futures as cf
import io
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
import zlib

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import w3lib as L  # noqa: E402

D, S3, PY = L.DATA, L.S3, "DATA_DIR/ubenv/bin/python"
RES = os.path.join(os.path.dirname(HERE), "results")
LOG = open(f"{RES}/build_log.txt", "a")
lock_log, zan_lock = threading.Lock(), threading.Semaphore(1)
shard_lock = {}
N_TARGET = {"BOAS": 30, "ZAN": 30, "SURREY": 99, "HMC_SHARDS": 4}


def log(*a):
    with lock_log:
        print(time.strftime("%H:%M:%S"), *a, file=LOG, flush=True)


def listing(ds):
    return {k: int(s) for k, s in (l.rstrip("\n").split("\t") for l in open(f"{RES}/s3_{ds}.tsv"))}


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


def order(lab, units):
    return sorted(units, key=lambda u: zlib.crc32(f"W5FT/{lab}/{u}".encode()))


def candidates():
    out = {}
    P = pd.read_csv(io.StringIO(urllib.request.urlopen(f"{S3}/ds005555/participants.tsv").read().decode()), sep="\t")
    P["n"] = P.participant_id.str[4:].astype(int)
    boas = P.sort_values("n").groupby("pid").first().participant_id.tolist()
    lst = listing("ds005555")
    out["BOAS"] = [("BOAS", u, [k for k in lst if k.startswith(f"ds005555/{u}/eeg/") and
                                ("acq-psg_eeg.edf" in k or "acq-psg_events.tsv" in k)]) for u in order("BOAS", boas)]
    lst = listing("ds007181")
    z = [k.split("/")[1] for k in lst if k.endswith("acq-PSG_eeg.edf")]
    zk = {k.split("/")[1]: k for k in lst if k.endswith("acq-PSG_eeg.edf")}
    out["ZAN"] = [("ZAN", u, [zk[u], zk[u].replace("_eeg.edf", "_events.tsv")]) for u in order("ZAN", z)]
    lst = listing("ds005207")
    sk = {}
    for k in lst:
        if k.endswith("acq-PSG_eeg.set") and "/derivatives/" not in k and "/sourcedata/" not in k:
            base = k[:-len("acq-PSG_eeg.set")]
            sk[k.split("/")[1]] = [k, k.replace(".set", ".fdt"), base + "acq-PSGScoring_events.tsv"]
    out["SURREY"] = [("SURREY", u, sk[u]) for u in order("SURREY", list(sk))]
    import pyarrow.parquet as pq
    rec = pq.read_table(f"{D}/hmc_meta/train-00000-of-00001.parquet").to_pandas()
    shards = order("HMC", [str(i) for i in range(19)])[:N_TARGET["HMC_SHARDS"]]
    out["HMC"] = [("HMC", r, [f"data/train-{i // 8:05d}-of-00019.parquet"]) for i, r in enumerate(rec.recording)
                  if str(i // 8) in shards]
    return out, shards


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
    out = f"{L.WORK}/{lab}/{unit}.npz"
    if os.path.exists(out):
        return lab, unit, "cached"
    t0 = time.time()
    try:
        if lab == "HMC":
            args = [PY, f"{HERE}/build.py", lab, unit, ensure_shard(files[0])]
        else:
            ds = {"BOAS": "ds005555", "ZAN": "ds007181", "SURREY": "ds005207"}[lab]
            lst = listing(ds)
            if lab == "ZAN":
                zan_lock.acquire()
            try:
                for k in files:
                    fetch(f"{S3}/{k}", f"{D}/{k}", lst[k])
                    if k.endswith(".edf") and not edf_ok(f"{D}/{k}"):
                        raise RuntimeError(f"EDF header/payload mismatch {k}")
            except Exception:
                if lab == "ZAN":
                    zan_lock.release()
                raise
            args = [PY, f"{HERE}/build.py", lab, unit]
        env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
        try:
            r = subprocess.run(args, capture_output=True, text=True, env=env, timeout=3600)
        finally:
            if lab == "ZAN":
                zan_lock.release()
        tail = [l for l in (r.stdout + r.stderr).splitlines() if "saved" in l or "rror" in l][-3:]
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
                if hmc_left[files[0]] == 0:
                    p = f"{D}/hmc/{os.path.basename(files[0])}"
                    if os.path.exists(p):
                        os.remove(p)
    log(lab, unit, status, f"{time.time() - t0:.0f}s")
    return lab, unit, status


def run_lab_list(items, hmc_left, workers=3):
    with cf.ThreadPoolExecutor(workers) as ex:
        return list(ex.map(lambda it: job(it, hmc_left), items))


if __name__ == "__main__":
    cands, shards = candidates()
    log("HMC shards chosen", shards)
    chosen = {"HMC": cands["HMC"]}
    for lab in ("BOAS", "ZAN", "SURREY"):
        chosen[lab] = cands[lab][:N_TARGET[lab]]
    hmc_left = {}
    for _, _, f in chosen["HMC"]:
        hmc_left[f[0]] = hmc_left.get(f[0], 0) + 1
    # interleave labs; HMC kept in shard order
    by = {k: list(v) for k, v in chosen.items()}
    order_ = []
    while any(by.values()):
        for lab in ("SURREY", "ZAN", "BOAS", "HMC", "HMC"):
            if by.get(lab):
                order_.append(by[lab].pop(0))
    res = run_lab_list(order_, hmc_left)
    # replacement rule: a failed night is replaced by the next in seeded order (not for HMC)
    for lab in ("BOAS", "ZAN", "SURREY"):
        nfail = sum(1 for r in res if r[0] == lab and r[2] not in ("ok", "cached"))
        nxt = N_TARGET[lab]
        while nfail and nxt < len(cands[lab]):
            r = job(cands[lab][nxt], hmc_left); res.append(r); nxt += 1
            if r[2] in ("ok", "cached"):
                nfail -= 1
    units = [[a, b] for a, b, s in res if s in ("ok", "cached")]
    json.dump(dict(units=units, hmc_shards=shards, fails=[r for r in res if r[2] not in ("ok", "cached")]),
              open(f"{RES}/units.json", "w"), indent=1)
    log("DONE", len(res), "ok", len(units))
