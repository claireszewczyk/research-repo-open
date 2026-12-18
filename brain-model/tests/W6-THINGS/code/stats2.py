"""Secondary results and kill-test numbers -> results/secondary.json and results/secondary.md"""
import os, sys, json, glob
import numpy as np
from scipy import stats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tcommon as T
import stats as S

R = S.RES
d = S.load("main"); o = S.load("ortho"); summ = json.load(open(f"{R}/summary.json"))
U, P = summ["UBM*"], summ["PERM*"]; V = U.split(":")[1]
out, L = {}, ["# Secondary results and kill tests\n", f"UBM* = {U}, PERM* = {P}. Metric: avg_top5_N200 unless noted (chance 0.025). Paired one-sided t-tests are descriptive (no Holm).\n"]


def m(dd, subs, arm, key="avg_top5_N200"):
    return np.array([dd[s][arm][key] for s in subs])


for h, subs in (("A", T.HALF_A), ("B", T.HALF_B)):
    r = {}
    u, hd, pm = m(d, subs, U), m(d, subs, "HAND32"), m(d, subs, P)
    # nulls
    for a in ("HAND32", U, P):
        nm = np.mean([d[s][a]["null_avg_top5_N200"] for s in subs], 0)
        obs = m(d, subs, a).mean()
        r[f"null|{a}"] = dict(obs=obs, null_mean=nm.mean(), null_95=np.percentile(nm, 95), p=(1 + (nm >= obs).sum()) / (1 + len(nm)))
        ns = np.mean([d[s][a]["null_st_top5_N200"] for s in subs], 0)
        obs_s = m(d, subs, a, "st_top5_N200").mean()
        r[f"null_single_trial|{a}"] = dict(obs=obs_s, null_mean=ns.mean(), null_95=np.percentile(ns, 95), p=(1 + (ns >= obs_s).sum()) / (1 + len(ns)))
    # UBM+HAND
    cat = m(d, subs, f"CAT[{U}]+HAND32")
    r["CAT_minus_HAND32"] = dict(mean=(cat - hd).mean(), cat=cat.mean(), p=stats.ttest_rel(cat, hd, alternative="greater").pvalue, n_pos=int((cat > hd).sum()))
    # HAND63
    h63 = m(d, subs, "HAND63")
    r["HAND63_minus_HAND32"] = dict(mean=(h63 - hd).mean(), p2=stats.ttest_rel(h63, hd).pvalue)
    # UBM vs PERM, single trial too
    r["UBM_minus_PERM"] = dict(avg=(u - pm).mean(), p=stats.ttest_rel(u, pm, alternative="greater").pvalue,
                               st=(m(d, subs, U, "st_top5_N200") - m(d, subs, P, "st_top5_N200")).mean(),
                               st_p=stats.ttest_rel(m(d, subs, U, "st_top5_N200"), m(d, subs, P, "st_top5_N200"), alternative="greater").pvalue)
    r["UBM_minus_HAND_single_trial"] = (m(d, subs, U, "st_top5_N200") - m(d, subs, "HAND32", "st_top5_N200")).mean()
    # K3 EOG
    ue, he = m(d, subs, f"UBM-base-real-eog:{V}"), m(d, subs, "HAND32eog")
    ub = m(d, subs, f"UBM-base-real:{V}")
    r["K3_eog"] = dict(gain_plain=(ub - hd).mean(), gain_eog=(ue - he).mean(), ubm_eog=ue.mean(), hand_eog=he.mean())
    # K2 nonsense target
    r["K2_ortho"] = dict(ubm=m(o, subs, U).mean(), hand=m(o, subs, "HAND32").mean(),
                         ubm_p=stats.ttest_1samp(m(o, subs, U), 0.025, alternative="greater").pvalue,
                         hand_p=stats.ttest_1samp(m(o, subs, "HAND32"), 0.025, alternative="greater").pvalue)
    # hubness
    r["hubness"] = {a: dict(max_top5_frac=m(d, subs, a, "hub_max_top5_frac").mean(), n_never=m(d, subs, a, "hub_n_never_top5").mean())
                    for a in ("HAND32", U, P)}
    # per-view UBM - PERM
    r["view_ubm_minus_perm"] = {f"{sz}:{v}": (m(d, subs, f"UBM-{sz}-real:{v}") - m(d, subs, f"UBM-{sz}-perm:{v}")).mean()
                                for sz in ("small", "base") for v in ("tm", "pt", "reg")}
    out[h] = r
# cross-subject
xs = json.load(open(f"{R}/xsub.json")) if os.path.exists(f"{R}/xsub.json") else {}
out["xsub"] = {k: {"avg_top5_N200": np.mean([v["avg_top5_N200"] for v in vv.values()]), "st_top5_N200": np.mean([v["st_top5_N200"] for v in vv.values()]), "n": len(vv)} for k, vv in xs.items()}
json.dump(out, open(f"{R}/secondary.json", "w"), indent=1, default=float)
for h in ("A", "B"):
    r = out[h]
    L.append(f"\n## Half {h}\n")
    L.append("| null (200 refits, training labels shuffled) | observed | null mean | null 95th pct | p |\n|---|---|---|---|---|")
    for k, v in r.items():
        if k.startswith("null"):
            L.append(f"| {k} | {v['obs']:.4f} | {v['null_mean']:.4f} | {v['null_95']:.4f} | {v['p']:.4f} |")
    c = r["CAT_minus_HAND32"]; L.append(f"\n- UBM+HAND vs HAND32: {c['cat']:.4f} vs HAND32, difference {c['mean']:+.4f} (p={c['p']:.3f}, {c['n_pos']}/10 subjects higher)")
    L.append(f"- HAND63 minus HAND32: {r['HAND63_minus_HAND32']['mean']:+.4f} (two-sided p={r['HAND63_minus_HAND32']['p2']:.3f})")
    q = r["UBM_minus_PERM"]; L.append(f"- UBM* minus PERM*: averaged {q['avg']:+.4f} (p={q['p']:.3f}); single-trial {q['st']:+.4f} (p={q['st_p']:.3f})")
    L.append(f"- UBM* minus HAND32, single-trial: {r['UBM_minus_HAND_single_trial']:+.4f}")
    k3 = r["K3_eog"]; L.append(f"- K3 EOG regression: UBM-base minus HAND32 = {k3['gain_plain']:+.4f} plain, {k3['gain_eog']:+.4f} after EOG regression (UBM-eog {k3['ubm_eog']:.4f}, HAND-eog {k3['hand_eog']:.4f})")
    k2 = r["K2_ortho"]; L.append(f"- K2 spelling-only target: UBM* {k2['ubm']:.4f} (p vs chance {k2['ubm_p']:.3f}), HAND32 {k2['hand']:.4f} (p {k2['hand_p']:.3f})")
    L.append("- Hubness (largest share of queries where one candidate is in the top 5; candidates never in a top 5): " + "; ".join(f"{a}: {v['max_top5_frac']:.3f}, {v['n_never']:.1f}" for a, v in r["hubness"].items()))
    L.append("- UBM minus PERM by size and view: " + ", ".join(f"{k} {v:+.4f}" for k, v in r["view_ubm_minus_perm"].items()))
L.append("\n## Cross-subject (leave one subject out within each half; per-subject z-scoring, label-free)\n\n| half / arm | avg top5 N200 | single-trial top5 N200 | n |\n|---|---|---|---|")
for k, v in out["xsub"].items():
    L.append(f"| {k} | {v['avg_top5_N200']:.4f} | {v['st_top5_N200']:.4f} | {v['n']} |")
open(f"{R}/secondary.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
