"""Exploratory 2 (not pre-registered, run after seeing results): is UBM's eye/EEG-only gain the
perturbation context (boring twin T6)? CTX = time on task, perturbation count, time since perturbation."""
import os, sys, json
import numpy as np
sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analysis as A
D = A.load_group("primary"); out = {}
c, _ = A.lodo(D, dict(hand="Hz", cols=A.CTX)); out["CTX alone"] = float(np.mean(list(c.values())))
p, _ = A.lodo(D, dict(hand="Hz", cols=["n_perturb", "since_perturb"])); out["perturbation features alone"] = float(np.mean(list(p.values())))
for arm in ("small", "small_perm", "base"):
    a, _ = A.lodo(D, dict(hand="Hz", cols=A.CTX, ubm=arm)); r = A.paired(a, c, D)
    out[f"{arm}+CTX vs CTX"] = {k: r[k] for k in ("a", "b", "delta", "ci", "p_signflip")}
# fraction of departure vs control windows containing a perturbation onset
fr = {}
for d in D:
    i = A.HAND_NAMES.index("n_perturb"); fr[d["rid"]] = (float((d["H"][d["y"] == 1, i] > 0).mean()), float((d["H"][d["y"] == 0, i] > 0).mean()))
out["share of windows with >=1 perturbation onset (departure, control), mean over drivers"] = [float(np.mean([v[0] for v in fr.values()])), float(np.mean([v[1] for v in fr.values()]))]
json.dump(out, open(f"{A.ROOT}/results/exploratory2.json", "w"), indent=1); print(json.dumps(out, indent=1))
