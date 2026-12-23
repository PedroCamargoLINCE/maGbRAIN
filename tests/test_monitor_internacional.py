import importlib.util, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLETA = ROOT / 'projects/REP-0026-monitor-precos/coleta'
if not (COLETA / 'impostos.py').exists():  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')


def carregar(nome):
    spec = importlib.util.spec_from_file_location(nome, COLETA / f'{nome}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


impostos = carregar('impostos')
import sys; sys.path.insert(0, str(COLETA))
inter = carregar('internacional')

BUSCA = ('"itemList":{"content":[{"redirectedId":"3256809109139219","productId":"3256809109139219","title":{"displayTitle":'
         '"CUSU DDR5 5600MHz 16gb 32gb 64gb Memory Ram"},"prices":{"salePrice":{"discount":40,"priceType":"sale_price",'
         '"currencyCode":"USD","minPrice":250.47,"formattedPrice":"US $250.47"}}},'
         '{"productId":"1005006000000001","title":{"displayTitle":"Kingbank DDR4 16GB 3200MHz Desktop Memory \\u002F heatsink"},'
         '"prices":{"salePrice":{"currencyCode":"USD","minPrice":31.5}}}]}')
NEWEGG = ('<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"CORSAIR Vengeance LPX '
          '16GB (2 x 8GB) 288-Pin PC RAM DDR4 3200 (PC4 25600) Desktop Memory Model CMK16GX4M2B3200C16","offers":{"@type":'
          '"Offer","price":"42.99","priceCurrency":"USD","availability":"https://schema.org/InStock"}}</script>')
ALI_ITEM = '"subject":"KingBank DDR4 32GB 3200MHz Desktop RAM","formatedActivityPrice":"US $55.10","x":1'



class Regras(unittest.TestCase):
    def test_eras(self):
        self.assertEqual(impostos.regra('2023-07-31')['ate50'], 0.60)
        self.assertEqual(impostos.regra('2023-08-01')['ate50'], 0.0)
        self.assertEqual(impostos.regra('2024-08-01')['ate50'], 0.20)
        self.assertEqual(impostos.regra('2026-05-11')['deducao_usd'], 20)
        self.assertEqual(impostos.regra('2026-05-12')['deducao_usd'], 30)

    def test_iof(self):
        self.assertEqual(impostos.iof('2022-06-01'), 0.0638)
        self.assertEqual(impostos.iof('2025-07-01'), 0.0338)
        self.assertEqual(impostos.iof('2026-01-01'), 0.035)


class Contas(unittest.TestCase):
    def test_ate_50_blusinhas(self):
        c = impostos.importado(40, 5.5, '2024-09-01')
        self.assertEqual(c['ii_brl'], 44.0)              # 20% de US$ 40
        self.assertAlmostEqual(c['total_brl'], 264 / 0.83, places=1)

    def test_acima_50_com_deducao_2026(self):
        c = impostos.importado(100, 5.0, '2026-06-01')
        self.assertEqual(c['ii_brl'], 150.0)             # 60% de 100 - 30
        self.assertAlmostEqual(c['total_brl'], 650 / 0.83, places=1)

    def test_nao_certificada_e_icms_mg(self):
        c = impostos.importado(100, 5.0, '2025-05-01', certificada=False, uf='MG')
        self.assertEqual(c['ii_brl'], 300.0)
        self.assertAlmostEqual(c['total_brl'], 800 / 0.80, places=1)

    def test_iof_em_compra_em_dolar(self):
        c = impostos.importado(100, 5.0, '2022-01-10', cobra_em_usd=True)
        self.assertAlmostEqual(c['valor_brl'], 500 * 1.0638, places=1)

    def test_nos_eua(self):
        c = impostos.nos_eua(100, 5.0, '2026-06-01')
        self.assertAlmostEqual(c['total_brl'], 106.5 * 5 * 1.035, places=1)
        self.assertTrue(c['dentro_da_cota'])
        self.assertEqual(impostos.nos_eua(100, 5.0, '2026-06-01', 'sem_sales_tax')['total_brl'], round(500 * 1.035, 2))


class Leitores(unittest.TestCase):
    def test_busca_ali(self):
        itens = inter.ler_busca_ali(BUSCA)
        self.assertEqual([i['id'] for i in itens], ['1005009295453971', '1005006000000001'])
        self.assertEqual(itens[0]['preco_usd'], 250.47)
        self.assertIsNone(inter.classificar(itens[0]['titulo']))   # várias capacidades: fica de fora
        self.assertEqual(inter.classificar(itens[1]['titulo'])['gb'], 16)

    def test_newegg_ld(self):
        nome, preco, estoque = inter.ler_produto_ld(NEWEGG)
        self.assertEqual((preco, estoque), (42.99, True))
        self.assertEqual((inter.classificar(nome)['tipo'], inter.classificar(nome)['gb']), ('DDR4', 16))
        self.assertFalse(inter.ler_produto_ld(NEWEGG.replace('InStock', 'OutOfStock'))[2])

    def test_newegg_estado(self):
        pag = ('<html><title>G.SKILL Ripjaws V 32GB (2 x 16GB) DDR4 3600 Desktop Memory - Newegg.com</title>'
               '<script>window.__initialState__={"ItemCell":{"FinalPrice":89.99,"Instock":true},"x":{"FinalPrice":12.5}}</script>')
        self.assertEqual(inter.ler_produto_ld(pag), ('G.SKILL Ripjaws V 32GB (2 x 16GB) DDR4 3600 Desktop Memory', 89.99, True))

    def test_bestbuy(self):
        dados = {'totalPages': 1, 'products': [
            {'sku': 6550000, 'name': 'CORSAIR - VENGEANCE 32GB (2PK x 16GB) DDR5 6000MHz C36 Desktop Memory - Black',
             'salePrice': 109.99, 'regularPrice': 129.99, 'onlineAvailability': True, 'url': 'https://www.bestbuy.com/site/x'},
            {'sku': 6550001, 'name': 'Crucial 16GB DDR5 5600 SODIMM Laptop Memory', 'salePrice': 49.99, 'onlineAvailability': True},
            {'sku': 6550002, 'name': 'G.SKILL Ripjaws 16GB (2 x 8GB) DDR4 3200 Desktop Memory', 'salePrice': 39.99, 'onlineAvailability': False}]}
        itens = inter.ler_bestbuy(dados)
        self.assertEqual([(i['id'], i['gb'], i['preco_usd']) for i in itens], [('6550000', 32, 109.99)])

    def test_item_ali(self):
        self.assertEqual(inter.ler_item_ali(ALI_ITEM), ('KingBank DDR4 32GB 3200MHz Desktop RAM', 55.10))

    def test_classificar(self):
        self.assertEqual(inter.classificar('G.SKILL 32GB (2 x 16GB) DDR5 6000 Non-ECC Unbuffered Desktop Memory')['gb'], 32)
        for t in ['Kingston Fury Beast DDR4 Ram 8G 16G 32GB 3600 3200MHz', 'DDR4 Desktop Memory 16GB 2666MHz 16G 3200MHz 8G']:
            self.assertIsNone(inter.classificar(t), t)
        self.assertEqual(inter.classificar('Kingston BEAST DDR4 16GB(2*8GB) Kit 3200MHz')['gb'], 16)
        for t in ['Crucial 16GB DDR4 3200 SODIMM Laptop Memory', 'Samsung 32GB DDR5 4800 ECC Registered Server RDIMM']:
            self.assertIsNone(inter.classificar(t), t)


class Calculo(unittest.TestCase):
    def test_calcular_e_indice(self):
        import tempfile
        antigo = inter.DADOS
        self.addCleanup(setattr, inter, 'DADOS', antigo)
        with tempfile.TemporaryDirectory() as d:
            inter.DADOS = Path(d)
            inter.gravar_csv('cambio.csv', ['data', 'ptax_venda'], [{'data': '2024-09-02', 'ptax_venda': '5.6'}])
            linhas = [{'data': '2024-09-1%d' % i, 'origem': 'EUA', 'loja': 'Newegg', 'id': str(i), 'titulo': 'Kingston DDR4 16GB 3200MHz', 'tipo': 'DDR4',
                       'gb': 16, 'preco_usd': 40 + i, 'fonte': 'Arquivo da Internet', 'copia': 'c%d' % i} for i in range(3)]
            inter.gravar_csv('precos.csv', inter.CAMPOS_PRECOS, linhas)
            inter.calcular()
            custos = inter.ler_csv('custos.csv')
            self.assertEqual(len(custos), 3)
            c0 = impostos.importado(40, 5.6, '2024-09-10', certificada=False, cobra_em_usd=True)['total_brl']
            self.assertEqual(float(custos[0]['importado_brl']), c0)
            idx = inter.ler_csv('indice.csv')
            self.assertEqual({(i['cenario'], i['n']) for i in idx}, {('importado', '3'), ('comprado nos EUA', '3')})


if __name__ == '__main__':
    unittest.main()
