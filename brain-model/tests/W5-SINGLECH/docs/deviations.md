# Deviations log

Each entry is timestamped. Entries D0–D1 were written before any fit on real features.

- **D0 (09:39 UTC, logged 09:47, before any fit).** The full feature build started about 9 minutes before the pre-registration was hashed. W4 did the same (its D0). The build only computes features; nothing compares features with labels until `analyze.py fit`, which runs after the hash.
- **D1 (09:47 UTC, before any fit). The design was trimmed to the compute budget.**
  - **UBM-small:** only in the single-channel conditions (A_F, A_C, H1), not in B or C. **PERM-base:** not in A_P (Fp2, descriptive).
  - **Features:** computed only for the epochs the analysis needs: the scored epochs, their ±2 neighbours, and the 100 label-free z-statistics epochs. As a result there is no natural-night (all-epoch) kappa, only the W4 stage-balanced kappa.
  - **Why:** the smoke night (Surrey sub-001, 12 h record) took 9 minutes with every epoch and every encoder, which put the full build at about 10 hours.
- **D2 (11:54 UTC, before any BOAS data was built and before any result was seen). BOAS bonus trimmed to H1 only (AF7 alone).**
  - **What changes:** H2 (AF7+AF8) is dropped. The 60 people stay. The BOAS shuffled null gets as many reps as time allows (target 200); the number actually run will be reported.
  - **Why:** the ds007181 build runs at about 5–6 min per night, so the primary build ends around 16:30 UTC. Its null (200 reps) needs about 2 more hours after that.
  - **Effect:** none on the primary or secondary tests, which never use BOAS. Code edits: `DS_SETS` in build.py, `COND_DS` in analyze.py, and the H2 lines in boas_report.py.
- **Note (11:50 UTC).** While checking the speed of the Surrey null, a log line showed individual shuffled-label reps (null deltas around 0). No observed (real-label) result has been computed or looked at.
- **D3 (15:51 UTC). The fit order was changed for speed, and nothing else changed.** Raw-embedding arms (UBM-b, PERM-b and so on) converge slowly on ds007181, up to 23 min per arm. So the arms that the primary, secondary and kill tests need are fitted first (env `W5_ONLY` in analyze.py). The ds007181 null runs next, then every remaining descriptive arm. The probe, folds and arms are unchanged.
  - **Results seen at this point:** the preliminary Surrey-only numbers (15:42 UTC, `results_prelim_surrey/`), after all Surrey fits and its 200-rep null were complete. No ds007181 result had been seen.
- **D4 (16:49 UTC). The ds007181 shuffled-label null was stopped at 3 reps (target 200).**
  - **Cost:** with shuffled labels, the 4,045-dimension probe on about 9,400 training windows converges very slowly. One rep (2 arms × 5 folds) took about 38 min per worker, so 200 reps would need about 40 h on this machine. Surrey's null (200 reps) finished because Surrey is 5 times smaller.
  - **What had been seen when this was decided:** the ds007181 primary point estimate (Δ = −0.031, CI −0.048 to −0.014, at 16:12 UTC). Under the pre-registered rules the primary therefore fails in both datasets: Surrey Holm p ≈ 0.47; ds007181 negative. So no ds007181 null result can change the verdict.
  - **The call:** the CPU goes to the pre-registered descriptive arms and the BOAS bonus instead. The ds007181 null reps that do complete are reported with their count. This misses the "≥ 200 reps" requirement for ds007181. It is met for Surrey.
- **D5 (17:49 UTC). Operational only.** Two ds007181 fit runs overlapped (a stop-gap 3-worker run plus the pipeline's 4-worker run). Memory ran out and the kernel killed one worker of the stop-gap run. That run was stopped. The pipeline run redoes any job whose file is missing. Writes are atomic, so no partial fit file can exist. Nothing analytic changed.
- **D6 (18:23 UTC, after results).** No BOAS shuffled null was run (0 reps; D2 allowed "as many as time allows"). It costs the same as the ds007181 null (D4), and with an observed Δ of +0.002 it could not show anything. The BOAS bonus is descriptive only.
- **D7 (Dec 18, 04:40 UTC, after results).** At the user's go-ahead the ds007181 null was resumed on Dec 17 at 19:48 UTC and reached 11 reps. The cloud container was then reset twice while the session was idle. Each reset killed the run, and no rep finished between 00:30 and 04:30. At about 38 min per 4 reps, the remaining 189 reps need about 30 h of uninterrupted compute, which this environment does not provide. The null is reported with 11 reps (p = 1.0; every rep lies above the observed −0.031). The verdict is unchanged.
