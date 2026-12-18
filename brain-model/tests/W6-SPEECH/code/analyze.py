"""Stage 1 (per subject, all arms) and Stage 2 (selection, stats, kills).
usage: analyze.py stage1 A sub-001 | analyze.py stage1 B HK001 | analyze.py stage2 | analyze.py stage2b A sub-001 ..."""
import sys, os, json, zipfile, re, glob, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import lib

RES = f"{lib.ROOT}/results"; os.makedirs(RES, exist_ok=True)
ALPHAS = np.logspace(0, 8, 9)
NPC = 64
ENC = ["ubm_small", "ubm_base", "perm_small", "perm_base"]
ARMS = [("hand", "raw"), ("hand", "z")] + [(e, ro, nz) for e in ENC for ro in ("time", "mean") for nz in ("raw", "z")]
SUBS_A = [f"sub-{i:03d}" for i in range(1, 20)]
_BAD_B = {31, 19, 23, 30, 42, 44, 45}
SUBS_B = [f"HK{i:03d}" for i in range(1, 53) if i not in _BAD_B][:20]
NULL_REPS = 200


def arm_name(a):
    return "_".join(a)


# ---------------- data loading ----------------
def speech_A(run):
    d = np.load(f"{lib.CACHE}/speech/A_audio{run:02d}.npz")
    return {"w2v": d["w2v"].astype(np.float32), "mel": d["mel"], "env": d["env"]}


def recs_A(sub):
    out = []
    for r in range(1, 21):
        d = np.load(f"{lib.CACHE}/A/{sub}/run-{r:02d}.npz")
        sp = speech_A(r)
        out.append(dict(name=f"run{r:02d}", d=d, sp=sp, mask=np.ones(len(sp["w2v"]), bool)))
    return out


def trigger_table():
    z = zipfile.ZipFile(f"{lib.ROOT}/data/ds004718/annotation/trig.xlsx")
    ss = [re.sub(r"<[^>]+>", "", s) for s in re.findall(r"<si>.*?</si>", z.read("xl/sharedStrings.xml").decode(), flags=re.S)]
    rows = re.findall(r'<row r="(\d+)"[^>]*>(.*?)</row>', z.read("xl/worksheets/sheet1.xml").decode(), flags=re.S)
    tab = []
    for _, body in rows[1:]:
        d = {col: (ss[int(v)] if 't="s"' in at else v) for col, at, v in re.findall(r'<c r="([A-Z]+)\d+"([^>]*)>(?:<v>([^<]*)</v>)?', body)}
        tab.append((d["A"], int(float(d["B"]))))
    return tab


def recs_B(sub):
    d = np.load(f"{lib.CACHE}/B/{sub}/rec.npz")
    tab = trigger_table()
    codes = []
    for c in d["ann_codes"]:
        try: codes.append(int(float(c)))
        except ValueError: codes.append(-1)
    on = d["ann_on"]; starts = np.full(len(tab), np.nan); cur = 0
    for i, (_, exp) in enumerate(tab):
        hit = next((j for j in range(cur, min(cur + 6, len(codes))) if codes[j] == exp), None)
        if hit is not None: starts[i] = on[hit]; cur = hit + 1
    q = np.array([not s.endswith(".wav") for s, _ in tab]); block = np.cumsum(q & ~np.r_[False, q[:-1]])
    S = np.load(f"{lib.CACHE}/speech/B_sentences.npz", allow_pickle=True)
    names = list(S["names"]); sil = np.load(f"{lib.CACHE}/speech/B_silence.npy")
    T = int(d["dur"] * lib.FEAT_FS)
    sp = {"w2v": np.tile(sil[:768], (T, 1)).astype(np.float32), "mel": np.tile(sil[768:808], (T, 1)).astype(np.float32),
          "env": np.tile(sil[808:810], (T, 1)).astype(np.float32)}
    mask = np.zeros(T, bool); spans = {b: [np.inf, -np.inf] for b in range(4)}
    for i, (stim, _) in enumerate(tab):
        if q[i] or not np.isfinite(starts[i]): continue
        k = names.index(stim); i0 = int(round(starts[i] * lib.FEAT_FS))
        for key in ("w2v", "mel", "env"):
            f = S[key][k].astype(np.float32); n = max(0, min(len(f), T - i0)); sp[key][i0:i0 + n] = f[:n]
        n = max(0, min(len(S["w2v"][k]), T - i0)); mask[i0:i0 + n] = True
        b = int(block[i]); spans[b][0] = min(spans[b][0], starts[i]); spans[b][1] = max(spans[b][1], starts[i] + S["dur"][k])
    return [dict(name="rec", d=d, sp=sp, mask=mask, spans=spans, n_found=int(np.isfinite(starts).sum()))]


