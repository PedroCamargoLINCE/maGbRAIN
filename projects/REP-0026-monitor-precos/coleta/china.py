"""Preço de loja na China, por modelo e por mês (REP-0026). Só biblioteca padrão.

Fonte: pesquisa mensal de x1shang / frocloud-DIYPCmarket (licença CC BY 4.0): o menor preço de peça nova nas lojas da
China, em yuan, levantado à mão. Lido da cópia que o projeto tubatools-pc-price-data mantém em JSON, com crédito e licença.
É preço de lá dentro: a loja não entrega no Brasil, e a fonte não diz qual loja é.

O yuan vem do boletim de fechamento do Banco Central (cotação de venda, em reais).
Saída: app/dados/china/referencia.json, só com os modelos presentes no mês mais recente da pesquisa. Nada é estimado.
Uso: python china.py [--arquivo CÓPIA_LOCAL_DO_JSON]
"""
import argparse, datetime as dt, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import componentes  # noqa: E402
import internacional  # noqa: E402
from coletar import DADOS  # noqa: E402

URL = 'https://raw.githubusercontent.com/royluobox/tubatools-pc-price-data/main/site/data/frocloud-monthly.json'
BC = 'https://www4.bcb.gov.br/Download/fechamento/{:%Y%m%d}.csv'
DESTINO = DADOS / 'china' / 'referencia.json'


def ler_boletim(texto):
    """Cotação de venda do yuan em reais, no boletim de fechamento do Banco Central; None se a linha não estiver lá."""
    for linha in (texto or '').splitlines():
        c = linha.strip().split(';')
        if len(c) >= 6 and c[3] == 'CNY':
            return float(c[5].replace('.', '').replace(',', '.')) or None
    return None


def yuan(hoje=None, baixar=internacional.baixar):
    """(data, R$ por yuan) do último dia útil com boletim, olhando até 7 dias para trás."""
    hoje = hoje or dt.date.today()
    for atras in range(8):
        d = hoje - dt.timedelta(days=atras)
        if d.weekday() < 5:
            v = ler_boletim(baixar(BC.format(d), tentativas=1))
            if v:
                return d.isoformat(), v
    return None


def item(m):
    """Um modelo da pesquisa no vocabulário do painel, com o preço do produto inteiro; None para o que não se compara."""
    tipo, nome, preco = m['modelKey'].split('|')[0], m['name'], float(m['latestPriceCny'])
    if tipo in ('cpu', 'vga') and m['unit'] == 'CNY/item':
        peca = 'cpu' if tipo == 'cpu' else 'gpu'
        info = componentes.COMPONENTES[peca]['classificar'](re.sub(r'\b(XT|GRE)(\d+)G\b', r'\1 \2GB', nome))
        return info and {'peca': peca, 'grupo': info['grupo'], **({'vram': info['vram']} if info.get('vram') else {}), 'cny': preco}
    if tipo == 'memory' and m['unit'] == 'CNY/GB':
        x = re.search(r'(DDR[45]) (\d+)G×2', nome)
        return x and {'peca': 'ram', 'grupo': f'{x.group(1)} {2 * int(x.group(2))} GB', 'cny': round(preco * 2 * int(x.group(2)), 2)}
    if tipo == 'solid_state_drive' and m['unit'] == 'CNY/GB':
        x = re.search(r'PCIE4\.0 (\d)TB', nome)   # o 5.0 fica de fora: aqui os dois são "NVMe" e o 4.0 é o mais barato
        return x and {'peca': 'ssd', 'grupo': f'NVMe {x.group(1)} TB', 'cny': round(preco * 1000 * int(x.group(1)), 2)}
    return None


def montar(dados, cotacao):
    # Se a licença mudar, para tudo: alguém precisa olhar antes de publicar.
    if dados.get('license') != 'CC BY 4.0':
        raise ValueError(f'licença inesperada: {dados.get("license")}')
    mes = dados['dataThrough']
    itens = [i for i in (item(m) for m in dados['models'] if m['latestMonth'] == mes) if i]
    return {'mes': mes, 'fonte': 'x1shang / frocloud-DIYPCmarket', 'link': dados['sourceUrl'], 'licenca': 'CC BY 4.0',
            'copia': URL, 'cny_brl': cotacao[1], 'cny_data': cotacao[0], 'itens': itens}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--arquivo', help='cópia local do JSON, em vez de baixar')
    a = ap.parse_args(argv)
    texto = Path(a.arquivo).read_text(encoding='utf-8') if a.arquivo else internacional.baixar(URL)
    if not texto:
        print('China: sem a pesquisa; fica a última leitura.', file=sys.stderr); return 1
    antes = json.loads(DESTINO.read_text(encoding='utf-8')) if DESTINO.exists() else {}
    # Sem boletim, vale a cotação anterior; sem nenhuma, a página não usa os preços até a próxima leitura.
    r = montar(json.loads(texto), yuan() or (antes.get('cny_data'), antes.get('cny_brl')))
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(json.dumps(r, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'China: {len(r["itens"])} modelos de {r["mes"]}, yuan a R$ {r["cny_brl"]} em {r["cny_data"]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
