/* Monitor de preços de peças (REP-0026): produtos seguidos e preço dia a dia de cada produto.
   Depende de painel.js (pegar, csv, esc, BRL, parseData, dataBR, spark, grafico, cor, icone, $).
   O site é estático: o alvo de preço é conferido quando a página abre, não em segundo plano. */
'use strict';

// Tipos com leitura diária da KaBuM, produto por produto.
const DIARIO = {
  ram: {nome: 'Memória', pasta: 'dados/', pagina: id => `ram.html?p=${encodeURIComponent(id)}#produtos`},
  ...Object.fromEntries([['gpu', 'Placa de vídeo'], ['cpu', 'Processador'], ['ssd', 'SSD'], ['placa-mae', 'Placa-mãe'], ['fonte', 'Fonte'],
    ['gabinete', 'Gabinete'], ['cooler', 'Cooler'], ['monitor', 'Monitor'], ['hd', 'HD']].map(([t, nome]) =>
    [t, {nome, pasta: `dados/componentes/${t}/`, pagina: id => `peca.html?c=${t}&p=${encodeURIComponent(id)}#hoje`}])),
};
const QUEDA_MIN = 5;      // % abaixo da mediana das leituras anteriores para contar como queda
const JANELA = 7;         // quantas leituras anteriores entram na mediana
const precoEfetivo = l => { const v = [l.pix, l.oferta].map(x => x === '' || x == null ? NaN : +x).filter(x => x > 0); return v.length ? Math.min(...v) : null; };
const nomeProduto = t => { const s = String(t || '').replace(/^(Placa de V[ií]deo|Placa[ -]M[aã]e|Processador|Mem[oó]ria( RAM)?|Fonte|Gabinete)\s+(Gamer\s+)?/i, '').split(',')[0].trim(); return s.length > 58 ? s.slice(0, 56).trim() + '…' : s; };
const isoHoje = () => new Date().toLocaleDateString('sv-SE');   // aaaa-mm-dd no fuso de quem abre o site

/* Reconstrói o preço de cada dia de leitura. O coletor só grava uma linha quando o preço ou o estoque muda,
   então, entre uma linha e outra, vale o último preço, até o último dia em que o produto apareceu (visto_ultimo).
   Devolve {tipo, dias, hoje, inicio, produtos: {id: {...p, id, tipo, serie:[{d, x, v}], ...analise}}}; v = null sem estoque. */
