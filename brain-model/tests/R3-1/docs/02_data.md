# 02 Data

## MARRS (primary)
- 31 H/D sites in 5 countries (Australia 3H/3D, Indonesia 6H/6D, Kenya 2H/2D, Maldives 2H/2D, Mexico 3H/2D), plus 8 restored (R) sites (Australia R1, Indonesia R1-R6, Mexico R1). N sites not used.
- Shards (pre-registered): index 0 and floor(M/2) per H/D config; floor(M/2) per R config. 70 shards, ~49 GB, downloaded anonymously from Hugging Face at ~26 MB/s (no HF token was configured; downloads were sequential with a pause between files and no throttling was hit). Each shard saved under `<config>__<shard>.parquet`, decoded, reduced to envelopes/route-A windows/HAND features, then deleted.
- Recording duty cycle: one 1-min clip every 4 min, so one shard covers ~34 h and all 24 clock hours.
- Each shard's ~500 clips decoded cleanly; no decode failures were logged.
- Hour matching (pre-registered rule "every H and D site of the country has >= 5 clips in that hour"): Australia, Kenya, Maldives, Mexico kept all 24 hours; Indonesia kept 14 (the 7-shard sites H4/H5 cover fewer hours). The relaxed fallback rule was never needed. Per-hour counts: `results/hour_counts.csv`.
- After capping: 400 clips per H/D site (12,400), 200 per R site (1,600). Per-site shards and date ranges: `results/data_inventory.csv`.
- R sites were only downloaded from their middle shard, so each covers 1-2 days that fall inside the H/D sites' second date block.

## Moreton Bay (transfer)
- 19 WAV files: 11 healthy (Myora), 8 degraded (Goat Island). Resampled to 16 kHz and cut into whole minutes: 42 healthy and 26 degraded clips (files are 1-6 min, not ~5 min each as the feasibility note said; two healthy files give only 1 clip).
- No clock time is available, so Moreton clips are not hour-matched.
