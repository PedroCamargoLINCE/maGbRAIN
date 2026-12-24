"""Preço de loja na China (REP-0026, coleta/china.py). Sem rede."""
import datetime as dt, sys, unittest
from pathlib import Path

COLETA = Path(__file__).resolve().parents[1] / 'projects/REP-0026-monitor-precos/coleta'
if not COLETA.exists():  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')
sys.path.insert(0, str(COLETA))
import china  # noqa: E402

BOLETIM = '23/12/2026;220;A;USD;5,6562;5,6568;1,0000;1,0000\n23/12/2026;795;A;CNY;0,8430;0,8436;6,7050;6,7100\n'


def modelo(chave, nome, preco, unidade='CNY/item', mes='2026-10'):
    return {'modelKey': chave, 'name': nome, 'latestPriceCny': preco, 'unit': unidade, 'latestMonth': mes}


class China(unittest.TestCase):
    def test_yuan_volta_ao_ultimo_dia_util(self):
        pedidos = []
        def baixar(url, tentativas):
            pedidos.append(url[-12:-4])
            return BOLETIM if '20261224' in url else None
        self.assertEqual(china.yuan(dt.date(2026, 12, 27), baixar), ('2026-12-24', 0.8436))
        self.assertEqual(pedidos, ['20261225', '20261224'])   # pula o fim de semana
        self.assertIsNone(china.yuan(dt.date(2026, 12, 27), lambda *a, **k: None))

    def test_montar(self):
        dados = {'license': 'CC BY 4.0', 'dataThrough': '2026-10', 'sourceUrl': 'https://x', 'models': [
            modelo('cpu|ULTRA5250KPLUS', 'Core Ultra 5 250K PLUS', '1199'), modelo('vga|RX9060XT16GB', 'RX 9060 XT16G', '3600'), modelo('vga|RX9070GBRE', 'RX 9070 GRE', '4200'),
            modelo('memory|X', 'DDR5 16G×2', '76.84', 'CNY/GB'), modelo('solid_state_drive|A', 'SSD PCIE4.0 2TB', '0.73', 'CNY/GB'),
            modelo('solid_state_drive|B', 'SSD PCIE5.0 2TB', '0.845', 'CNY/GB'), modelo('hard_drives|C', 'HDD AVG（每 GB）', '0.2', 'CNY/GB'),
            modelo('cpu|VELHO', 'Core i3-12100', '684', mes='2026-08')]}
        r = china.montar(dados, ('2026-12-23', 0.8436))
        self.assertEqual([(i['peca'], i['grupo'], i.get('vram'), i['cny']) for i in r['itens']],
                         [('cpu', 'Core Ultra 5 250K', None, 1199), ('gpu', 'RX 9060 XT', 16, 3600), ('gpu', 'RX 9070 GRE', None, 4200),
                          ('ram', 'DDR5 32 GB', None, 2458.88), ('ssd', 'NVMe 2 TB', None, 1460)])
        with self.assertRaises(ValueError):
            china.montar({**dados, 'license': 'todos os direitos reservados'}, ('2026-12-23', 0.8436))


if __name__ == '__main__':
    unittest.main()
