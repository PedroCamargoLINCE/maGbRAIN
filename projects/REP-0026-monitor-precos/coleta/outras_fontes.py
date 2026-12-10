"""Outras fontes de histórico de preço para o monitor (REP-0026). Só biblioteca padrão,
menos a parte `pcpartpicker`, que precisa de Pillow e numpy para ler as imagens.

Partes (rode uma ou várias):
  comex         Comex Stat (governo federal): valor e quantidade das importações do Brasil por
                mês e por código NCM, desde 2019. Valor por unidade = quanto o país pagou por
                pente de memória, chip de memória ou placa-mãe. Grava dados/fontes/comex.csv.
  zoom          Zoom (comparador): histórico diário dos últimos 12 meses do menor preço de cada
                produto de dados/fontes/zoom_produtos.csv, pela mesma consulta que a página do
                produto faz. Guarda a mediana de cada mês em zoom_mensal.csv e não apaga meses
                antigos, então a série cresce a cada rodada.
  pcpartpicker  Lê a linha do preço médio nos gráficos PNG que o PCPartPicker mostra em
                /trends/price/<peça>/ (memória, processador, placa de vídeo, armazenamento, fonte e
                monitor; atrás de verificação anti-robô, então uma pessoa salva cada página com
                Ctrl+S, "Página da Web, completa"). Precisa de --pasta, a pasta onde estão as
                páginas salvas. O dia sai do nome do arquivo e o valor do topo do eixo, do próprio
                desenho (rótulos conhecidos em pcpartpicker_rotulos.json). Série diária em
                brutos/pcpartpicker_diario.csv.gz; médias semanais em dados/fontes/pcpartpicker/.
  pangoly       Lê os arquivos JSON do Pangoly (média, mínimo e máximo diários em reais, região
                Brasil, desde jul/2022) que uma pessoa baixou pelo próprio navegador, de
                /en/price-trends/data/ram/<categoria> (ver handoffs/2026-12-10-outras-fontes.md).
                Precisa de --pasta; os arquivos se chamam pangoly-<categoria>*.json (uma
                categoria de memória) ou pangoly-todos*.json (todas as categorias do menu).
                A série diária inteira fica em brutos/pangoly_diario.csv.gz (fora do site); a
                página lê médias semanais, um arquivo por tipo de peça em dados/fontes/pangoly/.
  indice        Junta tudo num índice comparável (média de julho e agosto de 2025 = 100) em
                dados/fontes/indice.csv, que a página lê.

Uso: python outras_fontes.py comex zoom indice
Nenhum valor é estimado: se uma fonte falhar, ela fica com o que já tinha.
"""
import argparse, csv, datetime as dt, gzip, io, json, statistics, sys, time, urllib.parse, urllib.request
from collections import defaultdict
from pathlib import Path

DADOS = Path(__file__).resolve().parents[1] / 'app' / 'dados'
FONTES = DADOS / 'fontes'
BRUTOS = Path(__file__).resolve().parents[1] / 'brutos'
PANGOLY_DIARIO = BRUTOS / 'pangoly_diario.csv.gz'
PCPARTPICKER_DIARIO = BRUTOS / 'pcpartpicker_diario.csv.gz'
CAMPOS_PANGOLY = ['categoria', 'data', 'media', 'minimo', 'maximo']
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36',
      'Accept': 'application/json', 'Accept-Language': 'pt-BR,pt;q=0.9'}
BASE = ('2025-07', '2025-08')  # meses-base do índice (=100): antes da alta, com dado em todas as fontes

NCMS = {
    '84733042': 'Módulos de memória (pente RAM)',
    '85423229': 'Chips de memória (DRAM e outras)',
    '85423221': 'Chips de memória flash',
    '84733041': 'Placas-mãe',
}
COMEX = 'https://api-comexstat.mdic.gov.br/general?filter='
ZOOM = ('https://api-v1.zoom.com.br/restql/run-query/sherlock/product_price_history/1'
        '?tenant=DEFAULT&product_id={id}&period=months&amount=12')


