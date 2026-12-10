import csv, importlib.util, json, tempfile, unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'projects/REP-0026-monitor-precos/coleta/outras_fontes.py'
if not SCRIPT.exists():  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')
spec = importlib.util.spec_from_file_location('outras_fontes', SCRIPT)
of = importlib.util.module_from_spec(spec)
spec.loader.exec_module(of)


class Comex(unittest.TestCase):
    def test_linhas(self):
        resp = {'data': {'list': [
            {'coAno': '2026', 'coMes': '04', 'coNcm': '84733042', 'vlFob': '62126715', 'qtEstat': '311414'},
            {'coAno': '2026', 'coMes': '05', 'coNcm': '84733042', 'vlFob': '10', 'qtEstat': '0'},
            {'coAno': '2026', 'coMes': '05', 'coNcm': '99999999', 'vlFob': '10', 'qtEstat': '1'}]}}
        l = of.linhas_comex(resp)
        self.assertEqual(len(l), 1)
        self.assertEqual(l[0]['mes'], '2026-04')
        self.assertAlmostEqual(l[0]['usd_por_unidade'], 199.5, places=1)

    def test_filtro_tem_ncm(self):
        f = of.filtro_comex(['84733042'], 2019, 2026)
        self.assertEqual(f['filterArray'][0]['item'], ['84733042'])
        self.assertTrue(f['monthDetail'])


class Zoom(unittest.TestCase):
    def test_mensal(self):
        dias = [{'date': '2026-01-01', 'price': 100}, {'date': '2026-01-02', 'price': 300},
                {'date': '2026-01-03', 'price': 200}, {'date': '2026-02-01', 'price': 50}]
        self.assertEqual(of.mensal_zoom('x', dias), {'2026-01': (200.0, 3), '2026-02': (50.0, 1)})

    def test_encadear_ignora_parados_e_limita(self):
        m = {'a': {'2026-01': 100, '2026-02': 200}, 'b': {'2026-01': 10, '2026-02': 10},
             'c': {'2026-01': 1, '2026-02': 100}}  # c: erro de cadastro, limitado a 3x
        out = of.encadear(m, '2026-01', 50)
        self.assertEqual(out['2026-01'], (50, 3))
        self.assertAlmostEqual(out['2026-02'][0], 50 * (2 * 1 * 3) ** (1 / 3), places=1)


class Pangoly(unittest.TestCase):
    def test_linhas(self):
        d = {'avg': [[1657497600000.0, 242.67]], 'min': [[1657497600000.0, 200.0]], 'max': [[1657497600000.0, 300.0]]}
        self.assertEqual(of.linhas_pangoly('8gb-ddr4', d),
                         [{'categoria': '8gb-ddr4', 'data': '2022-07-11', 'media': 242.67, 'minimo': 200.0, 'maximo': 300.0}])


    def test_semanal(self):
        linhas = [{'categoria': 'cpu/am4-vermeer', 'data': d, 'media': m, 'minimo': '', 'maximo': 30}
                  for d, m in [('2026-12-07', 10), ('2026-12-08', 20), ('2026-12-14', 40)]]
        self.assertEqual(of.semanal_pangoly(linhas), [
            {'categoria': 'cpu/am4-vermeer', 'semana': '2026-12-07', 'media': 15.0, 'minimo': '', 'maximo': 30.0, 'dias': 2},
            {'categoria': 'cpu/am4-vermeer', 'semana': '2026-12-14', 'media': 40.0, 'minimo': '', 'maximo': 30.0, 'dias': 1}])

    def test_arquivo_com_todas_as_categorias(self):
        ms = 1796774400000  # 2026-12-07
        todos = {'cpu/am4-vermeer': {'avg': [[ms, 1000.0]], 'min': [[ms, 900.0]], 'max': [[ms, 1100.0]]},
                 'psu/850w-standard': None, 'ram/8gb-ddr4': {'avg': [[ms, 700.0]]}}
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / 'in').mkdir()
            (t / 'in' / 'pangoly-todos.json').write_text(json.dumps(todos), encoding='utf-8')
            with mock.patch.object(of, 'FONTES', t / 'fontes'), mock.patch.object(of, 'BRUTOS', t / 'brutos'), \
                    mock.patch.object(of, 'PANGOLY_DIARIO', t / 'brutos' / 'd.csv.gz'):
                of.pangoly(t / 'in')
                self.assertEqual(len(of.ler_pangoly()), 2)
                info = json.loads((t / 'fontes' / 'pangoly' / 'categorias.json').read_text(encoding='utf-8'))
                self.assertEqual(info['categorias'], {'cpu': ['am4-vermeer'], 'ram': ['8gb-ddr4']})
                cpu = list(csv.DictReader((t / 'fontes' / 'pangoly' / 'cpu.csv').open(encoding='utf-8')))
                self.assertEqual(cpu[0]['semana'], '2026-12-07')
                self.assertEqual(cpu[0]['media'], '1000.0')


