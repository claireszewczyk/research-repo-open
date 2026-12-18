"""All statistics for idea #85, exactly as pre-registered (docs/preregistration.md).

usage: python analysis85.py [--synth] [--nnull 200]
Reads $WORK/*.npz, writes results/*.json.
"""
import os, sys, glob, json, argparse
import numpy as np
from scipy.stats import mannwhitneyu, wilcoxon
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
from joblib import Parallel, delayed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib85 import atomic_json, SEED

ap = argparse.ArgumentParser()
ap.add_argument('--synth', action='store_true')
ap.add_argument('--nnull', type=int, default=200)
ap.add_argument('--njobs', type=int, default=3)
A = ap.parse_args()
WORK = os.environ.get('WORK', 'DATA_DIR/data/work')
RES = os.environ.get('RES', 'DATA_DIR/ubm85/results')
os.makedirs(RES, exist_ok=True)
FS = ['ubm', 'perm', 'hand']
CLASSES = ['N1', 'N2', 'N3', 'REM', 'W']
REM = CLASSES.index('REM')
SYN = A.synth


def subs(kind):
    fs = sorted(glob.glob(f'{WORK}/{kind}_*_meta.json'))
    out = [json.load(open(f))['sub'] for f in fs]
    return [s for s in out if ('synth' in s) == SYN]


def load_psg(variant):
    X = {f: [] for f in FS}; y, g = [], []
    for s in subs('psg'):
        z = np.load(f'{WORK}/psg_{s}_{variant}.npz')
        for f in FS: X[f].append(z[f])
        y += list(z['stage']); g += [s] * len(z['stage'])
    return {f: np.concatenate(X[f]) for f in FS}, np.array(y), np.array(g)


def probe():
    return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=3000, class_weight='balanced'))


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6); return np.log(p / (1 - p))


def auc(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if len(a) == 0 or len(b) == 0: return np.nan
    return mannwhitneyu(a, b).statistic / (len(a) * len(b))


def signflip(v, mu=0.5, nmc=100000, alt='greater'):
    v = np.asarray(v, float) - mu; v = v[~np.isnan(v)]; n = len(v)
    if n == 0: return np.nan
    obs = v.mean()
    if n <= 16:
        signs = ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1) * 2 - 1
    else:
        signs = np.random.default_rng(SEED).choice([-1, 1], size=(nmc, n))
    null = (signs * np.abs(v)).mean(1)
    return float(np.mean(null >= obs - 1e-12)) if alt == 'greater' else float(np.mean(np.abs(null) >= abs(obs) - 1e-12))


def wil(v, mu=0.5):
    v = np.asarray(v, float) - mu; v = v[~np.isnan(v)]
    try: return float(wilcoxon(v, alternative='greater').pvalue)
    except Exception: return np.nan


def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for r, i in enumerate(o):
        run = max(run, min(1, (m - r) * ps[i])); adj[i] = run
    return adj


def group(v, mu=0.5):
    v = np.asarray(v, float)
    return {'per_subject': [None if np.isnan(x) else float(x) for x in v], 'mean': float(np.nanmean(v)),
            'n': int(np.sum(~np.isnan(v))), 'n_above': int(np.sum(v > mu)), 'p_signflip': signflip(v, mu), 'p_wilcoxon': wil(v, mu)}


# ------------------------------------------------------------------ probes + S1
probes, S1 = {}, {}
for variant in ('base', 'post'):
    X, y, g = load_psg(variant)
    for f in FS:
        p = np.zeros(len(y)); pred = np.empty(len(y), dtype=object)
        for tr, te in GroupKFold(n_splits=min(5, len(set(g)))).split(X[f], y, g):
            m = probe().fit(X[f][tr], y[tr]); pp = m.predict_proba(X[f][te])
            p[te] = pp[:, list(m.classes_).index('REM')]; pred[te] = m.classes_[pp.argmax(1)]
        S1[f'{f}_{variant}'] = {'rem_vs_rest_auc_loso': float(roc_auc_score(y == 'REM', p)),
                                'balanced_acc_5class_loso': float(balanced_accuracy_score(y, pred.astype(str))),
                                'n_windows': int(len(y)), 'n_subjects': int(len(set(g)))}
        probes[(f, variant)] = probe().fit(X[f], y)
        assert list(probes[(f, variant)].classes_) == CLASSES
    if variant == 'base':
        PSG_BASE = (X, y, g)
