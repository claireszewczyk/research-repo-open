#!/bin/bash
# Binding power gate G1: 4 parallel processes, one per design key. Synthetic only.
cd "$(dirname "$0")/.." ; PY=python
i=0; for k in L12_BEO L8_BEO L12_BEO+LEO+REO L8_BEO+LEO+REO; do
  $PY code/power_sim.py results/label_census.json results/power_gate_part$i.json 200 $k > results/power_gate_part$i.log 2>&1 & i=$((i+1)); done; wait
$PY - <<'P'
import json,glob
out={}
for f in sorted(glob.glob('results/power_gate_part*.json')): out.update(json.load(open(f)))
p=out['L12_BEO|delta=0.02']; out['GATE']=dict(primary=p,blocked=bool(p['powerA']<0.8 and p['powerB']<0.8))
json.dump(out,open('results/power_gate.json','w'),indent=1); print(json.dumps(out['GATE']))
P
