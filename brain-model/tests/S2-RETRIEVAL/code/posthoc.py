"""POST HOC (D-4). Not pre-registered; cannot change the verdict."""
import json, os, sys
import numpy as np
from scipy.stats import binomtest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A, s2lib as L
out = {}
for lab in A.LABS:
    D = A.load_lab(lab); r = {}
    for tag, m in (("P1", D["y"] >= 0), ("P2", np.isin(D["y"], [1, 2, 3, 4]))):
        if tag == "P2" and lab == "eyes":
            continue
        y, s = D["y"][m], D["subj"][m]
        XU = A.transform(D, "ubm_base_ch", "z", m); eu = A.evaluate(XU, y, s)
        XH, XR, XA, XT = (A.transform(D, b, "z", m) for b in ("hand", "art", "amp", "time"))
        for name, X in (("hand+art", np.c_[XH, XR]), ("hand+art+amp", np.c_[XH, XR, XA]),
                        ("hand+art+amp+time", np.c_[XH, XR, XA, XT])):
            e = A.evaluate(X, y, s); c = A.contrast(eu, e, y, s, seed=90, do_perm=False)
            r[f"{tag}:{name}"] = dict(p5=c["b"], ubm_p5=c["a"], delta=c["delta"], ci=c["ci"])
        if tag == "P1":
            eh = A.evaluate(A.transform(D, "hand", "z", m), y, s)
            psd = [L.macro(eu["p5"][s == u], y[s == u]) - L.macro(eh["p5"][s == u], y[s == u]) for u in np.unique(s)]
            k = int(sum(d > 0 for d in psd)); n = len(psd)
            r["subjects_delta_pos"] = f"{k}/{n}"; r["sign_test_p"] = float(binomtest(k, n, 0.5, alternative="greater").pvalue)
    out[lab] = r; print(lab, json.dumps(r), flush=True)
json.dump(out, open(f"{A.RES}/posthoc_breaks.json", "w"), indent=1)
