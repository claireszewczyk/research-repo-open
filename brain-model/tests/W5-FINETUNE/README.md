# W5 light fine-tuning sleep

One of the parallel round-2 sessions of the UBM discovery project. Every earlier test kept UBM (Meta's Universal
Brain Model) frozen. This one updates encoder weights: **does lightly fine-tuning a small UBM encoder on sleep
staging make it add to a tuned expert baseline in labs it has never seen?**

**Answer: NULL** (see `verdict.md`). Leave-one-lab-out over 4 labs: fine-tuned UBM-tiny stacked on a tuned GBM
over HAND+HANDz gives κ 0.655 vs 0.647, Δ +0.007, 95% CI −0.015 to +0.029, Holm p 0.20. Most of it comes from
HMC, the same lab as in W3. Fine-tuning does make the encoder better on its own (+0.027 over frozen) and it beats
both twins (PERM-start +0.12, scratch CNN +0.05). It still fingerprints the lab (0.84 vs HAND 0.75). UBM-small (one seed, secondary) came closest, at +0.014 (CI −0.006 to +0.033), but frozen small already gets most of that.
**Another round? No.**

## Design in brief

- **Labs** (W3's loaders, harmonisation and common 35-Hz low-pass): BOAS ds005555 (30 nights), HMC on Hugging
  Face (32 recordings from 4 seeded shards), ZAN ds007181 (30), SURREY ds005207 (20). Nights were picked by a
  seeded crc32 order fixed in advance. Each night keeps ≤ 15 epochs per stage, evenly spaced (8,171 epochs).
- **What is fine-tuned:** the last transformer block + final RMSNorm + a linear head on the mean of the data
  tokens. Everything below is frozen and cached once per window, so training runs only the top block on CPU.
  This is numerically identical to fine-tuning that block in place (asserted in code). No LoRA. Primary encoder:
  tiny (443,909 trainable). Secondary: xtiny (263,173) and small (1.77 M, setting B only).
- **Training:** AdamW (1e-4 block, 1e-3 head, wd 0.01), batch 64, 1-epoch warm-up and cosine decay over at most
  15 epochs, early stopping on validation kappa (patience 4), class-weighted loss, checkpoint every epoch
  (resumable), 3 seeds.
- **Arms on the same epochs:** (1) tuned GBM on HAND+HANDz (390 features); (2) frozen encoder + linear probe;
  (3) fine-tuned encoder; (4) (3) + GBM, via a weighted log-probability pool with the weight tuned on validation
  nights; (5) the same fine-tuning from PERM weights (+ its stack); (6) a scratch 1-D CNN with matched trainable
  parameters (+ its stack).
- **Settings:** (B) leave-one-lab-out, validation from the training labs only (primary); (A) within lab, 3
  folds by person.
- **Statistics:** per-lab Δκ (seed mean, night-cluster bootstrap), DerSimonian–Laird random effects with HKSJ
  CI across the 4 labs, Holm over H1-H3. Kill tests: PERM twin, CNN twin, one lab carrying it, HMC-128, seeds.

## Layout

- `verdict.md`: one paragraph, starting NULL, with the call on another round. `dinner_version.md`: plain words.
- `docs/`
  - `preregistration.md`: hashed at 19:17 UTC before any real-label training and uploaded to Drive at 19:17.
  - `00_hashes.txt`: SHA-256 of the pre-registration, premortem and code at that time.
    `00_hashes_at_preregistration.txt` is the same snapshot as uploaded then.
  - `premortem.md`: skeptic's demands, boring twins, premortem, kill tests.
  - `deviations.md`: D0-D2, each logged before the result it could affect.
  - `results.md`: every number, kill tests, secondaries, and the danger-ranked weird list.
- `results/`
  - `summary.json`: every statistic, the mechanical verdict, and the stack weights.
  - `oof_probs_u8.npz`: every split × arm × seed validation and test probability (quantised to 1/255), with row
    indices and training histories.
  - `training_logs.txt`: every run's per-epoch log. Also `build_log.txt`, `units.json` (nights used and the
    replaced one), `analyze_log.txt`, and the S3 listings.
- `code/`
  - `rerun_all.sh`: the one rerun script, end to end and resumable.
  - `w3lib.py`: W3's loaders, PERM and HAND. `build.py` + `run_build.py`: one fresh process per night.
  - `data.py`: splits and the frozen-part cache. `ftlib.py`: tail and CNN models.
  - `train.py`: fine-tuning and CNN, checkpointed per epoch. `gbm.py`: GBM and frozen probes.
  - `run_jobs.sh`, `run_small.sh`: job order. `analyze.py`: stats, with a `--dry` synthetic check.
- `W5_light_finetuning_sleep.zip`: everything above.

## Not uploaded

- **Fine-tuned weights and checkpoints** (`DATA_DIR/ckpt_w5ft`). The UBM weights are CC BY-NC 4.0, so these
  stay local and are never uploaded anywhere public.
- **Cached windows and frozen-part activations** (`DATA_DIR/data/work_w5ft`, about 0.2 GB;
  `DATA_DIR/data/cache_w5ft`, about 2 GB) and the raw recordings, which are over the Drive connector's ~7 MB cap.
  `rerun_all.sh` rebuilds them from public sources in about 0.5 h, plus about 3-4 h of training on 4 CPUs.
- **The full per-run files** (`results/runs/`, 120 MB with tail features) are stripped to `oof_probs_u8.npz`
  to fit the cap. `analyze.py` reads the full files, so a rerun regenerates them.

## Rules followed

- Public, consented, de-identified data only: CC0 OpenNeuro via `s3.amazonaws.com`, and HMC under CC BY 4.0 from
  its Hugging Face mirror, as in W3.
- HMC (patients) and ZAN contribute stage labels only: no diagnosis or group claims.
- No blocked host was used or worked around, no form was filled in, and nothing was emailed or posted.
- CPU only, $0 GPU. Non-commercial research. Cite Banville et al. 2026 for UBM. The change made here is
  fine-tuning the last block.
- Stayed in lane: no attention-pooling head on a frozen encoder, no lab-adversarial penalty, no single-channel
  staging, no sleep onset.

## By-hand list

Nothing was needed for this run. To push the cross-lab question further, you would need these, none reachable
here:

1. **NSRR (sleepdata.org):** SHHS, MESA, MrOS, CFS. Needs registration and a data-use agreement. This is the only
   realistic way to get the 15+ labs a +0.01 cross-lab effect would need.
2. **PhysioNet (blocked here):** Sleep-EDF Expanded, CAP, and the HMC original.
3. **MASS (Montreal):** needs registration.
