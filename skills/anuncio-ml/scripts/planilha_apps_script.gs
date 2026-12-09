/**
 * Ruby Auto Peças: reservar e fechar linha da aba "Peças" por chamada HTTP.
 * Colar em Extensões > Apps Script da planilha Controle_Ruby_Auto_Pecas_2 e
 * publicar como "Aplicativo da Web" (ver references/planilha-api-setup.md).
 *
 * Regras (as mesmas da skill anuncio-ml):
 *  - Só escreve nas colunas brancas. NUNCA na C (fórmula, "Veículo (auto)").
 *  - Reservar: código = maior número do veículo em TODAS as linhas + 1, gravado na
 *    primeira linha vazia depois da última com dado. Tudo sob trava (sem colisão).
 *  - Fechar: acha a linha pelo código (tem que existir 1 só) e completa Peça, Preço, Link.
 *    Com link, grava quem cadastrou na W ("Cadastrado por") se estiver vazia: o dono da senha
 *    (sócio pode mandar cadastrado_por com outro nome).
 *  - Vendas (skill lancar-vendas-ml): vendas_listar e pecas_listar só leem; vendas_lancar grava na
 *    primeira linha vazia da aba Vendas só as colunas brancas (A, B, E, F, G, H, I, K, P, Q), recusa
 *    código repetido, já lançado ou que não existe na aba Peças. Q (Vendedor) definte quem recebe a
 *    comissão (coluna R, fórmula, calcula sozinha); vendedor só lança venda com Q = ele mesmo, sócio
 *    pode indicar outro nome.
 *  - minhas_comissoes: lê a aba "Comissões" e devolve só a coluna de quem perguntou (por nome),
 *    mês a mês (comissão, estorno, pago). Vendedor nunca vê a comissão de outra pessoa.
 * Segurança: toda chamada precisa de uma senha válida (Propriedades do script):
 *  - USUARIOS: JSON {"<senha>": {"nome": "João", "papel": "vendedor"}, ...}. Uma senha por pessoa;
 *    apagar a entrada revoga só aquela pessoa. Papéis em PERMISSOES abaixo.
 *  - TOKEN (antigo): continua valendo como sócio "Gustavo" até ser apagado.
 *  Vendedor: o nome dele vai sozinho na W ao fechar (não escolhe outro) e não fecha linha de outra pessoa.
 * Token do Mercado Livre (ml_*): client secret e refresh token ficam SÓ nas Propriedades do script
 * (ML_CLIENT_ID, ML_CLIENT_SECRET, ML_REDIRECT_URI, ML_REFRESH_TOKEN...). Quem tem senha recebe só o
 * access token (6 h). A renovação acontece aqui, sob a trava: o refresh token é de uso único e
 * dois PCs renovando ao mesmo tempo derrubariam um ao outro.
 */
var ABA = 'Peças';
var VENDAS = 'Vendas';
var COL = { codigo: 1, veiculo: 2, peca: 4, categoria: 5, estado: 6, localizacao: 7, data: 8, preco: 9, fotos: 10, link: 11, cadastrado: 23 };
var LARGURA = 11; // A:K
var PERMISSOES = {
  socio: ['reservar', 'fechar', 'existe', 'quem_sou', 'pecas_listar', 'vendas_listar', 'vendas_lancar',
          'minhas_comissoes', 'ml_token', 'ml_configurar', 'ml_auth_url', 'ml_auth_code'],
  // lancar-vendas-ml (vendas_listar/vendas_lancar) continua só para sócio (fora de escopo do vendedor
  // em outro PC); o vendedor só consulta a própria comissão.
  vendedor: ['reservar', 'fechar', 'existe', 'quem_sou', 'pecas_listar', 'minhas_comissoes', 'ml_token']
};
var ML_API = 'https://api.mercadolibre.com';
var ML_AUTH = 'https://auth.mercadolivre.com.br/authorization';

function resposta_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

/** Quem é o dono da senha: {nome, papel} ou null. */
function usuario_(senha) {
  senha = String(senha || '');
  if (!senha) return null;
  var props = PropertiesService.getScriptProperties();
  var bruto = props.getProperty('USUARIOS');
  if (bruto) {
    var lista = JSON.parse(bruto); // JSON quebrado = erro visível, não acesso liberado
    var u = Object.prototype.hasOwnProperty.call(lista, senha) ? lista[senha] : null;
    if (u && String(u.nome || '').trim() && PERMISSOES[u.papel]) return { nome: String(u.nome).trim(), papel: u.papel };
    if (u) throw new Error('usuário mal configurado em USUARIOS (precisa nome e papel socio/vendedor)');
  }
  var antigo = props.getProperty('TOKEN');
  if (antigo && senha === antigo) return { nome: 'Gustavo', papel: 'socio' };
  return null;
}

