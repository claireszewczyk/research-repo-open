# Data and licences

| Item | Source | Licence | Used |
|---|---|---|---|
| QuakeFlow NC waveforms + catalogue | https://huggingface.co/datasets/AI4EPS/quakeflow_nc (waveform_h5/1993-2003, 2005-2006; events.csv) | MIT (dataset card) | P-5..P+3 s windows only; raw files deleted after windowing |
| QuakeFlow SC waveforms + catalogue | https://huggingface.co/datasets/AI4EPS/quakeflow_sc (waveform_h5/2004-2008; events.csv) | MIT (dataset card) | same |
| Universal Brain Model, small/eeg encoder + processor | PyPI `universal-brain` 0.1.1, weights from Hugging Face | CC BY-NC 4.0 | frozen, non-commercial research only |

Citations the dataset cards ask for:
- Northern California Earthquake Data Center (NCEDC), doi:10.7932/NCEDC; UC Berkeley Seismological Laboratory / USGS Northern California Seismic Network.
- Southern California Earthquake Data Center (SCEDC), doi:10.7909/C3WD3xH1; Caltech/USGS Southern California Seismic Network, doi:10.7914/SN/CI.
- Zhu, W. & Beroza, G. C. (2019). PhaseNet: a deep-neural-network-based seismic arrival-time picking method. Geophys. J. Int. 216(1), 261-273.
- Zhu, W. et al. (2022). QuakeFlow: a scalable machine-learning-based earthquake monitoring workflow with cloud computing. Geophys. J. Int. 232(1), 684-693.

No people involved. All hosts used: huggingface.co (downloads, anonymous; Hugging Face showed an anonymous-quota warning but did not block), pypi.org. The PyTorch CPU wheel index (download.pytorch.org) is blocked here, so torch came from PyPI (as in round 2). Nothing else was blocked.

Non-commercial research. No operational early-warning claim is made.
