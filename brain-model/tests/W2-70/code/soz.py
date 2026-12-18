"""Parse SOZ contact lists. ds003029: clinical_data_summary.xlsx free text; ds004100: channels.tsv status_description 'soz'."""
import re, glob
import pandas as pd

def _norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def expand(text):
    """'PD1-4; AD1-4; ATT1-2, fg1-25, RAH2' -> set of normalised names."""
    out = set()
    if not isinstance(text, str):
        return out
    for tok in re.split(r"[;,:]+", text):
        tok = tok.strip()
        if not tok:
            continue
        m = re.fullmatch(r"([A-Za-z'_\- ]*?[A-Za-z'])\s*(\d+)\s*(?:-\s*[A-Za-z']*\s*(\d+))?", tok)
        if not m:
            out.add(_norm(tok)); continue
        pre, a, b = m.group(1), int(m.group(2)), m.group(3)
        for k in range(a, (int(b) if b else a) + 1):
            out.add(_norm(pre) + str(k))
    return out

def soz_ds003029(xlsx="DATA_DIR/data/clin/clin.xlsx"):
    x = pd.read_excel(xlsx)
    return {str(r.dataset_id).strip().lower(): expand(r.soz_contacts) for r in x.itertuples()}

def sub_key(sub):  # 'sub-pt01' -> 'pt1', 'sub-jh101' -> 'jh101', 'sub-umf001' -> 'umf001'
    s = sub.replace("sub-", "").lower()
    m = re.fullmatch(r"pt0*(\d+)", s)
    return f"pt{m.group(1)}" if m else s

def soz_channels(ds, sub, ch_df, table=None):
    good = ch_df[(ch_df["status"] != "bad") & ch_df["type"].str.upper().isin(["ECOG", "SEEG"])]
    if ds == "ds004100":
        return [n for n, d in zip(good["name"], good["status_description"]) if "soz" in str(d).lower()]
    want = (table or soz_ds003029()).get(sub_key(sub), set())
    return [n for n in good["name"] if _norm(n) in want]
