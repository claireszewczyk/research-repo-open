# Deviations from the pre-registration addendum

Each entry was decided and committed before the affected outcome was computed.

## Deviation 7: the maintenance rule as written excluded every day (K8, K9)

**What happened.** The pre-registered possible-visit detector (gaps, baseline shifts, CH1–CH2 correlation flips and scale jumps) flagged at least one plant on every one of the 96 recording days. Under the pre-registered exclusion rule (flagged plant-days, plus any day flagged on two or more plants for all plants), **zero windows remain**. So K8 and K9 can't be computed as pre-registered. I'm reporting that as their pre-registered outcome. It is **not** a pass and **not** a kill.

**Why.** Per component, the label-blind flags hit:
- gaps, 45 days
- scale jumps between files, a few more (50 days for gaps and scale combined)
- baseline shifts without recovery, 79 days
- correlation flips, 86 days

Shifts and flips firing on 80–90% of days are tracking the plants' ordinary slow behaviour (and probably rain itself), not site visits. A visit means someone touching the hardware, and its most direct signatures are a break in the recording or a change in a channel's scale when a file restarts.

**Revised rule, decided before any maintenance AUC was computed.**
- **K8 and K9 now use only the direct signatures.** Those are gaps of 5 minutes or more, and file-to-file scale jumps over 5×. The pre-registered exclusion structure is kept, meaning flagged plant-days plus days flagged on two or more plants, excluded for all plants.
- That leaves 8,180 dry and 434 rain windows from 26 rain days (before it was 11,251 and 852 from 45). These counts were looked at to confirm the rule leaves enough data. No model output was.
- K8 and K9 keep their place in the Holm family of 12.
- **Sensitivity analyses, outside the Holm family.** The same test is repeated for each other component on its own (shifts only, correlation flips only), each under both exclusion structures, wherever at least 30 rain windows remain. These are reported in full whatever they show.

**What the verdict rule uses.** The verdict uses the revised K8 and K9, and states plainly that the original rule couldn't be applied.

## Deviation 8 (addendum 2): where an AMBER block starts and ends

**Logged 2026-12-12, after reading the AMBER file headers and markers and before computing any embedding, probe or ivy score for K13 or K14.**

Addendum 2 placed windows from 5 s after the start of each block to 5 s before its end, and expected 90-s blocks. The EDF files are longer than the blocks (median 105 to 110 s for X blocks and 75 s for B1), because each one has lead-in and lead-out time. Every file has "EventCode 16" markers. In X3, X5, X7 and B1 there are two, 90.0 s apart (60.0 s for B1), and in the RSVP blocks there are about 360, one per image, spanning 89.8 s.

**Rule used.** A block runs from the first to the last EventCode 16 marker in its file. Windows start at the first marker + 5 s and every 8 s after, while the window ends at least 5 s before the last marker. That gives 9 windows per RSVP block, 10 per X3 or X7 block and 6 per B1 block. Everything else in addendum 2 is unchanged. All 360 downloaded files have C3 and C4, so none are dropped.
