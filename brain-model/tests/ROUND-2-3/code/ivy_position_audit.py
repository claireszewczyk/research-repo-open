"""Ivy position audit (docs/15_preregistration_ivy_position_audit.md).
Round 1's loader, probe and bootstrap (code/round1/, copied unchanged); only the encoder's channel_positions vary."""
import json, os, sys, time
import numpy as np, torch
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "round1"))
os.environ.setdefault("UBM_CACHE", "DATA_DIR/data/work/r1cache")
import common as C          # noqa: E402  (round 1, unchanged)
import plants_data as P     # noqa: E402  (round 1, unchanged)

OUT = sys.argv[1]
PAIRS = [("C3", "C4"), ("Fp1", "Fp2"), ("F3", "F4"), ("P3", "P4"), ("O1", "O2"), ("T7", "T8"), ("Fz", "Cz"), ("Pz", "Oz")]
T0 = time.time()
log = lambda *a: print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def pair_positions(a, b, n):
    raw = C.make_raw(np.random.default_rng(1).standard_normal((2, 200 * 60)), 200.0, [a, b])
    pos = C.preprocess(raw, [0.0])["channel_positions"][:1]
    return pos.repeat(n, 1, 1)


def lopo_scores(F, y, plants):
    s = np.full(len(y), np.nan)
    for p in ["P1", "P2", "P3", "P5"]:
        tr, te = plants != p, plants == p
        s[te] = C.make_probe(0).fit(F[tr], y[tr]).predict_proba(F[te])[:, 1]
    return s


def main():
    d = P.ivy_windows(); log("ivy windows", d["x"].shape)
    x = torch.tensor(d["x"]); n = len(x)
    hand = C.hand_features(d["x"])
    tasks = {k: v for k, v in P.ivy_labels(d).items() if k in ("T2_rain", "T3_humidity")}
    res = {"n_windows": int(n), "pairs": {}}
    scores = {}
    for a, b in PAIRS:
        pos = pair_positions(a, b, n)
        key = f"{a}{b}"
        for m, perm in [("UBM", None), ("PERM0", 0)]:
            scores[(key, m)] = C.embed({"x": x, "channel_positions": pos}, "small", perm, cache_key=f"ivy_pos{key}")
        log("embedded", key)
    for task, (mask, y) in tasks.items():
        idx = np.where(mask)[0]; yy = y[idx]; plants = d["plant"][idx]
        boot = np.char.add(plants.astype(str), d["fname"][idx].astype(str))
        sh = lopo_scores(hand[idx], yy, plants)
        r = {"n": np.bincount(yy, minlength=2).tolist(), "HAND_auc": C.auc(yy, sh), "by_pair": {}}
        for a, b in PAIRS:
            key = f"{a}{b}"
            su = lopo_scores(scores[(key, "UBM")][idx], yy, plants)
            sp = lopo_scores(scores[(key, "PERM0")][idx], yy, plants)
            dh = C.cluster_bootstrap_diff(yy, su, sh, boot); dp = C.cluster_bootstrap_diff(yy, su, sp, boot)
            r["by_pair"][key] = dict(UBM_auc=C.auc(yy, su), PERM0_auc=C.auc(yy, sp),
                                     UBM_minus_HAND=dict(diff=dh[0], ci95=[dh[1], dh[2]], p=dh[3]),
                                     UBM_minus_PERM0=dict(diff=dp[0], ci95=[dp[1], dp[2]], p=dp[3]))
            log(task, key, round(r["by_pair"][key]["UBM_auc"], 4), "HAND", round(r["HAND_auc"], 4),
                "dH", [round(v, 3) for v in dh[:3]], "PERM0", round(r["by_pair"][key]["PERM0_auc"], 4))
        u = [v["UBM_auc"] for v in r["by_pair"].values()]; pp = [v["PERM0_auc"] for v in r["by_pair"].values()]
        r["R_UBM"] = max(u) - min(u); r["R_PERM0"] = max(pp) - min(pp)
        k_h = sum(v["UBM_minus_HAND"]["ci95"][0] > 0 for v in r["by_pair"].values())
        k_p = sum(v["UBM_minus_PERM0"]["ci95"][0] > 0 for v in r["by_pair"].values())
        call = lambda k: "SURVIVES" if k == 8 else ("PARTIAL" if k == 7 else "FAILS")
        r["beats_HAND_pairs"] = k_h; r["beats_HAND_call"] = call(k_h)
        r["beats_PERM0_pairs"] = k_p; r["beats_PERM0_call"] = call(k_p)
        if task == "T2_rain":
            c = r["by_pair"]["C3C4"]
            r["reproduction"] = dict(UBM=c["UBM_auc"], HAND=r["HAND_auc"], round1_UBM=0.948, round1_HAND=0.919,
                                     ok=bool(abs(c["UBM_auc"] - 0.948) <= 0.01 and abs(r["HAND_auc"] - 0.919) <= 0.01))
        res[task] = r
        log(task, "R_UBM", round(r["R_UBM"], 3), "beats HAND", k_h, r["beats_HAND_call"], "beats PERM0", k_p, r["beats_PERM0_call"])
    res["runtime_s"] = time.time() - T0
    json.dump(res, open(OUT, "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
