# Premortem: idea #87

It's tomorrow morning and #87 failed. The five most likely reasons, ranked, each with the kill test built for it.

1. **There was never any psychedelic EEG to test.** ds003059 is fMRI only, ds006072 is fMRI, and the one public DMT EEG set sits on zenodo.org, which is blocked here. (This one already came true at the S3 check, before any data were downloaded.) *Kill test:* the full S3 name scan for drug terms plus the Hugging Face search, logged in the pre-registration. *Mitigation:* run everything the drug test depends on, and ship the H4 code path dry-run on synthetic subjects so round 3 only has to point it at data.

2. **The infant axis is just "less alpha".** Infants have little posterior alpha and so do people on psychedelics. Any probe trained on infant-vs-adult would call a psychedelic brain infant-like for that reason alone. Round 1 died on a HAND tie. *Kill tests:* K1 (alpha-only model must lose by ≥0.05), K2 (alpha-matched windows keep AUC ≥0.75), K3 (synthetic 7-13 Hz band-stop moves adults <50% of the way), K4 (natural eyes-closed → eyes-open yardstick).

3. **The probe learned the rig, not the age.** In each pair, infant and adult come from different caps, amplifiers, sampling rates and paradigms (5 Hz vs 10 Hz RSVP in pair A). *Kill tests:* cross-pair transfer in both directions, and K5, a within-infant age gradient on one device scored by a probe that never saw it. *Weakness stated up front:* with only two pairs, a device detector would transfer by luck about half the time. K5 is the only fully device-free check, and it's weak (34 infants spanning 5-12 months).

4. **The infant "wake" data are partly sleep.** ds004577's long eyes-closed segments come from a lab known for infant quiet-sleep EEG. *Kill test:* use eyes-open only. Report eyes-closed scores separately: if eyes-closed infants score far more "infant" than eyes-open ones, the axis is partly a sleep axis.

5. **UBM adds nothing over HAND.** The axis transfers but HAND matches it, so UBM is unnecessary for #87. *Kill test:* the H2-HAND comparison with bootstrap and Holm. This doesn't block round 3 but changes what round 3 would claim ("a spectral axis", not "UBM sees it").

Also considered: per-recording robust scaling hides amplitude differences that matter (accepted, it's the model's own preprocessing). Range-downloaded adult slices are corrupted (size-checked and header-checked). Window rejection drops infants far more than adults (counts reported per group).
