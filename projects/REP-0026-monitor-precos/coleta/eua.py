"""Preços de peças nas lojas dos EUA, comparados com o Brasil (REP-0026). Só biblioteca padrão.

Fonte: dados abertos do Pricify (https://pricify.ai, licença CC BY 4.0), publicados toda semana em
https://github.com/pricify-ai/pc-hardware-prices. São os 100 produtos mais procurados de cada peça, novos e
vendidos pela própria loja (Amazon, Newegg, Micro Center, B&H, Best Buy e outras). O monitor não abre as
páginas das lojas: usa só o arquivo que o Pricify publica para reuso, com crédito.

Partes:
  precos    última semana -> app/dados/eua/produtos.csv e resumo.json, cada produto com o preço no Brasil:
            igual    mesmo produto na KaBuM, reconhecido pelo código do fabricante no título;
            parecido mediana da KaBuM para o mesmo modelo de chip, processador ou capacidade;
            media    média do Pangoly para a mesma categoria (fonte, HD e placa-mãe, que a leitura da KaBuM não cobre);
  semanas   preço de fim de semana de cada produto desde outubro de 2026 -> app/dados/eua/semanas.csv (uma coluna por
            domingo; vazio = fora dos 100 mais procurados ou sem estoque naquela semana);
  historico memória de desktop de cada semana publicada -> app/dados/internacional/precos.csv, que alimenta a
            página "Importar". Semanas já gravadas não são baixadas de novo.
Nada é estimado: produto sem preço no fim da semana fica de fora; sem par no Brasil, fica sem comparação.
Uso: python eua.py [precos] [semanas] [historico] [--pasta CÓPIA_LOCAL_DO_REPOSITÓRIO]
"""
import argparse, datetime as dt, json, re, statistics, sys, urllib.error, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import componentes  # noqa: E402
import internacional  # noqa: E402
from coletar import DADOS, gravar_csv, ler_csv  # noqa: E402

BASE = 'https://raw.githubusercontent.com/pricify-ai/pc-hardware-prices/main/'
UA = {'User-Agent': 'magbrain-monitor-precos/1.0 (+https://github.com/PedroCamargoLINCE/maGbRAIN)'}
FONTE = 'Pricify (dados abertos)'
PRIMEIRA_SEMANA = (2026, 41)
# Arquivo do Pricify -> peça do painel (ids de PECAS em painel.js). ecc.live (servidor) fica de fora.
SITES = {'rtx.live': 'gpu', 'vga.live': 'gpu', 'cpu.live': 'cpu', 'rams.live': 'ram', 'ssd.live': 'ssd',
         'hdd.live': 'hd', 'motherboards.live': 'placa-mae', 'psu.live': 'fonte', 'pccase.live': 'gabinete'}
KABUM = {'ram': DADOS, **{c: DADOS / 'componentes' / c for c in ('gpu', 'cpu', 'ssd', 'placa-mae', 'fonte', 'hd', 'gabinete')}}
# Só para o que a KaBuM não tem à venda hoje: a média da categoria é uma comparação mais fraca.
PANGOLY = {'hd': 'hdd', 'fonte': 'psu', 'placa-mae': 'motherboard'}
CAMPOS = ['id', 'data', 'peca', 'grupo', 'nome', 'marca', 'codigo', 'usd', 'tipico_usd', 'var_semana_pct', 'loja', 'lojas',
          'lojas_fisicas', 'link', 'br_tipo', 'br_preco', 'br_n', 'br_titulo', 'br_link', 'br_marketplace']


def ler(caminho, pasta=None):
    """JSON de um arquivo do Pricify, da internet ou de uma cópia local. None se ele não existe."""
    if pasta:
        p = Path(pasta) / caminho
        texto = p.read_text(encoding='utf-8') if p.exists() else None
    else:
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE + caminho, headers=UA), timeout=60) as r:
                texto = r.read().decode('utf-8')
        except urllib.error.HTTPError as erro:
            if erro.code != 404:
                raise
            texto = None
    if texto is None:
        return None
    dados = json.loads(texto)
    # Se a licença ou a moeda mudar, para tudo: alguém precisa olhar antes de publicar.
    if dados.get('currency') != 'USD' or dados.get('license') != 'CC BY 4.0':
        raise ValueError(f'{caminho}: licença ou moeda inesperada ({dados.get("license")}, {dados.get("currency")})')
    return dados


