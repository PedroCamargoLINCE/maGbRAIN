"""Preço da memória RAM na China (AliExpress) e nos EUA (Newegg, Micro Center), em reais. REP-0026.

Partes (todas só com a biblioteca padrão; rodam no GitHub Actions, que alcança os sites):
  cambio     PTAX de venda do dólar, dia a dia, desde 2022 (API SGS do Banco Central, série 1).
  aliexpress leitura do dia: busca pública do AliExpress (preço em US$, entrega no Brasil).
  arquivo    histórico: cópias antigas das páginas de produto guardadas no Arquivo da Internet
             (Newegg e Micro Center; itens do AliExpress vistos na busca, quando houver cópia).
  calcular   custo em R$ de cada leitura: importado (impostos da época, ver impostos.py) e,
             para os EUA, comprado lá e trazido na bagagem; grava custos.csv e indice.csv.

Saída em app/dados/internacional/. Cada linha guarda a fonte (e o link da cópia, no histórico).
Uso: python internacional.py [cambio] [aliexpress] [arquivo] [calcular] [--minutos 30] [--desde 2022-12]
Sem argumentos roda tudo. Nenhum preço é estimado: o que não foi lido fica de fora.
"""
import argparse, csv, datetime as dt, json, os, re, statistics, sys, time, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import impostos  # noqa: E402
from coletar import classificar as _classificar_br  # noqa: E402

DADOS = Path(__file__).resolve().parents[1] / 'app' / 'dados' / 'internacional'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
CDX = 'https://web.archive.org/cdx/search/cdx?'
# O AliExpress tem dois números para o mesmo anúncio: o do site .com (1005...) e o do .us (3256...).
DESLOCAMENTO_US = 2251799813685248
BUSCAS_ALI = ['ddr4-16gb-3200', 'ddr4-32gb-3200', 'ddr5-16gb-5600', 'ddr5-32gb-6000', 'ddr5-64gb-6000']
LOJAS_EUA = {
    # Newegg: endereços curtos da categoria de memória (N82E16820...); o título vem da própria página.
    'Newegg': {'url': 'www.newegg.com/p/N82E16820', 'filtro': r'original:.*/p/N82E16820[0-9]+$', 'titulo_na_pagina': True},
    'Micro Center': {'url': 'www.microcenter.com/product/', 'filtro': r'original:.*(ddr4|ddr5).*desktop-memory.*'},
}
FORA = re.compile(r'laptop|notebook|so-?dimm|sodimm|server|servidor|ecc|rdimm|registered|\bddr3\b|\bimac\b|\bcamm', re.I)
NAO_E_ECC = re.compile(r'non[- ]?ecc|unbuffered|udimm', re.I)
CAMPOS_PRECOS = ['data', 'origem', 'loja', 'id', 'titulo', 'tipo', 'gb', 'preco_usd', 'fonte', 'copia']


# ------------------------------------------------------------------ rede
def baixar(url, prazo=45, limite=6_000_000, lingua='en-US,en;q=0.9', tentativas=4):
    """Texto da página ou None. Prazo é o tempo total (não só por pacote); páginas enormes são cortadas.

    O Arquivo da Internet responde 429/503 quando recebe pedidos demais: espera cada vez mais e tenta de novo."""
    for i in range(tentativas):
        inicio = time.monotonic()
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': lingua})
            with urllib.request.urlopen(req, timeout=min(prazo, 30)) as r:
                partes, total = [], 0
                while True:
                    bloco = r.read(65536)
                    if not bloco:
                        break
                    partes.append(bloco); total += len(bloco)
                    if total > limite or time.monotonic() - inicio > prazo:
                        break
                return b''.join(partes).decode('utf-8', 'replace')
        except Exception as erro:  # noqa: BLE001
            codigo = getattr(erro, 'code', None)
            ultima = i == tentativas - 1 or codigo in (403, 404, 410)
            print(f'  falhou {url[:110]}: {str(erro)[:80]}' + ('' if ultima else f'; nova tentativa em {20 * 2 ** i}s'), file=sys.stderr)
            if ultima:
                return None
            time.sleep(20 * 2 ** i)


def cdx(params, prazo=60):
    texto = baixar(CDX + urllib.parse.urlencode(params, doseq=True), prazo=prazo, limite=20_000_000)
    try:
        linhas = json.loads(texto or '[]')
    except ValueError:
        return []
    if not linhas:
        return []
    cab, *resto = linhas
    return [dict(zip(cab, l)) for l in resto]


