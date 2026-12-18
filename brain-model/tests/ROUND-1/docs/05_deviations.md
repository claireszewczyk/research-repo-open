# Deviations from the pre-registration

Every deviation below was decided **before** the affected outcome was computed. None were chosen after seeing a result.

1. **Mirror padding instead of zero padding for short recordings** (Exp 1b, 2, 3-zero-shot).
   - The official processor refuses recordings under ~34 s, because its 0.1 Hz FIR high-pass filter is 33 s long.
   - Zero padding to 40 s would make most samples zero, which collapses the per-channel robust scaling (median/IQR) and inflates the signal to the ±20 clip.
   - Recordings under 40 s are therefore mirror-padded (`numpy.pad(mode="symmetric")`) to 40 s, centred. Every 8-s window stays centred on the labelled segment or marker.
   - All classes go through identical padding, so the padding can't leak labels.
   - For the volcano data, windows near file edges may include mirrored samples. The same applies to every class.

2. **Shuffled-label null in Exp 1 uses a fixed regularisation strength.** A tuned probe takes ~8 s on ~10k ivy windows, so 200 null repetitions × 4 folds × 5 tasks would have needed ~7 CPU-hours. Each null probe therefore uses the C chosen by the real-label inner CV for that fold. Exp 2 ran the null with full tuning, as pre-registered.

3. **Cluster unit for the ivy bootstrap.** The pre-registration said "resampling groups". With only 4 plants, a bootstrap over plants is degenerate. The ivy cluster bootstrap therefore resamples plant × 12-hour recording files, and per-plant consistency is reported separately (criterion iii).

4. **Neonatal channel-name parsing and per-baby seeds** (Exp 3).
   - Some EDFs label channels "Fp1-REF" rather than "Fp1-Ref". The parser was fixed to strip any reference suffix.
   - Window sampling was switched from one shared random generator to one seeded generator per baby (seed 1000 + baby id), so caching can't change which windows get drawn.
   - Both changes were made before any embedding or probe ran on neonatal data.

5. **Ivy humidity task is imbalanced** (4,583 vs 2,042). Within-month terciles have ties at saturated humidity, so the top bin is smaller. The pre-registered definition was kept unchanged. AUC is insensitive to class imbalance.

6. **Checkpointing after container restarts.** The cloud container restarted twice mid-run, killing long jobs. Exp 1 and Exp 3 were made resumable, with checkpoints per task, per model and per 20 null repetitions. For that, each shuffled-label repetition *i* in Exp 1 now draws from its own generator `default_rng(i)` instead of one shared stream. This changes which permutations are drawn, not how many or how they're drawn. No result had been computed for Exp 1 or Exp 3 when this change was made.
