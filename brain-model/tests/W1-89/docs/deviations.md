# Deviations and clarifications (each logged before the affected result was looked at)

Pre-registration: `docs/preregistration.md`, SHA-256 `88e5e0b5023a920fe26a011e1b0e81277d8ffb036708f8f23bfbd74bc316a6a8`, frozen and committed at 2026-12-16 02:32 UTC.

| # | Logged (UTC) | What | Why | Could it favour the hypothesis? |
|---|---|---|---|---|
| D1 | 02:40 | **ds006437 deep phase when no D_pressed exists.** Some visits have no "D" key press (e.g. sub-001 ses-4 goes I → P). The pre-registered definition ("phase letter in D,P,S,C,L,R,N,B, excluding the first 60 s after D") is applied literally, so in those visits the deep phase starts at P. The code is unchanged: it already did this | The pre-registration text said "from D_pressed + 60 s", which is ambiguous when D is absent | No. The rule follows the code that was frozen in the commit |
| D2 | 02:40 | **Build-time data checks seen before analysis** (not outcomes): ds004572 sub-01 has 416/450 blink-free windows. In ds006437 sub-001, blinks per window are 0.43 in the eyes-open baseline and 0.03 in hypnotherapy | Confirms the eye-state assumptions: ds004572 is eyes-closed throughout, and the ds006437 baseline is eyes-open. The descriptive ds006437 baseline contrast stays labelled as eye-confounded, as pre-registered | No |
| D3 | 02:40 | Lock files were added to the builders so a second worker loop can run in reverse order once the BOAS build frees CPU | Throughput only | No |
| D4 | 02:46 | Builders download a subject's files over 4 parallel streams, plus a forward prefetcher (`code/prefetch_h4572.py`) | Single-stream S3 dropped to about 3 MB/s | No |
| D5 | 03:26 | **ds004572 sub-52 has only trials 1 and 4 on S3** (induction/experience 2 and 3 absent from the listing). The frozen code already requires 4 trials with a 2/2 true/sham split, so sub-52 drops out of P1/P3 and the rest-matched P2. Not a change, just recorded | Data availability | No |
| D6 | 04:20 | **Post-hoc exploratory script** `code/exploratory.py` (E1–E4) was written and run *after* the confirmatory results were seen, to check whether the H3 surprise and the P4 near-miss were UBM-specific. Its outputs are kept separate (`results/exploratory_posthoc.json`) and labelled post-hoc everywhere | Danger-checking unexpected results | It was aimed at weakening, not strengthening, the two results that looked good for UBM, and it did weaken both |
| D7 | 04:20 | Figures (`figures/`) were added after the run. They plot only numbers already in the JSON | Presentation | No |
