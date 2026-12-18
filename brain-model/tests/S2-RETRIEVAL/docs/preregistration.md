# S2 label-free retrieval confirmation (new sleep labs, fair controls): preregistration

Session S2, started 2026-12-18 ~01:30 UTC by the orchestrating session. Written and SHA-256-hashed into
`docs/00_hashes.txt` before any retrieval metric on real data. Before the hash, only these touched real data:
(a) pre-flight reachability and label checks (one unit per lab; label counts only), (b) label-free feature caching
(`code/build.py`, which reads no label except to store it). No neighbour list, precision or any score was computed
on real data before the hash. Design is the W6 follow-up requested by the orchestrator; see `premortem.md` for the
skeptics' demands, boring twins and ranked failure modes.

## 1. Question
W6 found that, with no training, other-subject nearest neighbours share the query's sleep stage / eye state more
often in frozen UBM-base space than in the best handcrafted space (+0.063 ds007181, +0.046 ds004148), but it was
NULL by its own rules, its amplitude kill was lopsided, and Wake carried most of the sleep gain. Does the effect
replicate on three new labs, without Wake, with symmetric amplitude control and against an artifact twin?

## 2. Frozen choices (carried from W6, NOT re-selected)
- **UBM\*** = UBM-base encoder (`universal_brain.load_encoder("base", device="eeg")` + `load_processor`), per-channel
  pooling (token means per channel, concatenated), z-scored per recording over ALL its windows, then global
  standardisation, cosine. Processor sees one whole recording; 8-s windows. Sleep: 30-s epoch = mean of three 8-s
  windows at onset +0/11/22 s; UBM input low-passed at 35 Hz (0.1-35 Hz, as W6).
- **PERM\*** = same pipeline, weights permuted within each tensor (torch generator seed 7). PERM raw also reported.
- **HAND** = W6 HAND unchanged: sleep = expert EEG-only sleep features (per channel spectral, ratios, SEF, entropy,
  Hjorth, spindles, slow waves); eyes = general per-channel spectral/Hjorth + coherence. **HAND\*** = oracle best of
  {raw, z, zw (z then PCA-whitened to 32)} per lab and per analysis, picked on the test data (favours HAND).
- Metric: macro precision@5 over other-subject neighbours (same-subject items never candidates). Also mAP, P@1, P@20.

## 3. Data (all public, de-identified, OpenNeuro S3, CC0; pre-flight done)
| lab | dataset | licence | units (label-free list) | windows | labels | z-unit |
|---|---|---|---|---|---|---|
| BOAS | ds005555 Bitbrain open access sleep, PSG | CC0 | first night per person, first 25 persons by `pid` (25 nights, 25 people) | every 3rd 30-s epoch | `stage_hum` (3-scorer majority): W/N1/N2/N3/REM; 8 → unscored | night |
| SURREY | ds005207 Surrey cEEGrid sleep, PSG | CC0 | all 19 nights with PSG EDF + PSG sleep profile | every 3rd 30-s epoch | PSG sleep profile: Wake/N1/N2/N3(+N4)/REM | night |
| EYES | ds003478 Arizona rest (Allen lab; collected 2008-10) | CC0 | first 40 subjects with run-01, sorted by id | non-overlapping 8-s windows tiling the whole run from 2 s | 1-min instructed blocks within ONE file; trigger codes 1-6: odd = eyes closed, even = eyes open (`code/Depression_Rest.m` and the DMDX task file); window labelled if it lies inside a block after a 2-s settling margin, else unlabelled (still in z) | recording |

Channels: sleep F4, C3, C4, O2 (mastoid-referenced; W6's set), eyes the 19 W6 10-20 channels. EOG (BOAS: PSG_EOG;
Surrey: EOG1, EOG2; ds003478: HEOG, VEOG) is used ONLY in the ART twin. ds003478 is a depression-rest dataset: only
eye-state labels are used; participants.tsv and all clinical/BDI information are never read; no clinical claim.
Pre-flight (one unit each): BOAS sub-3 333 scored epochs of 333 kept; ds003478 sub-001 42 labelled windows of 62;
Surrey loader is W4/W5's (worked there). States only, never subject identity.

## 4. Arms (no labels anywhere)
UBM\*, UBM-base CH raw (reported), UBM-base token-mean z (reported), PERM\* (= PERMz), PERM raw, HAND {raw, z, zw},
AMP {raw, z}: per channel log RMS + log line-noise (49-51 + 59-61 Hz) / 1-45 Hz power (W6 twin),
ART {raw, z, zw}: per EEG channel log power 30-45 Hz and 20-30 Hz, kurtosis, log max |step| (0.3 Hz high-pass, native
rate, no 35 Hz low-pass, no notch); frontal channels (sleep F4; eyes Fp1, Fp2, F7, F8) log 0.3-2 Hz power and 0.3-2
Hz relative to 0.3-30 Hz; each EOG channel log 0.3-2 Hz and 2-8 Hz power, log RMS, kurtosis. ART\* = oracle best
transform. TIME {raw, z}: hours/minutes since start, fraction of recording. EMG (sleep, chin log 10-45 Hz power and
RMS) reported only.

## 5. Co-primary tests (per lab), one Holm family of 8 tests
- **P1** (all labelled windows): Δ1 = P@5(UBM\*) − P@5(HAND\*).
- **P2** (BOAS, SURREY only): drop Wake from queries AND pile (N1, N2, N3, REM only; z statistics still from all
  windows of the night). Δ2 = UBM\* − HAND\*\_P2 (oracle re-picked on P2).