function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    var req = JSON.parse(e.postData.contents);
    var quem = usuario_(req.token);
    if (!quem) return resposta_({ ok: false, erro: 'token inválido' });
    if (PERMISSOES[quem.papel].indexOf(req.acao) < 0) {
      return resposta_({ ok: false, erro: 'sem permissão para "' + req.acao + '" (' + quem.papel + ')' });
    }
    if (req.acao === 'quem_sou') return resposta_({ ok: true, nome: quem.nome, papel: quem.papel });
    lock.waitLock(20000);
    if (req.acao === 'minhas_comissoes') return resposta_(minhasComissoes_(quem));
    if (req.acao.indexOf('ml_') === 0) return resposta_(ml_(req));
    if (req.acao === 'vendas_listar' || req.acao === 'vendas_lancar' || req.acao === 'pecas_listar') return resposta_(vendas_(req, quem));
    var sh = SpreadsheetApp.getActive().getSheetByName(ABA);
    if (!sh) return resposta_({ ok: false, erro: 'aba "' + ABA + '" não encontrada' });
    if (req.acao === 'reservar') return resposta_(reservar_(sh, req));
    if (req.acao === 'fechar') return resposta_(fechar_(sh, req, quem));
    if (req.acao === 'existe') return resposta_(existe_(sh, req));
    return resposta_({ ok: false, erro: 'ação desconhecida' });
  } catch (err) {
    return resposta_({ ok: false, erro: String(err) });
  } finally {
    try { lock.releaseLock(); } catch (x) {}
  }
}

function dados_(sh) {
  var n = sh.getLastRow();
  if (n < 1) return [];
  return sh.getRange(1, 1, n, LARGURA).getDisplayValues();
}

function vazia_(linha) {
  for (var c = 0; c < LARGURA; c++) {
    if (c === 2) continue; // C é fórmula
    if (String(linha[c]).trim() !== '') return false;
  }
  return true;
}

function reservar_(sh, req) {
  var vei = String(req.veiculo || '').trim();
  if (!/^V\d{3}$/.test(vei)) return { ok: false, erro: 'veiculo deve ser V00N' };
  var d = dados_(sh);
  var maior = 0, ultima = 0, re = new RegExp('^' + vei + '-(\\d+)$');
  for (var i = 0; i < d.length; i++) {
    var m = re.exec(String(d[i][0]).trim());
    if (m) maior = Math.max(maior, parseInt(m[1], 10));
    if (!vazia_(d[i])) ultima = i + 1; // linha da planilha (base 1)
  }
  var codigo = vei + '-' + ('000' + (maior + 1)).slice(-3);
  for (var j = 0; j < d.length; j++) { // o novo não pode aparecer em nenhuma célula
    for (var c = 0; c < LARGURA; c++) if (String(d[j][c]).indexOf(codigo) >= 0) return { ok: false, erro: 'código ' + codigo + ' já aparece na planilha (linha ' + (j + 1) + ')' };
  }
  var alvo = ultima + 1;
  var vals = sh.getRange(alvo, 1, 1, LARGURA).getDisplayValues()[0];
  if (!vazia_(vals)) return { ok: false, erro: 'linha ' + alvo + ' não está vazia' };
  var hoje = Utilities.formatDate(new Date(), Session.getScriptTimeZone(), 'dd/MM/yyyy');
  sh.getRange(alvo, COL.codigo).setValue(codigo);
  sh.getRange(alvo, COL.veiculo).setValue(vei);
  sh.getRange(alvo, COL.peca).setValue(req.peca || '');
  if (req.categoria) sh.getRange(alvo, COL.categoria).setValue(req.categoria);
  if (req.estado) sh.getRange(alvo, COL.estado).setValue(req.estado);
  if (req.localizacao) sh.getRange(alvo, COL.localizacao).setValue(req.localizacao);
  sh.getRange(alvo, COL.data).setValue(hoje);
  SpreadsheetApp.flush();
  var rel = sh.getRange(alvo, 1, 1, LARGURA).getDisplayValues()[0];
  return { ok: true, codigo: codigo, linha: alvo, linha_acima: alvo > 1 ? sh.getRange(alvo - 1, 1, 1, 1).getDisplayValue() : '', gravado: rel };
}

function achar_(sh, codigo) {
  var d = dados_(sh), achadas = [];
  for (var i = 0; i < d.length; i++) if (String(d[i][0]).trim() === codigo) achadas.push(i + 1);
  return achadas;
}

