import sys, re, json, urllib.request
sys.path.insert(0,'code'); from s3ls import ls
B="https://s3.amazonaws.com/openneuro.org/"
for d in sys.argv[1:]:
    try:
        x=urllib.request.urlopen(f"https://s3.amazonaws.com/openneuro.org?list-type=2&prefix={d}/&delimiter=/").read().decode()
        subs=[p for p in re.findall(r'<Prefix>([^<]*)</Prefix>',x) if '/sub-' in p]
        try: dd=json.loads(urllib.request.urlopen(B+d+"/dataset_description.json").read()); name=dd.get('Name'); lic=dd.get('License')
        except Exception as e: name=lic='?'
        files=ls(subs[0]) if subs else []
        meg=[(k.split('/')[-1],int(s)//1_000_000) for k,s in files if '/meg/' in k and not k.endswith(('.json','channels.tsv'))]
        print(d,len(subs),name,lic,'|',meg[:8],flush=True)
    except Exception as e: print(d,'ERR',e)
