# Novelty search log (step 2)

Date of all searches: 2026-12-09. Rule: drop any hypothesis whose core idea is already published.

## Methods
- **arXiv**: official API (`export.arxiv.org/api/query`, all-words AND search), scripted in `code/novelty_search.py`. The raw output is in `results/novelty_api_log.json` and `.txt`. All 28 arXiv queries are listed below.
- **PubMed**: NCBI E-utilities `esearch` plus `esummary`, from the same script (28 queries).
- **bioRxiv and Google Scholar**: neither offers a keyword API reachable from this environment. Google Scholar blocks automated access. So I ran web searches, either restricted to `site:biorxiv.org` or as open-web, Scholar-style queries (WebSearch, standard or extended mode). This is a limitation: those searches are less exhaustive than a human using Scholar directly.
- **Full-text check**: the Bombadil paper (arXiv 2610.26597), the closest prior work for H11, was downloaded and grepped for its baselines.

## Verdicts

| Rank | Hypothesis | Closest prior work found | Verdict |
|---|---|---|---|
| 1 | H11 Plant electrophysiology read by a human-brain model | Bombadil (arXiv 2610.26597, Oct 2026): a *plant-native* foundation model with a frozen-random-backbone baseline. Its intro says translating brain FMs to plants "has not yet been made". Plant stress ML: Najdenovska 2021, nitrogen-deficit DL (PMC10267180), water stress (arXiv), PhytoNode (Zenodo 15095523). No study feeds plant signals to any brain-pretrained model. | **SURVIVES** |
| 2 | H16 Volcano-seismic event classification by a human-brain model | Transfer learning for volcano seismology uses ImageNet CNNs (AlexNet, ResNet50), LeNet pretrained on earthquakes (Segura 2019), and seismic FMs (SeisCLIP, PRIME-DP). No EEG/brain-pretrained model has been applied to seismic data. | **SURVIVES** |
| 3 | H21 Zero-shot human→mouse sleep staging | Chybowski, Gonzalez-Sulser & Escudero, bioRxiv 2026 "Towards Translational Sleep Staging" (human↔rat transfer without retraining). SPINDLE (cross-species). Somnivore (human, rodent, pigeon). | **DROPPED** (core idea published) |
| 4 | H12 Fungal spiking through a brain model | Dehshibi & Adamatzky (CNN/RNN spike detection, arXiv 2008.10276). Oyster mycelium star-array (arXiv 2601.08099). No brain-model transfer. | Survives, but public fungal data have **no labels** that would support a pre-registered test, so it was not selected. |
| 5 | H17 Human seizure detector as a volcano detector | "Epileptic seizures: quakes of the brain?" (arXiv 0712.3929) makes the analogy statistically (power laws). Separate eruption-forecasting ML. Nobody has applied a trained seizure detector to seismic data. | **SURVIVES** |
| 6 | H52 Pure noise through UBM | A preprint probing LaBraM/CBraMod/CSBrain with synthetic aperiodic and oscillatory signals (arXiv 2603.16281). Noise-robustness work (EEG-X, Laya). | **DROPPED** (core idea of probing EEG FMs with synthetic or noise inputs is published) |
| 7 | H6 ECG through an EEG FM | Tóth et al. 2025 (arXiv 2502.17460) fine-tune an EEG-pretrained model on ECG/PPG. Yang et al. on EEG→ECG transfer. | **DROPPED** |
| 8 | H22 Zero-shot human→bird sleep | Somnivore validated on pigeons with per-dataset fitting. The human→rodent zero-shot idea is published (see H21). No public bird EEG was found on Zenodo. | **DROPPED** (idea largely covered; no data) |
| 9 | H60 Mains-frequency geography | ZUNA1.1 removes 50/60 Hz because of mixed sites. A spectral-audit preprint. No direct study. | Survives (W=7, the least weird of the survivors) |
| 10 | H25 Human anesthesia probe on macaque ECoG | Registered report "Common signatures of loss of responsiveness in human and macaque electrocorticogram" (OSF 7gync): macaque→human classifier transfer. | **DROPPED** |

Selected for experiments: the three strangest survivors with usable, licensed data: **H11 (plants), H16 (volcano), H17 (seizure detector on volcano)**.

## Web searches (bioRxiv / Scholar-style), verbatim queries

