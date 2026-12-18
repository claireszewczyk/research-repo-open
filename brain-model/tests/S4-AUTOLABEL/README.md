# S4 cross-lab auto-labelling of sleep

Can a labelled sleep archive from some labs stage a NEW lab's unlabelled nights better by nearest-neighbour voting in
frozen UBM space (S2's label-free retrieval recipe) than by the usual supervised handcrafted classifiers trained on
the same archive? Pre-registered. Leave-one-lab-out over 4 labs, 12 ordered pairs, and L1/L3/L10 labelled-target
curves.

**Verdict: NULL.** 1 of 4 target labs passes before kills (Surrey, +0.087 κ) and 0 after: Surrey dies on the no-Wake
kill. BOAS −0.050, ZAN −0.086, HMC +0.005. See `verdict.md`, `docs/results.md` and `dinner_version.md`.

**Pretraining overlap (post hoc, D-4):** HMC is in UBM's EEG pretraining set (`universal_brain/configs/eeg.yaml`
L106). BOAS, Surrey and ZAN are not. **On unseen labs only, the verdict is also NULL** (BOAS −0.064, Surrey +0.105
but killed by no-Wake −0.026, ZAN −0.068). The seen lab, HMC, was a tie (+0.005). See the split table in
`docs/results.md`.

**Another round in this lane: no.** UBM space transfers across labs (far above scrambled weights) and is a slightly
better neighbour space than handcrafted features. A trained handcrafted classifier recovers that, and the remaining
wins come from Wake-heavy nights. Not a hit, so per the standing direction there is no pivot.

## Contents
- `verdict.md`: one paragraph. `dinner_version.md`: plain words.
- `docs/preregistration.md` + `docs/00_hashes.txt` (hashed 04:02:39 UTC and uploaded to Drive at 04:03 UTC, before any
  κ), `docs/premortem.md` (skeptic and signal-engineer demands, boring twins, ranked failure modes),
  `docs/deviations.md` (D-0 to D-4; none affects a primary number), `docs/results.md`.
- `results/`:
  - `tables.md`: every table.
  - `primary.csv`, `kills.csv`, `pairs.csv`, `curves.csv`.
  - `results.json`: everything, including the verdict, Holm, kills, curves, F1 and confusion matrices.
  - `posthoc.json`: D-2, the per-night Wake analysis and the S2-pair replication.
  - `posthoc_unseen.json`: D-4, the seen vs unseen pretraining split.
- `code/`:
  - `rerun.sh`: one script: venv → unit lists → self-test → build → analyze → tables.
  - `s4lib.py` (S2 definitions unchanged, plus ZAN/HMC loaders), `make_lists.py`, `build.py`, `run_build.sh`,
    `analyze.py`, `make_tables.py`, `posthoc.py`, `posthoc_unseen.py`.

## Data (public, de-identified; licences recorded)
| lab | source | licence | nights used |
|---|---|---|---|
| BOAS | OpenNeuro ds005555 (Bitbrain, Spain), PSG, human-consensus stages | CC0 | first night of persons ranked 26-41 by `pid` (16; disjoint from S2) |
| SURREY | OpenNeuro ds005207 (Surrey, England), PSG | CC0 | all 19 PSG nights |
| ZAN | OpenNeuro ds007181 (Chongqing, China), PSG, 3-scorer majority | CC0 | first 16 subjects with PSG (sub-51 excluded, truncated) |
| HMC (**in UBM pretraining**) | Hugging Face `dronefreak/HMC-Sleep-Staging`, an unofficial mirror of the Haaglanden Medisch Centrum database (Netherlands) | CC BY 4.0 (mirror's `original/LICENSE.txt`) | SN001-SN017 (16 recordings; SN014 absent) |

EEG F4, C3, C4 and O2 (mastoid-referenced) in every lab. EOG1 is used only in the artifact twin and the "with EOG"
condition. ZAN and HMC are clinical cohorts: only sleep stages were used, no clinical or participant file was read,
and nothing here is a clinical claim. No person matching. Labels are sleep stages only.

Not uploaded: the raw data (deleted after caching) and the cached features (~546 MB of npz), because the Drive
connector takes only small text files. `code/rerun.sh` rebuilds everything in about 1.5 h of caching plus about 2 h of
analysis on 4 CPUs. No blocked host was needed and no dataset needed a registration form, so there is no by-hand
list.

## Next 3 tests
1. **Mechanism check: stage-mix-robust normalisation.** Post hoc, per-night z looks like the weak point. A night
   with little Wake gets its most "awake-looking" epochs pushed towards Wake, and kNN-UBM\* predicts 25-30% Wake in
   every lab. Pre-register per-night robust or quantile normalisation, applied to both arms, on 2 new labs (e.g.
   EESM19 ds005185 and more ds007181 nights). If kNN-UBM\* still only ties, close the sleep-staging use case for
   good.
2. **Label-shift correction on the neighbour side.** EM prior adaptation lifted supervised κ by up to +0.06 in BOAS
   and ZAN and hurt it in Surrey and HMC. Test vote-fraction EM adaptation for kNN-UBM\* against EM-adapted GBM, with
   the adaptation-or-not choice made on a held-out lab. This is cheap: everything is cached.
3. **N3 / slow-wave transfer only.** kNN-UBM\*'s one non-Wake strength was N3 (HMC F1 0.72 vs 0.58; Surrey 0.79 vs
   0.76). Pre-register a binary N3-vs-N2 cross-lab test against delta-power/slow-wave HAND plus a tuned GBM, with
   K-ART and the amplitude twin. If UBM's sleep edge is anywhere, it is in deep sleep, not Wake.

UBM weights are CC BY-NC 4.0, so this is non-commercial research. Encoder only, CPU only, $0 GPU. Nothing was
emailed, submitted or posted.
