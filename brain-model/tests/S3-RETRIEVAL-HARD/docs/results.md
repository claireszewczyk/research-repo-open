# S3 results, UBM label-free retrieval vs the hardest handcrafted baseline

**Verdict: NULL.** By the pre-registered rule, UBM\* beats HARD\* clearly in 1 of 8 tests, FRANCE eyes-closed/eyes-open
rest, +0.035, Holm p = 0.008, no kill fires. P-NW (sleep without Wake) passes in 0 of 3 sleep labs; the rule needed 2.
P-ALL passes in 1 of 5 labs; it needed 3. No other positive Δ is Holm-significant, so the WEAK fallback ("≥2
Holm-significant positive Δs below the bar") does not apply either.

**Pretraining overlap (D-2, logged before any metric).** HMC is in UBM's pretraining corpus; ZAN, EESM19, FRANCE and
CUBA are not. On the 4 clean labs alone the secondary rule also gives **no pass**. HMC has the largest sleep gain
(+0.029 P-ALL), while the clean sleep labs ZAN and EESM19 are at about zero (+0.002, +0.003). That fits "pretraining
exposure helps", but it is one lab against two, and HMC's gain is mostly Wake. Treat it as a lead, not a finding.

Data were HMC 20 nights, ZAN 20 nights, EESM19 19 nights (sub-013 unreadable, D-3), FRANCE 40 people, CUBA 40 people.
The metric is macro P@5 over states, neighbours from other people only. HARD\* = the best of three HARD variants per lab and
set, chosen after seeing results (oracle, favours the baseline). In every case the plain z-concatenation (`hard|zcat`)
won.

## Primary contrast

| lab | in UBM pretraining | set | n queries | HARD\* | UBM\* | PERM | Δ UBM−HARD [95% CI] | Holm p | counts | kills that fired |
|---|---|---|---|---|---|---|---|---|---|---|
| HMC | likely | NW | 4976 | 0.600 | 0.602 | 0.483 | +0.002 [−0.014, +0.017] | 1.00 | no | art-resid, stage, len, loso |
| HMC | likely | ALL | 5995 | 0.563 | 0.592 | 0.463 | +0.029 [+0.001, +0.058] | 0.15 | no | stage, len |
| ZAN | no | NW | 5254 | 0.637 | 0.621 | 0.514 | −0.016 [−0.036, +0.004] | 1.00 | no | art-match, art-resid, hub, stage, len, loso |
| ZAN | no | ALL | 6212 | 0.585 | 0.587 | 0.445 | +0.002 [−0.017, +0.022] | 1.00 | no | hub, stage, len, loso |
| EESM19 | no | NW | 5172 | 0.651 | 0.645 | 0.514 | −0.006 [−0.033, +0.022] | 1.00 | no | art-resid, hub, stage, len, loso |
| EESM19 | no | ALL | 6058 | 0.633 | 0.636 | 0.479 | +0.003 [−0.018, +0.022] | 1.00 | no | art-resid, hub, stage, len, loso |
| FRANCE | no | ALL (EC/EO) | 2160 | 0.908 | 0.943 | 0.769 | **+0.035 [+0.025, +0.046]** | **0.008** | **yes** | none |
| CUBA | no | ALL (EC/EO) | 620 | 0.763 | 0.773 | 0.704 | +0.009 [−0.019, +0.039] | 1.00 | no | art-resid, hub, stage, len |

UBM beats its own weight-permuted twin (PERM) everywhere, by +0.07 to +0.17 with every CI above 0. So the trained
weights carry state information; they just carry about as much as good handcrafted features do.

## What the kills say

- **FRANCE survives everything.** ART alone is 0.788 against UBM's 0.943. Residualising both arms on ARTz still leaves
  +0.034 [+0.019, +0.050]. Leave-one-class-out min +0.030, equal-count +0.035, leave-one-subject-out min +0.032, 34 of
  40 people positive, CSLS +0.037, mutual-NN +0.029. One caveat is that with AMP also residualised the gain drops to +0.013
  [−0.003, +0.029], so part of the FRANCE edge may run through signal amplitude.
- **ZAN, no-Wake, the artifact twin matches UBM.** ART alone gets 0.615 vs UBM 0.621 (inside the 0.01 margin).
- **Sleep gains live in Wake.** Per-class Δ for W is HMC +0.144, ZAN +0.103, EESM19 +0.101. Across N1/N2/N3/REM the
  Δs are mixed and small (−0.08 to +0.08). Drop Wake (leave-one-class-out) and the ALL gain disappears (0.000 in HMC,
  −0.023 in ZAN, −0.021 in EESM19). This repeats S2 (BOAS W +0.147). The one non-Wake standout is HMC N3 (+0.076/+0.079),
  in the pretraining lab only. In ZAN, N3 is −0.056.
- **CUBA is underpowered.** Only the short alternating blocks are labelled (620 queries). UBM's small +0.009 turns
  negative once artifact and amplitude are residualised out (−0.034 [−0.061, −0.009]).
- TIME twin (0.20–0.54) is far below UBM everywhere, so recording position does not explain anything.

## Against the predictions (written before looking)

| | HMC | ZAN | EESM19 | FRANCE | CUBA |
|---|---|---|---|---|---|
| predicted Δ P-ALL | +0.030 | +0.035 | +0.030 | +0.040 | +0.030 |
| observed Δ P-ALL | +0.029 | +0.002 | +0.003 | +0.035 | +0.009 |
| predicted Δ P-NW | +0.012 | +0.015 | +0.010 | | |
| observed Δ P-NW | +0.002 | −0.016 | −0.006 | | |

I predicted WEAK and got NULL. HMC and FRANCE landed on the predicted numbers. The two clean sleep labs and CUBA came in
well below.

## Deviations

D-1 caching before the hash (no metric existed). D-2 pretraining split (added, logged before metrics, primary
unchanged). D-3 EESM19 sub-013 unreadable, run with 19 nights. Each was logged before results existed.

## Limits

- One run of each lab, with a fixed unit list. HARD\* is chosen per lab after seeing results, which favours the
  baseline. The UBM side has no such choice.
- Sleep labels come from one scorer per lab, and each lab staged its own nights.
- The pretraining classification rests on the installed package's config lists. The README says v0.1 checkpoints used
  "a subset" of those studies without naming it, so HMC may in fact have been left out.
- No diagnosis, identity or private-thought claims are made or implied. Retrieval targets are brain states only.
