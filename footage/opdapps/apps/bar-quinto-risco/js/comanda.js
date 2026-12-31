/* =========================================================
   Bar Quinto Risco — comanda (regras, sem tela)
   Cada unidade pedida é um risco. A comanda inteira vive em
   um objeto salvo no localStorage, então recarregar a página
   devolve exatamente a mesma mesa — sem duplicar nada.
   ========================================================= */
(function (raiz) {
  'use strict';

  var CHAVE = 'quinto-risco-comanda-v1';
  var MAX_PESSOAS = 8;
  var MAX_RODADA = 20;

  function agora() { return Date.now(); }

  function nova(mesa) {
    return {
      v: 1,
      mesa: String(mesa),
      estado: 'aberta',
      criadaEm: agora(),
      pessoas: [],
      itens: [],
      ultimaRodada: null,
      prox: 1,
      euId: null,
      modo: 'cada',
      gorjeta: false
    };
  }

  function normalizar(s) {
    if (!s || typeof s !== 'object' || !s.mesa) return null;
    s.mesa = String(s.mesa);
    s.pessoas = Array.isArray(s.pessoas)
      ? s.pessoas.filter(function (p) { return p && p.id && p.nome; })
      : [];
    s.itens = Array.isArray(s.itens)
      ? s.itens.filter(function (i) { return i && i.uid && i.itemId && i.pessoaId; })
      : [];
    s.prox = (typeof s.prox === 'number' && isFinite(s.prox)) ? s.prox : 1;
    s.estado = s.estado === 'fechada' ? 'fechada' : 'aberta';
    s.modo = s.modo === 'igual' ? 'igual' : 'cada';
    s.gorjeta = !!s.gorjeta;
    if (!s.euId || !s.pessoas.some(function (p) { return p.id === s.euId; })) {
      s.euId = s.pessoas[0] ? s.pessoas[0].id : null;
    }
    if (!s.criadaEm) s.criadaEm = agora();
    if (s.ultimaRodada && (!s.ultimaRodada.itemId || !s.ultimaRodada.qtd)) s.ultimaRodada = null;
    return s;
  }

  /* ---------- armazenamento ---------- */
  function carregar() {
    try {
      var bruto = raiz.localStorage.getItem(CHAVE);
      if (!bruto) return null;
      return normalizar(JSON.parse(bruto));
    } catch (e) {
      return null;
    }
  }

  function salvar(s) {
    try {
      raiz.localStorage.setItem(CHAVE, JSON.stringify(s));
      return true;
    } catch (e) {
      return false;
    }
  }

  function apagar() {
    try { raiz.localStorage.removeItem(CHAVE); } catch (e) { /* ignora */ }
  }

  /* ---------- pessoas ---------- */
  function addPessoa(s, nome) {
    nome = String(nome == null ? '' : nome).trim().replace(/\s+/g, ' ').slice(0, 24);
    if (!nome) return { ok: false, motivo: 'sem-nome' };
    if (s.pessoas.length >= MAX_PESSOAS) return { ok: false, motivo: 'limite' };
    var p = { id: 'p' + (s.prox++), nome: nome };
    s.pessoas.push(p);
    return { ok: true, pessoa: p };
  }

  function removerPessoa(s, id) {
    var existe = s.pessoas.some(function (p) { return p.id === id; });
    if (!existe) return { ok: false, motivo: 'nao-existe' };
    if (s.pessoas.length <= 1) return { ok: false, motivo: 'ultima' };
    var quantos = s.itens.filter(function (i) { return i.pessoaId === id; }).length;
    if (quantos > 0) return { ok: false, motivo: 'tem-itens', quantos: quantos };
    var nome = s.pessoas.filter(function (p) { return p.id === id; })[0].nome;
    s.pessoas = s.pessoas.filter(function (p) { return p.id !== id; });
    if (s.euId === id) s.euId = s.pessoas[0].id;
    if (s.ultimaRodada && s.ultimaRodada.pessoaId === id) {
      s.ultimaRodada = { itemId: s.ultimaRodada.itemId, pessoaId: s.pessoas[0].id, qtd: s.ultimaRodada.qtd };
    }
    return { ok: true, nome: nome };
  }

  /* ---------- rodadas ---------- */
  function addRodada(s, dados) {
    var qtd = Math.max(1, Math.min(MAX_RODADA, parseInt(dados.qtd, 10) || 1));
    var pessoa = s.pessoas.filter(function (p) { return p.id === dados.pessoaId; })[0] || s.pessoas[0];
    if (!pessoa) return null;
    var i;
    for (i = 0; i < qtd; i++) {
      s.itens.push({ uid: 'i' + (s.prox++), itemId: dados.itemId, pessoaId: pessoa.id, quando: agora() });
    }
    s.ultimaRodada = { itemId: dados.itemId, pessoaId: pessoa.id, qtd: qtd };
    s.estado = 'aberta';
    return s.ultimaRodada;
  }

  function repetirUltima(s) {
    if (!s.ultimaRodada) return null;
    var r = s.ultimaRodada;
    var pessoa = s.pessoas.filter(function (p) { return p.id === r.pessoaId; })[0] || s.pessoas[0];
    if (!pessoa) return null;
    var i;
    for (i = 0; i < r.qtd; i++) {
      s.itens.push({ uid: 'i' + (s.prox++), itemId: r.itemId, pessoaId: pessoa.id, quando: agora() });
    }
    s.ultimaRodada = { itemId: r.itemId, pessoaId: pessoa.id, qtd: r.qtd };
    s.estado = 'aberta';
    return s.ultimaRodada;
  }

  function removerUm(s, uid) {
    for (var i = 0; i < s.itens.length; i++) {
      if (s.itens[i].uid === uid) {
        var tirado = s.itens.splice(i, 1)[0];
        return tirado;
      }
    }
    return null;
  }

  /* ---------- contas ---------- */
  function resumo(s, D) {
    var pessoas = s.pessoas.map(function (p) {
      return { id: p.id, nome: p.nome, linhas: [], subtotal: 0, riscos: 0 };
    });
    var mapa = {};
    pessoas.forEach(function (p) { mapa[p.id] = p; });

    var porLinha = {};
    s.itens.forEach(function (it) {
      var alvo = mapa[it.pessoaId];
      var item = D.item(it.itemId);
      if (!alvo || !item) return;
      alvo.riscos += 1;
      alvo.subtotal += item.preco;
      var chave = it.pessoaId + '|' + it.itemId;
      if (!porLinha[chave]) {
        porLinha[chave] = { itemId: it.itemId, qtd: 0, subtotal: 0, uids: [] };
        alvo.linhas.push(porLinha[chave]);
      }
      porLinha[chave].qtd += 1;
      porLinha[chave].subtotal += item.preco;
      porLinha[chave].uids.push(it.uid);
    });

    var total = 0, riscos = 0;
    pessoas.forEach(function (p) { total += p.subtotal; riscos += p.riscos; });
    return { pessoas: pessoas, total: total, riscos: riscos };
  }

  /* Reparte "valor" (centavos) em partes inteiras que somam exatamente "valor". */
  function distribuir(valor, pesos) {
    var n = pesos.length;
    if (!n) return [];
    if (!valor) return pesos.map(function () { return 0; });

    var soma = pesos.reduce(function (a, b) { return a + b; }, 0);
    var iguais = pesos.map(function () { return 1; });

    if (!soma) {
      pesos = iguais;
      soma = n;
    }

    var exatos = pesos.map(function (p) { return valor * p / soma; });
    var pisos = exatos.map(function (v) { return Math.floor(v); });
    var sobra = valor - pisos.reduce(function (a, b) { return a + b; }, 0);

    var ordem = exatos.map(function (v, i) { return { i: i, fracao: v - Math.floor(v) }; })
      .sort(function (a, b) { return b.fracao - a.fracao || a.i - b.i; });

    for (var k = 0; k < sobra; k++) pisos[ordem[k % n].i] += 1;
    return pisos;
  }

  function fechamento(s, D) {
    var r = resumo(s, D);
    var gorjetaValor = s.gorjeta ? Math.round(r.total * 0.10) : 0;
    var total = r.total + gorjetaValor;
    var valores;

    if (s.modo === 'igual') {
      valores = distribuir(total, r.pessoas.map(function () { return 1; }));
    } else {
      var partes = distribuir(gorjetaValor, r.pessoas.map(function (p) { return p.subtotal; }));
      valores = r.pessoas.map(function (p, i) { return p.subtotal + (partes[i] || 0); });
    }

    return {
      modo: s.modo,
      gorjeta: s.gorjeta,
      subtotal: r.total,
      gorjetaValor: gorjetaValor,
      total: total,
      linhas: r.pessoas.map(function (p, i) {
        return {
          id: p.id,
          nome: p.nome,
          subtotal: p.subtotal,
          riscos: p.riscos,
          valor: valores[i] || 0
        };
      })
    };
  }

  var API = {
    CHAVE: CHAVE,
    MAX_PESSOAS: MAX_PESSOAS,
    nova: nova,
    normalizar: normalizar,
    carregar: carregar,
    salvar: salvar,
    apagar: apagar,
    addPessoa: addPessoa,
    removerPessoa: removerPessoa,
    addRodada: addRodada,
    repetirUltima: repetirUltima,
    removerUm: removerUm,
    resumo: resumo,
    distribuir: distribuir,
    fechamento: fechamento
  };

  raiz.QR_COMANDA = API;
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
})(typeof window !== 'undefined' ? window : globalThis);
