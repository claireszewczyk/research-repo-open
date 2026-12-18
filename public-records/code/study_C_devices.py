"""Study C: national outage load x MAUDE reports for power-dependent home devices. Implements PREREG_C."""
import os, json, glob, numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests
from scipy.stats import norm
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "results", "C"); os.makedirs(OUT, exist_ok=True)
m = pd.read_parquet(os.path.join(ROOT, "data/derived/maude_daily_counts.parquet"))
nat = pd.concat([pd.read_parquet(f) for f in glob.glob(os.path.join(ROOT, "data/derived/eaglei_national_day_*.parquet"))])
nat["date"] = pd.to_datetime(nat.date_utc).dt.tz_localize(None).dt.normalize()
nat = nat.set_index("date").mean_out.sort_index()

def exposure(start, end):
    s = nat[start:end]
    thr = s.quantile(0.98)
    sev = (s >= thr).astype(int)
    lag = sev.rolling(4, min_periods=1).max()          # any of t-3..t severe
    logout = np.log(s.rolling(4, min_periods=1).mean())  # C3 dose (mean over t-3..t)
    return pd.DataFrame({"severe": lag, "logout": logout}), float(thr)

def nbfit(f, d, term):
    p = smf.glm(f, d, family=sm.families.Poisson()).fit()
    alpha = max(1e-4, float((((d.n - p.mu) ** 2 - d.n) / p.mu ** 2).mean()))
    r = smf.glm(f, d, family=sm.families.NegativeBinomial(alpha=alpha)).fit(cov_type="HC1")
    b, se = r.params[term], r.bse[term]
    return dict(term=term, ratio=float(np.exp(b)), lo=float(np.exp(b - 1.96 * se)), hi=float(np.exp(b + 1.96 * se)),
                z=float(b / se), p=float(r.pvalues[term]), alpha=alpha, n_rows=int(len(d)))

def panel(start, end, exclude=(), drop_recall=False):
    ex, thr = exposure(start, end)
    days = pd.date_range(start, end, freq="D")
    out = []
    for g in ["power", "control"]:
        s = m[(m.group == g) & ~m.series.isin(exclude)].groupby("date").n.sum().reindex(days, fill_value=0)
        out.append(pd.DataFrame({"n": s.values, "grp": g, "date": days}))
    d = pd.concat(out).merge(ex, left_on="date", right_index=True)
    d["ym"] = d.date.dt.strftime("%Y-%m"); d["dow"] = d.date.dt.dayofweek; d["pw"] = (d.grp == "power").astype(int)
    if drop_recall: d = d[~d.date.between("2021-06-01", "2022-12-31")]
    return d, thr

def run(start, end, **kw):
    d, thr = panel(start, end, **kw)
    r = {}
    r["C1"] = nbfit("n ~ pw:severe + C(grp):C(ym) + C(grp):C(dow)", d, "pw:severe")
    r["C3"] = nbfit("n ~ pw:logout + C(grp):C(ym) + C(grp):C(dow)", d, "pw:logout")
    days = pd.date_range(start, end, freq="D")
    om = m[m.group == "outage_mention"].groupby("date").n.sum().reindex(days, fill_value=0)
    ex, _ = exposure(start, end)
    dm = pd.DataFrame({"n": om.values, "date": days}).merge(ex, left_on="date", right_index=True)
    dm["ym"] = dm.date.dt.strftime("%Y-%m"); dm["dow"] = dm.date.dt.dayofweek
    r["C2"] = nbfit("n ~ severe + C(ym) + C(dow)", dm, "severe")
    holm = multipletests([r[k]["p"] for k in ["C1", "C2", "C3"]], method="holm")[1]
    for k, h in zip(["C1", "C2", "C3"], holm): r[k]["p_holm"] = float(h)
    r["severe_threshold_customers_out"] = thr
    return r

res = {}
for label, kw in {"primary": {}, "sens_noBZD": {"exclude": ("BZD",)}, "sens_drop_recall_window": {"drop_recall": True}}.items():
    res[label] = {"discovery": run("2015-01-01", "2019-12-31", **kw), "replication": run("2020-01-01", "2024-12-31", **kw)}
    for k in ["C1", "C2", "C3"]:
        dd, rr = res[label]["discovery"][k], res[label]["replication"][k]
        rr["p_one_sided_same_dir"] = float(1 - norm.cdf(np.sign(np.log(dd["ratio"])) * rr["z"]))
json.dump(res, open(os.path.join(OUT, "results_C.json"), "w"), indent=1)
for lab in res:
    for per in res[lab]:
        for k in ["C1", "C2", "C3"]:
            v = res[lab][per][k]
            print(lab, per, k, {kk: round(vv, 4) if isinstance(vv, float) else vv for kk, vv in v.items()})
