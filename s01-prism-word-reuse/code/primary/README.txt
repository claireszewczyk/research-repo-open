Who writes the next prompt? | Internal primary analysis | 21 Dec 2026
Use Python 3.10+ standard library. Run python3 -B -m unittest and then
python3 -B run.py < conversations.jsonl > reproduced.json
diff -u results.json reproduced.json
Source https://raw.githubusercontent.com/HannahKirk/prism-alignment/main/data/conversations.jsonl
Digest pinned in run.py. No text, user IDs or individual results saved.
Locks v1 904e1507, v2 40ebceb9, v3 d2636f63. Phase 1 verified all
353 pairs had valid choices, continuations, distinct identities and
nonempty follow-ups on these exact bytes. No such exclusions.
Of 8,011 openings, 7,529 had a unique maximum, 68 had three top
answers and 61 had four. From 353 exact top pairs across 290 people,
12 lacked exclusive words on one side and 8 on both. Retained 333
pairs across 275 people. Both floors hold. No language restriction.

For each response, take distinct tokens absent from the opener and
every other reply. What fraction occurs in the next human message?
The mean paired difference in these shares was +1.730 percentage
points (continued 2.633%, rival 0.903%). 77 positive, 44 negative,
212 tied. The two-sided 95% interval excludes zero (+0.704 to +2.924
points). This is a difference in shares of reply vocabulary reused,
not the percentage of people who copied wording.

Implementation details for audit where the lock did not specify them:
Pair-weighted mean, exact fractions before cluster aggregation. Draw
as many people as observed with replacement via Python Random.choices,
keeping whole clusters with multiplicity. Average over all pairs drawn.
Use 10,000 draws, seed 20261221 reset per analysis, percentile interval
with inclusive linear interpolation. Reject zero if outside this interval.
Use first eligible appearance order in each subset. One per person uses
Random.choice from eligible pairs in file order with the same seed and
a fresh generator. Exclude aleph on either tied side for that check.

Sensitivity estimates in percentage points and 95% intervals
Four replies only       283 pairs   237 people   +1.903 [0.704, 3.272]
No aleph in pair        317 pairs   261 people   +1.532 [0.566, 2.734]
One pair per person     275 pairs   275 people   +1.904 [0.733, 3.281]

Assignment is at most quasi-random. The earlier stored tied answer
continued in 353/353. The codebook describes random order, but actual
display order is unknown. Pre-choice balance cannot prove randomization.
Both answers were visible. These results describe an association in
this sample. Independent audit pending. No publication.
