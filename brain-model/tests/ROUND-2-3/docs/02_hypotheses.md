# 150 hypotheses for round 2 of Universal Brain Model (UBM) discovery

Generated from `code/hypotheses.py`; this file is rendered from that data, so the counts below are computed, not typed.

**Scoring.** W = weirdness 1-10 (cut under 7). T = testability on public data reachable from this environment, CPU only, encoder-only weights: H = labelled public data on a reachable host and a frozen-encoder probe answers it; M = data thin, labels weak, or host refusing today; L = no suitable public data or needs unreleased parts. Who = who benefits.

**Boring twin.** The most likely dull explanation that would give the same result. Twin rule Y = the test design can rule it out with public data; N = it can't, and the idea is cut. This is the step that would have killed ivy rain (twin: wet electrodes; no public dummy-electrode run).

**Second dataset.** An independent dataset from a different lab, site, species group or device. No second dataset, no top 10 (ideas stay alive but ineligible). Ideas whose only second dataset sits on a host blocked here (PhysioNet, Zenodo today, figshare) are marked ineligible too.

## A1: Flip the direction (kept from round 1)

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | Probe from frozen fMRI tokens to DINOv2 features, inverted as image search, finds images that drive a given ROI faster than localizers | 6 | L | neurosurgery planning | search just returns high-contrast faces/scenes any saliency model picks | N: needs unreleased stimulus head; no ROI-specific ground truth public | none | cut: W<7 |
| 2 | Page-turner passages predict higher language-network token variance than skimmed passages | 7 | L | readers, writers | passage length and word frequency drive variance | N: no text-to-brain head released | none | cut: boring twin can't be ruled out on public data |
| 3 | Lullabies from 30 cultures converge on one predicted sleep-onset token pattern | 9 | L | infants, insomniacs | lullabies are slow and quiet; tempo alone converges | N: needs a stimulus-to-brain head that isn't released | none | cut: boring twin can't be ruled out on public data |
| 4 | Predicted brain response to city soundscapes ranks neighbourhoods like cortisol surveys | 8 | L | urban residents | loudness tracks both | N: no audio-to-EEG head; no paired cortisol data | none | cut: boring twin can't be ruled out on public data |
| 5 | Commercially successful jingles sit closer to UBM's stimulus subspace | 7 | L | consumers | popular jingles are louder and more compressed | N: stimulus subspace is in the unreleased head | none | cut: boring twin can't be ruled out on public data |
| 6 | A probe trained on EEG during movie watching can rank which movie scenes were cut from the final edit | 9 | L | film editors | cut scenes are shorter / lower production quality | N: no public deleted-scene EEG | none | cut: boring twin can't be ruled out on public data |
| 7 | Running the EEG probe backwards (gradient ascent on input) produces waveforms that resemble textbook sleep spindles when optimising for N2 | 8 | M | methods, teaching | any smooth optimisation produces 12-14 Hz bursts because the probe weights a band | Y: compare to the same ascent on PERM and HAND-trained probes; spindle-likeness must exceed both | Sleep-EDF (PhysioNet, blocked) / ds006695 | survives, not top-10 eligible (no usable second dataset or T=L) |
| 8 | Optimising an input to maximise 'wake' gives alpha-like 10 Hz oscillations at occipital positions only | 7 | M | methods | band-power prior, not a learned map | Y: PERM ascent and channel-position shuffle | ds006695 + MSSV | survives, top-10 eligible |
| 9 | The input that maximises a mouse-trained REM probe looks like human sawtooth waves | 9 | M | comparative sleep | theta bias from 128 Hz sampling | Y: PERM ascent; compare to human-REM-optimised input | MSSV vs ds006695 | survives, top-10 eligible |

