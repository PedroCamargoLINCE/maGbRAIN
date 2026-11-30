"""Coletor diário do monitor de preços de peças (REP-0026). Só biblioteca padrão.

Lê duas fontes públicas e acrescenta o resultado em app/dados/:
- KaBuM: catálogo de memória RAM (API pública do site). Guarda o preço de cada
  produto (só quando muda) e o índice do dia: mediana de R$ e de R$/GB por segmento.
- TrendForce (DRAMeXchange): preço spot dos chips de DRAM, em US$.

Uso: python coletar.py [--data AAAA-MM-DD] [--so kabum|trendforce]
Nenhum valor é estimado: se uma fonte falhar, o dia fica sem aquele dado.
"""
import argparse, csv, datetime as dt, html, json, re, statistics, sys, time, urllib.request
from pathlib import Path

DADOS = Path(__file__).resolve().parents[1] / 'app' / 'dados'
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36',
      'Accept': 'application/json, text/html;q=0.9', 'Accept-Language': 'pt-BR,pt;q=0.9'}
KABUM = ('https://servicespub.prod.api.aws.grupokabum.com.br/catalog/v2/products-by-category/'
         'hardware/memoria-ram?page_number={pagina}&page_size=100&facet_filters=&sort=most_searched')
TRENDFORCE = 'https://www.trendforce.com/price/dram/dram_spot'
# Segmentos do índice: (tipo, capacidade total em GB). "todas" junta todas as capacidades do tipo.
SEGMENTOS = [('DDR4', 8), ('DDR4', 16), ('DDR4', 32), ('DDR5', 16), ('DDR5', 32), ('DDR5', 64)]
FORA = re.compile(r'notebook|so-?dimm|sodimm|servidor|server|ecc|rdimm|registrad|\bddr3\b|\bddr2\b', re.I)


def baixar(url, tentativas=3):
    for i in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as erro:  # noqa: BLE001 - qualquer falha de rede vira nova tentativa
            if i == tentativas - 1:
                raise
            print(f'  falhou ({erro}); tentando de novo', file=sys.stderr)
            time.sleep(5 * (i + 1))


# ---------------------------------------------------------------- KaBuM
def classificar(titulo):
    """Tipo, capacidade total (GB) e velocidade a partir do título. None se não for RAM de desktop."""
    if FORA.search(titulo):
        return None
    tipo = re.search(r'\bDDR([45])\b', titulo, re.I)
    if not tipo:
        return None
    kit = re.search(r'(\d+)\s*x\s*(\d+)\s*GB', titulo, re.I)
    gb = int(kit.group(1)) * int(kit.group(2)) if kit else None
    if gb is None:
        unico = re.search(r'(\d+)\s*GB', titulo, re.I)
        gb = int(unico.group(1)) if unico else None
    if not gb:
        return None
    mhz = re.search(r'(\d{4})\s*(?:MHz|MT/?s)', titulo, re.I)
    return {'tipo': 'DDR' + tipo.group(1), 'gb': gb, 'mhz': int(mhz.group(1)) if mhz else None,
            'kit': f"{kit.group(1)}x{kit.group(2)}GB" if kit else None}


def numero(valor):
    try:
        v = float(valor)
        return v if v > 0 else None
    except (TypeError, ValueError):
        return None


def ler_produto(item):
    a = item.get('attributes', {})
    info = classificar(a.get('title', ''))
    if not info:
        return None
    pix = numero(a.get('price_with_discount')) or numero(a.get('price'))
    oferta = a.get('offer') if isinstance(a.get('offer'), dict) else {}
    preco_oferta = numero(oferta.get('price_with_discount')) or numero(oferta.get('price'))
    return dict(info, id=str(item.get('id')), titulo=a.get('title', '').strip(),
                link='https://www.kabum.com.br/produto/%s/%s' % (item.get('id'), a.get('product_link', '')),
                fabricante=(a.get('manufacturer') or {}).get('name') if isinstance(a.get('manufacturer'), dict) else None,
                marketplace=bool(a.get('is_marketplace')), disponivel=bool(a.get('available')),
                cheio=numero(a.get('price')), pix=pix, oferta=preco_oferta,
                efetivo=min(p for p in (pix, preco_oferta) if p) if (pix or preco_oferta) else None)


