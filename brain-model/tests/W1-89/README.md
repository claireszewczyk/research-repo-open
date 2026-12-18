# #89: Does hypnosis read as "N1" to a human sleep probe on frozen UBM embeddings?

One of six parallel sessions spun off from "UBM discovery round 2". It owns round 2 idea #89 only and doesn't touch #38 or its mouse kill tests.

**Verdict: NULL.** Read `docs/verdict.md` (one paragraph), then `docs/results.md`.

## Where to start

1. `docs/verdict.md`: the call, and the one-line round 3 answer (no).
2. `docs/dinner_version.md`: the version for a friend.
3. `docs/results.md`: every number, the Holm table, kill tests, post-hoc checks, and the weird things ranked by danger.
4. `docs/preregistration.md` and `docs/preregistration.sha256` (SHA-256 `88e5e0b5023a920fe26a011e1b0e81277d8ffb036708f8f23bfbd74bc316a6a8`, committed 02:32 UTC, before any hypnosis EEG was downloaded).
5. `docs/premortem.md`: what a transfer skeptic and an artifact hunter would demand, the boring twins and how each is ruled out, and the five ranked failure reasons with their kill tests.
6. `docs/deviations.md`: D1–D7. None changed `code/analysis.py` after pre-registration (check with `git diff 4385e54 -- code/analysis.py` in the included repo history).
7. `results/`: every JSON output, nulls included, plus `analysis_log.txt`. `figures/` has two PNGs.
8. `code/run_all.sh`: reruns everything (download, embed, analyse, figures) on a 4-CPU/16 GB machine in about 2.5 h. `code/analysis.py` is the frozen confirmatory analysis. `code/exploratory.py` is post-hoc.

## Data used (all public, consented, de-identified, from the OpenNeuro S3 bucket)

- **Sleep training:** ds005555 BOAS (Bitbrain), 48 people, one night each, scalp PSG with 3-scorer consensus AASM stages. It replaced ds006695 (a 3-channel forehead patch) because it's scalp EEG with labelled N1.
- **Primary:** ds004572 (Kekecs lab, ELTE). 52 people, a 2×2 balanced placebo (true vs sham induction × "hypnosis" vs "control" label), with eyes-closed rest before and after.
- **Second:** ds006437 (UCSD LIGHT hypnotherapy). 9 people × 3 visits. It has no sham, and its baseline is eyes-open, so it's falsify-only.
- Only the condition, label and 0–10 depth columns of ds004572's behavioural CSV were used. The free-text experience reports were never read.

## What's still open

- **A cleaner second dataset is blocked.** Mendeley Data 24bcvgy4h3 (16 high- and 16 low-hypnotizable people, with eyes-closed rest, induction, neutral hypnosis and post-rest; Cerebral Cortex 2025) lives on `data.mendeley.com`, which this environment refuses.
- **The eye-state imbalance in ds004572** (true hypnosis has fewer blinks and more occipital alpha than sham) uses a home-made Fp-minus-O peak counter. The dataset has 2 EOG channels that I didn't use. A proper EOG blink and eye-movement count would settle danger item 1.
- **The procedure-vs-rest effect (P2)** can't be separated from "listening to a voice suppresses alpha" in this design. A dataset with an audio-only control (e.g. a neutral story) would be needed.
- The raw EEG was deleted after embedding to save disk. The embedding caches (about 1 GB) aren't in the zip. `run_all.sh` rebuilds them.


## Ground rules followed

Public, consented, de-identified data only. No re-identification, no diagnosis, no lie detection, no reading of private thoughts. UBM weights are CC BY-NC 4.0 and this is non-commercial research. Encoder only, CPU only, $0 GPU.