- **P3** (symmetric amplitude/line-noise control): residualise BOTH UBM\* and HAND\* (P1 variant) feature matrices,
  by least squares with intercept, on the same AMP features (per-recording z), then retrieve. Δ3 = UBM\*res − HAND\*res.
- Each test: paired bootstrap over query subjects (2,000) → 95% CI and p_boot = P(Δ_b ≤ 0); within-subject
  label-permutation null with neighbour lists fixed (1,000 reps) → p_perm = (1 + #(Δ_perm ≥ Δ))/1001;
  p = max(p_boot, p_perm). Holm over the 8 p's (P1 × 3 labs, P3 × 3 labs, P2 × 2 sleep labs).
- **Lab passes** iff Δ1 ≥ +0.03 AND Holm p1 < 0.05 AND Δ3 ≥ +0.03 AND Holm p3 < 0.05 AND UBM\* − PERM\*
  bootstrap 95% CI lower bound > 0.
- **Overall pass (before kills)** iff ≥ 2 of the 3 labs pass AND in ≥ 1 sleep lab Δ2 > 0 with Holm p2 < 0.05.

## 6. Kill tests (applied to every lab; a lab with any kill does not count as passing after kills)
- K-PERM: UBM\* − PERM\* CI lower bound ≤ 0 (already inside the pass rule).
- K-ART: (a) ART\* P@5 ≥ UBM\* P@5 − 0.01; or (b) BOTH UBM\* and HAND\* residualised on ART (per-recording z):
  bootstrap 95% CI lower bound of Δ ≤ 0. Either → killed. (ART+AMP joint residualisation reported.)
- K-TIME: TIME\* P@5 ≥ UBM\* P@5 − 0.01 → killed.
- K-HUB: CSLS (k = 10) re-scored Δ ≤ 0, or mutual-NN Δ ≤ 0 → killed. k-occurrence skew reported.
- K-STAGE: any leave-one-class-out Δ ≤ 0.01 → killed (per-class Δ reported).
- K-LEN: equal number of labelled windows per unit (the lab minimum; 5 seeded subsamples, retrieval re-run): mean
  Δ < 0.03 → killed. Spearman of per-subject Δ vs windows per recording and leave-one-subject-out min Δ reported.
- One lab carrying it: covered by the 2-of-3 rule.

## 7. Verdict rule
STRONG = overall pass before kills AND ≥ 2 labs still pass after kills (with the P2 condition).
KILLED = overall pass before kills but < 2 labs after kills.
WEAK = ≥ 1 lab passes after kills, or ≥ 2 labs pass but the P2 condition fails, or ≥ 2 labs show a Holm-significant
positive Δ1 that is < 0.03. NULL = otherwise. BLOCKED = data unreachable (not the case at pre-flight).

## 8. Power
Per-subject SD of paired Δ ≈ 0.05 (W6 observed SEs 0.008-0.010 with 20-40 subjects). SE ≈ 0.010 (BOAS, 25),
0.0115 (SURREY, 19), 0.008 (EYES, 40). Worst Holm level 0.05/8 (z ≈ 2.5). If the true Δ = +0.05, P(Δobs ≥ 0.03 and
significant) ≈ 0.98 (BOAS), 0.96 (SURREY), > 0.99 (EYES) per test. If true Δ = +0.03 it is a coin flip per test.
P2: if the true no-Wake Δ is +0.014 (W6 ds007181), power to reach Holm significance with SE 0.010 is ≈ 0.2 per lab.
So P2 is the weak link by design; that is the point of the confirmation.

## 9. Secondary (reported, no pass/fail)
- Cross-lab retrieval BOAS → SURREY and SURREY → BOAS (z per night, global standardisation on the union; UBM\*,
  PERM\*, HAND z, ART z, AMP z), subject-bootstrap CI on Δ. EYES ↔ ds004148 EC/EO only if time permits (ds004148
  would be rebuilt with W6's recipe); otherwise reported as not run.
- Few-shot label transfer ("auto-label a new recording"): leave-one-subject-out; each new subject's windows labelled
  by majority vote of the k = 10 nearest labelled windows of the other subjects, in UBM\* space and HAND\* space,
  against supervised classifiers trained on the same pile on HANDz (logistic regression C = 1 balanced; LightGBM 200
  trees balanced). Balanced accuracy, Cohen's κ (pooled and per-subject mean). Cross-lab version: pile = other lab.
- Cluster purity and ARI: k-means (k = number of classes, 10 inits, seed 0) on UBM\*, HAND\*, PERM\*, ART\*, AMP z.
- Full arm table (P@1/5/20, mAP, hub skew, per-class P@5) for every lab, P1 and P2.

## 10. Predicted numbers (written before looking)
| | BOAS | SURREY | EYES |
|---|---|---|---|
| HAND\* P@5 (P1) | 0.55 | 0.55 | 0.80 |
| UBM\* P@5 (P1) | 0.59 | 0.58 | 0.82 |
| Δ1 | +0.04 | +0.03 | +0.02 |
| Δ2 (no Wake) | +0.01 | +0.005 | — |
| Δ3 (AMP-residualised, both) | +0.04 | +0.03 | +0.02 |
| ART\* P@5 | 0.40 | 0.40 | 0.80 (blinks track eyes open) |
Prediction: **WEAK** — BOAS passes, SURREY borderline, EYES fails or is killed by ART; P2 positive but not
Holm-significant, so the overall pass fails on P2. Chance: 0.20 (sleep, macro), 0.50 (eyes).

## 11. Rules
Public, consented, de-identified data only; no re-identification; retrieval targets are brain states only; no
diagnosis claims; CPU only, encoder-only CC BY-NC weights, non-commercial; results only to Claire's Drive folder.
