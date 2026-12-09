import re, urllib.request, json
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
def get(u):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA,'Accept-Language':'pt-BR'}),timeout=30); return r.status,r.read().decode('utf-8','replace')
    except Exception as e: return getattr(e,'code','ERR'),str(e)[:100]
st,c=get('https://www.promobit.com.br/oferta/memoria-ram-corsair-vengeance-32gb-cmsx32gx5m1a4800c40/')
m=re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',c,re.S)
d=json.loads(m.group(1)); pp=d['props']['pageProps']; print('pageProps keys', list(pp)[:40])
def walk(o,path=''):
    if isinstance(o,dict):
        for k,v in o.items(): walk(v,path+'.'+k)
    elif isinstance(o,list):
        for i,v in enumerate(o[:2]): walk(v,path+f'[{i}]')
    else:
        if re.search(r'date|time|price|store|title|status|created|publish|url|slug|id$',path.split('.')[-1],re.I) and len(path)<90: print(' ',path,str(o)[:100])
walk(pp.get('offer') or pp)
st,c=get('https://www.promobit.com.br/robots.txt'); print('robots',st,c[:800])
for u in ['https://www.promobit.com.br/cupons/loja/aliexpress/','https://www.promobit.com.br/promocoes/memoria-ram/','https://www.promobit.com.br/promocoes/loja/aliexpress/']:
    st,c=get(u); print('==',u,st,len(c), len(set(re.findall(r'/oferta/([a-z0-9-]+)/',c))), list(set(re.findall(r'/oferta/([a-z0-9-]+)/',c)))[:8])
    m=re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',c,re.S)
    if m: print('   pageProps', list(json.loads(m.group(1))['props']['pageProps'])[:30])
