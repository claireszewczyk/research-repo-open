"""Parallel download of the selected files from Hugging Face. usage: fetch.py repo csv col outdir"""
import sys, os, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from huggingface_hub import hf_hub_download
repo, csv, col, out = sys.argv[1:5]
paths = sorted(set(pd.read_csv(csv)[col]))
def get(p):
    for k in range(4):
        try:
            if os.path.exists(os.path.join(out, p)): return 0
            hf_hub_download(repo, p, repo_type='dataset', local_dir=out); return 0
        except Exception as e:
            err = e
    print('FAIL', p, err, flush=True); return 1
with ThreadPoolExecutor(int(sys.argv[5]) if len(sys.argv) > 5 else 16) as ex:
    fails = sum(ex.map(get, paths))
print('done', len(paths), 'fails', fails, flush=True)