function existe_(sh, req) {
  var a = achar_(sh, String(req.codigo || '').trim());
  return { ok: true, linhas: a };
}

function fechar_(sh, req, quem) {
  var codigo = String(req.codigo || '').trim();
  var a = achar_(sh, codigo);
  if (a.length !== 1) return { ok: false, erro: 'esperava 1 linha com ' + codigo + ', achei ' + a.length };
  var l = a[0];
  // Sócio pode registrar outra pessoa (--cadastrado-por); vendedor é sempre ele mesmo.
  var nome = quem.papel === 'vendedor' ? quem.nome : String(req.cadastrado_por || quem.nome).trim();
  var atual = String(sh.getRange(l, COL.cadastrado).getValue()).trim();
  if (quem.papel === 'vendedor' && atual && atual !== quem.nome) {
    return { ok: false, erro: codigo + ' foi cadastrada por ' + atual + '; só um sócio pode alterar' };
  }
  if (req.peca) sh.getRange(l, COL.peca).setValue(req.peca);
  if (req.preco !== undefined && req.preco !== null && req.preco !== '') sh.getRange(l, COL.preco).setValue(Number(req.preco));
  if (req.link) sh.getRange(l, COL.link).setValue(req.link);
  if (req.categoria) sh.getRange(l, COL.categoria).setValue(req.categoria);
  if (req.estado) sh.getRange(l, COL.estado).setValue(req.estado);
  if (req.localizacao) sh.getRange(l, COL.localizacao).setValue(req.localizacao);
  if (nome && req.link && atual === '') sh.getRange(l, COL.cadastrado).setValue(nome);
  SpreadsheetApp.flush();
  return { ok: true, codigo: codigo, linha: l, gravado: sh.getRange(l, 1, 1, LARGURA).getDisplayValues()[0],
           cadastrado_por: sh.getRange(l, COL.cadastrado).getDisplayValue() };
}

// ---------- Vendas (skill lancar-vendas-ml) ----------
// Vendas: A Data | B Código | C Peça (auto) | D ID Veículo (auto) | E Canal | F Cliente | G Recebido por |
//         H Valor | I Taxa manual | J Taxa do canal (auto) | K Frete | L Devolvida | M Data dev. | N Custo dev. |
//         O Líquido (auto) | P Observações | Q Vendedor | R Comissão (auto). Dados a partir da linha 5.
function vendas_(req, quem) {
  var ss = SpreadsheetApp.getActive();
  var pc = ss.getSheetByName(ABA);
  if (req.acao === 'pecas_listar') {
    var d = dados_(pc), pecas = [];
    for (var i = 4; i < d.length; i++) {
      if (String(d[i][0]).trim()) pecas.push({ linha: i + 1, codigo: d[i][0], veiculo: d[i][2], peca: d[i][3], link: d[i][10] });
    }
    return { ok: true, pecas: pecas };
  }
  var v = ss.getSheetByName(VENDAS);
  if (!v) return { ok: false, erro: 'aba "' + VENDAS + '" não encontrada' };
  var n = Math.max(v.getLastRow() - 4, 0);
  var linhas = n ? v.getRange(5, 1, n, 18).getDisplayValues() : [];
  function obj(r, num) {
    return { linha: num, data: r[0], codigo: r[1], peca: r[2], veiculo: r[3], canal: r[4], cliente: r[5],
      recebido_por: r[6], valor: r[7], taxa_manual: r[8], taxa_canal: r[9], frete: r[10], devolvida: r[11],
      data_devolucao: r[12], custo_devolucao: r[13], liquido: r[14], obs: r[15], vendedor: r[16], comissao: r[17] };
  }
  if (req.acao === 'vendas_listar') {
    var out = [];
    for (var j = 0; j < linhas.length; j++) if (linhas[j][0] || linhas[j][1]) out.push(obj(linhas[j], j + 5));
    return { ok: true, vendas: out };
  }
  // vendas_lancar
  var novas = req.linhas || [];
  if (!novas.length) return { ok: false, erro: 'nenhuma linha para lançar' };
  var ja = {}, existe = {}, vistos = {};
  linhas.forEach(function (r) { if (String(r[1]).trim()) ja[String(r[1]).trim()] = true; });
  dados_(pc).forEach(function (r) { if (String(r[0]).trim()) existe[String(r[0]).trim()] = true; });
  for (var k = 0; k < novas.length; k++) {
    var x = novas[k], c = String(x.codigo || '').trim();
    if (!/^V\d{3}-\d{3}$/.test(c)) return { ok: false, erro: 'código inválido: "' + c + '"' };
    if (!existe[c]) return { ok: false, erro: c + ' não existe na aba Peças' };
    if (ja[c]) return { ok: false, erro: c + ' já está lançado na aba Vendas' };
    if (vistos[c]) return { ok: false, erro: c + ' repetido no pedido' };
    vistos[c] = true;
    if (!/^\d{2}\/\d{2}\/\d{4}$/.test(String(x.data || ''))) return { ok: false, erro: 'data inválida em ' + c + ' (use dd/mm/aaaa)' };
    if (!(Number(x.valor) > 0)) return { ok: false, erro: 'valor inválido em ' + c };
    if (!x.canal || !x.recebido_por) return { ok: false, erro: 'faltou canal ou recebido_por em ' + c };
    if (quem.papel === 'vendedor' && x.vendedor && String(x.vendedor).trim() !== quem.nome) {
      return { ok: false, erro: 'vendedor só lança venda com vendedor = ele mesmo (' + quem.nome + ')' };
    }
  }
  var ultima = 0; // última linha (índice) com dado em A, B, E, F, G ou H
  for (var u = 0; u < linhas.length; u++) {
    var r = linhas[u];
    if (r[0] || r[1] || r[4] || r[5] || r[6] || r[7]) ultima = u + 1;
  }
  var ini = 5 + ultima, gravadas = [];
  for (var m = 0; m < novas.length; m++) {
    var y = novas[m], row = ini + m;
    v.getRange(row, 1).setValue(String(y.data));
    v.getRange(row, 2).setValue(String(y.codigo).trim());
    v.getRange(row, 5).setValue(String(y.canal));
    v.getRange(row, 6).setValue(String(y.cliente || ''));
    v.getRange(row, 7).setValue(String(y.recebido_por));
    v.getRange(row, 8).setValue(Number(y.valor));
    if (Number(y.taxa) > 0) v.getRange(row, 9).setValue(Number(y.taxa));
    if (Number(y.frete) > 0) v.getRange(row, 11).setValue(Number(y.frete));
    if (y.obs) v.getRange(row, 16).setValue(String(y.obs));
    var vendedor = quem.papel === 'vendedor' ? quem.nome : String(y.vendedor || '').trim();
    if (vendedor) v.getRange(row, 17).setValue(vendedor);
  }
  SpreadsheetApp.flush();
  var rel = v.getRange(ini, 1, novas.length, 18).getDisplayValues();
  for (var g = 0; g < rel.length; g++) gravadas.push(obj(rel[g], ini + g));
  return { ok: true, gravadas: gravadas };
}

