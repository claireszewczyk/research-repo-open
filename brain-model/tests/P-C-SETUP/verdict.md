# Verdict

NULL. On the pre-registered primary, telling the amplifier manufacturer (BioSemi, Brain Products, EGI, Neuroscan) of EEG from datasets the model has never seen, frozen UBM-base reached 0.267 balanced accuracy. The best handcrafted QC set reached 0.194 and the scrambled-weight network 0.174. None of them beat a shuffled-label null (UBM p = 0.28), and neither pre-registered comparison survived Holm correction (UBM vs HAND +0.073, p 0.21; UBM+HAND vs HAND +0.052, p 0.20).

Every arm recognises datasets it has already seen (0.72 to 0.86 with people held out), and UBM does that slightly better than QC features. That is dataset memorisation, a gap of about 0.54. Nothing here detects setups in new data. The harmonisation ladder shows UBM's dataset fingerprint lives mostly in reference and spatial structure: common-average referencing removes most of it. Mains frequency (T3) was no better than PERM.

The single lead is post-hoc. On reference scheme (T4), UBM beat HAND and its own shuffled null (p = 0.025) where PERM did not, but the signal looks like "BioSemi active-electrode CMS/DRL hardware" and rests on 3 BioSemi datasets.

**Another round?** Only one small, narrow one: a pre-registered "BioSemi/CMS-DRL vs not" test on 10+ datasets per side with a dataset-level null. Otherwise no.
