import json, os, pandas as pd
os.chdir(os.environ.get("R31ROOT", "DATA_DIR/r31"))
s=json.load(open('results/summary.json'))
L=s['loco']; P1=s['P1']; P2=s['P2']
la=pd.read_csv('results/loco_auc.csv').pivot(index='country',columns='arm',values='auc')[['ubm','hand','perm','routeA']].round(2)
sid=pd.read_csv('results/site_id_decoding.csv').pivot(index='country',columns='arm',values='above_chance_norm')[['ubm','hand','perm']].round(2)
sens=pd.read_csv('results/sensitivity.csv').pivot(index='analysis',columns='arm',values='pooled_auc')[['ubm','hand','perm','routeA']].round(3)
rp=pd.read_csv('results/restored_placement.csv'); rp=rp[rp.arm.isin(['ubm','hand'])].round(3)
ex=pd.read_csv('results/exploratory_restored_same_shard.csv'); ex=ex[ex.arm.isin(['ubm','hand'])].round(3)
k4=pd.read_csv('results/k4_drop_country.csv').round(3)
txt=f"""# 06 Results

All numbers come from `results/`. Site-level AUCs on 31 MARRS sites (16 H, 15 D) unless stated.

## P1. Leave-one-country-out (primary): FAIL
| Arm | Pooled LOCO AUC | Mean per-country AUC |
|---|---|---|
| UBM (route B) | **{L['ubm']['pooled_auc']:.3f}** | {L['ubm']['mean_country_auc']:.3f} |
| HAND (13 indices) | {L['hand']['pooled_auc']:.3f} | {L['hand']['mean_country_auc']:.3f} |
| PERM (scrambled UBM) | {L['perm']['pooled_auc']:.3f} | {L['perm']['mean_country_auc']:.3f} |
| Route A (x100 slow-down) | {L['routeA']['pooled_auc']:.3f} | {L['routeA']['mean_country_auc']:.3f} |

- UBM - HAND = {P1['delta_ubm_hand']:+.3f}, 95% bootstrap CI [{P1['delta_ci'][0]:+.3f}, {P1['delta_ci'][1]:+.3f}]. Needed >= +0.05 with the CI above 0. **(a) fails.**
- Site-label permutation null (200 reps, within country): UBM p = {P1['p_perm_ubm']:.3f} (null 95th pct {P1['null_ubm_95']:.3f}, 99th {P1['null_ubm_99']:.3f}); HAND p = {P1['p_perm_hand']:.3f}. Needed p < 0.01. **(b) fails.**
- UBM - PERM = {P1['delta_ubm_perm']:+.3f}, CI [{P1['delta_perm_ci'][0]:+.3f}, {P1['delta_perm_ci'][1]:+.3f}]. The pretrained weights add nothing over scrambled ones.

Per-country AUC (`results/loco_auc.csv`; Kenya and Maldives have only 2 H vs 2 D sites, so their AUCs move in steps of 0.25):

{la.to_markdown()}

Drop-one-country (K4 table):

{k4.to_markdown(index=False)}

## P2. Moreton Bay transfer: FAIL
Trained on all 31 MARRS H/D sites, scored on 19 Moreton files (11 healthy Myora, 8 degraded Goat Island):

| Arm | File-level AUC |
|---|---|
| UBM | **{P2['ubm']:.3f}** |
| HAND | {P2['hand']:.3f} |
| PERM | {P2['perm']:.3f} |
| Route A | {P2['routeA']:.3f} |

Needed UBM > 0.65 and > HAND. UBM is at chance. Route A's 0.65 is the best number here, but route A is the secondary, notch-damaged route and was at chance in LOCO (0.508), so I don't read anything into it.

## P3 (idea #2). Restored sites between H and D: FAIL (0 of 3), for an interesting reason
With each country's LOCO model (`results/restored_placement.csv`):

{rp.to_markdown(index=False)}

Restored sites don't land between healthy and degraded. They score **at or above the healthy mean** in all three countries, on both UBM and HAND. R sites came only from mid-campaign shards, so I re-checked against H/D clips from that same shard (exploratory, `results/exploratory_restored_same_shard.csv`). The pattern holds: R is above both H and D in all 3 countries for UBM and HAND.

{ex.to_markdown(index=False)}

The H-D axis puts restored reefs on the healthy side. That fits the MARRS team's own published finding that restored soundscapes recover. It is a statement about the axis, not about the UBM: HAND shows the same thing. Note n_R = 1 in Australia and Mexico.

## Boring twins
1. **Loudness / snapping shrimp.** Per-window robust scaling was applied; HAND includes band RMS and snap rate. UBM did not beat HAND, so nothing beyond loudness/indices needs explaining.
2. **Indices already do it.** HAND = UBM within noise (+0.01).
3. **Site fingerprint.** Site-ID decoding within country (train on one date block, test on the other; balanced accuracy over chance, normalised):

{sid.to_markdown()}

UBM decodes site ID much better than HAND (mean {s['site_id_mean']['ubm']:.2f} vs {s['site_id_mean']['hand']:.2f}, ratio {s['site_id_mean']['ubm']/s['site_id_mean']['hand']:.2f}x) but health no better. The pre-registered K3 threshold was 1.5x, so K3 does not formally fire, but the direction is the fingerprint story: UBM features are very site-specific and that doesn't turn into health information on new countries.
4. **Time of day / season.** Hours were matched (24 h kept in 4 countries, 14 in Indonesia). Date sensitivity (clip scores residualised on day-of-year within country):

{sens.to_markdown()}

Removing date-linked variance pulls every arm toward chance (UBM 0.650 -> 0.521). Part of what separation there is tracks the recording date block, not the reef.
5. **Boat noise.** Dropping clips above each site's 95th percentile of 50-200 Hz energy changes nothing (UBM 0.654, HAND 0.642).

## Kill tests
| Kill | Fired? | Detail |
|---|---|---|
| K1 HAND >= UBM | No (barely) | UBM 0.650 vs HAND 0.638; gap +0.01 with CI spanning +-0.2 |
| K2 Moreton < 0.6 | **Yes** | UBM 0.489 |
| K3 fingerprint | No (by threshold) | site-ID ratio 1.36x < 1.5x; health doesn't beat HAND |
| K4 one country carries it | Moot | no overall effect to carry |
| K5 route A vs B sign | No | both >= 0.5 (route A 0.508, essentially chance) |
"""
open('docs/06_results.md','w').write(txt)
