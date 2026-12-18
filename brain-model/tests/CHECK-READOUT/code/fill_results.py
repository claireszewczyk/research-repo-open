"""Insert the auto tables (results/tables.md) and final text blocks into docs/results.md placeholders."""
import re, json, sys
R = "DATA_DIR/check"
tm = open(f"{R}/results/tables.md").read()
sec = {m.group(1): m.group(2).strip() for m in re.finditer(r"## (.+?)\n\n(.*?)(?=\n## |\Z)", tm, re.S)}
doc = open(f"{R}/docs/results.md").read()
blocks = json.load(open(f"{R}/code/results_blocks.json"))
rep = {"FLIP_TABLE_PLACEHOLDER": sec["Flip family (Holm over the pre-registered cells)"],
       "CHAOS_TABLE_PLACEHOLDER": sec["chaos: every readout"], "ORCA_TABLE_PLACEHOLDER": sec["orca: every readout"],
       "HYP_TABLE_PLACEHOLDER": sec["hypnosis: every readout"], **blocks}
for k, v in rep.items():
    doc = doc.replace(k, v)
open(f"{R}/docs/results.md", "w").write(doc)
print("placeholders left:", re.findall(r"[A-Z_]+_PLACEHOLDER", doc))