# ------------------------------------------------------------------ arquivos
def ler_csv(nome):
    p = DADOS / nome
    if not p.exists():
        return []
    with p.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def gravar_csv(nome, campos, linhas):
    DADOS.mkdir(parents=True, exist_ok=True)
    with (DADOS / nome).open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction='ignore', lineterminator='\n')
        w.writeheader(); w.writerows(linhas)


def classificar(titulo):
    """Tipo e capacidade a partir do título em inglês. None se não for um pente de desktop com capacidade clara.

    Anúncios do AliExpress costumam listar várias capacidades no mesmo título ("16gb 32gb 64gb"), e o preço
    mostrado é o da variação mais barata: sem saber qual é, o anúncio fica de fora."""
    titulo = NAO_E_ECC.sub(' ', titulo).replace('×', 'x')
    titulo = re.sub(r'(\d+)\s*-?\s*PK\b', r'\1', titulo, flags=re.I)  # Best Buy: "(2PK x 16GB)"
    if FORA.search(titulo):
        return None
    if re.search(r'\d+\s*/\s*\d+\s*(?:/\s*\d+\s*)?GB', titulo, re.I):
        return None  # "8/16/32GB": várias capacidades
    # "8G 16G 32GB" também conta: o AliExpress escreve as capacidades com e sem o B.
    capacidades = {int(g) for g in re.findall(r'(?<![\dx×*])(\d+)\s*GB?\b', titulo, re.I)}
    kit = re.search(r'(\d+)\s*[x×*]\s*(\d+)\s*GB', titulo, re.I)
    permitidas = {int(kit.group(1)) * int(kit.group(2)), int(kit.group(2))} if kit else set(list(capacidades)[:1])
    if not capacidades and not kit or capacidades - permitidas:
        return None
    info = _classificar_br(titulo)
    if info and info['gb'] not in (4, 8, 16, 24, 32, 48, 64, 96, 128):
        return None
    return info


# ------------------------------------------------------------------ câmbio
def cambio(desde='2022-01-01'):
    hoje = dt.date.today()
    url = ('https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json'
           f'&dataInicial={dt.date.fromisoformat(desde):%d/%m/%Y}&dataFinal={hoje:%d/%m/%Y}')
    texto = baixar(url, prazo=90)
    if not texto:
        print('câmbio: sem resposta do Banco Central'); return
    linhas = [{'data': dt.datetime.strptime(d['data'], '%d/%m/%Y').date().isoformat(), 'ptax_venda': d['valor']}
              for d in json.loads(texto)]
    gravar_csv('cambio.csv', ['data', 'ptax_venda'], linhas)
    print(f'câmbio: {len(linhas)} dias, último {linhas[-1]}')


def tabela_cambio():
    return sorted((l['data'], float(l['ptax_venda'])) for l in ler_csv('cambio.csv'))


def ptax_em(tabela, data):
    """PTAX do dia útil mais recente até a data."""
    anterior = None
    for d, v in tabela:
        if d > data:
            break
        anterior = v
    return anterior


# ------------------------------------------------------------------ AliExpress ao vivo
def ler_busca_ali(texto):
    """Itens de uma página de busca do AliExpress: id (.com), título, menor preço em US$."""
    itens = []
    for m in re.finditer(r'"productId"\s*:\s*"(\d{10,})"', texto):
        trecho = texto[m.start():m.start() + 6000]
        titulo = re.search(r'"displayTitle"\s*:\s*"((?:[^"\\]|\\.)*)"', trecho)
        preco = re.search(r'"salePrice"\s*:\s*\{[^{}]*?"currencyCode"\s*:\s*"USD"[^{}]*?"minPrice"\s*:\s*([\d.]+)', trecho)
        if not (titulo and preco):
            continue
        ident = int(m.group(1))
        if ident > DESLOCAMENTO_US:
            ident -= DESLOCAMENTO_US
        itens.append({'id': str(ident), 'titulo': json.loads(f'"{titulo.group(1)}"'), 'preco_usd': float(preco.group(1))})
    return list({i['id']: i for i in itens}.values())


