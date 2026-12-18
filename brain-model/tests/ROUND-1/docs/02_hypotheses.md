# 60 hypotheses for Universal Brain Model (UBM)

Scoring:
- **W** = weirdness, 1–10. 10 means a reviewer laughs out loud. **Anything under 7 is cut automatically** (marked ✂).
- **T** = testability on public data within this project, using 4 CPUs, no GPU, encoder-only weights:
  - **H**: public labelled data exist and a frozen-encoder probe answers it.
  - **M**: data exist but are thin, labels are weak, or preprocessing is heavy.
  - **L**: no suitable public data, or it needs the unreleased decoder, stimulus head or large model.
- **Who** = who benefits if it holds.

One constraint shapes T throughout. The released weights are **encoder only** (see 01_license_summary.md). Ideas that need the stimulus-prediction head or the masked-reconstruction decoder get T=L unless a probe trained on the frozen tokens can stand in.

## Angle 1: flip the direction (from stimulus to brain, and from model to brain)

| # | Hypothesis | W | T | Who |
|---|---|---|---|---|
| 1 | A probe trained on frozen fMRI tokens to predict DINOv2 features, run in reverse as a search, finds the natural images that maximally drive a *patient-specific* ROI faster than localizer scans | 6 ✂ | L | neurosurgery patients |
| 2 | Novels' "page-turner" passages produce a higher predicted variance of language-network tokens than passages readers skim (inverting a text→token probe) | 7 | L (no text-to-brain head released) | writers, readers with ADHD |
| 3 | Lullabies from 30 cultures, run through a w2v-BERT→EEG-token probe, converge on one predicted "sleep-onset" token pattern, while non-lullabies don't | 9 | L | insomniacs, infants |
| 4 | The predicted brain response to a city's soundscape (traffic vs birds) ranks neighbourhoods by stress the way cortisol surveys do | 8 | L | urban residents |
| 5 | Product jingles are optimised for "brain-likeness": the more commercially successful a jingle, the closer its audio embedding to the stimulus subspace UBM was trained on | 7 | L | consumers (ad literacy) |

## Angle 2: data it was never meant to see (non-brain human signals)

| # | Hypothesis | W | T | Who |
|---|---|---|---|---|
| 6 | ECG fed through the EEG input layer gives arrhythmia features as good as an ECG-specific model's, because a "heartbeat artifact" axis was learned from EEG | 7 | H | cardiac patients in low-resource settings |
| 7 | Surface EMG from the forearm, read as "EEG", decodes hand gestures better than a randomly initialised UBM | 6 ✂ | H | amputees |
| 8 | Fetal ECG from maternal abdominal leads lands near *infant* EEG in UBM's embedding space | 8 | M | expectant mothers |
| 9 | Sign-language motion-capture trajectories formatted as "channels" give UBM embeddings that separate signs better than random init | 9 | M | deaf signers |
| 10 | Speech audio, resampled and split into pseudo-channels, gets read by the EEG layer as auditory-cortex-like responses (probe-to-w2v similarity above chance) | 8 | M | — (mechanistic) |

## Angle 3: organisms without brains (my invented angle, "the brainless clinic")

| # | Hypothesis | W | T | Who |
|---|---|---|---|---|
| 11 | **Plant electrophysiology** (tomato or other crop stems) fed as "EEG" through a human-brain-pretrained encoder detects plant stress (drought, pests, nutrients) better than the same encoder randomly initialised and better than handcrafted spectral features | 10 | H? (check data) | farmers, crops, food-insecure regions |
| 12 | Fungal mycelium spike trains (Adamatzky-style recordings) cluster by stimulus type in UBM space more than in raw-feature space | 10 | M | soil ecology, fungal-computing research |
| 13 | A sleep-stage probe trained on human EEG labels the day/night cycle of a Venus flytrap or Mimosa (a "plant sleep" transfer) above chance | 10 | L (no labelled plant circadian electrophysiology) | plant physiologists |
| 14 | Slime-mould (Physarum) oscillation recordings show "seizure-like" probe outputs before it abandons a food source | 10 | L | — |
| 15 | Sponge or jellyfish (cnidarian nerve-net) recordings are read by UBM as closer to brain than plant signals are, giving an "embedding phylogeny" of nervous systems | 9 | L–M | comparative biology |

## Angle 4: Earth and machines as the patient

