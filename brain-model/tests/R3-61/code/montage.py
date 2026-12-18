"""Pick the main montage from neuron NAMES only (no trace values read)."""
import pandas as pd, sys
P = "DATA_DIR/data/worm/worm_data_short.parquet"
CAND = ["AVAL", "AVAR", "VB2", "RMED", "URYDL", "URYDR", "AIBL", "AIBR", "RIML", "RID"]
PREF = {"AVAL": "C3", "AVAR": "C4", "AIBL": "F3", "AIBR": "F4", "URYDL": "O1", "URYDR": "O2",
        "RMED": "Fz", "VB2": "Cz", "RID": "Pz", "RIML": "T7"}
L = ["C3", "C4", "F3", "F4", "O1", "O2"]
NICH = ["n2_let", "n2_prelet", "npr1_let", "npr1_prelet"]; SKO = ["WT_starved", "WT_fasted"]
df = pd.read_parquet(P, columns=["source_dataset", "raw_data_file", "worm", "neuron", "is_labeled_neuron"])
df["raw_data_file"] = df.raw_data_file.str.split("/").str[-1].str.replace(".mat", "", regex=False)
df = df[((df.source_dataset == "Nichols2017") & df.raw_data_file.isin(NICH)) |
        ((df.source_dataset == "Skora2018") & df.raw_data_file.isin(SKO))]
df["wid"] = df.source_dataset + "|" + df.raw_data_file + "|" + df.worm.astype(str)
print("worms:", df.groupby(["source_dataset", "raw_data_file"]).wid.nunique().to_dict())
lab = df[df.is_labeled_neuron.astype(bool)]
cov = {c: lab[lab.neuron == c].wid.nunique() for c in CAND}
order = sorted(CAND, key=lambda c: (-cov[c], CAND.index(c)))
mont = order[:len(L)]
used, mp = set(), {}
for n in mont:
    if PREF[n] in L and PREF[n] not in used:
        mp[n] = PREF[n]; used.add(PREF[n])
for n in mont:
    if n not in mp:
        e = next(e for e in L if e not in used); mp[n] = e; used.add(e)
rows = [dict(neuron=c, coverage=cov[c], rank=order.index(c) + 1, in_montage=c in mont, electrode=mp.get(c, ""))
        for c in CAND]
for extra in ["RIS", "ALA"]:
    rows.append(dict(neuron=extra, coverage=lab[lab.neuron == extra].wid.nunique(), rank="", in_montage=False,
                     electrode="all (positive control)" if extra == "RIS" else "banned"))
out = pd.DataFrame(rows); out.to_csv("DATA_DIR/r3-61/results/montage.csv", index=False)
print(out.to_string(index=False)); print("total worms", df.wid.nunique())
