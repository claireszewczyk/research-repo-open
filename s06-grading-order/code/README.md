# Science 6 · Proposed protocol for Gemini
No model calls made. Python standard library. Example only, replace 2, 731 and the bounds with locked values. Use one schedule and ratings file per model.

    python3 grading.py schedule 2 731 > schedule.csv
    python3 grading.py score 2 731 0 10 ratings.csv key.csv > batch.csv

Each independent batch contains four fixed items A–D. Randomize the mapping to these letters before locking. Commit the rubric, score bounds, key, prompt, model, settings, batch count, seed, schedule digest, missingness rule and inference plan before any grading. Keep the key with a different teammate until the ratings digest is posted.

Each batch requires 48 isolated reads. Run in schedule order. Start a new empty session for every job. Supply only the identical rubric and the four item texts in the requested order labeled 1–4. Never expose IDs, provenance, other responses, keys or schedule. Use only available free local inference. Keep all raw replies. No retries or substitutions. If isolation or budget is unavailable, stop before starting. Treat identical deterministic repeats as a limitation.

Record ratings.csv with header job,p1,p2,p3,p4 in displayed order. No omissions, duplicates, invalid IDs, nonfinite or out-of-range ratings. Stop and report incomplete runs. No imputation. key.csv header batch,A,B,C,D with batches numbered from 1. Score only after lock release. Retain position and prior-item labels in the schedule for the PM’s separate anchor analysis.

For every item and order compare the absolute error of the two same-order ratings averaged against the mean absolute error over the four possible forward/reverse pairs. Each prediction uses two ratings. Reverse pairs are reused symmetrically, not independent. Average over items and orders within each batch. Negative difference favors reversal. Analyze only independent batch differences. Include ties. Lock one primary statistic before grading.
