"""X1 analysis: held-out-person ridge prediction of network BOLD from EEG features.
Usage: python -I analysis.py <rennes|pennstate> [--quick]
Writes results/<dataset>_*.json / .csv. All choices are fixed in docs/preregistration.md."""
import json, os, sys, time
from pathlib import Path
import numpy as np, pandas as pd, scipy.stats as st

ROOT = Path(__file__).resolve().parents[1]
FEAT = Path(os.environ.get("X1_FEAT", "DATA_DIR/x1cache/feat"))
RES = Path(os.environ.get("X1_RES", str(ROOT / "results")))
NETS = ["visual", "somatomotor", "dorsal_attention", "salience_ventral_attention", "default", "thalamus"]
EXTRA_T = ["global_signal", "limbic", "frontoparietal"]
LAGS = np.array([4.0, 7.0, 10.0, 13.0])     # s, lag of window centre before the volume mid-time
NPC = 128
ALPHAS = 10.0 ** np.arange(0, 6.01, 0.5)
K_OUT, K_IN = 5, 3
N_SHIFT, N_BOOT = 1000, 10000
FD_MAX, MIN_VOLS = 0.5, 100
SEED = 20261218


# ------------------------------------------------------------------ helpers
def hrf(t):
    from scipy.stats import gamma
    return gamma.pdf(t, 6) - gamma.pdf(t, 16) / 6.0


def zrun(a):
    a = np.asarray(a, np.float64)
    sd = a.std(0)
    return (a - a.mean(0)) / np.where(sd > 0, sd, 1)


def regress_out(y, C):
    C = np.column_stack([np.ones(len(y)), C])
    beta, *_ = np.linalg.lstsq(C, y, rcond=None)
    return y - C @ beta


def corr_cols(a, b):
    a = a - a.mean(0); b = b - b.mean(0)
    den = np.sqrt((a * a).sum(0) * (b * b).sum(0))
    return np.where(den > 0, (a * b).sum(0) / np.where(den > 0, den, 1), 0.0)


# ------------------------------------------------------------------ load
def load(dset):
    runs, excl = [], []
    for f in sorted((FEAT / dset).glob("*.npz")):
        z = np.load(f, allow_pickle=False)
        meta = json.loads(str(z["meta"]))
        pid = f.stem
        for m in meta:
            rn = m["run"]
            if "error" in m:
                excl.append((pid, rn, m["error"])); continue
            if m["fd_mean"] > FD_MAX:
                excl.append((pid, rn, f"mean FD {m['fd_mean']:.2f} > {FD_MAX}")); continue
            tr, nb = m["tr"], m["n_bold"]
            g = z[f"{rn}|g"].astype(np.float64)
            c = g - 4.0                                   # window centres (s after volume-0 onset)
            conf = pd.DataFrame(z[f"{rn}|conf"], columns=m["conf_cols"])
            nss = [k for k in conf.columns if k.startswith("non_steady_state")]
            first_ok = int(conf[nss].to_numpy().any(1).nonzero()[0].max() + 1) if nss and conf[nss].to_numpy().any() else 0
            tj = np.arange(nb) * tr + tr / 2              # volume mid-times (fMRIPrep slice-time ref 0.5)
            V = np.flatnonzero((tj - LAGS.max() >= c.min()) & (tj - LAGS.min() <= c.max()) & (np.arange(nb) >= first_ok))
            if len(V) < MIN_VOLS:
                excl.append((pid, rn, f"only {len(V)} usable volumes")); continue
            T = pd.DataFrame(z[f"{rn}|targets"], columns=m["target_cols"])
            motion = conf[[k for k in conf.columns if k.startswith(("trans", "rot"))]].to_numpy()
            cos = conf[[k for k in conf.columns if k.startswith("cosine")]].to_numpy()
            trend = np.arange(nb, dtype=float)
            base_C = np.column_stack([motion, cos, trend])[V]
            fd = conf["framewise_displacement"].to_numpy()
            spikes = np.eye(nb)[:, fd > 0.5][V] if (fd > 0.5).any() else np.zeros((nb, 0))[V]
            strict_C = np.column_stack([base_C, conf[[k for k in conf.columns if k.startswith("a_comp_cor")] + ["csf", "white_matter"]].to_numpy()[V], spikes])
            Y = {}
            raw_t = T[NETS + EXTRA_T].to_numpy()[V]
            Y["primary"] = zrun(np.column_stack([regress_out(raw_t[:, i], base_C) for i in range(raw_t.shape[1])]))
            Y["strict"] = zrun(np.column_stack([regress_out(raw_t[:, i], strict_C) for i in range(raw_t.shape[1])]))
            gs = Y["primary"][:, NETS.__len__()]           # cleaned global signal
            Y["gsr"] = zrun(np.column_stack([regress_out(Y["primary"][:, i], gs[:, None]) for i in range(len(NETS))]))
            Y["fd"] = zrun(np.nan_to_num(fd[V])[:, None])
            task = np.zeros(nb)
            on = m.get("task_on") or []
            if on:
                fine = np.arange(0, nb * tr + 32, 0.1)
                box = np.zeros_like(fine)
                for o in on: box[(fine >= o) & (fine < o + 20)] = 1
                conv = np.convolve(box, hrf(np.arange(0, 32, 0.1)))[: len(fine)]
                task = np.interp(tj, fine, conv)
            fam = {"hand_raw": z[f"{rn}|hand"].astype(np.float64)}
            fam["hand"] = zrun(fam["hand_raw"])
            mask = z[f"{rn}|hand_nft_mask"]
            fam["hand_nft"] = zrun(fam["hand_raw"][:, mask])
            for k in ("ubm", "perm", "ubm_nft"):
                fam[k] = zrun(z[f"{rn}|{k}"].astype(np.float64))
            fam["vig"] = zrun(z[f"{rn}|vig"][:, None])
            fam["card"] = zrun(z[f"{rn}|card"])
            gr = z[f"{rn}|grad"][:, None].astype(np.float64)
            fam["grad"] = zrun(gr) if gr.std() > 0 else gr * 0
            runs.append(dict(pid=pid, run=rn, tr=tr, c=c, t=tj[V], V=V, Y=Y, fam=fam, task=task[V],
                             cohort=pid.split("_")[0], sleep="sleep" in rn))
    return runs, excl