function montarDiario(tipo, produtos, linhas) {
  produtos ||= {}; linhas ||= [];
  const porId = {}, contagem = {};
  for (const l of [...linhas].sort((a, b) => a.data.localeCompare(b.data))) { (porId[l.id] ||= []).push(l); contagem[l.data] = (contagem[l.data] || 0) + 1; }
  const dias = [...new Set([...linhas.map(l => l.data), ...Object.values(produtos).map(p => p.visto_ultimo).filter(Boolean)])].sort();
  const hoje = dias.at(-1) || null;
  // Começo da leitura diária de verdade: o primeiro dia com muitas linhas (antes houve leituras à mão de poucos produtos).
  const inicio = Object.keys(contagem).sort().find(d => contagem[d] >= 20) || dias[0] || null;
  const out = {};
  for (const [id, ls] of Object.entries(porId)) {
    const p = produtos[id];
    if (!p) continue;
    const fim = p.visto_ultimo || ls.at(-1).data, serie = [];
    let k = 0, atual = null;
    for (const d of dias) {
      if (d < ls[0].data || d > fim) continue;
      while (k < ls.length && ls[k].data <= d) atual = ls[k++];
      serie.push({d, x: parseData(d), v: atual.disponivel === '0' ? null : precoEfetivo(atual)});
    }
    out[id] = {...p, sub: p.tipo, id, tipo, serie, ...analisar(serie, hoje, ls)};
  }
  return {tipo, dias, hoje, inicio, produtos: out};
}
const medianaS = v => { const s = [...v].sort((a, b) => a - b), k = s.length >> 1; return s.length % 2 ? s[k] : (s[k - 1] + s[k]) / 2; };
// Regra da queda: preço de hoje pelo menos QUEDA_MIN% abaixo da mediana das JANELA leituras anteriores com estoque (mínimo 3).
function analisar(serie, hoje, ls) {
  const com = serie.filter(q => q.v != null), u = serie.at(-1);
  const r = {hojeVisto: !!u && u.d === hoje, v: u?.v ?? null, leituras: com.length};
  if (!com.length) return r;
  r.min = Math.min(...com.map(q => q.v)); r.max = Math.max(...com.map(q => q.v));
  r.dMin = com.find(q => q.v === r.min).d; r.desde = com[0].d;
  r.pontos = com.map(q => ({x: q.x, y: q.v}));
  if (!r.hojeVisto || r.v == null) return r;
  const ant = serie.slice(0, -1).filter(q => q.v != null).slice(-JANELA).map(q => q.v);
  r.anterior = ant.at(-1) ?? null;
  if (ant.length >= 3) {
    r.med = medianaS(ant);
    r.dp = (r.v / r.med - 1) * 100;
    r.dr = r.v - r.med;
  }
  r.noMinimo = r.v <= r.min && r.max > r.min;
  // Último dia em que o preço mudou.
  let i = serie.length - 1;
  while (i > 0 && serie[i - 1].v === serie.at(-1).v) i--;
  r.mudouEm = i > 0 ? serie[i].d : null;
  return r;
}
const _diarios = {};
function lerDiario(tipo) {
  const t = DIARIO[tipo];
  return _diarios[tipo] ||= Promise.all([pegar(t.pasta + 'produtos.json', 'json'), pegar(t.pasta + 'precos.csv')])
    .then(([p, l]) => p && l ? montarDiario(tipo, p, l) : null);
}

// Quedas de hoje entre os produtos vendidos pela própria KaBuM, da maior para a menor.
const quedasDe = diarios => diarios.flatMap(d => Object.values(d.produtos)).filter(p => p.hojeVisto && p.v != null && !p.marketplace && p.dp <= -QUEDA_MIN).sort((a, b) => a.dp - b.dp);

// ------------------------------------------------------------------ lista de seguidos (localStorage)
const CHAVE_SEG = 'monitor.seguindo', CHAVE_AVISOS = 'monitor.seguindo.avisos', CHAVE_NOTIF = 'monitor.seguindo.notificar';
const lerLS = (k, padrao) => { try { const v = JSON.parse(localStorage.getItem(k)); return v && typeof v === 'object' ? v : padrao; } catch { return padrao; } };
const gravarLS = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };
const Seguir = {
  lista: () => lerLS(CHAVE_SEG, {}),
  tem: chave => chave in Seguir.lista(),
  alternar(tipo, id, nome, preco) {
    const s = Seguir.lista(), k = tipo + ':' + id;
    if (k in s) delete s[k]; else s[k] = {desde: isoHoje(), preco: preco == null || isNaN(preco) ? null : +preco, nome: String(nome || '')};
    gravarLS(CHAVE_SEG, s);
    document.dispatchEvent(new CustomEvent('seguindo', {detail: {chave: k, seguindo: k in s}}));
    return k in s;
  },
  definirAlvo(chave, alvo) {
    const s = Seguir.lista();
    if (!s[chave]) return;
    if (alvo > 0) s[chave].alvo = +alvo; else delete s[chave].alvo;
    gravarLS(CHAVE_SEG, s);
    document.dispatchEvent(new CustomEvent('seguindo', {detail: {chave, seguindo: true}}));
  },
};
// Botão ☆/★. O clique é tratado uma vez só, por delegação, em qualquer página que carregue este arquivo.
function botaoSeguir(tipo, id, nome, preco, compacto) {
  const k = tipo + ':' + id, on = Seguir.tem(k);
  return `<button type="button" class="seguir${compacto ? ' so-icone' : ''}" data-seguir="${esc(k)}" data-nome="${esc(nome)}" data-preco="${preco ?? ''}" aria-pressed="${on}" title="${on ? 'Deixar de seguir' : 'Seguir este produto'}"><span aria-hidden="true">${on ? '★' : '☆'}</span><span class="${compacto ? 'sr' : ''}">${on ? 'Seguindo' : 'Seguir'}</span></button>`;
}
function atualizarBotoes() {
  for (const b of document.querySelectorAll('[data-seguir]')) {
    const on = Seguir.tem(b.dataset.seguir);
    b.setAttribute('aria-pressed', String(on));
    b.title = on ? 'Deixar de seguir' : 'Seguir este produto';
    b.children[0].textContent = on ? '★' : '☆';
    b.children[1].textContent = on ? 'Seguindo' : 'Seguir';
  }
}
document.addEventListener('click', ev => {
  const b = ev.target.closest?.('[data-seguir]');
  if (!b) return;
  ev.preventDefault(); ev.stopPropagation();
  const [tipo, ...resto] = b.dataset.seguir.split(':');
  Seguir.alternar(tipo, resto.join(':'), b.dataset.nome, b.dataset.preco === '' ? null : +b.dataset.preco);
}, true);
document.addEventListener('seguindo', atualizarBotoes);
addEventListener('storage', e => { if (e.key === CHAVE_SEG) atualizarBotoes(); });

