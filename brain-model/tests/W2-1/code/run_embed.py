"""Embedding queue: each (feature file, arm) in a fresh process; claim files avoid duplicate work.
ubm: all extracted clips (primary + hour-only sensitivity); perm/pr/routeA: primary clips only."""
import os, sys, glob, time, subprocess
ARMS = sys.argv[1].split(",")
FEAT, EMB = "work/feat", "work/emb"
CLAIM = "work/emb_claims"; os.makedirs(CLAIM, exist_ok=True)
def todo():
    for arm in ARMS:
        for f in sorted(glob.glob(f"{FEAT}/*.npz")):
            tag = os.path.basename(f)[:-4]
            if tag.endswith(".tmp"): continue
            if os.path.exists(f"{EMB}/{arm}/{tag}.npz"): continue
            yield arm, f, tag
while True:
    did = False
    for arm, f, tag in todo():
        try:
            fd = os.open(f"{CLAIM}/{arm}__{tag}", os.O_CREAT | os.O_EXCL); os.close(fd)
        except FileExistsError:
            continue
        cmd = ["python", "code/embed.py", f, arm, EMB]
        if arm != "ubm" and not tag.startswith("moreton"):
            cmd.append("work/primary_filenames.txt")
        t = time.time(); r = subprocess.run(cmd, capture_output=True, text=True)
        print(arm, tag, r.returncode, f"{time.time()-t:.0f}s", r.stdout.strip()[-100:], r.stderr.strip()[-300:] if r.returncode else "", flush=True)
        if r.returncode: os.remove(f"{CLAIM}/{arm}__{tag}")
        did = True; break
    if not did:
        if os.path.exists("work/EXTRACT_DONE") and not any(True for _ in todo()):
            print("ALL DONE", flush=True); break
        time.sleep(30)
