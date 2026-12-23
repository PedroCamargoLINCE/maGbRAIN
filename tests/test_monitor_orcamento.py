"""Monte seu PC por orçamento (REP-0026, app/montar.html): as tabelas de desempenho cobrem as peças à venda hoje."""
import json, re, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'projects/REP-0026-monitor-precos/app'
if not APP.exists():  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')


def tabela(html, nome):
    bloco = html[html.index(f'const {nome} = {{'):]
    bloco = bloco[:bloco.index('};')]
    return {k: int(v) for k, v in re.findall(r"'([^']+)': (\d+)", bloco)}


def grupos_a_venda(pasta):
    """Grupos dos produtos da última leitura vendidos pela própria KaBuM (o mesmo filtro de kabum() na página)."""
    prod = json.loads((APP / pasta / 'produtos.json').read_text(encoding='utf-8'))
    visto = max(p['visto_ultimo'] for p in prod.values())
    return {p['grupo'] for p in prod.values() if not p.get('marketplace') and p['visto_ultimo'] == visto and p.get('grupo')}


def base_intel(g):
    """Versões F e KF da Intel usam o mesmo número da versão com vídeo (como desempCPU na página)."""
    return re.sub(r'KF$', 'K', re.sub(r'(\d)F$', r'\1', g)) if g.startswith('Core') else g


