# Deviations from docs/preregistration.md

Each entry was logged **before any result on real data was computed or looked at**, with a UTC time. Times are those of the git commit that first contains the entry (commit e318780, 02:27:37 UTC). The first real subject build started after that commit.

**D0 (02:16, also in prereg section 0). Dataset swap.** ds003838 and ds006848 have no breathing reference, and both come from one lab. Replaced with AOMIC-PIOP1 (ds002785) as primary and ds003592 as second. This was written into the pre-registration itself before any download.

**D1 (logged by 02:27, found in the synthetic dry run). Beat detection minimum spacing.** The pre-registration says `find_peaks(distance=0.33 s, prominence=0.3×SD)`. In the dry run, a synthetic pulse with a diastolic bump at 35% of systolic height was double-counted, which put the IBI-outlier quality rule to work and dropped whole recordings. Changed to: minimum spacing = max(0.33 s, 0.6 × the dominant heart period), with the heart period taken from the Welch peak of the 0.5-8 Hz PPG in 0.6-3 Hz. The prominence rule is unchanged. It applies to every method and dataset (beats feed the quality gate, HAND, HRTWIN, K2 and K3).

**D2 (logged by 02:27). K3 template surrogate gets tiny noise.** The pre-registration says "flat baseline". A pulse train that's exactly zero between pulses can have an interquartile range of 0, which breaks the processor's robust scaling and clipping. Gaussian noise with SD 0.01 (1% of pulse height, seed 0) is added. Implemented in `ppglib.surrogate_template`.

**D3 (logged by 02:27). K5 implementation.** "P1, P2 and P4 re-computed on the strict subset" is implemented as: the main D1 cross-validated predictions, evaluated only on strict-reference segments (no refit).

**D4 (logged by 02:27). Within-subject standardisation in the inner CV.** In the inner CV used to choose alpha, features are standardised with the outer-training-fold statistics, not re-standardised per inner fold. That lets the ridge solutions be cached. The test fold never touches these statistics.

**D5 (logged by 02:27). Compute.** One torch thread per process, 4 processes in parallel (3 processes × 4 threads oversubscribed the CPU). No effect on results.

**D6 (logged after the D1 and D2 CV numbers had appeared in the analysis log; it changes no result).** Four D2 recordings (sub-41, sub-44, sub-45, sub-55) hold only 1,500 samples (about 30-37 s), less than one 32-s segment after resampling. `reference()` crashed on an empty segment list instead of returning zero segments. They fall under the pre-registered exclusion (fewer than 5 kept segments) either way. A guard was added so that `run_all.sh` treats them as dropped. D2 analysed n = 227 of 231 files.
