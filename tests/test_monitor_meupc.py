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
        # Cada caso: variação contra as leituras anteriores, variação do tipo em 3 meses, lugar no ano.
        selos = self.js("""[[-8, 0, 'meio'], [-8, -10, 'alto'], [4, 0, 'meio'], [0, 0, 'baixo'], [0, 12, 'alto'], [0, 0, 'alto'], [0, 0, 'meio'], [0, 0, 'pouco']].map(([dp, v3, nivel]) =>
            conselho({hojeVisto: true, v: 100, med: 100, dp, dr: dp, desde: '2026-12-10'}, {origem: 'exata', nome: 'X', v3, ano: {nivel, n: 12, baratos: 3}}, PECAS[0]).selo)
            .concat(conselho({hojeVisto: true, v: 100}, null, PECAS[0]).selo, conselho(null, null, PECAS[0]).selo)""")
        self.assertEqual(selos, ['Compre agora', 'Em oferta', 'Espere um pouco', 'Bom mês', 'Não demore', 'Mês caro', 'Preço normal', 'Pouco histórico', 'Pouco histórico', 'Sem estoque'])

    def test_alta_so_apressa_onde_o_historico_mostrou(self):
        r = self.js("""['ram', 'gpu', 'fonte', 'cpu'].flatMap(id => [12, -12].map(v3 => conselho({hojeVisto: true, v: 100, med: 100, dp: 0, dr: 0, desde: '2026-12-10'}, {nome: 'X', v3, ano: {nivel: 'alto', n: 12, baratos: 9}}, PECAS.find(p => p.id === id)).selo))""")
        self.assertEqual(r, ['Não demore', 'Mês caro'] * 2 + ['Mês caro', 'Sem pressa'] * 2)

    def test_posicao_no_ano(self):
        serie = "(n, f) => Array.from({length: n}, (_, k) => ({x: new Date(Date.UTC(2026, 11, 21) - (n - 1 - k) * 7 * DIA), media: f(n - 1 - k)}))"
        niveis = self.js(f"""[[60, k => 100 + k], [60, k => 200 - k], [60, k => 100], [12, k => 100 + k]].map(([n, f]) => posicaoNoAno(({serie})(n, f))).map(a => [a.nivel, a.n, a.baratos])""")
        self.assertEqual(niveis, [['baixo', 12, 0], ['alto', 12, 11], ['estavel', 12, 0], ['pouco', 2, 0]])

    def test_historico_continua_com_a_leitura_diaria(self):
        """Três produtos sobem 10% e um anúncio de parceiro dispara: a categoria sobe 10% a partir do último preço médio."""
        r = self.js("""(() => {
            const pontos = Array.from({length: 60}, (_, k) => ({x: new Date(Date.UTC(2026, 11, 7) - (59 - k) * 7 * DIA), semana: new Date(Date.UTC(2026, 11, 7) - (59 - k) * 7 * DIA).toISOString().slice(0, 10), media: 1000 + k % 2, dias: 4}));
            const c = {id: 'rtx-5060', nome: 'RTX 5060', pontos}; resumirCategoria(c, parseData('2026-12-10'));
            const linhas = [], produtos = {};
            for (const [id, sobe, mk] of [['a', 1.1], ['b', 1.1], ['c', 1.1], ['d', 9, true]]) {
                produtos[id] = {titulo: 'RTX 5060', grupo: 'RTX 5060', visto_ultimo: '2026-12-16', marketplace: mk};
                linhas.push({data: '2026-12-10', id, pix: '100', disponivel: '1'}, {data: '2026-12-15', id, pix: String(100 * sobe), disponivel: '1'}, {data: '2026-12-16', id, pix: String(100 * sobe), disponivel: '1'});
            }
            emendar([c], 'gpu', montarDiario('gpu', produtos, linhas));
            return c.pontos.slice(59).map(q => [q.semana, Math.round(q.media), q.emenda || '']);
        })()""")
        self.assertEqual(r, [['2026-12-07', 1001, ''], ['2026-12-14', 1101, 'categoria']])

    def test_todos_os_tipos_tem_historico(self):
        """Cada tipo de peça acha a categoria do Pangoly da maioria dos produtos vendidos pela KaBuM."""
        for tipo, pg in [('ram', 'ram'), ('cpu', 'cpu'), ('gpu', 'vga'), ('ssd', 'ssd'), ('placa-mae', 'motherboard'), ('fonte', 'psu'), ('gabinete', 'case'), ('cooler', 'cpu-cooler'), ('monitor', 'monitor'), ('hd', 'hdd')]:
            pasta = APP / ('dados' if tipo == 'ram' else f'dados/componentes/{tipo}')
            produtos = json.loads((pasta / 'produtos.json').read_text(encoding='utf-8'))
            visto = max(p['visto_ultimo'] for p in produtos.values())
            venda = [p for p in produtos.values() if not p.get('marketplace') and p['visto_ultimo'] == visto]
            with open(APP / f'dados/fontes/pangoly/{pg}.csv', encoding='utf-8') as f:
                existe = sorted({l.split(',')[0].split('/')[1] for l in f.readlines()[1:]})
            achou = self.js(f"{json.dumps(venda)}.filter(p => categoriaDe({json.dumps(tipo)}, p, new Set({json.dumps(existe)}))).length")
            self.assertGreater(achou / len(venda), 0.6, tipo)

    def test_peca_comprada_vale_o_que_foi_pago_no_grafico(self):
        r = self.js("""totalPorDia([{comprado: {preco: 850}, preco: 1500, p: {pontos: [{x: new Date(0), y: 1500}]}}, {preco: 90, p: {pontos: [{x: new Date(0), y: 100}, {x: new Date(DIA), y: 90}]}}]).map(q => q.y)""")
        self.assertEqual(r, [950, 940])

    def test_combina_com_o_que_ja_foi_comprado(self):
        r = self.js("""[['LGA 1700', 'DDR4', 'ATX'], ['LGA 1851', 'DDR5', 'Mini-ITX']].map(([soq, ddr, forma]) => combina([
            {slot: 'cpu', p: {titulo: 'Core ' + soq, grupo: 'x'}}, {slot: 'mb', p: {soquete: 'LGA1700', ddr: 'DDR4', forma: 'Micro-ATX'}},
            {slot: 'ram', p: {sub: ddr}}, {slot: 'case', p: {forma}}])).map(r => [r.erros.length, r.conferidos])""")
        self.assertEqual(r, [[0, 3], [3, 3]])

    def test_copia_em_link_e_compras_guardadas(self):
        r = self.js("""(() => {
            const guarda = {}; localStorage.getItem = k => guarda[k] ?? null; localStorage.setItem = (k, v) => { guarda[k] = v; };
            const item = (slot, id, preco) => ({slot, tipo: TIPO_DO_SLOT[slot], id, nome: 'Peça é "boa"', preco});
            MeuPC.gravar({desde: '2026-10-01', hash: 'cpu=1&mb=2', itens: [{...item('cpu', '1', 900), desde: '2026-10-01', comprado: {preco: 850, em: '2026-10-05'}}, {...item('mb', '2', 500), desde: '2026-10-01'}]});
            const volta = MeuPC.doLink(MeuPC.paraLink(MeuPC.ler())), igual = JSON.stringify(volta.itens.map(i => [i.id, i.nome, i.comprado?.preco])) === JSON.stringify(MeuPC.ler().itens.map(i => [i.id, i.nome, i.comprado?.preco]));
            const novo = MeuPC.salvar([item('mb', '3', 400)], 'mb=3');   // o montador mandou um PC sem a peça comprada
            return [igual, novo.itens.map(i => i.id), novo.hash, MeuPC.doLink('lixo'), Object.keys(MeuPC.compras())];
        })()""")
        self.assertEqual(r, [True, ['3', '1'], 'mb=3&cpu=1', None, ['cpu']])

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
