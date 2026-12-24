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
    // Peça já comprada nunca sai daqui: vale no lugar da que veio do montador e continua na lista mesmo que ele não a mande.
    const compradas = (antes?.itens || []).filter(i => i.comprado && !itens.some(x => x.slot === i.slot)), q = new URLSearchParams(hash || '');
    for (const i of antes?.itens || []) if (i.comprado) q.set(i.slot, i.id);
    return MeuPC.gravar({...antes, desde: antes?.desde || isoHoje(), hash: compradas.length || (antes?.itens || []).some(i => i.comprado) ? q.toString() : hash,
      itens: [...itens.map(i => { const a = velho[i.slot]; return a && (a.id === i.id || a.comprado) ? a : {...i, desde: isoHoje()}; }), ...compradas]});
  },
  // As peças já compradas: {slot: {id, preco, em, nome}}.
  compras() { return Object.fromEntries((MeuPC.ler()?.itens || []).filter(i => i.comprado).map(i => [i.slot, {id: i.id, nome: i.nome, preco: i.comprado.preco, em: i.comprado.em}])); },
  // Cópia num link, para outro aparelho ou para guardar: a lista inteira, com as compras, vai no endereço (depois do #, que não é enviado ao servidor).
  paraLink(v) { return btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(v)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); },
  doLink(t) {
    try {
      const v = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(t.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0)))), data = s => /^\d{4}-\d\d-\d\d$/.test(s) ? s : isoHoje(), vistos = new Set();
      const itens = v.itens.filter(i => TIPO_DO_SLOT[i.slot] && !vistos.has(i.slot) && vistos.add(i.slot) && /^[\w-]{1,40}$/.test(i.id) && +i.preco > 0).map(i => ({slot: i.slot, tipo: TIPO_DO_SLOT[i.slot], id: String(i.id), nome: String(i.nome).slice(0, 120), preco: +i.preco, desde: data(i.desde), ...(i.comprado && +i.comprado.preco > 0 && {comprado: {preco: +i.comprado.preco, em: data(i.comprado.em)}})}));
      return itens.length ? {desde: data(v.desde), hash: String(v.hash || '').slice(0, 2000), itens} : null;
    } catch { return null; }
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
// ------------------------------------------------------------------ histórico do tipo de cada peça
function soqueteCPU(p) {
  const m = /\b(AM4|AM5)\b/i.exec(p.titulo) || /LGA\s*(\d{4})/i.exec(p.titulo);
  if (m) return /^\d/.test(m[1]) ? 'LGA' + m[1] : m[1].toUpperCase();
  const g = p.grupo;
  if (/^Ryzen \d [35]\d{3}/.test(g)) return 'AM4';
  if (/^Ryzen \d [789]\d{3}/.test(g)) return 'AM5';
  if (/Ultra/.test(g)) return 'LGA1851';
  if (/i\d-1[234]\d{3}/.test(g)) return 'LGA1700';
  return null;
}
function familiaCPU(g) {
  let m = /^Ryzen \d (\d)\d{3}(G?)/.exec(g);
  if (m) return {2: 'am4-pinnacle-ridge', 3: m[2] ? null : 'am4-matisse', 5: m[2] ? 'am4-cezanne' : 'am4-vermeer', 7: 'am5-raphael', 8: 'am5-phoenix', 9: 'am5-granite-ridge'}[m[1]] || null;
  if (/Ultra/.test(g)) return 'lga1851-arrow-lake';
  m = /i\d-(\d{2})\d{3}/.exec(g);
  return m ? {10: 'lga1200-comet-lake', 11: 'lga1200-rocket-lake', 12: 'lga1700-alder-lake', 13: 'lga1700-raptor-lake', 14: 'lga1700-raptor-lake'}[m[1]] || null : null;
}
function catSSD(tipo, gb, gen, existe) {
  const cap = gb <= 130 ? (gb >= 128 ? '128gb' : '120gb') : gb <= 260 ? (gb === 240 ? '240gb' : gb === 250 ? '250gb' : '256gb')
    : gb <= 520 ? (gb === 480 ? '480gb' : gb === 512 ? '512gb' : '500gb') : gb <= 1030 ? '1tb' : gb <= 2100 ? '2tb' : gb <= 4200 ? '4tb' : null;
  if (!cap) return null;
  const cands = tipo === 'SATA' ? [cap, cap === '512gb' ? '480gb' : cap === '250gb' ? '240gb' : cap].map(c => `${c}-sata-6-gbs`)
    : [gen, 4, 3, 5].map(g => `${cap}-pcie-gen${g}-x4`);
  return cands.find(c => existe.has(c)) || null;
}
// Categoria do histórico (Pangoly) deste produto. `existe`: ids das categorias com dados. Sem a exata, a vizinha mais próxima (exata: false) ou null.
function categoriaDe(tipo, p, existe) {
  const g = p.grupo || '', achar = (exatas, perto = []) => { const e = exatas.find(c => existe.has(c)), v = perto.find(c => existe.has(c)); return e ? {cat: e, exata: true} : v ? {cat: v, exata: false} : null; };
  if (tipo === 'cpu') return achar([familiaCPU(g)]);
  if (tipo === 'gpu') { const c = g.toLowerCase().replace(/ /g, '-'); return achar([c === 'rtx-5060-ti' && p.vram === 8 ? c + '-8gb' : c]); }
  if (tipo === 'ram') return achar([`${p.gb}gb-${(p.sub || p.tipo || '').toLowerCase()}`]);
  if (tipo === 'ssd') return achar([catSSD(/^SATA/.test(g) ? 'SATA' : 'NVMe', p.gb, geracaoSSD(p.titulo) || 4, existe)]);
  if (tipo === 'hd') return achar([p.gb >= 1000 ? `${p.gb / 1000}tb` : `${p.gb}gb`]);
  if (tipo === 'cooler') return achar([p.ar ? 'air-cooler' : `${p.mm}mm-aio`]);
  if (tipo === 'monitor') return achar([`${p.pol}-${p.res}-${p.painel || ''}`.toLowerCase()], [p.painel || 'ips', 'ips'].map(x => `${p.pol === 25 ? 24 : p.pol}-${p.res}-${x}`.toLowerCase()));
  if (tipo === 'gabinete') return achar([p.forma === 'ATX' || p.forma === 'E-ATX' ? (/full[ -]?tower/i.test(p.titulo) ? 'atx-full-tower' : 'atx-mid-tower') : p.forma === 'Micro-ATX' ? (/mid[ -]?tower/i.test(p.titulo) ? 'microatx-mid-tower' : 'microatx-mini-tower') : 'mini-itx-tower']);
  if (tipo === 'placa-mae') {
    const chip = g.split(' ')[0].toLowerCase(), id = c => `${p.soquete}-${/^AM/.test(p.soquete) ? 'amd' : 'intel'}-${c}`.toLowerCase();
    return achar([id(chip)], [{a520: 'b550', b450: 'b550', h610: 'b760', x670e: 'b650e'}[chip]].filter(Boolean).map(id));
  }
  if (tipo === 'fonte') { const s = (p.selo || '').toLowerCase(); return achar([`${p.watts}w-80plus-${s}`], s ? [50, -50].map(d => `${p.watts + d}w-80plus-${s === 'white' ? 'bronze' : s}`) : []); }
  return null;
}
/* Continua o histórico do Pangoly (arquivo baixado à mão, que para numa data) com a leitura diária da KaBuM.
   Dia a dia, a média geométrica da variação dos produtos que tinham preço nos dois dias move o preço médio da categoria.
   Categoria com menos de 3 produtos segue a variação do tipo inteiro. Os pontos novos levam `emenda` ('categoria' ou 'tipo'). */