def baixar_json(url, tentativas=3):
    for i in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.loads(r.read().decode('utf-8', 'replace'))
        except Exception as erro:  # noqa: BLE001 - qualquer falha de rede vira nova tentativa
            if i == tentativas - 1:
                raise
            print(f'  falhou ({erro}); tentando de novo', file=sys.stderr)
            time.sleep(5 * (i + 1))


def ler(nome):
    p = FONTES / nome
    return list(csv.DictReader(p.open(encoding='utf-8'))) if p.exists() else []


def gravar(nome, campos, linhas):
    FONTES.mkdir(parents=True, exist_ok=True)
    with (FONTES / nome).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, campos, lineterminator='\n')
        w.writeheader()
        w.writerows(linhas)


# ---------------------------------------------------------------- Comex Stat
def filtro_comex(ncms, ano0, ano1):
    return {'yearStart': str(ano0), 'yearEnd': str(ano1), 'typeForm': 2, 'typeOrder': 1,
            'filterList': [{'id': 'noNcmpt'}], 'filterArray': [{'item': list(ncms), 'idInput': 'noNcmpt'}],
            'detailDatabase': [{'id': 'noNcmpt', 'text': ''}], 'monthDetail': True, 'metricFOB': True,
            'metricKG': True, 'metricStatistic': True, 'monthStart': '01', 'monthEnd': '12',
            'formQueue': 'general', 'langDefault': 'pt'}


def linhas_comex(resposta):
    """Resposta da API -> linhas de comex.csv (só meses com quantidade)."""
    out = []
    for x in resposta['data']['list']:
        fob, qt = int(x['vlFob']), int(x['qtEstat'])
        if x['coNcm'] not in NCMS or qt <= 0:
            continue
        out.append({'mes': f"{x['coAno']}-{x['coMes']}", 'ncm': x['coNcm'], 'descricao': NCMS[x['coNcm']],
                    'valor_fob_usd': fob, 'quantidade': qt, 'usd_por_unidade': round(fob / qt, 2)})
    return out


def comex():
    hoje = dt.date.today()
    resposta = baixar_json(COMEX + urllib.parse.quote(json.dumps(filtro_comex(NCMS, 2019, hoje.year))))
    novas = linhas_comex(resposta)
    if not novas:
        raise SystemExit('Comex Stat respondeu sem linhas; nada gravado.')
    todas = {(l['mes'], l['ncm']): l for l in ler('comex.csv')}
    todas.update({(l['mes'], l['ncm']): l for l in novas})
    gravar('comex.csv', ['mes', 'ncm', 'descricao', 'valor_fob_usd', 'quantidade', 'usd_por_unidade'],
           [todas[k] for k in sorted(todas)])
    print(f'Comex Stat: {len(novas)} meses x NCM lidos, até {max(l["mes"] for l in novas)}')


# ---------------------------------------------------------------- Zoom
def mensal_zoom(ident, dias):
    """[{date, price}] diário -> {mes: (mediana, dias)}."""
    por_mes = defaultdict(list)
    for d in dias:
        if d.get('price'):
            por_mes[d['date'][:7]].append(float(d['price']))
    return {m: (round(statistics.median(v), 2), len(v)) for m, v in por_mes.items()}


def zoom():
    produtos = ler('zoom_produtos.csv')
    antigos = {(l['id'], l['mes']): l for l in ler('zoom_mensal.csv')}
    lidos = 0
    for p in produtos:
        try:
            r = baixar_json(ZOOM.format(id=urllib.parse.quote(p['id'])))['product_price_history']
        except Exception as erro:  # noqa: BLE001
            print(f'  {p["id"]}: {erro}', file=sys.stderr)
            continue
        if not isinstance(r.get('result'), list):
            print(f'  {p["id"]}: sem histórico', file=sys.stderr)
            continue
        for mes, (med, n) in mensal_zoom(p['id'], r['result']).items():
            antigos[(p['id'], mes)] = {'id': p['id'], 'mes': mes, 'mediana': f'{med:.2f}', 'dias': n}
        lidos += 1
        time.sleep(1)
    gravar('zoom_mensal.csv', ['id', 'mes', 'mediana', 'dias'], [antigos[k] for k in sorted(antigos)])
    print(f'Zoom: {lidos} de {len(produtos)} produtos lidos')


