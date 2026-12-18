"""One worm -> UBM/PERM/HAND features for every pre-registered condition. Usage: worm_embed.py <wid>"""
import os, sys, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ubcore as u

wid = sys.argv[1]
OUT = f"DATA_DIR/feat/worm/emb/{wid}.npz"
if os.path.exists(OUT): sys.exit(0)
d = np.load(f"DATA_DIR/feat/worm/prep/{wid}.npz")
data, names, dt = d["data"], list(d["names"]), float(d["dt"])
MAP = {"AVAL": "C3", "AVAR": "C4", "AIBL": "F3", "AIBR": "F4", "VB2": "O1", "RMED": "O2"}
mont = [n for n in MAP if n in names]
X = np.array([data[names.index(n)] for n in mont])
el = [MAP[n] for n in mont]
native = 1.0 / dt
wseed = zlib.crc32(wid.encode())
res = {}

def windows(nsamp, sf):
    n = int(round(8 * sf)); k = nsamp // n
    return [i * 8.0 for i in range(k)]

def emb(arr, chans, speed, kinds=("real",), hand=False, tag=""):
    sf = native * speed
    st = windows(arr.shape[1], sf)
    if not st: return
    sc = u.robust_scale(arr)
    pad = 0
    if sc.shape[1] / sf < 40:  # D6: processor's 0.1 Hz high-pass needs > 33 s; reflect-pad 10 s each side
        pad = int(round(10 * sf)); sc = np.pad(sc, ((0, 0), (pad, pad)), mode="reflect")
    raw = u.make_raw(sc, chans, sf)
    inp = u.process(raw, [x + pad / sf for x in st])
    for k in kinds:
        res[f"{tag}|{k}"] = u.token_mean(inp, k)
    if hand:
        res[f"{tag}|hand"] = u.hand_features(inp["x"].numpy())

def phase_rand(arr, seed, joint):
    rng = np.random.default_rng([seed, wseed])
    F = np.fft.rfft(arr - arr.mean(1, keepdims=True), axis=1)
    nf = F.shape[1]
    if joint:
        th = np.tile(rng.uniform(0, 2 * np.pi, nf), (arr.shape[0], 1))
    else:
        th = rng.uniform(0, 2 * np.pi, (arr.shape[0], nf))
    th[:, 0] = 0
    if arr.shape[1] % 2 == 0: th[:, -1] = 0
    return np.fft.irfft(F * np.exp(1j * th), n=arr.shape[1], axis=1) + arr.mean(1, keepdims=True)

for s in [5, 10, 20, 40]:
    emb(X, el, s, kinds=("real", "perm"), hand=True, tag=f"main_s{s}")
if "RIS" in names:
    ris = data[names.index("RIS")][None, :]
    for s in [5, 10, 20, 40]:
        emb(np.repeat(ris, 6, 0), u.ELECTRODES, s, kinds=("real", "perm"), hand=True, tag=f"ris_s{s}")
for sd in range(100, 110):
    emb(phase_rand(X, sd, False), el, 20, hand=True, tag=f"phind{sd}_s20")
    emb(phase_rand(X, sd, True), el, 20, hand=True, tag=f"phjoint{sd}_s20")
rng = np.random.default_rng(11)
perms = []
while len(perms) < 20:
    p = list(rng.permutation(6))
    if p != list(range(6)) and p not in perms: perms.append(p)
for i, p in enumerate(perms):
    m2 = {n: u.ELECTRODES[p[u.ELECTRODES.index(MAP[n])]] for n in MAP}
    emb(X, [m2[n] for n in mont], 20, tag=f"eperm{i:02d}_s20")
u.atomic_save_npz(OUT, **res)
print(wid, len(res), res["main_s20|real"].shape)