## A2: Non-brain human signals (kept)

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 10 | ECG through the EEG input layer gives arrhythmia features as good as an ECG-specific model's | 7 | M | low-resource cardiology | heart rate alone separates classes | Y: HAND with RR-interval features | PTB-XL (PhysioNet, blocked) | survives, not top-10 eligible (no usable second dataset or T=L) |
| 11 | Surface EMG read as EEG decodes gestures better than scrambled UBM | 6 | H | amputees | EMG amplitude envelope | Y: HAND envelope features | NinaPro (blocked host) | cut: W<7 |
| 12 | Fetal ECG from maternal abdomen lands near infant EEG in embedding space | 8 | L | expectant mothers | both are fast low-amplitude rhythms; any spectrum matcher agrees | N: no public infant EEG on the same scale/device to anchor; ethics of fetal claims | none | cut: boring twin can't be ruled out on public data |
| 13 | Sign-language mocap trajectories as channels separate signs better than random init | 9 | M | deaf signers | trajectory speed/extent features | Y: HAND kinematics | How2Sign (host?) | survives, not top-10 eligible (no usable second dataset or T=L) |
| 14 | Speech audio split into pseudo-channels reads as auditory-cortex-like responses | 8 | L | mechanistic | envelope coupling is generic | N: needs w2v head (unreleased) | none | cut: boring twin can't be ruled out on public data |
| 15 | Pupil-diameter traces (resampled) fed as EEG separate rest from task in held-out people | 7 | H | attention research | task changes pupil mean; HAND variance does it | Y: HAND + per-subject AUC | ds003838 vs ds008302 (two labs) | survives, not top-10 eligible (no usable second dataset or T=L) |
| 16 | Eye-tracker gaze traces read as EEG separate reading from scene viewing | 7 | M | dyslexia research | saccade rate | Y: HAND saccade count | ds008302 vs ds003838 | survives, top-10 eligible |
| 17 | PPG (finger pulse) read as EEG predicts breathing rate better than scrambled weights | 7 | H | wearables | respiratory sinus arrhythmia visible in simple spectra | Y: HAND + PERM | ds003838 vs ds006848 | survives, top-10 eligible |
| 18 | Accelerometer streams from head-mounted EEG rigs, read as EEG, tell rest from movement better than HAND | 6 | H | mobile EEG | variance | Y: HAND | ds008427 vs ds006269 | cut: W<7 |
| 127 | Respiration belts read as EEG stage sleep as well as EEG does | 8 | M | home sleep tests | breathing rate slows in NREM | Y: HAND breathing rate | ds005185 PSG + ds006695 (no belt) -- only one set has belts | survives, not top-10 eligible (no usable second dataset or T=L) |

## A3: Organisms without brains, minus plants (kept, plants retired)

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 19 | Fungal mycelium spike trains cluster by stimulus in UBM space more than in raw-feature space | 10 | M | fungal-computing research | electrode drift and humidity dominate fungal recordings | N: only one public lab (Adamatzky) with no environmental log; drift can't be separated | none | cut: boring twin can't be ruled out on public data |
| 20 | Slime-mould oscillations look seizure-like before it abandons food | 10 | L | none | any rhythm change scores as a transition | N: no public labelled Physarum electrophysiology | none | cut: boring twin can't be ruled out on public data |
| 21 | Jellyfish nerve-net recordings land closer to brain than plant recordings (embedding phylogeny) | 9 | L | comparative biology | sampling rate and electrode type differ by organism | N: no public cnidarian electrophysiology with matched recording | none | cut: boring twin can't be ruled out on public data |
| 22 | Venus flytrap action potentials are classified as 'spikes' by a human interictal-spike probe | 9 | M | plant physiology | any sharp transient is a spike | N: the twin is the claim itself; no non-transient control possible | none | cut: boring twin can't be ruled out on public data |
| 23 | Sponge contraction recordings show sleep-like slow cycles to a human sleep probe | 10 | L | evolution of sleep | slow drift | N: no public data | none | cut: boring twin can't be ruled out on public data |
| 24 | Bacterial biofilm potassium waves (imaged as time series) read as travelling waves by UBM | 9 | L | microbiology | imaging frame rate artefacts | N: imaging data, not electrodes; no public set in this format | none | cut: boring twin can't be ruled out on public data |
| 25 | Hydra (no brain) shows a sleep-like state to the human sleep probe | 10 | L | evolution of sleep | contraction artefacts | N: no public Hydra electrophysiology | none | cut: boring twin can't be ruled out on public data |
| 26 | Cardiomyocyte organoid field potentials score as 'awake' and neural organoids as 'NREM' | 9 | L | organoid research | beat rate | N: no public paired organoid MEA set in reachable hosts | none | cut: boring twin can't be ruled out on public data |
| 27 | Brain organoid MEA recordings embed nearer preterm-infant EEG than adult EEG | 9 | L | organoid ethics | burst-suppression pattern in both | N: no public preterm EEG reachable; MEA sets on blocked hosts | none | cut: boring twin can't be ruled out on public data |

