"""Preços da China pela API oficial de afiliados do AliExpress (REP-0026). Só biblioteca padrão.

Usa só a chave do dono do projeto, lida das variáveis ALIEXPRESS_APP_KEY e ALIEXPRESS_APP_SECRET (segredos do
repositório no GitHub). Sem as duas, o programa avisa e termina sem erro.

Partes:
  conferir  uma busca só, para saber se a chave funciona; mostra a contagem, nunca a chave.
  pecas     busca cada modelo à venda na KaBuM (memória, SSD, processador e placa de vídeo) e mostra quantos anúncios
            servem de comparação. Com --saida, grava os anúncios num arquivo local.

O contrato da API (cláusula 7.3.2) restringe copiar informação da plataforma e deixá-la acessível a terceiros: não ponha
o arquivo de --saida no repositório, que é público.

Assinatura: HMAC-SHA256 dos parâmetros em ordem alfabética, nome e valor colados, em hexadecimal maiúsculo.
Uso: python aliexpress_api.py [conferir] [pecas] [--saida ARQUIVO]
"""
import argparse, datetime as dt, hashlib, hmac, json, os, re, statistics, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import eua  # noqa: E402

URL = 'https://api-sg.aliexpress.com/sync'
UA = {'User-Agent': 'monitor-precos/1.0', 'Content-Type': 'application/x-www-form-urlencoded;charset=utf-8'}
PECAS = ['ram', 'ssd', 'cpu', 'gpu']
# Um título com dois modelos ou duas capacidades mostra o preço da versão mais barata: não dá para saber de qual é.
MODELOS = {
    'gpu': re.compile(r'\b(?:RTX|GTX|RX|GT)\s*-?\s*(\d{3,4}(?:\s*(?:TI|SUPER|XTX|XT|GRE))*)\b', re.I),
    'cpu': re.compile(r'\b(?:R[3579]|RYZEN\s*[3579]|I[3579]|ULTRA\s*[3579])\s*-?\s*(\d{3,5}[A-Z0-9]{0,3})\b', re.I),
    'ssd': re.compile(r'\b(\d+(?:\.\d+)?\s*(?:TB|GB|T|G))\b(?!\s*/\s*s|bps|ps)', re.I),
}
NAO_E_PECA = re.compile(r'laptop|notebook|\bcooler for\b|\bfan for\b|bracket|backplate|water ?block|enclosure|\bcase for\b|mini ?pc|motherboard (?:kit|set|combo)|\bcombo\b|\bkit\b.*motherboard', re.I)


class ErroDaAPI(RuntimeError):
    pass


def chaves():
    k, s = os.environ.get('ALIEXPRESS_APP_KEY', '').strip(), os.environ.get('ALIEXPRESS_APP_SECRET', '').strip()
    return (k, s) if k and s else None


def assinar(params, segredo):
    texto = ''.join(f'{k}{v}' for k, v in sorted(params.items()) if k != 'sign' and v not in ('', None))
    return hmac.new(segredo.encode(), texto.encode(), hashlib.sha256).hexdigest().upper()


def chamar(metodo, chave, segredo, abrir=urllib.request.urlopen, **params):
    p = {'app_key': chave, 'method': metodo, 'sign_method': 'sha256', 'timestamp': str(int(time.time() * 1000)), 'v': '2.0', 'format': 'json',
         **{k: str(v) for k, v in params.items() if v not in ('', None)}}
    p['sign'] = assinar(p, segredo)
    try:
        with abrir(urllib.request.Request(URL, data=urllib.parse.urlencode(p).encode(), headers=UA), timeout=60) as r:
            dados = json.loads(r.read().decode('utf-8'))
    except urllib.error.URLError as erro:
        raise ErroDaAPI(f'sem resposta da API ({getattr(erro, "code", None) or erro.reason})') from None
    if 'error_response' in dados:
        e = dados['error_response']
        raise ErroDaAPI(f'{e.get("code")}: {e.get("msg")} {e.get("sub_msg") or ""}'.strip())
    return dados.get(metodo.replace('.', '_') + '_response', dados).get('resp_result') or {}


