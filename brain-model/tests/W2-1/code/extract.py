"""Extract features for selected clips of one parquet shard (or one Moreton WAV).
Usage:
  python extract.py shard <parquet> <tag> <selected_filenames.txt> <outdir>
  python extract.py wav <wav> <tag> <label> <outdir>
Writes <outdir>/<tag>.npz atomically: env, routeA, eco, maxx, meta(json).
"""
import sys, io, os, json, numpy as np, soundfile as sf
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feat

FS = feat.FS


def save(outdir, tag, envs, ras, ecos, maxs, meta):
    tmp = os.path.join(outdir, f"{tag}.tmp.npz")
    np.savez(tmp, env=np.stack(envs), routeA=np.stack(ras), eco=np.stack(ecos), maxx=np.stack(maxs),
             meta=json.dumps(meta))
    os.replace(tmp, os.path.join(outdir, f"{tag}.npz"))
    print(tag, len(meta), "clips", flush=True)


def fix_len(x):
    if len(x) < 59 * FS:
        return None
    x = x[:60 * FS]
    return np.pad(x, (0, 60 * FS - len(x))) if len(x) < 60 * FS else x


def main():
    mode = sys.argv[1]
    envs, ras, ecos, maxs, meta = [], [], [], [], []
    if mode == "shard":
        src, tag, selfile, outdir = sys.argv[2:6]
        sel = set(open(selfile).read().split())
        import pyarrow.parquet as pq
        pf = pq.ParquetFile(src)
        for rg in range(pf.num_row_groups):
            t = pf.read_row_group(rg, columns=["filename"]).column(0).to_pylist()
            if not sel.intersection(t):
                continue
            df = pf.read_row_group(rg).to_pandas()
            for _, r in df.iterrows():
                if r["filename"] not in sel:
                    continue
                try:
                    x, fs = sf.read(io.BytesIO(r["audio"]["bytes"]), dtype="float32")
                except Exception as e:
                    print("decode fail", r["filename"], e, file=sys.stderr)
                    continue
                if x.ndim > 1:
                    x = x[:, 0]
                if fs != FS:
                    x = signal.resample_poly(x, FS, fs)
                x = fix_len(x)
                if x is None:
                    print("short", r["filename"], file=sys.stderr)
                    continue
                e, a, h, m = feat.process_clip(x)
                envs.append(e); ras.append(a); ecos.append(h); maxs.append(m)
                meta.append(dict(filename=r["filename"], country=r["country"], site=r["site"],
                                 date=str(r["date"]), time=str(r["time"]), tag=tag, sr=int(fs)))
    else:
        src, tag, label, outdir = sys.argv[2:6]
        x, fs = sf.read(src, dtype="float32")
        if x.ndim > 1:
            x = x[:, 0]
        x = signal.resample_poly(x, FS, fs) if fs != FS else x
        for k in range(len(x) // (60 * FS)):
            e, a, h, m = feat.process_clip(x[k * 60 * FS:(k + 1) * 60 * FS])
            envs.append(e); ras.append(a); ecos.append(h); maxs.append(m)
            meta.append(dict(filename=f"{tag}_m{k}", country="moreton", site=tag, label=label,
                             date="", time="", tag=tag, sr=int(fs)))
    save(outdir, tag, envs, ras, ecos, maxs, meta)


if __name__ == "__main__":
    main()
