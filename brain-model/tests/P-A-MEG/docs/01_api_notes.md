# Step 0: how universal_brain exposes MEG (checked 2026-12-17, universal-brain 0.1.1 from PyPI)

**Verdict: there is a MEG path, so the test is not BLOCKED.**

- `universal_brain.load_encoder(size, device="meg")` works for all four released sizes (weights pulled from `hf://facebook/universal-brain-<size>`, CC BY-NC 4.0):

| size | params (MEG encoder) | output dim | CPU time, 16 x 1.5 s epochs x 306 ch (4 threads) |
|---|---|---|---|
| xtiny | 1.82 M | - | - |
| tiny | 5.58 M | - | - |
| small | 21.6 M | 384 | 2.9 s |
| base | 85.4 M | 768 | 8.5 s (~0.53 s / epoch) |

- `universal_brain.load_processor(size, device="meg")` returns a `Processor` built from the pretraining tokenizer config (`configs/meg.yaml`, preset `meg_200hz`). Its `MegExtractor` settings:
  - **Sensors:** `picks=('mag','grad')`, so magnetometers and planar gradiometers (Elekta: 102 + 204 = 306 channels). CTF axial gradiometers also count as `mag`/`grad` in MNE. `ref_meg`, EEG, EOG and ECG are not read. Bad channels are not dropped (`drop_bads=False`). `channel_order: per_recording`.
  - **Sample rate:** resampled to **200 Hz**.
  - **Filtering:** FIR band-pass **0.1-75 Hz**, notch at 50 and 60 Hz plus harmonics. `apply_sss='maxshield'` (it only applies SSS to MaxShield recordings). `apply_proj=False`. `compensation_grade=3` (CTF).
  - **Scaling:** `RobustScaler` per channel over the recording, then `clamp=20`. Absolute field size is removed.
  - **Tokens:** time patches of **100 samples = 0.5 s**. Space tokenisation is one token per channel. Pretraining windows were 8 s (`min_duration: 8.0`).
- **Channel positions:** the `MegChannelPositions` extractor gives 8 features per sensor: xyz of the coil in **MNI/fsaverage space in metres** (device → head via the file's `dev_head_t`, then head → fsaverage), a 3D unit direction (coil normal or gradient direction), and a 2-bit coil class (mag vs grad, from the channel type). A recording without `dev_head_t` gets an "unknown" code. So **head position is an input**: it moves sensor coordinates.
- **Call pattern:** `inp = proc(path_or_Raw, starts=[s, ...], duration=d)` returns `x` (windows, channels, samples) and `channel_positions` (windows, channels, 8). Then `tokens = enc(**inp)` has shape (windows, channels × time patches, dim). **Token order is space-major**: the internal named dims are (`batch`, `space`, `time`, `hidden`), flattened, so `tokens.reshape(n, C, T, D)`. A 1.5 s epoch gives T = 3 tokens per channel.
- The processor preprocesses the **whole recording** before cutting windows (verified: about 18 s per 491 s Elekta file). This matches the lessons_v3 recipe "process each real recording separately".
- **Pretraining overlap (important):** `configs/meg.yaml` lists the OpenNeuro MEG datasets used in self-supervised pretraining ("extended" subset). They include **ds000117** and **ds006012**, the two datasets used here, as well as ds004330 (Singer2023), ds002712 and most other OpenNeuro MEG sets. Pretraining is label-free masked modelling, so no stimulus labels leaked. Still, UBM has seen these exact raw signals, which is the most favourable case for UBM. A NULL here is therefore more informative than usual, and any positive result carries this caveat.
- Not released: decoder and stimulus heads (as on the EEG side). Only the encoder is available.