# ---------------------------------------------------------------- o mesmo produto no Brasil
def padrao_codigo(codigo):
    """Expressão que acha o código do fabricante num título, ignorando a pontuação entre os pedaços.

    Não casa com um código mais longo: BX8071514700 não é BX8071514700KF, nem DUAL-X-O16G é DUAL-X-O16G-EVO."""
    pedacos = re.findall(r'[A-Z0-9]+', (codigo or '').upper())
    junto = ''.join(pedacos)
    if len(junto) < 6 or not re.search(r'\d', junto) or not re.search(r'[A-Z]|\d{8}', junto):
        return None  # curto ou genérico demais para identificar um produto
    return re.compile(r'(?<![A-Z0-9])' + r'[\W_]*'.join(pedacos) + r'(?![A-Z0-9]|-[A-Z0-9])', re.I)


def loja_brasil(pasta, dias=3):
    """Produtos da KaBuM à venda na última leitura, com o preço de hoje (o menor entre PIX e oferta)."""
    catalogo = json.loads((pasta / 'produtos.json').read_text(encoding='utf-8'))
    ultimo = {}
    for l in ler_csv(pasta / 'precos.csv'):
        if l['id'] not in ultimo or l['data'] >= ultimo[l['id']]['data']:
            ultimo[l['id']] = l
    recente = max((p.get('visto_ultimo') or '' for p in catalogo.values()), default='')
    if not recente:
        return []
    limite = (dt.date.fromisoformat(recente) - dt.timedelta(days=dias)).isoformat()
    saida = []
    for ident, p in catalogo.items():
        l = ultimo.get(ident)
        if not l or l['disponivel'] != '1' or (p.get('visto_ultimo') or '') < limite:
            continue
        precos = [float(l[c]) for c in ('pix', 'oferta') if l[c]]
        if precos:
            saida.append({**p, 'preco': min(precos)})
    return saida


def classificar(peca, nome):
    """Grupo comparável, no vocabulário das leituras brasileiras; None quando o nome não deixa claro."""
    if peca == 'ram':
        info = internacional.classificar(nome)
        return {'grupo': f'{info["tipo"]} {info["gb"]} GB', 'tipo': info['tipo'], 'gb': info['gb']} if info else None
    if peca == 'ssd':
        if re.search(r'external|portable|enterprise|U\.[23]\b|E1\.S|E3\.S', nome, re.I):
            return None
        return componentes.classificar_ssd('SSD ' + nome)
    if peca in ('gpu', 'cpu'):
        return componentes.COMPONENTES[peca]['classificar'](nome)
    if peca == 'hd':
        m = re.search(r'\b(\d+)\s*TB\b', nome)
        return {'grupo': f'{m.group(1)} TB', 'pangoly': f'{m.group(1)}tb'} if m and not re.search('external|portable', nome, re.I) else None
    if peca == 'fonte':
        m = re.search(r'\b(\d{3,4})\s*W\b.*?80\s*(?:\+|plus)\s*(bronze|silver|gold|platinum|titanium)', nome, re.I)
        return {'grupo': f'{m.group(1)} W {m.group(2).capitalize()}', 'pangoly': f'{m.group(1)}w-80plus-{m.group(2).lower()}'} if m else None
    if peca == 'placa-mae':
        m = re.search(r'\b([ABXZH]\d{3}E?)(?:[MI]\b|\b|-)', nome)
        s = re.search(r'\b(AM[45]|LGA\s?\d{4})\b', nome)
        if not (m and s):
            return None
        soquete, chip = s.group(1).replace(' ', ''), m.group(1)
        marca = 'amd' if soquete.startswith('AM') else 'intel'
        ddr = re.search(r'\bDDR[45]\b', nome, re.I)
        return {'grupo': f'{chip} ({soquete})', 'ddr': ddr.group(0).upper() if ddr else None, 'pangoly': f'{soquete.lower()}-{marca}-{chip.lower()}'}
    return None


