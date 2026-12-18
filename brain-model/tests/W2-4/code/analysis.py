"""W2 #4 analysis. Subcommands:
  lopo ARM        leave-one-provider-out predictions for one arm (+C choice)  -> results/pred_ARM.npz
  null ARM N      shuffled-label null (N reps) for one arm                       -> results/null_ARM.npy
  summary         every metric, kill test and transfer test                      -> results/*.json/csv
Data dir via env ORCA_DATA (default DATA_DIR/data)."""
import sys, os, json, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import orca_common as oc
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold

DATA = os.environ.get('ORCA_DATA', 'DATA_DIR/data')
RES = os.environ.get('ORCA_RES', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results'))
CLASSES = np.array(['O', 'R', 'T'])
CGRID = [0.01, 0.1, 1, 10]
PAIRS = [('R', 'T'), ('O', 'T'), ('R', 'O')]


def load_dclde():
    s = pd.read_csv(f'{RES}/dclde_sample.csv')
    feats = {}
    files = sorted(glob.glob(f'{DATA}/feat/dclde_[0-9][0-9][0-9].npz'))
    uid = np.concatenate([np.load(f, allow_pickle=True)['uid'] for f in files])
    hand = np.concatenate([np.load(f, allow_pickle=True)['hand'] for f in files])
    euid = np.load(f'{DATA}/emb/dclde_uids.npy', allow_pickle=True)
    assert (euid == uid).all()
    s = s.set_index('uid').loc[uid].reset_index()
    feats['HAND'] = hand
    feats['TWIN'] = hand[:, oc.TWIN_COLS]
    for a, k in [('UBM', 'real'), ('PERM7', 'perm7'), ('PERM8', 'perm8'), ('PERM9', 'perm9'), ('UBMSCR', 'scr_real')]:
        p = f'{DATA}/emb/dclde_{k}.npy'
        if os.path.exists(p):
            feats[a] = np.load(p)
    if 'UBM' in feats:
        feats['UBM+HAND'] = np.hstack([feats['UBM'], hand])
    y = np.searchsorted(CLASSES, s.eco.values)
    return s, feats, y


def arm_matrix(feats, arm):
    base = arm.replace('_full', '')
    return feats[base], not arm.endswith('_full')


def fold_transform(X, tr, te, pca):
    sc = StandardScaler().fit(X[tr]); A, B = sc.transform(X[tr]), sc.transform(X[te])
    if pca:
        p = PCA(n_components=min(64, X.shape[1]), random_state=0).fit(A); A, B = p.transform(A), p.transform(B)
    return A, B


def fit_lr(A, y, C):
    return LogisticRegression(C=C, class_weight='balanced', max_iter=3000).fit(A, y)


def proba(m, B):
    P = np.zeros((len(B), 3)); P[:, m.classes_] = m.predict_proba(B); return P


def lopo(X, y, prov, pca=True, C=None, cache=None):
    """Outer leave-one-provider-out; inner GroupKFold(3) over providers for C if C is None."""
    P = np.zeros((len(y), 3)); chosen = []
    for k, pv in enumerate(np.unique(prov)):
        te = prov == pv; tr = ~te
        if cache is not None and k in cache:
            A, B = cache[k]
        else:
            A, B = fold_transform(X, tr, te, pca)
            if cache is not None:
                cache[k] = (A, B)
        c = C
        if c is None:
            ytr, gtr = y[tr], prov[tr]; scores = []
            for cc in CGRID:
                aucs = []
                for itr, ite in GroupKFold(3).split(A, ytr, gtr):
                    if len(np.unique(ytr[itr])) < 3 or len(np.unique(ytr[ite])) < 2:
                        continue
                    Pi = proba(fit_lr(A[itr], ytr[itr], cc), A[ite])
                    labs = np.unique(ytr[ite])
                    if len(labs) == 2:
                        aucs.append(roc_auc_score(ytr[ite] == labs[1], Pi[:, labs[1]] / (Pi[:, labs].sum(1) + 1e-12)))
                    else:
                        aucs.append(roc_auc_score(ytr[ite], Pi, multi_class='ovr', labels=[0, 1, 2]))
                scores.append(np.mean(aucs))
            c = CGRID[int(np.argmax(scores))]
        chosen.append(c)
        P[te] = proba(fit_lr(A, y[tr], c), B)
    return P, chosen


def cells_of(site, y, min_n=20):
    out = []
    for si in np.unique(site):
        m = site == si
        for a, b in PAIRS:
            ia, ib = np.searchsorted(CLASSES, a), np.searchsorted(CLASSES, b)
            if (y[m] == ia).sum() >= min_n and (y[m] == ib).sum() >= min_n:
                out.append((si, a, b))
    return out


def cell_aucs(P, y, site, cells, idx=None):
    res = []
    for si, a, b in cells:
        ia, ib = np.searchsorted(CLASSES, a), np.searchsorted(CLASSES, b)
        m = (site == si) & np.isin(y, [ia, ib])
        if idx is not None:
            m &= idx
        if (y[m] == ia).sum() < 2 or (y[m] == ib).sum() < 2:
            res.append(np.nan); continue
        sc = P[m, ia] / (P[m, ia] + P[m, ib] + 1e-12)
        res.append(roc_auc_score(y[m] == ia, sc))
    return np.array(res)


def boot_sites(vals_by_arm, cells, n=2000, seed=0):
    """vals_by_arm: dict arm -> array of per-cell AUCs. Returns per-resample means per arm."""
    rng = np.random.default_rng(seed)
    sites = np.array([c[0] for c in cells]); us = np.unique(sites)
    out = {a: [] for a in vals_by_arm}
    for _ in range(n):
        pick = rng.choice(us, len(us), replace=True)
        idx = np.concatenate([np.where(sites == s)[0] for s in pick])
        for a, v in vals_by_arm.items():
            out[a].append(np.nanmean(v[idx]))
    return {a: np.array(v) for a, v in out.items()}


def null_labels(y, site, group, rng):
    yn = y.copy()
    for si in np.unique(site):
        m = site == si
        gs = np.unique(group[m])
        maj = np.array([np.bincount(y[m & (group == g)], minlength=3).argmax() for g in gs])
        perm = rng.permutation(maj)
        for g, lab in zip(gs, perm):
            yn[m & (group == g)] = lab
    return yn


def cmd_lopo(arm):
    s, feats, y = load_dclde()
    X, pca = arm_matrix(feats, arm)
    P, chosen = lopo(X, y, s.prov.values, pca=pca)
    np.savez(f'{RES}/pred_{arm}.npz', P=P, C=np.array(chosen))
    cells = cells_of(s.site.values, y)
    v = cell_aucs(P, y, s.site.values, cells)
    print(arm, 'primary', round(float(np.nanmean(v)), 4), 'C', chosen, flush=True)


def cmd_null(arm, n):
    s, feats, y = load_dclde()
    X, pca = arm_matrix(feats, arm)
    C = float(pd.Series(np.load(f'{RES}/pred_{arm}.npz')['C']).mode()[0])
    rng = np.random.default_rng(1000)
    cache = {}; site = s.site.values; out = []
    for r in range(n):
        yn = null_labels(y, site, s.group.values, rng)
        P, _ = lopo(X, yn, s.prov.values, pca=pca, C=C, cache=cache)
        cells = cells_of(site, yn)
        out.append(np.nanmean(cell_aucs(P, yn, site, cells)))
        if r % 20 == 0:
            print(arm, 'null rep', r, flush=True)
    np.save(f'{RES}/null_{arm}.npy', np.array(out))


def auc_safe(yb, sc):
    return float(roc_auc_score(yb, sc)) if 0 < yb.sum() < len(yb) else np.nan


def cmd_summary():
    s, feats, y = load_dclde()
    site, prov, group = s.site.values, s.prov.values, s.group.values
    cells = cells_of(site, y)
    pd.DataFrame(cells, columns=['site', 'a', 'b']).to_csv(f'{RES}/primary_cells.csv', index=False)
    arms = [a for a in ['UBM', 'PERM7', 'PERM8', 'PERM9', 'HAND', 'HAND_full', 'UBM_full', 'UBM+HAND', 'TWIN', 'UBMSCR']
            if os.path.exists(f'{RES}/pred_{a}.npz')]
    preds = {a: np.load(f'{RES}/pred_{a}.npz')['P'] for a in arms}
    per = {a: cell_aucs(preds[a], y, site, cells) for a in arms}
    R = {'n_clips': int(len(y)), 'n_cells': len(cells), 'primary': {a: float(np.nanmean(v)) for a, v in per.items()},
         'chosen_C': {a: [float(c) for c in np.load(f'{RES}/pred_{a}.npz')['C']] for a in arms}}
    pd.DataFrame({a: per[a] for a in arms}, index=[f'{c[0]}|{c[1]}v{c[2]}' for c in cells]).to_csv(f'{RES}/primary_per_cell.csv')
    # pooled 3-class macro AUC (provider held out, site ignored)
    R['pooled_3class_auc'] = {a: float(roc_auc_score(y, preds[a], multi_class='ovr')) for a in arms}
    hb = 'HAND' if R['primary']['HAND'] >= R['primary'].get('HAND_full', -1) else 'HAND_full'
    R['HAND_best'] = hb
    B = boot_sites(per, cells)
    def diff(a, b):
        d = B[a] - B[b]; obs = R['primary'][a] - R['primary'][b]
        return {'diff': obs, 'ci': [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))], 'p_one_sided': float((d <= 0).mean())}
    R['ci'] = {a: [float(np.percentile(B[a], 2.5)), float(np.percentile(B[a], 97.5))] for a in arms}
    comps = {'UBM-PERM7': ('UBM', 'PERM7'), 'UBM-HANDbest': ('UBM', hb), 'UBM+HAND-HANDbest': ('UBM+HAND', hb),
             'UBM-PERM8': ('UBM', 'PERM8'), 'UBM-PERM9': ('UBM', 'PERM9'), 'UBM-TWIN': ('UBM', 'TWIN'),
             'HANDbest-TWIN': (hb, 'TWIN'), 'UBM-UBMSCR': ('UBM', 'UBMSCR'), 'PERM7-HANDbest': ('PERM7', hb)}
    R['diffs'] = {k: diff(*v) for k, v in comps.items() if v[0] in per and v[1] in per}
    # null
    R['null'] = {}
    for a in arms:
        p = f'{RES}/null_{a}.npy'
        if os.path.exists(p):
            nu = np.load(p); R['null'][a] = {'n': int(len(nu)), 'mean': float(nu.mean()), 'p95': float(np.percentile(nu, 95)),
                                             'p': float((1 + (nu >= R['primary'][a]).sum()) / (1 + len(nu)))}
    # K2 within-day
    k2 = []
    for g in np.unique(group):
        m = group == g
        for a, b in PAIRS:
            ia, ib = np.searchsorted(CLASSES, a), np.searchsorted(CLASSES, b)
            if (y[m] == ia).sum() >= 20 and (y[m] == ib).sum() >= 20:
                mm = m & np.isin(y, [ia, ib])
                row = {'day': g, 'pair': f'{a}v{b}', 'n_a': int((y[mm] == ia).sum()), 'n_b': int((y[mm] == ib).sum())}
                for arm in arms:
                    P = preds[arm]; row[arm] = auc_safe(y[mm] == ia, P[mm, ia] / (P[mm, ia] + P[mm, ib] + 1e-12))
                k2.append(row)
    pd.DataFrame(k2).to_csv(f'{RES}/k2_within_day.csv', index=False)
    R['K2_within_day_mean'] = {a: float(np.nanmean([r[a] for r in k2])) for a in arms} if k2 else {}
    # K4 duration-matched
    rng = np.random.default_rng(0); keep = np.zeros(len(y), bool)
    dur = s.dur.values; bins = np.floor(dur / 0.1).astype(int)
    for si, a, b in cells:
        ia, ib = np.searchsorted(CLASSES, a), np.searchsorted(CLASSES, b)
        for bn in range(2, 20):
            ma = np.where((site == si) & (y == ia) & (bins == bn))[0]; mb = np.where((site == si) & (y == ib) & (bins == bn))[0]
            k = min(len(ma), len(mb))
            if k:
                keep[rng.choice(ma, k, replace=False)] = True; keep[rng.choice(mb, k, replace=False)] = True
    R['K4_duration_matched'] = {a: float(np.nanmean(cell_aucs(preds[a], y, site, cells, idx=keep))) for a in arms}
    R['K4_n_kept'] = int(keep.sum())
    # duration alone within-site (descriptive)
    dv = []
    for si, a, b in cells:
        ia, ib = np.searchsorted(CLASSES, a), np.searchsorted(CLASSES, b)
        mm = (site == si) & np.isin(y, [ia, ib]); dv.append(auc_safe(y[mm] == ia, dur[mm]))
    R['duration_only_cell_auc_signed'] = float(np.nanmean(dv))
    R['duration_only_cell_auc_abs'] = float(np.nanmean([max(v, 1 - v) for v in dv]))
    # K3 site decoding within TKW
    t = y == np.searchsorted(CLASSES, 'T')
    ok = [si for si in np.unique(site[t]) if (t & (site == si)).sum() >= 30 and len(np.unique(group[t & (site == si)])) >= 3]
    m = t & np.isin(site, ok); ys = pd.factorize(site[m])[0]
    from sklearn.metrics import balanced_accuracy_score
    R['K3_site_decode'] = {'n_sites': len(ok), 'n_clips': int(m.sum()), 'chance': 1 / len(ok)}
    for a in ['UBM', 'PERM7', 'HAND', 'TWIN']:
        X = feats[a][m]; Pp = np.zeros((m.sum(), len(ok)))
        for tr, te in GroupKFold(5).split(X, ys, group[m]):
            A, Bt = fold_transform(X, tr, te, True)
            mdl = LogisticRegression(C=1, class_weight='balanced', max_iter=3000).fit(A, ys[tr])
            Pp[np.ix_(te, mdl.classes_)] = mdl.predict_proba(Bt)
        ba = balanced_accuracy_score(ys, Pp.argmax(1))
        R['K3_site_decode'][a] = {'bal_acc': float(ba), 'above_chance': float(ba - 1 / len(ok)),
                                  'macro_auc': float(roc_auc_score(ys, Pp, multi_class='ovr', labels=np.arange(len(ok))))}
    # K7 sample-rate residue within mixed-rate sites
    R['K7_sample_rate'] = {}
    for si in np.unique(site):
        m = site == si
        if len(np.unique(s.sample_rate[m])) < 2:
            continue
        ysr = pd.factorize(s.sample_rate.values[m])[0]
        if np.bincount(ysr).min() < 10:
            continue
        row = {'rates': {str(k): int(v) for k, v in s.sample_rate[m].value_counts().items()}}
        ng = len(np.unique(group[m]))
        for a in ['UBM', 'PERM7', 'HAND']:
            X = feats[a][m]; Pp = np.zeros((m.sum(), ysr.max() + 1)); ev = np.zeros(m.sum(), bool)
            spl = GroupKFold(min(5, ng)).split(X, ysr, group[m]) if ng >= 3 else StratifiedKFold(5, shuffle=True, random_state=0).split(X, ysr)
            for tr, te in spl:
                if len(np.unique(ysr[tr])) < 2:
                    continue
                A, Bt = fold_transform(X, tr, te, True)
                mdl = LogisticRegression(C=1, class_weight='balanced', max_iter=3000).fit(A, ysr[tr])
                Pp[np.ix_(te, mdl.classes_)] = mdl.predict_proba(Bt); ev[te] = True
            row['n_scored'] = int(ev.sum())
            if len(np.unique(ysr[ev])) < 2 or ysr.max() > 1:
                row[a] = None; row['note'] = 'not estimable: rate constant within day-groups / one rate per fold'
            else:
                row[a] = float(roc_auc_score(ysr[ev], Pp[ev, 1]))
        row['ecotype_mix'] = {CLASSES[k]: int(v) for k, v in zip(*np.unique(y[m], return_counts=True))}
        row['split'] = 'day-grouped' if ng >= 3 else 'stratified (fewer than 3 days)'
        R['K7_sample_rate'][si] = row
    # LOSO secondary (fixed modal C)
    R['LOSO_primary'] = {}
    for a in ['UBM', 'PERM7', 'HAND']:
        X, pca = arm_matrix(feats, a); C = float(pd.Series(R['chosen_C'][a]).mode()[0])
        P, _ = lopo(X, y, site, pca=pca, C=C)
        R['LOSO_primary'][a] = float(np.nanmean(cell_aucs(P, y, site, cells)))
    # Transfer
    R['transfer'] = transfer(s, feats, y, R)
    # Holm family
    fam = {'H1 UBM>PERM7': R['diffs']['UBM-PERM7']['p_one_sided'], 'H2 UBM>HANDbest': R['diffs']['UBM-HANDbest']['p_one_sided'],
           'H3 UBM+HAND>HANDbest': R['diffs']['UBM+HAND-HANDbest']['p_one_sided'],
           'H4 T1 UBM>PERM7': R['transfer']['T1_boot']['UBM-PERM7']['p_one_sided'],
           'H5 T1 UBM>HAND': R['transfer']['T1_boot']['UBM-HAND']['p_one_sided']}
    adj = oc.holm(list(fam.values()))
    R['holm'] = {k: {'p': float(p), 'p_holm': float(q)} for (k, p), q in zip(fam.items(), adj)}
    json.dump(R, open(f'{RES}/summary.json', 'w'), indent=1, default=float)
    print(json.dumps({k: R[k] for k in ['primary', 'null', 'diffs', 'holm']}, indent=1, default=float))


