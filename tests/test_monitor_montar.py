"""Monte seu PC (REP-0026, app/montar.html): a página só lê arquivos que o site já publica."""
import json, re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'projects/REP-0026-monitor-precos/app'
if not APP.exists():  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')


class MonteSeuPC(unittest.TestCase):
    def setUp(self):
        self.html = (APP / 'montar.html').read_text(encoding='utf-8')

    def test_no_menu_e_na_visao_geral(self):
        self.assertIn("href: 'montar.html'", (APP / 'painel.js').read_text(encoding='utf-8'))
        self.assertIn('href="montar.html"', (APP / 'index.html').read_text(encoding='utf-8'))
        self.assertIn("barra('montar')", self.html)

    def test_arquivos_lidos_existem(self):
        for pasta in ['dados/componentes/cpu/', 'dados/componentes/gpu/', 'dados/componentes/ssd/', 'dados/']:
            self.assertIn(f"kabum('{pasta}', manter(", self.html)
            for nome in ['produtos.json', 'precos.csv']:
                self.assertTrue((APP / pasta / nome).exists(), pasta + nome)
        tipos = re.search(r"\['motherboard', 'psu', 'case', 'cpu-cooler', 'monitor', 'hdd', 'cpu', 'vga', 'ssd', 'ram'\]", self.html)
        self.assertTrue(tipos)
        for pg in ['motherboard', 'psu', 'case', 'cpu-cooler', 'monitor', 'hdd', 'cpu', 'vga', 'ssd', 'ram']:
            self.assertTrue((APP / f'dados/fontes/pangoly/{pg}.csv').exists(), pg)

    def test_seis_pecas_novas_vem_da_kabum(self):
        for tipo in ['placa-mae', 'fonte', 'gabinete', 'cooler', 'monitor', 'hd']:
            self.assertIn(f"'{tipo}'", self.html)
            for nome in ['produtos.json', 'precos.csv']:
                self.assertTrue((APP / f'dados/componentes/{tipo}' / nome).exists(), tipo)

    def test_placas_dos_prontos_existem_na_kabum(self):
        grupos = {p['grupo'] for p in json.loads((APP / 'dados/componentes/placa-mae/produtos.json').read_text(encoding='utf-8')).values()}
        prontos = self.html[self.html.index('const PRONTOS'):self.html.index('const IC')]
        placas = [c for l in re.findall(r"\bmb: \[([^\]]*)\]", prontos) for c in re.findall(r"'([^']+)'", l)]
        self.assertGreater(len(placas), 4)
        for c in placas:
            self.assertIn(c, grupos)


if __name__ == '__main__':
    unittest.main()