function emendar(cats, tipo, diario) {
  if (!diario?.dias?.length || !cats.length) return cats;
  const existe = new Set(cats.map(c => c.id)), porCat = {}, todos = Object.values(diario.produtos).filter(p => !p.marketplace);
  for (const p of todos) { const c = categoriaDe(tipo, p, existe); if (c?.exata) (porCat[c.cat] ||= []).push(p); }
  const fimGeral = new Date(Math.max(...cats.map(c => +c.u.x + (c.u.dias - 1) * DIA))), dias = diario.dias.filter(d => d >= diario.inicio && parseData(d) >= fimGeral);
  // Nível relativo ao primeiro dia da emenda: {dia: nível}.
  const cadeia = produtos => {
    const nivel = {[dias[0]]: 1}, precos = produtos.map(p => Object.fromEntries(p.serie.map(q => [q.d, q.v])));
    for (let i = 1; i < dias.length; i++) {
      const logs = precos.filter(s => s[dias[i]] > 0 && s[dias[i - 1]] > 0).map(s => Math.log(s[dias[i]] / s[dias[i - 1]]));
      nivel[dias[i]] = nivel[dias[i - 1]] * (logs.length ? Math.exp(logs.reduce((a, b) => a + b, 0) / logs.length) : 1);
    }
    return nivel;
  };
  if (dias.length < 2) return cats;
  const geral = cadeia(todos);
  for (const c of cats) {
    if (!c.atual || c.paradoDesde) continue;   // preço parado há meses é um anúncio só: não vira série
    const proprios = porCat[c.id] || [], suficiente = proprios.filter(p => p.hojeVisto && p.v != null).length >= 3;
    const nivel = suficiente ? cadeia(proprios) : geral, partida = media4(c.pontos.slice(-2), c.u.x, 'media'), semanas = {};
    for (const d of dias.slice(1)) { const x = parseData(d), seg = new Date(+x - (x.getUTCDay() + 6) % 7 * DIA); if (seg > c.u.x) (semanas[seg.toISOString().slice(0, 10)] ||= []).push(partida * nivel[d]); }
    for (const [semana, v] of Object.entries(semanas).sort()) c.pontos.push({x: parseData(semana), semana, media: v.reduce((a, b) => a + b, 0) / v.length, minimo: null, maximo: null, dias: v.length, emenda: suficiente ? 'categoria' : 'tipo'});
    if (Object.keys(semanas).length) resumirCategoria(c, fimGeral);
  }
  return cats;
}
// Histórico de um tipo de peça, já emendado: {cats, idx, existe, ate}. `ate` é o último dia do arquivo do Pangoly.
const _historicos = {};
function lerHistorico(tipo) {
  return _historicos[tipo] ||= (async () => {
    const info = await pegar('dados/fontes/pangoly/categorias.json', 'json');
    if (!info) return null;
    const [cats, diario] = await Promise.all([pangolyTipo(PECAS.find(p => p.id === tipo).pg, info.ate), lerDiario(tipo)]);
    emendar(cats, tipo, diario);
    return {cats, idx: indiceTipo(cats), existe: new Set(cats.map(c => c.id)), ate: info.ate, desde: info.desde};
  })();
}
/* A base do conselho para um produto: a categoria dele, a vizinha ou, sem nenhuma, o tipo inteiro (só em %).
   {origem: 'exata' | 'perto' | 'geral', nome, v3, ano, pontos, campo} ou null. Histórico parado há mais de 75 dias não serve de base. */
