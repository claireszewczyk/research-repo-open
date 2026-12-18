# R3-12 hypothesis

Source: idea scout/ideas.md rows #12 (P-wave magnitude, NC -> SC), #13 (channel-position artefact) and #20 (depth beyond attenuation); feasibility.md sections 6 and 10. W = 8, T = H.

**Claim.** A frozen human-EEG foundation model (UBM small/eeg), fed only the first 3 s of a P wave plus 5 s of pre-event noise, carries magnitude information that standard early-warning parameters (tau_c, Pd, peak velocity, SNR, distance, depth) do not. A ridge regressor on UBM token means plus HAND beats HAND alone on held-out stations and days in Northern California, and the gain transfers to Southern California.

**Why it's weird.** The encoder never saw a seismogram. Its processor robust-scales every window, removing the absolute level that magnitude mostly is. Any gain would have to come from waveform shape (frequency content, onset sharpness, P coda growth in the first 3 s), which is the physics tau_c tries to capture with one number.

**Boring twins.** (1) Amplitude: magnitude is log amplitude plus distance; robust scaling keeps SNR-like ratios. (2) Distance. (3) Station/site effects. (4) SNR leaking through scaling. (5) Aftershock clustering. (6) Channel-position embedding artefact. Each has a ruling-out test in docs/04_preregistration.md.

**Secondary (#20).** Shallow vs deep is decodable from UBM beyond corner-frequency and attenuation features.
