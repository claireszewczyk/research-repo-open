"""summarize.py: reads results/cells + results/null_*.npz (+ young_sub), computes every pre-registered
statistic, kill test and verdict input. Writes results/summary.json, results/arms_table.csv, results/tests.csv."""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A

R = f"{A.ROOT}/results"


def cell(group, task, arm):
    p = A.cell_path(group, task, arm)
    if not os.path.exists(p):
        return None
    z = np.load(p)
    return dict(P=z["P"], y=z["y"], person=z["person"], cs=list(z["cs"]))


def score(c, task):
    return A.metric(c["y"], c["P"], task)


def delta_stats(group, task, arm_a, arm_b, kill=False):
    a, b = cell(group, task, arm_a), cell(group, task, arm_b)
    if a is None or b is None:
        return None
    assert (a["y"] == b["y"]).all()
    d = score(a, task) - score(b, task)
    out = dict(group=group, task=task, a=arm_a, b=arm_b, score_a=score(a, task), score_b=score(b, task), delta=d)
    out.update(A.boot_delta(a["y"], a["P"], b["P"], a["person"], task))
    if kill:
        pp = A.per_person_delta(a["y"], a["P"], b["P"], a["person"], task)
        v = np.array([x for x in pp.values() if np.isfinite(x)])
        out["per_person"] = {k: float(x) for k, x in pp.items()}
        out["frac_persons_pos"] = float((v > 0).mean())
        out.update({k: (float(x) if not isinstance(x, list) else x) for k, x in
                    A.leave_k_out(a["y"], a["P"], b["P"], a["person"], task, pp).items()})
    return out


