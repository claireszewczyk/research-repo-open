"""Second-phrase check for datasets whose first phrase gave footprint <= 30 (guards against false 'neglect').
Uses OpenAlex, Europe PMC and GitHub; the larger count per source is kept in the inventory."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import neglect_counts as N  # noqa (re-uses functions; module body re-runs cached loop quickly)
ALT = {
 "D003": "Service Difficulty Report", "D004": "laser illumination aircraft", "D007": "air travel disability complaints",
 "D009": "TSA throughput", "D012": "railroad trespass", "D013": "hazardous materials incident report", "D020": "MISLE",
 "D021": "AIS vessel traffic", "D023": "BAAC", "D025": "MSHA accident", "D028": "WHISARD", "D029": "H-2A",
 "D030": "ETA 539", "D033": "CPSC recall", "D037": "FDA enforcement report", "D040": "Fire and Disaster Management Agency",
 "D041": "NNDSS", "D045": "BEACON EPA beach", "D055": "seismic noise COVID lockdown", "D056": "high tide flooding",
 "D057": "NWIS groundwater", "D062": "UV index forecast", "D065": "EIA-861", "D067": "HABSOS", "D068": "fisheries landings",
 "D070": "honey bee colonies", "D071": "McCormick Place", "D073": "Bird Banding Laboratory", "D077": "Individuals and Households Program",
 "D079": "SBA disaster loans", "D080": "Consumer Complaint Database", "D081": "Do Not Call Registry complaints", "D082": "SNAP retailer",
 "D086": "PBGC unclaimed", "D087": "Seattle Public Library", "D092": "Life-Saving Service", "D099": "dog bite NYC",
 "D101": "Chicago building code violations", "D103": "London Fire Brigade", "D108": "national park deaths",
 "D109": "Coast Guard search and rescue", "D112": "BLS average price",
}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "inventory", "neglect_altphrase.json")
res = json.load(open(OUT)) if os.path.exists(OUT) else {}
for k, p in ALT.items():
    if k in res: continue
    res[k] = dict(phrase=p, openalex=N.openalex(p), europepmc=N.europepmc(p), github=N.github(p))
    print(k, res[k], flush=True); json.dump(res, open(OUT, "w"), indent=1)
