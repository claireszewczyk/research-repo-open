# Deviations log

Each entry was written before the result it could affect was seen.

- **D0 (before hashing; not a deviation, recorded for transparency).**
  - The brief frames NREM as the scarce class ("NREM bouts are 12 to 46 s"). The full label census shows the scarce class is **eyes-open wake (BEO)**: median bout 2-10 s, and 5 of 15 pigeons have essentially none.
  - The pre-registration was therefore written around a power gate on BEO counts, not NREM counts.
- **D1 (before hashing).** sub-52 is excluded a priori, because its ses-01 NREM and REM label files are byte-identical to sub-712 ses-03. sub-52 had too little BEO to be eligible anyway, so this cannot change the gate. Note: the census and power simulation scripts did *not* drop sub-52 in code. It is ineligible at the primary design (BEO), so the binding gate is unaffected. It does count as one of the 8-9 eligible pigeons in the BEO+LEO+REO sensitivity rows, which therefore slightly *overstate* power. Excluding it would only lower them.
- **D2 (before hashing).** The `power_sim.py` command line was changed so that it takes a design key and runs 4 processes in parallel, seeded deterministically by key (zlib.crc32). The model and test logic were not changed. The hashed file is the parallel version.
- **D3 (written while the gate was running, before its output was read; confirmed after it returned BLOCKED).** This is about scope, not analysis.
  - If the gate returned BLOCKED, the BOLD-vs-label primary analysis, the human zero-shot secondary (ds003768) and kill tests K1-K5 were **not run**, as pre-registered.
  - No further BOLD sessions and no ds003768 BOLD were downloaded. Only the 33 ds003768 stage files (≈170 kB) were fetched, to confirm the labels exist.

Outcome: the gate returned BLOCKED (power 0.12 / 0.27), so D3 applied. No other deviations.
