"""Figures for #85: REM-score time courses around LOC/ROC, and the test summary."""
import os, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RES = os.environ.get('RES', 'DATA_DIR/ubm85/results')
FIG = os.path.join(os.path.dirname(RES.rstrip('/')), 'figures')
os.makedirs(FIG, exist_ok=True)
COL = {'ubm': '#257de0', 'perm': '#f47230', 'hand': '#00b894'}
NAME = {'ubm': 'UBM', 'perm': 'PERM (scrambled)', 'hand': 'HAND'}
INK, INK2 = '#191919', '#666666'
plt.rcParams.update({'font.size': 10, 'axes.edgecolor': INK2, 'axes.labelcolor': INK2, 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})

TC = json.load(open(f'{RES}/timecourses_ds004541.json'))
R = json.load(open(f'{RES}/main_results.json'))
grid = np.arange(-600, 601, 4)

fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True, dpi=150)
for ax, ev, title in ((axes[0], 'loc', 'Going down: aligned to loss of responsiveness'),
                      (axes[1], 'roc', 'Coming up: aligned to return of responsiveness')):
    ax.axvspan(-180, 180, color='#efefef', zorder=0)
    ax.axvline(0, color=INK2, lw=1)
    for f in ('ubm', 'perm', 'hand'):
        curves = []
        for s, d in TC.items():
            c = np.array(d['center']); v = np.array(d[f]); v = (v - v.mean()) / (v.std() + 1e-9)
            curves.append(np.interp(grid, c - R['events'][s][ev], v, left=np.nan, right=np.nan))
        A_ = np.array(curves); nval = np.sum(~np.isnan(A_), 0)
        m = np.where(nval >= 4, np.nanmean(np.where(np.isnan(A_), 0, A_), 0) * len(A_) / np.maximum(nval, 1), np.nan)
        k = np.array([np.nanmean(m[max(0, i - 4):i + 4]) if not np.isnan(m[i]) else np.nan for i in range(len(m))])
        ax.plot(grid, k, color=COL[f], lw=2, label=NAME[f])
    ax.set_title(title, color=INK, fontsize=10, loc='left')
    ax.set_xlabel('seconds from event')
axes[0].set_ylabel('REM score (logit P(REM), z within subject)')
axes[0].legend(frameon=False, loc='upper left', fontsize=8)
fig.text(0.01, 0.01, f"ds004541, n={len(TC)} patients, 32-s moving mean; curves drawn only where >=4 patients have data. Shaded = pre-registered ±180 s windows D and U.", color=INK2, fontsize=8)
fig.tight_layout(rect=(0, 0.04, 0.97, 1))
fig.savefig(f'{FIG}/rem_score_down_vs_up.png'); plt.close(fig)

# test summary dot chart
tests = [('H1 D vs U', lambda f: R[f]['H1_AUC_DU']['mean']), ('H1b D vs baseline', lambda f: R[f]['H1b_AUC_DB']['mean']),
         ('K1 EOG-regressed', lambda f: R[f]['kill']['K1_eogreg_AUC_DU']['mean']),
         ('K1b posterior-only', lambda f: R[f]['kill']['K1b_posterior_AUC_DU']['mean']),
         ('K6a unconscious sides', lambda f: R[f]['kill']['K6a_unconscious_sides_AUC']['mean']),
         ('K6b EMG-excluded', lambda f: R[f]['kill']['K6b_emg_excluded_AUC_DU']['mean']),
         ('K7 separate scaling', lambda f: R[f]['kill']['K7_separate_scaling_AUC_DU']['mean']),
         ('H2 sedation vs awake (ds005620)', lambda f: R[f]['H2_AUC_SA']['mean']),
         ('K1c H2 after VEOG/HEOG', lambda f: R[f]['K1c_H2_after_VEOG_HEOG']['mean'])]
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
for i, (lab, fn) in enumerate(tests):
    for j, f in enumerate(('ubm', 'perm', 'hand')):
        ax.plot(fn(f), i + (j - 1) * 0.2, 'o', ms=7, color=COL[f], mec='white', mew=1.5, label=NAME[f] if i == 0 else None)
ax.axvline(0.5, color=INK2, lw=1); ax.axvline(0.6, color=INK2, lw=1, ls=':')
ax.set_yticks(range(len(tests))); ax.set_yticklabels([t[0] for t in tests]); ax.invert_yaxis()
ax.set_xlabel('mean per-subject AUC (0.5 = no difference; dotted = 0.60 bar)')
ax.legend(frameon=False, fontsize=8, loc='upper left', bbox_to_anchor=(1.0, 1.0))
nul = json.load(open(f'{RES}/shuffled_label_null.json'))
ax.set_title(f"UBM shuffled-label null for H1: 95th pct = {nul['ubm']['p95']:.2f}", color=INK, fontsize=10, loc='left')
fig.tight_layout(); fig.savefig(f'{FIG}/test_summary.png'); plt.close(fig)
print('figures written to', FIG)
