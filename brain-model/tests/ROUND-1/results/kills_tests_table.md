| Test | Question | UBM AUC | Difference | p (raw) | p (Holm) | Result |
|---|---|---|---|---|---|---|
| K1 | Timing: rain probe flags the window ending at the first gauge tip (no recorded rain yet) vs humid dry | 0.832 |  | < 0.001 | 0.006 | significant |
| K2 | Timing: window holding the first 10 min of recorded rain vs humid dry | 0.886 |  | < 0.001 | 0.006 | significant |
| K3 | Dew: rain probe flags likely dew mornings vs RH-matched humid nights | 0.443 |  | 0.910 | 1.000 | null |
| K4 | Pops: pop count separates rain from dry | 0.819 |  | < 0.001 | 0.006 | significant |
| K5 | Pops: UBM still beats scrambled weights + pop features | 0.940 | +0.035 | < 0.001 | 0.006 | significant |
| K6 | Pops: UBM beats scrambled weights in windows with no pops | 0.770 | +0.063 | 0.075 | 0.528 | null |
| K7 | Pops: human-EEG pop probe (synthetic pops), UBM beats scrambled, zero-shot on ivy | 0.805 | +0.013 | 0.251 | 1.000 | null |
| K8 | Maintenance (Dev. 7): UBM beats scrambled after dropping gap / scale-jump days | 0.918 | +0.123 | < 0.001 | 0.006 | significant |
| K9 | Maintenance (Dev. 7): UBM beats handcrafted after dropping those days | 0.918 | +0.004 | 0.330 | 1.000 | null |
| K10 | Second site (vineyard): ivy probe, unchanged, AUC > 0.5 | 0.490 |  | 0.713 | 1.000 | null |
| K11 | Second site: UBM beats scrambled | 0.490 | -0.027 | 0.906 | 1.000 | null |
| K12 | Second site: UBM beats handcrafted | 0.490 | -0.031 | 0.829 | 1.000 | null |

Pre-registered verdict rule: **WEAKER**
