from urllib.request import urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError
from datetime import datetime,timezone
import hashlib,re,time,json,pathlib
raw=pathlib.Path('protocol.txt').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='04b7b1f34c6de7678e7c8f8db497f945de062fbc80dda5e8cbf7895b3cfb2931'
panel=re.findall(r'^(\d+) (.+)$',raw.decode(),re.M)
assert len(panel)==8
def count(query,up):
    url=('https://rest.uniprot.org/uniprotkb/search?' + urlencode(dict(query=query,format='tsv',fields='reviewed',size=1)) if up else 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(dict(query=query,format='json',resultType='idlist',pageSize=1)))
    time.sleep(.4)
    with urlopen(url,timeout=20) as r:
        if up:
            return int(r.headers['X-Total-Results']),r.headers['X-UniProt-Release']
        head=r.read(128)
        return int(re.search(rb'"hitCount"\s*:\s*(\d+)',head)[1]),None
path=pathlib.Path('counts.json')
data=json.loads(path.read_text()) if path.exists() else {}
for tax,name in panel:
    q='organism_id:'+tax
    for k,query in [('total',q),('labeled',q+' AND protein_name:"uncharacterized protein"'),('papers',f'TITLE_ABS:"{name}" AND FIRST_PDATE:[2000-01-01 TO 2025-12-31]')]:
        rec=data.setdefault(name,{})
        if k in rec:continue
        n,v=count(query,k!='papers')
        rec[k]=dict(query=query,count=n,release=v,utc=datetime.now(timezone.utc).isoformat())
        path.write_text(json.dumps(data,indent=2)+'\n')
        print(name,k,n,v,flush=True)