## A4: Earth and machines, minus volcano event classes and seizure-to-volcano (kept, those retired)

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 28 | Human seizure probe fires before power-grid blackouts | 10 | M | grid operators | frequency excursions are just large deviations | N: blackouts are rare and each is unique; cannot separate from any variance detector | none | cut: boring twin can't be ruled out on public data |
| 29 | Jet-engine vibration read as EEG separates faulty from healthy engines better than random init | 8 | M | aviation safety | fault spectral peaks | Y: HAND spectral peaks | NASA bearing / CWRU (two labs; NASA host?) | survives, not top-10 eligible (no usable second dataset or T=L) |
| 30 | Lithium cell voltage curves read as EEG predict state of health across labs better than scrambled weights | 9 | H | second-life batteries | discharge duration (file length) encodes capacity | Y: fixed-length windows in a fixed voltage band; HAND with duration | bsebench HUST vs Aalborg vs HNEI on Hugging Face | survives, top-10 eligible |
| 31 | Earthquake vs quarry blast discrimination with a human-brain encoder | 8 | M | seismology | blasts occur in daytime; time-of-day leaks | Y: daytime-only test; HAND | two regional catalogues (hosts unclear) | survives, not top-10 eligible (no usable second dataset or T=L) |
| 32 | Glacier calving seismograms look 'pre-ictal' to a human seizure probe | 10 | L | glaciology | tidal cycles | N: no labelled public calving seismic set reachable | none | cut: boring twin can't be ruled out on public data |
| 33 | Bridge strain-gauge records separate heavy-truck from car crossings better than random init | 7 | M | infrastructure | amplitude | Y: HAND amplitude | two bridge SHM datasets (hosts unclear) | survives, not top-10 eligible (no usable second dataset or T=L) |
| 34 | Ocean-bottom pressure recorders detect tsunami onset like a seizure probe | 10 | L | coastal communities | any step detector | N: very few events | none | cut: boring twin can't be ruled out on public data |
| 35 | Wind-turbine SCADA vibration read as EEG gives earlier fault warning than HAND | 8 | M | wind farms | temperature drift | Y: HAND + season holdout | two operators (hosts unclear) | survives, not top-10 eligible (no usable second dataset or T=L) |
| 36 | Solar-wind magnetometer records look like EEG spindles before geomagnetic storms | 9 | M | satellite operators | storms follow coronal mass ejections; any variance detector | N: storm labels derive from the same magnetometers (circular) | none | cut: boring twin can't be ruled out on public data |
| 37 | Stock order-book mid-price read as EEG has a 'seizure' axis before flash crashes | 9 | L | none | volatility | N: few public flash crashes; licensing | none | cut: boring twin can't be ruled out on public data |

## A5: Other species (kept)

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 38 | A human-trained sleep probe on frozen UBM features scores mouse wake/NREM/REM zero-shot, with no mouse labels, better than scrambled weights and handcrafted features | 8 | H | lab mice (fewer scoring hours), 3Rs | delta power and movement artefacts separate sleep from wake for any detector; per-recording scaling leaks sleep fraction | Y: HAND and delta-only twins trained on the same humans; low-EMG quiet-wake test; per-mouse AUC; leave-one-lab-out | MSSV 5 labs (ds006366) + Syngap rats with accelerometers (ds006269) | survives, top-10 eligible |
| 39 | Same zero-shot transfer works for birds (pigeon/owl) | 9 | L | avian research | birds' short REM bouts | N: no public labelled bird sleep EEG on reachable hosts | none | cut: boring twin can't be ruled out on public data |
| 40 | Dog sleep EEG maps to human stages via UBM better than band power | 8 | L | dogs | delta power | Y: HAND | none reachable (family-dog sets not public) | survives, not top-10 eligible (no usable second dataset or T=L) |
| 41 | Octopus 'active sleep' LFP lands near human REM | 10 | L | cephalopod welfare | colour-change motion artefacts | N: no public octopus LFP | none | cut: boring twin can't be ruled out on public data |
| 42 | Human anesthesia probe separates propofol from awake macaque ECoG with no macaque labels | 8 | M | veterinary anesthesia | anesthesia raises delta | Y: HAND delta | Neurotycho (licence unclear) + pig ds003380 | survives, not top-10 eligible (no usable second dataset or T=L) |
| 43 | UBM embeddings rank species' EEG by evolutionary distance without labels | 9 | M | comparative neuroscience | sampling rate and electrode type differ by species | N: species is perfectly confounded with lab and device in public data | none | cut: boring twin can't be ruled out on public data |
| 44 | Human seizure probe flags kainate-mouse seizures zero-shot | 7 | M | lab animal welfare | seizures are huge amplitude | Y: HAND amplitude | two rodent epilepsy sets (hosts blocked) | survives, not top-10 eligible (no usable second dataset or T=L) |
| 45 | Pig EEG under graded ischemia moves along the human sleep-depth axis | 9 | M | veterinary anesthesia | amplitude falls with ischemia | Y: HAND amplitude, within-pig AUC | ds003380 only; no second pig set | survives, not top-10 eligible (no usable second dataset or T=L) |
| 46 | Mouse REM is read as human wake (not human REM) by the zero-shot probe: 'mice dream awake' | 9 | H | comparative sleep | rodent REM is theta-dominated; any spectral model calls it wake | Y: HAND confusion matrix comparison; the twin predicts the same confusion so the test is whether UBM differs | MSSV labs + ds006269 | survives, top-10 eligible |
| 47 | Syngap1 heterozygous rats look 'younger' on UBM's human age axis | 8 | M | neurodevelopmental research | genotype confounded with session order | Y: session-matched comparison | ds006269 only | survives, not top-10 eligible (no usable second dataset or T=L) |
| 48 | Human interictal spike probe flags rat spike-wave discharges zero-shot | 8 | M | epilepsy models | amplitude | Y: HAND | none reachable | survives, not top-10 eligible (no usable second dataset or T=L) |
| 128 | Zero-shot human probe separates mouse dark-phase from light-phase EEG | 7 | H | lab mice | light phase = more sleep | N: the twin is the label | none | cut: boring twin can't be ruled out on public data |
| 129 | Bat resting-state fMRI embeds nearer human than mouse fMRI | 9 | M | comparative biology | scanner field strength | N: species confounded with scanner | none | cut: boring twin can't be ruled out on public data |
| 130 | Mouse sleep spindles detected zero-shot by a human-spindle probe | 8 | M | sleep research | sigma power | Y: HAND sigma | MSSV (no spindle labels) -- labels missing | survives, not top-10 eligible (no usable second dataset or T=L) |
| 131 | Human probe distinguishes HET vs WT Syngap rats | 7 | M | neurodevelopment | session effects | Y: session-matched | ds006269 only | survives, not top-10 eligible (no usable second dataset or T=L) |
| 150 | Mouse wake with whisking vs quiet wake split by the human probe's 'REM' score | 8 | M | rodent research | EMG | Y: EMG-gated | MSSV (EMG) + ds006269 (accelerometer) | survives, top-10 eligible |

