"""Novelty search: run fixed query sets per top-15 hypothesis against arXiv, Europe PMC (covers PubMed + PMC full text),
PubMed and OpenAlex (Google Scholar stand-in). Logs counts and the first 15 titles per query to ../novelty/search_log.jsonl."""
import json, re, time, urllib.parse, urllib.request, os, datetime
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "novelty", "search_log.jsonl")

Q = {
 "H29": ["nursing home staffing weather", "nursing home staffing heat", "payroll-based journal weather", "nursing home staff absenteeism snow", "payroll based journal storm staffing"],
 "H02": ["power outage pedestrian fatalities", "power outage traffic crashes", "blackout traffic fatalities", "streetlight outage crashes", "EAGLE-I outage traffic"],
 "H01": ["power outage traffic signal crashes", "traffic signal failure crash risk", "blackout intersection crashes", "dark traffic signals outage collisions"],
 "H23": ["heat unemployment insurance claims", "extreme heat initial claims", "temperature unemployment claims weekly", "heat waves job loss outdoor workers"],
 "H03": ["geomagnetic bird strike", "geomagnetic storm aircraft bird strikes", "space weather bird strikes", "solar activity bird aircraft collision"],
 "H04": ["geomagnetic bird collisions buildings", "geomagnetic disturbance bird window collision", "space weather migratory bird collisions"],
 "H31": ["nursing home power outage staffing", "power outage nursing home", "nursing home outage residents"],
 "H26": ["robocall complaints disaster", "Do Not Call complaints disaster", "disaster fraud phone scams complaints", "robocall natural disaster scam"],
 "H54": ["Wikipedia pageviews dietary supplement adverse events", "CAERS Google Trends supplement", "internet search supplement adverse event reports", "Wikipedia page views pharmacovigilance"],
 "H22": ["electricity price heatstroke", "electricity prices heat illness elderly", "energy poverty heatstroke Japan", "air conditioning cost heatstroke"],
 "H32": ["power outage medical device adverse events", "MAUDE power outage", "power outage durable medical equipment adverse"],
 "H13": ["drug shortage medication errors FAERS", "drug shortage adverse event reports substitute", "drug shortages medication errors"],
 "H48": ["heat warning occupational injuries", "heat advisory workers injuries regression discontinuity", "heat alerts workplace injury"],
 "H39": ["driver assistance crash sun glare", "standing general order crash sun", "ADAS crashes glare", "automated vehicle crash sun angle"],
 "H37": ["mishandled wheelchairs airlines", "wheelchair damage air travel", "mishandled mobility devices airline"],
}

def get(url):
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "novelty-check/0.1"}), timeout=60).read().decode()
        except Exception as e:
            time.sleep(3 * (i + 1)); err = e
    return "ERR:" + str(err)

def europepmc(s):
    t = json.loads(get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&pageSize=15&query=" + urllib.parse.quote(s)))
    return t.get("hitCount"), [f"{r.get('title')} ({r.get('pubYear')})" for r in t.get("resultList", {}).get("result", [])]
def pubmed(s):
    t = json.loads(get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=0&term=" + urllib.parse.quote(s)))
    return int(t["esearchresult"]["count"]), []
def openalex(s):
    t = json.loads(get("https://api.openalex.org/works?per-page=15&search=" + urllib.parse.quote(s)))
    return t["meta"]["count"], [f"{r.get('title')} ({r.get('publication_year')}, cites={r.get('cited_by_count')})" for r in t["results"]]
def arxiv(s):
    time.sleep(3)
    t = get("https://export.arxiv.org/api/query?max_results=10&search_query=" + urllib.parse.quote("all:" + " AND all:".join(s.split())))
    n = re.search(r"totalResults[^>]*>(\d+)<", t)
    titles = re.findall(r"<entry>.*?<title>(.*?)</title>", t, re.S)
    return (int(n.group(1)) if n else None), [" ".join(x.split()) for x in titles]

with open(OUT, "a") as f:
    for h, qs in Q.items():
        for s in qs:
            for name, fn in [("europepmc", europepmc), ("pubmed", pubmed), ("openalex", openalex), ("arxiv", arxiv)]:
                try: n, titles = fn(s)
                except Exception as e: n, titles = None, [f"ERROR {e}"]
                f.write(json.dumps(dict(h=h, source=name, query=s, n=n, top=titles, ts=datetime.datetime.utcnow().isoformat())) + "\n")
                f.flush()
            print(h, s, flush=True)