| # | Query | Mode | Key result |
|---|---|---|---|
| W1 | Meta brain foundation model EEG MEG iEEG fMRI fNIRS 113,000 hours pretrained | extended | Found the model (github facebookresearch/universal-brain) |
| W2 | plant electrophysiology dataset tomato electrical signals stress public Zenodo | standard | Data search; Mendeley tomato set (host blocked) |
| W3 | MicSigV1 volcano seismic dataset Cotopaxi labeled events download | standard | Gated by an agreement → used Deception Island VSR DB instead |
| W4 | AccuSleep mouse EEG EMG sleep dataset OSF labeled | standard | Data search |
| W5 | EEG foundation model applied to plant electrophysiology signals transfer learning | extended | Bombadil only (plant-native) → H11 novel |
| W6 | pretrained EEG model transfer to volcano seismic signals classification | extended | ImageNet/seismic-FM transfer only → H16 novel |
| W7 | sleep staging model trained on human EEG applied to mice cross-species transfer | extended | Chybowski 2026 bioRxiv → H21 dropped |
| W8 | site:biorxiv.org plant electrical signals classification deep learning human EEG | standard | No bioRxiv hits; plant-emotion papers |
| W9 | fungal mycelium electrical spiking signals classification machine learning EEG-style analysis | extended | Dehshibi/Adamatzky; no brain-FM transfer |
| W10 | epileptic seizure detection algorithm applied to volcanic eruption forecasting seismic | extended | Two separate literatures, no transfer → H17 novel |
| W11 | EEG foundation model applied to ECG or non-EEG biosignals transfer LaBraM BENDR electrocardiogram | standard | Tóth 2025 → H6 dropped |
| W12 | EEG foundation model embeddings of pure noise or synthetic signals out-of-distribution analysis | standard | arXiv 2603.16281 → H52 dropped |
| W13 | bird sleep EEG pigeon automated sleep scoring transfer from human model | standard | Somnivore → H22 dropped |
| W14 | EEG deep learning model learns recording site power line 50 Hz 60 Hz confound shortcut | standard | No direct study |
| W15 | classifier trained on human anesthesia EEG transferred to macaque monkey ECoG propofol cross-species | standard | OSF registered report → H25 dropped |
| W16 | site:biorxiv.org volcano seismic OR plant electrophysiology "foundation model" brain EEG pretrained transfer | standard | No bioRxiv hits |
| W17 | "Universal Brain Model" Meta non-human OR animal OR plant OR seismic application | extended | No non-human or non-brain application of UBM so far |

Zenodo dataset-discovery queries (API, `zenodo.org/api/records?q=`): plant electrophysiology; volcano seismic classification; volcano-seismic events labeled; long period volcano tectonic dataset; mouse sleep EEG scored; pigeon sleep EEG; octopus electrophysiology; fungal electrical spiking; dog sleep EEG; neonatal EEG seizure annotations Helsinki.

## arXiv + PubMed API queries (all 56)

