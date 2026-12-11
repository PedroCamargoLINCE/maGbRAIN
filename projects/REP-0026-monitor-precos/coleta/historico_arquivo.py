"""Histórico de preços de memória RAM a partir do Arquivo da Internet (Wayback Machine). REP-0026.

As lojas não publicam histórico, mas o Arquivo da Internet guarda cópias antigas das páginas
de produto. Este script:
1. descobre páginas de memória RAM arquivadas da KaBuM, Pichau e Terabyte;
2. pega até uma cópia por mês de cada página, desde --desde (padrão: dois anos atrás);
3. lê o preço da própria página (dados estruturados schema.org ou o JSON da loja);
4. grava cada leitura em app/dados/arquivo.csv e o índice mensal em app/dados/indice_arquivo.csv.

Só biblioteca padrão. Pode ser interrompido e retomado: cópias já lidas não são baixadas de novo.
Uso: python historico_arquivo.py [--desde 2024-11] [--max-produtos 60] [--paralelo 4] [--minutos 300]
"""
import argparse, csv, datetime as dt, json, re, statistics, sys, time, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from coletar import classificar, ler_csv, gravar_csv, quartis, DADOS, UA  # noqa: E402

CDX = 'https://web.archive.org/cdx/search/cdx?'
LOJAS = {
    'KaBuM': {'url': 'www.kabum.com.br/produto/', 'filtro': r'original:.*memoria.*ddr[45].*'},
    'Pichau': {'url': 'www.pichau.com.br/memoria', 'filtro': r'original:.*ddr[45].*'},
    'Terabyte': {'url': 'www.terabyteshop.com.br/produto/', 'filtro': r'original:.*memoria.*ddr[45].*'},
}
CAMPOS = ['data', 'loja', 'url', 'titulo', 'tipo', 'gb', 'preco', 'disponivel', 'metodo', 'copia']
# Endereços com "memoria" e "ddr4" que não são pentes de memória (PCs montados, kits com placa-mãe).
NAO_MEMORIA = re.compile(r'computador|kit upgrade|placa mae|processador|pc gamer|notebook', re.I)
# schema.org/availability: o que conta como fora de estoque. Loja sem estoque costuma manter o preço antigo na página.
FORA_DE_ESTOQUE = re.compile(r'OutOfStock|SoldOut|Discontinued', re.I)


def e_memoria(titulo):
    return not NAO_MEMORIA.search(titulo)


def baixar(url, tentativas=4, pausa=1.0):
    for i in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as erro:  # noqa: BLE001
            if i == tentativas - 1:
                raise
            espera = pausa * 5 * (i + 1)
            print(f'  falhou ({erro}); nova tentativa em {espera:.0f}s', file=sys.stderr)
            time.sleep(espera)


def cdx(params, pausa):
    texto = baixar(CDX + urllib.parse.urlencode(params, doseq=True), pausa=pausa)
    linhas = json.loads(texto or '[]')
    if not linhas:
        return []
    cab, *resto = linhas
    return [dict(zip(cab, l)) for l in resto]


def titulo_do_endereco(url):
    """Título aproximado a partir do endereço: '.../memoria-kingston-8gb-3200mhz-ddr4' -> 'memoria kingston 8gb 3200mhz ddr4'."""
    caminho = urllib.parse.urlparse(url).path.rstrip('/')
    pedaco = max(caminho.split('/'), key=len)
    return re.sub(r'[-_]+', ' ', urllib.parse.unquote(pedaco))


def chave(url):
    """Mesma página com variações de endereço (barra final, parâmetros, http/https) vira uma chave só."""
    p = urllib.parse.urlparse(url if '://' in url else 'https://' + url)
    caminho = p.path.rstrip('/').lower()
    ident = re.match(r'/produto/(\d+)', caminho)
    return p.netloc.lower().removeprefix('www.') + (f'/produto/{ident.group(1)}' if ident else caminho)