atomic_json(f'{RES}/s1_probe_validity.json', S1)
print('S1', json.dumps(S1, indent=1))

# ------------------------------------------------------------------ primary
an_subs = [s for s in subs('an')]
EV = {s: json.load(open(f'{WORK}/an_{s}_meta.json')) for s in an_subs}


def load_an(s, variant):
    fn = f'{WORK}/an_{s}_{variant}.npz'
    return np.load(fn) if os.path.exists(fn) else None


def scores(model, X):
    P = model.predict_proba(X); return logit(P[:, REM]), np.array(CLASSES)[P.argmax(1)]


def segs(s):
    t = EV[s]['events']
    return {'B': (t['start'] - 180, t['start']), 'D': (t['loc'] - 180, t['loc'] + 180), 'U': (t['roc'] - 180, t['roc'] + 180),
            'M': (t['loc'] + 180, t['roc'] - 180), 'Dpost': (t['loc'], t['loc'] + 180), 'Upre': (t['roc'] - 180, t['roc']),
            'desc': (t['start'], t['loc'] + 180), 'asc': (t['roc'] - 600, t['roc'] + 180)}


def inseg(c, ab): return (c >= ab[0]) & (c < ab[1])


def h1_for(f, variant='base', model=None, mask_fn=None, a='D', b='U'):
    model = model or probes[(f, 'post' if variant == 'post' else 'base')]
    out = []
    for s in an_subs:
        z = load_an(s, variant)
        if z is None: out.append(np.nan); continue
        sc, _ = scores(model, z[f]); c = z['center']; S = segs(s)
        keep = np.ones(len(c), bool) if mask_fn is None else mask_fn(s, z)
        out.append(auc(sc[inseg(c, S[a]) & keep], sc[inseg(c, S[b]) & keep]))
    return np.array(out)


R = {'subjects': an_subs, 'events': {s: EV[s]['events'] for s in an_subs},
     'channels': {s: {k: EV[s].get(k) for k in ('chosen', 'degraded', 'ref', 'eog_proxy')} for s in an_subs}}
for f in FS:
    R[f] = {'H1_AUC_DU': group(h1_for(f)), 'H1b_AUC_DB': group(h1_for(f, a='D', b='B'))}
# per-subject time courses for figures
TC = {}
for s in an_subs:
    z = load_an(s, 'base'); TC[s] = {'center': z['center'].tolist()}
    for f in FS:
        sc, am = scores(probes[(f, 'base')], z[f]); TC[s][f] = sc.tolist(); TC[s][f + '_argmax'] = am.tolist()
atomic_json(f'{RES}/timecourses_ds004541.json', TC)

# ------------------------------------------------------------------ second dataset
sd_subs = subs('sd')


def h2_for(f, suffix='base'):
    out, out_k2b = [], []
    for s in sd_subs:
        fsx = sorted(glob.glob(f'{WORK}/sd_{s}_*_{suffix}.npz'))
        aw = [x for x in fsx if 'awake_acq-EC' in x]; se = [x for x in fsx if 'sed_acq-rest' in x]
        if not aw or not se: out.append(np.nan); out_k2b.append(np.nan); continue
        m = probes[(f, 'base')]
        a = scores(m, np.load(aw[0])[f])[0]
        sr = {x.split('run-')[1][0]: scores(m, np.load(x)[f])[0] for x in se}
        out.append(auc(np.concatenate(list(sr.values())), a))
        late = [sr[k] for k in sr if k in '23']
        out_k2b.append(auc(sr['1'], np.concatenate(late)) if '1' in sr and late else np.nan)
    return np.array(out), np.array(out_k2b)


for f in FS:
    h2, k2b = h2_for(f)
    R[f]['H2_AUC_SA'] = group(h2); R[f]['H2_AUC_SA']['subjects'] = sd_subs
    R[f]['K2b_run1_vs_runs23_AUC'] = group(k2b)
    R[f]['K1c_H2_after_VEOG_HEOG'] = group(h2_for(f, 'eogreg')[0])

# ------------------------------------------------------------------ kill tests
HAND_SEF = [12 + 16 * k for k in range(6)]
HAND_G = [5 + 16 * k for k in range(6)]


def emg_mask(s, z):
    zb = load_an(s, 'base'); g = zb['hand'][:, HAND_G].mean(1); c = zb['center']
    thr = np.percentile(g[inseg(c, segs(s)['B'])], 95) if inseg(c, segs(s)['B']).sum() > 5 else np.inf
    return g <= thr


