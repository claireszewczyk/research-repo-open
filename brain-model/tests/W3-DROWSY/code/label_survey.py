import sys, glob, json, os
sys.path.insert(0, os.path.dirname(__file__))
from events import select
out = {}
for f in sorted(glob.glob(sys.argv[1])):
    s = select(f); out[os.path.basename(f)] = dict(n_dep=s["n_dep"], n_elig=s["n_elig"], n_pairs=len(s["pairs"]), dur_min=round((s["t1"]-s["t0"])/60,1))
    print(os.path.basename(f)[:44], out[os.path.basename(f)])
json.dump(out, open(sys.argv[2], "w"), indent=1)
