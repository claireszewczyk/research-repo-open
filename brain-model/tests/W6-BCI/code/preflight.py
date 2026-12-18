"""Pre-flight (before hashing): load one subject per dataset, check montage channels + label counts. No fitting."""
import sys, tempfile, shutil, collections
import build as B
for ds, sub in [("ds004362", "sub-001"), ("ds007221", "sub-01"), ("ds006593", "sub-S001")]:
    tmp = tempfile.mkdtemp(dir="DATA_DIR/w6/data")
    try:
        runs = {"ds004362": B.load_ds004362, "ds007221": B.load_ds007221, "ds006593": B.load_ds006593}[ds](sub, tmp)
        mont = B.ERP_MONT if ds == "ds006593" else B.MI_MONT
        for raw, ev, ri in runs:
            B.pick_rename(raw, mont)
            c = collections.Counter(y for _, y in ev)
            print(ds, sub, "run", ri, "fs", raw.info["sfreq"], "dur", round(raw.n_times / raw.info["sfreq"]), "labels", dict(c),
                  "first/last onset", round(ev[0][0], 1), round(ev[-1][0], 1), flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
