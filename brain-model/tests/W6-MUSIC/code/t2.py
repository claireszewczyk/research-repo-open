"""T2 moment retrieval, zero-shot across songs and participants.
  run            all arms x targets (writes res/t2_main.json)
  null r0 r1     circular-shift null for UBM-base-h1 on AST target"""
import os, sys, json, numpy as np, warnings
sys.path.insert(0, os.path.dirname(__file__))
warnings.filterwarnings("ignore")
from w6lib import zscore_by, atomic_json, CACHE
from w6data import *
from sklearn.linear_model import RidgeCV
from sklearn.decomposition import PCA
SYN = os.environ.get("SYNTH") == "1"
RES = os.environ.get("RES", "DATA_DIR/ubm-research/w6_music/results" + ("/synth" if SYN else ""))
os.makedirs(RES, exist_ok=True)
D, REC, ENVS = load_all(SYN)
subj, song, wk = D["subj"], D["song"], D["wk"]
N = len(subj)
if SYN:
    r = np.random.default_rng(7); AUD = {t: r.normal(size=(N, d)).astype(np.float32) for t, d in (("ast", 768), ("mel", 64), ("ons", 40))}
    for t in AUD: AUD[t][:, :8] += D["pc4"].reshape(N, -1)[:, :8] * 0.5  # weak brain-audio link for the dry run
else:
    a = np.load(f"{CACHE}/audio.npz")
    AUD = {t: np.stack([a[f"{t}_{k}"][j] for k, j in zip(song, wk)]).astype(np.float32) for t in ("ast", "mel", "ons")}


def arm(name):
    pc4 = D["pc4"].reshape(N, -1); ts = D["ts10"].reshape(N, -1)
    if name == "hand_t2": return np.c_[pc4, ts]
    if name == "handz_t2": return zscore_by(np.c_[pc4, ts], subj)
    if name == "ubm_base_h1": return load_emb("base", None, "h1", SYN)
    if name == "perm_ubm_base_h1": return load_emb("base", 7, "h1", SYN)
    if name == "ubm_base_h1+handz_t2": return np.c_[load_emb("base", None, "h1", SYN), zscore_by(np.c_[pc4, ts], subj)]
    raise KeyError(name)


def candidates(te_idx, rng):
    """For each test row: 49 distractor rows from held-out songs, same participant's index space is irrelevant
    (audio is participant-independent): distractors are (song, wk) pairs."""
    pairs = sorted(set(zip(song[te_idx], wk[te_idx])))
    out = {}
    for (k, j) in pairs:
        pool = [p for p in pairs if not (p[0] == k and abs(p[1] - j) <= 2)]
        out[(k, j)] = [pool[i] for i in rng.choice(len(pool), 49, replace=False)]
    return out


def retrieval(X, target, shift_rng=None):
    """Returns per-test-participant mean rank accuracy and top-1."""
    rank = {s: [] for s in range(1, 21)}; top1 = {s: [] for s in range(1, 21)}
    rng = np.random.default_rng(11)
    for fi, test_songs in enumerate(SONG_FOLDS):
        for tr_half, te_half in ((HALF_A, HALF_B), (HALF_B, HALF_A)):
            tr = np.isin(subj, tr_half) & ~np.isin(song, test_songs); te = np.isin(subj, te_half) & np.isin(song, test_songs)
            Y = AUD[target].copy()
            if shift_rng is not None:  # null: circularly shift targets within each training song (>= 8 s = 2 segments)
                for k in np.unique(song[tr]):
                    m = tr & (song == k); n = m.sum() // len(tr_half)
                    sh = shift_rng.integers(2, max(3, n - 1)); ks = np.where(song == k)[0]
                    # per participant rows are ordered by wk; shift wk index within song
                    for s in tr_half:
                        r_ = ks[subj[ks] == s]; Y[r_] = AUD[target][r_][(np.arange(len(r_)) + sh) % len(r_)]
            mx, sx = X[tr].mean(0), X[tr].std(0) + 1e-6
            Ytr = Y[tr]
            if target == "ast":
                pca = PCA(64, random_state=0).fit(Ytr); Ytr = pca.transform(Ytr); Yall = pca.transform(AUD[target])
            else:
                Yall = AUD[target]
            my, sy = Ytr.mean(0), Ytr.std(0) + 1e-6
            m = RidgeCV(alphas=10.0 ** np.arange(0, 7)).fit((X[tr] - mx) / sx, (Ytr - my) / sy)
            P = m.predict((X[te] - mx) / sx)
            Yz = (Yall - my) / sy
            key = {}
            for i in np.where(te)[0]: key.setdefault((song[i], wk[i]), i)
            cand = candidates(np.where(te)[0], rng)
            for row, p in zip(np.where(te)[0], P):
                tv = Yz[key[(song[row], wk[row])]]; ds = np.stack([Yz[key[c]] for c in cand[(song[row], wk[row])]])
                pz = (p - p.mean()) / (p.std() + 1e-9)
                st = np.mean(pz * (tv - tv.mean()) / (tv.std() + 1e-9))
                sd = ((ds - ds.mean(1, keepdims=True)) / (ds.std(1, keepdims=True) + 1e-9) * pz).mean(1)
                rank[int(subj[row])].append(float((sd < st).mean())); top1[int(subj[row])].append(float((sd < st).all()))
    return {s: float(np.mean(v)) for s, v in rank.items()}, {s: float(np.mean(v)) for s, v in top1.items()}


def signflip_p(d, margin=0.0, nflip=100000):
    d = np.asarray(d) - margin; F = np.random.default_rng(0).choice([-1, 1], size=(nflip, len(d)))
    return float(((F * np.abs(d)).mean(1) >= d.mean() - 1e-12).mean())


if __name__ == "__main__":
    if sys.argv[1] == "run":
        out = {}
        for a in ["ubm_base_h1", "perm_ubm_base_h1", "hand_t2", "handz_t2", "ubm_base_h1+handz_t2"]:
            X = arm(a)
            for t in ("ast", "mel", "ons"):
                ra, t1 = retrieval(X, t); out[f"{a}|{t}"] = dict(rank=ra, top1=t1, mean=float(np.mean(list(ra.values()))), top1_mean=float(np.mean(list(t1.values()))))
                print(a, t, out[f"{a}|{t}"]["mean"], out[f"{a}|{t}"]["top1_mean"], flush=True)
        s = [str(i) for i in range(1, 21)] if isinstance(next(iter(out["ubm_base_h1|ast"]["rank"])), str) else list(range(1, 21))
        u = np.array([out["ubm_base_h1|ast"]["rank"][i] for i in s]); h = np.array([out["handz_t2|ast"]["rank"][i] for i in s])
        p = np.array([out["perm_ubm_base_h1|ast"]["rank"][i] for i in s])
        out["primary"] = dict(ubm=u.mean(), handz=h.mean(), perm=p.mean(), delta=float((u - h).mean()), P4=signflip_p(u - h, 0.02), P5=signflip_p(u - p),
                              P4_uncorr_point=float((u - h).mean()))
        atomic_json(f"{RES}/t2_main.json", out); print(out["primary"])
    elif sys.argv[1] == "null":
        r0, r1 = int(sys.argv[2]), int(sys.argv[3]); X = arm("ubm_base_h1"); vals = []
        for rep in range(r0, r1):
            ra, _ = retrieval(X, "ast", shift_rng=np.random.default_rng(5000 + rep)); vals.append(float(np.mean(list(ra.values()))))
        atomic_json(f"{RES}/t2_null_{r0}_{r1}.json", dict(vals=vals)); print(np.mean(vals))
