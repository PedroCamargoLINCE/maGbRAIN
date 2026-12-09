import re, urllib.request, json
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
def get(u):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA,'Accept-Language':'pt-BR'}),timeout=30); return r.status,r.read().decode('utf-8','replace')
    except Exception as e: return getattr(e,'code','ERR'),str(e)[:100]
for u in ['https://www.pelando.com.br/d/mem-ria-ram-gloway-16gb-rbg-2x8gb-ddr4-3200mhz-cl16-r-340-9cdd',
          'https://www.pelando.com.br/busca/memoria-ram-aliexpress',
          'https://www.pelando.com.br/api/search?query=memoria%20ram%20aliexpress',
          'https://www.promobit.com.br/oferta/memoria-ram-corsair-vengeance-32gb-cmsx32gx5m1a4800c40/',
          'https://www.promobit.com.br/buscar/?q=memoria+ram+aliexpress']:
    st,c=get(u); print('==',u,st,len(c))
    for k in ['"price"','datePublished','createdAt','"@type":"Product"','__NEXT_DATA__','aliexpress','imposto','__APOLLO']:
        i=c.find(k); print('  ',k, re.sub(r'\s+',' ',c[max(0,i-150):i+250]) if i>=0 else '-')