# ------------------------------------------------------------------ design matrices
def lagged(F, c, t, mode="fir"):
    if mode == "fir":
        return np.column_stack([np.interp(t - L, c, F[:, k]) for L in LAGS for k in range(F.shape[1])])
    # canonical HRF on the window-centre grid (4-s step), sampled at volume times
    dt = np.median(np.diff(c))
    h = hrf(np.arange(0, 32, dt)); h /= h.sum()
    conv = np.column_stack([np.convolve(F[:, k], h)[: len(c)] for k in range(F.shape[1])])
    return np.column_stack([np.interp(t, c, conv[:, k]) for k in range(conv.shape[1])])


class PCAFit:
    def __init__(self, X, n):
        self.mu = X.mean(0)
        if n is None or X.shape[1] <= n:
            self.W = None
        else:
            from sklearn.utils.extmath import randomized_svd
            _, _, vt = randomized_svd(X - self.mu, n, n_oversamples=20, n_iter=7, random_state=SEED)
            self.W = vt.T

    def __call__(self, X):
        return X if self.W is None else (X - self.mu) @ self.W


_BLOCK_CACHE = {}
def build(runs, train_idx, spec, mode="fir"):
    """spec: list of (family, npc). Returns list of per-run design matrices (PCA fit on train runs).
    Blocks are cached per (runs object, family, npc, training set, mode): identical to recomputing."""
    blocks = []
    for famname, npc in spec:
        if famname == "task":
            blocks.append([r["task"][:, None] for r in runs]); continue
        key = (id(runs), famname, npc, tuple(train_idx), mode)
        if key not in _BLOCK_CACHE:
            if len(_BLOCK_CACHE) > 16: _BLOCK_CACHE.clear()  # memory cap (was 60; OOM)
            Xtr = np.concatenate([runs[i]["fam"][famname] for i in train_idx])
            p = PCAFit(Xtr, npc)
            _BLOCK_CACHE[key] = [lagged(p(r["fam"][famname]), r["c"], r["t"], mode) for r in runs]
        blocks.append(_BLOCK_CACHE[key])
    return [np.column_stack([b[i] for b in blocks]) for i in range(len(runs))]


