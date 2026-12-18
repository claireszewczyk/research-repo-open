import sys, urllib.request, urllib.parse, xml.etree.ElementTree as ET, json
NS='{http://s3.amazonaws.com/doc/2006-03-01/}'
B='https://s3.amazonaws.com/openneuro.org'
def ls(prefix='', delim='/', maxpages=50):
    tok=None; prefixes=[]; keys=[]
    for _ in range(maxpages):
        q={'list-type':'2','prefix':prefix,'max-keys':'1000'}
        if delim: q['delimiter']=delim
        if tok: q['continuation-token']=tok
        r=urllib.request.urlopen(B+'?'+urllib.parse.urlencode(q),timeout=60).read()
        t=ET.fromstring(r)
        prefixes+= [p.find(NS+'Prefix').text for p in t.findall(NS+'CommonPrefixes')]
        keys+= [(c.find(NS+'Key').text,int(c.find(NS+'Size').text)) for c in t.findall(NS+'Contents')]
        if t.find(NS+'IsTruncated').text!='true': break
        tok=t.find(NS+'NextContinuationToken').text
    return prefixes, keys
if __name__=='__main__':
    p,_=ls('')
    json.dump(p,open(sys.argv[1],'w'))
    print(len(p))
