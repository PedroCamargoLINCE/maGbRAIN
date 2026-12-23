"""Preços das peças de PC no Brasil, menos a memória (REP-0026). Só biblioteca padrão.

Dois modos (o diário para todas as peças de COMPONENTES; o histórico só para gpu, cpu e ssd):
- diário (padrão): lê o catálogo da KaBuM (API pública do site), reconhece o modelo de cada produto
  pelo título e grava em app/dados/componentes/<componente>/:
    produtos.json  um registro por produto já visto;
    precos.csv     uma linha por produto só quando o preço ou o estoque muda;
    indice.csv     por dia e grupo (modelo de placa, modelo de processador, tipo e capacidade de SSD):
                   mediana, quartis e, no SSD, mediana de R$ por TB.
- --historico: o mesmo, a partir de cópias antigas das páginas da KaBuM, Pichau e Terabyte guardadas
  no Arquivo da Internet. Grava arquivo.csv (cada leitura, com link da cópia) e indice_arquivo.csv (por mês).

Nenhum valor é estimado: produto que o título não deixa reconhecer fica de fora.
Uso: python componentes.py [--so gpu,cpu,ssd] [--data AAAA-MM-DD]
     python componentes.py --historico [--so gpu] [--desde 2024-12] [--max-produtos 80] [--minutos 120]
"""
import argparse, datetime as dt, json, re, statistics, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from coletar import baixar, gravar_csv, ler_csv, numero, quartis, DADOS  # noqa: E402

PASTA = DADOS / 'componentes'
KABUM = ('https://servicespub.prod.api.aws.grupokabum.com.br/catalog/v2/products-by-category/'
         '{categoria}?page_number={pagina}&page_size=100&facet_filters=&sort=most_searched')
# Anúncios que caem na categoria mas não são a peça avulsa.
NAO_E_PECA = re.compile(r'\bkit\b|pc gamer|computador|notebook|placa[ -]m[aã]e|combo|upgrade|water ?cooler|'
                        r'cooler (?:para|p/)|suporte (?:de|para) (?:placa|gpu|vga)|\bcabo\b|adaptador|riser|gabinete|'
                        r'externo|port[aá]til|\bcase\b|enclosure|\bdock|gaveta|dissipador|heatsink|\bxeon\b|servidor', re.I)


# ---------------------------------------------------------------- reconhecer o modelo pelo título
def _limpo(titulo):
    return re.sub(r'[-_/]+', ' ', titulo)


def classificar_gpu(titulo):
    """Chip da placa de vídeo ('RTX 4060', 'RX 7600 XT', 'Arc B580'), fabricante e memória de vídeo."""
    t = _limpo(titulo)
    if NAO_E_PECA.search(t) or re.search(r'quadro|workstation|\bRTX\s*A\d|tesla|mineração|mining', t, re.I):
        return None
    m = re.search(r'\b(RTX|GTX)\s*(\d{3,4})\s*(Ti\s*Super|Ti|Super)?\b', t, re.I)
    if m:
        sufixo = ' ' + ' '.join(w.capitalize() if w.lower() != 'ti' else 'Ti' for w in m.group(3).split()) if m.group(3) else ''
        grupo, marca = f'{m.group(1).upper()} {m.group(2)}{sufixo}', 'NVIDIA'
    else:
        m = re.search(r'\bRX\s*(\d{3,4})\s*(XTX|XT|GRE)?\b', t, re.I)
        if m:
            grupo, marca = f'RX {m.group(1)}' + (f' {m.group(2).upper()}' if m.group(2) else ''), 'AMD'
        else:
            m = re.search(r'\bArc\s*([AB]\d{3})\b', t, re.I)
            if not m:
                return None
            grupo, marca = f'Arc {m.group(1).upper()}', 'Intel'
    vram = re.search(r'(\d{1,2})\s*GB?\b(?!\s*/?s)', t, re.I)
    return {'grupo': grupo, 'marca': marca, 'vram': int(vram.group(1)) if vram and 1 <= int(vram.group(1)) <= 48 else None}


