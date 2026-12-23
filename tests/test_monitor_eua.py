import csv, importlib.util, json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
COLETA = ROOT / 'projects/REP-0026-monitor-precos/coleta'
if not (COLETA / 'eua.py').exists():  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')
sys.path.insert(0, str(COLETA))
spec = importlib.util.spec_from_file_location('eua', COLETA / 'eua.py')
eua = importlib.util.module_from_spec(spec); spec.loader.exec_module(eua)

NOTA = {'currency': 'USD', 'license': 'CC BY 4.0', 'week': '2026-W51', 'from': '2026-12-14', 'to': '2026-12-20'}


def produto(nome, codigo='', usd=100.0, **extra):
    return {'product_id': 1, 'name': nome, 'part_number': codigo, 'week_close': usd, 'typical_price_end': usd, 'retailers_in_stock_end': 2,
            'shops_in_stock_end': 0, 'lowest_store_end': 'Newegg', 'maker': 'X', 'change_vs_prev_week_pct': 0.0, 'url': 'https://x', **extra}


def kabum(titulo, preco, parceiro=False, **extra):
    return {'titulo': titulo, 'preco': preco, 'marketplace': parceiro, 'link': 'https://k', **extra}


class Codigo(unittest.TestCase):
    def test_pontuacao_diferente(self):
        self.assertTrue(eua.padrao_codigo('KF552C40BB-16').search('Kingston Fury Kf552c40bb/16 Preto'))
        self.assertTrue(eua.padrao_codigo('PRIME-RTX5070-O12G').search('ASUS PRIME RTX5070 O12G - 90YV0M10'))

    def test_codigo_mais_longo_e_outro_produto(self):
        self.assertIsNone(eua.padrao_codigo('BX8071514700').search('Core i7 14700KF - Bx8071514700kf'))
        self.assertIsNone(eua.padrao_codigo('DUAL-RTX5060TI-O16G').search('Dual-RTX5060ti-o16g-evo Asus'))

    def test_codigo_generico(self):
        for c in (None, '', 'XR-W', 'ProArt', '123456'):
            self.assertIsNone(eua.padrao_codigo(c))


class Brasil(unittest.TestCase):
    def comparar(self, peca, p, lista, pangoly=()):
        return eua.no_brasil(peca, p, eua.classificar(peca, p['name']), lista, dict(pangoly))

    def test_igual_prefere_a_propria_loja(self):
        p = produto('AMD Ryzen 7 7800X3D', '100-100000910WOF')
        r = self.comparar('cpu', p, [kabum('7800X3D 100-100000910wof', 1900, True, grupo='Ryzen 7 7800X3D'),
                                     kabum('7800X3D - 100-100000910WOF', 2000, grupo='Ryzen 7 7800X3D')])
        self.assertEqual((r['br_tipo'], r['br_preco']), ('igual', '2000.00'))

    def test_parceiro_caro_nao_vira_economia(self):
        p = produto('Samsung 990 PRO 2TB M.2 2280 NVMe PCIe 4.0', 'MZ-V9P2T0B/AM')
        r = self.comparar('ssd', p, [kabum('990 Pro - Mz-v9p2t0b/am', 7796, True, grupo='NVMe 2 TB'), kabum('Outro SSD', 3000, grupo='NVMe 2 TB')])
        self.assertEqual((r['br_tipo'], r['br_preco']), ('parecido', '3000.00'))

    def test_vram_diferente_nao_e_parecida(self):
        p = produto('ASUS GeForce RTX 5060 Ti Dual 16GB GDDR7', 'AAA111B')
        self.assertEqual(self.comparar('gpu', p, [kabum('RTX 5060 Ti 8GB', 3000, grupo='RTX 5060 Ti', vram=8)])['br_tipo'], '')

    def test_media_por_categoria(self):
        for peca, nome, cat in (('fonte', 'Corsair RM850x 850W 80+ Gold Fully Modular', '850w-80plus-gold'), ('hd', 'Seagate BarraCuda 8TB 3.5" SATA', '8tb'),
                                ('placa-mae', 'MSI MAG B850 TOMAHAWK MAX WIFI ATX AM5', 'am5-amd-b850'), ('placa-mae', 'Gigabyte Z890 EAGLE ATX LGA1851', 'lga1851-intel-z890')):
            self.assertEqual(self.comparar(peca, produto(nome), [], {cat: 700.0})['br_preco'], '700.00', nome)

    def test_externo_e_notebook_ficam_sem_grupo(self):
        self.assertIsNone(eua.classificar('hd', 'WD Elements 8TB External Hard Drive'))
        self.assertIsNone(eua.classificar('ram', 'Corsair Vengeance 16GB DDR5-5600 CL48 SO-DIMM'))


class Leitura(unittest.TestCase):
    def test_sem_estoque_fica_de_fora(self):
        ps = [produto('AMD Ryzen 5 9600X'), produto('AMD Ryzen 7 9700X', week_close=None), produto('AMD Ryzen 9 9900X', retailers_in_stock_end=0)]
        self.assertEqual([l['nome'] for l in eua.linhas_produtos('cpu', ps, [], {})], ['AMD Ryzen 5 9600X'])

    def test_licenca_inesperada_para_tudo(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'a.json').write_text(json.dumps({**NOTA, 'license': 'proprietary'}), encoding='utf-8')
            self.assertRaises(ValueError, eua.ler, 'a.json', d)
            self.assertIsNone(eua.ler('nao-existe.json', d))

    def test_historico_nao_duplica(self):
        import datetime as dt
        with tempfile.TemporaryDirectory() as d:
            pasta = Path(d) / 'data/2026/W51/json'; pasta.mkdir(parents=True)
            (pasta / 'rams.live.json').write_text(json.dumps({**NOTA, 'products': [produto('G.SKILL Flare X5 16GB DDR5-6000 CL36', usd=289.99)]}), encoding='utf-8')
            saida = Path(d) / 'saida'
            with mock.patch.object(eua.internacional, 'DADOS', saida):
                for _ in range(2):
                    eua.historico(d, hoje=dt.date(2026, 12, 23))
                linhas = list(csv.DictReader((saida / 'precos.csv').open(encoding='utf-8')))
            self.assertEqual([(l['data'], l['origem'], l['gb'], l['preco_usd']) for l in linhas], [('2026-12-20', 'EUA', '16', '289.99')])

    def test_semanas_uma_coluna_por_domingo(self):
        import datetime as dt
        with tempfile.TemporaryDirectory() as d:
            for semana, preco in (('W50', 100.0), ('W51', 90.0)):
                pasta = Path(d) / f'data/2026/{semana}/json'; pasta.mkdir(parents=True)
                (pasta / 'cpu.live.json').write_text(json.dumps({**NOTA, 'products': [produto('AMD Ryzen 5 9600X', usd=preco)]}), encoding='utf-8')
            with mock.patch.object(eua, 'DADOS', Path(d) / 'saida'):
                for _ in range(2):
                    eua.semanas(d, hoje=dt.date(2026, 12, 23))
                linhas = eua.ler_csv(Path(d) / 'saida/eua/semanas.csv')
            self.assertEqual(linhas, [{'id': '1', '2026-12-13': '100.0', '2026-12-20': '90.0'}])


if __name__ == '__main__':
    unittest.main()
