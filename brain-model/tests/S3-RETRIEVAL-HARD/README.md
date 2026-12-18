# S3, UBM retrieval vs the hardest handcrafted baseline

**Verdict NULL.** See `verdict.md` for the paragraph, `dinner_version.md` for plain words, and `docs/results.md` for the numbers.

Frozen UBM-base (encoder only, CPU, no training) was compared with HAND+ART+AMP at label-free retrieval of brain states from other people. The test ran on 3 new sleep labs and 2 new rest labs. UBM passed 1 of 8 pre-registered tests (FRANCE eyes-closed/eyes-open, +0.035, clean on every kill). In sleep it ties the baseline once Wake is left out.

## What's here

| path | what |
|---|---|
| `verdict.md` | one paragraph, starts with the verdict word |
| `dinner_version.md` | plain-words summary |
| `docs/preregistration.md`, `docs/00_hashes.txt` | the plan and its SHA-256 hashes, uploaded at 03:54 UTC before any metric |
| `docs/premortem.md` | skeptic and signal-engineer demands, boring twins, ranked failure modes |
| `docs/deviations.md` | D-1 caching before the hash, D-2 pretraining-overlap split, D-3 one unreadable EESM19 night. Each was logged before results existed. The two timestamped copies in Drive (05:38 and 06:30 UTC) show the order. |
| `docs/results.md` | full write-up with kills, per-class results and predictions vs outcomes |
| `results/` | `tables.md`, `primary.csv`, `kills.csv`, `per_class.csv`, `all_arms.csv`, `pretrain_split.md/.json`, `results.json` |
| `code/` | `s3lib.py`, `build.py`, `make_lists.py`, `analyze.py`, `make_tables.py`, `posthoc_pretrain.py`, `run_build.sh`, and `rerun.sh`, which reruns everything end to end |

Left out of Drive because of size or the text-only upload limit are the raw recordings (re-downloaded by `rerun.sh`), the per-unit feature caches (`.npz`, about 140 files) and `results_partial.json` (same content as `results.json`).

## Data and licences

| lab | source | licence | units | in UBM pretraining? |
|---|---|---|---|---|
| HMC | Hugging Face mirror of the HMC sleep staging database, shards 3–5 | CC BY 4.0 | 20 nights (SN026–SN045) | likely yes (Alvarez2022Haaglanden in `configs/eeg.yaml` extended, used by the released sizes) |
| ZAN | OpenNeuro ds007181 (S3 mirror) | CC0 | 20 nights | no |
| EESM19 | OpenNeuro ds005185 | CC0 | 19 nights (sub-013 unreadable) | no |
| FRANCE | OpenNeuro ds005305 | CC0 | 40 people | no |
| CUBA | OpenNeuro ds007823 | CC0 | 40 people | no |

All data are public and de-identified. Retrieval targets are brain states only, with no person matching and no diagnosis claims. The UBM weights are CC BY-NC and were used for non-commercial research on CPU at $0.

## Another round?

**No more rounds of "UBM vs handcrafted features for label-free sleep staging."** S2 and S3 now agree across 5 sleep labs. UBM's edge in sleep is Wake, and without Wake it ties a strong handcrafted baseline. The two places UBM keeps winning cleanly are eyes-closed vs eyes-open rest (S2 +0.057, S3 FRANCE +0.035) and Wake. A round is worth it only if it goes after those, or settles the pretraining question.

## Next 3 tests

1. **Pretraining-exposure test on HMC.** Use the full HMC set (all shards, 151 nights) and compare nights in NeuralBench's held-out test split (31 subjects, never in pretraining) with nights the model probably saw. The pipeline and baseline stay the same. If UBM's lead over HARD shrinks on held-out nights, memorisation explains part of the HMC result. This also feeds the A1 audit.
2. **Eyes-closed vs eyes-open replication on 4 clean rest labs.** Use labs outside pretraining with long within-file EC/EO blocks (CUBA's short blocks gave only 620 queries). Pre-register against HARD with an AMP-residualised arm as a co-primary, because FRANCE's gain fell to +0.013 once amplitude was also removed. Stay in retrieval only, which keeps it out of S4's auto-labelling lane.
3. **Is the Wake edge real?** Retrieve Wake vs sleep with movement and muscle matched. Pair Wake epochs to sleep epochs with equal chin-EMG and EOG power, or use quiet Wake only, and see whether UBM still beats HARD. If the edge vanishes, UBM is reading arousal-related muscle and eye activity better than the hand features, and that says nothing about brain state.
