"""Download the four pre-registered datasets from OpenNeuro's S3, with size checks.
usage: python fetch.py <datadir> <dataset> ; writes <datadir>/<dataset>/... and a manifest json."""
import os, sys, json, re, urllib.request, urllib.parse, csv, io

S3 = "https://s3.amazonaws.com/openneuro.org"
datadir, ds = sys.argv[1], sys.argv[2]
root = os.path.join(datadir, ds)
os.makedirs(root, exist_ok=True)


def get(url, rng=None):
    req = urllib.request.Request(url)
    if rng:
        req.add_header("Range", f"bytes={rng[0]}-{rng[1]}")
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def listing(prefix):
    keys, tok = [], None
    while True:
        q = {"list-type": "2", "prefix": prefix, "max-keys": "1000"}
        if tok:
            q["continuation-token"] = tok
        x = get(S3 + "?" + urllib.parse.urlencode(q)).decode()
        keys += list(zip(re.findall(r"<Key>([^<]+)</Key>", x), map(int, re.findall(r"<Size>(\d+)</Size>", x))))
        m = re.search(r"<NextContinuationToken>([^<]+)", x)
        if not m:
            return keys
        tok = m.group(1)


def fetch(key, size, dest=None):
    dest = dest or os.path.join(datadir, key)
    if os.path.exists(dest) and os.path.getsize(dest) == size:
        return "cached"
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    data = get(f"{S3}/{urllib.parse.quote(key)}")
    if len(data) != size:
        raise IOError(f"size mismatch {key}: {len(data)} vs {size}")
    tmp = dest + ".part"
    open(tmp, "wb").write(data); os.replace(tmp, dest)
    return "ok"


def tsv(key):
    return list(csv.DictReader(io.StringIO(get(f"{S3}/{key}").decode()), delimiter="\t"))


man = {"dataset": ds, "files": []}
if ds == "ds005106":
    subs = [r["participant_id"] for r in tsv("ds005106/participants.tsv") if r["exclude"].strip() == "0"]
    fetch("ds005106/participants.tsv", len(get(f"{S3}/ds005106/participants.tsv")))
    keys = dict(listing("ds005106/sub-"))
    for s in subs:
        for suf in ("_task-fix_eeg.set", "_task-fix_eeg.fdt", "_task-fix_events.tsv"):
            k = f"ds005106/{s}/eeg/{s}{suf}"
            if k in keys:
                man["files"].append([k, keys[k], fetch(k, keys[k])])
            else:
                man["files"].append([k, None, "missing"])
        print(s, flush=True)
elif ds == "ds004577":
    keys = dict(listing("ds004577/sub-"))
    subs = sorted({k.split("/")[1] for k in keys})
    for s in subs:
        ses = sorted({k.split("/")[2] for k in keys if k.split("/")[1] == s and k.split("/")[2].startswith("ses-")})
        if not ses:
            continue
        for k in [k for k in keys if k.startswith(f"ds004577/{s}/{ses[0]}/eeg/") and k.endswith(("_eeg.edf", "_events.tsv", "_channels.tsv"))]:
            man["files"].append([k, keys[k], fetch(k, keys[k])])
    print(len(subs), "subjects")
elif ds == "ds004148":
    keys = dict(listing("ds004148/sub-"))
    for i in range(1, 41):
        s = f"sub-{i:02d}"
        for task in ("eyesopen", "eyesclosed"):
            for ext in ("eeg.vhdr", "eeg.vmrk", "eeg.eeg"):
                k = f"ds004148/{s}/ses-session1/eeg/{s}_ses-session1_task-{task}_{ext}"
                man["files"].append([k, keys.get(k), fetch(k, keys[k]) if k in keys else "missing"])
        print(s, flush=True)
elif ds == "ds004635":
    rows = tsv("ds004635/participants.tsv")
    fetch("ds004635/participants.tsv", len(get(f"{S3}/ds004635/participants.tsv")))
    keys = dict(listing("ds004635/sub-"))
    for r in rows[:34]:
        s = r["participant_id"]
        for suf in ("_task-resting_eeg.set", "_task-resting_events.tsv"):
            k = f"ds004635/{s}/eeg/{s}{suf}"
            done_flag = os.path.join(datadir, "feat", "ds004635", f"{s}.npz")
            if suf.endswith(".set") and os.path.exists(done_flag):
                man["files"].append([k, keys.get(k), "built-already"]); continue
            man["files"].append([k, keys.get(k), fetch(k, keys[k]) if k in keys else "missing"])
        print(s, flush=True)
elif ds == "ds003825":
    rows = tsv("ds003825/participants.tsv")
    subs = [r["participant_id"] for r in rows if r["exclude"].strip() == "0"][:34]
    keys = dict(listing("ds003825/sub-"))
    for s in subs:
        base = f"ds003825/{s}/eeg/{s}_task-rsvp_eeg"
        hdr = get(f"{S3}/{base}.vhdr").decode("utf-8")
        nch = int(re.search(r"NumberOfChannels=(\d+)", hdr).group(1))
        si = float(re.search(r"SamplingInterval=([\d.]+)", hdr).group(1))
        assert "IEEE_FLOAT_32" in hdr and "MULTIPLEXED" in hdr
        sf = 1e6 / si; bps = nch * 4 * sf
        lo = int(60 * bps); hi = int(360 * bps) - 1
        size = keys[base + ".eeg"]
        hi = min(hi, size - 1)
        d = os.path.join(root, s); os.makedirs(d, exist_ok=True)
        dest = os.path.join(d, f"{s}_task-rsvp_eeg.eeg")
        want = hi - lo + 1
        if not (os.path.exists(dest) and os.path.getsize(dest) == want):
            data = get(f"{S3}/{base}.eeg", (lo, hi))
            if len(data) != want:
                raise IOError(f"range size mismatch {s}")
            open(dest + ".part", "wb").write(data); os.replace(dest + ".part", dest)
        hdr2 = re.sub(r"MarkerFile=.*", f"MarkerFile={s}_task-rsvp_eeg.vmrk", hdr)
        open(os.path.join(d, f"{s}_task-rsvp_eeg.vhdr"), "w").write(hdr2)
        open(os.path.join(d, f"{s}_task-rsvp_eeg.vmrk"), "w").write(
            "Brain Vision Data Exchange Marker File, Version 1.0\n\n[Common Infos]\nCodepage=UTF-8\n"
            f"DataFile={s}_task-rsvp_eeg.eeg\n\n[Marker Infos]\n")
        man["files"].append([base + ".eeg", size, f"range {lo}-{hi} ({want} bytes = 60-360 s at {sf:.0f} Hz, {nch} ch)"])
        print(s, flush=True)
json.dump(man, open(os.path.join(root, "_manifest.json"), "w"), indent=1)
print("done", ds, len(man["files"]), "files;", sum(1 for f in man["files"] if f[2] == "missing"), "missing")
