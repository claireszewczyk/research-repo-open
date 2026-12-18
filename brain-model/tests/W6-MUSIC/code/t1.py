"""T1 song identification. Subcommands:
  sweep <pipe> [<pipe> ...]   per-participant BA in each half's 5-fold CV (writes res/t1_sweep_<pipe>.json)
  select                      choose best UBM / HAND on each half, compute P1/P2 (writes t1_primary.json)
  null <dir> <rep0> <rep1>    shuffled-label null reps for the selected UBM pipeline on the confirm half
  full <pipe>                 descriptive 20-participant 5-fold CV
pipe = <arm>:<clf>, clf in {lr, gbm}; arm names below. Env SYNTH=1 for the dry run."""
import os, sys, json, glob, numpy as np, warnings
sys.path.insert(0, os.path.dirname(__file__))
warnings.filterwarnings("ignore")
from w6lib import zscore_by, atomic_json, NAMES32, FRONTO_TEMPORAL
from w6data import *
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import balanced_accuracy_score
SYN = os.environ.get("SYNTH") == "1"
RES = os.environ.get("RES", "DATA_DIR/ubm-research/w6_music/results" + ("/synth" if SYN else ""))
os.makedirs(RES, exist_ok=True)
NTH = int(os.environ.get("NTH", "4"))
D, REC, ENVS = load_all(SYN)
AENV = audio_env(SYN); TEMPL = song_templates(AENV); ENVCACHE = {}
y_all = D["song"]; subj_all = D["subj"]
UBM_ARMS = ["ubm_small_mean", "ubm_base_mean", "ubm_small_t4", "ubm_base_t4", "ubmz_small_mean", "ubmz_base_mean", "ubm_base_mean+handz"]
HAND_ARMS = ["hand", "handz"]


def ch_keep(drop_ft):
    return [i for i, c in enumerate(NAMES32) if not (drop_ft and c in FRONTO_TEMPORAL)]


def arm_matrix(arm, drop_ft=False, emb_tag=""):
    """Static (fold-independent) part of an arm; returns (X, needs_env)."""
    keep = ch_keep(drop_ft)
    pc8 = D["pc8"][:, keep].reshape(len(y_all), -1)
    perm = None
    if arm.startswith("perm_"): perm = 7; arm = arm[5:]
    if arm == "hand": return pc8, True
    if arm == "handz": return zscore_by(pc8, subj_all), True
    if arm == "loud":
        bb = np.log(np.exp(D["pc8"][:, keep, :6]).sum(-1))  # broadband 1-45 Hz log power per channel
        return bb, True
    if arm == "emg": return D["emg8"][:, keep].reshape(len(y_all), -1), False
    parts = arm.split("+"); base = parts[0]
    _, size, ro = base.split("_"); z = base.startswith("ubmz")
    X = load_emb(size, perm, ro, SYN, emb_tag)
    if z: X = zscore_by(X, subj_all)
    if len(parts) > 1 and parts[1] == "handz":
        return np.concatenate([X, zscore_by(pc8, subj_all)], 1), True
    return X, False


def make_clf(kind, C=None):
    if kind == "gbm":
        import lightgbm as lgb
        return lgb.LGBMClassifier(n_estimators=200, num_leaves=15, learning_rate=0.05, colsample_bytree=0.2, subsample=0.8,
                                  subsample_freq=1, min_child_samples=20, max_bin=63, n_jobs=1, verbose=-1)
    return LogisticRegression(C=C, max_iter=400)


def fit_predict(kind, Xtr, ytr, gtr, Xte, C_fixed=None):
    if kind == "lr":
        sc = StandardScaler().fit(Xtr); Xtr, Xte = sc.transform(Xtr), sc.transform(Xte)
        if C_fixed is None:
            inner = folds_of(np.unique(gtr), 3, seed=3); best = (-1, None)
            for C in (1e-3, 1e-2, 1e-1):
                acc = []
                for f in inner:
                    te = np.isin(gtr, f)
                    m = make_clf("lr", C).fit(Xtr[~te], ytr[~te]); acc.append(balanced_accuracy_score(ytr[te], m.predict(Xtr[te])))
                if np.mean(acc) > best[0]: best = (np.mean(acc), C)
            C_fixed = best[1]
        return make_clf("lr", C_fixed).fit(Xtr, ytr).predict(Xte), C_fixed
    return make_clf("gbm").fit(Xtr, ytr).predict(Xte), None


def run_cv(arm, clf, subjects, y=None, C_fixed=None, drop_ft=False, emb_tag="", Xstatic=None, resid=None):
    """5-fold GroupKFold over `subjects`; returns per-subject BA dict and chosen Cs."""
    y = y_all if y is None else y
    X0, needs_env = (None, False) if arm == "trf" else (arm_matrix(arm, drop_ft, emb_tag) if Xstatic is None else Xstatic)
    pred = np.zeros(len(y_all), int); Cs = []
    for f in folds_of(subjects, 5, seed=1):
        tr = np.isin(subj_all, [s for s in subjects if s not in f]); te = np.isin(subj_all, f)
        trs = [s for s in subjects if s not in f]
        if arm == "trf":
            E, _ = env_block(trs, f, D, ENVS, AENV, TEMPL, ENVCACHE); pred[te] = E[te, :12].argmax(1) + 1; continue
        X = X0
        if needs_env:
            E, _ = env_block(trs, f, D, ENVS, AENV, TEMPL, ENVCACHE); X = np.concatenate([X0, E], 1)
        if resid is not None:  # regress nuisance R out of X using training rows only
            R = np.c_[resid, np.ones(len(resid))]; B = np.linalg.lstsq(R[tr], X[tr], rcond=None)[0]; X = X - R @ B
        p, C = fit_predict(clf, X[tr], y[tr], subj_all[tr], X[te], C_fixed); pred[te] = p; Cs.append(C)
    ba = {int(s): float(balanced_accuracy_score(y_all[subj_all == s], pred[subj_all == s])) for s in subjects}
    return ba, Cs, pred


