// Mede a regra do "Bom mês" (app/painel.js, posicaoNoAno) no histórico do Pangoly: o que aconteceu com o preço depois.
// Uso: node coleta/medir_conselho.js, dentro de projects/REP-0026-monitor-precos.
// Para cada categoria, a cada 4 semanas, a regra vê só o passado (um ano ou mais); depois, comparamos o preço daquele
// momento (média de 4 semanas) com a média dos 6 meses seguintes. As janelas se sobrepõem, então os casos não são independentes.
const fs = require('fs'), path = require('path'), APP = path.join(__dirname, '../app');
const el = {insertAdjacentHTML() {}, dataset: {}, style: {}};
Object.assign(globalThis, {
  document: {documentElement: el, head: el, readyState: 'loading', addEventListener() {}, querySelector: () => null, querySelectorAll: () => []},
  matchMedia: () => ({matches: false}), addEventListener() {}, localStorage: {getItem: () => null, setItem() {}, removeItem() {}},
  fetch: async f => { const t = fs.readFileSync(path.join(APP, f), 'utf8'); return {ok: true, text: async () => t, json: async () => JSON.parse(t)}; },
});
async function medir() {
  const casos = [], info = await pegar('dados/fontes/pangoly/categorias.json', 'json');
  for (const peca of PECAS) for (const c of await pangolyTipo(peca.pg, info.ate)) {
    if (c.paradoDesde) continue;
    const s = c.pontos;
    for (let k = 52; k < s.length; k += 4) {
      const fim = +s[k].x + 182 * DIA, ate = s.slice(0, k + 1), futuro = s.slice(k + 1).filter(q => +q.x <= fim), a = posicaoNoAno(ate);
      if (+s.at(-1).x < fim || futuro.length < 18 || a.n < 12) continue;   // sem os 6 meses seguintes inteiros, não dá para julgar
      casos.push({nivel: a.nivel, v3: variacoes(ate, 'media').v3, mem: SOBE_JUNTO.includes(peca.id), recente: fim >= +parseData('2025-09-01'), depois: futuro.reduce((t, q) => t + q.media, 0) / futuro.length / a.agora - 1});
    }
  }
  const conta = (nome, f) => {
    const v = casos.filter(f), p = g => `${Math.round(v.filter(g).length / v.length * 100)}%`;
    console.log(`${nome.padEnd(58)} ${String(v.length).padStart(4)} casos | depois mais caro ${p(x => x.depois > 0.03).padStart(4)} | igual ${p(x => Math.abs(x.depois) <= 0.03).padStart(4)} | mais barato ${p(x => x.depois < -0.03).padStart(4)}`);
  };
  conta('Bom mês, todas as peças', x => x.nivel === 'baixo');
  conta('  e ainda caindo 5% ou mais em 3 meses', x => x.nivel === 'baixo' && x.v3 <= -5);
  conta('Mês caro, memória/SSD/HD/placa de vídeo', x => x.nivel === 'alto' && x.mem);
  conta('  subindo, antes de set/2025', x => x.nivel === 'alto' && x.mem && x.v3 >= 5 && !x.recente);
  conta('  subindo, de set/2025 em diante', x => x.nivel === 'alto' && x.mem && x.v3 >= 5 && x.recente);
  conta('Mês caro, as outras seis peças', x => x.nivel === 'alto' && !x.mem);
  conta('  mesmo subindo 5% ou mais em 3 meses', x => x.nivel === 'alto' && !x.mem && x.v3 >= 5);
  conta('Qualquer mês', () => true);
}
(0, eval)(['painel.js', 'seguir.js', 'meupc.js'].map(f => fs.readFileSync(path.join(APP, f), 'utf8')).join('\n') + `\n;(${medir})()`);
