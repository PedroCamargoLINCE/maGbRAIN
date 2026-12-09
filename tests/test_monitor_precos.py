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


spec2 = importlib.util.spec_from_file_location('historico_arquivo', COLETOR.with_name('historico_arquivo.py'))
historico = importlib.util.module_from_spec(spec2)
import sys as _sys
_sys.path.insert(0, str(COLETOR.parent))
spec2.loader.exec_module(historico)


class Arquivo(unittest.TestCase):
    def test_preco_por_schema_org(self):
        html = '''<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"X",
        "offers":{"@type":"AggregateOffer","lowPrice":"389.99","highPrice":"458.81","priceCurrency":"BRL"}}</script>'''
        self.assertEqual(historico.ler_preco(html), (389.99, 'schema.org', '?'))

    def test_preco_por_json_da_loja_e_meta(self):
        self.assertEqual(historico.ler_preco('{"price":459.9,"priceWithDiscount":389.91}'), (389.91, 'priceWithDiscount', '?'))
        self.assertEqual(historico.ler_preco('<meta property="product:price:amount" content="1.299,90">'), (1299.9, 'meta', '?'))
        self.assertIsNone(historico.ler_preco('<html>sem preço</html>'))

    def test_disponibilidade(self):
        fora = '<script type="application/ld+json">{"@type":"Product","offers":{"@type":"Offer","price":"949.99","availability":"https://schema.org/OutOfStock"}}</script>'
        dentro = fora.replace('OutOfStock', 'InStock')
        self.assertEqual(historico.ler_preco(fora), (949.99, 'schema.org', '0'))
        self.assertEqual(historico.ler_preco(dentro)[2], '1')
        self.assertEqual(historico.ler_disponivel('{"available": false}'), '0')

    def test_fora_de_estoque_e_pc_montado_ficam_fora_do_indice(self):
        def l(url, preco, disp='1', titulo='memoria ddr4 8gb'):
            return {'data': '2026-10-08', 'url': url, 'preco': str(preco), 'gb': '8', 'tipo': 'DDR4', 'disponivel': disp, 'titulo': titulo}
        linhas = [l('a/1', 400), l('a/2', 420), l('a/3', 440), l('a/4', 100, disp='0'), l('a/5', 6000, titulo='computador ryzen memoria 8gb ddr4')]
        todas = [i for i in historico.indice_mensal(linhas) if i['gb'] == 'todas'][0]
        self.assertEqual((todas['n'], todas['mediana']), (3, 420))
        self.assertFalse(historico.e_memoria('kit upgrade amd ryzen 5 placa mae a520 memoria ddr4 8gb'))

    def test_revisar_preenche_disponivel(self):
        from unittest import mock
        linhas = [{'data': '2026-10-08', 'loja': 'Terabyte', 'url': 'u', 'titulo': 'memoria ddr4 8gb', 'tipo': 'DDR4', 'gb': '8', 'preco': '100.00',
                   'metodo': 'schema.org', 'copia': 'https://web.archive.org/web/20261008000000/https://x/memoria'}]
        pagina = '<script type="application/ld+json">{"@type":"Offer","price":"100","availability":"OutOfStock"}</script>'
        pedidos = []
        with mock.patch.object(historico, 'baixar', lambda u, **k: pedidos.append(u) or pagina), mock.patch.object(historico, 'salvar', lambda x: None):
            historico.revisar(linhas, 2, 0, None)
        self.assertEqual(linhas[0]['disponivel'], '0')
        self.assertIn('/web/20261008000000id_/', pedidos[0])

    def test_titulo_e_chave_do_endereco(self):
        url = 'https://www.kabum.com.br/produto/172365/memoria-ram-kingston-fury-beast-8gb-3200mhz-ddr4-cl16-preto-kf432c16bb-8'
        info = coletar.classificar(historico.titulo_do_endereco(url))
        self.assertEqual((info['tipo'], info['gb']), ('DDR4', 8))
        self.assertEqual(historico.chave(url), historico.chave('http://kabum.com.br/produto/172365/'))
        kit = coletar.classificar(historico.titulo_do_endereco('https://www.pichau.com.br/memoria-xpg-lancer-32gb-2x16gb-ddr5-6000mhz'))
        self.assertEqual(kit['gb'], 32)

    def test_indice_mensal_usa_ultima_leitura_e_minimo_de_tres(self):
        def l(data, url, preco, gb=8):
            return {'data': data, 'url': url, 'preco': str(preco), 'gb': str(gb), 'tipo': 'DDR4'}
        linhas = [l('2025-01-03', 'a.com/1', 100), l('2025-01-20', 'a.com/1', 120), l('2025-01-10', 'a.com/2', 160),
                  l('2025-01-11', 'a.com/3', 200), l('2025-02-01', 'a.com/1', 300)]
        indice = {(i['data'], i['gb']): i for i in historico.indice_mensal(linhas)}
        self.assertEqual(indice[('2025-01-15', 'todas')]['mediana'], 160)
        self.assertEqual(indice[('2025-01-15', 'todas')]['n'], 3)
        self.assertNotIn(('2025-02-15', 'todas'), indice)  # só um produto em fevereiro


class ArquivoExecucao(unittest.TestCase):
    def test_main_com_rede_falsa_grava_e_retoma(self):
        from unittest import mock
        pagina = '<script type="application/ld+json">{"@type":"Product","offers":{"@type":"Offer","price":"250.00"}}</script>'
        url = 'https://www.kabum.com.br/produto/1/memoria-kingston-8gb-3200mhz-ddr4'

        def cdx_falso(params, pausa):
            if params.get('matchType') == 'prefix':
                return [{'original': url, 'timestamp': '20250101000000'}] if 'kabum' in params['url'] else []
            return [{'timestamp': '20250110000000', 'original': url}, {'timestamp': '20250210000000', 'original': url}]

        baixados = []

        def baixar_falso(u, tentativas=4, pausa=1.0):
            baixados.append(u)
            return pagina if '202501' in u else '<html>sem preço</html>'

        original = coletar.DADOS
        with tempfile.TemporaryDirectory() as tmp:
            for modulo in (coletar, historico):
                modulo.DADOS = Path(tmp)
            self.addCleanup(setattr, coletar, 'DADOS', original)
            self.addCleanup(setattr, historico, 'DADOS', original)
            with mock.patch.object(historico, 'cdx', cdx_falso), mock.patch.object(historico, 'baixar', baixar_falso), \
                    mock.patch('sys.argv', ['x', '--pausa', '0', '--desde', '2024-12']):
                historico.main()
                self.assertEqual(len(baixados), 2)
                historico.main()  # segunda vez: nada novo para baixar
                self.assertEqual(len(baixados), 2)
            linhas = coletar.ler_csv(Path(tmp) / 'arquivo.csv')
            self.assertEqual([(l['data'], l['preco']) for l in linhas], [('2025-01-10', '250.00')])
