# W3 #62 Pigeons asleep in the scanner (UBM discovery, wave 3)

**Verdict: BLOCKED.** See `verdict.md`, or `dinner_version.md` for plain words.

This was one cloud session on 16 Dec 2026, CPU only ($0 GPU). Non-commercial research only: UBM weights are CC BY-NC 4.0; ds004465 and ds003768 are CC0. Nothing was emailed, submitted or posted. No blocked host was needed.

## Where to start
1. `verdict.md`: one paragraph.
2. `docs/results.md`: the danger-ranked oddities, label census, power gate table and technical dry run.
3. `docs/preregistration.md` and `docs/00_hashes.txt`. The SHA-256 was written at 20:47 UTC, before the gate ran and before any BOLD-vs-label analysis.
4. `docs/premortem.md` (reviewer demands, boring twins, ranked failure modes), `docs/01_preflight.md` (the 6-step checklist), `docs/deviations.md` (D0-D3).

## What was done
- Read round2_extract.md, the scout's feasibility.md, and the CHECK verdicts (home-turf, preprocessing, pre-flight). The "CHECK readout" folder didn't exist yet, so the brief's default readout was pre-registered.
- Full label census of all 32 sleep sessions (`code/label_census.py`), plus label audits (`code/label_audit.py`): 60-s sound phase-locking and duplicate files.
- Technical dry run of the pre-registered BOLD→"EEG" route on one session, without labels (`code/build_session.py`).
- Binding power gate (`code/power_sim.py`, `code/run_gate.sh`): 200 simulations per cell on the real per-pigeon counts. Result: BLOCKED.
- Not run, by the pre-registered gate: the primary, secondary (ds003768 zero-shot), kill tests, PERM, and the shuffled-label null.

## Files
| path | what |
|---|---|
| `code/rerun_all.sh` | single rerun script (about 15 min) |
| `code/label_census.py`, `code/label_audit.py` | label-only census and audits |
| `code/power_sim.py`, `code/run_gate.sh` | binding power gate G1 |
| `code/build_session.py` | pre-registered BOLD→UBM route (PCA-8, ×6, 2-s windows, PERM seed 7) |
| `results/label_census.json` | per-pigeon wake/NREM windows and bouts for each span and wake definition |
| `results/power_gate.json`, `results/power_gate_table.csv`, `results/power_gate_part*.log` | every power cell, nulls (Δ = 0) included |
| `results/label_audit.json` | Rayleigh 60-s phase-locking per session and state; identical label files |
| `results/dryrun_sub-29_ses-01_S6.json` | technical dry run summary |


## Does this deserve another round?
No, not on ds004465. Eyes-open wake is too scarce and partly sound-evoked. Only revisit with an avian dataset that has long spontaneous wake bouts and ≥20 birds. None is known to be reachable here.
