"""Write results/tables.md and results/key_numbers.json from analysis.json, second_ds004118.json,
sleep_probe.json and exploratory.json. Applies the pre-registered verdict rules mechanically."""
import json, os
import numpy as np
R = "DATA_DIR/w3drowsy/results"
A = json.load(open(f"{R}/analysis.json"))
S = json.load(open(f"{R}/second_ds004118.json")) if os.path.exists(f"{R}/second_ds004118.json") else None
SP = json.load(open(f"{R}/sleep_probe.json")) if os.path.exists(f"{R}/sleep_probe.json") else None
EX = json.load(open(f"{R}/exploratory.json")) if os.path.exists(f"{R}/exploratory.json") else None
if EX is not None and os.path.exists(f"{R}/exploratory2.json"):
    EX.update({"[post hoc] " + k: v for k, v in json.load(open(f"{R}/exploratory2.json")).items()})
L = []
f3 = lambda x: f"{x:+.3f}" if isinstance(x, float) else str(x)
L.append(f"# W3 drowsy driving: all numbers\n\nPrimary ds004120: {A['n_drivers']} drivers, "
         f"{sum(A['n_pairs'].values())} departure/control pairs ({min(A['n_pairs'].values())}-{max(A['n_pairs'].values())} per driver). "
         f"Sites: {sum(1 for s in A['sites'].values() if s=='T1')} T1 (64-ch), {sum(1 for s in A['sites'].values() if s=='T3')} T3 (256-ch).\n")
L.append("## Models: leave-one-driver-out AUC\n\n| model | mean per-driver AUC | pooled AUC |\n|---|---|---|")
for k, v in A["models"].items():
    L.append(f"| {k} | {v['mean']:.3f} | {v['pooled']:.3f} |")
L.append("\n## Paired comparisons (per-driver Δ AUC; sign-flip p one-sided; driver-bootstrap 95% CI)\n\n| comparison | A | B | Δ | 95% CI | p | Holm p |\n|---|---|---|---|---|---|---|")
for k, v in A["comparisons"].items():
    h = A["holm_family"].get(k, "")
    L.append(f"| {k} | {v['a']:.3f} | {v['b']:.3f} | {v['delta']:+.4f} | [{v['ci'][0]:+.4f}, {v['ci'][1]:+.4f}] | {v['p_signflip']:.4f} | {h if h=='' else f'{h:.4f}'} |")
if "null" in A:
    n = A["null"]
    L.append(f"\n## Shuffled-label null (primary, {n['n']} reps, labels swapped within pairs)\n\n"
             f"- UBMz-small+HANDz AUC: observed {A['models']['small+HANDz']['mean']:.3f}; null mean {n['auc_mean']:.3f}, 95th pct {n['auc_95']:.3f}; p = {n['p_auc']:.4f}\n"
             f"- Δ vs HANDz: observed {A['comparisons']['small+HANDz vs HANDz']['delta']:+.4f}; null mean {n['delta_mean']:+.4f} (SD {n.get('delta_sd', float('nan')):.4f}), 95th pct {n['delta_95']:+.4f}; p = {n['p_delta']:.4f}")
L.append("\n## Kill tests\n")
for k, v in A["kill_tests"].items():
    if isinstance(v, dict) and "delta" in v:
        L.append(f"- **{k}**: Δ {v['delta']:+.4f} [{v['ci'][0]:+.4f}, {v['ci'][1]:+.4f}], p {v['p_signflip']:.4f}, n {v['n']}" + (f", pairs kept {v['n_pairs_kept']}" if 'n_pairs_kept' in v else ""))
    elif isinstance(v, dict):
        L.append(f"- **{k}**: " + ", ".join(f"{a}={(round(b,4) if isinstance(b,float) else b)}" for a, b in v.items()))
    else:
        L.append(f"- **{k}**: {v:.3f}")
L.append("\n## Within-driver (secondary; 5-fold over pairs inside each driver)\n")
for k, v in A["within"].items():
    L.append(f"- {k}: {v:.3f}")
for k, v in A["within_cmp"].items():
    L.append(f"- {k}: Δ {v['delta']:+.4f} [{v['ci'][0]:+.4f}, {v['ci'][1]:+.4f}], p {v['p_signflip']:.4f}")
L.append("\n## Per-driver Δ (UBMz-small+HANDz − HANDz; UBMz-base+HANDz − HANDz)\n\n| driver | site | pairs | HANDz | small Δ | base Δ |\n|---|---|---|---|---|---|")
cs = A["comparisons"].get("small+HANDz vs HANDz", {}).get("per_driver", {}); cb = A["comparisons"].get("base+HANDz vs HANDz", {}).get("per_driver", {})
for r in A["drivers"]:
    L.append(f"| {r} | {A['sites'][r]} | {A['n_pairs'][r]} | {A['models']['HANDz']['per_driver'].get(r, float('nan')):.3f} | {cs.get(r, float('nan')):+.3f} | {cb.get(r, float('nan')):+.3f} |")
