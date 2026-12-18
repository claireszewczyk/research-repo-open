"""Addendum Part 1 tests K1-K6, K8-K9 (docs/10_preregistration_addendum.md). K7 is in kills_synthpop.py.

All ivy scores come from LOPMO rain probes: trained on T2 rain/dry windows of the other 3 plants in the other
months, applied to the held-out plant in the held-out month. Checkpointed per (tag, model, fold).
"""
import json
import os

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import roc_auc_score

import common as C
import plants_data as P

K = f"{C.CACHE}/kills"
PARTS = f"{K}/parts"
os.makedirs(PARTS, exist_ok=True)
OUT = "DATA_DIR/ubm-discovery/results"
PERMS = ["PERM0", "PERM1", "PERM2"]
ENC = {"UBM-small": ("small", None), "PERM0": ("small", 0), "PERM1": ("small", 1), "PERM2": ("small", 2)}

d = P.ivy_windows()
W = P.weather()
lab = P.ivy_labels(d)
t2_mask, t2_y = lab["T2_rain"]
plant, month = d["plant"].astype(str), d["month"].astype(int)
fileclu = np.char.add(plant, d["fname"].astype(str))
t0 = pd.to_datetime(d["t0"].astype(str))
F = {m: np.load(f"{C.CACHE}/emb_ivy_{s}_{p}.npy") for m, (s, p) in ENC.items()}
F["HAND"] = C.hand_features(d["x"])
pops = np.load(f"{K}/pop_feats.npy")  # (n, 3): pop count, sum |A|/sigma, shift count
POPF = np.log1p(pops)

# timing windows
tm = pd.read_csv(f"{K}/timing_meta.csv")
tz = np.load(f"{K}/timing.npz")
tin = {"x": torch.from_numpy(tz["x"]), "channel_positions": torch.from_numpy(tz["pos"])}
FT = {m: C.embed(tin, s, p, cache_key="timing") for m, (s, p) in ENC.items()}
FT["HAND"] = C.hand_features(tz["x"])
t_plant = tm["plant"].values.astype(str)
t_month = pd.to_datetime(tm["onset"]).dt.month.values


def lopmo(tag, feats, train_mask, y, tfeats=None):
    """Scores for every ivy window (and timing window) from LOPMO probes. Returns (ivy_scores, timing_scores)."""
    path = f"{PARTS}/{tag}.npz"
    if os.path.exists(path):
        z = np.load(path)
        return z["s"], z["ts"]
    s = np.full(len(y), np.nan)
    ts = np.full(len(tm), np.nan)
    for p in ["P1", "P2", "P3", "P5"]:
        for mo in sorted(set(month)):
            te = (plant == p) & (month == mo)
            tte = (t_plant == p) & (t_month == mo)
            if not te.any() and not tte.any():
                continue
            tr = train_mask & (plant != p) & (month != mo)
            if len(set(y[tr])) < 2:
                continue
            probe = C.make_probe().fit(feats[tr], y[tr])
            if te.any():
                s[te] = probe.predict_proba(feats[te])[:, 1]
            if tfeats is not None and tte.any():
                ts[tte] = probe.predict_proba(tfeats[tte])[:, 1]
    np.savez(path, s=s, ts=ts)
    print("done", tag, flush=True)
    return s, ts


def boot_two(pos_s, pos_c, neg_s, neg_c, neg_w=None, n=2000, seed=0):
    """AUC(pos vs neg) with independent cluster resampling of each side. p = P(AUC_b <= 0.5)."""
    rng = np.random.default_rng(seed)
    neg_w = np.ones(len(neg_s)) if neg_w is None else neg_w

    def a(ps, ns, nw):
        y = np.r_[np.ones(len(ps)), np.zeros(len(ns))]
        return roc_auc_score(y, np.r_[ps, ns], sample_weight=np.r_[np.ones(len(ps)) * nw.sum() / max(len(ps), 1), nw])

    obs = a(pos_s, neg_s, neg_w)
    pi = {c: np.where(pos_c == c)[0] for c in np.unique(pos_c)}
    ni = {c: np.where(neg_c == c)[0] for c in np.unique(neg_c)}
    pk, nk = list(pi), list(ni)
    bs = []
    for _ in range(n):
        ii = np.concatenate([pi[k] for k in rng.choice(pk, len(pk))])
        jj = np.concatenate([ni[k] for k in rng.choice(nk, len(nk))])
        bs.append(a(pos_s[ii], neg_s[jj], neg_w[jj]))
    bs = np.array(bs)
    return dict(auc=obs, ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                p_one_sided=float((bs <= 0.5).mean()), n_pos=int(len(pos_s)), n_neg=int(len(neg_s)))