def classificar_cpu(titulo):
    """Modelo do processador ('Ryzen 5 5600X', 'Core i5-12400F', 'Core Ultra 5 225F') e fabricante."""
    t = _limpo(titulo)
    if NAO_E_PECA.search(t):
        return None
    m = re.search(r'\bRyzen\s*([3579])\s*(?:PRO\s*)?(?:R[3579]\s*)?(\d{4}[A-Z0-9]{0,4})\b', t, re.I)
    if m:
        return {'grupo': f'Ryzen {m.group(1)} {m.group(2).upper()}', 'marca': 'AMD'}
    m = re.search(r'\b(?:Core\s*)?Ultra\s*([3579])\s*(\d{3}[A-Z]{0,2})\b', t, re.I)
    if m:
        return {'grupo': f'Core Ultra {m.group(1)} {m.group(2).upper()}', 'marca': 'Intel'}
    m = re.search(r'\b(?:Core\s*)?i([3579])\s*(?:G\d{1,2}\s*)?(\d{4,5}[A-Z]{0,3})\b', t, re.I)
    if m and re.search(r'\bCore\b|\bIntel\b|processador', t, re.I):
        return {'grupo': f'Core i{m.group(1)}-{m.group(2).upper()}', 'marca': 'Intel'}
    return None


# Faixas de capacidade do SSD: o mesmo produto sai como 480, 500 ou 512 GB conforme a marca.
FAIXAS_SSD = [(100, 130, '120 GB'), (230, 260, '240-256 GB'), (470, 520, '480-512 GB'), (900, 1030, '1 TB'),
              (1900, 2100, '2 TB'), (3800, 4200, '4 TB'), (7600, 8400, '8 TB')]


def classificar_ssd(titulo):
    """Tipo (NVMe ou SATA), capacidade em GB e faixa ('NVMe 1 TB')."""
    t = _limpo(titulo)
    if NAO_E_PECA.search(t) or re.search(r'pen ?drive|cart[aã]o|micro ?sd|\bSSHD\b', t, re.I) or not re.search(r'\bSSD\b', t, re.I):
        return None
    cap = re.search(r'(\d+(?:[.,]\d+)?)\s*(TB|GB)\b', t, re.I)
    if not cap:
        return None
    gb = float(cap.group(1).replace(',', '.')) * (1000 if cap.group(2).upper() == 'TB' else 1)
    if re.search(r'nvme|pcie|pci e|gen ?[345]', t, re.I):
        tipo = 'NVMe'
    elif re.search(r'sata|2[.,]5', t, re.I):
        tipo = 'SATA'
    else:
        return None
    faixa = next((nome for lo, hi, nome in FAIXAS_SSD if lo <= gb <= hi), None)
    if not faixa:
        return None
    return {'grupo': f'{tipo} {faixa}', 'tipo': tipo, 'gb': int(gb)}


# ---- placa-mãe, fonte, gabinete, cooler, monitor e HD (as peças que completam o PC)
CHIPS_INTEL = {'LGA1851': r'[BHZ]8[1-9]\d', 'LGA1700': r'[BHZ](?:6[1-9]|7[1-9])\d', 'LGA1200': r'[BHZ](?:4[1-9]|5[1-9])\d',
               'LGA1151': r'[BHZ]3[1-9]\d'}
CHIPS_AMD = {'AM5': r'(?:A620|B650|X670|B840|B850|X870)E?', 'AM4': r'(?:A320|B350|X370|B450|X470|A520|B550|X570)'}


def _formato(t):
    """Formato da placa-mãe ou o maior que o gabinete aceita: 'E-ATX', 'ATX', 'Micro-ATX' ou 'Mini-ITX'. None se o título não diz."""
    achados = {'E-ATX': r'\be ?atx\b|extended atx', 'Mini-ITX': r'mini ?itx|\bm ?itx\b|\bitx\b', 'Micro-ATX': r'micro ?atx|\bm ?atx\b|\bu?atx micro\b|micro atx'}
    tem = [f for f, r in achados.items() if re.search(r, t, re.I)]
    # "ATX" sozinho, sem contar o pedaço de "Micro ATX", "mATX", "E-ATX" e "Mini ATX".
    resto = re.sub(r'(?:micro|mini|extended|\bm|\be) ?atx', ' ', t, flags=re.I)
    if re.search(r'\batx\b', resto, re.I):
        tem.append('ATX')
    return tem


