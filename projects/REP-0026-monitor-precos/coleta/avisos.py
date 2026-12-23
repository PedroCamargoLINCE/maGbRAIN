"""Avisos de preço por e-mail, sem servidor (REP-0026). Só biblioteca padrão.

A pessoa abre uma Issue pelo botão "Avisar por e-mail" do site. Cada linha da Issue é um alvo:

  - gpu:1000741 | R$ 3.500,00 | Placa MSI RTX 5060              um produto da KaBuM
  - grupo gpu:RTX 5070 | R$ 4.200,00 | qualquer RTX 5070        o mais barato do grupo, vendido pela KaBuM
  - soma gpu:1000741+cpu:1000722 | R$ 5.000,00 | Meu PC         o total de várias peças
  - eua:25 | US$ 800,00 | RTX 5060 Ti nos EUA                   um produto da página "Comprar nos EUA"

Depois da coleta do dia, o monitor comenta na Issue quando o preço chega ao alvo, e o GitHub manda o comentário por
e-mail a quem a abriu. Fechar a Issue cancela o aviso; editar a linha muda o alvo.

O texto da Issue é escrito por qualquer pessoa: só entram as linhas no formato acima, e os comentários usam o nome do
catálogo, nunca o texto da Issue. O estado (o que já foi avisado) fica em coleta/avisos_estado.json, sem dado pessoal.

Partes:
  conferir              confere todas as Issues abertas e comenta nas que bateram o alvo
  confirmar NÚMERO      responde a uma Issue nova ou editada com o que foi entendido
  feed                  escreve app/ofertas.xml (Atom) com as quedas dos últimos dias; não usa o GitHub
Uso: python avisos.py feed | conferir | confirmar 123      (GITHUB_TOKEN e GITHUB_REPOSITORY no ambiente)
"""
import json, os, re, statistics, sys, urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).parent))
from coletar import DADOS, ler_csv  # noqa: E402

SITE = 'https://pedrocamargolince.github.io/maGbRAIN/monitor-precos/'
ESTADO = Path(__file__).parent / 'avisos_estado.json'
TITULO = 'Aviso de preço'
ETIQUETA = 'alerta-preco'
MARCA = '<!-- monitor-precos:confirmacao -->'
PASTAS = {'ram': DADOS, **{p.name: p for p in sorted((DADOS / 'componentes').glob('*')) if (p / 'produtos.json').exists()}}
MAX_LINHAS = 30
QUEDA_MIN, JANELA = 5, 7      # a mesma regra da queda de app/seguir.js
REPETE = 0.97                 # depois de avisado, só avisa de novo se cair mais 3% ou se subir acima do alvo e voltar


# ---------------------------------------------------------------- preços
def efetivo(l):
    v = [float(l[c]) for c in ('pix', 'oferta') if l.get(c) and float(l[c]) > 0]
    return min(v) if v else None


def ler_tipo(tipo):
    """(catálogo, linhas de preço por produto, dias de leitura) de um tipo de peça."""
    pasta = PASTAS[tipo]
    catalogo = json.loads((pasta / 'produtos.json').read_text(encoding='utf-8'))
    linhas = {}
    for l in sorted(ler_csv(pasta / 'precos.csv'), key=lambda l: l['data']):
        linhas.setdefault(l['id'], []).append(l)
    dias = sorted({l['data'] for v in linhas.values() for l in v} | {p['visto_ultimo'] for p in catalogo.values() if p.get('visto_ultimo')})
    return catalogo, linhas, dias


def grupo_de(tipo, p):
    return f'{p.get("tipo")} {p.get("gb")} GB' if tipo == 'ram' else p.get('grupo')


class Precos:
    """Preços da última leitura, lidos uma vez por tipo."""

    def __init__(self):
        self.lidos = {}

    def hoje(self, tipo):
        if tipo not in self.lidos:
            catalogo, linhas, dias = ler_tipo(tipo)
            itens = {}
            for ident, p in catalogo.items():
                l = linhas.get(ident, [None])[-1]
                a_venda = l and p.get('visto_ultimo') == dias[-1] and l['disponivel'] == '1'
                itens[ident] = {**p, 'preco': efetivo(l) if a_venda else None, 'dia': dias[-1]}
            self.lidos[tipo] = itens
        return self.lidos[tipo]

    def eua(self):
        if 'eua' not in self.lidos:
            self.lidos['eua'] = {l['id']: l for l in ler_csv(DADOS / 'eua' / 'produtos.csv')}
        return self.lidos['eua']