def cmp(y, sa, sb, clu):
    dd, lo, hi, p = C.cluster_bootstrap_diff(y, sa, sb, clu)
    return dict(diff=dd, ci95=[lo, hi], p_one_sided=p)


res = {}
# ---------------- standard LOPMO rain scores for all ivy + timing windows
S, TS = {}, {}
for m in F:
    S[m], TS[m] = lopmo(f"std_{m}", F[m], t2_mask, t2_y, FT[m])
y = t2_y
mk = t2_mask & ~np.isnan(S["UBM-small"])
res["reference_T2_lopmo"] = {m: C.auc(y[mk], S[m][mk]) for m in S}

# ---------------- K1, K2 timing
hum_dry = t2_mask & (t2_y == 0) & (d["rh"].astype(float) >= 85)
curve = {}
for tau in sorted(tm["tau"].unique()):
    sel = (tm["tau"] == tau).values
    row = {}
    for m in S:
        ok = sel & ~np.isnan(TS[m])
        refm = hum_dry & ~np.isnan(S[m])
        # restrict reference to plant-months that have onset windows
        pm = set(zip(t_plant[ok], t_month[ok]))
        refm &= np.array([(a, b) in pm for a, b in zip(plant, month)])
        row[m] = C.auc(np.r_[np.ones(ok.sum()), np.zeros(refm.sum())], np.r_[TS[m][ok], S[m][refm]])
        row[f"{m}_median_score"] = float(np.median(TS[m][ok]))
    row["n_windows"] = int(sel.sum())
    curve[int(tau)] = row
res["timing_curve_auc_vs_humid_dry"] = curve
for name, tau in [("K1_lead_tau0", 0), ("K2_onset_tau10", 10)]:
    ok = (tm["tau"] == tau).values & ~np.isnan(TS["UBM-small"])
    pm = set(zip(t_plant[ok], t_month[ok]))
    refm = hum_dry & ~np.isnan(S["UBM-small"]) & np.array([(a, b) in pm for a, b in zip(plant, month)])
    res[name] = boot_two(TS["UBM-small"][ok], tm["onset"].values[ok], S["UBM-small"][refm], fileclu[refm])
    print(name, res[name], flush=True)
# weather around onsets, for the figure
wx = []
for T0 in pd.to_datetime(tm["onset"].unique()):
    for tau in sorted(tm["tau"].unique()):
        te = T0 + pd.Timedelta(minutes=int(tau))
        sl = W.loc[te - pd.Timedelta(seconds=1599): te]
        wx.append(dict(tau=int(tau), rh=sl["rh"].mean(), wind=sl["wind"].mean(), precip=sl["precip"].sum()))
res["timing_weather_curve"] = pd.DataFrame(wx).groupby("tau").mean().to_dict()

# ---------------- K3 dew
cache_w = f"{K}/window_weather.csv"
if os.path.exists(cache_w):
    ww = pd.read_csv(cache_w)
else:
    rows = []
    for a in t0:
        sl = W.loc[a: a + pd.Timedelta(seconds=1599)]
        wide = W.loc[a - pd.Timedelta("6h"): a + pd.Timedelta(seconds=1599) + pd.Timedelta("6h")]
        rows.append(dict(spread=(sl["temp"] - sl["dew"]).mean(), wind=sl["wind"].mean(), precip6=wide["precip"].sum(min_count=1)))
    ww = pd.DataFrame(rows)
    ww.to_csv(cache_w, index=False)
