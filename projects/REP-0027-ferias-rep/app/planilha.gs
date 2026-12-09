/**
 * Férias da rep: guarda as datas numa planilha do Google.
 *
 * Como usar (o site também mostra estes passos):
 * 1. Crie uma planilha nova (https://sheets.new).
 * 2. Extensões > Apps Script. Apague o que estiver lá e cole este arquivo inteiro.
 * 3. Implantar > Nova implantação > tipo "App da Web".
 *    Executar como: Eu. Quem pode acessar: Qualquer pessoa. Autorize.
 * 4. Copie a URL que termina em /exec e cole no site, na aba "Planilha".
 *
 * A aba "Férias" fica com uma linha por morador e uma coluna por dia:
 * "casa", "talvez" ou "fora". Dá para ler e até editar direto na planilha.
 */

var ABA = 'Férias';
var ABA_CONFIG = 'Config';
var FIXAS = ['id', 'Morador', 'Cor', 'Emoji'];
var STATUS = { casa: true, talvez: true, fora: true };
var PADRAO = { inicio: '2026-12-01', fim: '2027-03-01' };

function doGet() {
  return responder_(lerEstado_());
}

function doPost(e) {
  var lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    var pedido = JSON.parse(e.postData.contents);
    var ops = pedido.op === 'lote' ? pedido.ops : [pedido];
    ops.forEach(aplicar_);
    SpreadsheetApp.flush();
    return responder_(lerEstado_());
  } catch (erro) {
    return responder_({ erro: String(erro) });
  } finally {
    lock.releaseLock();
  }
}

function responder_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function config_() {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName(ABA_CONFIG);
  if (!sh) {
    sh = ss.insertSheet(ABA_CONFIG);
    sh.getRange('A1:B3').setNumberFormat('@').setValues([['chave', 'valor'], ['inicio', PADRAO.inicio], ['fim', PADRAO.fim]]);
  }
  var cfg = {};
  sh.getDataRange().getDisplayValues().slice(1).forEach(function (l) { if (l[0]) cfg[l[0]] = l[1]; });
  return { sheet: sh, inicio: cfg.inicio || PADRAO.inicio, fim: cfg.fim || PADRAO.fim };
}

function dias_(inicio, fim) {
  var out = [];
  var d = new Date(inicio + 'T12:00:00Z');
  var f = new Date(fim + 'T12:00:00Z');
  while (d <= f && out.length < 400) {
    out.push(d.toISOString().slice(0, 10));
    d = new Date(d.getTime() + 864e5);
  }
  return out;
}

function aba_() {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName(ABA);
  if (!sh) {
    sh = ss.insertSheet(ABA, 0);
    sh.getRange(1, 1, 1, FIXAS.length).setValues([FIXAS]);
    sh.setFrozenRows(1);
    sh.setFrozenColumns(2);
    sh.hideColumns(1);
    var tudo = sh.getRange('E2:ZZ');
    var cores = [['casa', '#b7e4c7'], ['talvez', '#ffe08a'], ['fora', '#dfe3ea']];
    sh.setConditionalFormatRules(cores.map(function (c) {
      return SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo(c[0]).setBackground(c[1]).setRanges([tudo]).build();
    }));
  }
  var cfg = config_();
  garantirColunas_(sh, dias_(cfg.inicio, cfg.fim));
  return sh;
}

function cabecalho_(sh) {
  return sh.getRange(1, 1, 1, sh.getLastColumn()).getDisplayValues()[0];
}

function garantirColunas_(sh, datas) {
  var cab = cabecalho_(sh);
  var faltam = datas.filter(function (d) { return cab.indexOf(d) < 0; });
  if (!faltam.length) return;
  var col = cab.length + 1;
  if (sh.getMaxColumns() < col + faltam.length - 1) sh.insertColumnsAfter(sh.getMaxColumns(), col + faltam.length - 1 - sh.getMaxColumns());
  sh.getRange(1, col, 1, faltam.length).setNumberFormat('@').setValues([faltam]);
  sh.getRange(2, col, Math.max(sh.getMaxRows() - 1, 1), faltam.length).setNumberFormat('@');
  sh.setColumnWidths(col, faltam.length, 78);
}

function linha_(sh, id) {
  var n = sh.getLastRow();
  if (n < 2) return -1;
  var ids = sh.getRange(2, 1, n - 1, 1).getDisplayValues();
  for (var i = 0; i < ids.length; i++) if (ids[i][0] === id) return i + 2;
  return -1;
}

function texto_(v, max) {
  return String(v == null ? '' : v).replace(/[\u0000-\u001f]/g, '').slice(0, max);
}

function aplicar_(op) {
  if (!op || typeof op !== 'object') return;
  if (op.op === 'lote') { (op.ops || []).forEach(aplicar_); return; }
  if (op.op === 'periodo') {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(op.inicio) || !/^\d{4}-\d{2}-\d{2}$/.test(op.fim) || op.inicio > op.fim) return;
    var cfg = config_();
    cfg.sheet.getRange('A2:B3').setNumberFormat('@').setValues([['inicio', op.inicio], ['fim', op.fim]]);
    garantirColunas_(aba_(), dias_(op.inicio, op.fim));
    return;
  }
  var sh = aba_();
  var id = texto_(op.id, 40);
  if (!id) return;
  var r = linha_(sh, id);
  if (op.op === 'pessoa') {
    var p = op.pessoa || {};
    var vals = [[id, texto_(p.nome, 40), texto_(p.cor, 20), texto_(p.emoji, 8)]];
    if (r < 0) {
      r = sh.getLastRow() + 1;
      sh.getRange(r, 1, 1, sh.getLastColumn()).setNumberFormat('@');
    }
    sh.getRange(r, 1, 1, 4).setValues(vals);
  } else if (op.op === 'remover') {
    if (r > 0) sh.deleteRow(r);
  } else if (op.op === 'dias') {
    if (r < 0) return;
    var datas = Object.keys(op.dias || {}).filter(function (d) { return /^\d{4}-\d{2}-\d{2}$/.test(d); });
    garantirColunas_(sh, datas);
    var cab = cabecalho_(sh);
    var faixa = sh.getRange(r, 1, 1, cab.length);
    var linha = faixa.getDisplayValues()[0];
    datas.forEach(function (d) {
      var v = op.dias[d];
      linha[cab.indexOf(d)] = STATUS[v] ? v : '';
    });
    faixa.setNumberFormat('@').setValues([linha]);
  }
}

function lerEstado_() {
  var sh = aba_();
  var cfg = config_();
  var dados = sh.getDataRange().getDisplayValues();
  var cab = dados[0];
  var pessoas = [];
  var marcas = {};
  dados.slice(1).forEach(function (l) {
    if (!l[0]) return;
    pessoas.push({ id: l[0], nome: l[1], cor: l[2], emoji: l[3] });
    var m = {};
    for (var c = FIXAS.length; c < cab.length; c++) {
      var v = String(l[c]).trim().toLowerCase();
      if (STATUS[v] && /^\d{4}-\d{2}-\d{2}$/.test(cab[c])) m[cab[c]] = v;
    }
    marcas[l[0]] = m;
  });
  return {
    settings: { inicio: cfg.inicio, fim: cfg.fim },
    people: pessoas,
    marks: marcas,
    planilhaUrl: SpreadsheetApp.getActive().getUrl()
  };
}
