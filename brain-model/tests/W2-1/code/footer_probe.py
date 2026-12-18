import requests, struct, io, time, pyarrow.parquet as pq, sys
u = "https://huggingface.co/datasets/bens-bots/marrs-global-coral-reef-soundscapes/resolve/main/raw_mexico_H1/train-00003-of-00021.parquet"
t = time.time()
s = requests.Session()
r = s.get(u, headers={"Range": "bytes=-65536"}, allow_redirects=True)
b = r.content
flen = struct.unpack("<I", b[-8:-4])[0]
print(r.status_code, len(b), flen, time.time() - t)
md = pq.read_metadata(io.BytesIO(b[-(flen + 8):] if flen + 8 <= len(b) else None)) if False else None
from pyarrow.parquet import FileMetaData
import pyarrow as pa
# Build a fake file: footer only works via ParquetFile on a buffer with PAR1 + footer
buf = b"PAR1" + b[-(flen + 8):]
m = pq.ParquetFile(io.BytesIO(buf)).metadata
names = [m.schema.column(i).path for i in range(m.num_columns)]
fi = names.index("filename")
for g in range(m.num_row_groups):
    st = m.row_group(g).column(fi).statistics
    print(g, m.row_group(g).num_rows, st.min if st and st.has_min_max else None, st.max if st and st.has_min_max else None)
print(time.time() - t)