class Orcamento(unittest.TestCase):
    def setUp(self):
        self.html = (APP / 'montar.html').read_text(encoding='utf-8')

    def test_placas_de_video_a_venda_tem_desempenho(self):
        gpu = tabela(self.html, 'DESEMP_GPU')
        faltam = sorted(grupos_a_venda('dados/componentes/gpu') - set(gpu))
        self.assertEqual(faltam, [], 'chips sem desempenho em DESEMP_GPU')

    def test_tabela_de_placas_cobre_a_de_consumo(self):
        self.assertLessEqual(set(tabela(self.html, 'WATTS_GPU')), set(tabela(self.html, 'DESEMP_GPU')))

    def test_processadores_a_venda_tem_desempenho(self):
        cpu = tabela(self.html, 'DESEMP_CPU')
        # Plataformas antigas (LGA1200, AM3...) ficam fora do montador e não precisam estar na tabela.
        atuais = {g for g in grupos_a_venda('dados/componentes/cpu') if re.match(r'^(Ryzen \d [3-9]\d{3}|Core (i\d-1[234]|Ultra))', g)}
        faltam = sorted(g for g in atuais if base_intel(g) not in cpu)
        self.assertEqual(faltam, [], 'processadores sem desempenho em DESEMP_CPU')

    def test_tabelas_em_ordem_que_faz_sentido(self):
        gpu, cpu = tabela(self.html, 'DESEMP_GPU'), tabela(self.html, 'DESEMP_CPU')
        for fraca, forte in [('RTX 5060', 'RTX 5060 Ti'), ('RTX 5070', 'RTX 5070 Ti'), ('RTX 5080', 'RTX 5090'), ('RX 9070', 'RX 9070 XT'), ('RTX 3050', 'RTX 3060')]:
            self.assertLess(gpu[fraca], gpu[forte], (fraca, forte))
        for fraca, forte in [('Ryzen 5 5500', 'Ryzen 7 5800X3D'), ('Ryzen 5 7600', 'Ryzen 7 7800X3D'), ('Ryzen 7 7800X3D', 'Ryzen 7 9800X3D'), ('Core i3-12100', 'Core i5-12400')]:
            self.assertLess(cpu[fraca], cpu[forte], (fraca, forte))
        self.assertIn('estimativa', self.html)

    def test_usos_link_e_lista_eua(self):
        for uso in ['escritorio', 'jogos1080', 'jogos1440', 'edicao']:
            self.assertRegex(self.html, rf'\b{uso}: \{{nome:')
        self.assertIn("q.set('orc'", self.html)
        self.assertIn("q.get('orc')", self.html)
        self.assertIn("'monitor-eua'", self.html)
        self.assertIn('href="comprar-eua.html#lista"', self.html)

    def test_notas_batem_com_os_testes_publicados(self):
        """Números lidos em 23/12/2026 nas páginas de FONTES_DESEMP; aqui se refaz a conta que os põe na mesma régua."""
        gpu, cpu = tabela(self.html, 'DESEMP_GPU'), tabela(self.html, 'DESEMP_CPU')
        # Tom's Hardware, 1440p ultra: % da RTX 5090 (2026) e % da RTX 4090 (2022 a 2024).
        for lido, rtx4060 in [({'RTX 5090': 100, 'RTX 5080': 76.7, 'RTX 5070 Ti': 69.8, 'RTX 5070': 57.6, 'RTX 5060 Ti': 41.0, 'RTX 5060': 35.8, 'RTX 3070': 34.8, 'RTX 3060 Ti': 30.5, 'RTX 3060': 25.0, 'RTX 3050': 17.8, 'RX 9070 XT': 69.7, 'RX 9070': 62.1, 'RX 7600': 27.2}, 28.4), ({'RX 580': 17.8, 'RX 6500 XT': 12.3, 'RX 6600': 30.6, 'RX 7600 XT': 45.1, 'Arc A750': 36.7}, 41.9)]:
            for chip, pct in lido.items():
                self.assertAlmostEqual(gpu[chip], pct / rtx4060 * 100, delta=0.51, msg=chip)
        # Processadores: a tabela de 2026 e a anterior se ligam por três modelos presentes nas duas.
        fator = (67.3 / 83.62 + 70.6 / 87.13 + 71 / 87.25) / 3
        r5600 = 66.62 * fator * 0.981            # i5-12400 na tabela anterior; o 5600 faz 98,1% dele
        lido = {**{'Ryzen 7 9850X3D': 100, 'Ryzen 7 9800X3D': 97, 'Ryzen 9 9950X3D': 95.7, 'Ryzen 9 9900X3D': 86.9, 'Ryzen 7 7800X3D': 85.6, 'Ryzen 9 7950X3D': 83.9, 'Ryzen 5 7600X3D': 80.6, 'Ryzen 9 9950X': 76.9, 'Ryzen 9 9900X': 73.9, 'Ryzen 5 9600X': 72.6, 'Ryzen 9 7950X': 71, 'Ryzen 9 7900X': 69.2, 'Ryzen 7 7700X': 70.6, 'Ryzen 5 7600X': 67.3, 'Core i9-14900K': 78.2, 'Core i7-14700K': 76.4, 'Core i5-14600K': 72.8, 'Core i5-14400': 58, 'Core i7-12700K': 65.8, 'Core i5-12600K': 60.8, 'Core Ultra 9 285K': 71.8, 'Core Ultra 7 270K': 77.5, 'Core Ultra 7 265K': 70.3, 'Core Ultra 5 250K': 73.3, 'Core Ultra 5 245K': 67.1, 'Core Ultra 5 225': 62.5},
                **{k: v * fator for k, v in {'Ryzen 5 7600': 79.74, 'Ryzen 9 5950X': 72.04, 'Ryzen 9 5900X': 71.69, 'Ryzen 7 5800X': 70.9, 'Ryzen 7 5700X': 69.5, 'Ryzen 5 5600X': 67.52, 'Core i5-12400': 66.62}.items()},
                'Ryzen 5 5500': 66.62 * fator * 0.832, 'Core i3-12100': 66.62 * fator * 0.884,
                'Core i3-14100': 66.62 * fator * 0.832 * 1.086 * 1.028, 'Core i9-12900K': 65.8 / 0.9771,
                'Ryzen 7 7700X3D': 70.6 * 1.08, 'Ryzen 7 9700X': 70.6 * 1.02, 'Ryzen 7 7700': 70.6 * 1.02 / 1.04,
                'Ryzen 7 5800X3D': 70.90 * fator * 1.24, 'Ryzen 7 5800XT': 67.52 * fator / 0.96,
                'Ryzen 5 8400F': 79.74 * fator / 1.02 / 1.035 / 1.13, 'Ryzen 5 8500G': 65.8 / 1.2}
        for modelo, pct in lido.items():
            self.assertAlmostEqual(cpu[modelo], pct / r5600 * 100, delta=0.51, msg=modelo)

    def test_toda_nota_tem_fonte_ou_e_estimativa_declarada(self):
        bloco = self.html[self.html.index('const FONTES_DESEMP = ['):]
        bloco = bloco[:bloco.index('\n];')]
        com_fonte = {m for lista in re.findall(r'pecas: \[(.*?)\]', bloco) for m in re.findall(r"'([^']+)'", lista)}
        tabelas = set(tabela(self.html, 'DESEMP_GPU')) | set(tabela(self.html, 'DESEMP_CPU'))
        self.assertLessEqual(com_fonte, tabelas)
        self.assertEqual(tabelas - com_fonte, {'Ryzen 3 3200G', 'Ryzen 5 5600XT', 'Ryzen 5 5600GT', 'Ryzen 7 5700', 'Ryzen 5 8600G', 'Ryzen 7 8700G', 'Core i7-12700', 'Core i9-12900', 'Core i3-13100', 'Core i5-13400', 'Core i5-13600K', 'Core i7-13700', 'Core i7-13700K', 'Core i9-13900K', 'Core i7-14700', 'Core i9-14900', 'Core Ultra 9 285'})
        self.assertIn('desenharNotas();', self.html)


if __name__ == '__main__':
    unittest.main()