def k2(f):
    out = []
    for s in an_subs:
        z = load_an(s, 'base'); c = z['center']; sc, _ = scores(probes[(f, 'base')], z[f])
        sef = np.median(z['hand'][:, HAND_SEF], 1)
        sef = np.convolve(np.pad(sef, 2, mode='edge'), np.ones(5) / 5, 'valid')
        S = segs(s); dm, um = inseg(c, S['desc']), inseg(c, S['asc'])
        both = dm | um
        if dm.sum() < 10 or um.sum() < 10: out.append(np.nan); continue
        edges = np.quantile(sef[both], np.linspace(0, 1, 11)); b = np.clip(np.searchsorted(edges, sef, 'right') - 1, 0, 9)
        sd = sc[both].std() + 1e-9; num = den = 0
        for k in range(10):
            dd, uu = dm & (b == k), um & (b == k)
            if dd.sum() >= 3 and uu.sum() >= 3:
                w = min(dd.sum(), uu.sum()); num += w * (sc[dd].mean() - sc[uu].mean()) / sd; den += w
        out.append(num / den if den else np.nan)
    return np.array(out)


for f in FS:
    K = {}
    K['K1_eogreg_AUC_DU'] = group(h1_for(f, 'eogreg'))
    K['K1b_posterior_AUC_DU'] = group(h1_for(f, 'post'))
    km = k2(f); K['K2_depth_matched_delta'] = group(km, mu=0.0)
    K['K6a_unconscious_sides_AUC'] = group(h1_for(f, a='Dpost', b='Upre'))
    K['K6b_emg_excluded_AUC_DU'] = group(h1_for(f, mask_fn=emg_mask))
    # K7: separately scaled crops
    v = []
    for s in an_subs:
        zd, zu = load_an(s, 'cropD'), load_an(s, 'cropU')
        if zd is None or zu is None: v.append(np.nan); continue
        S = segs(s); m = probes[(f, 'base')]
        sd_, su_ = scores(m, zd[f])[0], scores(m, zu[f])[0]
        v.append(auc(sd_[inseg(zd['center'], S['D'])], su_[inseg(zu['center'], S['U'])]))
    K['K7_separate_scaling_AUC_DU'] = group(np.array(v))
    # K4 domain sanity
    fw, fn = [], []
    for s in an_subs:
        c = np.array(TC[s]['center']); am = np.array(TC[s][f + '_argmax']); S = segs(s)
        b, mm = inseg(c, S['B']), inseg(c, S['M'])
        fw.append(np.mean(am[b] == 'W') if b.sum() else np.nan); fn.append(np.mean(np.isin(am[mm], ['N2', 'N3'])) if mm.sum() else np.nan)
    K['K4_baseline_frac_W'] = {'per_subject': fw, 'median': float(np.nanmedian(fw))}
    K['K4_maintenance_frac_N2N3'] = {'per_subject': fn, 'median': float(np.nanmedian(fn))}
    # K5 drop-one
    h = np.array(R[f]['H1_AUC_DU']['per_subject'], float)
    K['K5_drop_one_means'] = [float(np.nanmean(np.delete(h, i))) for i in range(len(h))]
    R[f]['kill'] = K
for other in ('hand', 'perm'):
    d = np.array(R['ubm']['H1_AUC_DU']['per_subject'], float) - np.array(R[other]['H1_AUC_DU']['per_subject'], float)
    R['ubm']['kill'][f'K3_ubm_minus_{other}'] = {'per_subject': d.tolist(), 'mean': float(np.nanmean(d)), 'p_signflip': signflip(d, 0.0)}

# ------------------------------------------------------------------ shuffled-label null
X, y, g = PSG_BASE
AN = {s: {k: np.array(v) for k, v in load_an(s, 'base').items()} for s in an_subs}
SEGS = {s: segs(s) for s in an_subs}


def null_rep(f, rep, X, y, g, AN, SEGS, an_subs):
    r = np.random.default_rng(1000 + rep); yy = y.copy()
    for s in np.unique(g):
        i = np.where(g == s)[0]; yy[i] = yy[r.permutation(i)]
    m = probe().fit(X[f], yy); out = []
    for s in an_subs:
        z = AN[s]; P = m.predict_proba(z[f]); sc = logit(P[:, list(m.classes_).index('REM')]); S = SEGS[s]
        out.append(auc(sc[inseg(z['center'], S['D'])], sc[inseg(z['center'], S['U'])]))
    return float(np.nanmean(out))


