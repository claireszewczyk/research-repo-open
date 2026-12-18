"""Embeddings, zero-shot probes, all pre-registered tests and kill tests. Writes results/*.json.
Follows docs/04_preregistration.md; anything not in it is labelled exploratory in the output."""
import json, os, sys, time
import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, cross_val_predict
from r2lib import WORK, embed, hand_features, phase_randomise, fit_probe, probe, per_animal_auc, boot_diff, holm, preprocess_1ch

RES = sys.argv[1] if len(sys.argv) > 1 else "../results"
os.makedirs(RES, exist_ok=True)
W, NREM, REM = 0, 1, 2
FEATS = ["UBM", "PERM0", "PERM1", "PERM2", "HAND", "DELTA", "TINY"]
T0 = time.time()


def log(*a): print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


def dump(name, obj): json.dump(obj, open(f"{RES}/{name}.json", "w"), indent=1, default=float)


def feats(name, x, pos, which=FEATS):
    out = {}
    for f in which:
        path = f"{WORK}/emb_{name}_{f}.npy"
        if os.path.exists(path): out[f] = np.load(path); continue
        if f == "UBM": v = embed(x, pos)
        elif f.startswith("PERM"): v = embed(x, pos, perm=int(f[-1]))
        elif f == "TINY": v = embed(x, pos, size="tiny")
        elif f == "HAND": v = hand_features(x)
        elif f == "DELTA": v = hand_features(x)[:, :1]
        np.save(path, v); out[f] = v
        log("embedded", name, f, v.shape)
    return out


def lp(m, X):
    p = np.clip(m.predict_proba(X), 1e-9, 1); return np.log(p)


def scores(L):
    """Log-prob differences used by the pre-registered metrics."""
    return dict(nrem_w=L[:, NREM] - L[:, W], rem_nrem=L[:, REM] - L[:, NREM], wake_nrem=L[:, W] - L[:, NREM],
                sleep_w=np.logaddexp(L[:, NREM], L[:, REM]) - L[:, W])


def mouse_tasks(S, y, g, emg=None):
    out = {}
    out["P1"] = per_animal_auc(y, S["nrem_w"], g, NREM, W)
    out["P4"] = per_animal_auc(y, S["rem_nrem"], g, REM, NREM)
    out["K9"] = per_animal_auc(y, S["wake_nrem"], g, REM, NREM)
    if emg is not None:
        keep = np.ones(len(y), bool)
        for a in np.unique(g):
            m = (g == a) & (y == W)
            if m.sum() >= 3:
                thr = np.percentile(emg[m], 100 / 3); keep[m & (emg > thr)] = False
        out["K2"] = per_animal_auc(y[keep], S["nrem_w"][keep], g[keep], NREM, W)
    return out


