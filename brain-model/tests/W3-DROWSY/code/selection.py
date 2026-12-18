"""Pre-registered sample draw (label counts only; no EEG looked at).
Primary: ds004120 ses-01 run-1, sites T1 (64-ch) and T3 (256-ch), drive >= 40 min, >= 15 isolated
departure/control pairs, not known-bad (sub-04). Seeded draw: 8 T1 + 14 T3, plus ordered reserves.
Second: ds004118 Calibration, people (legacy lab ID) NOT in the primary draw, first recording per person
with >= 6 pairs, cap 20 (seeded order), plus reserves.
"""
import csv, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = "DATA_DIR/w3drowsy"; DATA = "DATA_DIR/data"
rng = np.random.default_rng(37)

def sizes(ds):
    s = {}
    for l in open(f"{DATA}/s3list/{ds}.txt"):
        a, k = l.split()
        if k.endswith("_eeg.set"):
            s[k.split("/")[-1].replace("_eeg.set", "")] = (k, int(a))
    return s

part20 = {r["participant_id"]: int(r["legacy_labID"]) for r in csv.DictReader(open(f"{DATA}/meta/ds004120/participants.tsv"), delimiter="\t")}
sv20 = json.load(open(f"{ROOT}/results/label_survey_ds004120.json"))
sz20 = sizes("ds004120")
pool = {"T1": [], "T3": []}
for f, v in sorted(sv20.items()):
    base = f.split("__")[-1].replace("_events.tsv", "")
    sub, ses = base.split("_")[0], base.split("_")[1]
    lab = part20[sub]; site = "T1" if lab < 2000 else ("T2" if lab < 3000 else "T3")
    if site == "T2" or ses != "ses-01" or not base.endswith("run-1") or sub == "sub-04":
        continue
    if v["dur_min"] >= 40 and v["n_pairs"] >= 15:
        pool[site].append(dict(rid=f"ds004120_{sub}", base=base, site=site, legacy=lab, key=sz20[base][0],
                               bytes=sz20[base][1], n_pairs=v["n_pairs"], events=f"{DATA}/meta/{f}"))
draw = {}
for site, n in (("T1", 8), ("T3", 14)):
    order = rng.permutation(len(pool[site]))
    draw[site] = [pool[site][i] for i in order]
primary = draw["T1"][:8] + draw["T3"][:14]
reserves = {s: draw[s][8 if s == "T1" else 14:] for s in draw}
used_people = {r["legacy"] for r in primary} | {r["legacy"] for s in reserves for r in reserves[s][:3]}

part18 = {r["participant_id"]: int(r["legacy_labID"]) for r in csv.DictReader(open(f"{DATA}/meta/ds004118/participants.tsv"), delimiter="\t")}
sv18 = json.load(open(f"{ROOT}/results/label_survey_ds004118.json"))
sz18 = sizes("ds004118")
best = {}
for f, v in sorted(sv18.items()):
    base = f.replace("_events.tsv", ""); sub = base.split("_")[0]; lab = part18[sub]
    if lab in used_people or v["n_pairs"] < 6 or base not in sz18:
        continue
    if lab not in best:  # first (lowest-numbered) session with >= 6 pairs
        site = "T1" if lab < 2000 else ("T2" if lab < 3000 else "T3")
        best[lab] = dict(rid=f"ds004118_{base.replace('_task-Drive', '')}", base=base, site=site, legacy=lab,
                         key=sz18[base][0], bytes=sz18[base][1], n_pairs=v["n_pairs"],
                         events=f"{DATA}/meta/ds004118/{f}")
cand = sorted(best.values(), key=lambda r: r["legacy"])
order = rng.permutation(len(cand))
second = [cand[i] for i in order]
sel = dict(primary=primary, reserves=reserves, second=second[:20], second_reserves=second[20:],
           pool_sizes={k: len(v) for k, v in pool.items()}, second_pool=len(cand))
json.dump(sel, open(f"{ROOT}/results/selection.json", "w"), indent=1)
print(sel["pool_sizes"], "second pool", len(cand))
for r in primary: print("P", r["rid"], r["site"], r["n_pairs"], round(r["bytes"] / 1e9, 2))
for r in second[:20]: print("S", r["rid"], r["site"], r["n_pairs"], round(r["bytes"] / 1e9, 2))
