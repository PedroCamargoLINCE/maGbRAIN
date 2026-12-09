"""Sonda temporária (REP-0026, China/EUA): guarda amostras de páginas para escolher o leitor de preço."""
import json, os, re, time, urllib.parse, urllib.request
from pathlib import Path

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
OUT = Path(os.environ.get('SAIDA', 'amostras')); OUT.mkdir(exist_ok=True)


def get(url, lang='pt-BR,pt;q=0.9', t=60):
    for i in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': lang}), timeout=t)
            return r.status, r.read().decode('utf-8', 'replace')
        except Exception as e:  # noqa: BLE001
            st = getattr(e, 'code', 'ERR')
            if st == 429 or st == 'ERR' or st == 503:
                time.sleep(10 * (i + 1)); continue
            return st, str(e)
    return st, 'falhou'


def salvar(nome, corpo):
    (OUT / nome).write_text(corpo, encoding='utf-8')


def cdx(**params):
    st, c = get('https://web.archive.org/cdx/search/cdx?' + urllib.parse.urlencode(params, doseq=True), t=120)
    try:
        return json.loads(c)[1:]
    except Exception:  # noqa: BLE001
        print('  cdx falhou', st, c[:150]); return []


print('== AliExpress ao vivo', flush=True)
ids = []
for q in ['ddr4-16gb-3200', 'ddr5-32gb-6000', 'ddr4-32gb-3200', 'ddr5-16gb']:
    st, c = get(f'https://pt.aliexpress.com/w/wholesale-{q}.html')
    print(q, st, len(c)); salvar(f'ali_busca_{q}.html', c)
    ids += re.findall(r'"productId"\s*:\s*"?(\d{10,})', c)[:15]
    time.sleep(3)
ids = list(dict.fromkeys(ids))
print('ids', len(ids), ids[:20])
for i in ids[:2]:
    st, c = get(f'https://pt.aliexpress.com/item/{i}.html'); print('item ao vivo', i, st, len(c)); salvar(f'ali_item_{i}.html', c)

print('== CDX de itens do AliExpress', flush=True)
achou = 0
for i in ids[:25]:
    linhas = cdx(url=f'aliexpress.com/item/{i}.html', matchType='domain', output='json', fl='original,timestamp,statuscode',
                 filter='statuscode:200', **{'from': '2022'})
    print(' ', i, len(linhas), [l[1][:8] for l in linhas[:8]])
    if linhas and achou < 4:
        o, ts, _ = linhas[0]
        st, c = get(f'https://web.archive.org/web/{ts}id_/{o}'); salvar(f'wb_ali_item_{i}_{ts}.html', c); achou += 1
    time.sleep(2)

print('== Cópias de buscas do AliExpress', flush=True)
for q in ['ddr4-16gb', 'ddr4', 'ddr5', 'ddr4-ram', 'ddr5-32gb']:
    linhas = cdx(url=f'www.aliexpress.com/w/wholesale-{q}.html', output='json', fl='original,timestamp,statuscode,length',
                 filter='statuscode:200', **{'from': '2022'})
    print(' ', q, len(linhas), [(l[1][:8], l[3]) for l in linhas[:12]])
    for o, ts, _, _ in sorted(linhas, key=lambda l: -int(l[3]) if l[3].isdigit() else 0)[:2]:
        st, c = get(f'https://web.archive.org/web/{ts}id_/{o}'); salvar(f'wb_ali_busca_{q}_{ts}.html', c); time.sleep(2)

print('== Newegg e Micro Center (amostras)', flush=True)
for nome, url, filtro in [('newegg', 'www.newegg.com/', r'original:.*/p/N82E168202.*'),
                          ('microcenter', 'www.microcenter.com/product/', r'original:.*(ddr4|ddr5).*desktop-memory.*')]:
    linhas = cdx(url=url, matchType='prefix', output='json', fl='original,timestamp,statuscode', filter=['statuscode:200', filtro],
                 limit='400', **{'from': '2022'})
    print(nome, len(linhas))
    for o, ts, _ in linhas[::80][:4]:
        st, c = get(f'https://web.archive.org/web/{ts}id_/{o}'); print('  ', ts, o[:120], st, len(c)); salvar(f'wb_{nome}_{ts}.html', c); time.sleep(2)

print('== Amazon CDX', flush=True)
linhas = cdx(url='www.amazon.com/dp/B07RW6Z692', output='json', fl='original,timestamp,statuscode', filter='statuscode:200', **{'from': '2022'})
print('amazon B07RW6Z692', len(linhas), [l[1][:8] for l in linhas[:10]])
if linhas:
    o, ts, _ = linhas[len(linhas) // 2]; st, c = get(f'https://web.archive.org/web/{ts}id_/{o}', lang='en-US'); salvar(f'wb_amazon_{ts}.html', c)
