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


if __name__ == '__main__':
    unittest.main()
