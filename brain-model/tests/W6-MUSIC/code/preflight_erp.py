"""Label-free pre-flight: grand-average 1-8 Hz response at song onset (file second 10.0), fronto-central channels."""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from w6lib import CACHE, NAMES32
ch = [NAMES32.index(c) for c in ("Fz", "FC1", "FC2", "Cz")]
E = np.stack([np.load(f"{CACHE}/prep_sub-{i:03d}.npz")["erp"][:, ch].mean((0, 1)) for i in range(1, 21)])  # (20, 260)
t = np.arange(E.shape[1]) / 200.0 - 0.5
E = E - E[:, t < 0].mean(1, keepdims=True)
g = E.mean(0); se = E.std(0) / np.sqrt(20)
lines = ["t(s)  mean_uV  se_uV"] + [f"{tt:+.3f} {gg:+.2f} {ss:.2f}" for tt, gg, ss in zip(t[::5], g[::5], se[::5])]
w = (t > 0.05) & (t < 0.25); i = np.argmin(g[w]); j = np.argmax(g[(t > 0.15) & (t < 0.4)])
summary = f"N1-like minimum {g[w][i]:+.2f} uV at {t[w][i]*1000:.0f} ms (t = {g[w][i]/se[w][i]:.1f} SE); P2-like max {g[(t>0.15)&(t<0.4)][j]:+.2f} uV at {t[(t>0.15)&(t<0.4)][j]*1000:.0f} ms; pre-onset SD {g[t<0].std():.2f} uV"
open("DATA_DIR/ubm-research/w6_music/results/preflight_onset_erp.txt", "w").write(summary + "\n\n" + "\n".join(lines)); print(summary)
# robust version: per-subject z (by pre-onset SD), median across subjects, sign consistency
Z = E / (E[:, t < 0].std(1, keepdims=True) + 1e-9)
med = np.median(Z, 0)
win = {"50-150ms": (t > 0.05) & (t < 0.15), "150-250ms": (t > 0.15) & (t < 0.25), "250-400ms": (t > 0.25) & (t < 0.4), "pre -300-0": (t > -0.3) & (t < 0)}
rob = "; ".join(f"{k}: median z {np.median(Z[:, m].mean(1)):+.2f}, n_pos {int((Z[:, m].mean(1) > 0).sum())}/20, mean|z| {np.abs(Z[:, m]).mean():.2f}" for k, m in win.items())
open("DATA_DIR/ubm-research/w6_music/results/preflight_onset_erp.txt", "a").write("\n\nROBUST: " + rob + "\n"); print(rob)
