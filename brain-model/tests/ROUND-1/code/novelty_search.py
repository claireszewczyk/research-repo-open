"""Query arXiv and PubMed APIs for each top-10 hypothesis; log every query and hit count + top titles."""
import json, sys, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET, datetime
Q = {
 "H11 plant": ["plant electrophysiology foundation model", "plant electrical signals EEG pretrained transfer learning", "plant electrophysiology deep learning stress classification", "brain foundation model non-neural signals plants"],
 "H16 volcano": ["volcano seismic EEG pretrained model transfer", "volcano-seismic classification transfer learning brain", "seismic signals EEG foundation model", "volcano seismic deep learning pretrained transfer"],
 "H21 mouse": ["cross-species sleep staging human mouse transfer", "human trained sleep scoring applied to mouse EEG", "zero-shot sleep staging rodent", "EEG foundation model mouse sleep"],
 "H12 fungi": ["fungal electrical spiking machine learning classification", "mycelium electrical activity deep learning", "fungi electrophysiology EEG model"],
 "H17 eruption seizure": ["seizure detection algorithm volcano eruption", "epileptic seizure earthquake analogy forecasting", "seizure prediction method seismology"],
 "H52 noise": ["EEG foundation model noise input embedding", "EEG foundation model out-of-distribution artifact embeddings"],
 "H6 ECG": ["EEG foundation model ECG transfer", "EEG pretrained model electrocardiogram classification"],
 "H22 bird": ["bird sleep EEG automated scoring deep learning", "avian sleep staging transfer human"],
 "H60 mains": ["EEG power line frequency site confound deep learning", "EEG dataset site leakage line noise foundation model"],
 "H25 macaque": ["human EEG anesthesia classifier macaque ECoG", "cross-species anesthesia depth transfer human monkey"],
}
def arxiv(q):
    url = "http://export.arxiv.org/api/query?" + urllib.parse.urlencode({"search_query": "all:" + q.replace(" ", " AND all:"), "max_results": 5})
    x = urllib.request.urlopen(url, timeout=60).read()
    r = ET.fromstring(x); ns = {"a": "http://www.w3.org/2005/Atom", "o": "http://a9.com/-/spec/opensearch/1.1/"}
    n = r.find("o:totalResults", ns).text
    return n, [e.find("a:title", ns).text.strip().replace("\n", " ") for e in r.findall("a:entry", ns)]
def pubmed(q):
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + urllib.parse.urlencode({"db": "pubmed", "term": q, "retmax": 5, "retmode": "json"})
    d = json.load(urllib.request.urlopen(url, timeout=60))["esearchresult"]
    ids = d["idlist"]; titles = []
    if ids:
        s = json.load(urllib.request.urlopen("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id=" + ",".join(ids), timeout=60))
        titles = [s["result"][i]["title"] for i in ids]
    return d["count"], titles
log = []
for h, qs in Q.items():
    for q in qs:
        for src, f in [("arXiv", arxiv), ("PubMed", pubmed)]:
            try: n, t = f(q)
            except Exception as e: n, t = "ERR", [str(e)]
            log.append({"hyp": h, "source": src, "query": q, "date": str(datetime.date.today()), "n_hits": n, "top_titles": t})
            print(h, src, q, n, *t[:5], sep="\n  ", flush=True)
            time.sleep(3.2)
json.dump(log, open(sys.argv[1], "w"), indent=1)