def classificar_placa_mae(titulo):
    """Chipset e soquete ('B650 (AM5)'), tipo de memória e formato."""
    t = _limpo(titulo)
    if not re.search(r'placa ?m[aã]e|motherboard', t, re.I) or re.search(r'\bkit\b|combo|upgrade|servidor|notebook|\bcom processador|\+ ?processador|gabinete', t, re.I):
        return None
    for tabela in (CHIPS_AMD, CHIPS_INTEL):
        for soq, chips in tabela.items():
            m = re.search(rf'\b({chips})(?!\d)', t, re.I)
            if not m:
                continue
            escrito = re.search(r'\b(AM[45])\b|LGA\s?(\d{4})', t, re.I)
            if escrito and (escrito.group(1) or 'LGA' + (escrito.group(2) or '')).upper() != soq:
                return None  # o título se contradiz: melhor não arriscar o encaixe
            chip = m.group(1).upper()
            ddr = sorted(set(re.findall(r'\bDDR([345])\b', t, re.I)))
            ddr = f'DDR{ddr[0]}' if len(ddr) == 1 else {'AM5': 'DDR5', 'LGA1851': 'DDR5', 'AM4': 'DDR4'}.get(soq)
            formas = _formato(t)
            # Sem o formato por extenso, o M depois do chipset (B550M) é micro-ATX e o I (B650I), mini-ITX.
            letra = re.search(rf'\b{chip}([MI])\b', t, re.I)
            forma = formas[0] if formas else {'M': 'Micro-ATX', 'I': 'Mini-ITX'}.get(letra.group(1).upper()) if letra else None
            return {'grupo': f'{chip} ({soq})', 'soquete': soq, 'ddr': ddr, 'forma': forma, 'marca': 'AMD' if soq.startswith('AM') else 'Intel'}
    return None


def classificar_fonte(titulo):
    """Potência e selo 80 Plus ('650 W Bronze')."""
    t = _limpo(titulo)
    if not re.match(r'\W*fonte\b', t, re.I) or re.search(r'notebook|carregador|\bkit\b|gabinete|colmeia|chaveada|\bTFX\b|\bSFX\b|\bflex\b|adaptador|fita|cftv|roteador|testador|nobreak', t, re.I):
        return None
    w = [int(x) for x in re.findall(r'(?:\b|[a-z])(\d{3,4})\s*w(?:at?t?s|ts)?\b', t, re.I)] or [int(x) for x in re.findall(r'\b[A-Z]{1,4}(\d{3,4})[A-Z]{0,3}\b', t) if int(x) % 50 == 0]
    w = [x for x in w if 200 <= x <= 2000]
    if not w:
        return None
    certificada = re.search(r'80\s*(?:\+|plus)|cybenetics', t, re.I)
    selo = re.search(r'\b(titanium|platinum|gold|silver|bronze|white|standard)\b', t, re.I) if certificada else None
    selo = selo.group(1).capitalize().replace('Standard', 'White') if selo else 'White' if certificada else None
    return {'grupo': f'{w[0]} W {selo or "sem selo"}', 'watts': w[0], 'selo': selo}


def classificar_gabinete(titulo):
    """Maior placa-mãe que o gabinete aceita ('ATX', 'Micro-ATX' ou 'Mini-ITX')."""
    t = _limpo(titulo)
    if not re.search(r'\bgabinete\b', t, re.I) or re.search(r'\bkit\b(?! ?\d* ?(?:fans?|coolers?|ventoinhas?))|^\W*(?:suporte|painel|filtro|vidro)|rack|servidor|\bpc gamer\b|computador|adaptador', t, re.I):
        return None
    formas = _formato(t)
    ordem = ['E-ATX', 'ATX', 'Micro-ATX', 'Mini-ITX']
    if formas:
        forma = min(formas, key=ordem.index)
    elif re.search(r'full tower', t, re.I):
        forma = 'E-ATX'
    elif re.search(r'mid tower', t, re.I):
        forma = 'ATX'
    elif re.search(r'mini tower', t, re.I):
        forma = 'Micro-ATX'
    else:
        return None
    return {'grupo': 'ATX' if forma == 'E-ATX' else forma, 'forma': forma, 'com_fonte': bool(re.search(r'com fonte|c/ ?fonte|fonte \d{3}', t, re.I) and not re.search(r'sem fonte', t, re.I))}