class Indice(unittest.TestCase):
    def test_base100(self):
        self.assertEqual(of.base100({'2025-07': 10, '2025-08': 30, '2026-01': 80}),
                         {'2025-07': 50.0, '2025-08': 150.0, '2026-01': 400.0})
        self.assertEqual(of.base100({'2026-01': 5}), {})

    def test_dados_do_repositorio(self):
        linhas = list(csv.DictReader((of.FONTES / 'indice.csv').open(encoding='utf-8')))
        fontes = {(l['fonte'], l['serie']) for l in linhas}
        for f in [('pangoly', 'DDR5'), ('arquivo', 'DDR4'), ('comex', '84733042'), ('pcpartpicker', 'DDR5'), ('zoom', 'DDR4')]:
            self.assertIn(f, fontes)
        for l in linhas:
            self.assertGreater(float(l['indice']), 0)

    def test_pangoly_no_site(self):
        info = json.loads((of.FONTES / 'pangoly' / 'categorias.json').read_text(encoding='utf-8'))
        for tipo, cats in info['categorias'].items():
            linhas = list(csv.DictReader((of.FONTES / 'pangoly' / f'{tipo}.csv').open(encoding='utf-8')))
            self.assertEqual({l['categoria'].split('/', 1)[1] for l in linhas}, set(cats))
        self.assertIn('16gb-ddr4', info['categorias']['ram'])


class PCPartPicker(unittest.TestCase):
    def test_le_linha_sintetica(self):
        try:
            from PIL import Image, ImageDraw
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest('Pillow/numpy não instalados')
        im = Image.new('RGB', (1176, 484), (247, 247, 247))
        d = ImageDraw.Draw(im)
        for y in range(27, 428, 67):  # grade: 27 = topo, 429 ≈ zero
            d.line([(55, y), (1149, y)], fill=(150, 150, 150))
        d.line([(55, 427), (1149, 427)], fill=(150, 150, 150))
        d.line([(80, 227), (1149, 227)], fill=(0, 0, 0), width=2)  # metade da escala
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'g.png'
            im.save(p)
            import datetime as dt
            v = of.ler_grafico(p, 1200, dt.date(2026, 12, 10))
        self.assertIn(dt.date(2026, 12, 10), v)
        self.assertAlmostEqual(v[dt.date(2026, 12, 10)], 600, delta=10)

    def test_zero_escondido_pelo_traco(self):
        # Sem oferta, o traço preto cobre a linha de $0; a escala continua 400 px abaixo do topo.
        try:
            from PIL import Image, ImageDraw
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest('Pillow/numpy não instalados')
        im = Image.new('RGB', (1176, 484), (247, 247, 247))
        d = ImageDraw.Draw(im)
        for y in (27, 94, 161, 227, 294, 361):
            d.line([(55, y), (1149, y)], fill=(150, 150, 150))
        d.line([(55, 427), (1149, 427)], fill=(0, 0, 0), width=2)
        d.line([(1000, 127), (1149, 127)], fill=(0, 0, 0), width=2)  # 3/4 da escala
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'g.png'
            im.save(p)
            import datetime as dt
            v = of.ler_grafico(p, 1200, dt.date(2026, 12, 10))
        self.assertAlmostEqual(v[dt.date(2026, 12, 10)], 900, delta=10)
        self.assertNotIn(dt.date(2026, 8, 1), v)  # trecho no zero fica de fora

    def test_categorias(self):
        c = of.categoria_pcpartpicker
        self.assertEqual(c('gpu.chipset.geforce-rtx-5070-ti'), ('vga', 'geforce-rtx-5070-ti'))
        self.assertEqual(c('cpu.zen_4.ryzen-5.am5'), ('cpu', 'zen4-ryzen-5-am5'))
        self.assertEqual(c('storage.ssdm2nvme.1000'), ('ssd', 'nvme-1000'))
        self.assertEqual(c('storage.ssd250.512'), ('ssd', 'sata-512'))
        self.assertEqual(c('storage.hdd350.4000'), ('hdd', '4000'))
        self.assertEqual(c('power-supply.500.799.gold'), ('psu', '500-799-gold'))
        self.assertEqual(c('monitor.27.30.2560.1440.144.ips'), ('monitor', '27-30-2560x1440-144hz-ips'))
        self.assertEqual(c('ram.ddr5.6000.2x16384'), ('ram', 'ddr5-6000-2x16384'))

    def test_dados_do_repositorio(self):
        info = json.loads((of.FONTES / 'pcpartpicker' / 'categorias.json').read_text(encoding='utf-8'))
        for tipo, cats in info['categorias'].items():
            linhas = list(csv.DictReader((of.FONTES / 'pcpartpicker' / f'{tipo}.csv').open(encoding='utf-8')))
            self.assertEqual({l['categoria'].split('/', 1)[1] for l in linhas}, set(cats))
        self.assertEqual(set(info['categorias']), {'cpu', 'vga', 'ram', 'ssd', 'hdd', 'psu', 'monitor'})
        self.assertTrue(all(m['valor'] >= 0 for m in json.loads(of.ROTULOS.read_text(encoding='utf-8'))))


if __name__ == '__main__':
    unittest.main()