if SP:
    L.append(f"\n## Sleep probe (BOAS, 20 people)\n\n- windows {SP['n_windows']}, counts W/N1/N2/N3/REM {SP['counts']}\n- relative delta by stage {np.round(SP['reldelta_by_stage'],3).tolist()} (W<N1<N2<N3 confirms the stage codes)\n"
             f"- person-grouped 5-fold N1-vs-rest AUC {SP['n1_vs_rest_auc']:.3f}, macro AUC {SP['macro_auc']:.3f}; gate (≥0.70) {'passed' if SP['gate_pass'] else 'FAILED'}")
if S:
    L.append(f"\n## Second dataset: ds004118 Calibration ({S['n_rec']} recordings, {sum(S['n_pairs'].values())} pairs; trained on all primary drivers)\n\n| model | mean per-recording AUC | pooled AUC |\n|---|---|---|")
    for k, v in S["models"].items():
        L.append(f"| {k} | {v['mean']:.3f} | {v['pooled']:.3f} |")
    L.append("\n| comparison | Δ | 95% CI | p |\n|---|---|---|---|")
    for k, v in S["comparisons"].items():
        L.append(f"| {k} | {v['delta']:+.4f} | [{v['ci'][0]:+.4f}, {v['ci'][1]:+.4f}] | {v['p_signflip']:.4f} |")
if EX:
    L.append("\n## Exploratory (not pre-registered)\n")
    for k, v in EX.items():
        L.append(f"- **{k}**: {json.dumps(v)}")

# ---------------- mechanical verdict
C = A["comparisons"]; H = A["holm_family"]; KT = A["kill_tests"]
def arm_status(arm):
    k = f"{arm}+HANDz vs HANDz"
    if k not in C: return None
    passes = H.get(k, 1) < 0.05
    kills = []
    if passes:
        d = C[k]["delta"]
        if arm == "small":
            reg = C.get("small_reg+HANDz vs HANDz")
            if reg and (reg["delta"] < 0.5 * d or reg["ci"][0] <= 0): kills.append("K1a")
            g = KT.get("K1b_eog_gated_small")
            if g and (g["delta"] < 0.5 * d or g["ci"][0] <= 0): kills.append("K1b")
        pm = C.get(f"{arm}+HANDz vs {arm}_perm+HANDz")
        if pm and pm["ci"][0] <= 0: kills.append("K4")
        nf = KT.get(f"K5_noflat_{arm}")
        if nf and (nf["ci"][0] <= 0 and C[k]["ci"][0] > 0 or np.sign(nf["delta"]) != np.sign(d)): kills.append("K5")
        k6 = KT.get(f"K6_{k}")
        if k6 and (k6["drop_top_ci"][0] <= 0 or (k6["top_share_of_positive"] or 0) > 0.5 or min(k6["per_site"].values()) <= 0): kills.append("K6")
    return dict(passes_holm=passes, delta=C[k]["delta"], ci=C[k]["ci"], holm_p=H.get(k), kills=kills)
st = {a: arm_status(a) for a in ("small", "base")}
tot = A["models"].get("TOT", {}).get("mean")
passing = [a for a, s in st.items() if s and s["passes_holm"]]
if A["n_drivers"] < 15: verdict = "BLOCKED"
elif not passing: verdict = "NULL"
elif any(st[a]["kills"] for a in passing) and not any(not st[a]["kills"] for a in passing): verdict = "KILLED"
else:
    a = [a for a in passing if not st[a]["kills"]][0]
    rep = S and f"{a}+HANDz vs HANDz" in S["comparisons"] and S["comparisons"][f"{a}+HANDz vs HANDz"]["delta"] > 0 and S["comparisons"][f"{a}+HANDz vs HANDz"]["p_signflip"] < 0.10
    strong = st[a]["delta"] >= 0.02 and st[a]["ci"][0] > 0 and A.get("null", {}).get("p_auc", 1) < 0.05 and rep
    verdict = "STRONG" if strong else "WEAK"
key = dict(verdict_mechanical=verdict, arms=st, tot_auc=tot, k2_matching_ok=(tot is not None and tot < 0.60),
           h3=C.get("N1+HANDz vs HANDz"), holm=H)
L.insert(1, f"\n**Mechanical verdict (pre-registered rules): {verdict}.** K2 time-on-task-only AUC {tot:.3f} ({'matching OK' if tot < 0.60 else 'MATCHING FAILED'}).\n")
open(f"{R}/tables.md", "w").write("\n".join(L) + "\n")
json.dump(key, open(f"{R}/key_numbers.json", "w"), indent=1, default=float)
print(verdict); print(json.dumps(st, default=float))
