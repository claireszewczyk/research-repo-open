"""Write synthetic feature files (shared story signal + noise) under $F3_ROOT for a dry run."""
import os, numpy as np
from pathlib import Path
R = Path(os.environ["F3_ROOT"]); rng = np.random.default_rng(0)
for story, n, W in (("synA", 14, 25), ("synB", 12, 30)):
    sh = {k: rng.normal(size=(W,) + s) for k, s in (("hand_ts", (379, 20)), ("e", (384,)), ("t", (3840,)))}
    for i in range(n):
        s = f"sub-{i:03d}"; (R/"cache/feat"/story).mkdir(parents=True, exist_ok=True); (R/"cache/x"/story).mkdir(parents=True, exist_ok=True)
        np.savez(R/"cache/x"/story/f"{s}.npz", fd=np.abs(rng.normal(0.15, 0.05, 400)))
        f = lambda key, k, a: (a * sh[key] + rng.normal(size=sh[key].shape) * 3).astype(np.float32)
        np.savez(R/"cache/feat"/story/f"{s}.npz", hand_ts=f("hand_ts", 0, 0.5), fd_ts=rng.normal(size=(W, 20)), gs_ts=rng.normal(size=(W, 20)),
                 ubm_pooled=f("e", 0, 0.8), ubm_time=f("t", 0, 0.6), perm_pooled=f("e", 0, 0.2), perm_time=f("t", 0, 0.2),
                 noaud_pooled=f("e", 0, 0.7), noaud_time=f("t", 0, 0.5), tau=20 + 10 * np.arange(W))
