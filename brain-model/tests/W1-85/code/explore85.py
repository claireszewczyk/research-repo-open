"""Exploratory (NOT pre-registered) follow-ups, run after main results were seen."""
import json, numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
RES = os.environ.get('RES', 'DATA_DIR/ubm85/results')
TC = json.load(open(f'{RES}/timecourses_ds004541.json')); R = json.load(open(f'{RES}/main_results.json'))
from scipy.stats import mannwhitneyu
def auc(a, b): return mannwhitneyu(a, b).statistic / (len(a) * len(b))
out = {'note': 'exploratory, not pre-registered; computed after main results were seen'}
for f in ('ubm', 'perm', 'hand'):
    dist, ub = {}, []
    for s, d in TC.items():
        t = R['events'][s]; c = np.array(d['center']); am = np.array(d[f + '_argmax']); sc = np.array(d[f])
        seg = lambda a, b: (c >= a) & (c < b)
        M = seg(t['loc'] + 180, t['roc'] - 180); B = seg(t['start'] - 180, t['start']); U = seg(t['roc'] - 180, t['roc'] + 180)
        dist[s] = {k: float(np.mean(am[M] == k)) for k in ['W', 'N1', 'N2', 'N3', 'REM']}
        ub.append(auc(sc[U], sc[B]))
    out[f] = {'maintenance_argmax_distribution': dist,
              'maintenance_argmax_mean': {k: float(np.mean([dist[s][k] for s in dist])) for k in ['W', 'N1', 'N2', 'N3', 'REM']},
              'AUC_U_vs_baseline_per_subject': ub, 'AUC_U_vs_baseline_mean': float(np.mean(ub))}
json.dump(out, open(f'{RES}/exploratory_followups.json', 'w'), indent=2)
for f in ('ubm', 'perm', 'hand'):
    print(f, {k: round(v, 2) for k, v in out[f]['maintenance_argmax_mean'].items()}, 'U vs B', round(out[f]['AUC_U_vs_baseline_mean'], 3), [round(x, 2) for x in out[f]['AUC_U_vs_baseline_per_subject']])
