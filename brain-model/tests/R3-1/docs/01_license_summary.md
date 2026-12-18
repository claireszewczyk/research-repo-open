# 01 Licence summary (R3-1)

| Item | Source | Licence | Use here |
|---|---|---|---|
| MARRS global coral reef soundscapes | Hugging Face `bens-bots/marrs-global-coral-reef-soundscapes` (mirror of the UCL release) | CC BY 4.0 | Primary data. 2 shards per H/D site, 1 per R site; audio deleted after feature extraction. |
| Moreton Bay reef recordings | Hugging Face `mikulrai/coral-reef-bioacoustics` | CC BY 4.0 | Transfer test (19 WAV files). |
| Universal Brain Model `small` weights | Hugging Face `facebook/universal-brain-small` via `universal-brain` 0.1.1 | CC BY-NC 4.0 (weights) | Frozen feature extractor. **Non-commercial research only.** |
| scikit-maad, MNE, scikit-learn, SciPy, PyTorch | PyPI | BSD / MIT-style | Index computation, filtering, classifiers. |

## Required citations
- Williams, B. & Jones, K. E. (2025). *MARRS global coral reef soundscapes* [Data set]. University College London. doi:10.5522/04/29958062.v2. Licensed CC BY 4.0.
- Rai, M. (2025). *Classification of Sub-tropical Reef Health using Bioacoustic Embeddings* (dataset `mikulrai/coral-reef-bioacoustics`). Licensed CC BY 4.0. The card describes a Cetacean Research Technology CRT-40P hydrophone (Moreton Bay; Myora = healthy, Goat Island = degraded), recorded November 2025. The card says 48 kHz/24-bit; the code reads the rate from each WAV header and resamples to 16 kHz.
- Meta FAIR Brain & AI team, *Universal Brain Model* (`universal-brain`, 2026). Weights CC BY-NC 4.0.

## What this means for the outputs
- Derived numbers, figures and code in this folder can be shared with attribution to the two datasets above.
- Anything that depends on the UBM weights (the UBM and PERM arms) is non-commercial research only.
- No audio is redistributed; only per-clip summary features and scores.
