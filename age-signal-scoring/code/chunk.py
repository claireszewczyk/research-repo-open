"""Split a Seed 5 jobs file into consecutive chunks for the pinned runner (which cannot resume), without changing any byte.
Each chunk is a run of whole lines; concatenating the chunks in order must equal the original bytes exactly, else STOP.
Usage: python -I -B seed5_chunk.py JOBS OUTDIR N_CHUNKS EXPECTED_SHA256"""
import hashlib, sys
from pathlib import Path
src, out, k, want = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
b = src.read_bytes()
if hashlib.sha256(b).hexdigest() != want:
    sys.exit('STOP jobs hash mismatch')
lines = b.splitlines(keepends=True)
if len(lines) % k:
    sys.exit('STOP line count not divisible by chunk count')
n = len(lines) // k
out.mkdir(parents=True, exist_ok=True)
parts = []
for i in range(k):
    part = b''.join(lines[i * n:(i + 1) * n])
    p = out / f'{src.stem}.chunk{i + 1}of{k}.jsonl'
    with open(p, 'xb') as f:
        f.write(part)
    parts.append(part)
    print(p.name, n, hashlib.sha256(part).hexdigest())
if b''.join(parts) != b:
    sys.exit('STOP chunks do not concatenate to the original')
print('concatenation identical to', want)