| # | Hypothesis | W | T | Who |
|---|---|---|---|---|
| 16 | **Volcano seismograms** fed as "EEG" through the human-brain encoder classify volcano-seismic events (long-period, volcano-tectonic, tremor, ...) better than the same encoder randomly initialised | 10 | H? (check MicSigV1 / Cotopaxi data) | people living near volcanoes, under-resourced observatories |
| 17 | A probe trained on human *seizure* EEG fires before volcanic eruptions in continuous seismic records ("seizures of the Earth") | 10 | M | volcano-adjacent communities |
| 18 | Whale song recordings (hydrophone) formatted as multichannel time series land near "speech-listening" EEG embeddings rather than "music-listening" ones | 9 | M | whale conservation |
| 19 | Power-grid frequency fluctuations before blackouts look "pre-ictal" to a human seizure probe | 10 | M | grid operators |
| 20 | Jet-engine vibration sensor data, read by the EEG layer, separate faulty from healthy engines better than random init (brain pretraining as a generic time-series prior) | 8 | M | airline safety |

## Angle 5: other species

| # | Hypothesis | W | T | Who |
|---|---|---|---|---|
| 21 | A human-trained sleep-stage probe, applied **zero-shot** to mouse EEG, scores mouse wake/NREM/REM above chance with **no mouse labels** | 8 | H (AccuSleep etc.) | lab animals (less invasive, cheaper sleep scoring), 3Rs |
| 22 | Same zero-shot transfer works for *birds* (pigeon/owl), whose sleep EEG has REM despite no layered cortex | 9 | M | avian research, bird welfare |
| 23 | Dog sleep EEG (non-invasive, family dogs) maps onto human sleep stages via UBM better than via band power | 8 | M | dogs, veterinary sleep medicine |
| 24 | Octopus brain LFP during "active sleep" colour flashes lands near human REM in UBM space | 10 | L–M (few public octopus recordings) | cephalopod welfare |
| 25 | Macaque ECoG under propofol vs awake (Neurotycho) is separated by a probe trained on *human* anesthesia EEG with no macaque labels | 8 | M (Neurotycho license unclear) | lab primates, veterinary anesthesia |
| 26 | UBM embeddings rank species' EEG by evolutionary distance from humans (mouse < macaque) without being told species | 9 | M | comparative neuroscience |
| 27 | Rodent seizure models (e.g. kainate mice) are flagged by a human seizure probe, zero-shot | 7 | M | lab animal welfare (earlier humane endpoints) |
| 28 | Livestock (sheep/pig) EEG during slaughter stunning: a human anesthesia probe separates effective from ineffective stunning | 8 | L (data not public) | farm animals |
| 29 | Fish (zebrafish larva) whole-brain LFP read as iEEG separates sleep-like states | 9 | L | aquaculture welfare |

## Angle 6: ages

| # | Hypothesis | W | T | Who |
|---|---|---|---|---|
| 30 | Neonatal EEG embeddings at birth are closer to adult *REM* than to adult wake (the "newborns live in REM" idea, measured) | 8 | M | neonatal ICU |
| 31 | The model's age axis, learned from adults, runs "backwards" in the very old: 90-year-olds land closer to children than to 60-year-olds | 7 | M | elderly |
| 32 | Preterm infants' "brain age" in UBM space tracks post-menstrual, not post-natal, age | 6 ✂ | M | preterm infants |
| 33 | Child-vs-adult fMRI decoding (the tutorial) relies on head motion, not neural signal | 5 ✂ | H | methods |
| 34 | Adolescents' embeddings change more across one night of sleep than adults' (a "plasticity per night" index) | 7 | L | teens |

## Angle 7: languages

| # | Hypothesis | W | T | Who |
|---|---|---|---|---|
| 35 | Le Petit Prince fMRI in English, French and Chinese: token trajectories align across languages more at *story* events than at sentence boundaries | 6 ✂ | H | — |
| 36 | Listeners of a tonal language (Mandarin) have EEG embeddings for *music* closer to their *speech* embeddings than non-tonal listeners do | 8 | M | language learners, amusia |
| 37 | Whistled languages (Silbo Gomero) are processed like speech, not music, in UBM token space | 9 | L | endangered-language communities |
| 38 | A probe trained to decode words in one language decodes *rhyme* in an unknown language above chance | 7 | L | — |
| 39 | Bilinguals' embeddings drift toward the language they *dream* in during REM | 9 | L | bilinguals |

## Angle 8: two brains

| # | Hypothesis | W | T | Who |
|---|---|---|---|---|
| 40 | In fNIRS hyperscanning, UBM-embedding synchrony separates real dyads from shuffled pseudo-dyads more than raw HbO synchrony does | 6 ✂ | H | — |
| 41 | The *younger* partner's embedding leads the *older* partner's in time (an intergenerational "who leads" index) | 7 | M | grandparent–grandchild programmes |
| 42 | Two strangers' brains, recorded in different studies years apart while watching the same movie, are more "synchronous" in UBM space than two family members in another study | 8 | M | — |
| 43 | A musician duet's embeddings synchronise *before* the note they both play, predicting ensemble errors | 7 | L | musicians |
| 44 | A therapist–client pair's fNIRS synchrony in UBM space predicts session ratings | 6 ✂ | L | therapy clients |