## A6: Ages (kept)

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 49 | Neonatal EEG embeddings sit closer to adult REM than adult wake | 8 | M | neonatal ICU | both are low-amplitude mixed-frequency | Y: HAND distance | neonatal Helsinki set (Zenodo, refusing) + another NICU set (blocked) | survives, not top-10 eligible (no usable second dataset or T=L) |
| 50 | 90-year-olds land closer to children than to 60-year-olds | 7 | M | elderly | device generation differs by age cohort | N: age is confounded with recording site in every public cohort | none | cut: boring twin can't be ruled out on public data |
| 51 | Preterm 'brain age' tracks post-menstrual age | 6 | M | preterm infants | recording duration | Y: HAND | blocked hosts | cut: W<7 |
| 52 | Child-vs-adult fMRI decoding relies on head motion | 5 | H | methods | motion | Y: motion regressors | many | cut: W<7 |
| 53 | Teen embeddings change more over one night than adults' | 7 | L | teens | electrode drift over the night | N: no public teen+adult overnight set | none | cut: boring twin can't be ruled out on public data |
| 54 | Infant resting EEG in the first year moves along the adult sleep-depth axis with age | 8 | M | paediatrics | head size scales amplitude | Y: per-recording scaling + HAND | ds004577 + ds004635 (two labs) | survives, not top-10 eligible (no usable second dataset or T=L) |
| 55 | Older adults' awake EEG reads as 'drowsier' to a sleep probe than young adults' awake EEG | 7 | M | ageing research | alpha slowing with age, any spectral model | Y: HAND | ds003690 + ds006466 | survives, top-10 eligible |
| 56 | The model's age axis learned on humans reads old mice as 'older' than young mice | 9 | L | ageing research | weight/skull thickness | N: no public mouse set with ages spanning lifespan on reachable hosts | none | cut: boring twin can't be ruled out on public data |
| 132 | Infant 'brain age' on UBM's axis tracks month of life better than spectral slope | 7 | M | paediatrics | head growth | Y: HAND slope | ds004577 + ds005106 | survives, top-10 eligible |

## A7: Languages (kept)

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 57 | Le Petit Prince fMRI trajectories align across languages at story events | 6 | H | none | story events are acoustically marked | Y: acoustic regressors | OpenNeuro LPP | cut: W<7 |
| 58 | Tonal-language listeners have music embeddings closer to speech | 8 | M | language learners | site/device differs between tonal and non-tonal cohorts | N: no public set recorded tonal and non-tonal listeners on one rig | none | cut: boring twin can't be ruled out on public data |
| 59 | Whistled languages processed like speech, not music | 9 | L | endangered-language communities | pitch contour | N: no public data | none | cut: boring twin can't be ruled out on public data |
| 60 | Word-decoding probe in one language decodes rhyme in an unknown language | 7 | L | none | syllable rate | N: no public dataset | none | cut: boring twin can't be ruled out on public data |
| 61 | Bilinguals' REM embeddings drift toward their dream language | 9 | L | bilinguals | private mental content | N: dream-content inference about identifiable people is off-limits | none | cut: boring twin can't be ruled out on public data |
| 62 | Chinese vs English reading EEG separate by script complexity on UBM's visual axis | 7 | M | literacy research | stimulus luminance | Y: luminance-matched trials | ds008878 + another reading set | survives, not top-10 eligible (no usable second dataset or T=L) |

