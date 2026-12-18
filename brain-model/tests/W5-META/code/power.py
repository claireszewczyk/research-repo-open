import numpy as np, sys
sys.path.insert(0, "DATA_DIR/w5m/code"); from meta import dl
se = np.array([0.013, 0.013, 0.013, 0.020, 0.020]); rng = np.random.default_rng(1)
for mu in (0.03, 0.02, 0.015):
    for tau in (0.0, 0.01):
        hits = 0
        for _ in range(20000):
            y = mu + rng.normal(0, tau, 5) + rng.normal(0, se)
            vh = se ** 2 * rng.chisquare(30, 5) / 30  # estimated variances
            hits += dl(y, vh)["ci_hk"][0] > 0
        print(f"mu={mu} tau={tau} power={hits/20000:.2f}")