def descobrir(loja, desde, limite, pausa):
    conf = LOJAS[loja]
    linhas = cdx({'url': conf['url'], 'matchType': 'prefix', 'output': 'json', 'from': desde.replace('-', ''),
                  'filter': ['statuscode:200', conf['filtro']], 'fl': 'original,timestamp',
                  'limit': '20000'}, pausa)
    contagem = {}
    for l in linhas:
        k = chave(l['original'])
        titulo = titulo_do_endereco(l['original'])
        info = classificar(titulo)
        if not info or not e_memoria(titulo):
            continue
        c = contagem.setdefault(k, {'url': l['original'], 'n': 0, **info})
        c['n'] += 1
    # As páginas com mais cópias primeiro: são os produtos populares e dão séries mais longas.
    return sorted(contagem.values(), key=lambda c: -c['n'])[:limite]


def copias_mensais(url, desde, pausa):
    return cdx({'url': url, 'output': 'json', 'from': desde.replace('-', ''), 'filter': 'statuscode:200',
                'collapse': 'timestamp:6', 'fl': 'timestamp,original'}, pausa)


def _num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v) if v > 0 else None
    s = str(v).strip().replace('R$', '').strip()
    if re.fullmatch(r'\d{1,3}(\.\d{3})*,\d{2}', s):
        s = s.replace('.', '').replace(',', '.')
    try:
        f = float(s)
        return f if f > 0 else None
    except ValueError:
        return None


def ler_preco(html_texto):
    """(menor preço à vista, como foi lido, disponível) ou None se não achar preço.

    disponível: '1' em estoque, '0' fora de estoque, '?' a página não diz."""
    preco = _ler_valor(html_texto)
    return (*preco, ler_disponivel(html_texto)) if preco else None


def ler_disponivel(html_texto):
    marcas = re.findall(r'"availability"\s*:\s*"([^"]+)"', html_texto)
    if marcas:
        return '1' if any(re.search(r'InStock|LimitedAvailability|OnlineOnly', m, re.I) for m in marcas) else (
            '0' if any(FORA_DE_ESTOQUE.search(m) for m in marcas) else '?')
    m = re.search(r'"available"\s*:\s*(true|false)', html_texto)
    if m:
        return '1' if m.group(1) == 'true' else '0'
    return '?'


def _ler_valor(html_texto):
    # 1. Dados estruturados schema.org (o mais estável entre lojas e anos).
    for bloco in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html_texto, flags=re.S | re.I):
        try:
            dados = json.loads(bloco.strip())
        except ValueError:
            continue
        pilha = dados if isinstance(dados, list) else [dados]
        precos = []
        while pilha:
            d = pilha.pop()
            if isinstance(d, list):
                pilha.extend(d)
            elif isinstance(d, dict):
                if d.get('@type') in ('Offer', 'AggregateOffer') or 'price' in d or 'lowPrice' in d:
                    for k in ('lowPrice', 'price'):
                        v = _num(d.get(k))
                        if v:
                            precos.append(v)
                pilha.extend(v for v in d.values() if isinstance(v, (dict, list)))
        if precos:
            return min(precos), 'schema.org'
    # 2. JSON da loja embutido na página (KaBuM e outras usam esses nomes).
    for campo in ('priceWithDiscount', 'price_with_discount', 'pixPrice', 'priceInCash'):
        achados = [_num(v) for v in re.findall(r'"%s"\s*:\s*"?([\d.,]+)' % campo, html_texto)]
        achados = [a for a in achados if a]
        if achados:
            return min(achados), campo
    # 3. Meta tag de preço.
    m = re.search(r'<meta[^>]+(?:product:price:amount|itemprop="price")[^>]+content="([\d.,]+)"', html_texto, re.I)
    if m and _num(m.group(1)):
        return _num(m.group(1)), 'meta'
    return None