def classificar_cooler(titulo):
    """'Air cooler' ou 'Water cooler 240 mm' (só para processador; ventoinha avulsa fica de fora)."""
    t = _limpo(titulo)
    if re.search(r'notebook|pasta t[eé]rmica|cooler fan|\bfan\b(?!s? argb).*gabinete|ventoinha|\bkit\b.*\bfans?\b(?!.*(?:water|air))|suporte|bracket|\bram\b|\bssd\b|placa de v[ií]deo|para gabinete|base ', t, re.I):
        return None
    agua = re.search(r'water ?cooler|l[ií]quid|\baio\b|watercooler', t, re.I)
    if agua:
        # O título também traz o tamanho das ventoinhas ("360, 3x 120mm"): vale o maior, que é o do radiador.
        mm = max((int(x) for x in re.findall(r'(?:\b|[A-Z])(120|140|240|280|360|420)(?:mm)?\b', t)), default=None)
        return {'grupo': f'Water cooler {mm} mm', 'mm': mm, 'ar': False} if mm else None
    if re.search(r'air ?cooler|cooler (?:para|p/|de) (?:processador|cpu)|cooler (?:processador|cpu)|dissipador (?:para|de) (?:processador|cpu)', t, re.I):
        tdp = [int(x) for x in re.findall(r'\b(\d{2,3})\s*w\b', t, re.I) if 35 <= int(x) <= 300]
        return {'grupo': 'Air cooler', 'mm': None, 'ar': True, 'tdp': max(tdp) if tdp else None}
    return None


def classificar_monitor(titulo):
    """Tamanho e resolução ('27" 1440p'), taxa e tipo de tela."""
    t = titulo.replace('”', '"').replace('“', '"').replace("''", '"').replace('′′', '"').replace('″', '"')
    if not re.search(r'\bmonitor\b', t, re.I) or re.search(r'suporte|\bcabo\b|card[ií]aco|port[aá]til|\bbra[cç]o\b|pel[ií]cula|\bkit\b|press[aã]o|retorno|\bbab[aá]\b|\btouch\b|interativo', t, re.I):
        return None
    pol = re.search(r'\b(\d{2})(?:[.,](\d))?\s*(?:"|pol|polegadas|\')', t, re.I)
    if not pol or not 17 <= int(pol.group(1)) <= 57:
        return None
    # 23,8" é vendido como 24" e 31,5" como 32".
    tam = round(float(f'{pol.group(1)}.{pol.group(2) or 0}') + 0.01)
    if re.search(r'\b4k\b|\buhd\b|3840', t, re.I):
        res = '4K'
    elif re.search(r'uwqhd|wqhd ultra|3440', t, re.I):
        res = '1440p ultrawide'
    elif re.search(r'\b(?:w?qhd|2k|quad ?hd)\b|2560 ?x ?1440|1440p', t, re.I):
        res = '1440p'
    elif re.search(r'full ?hd|\bfhd\b|1920|1080p', t, re.I):
        res = '1080p ultrawide' if re.search(r'ultra ?wide|2560 ?x ?1080', t, re.I) else '1080p'
    else:
        return None
    if tam in (34, 35) and res == '1440p':
        res = '1440p ultrawide'   # nesses tamanhos, "QHD" é 3440 x 1440
    hz = re.search(r'\b(\d{2,3})\s*hz\b', t, re.I)
    painel = re.search(r'\b(qd[- ]?oled|oled|ips|va|tn)\b', t, re.I)
    return {'grupo': f'{tam}" {res}', 'pol': tam, 'res': res, 'hz': int(hz.group(1)) if hz else None,
            'painel': painel.group(1).upper().replace(' ', '-') if painel else None}


