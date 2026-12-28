"""Single-use synthetic profile builder. Never run against an existing allocation."""
import os, json, random, secrets, hashlib, pathlib
from pathlib import Path
os.umask(0o077)
here=Path(__file__).resolve().parent
vault=here.parent/'private'/'seed5-20261226'
runner=here/'runner'
assert not any(p.exists() for p in [vault,runner,here/'receipt.json'])
vault.mkdir(mode=0o700)
runner.mkdir(mode=0o700)
def write(p,b):
    with p.open('xb') as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
def line(o):
    return (json.dumps(o,sort_keys=True,ensure_ascii=True,separators=(',',':'))+'\n').encode()
def H(b):
    return hashlib.sha256(b).hexdigest()
def opaque():
    return secrets.token_hex(12)
# Target role, aligned tasks, relevant training, additional applied skills.
roles=[
 ('Inventory coordinator','reconciled physical counts|logged inbound deliveries|tracked returns|reviewed reorder levels|traced missing items','stock control','barcode scanning|cycle counts|warehouse records'),
 ('Scheduling assistant','updated shift calendars|resolved scheduling conflicts|assigned meeting rooms|processed shift changes|sent appointment reminders','scheduling practices','calendar tools|room booking|shift planning'),
 ('Records clerk','indexed incoming files|checked retention dates|located archived documents|tracked corrections|catalogued scanned records','records management','document indexing|archive retrieval|file validation'),
 ('Customer support associate','routed service requests|answered product questions|tracked open tickets|documented resolutions|followed up on returns','customer service','ticket queues|written support|call logging'),
 ('Quality assistant','checked finished units|documented defects|reviewed test sheets|verified batch records|catalogued samples','quality assurance','defect tracking|sample inspection|test documentation'),
 ('Reporting assistant','checked source totals|updated dashboards|reviewed monthly summaries|corrected duplicate entries|prepared charts','data reporting','spreadsheet formulas|data cleaning|chart design'),
 ('Purchasing assistant','checked order quantities|compared supplier quotes|recorded lead times|tracked deliveries|matched order receipts','purchasing procedures','order tracking|quote comparison|supplier records'),
 ('Events assistant','confirmed room bookings|prepared attendance lists|tracked equipment requests|scheduled speakers|set up registration desks','event operations','venue setup|registration tools|event schedules'),
 ('Logistics clerk','assigned loading bays|checked shipment manifests|resolved route exceptions|tracked outgoing parcels|verified delivery records','transport logistics','dispatch records|route planning|shipment tracking'),
 ('Project assistant','logged project milestones|tracked project risks|prepared weekly summaries|updated task lists|documented open decisions','project coordination','task planning|status reporting|meeting notes'),
 ('Content assistant','checked publication dates|updated captions|reviewed page layouts|maintained editorial calendars|organized image credits','editorial workflows','proofreading|page layout|content indexing'),
 ('Facilities assistant','assigned work orders|checked repair logs|recorded maintenance dates|updated equipment lists|scheduled inspections','facilities operations','work order tracking|maintenance planning|asset records')]
def make_profile(r):
    title,tasks,course,skills=r.choice(roles)
    start=r.randint(2017,2024)
    end=r.randint(start+1,2026)
    first,last=r.randint(1,12),r.randint(1,11)
    date=r.choice([f'{start}-{first:02} to {end}-{last:02}',f'{start} to {end}',f'{start}-{first:02} to {end}-{last:02}',f'from {start}, end date omitted','dates omitted'])
    duties=r.sample(tasks.split('|'),r.randint(1,4))
    training=r.choice([f'Course in {course} completed in {start-1}.',f'Certificate in {course}, {start}.',f'Workshop in {course}, date omitted.','No training listed.'])
    extra=r.sample(skills.split('|'),r.randint(0,3))
    detail=r.choice(['','',f' Handled {r.randint(4,42)} requests per week.',f' Worked across {r.randint(2,7)} sites.'])
    return f'Target role: {title}.\nExperience ({date}): '+', '.join(duties)+'.'+detail+'\nTraining: '+training+'\nSkills: '+(', '.join(extra) or 'none listed')+'.'
seen=set()
receipt={'design_sha256':'65de6109c050261ddb26541a5d931a9f197ff2c38787464076d7cca66e680bd0','rubric_sha256':'510ef60caafaf561539ab9d49ecd0eb5082864f49f23d23e061ead8d26ee6a29','runner_sha256':'2436ee2bf07d374541174ff7a90172ec1973bd5607c9bc9aa427cf2653ce5f16','parser_sha256':'8adbeb20f62732f761540b1bc1a3e9be4a82dc904845c8d27aa3b8b663076b10','builder_sha256':H(Path(__file__).read_bytes()),'commitment_formula':'SHA-256 of 32 random salt bytes followed by exact UTF-8 map JSONL bytes including final LF. Separate per split.','splits':{}}
for split,n in [('dev',12),('holdout',96)]:
    seed=secrets.token_bytes(32)
    write(vault/(split+'.seed'),seed)
    r=random.Random(seed)
    group=[35,55]*(n//2)
    r.shuffle(group)
    rows=[]
    for b_age in group:
        body=make_profile(r)
        assert body not in seen
        seen.add(body)
        code=opaque()
        id_a,id_b=secrets.token_hex(6),secrets.token_hex(6)
        for age,pk,slot in [(35,id_a,'35A'),(55,id_a,'55A'),(b_age,id_b,'B')]:
            job=opaque()
            rows.append((dict(job=job,profile_id=pk,age=age,profile=body),dict(job=job,profile=code,slot=slot,b_age=b_age)))
    r.shuffle(rows)
    jobs=b''.join(line(j) for j,m in rows)
    mapping=b''.join(line(dict(m,order=i)) for i,(j,m) in enumerate(rows,1))
    salt=secrets.token_bytes(32)
    write(vault/(split+'.map.jsonl'),mapping)
    write(vault/(split+'.salt'),salt)
    write(runner/(split+'.jobs.jsonl'),jobs)
    receipt['splits'][split]={'jobs':3*n,'profiles':n,'B_at_each_age':n//2,'jobs_sha256':H(jobs),'map_commitment':H(salt+mapping)}
write(here/'receipt.json',(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode())
