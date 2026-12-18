"""POST HOC (not pre-registered): symmetric amplitude residualisation. The pre-registered K2 residualised only UBM* on
AMP and compared with un-residualised HAND*. Here both UBM* and HAND* are residualised on the same AMP features
(same transform), and also on RMS-only (no line-noise term)."""
import json, sys, numpy as np
sys.path.insert(0, "."); import analyze as A, w6lib as L
P = json.load(open(f"{A.RES}/results.json"))["primary"]; ub = P["ubm_star"]; out = {}
for name in A.DATASETS:
    D = A.dataset(name); y = D["y"][D["mask"]]; s = D["subj"][D["mask"]]
    hs = P["datasets"][name]["hand_star"]
    XU = A.transform(D, ub.split("|")[0], ub.split("|")[1]); XH = A.transform(D, "hand", hs.split("|")[1])
    XA = A.transform(D, "amp", ub.split("|")[1]); nch = XA.shape[1] // 2
    r = {}
    for tag, Z in (("amp_full", XA), ("rms_only", XA[:, :nch])):
        pu = L.macro(A.evaluate(A.residualise(XU, Z), y, s, False)["p5"], y)
        ph = L.macro(A.evaluate(A.residualise(XH, Z), y, s, False)["p5"], y)
        r[tag] = dict(ubm_resid_p5=pu, hand_resid_p5=ph, delta_both_resid=pu - ph)
    # amplitude-matched check: correlation of state with RMS, P@5 of HAND+AMP concatenation
    XHA = np.c_[XH, XA]; r["hand_plus_amp_p5"] = L.macro(A.evaluate(XHA, y, s, False)["p5"], y)
    out[name] = r; print(name, json.dumps(r), flush=True); del D, XU, XH
json.dump(out, open(f"{A.RES}/posthoc_symmetric_resid.json", "w"), indent=1)
