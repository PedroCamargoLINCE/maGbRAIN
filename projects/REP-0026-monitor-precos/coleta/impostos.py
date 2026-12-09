"""Quanto custa, em reais, uma peça comprada na China ou nos EUA (REP-0026). Só biblioteca padrão.

Dois cenários:
- importado: compra de pessoa física entregue no Brasil, no regime de tributação simplificada
  (Imposto de Importação federal + ICMS do estado, por dentro), com as regras de cada época;
- comprado nos EUA, sem importação: preço da loja + sales tax do estado americano, trazido na
  bagagem dentro da cota de US$ 1.000 (sem imposto brasileiro).

As regras ficam em REGRAS e ERAS_IOF, com a fonte de cada uma. Valores em US$ são convertidos
pela PTAX de venda do dia (Banco Central). Nada aqui é preço: só a conta sobre um preço lido.
"""
import datetime as dt

UF_PADRAO = 'SP'

# Cada era vale de 'inicio' até a véspera da próxima. Para cada era:
#   ate50 / acima50: alíquota do II para loja certificada no Remessa Conforme (PRC);
#   deducao_usd: valor descontado do II acima de US$ 50 (loja certificada);
#   nao_certificada: alíquota do II para loja fora do PRC (sem dedução, qualquer valor);
#   icms: alíquota por estado (chave '*' = demais estados).
REGRAS = [
    {'inicio': '2018-01-01', 'nome': 'Antes do Remessa Conforme',
     'ate50': 0.60, 'acima50': 0.60, 'deducao_usd': 0, 'nao_certificada': 0.60,
     'icms': {'SP': 0.18, '*': 0.18},
     'resumo': 'Tributação simplificada: 60% de II sobre produto + frete em qualquer compra de empresa; '
               'ICMS pela alíquota interna do estado (Convênio ICMS 60/18; 18% em SP). Na prática parte das '
               'encomendas passava sem cobrança, mas a conta mostra o que a lei mandava pagar.',
     'fontes': ['https://www.correios.com.br/central-de-informacoes/boletim-aos-clientes/novas-regras-declaracoes-de-importacoes-de-remessas']},
    {'inicio': '2023-08-01', 'nome': 'Remessa Conforme',
     'ate50': 0.0, 'acima50': 0.60, 'deducao_usd': 0, 'nao_certificada': 0.60,
     'icms': {'SP': 0.17, '*': 0.17},
     'resumo': 'Loja certificada: II zero até US$ 50, 60% acima; ICMS unificado em 17% (Convênio ICMS 81/23).',
     'fontes': ['https://www.fazenda.mg.gov.br/noticias/2023/2023.10.10_importacao/',
                'https://istoedinheiro.com.br/shein-e-shopee-estados-decidem-unificar-icms-sobre-compras-em-sites-estrangeiros-em-17']},
    {'inicio': '2024-08-01', 'nome': '"Taxa das blusinhas" (Lei 14.902/2024)',
     'ate50': 0.20, 'acima50': 0.60, 'deducao_usd': 20, 'nao_certificada': 0.60,
     'icms': {'SP': 0.17, '*': 0.17},
     'resumo': 'Loja certificada: II de 20% até US$ 50; 60% acima, com desconto de US$ 20 no imposto.',
     'fontes': ['https://www12.senado.leg.br/noticias/materias/2026/05/13/medida-provisoria-zera-taxa-das-blusinhas-para-importacoes-de-ate-us-50']},
    {'inicio': '2025-04-01', 'nome': 'ICMS de 20% em 10 estados',
     'ate50': 0.20, 'acima50': 0.60, 'deducao_usd': 20, 'nao_certificada': 0.60,
     'icms': {'SP': 0.17, '*': 0.17, **{uf: 0.20 for uf in ['AC', 'AL', 'BA', 'CE', 'MG', 'PB', 'PI', 'RN', 'RR', 'SE']}},
     'resumo': 'AC, AL, BA, CE, MG, PB, PI, RN, RR e SE passam o ICMS de compras internacionais para 20%; SP fica em 17%.',
     'fontes': ['https://www.infomoney.com.br/minhas-financas/taxa-das-blusinhas-veja-estados-que-sobem-o-icms-de-compras-internacionais-para-20/']},
    {'inicio': '2026-05-12', 'nome': 'MP 1.357/2026 (fim da "taxa das blusinhas")',
     'ate50': 0.0, 'acima50': 0.60, 'deducao_usd': 30, 'nao_certificada': 0.60,
     'icms': {'SP': 0.17, '*': 0.17, **{uf: 0.20 for uf in ['AC', 'AL', 'BA', 'CE', 'MG', 'PB', 'PI', 'RN', 'RR', 'SE']}},
     'resumo': 'Loja certificada: II zero até US$ 50 (pessoa física); 60% acima, com desconto de US$ 30 '
               '(Portaria MF 1.342/2026). ICMS continua.',
     'fontes': ['https://www12.senado.leg.br/noticias/materias/2026/05/13/medida-provisoria-zera-taxa-das-blusinhas-para-importacoes-de-ate-us-50',
                'https://blog.econeteditora.com.br/remessa-conforme-o-que-muda-com-a-portaria-mf-1-342-2026/']},
]

