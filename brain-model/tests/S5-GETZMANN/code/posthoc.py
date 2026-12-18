"""S5 POST-HOC (not pre-registered; run after the verdict was fixed by analyze.py).
Which FILE-twin features carry the eye-state signal? Uses the frozen P1 metric (macro P@5, other-person neighbours)."""
import json, numpy as np, analyze as A_, s5lib as L
A = A_.load_lab("getz"); y = A["y"]; m = y >= 0; ys, ss = y[m], A["subj"][m]
names = ["log_duration", "n_channels_file", "log_line_power_50_60Hz", "log_posterior_abs_dc", "n_flat_channels"]
F = A["filep"]; Fz = L.unit_z(F, A["unit"])[m]
def p5(X): return L.macro(A_.evaluate(np.nan_to_num(L.global_std(X)), ys, ss)["p5"], ys)
out = {"all_five": p5(Fz)}
for i, n in enumerate(names):
    out["only_" + n] = p5(Fz[:, [i]]); out["drop_" + n] = p5(np.delete(Fz, i, 1))
# group-level: share of people whose EO file value exceeds their EC file value, per feature
subj = A["subj"]; frac = {}
for i, n in enumerate(names):
    d = [F[(subj == s) & (y == 1), i].mean() - F[(subj == s) & (y == 0), i].mean() for s in np.unique(subj)]
    d = np.array(d); frac[n] = dict(eo_gt_ec=float((d > 0).mean()), eo_eq_ec=float((d == 0).mean()), median_diff=float(np.median(d)))
out["eo_minus_ec_by_feature"] = frac
json.dump(out, open("../results/posthoc_file_twin.json", "w"), indent=1); print(json.dumps(out, indent=1))