## A8: Two brains (kept)

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 63 | Hyperscanning: UBM synchrony separates real from pseudo dyads more than raw HbO synchrony | 6 | H | none | shared task timing | Y: pseudo-dyads with same timing | fNIRS sets | cut: W<7 |
| 64 | Younger partner's embedding leads the older's | 7 | M | intergenerational programmes | role assignment | N: no public cross-generation hyperscan | none | cut: boring twin can't be ruled out on public data |
| 65 | Strangers watching the same movie years apart are more 'synchronous' than family members | 8 | M | none | stimulus-locked artefacts (luminance flashes) | Y: luminance-regressed synchrony | two movie-EEG sets | survives, not top-10 eligible (no usable second dataset or T=L) |
| 66 | Musician duet embeddings synchronise before shared notes | 7 | L | musicians | sound onset artefacts | N: no public duet EEG with note timing | none | cut: boring twin can't be ruled out on public data |
| 67 | Therapist-client synchrony predicts session ratings | 6 | L | therapy clients | session length | N: no public data; private ratings | none | cut: W<7 |
| 68 | EEG hyperscanning during joint drumming: the follower's embedding is predictable from the leader's 200 ms earlier | 7 | H | music education | shared metronome | Y: metronome-matched pseudo-pairs | ds008322 only | survives, not top-10 eligible (no usable second dataset or T=L) |
| 69 | Gamelan dancers' mobile EEG embeddings synchronise more in performance than rehearsal | 8 | M | performing arts | more movement in performance | Y: movement-matched windows via accelerometers | ds008427 only | survives, not top-10 eligible (no usable second dataset or T=L) |

## A9: Art (kept)

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 70 | Forgeries vs originals give separable fMRI embeddings | 7 | L | museums | image differences | N: no public data | none | cut: boring twin can't be ruled out on public data |
| 71 | Paintings by children vs adults decoded from viewers' fMRI better than from images | 8 | L | art therapy | image statistics | N: no public data | none | cut: boring twin can't be ruled out on public data |
| 72 | 'Chills' music pushes MEG embeddings toward the seizure region | 9 | L | none | muscle artefact from goosebumps/shivers | N: no public chills MEG | none | cut: boring twin can't be ruled out on public data |
| 73 | Abstract art viewing embeds closer to sleep than figurative | 8 | L | none | fixation patterns | N: no public data | none | cut: boring twin can't be ruled out on public data |
| 74 | Poetry vs prose separate on the music-vs-speech axis | 6 | M | none | prosody | Y: acoustic match | fMRI sets | cut: W<7 |
| 75 | Music-genre EEG (MUSIN-G) is decodable by a probe trained only on a different lab's music-emotion EEG | 7 | M | music therapy | tempo-locked artefacts | Y: tempo-matched | ds003774 + ds008701 | survives, top-10 eligible |
| 76 | Gamelan improvisation vs composed passages separate in performers' embeddings | 8 | M | ethnomusicology | movement | Y: accelerometer-matched | ds008427 + ds003570 | survives, top-10 eligible |

## A10: Errors and failure modes as findings (kept)

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 77 | EEG fed through the MEG input layer still decodes sleep stages | 7 | H | low-cost devices | sleep stages are spectral, any layer passes spectra | Y: compare to PERM-MEG and HAND | ds006695 + MSSV | survives, top-10 eligible |
| 78 | Embedding drift over a night tracks electrode impedance decay | 6 | M | QC | drift is impedance | N: no public impedance logs | none | cut: W<7 |
| 79 | Pure noise embeds nearest one clinical population's recordings | 8 | H | fairness | that population was recorded on noisier rigs | N: population and rig are confounded in public data | none | cut: boring twin can't be ruled out on public data |
| 80 | Rotating the montage 180 degrees leaves sleep decoding intact but kills visual decoding | 6 | H | none | sleep is global | Y: position shuffle control | many | cut: W<7 |
| 81 | fNIRS labelled as fMRI makes the model hallucinate a visual map | 8 | M | none | haemodynamic smoothness | N: no ground truth for 'hallucinated map' | none | cut: boring twin can't be ruled out on public data |
| 82 | Mislabelling channel positions (frontal mouse screws declared occipital) changes the zero-shot sleep call more than the signal does | 8 | H | animal EEG methods | positions are only an embedding offset | Y: position-swap kill test on held-out mice | MSSV labs + ds006269 | survives, top-10 eligible |
| 83 | Clipping at ±20 robust-SD units creates fake 'sleep' in high-amplitude wake | 7 | H | methods | clipping is a pre-processing artefact by definition | Y: re-run with clipping off; HAND on unclipped | MSSV + ds006695 | survives, top-10 eligible |
| 84 | Notch filtering at 50 Hz leaves a ringing signature UBM uses to tell European from American labs | 7 | H | dataset curators | residual line noise | Y: notch-free re-run; 50 vs 60 Hz labs on same task | two OpenNeuro sites per mains | survives, not top-10 eligible (no usable second dataset or T=L) |
| 133 | Feeding iEEG through the EEG layer keeps sleep staging | 7 | H | epilepsy surgery research | spectra | Y: HAND | ds003498 + ds004551 (labels partial) | survives, top-10 eligible |
| 134 | UBM's tokens encode the absolute recording duration of the file | 7 | H | methods | robust scaling statistics depend on length | Y: length-matched crops | MSSV + ds006695 | survives, top-10 eligible |