# IOF sobre compra com cartão em moeda estrangeira (vale para as lojas americanas, que cobram em US$).
ERAS_IOF = [
    ('2018-01-01', 0.0638), ('2023-01-02', 0.0538), ('2024-01-02', 0.0438), ('2025-01-02', 0.0338),
    ('2025-05-23', 0.035),   # Decreto 12.466/2025
    ('2025-06-27', 0.0338),  # decreto derrubado pelo Congresso (PDL 314/2025)
    ('2025-07-17', 0.035),   # STF restabelece o decreto (16/07/2025)
]

# Sales tax nos cenários "comprar nos EUA": estado sem imposto sobre vendas e Orlando (FL 6% + condado 0,5%).
SALES_TAX = {'sem_sales_tax': 0.0, 'orlando': 0.065}
COTA_BAGAGEM_USD = 1000


def _data(d):
    return d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d)[:10])


def regra(data):
    d = _data(data)
    vigente = None
    for r in REGRAS:
        if _data(r['inicio']) <= d:
            vigente = r
    if vigente is None:
        raise ValueError(f'sem regra para {d}')
    return vigente


def iof(data):
    d = _data(data)
    taxa = None
    for inicio, valor in ERAS_IOF:
        if _data(inicio) <= d:
            taxa = valor
    return taxa


def importado(preco_usd, ptax, data, frete_usd=0.0, certificada=True, uf=UF_PADRAO, cobra_em_usd=False):
    """Custo em R$ de uma compra internacional entregue no Brasil.

    preco_usd + frete_usd formam o valor aduaneiro. O II é calculado em US$ e convertido pela PTAX;
    o ICMS é por dentro: total = (valor + II) / (1 - ICMS). cobra_em_usd soma o IOF do cartão sobre
    o valor do produto (lojas que cobram em dólar; o AliExpress cobra em reais).
    """
    r = regra(data)
    va = preco_usd + frete_usd
    if certificada:
        aliq = r['ate50'] if va <= 50 else r['acima50']
        ii_usd = va * aliq - (r['deducao_usd'] if va > 50 else 0)
    else:
        ii_usd = va * r['nao_certificada']
    ii_usd = max(ii_usd, 0.0)
    icms = r['icms'].get(uf, r['icms']['*'])
    base = (va + ii_usd) * ptax
    total_imp = base / (1 - icms)
    icms_brl = total_imp - base
    produto_brl = va * ptax * (1 + (iof(data) if cobra_em_usd else 0))
    return {'regra': r['nome'], 'valor_brl': round(produto_brl, 2), 'ii_brl': round(ii_usd * ptax, 2),
            'icms_brl': round(icms_brl, 2), 'total_brl': round(produto_brl + ii_usd * ptax + icms_brl, 2),
            'aliquota_ii': aliq if certificada else r['nao_certificada'], 'icms': icms}


def nos_eua(preco_usd, ptax, data, cenario='orlando'):
    """Custo em R$ de comprar a peça numa loja nos EUA e trazer na bagagem (dentro da cota)."""
    com_tax = preco_usd * (1 + SALES_TAX[cenario])
    total = com_tax * ptax * (1 + iof(data))
    return {'cenario': cenario, 'sales_tax': SALES_TAX[cenario], 'iof': iof(data),
            'total_brl': round(total, 2), 'dentro_da_cota': com_tax <= COTA_BAGAGEM_USD}