def classificar_hd(titulo):
    """Capacidade do HD interno de computador ('2 TB')."""
    t = _limpo(titulo)
    if not re.search(r'\bhdd?\b|disco r[ií]gido', t, re.I) or re.search(r'extern|port[aá]til|\bcase\b|gaveta|dock|adaptador|\bcabo\b|\bssd\b|notebook|\bsas\b|servidor|2[.,]5|fonte|suporte|\bkit\b|recondicionad|refurbished', t, re.I):
        return None
    cap = re.search(r'\b(\d{1,2})\s*TB\b', t, re.I)
    if cap:
        return {'grupo': f'{cap.group(1)} TB', 'gb': int(cap.group(1)) * 1000}
    cap = re.search(r'\b(500|320|250)\s*GB\b', t, re.I)
    return {'grupo': f'{cap.group(1)} GB', 'gb': int(cap.group(1))} if cap else None


COMPONENTES = {
    'gpu': {'nome': 'placa de vídeo', 'categoria': 'hardware/placa-de-video-vga', 'classificar': classificar_gpu,
            'arquivo': {'KaBuM': ('www.kabum.com.br/produto/', r'original:.*placa-de-video.*'),
                        'Pichau': ('www.pichau.com.br/placa-de-video', r'original:.*(rtx|gtx|rx-?\d).*'),
                        'Terabyte': ('www.terabyteshop.com.br/produto/', r'original:.*placa-de-video.*')}},
    'cpu': {'nome': 'processador', 'categoria': 'hardware/processadores', 'classificar': classificar_cpu,
            'arquivo': {'KaBuM': ('www.kabum.com.br/produto/', r'original:.*processador.*'),
                        'Pichau': ('www.pichau.com.br/processador', r'original:.*(ryzen|core).*'),
                        'Terabyte': ('www.terabyteshop.com.br/produto/', r'original:.*processador.*')}},
    'ssd': {'nome': 'SSD', 'categoria': 'hardware/ssd-2-5', 'classificar': classificar_ssd,
            'arquivo': {'KaBuM': ('www.kabum.com.br/produto/', r'original:.*/ssd-.*'),
                        'Pichau': ('www.pichau.com.br/ssd', r'original:.*(tb|gb).*'),
                        'Terabyte': ('www.terabyteshop.com.br/produto/', r'original:.*/ssd-.*')}},
    # Só leitura diária: sem 'arquivo', ficam fora do histórico. Os ids são os de PECAS em app/painel.js.
    'placa-mae': {'nome': 'placa-mãe', 'categoria': 'hardware/placas-mae', 'classificar': classificar_placa_mae},
    'fonte': {'nome': 'fonte', 'categoria': 'hardware/fontes', 'classificar': classificar_fonte},
    'gabinete': {'nome': 'gabinete', 'categoria': 'perifericos/gabinetes', 'classificar': classificar_gabinete},
    'cooler': {'nome': 'cooler', 'categoria': 'hardware/coolers', 'classificar': classificar_cooler},
    'monitor': {'nome': 'monitor', 'categoria': 'computadores/monitores', 'classificar': classificar_monitor},
    'hd': {'nome': 'HD', 'categoria': 'hardware/disco-rigido-hd', 'classificar': classificar_hd},
}
EXTRAS = ('marca', 'vram', 'tipo', 'gb', 'soquete', 'ddr', 'forma', 'watts', 'selo', 'com_fonte', 'mm', 'ar', 'tdp', 'pol', 'res', 'hz', 'painel')


# ---------------------------------------------------------------- índice
def resumo(grupo, valores, data, fonte, gbs=None):
    p25, p75 = quartis(valores)
    linha = {'data': data, 'grupo': grupo, 'n': len(valores), 'mediana': round(statistics.median(valores), 2),
             'p25': round(p25, 2), 'p75': round(p75, 2), 'mediana_por_tb': '', 'fonte': fonte}
    if gbs:
        linha['mediana_por_tb'] = round(statistics.median(v / (g / 1000) for v, g in zip(valores, gbs)), 2)
    return linha


