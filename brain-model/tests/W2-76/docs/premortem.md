# Premortem (written before any EEG was downloaded)

It's tomorrow and this failed. The five most likely reasons, ranked:

1. **The idea was never testable on reachable data (already true).** No public, reachable EEG has improvised vs composed playing within a performer. The primary dataset is a listening task with a between-group label, and the second dataset returns 403. *Kill test:* the dataset check in docs/01 has already run, and it fired. That's why the substitute is labelled SUBSTITUTE and the idea's verdict is BLOCKED whatever the substitute shows.
2. **Sex, not musical training, carries any separation.** Group and sex overlap at about 79% by count. *Kill test K1:* within-sex AUC, a sex-only model, and within-sex z-scoring.
3. **HAND ties or beats UBM again (as in every wave 1 run).** With about 40 people, a 384-dim embedding has little room over a well-chosen 40-ish-dim band-power set. *Test:* the primary UBM-vs-HAND bootstrap, with UBM+HAND vs HAND as the secondary.
4. **Recording heterogeneity or batch.** File sizes range over 100x, which suggests different acquisition settings or truncation that may line up with group. *Kill test K7:* nuisance-only model, plus the fixed screening rule applied before labels are joined.
5. **Too few people, so noise.** After exclusions n may fall to about 30, and person-level AUC CIs will be ±0.15 wide. A real but modest effect can't be shown. *Test:* 200-rep shuffled null and bootstrap CIs reported. If the CI includes 0.5, report NULL, not "trend".

Also possible: PERM matches UBM (the architecture alone reads spectra). This is reported next to UBM everywhere, and UBM > PERM is in the Holm family.
