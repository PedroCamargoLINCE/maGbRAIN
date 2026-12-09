import re, urllib.request, gzip
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
def get(u):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60); b=r.read()
        if b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
        return r.status,b.decode('utf-8','replace')
    except Exception as e: return getattr(e,'code','ERR'),str(e)[:100]
st,c=get('https://www.promobit.com.br/sitemap.xml'); print('index',st,len(c)); locs=re.findall(r'<loc>(.*?)</loc>',c); print(len(locs)); print('\n'.join(locs[:40]))
for u in [l for l in locs if 'ofert' in l.lower() or 'offer' in l.lower()][:3]:
    st,c2=get(u); l2=re.findall(r'<loc>(.*?)</loc>',c2); print('--',u,st,len(l2)); print('\n'.join(l2[:5]))
    if l2 and l2[0].endswith('.xml'):
        st,c3=get(l2[-1]); l3=re.findall(r'<loc>(.*?)</loc>',c3); print('---',l2[-1],len(l3),l3[:3], re.findall(r'<lastmod>(.*?)</lastmod>',c3)[:2])
        mem=[x for x in l3 if re.search(r'memoria|ddr[45]',x)]; print('mem',len(mem),mem[:5])
