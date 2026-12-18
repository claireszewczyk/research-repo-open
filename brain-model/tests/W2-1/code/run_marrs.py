"""Download each selected shard under a config-specific name, extract selected clips in a fresh
process, delete audio. 3 workers. Resumable (skips shards whose npz exists)."""
import os, sys, time, subprocess, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
REPO = "bens-bots/marrs-global-coral-reef-soundscapes"
RES = f"https://huggingface.co/datasets/{REPO}/resolve/main/"
DL, OUT, SEL = "DATA_DIR/dl/marrs", "DATA_DIR/w2/work/feat", "DATA_DIR/w2/work/sel"
os.makedirs(DL, exist_ok=True); os.makedirs(OUT, exist_ok=True); os.makedirs(SEL, exist_ok=True)
clips = pd.read_csv("work/clips_selected.csv").drop_duplicates("filename")
PY = "python"
def get(url, dst):
    for k in range(6):
        try:
            with requests.get(url, stream=True, timeout=120) as r:
                if r.status_code == 429:
                    time.sleep(20 * (k + 1)); continue
                r.raise_for_status()
                with open(dst + ".part", "wb") as f:
                    for ch in r.iter_content(1 << 22): f.write(ch)
            os.replace(dst + ".part", dst); return
        except Exception as e:
            print("retry", url, e, flush=True); time.sleep(10 * (k + 1))
    raise RuntimeError("download failed " + url)
def job(key):
    cfg, shard = key
    tag = f"{cfg}__{shard.replace('.parquet', '')}"
    if os.path.exists(f"{OUT}/{tag}.npz"): return tag, "skip"
    selfile = f"{SEL}/{tag}.txt"
    open(selfile, "w").write("\n".join(clips[(clips.config == cfg) & (clips.shard == shard)].filename))
    dst = f"{DL}/{tag}.parquet"
    t = time.time(); get(RES + f"{cfg}/{shard}", dst); td = time.time() - t
    r = subprocess.run([PY, "code/extract.py", "shard", dst, tag, selfile, OUT], capture_output=True, text=True)
    os.remove(dst)
    msg = f"{tag} dl {td:.0f}s ext {time.time()-t-td:.0f}s rc {r.returncode} {r.stdout.strip()} {r.stderr.strip()[-300:]}"
    print(msg, flush=True); return tag, msg
keys = sorted(set(zip(clips.config, clips.shard)), key=lambda k: (k[0].split('_')[1], k))
print(len(keys), "shards", flush=True)
with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 3) as ex:
    list(ex.map(job, keys))
print("ALL DONE", flush=True)
