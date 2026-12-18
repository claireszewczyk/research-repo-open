"""Orchestrator: download shards one at a time (anonymous HF, paced), extract up to 3 in parallel, delete audio."""
import json, os, subprocess, time, sys
os.chdir(os.environ.get("R31ROOT", "DATA_DIR/r31"))
BASE = "https://huggingface.co/datasets/bens-bots/marrs-global-coral-reef-soundscapes/resolve/main/"
sh = json.load(open("work/shards.json"))
jobs = []
for rnd in (0, 1):
    for c, fs in sh.items():
        if "_R" in c: continue
        idx = 0 if rnd == 0 else len(fs) // 2
        jobs.append((c, fs[idx][0]))
for c, fs in sh.items():
    if "_R" in c: jobs.append((c, fs[len(fs) // 2][0]))
# Moreton first (small)
MOR = "https://huggingface.co/datasets/mikulrai/coral-reef-bioacoustics/resolve/main/data/"
mor = [("healthy", f"myora_{i:02d}") for i in range(1, 12)] + [("degraded", f"goat_{i:02d}") for i in range(1, 9)]
os.makedirs("DATA_DIR/data/dl", exist_ok=True)
procs = []
def reap(maxp):
    while True:
        procs[:] = [p for p in procs if p[0].poll() is None or (cleanup(p) and False)]
        if len(procs) < maxp: return
        time.sleep(2)
def cleanup(p):
    os.remove(p[1]) if os.path.exists(p[1]) else None
    print(time.strftime("%H:%M:%S"), "extracted", p[2], "rc", p[0].returncode, flush=True)
    return True
def dl(url, path):
    for a in range(6):
        r = subprocess.run(["curl", "-sSL", "--fail", "-C", "-", "--retry", "3", "-o", path, url])
        if r.returncode == 0: return True
        time.sleep(15 * (a + 1))
    return False
log = open("work/fetch_log.txt", "a")
for lab, name in mor:
    tag = f"moreton_{name}"
    if os.path.exists(f"work/feat/{tag}.npz"): continue
    path = f"DATA_DIR/data/dl/{tag}.WAV"
    dl(MOR + f"{lab}/{name}.WAV", path)
    reap(3)
    procs.append((subprocess.Popen([sys.executable, "-I", "code/extract.py", path, tag, "--moreton", lab],
                                   stdout=log, stderr=log), path, tag))
for c, f in jobs:
    tag = c + "__" + f.split("/")[-1].replace(".parquet", "")
    if os.path.exists(f"work/feat/{tag}.npz"): continue
    path = f"DATA_DIR/data/dl/{tag}.parquet"
    t = time.time()
    ok = dl(BASE + f, path)
    sz = os.path.getsize(path) / 1e6 if os.path.exists(path) else 0
    print(time.strftime("%H:%M:%S"), "downloaded", tag, ok, f"{sz:.0f}MB {sz/(time.time()-t):.1f}MB/s", flush=True)
    if not ok: continue
    reap(3)
    procs.append((subprocess.Popen([sys.executable, "-I", "code/extract.py", path, tag],
                                   stdout=log, stderr=log), path, tag))
    time.sleep(3)
reap(1)
print("ALL DONE", flush=True)
