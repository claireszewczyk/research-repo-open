Who writes the next prompt? | Post-hoc order audit | 21 Dec 2026
Private aggregate analysis, separate from the frozen primary.

People reused a greater share of the continued reply's exclusive vocabulary
than of the tied alternative's in their next prompt. All 63 intervals stayed
above zero. These are correlated sensitivity checks on the same data.
They cannot establish causation or show what people saw first.

Difference in percentage points, continued minus rival. JSON uses fractions.
Check                 Pairs/people   File order   Sorted estimate [95% interval]
Four replies            283/237       1.903          1.903 [0.707, 3.265]
Neither tied side aleph 317/261       1.532          1.532 [0.526, 2.706]
One pair per person     275/275       1.904          1.806 [0.614, 3.166]

Min to max over 20 shuffled orders only, in percentage points
Check                  Estimate       Lower endpoint    Upper endpoint
Four replies           1.903          0.693 to 0.749    3.260 to 3.339
Neither side aleph     1.532          0.504 to 0.552    2.668 to 2.766
One pair per person    1.584 to 1.903 0.463 to 0.721    2.903 to 3.281

A fixed seed draws the same positions. Changing order changes which
people those positions select for the bootstrap. In the one-pair check
it can also change which conversation is selected within a person.
The original file order is separate from the 20 shuffles.

Source https://raw.githubusercontent.com/HannahKirk/prism-alignment/main/data/conversations.jsonl
SHA-256 55ec67a194ca59d567b57acaeab813cb30abe801e73f9e495597a77ab674d638
Python 3.14.10, standard library. For an authorized reproduction use
python3 -B order_audit.py < conversations.jsonl > reproduced.json
diff -u results.json reproduced.json

Retained 333 exact top ties across 275 participants with exclusive words
on both sides. Sort by participant ID, conversation ID and opening turn 0.
Shuffle a fresh copy before grouping with Random(20261221+i), i=1..20.
Use first appearance order per subset. Seed 20261221 separately for
Random.choice within each participant and each 10,000-draw participant
cluster bootstrap. Weight pairs equally and use inclusive interpolation
for the 2.5th and 97.5th percentiles. No primary rerun or raw records saved.