## Angle 9: art

| # | Hypothesis | W | T | Who |
|---|---|---|---|---|
| 45 | Viewing forgeries versus originals (same image) gives separable fMRI embeddings | 7 | L | museums |
| 46 | UBM's DINOv2 probe predicts, from viewers' fMRI, which paintings were made by *children* vs adults better than from the images themselves | 8 | L | art therapy |
| 47 | Music that people report "chills" for pushes MEG embeddings toward the *seizure* region of embedding space | 9 | L | — |
| 48 | Abstract art produces embeddings closer to *sleep* than to wake viewing | 8 | L | — |
| 49 | Poetry vs prose readings in fMRI separate along the same embedding axis as music vs speech | 6 ✂ | M | — |

## Angle 10: errors and failure modes as findings

| # | Hypothesis | W | T | Who |
|---|---|---|---|---|
| 50 | Feeding EEG through the **MEG** input layer (wrong device) still decodes sleep stages: the shared space really is device-agnostic | 7 | H | low-cost device users |
| 51 | UBM's embedding drift across an overnight recording ("how much the model's view changes") tracks EEG electrode impedance decay better than sleep stage | 6 ✂ | M | sleep labs (QC) |
| 52 | The model's embeddings of **pure noise** (pink noise, power-line hum) cluster nearest to a specific clinical population's recordings, revealing what the model treats as "noise-like brain" | 8 | H | methodologists, fairness |
| 53 | Channel position is load-bearing: rotating the electrode montage 180° (front↔back) leaves sleep decoding intact but kills visual decoding | 6 ✂ | H | — |
| 54 | Lying about the device (fNIRS labelled as fMRI) makes the model "hallucinate" a visual-cortex-like token map | 8 | M | — |

## Angle 11: states at the edge of consciousness (clinical, research only, no diagnosis)

| # | Hypothesis | W | T | Who |
|---|---|---|---|---|
| 55 | Under propofol, the frozen embeddings pass through a "REM-like" region on the way down but not on the way up (hysteresis in embedding space) | 8 | M | anesthesiology research |
| 56 | Meditators in deep absorption land in the same embedding region as N1 sleep | 6 ✂ | M | — |
| 57 | Psychedelic-state MEG/EEG lands closer to *infant* EEG than to adult wake in embedding space (the "entropic brain" idea, made testable) | 9 | M | psychiatric research |
| 58 | Hypnagogic jerks (sleep starts) are preceded by a seizure-probe uptick | 7 | L | — |

## Angle 12: the model as a time capsule (my second invented angle)

| # | Hypothesis | W | T | Who |
|---|---|---|---|---|
| 59 | Old analog-era EEG (digitised paper records) lands in a distinct "decade" cluster, so the model can date a recording, which exposes a hidden confound in every pooled dataset | 8 | L | data curators |
| 60 | Recordings from different continents cluster by **mains frequency** (50 vs 60 Hz) even after notch filtering, meaning UBM encodes geography, a fairness and leak risk | 7 | H | dataset curators, fairness |

## After the cut

Cut for weirdness < 7: #1, 7, 32, 33, 35, 40, 44, 49, 51, 53, 56 (11 ideas). **49 survive.**

## Top 10 for the novelty check

Ranked by weirdness × testability × benefit. Ideas at T=L are excluded from this ranking: weird but untestable here.

| Rank | # | Short name | W | T |
|---|---|---|---|---|
| 1 | 11 | Plant stress read by a human brain model | 10 | H? |
| 2 | 16 | Volcano seismic event classes read by a human brain model | 10 | H? |
| 3 | 21 | Zero-shot human→mouse sleep staging, no mouse labels | 8 | H |
| 4 | 12 | Fungal electrical spiking through UBM | 10 | M |
| 5 | 17 | Human seizure probe as a pre-eruption detector | 10 | M |
| 6 | 52 | Pure noise lands nearest which population? | 8 | H |
| 7 | 6 | ECG through the EEG layer | 7 | H |
| 8 | 22 | Zero-shot human→bird sleep staging | 9 | M |
| 9 | 60 | UBM encodes mains-frequency geography | 7 | H |
| 10 | 25 | Human anesthesia probe on macaque ECoG | 8 | M |
