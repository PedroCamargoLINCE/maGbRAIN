"""Avisos por e-mail (REP-0026, coleta/avisos.py): o que a Issue pede, quando avisar e o que nunca vai para o comentário."""
import sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLETA = ROOT / 'projects/REP-0026-monitor-precos/coleta'
if not COLETA.exists():  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')
sys.path.insert(0, str(COLETA))
import avisos  # noqa: E402


class PrecosFalsos:
    def __init__(self, **gpu):
        self.gpu = {i: {'titulo': f'Placa {i}', 'grupo': 'RTX 5070', 'link': f'https://www.kabum.com.br/produto/{i}', 'dia': '2026-12-23', 'preco': v}
                    for i, v in ((k[1:], v) for k, v in gpu.items())}

    def hoje(self, tipo):
        return self.gpu if tipo == 'gpu' else {}


class Alvos(unittest.TestCase):
    def test_formatos(self):
        alvos, ruins = avisos.ler_alvos('Oi\n- gpu:1 | R$ 3.500,00 | Placa\n- grupo gpu:RTX 5070 | R$ 4200 | qualquer\n'
                                        '- soma gpu:1+cpu:2 | R$ 5.000 | PC\n- eua:25 | US$ 800,50 | lá\n- gpu:1 | R$ zero | x\n- nada:1 | R$ 5 | x')
        self.assertEqual([(a['modo'], a['alvo']) for a in alvos], [('produto', 3500), ('grupo', 4200), ('soma', 5000), ('eua', 800.5)])
        self.assertEqual(ruins, 2)

    def test_lista_de_itens_sem_soma_nao_vale(self):
        self.assertEqual(avisos.ler_alvos('- gpu:1+gpu:2 | R$ 10 | x'), ([], 1))

    def test_limite_de_linhas(self):
        corpo = '\n'.join(f'- gpu:{i} | R$ 10 | x' for i in range(100))
        self.assertEqual(len(avisos.ler_alvos(corpo)[0]), avisos.MAX_LINHAS)


class Decisao(unittest.TestCase):
    def rodar(self, alvo, avisados, **precos):
        return avisos.decidir(avisos.ler_alvos(alvo)[0], avisados, PrecosFalsos(**precos))

    def test_avisa_uma_vez_e_de_novo_so_se_cair_mais(self):
        alvo = '- gpu:1 | R$ 100 | x'
        self.assertEqual(self.rodar(alvo, {}, p1=101), ([], {}))
        linhas, estado = self.rodar(alvo, {}, p1=99)
        self.assertEqual((len(linhas), estado), (1, {'gpu:1': 99}))
        self.assertEqual(self.rodar(alvo, estado, p1=98), ([], estado))
        self.assertEqual(len(self.rodar(alvo, estado, p1=90)[0]), 1)
        self.assertEqual(self.rodar(alvo, estado, p1=120), ([], {}))          # subiu: o próximo cruzamento avisa de novo
        self.assertEqual(self.rodar(alvo, estado, p1=None), ([], estado))     # sem estoque não é preço alto

    def test_soma_so_com_todas_a_venda(self):
        alvo = '- soma gpu:1+gpu:2 | R$ 200 | PC'
        self.assertEqual(len(self.rodar(alvo, {}, p1=90, p2=100)[0]), 1)
        self.assertEqual(self.rodar(alvo, {}, p1=90, p2=None)[0], [])

    def test_texto_da_issue_nao_volta_no_comentario(self):
        t = avisos.texto_confirmacao('- gpu:1 | R$ 100 | @alguem <script> [x](http://mau)\n- gpu:9 | R$ 5 | y', PrecosFalsos(p1=99))
        self.assertIn('Placa 1', t)
        for ruim in ['@alguem', 'script', 'mau']:
            self.assertNotIn(ruim, t)
        self.assertIn('1 linha(s) ficaram de fora', t)
        self.assertNotIn('@', avisos.limpo('Placa @fulano `x`'))


if __name__ == '__main__':
    unittest.main()