# ---------------- segment positions ----------------
def max_t0(rec):
    d = rec["d"]; ntok = len(d["ubm_small"])
    lim = min(ntok * lib.TOK, len(d["h32_lf"]) / lib.FEAT_FS) - (lib.SEG + lib.LAGSPAN)
    lim = min(lim, len(rec["sp"]["w2v"]) / lib.FEAT_FS - lib.SEG)
    return lim


def t0s_in(rec, lo, hi, stride):
    hi = min(hi - lib.SEG, max_t0(rec)); t = np.arange(np.ceil(lo / lib.TOK) * lib.TOK, hi + 1e-9, stride)
    m = rec["mask"]; L = int(lib.SEG * lib.FEAT_FS)
    keep = [x for x in t if m[int(round(x * lib.FEAT_FS)):int(round(x * lib.FEAT_FS)) + L].sum() >= 15]
    return np.array(keep)


def splits(ds, recs):
    """Returns dict split -> list of (rec_index, t0s)."""
    out = {"train": [], "val": [], "test": [], "test13": []}
    if ds == "A":
        for i, r in enumerate(recs):
            run = i + 1; full = (0.0, 1e9)
            if run <= 14: out["train"].append((i, t0s_in(r, *full, 1.0)))
            elif run == 15: out["val"].append((i, t0s_in(r, *full, 3.0))); out["valtrain"] = [(i, t0s_in(r, *full, 1.0))]
            else:
                out["test"].append((i, t0s_in(r, *full, 3.0))); out["test13"].append((i, t0s_in(r, *full, 13.0)))
    else:
        r = recs[0]; sp = r["spans"]
        out["train"] = [(0, np.concatenate([t0s_in(r, *sp[b], 1.0) for b in (0, 1)]))]
        out["val"] = [(0, t0s_in(r, *sp[2], 3.0))]; out["valtrain"] = [(0, t0s_in(r, *sp[2], 1.0))]
        out["test"] = [(0, t0s_in(r, *sp[3], 3.0))]; out["test13"] = [(0, t0s_in(r, *sp[3], 13.0))]
    return out


# ---------------- features ----------------
def series(rec, kind, norm, shift_s=0.0):
    d = rec["d"]
    if kind == "hand":
        s = np.concatenate([d["h32_lf"], d["h32_env"]], 1).astype(np.float32); fs = lib.FEAT_FS
    elif kind == "handfull":
        s = np.concatenate([d["hf_lf"], d["hf_env"]], 1).astype(np.float32); fs = lib.FEAT_FS
    elif kind == "proxy":
        s = d["proxy"].astype(np.float32)
        if "eog" in d.files:  # B: VEO/HEO lf+env + T7/T8 env (last 2 cols of proxy)
            s = np.concatenate([d["eog"], s[:, -2:]], 1).astype(np.float32)
        fs = lib.FEAT_FS
    else:
        s = d[kind].astype(np.float32); fs = 1 / lib.TOK
    if norm == "z": s = lib.zscore_rec(s)
    if shift_s: s = np.roll(s, int(round(shift_s * fs)), axis=0)
    return s, fs