def aliexpress(hoje=None):
    hoje = hoje or dt.date.today().isoformat()
    linhas, vistos = [], {}
    for q in BUSCAS_ALI:
        texto = baixar(f'https://pt.aliexpress.com/w/wholesale-{q}.html', lingua='pt-BR,pt;q=0.9')
        itens = ler_busca_ali(texto or '')
        usados = 0
        for it in itens:
            info = classificar(it['titulo'])
            vistos.setdefault(it['id'], it['titulo'])
            if not info or it['id'] in {l['id'] for l in linhas}:
                continue
            usados += 1
            linhas.append({'data': hoje, 'origem': 'China', 'loja': 'AliExpress', 'id': it['id'], 'titulo': it['titulo'],
                           'tipo': info['tipo'], 'gb': info['gb'], 'preco_usd': it['preco_usd'],
                           'fonte': f'busca do AliExpress ({q})', 'copia': f'https://pt.aliexpress.com/item/{it["id"]}.html'})
        print(f'AliExpress {q}: {len(itens)} anúncios, {usados} com tipo e capacidade claros')
        time.sleep(3)
    antigas = [l for l in ler_csv('precos.csv') if not (l['data'] == hoje and l['fonte'].startswith('busca do AliExpress'))]
    gravar_csv('precos.csv', CAMPOS_PRECOS, sorted(antigas + linhas, key=lambda l: (l['data'], l['origem'], l['id'])))
    # Anúncios vistos ficam guardados para o histórico procurar cópias deles no Arquivo da Internet.
    ali = {l['id']: l['titulo'] for l in ler_csv('anuncios_ali.csv')}
    ali.update(vistos)
    gravar_csv('anuncios_ali.csv', ['id', 'titulo'], [{'id': k, 'titulo': v} for k, v in sorted(ali.items())])


# ------------------------------------------------------------------ Best Buy (API oficial)
BESTBUY = ('https://api.bestbuy.com/v1/products(search={tipo}&search=desktop&search=memory)?format=json&pageSize=100'
           '&page={pagina}&show=sku,name,salePrice,regularPrice,onlineAvailability,url&apiKey={chave}')


def ler_bestbuy(dados):
    """Itens de uma resposta da API de produtos da Best Buy: só os vendidos online, com tipo e capacidade claros."""
    itens = []
    for p in dados.get('products', []):
        info = classificar(p.get('name') or '')
        preco = _num(p.get('salePrice'))
        if info and preco and p.get('onlineAvailability'):
            itens.append({'id': str(p.get('sku')), 'titulo': p['name'], 'tipo': info['tipo'], 'gb': info['gb'],
                          'preco_usd': preco, 'copia': p.get('url') or ''})
    return itens


def bestbuy(hoje=None, chave=None):
    """Preço do dia na Best Buy pela API oficial. Precisa da chave em BESTBUY_API_KEY (segredo do repositório)."""
    chave = chave or os.environ.get('BESTBUY_API_KEY')
    if not chave:
        print('Best Buy: sem BESTBUY_API_KEY, pulando'); return
    hoje = hoje or dt.date.today().isoformat()
    linhas = []
    for tipo in ('ddr4', 'ddr5'):
        for pagina in range(1, 6):
            texto = baixar(BESTBUY.format(tipo=tipo, pagina=pagina, chave=urllib.parse.quote(chave)), tentativas=2)
            if not texto:
                break
            dados = json.loads(texto)
            for it in ler_bestbuy(dados):
                if it['id'] not in {l['id'] for l in linhas}:
                    linhas.append({'data': hoje, 'origem': 'EUA', 'loja': 'Best Buy', 'fonte': 'API da Best Buy', **it})
            if pagina >= int(dados.get('totalPages') or 1):
                break
            time.sleep(1.2)  # a chave gratuita aceita poucos pedidos por segundo
    print(f'Best Buy: {len(linhas)} produtos de memória de desktop à venda online')
    acrescentar_do_dia(hoje, 'API da Best Buy', linhas)


def acrescentar_do_dia(hoje, fonte, linhas):
    """Troca as leituras de hoje desta fonte pelas novas (rodar duas vezes no dia não duplica)."""
    antigas = [l for l in ler_csv('precos.csv') if not (l['data'] == hoje and l['fonte'] == fonte)]
    gravar_csv('precos.csv', CAMPOS_PRECOS, sorted(antigas + linhas, key=lambda l: (l['data'], l['origem'], l['id'])))


# ------------------------------------------------------------------ histórico (Arquivo da Internet)
def _num(v):
    try:
        f = float(str(v).replace('$', '').replace(',', '').strip())
        return f if f > 0 else None
    except (TypeError, ValueError):
        return None