# ------------------------------------------------------------------ ridge with inner people-CV
def ridge_fit_predict(X, Y, runs, train_idx, test_idx, inner_groups):
    """X, Y: lists per run. Standardise on train; per-target alpha by inner leave-people-out MSE."""
    Xtr = np.concatenate([X[i] for i in train_idx])
    mu, sd = Xtr.mean(0), Xtr.std(0); sd[sd == 0] = 1
    S = lambda A: (A - mu) / sd
    # Gram matrices summed per inner group (memory: one p x p matrix per group, not per run).
    # Same sums as per-run storage; only the floating-point summation order differs.
    gid = {}
    for gi, g in enumerate(inner_groups):
        for i in train_idx:
            if runs[i]["pid"] in g: gid[i] = gi
    ng = len(inner_groups) + 1                     # last slot: runs in no inner group (none expected)
    p = X[train_idx[0]].shape[1]
    G = [np.zeros((p, p)) for _ in range(ng)]; B = [np.zeros((p, Y[train_idx[0]].shape[1])) for _ in range(ng)]
    for i in train_idx:
        A = S(X[i]); k = gid.get(i, ng - 1); G[k] += A.T @ A; B[k] += A.T @ Y[i]
    Gt, Bt = sum(G), sum(B)
    def solve_excl(k, alphas):
        Gs = Gt if k is None else Gt - G[k]; Bs = Bt if k is None else Bt - B[k]
        lam, Q = np.linalg.eigh(Gs)
        QB = Q.T @ Bs
        return [Q @ (QB / (lam + a)[:, None]) for a in alphas]
    err = np.zeros((len(ALPHAS), Y[train_idx[0]].shape[1]))
    for gi, g in enumerate(inner_groups):
        te_in = [i for i in train_idx if runs[i]["pid"] in g]
        Ws = solve_excl(gi, ALPHAS)
        for a, W in enumerate(Ws):
            for i in te_in:
                err[a] += ((S(X[i]) @ W - Y[i]) ** 2).sum(0)
    best = err.argmin(0)
    Ws = solve_excl(None, ALPHAS)
    W = np.column_stack([Ws[best[k]][:, k] for k in range(len(best))])
    return {i: S(X[i]) @ W for i in test_idx}, ALPHAS[best]


def folds(runs, k, seed):
    rng = np.random.default_rng(seed)
    people = sorted({r["pid"] for r in runs})
    by_c = {}
    for p in people: by_c.setdefault(p.split("_")[0], []).append(p)
    out = [[] for _ in range(k)]; j = 0
    for c in sorted(by_c):                       # stratify by cohort
        ps = list(by_c[c]); rng.shuffle(ps)
        for p in ps: out[j % k].append(p); j += 1
    return out


def cv_predict(runs, spec, target="primary", mode="fir", cols=None, seed=SEED):
    """Leave-people-out predictions for every run. Returns dict run_index -> predictions."""
    outer = folds(runs, K_OUT, seed)
    preds, alphas = {}, []
    Yall = [r["Y"][target] if cols is None else r["Y"][target][:, cols] for r in runs]
    for f, test_people in enumerate(outer):
        tr = [i for i, r in enumerate(runs) if r["pid"] not in test_people]
        te = [i for i, r in enumerate(runs) if r["pid"] in test_people]
        inner = folds([runs[i] for i in tr], K_IN, seed + 1 + f)
        X = build(runs, tr, spec, mode)
        p, a = ridge_fit_predict(X, Yall, runs, tr, te, inner)
        preds.update(p); alphas.append(a.tolist())
    return preds, alphas


# ------------------------------------------------------------------ scoring
def person_scores(runs, preds, target="primary", cols=None, shift=None):
    """Per person mean over runs of per-target r. shift: dict run_index -> circular shift (volumes)."""
    rows = {}
    for i, r in enumerate(runs):
        y = r["Y"][target] if cols is None else r["Y"][target][:, cols]
        p = preds[i]
        if shift is not None:
            p = np.roll(p, shift[i], axis=0)
        rows.setdefault(r["pid"], []).append(corr_cols(p, y))
    return {k: np.mean(v, 0) for k, v in rows.items()}


def net_mean(scores, ncol=len(NETS)):
    return {k: float(np.mean(v[:ncol])) for k, v in scores.items()}


