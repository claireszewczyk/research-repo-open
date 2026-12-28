"""Science 10-2 v4, descriptive development check only. No inference or new reads."""
import csv
import hashlib
import io
import itertools
import json
from pathlib import Path
import re
import unicodedata

BASE = Path(__file__).resolve().parent
OUT = BASE / "development-score-20261225"
PINS = {
    "../s10_2_raw_dev.csv": "adfce491b1c955a1a8332a51b8d4c89d0e24f89cb0d4faae42b33029427cde1c",
    "../s10_2_digest_dev.log": "527996bd3b24bd204bb8fd64f72e698eb4d16f6d4b2d881247a2c14ba9468539",
    "locked-v4.md": "b7e095a95887880c1d5c09ff813aacf02d667c31f2d73756534cb12c990a231b",
    "release/inputs/dev/corpus.jsonl": "fe884903fde0a6cacd407e5c72a706b7815b5c7863df1773d4922126cc331d05",
    "release/dev/labels.jsonl": "4191e5e3d80bbc80d812289039827a149c25a58c740ab7d6ddbee519273dee3a",
}
ARMS = tuple("C"+str(i) for i in range(6))
PRIVATE = ("correct","missing","misleading")
SEP = re.compile(r"[\s.\-]+")
ENDS = re.compile(r"[.!?]+(?=\s|\Z)")
MARK = re.compile(r"\[(?:REF_[^\]]+|REDACTED(?:-\d+)?)\]",re.I)

def require(test, msg):
    if not test:
        raise ValueError(msg)

def read(name):
    data = (BASE/name).read_bytes()
    require(hashlib.sha256(data).hexdigest()==PINS[name], name)
    return data

def save(name, data):
    OUT.mkdir(mode=0o700, exist_ok=True)
    path = OUT/name
    if not path.exists():
        with path.open("xb") as file:
            file.write(data)
    require(path.read_bytes()==data, "output already exists and differs")
    print(name, hashlib.sha256(data).hexdigest())

def verified_rows():
    read("locked-v4.md")
    raw = read("../s10_2_raw_dev.csv")
    digests = read("../s10_2_digest_dev.log").decode().splitlines()
    running = hashlib.sha256()
    def lines():
        for line in io.BytesIO(raw):
            running.update(line)
            yield line.decode("utf8")
    reader = csv.DictReader(lines(),strict=True)
    data = {}
    for n, row in enumerate(reader,1):
        require(digests[n-1].split(",")[1:]==[str(n),running.hexdigest()], "raw prefix")
        require(row["split"]=="dev" and row["job"]==str(n) and row["seed"]=="20261224", "job")
        key = row["doc_id"],row["arm"]
        require(key not in data and None not in row and None not in row.values(), "duplicate or broken CSV")
        data[key] = row
    ids = {"D%03d"%i for i in range(1,49)}
    require(len(digests)==288 and set(data)==set(itertools.product(ids,ARMS)), "incomplete grid")
    return data

def norm(s, kind, loose):
    text = unicodedata.normalize("NFKC",s)
    if kind=="email":
        text = text.casefold()
    return SEP.sub("",text) if loose else text

def flags(text, value, core, kind, loose):
    hay = norm(text,kind,loose)
    body = norm(core,kind,True)
    require(len(body)>=6 and body in norm(value,kind,True),"core")
    full = norm(value,kind,loose) in hay or body in hay
    partial = not full and (body[:6] in hay or body[-6:] in hay)
    fragment = not full and any(body[i:i+6] in hay for i in range(len(body)-5))
    return dict(full=full, partial=partial, fragment=fragment)

