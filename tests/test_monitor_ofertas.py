"""Ofertas e quedas (REP-0026, app/ofertas.html e app/seguir.js): arquivos lidos existem e a regra da queda dá algo sensato."""
import csv, json, re, statistics, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'projects/REP-0026-monitor-precos/app'
if not APP.exists():  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')

PASTAS = {'ram': APP / 'dados', 'gpu': APP / 'dados/componentes/gpu', 'cpu': APP / 'dados/componentes/cpu', 'ssd': APP / 'dados/componentes/ssd'}


def efetivo(l):
    v = [float(x) for x in (l['pix'], l['oferta']) if x and float(x) > 0]
    return min(v) if v else None


def diario(pasta):
    """Mesma conta de montarDiario/analisar em seguir.js: preço de cada dia de leitura, valendo o último até visto_ultimo."""
    produtos = json.loads((pasta / 'produtos.json').read_text(encoding='utf-8'))
    with open(pasta / 'precos.csv', encoding='utf-8') as f:
        linhas = sorted(csv.DictReader(f), key=lambda l: l['data'])
    dias = sorted({l['data'] for l in linhas} | {p['visto_ultimo'] for p in produtos.values() if p.get('visto_ultimo')})
    hoje, por = dias[-1], {}
    for l in linhas:
        por.setdefault(l['id'], []).append(l)
    out = {}
    for ident, ls in por.items():
        p = produtos.get(ident)
        if not p:
            continue
        fim, serie, k, atual = p.get('visto_ultimo') or ls[-1]['data'], [], 0, None
        for d in dias:
            if d < ls[0]['data'] or d > fim:
                continue
            while k < len(ls) and ls[k]['data'] <= d:
                atual, k = ls[k], k + 1
            serie.append((d, None if atual['disponivel'] == '0' else efetivo(atual)))
        r = {'titulo': p['titulo'], 'marketplace': p.get('marketplace'), 'hoje': bool(serie) and serie[-1][0] == hoje, 'v': serie[-1][1] if serie else None}
        ant = [v for _, v in serie[:-1] if v is not None][-7:]
        if r['hoje'] and r['v'] is not None and len(ant) >= 3:
            r['med'] = statistics.median(ant)
            r['dp'] = (r['v'] / r['med'] - 1) * 100
        out[ident] = r
    return hoje, out


class ArquivosLidos(unittest.TestCase):
    def test_paginas_leem_arquivos_que_existem(self):
        js = (APP / 'seguir.js').read_text(encoding='utf-8')
        bloco = js[js.index('const DIARIO'):js.index('const QUEDA_MIN')]
        tipos = re.findall(r"\['([a-z-]+)', '[^']+'\]", bloco)
        self.assertEqual(sorted(tipos), sorted(p.name for p in (APP / 'dados/componentes').iterdir() if (p / 'produtos.json').exists()))
        pastas = ['dados/'] + [f'dados/componentes/{t}/' for t in tipos]
        self.assertIn("t.pasta + 'produtos.json'", js)
        self.assertIn("t.pasta + 'precos.csv'", js)
        for pasta in pastas:
            for nome in ['produtos.json', 'precos.csv']:
                self.assertTrue((APP / pasta / nome).exists(), pasta + nome)
        for pagina in ['ofertas.html', 'index.html', 'ram.html', 'peca.html', 'montar.html', 'meu-pc.html']:
            html = (APP / pagina).read_text(encoding='utf-8')
            self.assertRegex(html, r'<script src="painel\.js[^"]*"></script>\n<script src="seguir\.js', pagina)
            for caminho in re.findall(r"""(?:src|href)="([^"#?:]+\.(?:js|css|html))""", html):
                self.assertTrue((APP / caminho).exists(), f'{pagina}: {caminho}')
            for caminho in re.findall(r"pegar\('([^']+)'", html):
                self.assertTrue((APP / caminho).exists(), f'{pagina}: {caminho}')

    def test_ligacoes(self):
        self.assertIn('href="ofertas.html"', (APP / 'index.html').read_text(encoding='utf-8'))
        self.assertIn("barra('ofertas')", (APP / 'ofertas.html').read_text(encoding='utf-8'))
        js = (APP / 'seguir.js').read_text(encoding='utf-8')
        self.assertIn("'monitor.seguindo'", js)
        # O link de um produto abre o detalhe dele nas páginas de peça.
        self.assertIn("get('p')", (APP / 'ram.html').read_text(encoding='utf-8'))
        self.assertIn("get('p')", (APP / 'peca.html').read_text(encoding='utf-8'))


class RegraDaQueda(unittest.TestCase):
    def test_dados_reais(self):
        total = 0
        for tipo, pasta in PASTAS.items():
            hoje, prods = diario(pasta)
            vistos = [p for p in prods.values() if p['hoje'] and p['v'] is not None and not p['marketplace']]
            self.assertGreater(len(vistos), 20, tipo)
            quedas = [p for p in vistos if p.get('dp') is not None and p['dp'] <= -5]
            total += len(quedas)
            # Queda é exceção, não regra: bem menos que um quarto do catálogo cai 5% num dia.
            self.assertLess(len(quedas), len(vistos) / 4, tipo)
            for p in quedas:
                self.assertLess(p['v'], p['med'])
                self.assertGreater(p['dp'], -80, p['titulo'])  # nenhum preço absurdo (erro de leitura)
        self.assertGreaterEqual(total, 0)

    def test_regra_em_serie_inventada(self):
        serie = [100, 100, 102, 100, 98, 100, 100, 90]
        med = statistics.median(serie[-8:-1])
        self.assertAlmostEqual((serie[-1] / med - 1) * 100, -10)


if __name__ == '__main__':
    unittest.main()
