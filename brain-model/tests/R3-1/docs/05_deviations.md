# 05 Deviations and clarifications

The pre-registration file was not edited after hashing (`sha256sum docs/04_preregistration.md` still matches `docs/00_hashes.txt`). The analysis code was smoke-tested on synthetic noise before real data existed and was not changed after the real results were seen.

| # | What | Why / effect |
|---|---|---|
| 1 | Moreton files are 1-6 min long (68 whole-minute clips: 42 H, 26 D), not ~5 min each. | Data reality. File-level AUC still uses all 19 files (11 vs 8); two healthy files contribute one clip each. |
| 2 | "Ridge alpha = 1.0 on the per-site-mean-normalised Gram" implemented as (S x Corr + 1 x I) beta = S x cov(z, y), S = number of training sites, each site weighted equally. | Interpretation of the pre-registered wording; written down before results (code smoke-tested on synthetic data first). |
| 3 | K4 is evaluated only when the overall UBM-HAND gap is at least 0.02 (otherwise there is no effect to remove). | The overall gap was 0.0125, so K4 is moot either way. The drop-one-country table is still reported (`results/k4_drop_country.csv`). |
| 4 | Added exploratory analysis: restored-site placement using only clips from the same (mid-campaign) shard as the R sites. | R sites were only downloaded from their middle shard, so a date-block mismatch could move them. Labelled exploratory; does not change P3. |
| 5 | No Hugging Face token was configured. Downloads were anonymous, one file at a time with short pauses; no throttling happened (25-28 MB/s throughout). | The brief asked to note this. |
| 6 | MNE warned that the montage name `standard_1020` is deprecated (use `colin27_1020`). | Only affects channel positions passed to the UBM processor; same positions as the feasibility pilot. |
| 7 | Moreton card says 48 kHz/24-bit; the brief says 32 kHz. | The code reads the rate from each WAV header and resamples to 16 kHz, so either is handled. |
