"""Read single members out of a remote zip on Hugging Face via HTTP Range requests (no full download)."""
import io, sys, urllib.request, zipfile, os

class HTTPRangeFile(io.RawIOBase):
    def __init__(self, url):
        self.url = url; self.pos = 0
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req) as r:
            self.size = int(r.headers["Content-Length"]); self.final = r.geturl()
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.size + off}[whence]; return self.pos
    def read(self, n=-1):
        if n is None or n < 0: n = self.size - self.pos
        if n == 0 or self.pos >= self.size: return b""
        end = min(self.pos + n, self.size) - 1
        req = urllib.request.Request(self.final, headers={"Range": f"bytes={self.pos}-{end}"})
        with urllib.request.urlopen(req) as r: data = r.read()
        self.pos += len(data); return data
    def readinto(self, b):
        d = self.read(len(b)); b[:len(d)] = d; return len(d)

def open_zip(url):
    return zipfile.ZipFile(io.BufferedReader(HTTPRangeFile(url), buffer_size=1 << 22))

def extract(url, member, out):
    z = open_zip(url)
    info = z.getinfo(member)
    tmp = out + ".part"
    with z.open(info) as src, open(tmp, "wb") as dst:
        while True:
            b = src.read(1 << 22)
            if not b: break
            dst.write(b)
    assert os.path.getsize(tmp) == info.file_size, "size mismatch"
    os.replace(tmp, out)
    return info.file_size

if __name__ == "__main__":
    url, member, out = sys.argv[1:4]
    print(extract(url, member, out))
