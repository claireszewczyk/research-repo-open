# Second-site search log

**Searched 10 December 2026.** The goal was every public outdoor plant electrophysiology dataset that has precipitation records, from any species and any sensor.

## Searches run

| # | Where | Query | Result |
|---|---|---|---|
| 1 | Web | public dataset plant electrophysiology outdoor precipitation weather station Zenodo | Found the PhytoNode ivy set (ours) and the Vitis vineyard set (Zenodo 16270285) |
| 2 | Web | PhytoNode Hedera helix dataset outdoor electrophysiology weather 2024 | Only the ivy set and its paper (arXiv 2506.23872) |
| 3 | Web | open dataset tree or crop electrophysiology field recordings with rainfall data (figshare, Dryad, Mendeley) | Nothing that combines plant electrophysiology with rain |
| 4 | Web | "plant electrophysiology" or "plant electrical signals" dataset outdoor field rain or precipitation | Only PhytoNode, plus non-plant rain-sensing sets |
| 5–14 | Zenodo API | plant electrophysiology rain · plant electrome weather · phytosensing outdoor · plant electrical potential precipitation · tree electrical potential · electrome forecast · PhytoNode · WatchPlant · plant bioelectric field · plant electrophysiology outdoor | Candidates checked below |

Figshare and Dryad were covered only through web search. Mendeley Data (data.mendeley.com) is blocked from this container, so datasets hosted only there could have been missed.

## Candidates and decisions

| Dataset | Outdoor? | Rain record? | License | Decision |
|---|---|---|---|---|
| PhytoNode ivy, Buss, Aust and Hamann 2025 (Zenodo 15095523) | Yes, Konstanz botanical garden | Yes, 10-min station about 20 m away | CC BY 4.0 | This is the original site |
| **Vitis vinifera electrome**, Chiolerio, Taranto and Brandino 2025 (Zenodo 16270285; Biomimetics 10(9):636) | Yes, a vineyard ("Adorno – Cascina" station, Italy) | Yes, hourly rain gauge, plus measured leaf wetness | CC BY 4.0 | **Used as the second site** |
| **Phyclops ConiferC sample** (Zenodo 10557078) | Yes, a wild conifer | Hand-written rain notes only. The 72 h of signal hold one or two noted showers | CC BY 4.0 | Used descriptively, too small to test |
| PhytoNode Upgraded, Buss et al. 2024 (Zenodo 11400865) | Urban node experiments | Its record names no rain variable | CC BY 4.0 | Not used. The description mentions gases, leaf temperature and day/night, not rain |
| PhytoNodes stimulus classification, Buss et al. 2022 (Zenodo 6618131) | No, lab stimuli (wind, temperature, light) | No | CC BY 4.0 | Not eligible |
| Stimulus classification, potential and impedance, Buss et al. 2022 (Zenodo 7126105) | No, lab | No | CC BY 4.0 | Not eligible |
| Madariaga et al. 2024 response library | No, lab stimuli | No | CC BY 4.0 | Already used (P5), not eligible |
| Bombadil corpora, Kirk et al. 2026 (arXiv 2610.26597) | Yes, orchards, forests and greenhouses | Not stated | Not stated as public | Not available |
| Early detection of water stress (Zenodo 18873965) | Irrigation study, anonymous record | The record has only a setup image | CC BY 4.0 | No usable data files |

**Conclusion.** The vineyard set is the only public dataset I found that has outdoor plant electrophysiology and a rain gauge, apart from the original ivy set. The conifer sample gives one more uncontrolled look.

One gap matters for interpreting the vineyard result. The vineyard paper says its recordings include healthy vines, infected vines, recovering vines and dead stumps. I couldn't read which logger channel is which (the full text is on mdpi.com, which is blocked here), so the per-channel results can't yet be matched to living or dead plants. The email draft to the vineyard authors' counterparts and the next-experiments list both cover this.
