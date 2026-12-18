# Matched second datasets (same task, different lab or device)

All are on `s3.amazonaws.com/openneuro.org` unless marked HF. **SC** = spot-checked in this check (see results/spot_summary.csv). The "independent?" column means a different lab or site, not just a different paper. Pairs from the same lab are marked, because past runs were weakened by "second sets" from the same group (worm Skora/Nichols, ds003838/ds006848, BCIT ds004118/ds004120, Delorme ds001787/ds003969).

The pairs are ranked by how ready they are. ★ = both sides open, labels parse in a spot check, and the lab differs.

## Sleep staging (human)
| primary | second | independent? | notes |
|---|---|---|---|
| ★ ds005555 BOAS (Bitbrain, 128 nights/100 people, PSG + headband) SC | ds007181 (China, 66, PSG `stage` W/N1/N2/N3/REM) SC | yes | Both label sets parse, and W vs N2 in one night separates at 0.98-1.0 on band power. Rename "PSG_" channels before giving them positions. ds007181 is a clinical cohort (neuralgia vs controls), so use stages only and make no group claims. |
| ds005555 | ds005207 Surrey cEEGrid PSG (20 nights) SC | yes | Labels are in `trial_type`, not `stage_hum`. Channel names are bipolar ("F4:M1"), so no positions. |
| ds005555 acq-psg vs acq-headband | (same people, other device) | device pair, same people | A clean device-transfer test. The headband labels are AI-scored (`stage_ai`), so use the PSG `stage_hum` labels for both devices. |
| ds005185 / ds005178 / ds004348 ear-EEG (Mikkelsen) | ds005207 | **no** (same lab) | Use at most one of these. |
| ★ HF dronefreak/HMC-Sleep-Staging SC (151 nights, NL) | ds005555 / ds007181 | yes | Approved mirror. Use the data/ shards, not the balanced samples file. |
| HF dronefreak/Sleep-Accel SC (wrist accel + HR, 31) | — | yes (different device entirely) | R&K N4 present; irregular sampling. |
| HF braindecode/isruc-sleep SC (**no licence: do not use until clarified**) | any of the above | yes | Windowed release (30-s windows, 6 ch, 200 Hz). Needs concatenation before the processor. Licence "unknown". |

## Sleep staging (animal)
| primary | second | independent? | notes |
|---|---|---|---|
| ★ ds006366 MSSV (92 mice, 5 labs) SC | ds006269 Syngap rats | yes (species too) | The MSSV stage key is undocumented: 1 vs 2 separate at 0.89, consistent with W/NREM. Leave-one-lab-out is possible within MSSV. |

## Eyes closed vs eyes open (rest)
| primary | second | independent? | notes |
|---|---|---|---|
| ★ ds003478 (US, 122, 1-min instructed blocks) SC | ds005305 (France, 165, RS_EC/RS_EO blocks) SC | yes | Both block designs live **within** one file, which is the best design against recording-identity leakage. ds005305 uses BioSemi A1..D32 names (not 10-20). |
| ds007823 (Cuba, 173) SC | ds007558 (67, Spanish labels "Ojos cerrados/abiertos") SC | yes | **ds007823 = ds008082 = ds009198 (duplicates). Use one only.** ds007823 contains EDF `discontinuity` markers. |
| ds004148 (China, 60, EC and EO as separate files) SC | any above | yes | EC/EO are separate recordings, so file identity can carry the label (within-file balanced accuracy was 1.0). Use it only with a within-file control. |
| ds006036 (photic + EO/EC, Greece) SC | | yes | Clinical-protocol EEG companion to the dementia set ds004504. File integrity only; no diagnosis use. |
| ds005385 (608, Germany, rest before/after task) | | yes | Largest; not spot-checked. |

## Motor imagery / execution
| primary | second | independent? | notes |
|---|---|---|---|
| ★ ds007221 (84, China; Graz L/R/feet/rest; ward vs lab) SC | ds004362 EEG Motor Movement/Imagery (Schalk/BCI2000, 109) | yes | **ds004362 is PhysioNet's EEGMMI, hosted on OpenNeuro S3**, so it can be used without physionet.org. Not spot-checked. In the one ds007221 run checked there were only 10 trials per class, so pool runs. |
| ds005342 (32, Colombia, sit/stand MI) SC | ds007221 | yes | Different MI paradigm (lower limb). Numeric codes. |
| ds008446 (20, finger MI, g.tec) | ds008465 (30, writing MI/ME) | yes | Finger-level classes. Small per-class counts. |
| HF braindecode/bcic2a (BCI IV-2a, 9 people) SC | ds007221 / ds004362 | yes | Approved mirror, windowed. The original is **CC BY-ND**, so research use is OK but don't redistribute derived data. |
| HF dronefreak/EEG-Motor-Movement-Imagery SC | — | **no: identical to ds004362** | Pick one copy only. |

