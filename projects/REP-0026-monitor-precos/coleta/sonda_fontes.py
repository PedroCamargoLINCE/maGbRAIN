"""Sonda temporária: testa quais fontes de preço (EUA, China) e câmbio respondem a partir do GitHub Actions."""
import json, re, sys, time, urllib.parse, urllib.request

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'


def get(url, n=600):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'en-US,en;q=0.9'}), timeout=60)
        corpo = r.read().decode('utf-8', 'replace')
        return r.status, corpo
    except Exception as e:  # noqa: BLE001
        return getattr(e, 'code', 'ERR'), str(e)


def cdx(params):
    q = urllib.parse.urlencode(params, doseq=True)
    st, corpo = get('https://web.archive.org/cdx/search/cdx?' + q)
    try:
        return json.loads(corpo)
    except Exception:  # noqa: BLE001
        print('   cdx falhou', st, corpo[:200])
        return []


def precos(corpo):
    achados = {}
    for nome, pad in [('schema', r'"price"\s*:\s*"?([\d.,]+)'), ('lowPrice', r'"lowPrice"\s*:\s*"?([\d.,]+)'),
                      ('FinalPrice', r'"FinalPrice"\s*:\s*"?([\d.,]+)'), ('priceToPay', r'a-offscreen">\$([\d.,]+)'),
                      ('salePrice', r'"salePrice"\s*:\s*"?([\d.,]+)'), ('formatedActivityPrice', r'"formatedActivityPrice"\s*:\s*"([^"]+)"'),
                      ('formatedAmount', r'"formatedAmount"\s*:\s*"([^"]+)"'), ('minPrice', r'"minPrice"\s*:\s*"?([\d.,]+)'),
                      ('meta', r'itemprop="price"[^>]*content="([\d.,]+)"'), ('availability', r'"availability"\s*:\s*"([^"]+)"')]:
        v = re.findall(pad, corpo)
        if v:
            achados[nome] = v[:4]
    return achados


def secao(t):
    print('\n=====', t, flush=True)


secao('Câmbio PTAX (BCB)')
st, c = get("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoDolarPeriodo(dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)?@dataInicial='12-01-2022'&@dataFinalCotacao='12-06-2022'&$format=json")
print(st, c[:300])
st, c = get('https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json&dataInicial=01/12/2022&dataFinal=06/12/2022')
print(st, c[:300])

for nome, url, filtro in [
    ('Newegg', 'www.newegg.com/', r'original:.*(ddr4|ddr5).*'),
    ('Amazon', 'www.amazon.com/', r'original:.*(DDR4|DDR5|ddr4|ddr5).*dp/.*'),
    ('AliExpress item', 'www.aliexpress.com/item/', None),
    ('AliExpress us item', 'www.aliexpress.us/item/', None),
    ('AliExpress busca', 'www.aliexpress.com/w/wholesale-ddr', None),
    ('AliExpress busca us', 'www.aliexpress.us/w/wholesale-ddr', None),
    ('pt.aliexpress busca', 'pt.aliexpress.com/w/wholesale-ddr', None),
    ('Microcenter', 'www.microcenter.com/product/', r'original:.*(ddr4|ddr5).*'),
    ('BestBuy', 'www.bestbuy.com/site/', r'original:.*(ddr4|ddr5).*'),
    ('camelcamelcamel', 'camelcamelcamel.com/product/', None),
]:
    secao(f'CDX {nome}')
    params = {'url': url, 'matchType': 'prefix', 'output': 'json', 'from': '2022', 'fl': 'original,timestamp,statuscode',
              'filter': ['statuscode:200'] + ([filtro] if filtro else []), 'limit': '3000', 'collapse': 'urlkey'}
    linhas = cdx(params)
    print(len(linhas) - 1 if linhas else 0, 'endereços distintos (limite 3000)')
    for l in linhas[1:6]:
        print('  ', l)
    amostra = [l for l in linhas[1:] if re.search(r'ddr[45]', l[0], re.I)][:3] or linhas[1:3]
    for orig, ts, _ in amostra:
        st, c = get(f'https://web.archive.org/web/{ts}id_/{orig}')
        print('   cópia', ts, st, len(c), precos(c))
        time.sleep(1)

secao('Páginas ao vivo')
for nome, url in [
    ('Newegg busca', 'https://www.newegg.com/p/pl?d=ddr5+32gb+6000'),
    ('Newegg produto', 'https://www.newegg.com/p/N82E16820236921'),
    ('Amazon busca', 'https://www.amazon.com/s?k=ddr5+32gb+6000'),
    ('AliExpress busca', 'https://www.aliexpress.us/w/wholesale-ddr5-32gb.html'),
    ('AliExpress busca BR', 'https://pt.aliexpress.com/w/wholesale-ddr5-32gb.html'),
    ('Microcenter', 'https://www.microcenter.com/search/search_results.aspx?N=4294966965&NTK=all&sortby=match'),
    ('BestBuy', 'https://www.bestbuy.com/site/searchpage.jsp?st=ddr5+32gb'),
    ('PCPartPicker', 'https://pcpartpicker.com/trends/price/memory/'),
    ('camelcamelcamel', 'https://camelcamelcamel.com/search?sq=ddr5+32gb'),
]:
    st, c = get(url)
    print(nome, st, len(c), precos(c), re.sub(r'\s+', ' ', c[:150]))
    time.sleep(2)
