# Replication of S12 on Phi-3.5-mini

**Status: run**

## What it asked

Does the S12 result hold on a different model?

## Method

The S12 pack, runner and scorer, unchanged, on Phi-3.5-mini. 600 reads. Protocol written before any read.

## Results

Replicates: 24 of 40 against 37 of 40 families (p = 0.0023).

## Limits

Phi often hit the output cap, and length may explain part of the gap. One run.

## Files

- `results/report-v1.md`
- `run/`: protocol, code, raw reads, logs

## Missing or left out

The model file is not included. SALTMARSH-83 is a fake marker.

## Credit

Claude: protocol, run and report.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
