"""Monte seu PC (REP-0026, app/montar.html): marcas, onde comprar e preço com ou sem imposto. Roda a página no Node, com os dados do repositório."""
import json, re, shutil, subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'projects/REP-0026-monitor-precos/app'
if not APP.exists():  # caderno novo (scripts/new_group.py) não traz os projetos
    raise unittest.SkipTest('só no caderno com o projeto REP-0026')

# Um navegador de mentira: qualquer elemento aceita tudo, e os arquivos de dados vêm do disco.
NAVEGADOR = """
const fs = require('fs'), nada = () => falso, guarda = {};
const falso = new Proxy(function () {}, {get: (t, k) => k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? function* () {} : k === 'length' ? 0 : k === 'value' ? (t.v ?? '') : k === 'then' ? undefined : falso, set: (t, k, v) => { if (k === 'value') t.v = v; return true; }, apply: () => falso});
globalThis.document = {documentElement: falso, head: falso, readyState: 'loading', addEventListener() {}, querySelector: nada, querySelectorAll: () => [], getElementById: nada, createElement: nada};
globalThis.matchMedia = () => ({matches: false}); globalThis.addEventListener = () => {};
globalThis.localStorage = {getItem: k => guarda[k] ?? null, setItem(k, v) { guarda[k] = String(v); }, removeItem(k) { delete guarda[k]; }};
globalThis.location = {hash: '#orc=6000&uso=jogos1080', pathname: '/', search: ''}; globalThis.history = {replaceState(a, b, u) { location.hash = u; }};
globalThis.IntersectionObserver = class { observe() {} };
globalThis.getComputedStyle = () => ({getPropertyValue: () => ''});
globalThis.fetch = async f => { const t = fs.readFileSync(f, 'utf8'); return {ok: true, text: async () => t, json: async () => JSON.parse(t)}; };
"""