| Hyp | Source | Query | Hits | Top titles (≤2) |
|---|---|---|---|---|
| H11 plant | arXiv API | `plant electrophysiology foundation model` | 1 | Bombadil: A Foundation Model for Plant Electrophysiology |
| H11 plant | PubMed API | `plant electrophysiology foundation model` | 29 | Global, regional, and national type 1 diabetes burden: a systematic an // Healthy Dietary Patterns and Incident Cardiovascular Disease in Cancer |
| H11 plant | arXiv API | `plant electrical signals EEG pretrained transfer learning` | 0 |  |
| H11 plant | PubMed API | `plant electrical signals EEG pretrained transfer learning` | 0 |  |
| H11 plant | arXiv API | `plant electrophysiology deep learning stress classification` | 1 | Early Detection of Water Stress by Plant Electrophysiology: Machine Le |
| H11 plant | PubMed API | `plant electrophysiology deep learning stress classification` | 1 | Detecting stress caused by nitrogen deficit using deep learning techni |
| H11 plant | arXiv API | `brain foundation model non-neural signals plants` | 0 |  |
| H11 plant | PubMed API | `brain foundation model non-neural signals plants` | 0 |  |
| H16 volcano | arXiv API | `volcano seismic EEG pretrained model transfer` | 0 |  |
| H16 volcano | PubMed API | `volcano seismic EEG pretrained model transfer` | 0 |  |
| H16 volcano | arXiv API | `volcano-seismic classification transfer learning brain` | 0 |  |
| H16 volcano | PubMed API | `volcano-seismic classification transfer learning brain` | 0 |  |
| H16 volcano | arXiv API | `seismic signals EEG foundation model` | 0 |  |
| H16 volcano | PubMed API | `seismic signals EEG foundation model` | 1 | Driving style modulates earthquake alert responses: EEG and eye-tracki |
| H16 volcano | arXiv API | `volcano seismic deep learning pretrained transfer` | 0 |  |
| H16 volcano | PubMed API | `volcano seismic deep learning pretrained transfer` | 0 |  |
| H21 mouse | arXiv API | `cross-species sleep staging human mouse transfer` | 0 |  |
| H21 mouse | PubMed API | `cross-species sleep staging human mouse transfer` | 0 |  |
| H21 mouse | arXiv API | `human trained sleep scoring applied to mouse EEG` | 0 |  |
| H21 mouse | PubMed API | `human trained sleep scoring applied to mouse EEG` | 1 | Somnus, a tunable, open-source platform for automated EEG sleep scorin |
| H21 mouse | arXiv API | `zero-shot sleep staging rodent` | 0 |  |
| H21 mouse | PubMed API | `zero-shot sleep staging rodent` | 0 |  |
| H21 mouse | arXiv API | `EEG foundation model mouse sleep` | 0 |  |
| H21 mouse | PubMed API | `EEG foundation model mouse sleep` | 51 | Hypothalamic Orexin Neurons Modulate Sleep-Wake States and Seizure Bur // Role of gamma-aminobutyric acid-ergic neurons in the thalamic reticula |
| H12 fungi | arXiv API | `fungal electrical spiking machine learning classification` | 0 |  |
| H12 fungi | PubMed API | `fungal electrical spiking machine learning classification` | 1 | Fast Viral Diagnostics: FTIR-Based Identification, Strain-Typing, and  |
| H12 fungi | arXiv API | `mycelium electrical activity deep learning` | 0 |  |
| H12 fungi | PubMed API | `mycelium electrical activity deep learning` | 0 |  |
| H12 fungi | arXiv API | `fungi electrophysiology EEG model` | 0 |  |
| H12 fungi | PubMed API | `fungi electrophysiology EEG model` | 3 | Non-invasive central nervous system assessment of a porcine model of n // Shell microelectrode arrays (MEAs) for brain organoids. |
| H17 eruption seizure | arXiv API | `seizure detection algorithm volcano eruption` | 0 |  |
| H17 eruption seizure | PubMed API | `seizure detection algorithm volcano eruption` | 0 |  |
| H17 eruption seizure | arXiv API | `epileptic seizure earthquake analogy forecasting` | 0 |  |
| H17 eruption seizure | PubMed API | `epileptic seizure earthquake analogy forecasting` | 0 |  |
| H17 eruption seizure | arXiv API | `seizure prediction method seismology` | 0 |  |
| H17 eruption seizure | PubMed API | `seizure prediction method seismology` | 0 |  |
| H52 noise | arXiv API | `EEG foundation model noise input embedding` | 0 |  |
| H52 noise | PubMed API | `EEG foundation model noise input embedding` | 1 | On-Chip Mental Stress Detection: Integrating a Wearable Behind-The-Ear |
| H52 noise | arXiv API | `EEG foundation model out-of-distribution artifact embeddings` | 0 |  |
| H52 noise | PubMed API | `EEG foundation model out-of-distribution artifact embeddings` | 0 |  |
| H6 ECG | arXiv API | `EEG foundation model ECG transfer` | 6 | Finetuning and Quantization of EEG-Based Foundational BioSignal Models // SleepXA: Composing Pretrained Neural and Cardiac Foundation Models for |
| H6 ECG | PubMed API | `EEG foundation model ECG transfer` | 4 | PEDOT:PSS-Based OECT Common-Source Amplifiers for Electrophysiological // Finetuning and Quantization of EEG-Based Foundational BioSignal Models |
| H6 ECG | arXiv API | `EEG pretrained model electrocardiogram classification` | 1 | Leveraging Foundational Models and Simple Fusion for Multi-modal Physi |
| H6 ECG | PubMed API | `EEG pretrained model electrocardiogram classification` | 3 | An automated ECG-based deep learning for the early-stage identificatio // Highly Efficient Back-End-of-Line Compatible Flexible Si-Based Optical |
| H22 bird | arXiv API | `bird sleep EEG automated scoring deep learning` | 0 |  |
| H22 bird | PubMed API | `bird sleep EEG automated scoring deep learning` | 0 |  |
| H22 bird | arXiv API | `avian sleep staging transfer human` | 0 |  |
| H22 bird | PubMed API | `avian sleep staging transfer human` | 0 |  |
| H60 mains | arXiv API | `EEG power line frequency site confound deep learning` | 0 |  |
| H60 mains | PubMed API | `EEG power line frequency site confound deep learning` | 0 |  |
| H60 mains | arXiv API | `EEG dataset site leakage line noise foundation model` | 0 |  |
| H60 mains | PubMed API | `EEG dataset site leakage line noise foundation model` | 0 |  |
| H25 macaque | arXiv API | `human EEG anesthesia classifier macaque ECoG` | 0 |  |
| H25 macaque | PubMed API | `human EEG anesthesia classifier macaque ECoG` | 0 |  |
| H25 macaque | arXiv API | `cross-species anesthesia depth transfer human monkey` | 0 |  |
| H25 macaque | PubMed API | `cross-species anesthesia depth transfer human monkey` | 0 |  |