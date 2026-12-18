"""Collect every CHECK number into results/: all_results.json, flip_table.csv (Holm family of 20), readout_table.csv."""
import json, os, glob, numpy as np, pandas as pd
RES = "DATA_DIR/check/results"

def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0
    for r, i in enumerate(o):
        run = max(run, (len(p) - r) * p[i]); adj[i] = min(1.0, run)
    return adj

def J(path):
    return json.load(open(path)) if os.path.exists(path) else None

best = json.load(open(f"{RES}/best_readouts.json")) if os.path.exists(f"{RES}/best_readouts.json") else {}
rows, table = [], []
# ---------------- chaos
for enc in ["small", "base"]:
    for ro in "abcd":
        u, pm, h = J(f"{RES}/chaos/{enc}_{ro}.json"), J(f"{RES}/chaos/{enc}_perm0_{ro}.json"), J(f"{RES}/chaos/hand_a.json")
        if u is None: continue
        table.append(dict(run="chaos", encoder=enc, readout=ro, ubm_metric="S1 AUC", ubm=u["S1_auc"], perm=pm["S1_auc"] if pm else None,
                          hand=h["S1_auc"], test="H3 chaos orig-IAAFT", effect=u["H3"]["mean_delta"], p=u["H3"]["p"],
                          wilcoxon_p=u["H3"]["wilcoxon_p"], null_p=u["H3"]["null_p"], n_null=u["H3"]["n_null"],
                          perm_effect=pm["H3"]["mean_delta"] if pm else None, perm_p=pm["H3"]["p"] if pm else None,
                          H1_diff_vs_hand=u["H1_vs_hand"]["diff"], H1_p=u["H1_vs_hand"]["p_one_sided"]))
# ---------------- orca
o = J(f"{RES}/orca/summary.json")
if o:
    for enc in ["small", "base"]:
        for ro in "abcd":
            k = f"{enc}_{ro}"
            if k not in o["primary"]: continue
            pk = f"{enc}_perm7_{ro}"
            table.append(dict(run="orca", encoder=enc, readout=ro, ubm_metric="within-site AUC", ubm=o["primary"][k],
                              perm=o["primary"].get(pk), hand=o["primary"][o["HAND_best"]], test="H2 UBM > HAND_best",
                              effect=o["H2_vs_HANDbest"][k]["diff"], p=o["H2_vs_HANDbest"][k]["p_one_sided"],
                              ci=o["H2_vs_HANDbest"][k]["ci"], perm_effect=o["H2_vs_HANDbest"].get(pk, {}).get("diff"),
                              perm_p=o["H2_vs_HANDbest"].get(pk, {}).get("p_one_sided"),
                              H1_diff_vs_perm=o["H1_vs_PERM_same_readout"].get(k, {}).get("diff"),
                              H1_p=o["H1_vs_PERM_same_readout"].get(k, {}).get("p_one_sided")))
# ---------------- hypnosis
h = J(f"{RES}/hyp/hand_a.json")
for enc in ["small", "base"]:
    for ro in ["a", "b", "c", "d", "cp"]:
        u, pm = J(f"{RES}/hyp/{enc}_{ro}.json"), J(f"{RES}/hyp/{enc}_perm0_{ro}.json")
        if u is None: continue
        for t, key in [("P1 true>sham", "P1_true_vs_sham"), ("P3 label hyp>control", "P3_label_hyp_vs_control")]:
            table.append(dict(run="hypnosis", encoder=enc, readout=ro, ubm_metric="S1 N1 AUC", ubm=u["S1"]["n1_vs_rest_auc"],
                              ubm_macro=u["S1"]["macro_auc"], perm=pm["S1"]["n1_vs_rest_auc"] if pm else None,
                              hand=h["S1"]["n1_vs_rest_auc"] if h else None, test=t, effect=u[key]["b"], dz=u[key]["dz_adj"],
                              p=u[key]["p_perm_one_sided"], perm_effect=pm[key]["b"] if pm else None,
                              perm_p=pm[key]["p_perm_one_sided"] if pm else None))