@unittest.skipUnless(shutil.which('node'), 'sem Node')
class OndeComprar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pagina = re.findall(r'<script>(.*?)</script>', (APP / 'montar.html').read_text(encoding='utf-8'), re.S)[-1].replace('carregar();\n', '')
        # O gráfico do histórico não interessa aqui e precisaria de um DOM de verdade.
        cls.codigo = NAVEGADOR + '\n'.join((APP / n).read_text(encoding='utf-8') for n in ['painel.js', 'seguir.js', 'meupc.js']) + pagina + '\ndesenharTempo = () => {};\n'

    def js(self, corpo):
        r = subprocess.run(['node', '-'], input=self.codigo + f'\n(async () => {{ await carregar(); const r = (() => {{ {corpo} }})(); console.log(JSON.stringify(r)); }})().catch(e => {{ console.error(e); process.exit(1); }});',
                           capture_output=True, text=True, timeout=120, cwd=APP)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        return json.loads(r.stdout)

    def test_loja_de_dentro_da_china(self):
        r = self.js("""const o = opc('cpu'), mes = d => new Date(Date.now() - d * 864e5).toISOString().slice(0, 7);
            const ref = d => ({mes: mes(d), cny_brl: D.imp.ptax / 7, link: '', itens: [{peca: 'cpu', grupo: o.curto, cny: 700}, {peca: 'cpu', grupo: 'outro', cny: 1}]});
            localStorage.setItem('monitor-imposto', 'com');
            D.china = lojaChina(ref(30)); const f = precoLa('cpu', 'china', D.esc), c = contaDe(f), eua = contaDe({modo: 'eua', usd: 100});
            const m = cenario('mistura').fora.cpu, fora = cenario('china').fora.cpu;
            return {usd: f.usd, interno: f.interno, igualEUA: Math.abs(c.brl - eua.brl), mistura: !!m?.interno, china: !!fora?.interno, velha: lojaChina(ref(200)), nada: lojaChina(null)};""")
        self.assertEqual((r['usd'], r['interno'], r['mistura'], r['china'], r['velha'], r['nada']), (100, True, False, True, None, None))
        self.assertLess(r['igualEUA'], 0.01)   # mesma regra de loja fora do Remessa Conforme

    def test_leitura_velha_da_china_nao_entra(self):
        r = self.js("""const l = dias => [{origem: 'China', data: new Date(Date.now() - dias * 864e5).toISOString().slice(0, 10), tipo: 'DDR4', gb: '16',
                importado_brl: '400', preco_usd: '50', ptax: '5', titulo: 'Kingbank DDR4 16GB', id: '1'}];
            return [opcoesChina(l(3)).length, opcoesChina(l(20)).length, opcoesChina([]).length];""")
        self.assertEqual(r, [1, 0, 0])

    def test_mistura_nunca_perde_dos_lugares_e_total_bate_com_a_tela(self):
        for imposto in ['com', 'sem']:
            r = self.js(f"""localStorage.setItem('monitor-imposto', '{imposto}');
                const t = Object.fromEntries(ONDES.map(o => [o.id, cenario(o.id)]));
                return {{t: Object.fromEntries(Object.entries(t).map(([k, c]) => [k, c.total])), tela: ONDES.map(o => {{ D.onde = o.id; aplicarOnde(); return Math.abs(totalAgora() - t[o.id].total); }}),
                    pecas: SLOTS.filter(s => opc(s.id)?.preco > 0).length, conta: ['mala', 'eua', 'china'].map(k => t[k].la.length + t[k].falta.length), lojaChina: t.china.la.some(k => t.china.fora[k].interno)}};""")
            # Loja de dentro da China fica fora da mistura (falta frete e agente), então ali o total pode ser menor.
            for lugar in ['br', 'mala'] + ([] if r['lojaChina'] else ['china']):
                self.assertLessEqual(r['t']['mistura'], r['t'][lugar] + 0.01, (imposto, lugar))
            self.assertLess(max(r['tela']), 0.01)
            self.assertEqual(r['conta'], [r['pecas']] * 3)   # toda peça aparece: ou com preço lá, ou como falta

    def test_sem_imposto_tira_so_o_imposto_do_brasil(self):
        r = self.js("""const f = {modo: 'china', usd: 100}, m = {modo: 'mala', usd: 100}, por = {};
            for (const i of ['com', 'sem']) { localStorage.setItem('monitor-imposto', i); por[i] = [contaDe(f).brl, contaDe(m).brl, contaDe({...f, modo: 'eua'}).brl, empate(1000, true, false)]; }
            return {...por, ptax: D.imp.ptax, iof: D.imp.iof, tax: lerDestino().tax, volta: (localStorage.setItem('monitor-imposto', 'com'), contaDe({modo: 'china', usd: por.com[3]}).brl)};""")
        self.assertAlmostEqual(r['sem'][0], 100 * r['ptax'], places=4)
        self.assertGreater(r['com'][0], r['sem'][0])
        self.assertAlmostEqual(r['com'][1], r['sem'][1])   # na mala, sales tax e IOF são cobrados na compra
        self.assertAlmostEqual(r['sem'][1], 100 * (1 + r['tax'] / 100) * r['ptax'] * (1 + r['iof']), places=4)
        self.assertAlmostEqual(r['sem'][2], 100 * r['ptax'] * (1 + r['iof']), places=4)
        self.assertTrue(970 < r['volta'] <= 1000)   # o preço de empate leva de volta ao preço daqui

    def test_trocar_de_marca_mantem_o_pc_encaixado(self):
        r = self.js("""const ruins = e => conferir(e).filter(c => c.nivel === 'erro').length, out = [];
            for (const slot of ['cpu', 'gpu']) for (const m of marcasDe(slot)) { const e = comMarca(D.esc, slot, m); if (e) out.push([slot, m, opcDe(e, slot).marca, ruins(e)]); }
            const antes = JSON.stringify(D.esc); trocarMarca('cpu', opc('cpu').marca === 'AMD' ? 'Intel' : 'AMD'); const meio = JSON.stringify(D.esc);
            trocarMarca('cpu', opc('cpu').marca === 'AMD' ? 'Intel' : 'AMD');
            return {out, mudou: antes !== meio, voltou: antes === JSON.stringify(D.esc)};""")
        self.assertEqual({m for s, m, _, _ in r['out'] if s == 'cpu'}, {'AMD', 'Intel'})   # placa de vídeo de uma marca pode acabar na loja
        for slot, pedida, veio, erros in r['out']:
            self.assertEqual((veio, erros), (pedida, 0), slot)
        self.assertTrue(r['mudou'] and r['voltou'])

    def test_orcamento_respeita_a_marca_e_a_escolha_a_mao_vence(self):
        r = self.js("""D.pref = {cpu: 'AMD', gpu: 'AMD'}; const pc = montarPorOrcamento(20000, 'jogos1080')?.esc;
            D.fora = {ssd: {modo: 'br'}, ram: {modo: 'china', usd: 1}}; D.onde = 'mala'; aplicarOnde(); salvar();
            const l = lerLink(location.hash.slice(1));
            return {marcas: pc ? [opcDe(pc, 'cpu').marca, opcDe(pc, 'gpu').marca] : ['AMD', 'AMD'], ssd: D.fora.ssd, ram: D.fora.ram, onde: l.onde, pref: l.pref, fora: Object.keys(l.fora).sort()};""")
        self.assertEqual(r['marcas'], ['AMD', 'AMD'])
        self.assertEqual((r['ssd'], r['ram']), ({'modo': 'br'}, {'modo': 'china', 'usd': 1}))
        self.assertEqual((r['onde'], r['pref'], r['fora']), ('mala', {'cpu': 'AMD', 'gpu': 'AMD'}, ['ram', 'ssd']))


class ComOuSemImposto(unittest.TestCase):
    def test_toda_pagina_com_preco_de_fora_tem_a_escolha(self):
        for pagina in ['montar.html', 'comprar-eua.html', 'meu-pc.html', 'internacional.html']:
            html = (APP / pagina).read_text(encoding='utf-8')
            self.assertIn('id="imposto"', html, pagina)
            self.assertIn("ligarImposto($('#imposto')", html, pagina)


if __name__ == '__main__':
    unittest.main()