def load_dori():
    seg = pd.read_csv(f'{RES}/dori_segments.csv')
    files = sorted(glob.glob(f'{DATA}/feat/dori_[0-9][0-9][0-9].npz'))
    uid = np.concatenate([np.load(f, allow_pickle=True)['uid'] for f in files])
    hand = np.concatenate([np.load(f, allow_pickle=True)['hand'] for f in files])
    euid = np.load(f'{DATA}/emb/dori_uids.npy', allow_pickle=True); assert (euid == uid).all()
    F = {'HAND': hand, 'TWIN': hand[:, oc.TWIN_COLS]}
    for a, k in [('UBM', 'real'), ('PERM7', 'perm7')]:
        F[a] = np.load(f'{DATA}/emb/dori_{k}.npy')
    F['UBM+HAND'] = np.hstack([F['UBM'], hand])
    segid = np.array([u.split('_')[0] for u in uid])
    return seg.set_index('uid'), F, segid


def transfer(s, feats, y, R):
    seg, F, segid = load_dori()
    tr = s.prov.values != 'OrcaSound'
    res = {'n_train': int(tr.sum()), 'n_windows': int(len(segid)), 'segments': seg.cls.value_counts().to_dict()}
    from sklearn.covariance import LedoitWolf
    T1, T1b, T2 = {}, {}, {}
    ir, it = np.searchsorted(CLASSES, 'R'), np.searchsorted(CLASSES, 'T')
    for a in ['UBM', 'PERM7', 'HAND', 'UBM+HAND', 'TWIN']:
        X = feats[a]; Xd = F[a]
        rmask = tr & (y == ir)
        sc = StandardScaler().fit(X[rmask]); pca = PCA(n_components=min(32, X.shape[1]), random_state=0).fit(sc.transform(X[rmask]))
        Z = pca.transform(sc.transform(X[rmask])); lw = LedoitWolf().fit(Z)
        win_score = -lw.mahalanobis(pca.transform(sc.transform(Xd)))
        T1[a] = pd.Series(win_score).groupby(segid).max()
        # discriminative
        C = float(pd.Series(R['chosen_C'].get(a, [1.0])).mode()[0]) if a in R['chosen_C'] else 1.0
        sc2 = StandardScaler().fit(X[tr]); p2 = PCA(n_components=min(64, X.shape[1]), random_state=0).fit(sc2.transform(X[tr]))
        m = fit_lr(p2.transform(sc2.transform(X[tr])), y[tr], C); P = proba(m, p2.transform(sc2.transform(Xd)))
        T1b[a] = pd.Series(P[:, ir]).groupby(segid).max()
        T2[a] = pd.Series(P[:, ir] / (P[:, ir] + P[:, it] + 1e-12)).groupby(segid).mean()
    cls = seg.cls
    def aucs(S, pos, neg):
        out = {}
        for a, ser in S.items():
            c = cls.loc[ser.index]; m = c.isin([pos, neg]).values
            out[a] = auc_safe((c[m] == pos).values, ser.values[m])
        return out
    res['T1_resident_vs_background'] = aucs(T1, 'resident', 'background')
    res['T1_resident_vs_other_species'] = aucs(T1, 'resident', 'other_species')
    res['T1b_resident_vs_background'] = aucs(T1b, 'resident', 'background')
    res['T2_resident_vs_transient'] = aucs(T2, 'resident', 'transient')
    # per-hydrophone T1
    res['T1_by_hydrophone'] = {}
    for hp in seg.hp.unique():
        sub = seg.index[seg.hp == hp]
        res['T1_by_hydrophone'][hp] = {a: auc_safe((cls.loc[sub][cls.loc[sub].isin(['resident', 'background'])] == 'resident').values,
                                                   T1[a].loc[sub][cls.loc[sub].isin(['resident', 'background'])].values) for a in T1}
    # bootstrap over hydrophone-days
    idx = T1['UBM'].index; c = cls.loc[idx]; keep = c.isin(['resident', 'background']).values
    idx = idx[keep]; yb = (cls.loc[idx] == 'resident').values; hd = seg.loc[idx, 'hpday'].values; uh = np.unique(hd)
    rng = np.random.default_rng(0); D = {'UBM-PERM7': [], 'UBM-HAND': [], 'UBM+HAND-HAND': []}
    pos = {h: np.where(hd == h)[0] for h in uh}
    for _ in range(2000):
        ii = np.concatenate([pos[h] for h in rng.choice(uh, len(uh), replace=True)])
        if yb[ii].all() or not yb[ii].any():
            continue
        A = {a: roc_auc_score(yb[ii], T1[a].loc[idx].values[ii]) for a in ['UBM', 'PERM7', 'HAND', 'UBM+HAND']}
        D['UBM-PERM7'].append(A['UBM'] - A['PERM7']); D['UBM-HAND'].append(A['UBM'] - A['HAND']); D['UBM+HAND-HAND'].append(A['UBM+HAND'] - A['HAND'])
    obs = res['T1_resident_vs_background']
    res['T1_boot'] = {k: {'diff': float(obs[k.split('-')[0]] - obs[k.split('-')[1]]), 'ci': [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))],
                          'p_one_sided': float((np.array(v) <= 0).mean())} for k, v in D.items()}
    return res


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'lopo':
        cmd_lopo(sys.argv[2])
    elif c == 'null':
        cmd_null(sys.argv[2], int(sys.argv[3]))
    elif c == 'summary':
        cmd_summary()