// ------------------------------------------------------------------ histórico de um produto (detalhe)
// "menor R$ X em dd/mm · maior R$ Y · lido desde dd/mm", com o gráfico do preço à vista de cada dia.
function resumoProduto(a) {
  if (!a?.pontos?.length) return 'Ainda sem preço com estoque na leitura diária.';
  const d = s => dataBR(parseData(s)).slice(0, 5);
  if (a.min === a.max) return `Mesmo preço, ${BRL(a.min)}, em todas as ${a.leituras} leituras desde ${d(a.desde)}.`;
  return `Menor <b>${BRL(a.min)}</b> em ${d(a.dMin)} · maior <b>${BRL(a.max)}</b> · lido desde ${d(a.desde)} (${a.leituras} leituras com estoque)${a.noMinimo ? ' · <span class="selo-min">menor preço desde que o monitor lê</span>' : ''}`;
}
function desenharHistoricoProduto(alvo, a, corLinha) {
  alvo.innerHTML = `<p class="resumo-prod">${resumoProduto(a)}</p><div class="g-prod"></div>`;
  if (a?.pontos?.length) grafico(alvo.querySelector('.g-prod'), [{nome: 'À vista', cor: corLinha || cor('--s1'), degrau: true,
    pontos: a.pontos.map(p => ({...p, html: 'à vista (PIX ou oferta, o menor)'}))}], {fmtY: BRL, fmtEixo: BRL0, altura: 200});
}

