"""Study B: geomagnetic storms x FAA bird strikes. Implements PREREG_B exactly.
Note (transparent deviation log): the prereg text says 'eight 3-hour slots' but the window it defines
(21 UTC on the strike date -> 12 UTC next day) contains five slots; the window definition is used.
"""
import os, subprocess, io, json, numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf
from pandas.tseries.holiday import USFederalHolidayCalendar
from statsmodels.stats.multitest import multipletests
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "results", "B"); os.makedirs(OUT, exist_ok=True)

# ---- strikes (de-identified export) ----
keep = ["INCIDENT_DATE", "TIME_OF_DAY", "TIME", "STATE", "AIRPORT_ID", "PHASE_OF_FLIGHT", "HEIGHT", "SKY", "SPECIES", "DAMAGE_LEVEL", "AIRPORT_LATITUDE"]
cache = os.path.join(ROOT, "data", "derived", "faa_strikes_deid.parquet")
if not os.path.exists(cache):
    raw = subprocess.run(["mdb-export", "-D", "%Y-%m-%d", os.path.join(ROOT, "data/raw/faa/Public.accdb"), "STRIKE_REPORTS"],
                         capture_output=True, text=True, check=True).stdout
    df = pd.read_csv(io.StringIO(raw), usecols=keep, low_memory=False)
    df.to_parquet(cache, index=False)
df = pd.read_parquet(cache)
df["date"] = pd.to_datetime(df.INCIDENT_DATE, format="%m/%d/%y %H:%M:%S", errors="coerce")
df = df[df.date.notna()]
NONBIRD = ["deer", "coyote", "fox", "bat", "rabbit", "hare", "skunk", "turtle", "tortoise", "alligator", "opossum", "raccoon",
           "dog", "cat", "armadillo", "woodchuck", "squirrel", "prairie dog", "elk", "moose", "pronghorn", "bobcat", "muskrat",
           "beaver", "iguana", "snake", "cattle", "horse", "pig", "porcupine", "badger", "marmot", "mink", "otter", "weasel",
           "javelina", "caribou", "wolf", "bear", "lizard", "mouse", "rat", "vole", "gopher"]
sp = df.SPECIES.fillna("").str.lower()
pat = r"\b(" + "|".join(NONBIRD) + r")s?\b"
df["bird"] = ~sp.str.contains(pat, regex=True)
birds = df[df.bird].copy()
mig = birds.date.dt.month.isin([3, 4, 5, 8, 9, 10, 11])
night = birds.TIME_OF_DAY.fillna("").str.strip().str.lower().eq("night")
# prereg: split by state; states whose geographic centroid is >= 40N
NORTH_STATES = {"AK","WA","OR","ID","MT","WY","ND","SD","NE","MN","IA","WI","MI","IL","OH","PA","NY","NJ","CT","RI","MA","VT","NH","ME"}
st = birds.STATE.fillna("").str.strip().str.upper()
north = st.isin(NORTH_STATES)
south = (st.str.len() == 2) & ~north

# ---- Kp ----
kp = pd.read_csv(os.path.join(ROOT, "data/raw/kp/Kp_since_1932.txt"), comment="#", sep=r"\s+", header=None)
kp = kp.iloc[:, [0, 1, 2] + list(range(7, 15))]; kp.columns = ["y", "m", "d"] + [f"k{i}" for i in range(1, 9)]
kp["date"] = pd.to_datetime(dict(year=kp.y, month=kp.m, day=kp.d))
kp = kp.set_index("date")
nxt = kp[["k1", "k2", "k3", "k4"]].shift(-1)          # 00-12 UTC of next day
kwin = pd.concat([kp[["k8"]], nxt], axis=1).max(axis=1)  # 21-24 UTC today + 00-12 UTC tomorrow
kwin = kwin.where(kwin >= 0)

