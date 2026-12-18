"""SurfPerch diagnostic arm: per site, download the provided lance table, keep selected clips,
average the 12 x 5-s window embeddings per clip, save, delete the table."""
import os, shutil, numpy as np, pandas as pd, lance
from huggingface_hub import snapshot_download
REPO = "bens-bots/marrs-global-coral-reef-soundscapes"
OUT = "DATA_DIR/w2/work/surf"; os.makedirs(OUT, exist_ok=True)
clips = pd.read_csv("work/clips_selected.csv").drop_duplicates("filename")
for cfg, g in clips.groupby("config"):
    name = cfg.replace("raw_", "")
    if os.path.exists(f"{OUT}/{name}.npz"): continue
    d = f"DATA_DIR/dl/surf/{name}"
    for k in range(5):
        try:
            snapshot_download(REPO, repo_type="dataset", allow_patterns=[f"embeddings/surfperch/raw/{name}.lance/*"], local_dir=d); break
        except Exception as e:
            print("retry", name, e, flush=True); import time; time.sleep(30 * (k + 1))
    ds = lance.dataset(f"{d}/embeddings/surfperch/raw/{name}.lance")
    want = set(g.filename)
    t = ds.to_table(columns=["filename", "window_start", "embedding"]).to_pandas()
    t = t[t.filename.isin(want)]
    fn, E, nw = [], [], []
    for f, gg in t.groupby("filename"):
        fn.append(f); E.append(np.stack(gg.embedding.values).mean(0)); nw.append(len(gg))
    np.savez(f"{OUT}/{name}.tmp.npz", filename=np.array(fn), emb=np.array(E, np.float32), nwin=np.array(nw))
    os.replace(f"{OUT}/{name}.tmp.npz", f"{OUT}/{name}.npz")
    shutil.rmtree(d)
    print(name, "wanted", len(want), "found", len(fn), "median windows", int(np.median(nw)) if nw else 0, flush=True)
print("ALL DONE", flush=True)
