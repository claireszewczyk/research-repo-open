"""Download ds004572 subjects ahead of the builder (4 parallel files), staying <= AHEAD subjects ahead."""
import os, sys, re, time, subprocess, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import s3
AHEAD = int(os.environ.get("AHEAD", "4")); C = "DATA_DIR/work/cache"
def get(k, s, dest):
    if os.path.exists(dest) and os.path.getsize(dest) == s: return
    for _ in range(4):
        subprocess.run(["curl", "-s", "-o", dest + ".pf.part", f"{s3.B}/{k}"])
        if os.path.exists(dest + ".pf.part") and os.path.getsize(dest + ".pf.part") == s:
            os.replace(dest + ".pf.part", dest); return
subs = [f"sub-{i:02d}" for i in range(1, 53)]
for sub in subs:
    if os.path.exists(f"{C}/h4572_{sub}.npz"): continue
    while sum(1 for x in subs if os.path.isdir(f"DATA_DIR/data/h4572/{x}") and not os.path.exists(f"{C}/h4572_{x}.npz")) >= AHEAD:
        time.sleep(10)
    D = f"DATA_DIR/data/h4572/{sub}"; os.makedirs(D, exist_ok=True)
    files = [(k, s) for k, s in s3.listing(f"ds004572/{sub}/") if re.search(r"_eeg\.(vhdr|vmrk|eeg)$", k)]
    t = time.time()
    with cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda ks: get(ks[0], ks[1], f"{D}/{os.path.basename(ks[0])}"), files))
    print(sub, "prefetched", round(time.time() - t), "s", flush=True)
