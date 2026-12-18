"""Build windows, HAND and embeddings for one ds001787 session (second dataset).
usage: build1787.py sub-001 01 OUTDIR [--noembed]"""
import io, os, re, subprocess, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib48 as L
from scipy import stats

B = "https://s3.amazonaws.com/openneuro.org/ds001787"
LOGDIR = "DATA_DIR/data/beh1787/MW_Current_TextFileBIDS"
RAWDIR = "DATA_DIR/data/raw1787"


def log_for(sub, ses):
    n = int(sub.split("-")[1])
    cands = {"01": [f"sub{n:02d}_info.txt", f"sub{n:02d}__info.txt"], "02": [f"sub{n:02d}_2_info.txt"],
             "03": [f"sub{n:02d}_3_info.txt"]}[ses]
    for c in cands:
        if os.path.exists(f"{LOGDIR}/{c}"):
            return f"{LOGDIR}/{c}"
    return None


def parse_log(path):
    qs = []  # dict(t, depth, last_press)
    for line in open(path, errors="ignore"):
        m = re.match(r"MW question asked at time\s+([\d.]+)", line)
        if m:
            qs.append(dict(t=float(m.group(1)), depth=np.nan, last=float(m.group(1))))
            continue
        m = re.match(r"Key (\S+) \(code \d+\) pressed at time\s+([\d.]+) seconds, status (\d)", line)
        if m and qs:
            key, t, st = m.group(1), float(m.group(2)), int(m.group(3))
            if t - qs[-1]["t"] > 60:
                continue
            qs[-1]["last"] = t
            if st == 1 and key in ("0", "1", "2", "3"):
                qs[-1]["depth"] = float(key)
    return qs


def pick_ecg(raw, sf):
    mid = raw.n_times // 2
    a, b = max(0, mid - int(150 * sf)), min(raw.n_times, mid + int(150 * sf))
    exg = [f"EXG{i}" for i in range(1, 9)]
    X = raw.get_data(picks=exg, start=a, stop=b)
    k = [stats.kurtosis(L._bp(x, sf, 5, 30)) if np.std(x) > 0 else -1 for x in X]
    j = int(np.argmax(k))
    info = dict(ecg_ch=exg[j], kurt=float(k[j]))
    try:
        rp = L.r_peaks(X[j], sf) / sf
        rr = np.diff(rp)
        info.update(hr=float(60 / np.median(rr)), rr_cv=float(rr.std() / rr.mean()))
    except Exception:
        info.update(hr=np.nan, rr_cv=np.nan)
    info["ok"] = bool(info["kurt"] > 8 and 40 <= info["hr"] <= 120 and info["rr_cv"] < 0.25)
    return info


def main():
    sub, ses, out = sys.argv[1], sys.argv[2], sys.argv[3]
    noembed = "--noembed" in sys.argv
    path = f"{out}/{sub}_ses-{ses}.npz"
    if os.path.exists(path):
        return
    import mne
    logp = log_for(sub, ses)
    stem = f"{B}/{sub}/ses-{ses}/eeg/{sub}_ses-{ses}_task-meditation"
    ev = pd.read_csv(io.BytesIO(subprocess.run(["curl", "-sf", stem + "_events.tsv"], capture_output=True, check=True).stdout), sep="\t")
    q128 = ev.onset[ev.value == 128].values
    note = {}
    if logp is None:
        note["skip"] = "no_log"
    else:
        qs = parse_log(logp)
        lt = np.array([q["t"] for q in qs])
        n = min(len(lt), len(q128))
        # D5: offset = pairwise difference maximising the number of log questions within +-3 s of an event-128
        cands = (q128[None, :] - lt[:, None]).ravel() if n else np.array([np.nan])
        cnt = [np.sum(np.min(np.abs(q128[None, :] - (lt[:, None] + c)), 1) <= 3) for c in cands] if n else [0]
        off = float(cands[int(np.argmax(cnt))]) if n else np.nan
        if n:  # refine with the median residual of matched pairs
            res = [q128[np.argmin(np.abs(q128 - (t + off)))] - t for t in lt]
            res = np.array(res); off = float(np.median(res[np.abs(res - off) <= 3]))
        aligned = np.array([np.min(np.abs(q128 - (t + off))) <= 3 for t in lt]) if n else np.array([False])
        note.update(log=os.path.basename(logp), nq_log=len(lt), nq_eeg=len(q128), offset=float(off), frac_aligned=float(aligned.mean()))
        if aligned.mean() < 0.7:
            note["skip"] = "misaligned"
    if "skip" not in note:
        os.makedirs(RAWDIR, exist_ok=True)
        f = f"{RAWDIR}/{sub}_{ses}.bdf"
        subprocess.run(["curl", "-sf", "--retry", "4", "-o", f, stem + "_eeg.bdf"], check=True)
        raw = mne.io.read_raw_bdf(f, preload=True, verbose=False)
        sf = raw.info["sfreq"]
        mont = mne.channels.make_standard_montage("biosemi64").ch_names
        raw.rename_channels({o: n for o, n in zip(raw.ch_names[:64], mont)})
        info = pick_ecg(raw, sf)
        note.update(info)
        if not info["ok"]:
            note["skip"] = "ecg_gate"
    results, meta, skips = [], [], []
    if "skip" not in note:
        eegd = raw.get_data(picks=mont)
        eegd = eegd - eegd.mean(0, keepdims=True)
        ecg = raw.get_data(picks=[note["ecg_ch"]])[0]
        resp = raw.get_data(picks=["Resp"])[0]
        gsr = raw.get_data(picks=["GSR1"])[0]
        N = raw.n_times
        for k, q in enumerate(qs):
            if np.isnan(q["depth"]):
                continue
            tq = q["t"] + off
            prev_last = (qs[k - 1]["last"] + off + 5) if k > 0 else 0
            start, end = max(tq - 62, prev_last, 0), tq - 2
            if end - start < 20:
                continue
            a, b = max(0, int((start - L.PAD) * sf)), min(N, int((end + L.PAD) * sf))
            seg_a, seg_b = int(round(start * sf)) - a, int(round(end * sf)) - a
            rng = np.random.default_rng(L.seed_of(sub, ses, k))
            try:
                r = L.process_segment(eegd[:, a:b], sf, mont, seg_a, seg_b, ecg[a:b], None, resp[a:b], gsr[a:b],
                                      start, rng, do_embed=not noembed)
            except Exception as e:
                skips.append((k, f"err:{e}")); continue
            if "skip" in r:
                skips.append((k, r["skip"])); continue
            results.append(r)
            meta.append(dict(sub=sub, ses=ses, k=k, block="med", btype="med", variant="probe", depth=q["depth"],
                             conf=np.nan, t0=tq, start=start, end=end))
        os.remove(f)
    L.pack_session(results, meta, path)
    with open(f"{out}/{sub}_ses-{ses}.log", "w") as fh:
        fh.write(f"{note} kept={len(results)} skips={skips}\n")
    print(sub, ses, note.get("skip", "ok"), "kept", len(results), flush=True)


if __name__ == "__main__":
    main()