const VALIDADE = 75;
function baseDe(tipo, p, h, hoje = new Date()) {
  if (!h) return null;
  const serve = pontos => pontos?.length && hoje - pontos.at(-1).x < VALIDADE * DIA;
  const ultimo = c => new Date(+c.u.x + (c.u.dias - 1) * DIA);   // último dia dentro da última semana
  const c = p && categoriaDe(tipo, p, h.existe), cat = c && h.cats.find(x => x.id === c.cat);
  if (cat && serve(cat.pontos) && !cat.paradoDesde) { const ano = posicaoNoAno(cat.pontos); if (ano.nivel !== 'pouco') return {origem: c.exata ? 'exata' : 'perto', nome: cat.nome, v3: cat.v3, v12: cat.v12, ano, pontos: cat.pontos, campo: 'media', ate: ultimo(cat)}; }
  if (h.idx && serve(h.idx.pontos)) return {origem: 'geral', nome: null, v3: h.idx.v3, v12: h.idx.v12, ano: posicaoNoAno(h.idx.pontos, 'y'), pontos: h.idx.pontos, campo: 'y', ate: new Date(Math.max(...h.cats.map(x => +ultimo(x))))};
  return null;
}
/* Compro agora ou espero? `a` é a análise do produto (seguir.js); `base`, o histórico do tipo dele (baseDe).
   Devolve {nivel, selo, frase}. nivel: queda (bom), alta (ruim), meio. */