## A11: Edge of consciousness, research only (kept)

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 85 | Propofol embeddings pass through a REM-like region on the way down, not up | 8 | M | anesthesiology research | eye movements during induction | Y: EOG-regressed | ds004541 + ds005620 | survives, top-10 eligible |
| 86 | Meditators in absorption land near N1 | 6 | M | none | drowsiness | Y: HAND | ds001787 + ds003969 | cut: W<7 |
| 87 | Psychedelic MEG/EEG sits closer to infant than adult wake | 9 | M | psychiatric research | reduced alpha in both | Y: HAND alpha-matched | ds003059 + ds006072 (fMRI) | survives, top-10 eligible |
| 88 | Hypnagogic jerks preceded by seizure-probe uptick | 7 | L | none | muscle artefact | N: no public labelled jerks | none | cut: boring twin can't be ruled out on public data |
| 89 | Hypnotised people's EEG reads as 'N1' to a human sleep probe more than sham-hypnosis EEG | 8 | M | hypnotherapy research | eyes closed in hypnosis | Y: eyes-closed matched rest | ds004572 + ds006437 | survives, top-10 eligible |
| 90 | Dream reports after propofol awakenings are predicted by the sleep probe's REM score | 8 | M | consciousness research | dream content inference | N: reading private mental content from identifiable people is off-limits | none | cut: boring twin can't be ruled out on public data |
| 91 | Sleep-deprived people's resting EEG reads as 'N1' more often (microsleep counter) | 7 | H | shift workers | eyes closing | Y: eyes-open-only windows | ds004902 + ds000201 | survives, top-10 eligible |
| 135 | Coma-recovery fMRI trajectories pass through a sleep-like zone | 8 | M | research only | sedation changes | N: clinical inference about individuals; off-limits | none | cut: boring twin can't be ruled out on public data |
| 136 | Ketamine EEG embeds nearer REM than NREM | 8 | M | psychiatric research | gamma increase | Y: HAND gamma | ds005917 (fMRI only) -- no EEG second set | survives, not top-10 eligible (no usable second dataset or T=L) |

## A12: The model as a time capsule (kept)

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 92 | Analog-era EEG lands in a decade cluster | 8 | L | curators | paper digitisation | N: no public dated analog set | none | cut: boring twin can't be ruled out on public data |
| 93 | Recordings cluster by mains frequency after notch filtering | 7 | H | curators | residual line noise | Y: synthetic notch tests | two sites per mains | survives, not top-10 eligible (no usable second dataset or T=L) |
| 94 | Embeddings date an OpenNeuro EEG dataset's upload year from its signals alone | 8 | M | curators | amplifier generation | N: year is confounded with amplifier and lab | none | cut: boring twin can't be ruled out on public data |
| 95 | BIDS-converted vs original-format copies of the same recording embed differently | 7 | H | curators | conversion rescaling | Y: paired copies | ds006366 vs its source format (not public) | survives, not top-10 eligible (no usable second dataset or T=L) |

## A13: NEW: Brainless recordings. Phantom heads, empty rooms and dead electrodes, to see what the model hallucinates

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 96 | A human sleep probe finds 'sleep' in a phantom head with no brain | 9 | H | methods, reviewers | robust scaling makes any slow drift look like delta | Y: phantom vs mouse calls; amplitude-matched noise | ds004784 phantom + MEG empty-room files | survives, top-10 eligible |
| 97 | MEG empty-room recordings embed nearest to N3 sleep | 9 | H | methods | both are low-variance | Y: variance-matched human data | many MEG empty-room sets on OpenNeuro | survives, not top-10 eligible (no usable second dataset or T=L) |
| 98 | The phantom head's injected 'brain' sources are decoded only when motion artefacts are off | 8 | H | mobile EEG | artefact masks source | Y: phantom conditions are the ground truth | ds004784 only | survives, not top-10 eligible (no usable second dataset or T=L) |
| 99 | Dead/flat channels drive the model's 'drowsiness' output | 8 | H | QC | flat = low variance | Y: synthetic channel kill | ds004784 + MSSV | survives, top-10 eligible |
| 100 | UBM can tell a living mouse from a phantom with no training on either | 9 | H | methods | amplitude spectrum | Y: HAND | ds004784 + MSSV | survives, top-10 eligible |
| 101 | Phantom-head 'muscle' artefact reads as 'wake' and 'eye' artefact as 'REM' to the human sleep probe | 9 | H | methods, reviewers | the probe is an artefact detector, which is the twin itself | Y: compare phantom-artefact calls to MSSV quiet-wake calls | ds004784 + MSSV | survives, top-10 eligible |
| 102 | Saline-in-a-bucket recordings give a stable 'brain fingerprint' that identifies the amplifier | 8 | L | curators | amplifier noise floor | N: no public set | none | cut: boring twin can't be ruled out on public data |
| 137 | Random-walk noise scaled like EEG is staged as REM more than white noise | 7 | H | methods | 1/f slope | Y: slope-matched | synthetic + ds004784 | survives, not top-10 eligible (no usable second dataset or T=L) |
| 138 | The model can't tell a mouse from a phantom once amplitude spectra are matched | 8 | H | methods | the twin is spectrum | Y: spectrum-matched surrogates | MSSV + ds004784 | survives, top-10 eligible |
| 139 | Phase-randomised mouse EEG (same spectrum, no waveform shape) is staged identically to real mouse EEG | 9 | H | comparative sleep, methods | if true, the model only reads spectra | Y: this is itself the kill test (surrogate data) | MSSV labs + ds006269 | survives, top-10 eligible |
| 146 | Disconnected-electrode epochs in mouse recordings are called 'REM' by the human probe | 8 | H | lab mice QC | flat lines | Y: synthetic disconnect + amplitude gate | MSSV + ds006269 | survives, top-10 eligible |