def coletar_kabum():
    produtos, pagina, total = [], 1, 1
    while pagina <= total and pagina <= 40:
        dados = json.loads(baixar(KABUM.format(pagina=pagina)))
        total = int((dados.get('meta') or {}).get('total_pages_count') or 1)
        for item in dados.get('data', []):
            p = ler_produto(item)
            if p:
                produtos.append(p)
        pagina += 1
        time.sleep(1.5)
    return produtos


def quartis(valores):
    valores = sorted(valores)
    if len(valores) < 4:
        return valores[0], valores[-1]
    q = statistics.quantiles(valores, n=4)
    return q[0], q[2]


def indice(produtos, data):
    """Mediana dos preços à vista de produtos vendidos pela própria KaBuM e disponíveis."""
    validos = [p for p in produtos if p['disponivel'] and not p['marketplace'] and p['efetivo']]
    linhas = []
    grupos = [(t, 'todas') for t in ('DDR4', 'DDR5')] + SEGMENTOS
    for tipo, gb in grupos:
        g = [p for p in validos if p['tipo'] == tipo and (gb == 'todas' or p['gb'] == gb)]
        if not g:
            continue
        precos = [p['efetivo'] for p in g]
        por_gb = [p['efetivo'] / p['gb'] for p in g]
        p25, p75 = quartis(precos)
        linhas.append({'data': data, 'tipo': tipo, 'gb': gb, 'n': len(g),
                       'mediana': round(statistics.median(precos), 2), 'p25': round(p25, 2), 'p75': round(p75, 2),
                       'mediana_por_gb': round(statistics.median(por_gb), 2), 'fonte': 'coletor'})
    return linhas


def ler_csv(caminho):
    if not caminho.exists():
        return []
    with caminho.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def gravar_csv(caminho, linhas, campos):
    with caminho.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=campos, lineterminator='\n')
        w.writeheader()
        w.writerows(linhas)


def salvar_kabum(produtos, data):
    # Catálogo: um registro por produto já visto.
    cat_path = DADOS / 'produtos.json'
    catalogo = json.loads(cat_path.read_text(encoding='utf-8')) if cat_path.exists() else {}
    for p in produtos:
        reg = catalogo.setdefault(p['id'], {'visto_primeiro': data})
        reg.update({k: p[k] for k in ('titulo', 'tipo', 'gb', 'mhz', 'kit', 'link', 'fabricante', 'marketplace')})
        reg['visto_ultimo'] = data
    cat_path.write_text(json.dumps(dict(sorted(catalogo.items())), ensure_ascii=False, indent=1), encoding='utf-8')

    # Preços: uma linha só quando o preço (ou a disponibilidade) muda, para o arquivo não inchar.
    campos = ['data', 'id', 'pix', 'oferta', 'cheio', 'disponivel', 'fonte']
    precos_path = DADOS / 'precos.csv'
    linhas = [l for l in ler_csv(precos_path) if l['data'] != data]
    ultimo = {}
    for l in linhas:
        ultimo[l['id']] = l
    fmt = lambda v: '' if v is None else f'{v:.2f}'
    for p in produtos:
        nova = {'data': data, 'id': p['id'], 'pix': fmt(p['pix']), 'oferta': fmt(p['oferta']),
                'cheio': fmt(p['cheio']), 'disponivel': '1' if p['disponivel'] else '0', 'fonte': 'coletor'}
        antes = ultimo.get(p['id'])
        if not antes or any(antes[k] != nova[k] for k in ('pix', 'oferta', 'cheio', 'disponivel')):
            linhas.append(nova)
    gravar_csv(precos_path, sorted(linhas, key=lambda l: (l['data'], l['id'])), campos)

    idx_path = DADOS / 'indice.csv'
    campos = ['data', 'tipo', 'gb', 'n', 'mediana', 'p25', 'p75', 'mediana_por_gb', 'fonte']
    linhas = [l for l in ler_csv(idx_path) if l['data'] != data] + indice(produtos, data)
    gravar_csv(idx_path, sorted(linhas, key=lambda l: (l['data'], l['tipo'], str(l['gb']))), campos)