def cmd_sweep(pipes):
    for pipe in pipes:
        out = f"{RES}/t1_sweep_{pipe.replace(':', '_').replace('+', 'PLUS')}.json"
        if os.path.exists(out): continue
        arm, clf = pipe.split(":"); r = {}
        for name, H in (("A", HALF_A), ("B", HALF_B)):
            ba, Cs, _ = run_cv(arm, clf, H); r[name] = dict(ba=ba, mean=float(np.mean(list(ba.values()))), Cs=Cs)
        atomic_json(out, dict(pipe=pipe, **r)); print(pipe, r["A"]["mean"], r["B"]["mean"], flush=True)


def signflip_p(d, margin=0.0, nflip=None):
    d = np.asarray(d) - margin; n = len(d); obs = d.mean()
    if nflip is None:
        import itertools; F = np.array(list(itertools.product([-1, 1], repeat=n)))
    else:
        F = np.random.default_rng(0).choice([-1, 1], size=(nflip, n))
    return float(((F * np.abs(d)).mean(1) >= obs - 1e-12).mean())


def load_sweeps():
    S = {}
    for f in glob.glob(f"{RES}/t1_sweep_*.json"):
        j = json.load(open(f)); S[j["pipe"]] = j
    return S


def cmd_select():
    S = load_sweeps(); out = {"pipes": {p: {"A": S[p]["A"]["mean"], "B": S[p]["B"]["mean"]} for p in S}}
    ubm = [p for p in S if p.split(":")[0] in UBM_ARMS]; hand = [p for p in S if p.split(":")[0] in HAND_ARMS + ["trf"]]
    for sel, conf in (("A", "B"), ("B", "A")):
        bu = max(ubm, key=lambda p: S[p][sel]["mean"]); bh = max(hand, key=lambda p: S[p][sel]["mean"])
        arm, clf = bu.split(":"); pp = f"perm_{arm}:{clf}"
        subs = sorted(S[bu][conf]["ba"], key=int)
        u = np.array([S[bu][conf]["ba"][s] for s in subs]); h = np.array([S[bh][conf]["ba"][s] for s in subs])
        pm = np.array([S[pp][conf]["ba"][s] for s in subs]) if pp in S else None
        d = u - h
        res = dict(best_ubm=bu, best_hand=bh, perm=pp, conf_half=conf, ubm=u.mean(), hand=h.mean(), perm_mean=None if pm is None else pm.mean(),
                   delta=d.mean(), P1=signflip_p(d, 0.02), P2=None if pm is None else signflip_p(u - pm),
                   per_subject=dict(subs=subs, ubm=u.tolist(), hand=h.tolist(), perm=None if pm is None else pm.tolist()))
        # K5 jackknife
        jk = [float(np.delete(d, i).mean()) for i in range(len(d))]
        pos = np.sort(np.clip(d, 0, None))[::-1]
        res["K5"] = dict(jackknife=jk, min_jk=min(jk), top2_share=float(pos[:2].sum() / (pos.sum() + 1e-12)))
        Cs = [c for c in S[bu][conf]["Cs"] if c is not None]
        res["modal_C"] = max(set(Cs), key=Cs.count) if Cs else None
        out[f"{sel}->{conf}"] = res
    atomic_json(f"{RES}/t1_primary.json", out); print(json.dumps({k: v for k, v in out.items() if k != "pipes"}, indent=1, default=float)[:3000])


def cmd_null(direction, r0, r1):
    P = json.load(open(f"{RES}/t1_primary.json"))[direction]; arm, clf = P["best_ubm"].split(":"); conf = HALF_A if P["conf_half"] == "A" else HALF_B
    Xs = arm_matrix(arm); vals = []
    for rep in range(r0, r1):
        rng = np.random.default_rng(1000 + rep); y = y_all.copy()
        for s in conf:  # permute song labels across each participant's files (recording level)
            m = subj_all == s; perm = rng.permutation(12) + 1; y[m] = perm[y_all[m] - 1]
        # test labels must stay intact: run_cv trains on permuted y, scores against y_all
        ba, _, _ = run_cv(arm, clf, conf, y=y, C_fixed=P["modal_C"], Xstatic=Xs)
        vals.append(float(np.mean(list(ba.values()))))
    atomic_json(f"{RES}/t1_null_{direction.replace('->', 'to')}_{r0}_{r1}.json", dict(vals=vals)); print(direction, r0, r1, np.mean(vals))


def cmd_full(pipe):
    arm, clf = pipe.split(":"); ba, Cs, pred = run_cv(arm, clf, list(range(1, 21)))
    atomic_json(f"{RES}/t1_full_{pipe.replace(':', '_').replace('+', 'PLUS')}.json", dict(ba=ba, mean=float(np.mean(list(ba.values()))), Cs=Cs))
    np.save(f"{RES}/t1_full_pred_{pipe.replace(':', '_').replace('+', 'PLUS')}.npy", pred)
    print(pipe, np.mean(list(ba.values())))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "sweep": cmd_sweep(sys.argv[2:])
    elif c == "select": cmd_select()
    elif c == "null": cmd_null(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif c == "full": cmd_full(sys.argv[2])