def main():
    H = np.load(f"{WORK}/human.npz"); M = np.load(f"{WORK}/mouse.npz")
    hy, hg = H["y"], H["g"]; my, mg, emg, mlab = M["y"], M["g"], M["emg"], M["lab"]
    log("human", len(hy), "mouse", len(my), np.bincount(my))
    HF = feats("human", H["x"], H["pos"]); MF = feats("mouse", M["x"], M["pos"])

    # ---- S1 + probes ----
    models, s1, Cs = {}, {}, {}
    for f in FEATS:
        m, C = fit_probe(HF[f], hy, hg); models[f] = m; Cs[f] = C
        pr = cross_val_predict(probe(C), HF[f], hy, groups=hg, cv=GroupKFold(5), method="predict_proba")
        s1[f] = float(roc_auc_score(hy, pr, multi_class="ovr", average="macro"))
        log("S1", f, round(s1[f], 3), "C", C)
    dump("s1_human_sanity", dict(macro_auc=s1, C=Cs, passes=s1["UBM"] >= 0.80, n_windows=int(len(hy)), n_subjects=int(len(np.unique(hg)))))

    # ---- zero-shot mouse ----
    MS = {f: scores(lp(models[f], MF[f])) for f in FEATS}
    MT = {f: mouse_tasks(MS[f], my, mg, emg) for f in FEATS}
    calib = {f: np.bincount(models[f].predict(MF[f]), minlength=3).tolist() for f in FEATS}
    best_perm = {t: max(["PERM0", "PERM1", "PERM2"], key=lambda f: MT[f][t][0]) for t in ["P1", "P4", "K2"]}

    # ---- rat ----
    R = np.load(f"{WORK}/rat.npz") if os.path.exists(f"{WORK}/rat.npz") else None
    RT = {}
    if R is not None and len(R["y"]):
        RF = feats("rat", R["x"], R["pos"])
        for f in FEATS:
            RT[f] = per_animal_auc(R["y"], scores(lp(models[f], RF[f]))["sleep_w"], R["g"], 1, 0)

    # ---- shuffled-label null (UBM, fixed C) ----
    rng = np.random.default_rng(0); null = {"P1": [], "P4": [], "P6": []}
    npath = f"{WORK}/null.json"
    if os.path.exists(npath): null = json.load(open(npath))
    else:
        from joblib import Parallel, delayed
        ry, rg, RFU = (np.asarray(R["y"]), np.asarray(R["g"]), RF["UBM"]) if RT else (None, None, None)
        perms = []
        for r in range(int(os.environ.get("NNULL", 200))):
            ys = hy.copy()
            for s in np.unique(hg):
                i = np.where(hg == s)[0]; ys[i] = rng.permutation(ys[i])
            perms.append(ys)
        def one(ys):
            m = probe(Cs["UBM"]).fit(HF["UBM"], ys)
            S = scores(lp(m, MF["UBM"]))
            out = [per_animal_auc(my, S["nrem_w"], mg, NREM, W)[0], per_animal_auc(my, S["rem_nrem"], mg, REM, NREM)[0]]
            out.append(per_animal_auc(ry, scores(lp(m, RFU))["sleep_w"], rg, 1, 0)[0] if RT else float("nan"))
            return out
        res = Parallel(n_jobs=3, verbose=5)(delayed(one)(ys) for ys in perms)
        null = {"P1": [r[0] for r in res], "P4": [r[1] for r in res], "P6": [r[2] for r in res] if RT else []}
        json.dump(null, open(npath, "w"))
    pnull = lambda obs, L: (1 + sum(v >= obs for v in L)) / (1 + len(L)) if L else float("nan")

    A = {}
    A["P1"] = dict(test="mouse NREM vs W, UBM > shuffled-label null", auc=MT["UBM"]["P1"][0], p=pnull(MT["UBM"]["P1"][0], null["P1"]), null_mean=float(np.mean(null["P1"])))
    A["P2"] = dict(test="P1 task, UBM > best PERM", best_perm=best_perm["P1"], perm_auc=MT[best_perm["P1"]]["P1"][0], **boot_diff(MT["UBM"]["P1"][1], MT[best_perm["P1"]]["P1"][1]))
    A["P3"] = dict(test="P1 task, UBM > HAND", hand_auc=MT["HAND"]["P1"][0], **boot_diff(MT["UBM"]["P1"][1], MT["HAND"]["P1"][1]))
    A["P4"] = dict(test="mouse REM vs NREM, UBM > null", auc=MT["UBM"]["P4"][0], p=pnull(MT["UBM"]["P4"][0], null["P4"]), null_mean=float(np.mean(null["P4"])))
    A["P5"] = dict(test="P4 task, UBM > HAND", hand_auc=MT["HAND"]["P4"][0], **boot_diff(MT["UBM"]["P4"][1], MT["HAND"]["P4"][1]))
    if RT:
        A["P6"] = dict(test="rat sleep-likely vs quiet-wake-likely (both immobile), UBM > null", auc=RT["UBM"][0], p=pnull(RT["UBM"][0], null["P6"]),
                       null_mean=float(np.mean(null["P6"])), n_rats=len(RT["UBM"][1]))
    else:
        A["P6"] = dict(test="rat", not_runnable=True, p=1.0)
    adj = holm([A[k]["p"] for k in A])
    for k, a in zip(A, adj): A[k]["p_holm"] = float(a); A[k]["significant"] = bool(a < 0.05)

    # ---- kill tests ----
    B = {}
    B["K1"] = dict(test="P1, UBM > DELTA", delta_auc=MT["DELTA"]["P1"][0], **boot_diff(MT["UBM"]["P1"][1], MT["DELTA"]["P1"][1]))
    B["K2a"] = dict(test="NREM vs quiet (low-EMG) wake, UBM > 0.5", auc=MT["UBM"]["K2"][0], **boot_diff(MT["UBM"]["K2"][1], 0.5))
    B["K2b"] = dict(test="K2 task, UBM > HAND", hand_auc=MT["HAND"]["K2"][0], **boot_diff(MT["UBM"]["K2"][1], MT["HAND"]["K2"][1]))
    xs = phase_randomise(M["x"], seed=0)
    SF = feats("mouse_surrogate", xs, M["pos"], ["UBM", "HAND"])
    ST = {f: mouse_tasks(scores(lp(models[f], SF[f])), my, mg) for f in SF}
    B["K3a"] = dict(test="P1, UBM real > UBM phase-randomised", surrogate_auc=ST["UBM"]["P1"][0], **boot_diff(MT["UBM"]["P1"][1], ST["UBM"]["P1"][1]))
    B["K3b"] = dict(test="P4, UBM real > UBM phase-randomised", surrogate_auc=ST["UBM"]["P4"][0], **boot_diff(MT["UBM"]["P4"][1], ST["UBM"]["P4"][1]))
    if RT: B["K8"] = dict(test="rat P6 task, UBM > HAND", hand_auc=RT["HAND"][0], **boot_diff(RT["UBM"][1], RT["HAND"][1]))
    else: B["K8"] = dict(test="rat", not_runnable=True, p=1.0)
    B["K9"] = dict(test="mouse REM scored more wake-like than NREM, UBM AUC > 0.5", auc=MT["UBM"]["K9"][0], hand_auc=MT["HAND"]["K9"][0], **boot_diff(MT["UBM"]["K9"][1], 0.5))
    adj = holm([B[k]["p"] for k in B])
    for k, a in zip(B, adj): B[k]["p_holm"] = float(a); B[k]["significant"] = bool(a < 0.05)

    # ---- descriptive ----
    D = {}
    xr = np.ascontiguousarray(M["x"][..., ::-1])
    RVF = feats("mouse_reversed", xr, M["pos"], ["UBM"])
    RV = mouse_tasks(scores(lp(models["UBM"], RVF["UBM"])), my, mg)
    D["K4_time_reversal"] = {t: dict(real=MT["UBM"][t][0], reversed=RV[t][0]) for t in ["P1", "P4"]}
    _, oz = preprocess_1ch(np.random.default_rng(1).standard_normal(128 * 40), 128, [0.0], ch="Oz")
    pos_oz = np.repeat(oz[:1], len(my), 0)
    OZF = feats("mouse_oz", M["x"], pos_oz, ["UBM"])
    OZ = mouse_tasks(scores(lp(models["UBM"], OZF["UBM"])), my, mg)
    D["K5_position_swap_Oz"] = {t: dict(fp1=MT["UBM"][t][0], oz=OZ[t][0]) for t in ["P1", "P4"]}
    labs = {}
    for lab in sorted(set(mlab)):
        mm = mlab == lab
        r = {f: {t: per_animal_auc(my[mm], MS[f][s][mm], mg[mm], a, b)[0] for t, s, a, b in
                 [("P1", "nrem_w", NREM, W), ("P4", "rem_nrem", REM, NREM)]} for f in ["UBM", "HAND", "DELTA", best_perm["P1"]]}
        labs[lab] = dict(n_mice=int(len(np.unique(mg[mm]))), **r)
    ok = sum(labs[l]["UBM"]["P1"] > 0.5 and labs[l]["UBM"]["P1"] >= labs[l]["HAND"]["P1"] for l in labs)
    D["K6_per_lab"] = dict(labs=labs, n_labs_ubm_above_half_and_ge_hand=int(ok))
    P = np.load(f"{WORK}/phantom.npz")
    PF = feats("phantom", P["x"], P["pos"], ["UBM", "HAND"])
    ph = {}
    for c in sorted(set(P["g"])):
        m = P["g"] == c; pr = models["UBM"].predict_proba(PF["UBM"][m]); prh = models["HAND"].predict_proba(PF["HAND"][m])
        ph[c] = dict(n=int(m.sum()), mean_p_W_NREM_REM=pr.mean(0).tolist(), share_called_W_NREM_REM=np.bincount(pr.argmax(1), minlength=3).tolist(),
                     hand_mean_p=prh.mean(0).tolist())
    brain = ph.get("Brain", {}).get("mean_p_W_NREM_REM", [1, 0, 0])
    D["K10_phantom"] = dict(conditions=ph, danger_flag=bool(brain[1] + brain[2] > 0.5),
                            mouse_mean_p_UBM=models["UBM"].predict_proba(MF["UBM"]).mean(0).tolist())
    warp = {"1": {f: {t: MT[f][t][0] for t in ["P1", "P4"]} for f in ["UBM", "HAND"]}}
    for k in ["0.5", "2", "3"]:
        Wz = np.load(f"{WORK}/mouse_warp{k}.npz")
        WF = feats(f"mouse_warp{k}", Wz["x"], Wz["pos"], ["UBM", "HAND"])
        warp[k] = {f: {t: v[0] for t, v in mouse_tasks(scores(lp(models[f], WF[f])), Wz["y"], Wz["g"]).items()} for f in WF}
        warp[k]["n_windows"] = int(len(Wz["y"]))
    D["K11_time_warp"] = warp
    D["tiny"] = {t: MT["TINY"][t][0] for t in ["P1", "P4", "K9"]}
    D["calibration_counts_W_NREM_REM"] = calib
    D["mouse_true_counts_W_NREM_REM"] = np.bincount(my, minlength=3).tolist()
    D["all_features_mouse"] = {f: {t: MT[f][t][0] for t in MT[f]} for f in FEATS}
    D["all_features_rat"] = {f: RT[f][0] for f in RT}
    D["surrogate_hand"] = {t: ST["HAND"][t][0] for t in ["P1", "P4"]}
    D["per_mouse_auc_UBM_P1"] = MT["UBM"]["P1"][1]

    # ---- verdict (pre-registered rule) ----
    s1ok = s1["UBM"] >= 0.80
    disc = (s1ok and A["P1"]["significant"] and A["P2"]["significant"] and A["P3"]["significant"] and A["P6"]["significant"]
            and A["P1"]["auc"] >= 0.80 and B["K1"]["significant"] and B["K2a"]["significant"] and B["K2b"]["significant"] and ok >= 4)
    if not s1ok: verdict = "UNINTERPRETABLE (S1 failed)"
    elif disc: verdict = "DISCOVERY"
    elif (not A["P1"]["significant"]) or A["P1"]["auc"] < 0.65: verdict = "NULL"
    elif A["P1"]["significant"] and A["P2"]["significant"] and not (A["P3"]["significant"] and B["K1"]["significant"] and B["K2b"]["significant"]): verdict = "WEAK"
    else: verdict = "WEAK (other: P1 holds but not every DISCOVERY condition)"
    dump("primary_family_A", A); dump("kill_family_B", B); dump("descriptive", D)
    dump("verdict", dict(verdict=verdict, s1_ubm=s1["UBM"], labs_ok=ok, runtime_s=time.time() - T0))
    log("VERDICT", verdict)


if __name__ == "__main__":
    main()