function conselho(a, base, peca) {
  const d = s => dataBR(parseData(s)).slice(0, 5), plural = peca.plural.charAt(0).toUpperCase() + peca.plural.slice(1);
  if (!a || !a.hojeVisto || a.v == null) return {nivel: 'meio', selo: 'Sem estoque', frase: 'Não estava à venda na última leitura.'};
  const tri = base?.v3 ?? 0, ano = base?.ano?.nivel, quem = base?.origem === 'geral' || !base?.nome ? plural : `Produtos do tipo ${base.nome}`;
  const onda = tri >= 5 ? ` ${quem} subiram ${Math.round(tri)}% em 3 meses.` : tri <= -5 ? ` ${quem} caíram ${Math.round(-tri)}% em 3 meses.` : '';
  const media = frasePosicao(base?.ano), posicao = media ? ` Na média do tipo, ${media.charAt(0).toLowerCase() + media.slice(1)}` : '', fim = (onda + posicao).trimEnd();
  if (a.dp <= -QUEDA_MIN || (a.dp <= -3 && a.noMinimo)) {
    const frase = `Está ${BRL0(-a.dr)} abaixo do preço normal deste modelo${a.noMinimo ? `, o menor desde ${d(a.desde)}` : ''}.${fim}`;
    // Oferta num tipo que ainda está caro e vem caindo: quem compra sem pressa pode ganhar mais esperando.
    return ano === 'alto' && tri <= -3 ? {nivel: 'queda', selo: 'Em oferta', frase: `${frase} O tipo todo vem baixando: sem pressa, pode compensar esperar.`} : {nivel: 'queda', selo: 'Compre agora', frase};
  }
  if (a.dp >= 3) return {nivel: 'alta', selo: 'Espere um pouco', frase: `Está ${BRL0(a.dr)} acima do preço normal: nos últimos dias saía por ${BRL0(a.med)}.${fim}`};
  const normal = a.dp == null ? 'Começamos a acompanhar este modelo agora.' : 'Este modelo está no preço de sempre.';
  if (!base || !ano || ano === 'pouco') return {nivel: 'meio', selo: 'Pouco histórico', frase: `${normal} Ainda não há meses suficientes para dizer se está caro ou barato.`};
  if (ano === 'baixo') return {nivel: 'queda', selo: 'Bom mês', frase: `${normal}${fim}${tri <= -5 ? ' Continua caindo, mas depois de meses assim subir foi tão comum quanto descer.' : ''}`};
  const mem = SOBE_JUNTO.includes(peca.id);
  if (tri >= 5 && mem) return {nivel: 'meio', selo: 'Não demore', frase: `${normal}${fim} Desde a alta de 2025, esperar tem saído mais caro.`};
  if (tri <= -5 && !mem) return {nivel: 'meio', selo: 'Sem pressa', frase: `${normal}${fim} Dá para esperar baixar mais.`};
  if (ano === 'alto') return {nivel: 'alta', selo: 'Mês caro', frase: `${normal}${fim} ${mem ? 'Procure uma oferta: nesta peça, esperar nem sempre ajudou.' : 'Nesta peça, preço alto costuma voltar: se puder, espere.'}`};
  return {nivel: 'meio', selo: 'Preço normal', frase: `${normal}${fim} Compre quando precisar.`};
}
// ------------------------------------------------------------------ o que falta combina com o que já foi comprado?
// Confere encaixe, tipo de memória e tamanho pelos anúncios. itens: saída de lerMeuPC. Devolve {erros: [texto], conferidos}. Fonte e cooler ficam com o montador.
function combina(itens) {
  const de = s => itens.find(i => i.slot === s && i.p), cpu = de('cpu'), mb = de('mb'), ram = de('ram'), cs = de('case'), erros = [];
  let conferidos = 0;
  const par = (a, b, x, y, ok, texto) => { if (!a || !b || !x || !y) return; conferidos++; if (!ok) erros.push(texto); };
  const soq = cpu && soqueteCPU(cpu.p), ddrDaPlaca = mb && (mb.p.ddr || {AM4: 'DDR4', AM5: 'DDR5', LGA1851: 'DDR5'}[mb.p.soquete]), ddr = ram && ram.p.sub;
  par(cpu, mb, soq, mb?.p.soquete, soq === mb?.p.soquete, `O processador usa o encaixe ${soq} e a placa-mãe, ${mb?.p.soquete}.`);
  par(ram, mb, ddr, ddrDaPlaca, ddr === ddrDaPlaca, `A memória é ${ddr} e a placa-mãe aceita ${ddrDaPlaca}.`);
  par(cs, mb, cs?.p.forma, mb?.p.forma, ORDEM_FORMA[mb?.p.forma] <= ORDEM_FORMA[cs?.p.forma], `A placa-mãe é ${mb?.p.forma} e não cabe num gabinete ${cs?.p.forma}.`);
  return {erros, conferidos};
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
// Peça comprada vale o que foi pago em todos os dias: a linha mostra só o que ainda pode mudar e termina no total da página.
function totalPorDia(itens) {
  const abertos = itens.filter(i => !i.comprado && i.p?.pontos?.length);
  const dias = [...new Set(abertos.flatMap(i => i.p.pontos.map(q => +q.x)))].sort((a, b) => a - b);
  const fixo = itens.filter(i => !abertos.includes(i)).reduce((t, i) => t + (i.comprado?.preco ?? i.preco ?? 0), 0);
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
   pecas: [{usd (com sales tax), economia (R$)}]. No máximo 12 peças; um PC tem 10. `ja`: valores que já vão na mala de qualquer jeito. */
function melhorMala(pecas, {cota, viajantes = 1, ptax, ja = []}) {
  const base = excessoDaCota(ja, cota, viajantes);
  const c = pecas.map((p, i) => ({...p, i})).filter(p => p.economia > 0).sort((a, b) => b.economia - a.economia).slice(0, 12);
  let melhor = {ids: [], usd: 0, excesso: 0, imposto: 0, economia: 0};
  for (let m = 1; m < 1 << c.length; m++) {
    const s = c.filter((_, k) => m >> k & 1), excesso = excessoDaCota([...ja, ...s.map(p => p.usd)], cota, viajantes) - base, imposto = excesso * 0.5 * ptax;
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
