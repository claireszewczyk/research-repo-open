"""Study A: county power outages x fatal crash mix (FARS). Implements PREREG_A.
Implementation note: the prereg's sensitivity 'county-hour Poisson count model with county x year x month and
hour x day-of-week FE' is implemented in its exactly-equivalent conditional form, a time-stratified case-crossover
(referent hours = same county, same year-month, same weekday and clock hour), fit by conditional logit.
"""
import os, sys, glob, json, zipfile, numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests
from statsmodels.discrete.conditional_models import ConditionalLogit
from scipy.stats import norm
from timezonefinder import TimezoneFinder
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "results", "A"); os.makedirs(OUT, exist_ok=True)
DER = os.path.join(ROOT, "data", "derived")
ST = {1:"AL",2:"AK",4:"AZ",5:"AR",6:"CA",8:"CO",9:"CT",10:"DE",11:"DC",12:"FL",13:"GA",15:"HI",16:"ID",17:"IL",18:"IN",19:"IA",20:"KS",21:"KY",
      22:"LA",23:"ME",24:"MD",25:"MA",26:"MI",27:"MN",28:"MS",29:"MO",30:"MT",31:"NE",32:"NV",33:"NH",34:"NJ",35:"NM",36:"NY",37:"NC",38:"ND",
      39:"OH",40:"OK",41:"OR",42:"PA",44:"RI",45:"SC",46:"SD",47:"TN",48:"TX",49:"UT",50:"VT",51:"VA",53:"WA",54:"WV",55:"WI",56:"WY"}

def load_fars(year):
    z = zipfile.ZipFile(os.path.join(ROOT, f"data/raw/fars/FARS{year}.zip"))
    nm = lambda s: [x for x in z.namelist() if x.lower().endswith(s)][0]
    def rd(f, cols):  # some years carry a UTF-8 BOM on the first header field
        t = pd.read_csv(z.open(nm(f)), encoding="latin1", low_memory=False, nrows=0).columns
        ren = {c: c.replace("ï»¿", "").replace("\ufeff", "").strip() for c in t}
        use = [c for c in t if ren[c] in cols]
        return pd.read_csv(z.open(nm(f)), encoding="latin1", low_memory=False, usecols=use).rename(columns=ren)
    a = rd("accident.csv", ["ST_CASE", "STATE", "COUNTY", "YEAR", "MONTH", "DAY", "HOUR", "MINUTE", "DAY_WEEK", "LATITUDE", "LONGITUD",
                             "RELJCT2", "LGT_COND", "WEATHER", "RUR_URB"])
    v = rd("vehicle.csv", ["ST_CASE", "VEH_NO", "VTRAFCON", "VTCONT_F", "VSURCOND"])
    p = rd("person.csv", ["ST_CASE", "PER_TYP", "INJ_SEV"])
    sig = v.groupby("ST_CASE").VTRAFCON.apply(lambda s: s.isin([1, 2, 3, 4, 7, 8, 9]).any())
    nf = v.groupby("ST_CASE").VTCONT_F.apply(lambda s: s.isin([1, 2, 4]).any())
    surf = v.sort_values("VEH_NO").groupby("ST_CASE").VSURCOND.first()
    ped = p[(p.PER_TYP == 5) & (p.INJ_SEV == 4)].ST_CASE.unique()
    a["SIGNAL"] = (a.RELJCT2.isin([2, 3]) & a.ST_CASE.map(sig).fillna(False)).astype(int)
    a["NOTFUNC"] = a.ST_CASE.map(nf).fillna(False).astype(int)
    a["PEDDEATH"] = a.ST_CASE.isin(ped).astype(int)
    a["VSURCOND"] = a.ST_CASE.map(surf)
    return a