# ---------------------------------------------------------------- PCPartPicker (imagens)
# Geometria dos gráficos de 1176 x 484 px salvos em dez/2026: a borda direita do traço (x=1149) é o
# dia em que a página foi salva e cada dia ocupa 2 px. Linhas de grade cinza (150,150,150) dão a
# escala: a de cima (y=27) vale o rótulo mais alto, a de baixo (y=427) vale $0. Quando o traço preto
# fica colado no zero (meses sem oferta), a linha de $0 some sob ele; vale então 400 px abaixo do topo.
BORDA_DIREITA, PX_DIA, ALTURA_ESCALA = 1149, 2, 400
ROTULOS = Path(__file__).with_name('pcpartpicker_rotulos.json')


def _grade(im):
    import numpy as np
    alt, larg, _ = im.shape
    cinza = np.abs(im - 150).max(axis=2) < 4
    linhas = [y for y in range(alt) if cinza[y, 60:larg - 30].sum() > larg * 0.5]
    return [y for i, y in enumerate(linhas) if i == 0 or y - linhas[i - 1] > 2]


def _bitmap_rotulo(im, y):
    """Texto do rótulo do eixo à esquerda da linha de grade y, como lista de strings '#'/'.'."""
    import numpy as np
    reg = im[max(0, y - 8):y + 9, 2:54].mean(axis=2) < 200
    linhas, colunas = np.where(reg.any(axis=1))[0], np.where(reg.any(axis=0))[0]
    if not len(linhas):
        return None
    reg = reg[linhas[0]:linhas[-1] + 1, colunas[0]:colunas[-1] + 1]
    return [''.join('#' if b else '.' for b in row) for row in reg]


def ler_topo(caminho):
    """Valor do rótulo mais alto do eixo, comparando o desenho com os rótulos já conhecidos
    (coleta/pcpartpicker_rotulos.json). None se o desenho for novo."""
    from PIL import Image
    import numpy as np
    im = np.array(Image.open(caminho).convert('RGB')).astype(int)
    modelos = {tuple(m['linhas']): m['valor'] for m in json.loads(ROTULOS.read_text(encoding='utf-8'))}
    b = _bitmap_rotulo(im, _grade(im)[0])
    return modelos.get(tuple(b)) if b else None


