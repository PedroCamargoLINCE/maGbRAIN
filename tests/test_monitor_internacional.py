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


if __name__ == '__main__':
    unittest.main()
