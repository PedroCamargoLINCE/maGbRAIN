"""Meu PC (REP-0026, app/meupc.js): conselho de compra, peça parecida e o que trazer dos EUA. Roda o JavaScript no Node."""
import json, shutil, subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'projects/REP-0026-monitor-precos/app'
if not APP.exists():  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')

# O mínimo de navegador para carregar painel.js, seguir.js e meupc.js fora de uma página.
NAVEGADOR = """
const el = {insertAdjacentHTML() {}, dataset: {}, style: {}};
globalThis.document = {documentElement: el, head: el, readyState: 'loading', addEventListener() {}, querySelector: () => null, querySelectorAll: () => []};
globalThis.matchMedia = () => ({matches: false}); globalThis.addEventListener = () => {};
globalThis.localStorage = {getItem: () => null, setItem() {}, removeItem() {}};
"""


@unittest.skipUnless(shutil.which('node'), 'sem Node')
class MeuPC(unittest.TestCase):
    def js(self, expressao):
        codigo = NAVEGADOR + '\n'.join((APP / n).read_text(encoding='utf-8') for n in ['painel.js', 'seguir.js', 'meupc.js'])
        r = subprocess.run(['node', '-'], input=codigo + f'\nconsole.log(JSON.stringify({expressao}))', capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_conselho(self):
        selos = self.js("""[[-8, 0], [4, 0], [0, 12], [0, -12], [0, 0]].map(([dp, v3]) =>
            conselho({hojeVisto: true, v: 100, med: 100, dp, dr: dp, desde: '2026-12-10'}, {v3}, PECAS[0]).selo).concat(conselho(null, null, PECAS[0]).selo)""")
        self.assertEqual(selos, ['Compre agora', 'Espere um pouco', 'Não demore', 'Sem pressa', 'Preço normal', 'Sem estoque'])

    def test_parecida_nao_e_pior(self):
        ids = self.js("""parecidos({id: 'a', tipo: 'cooler', grupo: 'Air cooler', ar: true, tdp: 220, titulo: 'Air Cooler AMD e Intel'}, Object.fromEntries([
            ['fraco', {tdp: null, v: 15}], ['so-intel', {tdp: 250, v: 80, titulo: 'Air Cooler Intel'}], ['bom', {tdp: 230, v: 90}], ['parceiro', {tdp: 250, v: 50, marketplace: true}]]
            .map(([id, o]) => [id, {id, tipo: 'cooler', grupo: 'Air cooler', ar: true, titulo: 'Air Cooler AMD e Intel', hojeVisto: true, ...o}]))).map(o => o.id)""")
        self.assertEqual(ids, ['bom'])

    def test_mala_respeita_a_cota(self):
        # Só uma das duas cabe sem imposto; levar as duas custaria mais imposto do que a segunda economiza.
        m = self.js("melhorMala([{usd: 800, economia: 1000}, {usd: 700, economia: 900}, {usd: 100, economia: -50}], {cota: 1000, ptax: 5})")
        self.assertEqual((m['ids'], m['imposto']), ([0], 0))
        m = self.js("melhorMala([{usd: 800, economia: 1000}, {usd: 700, economia: 900}], {cota: 1000, viajantes: 2, ptax: 5})")
        self.assertEqual((sorted(m['ids']), m['economia']), ([0, 1], 1900))
        self.assertEqual(self.js('excessoDaCota([1500], 1000, 2)'), 500)     # uma peça não se divide entre duas pessoas

    def test_destino_da_viagem(self):
        ler = lambda guardado: self.js(f"(() => {{ localStorage.getItem = () => {json.dumps(json.dumps(guardado))}; const d = lerDestino(); return [d.id, d.tax]; }})()")
        self.assertEqual(ler(None), ['nj', 6.625])
        self.assertEqual(ler({'destino': 'miami', 'tax': 1}), ['miami', 7])
        self.assertEqual(ler({'destino': 'outro', 'tax': 6.5}), ['outro', 6.5])
        # Guardado antes de existir a escolha: só o imposto. 6,5 era o valor de fábrica.
        self.assertEqual([ler({'tax': t})[0] for t in (0, 6.5, 8)], ['zero', 'nj', 'outro'])
        self.assertEqual(self.js("""['nj', 'orlando'].map(id => DESTINOS.find(d => d.id === id)).map(d =>
            ['Micro Center (in store)', 'Micro Center', 'Central Computers (in store)', 'Newegg'].map(l => longeDoDestino(l, d)))"""),
            [[False, False, True, False], [True, False, True, False]])

    def test_troca_de_destino_preserva_a_lista(self):
        g = self.js("""(() => { let g = '{"lista":["a"],"viaj":2}'; localStorage.getItem = () => g; localStorage.setItem = (k, v) => { g = v; };
            gravarDestino('nyc'); return JSON.parse(g); })()""")
        self.assertEqual(g, {'lista': ['a'], 'viaj': 2, 'destino': 'nyc', 'tax': 8.875})

    def test_endereco_do_aviso_e_lido_pela_coleta(self):
        import sys
        from urllib.parse import parse_qs, urlparse
        sys.path.insert(0, str(APP.parent / 'coleta'))
        import avisos
        url = self.js("linkAviso([{chave: 'soma gpu:1+cpu:2', alvo: 5000, nome: 'PC'}, {chave: 'gpu:1', alvo: 3499.9, nome: 'Placa | @x'}])")
        alvos, ruins = avisos.ler_alvos(parse_qs(urlparse(url).query)['body'][0])
        self.assertEqual(([(a['modo'], a['alvo']) for a in alvos], ruins), ([('soma', 5000), ('produto', 3499.9)], 0))


if __name__ == '__main__':
    unittest.main()
