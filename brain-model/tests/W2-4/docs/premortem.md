# Premortem and boring twins (written before data, hashed with the pre-registration)

## Boring twins and how each is ruled out

| Twin | Why it could fake the result | How it is ruled out (pre-registered) |
|---|---|---|
| **Call frequency and duration** | Transients' calls are longer (median 0.91 s vs 0.73 s for SRKW in the labels) and differ in pitch; any pitch+length detector separates ecotypes. Padding length also encodes duration in the UBM input. | TWIN-FD arm (duration, median peak frequency, median f0) on the same metric (K1: UBM must beat it by > 0.02); duration-matched re-analysis (K4); HAND contains both. |
| **Provider / site / day fingerprint** | Ecotypes are recorded in different places, with different gear and noise. SAR comes only from one UAF field site; OrcaSound and SIMRES are resident-only. | Leave-one-provider-out training; metric computed only *within* sites that hold two ecotypes (gear constant inside a site); within-day AUC on the few mixed days (K2); site decoding with ecotype held fixed, reported for UBM, PERM, HAND (K3). |
| **Sample rate** | 12 rates, tracking provider and ecotype. | Everything resampled to 16 kHz first; K7 asks whether the original rate is still decodable inside the three sites that mix rates. |
| **Level / SNR** | Distance and gain differ by site and ecotype. | Per-clip median dB removed; the processor robust-scales per channel over label-blind recordings; SNR proxy is in HAND. |
| **Recording-order / scaler leakage** | The processor's scaler and 33-s high-pass mix neighbouring windows. | Windows concatenated in a random, label-blind order. |
| **"Any network works"** | A random network over the band-envelope image can be a decent feature extractor. | PERM with 3 seeds, everywhere. |

## Premortem: it's tomorrow and this failed. Five most likely reasons, ranked

1. **HAND wins again (most likely, ~65%).** Orca ecotype calls are classic pitch-contour material; MFCC + contour statistics are exactly what bioacousticians use and they work. UBM sees a 16-band, 5-ms envelope through a 0.1–75 Hz filter and a 0.5-s token — it may simply be a worse spectrogram reader.
   *Kill test:* H2 (UBM vs HAND_best) is the primary test; H3 (UBM+HAND vs HAND) asks whether UBM adds anything at all.
2. **UBM ≈ PERM (~45%).** Round 1's reef run had PERM ≥ UBM. A random transformer over a structured input image extracts similar statistics.
   *Kill test:* H1 with PERM seeds 7/8/9 (K6).
3. **Within-site signal is really day signal (~35%).** Inside a site, ecotypes were mostly recorded on different days, so day-level noise can rank clips. Only 2–3 days hold two ecotypes.
   *Kill test:* K2 within-day AUC; null shuffles labels at day-group level within site, so the null already contains day clustering.
4. **Transfer fails for reasons that have nothing to do with ecotypes (~60% that T1 is near 0.5 for every arm).** DCLDE windows are padded single calls; DORI windows are continuous 2-s slices of 15-s segments where a call may fill 10% of the time. The DORI "background" segments may also contain faint calls (a positive-unlabelled curation).
   *Kill test:* report T1 for all arms; the second background (humpback/gray/minke-only) and T1b (discriminative score) check whether the detector is detecting "orca" or just "loud tonal". If every arm is near 0.5, H4/H5 are uninformative, not negative.
5. **The padding/duration channel carries it (~30%).** With a median call of 0.74 s, ~60% of each UBM window is synthetic floor; UBM may learn "how much floor".
   *Kill test:* K1 TWIN-FD, K4 duration-matched subsample, K5 time scramble (if scrambling frames inside the call changes nothing, UBM isn't reading contours).

Also possible: SAR is not Southern Alaska Resident (then R/T/O mapping is wrong for UAF Field — that site is single-ecotype and never enters the within-site metric, so the primary metric is unaffected; it would affect training composition only).