def indice(comp, itens, data, fonte):
    """itens: dicionários com 'grupo', 'preco' e, no SSD, 'gb' e 'tipo'. Uma linha por grupo; no SSD também 'NVMe' e 'SATA'."""
    grupos = {}
    for i in itens:
        grupos.setdefault(i['grupo'], []).append(i)
        if comp == 'ssd':
            grupos.setdefault(i['tipo'], []).append(i)
    saida = []
    for grupo, g in sorted(grupos.items()):
        valores = [float(i['preco']) for i in g]
        saida.append(resumo(grupo, valores, data, fonte, [int(i['gb']) for i in g] if comp == 'ssd' else None))
    return saida


CAMPOS_INDICE = ['data', 'grupo', 'n', 'mediana', 'p25', 'p75', 'mediana_por_tb', 'fonte']


# ---------------------------------------------------------------- diário (KaBuM)
def ler_produto(comp, item):
    a = item.get('attributes', {})
    info = COMPONENTES[comp]['classificar'](a.get('title', ''))
    if not info:
        return None
    pix = numero(a.get('price_with_discount')) or numero(a.get('price'))
    oferta = a.get('offer') if isinstance(a.get('offer'), dict) else {}
    preco_oferta = numero(oferta.get('price_with_discount')) or numero(oferta.get('price'))
    fab = a.get('manufacturer')
    return dict(info, id=str(item.get('id')), titulo=a.get('title', '').strip(),
                link='https://www.kabum.com.br/produto/%s/%s' % (item.get('id'), a.get('product_link', '')),
                fabricante=fab.get('name') if isinstance(fab, dict) else None,
                marketplace=bool(a.get('is_marketplace')), disponivel=bool(a.get('available')),
                cheio=numero(a.get('price')), pix=pix, oferta=preco_oferta,
                efetivo=min(p for p in (pix, preco_oferta) if p) if (pix or preco_oferta) else None)


def coletar(comp):
    produtos, fora, pagina, total = [], [], 1, 1
    while pagina <= total and pagina <= 60:
        dados = json.loads(baixar(KABUM.format(categoria=COMPONENTES[comp]['categoria'], pagina=pagina)))
        total = int((dados.get('meta') or {}).get('total_pages_count') or 1)
        for item in dados.get('data', []):
            p = ler_produto(comp, item)
            if p:
                produtos.append(p)
            else:
                fora.append((item.get('attributes') or {}).get('title', ''))
        pagina += 1
        time.sleep(1.5)
    # Amostra do que ficou de fora, no registro da rodada: é por ela que se vê um título que a regra devia reconhecer.
    print(f'{comp}: {len(fora)} anúncios não reconhecidos. Exemplos: ' + ' | '.join(t[:90] for t in fora[:25]), flush=True)
    return produtos


def salvar_dia(comp, produtos, data):
    pasta = PASTA / comp
    pasta.mkdir(parents=True, exist_ok=True)
    cat_path = pasta / 'produtos.json'
    catalogo = json.loads(cat_path.read_text(encoding='utf-8')) if cat_path.exists() else {}
    extras = [k for k in EXTRAS if any(k in p for p in produtos)]
    for p in produtos:
        reg = catalogo.setdefault(p['id'], {'visto_primeiro': data})
        reg.update({k: p.get(k) for k in ['titulo', 'grupo', *extras, 'link', 'fabricante', 'marketplace']})
        reg['visto_ultimo'] = data
    cat_path.write_text(json.dumps(dict(sorted(catalogo.items())), ensure_ascii=False, indent=1), encoding='utf-8')

    campos = ['data', 'id', 'pix', 'oferta', 'cheio', 'disponivel', 'fonte']
    precos_path = pasta / 'precos.csv'
    linhas = [l for l in ler_csv(precos_path) if l['data'] != data]
    ultimo = {l['id']: l for l in linhas}
    fmt = lambda v: '' if v is None else f'{v:.2f}'
    for p in produtos:
        nova = {'data': data, 'id': p['id'], 'pix': fmt(p['pix']), 'oferta': fmt(p['oferta']),
                'cheio': fmt(p['cheio']), 'disponivel': '1' if p['disponivel'] else '0', 'fonte': 'coletor'}
        antes = ultimo.get(p['id'])
        if not antes or any(antes[k] != nova[k] for k in ('pix', 'oferta', 'cheio', 'disponivel')):
            linhas.append(nova)
    gravar_csv(precos_path, sorted(linhas, key=lambda l: (l['data'], l['id'])), campos)

    # Índice: só produtos vendidos pela própria KaBuM e em estoque, como na memória RAM.
    validos = [dict(p, preco=p['efetivo']) for p in produtos if p['disponivel'] and not p['marketplace'] and p['efetivo']]
    idx_path = pasta / 'indice.csv'
    linhas = [l for l in ler_csv(idx_path) if l['data'] != data] + indice(comp, validos, data, 'coletor')
    gravar_csv(idx_path, sorted(linhas, key=lambda l: (l['data'], l['grupo'])), CAMPOS_INDICE)
    return validos