def limpo(texto, n=110):
    """Nome do catálogo sem nada que vire menção, link ou HTML no comentário."""
    t = re.sub(r'[<>`*_\[\]|@#\\]', ' ', str(texto or ''))
    return re.sub(r'\s+', ' ', t).strip()[:n]


def dinheiro(v, moeda='R$'):
    return f'{moeda} ' + f'{v:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def numero_br(texto):
    """'3.500,00', '3500', '3500.50' e '3.500' em número."""
    t = texto.strip()
    if ',' in t:
        t = t.replace('.', '').replace(',', '.')
    elif re.fullmatch(r'\d{1,3}(\.\d{3})+', t):
        t = t.replace('.', '')
    try:
        v = float(t)
    except ValueError:
        return None
    return v if 0 < v < 1e6 else None


# ---------------------------------------------------------------- alvos escritos na Issue
LINHA = re.compile(r'^\s*[-*]\s*([^|]{3,400}?)\s*\|\s*(R\$|US\$)\s*([\d.,]{1,12})\s*(?:\|.*)?$')
ITEM = re.compile(r'([a-z-]{2,12}):(\d{1,12})')


def ler_alvos(corpo):
    """(alvos, linhas que parecem alvo e não foram entendidas)."""
    alvos, ruins, vistos = [], 0, set()
    for linha in (corpo or '').splitlines():
        if not re.match(r'^\s*[-*]\s.*\|', linha):
            continue
        m = LINHA.match(linha)
        alvo = m and interpretar(m.group(1).strip(), m.group(2), numero_br(m.group(3)))
        if not alvo:
            ruins += 1
        elif alvo['chave'] not in vistos and len(alvos) < MAX_LINHAS:
            vistos.add(alvo['chave'])
            alvos.append(alvo)
    return alvos, ruins


def interpretar(chave, moeda, valor):
    if not valor:
        return None
    if moeda == 'US$':
        m = re.fullmatch(r'eua:(\d{1,12})', chave)
        return {'modo': 'eua', 'id': m.group(1), 'chave': chave, 'alvo': valor, 'moeda': moeda} if m else None
    base = {'alvo': valor, 'moeda': 'R$'}
    m = re.fullmatch(r'grupo ([a-z-]{2,12}):([\w .()"+-]{1,40})', chave)
    if m:
        return {**base, 'modo': 'grupo', 'tipo': m.group(1), 'grupo': m.group(2), 'chave': chave} if m.group(1) in PASTAS else None
    soma = chave.startswith('soma ')
    itens = [ITEM.fullmatch(p.strip()) for p in chave.removeprefix('soma ').split('+')]
    if not all(itens) or len(itens) > 15 or (len(itens) > 1 and not soma):
        return None
    itens = [i.groups() for i in itens]
    if any(t not in PASTAS for t, _ in itens):
        return None
    return {**base, 'modo': 'soma' if soma else 'produto', 'itens': itens, 'chave': chave}


def medir(alvo, precos):
    """{'nome', 'preco' (None = sem estoque ou fora do catálogo), 'link', 'dia'} de um alvo; None se ele não existe."""
    if alvo['modo'] == 'eua':
        p = precos.eua().get(alvo['id'])
        return p and {'nome': limpo(p['nome']), 'preco': float(p['usd']), 'link': p['link'], 'dia': p['data'], 'onde': limpo(p['loja'])}
    if alvo['modo'] == 'grupo':
        do_grupo = [p for p in precos.hoje(alvo['tipo']).values() if grupo_de(alvo['tipo'], p) == alvo['grupo']]
        if not do_grupo:
            return None
        a_venda = [p for p in do_grupo if p['preco'] and not p.get('marketplace')]
        if not a_venda:
            return {'nome': limpo(alvo['grupo']), 'preco': None, 'link': None, 'dia': do_grupo[0]['dia']}
        p = min(a_venda, key=lambda p: p['preco'])
        return {'nome': limpo(p['titulo']), 'preco': p['preco'], 'link': p['link'], 'dia': p['dia'], 'grupo': limpo(alvo['grupo'])}
    itens = [precos.hoje(t).get(i) for t, i in alvo['itens']]
    if not all(itens):
        return None
    if alvo['modo'] == 'produto':
        p = itens[0]
        return {'nome': limpo(p['titulo']), 'preco': p['preco'], 'link': p['link'], 'dia': p['dia']}
    total = None if any(p['preco'] is None for p in itens) else round(sum(p['preco'] for p in itens), 2)
    return {'nome': f'Total de {len(itens)} peças', 'preco': total, 'link': SITE + 'meu-pc.html', 'dia': itens[0]['dia']}