## A14: NEW: Time-warp. Play a signal at the wrong speed and find the model's preferred clock

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 103 | Mouse EEG played 3x slower reads more like human sleep (matching cycle speeds) than real time | 9 | H | comparative sleep | slowing shifts theta into delta | Y: HAND on the same warp; warp sweep pre-registered | MSSV labs + ds006269 | survives, top-10 eligible |
| 104 | There is one playback speed at which UBM's zero-shot staging of mice peaks, and it matches the human/mouse heart-rate ratio | 10 | H | comparative physiology | the peak is where theta lands in the human REM band | Y: HAND sweep must peak elsewhere or lower | MSSV + ds006269 | survives, top-10 eligible |
| 105 | Human EEG played 2x fast looks 'mouse-like' to a mouse-trained probe | 8 | H | comparative sleep | bandwidth | Y: HAND | ds006695 + MSSV | survives, top-10 eligible |
| 106 | Whale song slowed 10x is read as human speech-like EEG | 9 | L | conservation | pitch | N: no speech-EEG head | none | cut: boring twin can't be ruled out on public data |
| 107 | Seismic noise sped up 1000x reads as human REM | 9 | M | none | spectral slope | N: no meaningful label; retired area | none | cut: boring twin can't be ruled out on public data |
| 108 | A fixed time-warp maps rat accelerometer rest bouts onto human NREM probe scores | 8 | M | rodent research | immobility reduces EMG/motion | Y: accelerometer-defined, HAND twin | ds006269 + MSSV | survives, top-10 eligible |
| 147 | Time-reversed mouse EEG is staged identically (the model ignores time direction) | 8 | H | methods | spectra are time-symmetric | Y: reversal is the test; HAND is reversal-invariant by construction | MSSV + ds006269 | survives, top-10 eligible |

## A15: NEW: Lab fingerprints. The model as a forensic tool for which rig, site or curator touched a file

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 109 | UBM identifies which of five mouse labs recorded an epoch better than handcrafted features, after per-recording scaling | 7 | H | curators, reviewers | sampling/filter differences | Y: HAND | MSSV + ds006269 | survives, top-10 eligible |
| 110 | Lab identity explains more UBM variance than sleep stage in pooled mouse data | 8 | H | reviewers | the same | Y: variance partition vs HAND | MSSV | survives, not top-10 eligible (no usable second dataset or T=L) |
| 111 | The scoring expert's habits (lab) can be recovered from label sequences alone | 7 | H | sleep labs | bout length | Y: label-only model | MSSV only | survives, not top-10 eligible (no usable second dataset or T=L) |
| 112 | UBM tells a BIDS-curated OpenNeuro file from a raw vendor file of the same signal | 7 | L | curators | header scaling | N: no paired public files | none | cut: boring twin can't be ruled out on public data |
| 113 | Mobile-EEG rigs leave a fingerprint that a probe can use to predict 'task' falsely | 8 | H | mobile EEG | the twin is the claim | N: cannot separate rig from task without a balanced design | none | cut: boring twin can't be ruled out on public data |
| 140 | Scoring-lab label conventions (REM bout length) are learnable from EEG embeddings | 7 | H | sleep labs | stage priors | Y: per-lab calibration | MSSV only | survives, not top-10 eligible (no usable second dataset or T=L) |
| 141 | UBM predicts which recording was resampled from 1 kHz vs native 128 Hz | 7 | H | curators | spectral cutoff | Y: synthetic resampling | MSSV + ds006269 | survives, top-10 eligible |
| 148 | A human-trained probe's errors on mice cluster by lab, not by mouse | 7 | H | reviewers | lab differences | Y: variance components | MSSV | survives, not top-10 eligible (no usable second dataset or T=L) |

