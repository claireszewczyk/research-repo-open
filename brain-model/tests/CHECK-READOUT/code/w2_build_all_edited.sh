#!/bin/bash
# Fresh python process per subject, 3 in parallel. Logs to results/build_<ds>.log
cd DATA_DIR/w2/code
for ds in ds003029; do
  python - "$ds" > DATA_DIR/data/work/subs_$ds.txt <<'PY'
import sys,pandas as pd
d=pd.read_csv("DATA_DIR/w2/results/label_survey.tsv",sep="\t"); d=d[d.ds==sys.argv[1]]
print("\n".join(sorted(d["sub"].unique())))
PY
  cat DATA_DIR/data/work/subs_$ds.txt | grep -v "^sub-pt1$" | xargs -P 3 -I{} sh -c "python build_real.py $ds {} 2>&1 | grep -v -i 'warn\|notch\|INFO'" >> ../results/build_$ds.log
done
echo ALLDONE >> ../results/build_ds004100.log
