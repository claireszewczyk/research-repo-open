"""Count how much published / open-source work mentions each dataset (neglect test).

Sources (all queried with the exact quoted phrase in inventory_list.query):
  openalex   - api.openalex.org works search (title/abstract/fulltext where indexed); proxy for Google Scholar
  europepmc  - Europe PMC (abstracts + open-access full text; superset of PubMed abstracts)
  pubmed     - NCBI esearch count
  arxiv      - arXiv API totalResults
  github     - GitHub repository search (name/description/README)
Kaggle: not measured (user opted out of providing an API key).
Results are cached to ../inventory/neglect_cache.json so re-runs are cheap.
"""
import json, os, re, subprocess, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from inventory_list import D, COLS

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "..", "inventory", "neglect_cache.json")
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "neglect-count-research/0.1"})
            return urllib.request.urlopen(req, timeout=60).read().decode()
        except Exception as e:
            err = e; time.sleep(3 * (i + 1))
    return "ERR:" + str(err)

def q(s): return urllib.parse.quote(f'"{s}"')

def openalex(p):
    t = get(f"https://api.openalex.org/works?search={q(p)}&per-page=1&mailto=")
    try: return json.loads(t)["meta"]["count"]
    except Exception: return None
def europepmc(p):
    t = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={q(p)}&format=json&pageSize=1")
    try: return json.loads(t)["hitCount"]
    except Exception: return None
def pubmed(p):
    t = get(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&term={q(p)}")
    try:
        r = json.loads(t)["esearchresult"]
        if r.get("warninglist", {}).get("quotedphrasesnotfound"):
            return -1  # phrase not in PubMed's phrase index: count not meaningful
        return int(r["count"])
    except Exception: return None
def arxiv(p):
    time.sleep(3)
    t = get(f"https://export.arxiv.org/api/query?search_query=all:{q(p)}&max_results=1")
    m = re.search(r"<opensearch:totalResults[^>]*>(\d+)<", t)
    return int(m.group(1)) if m else None
def github(p):
    time.sleep(2.2)
    r = subprocess.run(["gh", "api", "-X", "GET", "search/repositories", "-f", f'q="{p}"', "-f", "per_page=1",
                        "--jq", ".total_count"], capture_output=True, text=True)
    try: return int(r.stdout.strip())
    except Exception: return None

FUN = dict(openalex=openalex, europepmc=europepmc, pubmed=pubmed, arxiv=arxiv, github=github)
for i, row in enumerate(D):
    p = row[7]
    c = cache.setdefault(p, {})
    for k, f in FUN.items():
        if c.get(k) is None:
            c[k] = f(p)
    print(i, p, c, flush=True)
    json.dump(cache, open(CACHE, "w"), indent=1)