def feats(recs, idx_t0s, arm, shift=None):
    """arm tuple -> X (n,p). shift: dict rec_index -> seconds (circular shift of brain series)."""
    Xs = []
    for i, t0 in idx_t0s:
        if len(t0) == 0: continue
        sh = 0.0 if shift is None else shift.get(i, 0.0)
        if arm[0] in ("hand", "handfull", "proxy"):
            s, _ = series(recs[i], arm[0], arm[1] if len(arm) > 1 else "z", sh); Xs.append(lib.seg_brain(s, t0))
        elif arm[0] == "concat":
            Xs.append(np.concatenate([feats(recs, [(i, t0)], arm[1], shift and {i: sh}), feats(recs, [(i, t0)], arm[2], shift and {i: sh})], 1))
        else:
            s, _ = series(recs[i], arm[0], arm[2], sh); tm, mn = lib.seg_tokens(s, t0)
            Xs.append(tm if arm[1] == "time" else mn)
    return np.concatenate(Xs).astype(np.float32)


def target(recs, idx_t0s, kind):
    return np.concatenate([lib.seg_speech(recs[i]["sp"][kind], t0) for i, t0 in idx_t0s if len(t0)]).astype(np.float32)


# ---------------- ridge / scoring ----------------
class Ridge:
    def fit(self, X, Y):
        self.mx, self.sx = X.mean(0), X.std(0) + 1e-6; Xs = (X - self.mx) / self.sx
        self.my = Y.mean(0); Yc = Y - self.my; n, p = Xs.shape; self.Xs = Xs
        if n <= p:
            lam, Q = np.linalg.eigh(Xs @ Xs.T); self.mode = "dual"; self.lam, self.Q = lam.clip(0), Q; self.QtY = Q.T @ Yc
        else:
            lam, V = np.linalg.eigh(Xs.T @ Xs); self.mode = "primal"; self.lam, self.V = lam.clip(0), V; self.VtXtY = V.T @ (Xs.T @ Yc)
        return self

    def W(self, a):
        if self.mode == "dual":
            return self.Xs.T @ (self.Q @ (self.QtY / (self.lam + a)[:, None]))
        return self.V @ (self.VtXtY / (self.lam + a)[:, None])

    def predict(self, X, W):
        return ((X - self.mx) / self.sx) @ W + self.my


class Target:
    def fit(self, Y):
        self.m, self.s = Y.mean(0), Y.std(0) + 1e-6; Z = (Y - self.m) / self.s
        if Z.shape[1] > NPC:
            U, S, Vt = np.linalg.svd(Z - Z.mean(0), full_matrices=False); self.P = Vt[:NPC].T
        else:
            self.P = np.eye(Z.shape[1], dtype=np.float32)
        T = Z @ self.P; self.tm, self.ts = T.mean(0), T.std(0) + 1e-6
        return self

    def __call__(self, Y):
        return (((Y - self.m) / self.s) @ self.P - self.tm) / self.ts


def sim(P, Y):
    Pn = P / (np.linalg.norm(P, axis=1, keepdims=True) + 1e-9); Yn = Y / (np.linalg.norm(Y, axis=1, keepdims=True) + 1e-9)
    return Pn @ Yn.T


def topk(S, k=10, ncand=50, draws=20, seed=0):
    n = len(S); dg = np.diag(S)
    if ncand >= n:
        return float(((S > dg[:, None]).sum(1) < k).mean())
    rng = np.random.default_rng(seed); acc = 0.0
    for _ in range(draws):
        R = rng.random((n, n)); np.fill_diagonal(R, 2.0)
        idx = np.argpartition(R, ncand - 1, axis=1)[:, :ncand - 1]
        acc += ((S[np.arange(n)[:, None], idx] > dg[:, None]).sum(1) < k).mean()
    return float(acc / draws)


def top20pct(S):
    n = len(S); k = max(1, int(round(0.2 * n))); return float(((S > np.diag(S)[:, None]).sum(1) < k).mean())


