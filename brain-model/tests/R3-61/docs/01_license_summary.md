# Licence summary (R3-61)

Checked 2026-12-16 from the hosts' own metadata.

| Item | Source | Licence (as stated by host) | What it allows here |
|---|---|---|---|
| UBM encoder weights, `facebook/universal-brain-small` (commit 06466d9) | Hugging Face model card tag | **CC BY-NC 4.0** | Non-commercial research only, with attribution. This whole run is non-commercial research. No commercial use of any output that depends on the weights. |
| `universal-brain` Python package 0.1.1 | PyPI | per the package (Meta, facebookresearch/universal-brain) | Used unmodified as a library. |
| C. elegans aggregate `qsimeon/celegans_neural_data` (`worm_data_short.parquet`) | Hugging Face dataset card tag | **MIT** (on the aggregate) | Free reuse with notice. The card does not restate the terms of the original sources (Nichols et al. 2017, *Science*; Skora et al. 2018, *Cell Reports*); check those before any publication. Cite both original papers. |
| BOAS sleep dataset, OpenNeuro ds005555 | `dataset_description.json` | **CC0** | No restrictions. Participants gave written informed consent (README). Data are de-identified; recordings are linked to people only by an anonymous pid, used here only to keep a person on one side of the train/test split. |
| ds006695 (robustness copy) | OpenNeuro | CC0 (round 2) | Not used in this run (see 06_results.md). |
| Python libraries (torch, mne, scikit-learn, scipy, pandas, matplotlib) | PyPI | BSD / MIT / similar permissive | Standard use. |

Rules followed: public, consented, de-identified data only; no re-identification; no medical or diagnostic claim (the "sleep stages" assigned to worms are a probe's output, not a diagnosis); CPU only; nothing posted, submitted or shared.