// ---------- Comissões (skill lancar-vendas-ml / minhas_comissoes) ----------
// Lê a aba "Comissões" (montada por montarAbaComissoes() em PainelPecasML.gs) e devolve só a
// coluna de quem perguntou, nunca a de outro vendedor.
function minhasComissoes_(quem) {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName('Comissões');
  if (!sh) return { ok: false, erro: 'aba "Comissões" não encontrada' };
  var largura = sh.getLastColumn();
  var header4 = sh.getRange(4, 1, 1, largura).getValues()[0];
  var baseCol = -1;
  for (var c = 0; c < largura; c++) {
    if (String(header4[c]).trim() === quem.nome) { baseCol = c + 1; break; }
  }
  if (baseCol < 0) return { ok: true, comissoes: [], aviso: 'sem comissão > 0% cadastrada em Config!Vendedores' };
  var n = 36; // linhas 6..41
  var meses = sh.getRange(6, 1, n, 1).getDisplayValues();
  var valores = sh.getRange(6, baseCol, n, 3).getValues(); // Comissão, Estorno, Pago
  var out = [];
  for (var i = 0; i < n; i++) {
    if (!meses[i][0]) continue;
    out.push({ mes: meses[i][0], comissao: Number(valores[i][0]) || 0, estorno: Number(valores[i][1]) || 0, pago: !!valores[i][2] });
  }
  return { ok: true, nome: quem.nome, comissoes: out };
}

