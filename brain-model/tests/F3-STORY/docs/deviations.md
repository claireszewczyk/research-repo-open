# Deviations log (each entry written before seeing any result it could affect)

## D1 (02:55 UTC, after hashing, before any real retrieval)
- `code/embed_k3.py` and `code/rerun.sh` were written after the hash. embed_k3.py only implements the pre-registered conditional K3 re-run (regress FD, dFD and GS, then re-embed story 1). It isn't used unless K3 triggers. No hashed file was changed.
- The preregistration header says "~03:00 UTC". The hash file's timestamp (02:47 UTC) is the true one.
- The preregistration text lists merlin as 36 people and prettymouth as 40, the counts with transforms on S3. The final n after the mechanical exclusions is reported in results.

## D2 (not a change to the analysis): pretraining overlap check, 2026-12-18 ~05:45Z
At the parent session's request, after the hash and before any real retrieval, I checked whether Narratives was in UBM's pretraining. It was not (see docs/pretraining_overlap.md). Nothing in the analysis changes.

## D3: interim story-1 look and the K3 analysis script, 2026-12-18 ~06:55Z
- **Watcher bug.** My wait-loop's process check matched the parent shell's command line, so it never fired. Prettymouth finished embedding earlier than I noticed. This had no effect on the data.
- **Interim look at story 1.**
  - I ran the frozen analysis.py on story 1 alone with F3_NBOOT=2000 and F3_NSHIFT=200 (results/interim_story1.json).
  - This was done to report progress while merlin embeds, and to see whether K3 would trigger.
  - With one story there is no PCA HAND arm. The final run uses both stories and the pre-registered 10k/1000 resamples, and supersedes this run.
- **K3 triggered on story 1**: the gs_ts and fd_ts shift p were both 0.005.
  - So, as pre-registered, I'm running code/embed_k3.py prettymouth: FD, dFD and GS regressed out of every grayordinate, then re-embedding. It runs at nice 10 so it doesn't slow merlin.
  - code/analysis_k3.py was NOT written before the hash. I wrote it now, after seeing the story-1 interim numbers. It implements the pre-registered rule exactly:
    - rebuild the story-1 primary pairwise cell from cache/feat_k3, with the same frozen selected UBM readout (ubm_time) and the best of the 3 HAND arms;
    - the HAND PCA is fitted on the other stories' normal features, as in the main run;
    - 10k bootstrap resamples and 1000 time-shift reps;
    - K3 fires if the gap is < +0.03.
  - It makes no other choices. The noaud arms aren't rebuilt, which the pre-registration didn't ask for.
- **Pieman (secondary)** will be embedded after K3 if CPU allows.

## D4: exploratory (not in the verdict) parcel-weighted HAND, written ~09:30Z before its results were seen
- **Why.** The interim story-1 run showed HAND restricted to the auditory parcels beating full HAND. So UBM's pairwise edge could just be better parcel weighting.
- **Boring twin, added after the hash.** Each parcel's time course in hand_ts is weighted by that parcel's leave-one-out inter-subject correlation, max(0, ISC). The ISC is computed over the whole run of the OTHER story only. There are two variants:
  - (a) ISC-weighted hand_ts;
  - (b) hand_ts on the top 50 ISC parcels.
- **Comparison.** Pairwise and ISC-average top5 against the frozen UBM arm, with a 10k bootstrap over people.
- This is exploratory only. It cannot change the verdict, but it is reported prominently because it bears on what any gain means.
- Code: code/explore_weighted.py.

## D5: pieman secondary results, plus the D4 weighted-HAND check on pieman (logged before the check was run)
- **Pieman secondary run.** `analysis.py prettymouth merlin pieman` ran after pieman finished embedding. Its output is kept apart in results/results_with_pieman.json. The verdict file results/results.json is the two-story run, unchanged (byte-identical to results/results_verdict_2story.json).
- I've seen the pieman primary numbers. UBM wins pairwise (+0.230) and, unlike the two main stories, also wins the ISC cell (+0.081).
- **Exploratory check, added now.** Because of that ISC win, I'm running the D4 weighted-HAND twins on pieman, with weights from the mean leave-one-out parcel ISC of prettymouth and merlin (pieman's own ISC isn't used). Same two variants, same 10k bootstrap. Code: code/explore_weighted_pieman.py, output results/explore_weighted_pieman.json.
- K3 also triggered on pieman (fd and gs shift p 0.005). I'm not re-embedding pieman with motion and GS regressed out, since pieman is secondary and the pre-registered K3 check is on story 1.
- None of this can change the verdict.
