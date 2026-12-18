# Counts HH traces per year from metadata (events.csv, picks.csv) only. Run from the folder holding nc_/sc_ events/picks csv.
import pandas as pd, numpy as np, sys
for n in ["nc","sc"]:
    ev = pd.read_csv(f"{n}_events.csv", usecols=["event_id","event_time","magnitude","magnitude_type"])
    pk = pd.read_csv(f"{n}_picks.csv", usecols=["event_id","instrument","unit","distance_km","p_phase_index","snr","component"])
    pk = pk[(pk.instrument=="HH")&(pk.unit=="1e-6m/s")&pk.p_phase_index.notna()]
    pk = pk[(pk.p_phase_index>=500)&(pk.p_phase_index<=12000-300)&(pk.distance_km<=150)]
    def snrz(s):
        try:
            v=[float(x) for x in s.strip("[]").split()]; return v[2] if len(v)==3 else v[-1]
        except: return np.nan
    pk["snr_z"]=pk.snr.map(snrz)
    pk=pk[pk.snr_z>=2]
    m=pk.merge(ev,on="event_id")
    m["year"]=m.event_time.str[:4]
    print("==",n, "magtype counts (HH incl):", m.magnitude_type.value_counts().head(6).to_dict())
    t=m.groupby(["year"]).apply(lambda g: pd.Series({"HH":len(g),
        "HH_mt_main":(g.magnitude_type==m.magnitude_type.mode()[0]).sum(),
        "M3":((g.magnitude>=3)).sum(),
        "M3_mt_main":((g.magnitude>=3)&(g.magnitude_type==m.magnitude_type.mode()[0])).sum(),
        "M3_by_type":g[g.magnitude>=3].magnitude_type.value_counts().to_dict()}))
    print(t.to_string())
