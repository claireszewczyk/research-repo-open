BLOCKED. We can't fairly test whether frozen UBM, fed pigeon fMRI recast as EEG, separates video-scored NREM from eyes-open wake better than breathing, head motion and other handcrafted BOLD features. The data don't contain enough eyes-open wake.

The scout flagged short NREM bouts as the weakness. NREM turns out to be plentiful (13,813 four-second windows). The scarce class is **wake**:
- Both-eyes-open bouts last a median of 2-10 s.
- 5 of the 15 pigeons have essentially none.
- At the pre-registered design (speed-up ×6, 2-s windows = 12 s of scan, +4 s haemodynamic lag), only **79 wake windows from 31 bouts in 4 pigeons** qualify.

The binding power gate was hashed before it ran (SHA-256 dabb52d7…). It gave power of **0.12 (within-pigeon) and 0.27 (pooled LOPO)** to detect the realistic +0.02 AUC gain, against a 0.80 bar. The smallest detectable gain is about +0.05 to +0.08, which is 2-4× anything UBM showed even on its home turf. No reframing clears the bar: shorter 8-s windows, counting one-eye-open as wake (9 pigeons), or an idealised no-clustering model.

So, as pre-registered, no BOLD was compared with any label, and there is no UBM, HAND or PERM score to report.

Two findings matter for anyone reusing this dataset:
- **Wake here is partly sound-evoked.** Birds were woken by 90 dB sound every 60 s, and eyes-open onsets are phase-locked to that cycle in 3 of 14 sessions.
- **sub-52 ses-01's NREM and REM labels are a byte-for-byte copy of sub-712 ses-03's.**

The pipeline itself works (finite, varying embeddings on a real session), so the block comes from the labels, not the plumbing.
