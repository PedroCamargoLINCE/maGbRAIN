"""Cópias antigas de páginas de produto a partir do Common Crawl (REP-0026). Só biblioteca padrão.

O Common Crawl é um arquivo público da web: mais ou menos uma vez por mês ele copia bilhões de páginas,
entre elas páginas de produto da KaBuM, Pichau e Terabyte. Este módulo:
1. lista as rodadas (crawls) desde uma data;
2. acha, no índice de cada rodada, as páginas de uma loja (lendo o índice direto dos arquivos públicos em
   data.commoncrawl.org, sem depender do servidor de busca, que vive sobrecarregado);
3. baixa só o pedaço do arquivo WARC com a página e devolve o HTML.

O Arquivo da Internet recusa conexões dos servidores do GitHub Actions; o Common Crawl não.
"""
import gzip, io, json, re, sys, time, urllib.parse, urllib.request

DADOS_CC = 'https://data.commoncrawl.org/'
UA = {'User-Agent': 'magbrain-monitor-precos/1.0 (pesquisa de precos; github.com/PedroCamargoLINCE/maGbRAIN)'}
LOJAS_CC = {'KaBuM': 'br,com,kabum)/produto/', 'Pichau': 'br,com,pichau)/', 'Terabyte': 'br,com,terabyteshop)/produto/'}


def baixar(url, cabecalhos=None, tentativas=6, tempo=120):
    for i in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(cabecalhos or {})}), timeout=tempo) as r:
                return r.read()
        except Exception as erro:  # noqa: BLE001
            if i == tentativas - 1:
                raise
            espera = 10 * (i + 1)
            print(f'  falhou ({erro}); nova tentativa em {espera}s', file=sys.stderr, flush=True)
            time.sleep(espera)


def rodadas(desde):
    """Ids das rodadas ('CC-MAIN-2026-47') publicadas desde o mês AAAA-MM, da mais nova para a mais velha."""
    lista = json.loads(baixar('https://index.commoncrawl.org/collinfo.json'))
    ano, mes = map(int, desde.split('-'))
    saida = []
    for c in lista:
        m = re.match(r'CC-MAIN-(\d{4})-(\d{2})$', c['id'])
        if not m:
            continue
        # O número depois do ano é a semana ISO do começo da rodada.
        a, semana = int(m.group(1)), int(m.group(2))
        if (a, semana) >= (ano, max(1, int((mes - 1) * 4.35))):
            saida.append(c['id'])
    return saida


def _blocos(rodada, prefixos):
    """Blocos do índice (arquivo cdx, deslocamento, tamanho) que podem ter linhas com algum dos prefixos SURT.

    O cluster.idx lista a primeira chave de cada bloco, em ordem. Um bloco vai da sua chave até a do próximo,
    então entram os blocos que começam com o prefixo e o último bloco antes dele."""
    url = f'{DADOS_CC}cc-index/collections/{rodada}/indexes/cluster.idx'
    antes, achados = {}, []
    fim = max(prefixos) + '\uffff'
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
        for linha in io.TextIOWrapper(r, encoding='utf-8'):
            chave, resto = linha.split(' ', 1)
            partes = resto.rstrip('\n').split('\t')
            bloco = (partes[1], int(partes[2]), int(partes[3]))
            for p in prefixos:
                if chave < p:
                    antes[p] = bloco
                elif chave.startswith(p) and bloco not in achados:
                    achados.append(bloco)
            if chave > fim:
                break  # o índice é ordenado: daqui para frente não há mais nada das lojas
    return list(dict.fromkeys(list(antes.values()) + achados))


def paginas(rodada, lojas):
    """Registros {loja, url, timestamp, filename, offset, length} das páginas das lojas nesta rodada (só status 200)."""
    prefixos = {LOJAS_CC[l]: l for l in lojas}
    saida, vistos = [], set()
    for arquivo, deslocamento, tamanho in _blocos(rodada, list(prefixos)):
        dados = baixar(f'{DADOS_CC}cc-index/collections/{rodada}/indexes/{arquivo}',
                       {'Range': f'bytes={deslocamento}-{deslocamento + tamanho - 1}'})
        for linha in gzip.decompress(dados).decode('utf-8', 'replace').splitlines():
            chave, ts, js = linha.split(' ', 2)
            loja = next((l for p, l in prefixos.items() if chave.startswith(p)), None)
            if not loja:
                continue
            reg = json.loads(js)
            if reg.get('status') != '200' or (chave, ts) in vistos:
                continue
            vistos.add((chave, ts))
            saida.append({'loja': loja, 'url': reg['url'], 'timestamp': ts, 'filename': reg['filename'],
                          'offset': int(reg['offset']), 'length': int(reg['length'])})
    return saida


def html(reg):
    """HTML da página guardada (sem os cabeçalhos WARC e HTTP)."""
    bruto = baixar(DADOS_CC + reg['filename'], {'Range': f'bytes={reg["offset"]}-{reg["offset"] + reg["length"] - 1}'})
    texto = gzip.decompress(bruto).decode('utf-8', 'replace')
    return texto.split('\r\n\r\n', 2)[-1]


def link(rodada, reg):
    """Endereço público que mostra onde a cópia está guardada (registro do índice do Common Crawl)."""
    return (f'https://index.commoncrawl.org/{rodada}-index?url={urllib.parse.quote(reg["url"], safe="")}'
            f'&from={reg["timestamp"]}&to={reg["timestamp"]}&output=json')
