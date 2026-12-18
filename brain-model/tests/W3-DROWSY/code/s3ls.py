import sys, urllib.request, xml.etree.ElementTree as ET, urllib.parse
ds=sys.argv[1]; out=[]; tok=None
ns={'s':'http://s3.amazonaws.com/doc/2006-03-01/'}
while True:
    q={'list-type':'2','prefix':ds+'/'}
    if tok: q['continuation-token']=tok
    r=urllib.request.urlopen('https://s3.amazonaws.com/openneuro.org?'+urllib.parse.urlencode(q)).read()
    t=ET.fromstring(r)
    for c in t.findall('s:Contents',ns): out.append((c.find('s:Key',ns).text,int(c.find('s:Size',ns).text)))
    if t.find('s:IsTruncated',ns).text=='true': tok=t.find('s:NextContinuationToken',ns).text
    else: break
for k,s in out: print(s,k)
