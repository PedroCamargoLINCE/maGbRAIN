import importlib.util, json, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLETOR = ROOT / 'projects/REP-0026-monitor-precos/coleta/coletar.py'
if COLETOR.exists():
    spec = importlib.util.spec_from_file_location('coletar', COLETOR)
    coletar = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(coletar)
else:  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')

PAGINA = '''<h2>DRAM Spot Price</h2><p>Last Update 2026-11-30</p><table>
<tr><th>Item</th><th>Daily High</th><th>Daily Low</th><th>Session High</th><th>Session Low</th><th>Session Average</th><th>Session Change</th></tr>
<tr><td>DDR4 8Gb (1Gx8) 3200</td><td>73.50</td><td>24.00</td><td>73.50</td><td>24.00</td><td>42.429</td><td><span>&#9660;</span> -0.67 %</td></tr>
<tr><td>DDR5 16Gb (2Gx8) 4800/5600</td><td>71.00</td><td>44.50</td><td>71.00</td><td>44.50</td><td>60.00</td><td>▲ 1.20 %</td></tr></table>
<h2>DRAM Contract Price (2H Oct)</h2><table><tr><td>DDR4 8Gb 1Gx8</td><td>36.00</td><td>25.00</td><td>27.50</td><td>▲ 5.77 %</td><td>▲ 6.38 %</td></tr></table>
<h2>Module Spot Price</h2><table><tr><td>DDR4 UDIMM 16GB 3200</td><td>170</td><td>160</td><td>163.059</td><td>▼ -0.19 %</td></tr></table>'''


def item(ident, titulo, pix, cheio=None, oferta=None, marketplace=False, disponivel=True):
    return {'id': ident, 'attributes': {'title': titulo, 'price': cheio or pix, 'price_with_discount': pix,
            'offer': {'price_with_discount': oferta} if oferta else None, 'is_marketplace': marketplace,
            'available': disponivel, 'product_link': 'x', 'manufacturer': {'name': 'Kingston'}}}


class Classificar(unittest.TestCase):
    def test_kit_e_modulo(self):
        self.assertEqual(coletar.classificar('Memória Kingston Fury Beast, 8GB, 3200MHz, DDR4, CL16')['gb'], 8)
        kit = coletar.classificar('Kit Memória XPG Lancer, 32GB (2x16GB), 6000MT/s, DDR5')
        self.assertEqual((kit['tipo'], kit['gb'], kit['mhz'], kit['kit']), ('DDR5', 32, 6000, '2x16GB'))

    def test_descarta_notebook_e_servidor(self):
        for t in ['Memória Kingston 8GB DDR4 3200 Notebook', 'Memória 16GB DDR5 SODIMM', 'Memória 32GB DDR5 RDIMM ECC',
                  'Memória Rise Mode 4GB DDR3 1600']:
            self.assertIsNone(coletar.classificar(t), t)


class Kabum(unittest.TestCase):
    def test_indice_usa_preco_efetivo_e_ignora_marketplace(self):
        produtos = [coletar.ler_produto(i) for i in [
            item(1, 'Memória A 8GB DDR4 3200MHz', 800, cheio=900, oferta=650),
            item(2, 'Memória B 8GB DDR4 3200MHz', 700),
            item(3, 'Memória C 8GB DDR4 3200MHz', 100, marketplace=True),
            item(4, 'Memória D 8GB DDR4 3200MHz', 50, disponivel=False),
            item(5, 'Memória E 16GB DDR5 5600MHz', 2560)]]
        self.assertEqual(produtos[0]['efetivo'], 650)
        linhas = {(l['tipo'], l['gb']): l for l in coletar.indice(produtos, '2026-11-30')}
        self.assertEqual(linhas[('DDR4', 8)]['n'], 2)
        self.assertEqual(linhas[('DDR4', 8)]['mediana'], 675)
        self.assertEqual(linhas[('DDR5', 'todas')]['mediana_por_gb'], 160)

    def test_precos_so_grava_quando_muda(self):
        original = coletar.DADOS
        self.addCleanup(setattr, coletar, 'DADOS', original)
        with tempfile.TemporaryDirectory() as tmp:
            coletar.DADOS = Path(tmp)
            p = [coletar.ler_produto(item(1, 'Memória A 8GB DDR4 3200MHz', 800))]
            coletar.salvar_kabum(p, '2026-11-30')
            coletar.salvar_kabum(p, '2026-12-01')
            p2 = [coletar.ler_produto(item(1, 'Memória A 8GB DDR4 3200MHz', 750))]
            coletar.salvar_kabum(p2, '2026-12-02')
            linhas = coletar.ler_csv(Path(tmp) / 'precos.csv')
            self.assertEqual([(l['data'], l['pix']) for l in linhas], [('2026-11-30', '800.00'), ('2026-12-02', '750.00')])
            cat = json.loads((Path(tmp) / 'produtos.json').read_text())
            self.assertEqual(cat['1']['visto_ultimo'], '2026-12-02')
            self.assertEqual(len(coletar.ler_csv(Path(tmp) / 'indice.csv')), 6)  # 3 dias x (DDR4 todas + DDR4 8GB)


class TrendForce(unittest.TestCase):
    def test_le_spot_e_modulo_mas_nao_contrato(self):
        linhas = coletar.ler_trendforce(PAGINA)
        self.assertEqual([(l['tabela'], l['item'], l['media_usd'], l['variacao_pct']) for l in linhas], [
            ('spot', 'DDR4 8Gb (1Gx8) 3200', 42.429, -0.67),
            ('spot', 'DDR5 16Gb (2Gx8) 4800/5600', 60.0, 1.2),
            ('modulo', 'DDR4 UDIMM 16GB 3200', 163.059, -0.19)])


if __name__ == '__main__':
    unittest.main()
