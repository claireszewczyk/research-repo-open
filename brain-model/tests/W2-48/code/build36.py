"""Build windows, HAND and embeddings for one ds008836 session (one fresh process per session).
usage: build36.py sub-001 1 OUTDIR [--noembed] [--synthetic]"""
import io, os, subprocess, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib48 as L

B = "https://s3.amazonaws.com/openneuro.org/ds008836"
MED = ["silent_emerge", "silent_probe", "sapo_emerge", "sapo_probe"]


def curl(url, rng=None):
    cmd = ["curl", "-sf", "--retry", "4", "--retry-delay", "3", url]
    if rng:
        cmd[1:1] = ["-r", f"{rng[0]}-{rng[1]}"]
    return subprocess.run(cmd, capture_output=True, check=True).stdout


def segments(ev):
    """Pre-registered §2.1 rating segments."""
    ev = ev.sort_values("onset").reset_index(drop=True)
    bb = {b: ev.onset[ev.trial_type == f"{b}_begin"].min() for b in MED}
    anchors = ev[ev.trial_type.isin(["report_window_begin", "prompt_window_begin"])]
    confs = ev.onset[ev.trial_type == "confidence_rating"].values
    bounds = ev.onset[ev.trial_type == "boundary"].values
    rows = []
    for _, r in ev[(ev.trial_type == "depth_rating") & ev.block.isin(MED)].iterrows():
        d = r.depth
        if pd.isna(d) or d == 0:
            continue
        d = min(float(d), 5.0)
        a = anchors[(anchors.onset <= r.onset) & (anchors.onset >= r.onset - 15)]
        if not len(a):
            continue
        t0 = a.onset.iloc[-1]
        variant = "emerge" if a.trial_type.iloc[-1] == "report_window_begin" else "probe"
        pc = confs[confs < t0]
        start = max(t0 - 60, (pc[-1] + 3) if len(pc) else -np.inf, bb[r.block])
        end = t0 - 5
        if end - start < 20:
            continue
        if np.any((bounds >= start - L.PAD) & (bounds <= end + L.PAD)):
            continue
        conf = ev.confidence[(ev.trial_type == "confidence_rating") & (ev.onset > r.onset) & (ev.onset < r.onset + 15)]
        rows.append(dict(block=r.block, btype="sapo" if r.block.startswith("sapo") else "silent", variant=variant,
                         depth=d, conf=float(conf.iloc[0]) if len(conf) else np.nan, t0=t0, start=start, end=end,
                         t_in_block=(start + end) / 2 - bb[r.block]))
    return rows


def main():
    sub, ses, out = sys.argv[1], sys.argv[2], sys.argv[3]
    noembed = "--noembed" in sys.argv
    synth = "--synthetic" in sys.argv
    path = f"{out}/{sub}_ses-{ses}.npz"
    if os.path.exists(path):
        return
    stem = f"{B}/{sub}/ses-{ses}/eeg/{sub}_ses-{ses}_task-meditation"
    ch = pd.read_csv(io.BytesIO(curl(stem + "_channels.tsv")), sep="\t")
    ev = pd.read_csv(io.BytesIO(curl(stem + "_events.tsv")), sep="\t")
    names = list(ch.name)
    nch = len(names)
    sf = 500.0
    eeg_names = list(ch.name[ch.type == "EEG"])
    ix = {n: i for i, n in enumerate(names)}
    segs = segments(ev)
    results, meta, skips = [], [], []
    for k, s in enumerate(segs):
        a = max(0, int((s["start"] - L.PAD) * sf))
        b = int((s["end"] + L.PAD) * sf)
        if synth:
            rng0 = np.random.default_rng(k)
            n = b - a
            X = rng0.standard_normal((n, nch)).astype(np.float32) * 20
            t = np.arange(n) / sf
            X[:, ix["ECG"]] = 500 * (np.sin(2 * np.pi * 1.1 * t) > 0.995)
        else:
            raw = curl(stem + "_eeg.fdt", (a * nch * 4, b * nch * 4 - 1))
            X = np.frombuffer(raw, dtype="<f4").reshape(-1, nch)
        if not np.all(np.isfinite(X[:, [ix[c] for c in eeg_names + ["ECG"]]])):
            skips.append((k, "nan")); continue
        span = X.T.astype(np.float64)
        eeg = span[[ix[c] for c in eeg_names]] * 1e-6
        eeg = eeg - eeg.mean(0, keepdims=True)  # common average of the 64 scalp channels
        ecg = span[ix["ECG"]]
        emgs = np.stack([L._bp(span[ix[f"EMG{i}"]], sf, 20, 200) for i in range(1, 5)])
        emg = np.sqrt((emgs ** 2).mean(0))
        resp = span[ix["RESP"]] if "RESP" in ix else None
        gsr = span[ix["GSR"]] if "GSR" in ix else None
        seg_a = int(round((s["start"] - L.PAD) * sf)) - a + int(L.PAD * sf) if a > 0 else int(round(s["start"] * sf))
        seg_a = int(round(s["start"] * sf)) - a
        seg_b = int(round(s["end"] * sf)) - a
        rng = np.random.default_rng(L.seed_of(sub, ses, k))
        try:
            r = L.process_segment(eeg, sf, eeg_names, seg_a, seg_b, ecg, emg, resp, gsr, s["t_in_block"], rng,
                                  do_embed=not noembed)
        except Exception as e:
            skips.append((k, f"err:{e}")); continue
        if "skip" in r:
            skips.append((k, r["skip"])); continue
        results.append(r)
        meta.append(dict(sub=sub, ses=ses, k=k, **{q: s[q] for q in ("block", "btype", "variant", "depth", "conf", "t0", "start", "end")}))
    L.pack_session(results, meta, path)
    with open(f"{out}/{sub}_ses-{ses}.log", "w") as f:
        f.write(f"segments={len(segs)} kept={len(results)} skips={skips}\n")
    print(sub, ses, "segments", len(segs), "kept", len(results), "skips", len(skips), flush=True)


if __name__ == "__main__":
    main()
