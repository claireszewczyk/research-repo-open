"""Study E analysis, as pre-registered in PREREG_E. Usage: python study_E_smoke.py [discovery|replication]"""
import json, os, sys
import numpy as np, pandas as pd, statsmodels.formula.api as smf, statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from scipy import stats
H = os.path.join(os.path.dirname(__file__), '..'); D = os.path.join(H, 'data', 'derived')
PER = {'discovery': ('2006-01-01', '2014-12-31'), 'replication': ('2015-01-01', '2024-12-31')}
period = sys.argv[1] if len(sys.argv) > 1 else 'discovery'
lo, hi = map(pd.Timestamp, PER[period])
ap = pd.read_csv(os.path.join(D, 'studyE_airports.csv'))
sm_ = pd.read_parquet(os.path.join(D, 'hms_airport_day.parquet')); sm_['date'] = pd.to_datetime(sm_.date)
sm_ = sm_.sort_values(['airport', 'date'])
fut = sm_[['airport', 'date', 'smoke']].copy(); fut['date'] = fut.date - pd.Timedelta(days=14)
sm_ = sm_.merge(fut.rename(columns={'smoke': 'smoke_f14'}), on=['airport', 'date'], how='left')
f = pd.read_parquet(os.path.join(D, 'faa_strikes_deid.parquet'))
f['date'] = pd.to_datetime(f.INCIDENT_DATE, format='%m/%d/%y %H:%M:%S', errors='coerce').dt.normalize()
f = f[f.AIRPORT_ID.isin(ap.ICAO)]
nonbird = 'bat|deer|coyote|fox|turtle|alligator|rabbit|hare|squirrel|skunk|dog|cat|armadillo|opossum|raccoon|woodchuck|marmot|elk|moose|pronghorn|snake|lizard|frog|iguana|tortoise|mammal|reptile|prairie|muskrat|beaver|otter|cattle|horse|bear|mink|weasel|porcupine|gopher|vole|mouse|rat'
f = f[~f.SPECIES.fillna('').str.lower().str.contains(nonbird)]
f['dmg'] = (~f.DAMAGE_LEVEL.fillna('N').isin(['N', ''])).astype(int)
cnt = f.groupby(['AIRPORT_ID', 'date']).agg(n=('date', 'size'), ndmg=('dmg', 'sum')).reset_index().rename(columns={'AIRPORT_ID': 'airport'})
p = sm_.merge(cnt, on=['airport', 'date'], how='left').fillna({'n': 0, 'ndmg': 0})
p = p[(p.date >= lo) & (p.date <= hi)].dropna(subset=['smoke']).copy()
p = p.merge(ap.rename(columns={'ICAO': 'airport'}), on='airport')
p['aym'] = p.airport + p.date.dt.strftime('%Y%m'); p['dow'] = p.date.dt.dayofweek
R = {'period': period, 'airport_days': int(len(p)), 'smoke_share': float(p.smoke.mean()), 'heavy_share': float(p.heavy.mean()),
     'strikes': int(p.n.sum()), 'missing_hms_days_dropped': int(sm_[(sm_.date >= lo) & (sm_.date <= hi)].smoke.isna().sum())}
def cpois(df, y, xcols, group, cluster=None):
    """Poisson with group fixed effects, fitted by the conditional (multinomial) likelihood.
    Point estimates equal the dummy-variable Poisson GLM. SEs: HC (obs-level score) or clustered."""
    g = pd.factorize(df[group])[0]; Y = df[y].to_numpy(float); X = df[xcols].to_numpy(float)
    ng = np.bincount(g, Y); b = np.zeros(X.shape[1])
    for _ in range(50):
        eta = X @ b; eta -= np.bincount(g, eta)[g] / np.bincount(g)[g]; w = np.exp(eta)
        sw = np.bincount(g, w)[g]; pr = w / sw
        xbar = np.column_stack([np.bincount(g, pr * X[:, j])[g] for j in range(X.shape[1])])
        Xd = X - xbar; mu = ng[g] * pr
        U = Xd * (Y - mu)[:, None]; grad = U.sum(0)
        Hs = -(Xd * (mu[:, None])).T @ Xd
        step = np.linalg.solve(Hs, grad); b -= step
        if np.max(np.abs(step)) < 1e-10: break
    Hinv = np.linalg.inv(-Hs)
    if cluster is None:
        n, k = X.shape; meat = U.T @ U * n / (n - k)
    else:
        c = pd.factorize(df[cluster])[0]; Uc = np.column_stack([np.bincount(c, U[:, j]) for j in range(X.shape[1])])
        G = Uc.shape[0]; meat = Uc.T @ Uc * G / (G - 1)
    V = Hinv @ meat @ Hinv
    return b, np.sqrt(np.diag(V))
def fit(df, y, x, cluster=None):
    df = df.dropna(subset=[x]); df = df[df.groupby('aym')[y].transform('sum') > 0].copy()
    for d in range(1, 7): df[f'dow{d}'] = (df.dow == d).astype(float)
    bs, ses = cpois(df, y, [x] + [f'dow{d}' for d in range(1, 7)], 'aym', cluster)
    b, se = bs[0], ses[0]; z = b / se
    return dict(rr=float(np.exp(b)), lo=float(np.exp(b - 1.96 * se)), hi=float(np.exp(b + 1.96 * se)), b=float(b), se=float(se),
                p=float(2 * stats.norm.sf(abs(z))), n=int(len(df)), exposed_days=int(df[x].sum()), events=int(df[y].sum()))
R['E1'] = fit(p, 'n', 'smoke')
dens = p[p.date.dt.year >= 2010] if period == 'discovery' else p   # density field is 'NA' before ~2010
R['E2_heavy'] = fit(dens, 'n', 'heavy'); R['E2_years'] = f'{dens.date.dt.year.min()}-{dens.date.dt.year.max()}'
R['E3_damage'] = fit(p, 'ndmg', 'smoke')
R['E4_placebo_f14'] = fit(p, 'n', 'smoke_f14')
R['holm'] = dict(zip(['E1', 'E2', 'E3'], multipletests([R['E1']['p'], R['E2_heavy']['p'], R['E3_damage']['p']], method='holm')[1].tolist()))
R['E1_onesided_p_up'] = float(stats.norm.sf(R['E1']['b'] / R['E1']['se'])); R['E1_onesided_p_down'] = float(stats.norm.cdf(R['E1']['b'] / R['E1']['se']))
R['S1_west'] = fit(p[p.lon < -100], 'n', 'smoke'); R['S1_east'] = fit(p[p.lon >= -100], 'n', 'smoke')
R['S2_migration_months'] = fit(p[p.date.dt.month.isin([3, 4, 5, 8, 9, 10, 11])], 'n', 'smoke')
R['S3_cluster_airport'] = fit(p, 'n', 'smoke', cluster='airport')  # deviation: replaces NB, see RESULTS
R['raw_rate_ratio'] = float(p[p.smoke == 1].n.mean() / p[p.smoke == 0].n.mean())
os.makedirs(os.path.join(H, 'results', 'E'), exist_ok=True)
json.dump(R, open(os.path.join(H, 'results', 'E', f'{period}.json'), 'w'), indent=1)
print(json.dumps(R, indent=1))
