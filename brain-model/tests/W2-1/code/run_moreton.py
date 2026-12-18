import os, subprocess, requests
B = "https://huggingface.co/datasets/mikulrai/coral-reef-bioacoustics/resolve/main/data/"
DL = "DATA_DIR/dl/moreton"; OUT = "DATA_DIR/w2/work/feat"
files = [("healthy", f"myora_{i:02d}") for i in range(1, 12)] + [("degraded", f"goat_{i:02d}") for i in range(1, 9)]
for lab, name in files:
    if os.path.exists(f"{OUT}/moreton__{name}.npz"): continue
    dst = f"{DL}/{name}.WAV"
    if not os.path.exists(dst):
        r = requests.get(B + f"{lab}/{name}.WAV", timeout=300); r.raise_for_status()
        open(dst + ".part", "wb").write(r.content); os.replace(dst + ".part", dst)
    r = subprocess.run(["python", "code/extract.py", "wav", dst, f"moreton__{name}", lab, OUT], capture_output=True, text=True)
    print(name, r.stdout.strip(), r.stderr.strip()[-200:], flush=True)
