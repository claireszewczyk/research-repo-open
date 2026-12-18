"""Addendum Part 2, tests K10-K12: the ivy rain probe, trained on all ivy T2 windows, applied unchanged to the
Vitis vineyard; plus pre-registered secondaries and the descriptive Phyclops conifer run."""
import json
import os

import joblib
import numpy as np
import torch

import common as C
import plants_data as P
import site2_data as S2

ENC = {"UBM-small": ("small", None), "PERM0": ("small", 0), "PERM1": ("small", 1), "PERM2": ("small", 2)}
OUT = "DATA_DIR/ubm-discovery/results"
PROBES = f"{C.CACHE}/kills/final_ivy_probes"
os.makedirs(PROBES, exist_ok=True)


def final_probes():
    d = P.ivy_windows()
    mask, y = P.ivy_labels(d)["T2_rain"]
    out = {}
    for m, (s, p) in list(ENC.items()) + [("HAND", (None, None))]:
        path = f"{PROBES}/{m}.joblib"
        if not os.path.exists(path):
            X = C.hand_features(d["x"][mask]) if m == "HAND" else np.load(f"{C.CACHE}/emb_ivy_{s}_{p}.npy")[mask]
            joblib.dump(C.make_probe().fit(X, y[mask]), path)
        out[m] = joblib.load(path)
    return out


def feats(z, key):
    inp = {"x": torch.from_numpy(z["x"]), "channel_positions": torch.from_numpy(z["pos"])}
    f = {m: C.embed(inp, s, p, cache_key=key) for m, (s, p) in ENC.items()}
    f["HAND"] = C.hand_features(z["x"])
    return f


def main():
    probes = final_probes()
    v = S2.vitis_windows()
    Fv = feats(v, "vitis")
    sc = {m: probes[m].predict_proba(Fv[m])[:, 1] for m in probes}
    rain = v["rain_all_near"].astype(bool)
    dry = v["dry_wide"].astype(bool) & ~rain
    mask = rain | dry
    y = rain[mask].astype(int)
    clu = np.char.add(v["unit"].astype(str), v["day"].astype(str))[mask]
    res = {"n_windows_total": int(len(rain)), "n": np.bincount(y, minlength=2).tolist(),
           "n_rain_days": int(len(set(v["day"][rain]))), "auc": {m: C.auc(y, sc[m][mask]) for m in sc}}
    dd, lo, hi, p = C.cluster_bootstrap_diff(y, sc["UBM-small"][mask], np.zeros(mask.sum()), clu)
    res["K10_ubm_auc_above_half"] = dict(auc=dd + 0.5, ci95=[lo + 0.5, hi + 0.5], p_one_sided=p)
    best = max(["PERM0", "PERM1", "PERM2"], key=lambda m: res["auc"][m])
    dd, lo, hi, p = C.cluster_bootstrap_diff(y, sc["UBM-small"][mask], sc[best][mask], clu)
    res["K11_ubm_vs_best_perm"] = dict(best_perm=best, diff=dd, ci95=[lo, hi], p_one_sided=p)
    dd, lo, hi, p = C.cluster_bootstrap_diff(y, sc["UBM-small"][mask], sc["HAND"][mask], clu)
    res["K12_ubm_vs_hand"] = dict(diff=dd, ci95=[lo, hi], p_one_sided=p)
    # secondaries
    unit = v["unit"][mask]
    res["per_pair_auc"] = {}
    for u in range(4):
        k = unit == u
        if len(set(y[k])) == 2:
            res["per_pair_auc"][f"channels_{2 * u + 1}-{2 * u + 2}"] = {m: C.auc(y[k], sc[m][mask][k]) for m in sc}
    lw = v["lw"].astype(float)
    lwm = v["dry_wide"].astype(bool) & ~np.isnan(lw)
    if len(set((lw[lwm] > 0).astype(int))) == 2:
        res["leaf_wetness_in_rain_free_hours"] = {"n_wet_dry": np.bincount((lw[lwm] > 0).astype(int), minlength=2).tolist(),
                                                  **{m: C.auc((lw[lwm] > 0).astype(int), sc[m][lwm]) for m in sc}}
    within = {}
    for m in Fv:
        s = np.full(mask.sum(), np.nan)
        X = Fv[m][mask]
        for u in range(4):
            te = unit == u
            if len(set(y[~te])) == 2 and te.any():
                s[te] = C.fit_predict(X[~te], y[~te], X[te])
        ok = ~np.isnan(s)
        within[m] = C.auc(y[ok], s[ok])
    res["within_site_leave_one_pair_out_auc"] = within
    json.dump(res, open(f"{OUT}/site2_vitis.json", "w"), indent=1, default=float)
    np.savez(f"{OUT}/site2_vitis_scores.npz", **{m: sc[m] for m in sc}, rain=rain, dry=dry, unit=v["unit"], t0=v["t0"])
    print(json.dumps(res, indent=1, default=float), flush=True)
    # Phyclops, descriptive
    ph = S2.phyclops_windows()
    Fp = feats(ph, "phyclops")
    np.savez(f"{OUT}/site2_phyclops_scores.npz", t0=ph["t0"], **{m: probes[m].predict_proba(Fp[m])[:, 1] for m in probes})
    print("phyclops done", flush=True)


if __name__ == "__main__":
    main()
