# Boring twins for #85 and how the design rules each one out

| Twin | What it predicts | How it is ruled out | Strength |
|---|---|---|---|
| **T1. Eye movements during induction** (slow roving eye movements at sedation onset) | REM score up around LOC, not around ROC, with no brain-state change needed | K1: frontal-pole EOG proxy regressed out of every channel. K1b: probe retrained and applied with posterior channels only (C3/C4/O1/O2). K1c: true VEOG/HEOG regression in ds005620. The effect must survive all three. | Control comparison. Weakest point: ds004541 has no EOG channel, so K1 uses a proxy |
| **T2. Time-on-drug / drug concentration / depth** (down and up sit at different depths or concentrations) | Any D-vs-U difference simply tracks depth, opioid co-medication or time on drug | Windows are symmetric (±180 s) around the behavioural events, so responsiveness is matched. K2: comparison at matched SEF95 depth deciles. K2b: time-on-drug at a fixed protocol in ds005620 (descriptive). | Partial. Concentration isn't logged in ds004541, so depth is matched with an EEG index, not with drug level |
| **T3. Emergence movement/EMG** | U looks wake-like, so D > U | K6: unconscious sides only, plus dropping high-gamma windows | Control comparison |
| **T4. "Any readout separates D from U"** | AUC_DU far from 0.5 for meaningless probes | 200-rep shuffled-label null; PERM (scrambled weights) and HAND through the same pipeline; K3 | Direct |
| **T5. Per-recording scaling** | The scaler, fitted on a recording that is mostly anesthesia, distorts one side | K7: crops re-scaled separately | Direct |
