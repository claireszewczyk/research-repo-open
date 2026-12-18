"""Load cached per-subject features into aligned arrays; ENV (backward TRF) decoder; CV helpers."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from w6lib import CACHE, NAMES32, FRONTO_TEMPORAL, zscore_by
SUBS = [f"sub-{i:03d}" for i in range(1, 21)]
HALF_A = [1, 2, 3, 7, 10, 13, 14, 15, 16, 19]
HALF_B = [4, 5, 6, 8, 9, 11, 12, 17, 18, 20]
SONG_FOLDS = [[3, 5, 8], [6, 11, 12], [1, 4, 10], [2, 7, 9]]
LAGS = 13  # 0-240 ms at 50 Hz


def load_all(synthetic=False, emb_tag=""):
    D = {k: [] for k in ["subj", "song", "wk", "pc8", "emg8", "pc4", "ts10"]}
    rec = {"subj": [], "song": [], "reclev": [], "drift": []}
    envs = {}
    for si, s in enumerate(SUBS, 1):
        f = np.load(f"{CACHE}/prep_{s}.npz") if not synthetic else synth_prep(si)
        n = len(f["wsong"])
        D["subj"].append(np.full(n, si)); D["song"].append(f["wsong"]); D["wk"].append(f["wk"])
        for k in ["pc8", "emg8", "pc4", "ts10"]: D[k].append(f[k])
        rec["subj"].append(np.full(12, si)); rec["song"].append(np.arange(1, 13))
        rec["reclev"].append(f["reclev"]); rec["drift"].append(f["drift"])
        for k in range(1, 13): envs[(si, k)] = f[f"env_s{k}"]
    D = {k: np.concatenate(v) for k, v in D.items()}
    rec = {k: np.concatenate(v) if k in ("subj", "song") else np.concatenate(v) for k, v in rec.items()}
    return D, rec, envs


def load_emb(size, perm, readout, synthetic=False, tag=""):
    out = []
    for si, s in enumerate(SUBS, 1):
        if synthetic:
            rng = np.random.default_rng(si * 100 + (perm or 0)); f = synth_prep(si); n = len(f["wsong"])
            base = rng.normal(size=(n, 384 if size == "small" else 768)).astype(np.float32)
            e = {"mean": base, "h1": base + 0.1, "t4": np.repeat(base[:, None], 4, 1)}[readout]
        else:
            e = np.load(f"{CACHE}/emb{tag}_{s}_{size}_{perm}.npz")[readout]
        out.append(e.reshape(len(e), -1))
    return np.concatenate(out)


def synth_prep(si):
    """Synthetic stand-in with a weak song signal (dry run only)."""
    rng = np.random.default_rng(si); n_per = 28; songs = np.repeat(np.arange(1, 13), n_per); n = len(songs)
    sig = np.eye(12)[songs - 1] @ rng.normal(size=(12, 32 * 23)) * 0.0 + np.eye(12)[songs - 1] @ np.random.default_rng(99).normal(size=(12, 32 * 23)) * 0.3
    pc8 = (rng.normal(size=(n, 32 * 23)) + sig).reshape(n, 32, 23).astype(np.float32)
    d = dict(wsong=songs, wk=np.tile(np.arange(n_per), 12), pc8=pc8, emg8=rng.normal(size=(n, 32, 2)).astype(np.float32),
             pc4=pc8.copy(), ts10=rng.normal(size=(n, 32, 40)).astype(np.float32),
             reclev=rng.normal(size=(12, 64)).astype(np.float32), drift=rng.normal(size=(12, 64)).astype(np.float32))
    for k in range(1, 13): d[f"env_s{k}"] = rng.normal(size=(32, 50 * (n_per * 4 + 8))).astype(np.float32)
    return d


def audio_env(synthetic=False):
    if synthetic:
        r = np.random.default_rng(5); return {k: r.normal(size=50 * (28 * 4 + 8)).astype(np.float32) for k in range(1, 13)}
    a = np.load(f"{CACHE}/audio.npz"); return {k: a[f"env_{k}"] for k in range(1, 13)}


# ---------------- ENV: backward TRF decoder ----------------
def _lagged(eeg):
    """eeg (32,T) -> (T-LAGS+1, 32*LAGS): EEG at t..t+12 decodes the envelope at t."""
    C, T = eeg.shape; Tn = T - LAGS + 1
    return np.stack([eeg[:, l:l + Tn] for l in range(LAGS)], -1).transpose(1, 0, 2).reshape(Tn, C * LAGS)


def _stats(si, envs, aenv, cache):
    if si in cache: return cache[si]
    XtX = 0; Xty = 0; parts = []
    for k in range(1, 13):
        e = envs[(si, k)]; X = _lagged(e); y = aenv[k][: len(X)]; X = X[: len(y)]
        XtX = XtX + X.T @ X; Xty = Xty + X.T @ y; parts.append((X, y))
    cache[si] = (XtX, Xty, parts); return cache[si]


ALPHAS = 10.0 ** np.arange(1, 7)


def fit_decoder(train_subj, envs, aenv, cache, alpha=None):
    """Ridge decoder; alpha by inner leave-participant-out CV (max mean r) unless given."""
    S = {s: _stats(s, envs, aenv, cache) for s in train_subj}
    tot_A = sum(v[0] for v in S.values()); tot_b = sum(v[1] for v in S.values())
    if alpha is None:
        score = np.zeros(len(ALPHAS)); cnt = 0
        for s in train_subj:
            A = tot_A - S[s][0]; b = tot_b - S[s][1]; lam, V = np.linalg.eigh(A); Vb = V.T @ b; sc = np.trace(A) / len(A)
            W = V @ (Vb[:, None] / (lam[:, None] + ALPHAS[None, :] * sc))  # (F, n_alpha)
            for X, y in S[s][2][:4]:
                P = X @ W; P = P - P.mean(0); yc = y - y.mean()
                score += (P * yc[:, None]).sum(0) / (np.linalg.norm(P, axis=0) * np.linalg.norm(yc) + 1e-12); cnt += 1
        alpha = ALPHAS[int(np.argmax(score))]
    sc = np.trace(tot_A) / len(tot_A)
    return np.linalg.solve(tot_A + alpha * sc * np.eye(len(tot_A)), tot_b), alpha


def song_templates(aenv, step=5, L=400):
    T = {}
    for k, e in aenv.items():
        offs = np.arange(0, len(e) - L + 1, step)
        M = np.stack([e[o:o + L] for o in offs]); M = M - M.mean(1, keepdims=True)
        T[k] = M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-9)
    return T


def env_features(w, subj_list, D, envs, templ):
    """For windows of subj_list: reconstruct the 8-s envelope, correlate with all songs/offsets.
    Returns (rows, 24 features: max and mean corr per song)."""
    rows = np.where(np.isin(D["subj"], subj_list))[0]
    F = np.zeros((len(D["subj"]), 24), np.float32)
    for s in subj_list:
        for k in range(1, 13):
            idx = np.where((D["subj"] == s) & (D["song"] == k))[0]
            if len(idx) == 0: continue
            rec = _lagged(envs[(s, k)]) @ w; rec = np.pad(rec, (0, 400))
            R = np.stack([rec[wk * 200: wk * 200 + 400] for wk in D["wk"][idx]])
            R = R - R.mean(1, keepdims=True); R /= (np.linalg.norm(R, axis=1, keepdims=True) + 1e-9)
            for kk in range(1, 13):
                c = R @ templ[kk].T; F[idx, kk - 1] = c.max(1); F[idx, 12 + kk - 1] = c.mean(1)
    return rows, F[rows]


_ENVMEMO = {}
def env_block(train_subj, test_subj, D, envs, aenv, templ, cache):
    """Cross-fitted ENV features: training windows from decoders that left that participant out."""
    key = (tuple(sorted(train_subj)), tuple(sorted(test_subj)))
    if key in _ENVMEMO: return _ENVMEMO[key]
    F = np.zeros((len(D["subj"]), 24), np.float32)
    w, a = fit_decoder(train_subj, envs, aenv, cache)
    rows, f = env_features(w, test_subj, D, envs, templ); F[rows] = f
    for s in train_subj:
        w_s, _ = fit_decoder([t for t in train_subj if t != s], envs, aenv, cache, alpha=a)  # alpha from the outer training set
        rows, f = env_features(w_s, [s], D, envs, templ); F[rows] = f
    _ENVMEMO[key] = (F, a)
    return F, a


def folds_of(subjects, k=5, seed=0):
    p = np.random.default_rng(seed).permutation(sorted(subjects))
    return [list(p[i::k]) for i in range(k)]