def buscar(texto, chave, segredo, abrir=urllib.request.urlopen):
    """Anúncios de uma busca, com o preço em dólar para entrega no Brasil."""
    r = chamar('aliexpress.affiliate.product.query', chave, segredo, abrir, keywords=texto, ship_to_country='BR',
               target_currency='USD', target_language='EN', page_no=1, page_size=50)
    if str(r.get('resp_code')) != '200':
        if str(r.get('resp_code')) == '405':   # busca sem resultado
            return []
        raise ErroDaAPI(f'{r.get("resp_code")}: {r.get("resp_msg")}')
    lista = ((r.get('result') or {}).get('products') or {}).get('product') or []
    saida = []
    for p in lista:
        try:
            usd = float(p.get('target_sale_price') or 0)
        except ValueError:
            continue
        if usd > 0 and (p.get('target_sale_price_currency') or 'USD') == 'USD' and p.get('product_title'):
            saida.append({'id': str(p.get('product_id')), 'titulo': p['product_title'], 'usd': usd, 'link': p.get('product_detail_url') or ''})
    return saida


def um_modelo_so(peca, titulo):
    if peca == 'ram':
        return True   # internacional.classificar já recusa título com várias capacidades
    achados = {re.sub(r'\s+', '', m).upper().rstrip('B') for m in MODELOS[peca].findall(titulo)}
    return len(achados) == 1 and not re.search(r'\d{4}[A-Z]{0,2}\s*/\s*\d{4}', titulo)


def ler_anuncio(peca, anuncio):
    """O anúncio com o grupo comparável, ou None quando o título não diz com clareza o que é."""
    t = anuncio['titulo']
    if NAO_E_PECA.search(t) or not um_modelo_so(peca, t):
        return None
    info = eua.classificar(peca, t)
    return {**anuncio, 'peca': peca, 'grupo': info['grupo'], **({'vram': info['vram']} if info.get('vram') else {})} if info else None


def sem_isca(anuncios):
    """Tira o preço abaixo de metade da mediana do grupo: quase sempre é outra versão, mais barata, no mesmo anúncio."""
    grupos = {}
    for a in anuncios:
        grupos.setdefault((a['peca'], a['grupo'], a.get('vram')), []).append(a)
    return [a for v in grupos.values() for m in [statistics.median(x['usd'] for x in v)] for a in v if a['usd'] >= m / 2]


def buscas(peca):
    """O que procurar: cada grupo que a KaBuM tem à venda hoje."""
    itens = eua.loja_brasil(eua.KABUM[peca])
    if peca == 'ram':
        return sorted({f'{k["tipo"]} {k["gb"]}GB desktop memory' for k in itens if k.get('tipo') and k.get('gb')})
    grupos = sorted({k['grupo'] for k in itens if k.get('grupo')})
    return [re.sub(r'\d+-(\d+)', r'\1', g) + ' SSD' if peca == 'ssd' else g for g in grupos]


def pecas(chave, segredo, saida=None, abrir=urllib.request.urlopen, pausa=1):
    todos = []
    for peca in PECAS:
        lidos, bons = 0, {}
        for q in buscas(peca):
            anuncios = buscar(q, chave, segredo, abrir)
            lidos += len(anuncios)
            bons.update({a['id']: a for a in (ler_anuncio(peca, x) for x in anuncios) if a})
            time.sleep(pausa)
        bons = sem_isca(bons.values())
        todos += bons
        print(f'{peca}: {lidos} anúncios lidos, {len(bons)} servem, em {len({a["grupo"] for a in bons})} modelos ou capacidades')
    if saida:
        Path(saida).write_text(json.dumps({'data': dt.date.today().isoformat(), 'anuncios': todos}, ensure_ascii=False, indent=1), encoding='utf-8')
    return todos


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('partes', nargs='*', default=['conferir'])
    ap.add_argument('--saida', help='arquivo local para os anúncios (fora do repositório)')
    a = ap.parse_args(argv)
    ks = chaves()
    if not ks:
        print('AliExpress: sem ALIEXPRESS_APP_KEY e ALIEXPRESS_APP_SECRET, nada a fazer.'); return 0
    try:
        if 'conferir' in a.partes:
            print(f'A chave funciona: {len(buscar("DDR4 16GB desktop memory", *ks))} anúncios na busca de teste.')
        if 'pecas' in a.partes:
            pecas(*ks, saida=a.saida)
    except ErroDaAPI as erro:
        print(f'A API do AliExpress recusou: {erro}', file=sys.stderr); return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
