# Skeptic's demands, boring twins, premortem (written before any task data was downloaded)

## Skeptic's demands

1. **Hold out subjects.** No subject's windows in both train and test. Folds are grouped by subject.
2. **Strong baseline.** HAND gets parcel means and parcel variability, correlation and tangent-space connectivity, per-subject z-scoring (HANDz) and a tuned GBM as well as a tuned logistic regression. UBM has to add to the *best* of these.
3. **PERM on every readout.** The same encoder with each tensor's weights permuted (seed 7), fed exactly the same input and preprocessing.
4. **Same input for both sides.** HAND and UBM read the same cleaned 91k grayordinate matrix (same resampling, detrending and z-scoring). So any gain can't come from UBM seeing better preprocessed data.
5. **Shuffled-label null.** 200 reps of within-subject label shuffling for the gain, as well as a subject-level sign-flip test.
6. **Nuisance controls.** Motion (framewise displacement), global signal and position in run, each as a stand-alone decoder and as extra HAND features. UBM's gain must survive them.
7. **Not driven by a few subjects.** Drop the 10% of subjects contributing most to the gain; the gain must stay positive.
8. **Two datasets, Holm-corrected.**
9. **Ceiling check.** If HAND is near perfect, "UBM adds" can't be shown, and I'll say so rather than report a tie as a finding.

## Boring twins (the dullest explanation for a UBM+HAND gain, and how each is ruled out)

| Twin | Why it could fake a gain | How it is ruled out |
|---|---|---|
| Head motion differs by task (stop-signal and rest move differently) | Motion leaves a spatial signature on BOLD, and a nonlinear encoder could read it better than parcel means | FD-only decoder; HAND+FD baseline; FD gate (low-motion windows only) |
| Global signal / arousal differs by task | A global amplitude shift is task-correlated | GS-only decoder; HAND+GS baseline |
| Position in run / scanner drift | Each class is its own run, so the time since run start is identical within class... but run length and drift shape differ | Position-only decoder; HAND+position baseline |
| Run identity carries the label (each task is a separate run) | Any run-level difference (shim, slice timing) labels the class | Unavoidable for task identity; the within-run emotion-vs-control block test (S4) has no run confound |
| Feature width | Adding 384 dims to a linear model can help or hurt just by dimensionality | PERM+HAND has the same width |
| Resampling artefact (fsaverage5 → fsLR; MNI2009c vs MNI6) | The input is not what UBM saw in pretraining | Affects UBM and PERM equally; cost is a lower UBM score, not a fake gain |
| Same lab and scanner for both datasets | "Replication" across two AOMIC datasets isn't independent | Stated as a limitation; cross-dataset transfer is reported as within-lab |

## Premortem (if this test fails or misleads, what's the most likely reason?)

1. **Ceiling.** Task identity from 20-s whole-brain windows is easy, so HAND may score ≥0.95 and leave no room. Mitigation: the ceiling guard in the preregistration, the within-run block test, and the few-labels test.
2. **Input mismatch.** UBM was pretrained on CIFTI from fMRIPrep/HCP, and my fsaverage5 → fsLR upsampling is smoother than native 32k data. UBM could underperform for that reason alone. This is logged as a limitation, not a reason to rerun with a different pipeline after seeing results.
3. **Encoder size.** I use small rather than base because of CPU time; lessons_v3 says base was slightly better. If the result is a narrow miss, base is the obvious follow-up. This is not a licence to rerun now.
4. **Run-level confound.** If UBM's gain sits only on task identity (each class its own run) and not on within-run blocks, it may be reading run-level artefacts. S4 checks this.
5. **Power.** 36 subjects per dataset can detect roughly a +0.02 balanced-accuracy gain if the per-subject SD of the gain is ≤0.04. A smaller real effect would come out NULL.
6. **Machine restart.** Handled by per-subject checkpoints.
7. **Data trap.** Truncated files or label files out of step with runs. Each file is size-checked against the S3 listing and its TR count against the header, and events are checked to fall inside the run.