def prep(years):
    a = pd.concat([load_fars(y) for y in years], ignore_index=True)
    a = a[(a.HOUR >= 0) & (a.HOUR <= 23)].copy()
    a["MINUTE"] = a.MINUTE.where(a.MINUTE.between(0, 59), 0)
    tf = TimezoneFinder()
    ok = a.LATITUDE.between(15, 72) & a.LONGITUD.between(-180, -60)
    a["tz"] = None
    a.loc[ok, "tz"] = [tf.timezone_at(lng=x, lat=y) for x, y in zip(a.loc[ok, "LONGITUD"], a.loc[ok, "LATITUDE"])]
    maj = a[a.tz.notna()].groupby("STATE").tz.agg(lambda s: s.value_counts().index[0])
    a["tz"] = a.tz.fillna(a.STATE.map(maj))
    local = pd.to_datetime(dict(year=a.YEAR, month=a.MONTH, day=a.DAY, hour=a.HOUR, minute=a.MINUTE), errors="coerce")
    a = a[local.notna()].copy(); local = local[local.notna()]
    utc = []
    for tz, idx in a.groupby("tz").groups.items():
        utc.append(local.loc[idx].dt.tz_localize(tz, ambiguous="NaT", nonexistent="shift_forward").dt.tz_convert("UTC").dt.tz_localize(None))
    a["utc"] = pd.concat(utc); a = a[a.utc.notna()]
    a["hour_utc"] = a.utc.dt.floor("h"); a["fips"] = a.STATE * 1000 + a.COUNTY
    # exposure
    ex = pd.concat([pd.read_parquet(os.path.join(DER, f"eaglei_county_hour_{y}.parquet")) for y in set(years) | {max(years) + 1} if os.path.exists(os.path.join(DER, f"eaglei_county_hour_{y}.parquet"))])
    ex["frac"] = ex.max_out / ex.customers
    a = a.merge(ex[["fips", "hour_utc", "frac"]], on=["fips", "hour_utc"], how="left")
    a["frac"] = a.frac.fillna(0.0).clip(0, 1)  # a few county-hours report more customers out than modeled customers
    # coverage restriction
    mcc = pd.read_csv(os.path.join(ROOT, "data/raw/eaglei/MCC.csv"), encoding="utf-8-sig")
    mcc = set(pd.to_numeric(mcc.County_FIPS, errors="coerce").dropna().astype(int))
    cov = pd.read_csv(os.path.join(ROOT, "data/raw/eaglei/coverage_history.csv"))
    cov["yr"] = pd.to_datetime(cov.year, format="%m/%d/%y").dt.year
    first = cov.sort_values("yr").groupby("state").first().min_pct_covered
    covd = {(r.state, r.yr): r.min_pct_covered for r in cov.itertuples()}
    a["abbr"] = a.STATE.map(ST)
    a["cov"] = [covd.get((s, y), first.get(s, np.nan)) for s, y in zip(a.abbr, a.YEAR)]
    a = a[(a["cov"] >= 0.5) & a.fips.isin(mcc)].copy()
    # covariates
    a["wx"] = a.WEATHER.map({1: "clear", 10: "cloudy", 2: "rain", 3: "snow", 4: "snow", 11: "snow", 12: "snow", 5: "fog", 6: "wind", 7: "wind"}).fillna("other")
    a["surf"] = a.VSURCOND.map({1: "dry", 2: "wet", 3: "snowice", 4: "snowice", 10: "snowice", 11: "wet"}).fillna("other")
    a["light"] = a.LGT_COND.map({1: "day", 2: "dark", 3: "dark", 6: "dark", 4: "twilight", 5: "twilight"}).fillna("other")
    a["OUT10"] = (a.frac >= 0.10).astype(int); a["OUT5"] = (a.frac >= 0.05).astype(int)
    a["band"] = pd.cut(a.frac, [-1, 0.01, 0.05, 0.10, 0.25, 10], labels=["lt1", "1to5", "5to10", "10to25", "ge25"], right=False)
    return a

COV = "C(STATE) + C(YEAR) + C(MONTH) + C(HOUR) + C(DAY_WEEK) + C(wx) + C(surf) + C(RUR_URB)"
def logit(d, y, x="OUT10", extra=""):
    f = f"{y} ~ {x} + {COV}{extra}"
    xv = x[2:-1] if x.startswith("C(") else x
    d = d.dropna(subset=[y, xv])
    r = smf.glm(f, d, family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d.fips)[0]})
    if x.startswith("C("):
        return {k: dict(OR=float(np.exp(r.params[k])), lo=float(np.exp(r.conf_int().loc[k, 0])), hi=float(np.exp(r.conf_int().loc[k, 1])), p=float(r.pvalues[k]))
                for k in r.params.index if k.startswith(x)}
    b, se = r.params[x], r.bse[x]
    return dict(OR=float(np.exp(b)), lo=float(np.exp(b - 1.96 * se)), hi=float(np.exp(b + 1.96 * se)), z=float(b / se), p=float(r.pvalues[x]),
                n=int(len(d)), n_exposed=int(d[x].sum()), events_exposed=int(d.loc[d[x] == 1, y].sum()), events=int(d[y].sum()))

