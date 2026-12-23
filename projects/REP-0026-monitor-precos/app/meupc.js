/* Monitor de preços de peças (REP-0026): o PC que a pessoa está montando, guardado neste navegador.
   Usado por montar.html (salva), meu-pc.html (acompanha) e index.html (resumo). Depende de painel.js e seguir.js. */
'use strict';

// Peça do montador -> tipo de peça do site (PECAS em painel.js, DIARIO em seguir.js).
const TIPO_DO_SLOT = {cpu: 'cpu', mb: 'placa-mae', ram: 'ram', gpu: 'gpu', ssd: 'ssd', psu: 'fonte', case: 'gabinete', cooler: 'cooler', monitor: 'monitor', hd: 'hd'};
const CHAVE_PC = 'monitor-meupc';
const MeuPC = {
  ler() { const v = lerLS(CHAVE_PC, null); return v && Array.isArray(v.itens) && v.itens.length ? v : null; },
  gravar(v) { gravarLS(CHAVE_PC, v); return v; },
  apagar() { try { localStorage.removeItem(CHAVE_PC); } catch {} },
  // itens: [{slot, tipo, id, nome, preco}]. Peça que continua igual mantém a data, o preço do primeiro dia e a compra.
  salvar(itens, hash) {
    const antes = MeuPC.ler(), velho = Object.fromEntries((antes?.itens || []).map(i => [i.slot, i]));
    return MeuPC.gravar({...antes, desde: antes?.desde || isoHoje(), hash,
      itens: itens.map(i => { const a = velho[i.slot]; return a && (a.id === i.id || a.comprado) ? a : {...i, desde: isoHoje()}; })});
  },
};

// ------------------------------------------------------------------ cada peça hoje
const grupoDe = p => p.tipo === 'ram' ? `${p.sub} ${p.gb} GB` : p.grupo;
const ORDEM_FORMA = {'Mini-ITX': 0, 'Micro-ATX': 1, ATX: 2, 'E-ATX': 3};
// Ventoinhas escritas no título: "Com 3 Fans", "4x FAN", "Sem Fans". null = o anúncio não diz.
function ventoinhas(t) {
  if (/sem\s+(fans?|ventoinhas?|coolers?)/i.test(t)) return 0;
  const m = /(\d+)\s*x?\s*(?:fans?|ventoinhas?|coolers?)\b/i.exec(t);
  return m && +m[1] > 0 && +m[1] <= 12 ? +m[1] : null;
}
const geracaoSSD = t => +(/PCIe\s*(?:Gen\s*)?(\d)/i.exec(t || '') || [])[1] || 0;
const soPara = t => /\bAMD\b|\bAM[45]\b/i.test(t) ? (/\bintel\b|\bLGA/i.test(t) ? null : 'AMD') : /\bintel\b|\bLGA/i.test(t) ? 'Intel' : null;   // cooler que só encaixa numa marca
// Produtos vendidos pela própria KaBuM que servem no lugar deste sem perder nada do que o anúncio informa, do mais barato ao mais caro.
function parecidos(p, produtos) {
  return Object.values(produtos).filter(o => o.id !== p.id && o.hojeVisto && o.v != null && !o.marketplace && grupoDe(o) === grupoDe(p)
    && (p.tipo !== 'gpu' || o.vram === p.vram)
    && (p.tipo !== 'placa-mae' || (o.ddr === p.ddr && o.forma && p.forma && ORDEM_FORMA[o.forma] <= ORDEM_FORMA[p.forma]))
    && (p.tipo !== 'gabinete' || (!o.com_fonte && (ventoinhas(o.titulo) || 0) >= (ventoinhas(p.titulo) || 0)))
    && (p.tipo !== 'cooler' || ((o.tdp || 0) >= (p.tdp || 0) && (!p.ar || o.tdp || o.v >= 60) && [null, soPara(p.titulo)].includes(soPara(o.titulo))))
    && (p.tipo !== 'monitor' || (o.hz || 60) >= (p.hz || 60)) && (p.tipo !== 'ram' || (o.mhz || 0) >= (p.mhz || 0))
    && (p.tipo !== 'ssd' || geracaoSSD(o.titulo) >= geracaoSSD(p.titulo))).sort((a, b) => a.v - b.v);
}
/* Compro agora ou espero? `a` é a análise do produto (seguir.js); `idx`, o histórico da peça toda (indiceTipo em painel.js).
   Devolve {nivel, selo, frase}. nivel: queda (bom), alta (ruim), meio. */
