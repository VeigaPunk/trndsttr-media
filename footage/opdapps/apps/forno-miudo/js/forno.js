/* Forno Miúdo — motor comum: idioma, fornadas de 20 em 20 minutos,
   lugares, pedidos que nunca somem nem duplicam. */
window.FM = window.FM || {};

(function () {
  'use strict';

  const CHAVE = 'forno-miudo.v1';
  const PASSO = 20 * 60 * 1000;       // uma fornada a cada 20 minutos
  const ANTECEDENCIA = 45 * 1000;     // a fornada precisa estar a pelo menos 45 s
  const LUGARES = 6;

  /* ───────── utilidades ───────── */
  const pad = (n) => (n < 10 ? '0' + n : '' + n);

  function semente(str) {
    let h = 2166136261;
    for (let i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }
  function rndDe(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function novoId() {
    return 'p' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
  }
  function escapar(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  /* ───────── estado ───────── */
  let estado = null;
  const ouvintes = [];

  function carrinhoNovo() {
    return { id: novoId(), itens: [] };
  }
  function padrao() {
    const idiomaNavegador = (navigator.language || 'pt').toLowerCase().indexOf('pt') === 0 ? 'pt' : 'en';
    return {
      v: 1,
      lang: idiomaNavegador,
      carrinho: carrinhoNovo(),
      fornada: null,
      pedidos: [],
      aviso: null
    };
  }

  function carregar() {
    let cru = null;
    try {
      cru = localStorage.getItem(CHAVE);
    } catch (e) {
      cru = null;
    }
    if (!cru) return padrao();
    try {
      const d = JSON.parse(cru);
      const base = padrao();
      const dados = {
        v: 1,
        lang: FM.idiomas.indexOf(d.lang) >= 0 ? d.lang : base.lang,
        carrinho: d.carrinho && Array.isArray(d.carrinho.itens) && d.carrinho.id ? d.carrinho : base.carrinho,
        fornada: typeof d.fornada === 'number' ? d.fornada : null,
        pedidos: Array.isArray(d.pedidos) ? d.pedidos.filter((p) => p && p.id && p.fornada && Array.isArray(p.itens)) : [],
        aviso: d.aviso || null
      };
      // itens só valem se o prato ainda existe no cardápio
      dados.carrinho.itens = dados.carrinho.itens.filter((it) => pratoDe(it.pratoId));
      dados.pedidos.forEach((p) => {
        p.itens = p.itens.filter((it) => pratoDe(it.pratoId));
      });
      dados.pedidos = dados.pedidos.filter((p) => p.itens.length > 0);
      return dados;
    } catch (e) {
      return padrao();
    }
  }

  function estadoAtual() {
    if (!estado) estado = carregar();
    return estado;
  }

  function salvar() {
    try {
      localStorage.setItem(CHAVE, JSON.stringify(estadoAtual()));
    } catch (e) {
      /* sem espaço ou sem localStorage: o app continua funcionando nesta sessão */
    }
  }

  function avisar() {
    ouvintes.forEach((fn) => {
      try { fn(estadoAtual()); } catch (e) { console.error(e); }
    });
  }

  function mutar(fn) {
    fn(estadoAtual());
    salvar();
    avisar();
  }

  /* ───────── idioma ───────── */
  function idioma() {
    return estadoAtual().lang;
  }
  function t(chave, vars) {
    const o = FM.ui[chave];
    let s = o ? o[idioma()] || o.pt : chave;
    if (vars) {
      Object.keys(vars).forEach((k) => {
        s = s.split('{' + k + '}').join(vars[k]);
      });
    }
    return s;
  }
  function L(obj) {
    if (!obj) return '';
    return obj[idioma()] !== undefined ? obj[idioma()] : obj.pt;
  }

  function traducaoEstatica(raiz) {
    const doc = raiz || document;
    doc.querySelectorAll('[data-i18n]').forEach((n) => {
      n.textContent = t(n.getAttribute('data-i18n'));
    });
    doc.querySelectorAll('[data-i18n-aria]').forEach((n) => {
      n.setAttribute('aria-label', t(n.getAttribute('data-i18n-aria')));
    });
    doc.querySelectorAll('[data-i18n-ph]').forEach((n) => {
      n.setAttribute('placeholder', t(n.getAttribute('data-i18n-ph')));
    });
    const tit = document.querySelector('title[data-i18n]');
    if (tit) document.title = t(tit.getAttribute('data-i18n'));
    document.documentElement.lang = idioma() === 'pt' ? 'pt-BR' : 'en';
    document.querySelectorAll('[data-idioma-rotulo]').forEach((n) => {
      n.setAttribute('title', t('idioma'));
    });
  }

  function trocarIdioma() {
    mutar((s) => {
      s.lang = s.lang === 'pt' ? 'en' : 'pt';
    });
    traducaoEstatica();
  }

  /* ───────── dinheiro, horas ───────── */
  function reais(n) {
    const s = Number(n).toFixed(2);
    return 'R$ ' + (idioma() === 'pt' ? s.replace('.', ',') : s);
  }
  function hora(ts) {
    const d = new Date(ts);
    return pad(d.getHours()) + ':' + pad(d.getMinutes());
  }
  function mmss(ms) {
    const s = Math.max(0, Math.floor(ms / 1000));
    return pad(Math.floor(s / 60)) + ':' + pad(s % 60);
  }

  /* ───────── o forno ───────── */
  function pratoDe(id) {
    for (let i = 0; i < FM.pratos.length; i++) if (FM.pratos[i].id === id) return FM.pratos[i];
    return null;
  }
  function variacaoDe(prato, varId) {
    if (!prato || !prato.vars || !prato.vars.length) return null;
    for (let i = 0; i < prato.vars.length; i++) if (prato.vars[i].id === varId) return prato.vars[i];
    return prato.vars[0];
  }

  function fornadaBase(ts) {
    const d = new Date(ts);
    d.setSeconds(0, 0);
    d.setMinutes(Math.floor(d.getMinutes() / 20) * 20);
    return d.getTime();
  }
  function proximasFornadas(agora, quantas) {
    const saida = [];
    let t0 = fornadaBase(agora) + PASSO;
    let guarda = 0;
    while (saida.length < (quantas || 4) && guarda++ < 40) {
      if (t0 - agora >= ANTECEDENCIA) saida.push(t0);
      t0 += PASSO;
    }
    return saida;
  }

  /* gente da casa que já pôs prato numa fornada — sempre igual para a mesma fornada */
  const cacheOutros = {};
  function outrosDaFornada(fornada) {
    if (cacheOutros[fornada]) return cacheOutros[fornada];
    const rnd = rndDe(semente('forno-' + fornada));
    const quantos = 1 + Math.floor(rnd() * 6); // 1 a 6: às vezes a fornada enche
    const horas = [];
    for (let i = 0; i < quantos; i++) {
      const frac = ((i + 1) / (quantos + 1)) * (0.55 + rnd() * 0.45);
      horas.push(Math.round(fornada - PASSO + frac * PASSO));
    }
    horas.sort((a, b) => a - b);
    cacheOutros[fornada] = horas;
    return horas;
  }
  function outrosRevelados(fornada, agora) {
    return outrosDaFornada(fornada).filter((ts) => ts <= agora).length;
  }

  /* lugares meus já confirmados numa fornada */
  function meusConfirmados(fornada) {
    return estadoAtual().pedidos
      .filter((p) => p.fornada === fornada)
      .reduce((s, p) => s + p.itens.length, 0);
  }

  /* lugares livres numa fornada, sem contar o carrinho aberto */
  function livresPara(fornada, agora) {
    return Math.max(0, LUGARES - outrosRevelados(fornada, agora || Date.now()) - meusConfirmados(fornada));
  }

  /* os seis lugares desenhados: os meus primeiro, depois os ocupados, depois os livres */
  function lugaresDaFornada(fornada, agora) {
    const meus = meusConfirmados(fornada) + (estadoAtual().fornada === fornada ? estadoAtual().carrinho.itens.length : 0);
    const outros = outrosRevelados(fornada, agora || Date.now());
    const lista = [];
    for (let i = 0; i < LUGARES; i++) {
      if (i < meus) lista.push('meu');
      else if (i < meus + outros) lista.push('ocupado');
      else lista.push('livre');
    }
    return lista;
  }

  function precisaDe(precisa, agora) {
    const alvo = agora || Date.now();
    return proximasFornadas(alvo, 10).find((f) => livresPara(f, alvo) >= precisa) || null;
  }

  /* qual fornada está escolhida agora (ou null) */
  function fornadaValida(agora) {
    const s = estadoAtual();
    const precisa = s.carrinho.itens.length;
    const f = s.fornada;
    if (!f || precisa === 0) return null;
    if (f - agora < ANTECEDENCIA) return null;
    if (livresPara(f, agora) < precisa) return null;
    return f;
  }

  /* arruma a escolha: se a fornada encheu ou passou, pega a próxima que caiba */
  function ajustarFornada(agora) {
    const s = estadoAtual();
    const precisa = s.carrinho.itens.length;
    if (precisa === 0) {
      if (s.fornada !== null) mutar((x) => { x.fornada = null; });
      return;
    }
    const atual = fornadaValida(agora);
    if (atual) return;
    const anterior = s.fornada;
    const nova = precisaDe(precisa, agora);
    mutar((x) => {
      x.fornada = nova;
      if (anterior && nova && anterior !== nova && anterior < nova) {
        x.aviso = { tipo: 'remarcado', de: anterior, para: nova };
      }
    });
  }

  /* ───────── carrinho ───────── */
  function adicionar(pratoId, varId) {
    const prato = pratoDe(pratoId);
    if (!prato) return { ok: false, motivo: 'erro.semItens' };
    if (estadoAtual().carrinho.itens.length >= LUGARES) return { ok: false, motivo: 'erro.seis' };
    const variacao = variacaoDe(prato, varId);
    mutar((s) => {
      s.carrinho.itens.push({
        uid: novoId(),
        pratoId: pratoId,
        varId: variacao ? variacao.id : null
      });
      s.aviso = null;
    });
    ajustarFornada(Date.now());
    return { ok: true };
  }

  function remover(uid) {
    mutar((s) => {
      s.carrinho.itens = s.carrinho.itens.filter((it) => it.uid !== uid);
      if (s.carrinho.itens.length === 0) s.fornada = null;
    });
    ajustarFornada(Date.now());
  }

  function esvaziar() {
    mutar((s) => {
      s.carrinho = carrinhoNovo();
      s.fornada = null;
    });
  }

  function escolherFornada(ts) {
    const agora = Date.now();
    const precisa = estadoAtual().carrinho.itens.length;
    if (!ts || precisa === 0) return { ok: false, motivo: 'erro.semItens' };
    if (livresPara(ts, agora) < precisa) return { ok: false, motivo: 'erro.cheia' };
    mutar((s) => {
      s.fornada = ts;
      s.aviso = null;
    });
    return { ok: true };
  }

  function totalDoCarrinho() {
    return estadoAtual().carrinho.itens.reduce((soma, it) => {
      const prato = pratoDe(it.pratoId);
      if (!prato) return soma;
      const v = variacaoDe(prato, it.varId);
      return soma + prato.preco + (v ? v.mais : 0);
    }, 0);
  }

  function precoDoItem(it) {
    const prato = pratoDe(it.pratoId);
    if (!prato) return 0;
    const v = variacaoDe(prato, it.varId);
    return prato.preco + (v ? v.mais : 0);
  }

  /* ───────── confirmar: nunca duplica ───────── */
  let confirmando = false;
  function confirmar() {
    if (confirmando) return { ok: false, motivo: 'confirmar.ocupado' };
    const agora = Date.now();
    const s = estadoAtual();
    if (!s.carrinho.itens.length) return { ok: false, motivo: 'erro.semItens' };

    /* a mesma sacola nunca vira dois pedidos */
    const jaExiste = s.pedidos.find((p) => p.id === s.carrinho.id);
    if (jaExiste) {
      mutar((x) => {
        x.carrinho = carrinhoNovo();
        x.fornada = null;
      });
      return { ok: true, pedido: jaExiste, repetido: true };
    }

    const precisa = s.carrinho.itens.length;
    let fornada = fornadaValida(agora);
    let motivo = null;
    if (!fornada) {
      const nova = precisaDe(precisa, agora);
      if (!nova) return { ok: false, motivo: 'erro.semFornada' };
      motivo = s.fornada ? 'erro.cheia' : null;
      fornada = nova;
    }

    confirmando = true;
    const pedido = {
      id: s.carrinho.id,
      fornada: fornada,
      confirmadoEm: agora,
      itens: s.carrinho.itens.map((it) => ({ uid: it.uid, pratoId: it.pratoId, varId: it.varId }))
    };
    mutar((x) => {
      x.pedidos.push(pedido);
      x.carrinho = carrinhoNovo();
      x.fornada = null;
      x.aviso = null;
    });
    confirmando = false;
    return { ok: true, pedido: pedido, motivo: motivo };
  }

  /* ───────── acompanhar ───────── */
  /* etapas de um prato dentro da fornada: fila → forno → saindo → mesa */
  function etapaDoItem(pedido, indice, agora) {
    const T = pedido.fornada;
    const ordem = indiceNaFornada(pedido, indice);
    const saiEm = T + ordem * 30000;
    if (agora >= saiEm) return 'mesa';
    if (agora >= T - 40000) return 'saindo';
    if (agora >= T - 8 * 60000) return 'forno';
    return 'fila';
  }
  const ETAPAS = ['fila', 'forno', 'saindo', 'mesa'];

  function indiceNaFornada(pedido, indice) {
    /* posição do prato entre todos os pratos meus da mesma fornada */
    const s = estadoAtual();
    const iguais = s.pedidos.filter((p) => p.fornada === pedido.fornada);
    let n = 0;
    for (let i = 0; i < iguais.length; i++) {
      if (iguais[i].id === pedido.id) break;
      n += iguais[i].itens.length;
    }
    return n + indice;
  }

  /* pedidos agrupados por fornada, do mais próximo para o mais antigo */
  function fornadasComPedidos() {
    const s = estadoAtual();
    const mapa = {};
    s.pedidos.forEach((p) => {
      if (!mapa[p.fornada]) mapa[p.fornada] = { fornada: p.fornada, pedidos: [], itens: [] };
      mapa[p.fornada].pedidos.push(p);
      p.itens.forEach((it, i) => mapa[p.fornada].itens.push({ pedido: p, item: it, indice: i }));
    });
    return Object.keys(mapa)
      .map((k) => mapa[k])
      .sort((a, b) => b.fornada - a.fornada);
  }

  /* uma fornada está "servida" quando todos os pratos já saíram, com folga */
  function fornadaServida(fornada, agora) {
    return (agora || Date.now()) > fornada + 6 * 60000;
  }

  function apagarServidos() {
    const agora = Date.now();
    mutar((s) => {
      s.pedidos = s.pedidos.filter((p) => !fornadaServida(p.fornada, agora));
    });
  }

  /* ───────── relógio ───────── */
  const tiques = [];
  let relogio = null;
  function aoTicar(fn) {
    tiques.push(fn);
    if (!relogio) {
      relogio = setInterval(() => {
        const agora = Date.now();
        tiques.forEach((f) => {
          try { f(agora); } catch (e) { console.error(e); }
        });
      }, 1000);
    }
  }

  FM.ferramentas = {
    escapar: escapar,
    semente: semente
  };

  FM.forno = {
    LUGARES: LUGARES,
    PASSO: PASSO,
    pratoDe: pratoDe,
    variacaoDe: variacaoDe,
    fornadaBase: fornadaBase,
    proximasFornadas: proximasFornadas,
    outrosRevelados: outrosRevelados,
    meusConfirmados: meusConfirmados,
    livresPara: livresPara,
    lugaresDaFornada: lugaresDaFornada,
    precisaDe: precisaDe,
    fornadaValida: fornadaValida,
    ajustarFornada: ajustarFornada,
    fornoDaVez: function (agora) {
      const lista = proximasFornadas(agora || Date.now(), 1);
      return lista[0] || null;
    }
  };

  FM.dados = {
    estado: estadoAtual,
    salvar: salvar,
    aoMudar: function (fn) { ouvintes.push(fn); },
    idioma: idioma,
    trocarIdioma: trocarIdioma,
    t: t,
    L: L,
    reais: reais,
    hora: hora,
    mmss: mmss,
    traducaoEstatica: traducaoEstatica,
    carrinho: function () { return estadoAtual().carrinho; },
    pedidos: function () { return estadoAtual().pedidos; },
    aviso: function () { return estadoAtual().aviso; },
    limparAviso: function () { mutar((s) => { s.aviso = null; }); },
    fornadaEscolhida: function () { return estadoAtual().fornada; },
    adicionar: adicionar,
    remover: remover,
    esvaziar: esvaziar,
    escolherFornada: escolherFornada,
    confirmar: confirmar,
    totalDoCarrinho: totalDoCarrinho,
    precoDoItem: precoDoItem,
    etapaDoItem: etapaDoItem,
    indiceNaFornada: indiceNaFornada,
    ETAPAS: ETAPAS,
    fornadasComPedidos: fornadasComPedidos,
    fornadaServida: fornadaServida,
    apagarServidos: apagarServidos,
    aoTicar: aoTicar
  };
})();
