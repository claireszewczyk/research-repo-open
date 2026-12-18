"""Survey ds004100 runs: onset/offset markers and channel counts -> results/seizure_label_survey.tsv"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, pandas as pd
rows = []
for u in build.units("seizure"):
    for r in build.seizure_runs(u):
        rows.append(dict(unit=u, run=os.path.basename(r["base"]), task=r["task"], onset=r["onset"], offset=r["offset"]))
df = pd.DataFrame(rows); df.to_csv("results/seizure_label_survey.tsv", sep="\t", index=False)
g = df.groupby("unit").apply(lambda d: pd.Series(dict(ictal_ok=((d.task == "ictal") & d.onset.notna() & d.offset.notna() & ((d.offset - d.onset) >= 8)).sum(), interictal=(d.task == "interictal").sum())))
print(g.to_string()); print("both:", ((g.ictal_ok > 0) & (g.interictal > 0)).sum())