function conselho(a, idx, peca) {
  const d = s => dataBR(parseData(s)).slice(0, 5), tri = idx?.v3 ?? 0, plural = peca.plural.charAt(0).toUpperCase() + peca.plural.slice(1);
  if (!a || !a.hojeVisto || a.v == null) return {nivel: 'meio', selo: 'Sem estoque', frase: 'Não estava à venda na última leitura.'};
  const onda = tri >= 5 ? ` ${plural} subiram ${Math.round(tri)}% em 3 meses.` : tri <= -5 ? ` ${plural} caíram ${Math.round(-tri)}% em 3 meses.` : '';
  if (a.dp <= -QUEDA_MIN || (a.dp <= -3 && a.noMinimo)) return {nivel: 'queda', selo: 'Compre agora',
    frase: `Está ${BRL0(-a.dr)} abaixo do preço normal deste modelo${a.noMinimo ? `, o menor desde ${d(a.desde)}` : ''}.${onda}`};
  if (a.dp >= 3) return {nivel: 'alta', selo: 'Espere um pouco', frase: `Está ${BRL0(a.dr)} acima do preço normal: nos últimos dias saía por ${BRL0(a.med)}.${onda}`};
  const normal = a.dp == null ? 'Começamos a acompanhar este modelo agora.' : 'Este modelo está no preço normal dele.';
  if (tri >= 5) return {nivel: 'meio', selo: 'Não demore', frase: `${normal}${onda} Esperar tem saído mais caro.`};
  if (tri <= -5) return {nivel: 'meio', selo: 'Sem pressa', frase: `${normal}${onda} Dá para esperar uma oferta.`};
  return {nivel: 'meio', selo: 'Preço normal', frase: `${normal} Compre quando precisar.`};
}
// Lê o preço de hoje de cada peça salva. Devolve [{...item, p, preco, estoque, barato}] (barato = parecida mais barata).
async function lerMeuPC(pc) {
  const tipos = [...new Set(pc.itens.map(i => i.tipo).filter(t => DIARIO[t]))];
  const diarios = Object.fromEntries(await Promise.all(tipos.map(async t => [t, await lerDiario(t)])));
  return pc.itens.map(i => {
    const p = diarios[i.tipo]?.produtos[i.id] || null, estoque = !!p?.hojeVisto && p.v != null;
    const ultimo = p?.pontos?.at(-1)?.y ?? i.preco, outra = p && !i.comprado ? parecidos(p, diarios[i.tipo].produtos)[0] : null;
    return {...i, precoSalvo: i.preco, p, estoque, preco: estoque ? p.v : ultimo, barato: outra && (!estoque || outra.v < p.v * 0.97) ? outra : null, dia: diarios[i.tipo]?.hoje};
  });
}
// Total do PC em cada dia de leitura. Antes da primeira leitura de uma peça, vale o primeiro preço dela; sem estoque, o último.
function totalPorDia(itens) {
  const abertos = itens.filter(i => i.p?.pontos?.length);
  const dias = [...new Set(abertos.flatMap(i => i.p.pontos.map(q => +q.x)))].sort((a, b) => a - b);
  const fixo = itens.filter(i => !i.p?.pontos?.length).reduce((t, i) => t + (i.comprado?.preco ?? i.preco ?? 0), 0);
  return dias.map(d => ({x: new Date(d), y: fixo + abertos.reduce((t, i) => { const ate = i.p.pontos.filter(q => +q.x <= d); return t + (ate.at(-1) || i.p.pontos[0]).y; }, 0)}));
}

