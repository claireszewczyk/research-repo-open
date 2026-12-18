# Lessons from 61 tests and one audit of a brain foundation model on unusual signals (v7)

These are the lessons that cut across the tests. Each one names the tests it comes from, so you can check the numbers in the registry.

## 00. The fMRI result replicated, with a new main threat. The retrieval lanes are closed.

- **fMRI task decoding replicated in 2 of 3 other labs, but only across separate runs.** In three non-AOMIC labs on native CIFTI data (F2-CIFTI), adding frozen UBM-small to the best handcrafted baseline raised held-out-subject task decoding by +0.085 and +0.078 in two labs, and survived a full 379-parcel time-resolved baseline. The third lab (three memory tasks with identical timing) was null. The catch is that the gain exists only when each task was recorded in its own scanner run. In the one within-run test, UBM added nothing, and UBM told apart two runs of the same task better than handcrafted features did (0.66 vs 0.55). So part of the "task" signal may be run-level information. The within-run test (F1) is pending and now decides it.
- **A story-matching test points the same way (F3-STORY).** UBM beat parcels at finding the same story moment in another single person's brain, but failed against the group average, and parcels weighted by inter-subject correlation closed much of the lead. UBM seems to clean up one noisy person's window by weighting the right areas. It doesn't reveal content parcels miss.
- **The EEG retrieval lanes are closed.** S2-RETRIEVAL passed its rule, but S3 and S4 traced its sleep edge to Wake, and on a dataset UBM never saw, a per-file twin matched its eye-state edge (S5-GETZMANN). Each recording file there held one eye state, so file-level electrode properties such as the DC offset identified the label as well as UBM did.

## 00a. When a condition is its own run or file, test within it