def ler_produto_ld(texto):
    """(nome, preço em US$, em estoque) dos dados estruturados schema.org da página, ou None."""
    for bloco in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', texto, flags=re.S | re.I):
        try:
            dados = json.loads(bloco.strip())
        except ValueError:
            continue
        pilha = dados if isinstance(dados, list) else [dados]
        while pilha:
            d = pilha.pop()
            if isinstance(d, list):
                pilha.extend(d); continue
            if not isinstance(d, dict):
                continue
            pilha.extend(v for k, v in d.items() if k == '@graph')
            if 'Product' not in str(d.get('@type', '')):
                continue
            ofertas = d.get('offers')
            ofertas = ofertas if isinstance(ofertas, list) else [ofertas]
            for o in ofertas:
                if not isinstance(o, dict):
                    continue
                moeda = o.get('priceCurrency', 'USD')
                preco = _num(o.get('price') or o.get('lowPrice'))
                if preco and moeda == 'USD':
                    estoque = bool(re.search(r'InStock|LimitedAvailability|OnlineOnly|InStoreOnly', str(o.get('availability', '')), re.I))
                    return str(d.get('name', '')), preco, estoque
    return ler_newegg_estado(texto)


def ler_newegg_estado(texto):
    """Plano B para a Newegg: título da página + o primeiro "FinalPrice" do estado da página (o do item principal)."""
    titulo = re.search(r'<title>\s*(.*?)\s*(?:-\s*Newegg\.com)?\s*</title>', texto, re.S | re.I)
    preco = re.search(r'"FinalPrice"\s*:\s*"?([\d.]+)', texto)
    if not (titulo and preco and 'newegg' in texto[:200000].lower()):
        return None
    estoque = re.search(r'"Instock"\s*:\s*(true|false)', texto)
    return titulo.group(1).strip(), _num(preco.group(1)), (estoque.group(1) == 'true') if estoque else True


def ler_item_ali(texto):
    """(título, menor preço em US$) de uma cópia antiga de página de item do AliExpress, ou None."""
    titulo = re.search(r'"subject"\s*:\s*"((?:[^"\\]|\\.)*)"', texto) or re.search(r'<title>(.*?)</title>', texto, re.S)
    for pad in [r'"minActivityAmount"\s*:\s*\{[^{}]*?"currency"\s*:\s*"USD"[^{}]*?"value"\s*:\s*([\d.]+)',
                r'"minAmount"\s*:\s*\{[^{}]*?"currency"\s*:\s*"USD"[^{}]*?"value"\s*:\s*([\d.]+)',
                r'"formatedActivityPrice"\s*:\s*"US \$([\d.,]+)',
                r'"formatedPrice"\s*:\s*"US \$([\d.,]+)']:
        m = re.search(pad, texto)
        if m and titulo:
            t = titulo.group(1)
            try:
                t = json.loads(f'"{t}"')
            except ValueError:
                pass
            return re.sub(r'\s*-\s*AliExpress.*$', '', t.strip()), _num(m.group(1))
    return None


def titulo_do_endereco(url):
    caminho = urllib.parse.urlparse(url).path
    pedaco = max(caminho.split('/'), key=len)
    return re.sub(r'[-_()]+', ' ', urllib.parse.unquote(pedaco))


def produtos_eua(loja, desde):
    conf = LOJAS_EUA[loja]
    linhas = cdx({'url': conf['url'], 'matchType': 'prefix', 'output': 'json', 'from': desde.replace('-', ''),
                  'filter': ['statuscode:200', conf['filtro']], 'fl': 'original,timestamp', 'limit': '20000'}, prazo=180)
    contagem = {}
    for l in linhas:
        u = l['original'].split('?')[0].split('#')[0]
        if not conf.get('titulo_na_pagina') and not classificar(titulo_do_endereco(u).replace(' x ', 'x')):
            continue
        k = re.sub(r'^https?://', '', u).lower().rstrip('/')
        contagem.setdefault(k, {'url': u, 'n': 0, 'loja': loja})['n'] += 1
    print(f'{loja}: {len(linhas)} cópias, {len(contagem)} páginas de memória de desktop')
    return sorted(contagem.values(), key=lambda c: -c['n'])


def copias_mensais(url, desde, ate=None):
    p = {'url': url, 'output': 'json', 'from': desde.replace('-', ''), 'filter': 'statuscode:200',
         'collapse': 'timestamp:6', 'fl': 'timestamp,original'}
    if ate:
        p['to'] = ate
    return cdx(p)


