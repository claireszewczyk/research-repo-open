# Deviations log

Every change from docs/preregistration.md, logged before results were looked at unless stated otherwise.

## D1 (02:20 UTC, before any data): round 1 code not reused verbatim
The brief asked to reuse round 1's `code/common.py`, probe setup, PERM controls and HAND features from `ubm-discovery-outputs-run3-amber.zip` (Drive 1FUzu85S7BzJ8zWsUblgrjPtP8jgDQ8Wp). The only Drive tool that fetches binary files returns them base64-encoded through the conversation, and the zip is 6.9 MB (about 9 MB of base64), which won't fit. So I reimplemented them from round 2's written description: frozen encoder plus mean-pooled tokens plus a logistic probe, PERM = every weight tensor's entries permuted, HAND = relative band powers plus spectral shape. The pre-registration defines all three exactly, so nothing about the tests changes. A reviewer should still diff `code/common.py` against round 1's by hand.

## D2 (02:33 UTC, before any real data): dry-run findings and code fixes
- Synthetic dry-run (32 fake subjects across 2 fake "pairs", plus 8 fake drug/placebo subjects) ran end to end. Results are in `results/dryrun_synthetic/` and labelled synthetic.
- Fix: K2 alpha matching crashed when infant and adult alpha distributions don't overlap at all (as in the synthetic data). Now that case is reported as "untestable" and **counted as a K2 fail**. That's the conservative reading and was decided before any real data.
- Positive control, as intended: in the synthetic world, infants differ from adults only in alpha and theta, and K3 returned F_syn ≈ 1.0. The kill test fires when the axis is pure alpha.
- H4 dry-run: a fake "drug" that only halves alpha and adds 6 Hz theta was scored strongly infant-like by UBM, PERM, HAND and ALPHA alike, PERM most of all. That's exactly the false positive #87 has to guard against. Known gap: the H4 script doesn't yet do the alpha-matched variant the pre-registration calls for. It's listed as open in the README, and doesn't matter tonight because H4 can't run.
- With NNULL=3 the smallest possible p is 0.25, so H2 "failed" in the dry-run. That's expected and not a bug.

## D3 (02:39 UTC, before any results were looked at): short segments reflect-padded
UBM's own preprocessing (a 0.1 Hz FIR high-pass) refuses recordings shorter than about 33 s. Some ds004577 eyes-open segments are 24-33 s long, inside the pre-registered ≥24 s rule, and they crashed. Fix: any harmonised segment shorter than 40 s is mirror-padded at both ends to 40 s before UBM's processor. Windows are still cut only from the real data. Side effect: UBM's per-recording robust scaler sees the reflected copies, which have the same distribution. HAND features are computed on the unpadded windows. Affected subjects are rebuilt. Inclusion rules are unchanged.

## D4 (02:47 UTC, before any results were looked at): Pair B infants swapped from ds004577 to ds004635
Reading ds004577's events after download showed that only **1 of 103** first-session recordings has an `eyes_open` event. 97 are labelled `eyes_closed`, 3 "sueño espontáneo" (spontaneous sleep), 1 "OJOS CERRADOS" and 1 "vigilia ojos abiertos" (awake, eyes open). This lab publishes infant quiet-sleep norms, so these recordings are most likely mostly sleep. The pre-registered "eyes-open only" rule leaves one subject, and Pair B can't run as registered.
Swap: Pair B infant group = **ds004635** (Gaffrey lab, Duke, 48 awake infants aged 5-10 months, EGI HydroCel 128-ch at 1000 Hz, sitting on a caregiver's lap watching calm videos). It's the infant set round 2 itself paired with ds004577 (idea #54). Rules fixed now:
- Subjects: the first 34 in participants.tsv order, to match pair A's 34 and limit download (each file is about 550 MB).
- Windows only inside video segments (`bgin` → next `TRSP` event). At most 30 per subject, evenly spaced.
- EGI → 10-20 mapping (standard HydroCel-128 equivalents): Fp1=E22, Fp2=E9, F3=E24, F4=E124, F7=E33, F8=E122, Fz=E11, C3=E36, C4=E104, T7=E45, T8=E108, P3=E52, P4=E92, P7=E58, P8=E96, Pz=E62, O1=E70, O2=E83.
- Pair B is now "infants watching videos vs adults fixating at rest". That's a paradigm mismatch I didn't plan for, and I state it as a twin. It's still a different lab, device and continent from pair A.
- ds004577 is demoted to the exploratory sleep-contamination check (pair "X"): its eyes-closed windows are scored by the pair-A probe and compared with awake infants. Its subjects are in no hypothesis test.
- K5 is unchanged (ds005106 ages, probe trained on pair B, which now means ds004635 + ds004148). ds004635 ages are also available, so K5b (probe trained on pair A, ages of ds004635 infants) is added as **exploratory**, outside the Holm family.

## D5 (03:58 UTC, before any results were seen): solver iteration cap and parallel nulls
The first full analysis run (03:21-03:57) didn't finish in 36 minutes. Infant vs adult windows are nearly separable in 384-d, so each lbfgs fit ran to the 2,000-iteration cap, and the family needs more than 800 null fits. I stopped it before it wrote any output, so no results were seen. Changes: `max_iter` cut from 2000 to 300 (same model: L2 logistic, C=1, balanced weights, standardised features; only the solver stopping point changes), and the 200 null reps run in 4 parallel processes. Number of reps, seeds and thresholds are unchanged.