def data_br(iso):
    return '/'.join(reversed(iso.split('-')))


def descrever(alvo, m):
    nome = f'[{m["nome"]}]({m["link"]})' if m.get('link') else m['nome']
    return f'{m["grupo"]}: {nome}' if m.get('grupo') else nome


def decidir(alvos, avisados, precos):
    """O que avisar agora. Devolve (linhas do comentário, novo estado desta Issue)."""
    linhas, novo = [], {}
    for a in alvos:
        m = medir(a, precos)
        antes = avisados.get(a['chave'])
        if not m or m['preco'] is None:
            # Sem estoque não é preço alto: guarda o que já foi avisado, para não repetir quando voltar igual.
            if antes:
                novo[a['chave']] = antes
            continue
        if m['preco'] > a['alvo']:
            continue
        if antes and m['preco'] > antes * REPETE:
            novo[a['chave']] = antes
            continue
        novo[a['chave']] = m['preco']
        onde = f' ({m["onde"]})' if m.get('onde') else ''
        linhas.append(f'- **{dinheiro(m["preco"], a["moeda"])}** em {data_br(m["dia"])}{onde}, alvo {dinheiro(a["alvo"], a["moeda"])}: {descrever(a, m)}')
    return linhas, novo


# ---------------------------------------------------------------- GitHub
def api(metodo, caminho, corpo=None):
    req = urllib.request.Request(f'https://api.github.com/repos/{os.environ["GITHUB_REPOSITORY"]}/{caminho}', method=metodo,
                                 data=json.dumps(corpo).encode() if corpo is not None else None,
                                 headers={'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Accept': 'application/vnd.github+json',
                                          'Content-Type': 'application/json', 'User-Agent': 'monitor-de-precos'})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read() or 'null')


def e_aviso(issue):
    return 'pull_request' not in issue and (issue['title'].strip().lower().startswith(TITULO.lower())
                                            or any(e['name'] == ETIQUETA for e in issue.get('labels', [])))


