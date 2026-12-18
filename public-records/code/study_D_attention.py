"""Study D analysis, as pre-registered in PREREG_D. Usage: python study_D_attention.py [discovery|replication]"""
import json, os, sys, glob
import numpy as np, pandas as pd, statsmodels.formula.api as smf, statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from scipy import stats
H = os.path.join(os.path.dirname(__file__), '..'); D = os.path.join(H, 'data')
PER = {'discovery': ('2015-07-06', '2019-12-30'), 'replication': ('2020-01-06', '2024-12-30')}
period = sys.argv[1] if len(sys.argv) > 1 else 'discovery'
lo, hi = map(pd.Timestamp, PER[period])
# pageviews -> weekly (week starting Monday)
pv = []
for f in glob.glob(os.path.join(D, 'raw', 'wiki', '*.json')):
    j = json.load(open(f)); s = os.path.basename(f)[:-5]
    t = pd.DataFrame(j['items'], columns=['d', 'v']); t['d'] = pd.to_datetime(t.d)
    t['week'] = t.d - pd.to_timedelta(t.d.dt.weekday, 'D'); t['supplement'] = s
    pv.append(t.groupby(['supplement', 'week'], as_index=False).v.sum())
pv = pd.concat(pv)
c = pd.read_parquet(os.path.join(D, 'derived', 'caers_supplement_reports.parquet'))
c['rec'] = pd.to_datetime(c.date_created, format='%Y%m%d', errors='coerce')
c['ons'] = pd.to_datetime(c.date_started, format='%Y%m%d', errors='coerce')
c['week'] = c.rec - pd.to_timedelta(c.rec.dt.weekday, 'D')
# Serious = any outcome other than "Other Outcome" (pre-registered definition; CAERS has no explicit "Non-serious" label).
# Bug fix logged in RESULTS: the first version also excluded "Other Serious..." outcomes and provider visits.
c['serious'] = c.outcomes.fillna('').map(lambda s: int(any(o.strip() not in ('', 'Other Outcome') for o in s.split('|'))))
c['old'] = ((c.rec - c.ons).dt.days >= 90).astype(float).where(c.ons.notna() & (c.ons <= c.rec))
# panel of every supplement-week with pageviews, full span so leads/lags exist
pv = pv.sort_values(['supplement', 'week'])
pv['A'] = np.log1p(pv.v)
g = pv.groupby('supplement').A
pv['L'] = (g.shift(1) + g.shift(2)) / 2; pv['L1'] = g.shift(1)
pv['F'] = (g.shift(-3) + g.shift(-4)) / 2
cnt = c.groupby(['supplement', 'week']).agg(n=('rec', 'size'), nser=('serious', 'sum')).reset_index()
p = pv.merge(cnt, on=['supplement', 'week'], how='left').fillna({'n': 0, 'nser': 0})
p = p[(p.week >= lo) & (p.week <= hi)].dropna(subset=['L', 'F'])
keep = p.groupby('supplement').n.sum(); keep = keep[keep >= 50].index
p = p[p.supplement.isin(keep)].copy()
p['sy'] = p.supplement + '_' + p.week.dt.year.astype(str); p['wk'] = p.week.dt.strftime('%Y%m%d')
def nb(df, y, x, drop_quiet=False):
    df = df[df.groupby('sy')[y].transform('sum') > 0]
    if drop_quiet:
        q = df.supplement + df.week.dt.to_period('Q').astype(str)
        df = df[df.groupby(q)[y].transform('sum') > 0]
    df = df[df.groupby('wk')[y].transform('sum') > 0]
    f = f'{y} ~ {x} + C(sy) + C(wk)'
    try:
        a = smf.negativebinomial(f'{y} ~ {x} + C(sy)', df).fit(disp=0, maxiter=200).params['alpha']
    except Exception: a = 1.0
    m = smf.glm(f, df, family=sm.families.NegativeBinomial(alpha=a)).fit(cov_type='HC1')
    b, se = m.params[x], m.bse[x]
    return dict(rr=float(np.exp(b)), lo=float(np.exp(b - 1.96 * se)), hi=float(np.exp(b + 1.96 * se)), b=float(b), se=float(se),
                p=float(m.pvalues[x]), n_units=int(len(df)), n_reports=int(df[y].sum()), alpha=float(a))
R = {'period': period, 'supplements': sorted(keep.tolist())}
R['D1'] = nb(p, 'n', 'L'); R['D3_placebo_future'] = nb(p, 'n', 'F'); R['D4_serious'] = nb(p, 'nser', 'L')
# D2 report level
r = c[(c.week >= lo) & (c.week <= hi) & c.supplement.isin(keep)].merge(p[['supplement', 'week', 'L']], on=['supplement', 'week'])
R['D2_missing_onset_share'] = float(r.old.isna().mean())
r = r.dropna(subset=['old']); r['sy'] = r.supplement + '_' + r.week.dt.year.astype(str); r['yq'] = r.week.dt.to_period('Q').astype(str)
r['cl'] = pd.factorize(r.supplement + r.week.astype(str))[0]
r = r[r.groupby('sy').old.transform(lambda s: 0 < s.mean() < 1)]
try:
    m = smf.glm('old ~ L + C(sy) + C(yq)', r, family=sm.families.Binomial()).fit(cov_type='cluster', cov_kwds={'groups': r.cl})
    b, se = m.params['L'], m.bse['L']
    R['D2_old_onset'] = dict(or_=float(np.exp(b)), lo=float(np.exp(b - 1.96 * se)), hi=float(np.exp(b + 1.96 * se)), b=float(b), se=float(se), p=float(m.pvalues['L']), n=int(len(r)), old_share=float(r.old.mean()))
except Exception as e: R['D2_old_onset'] = {'error': str(e)}
ps = [R['D1']['p'], R['D2_old_onset'].get('p', 1.0), R['D4_serious']['p']]
R['holm'] = dict(zip(['D1', 'D2', 'D4'], multipletests(ps, method='holm')[1].tolist()))
R['D1_onesided_p_positive'] = float(stats.norm.sf(R['D1']['b'] / R['D1']['se']))
# sensitivities
big = p.groupby('supplement').n.sum().nlargest(2).index
R['S1_drop_two_largest'] = nb(p[~p.supplement.isin(big)], 'n', 'L'); R['S1_dropped'] = big.tolist()
R['S2_single_lag'] = nb(p.dropna(subset=['L1']), 'n', 'L1')
R['S3_drop_quiet_quarters'] = nb(p, 'n', 'L', drop_quiet=True)
R['per_supplement_reports'] = p.groupby('supplement').n.sum().astype(int).to_dict()
os.makedirs(os.path.join(H, 'results', 'D'), exist_ok=True)
json.dump(R, open(os.path.join(H, 'results', 'D', f'{period}.json'), 'w'), indent=1)
print(json.dumps({k: v for k, v in R.items() if k not in ('per_supplement_reports',)}, indent=1))