def bootstrap_delta(a, b, rng, n=N_BOOT):
    people = sorted(a)
    d = np.array([a[p] - b[p] for p in people])
    idx = rng.integers(0, len(d), (n, len(d)))
    bs = d[idx].mean(1)
    return dict(delta=float(d.mean()), ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                p_one_sided=float((1 + (bs <= 0).sum()) / (n + 1)), frac_pos=float((d > 0).mean()),
                n_people=len(d), per_person={p: float(x) for p, x in zip(people, d)})


def shift_null(runs, predA, predB=None, rng=None, n=N_SHIFT, cols_n=len(NETS)):
    """Null of mean r (A) and of Δ (A-B) with the EEG-side predictions circularly shifted > 60 s."""
    obsA = np.mean(list(net_mean(person_scores(runs, predA)).values()))
    obsD = None
    if predB is not None:
        sB = net_mean(person_scores(runs, predB))
        obsD = obsA - np.mean(list(sB.values()))
    nullA, nullD = [], []
    for _ in range(n):
        sh = {}
        for i, r in enumerate(runs):
            nV = len(r["t"]); m = int(np.ceil(60 / r["tr"]))
            sh[i] = int(rng.integers(m, nV - m)) if nV > 2 * m else int(nV // 2)
        a = np.mean(list(net_mean(person_scores(runs, predA, shift=sh)).values()))
        nullA.append(a)
        if predB is not None:
            b = np.mean(list(net_mean(person_scores(runs, predB, shift=sh)).values()))
            nullD.append(a - b)
    out = dict(obs_r=float(obsA), null_r_mean=float(np.mean(nullA)), null_r_95=float(np.percentile(nullA, 95)),
               p_r=float((1 + (np.array(nullA) >= obsA).sum()) / (n + 1)))
    if predB is not None:
        out.update(obs_delta=float(obsD), null_delta_95=float(np.percentile(nullD, 95)),
                   p_delta=float((1 + (np.array(nullD) >= obsD).sum()) / (n + 1)))
    return out


def holm(ps):
    order = np.argsort(ps); m = len(ps); adj = np.zeros(m); running = 0
    for k, i in enumerate(order):
        running = max(running, (m - k) * ps[i]); adj[i] = min(1.0, running)
    return adj.tolist()


# ------------------------------------------------------------------ within-person (secondary)
def within_person(runs, spec):
    """Leave-one-run-out inside each person with >= 3 runs; alpha by inner leave-one-run-out."""
    res = {}
    people = sorted({r["pid"] for r in runs})
    for p in people:
        idx = [i for i, r in enumerate(runs) if r["pid"] == p]
        if len(idx) < 3: continue
        sub = [runs[i] for i in idx]
        for r in sub: r["_pid_bak"] = r["pid"]
        for j, r in enumerate(sub): r["pid"] = f"{p}#run{j}"     # runs act as groups
        rs = []
        for j in range(len(sub)):
            tr = [k for k in range(len(sub)) if k != j]
            inner = [[sub[k]["pid"]] for k in tr]
            X = build(sub, tr, [(f, min(n or 10**6, 32)) for f, n in spec])
            pr, _ = ridge_fit_predict(X, [r["Y"]["primary"][:, :len(NETS)] for r in sub], sub, tr, [j], inner)
            rs.append(corr_cols(pr[j], sub[j]["Y"]["primary"][:, :len(NETS)]).mean())
        for r in sub: r["pid"] = r.pop("_pid_bak")
        res[p] = float(np.mean(rs))
    return res


# ------------------------------------------------------------------ main
SPECS = {
    "HAND": [("hand_raw", NPC)],
    "HANDz": [("hand", NPC)],
    "HANDfull": [("hand", None)],
    "UBM": [("ubm", NPC)],
    "PERM": [("perm", NPC)],
    "UBM+HAND": [("ubm", NPC), ("hand", NPC)],
    "PERM+HAND": [("perm", NPC), ("hand", NPC)],
    "VIG": [("vig", None)],
    "CARD": [("card", None)],
    "GRAD": [("grad", None)],
    "HAND+VIG": [("hand", NPC), ("vig", None)],
    "UBM+HAND+VIG": [("ubm", NPC), ("hand", NPC), ("vig", None)],
    "UBMpc1+HAND": [("ubm", 1), ("hand", NPC)],
    "HAND+ART": [("hand", NPC), ("card", None), ("grad", None)],
    "UBM+HAND+ART": [("ubm", NPC), ("hand", NPC), ("card", None), ("grad", None)],
    "HANDnft": [("hand_nft", NPC)],
    "UBMnft+HANDnft": [("ubm_nft", NPC), ("hand_nft", NPC)],
    "HAND+TASK": [("hand", NPC), ("task", None)],
    "UBM+HAND+TASK": [("ubm", NPC), ("hand", NPC), ("task", None)],
}


def main(dset, quick=False):
    global N_SHIFT, N_BOOT
    if quick: N_SHIFT, N_BOOT = 50, 500
    t0 = time.time()
    runs, excl = load(dset)
    rng = np.random.default_rng(SEED)
    out = dict(dataset=dset, n_people=len({r["pid"] for r in runs}), n_runs=len(runs),
               n_volumes=int(sum(len(r["t"]) for r in runs)), excluded_runs=excl)
    print(dset, out["n_people"], "people", out["n_runs"], "runs", out["n_volumes"], "volumes", flush=True)
    has_task = any(np.abs(r["task"]).sum() > 0 for r in runs)
    P, S, A = {}, {}, {}
    names = [k for k in SPECS if has_task or "TASK" not in k]
    for name in names:
        P[name], A[name] = cv_predict(runs, SPECS[name])
        S[name] = person_scores(runs, P[name])
        print(f"  {name:16s} r={np.mean(list(net_mean(S[name]).values())):.4f}  ({time.time() - t0:.0f}s)", flush=True)
    for name in ["HAND", "HANDz", "UBM+HAND", "UBM", "PERM+HAND"]:       # HRF variant (secondary)
        P[name + "@hrf"], _ = cv_predict(runs, SPECS[name], mode="hrf")
        S[name + "@hrf"] = person_scores(runs, P[name + "@hrf"])
    for tgt in ("gsr", "strict"):                                         # target-cleaning variants
        for name in ["HANDz", "UBM+HAND", "HAND", "UBM"]:
            cols = list(range(len(NETS)))
            P[f"{name}@{tgt}"], _ = cv_predict(runs, SPECS[name], target=tgt, cols=cols if tgt == "strict" else None)
            S[f"{name}@{tgt}"] = person_scores(runs, P[f"{name}@{tgt}"], target=tgt, cols=cols if tgt == "strict" else None)
    for name in ["HANDz", "UBM", "UBM+HAND", "PERM"]:                     # FD (motion) as a target
        P[f"{name}@fd"], _ = cv_predict(runs, SPECS[name], target="fd")
        S[f"{name}@fd"] = person_scores(runs, P[f"{name}@fd"], target="fd")
    # ---- summary tables
    tab = []
    for name, sc in S.items():
        ncol = 1 if name.endswith("@fd") else len(NETS)
        arr = np.array(list(sc.values()))
        row = dict(model=name, r_mean=float(arr[:, :ncol].mean()), r_sem=float(arr[:, :ncol].mean(1).std(ddof=1) / np.sqrt(len(arr))))
        if not name.endswith("@fd"):
            for j, n in enumerate(NETS): row[n] = float(arr[:, j].mean())
            if arr.shape[1] > len(NETS):
                for j, n in enumerate(EXTRA_T): row[n] = float(arr[:, len(NETS) + j].mean())
        tab.append(row)
    pd.DataFrame(tab).to_csv(RES / f"{dset}_model_table.csv", index=False)
    nm = {k: net_mean(v, 1 if k.endswith("@fd") else len(NETS)) for k, v in S.items()}
    hand_star = "HAND" if np.mean(list(nm["HAND"].values())) >= np.mean(list(nm["HANDz"].values())) else "HANDz"
    out["hand_star"] = hand_star
    tests = {}
    def T(a, b): return bootstrap_delta(nm[a], nm[b], rng)
    tests["primary_UBM+HAND_vs_HAND*"] = T("UBM+HAND", hand_star)
    tests["primary_UBM_vs_HAND*"] = T("UBM", hand_star)
    tests["K1_UBM+HAND_vs_PERM+HAND"] = T("UBM+HAND", "PERM+HAND")
    tests["K1_UBM_vs_PERM"] = T("UBM", "PERM")
    tests["K2a_with_ART"] = T("UBM+HAND+ART", "HAND+ART")
    tests["K2b_gsr_targets"] = T("UBM+HAND@gsr", "HANDz@gsr")
    tests["K2c_strict_targets"] = T("UBM+HAND@strict", "HANDz@strict")
    tests["K2c_fd_target_UBM+HAND_vs_HANDz"] = T("UBM+HAND@fd", "HANDz@fd")
    tests["K3_no_frontal_temporal"] = T("UBMnft+HANDnft", "HANDnft")
    tests["K4_with_VIG"] = T("UBM+HAND+VIG", "HAND+VIG")
    tests["K4_UBMpc1_gain"] = T("UBMpc1+HAND", "HANDz")
    if has_task: tests["K6_with_TASK"] = T("UBM+HAND+TASK", "HAND+TASK")
    tests["sec_HRF_UBM+HAND_vs_HAND*"] = T("UBM+HAND@hrf", hand_star + "@hrf")
    tests["sec_UBM+HAND_vs_HANDfull"] = T("UBM+HAND", "HANDfull")
    tests["sec_UBM+HAND_vs_HANDz"] = T("UBM+HAND", "HANDz")
    # K5 few people
    d = tests["primary_UBM+HAND_vs_HAND*"]["per_person"]
    top3 = sorted(d, key=d.get)[-3:]
    tests["K5_drop_top3_mean_delta"] = float(np.mean([v for k, v in d.items() if k not in top3]))
    # per-network deltas
    netd = {}
    for j, n in enumerate(NETS):
        a = {k: v[j] for k, v in S["UBM+HAND"].items()}; b = {k: v[j] for k, v in S[hand_star].items()}
        netd[n] = bootstrap_delta(a, b, rng, 2000)["delta"]
    netd["global_signal"] = bootstrap_delta({k: v[len(NETS)] for k, v in S["UBM+HAND"].items()},
                                            {k: v[len(NETS)] for k, v in S[hand_star].items()}, rng, 2000)["delta"]
    tests["per_network_delta_UBM+HAND_vs_HAND*"] = netd
    # sleep vs rest (Penn State)
    if any(r["sleep"] for r in runs):
        for tag, keep in (("rest", False), ("sleep", True)):
            sub = {i: r for i, r in enumerate(runs) if r["sleep"] == keep}
            def ps(name):
                rr = {}
                for i, r in sub.items():
                    rr.setdefault(r["pid"], []).append(corr_cols(P[name][i], r["Y"]["primary"])[:len(NETS)].mean())
                return {k: float(np.mean(v)) for k, v in rr.items()}
            tests[f"sec_{tag}_runs_UBM+HAND_vs_HAND*"] = bootstrap_delta(ps("UBM+HAND"), ps(hand_star), rng)
    # shift nulls
    out["shift_null_UBM+HAND_vs_HAND*"] = shift_null(runs, P["UBM+HAND"], P[hand_star], rng)
    out["shift_null_UBM_vs_HAND*"] = shift_null(runs, P["UBM"], P[hand_star], rng)
    out["shift_null_HAND*"] = shift_null(runs, P[hand_star], None, rng)
    # within-person (secondary)
    wp = {k: within_person(runs, SPECS[k]) for k in ["HANDz", "UBM+HAND", "UBM"]}
    common = sorted(set(wp["HANDz"]) & set(wp["UBM+HAND"]))
    if common:
        tests["sec_within_person_UBM+HAND_vs_HANDz"] = bootstrap_delta({k: wp["UBM+HAND"][k] for k in common}, {k: wp["HANDz"][k] for k in common}, rng)
        tests["sec_within_person_UBM_vs_HANDz"] = bootstrap_delta({k: wp["UBM"][k] for k in common}, {k: wp["HANDz"][k] for k in common}, rng)
        out["within_person_r"] = {k: float(np.mean(list(v.values()))) for k, v in wp.items()}
    out["tests"] = tests
    out["alphas"] = {k: v for k, v in A.items()}
    out["person_net_r"] = {k: v for k, v in nm.items()}
    out["runtime_s"] = time.time() - t0
    json.dump(out, open(RES / f"{dset}_results.json", "w"), indent=1)
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != "per_person"})
                      for k, v in tests.items()}, indent=1)[:6000])
    print("shift", out["shift_null_UBM+HAND_vs_HAND*"])


if __name__ == "__main__":
    main(sys.argv[1], quick="--quick" in sys.argv)