# ---------------------------------------------------------------- TrendForce
def texto(trecho):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', trecho))).strip()


def ler_trendforce(pagina):
    """Linhas da tabela "DRAM Spot Price": item, média da sessão (US$) e variação (%)."""
    linhas = []
    for achado in re.finditer(r'<table', pagina, flags=re.I):
        inicio = achado.start()
        antes = texto(pagina[max(0, inicio - 1500):inicio])
        cauda = antes[-400:]
        # O rótulo da tabela é o título mais próximo antes dela.
        marcas = {k: max((m.end() for m in re.finditer(r, cauda, re.I)), default=-1) for k, r in
                  {'modulo': r'Module Spot', 'spot': r'DRAM Spot Price', 'outra': r'Contract|GDDR|LPDDR|Mobile|NAND|Wafer'}.items()}
        rotulo = max(marcas, key=marcas.get)
        if marcas[rotulo] < 0 or rotulo == 'outra':
            continue
        bloco = pagina[inicio:]
        for tr in re.findall(r'<tr.*?</tr>', bloco.split('</table>')[0], flags=re.I | re.S):
            celulas = [texto(c) for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, flags=re.I | re.S)]
            if len(celulas) < 4 or not celulas[0].upper().startswith('DDR'):
                continue
            nums = [c for c in celulas[1:] if re.search(r'\d', c)]
            variacao = next((c for c in nums if '%' in c), None)
            valores = [c for c in nums if '%' not in c]
            if not valores:
                continue
            media = float(valores[-1].replace(',', ''))
            var = None
            if variacao:
                v = float(re.search(r'-?\d+(?:\.\d+)?', variacao.replace(',', '')).group())
                var = -abs(v) if ('▼' in variacao or '-' in variacao) else v
            linhas.append({'tabela': rotulo, 'item': celulas[0], 'media_usd': media, 'variacao_pct': var})
    return linhas


def salvar_trendforce(linhas, data):
    caminho = DADOS / 'spot.csv'
    campos = ['data', 'tabela', 'item', 'media_usd', 'variacao_pct', 'fonte']
    antigas = [l for l in ler_csv(caminho) if l['data'] != data]
    novas = [dict(l, data=data, fonte='coletor', variacao_pct='' if l['variacao_pct'] is None else l['variacao_pct'])
             for l in linhas]
    gravar_csv(caminho, sorted(antigas + novas, key=lambda l: (l['data'], l['tabela'], l['item'])), campos)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default=dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date().isoformat())
    ap.add_argument('--so', choices=['kabum', 'trendforce'])
    args = ap.parse_args()
    DADOS.mkdir(parents=True, exist_ok=True)
    falhas = 0
    if args.so in (None, 'kabum'):
        try:
            produtos = coletar_kabum()
            if not produtos:
                raise RuntimeError('nenhum produto reconhecido')
            salvar_kabum(produtos, args.data)
            print(f'KaBuM: {len(produtos)} memórias de desktop registradas em {args.data}')
        except Exception as erro:  # noqa: BLE001
            falhas += 1
            print(f'KaBuM falhou: {erro}', file=sys.stderr)
    if args.so in (None, 'trendforce'):
        try:
            linhas = ler_trendforce(baixar(TRENDFORCE))
            if not linhas:
                raise RuntimeError('tabela de spot não encontrada na página')
            salvar_trendforce(linhas, args.data)
            print(f'TrendForce: {len(linhas)} itens de spot em {args.data}')
        except Exception as erro:  # noqa: BLE001
            falhas += 1
            print(f'TrendForce falhou: {erro}', file=sys.stderr)
    (DADOS / 'atualizado.json').write_text(json.dumps({'ultima_coleta': args.data, 'falhas': falhas}), encoding='utf-8')
    return 1 if falhas == 2 else 0


if __name__ == '__main__':
    sys.exit(main())
