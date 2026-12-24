/* Monitor de preços de peças (REP-0026): código comum às páginas do painel.
   Barra de componentes, formatação, leitor de CSV e gráficos em SVG. Sem dependências. */
'use strict';

// Peças do painel, na ordem da barra. `pg` é o tipo no Pangoly (dados/fontes/pangoly/<pg>.csv, histórico
// desde 2022); `dados` é a pasta da leitura diária da KaBuM, quando existe. A memória tem página própria.
const PECAS = [
  {id: 'ram', nome: 'Memória RAM', curto: 'Memória', pg: 'ram', href: 'ram.html', plural: 'as memórias', fem: true},
  {id: 'gpu', nome: 'Placa de vídeo', curto: 'Placa de vídeo', pg: 'vga', dados: 'dados/componentes/gpu/', plural: 'as placas de vídeo', fem: true},
  {id: 'cpu', nome: 'Processador', curto: 'Processador', pg: 'cpu', dados: 'dados/componentes/cpu/', plural: 'os processadores'},
  {id: 'ssd', nome: 'SSD', curto: 'SSD', pg: 'ssd', dados: 'dados/componentes/ssd/', plural: 'os SSDs'},
  {id: 'hd', nome: 'HD', curto: 'HD', pg: 'hdd', plural: 'os HDs'},
  {id: 'placa-mae', nome: 'Placa-mãe', curto: 'Placa-mãe', pg: 'motherboard', plural: 'as placas-mãe', fem: true},
  {id: 'fonte', nome: 'Fonte', curto: 'Fonte', pg: 'psu', plural: 'as fontes', fem: true},
  {id: 'monitor', nome: 'Monitor', curto: 'Monitor', pg: 'monitor', plural: 'os monitores'},
  {id: 'gabinete', nome: 'Gabinete', curto: 'Gabinete', pg: 'case', plural: 'os gabinetes'},
  {id: 'cooler', nome: 'Cooler', curto: 'Cooler', pg: 'cpu-cooler', plural: 'os coolers'},
];
// Para onde vai a viagem de compras (comprar-eua, meu-pc e montar). O imposto é a alíquota total da cidade ou do estado, lida em
// dezembro de 2026 nas páginas oficiais listadas em INTERNACIONAL.md. `lojas` diz, para as redes que mais aparecem com preço
// de balcão nos dados, onde fica a loja mais próxima; rede ausente = não há loja por perto.
const DESTINOS = [
  {id: 'nj', nome: 'New Jersey', em: 'em New Jersey', tax: 6.625, lojas: {'Micro Center': 'Paterson, 263 McLean Blvd'}},
  {id: 'nyc', nome: 'Cidade de Nova York', em: 'em Nova York', tax: 8.875, lojas: {'Micro Center': 'Brooklyn e Flushing'}},
  {id: 'filadelfia', nome: 'Filadélfia', em: 'na Filadélfia', tax: 8, lojas: {'Micro Center': 'St. Davids, cidade vizinha'}},
  {id: 'boston', nome: 'Boston', em: 'em Boston', tax: 6.25, lojas: {'Micro Center': 'Cambridge, cidade vizinha'}},
  {id: 'orlando', nome: 'Orlando', em: 'em Orlando', tax: 6.5, lojas: {}},
  {id: 'miami', nome: 'Miami', em: 'em Miami', tax: 7, lojas: {'Micro Center': 'Miami'}},
  {id: 'houston', nome: 'Houston', em: 'em Houston', tax: 8.25, lojas: {'Micro Center': 'Houston'}},
  {id: 'la', nome: 'Los Angeles', em: 'em Los Angeles', tax: 10.25, lojas: {'Micro Center': 'Tustin, ao sul de Los Angeles'}},
  {id: 'sf', nome: 'São Francisco', em: 'em São Francisco', tax: 8.625, lojas: {'Micro Center': 'Santa Clara, ao sul da baía', 'Central Computers': 'região da baía'}},
  {id: 'zero', nome: 'Delaware, Oregon, New Hampshire ou Montana', em: 'nesses estados', tax: 0, lojas: {}},
];
// O que está guardado em `monitor-eua` (lista de compras, viajantes e destino), ou um objeto vazio se não houver nada legível.
const lerEUA = () => { try { const v = JSON.parse(localStorage.getItem('monitor-eua')); return v && typeof v === 'object' ? v : {}; } catch { return {}; } };
let destinoSemGuardar = null;   // navegador que não deixa guardar: a escolha vale só enquanto a página está aberta
// Destino guardado em `monitor-eua`, junto da lista de compras. `lojas` nulo = destino que não está na lista, sem informação de loja.
function lerDestino() {
  const s = {...lerEUA(), ...destinoSemGuardar}, tax = s.tax, valido = typeof tax === 'number' && tax >= 0 && tax <= 15;
  const d = DESTINOS.find(x => x.id === s.destino);
  if (d) return d;
  // Antes da escolha de destino só se guardava o imposto, e 6,5 era o valor de fábrica.
  if (valido && (s.destino === 'outro' || ![0, 6.5].includes(tax))) return {id: 'outro', nome: 'Outro lugar', em: 'no seu destino', tax, lojas: null};
  return DESTINOS.find(x => x.id === (tax === 0 ? 'zero' : 'nj'));
}
function gravarDestino(id, tax) {
  const d = DESTINOS.find(x => x.id === id);
  const v = {destino: d ? id : 'outro', tax: d ? d.tax : tax};
  try { localStorage.setItem('monitor-eua', JSON.stringify({...lerEUA(), ...v})); destinoSemGuardar = null; } catch { destinoSemGuardar = v; }
}
const taxaTxt = v => v.toLocaleString('pt-BR', {maximumFractionDigits: 3}) + '%';
const opcoesDestino = sel => [...DESTINOS, {id: 'outro', nome: 'Outro lugar'}].map(d => `<option value="${d.id}"${d.id === sel ? ' selected' : ''}>${d.nome}${d.tax == null ? '' : `: ${d.tax ? taxaTxt(d.tax) : 'sem imposto'}`}</option>`).join('');
// Liga a lista de destinos e o campo de imposto (só para "Outro lugar") de uma página. `mudou` recebe o destino novo.
function ligarDestino(sel, caixa, campo, mudou) {
  const d = lerDestino();
  sel.innerHTML = opcoesDestino(d.id); caixa.hidden = d.id !== 'outro'; campo.value = d.tax;
  const troca = () => {
    const x = DESTINOS.find(v => v.id === sel.value), tax = x ? x.tax : Math.min(15, Math.max(0, +campo.value || 0));
    caixa.hidden = !!x; if (x) campo.value = x.tax;
    gravarDestino(sel.value, tax);
    mudou(x || {id: 'outro', nome: 'Outro lugar', em: 'no seu destino', tax, lojas: null});
  };
  sel.onchange = troca; campo.oninput = troca;
  return d;
}
// Preço de fora com ou sem o imposto brasileiro (importação, ICMS e o que passa da cota de bagagem). A escolha vale para o site todo.
// O imposto da loja americana (sales tax) e o IOF do cartão entram nos dois casos: são cobrados na compra.
let impostoSemGuardar = null;   // navegador que não deixa guardar
const semImposto = () => { try { return (impostoSemGuardar ?? localStorage.getItem('monitor-imposto')) === 'sem'; } catch { return impostoSemGuardar === 'sem'; } };
function ligarImposto(alvo, mudou) {
  alvo.classList.add('imposto-sel');
  const desenho = () => {
    alvo.innerHTML = `<span id="imp-rot">Preço de fora</span><div class="pilulas" role="group" aria-labelledby="imp-rot">${[['com', 'Com imposto'], ['sem', 'Sem imposto']].map(([k, n]) => `<button type="button" data-imp="${k}" aria-pressed="${(k === 'sem') === semImposto()}">${n}</button>`).join('')}</div>`;
    for (const b of alvo.querySelectorAll('button')) b.onclick = () => {
      try { localStorage.setItem('monitor-imposto', b.dataset.imp); impostoSemGuardar = null; } catch { impostoSemGuardar = b.dataset.imp; }
      desenho(); alvo.querySelector(`[data-imp="${b.dataset.imp}"]`).focus({preventScroll: true}); mudou();
    };
  };
  desenho();
}
// O preço é de balcão numa rede que não tem loja perto do destino.
const longeDoDestino = (loja, d) => { const r = (loja || '').match(/^(Micro Center|Central Computers) \(in store\)$/); return !!(r && d.lojas && !d.lojas[r[1]]); };
const hrefPeca = p => p.href || 'peca.html?c=' + p.id;
// Menu: o caminho de quem quer montar um PC na frente; gráficos, importação e método dentro de "Mais".
const MENU = [{id: 'inicio', nome: 'Início', href: './'}, {id: 'montar', nome: 'Monte seu PC', curto: 'Montar', href: 'montar.html'}, {id: 'meupc', nome: 'Meu PC', href: 'meu-pc.html'},
  {id: 'ofertas', nome: 'Ofertas', href: 'ofertas.html'}, {id: 'eua', nome: 'Comprar nos EUA', curto: 'EUA', href: 'comprar-eua.html'},
  {id: 'tendencias', nome: 'Gráficos', href: 'tendencias.html', soMesa: true}];   // no celular, vai para dentro de "Mais"