def case_crossover(d, y):
    """Time-stratified case-crossover for crashes with y==1: referents = same county, year-month, weekday, clock hour (UTC)."""
    ex = pd.concat([pd.read_parquet(f) for f in glob.glob(os.path.join(DER, "eaglei_county_hour_*.parquet"))])
    ex["frac"] = ex.max_out / ex.customers
    exd = dict(zip(zip(ex.fips, ex.hour_utc), ex.frac))
    rows = []
    for i, r in enumerate(d[d[y] == 1].itertuples()):
        h = r.hour_utc
        start = h.replace(day=1); cands = [start + pd.Timedelta(hours=k) for k in range(0, 24 * 31)]
        refs = [c for c in cands if c.month == h.month and c.dayofweek == h.dayofweek and c.hour == h.hour]
        for c in refs:
            rows.append((i, int(c == h), int(exd.get((r.fips, c), 0.0) >= 0.10)))
    cc = pd.DataFrame(rows, columns=["g", "case", "out10"])
    cc = cc[cc.groupby("g").out10.transform("nunique") > 1]
    if cc.case.sum() == 0: return dict(note="no discordant strata")
    m = ConditionalLogit(cc.case, cc[["out10"]], groups=cc.g).fit(disp=0)
    b, se = m.params.iloc[0], m.bse.iloc[0]
    return dict(RR=float(np.exp(b)), lo=float(np.exp(b - 1.96 * se)), hi=float(np.exp(b + 1.96 * se)), p=float(m.pvalues.iloc[0]), discordant_strata=int(cc.g.nunique()))

def analyse(years, label):
    a = prep(years)
    a.drop(columns=["utc"]).to_parquet(os.path.join(DER, f"fars_linked_{label}.parquet"), index=False)
    r = {}
    r["A1"] = logit(a, "SIGNAL", extra=" + C(light)")
    dark = a[a.light == "dark"]
    r["A2"] = logit(dark, "PEDDEATH")
    r["M1"] = logit(a, "NOTFUNC", extra=" + C(light)")
    du = a[a.LGT_COND.isin([2, 3]) & (a.RUR_URB == 2)].assign(NOTLIT=lambda x: (x.LGT_COND == 2).astype(int))
    r["M2"] = logit(du, "NOTLIT")
    holm = multipletests([r["A1"]["p"], r["A2"]["p"]], method="holm")[1]
    r["A1"]["p_holm"], r["A2"]["p_holm"] = map(float, holm)
    s = {}
    s["A1_dose"] = logit(a, "SIGNAL", x="C(band)", extra=" + C(light)")
    s["A2_dose"] = logit(dark, "PEDDEATH", x="C(band)")
    s["A1_out5"] = logit(a, "SIGNAL", x="OUT5", extra=" + C(light)")
    s["A2_out5"] = logit(dark, "PEDDEATH", x="OUT5")
    s["A1_no_snowice"] = logit(a[(a.surf != "snowice") & (a.wx != "snow")], "SIGNAL", extra=" + C(light)")
    s["A2_no_snowice"] = logit(dark[(dark.surf != "snowice") & (dark.wx != "snow")], "PEDDEATH")
    try:
        s["A1_casecrossover"] = case_crossover(a, "SIGNAL"); s["A2_casecrossover"] = case_crossover(dark, "PEDDEATH")
    except Exception as e:
        s["casecrossover_error"] = repr(e)
    return r, s, a

if __name__ == "__main__":
    res = {}
    for label, yrs in {"discovery": [2015, 2016, 2017, 2018], "replication": [2019, 2020, 2021, 2022, 2023]}.items():
        r, s, a = analyse(yrs, label)
        res[label] = {"primary": r, "sensitivity": s, "n_crashes": int(len(a))}
        json.dump(res, open(os.path.join(OUT, "results_A.json"), "w"), indent=1, default=str)
        print(label, json.dumps(r, indent=0, default=str), flush=True)
    for k in ["A1", "A2", "M1", "M2"]:
        d, rr = res["discovery"]["primary"][k], res["replication"]["primary"][k]
        rr["p_one_sided_same_dir"] = float(1 - norm.cdf(np.sign(np.log(d["OR"])) * rr["z"]))
    json.dump(res, open(os.path.join(OUT, "results_A.json"), "w"), indent=1, default=str)
