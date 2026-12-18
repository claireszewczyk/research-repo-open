# Premortem, skeptic's demands and boring twins (written before any model was scored)

Test: W4 "sleep at the edges of life". Does frozen UBM add to expert handcrafted sleep features (HAND/HANDz) for sleep staging at the age edges, i.e. infants/children and older adults (65+)?

## Pre-flight outcome that shapes everything below

- **Infants/children: BLOCKED.** I searched datasets_v3.csv (817 rows), known_bad_v3.md, the mirrors update, second_dataset_pairs_v3.md, and Hugging Face (searches for neonatal, infant sleep, pediatric sleep, polysomnography, sleep staging). None of them turned up a reachable, licensed paediatric or infant sleep EEG set with expert stage labels.
  - ds004577 (103 infants, UNAM) is mostly eyes-closed or sleep, but it has no stage labels.
  - The paediatric iEEG sets (ds004551, ds005398, ds007118-20) are NREM-only with no stage labels.
  - ds003555 (paediatric epilepsy, first 3 h of sleep) has HFO events only.
  - The by-hand list of where such data lives is in README.md.
- **Older adults: two within-lab sources.**
  - **OLD-Z:** ds007181, CC0, Chinese PSG cohort, 3-scorer majority AASM stages. 22 people aged 65-70 have PSG (12 healthy controls, 10 zoster-neuralgia patients). The same lab also has 37 people aged 44-64, used as a mid-age reference.
  - **OLD-B:** ds005555 BOAS, CC0, 3-scorer majority stages. 12 people aged 65-82, 27 nights, split by person (`pid`). The same lab also has 64 people aged 18-35. A seeded random 32 of them, one night each, form the young-adult reference the brief asks for.
  - The Sleep-EDF HF mirror (maia-grupo25/sleep-edfx-data) has 65+ people, but its card has no licence. known_bad_v3 says "do not use until clarified", so it is not used. It is listed by hand.
- Both older-adult sets use the same 6 EEG channels (F3, F4, C3, C4, O1, O2), so the pipeline is identical across them.

## Skeptic's demands (what would have to be true before I believe a "UBM adds at the age edges" claim)

1. The gain must be over **HANDz** (per-recording z-scored HAND), not only over raw-amplitude HAND. Older adults have smaller slow waves, and raw HAND collapsing on low amplitude was exactly the W3 mouse failure.
2. The gain must be **above PERM**, meaning the same architecture with weights permuted within each tensor (seed 7), read out the same way.
3. The gain must **not be explained by eye or muscle signal**. It must survive adding EOG/EMG features to both sides, and an EOG/EMG-only model should be reported.
4. The gain must **not come from one or two people**. It must survive leave-two-best-out, and at least half of the people must individually gain.
5. The gain must **not be a timing feature**: it must survive adding time-of-night (hours since recording start and since sleep onset) to both sides. This is the drowsy-driving lesson.
6. Subjects must be held out **by person**, not by night. BOAS has repeated nights per person (`pid`).
7. Everything stays **within a lab**. No cross-lab claims.
8. For an "edge" claim, the old-age gain must exceed the gain in younger people from **the same lab**. For BOAS that is 18-35, for ds007181 it is 44-64. A gain that is equally large in young adults is just the known home-turf sleep gain (+0.037 kappa), not an age-edge effect.
9. Both older datasets are small (12 and 22 people). A positive must be large to be credible; a null is not evidence of absence.

## Boring twins (simple explanations that would produce the same pattern)

| Boring twin | How it would fake a UBM gain | Control |
|---|---|---|
| Amplitude / level | Older adults have lower EEG amplitude. UBM's processor rescales each window, so it would "win" only because raw HAND thresholds misfire | HANDz arm; K2 |
| Eye movements / EMG leaking into frontal EEG | REM and wake are partly eye and muscle events | EXG-only model; K3 |
| Time of night | N3 is early and REM late. UBM could encode slow drift or position in the night | HANDz+T twin; K6 |
| Architecture prior (any random transformer) | Random features are a rich nonlinear basis | PERM arms; K1 |
| One odd person / night | Small n, so one recording with bad HAND (artefact, disconnection) dominates | K4 leave-two-out, per-person gains |
| Bigger feature vector, more capacity | 768 extra dims | Same linear readout, C tuned by inner subject-wise CV for every arm; PERM has the same dims |
| Generic sleep gain, not age-specific | UBM already beats HAND on young-adult sleep (+0.037) | Same pipeline on the young / mid reference within each lab (S1) |

## Premortem: "It is three days later and this result turned out wrong. Why?"

- **Underpowered nulls read as "no effect".** With n = 22 and 12 people, the SE of Δkappa is about 0.02-0.03, so power to detect +0.02 is about 15%. Mitigation: say so in the headline and report CIs, not just p.
- **N3 is nearly absent in some older people.** That makes 5-class kappa unstable and dominated by W/N1/N2/R. Mitigation: per-class sampling caps, per-stage counts reported, and kappa on the pooled OOF predictions.
- **BOAS older group = 12 people with multiple nights.** Splitting by `sub` would leak a person's other nights. Mitigation: group = `pid`.
- **Clinical cohort.** Ten of the 22 ds007181 65+ people are zoster-neuralgia patients, which may disturb their sleep. Mitigation: use stages only and make no group claims. HC vs ZAN is reported only as a robustness split (Δ in each), not as a finding about either group.
- **Class sampling distorts kappa.** Up to 30 epochs per class (W-pre-onset, W-after-onset, N1, N2, N3, R) are drawn per recording, so kappa is on a near-balanced sample rather than the natural night. This matches CHECK home-turf; it is stated as a limitation.
- **HANDz z-score leaking labels.** If z-scored over only the class-balanced sample, the per-recording mean would depend on which stages exist. Mitigation: z-score statistics come from all scored epochs of the night, which is label-free.
- **Researcher degrees of freedom.** Many arms, tasks and groups. Mitigation: one primary per dataset (B+HANDz vs HANDz 5-class kappa), Holm over the 2 older datasets, everything else labelled secondary.
- **The processor's own filtering differs from HAND's.** Accepted. That difference is part of "UBM".
- **The machine restarts.** Mitigation: one fresh process per recording, atomic npz writes, resumable loops.

## Kill tests (pre-registered; full thresholds in preregistration.md)

- K1 PERM matches UBM.
- K2 age-related amplitude, i.e. HANDz closes the gap.
- K3 EOG/EMG explains the gain.
- K4 the gain comes from one or two people.
- K5 infant movement artefact. Not applicable, because the infant arm is BLOCKED.
- K6 a time-of-night feature explains the gain.
