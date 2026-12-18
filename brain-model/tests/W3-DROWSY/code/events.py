"""Event parsing + window selection for W3 drowsy driving (label-only; no EEG)."""
import csv, numpy as np

DEP = {"4220", "4230"}
PRE = 30.0      # pre-departure window length (s)
ISO = 30.0      # no other departure in the PRE window
CTRL_AFTER = 10.0  # control window must be followed by >=10 s without departure
MAX_DEP = 40    # cap departures per recording
MATCH_TOL = 300.0  # control must be within +-5 min time-on-task of its departure

def read_events(path):
    rows = list(csv.DictReader(open(path, newline=""), delimiter="\t"))
    on = np.array([float(r["onset"]) for r in rows]); val = [r["value"].strip() for r in rows]
    return on, val

def drive_span(on, val):
    """Start = first 1211 (start driving) or 3111, end = last event."""
    s = [o for o, v in zip(on, val) if v in ("1211", "3111")]
    return (min(s) if s else on.min()), on.max()

def select(path, seed=37):
    on, val = read_events(path)
    t0, t1 = drive_span(on, val)
    dep = np.sort(np.unique(on[[v in DEP for v in val]]))
    bad = [(o, o + 1.0) for o, v in zip(on, val) if v in ("4200", "5231")]
    def clean(a, b):
        return not any((x < b) and (y > a) for x, y in bad)
    # eligible departures: whole pre-window inside drive (after first 60 s), no earlier departure in window
    elig = [t for t in dep if t - PRE >= t0 + 60 and not np.any((dep < t) & (dep >= t - ISO)) and clean(t - PRE, t)]
    rng = np.random.default_rng(seed)
    if len(elig) > MAX_DEP:
        elig = sorted(rng.choice(elig, MAX_DEP, replace=False))
    # candidate control ends on a 1-s grid
    grid = np.arange(t0 + 60 + PRE, t1 - CTRL_AFTER, 1.0)
    ok = np.array([not np.any((dep >= g - PRE) & (dep <= g + CTRL_AFTER)) and clean(g - PRE, g) for g in grid], bool)
    cand = grid[ok]
    used = []
    pairs = []
    for t in elig:
        c = cand[np.abs(cand - t) <= MATCH_TOL]
        # no overlap with any departure window or already-used control
        c = [x for x in c if all(abs(x - u) >= PRE for u in used) and all(abs(x - d) >= PRE for d in elig)]
        if not c:
            continue
        c = np.array(c); best = c[np.argmin(np.abs(c - t))]
        used.append(best); pairs.append((t, best))
    return dict(t0=t0, t1=t1, n_dep=len(dep), n_elig=len(elig), pairs=pairs)
