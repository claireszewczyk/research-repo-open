"""Stage 1 (resumable): per person, download raw BOLD + fMRIPrep-minimal transforms, project to
91k grayordinates (proj.py), clean per run (linear detrend + z-score per grayordinate over the
WHOLE run, label-free, as UBM's extractor), save float16 + nuisance time courses, delete raw.

usage: python -I code/extract.py <story> [max_people]
"""
import json, re, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np, pandas as pd, scipy.signal
sys.path.insert(0, str(Path(__file__).resolve().parent))
from proj import cortex_points_T1w, subcortex_points_T1w, project, framewise_displacement
from static import static

ROOT = Path(__file__).resolve().parents[1]
RAW, X = ROOT / "cache" / "raw", ROOT / "cache" / "x"
O = "https://s3.amazonaws.com/openneuro.org/ds002345/"
D = "https://openneuro-derivatives.s3.amazonaws.com/fmriprep/ds002345-fmriprep/"


def sizes():
    s = {}
    for f, base in (("raw_keys.tsv", "ds002345/"), ("deriv_keys.tsv", "fmriprep/ds002345-fmriprep/")):
        for line in open(ROOT / "cache" / f):
            k, n = line.rstrip("\n").split("\t")
            s[k.replace(base, "", 1)] = int(n)
    return s


def fetch(url, rel, size, folder):
    dest = folder / Path(rel).name
    if not (dest.exists() and dest.stat().st_size == size):
        for attempt in range(5):
            r = subprocess.run(["curl", "-sSf", "-o", str(dest), url + rel])
            if r.returncode == 0 and dest.stat().st_size == size:
                break
            time.sleep(2 ** attempt)
        else:
            raise IOError(f"download failed or size mismatch: {rel}")
    return dest


def people(story):
    """People with raw BOLD (no run label) AND fMRIPrep transforms for this story, sorted."""
    ks = sizes()
    out = []
    for k in ks:
        m = re.fullmatch(rf"(sub-\d+)/func/\1_task-{story}_from-orig_to-boldref_mode-image_desc-hmc_xfm.txt", k)
        if m and f"{m.group(1)}/func/{m.group(1)}_task-{story}_bold.nii.gz" in ks:
            out.append(m.group(1))
    return sorted(out), ks


def clean(x):
    x = scipy.signal.detrend(x, axis=1, type="linear")
    sd = x.std(1, keepdims=True)
    return np.where(sd > 0, (x - x.mean(1, keepdims=True)) / np.where(sd > 0, sd, 1), 0).astype(np.float32)


def person(story, s, ks, st):
    out = X / story / f"{s}.npz"
    if out.exists():
        return "cached"
    folder = RAW / story / s
    folder.mkdir(parents=True, exist_ok=True)
    f = lambda base, rel: fetch(base, rel, ks[rel], folder)
    bold = f(O, f"{s}/func/{s}_task-{story}_bold.nii.gz")
    js = json.loads(f(O, f"{s}/func/{s}_task-{story}_bold.json").read_text())
    ev = pd.read_csv(f(O, f"{s}/func/{s}_task-{story}_events.tsv"), sep="\t")
    hmc = f(D, f"{s}/func/{s}_task-{story}_from-orig_to-boldref_mode-image_desc-hmc_xfm.txt")
    coreg = f(D, f"{s}/func/{s}_task-{story}_from-boldref_to-T1w_mode-image_desc-coreg_xfm.txt")
    h5 = f(D, f"{s}/anat/{s}_from-T1w_to-MNI152NLin6Asym_mode-image_xfm.h5")
    cx = []
    for h in "LR":
        mid = f(D, f"{s}/anat/{s}_hemi-{h}_midthickness.surf.gii")
        sph = f(D, f"{s}/anat/{s}_hemi-{h}_space-fsLR_desc-reg_sphere.surf.gii")
        cx.append(cortex_points_T1w(mid, sph, ROOT / "assets" / f"tpl-fsLR_hemi-{h}_den-32k_sphere.surf.gii", st["v" + h]))
    sc = subcortex_points_T1w(h5, st["sub_mm"])
    x, gs, mats = project(bold, hmc, coreg, np.concatenate(cx + [sc]))
    fd = framewise_displacement(mats)
    story_rows = ev[ev.trial_type == "story"] if "story" in set(ev.trial_type) else ev
    onset, dur = float(story_rows.onset.iloc[0]), float(story_rows.duration.iloc[0])
    TR = float(js["RepetitionTime"])
    raw_mean = x.mean(1)
    xc = clean(x)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out, x=xc.astype(np.float16), fd=fd.astype(np.float32), gs=gs.astype(np.float32),
             raw_mean=raw_mean.astype(np.float32), onset=onset, dur=dur, TR=TR, T=x.shape[1])
    shutil.rmtree(folder, ignore_errors=True)
    return f"T={x.shape[1]} TR={TR} onset={onset} dur={dur} meanFD={fd.mean():.3f}"


def main(story, nmax):
    subs, ks = people(story)
    st = static()
    log = ROOT / "results" / f"extract_log_{story}.tsv"
    for s in subs[:nmax]:
        t0 = time.time()
        try:
            msg = person(story, s, ks, st)
        except Exception as e:
            msg = f"FAILED: {type(e).__name__}: {e}"
            shutil.rmtree(RAW / story / s, ignore_errors=True)
        if msg != "cached":
            with open(log, "a") as fh:
                fh.write(f"{s}\t{msg}\t{time.time() - t0:.0f}s\n")
        print(story, s, msg, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 6)
