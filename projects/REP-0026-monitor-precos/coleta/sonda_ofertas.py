import re, urllib.request, urllib.parse, json, time
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
def get(u,t=60):
    for i in range(3):
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=t); return r.status,r.read().decode('utf-8','replace')
        except Exception as e:
            st=getattr(e,'code','ERR'); print('  err',st,str(e)[:80])
            if st in (429,503,'ERR'): time.sleep(20*(i+1)); continue
            return st,''
    return st,''
t0=time.time()
st,c=get('https://web.archive.org/cdx/search/cdx?'+urllib.parse.urlencode({'url':'www.promobit.com.br/oferta/','matchType':'prefix','output':'json','fl':'original,timestamp','filter':['statuscode:200','original:.*(ddr4|ddr5).*'],'collapse':'urlkey','limit':'20000'}),t=240)
print('cdx',st,len(c),round(time.time()-t0))
try: linhas=json.loads(c)[1:]
except Exception: linhas=[]
print('urls',len(linhas)); 
anos={}
for o,ts in linhas: anos[ts[:4]]=anos.get(ts[:4],0)+1
print(anos)
print([o for o,_ in linhas if 'aliexpress' in o][:10], sum('aliexpress' in o for o,_ in linhas))
amostra=[o for o,ts in linhas if ts[:4] in ('2022','2023')][:8]
for o in amostra:
    st,c=get(o.replace('http://','https://')); m=re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',c,re.S)
    if not m: print(o,st,'sem next'); continue
    so=json.loads(m.group(1))['props']['pageProps'].get('serverOffer') or {}
    print(st,so.get('offerPublished'),so.get('storeName'),so.get('offerPrice'),so.get('offerTitle'))
    time.sleep(2)
