/* Monitor de preços de peças (REP-0026): código comum às páginas do painel.
   Barra de componentes, formatação, leitor de CSV e gráficos em SVG. Sem dependências. */
'use strict';

// Componentes do painel. Para acrescentar um: uma linha aqui, com a página (`href`) e a pasta de dados
// (`dados`). A aba só vira link quando a pasta tem um indice.csv ou indice_arquivo.csv com linhas;
// até lá aparece como "em breve". Sem `dados`, a aba está sempre ligada.
const COMPONENTES = [
  {id: 'ram', nome: 'Memória RAM', href: './'},
  {id: 'gpu', nome: 'Placa de vídeo', href: 'componente.html?c=gpu', dados: 'dados/componentes/gpu/'},
  {id: 'cpu', nome: 'Processador', href: 'componente.html?c=cpu', dados: 'dados/componentes/cpu/'},
  {id: 'ssd', nome: 'SSD', href: 'componente.html?c=ssd', dados: 'dados/componentes/ssd/'},
  {id: 'historico', nome: 'Todas desde 2022', href: 'historico.html'},
];
const ICONES = {
  ram: '<rect x="2" y="7" width="20" height="9" rx="1.5"/><path d="M6 10.5v2M10 10.5v2M14 10.5v2M18 10.5v2M5 16v2.5M9 16v2.5M15 16v2.5M19 16v2.5"/>',
  gpu: '<path d="M2 4v16M2 7h18a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H2"/><circle cx="9" cy="12" r="2.6"/><circle cx="16.5" cy="12" r="2.6"/>',
  cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5" rx=".5"/><path d="M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3"/>',
  ssd: '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 7h8M8 17h2"/><circle cx="12" cy="12.5" r="2.4"/>',
  marca: '<path d="M3 17l5-6 4 3 4-8 5 5"/><path d="M3 21h18"/>',
  historico: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  sol: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/>',
  lua: '<path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/>',
  fechar: '<path d="M5 5l14 14M19 5L5 19"/>',
};
const icone = n => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONES[n]}</svg>`;

const $ = s => document.querySelector(s);
const BRL = v => v == null ? '—' : v.toLocaleString('pt-BR', {style: 'currency', currency: 'BRL'});
const BRL0 = v => 'R$ ' + v.toLocaleString('pt-BR', {maximumFractionDigits: 0});
const USD = (v, casas = 3) => v == null ? '—' : 'US$ ' + v.toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: casas});
const PCT = v => v == null || isNaN(v) ? '—' : (v > 0 ? '+' : '') + v.toLocaleString('pt-BR', {maximumFractionDigits: Math.abs(v) >= 100 ? 0 : 1}) + '%';
const VEZES = v => v.toLocaleString('pt-BR', {maximumFractionDigits: 1}) + '×';
const dataBR = d => d.toLocaleDateString('pt-BR', {timeZone: 'UTC'});
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const num = v => v === '' || v == null ? null : +v;
const parseData = s => {
  const m = /^(\d{4})-(\d{2})(?:-(\d{2}))?/.exec(s);
  return m ? new Date(Date.UTC(+m[1], +m[2] - 1, m[3] ? +m[3] : 15)) : null;
};
const nomeMes = m => parseData(m.slice(0, 7) + '-15').toLocaleDateString('pt-BR', {month: 'short', year: 'numeric', timeZone: 'UTC'}).replace('.', '').replace(' de ', '/');
const mesExtenso = m => parseData(m.slice(0, 7) + '-15').toLocaleDateString('pt-BR', {month: 'long', year: 'numeric', timeZone: 'UTC'});
const tagFonte = f => !f ? '' : /pangoly/i.test(f) ? '<span class="tag coletor">Pangoly</span>' : /Arquivo/i.test(f) ? '<span class="tag arquivo">arquivo</span>' : /coletor|busca/.test(f) ? '<span class="tag coletor">coletor</span>' : /manual/.test(f) ? '<span class="tag manual">lido à mão</span>' : '<span class="tag noticia">notícia</span>';
const cor = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const TRI = {sobe: '<svg viewBox="0 0 10 10" aria-hidden="true"><path d="M5 1l4.5 8h-9z" fill="currentColor"/></svg>', desce: '<svg viewBox="0 0 10 10" aria-hidden="true"><path d="M5 9L.5 1h9z" fill="currentColor"/></svg>', neutro: '<svg viewBox="0 0 10 10" aria-hidden="true"><rect x="1" y="4" width="8" height="2" fill="currentColor"/></svg>'};
const sentido = v => v == null || isNaN(v) ? 'neutro' : v < -0.05 ? 'desce' : v > 0.05 ? 'sobe' : 'neutro';
// Variação com triângulo. Preço subir é ruim para quem compra: vermelho.
function seta(v) {
  if (v == null || isNaN(v)) return '<span class="neutro">—</span>';
  const c = sentido(v);
  return `<span class="seta ${c}">${TRI[c]}${PCT(v)}</span>`;
}
const ficha = (v, texto) => { const c = sentido(v); return `<span class="ficha ${c}">${TRI[c].replace('<svg', '<svg width="9" height="9"')}<b>${PCT(v)}</b> ${texto}</span>`; };

function csv(texto) {
  const linhas = []; let campo = '', linha = [], aspas = false;
  for (let i = 0; i < texto.length; i++) {
    const c = texto[i];
    if (aspas) { if (c === '"' && texto[i + 1] === '"') { campo += '"'; i++; } else if (c === '"') aspas = false; else campo += c; }
    else if (c === '"') aspas = true;
    else if (c === ',') { linha.push(campo); campo = ''; }
    else if (c === '\n' || c === '\r') { if (c === '\r' && texto[i + 1] === '\n') i++; linha.push(campo); campo = ''; if (linha.length > 1 || linha[0]) linhas.push(linha); linha = []; }
    else campo += c;
  }
  if (campo || linha.length) { linha.push(campo); linhas.push(linha); }
  const [cab, ...resto] = linhas;
  return cab ? resto.map(l => Object.fromEntries(cab.map((k, i) => [k, l[i] ?? '']))) : [];
}
async function pegar(caminho, tipo) {
  try { const r = await fetch(caminho, {cache: 'no-cache'}); if (!r.ok) throw 0; return tipo === 'json' ? await r.json() : csv(await r.text()); }
  catch { return null; }
}

// ------------------------------------------------------------------ barra e tema
let aoTrocarTema = () => {};
function temaAtual() { return document.documentElement.dataset.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'); }
try { const t = localStorage.getItem('monitor-tema'); if (t) document.documentElement.dataset.theme = t; } catch {}
const sessao = (k, v) => { try { return v === undefined ? sessionStorage.getItem(k) : sessionStorage.setItem(k, v); } catch { return null; } };
const temDados = c => sessao('monitor-tem-' + c.id) === '1';
function barra(ativo) {
  const peca = c => !c.dados || c.id === ativo || temDados(c)
    ? `<a class="peca" data-c="${c.id}" href="${c.href}" ${c.id === ativo ? 'aria-current="page"' : ''}>${icone(c.id)}${esc(c.nome)}</a>`
    : `<span class="peca breve" data-c="${c.id}" title="Ainda sem coleta de preços">${icone(c.id)}${esc(c.nome)} <small>em breve</small></span>`;
  $('#barra').innerHTML = `<div class="barra-in"><a class="marca" href="./" aria-label="Monitor de preços de peças">${icone('marca')}<span>Monitor de preços</span></a>
    <nav class="pecas" aria-label="Componentes">${COMPONENTES.map(peca).join('')}</nav>
    <button class="tema" type="button" id="tema" aria-label="Alternar tema claro e escuro">${icone(temaAtual() === 'dark' ? 'sol' : 'lua')}</button></div>`;
  $('#tema').onclick = () => {
    const novo = temaAtual() === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = novo;
    try { localStorage.setItem('monitor-tema', novo); } catch {}
    $('#tema').innerHTML = icone(novo === 'dark' ? 'sol' : 'lua');
    aoTrocarTema();
  };
  // Liga a aba de cada componente que já tem preço coletado. A resposta vale para a visita toda.
  for (const c of COMPONENTES) if (c.dados && c.id !== ativo && sessao('monitor-tem-' + c.id) == null) {
    pegar(c.dados + 'indice.csv').then(a => a?.length ? a : pegar(c.dados + 'indice_arquivo.csv')).then(a => {
      sessao('monitor-tem-' + c.id, a?.length ? '1' : '0');
      const el = document.querySelector(`.peca[data-c="${c.id}"]`);
      if (a?.length && el) el.outerHTML = peca(c);
    });
  }
  $('.peca[aria-current]')?.scrollIntoView({block: 'nearest', inline: 'center'});
}

// ------------------------------------------------------------------ gráfico de linha
let dica;
function mostrarDica(html, ev) {
  if (!dica) { dica = document.createElement('div'); dica.className = 'dica'; dica.setAttribute('role', 'status'); document.body.append(dica); }
  dica.innerHTML = html; dica.style.opacity = 1;
  const w = dica.offsetWidth, h = dica.offsetHeight;
  let x = ev.clientX + 14, y = ev.clientY + 14;
  if (x + w > innerWidth - 8) x = Math.max(8, ev.clientX - w - 14);
  if (y + h > innerHeight - 8) y = ev.clientY - h - 14;
  dica.style.left = (x + scrollX) + 'px'; dica.style.top = (y + scrollY) + 'px';
}
const esconderDica = () => { if (dica) dica.style.opacity = 0; };

function escala(a, b, n) {
  const passo0 = (b - a) / n, mag = 10 ** Math.floor(Math.log10(passo0)), r = passo0 / mag;
  const passo = (r < 1.5 ? 1 : r < 3 ? 2 : r < 7 ? 5 : 10) * mag, out = [];
  for (let v = Math.ceil(a / passo) * passo; v <= b + 1e-9; v += passo) out.push(+v.toFixed(10));
  return out;
}

/* series: [{nome, cor, pontos:[{x:Date, y, html, aprox, fraco, rotuloX}], degrau, tracejado, lacuna}]. Um eixo só.
   opções: fmtY (dica), fmtEixo (eixo), altura, vazio, marcos:[{x, rotulo}], eventos:[{x, html}],
   rotulosFim (nome e valor no fim de cada linha, em telas largas), doZero (eixo começa em zero). */
function grafico(alvo, series, {fmtY, fmtEixo, altura = 280, vazio, marcos, eventos, rotulosFim, doZero} = {}) {
  const todos = series.flatMap(s => s.pontos);
  if (!todos.length) { alvo.innerHTML = `<div class="vazio">${vazio || 'Sem dados ainda.'}</div>`; return; }
  fmtEixo ||= fmtY;
  const W = Math.max(alvo.clientWidth || 600, 280), H = W < 480 ? Math.min(altura, 250) : altura;
  const noFim = rotulosFim && W >= 620;
  let x0 = Math.min(...todos.map(p => +p.x)), x1 = Math.max(...todos.map(p => +p.x));
  if (x0 === x1) { x0 -= 864e5 * 3; x1 += 864e5 * 3; }
  let y0 = Math.min(...todos.map(p => p.y)), y1 = Math.max(...todos.map(p => p.y));
  const folga = (y1 - y0) * .12 || Math.abs(y1) * .1 || 1; y0 = doZero ? 0 : Math.max(0, y0 - folga); y1 += folga;
  const ticksY = escala(y0, y1, H < 240 ? 3 : 5);
  const m = {t: 16, r: noFim ? 118 : 14, b: 30, l: Math.max(...ticksY.map(t => fmtEixo(t).length)) * 6.6 + 14};
  const X = v => m.l + (v - x0) / (x1 - x0) * (W - m.l - m.r), Y = v => H - m.b - (v - y0) / (y1 - y0) * (H - m.t - m.b);
  const dias = (x1 - x0) / 864e5;
  const ticksX = []; const nx = Math.min(7, Math.max(2, Math.floor((W - m.l - m.r) / 100)));
  for (let i = 0; i <= nx; i++) ticksX.push(x0 + (x1 - x0) * i / nx);
  const fmtX = t => { const d = new Date(t); return dias > 400 ? d.toLocaleDateString('pt-BR', {month: 'short', year: '2-digit', timeZone: 'UTC'}).replace('. de ', '/').replace(' de ', '/') : d.toLocaleDateString('pt-BR', {day: '2-digit', month: 'short', timeZone: 'UTC'}).replace('.', ''); };
  let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc('Gráfico: ' + series.map(s => s.nome).join(', '))}">`;
  svg += ticksY.map(t => `<line class="grade-l" x1="${m.l}" x2="${W - m.r}" y1="${Y(t)}" y2="${Y(t)}"/><g class="eixo"><text x="${m.l - 8}" y="${Y(t) + 4}" text-anchor="end">${esc(fmtEixo(t))}</text></g>`).join('');
  svg += `<line class="base" x1="${m.l}" x2="${W - m.r}" y1="${H - m.b}" y2="${H - m.b}"/>`;
  svg += ticksX.filter((t, i) => !i || fmtX(t) !== fmtX(ticksX[i - 1])).map((t, i) => `<g class="eixo"><text x="${X(t)}" y="${H - 8}" text-anchor="${i === 0 ? 'start' : i === nx && !noFim ? 'end' : 'middle'}">${esc(fmtX(t))}</text></g>`).join('');
  for (const mk of (marcos || [])) if (+mk.x >= x0 && +mk.x <= x1) svg += `<line x1="${X(+mk.x)}" x2="${X(+mk.x)}" y1="${m.t}" y2="${H - m.b}" stroke="var(--tinta-2)" stroke-width="1" stroke-dasharray="2 3"/><text x="${X(+mk.x) + (mk.lado === 'dir' ? 5 : -5)}" y="${m.t + 9}" text-anchor="${mk.lado === 'dir' ? 'start' : 'end'}" font-size="11" font-weight="600" fill="var(--tinta-2)">${esc(mk.rotulo)}</text>`;
  const fins = [];
  for (const s of series) {
    const p = [...s.pontos].sort((a, b) => a.x - b.x);
    if (p.length > 1) {
      let d = '', buracos = '';
      // Trecho com buraco (mais dias sem ponto que `lacuna`) sai tracejado, para não fingir continuidade.
      p.forEach((q, i) => {
        if (!i) { d += `M${X(+q.x)},${Y(q.y)}`; return; }
        const ant = p[i - 1];
        if (s.lacuna && q.x - ant.x > s.lacuna * 864e5) { buracos += `M${X(+ant.x)},${Y(ant.y)}L${X(+q.x)},${Y(q.y)}`; d += `M${X(+q.x)},${Y(q.y)}`; }
        else if (s.degrau) d += `H${X(+q.x)}V${Y(q.y)}`;
        else d += `L${X(+q.x)},${Y(q.y)}`;
      });
      svg += `<path d="${d}" fill="none" stroke="${s.cor}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" ${s.tracejado ? 'stroke-dasharray="6 5"' : ''}/>`;
      if (buracos) svg += `<path d="${buracos}" fill="none" stroke="${s.cor}" stroke-width="1.5" stroke-dasharray="2 5" stroke-linecap="round" opacity=".75"/>`;
    }
    if (!s.semPontos) svg += p.map((q, i) => { const oco = q.aprox || q.fraco, ult = i === p.length - 1; return `<circle cx="${X(+q.x)}" cy="${Y(q.y)}" r="${(ult ? 5 : oco ? 4 : 3.5) * (W < 480 ? .7 : 1)}" fill="${oco ? 'var(--sup)' : s.cor}" stroke="${oco ? s.cor : 'var(--sup)'}" stroke-width="2"/>`; }).join('');
    if (noFim && p.length) fins.push({s, q: p.at(-1), y: Y(p.at(-1).y)});
  }
  // Rótulos no fim das linhas, afastados quando duas terminam perto.
  fins.sort((a, b) => a.y - b.y);
  for (let i = 1; i < fins.length; i++) if (fins[i].y - fins[i - 1].y < 32) fins[i].y = fins[i - 1].y + 32;
  for (const f of fins) svg += `<text class="fim" x="${W - m.r + 12}" y="${f.y - 1}" fill="${f.s.cor}">${esc(f.s.nome)}</text><text class="fim-n" x="${W - m.r + 12}" y="${f.y + 13}">${esc(fmtY(f.q.y))}</text>`;
  svg += `<line class="cruz" x1="0" x2="0" y1="${m.t}" y2="${H - m.b}" stroke="var(--tinta-2)" stroke-width="1" stroke-dasharray="3 3" opacity="0"/>`;
  svg += `<rect x="${m.l}" y="0" width="${W - m.l - m.r}" height="${H}" fill="transparent"/>`;
  // Notícias de datas próximas viram um marcador só, para não ficarem uma em cima da outra.
  const evs = [];
  for (const e of (eventos || []).filter(e => +e.x >= x0 && +e.x <= x1).sort((a, b) => a.x - b.x)) {
    const ant = evs.at(-1);
    if (ant && X(+e.x) - X(+ant.x) < 15) { ant.html += '<hr style="border:0;border-top:1px solid rgb(128 128 128/.5);margin:6px 0">' + e.html; ant.texto += ' ' + e.texto; }
    else evs.push({...e});
  }
  svg += evs.map((e, i) => { const cx = X(+e.x), by = H - m.b; return `<path class="evento" data-ev="${i}" tabindex="0" role="img" aria-label="${esc(e.texto || 'Notícia')}" d="M${cx},${by - 9}l6,10h-12z"/>`; }).join('');
  svg += '</svg>';
  const leg = series.length > 1 && !noFim ? `<div class="legenda">${series.map(s => `<span><i style="background:${s.tracejado ? `repeating-linear-gradient(90deg,${s.cor} 0 5px,transparent 5px 8px)` : s.cor}"></i>${esc(s.nome)}</span>`).join('')}</div>` : '';
  alvo.innerHTML = `<div class="grafico">${svg}</div>${leg}`;
  const el = alvo.querySelector('svg'), cruz = el.querySelector('.cruz');
  const mover = ev => {
    if (ev.target.classList?.contains('evento')) return;
    const r = el.getBoundingClientRect(), px = (ev.clientX - r.left) * W / r.width;
    let melhor = null, dist = Infinity;
    for (const q of todos) { const dd = Math.abs(X(+q.x) - px); if (dd < dist) { dist = dd; melhor = q; } }
    if (!melhor || dist > 60) { esconderDica(); cruz.setAttribute('opacity', 0); return; }
    const mesmos = series.map(s => [s, s.pontos.find(q => +q.x === +melhor.x)]).filter(([, q]) => q);
    cruz.setAttribute('x1', X(+melhor.x)); cruz.setAttribute('x2', X(+melhor.x)); cruz.setAttribute('opacity', 1);
    mostrarDica(`<div>${melhor.rotuloX || (melhor.aprox ? '≈ ' : '') + dataBR(melhor.x)}</div>` + mesmos.map(([s, q]) => `<div>${series.length > 1 ? `<span style="color:${s.cor}">●</span> ${esc(s.nome)}: ` : ''}<b>${esc(fmtY(q.y))}</b>${q.html ? '<br>' + q.html : ''}</div>`).join(''), ev);
  };
  el.addEventListener('pointermove', mover);
  el.addEventListener('pointerdown', mover);
  el.addEventListener('pointerleave', () => { esconderDica(); cruz.setAttribute('opacity', 0); });
  for (const n of el.querySelectorAll('.evento')) {
    const e = evs[+n.dataset.ev];
    const abrir = ev => { cruz.setAttribute('opacity', 0); const r = n.getBoundingClientRect(); mostrarDica(e.html, ev.clientX ? ev : {clientX: r.left, clientY: r.top - 70}); };
    n.addEventListener('pointerenter', abrir); n.addEventListener('pointerdown', abrir); n.addEventListener('focus', abrir); n.addEventListener('blur', esconderDica);
  }
}

// Minigráfico sem eixos: a forma da série, com uma área leve por baixo.
function spark(valores, corLinha, w = 96, h = 26, area) {
  if (valores.length < 2) return '';
  const xs = valores.map(v => +v.x), ys = valores.map(v => v.y);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const X = x => 3 + (x - x0) / ((x1 - x0) || 1) * (w - 6), Y = y => h - 4 - (y - y0) / ((y1 - y0) || 1) * (h - 8);
  const d = valores.map((v, i) => `${i ? 'L' : 'M'}${X(+v.x).toFixed(1)},${Y(v.y).toFixed(1)}`).join('');
  const u = valores.at(-1);
  return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true">${area ? `<path d="${d}L${X(x1).toFixed(1)},${h}L${X(x0).toFixed(1)},${h}Z" fill="${area}"/>` : ''}<path d="${d}" fill="none" stroke="${corLinha}" stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/><circle cx="${X(+u.x).toFixed(1)}" cy="${Y(u.y).toFixed(1)}" r="1.6" fill="${corLinha}" stroke="${corLinha}" stroke-width="3" vector-effect="non-scaling-stroke"/></svg>`;
}