## ERP CORE family (PURSUE, 3 US sites, about 280-290 people each)
| primary | second | independent? | notes |
|---|---|---|---|
| ★ ds007056 P300 visual oddball SC | ds003190 (P300 speller, Mexico, 19) | yes | PURSUE has 3 sites inside it, so a site-wise holdout is free. Codes are numeric (target when the two digits match), so decode them from the ERP CORE paper. Band power cannot see P300; use time-domain features. |
| ★ ds007069 MMN SC | ds005429 (15) / ds008198 (22, walking) / ds004837 (MEG, 60) | yes | 70 = deviant, 80 = standard. |
| ds007139 ERN flanker | ds004602 + ds004883 (Clayson, 182 + 172) | yes | Big, independent replication-style sets. Not spot-checked. |
| ds007052 N400 | ds004940 / ds004860 | yes | Small second sets. |
| ds007096 N170 faces | ds000117 (Wakeman MEG+EEG, 16) | yes | ds000117 MEG runs are 860-885 MB each, so plan the download. |
| ds003061 auditory P300 (Delorme, Rishikesh) SC | ds007069 / ds003490 (3-stim oddball, PD + controls) | yes | Use ds003490 controls only; no diagnosis claims. |

## SSVEP
| primary | second | independent? | notes |
|---|---|---|---|
| ds008081 REAL-ErgoSSVEP (30, 10/12/15 Hz) SC | ds004745 (6, 2/4/8 Hz) SC | yes | Thin: ds004745 is tiny and its channels are named "1".."8" (no positions). The frequency sets don't overlap. Band power over 5 broad bands cannot tell 10 from 12 Hz; use narrowband power at the stimulus frequency. |
| | HF Twu31/ssvep-jfpm-12target SC | n = 1 (the author) | Single person. Use for debugging only. |

## Seizure / iEEG
| primary | second | independent? | notes |
|---|---|---|---|
| ★ ds004100 HUP (58) SC | ds003029 (37; **drop the UMF centre, which is truncated**) SC | partly (multi-centre; HUP appears in both) | Apply channels.tsv types (EDFs read as "eeg"). In ds004100 the ictal and interictal recordings are separate files, so use pre-ictal windows from the same run as the control. |
| ds003876 interictal asleep/awake (39, multicentre) SC | ds003498 (20, HFO during slow-wave sleep) | yes | Sleep vs wake is a **file** label, so watch for recording identity. |
| ★ HF dronefreak/Siena-Scalp-EEG (14 patients, 10-20 scalp) SC | ds005873 SeizeIT2 (125, wearable behind-ear 2-ch) SC | yes (also a device change) | Siena is now usable (approved). Its samples file holds 10-s windows, so use the data shards. Most SeizeIT2 runs contain no seizure, so pick runs from the events. |
| ds007445 thalamocortical ictal (19) | ds004100 | yes | Not spot-checked. |

## TMS-EEG
| ds002094 (20, no sham) | ds008037 (123, shoulder control) / ds005779 (19) / ds004024 (13) | yes | No true sham anywhere. ds008037's "control" is shoulder TMS. |

## Meditation
| ds008836 (39, depth ratings) | ds001787 (24, but only 9 usable) SC / ds003969 (98, meditation vs thinking) | ds001787 and ds003969 are the **same lab** (Delorme) | ds006110 PsiConnect (65) is an independent candidate; not checked. |

## Anaesthesia / sedation
| ds005620 (21, separate awake/sedated files) | ds004541 (8, 7 usable) / ds003380 (12, sheep) | yes | All small. There is no continuous induction anywhere. Feasibility is low. |

## Infant vs adult
| ds005106 (infant) + ds003825 (adult), same lab | ds004635 / ds005343 (Gaffrey lab infants) / ds002181 (226) | across pairs yes | Paradigms differ within each pair (see 87 results). |

## Speech listening (MEG)
| ds007870 Appleseed (12; tone runs SC) | ds007523 LittlePrince MEG (58) / ds006468 MEG-SCANS (24) | yes | Appleseed audiobook files are about 2.1 GB each. ds003392 shows that some MEG fif files are raw MaxShield data. |

## Non-brain time series (reachable)
| HF AI4EPS/quakeflow_nc HH years | quakeflow_sc HH years | yes (networks) | Used by R3-12; instrument and SNR confounds are documented in known_bad. |
| HF bens-bots/marrs reef | HF mikulrai/coral-reef | yes | Both small or confounded (known_bad). |
| ds002785 AOMIC PPG + resp belt | ds003592 (site 1) / HF dronefreak/BIDMC-PPG-Respiration SC (53 ICU) | yes | Used by idea17. BIDMC adds hand-annotated breaths. |

## Mental arithmetic
| HF dronefreak/EEG-Mental-Arithmetic (eegmat, 36, ODC-By); **not** braindecode/arithmetic_zyma2019 (no licence), which was the copy spot-checked SC | ds004148 `mathematic` task (60) | yes | Both use file-level labels, so control for recording identity. |

**Licences (2026-12-16):** see known_bad.md §D and the `licence_*` columns in datasets.csv. Prefer the OpenNeuro original whenever a mirror duplicates one (ds004362, ds005574, ds004100).