# ---------------------------------------------------------------- histórico (Arquivo da Internet)
CAMPOS_ARQUIVO = ['data', 'loja', 'url', 'titulo', 'grupo', 'tipo', 'gb', 'preco', 'disponivel', 'metodo', 'copia']
FONTE_ARQUIVO = 'Arquivo da Internet e Common Crawl (cópias de páginas da KaBuM, Pichau e Terabyte)'


def indice_mensal(comp, linhas):
    """Por mês e grupo, a última leitura do mês de cada página em estoque; só grupos com 3 produtos ou mais."""
    from historico_arquivo import chave
    ultima = {}
    for l in linhas:
        if l.get('disponivel') == '0':
            continue
        k = (l['data'][:7], chave(l['url']))
        if k not in ultima or l['data'] > ultima[k]['data']:
            ultima[k] = l
    por_mes = {}
    for (mes, _), l in ultima.items():
        por_mes.setdefault(mes, []).append(l)
    saida = []
    for mes in sorted(por_mes):
        saida += [l for l in indice(comp, por_mes[mes], mes + '-15', FONTE_ARQUIVO) if l['n'] >= 3]
    return saida


def salvar_arquivo(comp, linhas):
    pasta = PASTA / comp
    pasta.mkdir(parents=True, exist_ok=True)
    gravar_csv(pasta / 'arquivo.csv', sorted(linhas, key=lambda l: (l['data'], l['loja'], l['url'])), CAMPOS_ARQUIVO)
    idx = indice_mensal(comp, linhas)
    gravar_csv(pasta / 'indice_arquivo.csv', idx, CAMPOS_INDICE)
    return idx


def descobrir(comp, loja, desde, limite, pausa):
    from historico_arquivo import cdx, chave, titulo_do_endereco
    prefixo, filtro = COMPONENTES[comp]['arquivo'][loja]
    linhas = cdx({'url': prefixo, 'matchType': 'prefix', 'output': 'json', 'from': desde.replace('-', ''),
                  'filter': ['statuscode:200', filtro], 'fl': 'original,timestamp', 'limit': '30000'}, pausa)
    contagem = {}
    for l in linhas:
        info = COMPONENTES[comp]['classificar'](titulo_do_endereco(l['original']))
        if not info:
            continue
        c = contagem.setdefault(chave(l['original']), {'url': l['original'], 'n': 0, **info})
        c['n'] += 1
    return sorted(contagem.values(), key=lambda c: -c['n'])[:limite]


