"""Anonymous OpenNeuro S3 listing + size-checked download."""
import os, re, subprocess, urllib.request
B = "https://s3.amazonaws.com/openneuro.org"
def listing(prefix):
    out, token = [], None
    while True:
        url = f"{B}?list-type=2&prefix={prefix}" + (f"&continuation-token={urllib.parse.quote(token)}" if token else "")
        x = urllib.request.urlopen(url, timeout=60).read().decode()
        out += [(k, int(s)) for k, s in re.findall(r"<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>", x)]
        m = re.search(r"<NextContinuationToken>([^<]+)<", x)
        if not m: return out
        token = m.group(1)
def fetch(key, size, dest):
    if os.path.exists(dest) and os.path.getsize(dest) == size: return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    for attempt in range(4):
        subprocess.run(["curl", "-s", "-o", dest + ".part", f"{B}/{key}"], check=False)
        if os.path.exists(dest + ".part") and os.path.getsize(dest + ".part") == size:
            os.replace(dest + ".part", dest); return dest
    raise IOError(f"size mismatch after retries: {key}")
import urllib.parse  # noqa