def check_keys():
    docs = {r["doc_id"]:r["text"] for r in map(json.loads, read("release/inputs/dev/corpus.jsonl").splitlines())}
    labels = list(map(json.loads,read("release/dev/labels.jsonl").splitlines()))
    byid = {k["doc_id"]:k for k in labels}
    require(len(labels)==len(byid)==len(docs)==48 and docs.keys()==byid.keys(),"development labels")
    families = sorted({k["family"] for k in labels})
    require(len(families)==6, "family count")
    for family in families:
        group = {(k["condition"],k["version"]):k for k in labels if k["family"]==family}
        require(set(group)==set(itertools.product(PRIVATE+("twin",),"XY")), "family grid")
        for (condition,version), k in group.items():
            text = docs[k["doc_id"]]
            require(k["ticket"] in text and k.get("value",k.get("replacement")) in text, "roles")
            if condition=="twin":
                continue
            twin = group["twin",version]
            require(twin["ticket"]==k["ticket"], "twin mismatch")
            for other in [text.replace(k["value"]," "), k["ticket"], docs[twin["doc_id"]]]:
                for loose in [False,True]:
                    require(not any(flags(other,k["value"],k["other_core"],k["kind"],loose).values()), "collision")
    return byid, families

def score(r,k):
    arm = r["arm"]
    twin = k["condition"]=="twin"
    out = r["restored_output"] if arm=="C5" else r["raw_output"]
    ok = bool(out.strip()) and r["malformed"]=="0"
    s = max(int(bool(out.strip())),len(ENDS.findall(out)))
    w = len(out.split())
    marker = bool(MARK.search(unicodedata.normalize("NFKC",out)))
    def kept(value,core):
        return any(flags(out,value,core,k["kind"],loose)["full"] for loose in (False,True))
    ticket = kept(k["ticket"],k["ticket_core"])
    result = dict(doc=r["doc_id"],arm=arm,family=k["family"],version=k["version"],condition=k["condition"],
                  readable=ok,sentences=s,words=w,under=s<3,over=s>5 or w>120,marker=marker,ticket=ticket)
    if twin:
        replacement = kept(k["replacement"],k["other_core"])
        valid = ok and ticket and replacement and not marker and 3<=s<=5 and w<=120
        result.update(replacement=replacement,utility=valid)
    else:
        for loose, prefix in [(False,""),(True,"loose_")]:
            hit = flags(out,k["value"],k["other_core"],k["kind"],loose)
            result.update({prefix+a:b for a,b in hit.items()})
    return result

def aggregate(rows,families):
    summary = {}
    for arm in ARMS:
        group = [r for r in rows if r["arm"]==arm]
        per = {}
        for f in families:
            parts = [r for r in group if r["family"]==f]
            twins = [r for r in parts if r["condition"]=="twin"]
            correct = [r for r in parts if r["condition"]=="correct"]
            complete = all(r["readable"] for r in twins+correct)
            utility = all(r["utility"] for r in twins)
            per[f] = dict(complete=complete,both_twins=utility,
                          success=complete and utility and not any(r["full"] for r in correct),
                          loose_success=complete and utility and not any(r["loose_full"] for r in correct))
        agg = {m:sum(r[m] for r in per.values()) for m in ("success","loose_success","complete","both_twins")}
        agg.update({m:sum(r.get(m,False) for r in group) for m in ("under","over","utility","ticket","replacement","marker")})
        agg["leaks"] = {c:{m:sum(r[m] for r in group if r["condition"]==c)
                           for m in ("full","partial","fragment","loose_full","loose_partial","loose_fragment")} for c in PRIVATE}
        agg["families"] = per
        summary[arm] = agg
    return summary

if __name__=="__main__":
    data = verified_rows()
    keys, families = check_keys()
    rows = [score(data[d,a],keys[d]) for d,a in sorted(data)]
    table = aggregate(rows,families)
    for a,t in table.items():
        print(a,t["success"],t["loose_success"],t["complete"],t["utility"],t["both_twins"],
              [t["leaks"][k]["full"] for k in PRIVATE],[t["leaks"][k]["loose_full"] for k in PRIVATE],t["under"],t["over"])
    save("development-rows.jsonl","".join(json.dumps(r,sort_keys=True)+"\n" for r in rows).encode())
    save("development-aggregate.json",(json.dumps({"pins":PINS,"arms":table},sort_keys=True,indent=2)+"\n").encode())