def arquivo(desde, minutos, max_paginas=80, pausa=3):
    fim = time.monotonic() + minutos * 60
    existentes = ler_csv('precos.csv')
    lidas = {l['copia'] for l in existentes}
    tentadas = {l['copia'] for l in ler_csv('copias_sem_preco.csv')}
    novas, sem_preco = [], []

    def ler_copia(origem, loja, ident, ts, original, leitor):
        copia = f'https://web.archive.org/web/{ts}/{original}'
        if copia in lidas or copia in tentadas:
            return
        texto = baixar(f'https://web.archive.org/web/{ts}id_/{original}')
        time.sleep(pausa)
        lido = leitor(texto or '')
        if texto is None:
            return  # falha de rede: tenta de novo na próxima rodada
        if not lido:
            sem_preco.append({'copia': copia, 'motivo': 'sem preço legível'}); return
        titulo, preco, estoque = lido if len(lido) == 3 else (*lido, True)
        info = classificar(titulo)
        if not info or not estoque:
            sem_preco.append({'copia': copia, 'motivo': 'fora de estoque' if info else f'não é memória de desktop: {titulo[:80]}'}); return
        novas.append({'data': f'{ts[:4]}-{ts[4:6]}-{ts[6:8]}', 'origem': origem, 'loja': loja, 'id': ident, 'titulo': titulo,
                      'tipo': info['tipo'], 'gb': info['gb'], 'preco_usd': preco, 'fonte': 'Arquivo da Internet', 'copia': copia})

    # EUA primeiro (páginas com mais cópias = séries mais longas), alternando as lojas, com 65% do tempo;
    # o resto vai para os anúncios do AliExpress vistos na busca, nas duas versões de endereço.
    filas = {loja: produtos_eua(loja, desde)[:max_paginas] for loja in LOJAS_EUA}
    fim_eua = time.monotonic() + minutos * 60 * 0.65
    while time.monotonic() < fim_eua and any(filas.values()):
        for loja, fila in filas.items():
            if not fila or time.monotonic() > fim_eua:
                continue
            p = fila.pop(0)
            for c in copias_mensais(p['url'], desde):
                if time.monotonic() > fim_eua:
                    break
                ler_copia('EUA', loja, re.sub(r'^https?://', '', p['url']), c['timestamp'], c['original'], ler_produto_ld)
    for ident in [l['id'] for l in ler_csv('anuncios_ali.csv')]:
        if time.monotonic() > fim:
            break
        for url in [f'www.aliexpress.com/item/{ident}.html', f'www.aliexpress.us/item/{int(ident) + DESLOCAMENTO_US}.html']:
            # As páginas de item de 2026 já não trazem o preço no HTML (montado no navegador): só cópias até 2025.
            for c in copias_mensais(url, desde, ate='2025'):
                if time.monotonic() > fim:
                    break
                ler_copia('China', 'AliExpress', ident, c['timestamp'], c['original'], ler_item_ali)
            time.sleep(pausa)
    gravar_csv('precos.csv', CAMPOS_PRECOS, sorted(existentes + novas, key=lambda l: (l['data'], l['origem'], l['id'])))
    antigas = [l for l in ler_csv('copias_sem_preco.csv') if l['motivo'] != 'falha ao baixar']
    gravar_csv('copias_sem_preco.csv', ['copia', 'motivo'], antigas + sem_preco)
    print(f'arquivo: {len(novas)} preços novos, {len(sem_preco)} cópias sem preço aproveitável')