def no_brasil(peca, produto, info, kabum, pangoly):
    """Melhor comparação com o Brasil: igual, parecido, média ou nada."""
    vazio = {'br_tipo': '', 'br_preco': '', 'br_n': '', 'br_titulo': '', 'br_link': '', 'br_marketplace': ''}
    padrao = padrao_codigo(produto.get('part_number'))
    iguais = [k for k in kabum if padrao and padrao.search(k['titulo'])]
    # O código não basta se o título diz outra coisa (outro modelo ou outra capacidade).
    if info and 'pangoly' not in info:
        iguais = [k for k in iguais if mesmo_grupo(peca, info, k)]
    precos = [k['preco'] for k in kabum if not k.get('marketplace') and mesmo_grupo(peca, info, k)] if info else []
    parecido = statistics.median(precos) if precos else None
    if iguais:
        k = min(iguais, key=lambda k: (bool(k.get('marketplace')), k['preco']))  # a própria KaBuM primeiro
        # Vendedor de marketplace às vezes pede o dobro: se o modelo parecido vendido pela KaBuM sai mais
        # barato, é com ele que se compara, para não inventar economia.
        if k.get('marketplace') and parecido and parecido < k['preco']:
            iguais = []
    if iguais:
        return {'br_tipo': 'igual', 'br_preco': f'{k["preco"]:.2f}', 'br_n': len(iguais), 'br_titulo': k['titulo'],
                'br_link': k['link'], 'br_marketplace': int(bool(k.get('marketplace')))}
    if parecido:
        return {**vazio, 'br_tipo': 'parecido', 'br_preco': f'{parecido:.2f}', 'br_n': len(precos)}
    if info and info.get('pangoly') in pangoly:
        return {**vazio, 'br_tipo': 'media', 'br_preco': f'{pangoly[info["pangoly"]]:.2f}'}
    return vazio


def mesmo_grupo(peca, info, k):
    if peca == 'ram':
        return k.get('tipo') == info['tipo'] and k.get('gb') == info['gb']
    if k.get('grupo') != info['grupo']:
        return False
    if peca == 'placa-mae' and info.get('ddr') and k.get('ddr') and info['ddr'] != k['ddr']:
        return False
    # Placas com o mesmo chip e memórias diferentes (RTX 5060 Ti de 8 e 16 GB) não são comparáveis.
    return peca != 'gpu' or not (info.get('vram') and k.get('vram')) or info['vram'] == k['vram']


def medias_pangoly(tipo):
    """Última média semanal de cada categoria do Pangoly."""
    ultima = {}
    for l in ler_csv(DADOS / 'fontes' / 'pangoly' / f'{tipo}.csv'):
        ultima[l['categoria']] = l
    fim = max((l['semana'] for l in ultima.values()), default='')
    return {c.split('/')[-1]: float(l['media']) for c, l in ultima.items() if l['semana'] == fim and l['media']}


# ---------------------------------------------------------------- partes
def linhas_produtos(peca, produtos, kabum, pangoly, data=''):
    saida = []
    for p in produtos:
        if not p.get('week_close') or not p.get('retailers_in_stock_end') and not p.get('shops_in_stock_end'):
            continue  # sem estoque no fim da semana
        info = classificar(peca, p['name'])
        saida.append({'id': p['product_id'], 'data': data, 'peca': peca, 'grupo': info['grupo'] if info else '', 'nome': p['name'],
                      'marca': p.get('maker') or '', 'codigo': p.get('part_number') or '', 'usd': p['week_close'],
                      'tipico_usd': p.get('typical_price_end') or '',
                      'var_semana_pct': '' if p.get('change_vs_prev_week_pct') is None else p['change_vs_prev_week_pct'],
                      'loja': p.get('lowest_store_end') or '', 'lojas': p.get('retailers_in_stock_end') or 0,
                      'lojas_fisicas': p.get('shops_in_stock_end') or 0, 'link': p['url'],
                      **no_brasil(peca, p, info, kabum, pangoly)})
    return saida


