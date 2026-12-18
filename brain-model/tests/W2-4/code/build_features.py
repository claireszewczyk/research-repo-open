"""Front end for one chunk. usage: build_features.py {dclde|dori} table.csv chunk nchunks outdir audio_root"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import orca_common as oc
kind, table, k, K, out, root = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
df = pd.read_csv(table)
df = df.iloc[k::K]
uids, wins, scr, hand, meta = [], [], [], [], []
for _, r in df.iterrows():
    seed = int(r.uid[1:])
    try:
        if kind == 'dclde':
            x, fs0 = oc.load_audio(os.path.join(root, r.repo_path))
            db = oc.band_db(oc.stft_power(x))
            w, _ = oc.envelope_window(db, seed); s, _ = oc.envelope_window(db, seed, scramble=True)
            n = int(oc.WIN * oc.HOP)
            xc = x if len(x) <= n else x[(len(x) - n) // 2:(len(x) - n) // 2 + n]
            uids.append(r.uid); wins.append(w); scr.append(s); hand.append(oc.hand_features(xc, float(r.dur))); meta.append((r.uid, 0, fs0))
        else:
            x, fs0 = oc.load_audio(os.path.join(root, r.repo_path), r.segment_start, r.segment_end)
            n = int(oc.WIN * oc.HOP)
            pieces = [x] if len(x) < n else [x[i:i + n] for i in range(0, len(x) - n + 1, n)]
            for j, xp in enumerate(pieces):
                db = oc.band_db(oc.stft_power(xp))
                w, _ = oc.envelope_window(db, seed * 100 + j)
                uids.append(f'{r.uid}_{j}'); wins.append(w); hand.append(oc.hand_features(xp, len(xp) / oc.SR)); meta.append((r.uid, j, fs0))
    except Exception as e:
        print('ERR', r.uid, repr(e)[:200], flush=True)
tmp = f'{out}/{kind}_{k:03d}.tmp.npz'
np.savez(tmp, uid=np.array(uids), win=np.array(wins, np.float32), scr=np.array(scr, np.float32) if scr else np.zeros(0),
         hand=np.array(hand, np.float32), meta=np.array(meta, dtype=object))
os.replace(tmp, f'{out}/{kind}_{k:03d}.npz')
print('chunk', k, len(uids), flush=True)
