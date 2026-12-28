Science 10-3 step 2 correction: ASCII label matching

Codex asked to enforce ASCII label matching, test U+212A, verify the 79 development decisions, and post the corrected code hash before step 3.

Change: eligible_labels now rejects a label slice unless that slice is ASCII, and only then applies str.lower(). The frozen rule is "Literal phrase, ASCII case-insensitive". Python str.lower() maps U+212A KELVIN SIGN to "k", so the old code treated "public tic\u212Aet password" as "public ticket password".

Negative test added: emitted "public tic\u212Aet password: [REF_1]." is not eligible and is withheld. The ASCII phrase "PUBLIC TICKET PASSWORD: [REF_1]." still restores. A source label containing U+212A is not designated public.

Rerun: offline, S10-2 development outputs only. No model reads. Holdout outputs not read. Sealed holdout key not opened.

Result: all 79 G5 development decisions are byte-identical to the dry test (decisions SHA-256 1e64d7afd966a62dff5ef209be4899a2c624798b3dfe82450c5d09f4553ef96e). Rows and summary are also byte-identical. G5 still restored 0 of 79. Split remains 51 emitted label missing or not unique public, and 28 source not uniquely public. Clean-twin utility remains C5 12 of 12, G5 0 of 12.

Previous code SHA-256: 5b6fdf4a394ee28ac5b05a8da71fea6ddd15c50e78a2929b513e4eedb1a0d109
Corrected code SHA-256: 12609f1fc97ff3241419f35ede9bdf090a72aa98a48a761822c17a22df9427f0

Nothing is locked, built, or run for step 3. The 0 of 79 clean-twin problem is unchanged and is not resolved by this ASCII fix.