// ------------------------------------------------------------------ aviso de alvo atingido
async function conferirAlvos() {
  const s = Seguir.lista(), comAlvo = Object.entries(s).filter(([, o]) => o.alvo > 0);
  if (!comAlvo.length) return [];
  const tipos = [...new Set(comAlvo.map(([k]) => k.split(':')[0]))].filter(t => DIARIO[t]);
  const diarios = Object.fromEntries(await Promise.all(tipos.map(async t => [t, await lerDiario(t)])));
  const batidos = [];
  for (const [k, o] of comAlvo) {
    const [t, ...r] = k.split(':'), p = diarios[t]?.produtos[r.join(':')];
    if (p?.hojeVisto && p.v != null && p.v <= o.alvo) batidos.push({chave: k, tipo: t, id: p.id, nome: o.nome || p.titulo, v: p.v, alvo: o.alvo, dia: diarios[t].hoje, link: p.link});
  }
  return batidos;
}
function mostrarAvisos(batidos) {
  const vistos = lerLS(CHAVE_AVISOS, {});
  const novos = batidos.filter(b => vistos[b.chave] !== b.v);
  document.querySelector('.avisos-alvo')?.remove();
  if (!novos.length) return;
  const caixa = document.createElement('div');
  caixa.className = 'avisos-alvo'; caixa.setAttribute('role', 'status');
  caixa.innerHTML = novos.map(b => `<div class="aviso-alvo" data-chave="${esc(b.chave)}"><span aria-hidden="true">★</span>
    <p><a href="${DIARIO[b.tipo].pagina(b.id)}"><b>${esc(nomeProduto(b.nome))}</b></a> chegou a <b>${BRL(b.v)}</b>, abaixo do seu alvo de ${BRL(b.alvo)} <small>(leitura de ${dataBR(parseData(b.dia))}, conferida agora que você abriu o site)</small></p>
    <button type="button" class="fechar" aria-label="Dispensar este aviso">${icone('fechar')}</button></div>`).join('');
  const main = document.querySelector('main');
  main.insertBefore(caixa, main.firstChild);
  for (const el of caixa.querySelectorAll('.aviso-alvo')) el.querySelector('button').onclick = () => {
    const b = novos.find(x => x.chave === el.dataset.chave), v = lerLS(CHAVE_AVISOS, {});
    v[b.chave] = b.v; gravarLS(CHAVE_AVISOS, v);
    el.remove(); if (!caixa.children.length) caixa.remove();
  };
  // Notificação do navegador, só se a pessoa ligou (em ofertas.html) e deu permissão. Uma vez por preço.
  try {
    if (localStorage.getItem(CHAVE_NOTIF) === '1' && 'Notification' in window && Notification.permission === 'granted') {
      const ja = lerLS(CHAVE_NOTIF + '.ja', {});
      for (const b of novos) if (ja[b.chave] !== b.v) { new Notification('Preço abaixo do alvo', {body: `${nomeProduto(b.nome)}: ${BRL(b.v)} (alvo ${BRL(b.alvo)})`}); ja[b.chave] = b.v; }
      gravarLS(CHAVE_NOTIF + '.ja', ja);
    }
  } catch {}
}
const avisarAlvos = () => conferirAlvos().then(mostrarAvisos).catch(() => {});

// Estilo do botão e do aviso, aqui para não mexer no painel.css comum.
document.head.insertAdjacentHTML('beforeend', `<style>
.seguir{display:inline-flex;align-items:center;gap:5px;font-size:.84rem;font-weight:700;border:1px solid var(--linha);background:var(--sup);color:var(--tinta);border-radius:999px;padding:4px 12px 4px 9px;cursor:pointer;white-space:nowrap;flex:none}
.seguir span:first-child{font-size:1.05em;line-height:1;color:var(--tinta-2)}
.seguir:hover{border-color:var(--tinta)}
.seguir[aria-pressed="true"]{background:var(--aviso-f);border-color:transparent}
.seguir[aria-pressed="true"] span:first-child{color:var(--s5)}
.seguir.so-icone{padding:4px 8px}
.avisos-alvo{display:grid;gap:8px;margin:0 0 18px}
.aviso-alvo{display:flex;align-items:center;gap:12px;padding:10px 12px 10px 16px;border-radius:12px;background:var(--desce-f);color:var(--tinta)}
.aviso-alvo>span{color:var(--desce);font-size:1.2rem}
.aviso-alvo p{margin:0;flex:1;font-size:.93rem;min-width:0}
.aviso-alvo small{color:var(--tinta-2)}
.selo-min{display:inline-block;font-size:.72rem;font-weight:700;border-radius:999px;padding:1px 8px;background:var(--desce-f);color:var(--desce);white-space:nowrap}
#detalhe,#det-prod,#p-detalhe{scroll-margin-top:72px}
.resumo-prod{margin:0 0 8px;font-size:.86rem;color:var(--tinta-2)}
.resumo-prod b{color:var(--tinta);font-variant-numeric:tabular-nums}
</style>`);
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', avisarAlvos); else avisarAlvos();
