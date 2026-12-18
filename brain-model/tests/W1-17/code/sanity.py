"""EXPLORATORY, post hoc (not pre-registered): is the UBM path silently broken, or does it see the PPG but not breathing?
S1: can frozen UBM / PERM embeddings predict heart rate (from HAND's beat detector), within person? (D1 CV, same probe)
S2: what does the official preprocessing do to PPG (clip fraction, robust-scaled range)?
S3: wider alpha grid (down to 1e-4, up to 1e7) for UBM -> breathing rate, to check the grid edge.
S4: D2 site labels of analysed subjects.
Usage: sanity.py <work_d1> <work_d2> <results_dir> <d2_participants.tsv> <one_d1_physio.tsv.gz>"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

sys.argv, argv = sys.argv[:4] + ["0"], sys.argv  # reuse analysis helpers without running main
import analysis as A  # noqa: E402

W1, W2, RES, PART, ONE = argv[1], argv[2], argv[3], argv[4], argv[5]
d1, _ = A.load(W1)
d2, _ = A.load(W2)
y1, g1 = d1["y"], d1["g"]
f1 = A.subject_folds(g1, 10, 0)
out = {}
HR_COL = 26 * 3 + 2 + 24  # index of HR inside hand_* (see ppglib.hand_ppg)
hr = d1["hand_real"][:, HR_COL]
ok = np.isfinite(hr)
A.ALPHAS = np.logspace(-2, 5, 8)
for name, key in [("UBM", "ubm_real"), ("PERM1", "perm1_real"), ("HAND_without_HR_cols", None)]:
    X = d1[key][ok] if key else np.delete(d1["hand_real"], [HR_COL, HR_COL + 1, HR_COL + 2], axis=1)[ok]
    p = A.cv(X, hr[ok], g1[ok], f1[ok])  # predictions clipped 4-45 in Ridge: use unclipped variant below
    m = A.Ridge  # noqa
    out[f"S1_HR_from_{name}"] = A.summary(hr[ok], p, g1[ok])
# HR range 35-150 exceeds the 4-45 clip, so refit without clipping for an honest HR check
class RidgeNoClip(A.Ridge):
    def predict(self, X):
        return A.apply_stats(X, self.st) @ self.w + self.b

def cv_noclip(X, y, g, folds):
    pred = np.zeros(len(y))
    for k in np.unique(folds):
        tr, te = folds != k, folds == k
        r = RidgeNoClip(X[tr], g[tr])
        # alpha chosen on unclipped MAE
        maes = []
        for a in A.ALPHAS:
            s = 0
            for tri, va, U, sv, Vt in r.inner:
                s += np.abs(r._pred(U, sv, Vt, y[tr][tri], r.Xs[va], a)[0] - y[tr][va]).sum()
            maes.append(s)
        a = A.ALPHAS[int(np.argmin(maes))]
        U, sv, Vt = r.full
        _, r.w, r.b = r._pred(U, sv, Vt, y[tr], r.Xs[:1], a)
        pred[te] = r.predict(X[te])
    return pred

for name, key in [("UBM", "ubm_real"), ("PERM1", "perm1_real")]:
    p = cv_noclip(d1[key][ok], hr[ok], g1[ok], f1[ok])
    out[f"S1_HR_from_{name}_noclip"] = A.summary(hr[ok], p, g1[ok])
out["S1_HR_reference"] = {"mean": float(hr[ok].mean()), "sd": float(hr[ok].std())}

# S3: wider alpha grid for breathing rate
A.ALPHAS = np.logspace(-4, 7, 12)
p = A.cv(d1["ubm_real"], y1, g1, f1, return_models=True)
out["S3_UBM_RR_wide_alpha"] = A.summary(y1, p[0], g1)
out["S3_alphas_chosen"] = [float(m.alpha) for _, m in p[1]]

# S2: preprocessing of one real recording
import common as C  # noqa: E402
import ppglib as P  # noqa: E402
ppg, belt, _ = P.load_physio(ONE, ONE.replace(".tsv.gz", ".json"))
ppg, _ = P.fix_polarity(ppg)
z = (ppg - ppg.mean()) / ppg.std() * 1e-5
starts, *_ = P.reference(belt)
inp = C.preprocess(C.make_raw(z[None], P.FS * 4, ["Cz"]), starts[:20] / P.FS / 4)
x = np.asarray(inp["x"])
out["S2_preprocessed"] = {"shape": list(x.shape), "frac_abs_ge_19.9": float((np.abs(x) >= 19.9).mean()),
                          "p1_p50_p99": np.percentile(x, [1, 50, 99]).tolist(), "sd": float(x.std())}
e = C.embed(inp)
out["S2_embedding_sd_across_20_windows_mean_over_dims"] = float(e.std(0).mean())
out["S2_embedding_sd_across_dims_mean"] = float(e.std(1).mean())

# S4: D2 sites
site = {r["participant_id"]: r["site"] for r in csv.DictReader(open(PART), delimiter="\t")}
us = np.unique(d2["g"])
out["S4_D2_sites"] = {s: int(sum(site.get(u, "NA") == s for u in us)) for s in set(site.get(u, "NA") for u in us)}
A.dump("exploratory_sanity.json", out)
print(json.dumps(out, indent=1))
