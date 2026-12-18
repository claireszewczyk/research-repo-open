"""EXPLORATORY, POST HOC (not pre-registered): how much does the declared electrode position alone change the zero-shot result?
Same mouse windows, same human probe (trained at Fp1); only the declared mouse position changes."""
import json, sys, numpy as np
OUT = sys.argv[1]; sys.argv = sys.argv[:1] + ["../results"]
import analysis as A
from r2lib import WORK, fit_probe, preprocess_1ch, per_animal_auc
H = np.load(f"{WORK}/human.npz"); M = np.load(f"{WORK}/mouse.npz")
HF = A.feats("human", H["x"], H["pos"], ["UBM"]); m, C = fit_probe(HF["UBM"], H["y"], H["g"])
out = {}
for ch in ["Fp1", "Fz", "Cz", "Pz", "Oz", "C3", "T7", "O1"]:
    _, p = preprocess_1ch(np.random.default_rng(1).standard_normal(128 * 40), 128, [0.0], ch=ch)
    F = A.feats(f"mouse_pos{ch}", M["x"], np.repeat(p[:1], len(M["y"]), 0), ["UBM"])["UBM"]
    S = A.scores(A.lp(m, F))
    out[ch] = dict(P1=per_animal_auc(M["y"], S["nrem_w"], M["g"], 1, 0)[0], P4=per_animal_auc(M["y"], S["rem_nrem"], M["g"], 2, 1)[0],
                   share_called_wake=float((m.predict(F) == 0).mean()))
    print(ch, out[ch], flush=True)
json.dump(dict(note="EXPLORATORY post hoc; human probe trained at Fp1; mouse declared position varied", results=out), open(OUT, "w"), indent=1)