rad, rh = d["radiation"].astype(float), d["rh"].astype(float)
base = (ww["precip6"].values == 0) & (rad < 1) & (t0.hour.values <= 8)
D = base & (ww["spread"].values <= 1.0) & (ww["wind"].values <= 0.5)
H = base & ~D
rbin = np.floor(rh / 2).astype(int)
dcount = pd.Series(rbin[D]).value_counts()
hcount = pd.Series(rbin[H]).value_counts()
w = np.array([dcount.get(b, 0) / hcount.get(b, 1) if dcount.get(b, 0) else 0.0 for b in rbin])
Hm = H & (w > 0)
night = np.array([str(a.date()) for a in t0])
dew = {"n_D": int(D.sum()), "n_H_matched": int(Hm.sum()), "n_D_nights": int(len(set(night[D])))}
for m in S:
    okD, okH = D & ~np.isnan(S[m]), Hm & ~np.isnan(S[m])
    yy = np.r_[np.ones(okD.sum()), np.zeros(okH.sum())]
    dew[f"{m}_weighted_auc"] = roc_auc_score(yy, np.r_[S[m][okD], S[m][okH]],
                                             sample_weight=np.r_[np.ones(okD.sum()) * w[okH].sum() / max(okD.sum(), 1), w[okH]])
    # share of D windows above the fold's 95 %-specificity threshold on T2 dry windows
    above = []
    for p in ["P1", "P2", "P3", "P5"]:
        for mo in set(month):
            f = (plant == p) & (month == mo)
            dry = f & t2_mask & (t2_y == 0) & ~np.isnan(S[m])
            if dry.sum() < 20 or not (f & okD).any():
                continue
            thr = np.quantile(S[m][dry], 0.95)
            above += list(S[m][f & okD] > thr)
    dew[f"{m}_share_D_above_95spec"] = float(np.mean(above)) if above else None
okD, okH = D & ~np.isnan(S["UBM-small"]), Hm & ~np.isnan(S["UBM-small"])
dew["K3"] = boot_two(S["UBM-small"][okD], night[okD], S["UBM-small"][okH], night[okH], neg_w=w[okH])
res["dew"] = dew
print("dew", dew, flush=True)

# ---------------- K4-K6 pops
yk, sk = y[mk], mk
res["pop_calibration"] = json.load(open(f"{K}/pop_calibration.json"))
res["pop_descriptives"] = {"mean_pops_rain": float(pops[mk & (y == 1), 0].mean()), "mean_pops_dry": float(pops[mk & (y == 0), 0].mean()),
                           "share_rain_with_pop": float((pops[mk & (y == 1), 0] > 0).mean()),
                           "share_dry_with_pop": float((pops[mk & (y == 0), 0] > 0).mean())}
k4 = cmp(y[mk], pops[mk, 0].astype(float), np.zeros(mk.sum()), fileclu[mk])
k4["auc"] = C.auc(y[mk], pops[mk, 0])
res["K4_pop_count_rain_vs_dry"] = k4
SP = {}
for pm in PERMS:
    SP[pm], _ = lopmo(f"permpop_{pm}", np.c_[F[pm], POPF], t2_mask, t2_y)
best_pp = max(PERMS, key=lambda m: C.auc(y[mk], SP[m][mk]))
best_p = max(PERMS, key=lambda m: C.auc(y[mk], S[m][mk]))
k5 = cmp(y[mk], S["UBM-small"][mk], SP[best_pp][mk], fileclu[mk])
k5.update(auc_ubm=C.auc(y[mk], S["UBM-small"][mk]), auc_perm=C.auc(y[mk], S[best_p][mk]), auc_perm_plus_pop=C.auc(y[mk], SP[best_pp][mk]),
          best_perm=best_p, best_perm_plus_pop=best_pp)
# share of gap explained, bootstrap over plant x file
rng = np.random.default_rng(1)
ug = np.unique(fileclu[mk])
ix = {g: np.where(fileclu[mk] == g)[0] for g in ug}
yy, su, sp, spp = y[mk], S["UBM-small"][mk], S[best_p][mk], SP[best_pp][mk]
fr = []
for _ in range(2000):
    ii = np.concatenate([ix[g] for g in rng.choice(ug, len(ug))])
    if len(set(yy[ii])) < 2:
        continue
    gap = C.auc(yy[ii], su[ii]) - C.auc(yy[ii], sp[ii])
    fr.append((C.auc(yy[ii], spp[ii]) - C.auc(yy[ii], sp[ii])) / gap if gap > 0 else np.nan)
