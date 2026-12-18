import numpy as np, time
from stats_core import *
rng = np.random.default_rng(1)
cc = ["au"]*6 + ["id"]*12 + ["ke"]*4 + ["ma"]*4 + ["mx"]*5 + ["au", "id", "mx"]
lab = np.array([1,1,1,0,0,0] + [1]*6+[0]*6 + [1,1,0,0]*2 + [1,1,1,0,0] + [-1,-1,-1])
for effect in [2.0]:
    X, si = [], []
    for s, (c, l) in enumerate(zip(cc, lab)):
        n = 300
        site_off = rng.standard_normal(50) * 0.5
        x = rng.standard_normal((n, 50)) + site_off
        x[:, 0] += effect * (l == 1) + (0.5 * effect if l == -1 else 0)
        X.append(x); si += [s] * n
    X = np.vstack(X); si = np.array(si)
    t = time.time()
    L = LOCO(X, si, np.array(cc), lab, extra_test_sites=np.where(lab == -1)[0])
    out, al, v = L.run(); t1 = time.time() - t
    nulls = [L.run(permute_within_country(lab, np.array(cc), L.lab, rng))[2] for _ in range(50)]
    print("effect", effect, "WC-AUC", round(v, 3), "alphas", al, "build s", round(t1, 1),
          "null mean/95", round(np.mean(nulls), 3), round(np.percentile(nulls, 95), 3), "perm s", round((time.time() - t - t1) / 50, 3))