// ------------------------------------------------------------------ a mesma peça nos EUA
// `eua`: linhas de dados/eua/produtos.csv. O produto idêntico, se houver; senão o mais barato do mesmo grupo.
function acharNosEUA(eua, {peca, link, grupo, vram, ddr, formaMax}) {
  const igual = eua.find(e => e.peca === peca && e.br_tipo === 'igual' && e.br_link === link);
  if (igual) return {e: igual, igual: true};
  if (!grupo || !['cpu', 'gpu', 'ram', 'ssd', 'placa-mae', 'fonte', 'hd'].includes(peca)) return null;
  const serve = e => {
    if (e.peca !== peca || e.grupo !== grupo) return false;
    if (peca === 'gpu' && vram && !new RegExp(`\\b${vram}\\s?GB`, 'i').test(e.nome)) return false;
    if (peca !== 'placa-mae') return true;
    const escrito = /DDR[45]/i.exec(e.nome)?.[0].toUpperCase();
    if (/LGA1700/.test(grupo) ? escrito !== ddr : escrito && ddr && escrito !== ddr) return false;
    const forma = /mini-?itx/i.test(e.nome) ? 0 : /micro-?atx|\bmatx/i.test(e.nome) ? 1 : /e-?atx/i.test(e.nome) ? 3 : 2;
    return formaMax == null || forma <= formaMax;
  };
  const e = eua.filter(serve).reduce((a, b) => !a || +b.usd < +a.usd ? b : a, null);
  return e && {e, igual: false};
}
// Imposto (em dólar) por passar da cota: cada peça vai inteira na mala de um viajante, a mais cara primeiro.
function excessoDaCota(valores, cota, viajantes) {
  const malas = Array(Math.max(1, viajantes)).fill(0);
  for (const v of [...valores].sort((a, b) => b - a)) malas[malas.indexOf(Math.min(...malas))] += v;
  return malas.reduce((t, m) => t + Math.max(0, m - cota), 0);
}
/* Quais peças trazer: testa todas as combinações e fica com a que mais economiza, já descontado o imposto da cota.
   pecas: [{usd (com sales tax), economia (R$)}]. No máximo 12 peças; um PC tem 10. */
function melhorMala(pecas, {cota, viajantes = 1, ptax}) {
  const c = pecas.map((p, i) => ({...p, i})).filter(p => p.economia > 0).sort((a, b) => b.economia - a.economia).slice(0, 12);
  let melhor = {ids: [], usd: 0, excesso: 0, imposto: 0, economia: 0};
  for (let m = 1; m < 1 << c.length; m++) {
    const s = c.filter((_, k) => m >> k & 1), excesso = excessoDaCota(s.map(p => p.usd), cota, viajantes), imposto = excesso * 0.5 * ptax;
    const economia = s.reduce((t, p) => t + p.economia, 0) - imposto;
    if (economia > melhor.economia + 0.01) melhor = {ids: s.map(p => p.i), usd: s.reduce((t, p) => t + p.usd, 0), excesso, imposto, economia};
  }
  return melhor;
}

// ------------------------------------------------------------------ aviso por e-mail (coleta/avisos.py)
// linhas: [{chave, alvo, nome, moeda}]. Abre uma Issue preenchida; quem comenta nela, quando o preço bate, é o monitor.
function linkAviso(linhas) {
  const v = (n, m) => `${m || 'R$'} ${n.toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
  const nome = s => String(s || '').replace(/[|\r\n@#<>]/g, ' ').slice(0, 70);
  const corpo = `Quero um aviso quando o preço chegar a estes valores (pode mudar os números):\n\n${linhas.map(l => `- ${l.chave} | ${v(l.alvo, l.moeda)} | ${nome(l.nome)}`).join('\n')}\n\nÉ só apertar o botão verde para criar. O monitor confere uma vez por dia e comenta aqui; o GitHub manda o comentário para o seu e-mail. Para parar, feche esta Issue.\n`;
  return 'https://github.com/PedroCamargoLINCE/maGbRAIN/issues/new?' + new URLSearchParams({template: 'aviso-de-preco.md', title: `Aviso de preço: ${linhas.length === 1 ? nome(linhas[0].nome) : linhas.length + ' alvos'}`, body: corpo});
}
const emLista = v => v.length < 2 ? v.join('') : v.slice(0, -1).join(', ') + ' e ' + v.at(-1);
const nomeMin = tipo => /^(ssd|hd)$/.test(tipo) ? tipo.toUpperCase() : DIARIO[tipo].nome.toLowerCase();