fr = np.array(fr)
k5["gap_explained"] = (k5["auc_perm_plus_pop"] - k5["auc_perm"]) / (k5["auc_ubm"] - k5["auc_perm"])
k5["gap_explained_ci95"] = [float(np.nanpercentile(fr, 2.5)), float(np.nanpercentile(fr, 97.5))]
res["K5_ubm_vs_perm_plus_pops"] = k5
z = mk & (pops[:, 0] == 0)
best_pz = max(PERMS, key=lambda m: C.auc(y[z], S[m][z]))
k6 = cmp(y[z], S["UBM-small"][z], S[best_pz][z], fileclu[z])
k6.update(n=np.bincount(y[z], minlength=2).tolist(), auc_ubm=C.auc(y[z], S["UBM-small"][z]), auc_perm=C.auc(y[z], S[best_pz][z]),
          auc_hand=C.auc(y[z], S["HAND"][z]), best_perm=best_pz)
res["K6_zero_pop_windows"] = k6
print("K4-6", res["K4_pop_count_rain_vs_dry"], k5, k6, flush=True)

# ---------------- K8, K9 maintenance (pre-registered rule, then Deviation 7, docs/14_addendum_deviations.md)
fl = pd.read_csv(f"{K}/visit_flags.csv")
day = np.array([str(a.date()) for a in t0])
rain_day = W["precip"].groupby(W.index.date).sum() > 0
from scipy.stats import fisher_exact  # noqa: E402


def maint_run(tag, comps, site_rule=True):
    f = fl[fl.why.apply(lambda w: any(c in w.split(",") for c in comps))]
    site_days = set(f.groupby("day").plant.nunique().loc[lambda s: s >= 2].index) if site_rule else set()
    plant_days = set(zip(f.plant, f.day))
    excl = np.array([(p, dd) in plant_days or dd in site_days for p, dd in zip(plant, day)])
    keep = t2_mask & ~excl
    out = {"components": comps, "site_rule": site_rule, "n_kept": np.bincount(y[keep], minlength=2).tolist(),
           "rain_days_kept": int(len(set(day[keep & (y == 1)]))), "flagged_days": int(len(set(f.day)))}
    if (keep & (y == 1)).sum() < 30:
        out["status"] = "not computable (fewer than 30 rain windows remain)"
        return out, excl
    SM = {m: lopmo(f"maint_{tag}_{m}", F[m], keep, t2_y)[0] for m in F}
    km = keep & ~np.isnan(SM["UBM-small"])
    bp = max(PERMS, key=lambda m: C.auc(y[km], SM[m][km]))
    out.update({m: C.auc(y[km], SM[m][km]) for m in SM})
    out.update(best_perm=bp, vs_best_perm=cmp(y[km], SM["UBM-small"][km], SM[bp][km], fileclu[km]),
               vs_hand=cmp(y[km], SM["UBM-small"][km], SM["HAND"][km], fileclu[km]))
    pdays = pd.DataFrame({"plant": plant, "day": day}).drop_duplicates()
    pdays["flag"] = [(p, dd) in plant_days or dd in site_days for p, dd in zip(pdays.plant, pdays.day)]
    pdays["rain"] = [bool(rain_day.get(pd.Timestamp(dd).date(), False)) for dd in pdays.day]
    tab = pd.crosstab(pdays.flag, pdays.rain)
    out["flag_by_rain_table"] = {str(k): v for k, v in tab.to_dict().items()}
    if tab.shape == (2, 2):
        out["fisher_odds_ratio_p"] = list(fisher_exact(tab.values))
    print("maint", tag, out, flush=True)
    return out, excl


maint = {"n_before": np.bincount(y[mk], minlength=2).tolist(), "rain_days_before": int(len(set(day[mk & (y == 1)])))}
maint["preregistered_rule"], _ = maint_run("prereg", ["gap", "scale", "shift", "corrflip"])
maint["deviation7_primary_gap_scale"], excl = maint_run("dev7", ["gap", "scale"])
for comps in [["shift"], ["corrflip"]]:
    for sr in [True, False]:
        maint[f"sensitivity_{comps[0]}_{'site' if sr else 'plantonly'}"], _ = maint_run(f"sens_{comps[0]}_{sr}", comps, sr)
res["maintenance"] = maint
print("maint", maint, flush=True)

json.dump(res, open(f"{OUT}/kills_part1.json", "w"), indent=1, default=float)
np.savez(f"{OUT}/kills_part1_scores.npz", **{f"S_{m}": S[m] for m in S}, **{f"TS_{m}": TS[m] for m in TS}, D=D, Hm=Hm, w=w, excl=excl)
print("ALL DONE", flush=True)
