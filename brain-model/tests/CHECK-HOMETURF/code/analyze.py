"""analyze.py <task> [--dry] [--nnull N]: subject-wise CV of UBM / PERM / HAND-lin / HAND-HGB / UBM+HAND
(+ secondaries), cluster bootstrap, shuffled-label null. Writes results/<task>_summary.json and _oof.npz.
--dry builds a small synthetic dataset with the same shapes and runs the whole path on it."""
import glob
import json
import os
import sys
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

CFG = dict(sleep=("clf", "kappa", 5), seizure=("clf", "auc", 5), eoec=("clf", "auc", 5),
           mi=("clf", "auc", 5), age=("reg", "mae", 5), p300=("clf", "auc", 99))
WITHIN = dict(sleep=True, seizure=True, eoec=True, mi=True, p300=True, age=False)


def load(task, dry=False):
    if dry:
        rng = np.random.default_rng(0)
        G, n = (12, 30) if task != "age" else (60, 1)
        g = np.repeat([f"s{i}" for i in range(G)], n)
        N = len(g)
        y = rng.integers(0, 5 if task == "sleep" else 2, N) if task != "age" else rng.uniform(20, 70, N)
        sig = (y - y.mean()) / (y.std() + 1e-9)
        d = dict(y=y, g=g, ubm=rng.standard_normal((N, 384)) + 0.3 * sig[:, None], perm=rng.standard_normal((N, 384)),
                 hand=rng.standard_normal((N, 60)) + 0.5 * sig[:, None], hand_scaled=rng.standard_normal((N, 40)))
        if task == "mi":
            A = rng.standard_normal((N, 21, 21)); d["cov_mu"] = d["cov_beta"] = np.einsum("nij,nkj->nik", A, A) / 21
            d["erd"] = rng.standard_normal((N, 44))
        if task == "p300":
            d["erp"] = rng.standard_normal((N, 322))
        return d
    files = sorted(glob.glob(f"{lib.WORK}/{task}/*.npz"))
    parts = [np.load(f, allow_pickle=False) for f in files]
    parts = [p for p in parts if "ubm" in p.files]
    keys = ["y", "ubm", "perm", "hand", "hand_scaled"] + [k for k in ("cov_mu", "cov_beta", "erd", "erp") if k in parts[0].files]
    d = {k: np.concatenate([p[k] for p in parts]) for k in keys}
    d["g"] = np.concatenate([np.repeat(str(p["unit"]), len(p["y"])) for p in parts])
    if task == "seizure":  # deviation D3: drop ictal runs labelled longer than 1200 s
        import pandas as pd
        sv = pd.read_csv(f"{lib.ROOT}/results/seizure_label_survey.tsv", sep="\t")
        bad = set(sv[(sv.task == "ictal") & ((sv.offset - sv.onset) > 1200)].run)
        run = np.concatenate([p["meta_run"] for p in parts])
        keep = ~np.isin(run, list(bad))
        print("D3 dropped runs", sorted(bad), "rows", int((~keep).sum()), flush=True)
        d = {k: v[keep] for k, v in d.items()}
    if task == "age":  # one row per subject: mean over windows
        ug = np.unique(d["g"])
        idx = [np.where(d["g"] == u)[0] for u in ug]
        d = {k: (np.stack([v[i].mean(0) for i in idx]) if k != "g" else ug) for k, v in d.items()}
    d["y"] = d["y"].astype(int) if task != "age" else d["y"].astype(float)
    return d


def csp_features(covs_list, y, tr, n_pairs=3):
    """Filter-bank CSP fit on rows tr -> function(rows) -> log-variance features."""
    from scipy.linalg import eigh
    Ws = []
    for C in covs_list:
        Cn = C / np.trace(C, axis1=1, axis2=2)[:, None, None]
        A, B = Cn[tr][y[tr] == 0].mean(0), Cn[tr][y[tr] == 1].mean(0)
        S = A + B + 1e-6 * np.eye(len(A))
        w, V = eigh(A, S)
        Ws.append(np.concatenate([V[:, :n_pairs], V[:, -n_pairs:]], 1))

    def f(rows):
        out = []
        for C, W in zip(covs_list, Ws):
            v = np.einsum("ci,ncd,di->ni", W, C[rows], W)
            out.append(np.log(v / v.sum(1, keepdims=True)))
        return np.concatenate(out, 1)
    return f