def main():
    S = dict(arms={}, primary={}, kills={}, secondary={})
    rows = []
    for g in A.GROUPS:
        old = A.GROUPS[g][1] == "old"
        for task in (["stage5", "n1", "waso"] if old else ["stage5"]):
            for arm in (A.ARMS_ALL if old else A.ARMS_REF):
                c = cell(g, task, arm)
                if c is None:
                    continue
                rows.append(dict(group=g, task=task, arm=arm, score=score(c, task), n_epochs=len(c["y"]),
                                 n_persons=len(np.unique(c["person"])), C=str(c["cs"])))
    T = pd.DataFrame(rows)
    T.to_csv(f"{R}/arms_table.csv", index=False)
    tests = []
    # primary + kill tests
    praw = {}
    for g in ("OLD-Z", "OLD-B"):
        p = delta_stats(g, "stage5", "B+HANDz", "HANDz", kill=True)
        if p is None:
            continue
        nf = f"{R}/null_{g}.npz"
        if os.path.exists(nf):
            z = np.load(nf)
            nu, nl = z["ubm_shuffle"], z["label_shuffle"]
            p["p_perm"] = float((1 + (nu >= p["delta"]).sum()) / (1 + len(nu)))
            p["null_ubm_mean"], p["null_ubm_sd"], p["null_ubm_q95"] = float(nu.mean()), float(nu.std()), float(np.percentile(nu, 95))
            p["n_null"] = int(len(nu))
            p["label_null_mean"], p["label_null_max"] = float(nl.mean()), float(nl.max())
            p["p_label"] = float((1 + (nl >= p["score_a"]).sum()) / (1 + len(nl)))
            praw[g] = p["p_perm"]
        S["primary"][g] = p
        k = {}
        kp = delta_stats(g, "stage5", "B-PERM+HANDz", "HANDz")
        k["K1_delta_perm"] = kp["delta"] if kp else None
        k["K1_fires"] = bool(kp and kp["delta"] >= p["delta"] - 0.01)
        kr = delta_stats(g, "stage5", "B+HAND", "HAND")
        sc = {a: score(cell(g, "stage5", a), "stage5") for a in ("HAND", "HANDz", "B+HANDz") if cell(g, "stage5", a)}
        k["K2_delta_raw"] = kr["delta"] if kr else None
        k["K2_handz_minus_hand"] = sc.get("HANDz", np.nan) - sc.get("HAND", np.nan)
        k["K2_over_best_hand"] = sc.get("B+HANDz", np.nan) - max(sc.get("HAND", -1), sc.get("HANDz", -1))
        k["K2_fires"] = bool((kr and kr["delta"] >= 0.02 and p["delta"] < 0.01) or (k["K2_over_best_hand"] < 0.01))
        ke = delta_stats(g, "stage5", "B+HANDz+EXGz", "HANDz+EXGz")
        k["K3_delta_exg"] = ke["delta"] if ke else None
        ce = cell(g, "stage5", "EXGz")
        k["K3_exg_only_kappa"] = score(ce, "stage5") if ce else None
        k["K3_fires"] = bool(ke and ke["delta"] < p["delta"] / 2)
        k["K4_drop2"] = p["drop2"]; k["K4_frac_pos"] = p["frac_persons_pos"]
        k["K4_fires"] = bool(p["drop2"] <= 0 or p["frac_persons_pos"] < 0.5)
        kt = delta_stats(g, "stage5", "B+HANDz+T", "HANDz+T")
        k["K6_delta_time"] = kt["delta"] if kt else None
        k["K6_fires"] = bool(kt and kt["delta"] < p["delta"] / 2)
        k["K5"] = "N/A (infant arm BLOCKED)"
        S["kills"][g] = k
    if praw:
        gs = list(praw); adj = A.holm([praw[x] for x in gs])
        for x, h in zip(gs, adj):
            S["primary"][x]["p_holm"] = float(h)
    # secondary S1 age edge (independent person-cluster bootstraps)
    def edge(g_old, g_ref, seed=7):
        a1, b1 = cell(g_old, "stage5", "B+HANDz"), cell(g_old, "stage5", "HANDz")
        a2, b2 = cell(g_ref, "stage5", "B+HANDz"), cell(g_ref, "stage5", "HANDz")
        if None in (a1, b1, a2, b2):
            return None
        rng = np.random.default_rng(seed)
        def bs(a, b):
            up = np.unique(a["person"]); idx = {u: np.where(a["person"] == u)[0] for u in up}
            s = rng.choice(up, len(up)); ii = np.concatenate([idx[u] for u in s])
            return A.metric(a["y"][ii], a["P"][ii], "stage5") - A.metric(a["y"][ii], b["P"][ii], "stage5")
        diffs = np.array([bs(a1, b1) - bs(a2, b2) for _ in range(A.N_BOOT)])
        d_old = score(a1, "stage5") - score(b1, "stage5"); d_ref = score(a2, "stage5") - score(b2, "stage5")
        return dict(delta_old=d_old, delta_ref=d_ref, diff=d_old - d_ref, ci_lo=float(np.percentile(diffs, 2.5)),
                    ci_hi=float(np.percentile(diffs, 97.5)), p_le0=float((diffs <= 0).mean()))
    S["secondary"]["S1_edge_BOAS_old_vs_young"] = edge("OLD-B", "YOUNG-B")
    S["secondary"]["S1_edge_ZAN_old_vs_mid"] = edge("OLD-Z", "MID-Z")
    ys = f"{R}/young_sub.json"
    if os.path.exists(ys):
        S["secondary"]["S1_young_12person_subsamples"] = json.load(open(ys))
    # S2 small vs base, S2b PERM per model, references
    for g in A.GROUPS:
        for a, b in (("B+HANDz", "S+HANDz"), ("B", "S"), ("S+HANDz", "HANDz"), ("S-PERM+HANDz", "HANDz"),
                     ("B-PERM+HANDz", "HANDz"), ("B+HANDz", "HANDz"), ("S", "S-PERM"), ("B", "B-PERM"), ("HANDz", "HAND")):
            d = delta_stats(g, "stage5", a, b)
            if d:
                tests.append(d)
    # S3 N1 / WASO
    s3 = []
    for g in ("OLD-Z", "OLD-B"):
        for task in ("n1", "waso"):
            d = delta_stats(g, task, "B+HANDz", "HANDz")
            if d:
                d2 = delta_stats(g, task, "B-PERM+HANDz", "HANDz")
                d["delta_perm"] = d2["delta"] if d2 else None
                s3.append(d)
    if s3:
        adj = A.holm([d["p_boot_le0"] for d in s3])
        for d, h in zip(s3, adj):
            d["p_holm_S3"] = float(h)
    S["secondary"]["S3"] = s3
    tests += s3
    # S4 robustness in OLD-Z: controls vs patients
    try:
        part = pd.read_csv("DATA_DIR/data/meta/ds007181_participants.tsv", sep="\t")
        grp = {f"zn{r.participant_id[4:]}": r.group for _, r in part.iterrows()}
        a, b = cell("OLD-Z", "stage5", "B+HANDz"), cell("OLD-Z", "stage5", "HANDz")
        if a:
            s4 = {}
            for gg in ("HC", "ZAN"):
                m = np.array([grp.get(u) == gg for u in a["person"]])
                s4[gg] = dict(n=int(len(np.unique(a["person"][m]))),
                              delta=A.metric(a["y"][m], a["P"][m], "stage5") - A.metric(a["y"][m], b["P"][m], "stage5"))
            S["secondary"]["S4_OLDZ_split"] = s4
    except Exception as e:
        S["secondary"]["S4_OLDZ_split"] = str(e)
    # stage composition per group
    comp = {}
    for g in A.GROUPS:
        c = cell(g, "stage5", "HANDz")
        if c:
            comp[g] = {A_: int(n) for A_, n in zip(["W", "N1", "N2", "N3", "R"], np.bincount(c["y"], minlength=5))}
    S["stage_counts_sampled"] = comp
    pd.DataFrame([{k: v for k, v in t.items() if k != "per_person"} for t in tests]).to_csv(f"{R}/tests.csv", index=False)
    json.dump(S, open(f"{R}/summary.json", "w"), indent=1, default=float)
    print(T.pivot_table(index="arm", columns=["group", "task"], values="score").round(3).to_string())
    print(json.dumps({g: {k: v for k, v in S["primary"][g].items() if k != "per_person"} for g in S["primary"]}, indent=1, default=float))
    print(json.dumps(S["kills"], indent=1, default=float))
    print(json.dumps({k: v for k, v in S["secondary"].items()}, indent=1, default=float)[:4000])


if __name__ == "__main__":
    main()