def indice_mensal(linhas):
    """Por mês e tipo: mediana de R$/GB, usando a última leitura do mês de cada página."""
    ultima = {}
    for l in linhas:
        if l.get('disponivel') == '0' or not e_memoria(l.get('titulo', '')):
            continue  # fora de estoque: a página mostra preço velho
        mes = l['data'][:7]
        k = (mes, chave(l['url']))
        if k not in ultima or l['data'] > ultima[k]['data']:
            ultima[k] = l
    grupos = {}
    for (mes, _), l in ultima.items():
        for gb in ('todas', int(l['gb'])):
            grupos.setdefault((mes, l['tipo'], gb), []).append(l)
    saida = []
    for (mes, tipo, gb), g in sorted(grupos.items(), key=lambda x: (x[0][0], x[0][1], str(x[0][2]))):
        if len(g) < 3:  # mediana de menos de 3 produtos não diz muito
            continue
        precos = [float(l['preco']) for l in g]
        por_gb = [float(l['preco']) / int(l['gb']) for l in g]
        p25, p75 = quartis(precos)
        saida.append({'data': mes + '-15', 'tipo': tipo, 'gb': gb, 'n': len(g), 'mediana': round(statistics.median(precos), 2),
                      'p25': round(p25, 2), 'p75': round(p75, 2), 'mediana_por_gb': round(statistics.median(por_gb), 2),
                      'fonte': 'Arquivo da Internet e Common Crawl (cópias de páginas da KaBuM, Pichau e Terabyte)'})
    return saida


def salvar(linhas):
    linhas[:] = [l for l in linhas if e_memoria(l['titulo'])]
    gravar_csv(DADOS / 'arquivo.csv', sorted(linhas, key=lambda l: (l['data'], l['loja'], l['url'])), CAMPOS)
    indice = indice_mensal(linhas)
    gravar_csv(DADOS / 'indice_arquivo.csv', indice, ['data', 'tipo', 'gb', 'n', 'mediana', 'p25', 'p75', 'mediana_por_gb', 'fonte'])
    return indice


def ler_copia(loja, p, c, pausa):
    """Baixa uma cópia e devolve a linha do CSV, None se a página não mostra preço, ou a exceção."""
    marca = f'https://web.archive.org/web/{c["timestamp"]}/{c["original"]}'
    copia = f'https://web.archive.org/web/{c["timestamp"]}id_/{c["original"]}'  # id_: página crua, sem a barra do Arquivo
    time.sleep(pausa)
    lido = ler_preco(baixar(copia, tentativas=3, pausa=pausa))
    if not lido:
        return marca, None
    ts = c['timestamp']
    return marca, {'data': f'{ts[:4]}-{ts[4:6]}-{ts[6:8]}', 'loja': loja, 'url': p['url'],
                   'titulo': titulo_do_endereco(p['url']), 'tipo': p['tipo'], 'gb': p['gb'],
                   'preco': f'{lido[0]:.2f}', 'disponivel': lido[2], 'metodo': lido[1], 'copia': marca}