def run_fold(task, d, tr, te, kind, metric, models):
    y, g = d["y"], d["g"]
    out, chosen = {}, {}
    hand_static = [d["hand"]] + [d[k] for k in ("erd", "erp") if k in d]
    H = np.concatenate(hand_static, 1)
    if task == "mi":
        f = csp_features([d["cov_mu"], d["cov_beta"]], y, tr)
        Hc = np.zeros((len(y), 12)); Hc[tr] = f(tr); Hc[te] = f(te)
        H = np.concatenate([H, Hc], 1)
        H_noerd = np.concatenate([d["hand"], Hc], 1)
    feats = dict(ubm=d["ubm"], perm=d["perm"], hand=H, ubmhand=np.concatenate([d["ubm"], H], 1),
                 handscaled=d["hand_scaled"])
    if task == "mi":
        feats["hand_noerd"] = H_noerd
    for name, (fs, fam) in models.items():
        X = feats[fs]
        prm = lib.fit_tuned(X[tr], y[tr], g[tr], kind, metric, fam)
        m = lib.make_lin(kind, prm) if fam == "lin" else lib.make_hgb(kind, prm)
        m.fit(X[tr], y[tr])
        out[name] = lib.predict(m, X[te], kind)
        chosen[name] = prm
    return te, out, chosen


MODELS = {"UBM": ("ubm", "lin"), "PERM": ("perm", "lin"), "HAND_lin": ("hand", "lin"), "HAND_HGB": ("hand", "hgb"),
          "UBM+HAND": ("ubmhand", "lin"), "HANDscaled_lin": ("handscaled", "lin"), "UBM_HGB": ("ubm", "hgb")}