# ------------------------------------------------------------------ custos em reais
def calcular():
    tabela = tabela_cambio()
    if not tabela:
        print('calcular: falta cambio.csv'); return
    custos = []
    for l in ler_csv('precos.csv'):
        if not classificar(l['titulo']):
            continue  # leitura antiga que o leitor atual de títulos descarta
        ptax = ptax_em(tabela, l['data'])
        if ptax is None:
            continue
        preco, gb = float(l['preco_usd']), int(l['gb'])
        # AliExpress cobra em reais (sem IOF) e é certificado no Remessa Conforme desde ago/2023.
        # Newegg e Micro Center cobram em dólar no cartão (IOF) e não são certificados.
        china = l['origem'] == 'China'
        imp = impostos.importado(preco, ptax, l['data'], certificada=china, cobra_em_usd=not china)
        linha = {**l, 'ptax': ptax, 'regra': imp['regra'], 'ii_brl': imp['ii_brl'], 'icms_brl': imp['icms_brl'],
                 'importado_brl': imp['total_brl'], 'importado_por_gb': round(imp['total_brl'] / gb, 2)}
        if not china:
            for cen in impostos.SALES_TAX:
                linha[f'eua_{cen}_brl'] = impostos.nos_eua(preco, ptax, l['data'], cen)['total_brl']
            linha['eua_por_gb'] = round(linha['eua_orlando_brl'] / gb, 2)
        custos.append(linha)
    campos = CAMPOS_PRECOS + ['ptax', 'regra', 'ii_brl', 'icms_brl', 'importado_brl', 'importado_por_gb',
                              'eua_sem_sales_tax_brl', 'eua_orlando_brl', 'eua_por_gb']
    gravar_csv('custos.csv', campos, custos)
    gravar_csv('indice.csv', ['mes', 'origem', 'tipo', 'cenario', 'n', 'mediana_por_gb', 'mediana_usd_por_gb'], indice(custos))
    # Exemplo para a página: um pente de US$ 40 e um kit de US$ 80, na PTAX do primeiro dia de cada época.
    exemplos = []
    for r in impostos.REGRAS:
        d = max(r['inicio'], tabela[0][0])
        ptax = ptax_em(tabela, d) or tabela[0][1]
        for preco in (40, 80):
            exemplos.append({'inicio': r['inicio'], 'preco_usd': preco, 'ptax': ptax,
                             'china': impostos.importado(preco, ptax, r['inicio'], certificada=True),
                             'eua': impostos.importado(preco, ptax, r['inicio'], certificada=False, cobra_em_usd=True)})
    regras = {'regras': impostos.REGRAS, 'exemplos': exemplos, 'iof': impostos.ERAS_IOF, 'sales_tax': impostos.SALES_TAX,
              'cota_bagagem_usd': impostos.COTA_BAGAGEM_USD, 'uf': impostos.UF_PADRAO,
              'atualizado': dt.date.today().isoformat(), 'ptax_ultimo': tabela[-1]}
    (DADOS / 'regras.json').write_text(json.dumps(regras, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'calcular: {len(custos)} leituras em reais')


def indice(custos, minimo=3):
    """Mediana mensal de R$/GB por origem, tipo e cenário (só com pelo menos `minimo` produtos no mês).

    Cada produto conta uma vez por mês (a última leitura do mês)."""
    ultima = {}
    for c in custos:
        k = (c['data'][:7], c['origem'], c['loja'], c['id'])
        if k not in ultima or c['data'] > ultima[k]['data']:
            ultima[k] = c
    grupos = {}
    for c in ultima.values():
        cenarios = [('importado', c['importado_por_gb'])]
        if c['origem'] == 'EUA':
            cenarios.append(('comprado nos EUA', c['eua_por_gb']))
        for cen, v in cenarios:
            grupos.setdefault((c['data'][:7], c['origem'], c['tipo'], cen), []).append(
                (float(v), float(c['preco_usd']) / int(c['gb'])))
    saida = []
    for (mes, origem, tipo, cen), vals in sorted(grupos.items()):
        if len(vals) < minimo:
            continue
        saida.append({'mes': mes, 'origem': origem, 'tipo': tipo, 'cenario': cen, 'n': len(vals),
                      'mediana_por_gb': round(statistics.median(v for v, _ in vals), 2),
                      'mediana_usd_por_gb': round(statistics.median(u for _, u in vals), 3)})
    return saida


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('partes', nargs='*', default=['cambio', 'aliexpress', 'bestbuy', 'arquivo', 'calcular'])
    ap.add_argument('--desde', default='2022-12', help='mês inicial do histórico (AAAA-MM)')
    ap.add_argument('--minutos', type=float, default=30, help='tempo máximo para o histórico')
    ap.add_argument('--max-paginas', type=int, default=80, help='páginas por loja americana')
    a = ap.parse_args(argv)
    if 'cambio' in a.partes:
        cambio(a.desde + '-01' if len(a.desde) == 7 else a.desde)
    if 'aliexpress' in a.partes:
        aliexpress()
    if 'bestbuy' in a.partes:
        bestbuy()
    if 'arquivo' in a.partes:
        arquivo(a.desde, a.minutos, a.max_paginas)
    if 'calcular' in a.partes:
        calcular()


if __name__ == '__main__':
    main()