NULL = {}
for f in FS:
    vals = Parallel(n_jobs=A.njobs)(delayed(null_rep)(f, r, X, y, g, AN, SEGS, an_subs) for r in range(A.nnull))
    obs = R[f]['H1_AUC_DU']['mean']
    NULL[f] = {'reps': vals, 'p95': float(np.percentile(vals, 95)), 'p05': float(np.percentile(vals, 5)), 'mean': float(np.mean(vals)),
               'observed': obs, 'p_one_sided': float((1 + np.sum(np.array(vals) >= obs)) / (1 + len(vals))),
               'abs_dev_percentile': float(np.mean(np.abs(np.array(vals) - 0.5) < abs(obs - 0.5)))}
    print('null', f, NULL[f]['p95'], obs)
atomic_json(f'{RES}/shuffled_label_null.json', NULL)

# ------------------------------------------------------------------ Holm + verdict (UBM)
u = R['ubm']; k = u['kill']
praw = [u['H1_AUC_DU']['p_signflip'], u['H1b_AUC_DB']['p_signflip'], u['H2_AUC_SA']['p_signflip']]
padj = holm(praw)
u['holm'] = {'tests': ['H1', 'H1b', 'H2'], 'p_raw': praw, 'p_holm': padj.tolist()}
P = {}
P['S1'] = S1['ubm_base']['rem_vs_rest_auc_loso'] >= 0.80
P['enough_subjects'] = u['H1_AUC_DU']['n'] >= 5
P['H1'] = bool(u['H1_AUC_DU']['mean'] >= 0.60 and padj[0] < 0.05 and u['H1_AUC_DU']['mean'] > NULL['ubm']['p95'])
P['H1b'] = bool(u['H1b_AUC_DB']['mean'] >= 0.60 and padj[1] < 0.05)
P['H2'] = bool(u['H2_AUC_SA']['mean'] >= 0.55 and padj[2] < 0.05)
P['K1'] = bool(k['K1_eogreg_AUC_DU']['mean'] >= 0.60 and k['K1_eogreg_AUC_DU']['p_signflip'] < 0.05)
P['K1b'] = bool(k['K1b_posterior_AUC_DU']['mean'] >= 0.60 and k['K1b_posterior_AUC_DU']['p_signflip'] < 0.05)
h2e, k1ce = u['H2_AUC_SA']['mean'] - 0.5, u['K1c_H2_after_VEOG_HEOG']['mean'] - 0.5
P['K1c'] = bool(h2e > 0 and k1ce >= 0.5 * h2e and u['K1c_H2_after_VEOG_HEOG']['p_signflip'] < 0.05)
P['K2'] = bool(k['K2_depth_matched_delta']['mean'] > 0 and k['K2_depth_matched_delta']['p_signflip'] < 0.05)
P['K3'] = bool(all(k[f'K3_ubm_minus_{o}']['mean'] >= 0.05 and k[f'K3_ubm_minus_{o}']['p_signflip'] < 0.05 for o in ('hand', 'perm')))
P['K4'] = bool(k['K4_baseline_frac_W']['median'] >= 0.5 and k['K4_maintenance_frac_N2N3']['median'] >= 0.5)
P['K5'] = bool(min(k['K5_drop_one_means']) > 0.5 and u['H1_AUC_DU']['n_above'] >= 5)
P['K6'] = bool(all(k[x]['mean'] >= 0.60 and k[x]['p_signflip'] < 0.05 for x in ('K6a_unconscious_sides_AUC', 'K6b_emg_excluded_AUC_DU')))
P['K7'] = bool(k['K7_separate_scaling_AUC_DU']['mean'] >= 0.60)
if not (P['S1'] and P['enough_subjects']): verdict = 'BLOCKED'
elif not P['H1']: verdict = 'NULL'
elif all(P[x] for x in ('H1b', 'H2', 'K1', 'K1b', 'K2', 'K3', 'K4', 'K5', 'K6', 'K7')): verdict = 'STRONG'
else: verdict = 'WEAK'
R['passes'] = P; R['verdict_by_preregistered_rule'] = verdict; R['synthetic'] = SYN
atomic_json(f'{RES}/main_results.json', R)
print('VERDICT', verdict, json.dumps(P))