def precos(pasta=None):
    linhas, periodo = {}, None
    for site, peca in SITES.items():
        dados = ler(f'latest/json/{site}.json', pasta)
        if not dados:
            print(f'{site}: arquivo não encontrado, pulando', file=sys.stderr); continue
        periodo = {'semana': dados['week'], 'de': dados['from'], 'ate': dados['to']}
        kabum = loja_brasil(KABUM[peca]) if peca in KABUM else []
        pangoly = medias_pangoly(PANGOLY[peca]) if peca in PANGOLY else {}
        novas = linhas_produtos(peca, dados['products'], kabum, pangoly, dados['to'])
        linhas.update({l['id']: l for l in novas})
        print(f'{site}: {len(novas)} em estoque; ' + ', '.join(
            f'{sum(l["br_tipo"] == t for l in novas)} {t}' for t in ('igual', 'parecido', 'media')))
    if not linhas:
        raise SystemExit('Nenhum preço dos EUA lido.')
    destino = DADOS / 'eua'
    destino.mkdir(parents=True, exist_ok=True)
    gravar_csv(destino / 'produtos.csv', list(linhas.values()), CAMPOS)
    lido = json.loads((DADOS / 'atualizado.json').read_text(encoding='utf-8'))
    resumo = {**periodo, 'produtos': len(linhas), 'brasil_em': lido['ultima_coleta'], 'fonte': 'Pricify (pricify.ai)', 'licenca': 'CC BY 4.0'}
    (destino / 'resumo.json').write_text(json.dumps(resumo, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def domingos(hoje=None):
    """(data, pasta) de cada semana já encerrada, desde a primeira do Pricify."""
    d = dt.date.fromisocalendar(*PRIMEIRA_SEMANA, 7)
    while d < (hoje or dt.date.today()):
        ano, semana, _ = d.isocalendar()
        yield d.isoformat(), f'data/{ano}/W{semana:02d}/json'
        d += dt.timedelta(days=7)


def semanas(pasta=None, hoje=None):
    destino = DADOS / 'eua' / 'semanas.csv'
    tabela = {l['id']: l for l in ler_csv(destino)}
    tem = set(next(iter(tabela.values()), {}))
    for data, caminho in domingos(hoje):
        if data in tem:
            continue
        lidos = [ler(f'{caminho}/{site}.json', pasta) for site in SITES]
        if not any(lidos):
            print(f'{data}: ainda não publicada'); continue
        for p in (p for d in lidos if d for p in d['products']):
            if p.get('week_close'):
                tabela.setdefault(str(p['product_id']), {'id': str(p['product_id'])})[data] = p['week_close']
        tem.add(data)
    if tabela:
        campos = ['id', *sorted(tem - {'id'})]
        destino.parent.mkdir(parents=True, exist_ok=True)
        gravar_csv(destino, [{c: l.get(c, '') for c in campos} for _, l in sorted(tabela.items(), key=lambda x: int(x[0]))], campos)
        print(f'semanas: {len(tabela)} produtos em {len(campos) - 1} semanas')


def linhas_ram(dados):
    """Memória de desktop de uma semana no formato de internacional/precos.csv."""
    saida = []
    for p in dados['products']:
        info = classificar('ram', p['name'])
        if info and p.get('week_close'):
            saida.append({'data': dados['to'], 'origem': 'EUA', 'loja': p.get('lowest_store_end') or 'várias lojas',
                          'id': str(p['product_id']), 'titulo': p['name'], 'tipo': info['tipo'], 'gb': info['gb'],
                          'preco_usd': p['week_close'], 'fonte': FONTE, 'copia': p['url']})
    return saida


def historico(pasta=None, hoje=None):
    existentes = internacional.ler_csv('precos.csv')
    tem = {l['data'] for l in existentes if l['fonte'] == FONTE}
    novas = []
    for data, caminho in domingos(hoje):
        if data not in tem:
            dados = ler(f'{caminho}/rams.live.json', pasta)
            linhas = linhas_ram(dados) if dados else []
            print(f'{data}: {len(linhas)} memórias de desktop' if dados else f'{data}: ainda não publicada')
            novas += linhas
    if novas:
        internacional.gravar_csv('precos.csv', internacional.CAMPOS_PRECOS,
                                 sorted(existentes + novas, key=lambda l: (l['data'], l['origem'], l['id'])))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('partes', nargs='*', default=['precos', 'semanas', 'historico'])
    ap.add_argument('--pasta', help='cópia local do repositório do Pricify, em vez de baixar')
    a = ap.parse_args(argv)
    if 'precos' in a.partes:
        precos(a.pasta)
    if 'semanas' in a.partes:
        semanas(a.pasta)
    if 'historico' in a.partes:
        historico(a.pasta)


if __name__ == '__main__':
    main()