def revisar(linhas, paralelo, pausa, fim):
    """Relê as cópias gravadas antes da coluna 'disponivel' existir, para preenchê-la."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    faltam = [l for l in linhas if not l.get('disponivel')]
    if not faltam:
        return
    print(f'Revisando {len(faltam)} leituras antigas para saber se o produto estava em estoque', flush=True)

    def uma(l):
        time.sleep(pausa)
        crua = re.sub(r'/web/(\d+)/', r'/web/\1id_/', l['copia'], count=1)
        return l, ler_preco(baixar(crua, tentativas=3, pausa=pausa))
    with ThreadPoolExecutor(max_workers=max(1, paralelo)) as pool:
        for i, t in enumerate(as_completed([pool.submit(uma, l) for l in faltam]), 1):
            try:
                l, lido = t.result()
            except Exception as erro:  # noqa: BLE001
                print(f'  revisão falhou ({erro})', file=sys.stderr)
                continue
            l['disponivel'] = lido[2] if lido else '?'
            if i % 50 == 0:
                print(f'  {i}/{len(faltam)} revisadas', flush=True)
                salvar(linhas)
            if fim and time.time() > fim:
                break
    salvar(linhas)


def main():
    from concurrent.futures import ThreadPoolExecutor, as_completed
    hoje = dt.date.today()
    ap = argparse.ArgumentParser()
    ap.add_argument('--desde', default=f'{hoje.year - 2}-{hoje.month:02d}')
    ap.add_argument('--max-produtos', type=int, default=60, help='por loja e por janela')
    ap.add_argument('--lojas', default=','.join(LOJAS))
    ap.add_argument('--pausa', type=float, default=1.0, help='segundos entre pedidos de cada linha de execução')
    ap.add_argument('--paralelo', type=int, default=4, help='cópias baixadas ao mesmo tempo')
    ap.add_argument('--minutos', type=float, default=0, help='para sozinho depois desse tempo (0 = sem limite)')
    args = ap.parse_args()
    fim = time.time() + args.minutos * 60 if args.minutos else None
    DADOS.mkdir(parents=True, exist_ok=True)
    linhas = ler_csv(DADOS / 'arquivo.csv')
    sem_preco_path = DADOS / 'arquivo_sem_preco.txt'  # cópias já abertas que não mostravam preço
    sem_preco = set(sem_preco_path.read_text(encoding='utf-8').split()) if sem_preco_path.exists() else set()
    revisar(linhas, args.paralelo, args.pausa, fim)
    lidas = {l['copia'] for l in linhas} | sem_preco
    novas = 0
    # Primeiro os últimos seis meses (o que mais importa para "baixou agora?"), depois o período todo.
    recente = (hoje.replace(day=1) - dt.timedelta(days=170)).strftime('%Y-%m')
    janelas = [recente, args.desde] if recente > args.desde else [args.desde]
    vistos = set()
    with ThreadPoolExecutor(max_workers=max(1, args.paralelo)) as pool:
        for janela in janelas:
            for loja in args.lojas.split(','):
                if fim and time.time() > fim:
                    break
                try:
                    produtos = descobrir(loja, janela, args.max_produtos, args.pausa)
                except Exception as erro:  # noqa: BLE001
                    print(f'{loja}: não consegui listar as páginas arquivadas desde {janela} ({erro})', file=sys.stderr)
                    continue
                print(f'{loja}: {len(produtos)} páginas de memória com cópias desde {janela}', flush=True)
                for p in produtos:
                    if fim and time.time() > fim:
                        print('Tempo esgotado; o próximo run continua de onde parou.', flush=True)
                        break
                    if chave(p['url']) in vistos:
                        continue
                    vistos.add(chave(p['url']))
                    try:
                        copias = copias_mensais(p['url'], args.desde, args.pausa)
                    except Exception as erro:  # noqa: BLE001
                        print(f'  {p["url"]}: lista de cópias falhou ({erro})', file=sys.stderr)
                        continue
                    pendentes = [c for c in sorted(copias, key=lambda c: c['timestamp'], reverse=True)
                                 if f'https://web.archive.org/web/{c["timestamp"]}/{c["original"]}' not in lidas]
                    tarefas = [pool.submit(ler_copia, loja, p, c, args.pausa) for c in pendentes]
                    for t in as_completed(tarefas):
                        try:
                            marca, linha = t.result()
                        except Exception as erro:  # noqa: BLE001
                            print(f'  cópia falhou ({erro})', file=sys.stderr)
                            continue
                        lidas.add(marca)
                        if linha:
                            linhas.append(linha)
                            novas += 1
                        else:
                            sem_preco.add(marca)
                    sem_preco_path.write_text('\n'.join(sorted(sem_preco)) + '\n', encoding='utf-8')
                    salvar(linhas)  # grava a cada produto: dá para interromper e retomar
                    print(f'  {p["url"]}: {len(copias)} cópias mensais, {len(pendentes)} novas; {novas} leituras novas no total', flush=True)
    indice = salvar(linhas)
    print(f'Pronto: {len(linhas)} leituras ({novas} novas), {len(indice)} linhas no índice mensal.')


if __name__ == '__main__':
    main()
