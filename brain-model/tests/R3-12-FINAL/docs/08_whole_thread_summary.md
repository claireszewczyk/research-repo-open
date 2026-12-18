# The R3-12 earthquake thread, start to finish

All three runs asked whether frozen UBM features of P-5 s..P+3 s add magnitude information beyond hand-made seismological features, using station x day held-out CV. Each run was pre-registered and each was called by its own rule. Gains are MAE(without UBM) - MAE(with UBM), in magnitude units, with 95% cluster-bootstrap CIs.

| | R3-12 | Broadband retest | Final confirmation (this run) |
|---|---|---|---|
| Data, NC | 1993-2003, short-period EH/EL, Md (35,973 traces) | 2010, 2011, 2014, 2021, HH (51,026) | 2012, 2013, 2015, 2020, HH (42,814) |
| Data, SC | 2008 (+2004-07), test only | 2009, 2011, HH (60,116) | 2010, HH (59,880) |
| M >= 3 traces NC / SC | 1,252 / test only | 1,614 / 3,910 | 1,632 / 6,677 |
| Deciding test | All-M gain over HAND (NC) >= 0.05 | M >= 3 gain over HAND_BASE >= 0.05, both networks | SNR-matched M >= 3 gain over HAND_FULL >= 0.05, both networks |
| Deciding result | +0.038 [0.036, 0.040] | NC +0.044 [0.031, 0.055]; SC +0.094 [0.085, 0.105] | NC +0.016 [0.007, 0.024]; SC +0.042 [0.037, 0.048] |
| M >= 3 over HAND_BASE, unmatched | NC +0.072 [0.061, 0.083] | NC +0.044; SC +0.094 | NC +0.036; SC +0.113 |
| M >= 3 over HAND_BASE, SNR-matched | not computed for M >= 3 (all-M tertiles +0.032 to +0.043) | NC +0.016; SC +0.065 | NC +0.017; SC +0.076 |
| M >= 3 over HAND_FULL (ratio features), unmatched | no HAND_FULL | NC +0.032; SC +0.039 | NC +0.025; SC +0.064 |
| M >= 3 over HAND_FULL, SNR-matched | no HAND_FULL | not computed | NC +0.016; SC +0.042 |
| UBM vs PERM | PERM added nothing; UBM did | UBM better by 0.033 / 0.058 | UBM better by 0.028 / 0.056 |
| Shuffled null p | 0.005 | 0.005 / 0.005 | 0.005 / 0.005 |
| NC -> SC transfer, M >= 3 | +0.159 (instrument artefact); NC broadband -> SC -0.010 (all M, 1,609 traces) | +0.026 [0.019, 0.034] | -0.042 [-0.049, -0.033] |
| SC -> NC transfer, M >= 3 | not run | not run | +0.128 over HAND_BASE; +0.035 over HAND_FULL |
| NC ML-only, M >= 3 | n/a | -0.007 (815 traces) | +0.033 (804) |
| UBM-only -> log snr R^2 | 0.96 | 0.91 / 0.90 | 0.93 / 0.87 |
| **Verdict** | **NULL** | **NULL** | **CLOSED** |

## Reading the table

- The gain never vanished. Every run found UBM adding something real at M >= 3, above shuffled labels and above scrambled weights.
- It shrank each time it was asked a harder question. Matching on noise level and giving the standard method amplitude-ratio features took NC from about 0.04 to 0.016 and SC from about 0.1 to 0.04.
- SC has always been stronger than NC, and transfer between the two networks has been unstable. It went from +0.026 in the retest to -0.042 here.
- No run reached its pre-registered bar. The thread is closed.
