"""Pre-registration power estimate (simulation, no data). Half-B confirmation: 10 test subjects,
~340 windows each (12 classes). Per-subject balanced-accuracy diff = true delta + between-subject
SD 0.02 + sampling noise of two correlated (rho=0.5) accuracies at p~0.15. One-sided exact sign-flip
test of mean(diff - margin) > 0."""
import numpy as np, itertools
rng = np.random.default_rng(0); n = 10; margin = 0.02
flips = np.array(list(itertools.product([-1, 1], repeat=n)))
se = np.sqrt(0.15 * 0.85 / 340); sd_d = np.sqrt(2 * se**2 * 0.5 + 0.02**2)
print(f"SD of per-subject diff ~{sd_d:.3f}")
for delta in [0.02, 0.04, 0.06, 0.08, 0.10]:
    for alpha in [0.05, 0.05 / 9]:
        hits = 0
        for _ in range(2000):
            d = delta + rng.normal(0, sd_d, n) - margin
            obs = d.mean(); null = (flips * np.abs(d)).mean(1)
            hits += ((null >= obs).mean() <= alpha)
        print(f"delta={delta:.2f} alpha={alpha:.4f} power={hits/2000:.2f}")
