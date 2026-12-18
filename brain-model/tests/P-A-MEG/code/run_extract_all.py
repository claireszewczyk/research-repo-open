"""Resumable driver: downloads MEG files ahead and runs extract.py in a fresh process per file.
PA_WORKERS parallel extraction processes (default 1), PA_THREADS torch threads each."""
import os, sys, subprocess, threading, queue, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
from common import *
PY = sys.executable; NW = int(os.environ.get("PA_WORKERS", 1))
jobs = [(ds, s, r) for ds, c in DS.items() for s in c["subs"] for r in c["runs"]]
jobs = [j for j in jobs if not os.path.exists(os.path.join(ROOT, "feat", j[0], f"{j[1]}_{j[2]}.npz"))]
print(len(jobs), "files to do,", NW, "workers", flush=True)
for f in ("calibration_meg.dat", "crosstalk_meg.fif"):  # site files for SSS (identical across subjects)
    dst = os.path.join(ROOT, "data", "ds006012", "site_acq-" + f)
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        subprocess.run(["curl", "-sSf", "-o", dst, S3 + f"ds006012/sub-01/meg/sub-01_acq-{f}"], check=True)
q = queue.Queue(maxsize=NW + 1)
def dl():
    for ds, s, r in jobs:
        dst = os.path.join(ROOT, "data", ds, f"{s}_{r}_meg.fif"); os.makedirs(os.path.dirname(dst), exist_ok=True)
        for attempt in range(5):
            if os.path.exists(dst): break
            try:
                subprocess.run(["curl", "-sSf", "--retry", "3", "-o", dst + ".part", S3 + DS[ds]["path"](s, r, "meg.fif")], check=True)
                os.replace(dst + ".part", dst)
            except Exception as e:
                print("download fail", ds, s, r, e, flush=True); time.sleep(10 * (attempt + 1))
        q.put((ds, s, r, dst))
    for _ in range(NW): q.put(None)
def work():
    while True:
        item = q.get()
        if item is None: return
        ds, s, r, dst = item
        p = subprocess.run([PY, "-I", os.path.join(ROOT, "code", "extract.py"), ds, s, r], capture_output=True, text=True)
        lines = [l for l in (p.stdout + p.stderr).splitlines() if "n=" in l or "Error" in l or "Traceback" in l or (p.returncode and l.strip())]
        print(f"rc={p.returncode}", *lines[-15:], sep="\n", flush=True)
        if p.returncode == 0 and os.path.exists(dst): os.remove(dst)
threading.Thread(target=dl, daemon=True).start()
with ThreadPoolExecutor(NW) as ex:
    for _ in range(NW): ex.submit(work)
print("ALL DONE", flush=True)
