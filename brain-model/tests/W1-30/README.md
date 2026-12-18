# Idea #30: lithium cell voltage curves read as EEG (UBM discovery round 2, parallel session)

**Verdict: NULL** (docs/verdict.md). The UBM probe ranks the other lab's cells backwards (ρ = −0.48), and plain charge duration ranks them at ρ = 0.98.

**Round 3?** No. This idea doesn't deserve a round 3. UBM loses to scrambled weights even within one lab, and the cross-lab signal is extrapolation noise that file length beats.

## Where to start
1. docs/verdict.md, one paragraph.
2. docs/results.md, with every number, the kill tests and the "weird things ranked by danger" list. Read item 1 there before quoting any positive-looking number from results/kills.json.
3. figures/cross_lab_scatter.png and figures/null.png.
4. docs/preregistration.md plus .sha256 (hash `e087ccb7…b73`, committed at 02:18 UTC, before the primary download), then docs/deviations.md (D1–D5) and docs/premortem.md (reviewer demands, boring twins, premortem).

## What was done
- **Primary.** HUST LFP cells (bsebench-org/hust-lfp-health-2022-raw on Hugging Face), 76 cells and 13,566 charge curves.
- **Second lab.** Aalborg forklift LFP cells (bsebench-org/aalborg-forklift-lfp-vilsen-2023-raw), 3 cells and 161 checkups. HNEI was rejected before download because it's a relaxation study with no ageing range. Severson wasn't used because no charge segment lines up with HUST's.
- **Window.** A fixed normalised-charge band [0.10, 0.60] of each charge, so every window has the same length. Duration (DUR) is given to HAND on purpose. LIN-RAW (ridge on raw volts) is reported as the obvious-cheat baseline.
- **Comparisons.** UBM (small, frozen) against PERM (scrambled weights, 3 seeds), HAND, LIN-RAW, DUR, LEVEL2 and CYC, all with a ridge probe. Within-lab uses by-cell 5-fold. Cross-lab trains on all HUST and tests on Aalborg untouched.
- **Statistics.** Holm over 4 tests, a cluster bootstrap, a 200-rep shuffled-label null, and kill tests K1–K5.

## Rerun
`code/run_all.sh` reruns everything: synthetic dry run, download, windows, embeddings, analysis and figures. It takes about 1.5 hours on 4 CPUs. The venv recipe is at the top of the script. File map:

| File | What it does |
|---|---|
| `code/build_windows.py` | Labels and V(q) curves. Aalborg label fix D2 is inside |
| `code/embed.py` | UBM, PERM, HAND and RAW features |
| `code/analysis.py` | The pre-registered analysis |
| `code/figures.py` | Figures |
| `code/exploratory_domain_shift.py` | The exploratory domain-gap check |
| `code/remotezip.py` | Ranged reads from the Hugging Face zips |
| `code/safepkl.py` | Restricted unpickler for the HUST pickles |

## results/
| File | Contents |
|---|---|
| `primary.json` | Every ρ, MAE, R², AUC, per-cell ρ, CIs, H1–H4 with raw and Holm p, counts, the verdict by rule |
| `null.json` | 200-rep shuffled-label null (all values) |
| `kills.json` | K1–K5 |
| `exploratory_domain_shift.json` | Exploratory, not pre-registered |
| `predictions.npz` | Every held-out prediction |
| `build_log*.json*` | Window counts. The Aalborg line in `build_log.jsonl` predates fix D2, and `build_log_aalborg.json` is the one used |
| `dryrun_synthetic/` | The synthetic dry run |
| `analysis_log_run1.txt` | The run before the D5 reporting fix |

## Still open
- Aalborg has only 3 cells. A sturdier cross-lab test would pair HUST with Severson 2019 (same A123 cell model) using a segment both share, perhaps a rate-matched discharge from a subset of HUST protocols. I wouldn't spend round 3 on it given these numbers.
- Aalborg Cell1, rounds 38–48, has charge durations that disagree with its capacity label (results.md, danger item 3). This wasn't investigated further.
- The tiny UBM model wasn't run. It wasn't pre-registered and wouldn't change a NULL this clear.

## Rules followed
Public CC BY 4.0 battery data, no people involved. UBM weights are CC BY-NC and used only for non-commercial research, encoder only, CPU only, $0 GPU. Nothing was emailed, submitted or posted. No blocked hosts were needed and there's no by-hand checklist. Round 2's #38 and its mouse kill tests weren't touched.