def fit_eval(recs, sp, arm, tkind="w2v", residual_on=None):
    """Validation-tuned ridge; returns dict with val, test scores and the fitted pieces for nulls."""
    Xtr, Xva = feats(recs, sp["train"], arm), feats(recs, sp["val"], arm)
    Xvt = feats(recs, sp["valtrain"], arm)
    Ytr_raw, Yva_raw, Yvt_raw = target(recs, sp["train"], tkind), target(recs, sp["val"], tkind), target(recs, sp["valtrain"], tkind)
    if residual_on is not None:  # K5b: residualise brain features on artifact-proxy features (fit on train)
        Rtr, Rva, Rvt = (feats(recs, sp[s], residual_on) for s in ("train", "val", "valtrain"))
        B = np.linalg.lstsq(np.c_[Rtr, np.ones(len(Rtr))], Xtr, rcond=None)[0]
        res = lambda X, R: X - np.c_[R, np.ones(len(R))] @ B
        Xtr, Xva, Xvt = res(Xtr, Rtr), res(Xva, Rva), res(Xvt, Rvt)
    tg = Target().fit(Ytr_raw); m = Ridge().fit(Xtr, tg(Ytr_raw)); Yva = tg(Yva_raw)
    vs = [topk(sim(m.predict(Xva, m.W(a)), Yva)) for a in ALPHAS]
    ai = int(np.max(np.flatnonzero(np.array(vs) == max(vs))))
    # refit on train + val (1-s stride val segments)
    X2 = np.concatenate([Xtr, Xvt]); Y2_raw = np.concatenate([Ytr_raw, Yvt_raw])
    tg2 = Target().fit(Y2_raw); m2 = Ridge().fit(X2, tg2(Y2_raw)); W = m2.W(ALPHAS[ai])
    def score(split, shift=None, metric="main", draws=20):
        X = feats(recs, sp[split], arm, shift)
        if residual_on is not None:
            R = feats(recs, sp[split], residual_on, shift); X = res(X, R)
        S = sim(m2.predict(X, W), tg2(target(recs, sp[split], tkind)))
        if metric == "main": return topk(S, draws=draws), topk(S, ncand=len(S))
        return top20pct(S)
    t50, tfull = score("test"); t13 = score("test13", metric="k3")
    return dict(val=max(vs), alpha=float(ALPHAS[ai]), test50=t50, testfull=tfull, test13=t13,
                n_train=len(Xtr), n_test=int(sum(len(t) for _, t in sp["test"])), n_test13=int(sum(len(t) for _, t in sp["test13"])),
                _score=score)


def null_shifts(recs, sp, rep):
    """Shift (s) per test recording for null rep `rep`; same u across subjects. shift in [20 s, len-20 s], 0.5-s grid."""
    u = np.random.default_rng(2026 + rep).random()
    out = {}
    for i, _ in sp["test"]:
        L = len(recs[i]["d"]["ubm_small"]) * lib.TOK
        out[i] = np.round((20 + u * (L - 40)) / lib.TOK) * lib.TOK
    return out


def load(ds, sub):
    recs = recs_A(sub) if ds == "A" else recs_B(sub)
    return recs, splits(ds, recs)


def stage1(ds, sub):
    p = f"{RES}/stage1_{ds}_{sub}.json"
    if os.path.exists(p): return
    try:
        fd = os.open(p + ".lock", os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.close(fd)
    except FileExistsError:
        return
    recs, sp = load(ds, sub)
    info = {s: int(sum(len(t) for _, t in v)) for s, v in sp.items()}
    if ds == "B": info["triggers_found"] = recs[0]["n_found"]
    out = {"info": info, "arms": {}}
    for arm in ARMS:
        r = fit_eval(recs, sp, arm); sc = r.pop("_score")
        r["null50"] = [sc("test", null_shifts(recs, sp, k), draws=2)[0] for k in range(NULL_REPS)]
        out["arms"][arm_name(arm)] = r
        print(ds, sub, arm_name(arm), {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k != "null50"}, flush=True)
    lib.atomic_json(p, out)


if __name__ == "__main__":
    if sys.argv[1] == "stage1":
        stage1(sys.argv[2], sys.argv[3])
