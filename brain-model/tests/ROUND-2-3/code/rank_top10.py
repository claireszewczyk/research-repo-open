"""Rank top-10-eligible survivors by W x T x C (C = how cleanly the boring twin is ruled out: 3 direct manipulation, 2 control comparison, 1 twin predicts the same result)."""
import json, sys
R = json.load(open(sys.argv[1]))
C = {i: 3 for i in (38, 82, 139, 147, 83, 134)}
C.update({i: 1 for i in (46, 121, 125, 143, 87, 89, 91, 117, 55, 150, 119, 16, 75, 76, 85, 132, 133, 145)})
PARENT = {139: 38, 82: 38, 147: 38, 104: 38, 103: 38, 126: 38, 83: 38, 116: 38, 46: 38, 125: 38, 144: 38, 145: 38, 146: 38}
TIE = {30: 3, 96: 2, 101: 2}  # tie-break among equal scores: independence from #38 first
T = {"H": 3, "M": 2, "L": 1}
el = [r for r in R if r["top10_eligible"]]
for r in el:
    r["C"] = C.get(r["id"], 2); r["score"] = r["W"] * T[r["T"]] * r["C"]; r["parent"] = PARENT.get(r["id"])
el.sort(key=lambda r: (-r["score"], -TIE.get(r["id"], 0), r["id"]))
json.dump(el, open(sys.argv[2], "w"), indent=1)
for k, r in enumerate(el[:14], 1):
    print(k, r["id"], r["W"], r["T"], r["C"], r["score"], "parent=%s" % r["parent"], r["text"][:80])
