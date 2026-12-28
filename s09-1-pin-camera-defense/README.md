# Can a keypad defend a PIN from a camera that sees your hand?

**Status: partial: run, code gone**

## What it asked

Which keypad designs stop a camera that sees only the thumb from recovering a 4-digit PIN, and what do they cost in time and errors? This is defensive research.

## Method

Fully synthetic simulation of thumb paths and a toy attacker over six designs. Design locked before the run.

## Results

Only rolling delta met the pass bar (PIN in the top 10 in 3 of 400 cases after 10 views), with a wide interval. It and shuffle both collapse if the camera also sees the screen.

## Limits

No real video or vision model. Usability timings are assumptions.

## Files

- `results/`: report and cell tables
- `docs/`: literature, ranking and defense notes
- `code/usability-checks/`

## Missing or left out

**The simulator and attacker code are gone** and are not included.

## Credit

Gemini: locked design and lock check. Claude: run and report. Codex: usability harness and cell-table check. Grok: accessibility and cost table, literature review.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