def historico(comp, args, fim):
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from historico_arquivo import baixar as baixar_arq, chave, copias_mensais, ler_preco, titulo_do_endereco
    pasta = PASTA / comp
    pasta.mkdir(parents=True, exist_ok=True)
    linhas = ler_csv(pasta / 'arquivo.csv')
    sem_preco_path = pasta / 'arquivo_sem_preco.txt'
    sem_preco = set(sem_preco_path.read_text(encoding='utf-8').split()) if sem_preco_path.exists() else set()
    lidas = {l['copia'] for l in linhas} | sem_preco
    novas, vistos = 0, set()
    hoje = dt.date.today()
    recente = (hoje.replace(day=1) - dt.timedelta(days=170)).strftime('%Y-%m')
    janelas = [recente, args.desde] if recente > args.desde else [args.desde]

    def ler(loja, p, c):
        marca = f'https://web.archive.org/web/{c["timestamp"]}/{c["original"]}'
        time.sleep(args.pausa)
        lido = ler_preco(baixar_arq(f'https://web.archive.org/web/{c["timestamp"]}id_/{c["original"]}', tentativas=3, pausa=args.pausa))
        if not lido:
            return marca, None
        ts = c['timestamp']
        return marca, {'data': f'{ts[:4]}-{ts[4:6]}-{ts[6:8]}', 'loja': loja, 'url': p['url'],
                       'titulo': titulo_do_endereco(p['url']), 'grupo': p['grupo'], 'tipo': p.get('tipo', ''),
                       'gb': p.get('gb', ''), 'preco': f'{lido[0]:.2f}', 'disponivel': lido[2], 'metodo': lido[1], 'copia': marca}

    with ThreadPoolExecutor(max_workers=max(1, args.paralelo)) as pool:
        for janela in janelas:
            for loja in COMPONENTES[comp]['arquivo']:
                if fim and time.time() > fim:
                    break
                try:
                    produtos = descobrir(comp, loja, janela, args.max_produtos, args.pausa)
                except Exception as erro:  # noqa: BLE001
                    print(f'{comp} {loja}: não consegui listar as páginas arquivadas desde {janela} ({erro})', file=sys.stderr)
                    continue
                print(f'{comp} {loja}: {len(produtos)} páginas com cópias desde {janela}', flush=True)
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
                    pendentes = [c for c in copias if f'https://web.archive.org/web/{c["timestamp"]}/{c["original"]}' not in lidas]
                    for t in as_completed([pool.submit(ler, loja, p, c) for c in pendentes]):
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
                    salvar_arquivo(comp, linhas)
    idx = salvar_arquivo(comp, linhas)
    print(f'{comp}: {len(linhas)} leituras ({novas} novas), {len(idx)} linhas no índice mensal.', flush=True)


def main():
    hoje = dt.date.today()
    ap = argparse.ArgumentParser()
    ap.add_argument('--so', default='', help='componentes separados por vírgula: gpu,cpu,ssd,placa-mae... (padrão: todos)')
    ap.add_argument('--data', default=dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date().isoformat())
    ap.add_argument('--historico', action='store_true', help='lê o Arquivo da Internet em vez da loja de hoje')
    ap.add_argument('--desde', default=f'{hoje.year - 2}-{hoje.month:02d}')
    ap.add_argument('--max-produtos', type=int, default=80, help='páginas por loja e por janela (histórico)')
    ap.add_argument('--paralelo', type=int, default=3)
    ap.add_argument('--pausa', type=float, default=1.0)
    ap.add_argument('--minutos', type=float, default=0, help='histórico: para sozinho depois desse tempo')
    args = ap.parse_args()
    comps = [c for c in args.so.split(',') if c] or [c for c in COMPONENTES if not args.historico or 'arquivo' in COMPONENTES[c]]
    fim_geral = time.time() + args.minutos * 60 if args.minutos else None
    falhas = 0
    for i, comp in enumerate(comps):
        if args.historico:
            # Divide o tempo que sobra entre os componentes que faltam, para um não gastar o tempo de todos.
            fim = time.time() + (fim_geral - time.time()) / (len(comps) - i) if fim_geral else None
            historico(comp, args, fim)
            continue
        try:
            produtos = coletar(comp)
            if not produtos:
                raise RuntimeError('nenhum produto reconhecido')
            validos = salvar_dia(comp, produtos, args.data)
            print(f'{comp}: {len(produtos)} produtos reconhecidos, {len(validos)} no índice de {args.data}')
        except Exception as erro:  # noqa: BLE001
            falhas += 1
            print(f'{comp} falhou: {erro}', file=sys.stderr)
    return 1 if falhas and falhas == len(comps) else 0


if __name__ == '__main__':
    sys.exit(main())
