# Novelty search log (round 2)

Date: 2026-12-15. Every query is logged.
- **API searches** (arXiv export API and PubMed E-utilities) ran from `code/novelty_search.py`. The raw log, with hit counts and top titles, is in `results/novelty_api_log.json` and `.txt`.
- **Web searches** were added for the pick and the runner-ups, because arXiv's AND-joined queries come back thin (0 hits for most).

## Ranking used to choose the top 10

Score = W × T × C, where T is H=3 or M=2, and C is how cleanly the boring twin gets ruled out (3 = a direct manipulation, 2 = a control comparison, 1 = the twin predicts the same result). Only survivors with a usable second dataset are eligible (`docs/02_hypotheses.md`). The full ranking is in `results/ranking.json`, produced by `code/rank_top10.py`.

| Rank | # | Idea | W | T | C | Score | Depends on |
|---|---|---|---|---|---|---|---|
| 1 | 139 | Phase-randomised mouse EEG is staged identically to real | 9 | H | 3 | 81 | #38 |
| 2 | **38** | **Human-only sleep probe scores mouse sleep zero-shot, beating scrambled and handcrafted** | 8 | H | 3 | 72 | none |
| 3 | 82 | Mislabelled channel positions change the zero-shot call | 8 | H | 3 | 72 | #38 |
| 4 | 147 | Time-reversed mouse EEG is staged identically | 8 | H | 3 | 72 | #38 |
| 5 | 83 | ±20 SD clipping creates fake sleep in high-amplitude wake | 7 | H | 3 | 63 | #38 |
| 6 | 134 | UBM tokens encode recording duration | 7 | H | 3 | 63 | none |
| 7 | 104 | One playback speed maximises zero-shot mouse staging | 10 | H | 2 | 60 | #38 |
| 8 | 30 | Battery voltage curves read as EEG predict state of health | 9 | H | 2 | 54 | none |
| 9 | 96 | A human sleep probe finds sleep in a brainless phantom | 9 | H | 2 | 54 | none |
| 10 | 101 | Phantom muscle artefact reads as wake, eye artefact as REM | 9 | H | 2 | 54 | none |

Ideas that only mean something if #38 works (#139, 82, 147, 83, 104) can't be picked on their own. They are folded into #38 as kill tests (K3, K5, K4, K11). #96 and #101 become the phantom danger check (K10).

## Searches and what they found

| Idea | Source | Query | Hits | Verdict |
|---|---|---|---|---|
| 38 | arXiv | cross-species sleep staging human mouse transfer | 0 | |
| 38 | PubMed | human trained sleep scoring applied to mouse EEG | 2 | Mouse-only scorers |
| 38 | arXiv / PubMed | zero-shot sleep staging rodent | 0 / 0 | |
| 38 | PubMed | EEG foundation model mouse sleep | 52 | None zero-shot from a human model |
| 38 | PubMed | transfer learning human polysomnography rodent sleep scoring | 5 | IntelliSleepScorer, pre-REM DL; none zero-shot |
| 38 | Web (extended) | human-trained sleep staging model applied to mouse EEG cross-species transfer | — | **Closest prior art:** (a) bioRxiv 2026 "Towards Translational Sleep Staging", rat↔human *trained* cross-species model, rat→human 0.68 accuracy; (b) Sleep Advances 2025 zpaf025, U-Sleep pre-trained on humans and **fine-tuned** on mice (this is the MSSV paper itself); (c) CSSleep 2022, mice+rats supervised |
| 38 | Web | EEG foundation model zero-shot rodent sleep scoring | — | Nothing found doing zero-shot rodent staging from a frozen human-only foundation model |
| 139 | arXiv / PubMed ×3 | phase randomized surrogate … sleep staging / surrogate test deep learning EEG / spectral shortcut | 0 | |
| 139 | Web | phase-randomized surrogate test deep learning sleep staging spectral | — | Surrogates used for *augmentation* (Schwabedal 2018) and discussed as a control (2025); no diagnostic use on a foundation model found |
| 82 | arXiv | EEG foundation model channel position robustness | 4 | DIVER-0 (channel equivariant), EEG FM benchmarking; not about mislabelled animal montages |
| 147 | PubMed | time reversed EEG classification deep learning | 5 | Unrelated |
| 83, 134 | arXiv / PubMed ×4 | clipping / recording length confound | 0 | |
| 104 | arXiv / PubMed ×2 | time warping cross-species EEG sleep transfer | 0 | |
| 30 | API + Web | EEG pretrained model lithium battery state of health | 3 / — | General battery transfer learning; "frozen pretrained transformer" cross-modality (GPT4Battery); **nothing using an EEG/brain model** |
| 96, 101 | arXiv / PubMed ×4 | phantom head EEG deep learning sleep / artifacts | 0 | The phantom dataset paper (Downey 2023) evaluates cleaning, not classifiers |

## Novelty verdict for the pick (#38)

**Partly new.** Others have already shown, with training:
- human-pretrained networks can be **fine-tuned** on mice (U-Sleep, zpaf025)
- rodent and human data can be **co-trained** (bioRxiv 2026)

Not found anywhere:
- a frozen, human-only brain foundation model scoring mouse sleep **zero-shot**
- checked against scrambled weights, handcrafted and single-delta twins, quiet-wake and surrogate kill tests, a second species and a brainless phantom

The novelty is the **zero-shot design and the controls**, not the idea that human and mouse sleep look alike. Experts know they look alike in delta power, and that is exactly the boring twin.

## Sources (web)

- [Towards Translational Sleep Staging (bioRxiv 2026)](https://www.biorxiv.org/content/10.64898/2026.02.25.707936v1)
- [Sleep Advances 2025 zpaf025 (MSSV / U-Sleep on mice)](https://boris-portal.unibe.ch/server/api/core/bitstreams/b3abf984-9811-4d80-8e31-f65901c082e3/content)
- [Neural network architectures … rodent EEG and EMG (PLOS One)](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0346294)
- [IntelliSleepScorer](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10017698/)
- [Self-Supervised Transformer … Sleep-EEG Foundation Model](https://www.biorxiv.org/content/10.1101/2024.01.18.576245.full.pdf)
- [Fourier-transform surrogates for EEG (Schwabedal)](https://ar5iv.labs.arxiv.org/html/1806.08675)
- [Is Limited Participant Diversity Impeding EEG-based ML? (phase randomisation as a control)](https://arxiv.org/pdf/2503.13497)
- [Transfer learning for battery SOH (arXiv 2209.05253)](https://arxiv.org/pdf/2209.05253)
- [EEGDash mirror metadata for ds006366](https://huggingface.co/datasets/EEGDash/ds006366/blob/main/README.md)

## The pick, the strongest case against it, and the runner-up

**Pick: #38**, the highest-scoring idea that doesn't depend on another idea working (score 72).

**Strongest case against it, written before the data.** Experts already know human and mouse sleep share delta power, and that is the boring twin. The most likely outcome was always "it transfers, and so does one delta feature," which teaches nothing about the brain model. Worse, UBM is position-aware and a mouse has no scalp position. Whatever position I declare is arbitrary, and the probe could ride on it. The pick is the safest test, not the weirdest one. *(In hindsight, the second worry was the one that mattered: see `06_results.md`.)*

**Runner-up: #134** (UBM tokens encode recording duration), score 63, independent of #38 and fully testable here. It is a methods finding with W = 7. The weirdest independent alternative was **#30** (battery health read as EEG, W = 9, three labs on Hugging Face). Its score was 54 only because the file-length twin needs care.