const MENU_MAIS = [{id: 'guia', nome: 'Guia do primeiro PC', nota: 'As peças, a compra e a montagem, sem jargão', href: 'guia.html'},
  {id: 'tendencias', nome: 'Gráficos', nota: 'O que subiu e o que caiu desde 2022', href: 'tendencias.html', soCelular: true},
  {id: 'importar', nome: 'Importar memória', nota: 'China e EUA, com os impostos', href: 'internacional.html'},
  {id: 'fontes', nome: 'De onde vêm os preços', nota: 'Fontes e método', href: 'fontes.html'}];
// O que cada peça faz, para quem nunca montou um PC. Aparece no início, no montador e na página de cada peça.
const EXPLICA = {
  cpu: {papel: 'o cérebro', faz: 'É o cérebro do PC: faz as contas de tudo o que você abre.', dica: 'Para estudar e jogar, um intermediário recente (Ryzen 5 ou Core i5) sobra.'},
  'placa-mae': {papel: 'a base de tudo', faz: 'É a base onde todas as outras peças se encaixam.', dica: 'Precisa ter o mesmo encaixe do processador. O montador confere isso por você.'},
  ram: {papel: 'o que está aberto agora', faz: 'Guarda o que está aberto agora. Com pouca memória, o PC trava com muitas abas.', dica: '16 GB atendem quase todo mundo; 32 GB para edição e jogos pesados.'},
  gpu: {papel: 'a imagem dos jogos', faz: 'Desenha a imagem dos jogos e acelera edição de vídeo e IA.', dica: 'É a peça que mais pesa em jogos. Para estudar e trabalhar, dá para ficar sem.'},
  ssd: {papel: 'onde ficam os arquivos', faz: 'Guarda o sistema, os programas e os arquivos. É o que faz o PC ligar rápido.', dica: '1 TB é um bom tamanho para jogos; 500 GB bastam para estudo.'},
  hd: {papel: 'muito espaço, devagar', faz: 'Guarda muitos arquivos por pouco dinheiro, mas é lento.', dica: 'Só vale para fotos, vídeos e cópias de segurança. O sistema vai no SSD.'},
  fonte: {papel: 'a energia', faz: 'Leva energia da tomada para as peças.', dica: 'Fonte ruim pode queimar o resto. Procure o selo 80 Plus e uma marca conhecida.'},
  gabinete: {papel: 'a caixa', faz: 'É a caixa que segura tudo e deixa o ar passar.', dica: 'Escolha pelo tamanho e pela ventilação. Não muda o desempenho.'},
  cooler: {papel: 'esfria o processador', faz: 'Esfria o processador.', dica: 'Alguns processadores já trazem um na caixa.'},
  monitor: {papel: 'a tela', faz: 'É a tela.', dica: 'Full HD é o básico; 2K (1440p) e 4K são mais nítidos e pedem uma placa de vídeo mais forte.'},
};
// Palavras técnicas que aparecem no site. `re` acha a palavra num texto; tocar nela mostra `diz`. O guia lista todas, com o `mais`.
const GLOSSARIO = [
  {id: 'bios', nome: 'BIOS', re: /\bBIOS\b/, diz: 'O programa que já vem gravado na placa-mãe e liga o PC. Uma versão antiga pode não reconhecer um processador mais novo.', mais: 'Se a placa saiu antes do processador, pergunte à loja a versão que vem gravada e compare com a lista de processadores (CPU support) no site do fabricante da placa. Algumas placas atualizam a BIOS por pendrive, sem processador (BIOS Flashback).'},
  {id: 'soquete', nome: 'Encaixe (soquete)', re: /\b(encaixe|soquete)\b/i, diz: 'O formato do lugar onde o processador entra na placa-mãe. Os dois precisam ter o mesmo nome, como AM5 ou LGA1700.', mais: 'AMD: AM4 (Ryzen 3000 a 5000) e AM5 (Ryzen 7000 em diante). Intel: LGA1700 (Core de 12ª a 14ª geração) e LGA1851 (Core Ultra 200).'},
  {id: 'ddr', nome: 'DDR4 e DDR5', re: /\bDDR[45]\b/, diz: 'Duas gerações de memória. A DDR5 é mais nova e rápida. Uma não entra no lugar da outra: quem decide é a placa-mãe.', mais: 'AM4 usa DDR4; AM5 e LGA1851 usam DDR5; LGA1700 tem placas das duas. O número em MHz (3200, 6000) é a velocidade.'},
  {id: 'watts', nome: 'Watts (W)', re: /\b\d+ W\b/, diz: 'Medida de energia. Na fonte, é o quanto ela consegue entregar. Precisa ser mais do que o PC puxa.', mais: 'O montador soma o pico do processador, o da placa de vídeo e 60 W para o resto, e recomenda 40% de folga.'},
  {id: 'selo', nome: '80 Plus', re: /\b80 Plus\b/, diz: 'Selo de que a fonte desperdiça pouca energia em calor. Bronze já é bom; Gold e Platinum gastam um pouco menos de luz.', mais: 'O selo mede eficiência, não proteção contra defeitos. Marca conhecida e garantia longa também contam.'},
  {id: 'forma', nome: 'ATX, micro-ATX e mini-ITX', re: /\b(Micro-ATX|Mini-ITX|ATX)\b/i, diz: 'Tamanhos de placa-mãe, do maior para o menor. Um gabinete grande aceita as menores; um pequeno não aceita as grandes.', mais: 'Placa maior traz mais encaixes para memória, SSD e placas, mas não deixa o PC mais rápido.'},
  {id: 'integrado', nome: 'Vídeo integrado', re: /\bvídeo integrado\b/i, diz: 'Uma placa de vídeo simples dentro do próprio processador. Mostra a imagem sem gastar com uma separada.', mais: 'Nos Intel, o F no fim do nome (i5-12400F) quer dizer sem vídeo. Nos AMD, quase todo Ryzen 7000 ou mais novo tem; nos AM4, só os que terminam em G.'},
  {id: 'watercooler', nome: 'Water cooler', re: /\bwater cooler\b/i, diz: 'Um cooler que leva o calor do processador por líquido até um radiador com ventoinhas. Já vem fechado, não precisa pôr água.', mais: 'O número (120, 240, 360 mm) é o tamanho do radiador. Confira se o gabinete tem lugar para ele.'},
  {id: 'ventoinha', nome: 'Ventoinhas', re: /\bventoinhas\b/i, diz: 'Os ventiladores do gabinete. Puxam ar frio pela frente e jogam o quente para trás.', mais: 'Com placa de vídeo, o mínimo confortável é uma puxando e uma soltando ar.'},
  {id: 'wifi', nome: 'Placa-mãe com Wi-Fi', diz: 'Já traz a antena para internet sem fio. Sem ela, use cabo de rede ou um adaptador USB.', mais: 'As placas com Wi-Fi quase sempre trazem Bluetooth também.'},
  {id: 'nvme', nome: 'NVMe e SATA', diz: 'Dois tipos de SSD. O NVMe é uma plaquinha que encaixa direto na placa-mãe e é bem mais rápido. O SATA usa cabos.', mais: 'PCIe 3.0, 4.0 e 5.0 são gerações do NVMe. No uso comum e em jogos, a diferença entre elas é pequena.'},
  {id: 'kit', nome: 'Pente e kit', diz: 'Pente é cada plaquinha de memória. Kit são dois pentes iguais, que rendem mais do que um só do mesmo total.', mais: 'Com dois pentes, use os encaixes que o manual da placa-mãe indica (em geral o 2º e o 4º a partir do processador).'},
  {id: 'nucleos', nome: 'Núcleos', diz: 'Quantas tarefas o processador faz ao mesmo tempo. Seis bastam para jogar e estudar.', mais: 'Entre gerações diferentes, menos núcleos novos podem render mais que muitos antigos: compare pela nota do montador.'},
  {id: 'vram', nome: 'Memória da placa de vídeo (VRAM)', diz: 'Memória só para as imagens. Jogos pesados, telas mais nítidas e IA pedem mais.', mais: 'É separada da memória do PC: 16 GB de RAM não aumentam os 8 GB da placa de vídeo.'},
  {id: 'resolucao', nome: 'Full HD, 2K e 4K', diz: 'Quantos pontos a tela tem. Mais pontos, imagem mais nítida e mais trabalho para a placa de vídeo.', mais: 'Full HD é 1920 × 1080 (1080p), 2K é 2560 × 1440 (1440p) e 4K é 3840 × 2160.'},
  {id: 'hz', nome: 'Hz do monitor', diz: 'Quantas imagens por segundo a tela mostra. 60 basta para estudo; 100 ou mais deixa o jogo mais fluido.', mais: 'Só aparece se a placa de vídeo entregar esse tanto de imagens e se o Windows estiver ajustado para esse valor.'},
];
// Troca a primeira vez que cada palavra do glossário aparece por um botão que explica. Recebe texto já escapado e sem tags.
function comTermos(texto) {
  const achados = [];
  for (const g of GLOSSARIO) { const m = g.re && g.re.exec(texto); if (m && !achados.some(a => m.index < a.fim && a.ini < m.index + m[0].length)) achados.push({g, ini: m.index, fim: m.index + m[0].length}); }
  return achados.sort((a, b) => b.ini - a.ini).reduce((t, a) => `${t.slice(0, a.ini)}<button type="button" class="termo" data-termo="${a.g.id}">${t.slice(a.ini, a.fim)}</button>${t.slice(a.fim)}`, texto);
}
// Usam chips de memória e sobem juntas: na alta que começou em 2025, esperar saiu mais caro. Nas outras seis, preço alto
// costumou voltar, mesmo quando ainda subia. Medido no histórico desde 2022 por coleta/medir_conselho.js.
const SOBE_JUNTO = ['ram', 'ssd', 'hd', 'gpu'];
// É boa hora de comprar esta peça? Resume a variação de 12 e de 3 meses (ver indiceTipo) numa frase sem jargão.
function momento(idx, peca) {
  if (!idx || idx.v12 == null) return null;
  const o = peca.fem ? 'a' : 'o', ano = idx.v12, tri = idx.v3 ?? 0;
  const p = v => Math.round(Math.abs(v)) + '%';
  const deAno = ano >= 100 ? `Custa ${VEZES(1 + ano / 100).replace('×', ' vezes')} o que custava há um ano` : Math.abs(ano) < 3 ? 'Custa quase o mesmo que há um ano' : `Está ${p(ano)} mais ${ano > 0 ? 'car' : 'barat'}${o} que há um ano`;
  if (ano >= 15) {
    if (tri >= 5) return {nivel: 'alta', selo: `Car${o} e subindo`, frase: `${deAno} e subiu ${p(tri)} nos últimos 3 meses. ${SOBE_JUNTO.includes(peca.id) ? 'Se você precisa, esperar tem saído mais caro.' : 'Nesta peça, preço alto costuma voltar: se puder, espere.'}`};
    if (tri <= -3) return {nivel: 'alta', selo: `Car${o}, mas caindo`, frase: `${deAno}, mas caiu ${p(tri)} nos últimos 3 meses. Se der, espere uma oferta.`};
    return {nivel: 'alta', selo: `Car${o}`, frase: `${deAno} e o preço parou de mexer. Procure uma oferta antes de fechar.`};
  }
  if (ano <= -5) return {nivel: 'queda', selo: 'Bom preço', frase: `${deAno}${tri >= 5 ? `, mas já voltou a subir (${p(tri)} em 3 meses)` : tri <= -5 ? ` e continua caindo (${p(tri)} em 3 meses)` : ''}.`};
  return {nivel: 'meio', selo: 'Preço normal', frase: `${deAno}${tri >= 5 ? `, mas subiu ${p(tri)} nos últimos 3 meses` : ''}.`};
}
const ICONES = {
  ram: '<rect x="2" y="7" width="20" height="9" rx="1.5"/><path d="M6 10.5v2M10 10.5v2M14 10.5v2M18 10.5v2M5 16v2.5M9 16v2.5M15 16v2.5M19 16v2.5"/>',
  gpu: '<path d="M2 4v16M2 7h18a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H2"/><circle cx="9" cy="12" r="2.6"/><circle cx="16.5" cy="12" r="2.6"/>',
  cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5" rx=".5"/><path d="M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3"/>',
  ssd: '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 7h8M8 17h2"/><circle cx="12" cy="12.5" r="2.4"/>',
  hd: '<rect x="4" y="3" width="16" height="18" rx="2"/><circle cx="12" cy="10" r="4"/><circle cx="12" cy="10" r=".6"/><path d="M8 18h3"/>',
  'placa-mae': '<rect x="3" y="3" width="18" height="18" rx="2"/><rect x="7" y="7" width="6" height="6" rx="1"/><path d="M16.5 7v6M7 17h10"/>',
  fonte: '<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="12" r="3.2"/><path d="M16 10h2M16 14h2"/>',
  monitor: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M9 20h6M12 16v4"/>',
  gabinete: '<rect x="6" y="2.5" width="12" height="19" rx="2"/><path d="M9.5 6.5h5M9.5 10h5"/><circle cx="12" cy="16.5" r="1.4"/>',
  cooler: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="1.8"/><path d="M12 10.2c-1-3 .5-5.4 2.6-6.4M13.8 12c3-1 5.4.5 6.4 2.6M12 13.8c1 3-.5 5.4-2.6 6.4M10.2 12c-3 1-5.4-.5-6.4-2.6"/>',
  marca: '<path d="M3 17l5-6 4 3 4-8 5 5"/><path d="M3 21h18"/>',
  seta: '<path d="M5 12h14M13 6l6 6-6 6"/>',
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
const tagFonte = f => !f ? '' : /pangoly/i.test(f) ? '<span class="tag coletor">Pangoly</span>' : /pricify/i.test(f) ? '<span class="tag coletor">Pricify</span>' : /Arquivo/i.test(f) ? '<span class="tag arquivo">arquivo</span>' : /coletor|busca/.test(f) ? '<span class="tag coletor">coletor</span>' : /manual/.test(f) ? '<span class="tag manual">lido à mão</span>' : '<span class="tag noticia">notícia</span>';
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
// Barra em dois andares: o menu do site em cima e, nas páginas de peça e de gráficos, a fila de peças embaixo.
// `ativo` é o id de um item de MENU ou MENU_MAIS, ou o id de uma peça.
function barra(ativo) {
  const atual = id => id === ativo ? 'aria-current="page"' : '', dePeca = PECAS.some(p => p.id === ativo), noMais = MENU_MAIS.some(m => m.id === ativo && !m.soCelular);
  $('#barra').innerHTML = `<div class="barra-in"><a class="marca" href="./" aria-label="Monitor de preços de peças, início">${icone('marca')}<span>Monitor de preços</span></a>
    <nav class="menu" aria-label="Seções do site">${MENU.map(m => `<a href="${m.href}" ${atual(m.id)}${m.soMesa ? ` class="so-mesa-m"${dePeca ? ' data-atual' : ''}` : ''}>${m.curto ? `<span class="longo">${esc(m.nome)}</span><span class="curto">${esc(m.curto)}</span>` : esc(m.nome)}</a>`).join('')}
      <details class="menu-mais"><summary ${noMais ? 'data-atual' : ''}>Mais</summary><div>${MENU_MAIS.map(m => `<a href="${m.href}" ${atual(m.id)}${m.soCelular ? ' class="so-cel-m"' : ''}><b>${esc(m.nome)}</b><span>${esc(m.nota)}</span></a>`).join('')}</div></details></nav>
    <button class="tema" type="button" id="tema" aria-label="Alternar tema claro e escuro">${icone(temaAtual() === 'dark' ? 'sol' : 'lua')}</button></div>`;
  if (dePeca || ativo === 'tendencias') $('#barra').insertAdjacentHTML('afterend', `<nav class="trilho" aria-label="Peças"><div class="pecas">${PECAS.map(p => `<a class="peca" href="${hrefPeca(p)}" ${atual(p.id)}>${icone(p.id)}${esc(p.nome)}</a>`).join('')}</div></nav>`);
  const mais = $('.menu-mais');
  document.addEventListener('click', e => { if (mais.open && !mais.contains(e.target)) mais.open = false; });
  mais.addEventListener('keydown', e => { if (e.key === 'Escape' && mais.open) { mais.open = false; mais.querySelector('summary').focus(); } });
  $('#tema').onclick = () => {
    const novo = temaAtual() === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = novo;
    try { localStorage.setItem('monitor-tema', novo); } catch {}
    $('#tema').innerHTML = icone(novo === 'dark' ? 'sol' : 'lua');
    aoTrocarTema();
  };
  const el = $('.peca[aria-current]'), fila = $('.trilho .pecas');
  if (el && fila) fila.scrollLeft = el.offsetLeft - (fila.clientWidth - el.offsetWidth) / 2;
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
// Tocar (ou Enter) numa palavra do glossário mostra o que ela quer dizer; tocar fora, rolar ou Esc esconde.
let termoAberto = null;
function fecharTermo() { if (!termoAberto) return; termoAberto.removeAttribute('aria-describedby'); termoAberto = null; dica.classList.remove('larga'); esconderDica(); }
document.addEventListener('click', ev => {
  const b = ev.target.closest('.termo'), antes = termoAberto;
  fecharTermo();
  if (!b || b === antes) return;
  const g = GLOSSARIO.find(x => x.id === b.dataset.termo), r = b.getBoundingClientRect();
  mostrarDica(`<b>${esc(g.nome)}</b><br>${esc(g.diz)}`, {clientX: r.left - 14, clientY: r.bottom - 6});
  dica.id = 'dica'; dica.classList.add('larga'); b.setAttribute('aria-describedby', 'dica'); termoAberto = b;
});
addEventListener('scroll', fecharTermo, {passive: true});
addEventListener('keydown', ev => { if (ev.key === 'Escape') fecharTermo(); });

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

// ------------------------------------------------------------------ Pangoly: histórico desde 2022, de todas as peças
const BASE_MESES = ['2025-07', '2025-08'];   // a régua comum: média de julho e agosto de 2025 = 100
const FAMILIA_CPU = {
  'am4-pinnacle-ridge': 'Ryzen 2000', 'am4-matisse': 'Ryzen 3000', 'am4-vermeer': 'Ryzen 5000', 'am4-cezanne': 'Ryzen 5000G',
  'am5-raphael': 'Ryzen 7000', 'am5-phoenix': 'Ryzen 8000G', 'am5-granite-ridge': 'Ryzen 9000',
  'lga1151-coffee-lake': 'Core 8ª e 9ª geração', 'lga1200-comet-lake': 'Core 10ª geração', 'lga1200-rocket-lake': 'Core 11ª geração',
  'lga1700-alder-lake': 'Core 12ª geração', 'lga1700-raptor-lake': 'Core 13ª e 14ª geração', 'lga1851-arrow-lake': 'Core Ultra 200S',
};
const capac = s => s.replace(/(\d+)(gb|tb)/i, (_, n, u) => `${n} ${u.toUpperCase()}`);
// Nome legível de cada categoria do Pangoly.
const nomeCategoria = (tipo, c) => nomeCategoriaPg(tipo, c);
function nomeCategoriaPg(tipo, c) {
  if (tipo === 'cpu') return FAMILIA_CPU[c] ? `${FAMILIA_CPU[c]} (${c.split('-')[0].toUpperCase()})` : c;
  if (tipo === 'vga') return c.replace(/^(rtx|rx)-/, (_, m) => m.toUpperCase() + ' ').replace(/-ti\b/, ' Ti').replace(/-xtx\b/, ' XTX').replace(/-xt\b/, ' XT').replace(/-super\b/, ' Super').replace(/-8gb\b/, ' 8 GB').replace(/-/g, ' ');
  if (tipo === 'ram') return capac(c).replace('-ddr', ' DDR');
  if (tipo === 'ssd') { const [t, ...r] = c.split('-'); const i = r.join(' '); return `${capac(t)} ${/sata/.test(i) ? 'SATA' : 'NVMe ' + i.replace(/pcie gen(\d) x4/, 'Gen$1')}`; }
  if (tipo === 'hdd') return capac(c);
  if (tipo === 'motherboard') { const [s, , ch] = c.split('-'); return `${ch.toUpperCase()} (${s.toUpperCase()})`; }
  if (tipo === 'psu') return c.replace(/^(\d+)w-/, '$1 W ').replace('80plus', '80 Plus').replace(/-(\w)/g, (_, l) => ' ' + l.toUpperCase()).replace('standard', 'sem selo');
  if (tipo === 'monitor') { const [pol, res, ...pn] = c.split('-'); return `${pol}" ${res.toUpperCase().replace('P', 'p')} ${pn.join('-').toUpperCase()}`; }
  if (tipo === 'case') return c.replace('microatx', 'micro-ATX').replace('mini-itx', 'mini-ITX').replace('atx', 'ATX').replace(/-(mid|full|mini)-tower/, ' $1 tower').replace('-desktop', ' desktop').replace('-tower', ' tower');
  if (tipo === 'cpu-cooler') return c === 'air-cooler' ? 'Air cooler' : `Water cooler ${c.replace('mm-aio', ' mm')}`;
  return c;
}
// Nome legível das categorias do PCPartPicker (ver categoria_pcpartpicker em coleta/outras_fontes.py).
const GERACAO_CPU = {alderlake: '12ª geração', raptorlake: '13ª e 14ª geração', arrowlake: '200S', zen3: '5000', zen4: '7000', zen5: '9000'};
const RESOLUCAO = {'1920x1080': '1080p', '2560x1440': '1440p', '3840x2160': '4K', '2560x1080': '2560×1080 ultrawide', '3440x1440': '3440×1440 ultrawide'};
const capacGB = n => +n >= 1000 ? `${+n / 1000} TB` : `${n} GB`;
function nomePcpp(tipo, c) {
  const p = c.split('-');
  if (tipo === 'cpu') {
    const [ger, ...r] = p, soq = r.pop().toUpperCase(), linha = r.join(' ').replace('core ultra', 'Core Ultra').replace('core i', 'Core i').replace('ryzen', 'Ryzen');
    return `${linha} ${GERACAO_CPU[ger] || ger} (${soq})`;
  }
  if (tipo === 'vga') return c.replace(/^geforce-/, '').replace(/^radeon-/, '').replace(/^(rtx|rx|arc)-/, (_, m) => (m === 'arc' ? 'Arc' : m.toUpperCase()) + ' ').replace(/^Arc a/, 'Arc A').replace(/-ti\b/, ' Ti').replace(/-xtx\b/, ' XTX').replace(/-xt\b/, ' XT').replace(/-super\b/, ' Super').replace(/-/g, ' ');
  if (tipo === 'ram') return `${p[0].toUpperCase()}-${p[1]} ${p[2].replace(/(\d)x(\d+)/, (_, k, mb) => `${k}×${mb / 1024} GB`)}`;
  if (tipo === 'ssd') return `${capacGB(p[1])} ${p[0] === 'nvme' ? 'NVMe M.2' : 'SATA 2,5"'}`;
  if (tipo === 'hdd') return `${capacGB(p[0])} 3,5"`;
  if (tipo === 'psu') return `${p[0]} a ${p[1]} W 80 Plus ${p[2].charAt(0).toUpperCase() + p[2].slice(1)}`;
  if (tipo === 'monitor') return `${p[1] === '10000' ? `${p[0]}" ou mais` : `${p[0]} a ${p[1]}"`} ${RESOLUCAO[p[2]] || p[2]} ${p[3].replace('hz', ' Hz')} ${p[4].toUpperCase()}`;
  return c;
}
// Ordem por nome, mas capacidades em ordem de tamanho (500 GB antes de 1 TB).
const chaveNome = n => n.replace(/(\d+) (GB|TB)/, (_, v, u) => String(u === 'TB' ? v * 1000 : +v).padStart(6, '0') + ' GB');
const ordemNatural = (a, b) => chaveNome(a).localeCompare(chaveNome(b), 'pt-BR', {numeric: true});
const medianaDe = v => { const s = [...v].sort((a, b) => a - b), k = s.length >> 1; return s.length % 2 ? s[k] : (s[k - 1] + s[k]) / 2; };
const DIA = 864e5;
// Média dos pontos semanais nas 4 semanas que terminam em `fim` (um mês "móvel", para não depender de mês pela metade).
function media4(pontos, fim, campo = 'y') {
  const v = pontos.filter(q => q.x <= fim && fim - q.x < 28 * DIA).map(q => q[campo]);
  return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
}
// Variações de uma série semanal em relação a 3 e 12 meses antes do último ponto.
function variacoes(pontos, campo = 'y') {
  const fim = pontos.at(-1).x, agora = media4(pontos, fim, campo);
  const ha = dias => { const a = media4(pontos, new Date(+fim - dias * DIA), campo); return a ? (agora / a - 1) * 100 : null; };
  return {agora, v3: ha(91), v12: ha(364)};
}
// Lê um tipo do Pangoly e devolve as categorias com série semanal e resumo.
// Cada categoria: {id, nome, pontos:[{x, semana, media, minimo, maximo}], u, base, v3, v12, vBase, piso, atual, paradoDesde}.
// `fonte` = 'pcpartpicker' lê os gráficos do PCPartPicker (EUA, US$) no mesmo formato.
async function pangolyTipo(pg, ate, fonte = 'pangoly') {
  const linhas = await pegar(`dados/fontes/${fonte}/${pg}.csv`) || [];
  const nomeCategoria = fonte === 'pcpartpicker' ? nomePcpp : nomeCategoriaPg;
  const por = {};
  for (const l of linhas) {
    const c = l.categoria.split('/')[1];
    (por[c] ||= {id: c, nome: nomeCategoria(pg, c), pontos: []}).pontos.push({x: parseData(l.semana), semana: l.semana, media: +l.media, minimo: +l.minimo || null, maximo: +l.maximo || null, dias: +l.dias});
  }
  const fimGeral = ate ? parseData(ate) : new Date(Math.max(...linhas.map(l => +parseData(l.semana))));
  for (const o of Object.values(por)) resumirCategoria(o, fimGeral);
  return Object.values(por).sort((a, b) => ordemNatural(a.nome, b.nome));
}
function resumirCategoria(o, fimGeral) {
  const s = o.pontos, u = s.at(-1);
  const b = s.filter(q => BASE_MESES.includes(q.semana.slice(0, 7))).map(q => q.media);
  o.base = b.length ? b.reduce((a, x) => a + x, 0) / b.length : null;
  o.u = u;
  const v = variacoes(s, 'media');
  o.agora = v.agora; o.v3 = v.v3; o.v12 = v.v12;
  o.vBase = o.base ? (v.agora / o.base - 1) * 100 : null;
  o.piso = s.reduce((a, q) => q.media < a.media ? q : a);
  o.atual = (fimGeral - u.x) < 21 * DIA;
  // Preço igual semana após semana: quase sempre um só anúncio parado na categoria.
  let k = s.length - 1;
  while (k > 0 && Math.abs(s[k - 1].media - u.media) < 0.01) k--;
  o.paradoDesde = s.length - 1 - k >= 8 ? s[k].semana : null;
}
/* Onde o preço médio de agora (últimas 4 semanas) fica entre os 12 meses anteriores. `campo`: 'media' (R$) ou 'y' (índice).
   Devolve {nivel, n, baratos, agora, meses: [{mes, y}], min, max, ate}. nivel: baixo, meio, alto, estavel (quase não mexeu) ou pouco (menos de 6 meses).
   "Mais barato" exige 3% de diferença: menos que isso é oscilação da média. */
const MESES_MIN = 6;
function posicaoNoAno(pontos, campo = 'media') {
  if (!pontos?.length) return null;
  const fim = pontos.at(-1).x, agora = media4(pontos, fim, campo), mesAtual = fim.toISOString().slice(0, 7), por = {};
  const primeiro = new Date(Date.UTC(fim.getUTCFullYear() - 1, fim.getUTCMonth(), 1));
  for (const q of pontos) { const m = q.x.toISOString().slice(0, 7); if (m < mesAtual && q.x >= primeiro) (por[m] ||= []).push(q[campo]); }
  const meses = Object.entries(por).sort().map(([mes, v]) => ({mes, y: v.reduce((a, b) => a + b, 0) / v.length}));
  const r = {n: meses.length, meses, agora, ate: fim, baratos: meses.filter(m => m.y < agora * 0.97).length};
  if (r.n < MESES_MIN) return {...r, nivel: 'pouco'};
  r.min = meses.reduce((a, m) => m.y < a.y ? m : a); r.max = meses.reduce((a, m) => m.y > a.y ? m : a);
  const amplitude = Math.max(r.max.y, agora) / Math.min(r.min.y, agora) - 1, parte = r.baratos / r.n;
  return {...r, nivel: amplitude < 0.06 ? 'estavel' : parte <= 0.2 ? 'baixo' : parte >= 0.6 ? 'alto' : 'meio'};
}
// A posição no ano em uma frase curta.
function frasePosicao(a) {
  if (!a || a.nivel === 'pouco') return '';
  if (a.nivel === 'estavel') return `O preço médio quase não mudou em ${a.n} meses.`;
  if (!a.baratos) return `Nenhum dos últimos ${a.n} meses foi mais barato.`;
  if (a.baratos === a.n) return `Todos os últimos ${a.n} meses foram mais baratos.`;
  return a.baratos === 1 ? `Só 1 dos últimos ${a.n} meses foi mais barato.` : `${a.nivel === 'baixo' ? 'Só ' : ''}${a.baratos} dos últimos ${a.n} meses foram mais baratos.`;
}
function indiceTipo(cats) {
  const usadas = cats.filter(o => o.base && !o.paradoDesde), porSemana = {};
  for (const o of usadas) for (const q of o.pontos) (porSemana[q.semana] ||= []).push(q.media / o.base * 100);
  const pontos = Object.entries(porSemana).filter(([, v]) => v.length >= 2).sort().map(([semana, v]) => ({x: parseData(semana), semana, y: medianaDe(v), n: v.length}));
  if (pontos.length < 8) return null;
  const v = variacoes(pontos), vivas = usadas.filter(o => o.atual);
  const conta = campo => ({sobem: vivas.filter(o => o[campo] > 3).length, caem: vivas.filter(o => o[campo] < -3).length, total: vivas.filter(o => o[campo] != null).length});
  return {pontos, agora: v.agora, v3: v.v3, v12: v.v12, vBase: v.agora - 100, n: vivas.length, c3: conta('v3'), c12: conta('v12'), cBase: conta('vBase')};
}
// Variação por extenso: "2,3× o preço" quando mais que dobra, senão "+45%".
const variacaoGrande = v => v == null || isNaN(v) ? '—' : v >= 100 ? VEZES(1 + v / 100) : PCT(Math.abs(v) >= 10 ? Math.round(v) : v);