def ler_grafico(caminho, topo, salvo_em):
    from PIL import Image
    import numpy as np
    im = np.array(Image.open(caminho).convert('RGB')).astype(int)
    linhas = _grade(im)
    y_topo = linhas[0]
    y_zero = linhas[-1] if linhas[-1] - y_topo > ALTURA_ESCALA - 10 else y_topo + ALTURA_ESCALA
    preto = im.sum(axis=2) < 60
    por_dia = defaultdict(list)
    for x in range(56 + 16, BORDA_DIREITA + 1):
        ys = np.where(preto[y_topo:y_zero + 1, x])[0]
        if len(ys) == 0 or len(ys) > 25:  # sem traço, ou linha vertical de marcação
            continue
        valor = (y_zero - (float(np.median(ys)) + y_topo)) / (y_zero - y_topo) * topo
        if valor < topo * 0.02:  # traço colado no zero = período sem dado
            continue
        dia = salvo_em - dt.timedelta(days=(BORDA_DIREITA - x) // PX_DIA)
        por_dia[dia].append(valor)
    return {d: round(sum(v) / len(v), 1) for d, v in por_dia.items()}


def categoria_pcpartpicker(serie):
    """Nome do gráfico (ex.: gpu.chipset.geforce-rtx-5070) -> (tipo no painel, categoria).
    Os tipos são os mesmos do Pangoly (vga, cpu, ssd, hdd, psu, monitor, ram)."""
    p = serie.split('.')
    if p[0] == 'ram':
        return 'ram', '-'.join(p[1:])
    if p[0] == 'gpu':
        return 'vga', p[-1]
    if p[0] == 'cpu':
        return 'cpu', '-'.join(p[1:]).replace('_', '')
    if p[0] == 'storage':
        return ('hdd', p[2]) if p[1].startswith('hdd') else ('ssd', ('nvme-' if 'nvme' in p[1] else 'sata-') + p[2])
    if p[0] == 'power-supply':
        return 'psu', '-'.join(p[1:])
    if p[0] == 'monitor':
        return 'monitor', f'{p[1]}-{p[2]}-{p[3]}x{p[4]}-{p[5]}hz-{p[6]}'
    return p[0], '-'.join(p[1:])


def ler_pcpartpicker():
    if not PCPARTPICKER_DIARIO.exists():
        return []
    with gzip.open(PCPARTPICKER_DIARIO, 'rt', encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def pcpartpicker(pasta, topos=None):
    """Lê todos os gráficos <data>.usd.<serie>.<hash>.png abaixo de `pasta` (uma ou várias páginas salvas
    com Ctrl+S). A data vem do nome do arquivo e o topo do eixo, do próprio desenho; `topos` ({serie: valor})
    só é preciso para um rótulo que o leitor ainda não conhece."""
    arquivos = sorted(Path(pasta).rglob('*.usd.*.png'))
    if not arquivos:
        raise SystemExit('nenhum gráfico do PCPartPicker (*.usd.*.png) na pasta')
    todas = {(l['serie'], l['data']): l for l in ler_pcpartpicker()}
    desconhecidos = []
    for arq in arquivos:
        partes = arq.name.split('.')
        salvo_em = dt.date(int(partes[0]), int(partes[1]), int(partes[2]))
        serie = '.'.join(partes[4:-2])
        topo = (topos or {}).get(serie) or ler_topo(arq)
        if not topo:
            desconhecidos.append(serie)
            continue
        for dia, v in ler_grafico(arq, topo, salvo_em).items():
            todas[(serie, dia.isoformat())] = {'serie': serie, 'data': dia.isoformat(), 'preco_medio_usd': v}
    if desconhecidos:
        print('PCPartPicker: rótulo do eixo desconhecido, passe --topos serie=valor para: ' + ', '.join(desconhecidos), file=sys.stderr)
    linhas = [todas[k] for k in sorted(todas)]
    BRUTOS.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, ['serie', 'data', 'preco_medio_usd'], lineterminator='\n')
    w.writeheader()
    w.writerows(linhas)
    with gzip.GzipFile(PCPARTPICKER_DIARIO, 'wb', mtime=0) as f:
        f.write(buf.getvalue().encode('utf-8'))
    # Para a página: médias semanais no mesmo formato do Pangoly, um arquivo por tipo de peça.
    semanas = semanal_pangoly([{'categoria': '/'.join(categoria_pcpartpicker(l['serie'])), 'data': l['data'],
                                'media': l['preco_medio_usd'], 'minimo': '', 'maximo': ''} for l in linhas])
    pasta_site = FONTES / 'pcpartpicker'
    pasta_site.mkdir(parents=True, exist_ok=True)
    tipos = sorted({l['categoria'].split('/')[0] for l in semanas})
    for antigo in pasta_site.glob('*.csv'):
        if antigo.stem not in tipos:
            antigo.unlink()
    for t in tipos:
        gravar(f'pcpartpicker/{t}.csv', ['categoria', 'semana', 'media', 'dias'],
               [{k: l[k] for k in ('categoria', 'semana', 'media', 'dias')} for l in semanas if l['categoria'].split('/')[0] == t])
    cats = sorted({l['categoria'] for l in semanas})
    resumo = {'ate': max(l['data'] for l in linhas), 'desde': min(l['data'] for l in linhas), 'moeda': 'USD',
              'categorias': {t: [c.split('/', 1)[1] for c in cats if c.split('/')[0] == t] for t in tipos}}
    (pasta_site / 'categorias.json').write_text(json.dumps(resumo, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'PCPartPicker: {len(arquivos) - len(desconhecidos)} de {len(arquivos)} gráficos lidos, {len(cats)} categorias, até {resumo["ate"]}')


# ---------------------------------------------------------------- Pangoly (arquivos baixados à mão)
def linhas_pangoly(categoria, dados):
    """JSON {avg, min, max: [[ms, R$], ...]} -> linhas de pangoly.csv."""
    dia = lambda ms: dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).date().isoformat()
    mini = {dia(t): v for t, v in dados.get('min', [])}
    maxi = {dia(t): v for t, v in dados.get('max', [])}
    return [{'categoria': categoria, 'data': dia(t), 'media': v, 'minimo': mini.get(dia(t), ''),
             'maximo': maxi.get(dia(t), '')} for t, v in dados['avg']]


def ler_pangoly():
    if not PANGOLY_DIARIO.exists():
        return []
    with gzip.open(PANGOLY_DIARIO, 'rt', encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def semanal_pangoly(linhas):
    """Linhas diárias -> média de cada semana (segunda-feira) por categoria, para a página."""
    sem = defaultdict(lambda: defaultdict(list))
    for l in linhas:
        d = dt.date.fromisoformat(l['data'])
        sem[l['categoria']][(d - dt.timedelta(days=d.weekday())).isoformat()].append(l)
    out = []
    for c in sorted(sem):
        for s, ls in sorted(sem[c].items()):
            media = lambda k: round(statistics.fmean(float(x[k]) for x in ls if x[k] != ''), 2) if any(x[k] != '' for x in ls) else ''
            out.append({'categoria': c, 'semana': s, 'media': media('media'), 'minimo': media('minimo'),
                        'maximo': media('maximo'), 'dias': len(ls)})
    return out


def pangoly(pasta):
    """Aceita pangoly-<categoria>*.json (só memória, uma categoria por arquivo) e
    pangoly-todos*.json ({"<tipo>/<categoria>": {avg, min, max} | null}, todas as do menu)."""
    todas = {(l['categoria'], l['data']): l for l in ler_pangoly()}
    lidos = 0
    for arq in sorted(Path(pasta).glob('pangoly-*.json')):
        try:
            dados = json.loads(arq.read_text(encoding='utf-8'))
        except ValueError:
            print(f'  {arq.name}: não é JSON (página do site em vez dos dados?)', file=sys.stderr)
            continue
        if 'avg' in dados:
            series = {'ram/' + arq.stem.split(' ')[0].replace('pangoly-', ''): dados}
        else:
            series = {k: v for k, v in dados.items() if isinstance(v, dict) and v.get('avg')}
        for categoria, d in series.items():
            for l in linhas_pangoly(categoria, d):
                todas[(l['categoria'], l['data'])] = l
        lidos += 1
        print(f'Pangoly: {arq.name} lido ({len(series)} séries)')
    if not lidos:
        raise SystemExit('nenhum JSON do Pangoly com dados na pasta')
    linhas = [todas[k] for k in sorted(todas)]
    BRUTOS.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, CAMPOS_PANGOLY, lineterminator='\n')
    w.writeheader()
    w.writerows(linhas)
    with gzip.GzipFile(PANGOLY_DIARIO, 'wb', mtime=0) as f:  # mtime=0: mesmo conteúdo, mesmo arquivo
        f.write(buf.getvalue().encode('utf-8'))
    semanas = semanal_pangoly(linhas)
    pasta_site = FONTES / 'pangoly'
    pasta_site.mkdir(parents=True, exist_ok=True)
    tipos = sorted({l['categoria'].split('/')[0] for l in semanas})
    for antigo in pasta_site.glob('*.csv'):
        if antigo.stem not in tipos:
            antigo.unlink()
    for t in tipos:
        gravar(f'pangoly/{t}.csv', ['categoria', 'semana', 'media', 'minimo', 'maximo', 'dias'],
               [l for l in semanas if l['categoria'].split('/')[0] == t])
    cats = sorted({l['categoria'] for l in linhas})
    resumo = {'ate': max(l['data'] for l in linhas), 'desde': min(l['data'] for l in linhas),
              'categorias': {t: [c.split('/', 1)[1] for c in cats if c.split('/')[0] == t] for t in tipos}}
    (pasta_site / 'categorias.json').write_text(json.dumps(resumo, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'Pangoly: {len(cats)} categorias, {len(linhas)} dias-categoria, até {resumo["ate"]}')


# ---------------------------------------------------------------- índice comparável
def base100(serie):
    """{mes: valor} -> {mes: índice}, base = média dos meses BASE presentes."""
    b = [serie[m] for m in BASE if m in serie]
    if not b:
        return {}
    ref = sum(b) / len(b)
    return {m: round(v / ref * 100, 1) for m, v in sorted(serie.items())}


def mediana_de_indices(indices):
    por_mes = defaultdict(list)
    for ind in indices:
        for m, v in ind.items():
            por_mes[m].append(v)
    return {m: (round(statistics.median(v), 1), len(v)) for m, v in sorted(por_mes.items())}


def encadear(mensal, inicio, nivel, minimo_dias=5):
    """Índice encadeado: a cada mês, média geométrica da variação dos produtos que têm preço nos
    dois meses (variação limitada a 1/3x..3x, para um erro de cadastro não dominar). A mediana
    não serve aqui: a maioria dos anúncios fica parada num mês qualquer e a mediana daria 1.
    mensal: {id: {mes: preço}}. Começa em `nivel` no mês `inicio`."""
    meses = sorted({m for p in mensal.values() for m in p if m >= inicio})
    out, atual = {}, nivel
    for i, m in enumerate(meses):
        if i:
            ant = meses[i - 1]
            razoes = [min(3, max(1 / 3, p[m] / p[ant])) for p in mensal.values() if m in p and ant in p]
            if not razoes:
                continue
            atual *= statistics.geometric_mean(razoes)
            out[m] = (round(atual, 1), len(razoes))
        else:
            out[m] = (round(atual, 1), sum(1 for p in mensal.values() if m in p))
    return out


def indice():
    linhas = []

    def add(fonte, serie, pontos, unidade, valores=None):
        for m, (v, n) in pontos.items():
            linhas.append({'mes': m, 'fonte': fonte, 'serie': serie, 'indice': v, 'n': n,
                           'valor': '' if valores is None else valores.get(m, ''), 'unidade': unidade})

    # Arquivo da Internet: R$/GB de desktop, mês a mês (índice já calculado pelo histórico).
    arq = {}
    for l in csv.DictReader((DADOS / 'indice_arquivo.csv').open(encoding='utf-8')):
        if l['gb'] == 'todas':
            arq.setdefault(l['tipo'], {})[l['data'][:7]] = (float(l['mediana_por_gb']), int(l['n']))
    for tipo, s in arq.items():
        ind = base100({m: v for m, (v, _) in s.items()})
        add('arquivo', tipo, {m: (ind[m], s[m][1]) for m in ind}, 'R$/GB', {m: s[m][0] for m in s})

    # Comex Stat: US$ por unidade importada, em janela de 3 meses (soma do valor / soma da
    # quantidade). Mês a mês o número pula muito, porque cada mês chega uma mistura diferente.
    por_ncm = defaultdict(dict)
    for l in ler('comex.csv'):
        por_ncm[l['ncm']][l['mes']] = (float(l['valor_fob_usd']), float(l['quantidade']))
    for ncm, s in por_ncm.items():
        meses = sorted(s)
        movel = {}
        for i in range(2, len(meses)):
            janela = [s[m] for m in meses[i - 2:i + 1]]
            movel[meses[i]] = round(sum(f for f, _ in janela) / sum(q for _, q in janela), 2)
        ind = base100(movel)
        add('comex', ncm, {m: (v, 3) for m, v in ind.items()}, 'US$/unidade (3 meses)', movel)

    # PCPartPicker: média do mês de cada kit -> índice do kit -> mediana entre os kits do tipo.
    kits = defaultdict(lambda: defaultdict(list))
    for l in ler_pcpartpicker():
        if not l['serie'].startswith('ram.'):
            continue
        kits[l['serie']][l['data'][:7]].append(float(l['preco_medio_usd']))
    for tipo in ('ddr4', 'ddr5'):
        indices = [base100({m: sum(v) / len(v) for m, v in s.items()}) for k, s in kits.items() if f'.{tipo}.' in k]
        if indices:
            add('pcpartpicker', tipo.upper(), mediana_de_indices([i for i in indices if i]), 'índice')

    # Pangoly: média mensal de cada capacidade -> índice -> mediana entre as capacidades do tipo.
    # O valor mostrado é o R$/GB mediano entre as capacidades.
    cats = defaultdict(lambda: defaultdict(list))
    for l in ler_pangoly():
        cats[l['categoria']][l['data'][:7]].append(float(l['media']))
    for tipo in ('ddr4', 'ddr5'):
        sel = {c: {m: sum(v) / len(v) for m, v in s.items()} for c, s in cats.items() if c.startswith('ram/') and c.endswith(tipo)}
        if not sel:
            continue
        # Só as capacidades que existem desde o começo: uma que entra no meio (48 GB, 96 GB) mudaria a
        # mediana por mudar a cesta, não o preço.
        inicio = min(min(s) for s in sel.values())
        sel = {c: s for c, s in sel.items() if min(s) == inicio}
        ind = mediana_de_indices([base100(s) for s in sel.values()])
        por_gb = defaultdict(list)
        for c, s in sel.items():
            gb = int(c.split('/')[1].split('gb')[0])
            for m, v in s.items():
                por_gb[m].append(v / gb)
        add('pangoly', tipo.upper(), ind, 'R$/GB', {m: round(statistics.median(v), 2) for m, v in por_gb.items()})

    # Zoom: só 12 meses, então é encadeado e preso ao nível do Arquivo no primeiro mês em comum.
    tipos = {l['id']: l['tipo'] for l in ler('zoom_produtos.csv')}
    mensal = defaultdict(lambda: defaultdict(dict))
    for l in ler('zoom_mensal.csv'):
        if int(l['dias']) >= 5 and l['id'] in tipos:
            mensal[tipos[l['id']]][l['id']][l['mes']] = float(l['mediana'])
    for tipo, prods in mensal.items():
        inicio = min(m for p in prods.values() for m in p)
        nivel = next((r['indice'] for r in linhas if r['fonte'] == 'arquivo' and r['serie'] == tipo and r['mes'] == inicio), None)
        if nivel is None:
            print(f'Zoom {tipo}: Arquivo sem o mês {inicio}; índice do Zoom não calculado', file=sys.stderr)
            continue
        add('zoom', tipo, encadear(prods, inicio, nivel), 'índice')

    linhas.sort(key=lambda r: (r['fonte'], r['serie'], r['mes']))
    gravar('indice.csv', ['mes', 'fonte', 'serie', 'indice', 'n', 'valor', 'unidade'], linhas)
    print(f'Índice: {len(linhas)} pontos')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('partes', nargs='+', choices=['comex', 'zoom', 'pcpartpicker', 'pangoly', 'indice'])
    ap.add_argument('--pasta', help='pcpartpicker: pasta com as páginas salvas (lê os PNG de todas as subpastas "..._files"); pangoly: pasta com os JSON')
    ap.add_argument('--topos', help='pcpartpicker, só para rótulo de eixo desconhecido: serie=valor,serie=valor')
    a = ap.parse_intermixed_args()
    falhou = False
    for parte in a.partes:
        try:
            if parte == 'comex':
                comex()
            elif parte == 'zoom':
                zoom()
            elif parte == 'pcpartpicker':
                if not a.pasta:
                    raise SystemExit('pcpartpicker precisa de --pasta')
                pcpartpicker(a.pasta, {k: float(v) for k, v in (t.split('=') for t in a.topos.split(','))} if a.topos else None)
            elif parte == 'pangoly':
                if not a.pasta:
                    raise SystemExit('pangoly precisa de --pasta')
                pangoly(a.pasta)
            else:
                indice()
        except Exception as erro:  # noqa: BLE001 - uma fonte fora do ar não derruba as outras
            print(f'{parte}: {erro}', file=sys.stderr)
            falhou = True
    sys.exit(1 if falhou else 0)


if __name__ == '__main__':
    main()