T = pd.DataFrame(table)
T.to_csv(f"{RES}/readout_table.csv", index=False)
# ---------------- Holm family of 20 (pre-registered): readouts b, c, d, e-a (= base a), e-best (= base <best>)
fam = []
for run, test in [("chaos", "H3 chaos orig-IAAFT"), ("orca", "H2 UBM > HAND_best"), ("hypnosis", "P1 true>sham"), ("hypnosis", "P3 label hyp>control")]:
    for cell in ["b", "c", "d", "e-a", "e-best"]:
        enc, ro = ("small", cell) if cell in "bcd" else ("base", "a" if cell == "e-a" else best.get(run))
        r = T[(T.run == run) & (T.test == test) & (T.encoder == enc) & (T.readout == ro)] if ro else T.iloc[0:0]
        if len(r):
            r = r.iloc[0]; fam.append(dict(run=run, test=test, cell=cell, encoder=enc, readout=ro, effect=r.effect, p=r.p,
                                          perm_p=r.perm_p))
        else:
            fam.append(dict(run=run, test=test, cell=cell, encoder=enc, readout=ro, effect=np.nan, p=np.nan, perm_p=np.nan))
F = pd.DataFrame(fam)
ok = F.p.notna()
F["p_holm"] = np.nan
F.loc[ok, "p_holm"] = holm(F.loc[ok, "p"].values)
F["n_in_family"] = int(ok.sum())
F["passes_holm"] = F.p_holm < 0.05
F["perm_also_passes_uncorrected"] = F.perm_p < 0.05
F["FLIP"] = F.passes_holm & ~F.perm_also_passes_uncorrected.fillna(False)
F.to_csv(f"{RES}/flip_table.csv", index=False)
out = {"flip_family": F.to_dict(orient="records"), "readouts": T.to_dict(orient="records"), "best_readouts_D7": best,
       "any_flip": bool(F.FLIP.any()), "n_tests_completed": int(ok.sum())}
json.dump(out, open(f"{RES}/all_results.json", "w"), indent=1, default=lambda x: None if x is None or (isinstance(x, float) and np.isnan(x)) else float(x))
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(T.drop(columns=[c for c in ["ci"] if c in T]).round(4).to_string())
print(F.round(4).to_string())
# every per-cell JSON verbatim, in one file
raw = {}
for f in sorted(glob.glob(f"{RES}/*/*.json")):
    raw[os.path.relpath(f, RES)] = json.load(open(f))
json.dump(raw, open(f"{RES}/cells_raw.json", "w"), indent=1, default=float)

def md(df, cols, fmt=4):
    def f(v):
        if v is None or (isinstance(v, float) and np.isnan(v)): return "–"
        if isinstance(v, (float, np.floating)): return f"{v:.{fmt}g}" if abs(v) < 1e-3 and v != 0 else f"{v:.{fmt}f}".rstrip("0").rstrip(".") if abs(v) >= 1e-3 else "0"
        return str(v)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(f(r.get(c)) for c in cols) + " |")
    return "\n".join(lines)
with open(f"{RES}/tables.md", "w") as fh:
    fh.write("## Flip family (Holm over the pre-registered cells)\n\n")
    fh.write(md(F, ["run", "test", "cell", "encoder", "readout", "effect", "p", "p_holm", "passes_holm", "perm_p", "perm_also_passes_uncorrected", "FLIP"]) + "\n\n")
    for run in ["chaos", "orca", "hypnosis"]:
        fh.write(f"## {run}: every readout\n\n")
        sub = T[T.run == run]
        cols = [c for c in ["encoder", "readout", "ubm_metric", "ubm", "ubm_macro", "perm", "hand", "test", "effect", "dz", "p", "wilcoxon_p", "null_p", "n_null",
                            "perm_effect", "perm_p", "H1_diff_vs_hand", "H1_diff_vs_perm", "H1_p"] if c in sub and sub[c].notna().any()]
        fh.write(md(sub, cols) + "\n\n")