Three tests ran into the same trap from different directions. When each class lives in its own recording unit (a scanner run, an EEG file), anything that differs between units can carry the label. That includes drift, run length, DC offset, impedance and position in the session. UBM was better than handcrafted features at picking up those unit-level differences (F2 run identity 0.66 vs 0.55; S5's file twin). An EEG-to-fMRI test (X1-EEG2FMRI) found a related problem. In one dataset heart rate and MRI gradient residue explained over half of UBM's gain.

Before running a test, check whether classes share runs or files. If they don't, add a run- or file-identity twin to the pre-registration and a within-run test, and include physiological (cardiac, gradient) regressors whenever EEG and fMRI are recorded together.

## 00b. Check whether your test data was in the model's pretraining

Several datasets used in this project turned out to be in UBM's own self-supervised pretraining set. That matters most for positive results, because a model can look good on recordings it has already seen.

- In the heard-speech test (W6-SPEECH), UBM matched brain segments to the speech being heard (+0.060, passing every kill test) on ds004408. That dataset is in UBM's pretraining, and its pretraining included a stimulus stream of audio features, so the model may have learned exactly this. On a held-out dataset (ds004718) every method sat at chance, so it couldn't confirm or refute the result.
- In the MEG test (P-A-MEG), both datasets were in pretraining. UBM still added nothing over handcrafted features, so that null is generous to the model.
- The audit (A1-AUDIT) checked the configs released with UBM and NeuralBench's list of 526 pretraining studies. The fMRI and S2 datasets are clean. HMC, the sleep lab used in many tests here, was in pretraining whole, as was ds004362 (EEGMMI motor imagery). Both heard-speech datasets were seen too, including ds004718, which NeuralBench uses for evaluation.
- **The trap.** NeuralBench "secondary" datasets were seen whole during pretraining, with nothing held out. A dataset that appears in NeuralBench's evaluation isn't automatically outside the training data. Anyone testing UBM should check the released configs (`configs/eeg.yaml`, `fmri.yaml`) for every dataset, not just the benchmark's held-out list.
- HMC was repeatedly the one lab where UBM helped a little (W4-ONSET, W5-META, W6-STARVED, W5-ONSET-FU). Since HMC was in pretraining, that pattern may partly reflect exposure rather than anything about the lab, and S3's largest sleep gain was also in HMC. Treat HMC-only gains as unconfirmed.

Before running a foundation-model test, check the model's pretraining list for your dataset ids and study names, and prefer held-out data for any claim of a gain.

## 0. The main lesson: UBM's sleep gains mostly vanish against a tuned baseline, and it fingerprints labs

Sleep staging was the one task where frozen UBM looked useful on its home turf (CHECK-HOMETURF, +0.037 kappa). Five later sleep tests checked that gain properly, and it mostly went away.

- **Against a tuned gradient-boosted model, the gain shrinks to almost nothing.** Across five labs (W5-META), adding UBM-base to a strong handcrafted baseline gave a pooled +0.028 kappa with a confidence interval that includes zero (−0.013 to +0.070). Simply tuning a gradient-boosted model on the same handcrafted features gained +0.064 on its own, and UBM added only +0.008 on top of that. Across labs, UBM plus handcrafted features scored 0.628 against 0.635 for tuned handcrafted features alone (W3-CROSSLAB). Which side comes out ahead depends on the classifier.
- **Whatever UBM adds is local to a lab.** Within one lab it adds about +0.01 to +0.03, and that turns negative when the model is tested in a lab it hasn't seen (W3-CROSSLAB, and W3-MOUSE-LABS in mice).
- **UBM features identify the lab.** They identified the recording lab at 0.90 balanced accuracy in humans (handcrafted 0.78), 0.97 between two labs in the sleep-onset test, and 0.81 in mice. Features that carry this much "which lab" information are a warning sign for any cross-site claim. A dedicated test then asked the opposite question, whether UBM can name the equipment that recorded a dataset it hasn't seen (P-C-SETUP). It can't. Every method recognised datasets it had already seen (0.72 to 0.86), and none beat chance on new ones. The fingerprint is dataset memorisation, and most of it disappears with common-average referencing.
- **The gain that remains is small, real in places and lab-dependent.** It ranged from −0.013 to +0.063 kappa across five labs. Wake-vs-N1 detection gained +0.039 in one lab and +0.010 in another (W4-ONSET). Older and younger adults gained the same, about +0.03 (W4-EDGES). Reading tokens one by one for short events showed real information that band power already has (W5-EVENTS).

Three more tests closed the remaining routes on sleep. A trained attention readout with a lab adversary lost to tuned handcrafted features (−0.042 kappa with the pre-registered combiner, +0.000 with fairer ones), and the adversary didn't reduce lab information at all (W5-POOLHEAD). Light fine-tuning made the encoder better on its own but added only +0.007 across labs, with a confidence interval that includes zero, and left lab identification unchanged (W5-FINETUNE). Stripping the montage down to one channel made UBM less useful, not more (−0.031 and +0.001), and on a real headband it tied (W5-SINGLECH).

A label-starved version (W6-STARVED) added nothing in two new labs and only helped in HMC, the lab where UBM has helped a little all along. A follow-up on sleep onset (W5-ONSET-FU) found the same pattern. HMC repeated its +0.040, while two other labs gained only about +0.01, below the bar and nothing once a tuned gradient-boosted model was the baseline. Few-trial calibration of a brain-computer interface (W6-BCI) tied a standard tangent-space pipeline. Under seven kinds of signal damage UBM was no more robust than handcrafted features, and its one win (missing electrodes) was matched by scrambled weights (W6-ROBUST). Identifying which song a listener was hearing from 8 seconds of EEG was at the floor for every method (W6-MUSIC). Identifying which of 200 unseen objects a person saw lost to a standard linear ERP decoder by 3 to 4 points (W6-THINGS).

For anyone testing a brain foundation model, make the handcrafted baseline strong before comparing. Tune a nonlinear model on it, normalise it per recording, and give it context. Test across labs as well as within one, and report how well the features identify the lab. Most of UBM's apparent advantage in this project came from a weak baseline or from staying inside one lab.

## 1. The home-turf ceiling is low

Before trying a brain model on whales or batteries, check how much it beats simple features on ordinary human EEG. We did this last (CHECK-HOMETURF) and should have done it first.

On six standard tasks, frozen UBM-small with a mean-of-tokens readout beat a strong handcrafted set clearly on one, sleep staging, by 0.037 kappa (0.735 vs 0.698, CI +0.011 to +0.067). It tied on eyes open vs closed, seizure vs non-seizure intracranial EEG, and age. It lost on motor imagery (−0.042 AUC) and the auditory P300 (−0.096 AUC), where it was no better than its own scrambled weights. Adding UBM features on top of handcrafted ones helped a little on three tasks (+0.013 to +0.041).

So the realistic ceiling is a gain of a few hundredths, on tasks that look like sleep staging. That means many states, driven by slow broadband rhythms spread over seconds. The model loses when the answer depends on where on the head something happens or on exact timing inside a second, because averaging the tokens throws that away. Most of our transfer tests tied with handcrafted features, and given this ceiling that was the expected result.

If you run a transfer test anyway, ask "does UBM add to handcrafted features" instead of "does UBM beat them", and use enough independent people, animals or sites to see a gain of 0.02 to 0.04.

A later check (CHECK-READOUT) asked whether the readout was the problem. It reran three past tests with richer readouts (summary statistics, attention pooling over every channel and time slice, a nonlinear probe) and the larger released "base" encoder. No past NULL became a pass. Base was a real but small improvement (sleep N1 AUC 0.855 vs 0.818, and two thirds of the orca gap to handcrafted features closed), so use base as the default encoder and attention pooling as a second arm. The low ceiling belongs to the ideas, not the plumbing.

The ceiling also doesn't rise when labels are scarce, which is where foundation models are supposed to shine (W4-LABEL). With one to four labelled people, adding UBM to handcrafted features changed the score by −0.007, and the gain grew with more labels instead of shrinking.

## 2. Made-up electrode positions can manufacture a result

UBM needs a 3D scalp position for every channel. A plant, a mouse, a seismometer or a worm neuron has no position on a human head, so someone has to invent one.

- In round 2, declaring the mouse electrode at Oz instead of Fp1 moved mouse NREM-vs-wake from 0.42 (below chance) to 0.86, which would have passed as a discovery (R2-38).
- Trained and tested at the same invented position, results moved by up to 0.04. UBM's lead over handcrafted features was only 0.01 to 0.03, so "beats handcrafted" flipped at one position in eight (R3-POSITION).
- Mapping different worm neurons to different electrodes moved results by up to 0.31 (R3-61).
- When training and testing happen in the same domain, the effect can be tiny. Ivy rain moved by 0.004 across eight positions (R1-IVY-POSITION), and earthquake magnitude by under 1% (R3-12).

Any zero-shot or cross-species claim needs a position sweep, reported in full, before anyone believes it.

## 3. Always run the two controls

Every test compared UBM with the same network under scrambled weights (PERM) and with handcrafted features chosen by someone who knows the field (HAND). Without PERM you can't tell whether training on human brains mattered. Without HAND you can't tell whether a fancy model is needed at all. Keep PERM on every readout you try. Richer readouts made scrambled weights "pass" twice in CHECK-READOUT. In several tests the scrambled network did as well as or better than the real one (R1-SEIZ2VOLC, R3-1, W2-1, W2-77, R3-80). In most others HAND matched or beat UBM.

## 4. Name the boring twin before you look

For every idea we wrote down the dullest explanation that would give the same result, and how the test would rule it out. The twins that won are worth knowing.

- Wet electrodes and logger gaps (ivy rain)
- Delta power (mouse sleep)
- Beat-to-beat heart timing (pulse to breathing)
- Charge duration and cycle count (battery health)
- Call duration, pitch and recorder type (orca)
- Loudness and site fingerprint (reef)
- Signal-to-noise ratio (earthquakes)
- Speech and muscle artifact (trance)
- The power spectrum (chaos vs seizure)
- Reward-eating muscle activity (macaque)
- Per-lab amplifier gain (mouse sleep across labs)
- The simulator's lateral push (drowsy driving)
- Feature width, at small numbers of labelled people (label efficiency)

## 5. The preprocessing recipe that held up

The preprocessing check (CHECK-PREPROC) found the built-in UBM processor kept 96 to 100% of the decodable information on every route we used. A few rules came out of it.

- Process each real recording separately. The processor scales the whole recording it's given, so gluing many clips into one recording lets loudness and recorder differences leak into the features. Scaling each window separately cut those leaks by 0.15 to 0.20 AUC.
- Absolute signal size is removed. If level or gain matters, give it to the handcrafted baseline explicitly.
- Keep the mains filter on field recordings. When speeding up or slowing down signals into the EEG band, keep the targets off 50/60 Hz and under 75 Hz (a ×100 slow-down puts 5 and 6 kHz exactly on the mains filter).
- Run the scrambled-weight control under exactly the same preprocessing.
- Don't trust a cross-lab number that changes sign when preprocessing changes slightly. The battery cross-lab score swung by 0.4 from rounding alone.
- The processor needs at least 33 seconds of continuous signal per recording (because of its 0.1 Hz high-pass).

## 5b. Normalise per recording, on both sides

Three wave 3 and 4 tests showed that per-recording or per-person normalisation matters more than the encoder.

- In mouse sleep across labs (W3-MOUSE-LABS), a +0.261 kappa "win" for UBM came from handcrafted features that used raw amplitude and broke in one quiet lab. Z-scoring those features per recording made handcrafted features alone score 0.728, and adding UBM then lowered it to 0.600. UBM's own features identified the lab at 0.81 balanced accuracy. Its extra sleep information was real within a lab (+0.02 to +0.06) and didn't transfer across labs.
- With few labelled people (W4-LABEL), z-scoring handcrafted features per person gained +0.056, far more than adding UBM did.
- Z-scoring UBM embeddings per night helped UBM itself in two new sleep labs (+0.016 and +0.039), but didn't reliably add to normalised handcrafted features (W4-UBMZ).

So give the handcrafted baseline per-recording normalisation by default, z-score UBM embeddings per night or per person using label-free whole-recording statistics, and never use a label-balanced sample to compute those statistics (it inflated every z-scored arm by 0.01 to 0.02).

## 6. Dataset traps

The dataset check (CHECK-DATASETS) found that data problems killed or blocked 3 of 15 tests and bent 7 more, but didn't explain the model's losing record. Almost every trap came from choosing datasets by their title. Run its six-step pre-flight checklist before registering any test. The traps it catches are these.

- Files cut short at upload. The listing size matches, but the file holds less than its header says (ds003029, ds003570).
- Labels kept in a separate file, or written once per sample (ds005207, ds008446).
- An AI-scored label sitting next to the human one (BOAS ds005555 `stage_ai` vs `stage_hum`).
- The same dataset under three ids (ds007823 = ds008082 = ds009198).
- Channel names that don't match the electrode map (BioSemi A1..D32 collides with ear positions A1/A2).
- Each class in its own file, so recording identity carries the label (ds004148 eyes open/closed, ds004770 rest, ds004100 ictal vs interictal).
- A dataset that isn't what the title says. ds003570 "improvisation" is a listening task, and ds003059 and ds006072 are fMRI only.
- Recording gear that tracks the label (orca sample rates, reef site equals label within a country).
- A task design that answers the question before the brain does. In ds004120 and ds004121, 99.7% of lane departures follow a lateral push the driver didn't correct, so push timing alone scores 0.843 (W3-DROWSY). Site T2 of ds004120 and all of ds004121 have a departure every 7 to 15 seconds.
- Too few examples of one class. Pigeon fMRI ds004465 has plenty of NREM but only 79 usable eyes-open wake windows in 4 birds, and its wake is partly triggered by a 90 dB sound every 60 seconds. Its sub-52 ses-01 sleep labels are a byte-for-byte copy of sub-712 ses-03 (W3-PIGEON).

The full list with fixes is in the pre-flight check's `known_bad.md`.

## 7. Hosts that blocked us

Work ran in a cloud container with a filtered network. These hosts refused or needed a sign-up, which shaped which ideas could run.

- physionet.org (Sleep-EDF, CHB-MIT, EEGMMI and more)
- zenodo.org ("unusual traffic", which blocked the DMT EEG set and round 1 reruns until data was copied in by hand)
- figshare.com, osf.io, data.mendeley.com, dataverse.harvard.edu
- openneuro.org website and API (the S3 bucket worked)
- bnci-horizon-2020.eu, bbci.de, nemar.org, the TUH EEG corpus (registration)
- eegdash.org, ncbi.nlm.nih.gov, f1000research.com, mdpi.com
- download.pytorch.org (PyTorch installed from PyPI instead)
- kaggle.com, xeno-canto, IEEE DataPort (registration)
- One OpenNeuro dataset (ds008427, gamelan) lists files on S3 but returns 403 for them

What worked was OpenNeuro's S3 bucket, Hugging Face (with an anonymous rate limit around 6,000 files), PyPI and GitHub. Third-party Hugging Face mirrors of blocked hosts were used only after explicit approval, and one of them turned out to duplicate an OpenNeuro set.

## 8. Licence findings

- The UBM code is MIT. The released weights (xtiny, tiny, small, base) are CC BY-NC 4.0, so everything that depends on them is non-commercial research. Cite Banville et al. 2026 and say what you changed. Don't re-upload the weights; link to Meta's Hugging Face repos.
- The released weights are encoder only. The decoder and the stimulus-prediction head aren't released, which ruled out every "run the model backwards" idea.
- The model card lists clinical diagnosis and inferring traits or mental states of individuals as out of scope. We followed that.
- Most OpenNeuro data is CC0, but 151 of 784 OpenNeuro datasets surveyed had no licence field. OpenNeuro's default is CC0. Confirm before reuse.
- Some Hugging Face mirrors had no licence, contradictory tags, or no-derivatives terms (BCI IV-2a is CC BY-ND 4.0, so derived windows or embeddings shouldn't be redistributed). DORI-Orcasound is CC BY-NC-SA 4.0, so anything derived from it must carry the same terms.
- Every licence we found allowed non-commercial research.
- One test (W5-EVENTS) used a third-party Hugging Face mirror of PhysioNet's CAP Sleep Database, `Emulated-Inc/sci-cap-sleep-microstructure` (ODC-By 1.0), that wasn't on the list of mirrors approved on 16 Dec 2026. The original on physionet.org is blocked here, so the mirror couldn't be checked against it. This is a decision for the project owner before anything derived from it is published.

## 9. Pre-register a power check, too

The pigeon test (W3-PIGEON) hashed a power gate before looking at any brain data. It showed the test had only a 0.12 to 0.27 chance of detecting a realistic +0.02 gain, so the test stopped without comparing a single label. That cost an hour instead of a day, and it's a cheap step to copy.

## 10. Pre-register, and don't move the bar

Every test hashed its plan before downloading the main data. That rule kept three near misses honest. The first earthquake test missed the 0.05 bar at 0.038, and it was called null instead of weak. The retest and final confirmation then showed the effect was real but small. The same rule cut the other way in W3-MOUSE-LABS, where the mechanical call was WEAK but the pre-registered boring twin explained the whole gain, so it was recorded as KILLED. And when CHECK-READOUT made chaos vs seizure (W2-70) look like a pass under the base encoder, that run's own kill tests were applied and it moved to KILLED rather than to a pass.