def cluster_boot(y, preds, g, kind, metric, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    ug = np.unique(g)
    idx = {u: np.where(g == u)[0] for u in ug}
    res = {k: [] for k in preds}
    for _ in range(n):
        ii = np.concatenate([idx[u] for u in rng.choice(ug, len(ug), replace=True)])
        if kind == "clf" and len(np.unique(y[ii])) < (2 if metric == "auc" else 2):
            continue
        for k, s in preds.items():
            try:
                res[k].append(lib.score(y[ii], s[ii], kind, metric))
            except ValueError:
                res[k].append(np.nan)
    return {k: np.array(v) for k, v in res.items()}


def main(task, dry=False, nnull=100):
    from joblib import Parallel, delayed
    kind, metric, k = CFG[task]
    d = load(task, dry)
    y, g = d["y"], d["g"]
    models = dict(MODELS)
    if task == "mi":
        models["HAND_noERD_lin"] = ("hand_noerd", "lin")
    print(task, "rows", len(y), "groups", len(np.unique(g)), {kk: v.shape for kk, v in d.items() if hasattr(v, "shape")}, flush=True)
    folds = lib.group_folds(g, k)
    t = time.time()
    res = Parallel(n_jobs=4)(delayed(run_fold)(task, d, tr, te, kind, metric, models) for tr, te in folds)
    print("cv done", round(time.time() - t), "s", flush=True)
    shape = (len(y),) if (kind == "reg" or metric != "kappa") else (len(y), len(np.unique(y)))
    oof = {m: np.zeros(shape) for m in models}
    chosen = {m: [] for m in models}
    for te, out, ch in res:
        for m in models:
            oof[m][te] = out[m]
            chosen[m].append(ch[m])
    scores = {m: lib.score(y, oof[m], kind, metric) for m in models}
    extra = {}
    if task == "age":
        extra["r2"] = {m: lib.score(y, oof[m], kind, "r2") for m in models}
    best_hand = "HAND_lin" if scores["HAND_lin"] >= scores["HAND_HGB"] else "HAND_HGB"
    boot = cluster_boot(y, oof, g, kind, metric, n=200 if dry else 2000)

    def ci(a):
        a = a[np.isfinite(a)]
        return [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]

    def diff(a, b, two_sided):
        dd = boot[a] - boot[b]
        dd = dd[np.isfinite(dd)]
        obs = scores[a] - scores[b]
        p_le = (1 + (dd <= 0).sum()) / (1 + len(dd))
        p_ge = (1 + (dd >= 0).sum()) / (1 + len(dd))
        p = min(1.0, 2 * min(p_le, p_ge)) if two_sided else p_le
        return dict(diff=float(obs), ci95=ci(dd), p=float(p))

    tests = {"A_UBM_vs_bestHAND": diff("UBM", best_hand, True), "B_UBM_gt_PERM": diff("UBM", "PERM", False),
             "C_UBMplusHAND_gt_bestHAND": diff("UBM+HAND", best_hand, False)}
    secondary = {f"UBM_vs_{m}": diff("UBM", m, True) for m in models if m not in ("UBM",)}
    # shuffled-label null for the UBM probe, hyperparameter fixed at the most-chosen value
    vals, cnt = np.unique([str(c) for c in chosen["UBM"]], return_counts=True)
    c_fix = float(vals[np.argmax(cnt)])
    rng = np.random.default_rng(123)

    def one_null(seed):
        r = np.random.default_rng(seed)
        ys = y.copy()
        if WITHIN[task]:
            for u in np.unique(g):
                ii = np.where(g == u)[0]
                ys[ii] = ys[r.permutation(ii)]
        else:
            ys = ys[r.permutation(len(ys))]
        s = np.zeros(shape)
        for tr, te in folds:
            m = lib.make_lin(kind, c_fix).fit(d["ubm"][tr], ys[tr])
            s[te] = lib.predict(m, d["ubm"][te], kind)
        return lib.score(ys, s, kind, metric)
    t = time.time()
    null = np.array(Parallel(n_jobs=4)(delayed(one_null)(int(s)) for s in rng.integers(0, 2**31, nnull)))
    print("null done", round(time.time() - t), "s", flush=True)
    summary = dict(task=task, kind=kind, metric=metric, n_rows=int(len(y)), n_groups=int(len(np.unique(g))),
                   n_folds=len(folds), scores=scores, score_ci95={m: ci(boot[m]) for m in models}, best_hand=best_hand,
                   tests=tests, secondary=secondary, chosen_params={m: [str(c) for c in v] for m, v in chosen.items()},
                   null=dict(n=int(nnull), c_fixed=c_fix, mean=float(null.mean()), p95=float(np.percentile(null, 95)),
                             p=float((1 + (null >= scores["UBM"]).sum()) / (1 + nnull))), **extra)
    if kind == "clf" and metric == "auc":
        summary["class_counts"] = {str(c): int((y == c).sum()) for c in np.unique(y)}
    elif kind == "clf":
        summary["class_counts"] = {str(c): int((y == c).sum()) for c in np.unique(y)}
    tag = "_dry" if dry else ""
    os.makedirs(f"{lib.ROOT}/results", exist_ok=True)
    with open(f"{lib.ROOT}/results/{task}{tag}_summary.json.tmp", "w") as f:
        json.dump(summary, f, indent=1)
    os.replace(f"{lib.ROOT}/results/{task}{tag}_summary.json.tmp", f"{lib.ROOT}/results/{task}{tag}_summary.json")
    lib.atomic_savez(f"{lib.ROOT}/results/{task}{tag}_oof.npz", y=y, g=g, **{m.replace("+", "plus"): v for m, v in oof.items()})
    print(json.dumps({m: round(v, 4) for m, v in scores.items()}), json.dumps(tests), flush=True)


if __name__ == "__main__":
    nn = int(sys.argv[sys.argv.index("--nnull") + 1]) if "--nnull" in sys.argv else 100
    main(sys.argv[1], dry="--dry" in sys.argv, nnull=nn)
