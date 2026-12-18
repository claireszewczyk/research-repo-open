# 05 · Deviations from the pre-registration (hash 7f0f9b1e…cdd58)

Each entry: time (UTC), what changed, why, and whether it was decided before seeing any TMS outcome.

- **D1 (03:31, before any outcome).** BOAS participant IDs are nights, not people (`pid` column: 20 people have 2-4
  nights). TRAIN/GATE were built from the first 50 *distinct people* (`pid`), taking each person's first session in
  numeric order (sub-1 … sub-69), 40 TRAIN + 10 GATE, so no person is in both. Listed in meta/boas_split.tsv.
- **D2 (03:33, before any outcome).** The universal-brain processor band-passes 0.1-75 Hz (FIR), notches, resamples to
  200 Hz and robust-scales **per recording**, and refuses inputs too short for its 0.1-Hz filter. So each continuous
  run (5 channels, 500 Hz, re-referenced, pulse-interpolated) was passed to the processor whole and windows were taken at
  the pre-registered start times; the per-window demean/detrend is applied to HAND features and the amplitude gate only
  (UBM/PERM inputs are high-passed by the processor instead). Consequence: UBM sees amplitude relative to each run's own
  robust scale; rest runs and TMS runs are scaled separately.
- **D3 (03:38, before any outcome).** Time course (descriptive) uses a random 150 IPI-valid pulses per person (seed 4)
  instead of all pulses, to fit the time box (17 windows per pulse).
- **D4 (03:38, before any outcome).** Pre/post/post300 pairs require both windows to pass the ±500 µV amplitude gate
  (a pulse is dropped as a pair). The muscle gate percentile is computed over IPI-valid pulses. The previous IPI of the
  first pulse in a run is its time from recording start.
- **D5 (04:10, after ds002094 outcomes were visible).** code/analysis.py was first run at 04:10 with all ds002094 people
  and 9 of 40 ds008037 people, to debug it. The only code change after that run was excluding in-progress `.tmp.npz`
  files from the file lists. No test, threshold, gate or verdict rule changed. Final run at 04:21 with all people.
- **D6 (note, not a change).** ds008037 sub-005 control has one duplicated pulse event (IPI 0 s). The first copy fails
  the next-IPI ≥ 2.1 s gate and the second is kept, so it counts once.
- **D7 (note).** ds006695 could not be used as planned (3-electrode forehead patch only).