def conferir():
    estado = json.loads(ESTADO.read_text(encoding='utf-8')) if ESTADO.exists() else {}
    precos, novo, pagina = Precos(), {}, 1
    while pagina <= 10:
        issues = api('GET', f'issues?state=open&per_page=100&page={pagina}')
        for i in filter(e_aviso, issues):
            n = str(i['number'])
            linhas, novo[n] = decidir(ler_alvos(i['body'])[0], estado.get(n, {}), precos)
            if linhas:
                try:
                    api('POST', f'issues/{n}/comments', {'body': 'Chegou ao seu alvo:\n\n' + '\n'.join(linhas)
                        + f'\n\nConfira na loja antes de comprar: o preço pode mudar no mesmo dia. Para parar os avisos, feche esta Issue. [Monitor de preços]({SITE})'})
                except OSError as erro:      # tenta de novo amanhã
                    print(f'Issue {n}: não consegui comentar ({erro})', file=sys.stderr)
                    novo[n] = estado.get(n, {})
            print(f'Issue {n}: {len(linhas)} alvo(s) atingido(s)')
        if len(issues) < 100:
            break
        pagina += 1
    ESTADO.write_text(json.dumps({k: v for k, v in sorted(novo.items()) if v}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def texto_confirmacao(corpo, precos):
    alvos, ruins = ler_alvos(corpo)
    linhas, perdidos = [], 0
    for a in alvos:
        m = medir(a, precos)
        if not m:
            perdidos += 1
            continue
        hoje = 'sem estoque na última leitura' if m['preco'] is None else f'na última leitura estava a {dinheiro(m["preco"], a["moeda"])}'
        linhas.append(f'- {descrever(a, m)}: aviso em **{dinheiro(a["alvo"], a["moeda"])}** ou menos ({hoje})')
    t = MARCA + '\n'
    if linhas:
        t += ('Aviso ligado. Confiro os preços uma vez por dia, de manhã (os dos EUA mudam uma vez por semana), e comento aqui quando chegar ao alvo. '
              'O GitHub manda o comentário para o seu e-mail.\n\n' + '\n'.join(linhas)
              + '\n\nPara mudar um alvo, edite o valor no texto da Issue. Para parar, feche a Issue.')
    else:
        t += f'Não encontrei nenhum alvo no texto. O jeito mais fácil é usar o botão "Avisar por e-mail" em [Ofertas]({SITE}ofertas.html).'
    if ruins or perdidos:
        t += f'\n\n{ruins + perdidos} linha(s) ficaram de fora: formato diferente do esperado ou produto que não está no monitor.'
    return t


def confirmar(numero):
    issue = api('GET', f'issues/{int(numero)}')
    if not e_aviso(issue):
        return
    texto = texto_confirmacao(issue['body'], Precos())
    ja = [c for c in api('GET', f'issues/{int(numero)}/comments?per_page=100') if c['user']['type'] == 'Bot' and c['body'].startswith(MARCA)]
    if ja:
        api('PATCH', f'issues/comments/{ja[0]["id"]}', {'body': texto})
    else:
        api('POST', f'issues/{int(numero)}/comments', {'body': texto})
        api('POST', f'issues/{int(numero)}/labels', {'labels': [ETIQUETA]})


# ---------------------------------------------------------------- feed (Atom)
def quedas(tipo, ultimos=14):
    """Dias em que o preço de um produto caiu para QUEDA_MIN% ou mais abaixo da mediana das leituras anteriores."""
    catalogo, linhas, dias = ler_tipo(tipo)
    saida = []
    for ident, ls in linhas.items():
        p = catalogo.get(ident)
        if not p:
            continue
        fim, serie, k, atual = p.get('visto_ultimo') or ls[-1]['data'], [], 0, None
        for d in dias:
            if d < ls[0]['data'] or d > fim:
                continue
            while k < len(ls) and ls[k]['data'] <= d:
                atual, k = ls[k], k + 1
            serie.append((d, efetivo(atual) if atual['disponivel'] == '1' else None))
        for n, (d, v) in enumerate(serie):
            ant = [x for _, x in serie[:n] if x is not None][-JANELA:]
            if d not in dias[-ultimos:] or v is None or len(ant) < 3 or v == ant[-1]:
                continue
            med = statistics.median(ant)
            if v <= med * (1 - QUEDA_MIN / 100):
                saida.append({'tipo': tipo, 'id': ident, 'dia': d, 'preco': v, 'antes': med, 'pct': (1 - v / med) * 100, 'titulo': p['titulo'], 'link': p['link']})
    return saida


def feed(limite=60):
    itens = sorted((q for t in PASTAS for q in quedas(t)), key=lambda q: (q['dia'], q['pct']), reverse=True)[:limite]
    quando = (itens[0]['dia'] if itens else '2026-12-23') + 'T10:00:00-03:00'
    partes = ['<?xml version="1.0" encoding="utf-8"?>', '<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="pt-BR">',
              '<title>Monitor de preços: quedas do dia</title>', f'<id>{SITE}ofertas.xml</id>', f'<link rel="self" href="{SITE}ofertas.xml"/>',
              f'<link href="{SITE}ofertas.html"/>', f'<updated>{quando}</updated>', '<author><name>Monitor de preços (maGbRAIN)</name></author>']
    for q in itens:
        attr = escape(q['link'], {'"': '&quot;'})
        partes.append(f'<entry><title>{escape(dinheiro(q["preco"]))} (−{q["pct"]:.0f}%): {escape(q["titulo"][:140])}</title><id>{SITE}ofertas.xml#{q["tipo"]}-{q["id"]}-{q["dia"]}</id>'
                      f'<link href="{attr}"/><updated>{q["dia"]}T10:00:00-03:00</updated>'
                      f'<summary>Preço típico das leituras anteriores: {escape(dinheiro(q["antes"]))}. Lido na KaBuM em {data_br(q["dia"])}.</summary></entry>')
    (DADOS.parent / 'ofertas.xml').write_text('\n'.join(partes + ['</feed>']) + '\n', encoding='utf-8')
    print(f'feed: {len(itens)} quedas')


if __name__ == '__main__':
    partes = sys.argv[1:] or ['feed']
    if partes[0] == 'confirmar':
        confirmar(partes[1])
    else:
        for parte in partes:
            {'conferir': conferir, 'feed': feed}[parte]()
