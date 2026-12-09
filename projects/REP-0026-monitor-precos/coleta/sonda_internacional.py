"""Sonda temporária (REP-0026, China/EUA), versão 2: limites curtos, imprime trechos das páginas."""
import json, re, time, urllib.parse, urllib.request
import concurrent.futures as cf

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'


def get(url, lang='pt-BR,pt;q=0.9', t=25):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': lang}), timeout=t)
        return r.status, r.read().decode('utf-8', 'replace')
    except Exception as e:  # noqa: BLE001
        return getattr(e, 'code', 'ERR'), str(e)[:100]


def trecho(c, chave, antes=600, depois=600):
    i = c.find(chave)
    return re.sub(r'\s+', ' ', c[max(0, i - antes):i + depois]) if i >= 0 else f'(sem {chave})'


def cdx(**p):
    st, c = get('https://web.archive.org/cdx/search/cdx?' + urllib.parse.urlencode(p, doseq=True), t=40)
    try:
        return json.loads(c)[1:]
    except Exception:  # noqa: BLE001
        return f'falhou {st} {c[:80]}'


print('== AliExpress ao vivo', flush=True)
st, c = get('https://pt.aliexpress.com/w/wholesale-ddr5-32gb-6000.html')
print(st, len(c))
for k in ['"productId"', 'minPrice', '"currencyCode"', '"currency"', '"displayTitle"', '"title"', 'prices', 'Choice', 'freeShipping', 'tradeDesc']:
    print('---', k, c.count(k.strip('"'))); print(trecho(c, k, 300, 500)[:900])
ids = list(dict.fromkeys(re.findall(r'"productId"\s*:\s*"?(\d{10,})', c)))
st, c2 = get('https://pt.aliexpress.com/w/wholesale-ddr4-16gb-3200.html?page=2'); print('pagina 2', st, len(c2), c2.count('productId'))
st, c3 = get('https://pt.aliexpress.com/w/wholesale-ddr4-16gb-3200.html?SortType=total_tranpro_desc'); print('ordenada', st, len(c3), c3.count('productId'))

print('== CDX itens do AliExpress (12 em paralelo, 40 s cada)', flush=True)
with cf.ThreadPoolExecutor(4) as ex:
    for i, r in zip(ids[:12], ex.map(lambda i: cdx(url=f'aliexpress.com/item/{i}.html', matchType='domain', output='json',
                                                    fl='original,timestamp', filter='statuscode:200'), ids[:12])):
        print(' ', i, r if isinstance(r, str) else (len(r), [l[1][:8] for l in r[:6]]))
print('== CDX ali item prefix 2022-2023 (amostra)', flush=True)
r = cdx(url='aliexpress.com/item/', matchType='prefix', output='json', fl='original,timestamp', filter='statuscode:200',
        limit='50', **{'from': '2022', 'to': '2023'})
print(r if isinstance(r, str) else (len(r), r[:3]))
if not isinstance(r, str) and r:
    o, ts = r[len(r) // 2]
    st, c = get(f'https://web.archive.org/web/{ts}id_/{o}', t=40); print('copia', ts, st, len(c))
    for k in ['formatedActivityPrice', 'formatedAmount', 'formatedPrice', '"price"', 'skuAmount', 'priceModule', 'subject']:
        print('---', k, trecho(c, k, 100, 300)[:400])

print('== Newegg e Micro Center (amostras)', flush=True)
for nome, url, filtro in [('newegg', 'www.newegg.com/', r'original:.*/p/N82E168202[0-9]+$'),
                          ('microcenter', 'www.microcenter.com/product/', r'original:.*(ddr4|ddr5).*desktop-memory.*')]:
    r = cdx(url=url, matchType='prefix', output='json', fl='original,timestamp', filter=['statuscode:200', filtro], limit='300',
            **{'from': '2022'})
    print(nome, r if isinstance(r, str) else len(r))
    if isinstance(r, str):
        continue
    for o, ts in r[::100][:3]:
        st, c = get(f'https://web.archive.org/web/{ts}id_/{o}', lang='en-US', t=40); print('  copia', ts, o[:110], st, len(c))
        for k in ['FinalPrice', '"price"', 'availability', 'Instock', '"Title"', '<title>', 'og:title']:
            print('   ---', k, trecho(c, k, 80, 200)[:300])
        time.sleep(2)