// ---------- Token do Mercado Livre (skill publicar-anuncio-ml) ----------
function ml_(req) {
  var props = PropertiesService.getScriptProperties();
  var P = props.getProperties();
  if (req.acao === 'ml_token') return mlToken_(props, P);
  if (req.acao === 'ml_configurar') {
    // Migração a partir de um PC: recebe credenciais + refresh token e já renova (prova que valem).
    var cid = String(req.client_id || '').trim(), sec = String(req.client_secret || '').trim();
    var red = String(req.redirect_uri || '').trim(), ref = String(req.refresh_token || '').trim();
    if (!cid || !sec || !ref || red.indexOf('https://') !== 0) return { ok: false, erro: 'faltou client_id, client_secret, refresh_token ou redirect_uri https' };
    var r = mlOauth_({ grant_type: 'refresh_token', client_id: cid, client_secret: sec, refresh_token: ref });
    if (!r.ok) return r;
    props.setProperties({ ML_CLIENT_ID: cid, ML_CLIENT_SECRET: sec, ML_REDIRECT_URI: red });
    mlGuardar_(props, r.t);
    return { ok: true, configurado: true, user_id: r.t.user_id };
  }
  if (!P.ML_CLIENT_ID || !P.ML_REDIRECT_URI) return { ok: false, erro: 'ML não configurado na planilha (rodar ml_api.py migrar-token no PC que já tem o token)' };
  if (req.acao === 'ml_auth_url') {
    var estado = Utilities.getUuid();
    props.setProperty('ML_STATE', estado);
    return { ok: true, url: ML_AUTH + '?response_type=code&client_id=' + encodeURIComponent(P.ML_CLIENT_ID) +
             '&redirect_uri=' + encodeURIComponent(P.ML_REDIRECT_URI) + '&state=' + encodeURIComponent(estado) };
  }
  if (req.acao === 'ml_auth_code') {
    if (!P.ML_STATE || req.state !== P.ML_STATE) return { ok: false, erro: 'state ausente ou diferente (rodar auth-url de novo)' };
    var x = mlOauth_({ grant_type: 'authorization_code', client_id: P.ML_CLIENT_ID, client_secret: P.ML_CLIENT_SECRET,
                       code: String(req.code || ''), redirect_uri: P.ML_REDIRECT_URI });
    if (!x.ok) return x;
    props.deleteProperty('ML_STATE');
    mlGuardar_(props, x.t);
    return { ok: true, autorizado: true, user_id: x.t.user_id };
  }
  return { ok: false, erro: 'ação desconhecida' };
}

function mlToken_(props, P) {
  if (!P.ML_REFRESH_TOKEN || !P.ML_CLIENT_SECRET) return { ok: false, erro: 'ML não configurado na planilha (rodar ml_api.py migrar-token no PC que já tem o token)' };
  var agora = Math.floor(Date.now() / 1000);
  var expira = Number(P.ML_EXPIRA_EM || 0);
  if (P.ML_ACCESS_TOKEN && expira - agora > 600) {
    return { ok: true, access_token: P.ML_ACCESS_TOKEN, expira_em: expira, user_id: Number(P.ML_USER_ID) || null };
  }
  var r = mlOauth_({ grant_type: 'refresh_token', client_id: P.ML_CLIENT_ID, client_secret: P.ML_CLIENT_SECRET, refresh_token: P.ML_REFRESH_TOKEN });
  if (!r.ok) return r;
  var g = mlGuardar_(props, r.t);
  return { ok: true, access_token: g.ML_ACCESS_TOKEN, expira_em: Number(g.ML_EXPIRA_EM), user_id: r.t.user_id || null, renovado: true };
}

function mlOauth_(corpo) {
  var resp = UrlFetchApp.fetch(ML_API + '/oauth/token', { method: 'post', payload: corpo, muteHttpExceptions: true,
                                                          headers: { Accept: 'application/json' } });
  var cod = resp.getResponseCode(), txt = resp.getContentText();
  if (cod !== 200) {
    var msg = txt;
    try { var j = JSON.parse(txt); msg = (j.error || '') + ' ' + (j.message || ''); } catch (e) {}
    return { ok: false, erro: 'ML recusou o token (HTTP ' + cod + '): ' + String(msg).slice(0, 200) };
  }
  var t = JSON.parse(txt);
  if (!t.access_token || !t.refresh_token) return { ok: false, erro: 'resposta do ML sem access/refresh token' };
  return { ok: true, t: t };
}

function mlGuardar_(props, t) {
  var g = {
    ML_ACCESS_TOKEN: t.access_token,
    ML_REFRESH_TOKEN: t.refresh_token, // de uso único: o novo substitui o anterior
    ML_EXPIRA_EM: String(Math.floor(Date.now() / 1000) + Number(t.expires_in || 21600)),
    ML_USER_ID: String(t.user_id || '')
  };
  props.setProperties(g);
  return g;
}

/** Rodar UMA vez pelo editor (Executar) para o Google liberar o acesso à internet (UrlFetchApp). */
function autorizar() {
  var r = UrlFetchApp.fetch(ML_API + '/sites/MLB', { muteHttpExceptions: true });
  Logger.log('ML respondeu HTTP ' + r.getResponseCode());
}