def daily(mask, start, end, months=None):
    days = pd.date_range(start, end, freq="D")
    if months: days = days[days.month.isin(months)]
    c = birds[mask].groupby(birds[mask].date).size().reindex(days, fill_value=0)
    d = pd.DataFrame({"n": c.values}, index=days)
    d["kp"] = kwin.reindex(days).values
    d["storm"] = (d.kp >= 5).astype(int)
    d["ym"] = d.index.strftime("%Y-%m"); d["woy"] = d.index.isocalendar().week.values.astype(int).clip(max=52)
    d["dow"] = d.index.dayofweek
    hol = USFederalHolidayCalendar().holidays(start, end)
    d["hol"] = d.index.isin(hol).astype(int)
    return d.dropna(subset=["kp"])

def fit(d, term):
    for _ in range(3):  # all-zero FE groups carry no information in Poisson/NB FE models
        for g in ["ym", "woy", "dow"]:
            d = d[d.groupby(g).n.transform("sum") > 0]
    f = f"n ~ {term} + C(ym) + C(woy) + C(dow) + hol"
    p = smf.glm(f, d, family=sm.families.Poisson()).fit()
    mu = p.mu; alpha = max(1e-6, (((d.n - mu) ** 2 - d.n) / mu ** 2).mean())  # moment estimate as start
    # ML for alpha via statsmodels NegativeBinomial on same design
    try:
        nbm = smf.negativebinomial(f, d).fit(disp=0, maxiter=200, start_params=np.append(p.params.values, alpha))
        alpha = float(nbm.params["alpha"])
    except Exception:
        pass
    fam = "negbin"
    try:
        r = smf.glm(f, d, family=sm.families.NegativeBinomial(alpha=alpha)).fit(cov_type="HC1")
        assert np.isfinite(r.bse[term])
    except Exception:  # sparse subsets: fall back to Poisson with robust SEs (documented)
        r = smf.glm(f, d, family=sm.families.Poisson()).fit(cov_type="HC1"); fam = "poisson-robust"
    b, se = r.params[term], r.bse[term]
    return dict(term=term, rr=float(np.exp(b)), lo=float(np.exp(b - 1.96 * se)), hi=float(np.exp(b + 1.96 * se)),
                family=fam, z=float(b / se), p=float(r.pvalues[term]), alpha=alpha, n_days=int(len(d)), n_strikes=int(d.n.sum()),
                storm_days=int(d.storm.sum()), mean_storm=float(d.n[d.storm == 1].mean()), mean_quiet=float(d.n[d.storm == 0].mean()))

from scipy.stats import norm
res = {}
for period, (s, e) in {"discovery": ("1990-01-01", "2007-12-31"), "replication": ("2008-01-01", "2025-12-31")}.items():
    out = {}
    out["B1"] = fit(daily(mig & night, s, e, [3, 4, 5, 8, 9, 10, 11]), "storm")
    out["B2"] = fit(daily(pd.Series(True, index=birds.index), s, e), "storm")
    out["B3"] = fit(daily(mig & night, s, e, [3, 4, 5, 8, 9, 10, 11]), "kp")
    out["explor_north"] = fit(daily(mig & night & north, s, e, [3, 4, 5, 8, 9, 10, 11]), "storm")
    out["explor_south"] = fit(daily(mig & night & south, s, e, [3, 4, 5, 8, 9, 10, 11]), "storm")
    holm = multipletests([out[k]["p"] for k in ["B1", "B2", "B3"]], method="holm")[1]
    for k, h in zip(["B1", "B2", "B3"], holm): out[k]["p_holm"] = float(h)
    res[period] = out
# replication one-sided p in direction of discovery estimate
for k in ["B1", "B2", "B3", "explor_north", "explor_south"]:
    d, r = res["discovery"][k], res["replication"][k]
    sign = np.sign(np.log(d["rr"]))
    r["p_one_sided_same_dir"] = float(1 - norm.cdf(sign * r["z"]))
json.dump(res, open(os.path.join(OUT, "results_B.json"), "w"), indent=1)
for per in res:
    for k, v in res[per].items():
        print(per, k, {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items()})
