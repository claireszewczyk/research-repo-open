# Skeptic's demands, boring twins and premortem

## The skeptic's demands

1. **Hold people out.** There is one recording per person, and no target is a person.
2. **Hold datasets out for any "detects setups" claim.** Seeing a dataset in training and recognising it again proves only memorisation (K4).
3. **Remove the trivial giveaways first:** sampling rate, channel count, reference, gain, line noise and band limits (FULL harmonisation). Then show what survives, step by step (ladder).
4. **Use a strong, fair baseline.** The expert QC set is tuned with GBM, and the best HAND variant is chosen after the fact (favouring HAND).
5. **Run PERM under identical preprocessing.** If a random network does as well, it is a filter-response artefact.
6. **Run a shuffled-label null at the dataset level,** because datasets, not recordings, are the independent units for T2-T4.
7. **Keep task and rest from standing in for manufacturer.** Every manufacturer has one task dataset, and the result is re-scored on rest only.
8. **Report the per-dataset confusion,** because with only 10 datasets one odd dataset can carry the whole score.

## Boring twins: the dullest explanations that would give the same result

| result | boring twin | how it is ruled out or measured |
|---|---|---|
| UBM recognises manufacturer | residual spectral shape above 35 Hz (anti-alias, noise floor) | HAND-QC includes 45-95 Hz floor and slope; ladder |
| UBM recognises manufacturer | the reference scheme's correlation fingerprint, which CAR doesn't fully undo | HAND-QC correlation features; noCAR vs FULL |
| UBM recognises mains frequency | a notch dip or residual line peak | identical 50+60 notches for everyone; HAND has the line residuals |
| UBM recognises dataset (T1) | task, eye state, population age | T1 is not the claim; T2 holds datasets out; task/rest diagnostics |
| anything | the encoder's filter response (random features) | PERM |
| anything | one weird dataset (ds007609 is preprocessed, ds005815 is short) | per-dataset confusion; leave-one-out |

## Premortem: "it is three months later and this result fell apart. Why?"

1. **Ten datasets are too few.** Leave-one-dataset-out on 10 units has huge variance, and a 0.1 BA difference can be a single dataset flipping. *Mitigation:* the cluster bootstrap and dataset-level null make the uncertainty visible, and the verdict needs Holm p < 0.05.
2. **Manufacturer is confounded with lab practice,** such as cap brand, electrode gel or the lab's own filters. *Mitigation:* none fully. Any T2 win would be stated as "setup family", not "amplifier circuit".
3. **ds007609 was already preprocessed** (CleanLine, 50 Hz low-pass, average reference), so "EGI" could be learned as "preprocessed". *Mitigation:* the per-dataset confusion shows it; a leave-ds007609-out sensitivity check is listed as a deviation if needed.
4. **HAND-QC's line-noise features are useless after the notch,** so the baseline is weaker than it would be in real QC. *Mitigation:* the ladder shows HAND at L0/L1 too.
5. **The processor's robust scaling undoes the z-score step,** so the "Z" step is a no-op for UBM. *Mitigation:* reported as such, not hidden.
6. **The EGI channel mapping is approximate,** so EGI is identifiable by slightly different spatial sampling. That is real, and it is a montage property; it is logged.
7. **The shuffled-label null is coarse.** Only about 25k distinct label permutations exist at the dataset level, and 200 draws are used. This is fine for p ≥ 0.005.

## Kill tests (pre-registered, from preregistration.md)

- **K1:** PERM-base within 0.02 of UBM-base, or the UBM−PERM CI includes 0.
- **K2:** the advantage vanishes on the rest-only predictions.
- **K3:** the advantage exists only without harmonisation.
- **K4:** the advantage exists only with the dataset seen (reported as a memorisation gap; kills any "setup detector" framing).
