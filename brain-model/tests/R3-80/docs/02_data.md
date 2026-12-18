# 02 · Data and access

| Role | Dataset | What was used | Licence |
|---|---|---|---|
| Primary TMS | OpenNeuro ds002094 "Single-pulse open-loop TMS-EEG" | all 20 people, task-tmseeg1/2 (600 pulses per long run, IPI 4.25-5.6 s typical) + task-rest; 5 kHz, 30 ch | CC0 |
| Second TMS | OpenNeuro ds008037 (Biabani & Rogasch, Monash) | first 40 people in participants.tsv with control + premotor + rest files; 1 kHz, 62 ch, ~120 pulses/run, IPI 2.5-3.5 s | CC0 |
| Human sleep probe | OpenNeuro ds005555 (BOAS) acq-psg | 50 distinct people (first night of each of the first 50 participant IDs by `pid`); human consensus stages `stage_hum` | CC0 |
| Robustness | OpenNeuro ds006695 | see docs/06 (run only if time allowed) | CC0 |

**What "control" is in ds008037** (read before hashing): TMS delivered over the **shoulder** ("shoulder control site",
participants.json), same coil and click, with per-person ratings of click loudness, discomfort, pain and muscle twitch
collected for shoulder as for the cortical sites. Intensity is somewhat lower than at cortical sites. White-noise masking
was used (per-person level in participants.tsv). So control = click + coil vibration + somatic sensation, no cortical pulse.

All data came from the public OpenNeuro S3 bucket over HTTPS (s3.amazonaws.com/openneuro.org). No registration forms,
no blocked hosts needed. The PyTorch CPU wheel index (download.pytorch.org) is blocked in this container, as in round 2;
torch came from PyPI instead. No by-hand checklist is needed for this run.

Raw files were downloaded one run at a time, reduced to 5 channels at 500 Hz plus pulse times and muscle power,
and deleted.