## A16: NEW: Odd places on the body. Ear, forehead and in-ear EEG read as if they were a scalp cap

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 114 | A probe trained on scalp sleep EEG stages forehead-patch EEG zero-shot better than HAND | 7 | H | home sleep tests | forehead EOG artefact | Y: eye-band removed control | ds006695 + ds005207 | survives, top-10 eligible |
| 115 | Ear-EEG (cEEGrid) and in-ear EEG land on the same sleep axis as scalp | 7 | H | wearables | sleep is spectral | Y: HAND | ds005207 + ds004348 | survives, top-10 eligible |
| 116 | A forehead-trained human sleep probe stages mouse skull-screw EEG | 8 | H | lab mice | delta power | Y: HAND, delta-only | MSSV labs + ds006269 (this is the pick's design) | survives, top-10 eligible |
| 117 | Ear-EEG during sleep deprivation reads as N1 during wake | 7 | M | drivers | eye closure | Y: eyes-open epochs | ds004348 + ds004902 | survives, top-10 eligible |
| 142 | Mouse EEG from parietal screws stages better than frontal screws zero-shot | 7 | H | lab mice | EMG pickup at frontal | Y: per-channel, within-mouse | MSSV lab_2 (4 ch) + lab_3 | survives, top-10 eligible |

## A17: NEW: Sleep everywhere. Run a human sleep probe on things that are not a sleeping human

| # | Hypothesis | W | T | Who | Boring twin | Twin ruled out? (how) | Second dataset | Status |
|---|---|---|---|---|---|---|---|---|
| 118 | The human sleep probe calls anaesthetised pigs 'NREM' and ischemic pigs 'N3' | 9 | M | veterinary anesthesia | amplitude | Y: HAND | ds003380 only | survives, not top-10 eligible (no usable second dataset or T=L) |
| 119 | The human sleep probe reads OpenBCI motor-imagery sessions as getting 'drowsier' over the session | 7 | H | BCI users | electrode drying | Y: impedance proxy (line noise power) | ds008858 + ds008859 | survives, top-10 eligible |
| 120 | Music-therapy patients in ICU read as 'N2' during music more than baseline | 7 | M | ICU care | sedation timing | N: sedation is not logged in the public set | none | cut: boring twin can't be ruled out on public data |
| 121 | A human sleep probe reads rat rest bouts (accelerometer still) as NREM | 8 | H | rodent research | movement artefact | Y: still-only comparisons | ds006269 + MSSV | survives, top-10 eligible |
| 122 | Meditators' EEG during deep absorption is scored 'N2' by the probe | 6 | M | none | drowsiness | Y: HAND | ds001787 + ds003969 | cut: W<7 |
| 123 | The sleep probe reads newborn EEG as REM-dominated | 8 | M | neonatal ICU | amplitude | Y: HAND | Helsinki (Zenodo refusing) + ds004577 | survives, not top-10 eligible (no usable second dataset or T=L) |
| 124 | Sleep probe scores of a phantom head track the injected 'brain' source strength | 8 | H | methods | amplitude | Y: amplitude-matched | ds004784 only | survives, not top-10 eligible (no usable second dataset or T=L) |
| 125 | Mouse NREM read by the human probe looks like human N3 (deep) rather than N2 | 8 | H | comparative sleep | mouse delta amplitude | Y: HAND same confusion | MSSV + ds006269 | survives, top-10 eligible |
| 126 | Human REM probe flags mouse REM only after a 2x slowdown | 9 | H | comparative sleep | theta shift | Y: HAND same warp | MSSV + ds006269 | survives, top-10 eligible |
| 143 | Human sleep probe scores rat ZT3-9 recordings as >50% sleep (rats sleep in the light phase) | 8 | H | rodent research | the twin: light-phase recordings are mostly rest; any detector agrees | Y: HAND agreement + accelerometer-matched | ds006269 + MSSV | survives, top-10 eligible |
| 144 | The human probe's 'N1' score rises before mouse wake-to-NREM transitions | 8 | H | comparative sleep | label smoothing at transitions | Y: exclude transition epochs; HAND | MSSV + ds006269 | survives, top-10 eligible |
| 145 | A human probe trained only on wake vs NREM calls mouse REM 'wake' at the same rate it calls human REM 'wake' | 8 | H | comparative sleep | theta | Y: HAND same comparison | MSSV + ds006695 | survives, top-10 eligible |
| 149 | The human sleep probe reads OpenNeuro resting-state EEG as 20% 'N1' (drowsy volunteers) | 7 | H | EEG researchers | eyes closed | Y: eyes-closed markers | two rest sets | survives, not top-10 eligible (no usable second dataset or T=L) |

## Funnel

- 150 ideas across 17 angles (12 kept from round 1, 5 new: A13-A17).
- Cut for W<7: 13.
- Cut because the boring twin can't be ruled out with public data: 52.
- Survivors: 85.
- Survivors with a usable second dataset and T≠L (top-10 eligible): 47.

Top-10 selection and ranking are in `docs/03_novelty_search_log.md`.

## Note added on request: "can this help us communicate with animals?"

Not directly. UBM reads brain recordings, not calls, and has only ever seen humans. The closest honest version is #38 and its family: does a human-only model recognise a *brain state* (sleep, REM) in another species? That would be a shared vocabulary of states across species, not a conversation. Projects that try to decode animal communication (e.g. Project CETI, Earth Species Project) model the animals' own sounds and behaviour instead.
