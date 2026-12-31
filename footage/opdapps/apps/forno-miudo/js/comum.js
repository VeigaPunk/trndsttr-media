/* Forno Miúdo — núcleo compartilhado: idioma, armazenamento local, formatação e o motor das fornadas.
   Site e app usam exatamente este mesmo cálculo de lugares livres. */

(function () {
  'use strict';

  const K = { idioma: 'fm.idioma', pedido: 'fm.pedido', rascunho: 'fm.rascunho' };
  const memoria = {};

  function ler(chave, padrao) {
    try {
      const bruto = localStorage.getItem(chave);
      if (bruto === null) return (chave in memoria) ? memoria[chave] : padrao;
      return JSON.parse(bruto);
    } catch (e) {
      return (chave in memoria) ? memoria[chave] : padrao;
    }
  }

  function gravar(chave, valor) {
    memoria[chave] = valor;
    try { localStorage.setItem(chave, JSON.stringify(valor)); } catch (e) { /* modo privado: memória */ }
  }

  function apagar(chave) {
    delete memoria[chave];
    try { localStorage.removeItem(chave); } catch (e) { /* nada a fazer */ }
  }

  const FM = {};
  FM.CHAVES = K;
  FM.ler = ler;
  FM.gravar = gravar;
  FM.apagar = apagar;

  function idiomaDoAparelho() {
    try {
      const lista = (navigator && navigator.languages && navigator.languages.length) ? navigator.languages : [navigator.language || 'en'];
      const primeiro = String(lista[0] || 'en').toLowerCase();
      return primeiro.indexOf('pt') === 0 ? 'pt' : 'en';
    } catch (e) { return 'pt'; }
  }

  const salvoIdioma = ler(K.idioma, null);
  FM.idioma = salvoIdioma === 'pt' || salvoIdioma === 'en' ? salvoIdioma : idiomaDoAparelho();
  FM.agora = function () { return Date.now(); };

  FM.esc = function (txt) {
    return String(txt === undefined || txt === null ? '' : txt)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  };

  FM.t = function (chave, p) {
    const dicionario = TEXTOS[FM.idioma] || TEXTOS.pt;
    let s = dicionario[chave];
    if (s === undefined) s = TEXTOS.pt[chave];
    if (s === undefined) return '';
    if (p) {
      Object.keys(p).forEach(function (k) { s = s.split('{' + k + '}').join(p[k]); });
    }
    return s;
  };

  FM.tn = function (chave, n, p) {
    const base = chave + (Number(n) === 1 ? '_1' : '_n');
    return FM.t(base, Object.assign({}, p || {}, { n: n }));
  };

  function dois(n) { return n < 10 ? '0' + n : '' + n; }

  FM.hora = function (ts) {
    const d = new Date(ts);
    return dois(d.getHours()) + ':' + dois(d.getMinutes());
  };

  FM.horaSeg = function (ts) {
    const d = new Date(ts);
    return dois(d.getHours()) + ':' + dois(d.getMinutes()) + ':' + dois(d.getSeconds());
  };

  FM.tempo = function (ms) {
    ms = Math.max(0, ms);
    const total = Math.floor(ms / 1000);
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    if (h > 0) return h + 'h ' + dois(m) + 'min';
    return dois(m) + ':' + dois(s);
  };

  FM.moeda = function (centavos) {
    const v = Math.abs(Math.round(centavos));
    const reais = Math.floor(v / 100);
    const cents = v % 100;
    return 'R$ ' + String(reais).replace(/\B(?=(\d{3})+(?!\d))/g, '.') + (cents ? ',' + dois(cents) : '');
  };

  /* ---------- fornadas: forno aceso o dia inteiro na demonstração ---------- */

  const PASSO = FORNO.passoMin * 60000;

  FM.proximasFornadas = function (qtd, agora) {
    agora = agora === undefined ? FM.agora() : agora;
    const folga = FORNO.antecedenciaMin * 60000;
    let t = Math.ceil((agora + folga) / PASSO) * PASSO;
    if (t <= agora) t += PASSO;
    const lista = [];
    for (let i = 0; i < qtd; i++) lista.push(t + i * PASSO);
    return lista;
  };

  function semente(ts) {
    return Math.imul(((ts / 60000) | 0) ^ 0x9e3779b9, 2654435761) >>> 0;
  }

  function rng(s) {
    return function () {
      s = (s + 0x6D2B79F5) | 0;
      let t = Math.imul(s ^ (s >>> 15), 1 | s);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const planos = {};

  /* plano imutável de clientes externos:
     - entra no máximo 1 cliente a cada ~50 s, nunca sai (monotônico com o relógio real);
     - cada fornada é elegível para 3 clientes externos quando ainda está entre as 3 próximas,
       mas o piso de livres de "outras fornadas" garante no mínimo 4 livres quando você chega. */
  function planejamento(ts) {
    if (planos[ts]) return planos[ts];
    const r = rng(semente(ts));
    const ordem = [0, 1, 2, 3, 4, 5];
    for (let i = 5; i > 0; i--) {
      const j = Math.floor(r() * (i + 1));
      const tmp = ordem[i]; ordem[i] = ordem[j]; ordem[j] = tmp;
    }
    const chaveMarco = 'fm.marco.' + ts;
    let marco = ler(chaveMarco, null);
    if (typeof marco !== 'number') {
      marco = Date.now();
      gravar(chaveMarco, marco);
    }
    const momentos = [];
    for (let k = 0; k < 3; k++) {
      momentos.push(marco + Math.round(k * (50 + r() * 20)) * 1000);
    }
    planos[ts] = { ordem: ordem, momentos: momentos };
    return planos[ts];
  }

  FM.estadoFornada = function (ts, opcoes) {
    opcoes = opcoes || {};
    const agora = opcoes.agora === undefined ? FM.agora() : opcoes.agora;
    const plano = planejamento(ts);
    const fixos = new Set(opcoes.meus || []);

    let chegaram = 0;
    for (let i = 0; i < plano.momentos.length; i++) {
      if (agora >= plano.momentos[i]) chegaram++;
    }
    /* limite fixo de clientes externos definido na primeira vez que a fornada aparece:
       3 para a fornada imediatamente seguinte (≥3 livres), 2 para as demais (≥4 livres).
       Esse limite NUNCA muda para aquela fornada — um lugar ocupado nunca volta a ficar livre. */
    let tetoOutros = ler('fm.teto.' + ts, null);
    if (tetoOutros !== 3 && tetoOutros !== 2) {
      tetoOutros = FM.proximasFornadas(1, agora)[0] === ts ? 3 : 2;
      gravar('fm.teto.' + ts, tetoOutros);
    }
    const alvoOutros = Math.min(chegaram, tetoOutros, Math.max(0, FORNO.lugares - fixos.size));

    const outros = new Set();
    for (let i = 0; i < plano.ordem.length && outros.size < alvoOutros; i++) {
      const idx = plano.ordem[i];
      if (!fixos.has(idx)) outros.add(idx);
    }

    const assentos = [];
    for (let i = 0; i < FORNO.lugares; i++) {
      assentos.push({ i: i, estado: fixos.has(i) ? 'meu' : (outros.has(i) ? 'outro' : 'livre') });
    }

    return {
      ts: ts,
      assentos: assentos,
      livres: FORNO.lugares - outros.size - fixos.size,
      outros: outros.size,
      meus: fixos.size,
      indicesLivres: assentos.filter(function (a) { return a.estado === 'livre'; }).map(function (a) { return a.i; })
    };
  };

  /* assentos ocupados pelo rascunho num dado horário de fornada */
  FM.assentosDoRascunho = function (rascunho, ts) {
    const s = new Set();
    if (rascunho && rascunho.ts === ts && Array.isArray(rascunho.itens)) {
      rascunho.itens.forEach(function (it) {
        (it.assentos || []).forEach(function (a) { if (a >= 0 && a < FORNO.lugares) s.add(a); });
      });
    }
    return Array.from(s).sort(function (a, b) { return a - b; });
  };

  /* ---------- idioma na página ---------- */

  FM.aplicarIdioma = function () {
    document.documentElement.lang = FM.idioma === 'pt' ? 'pt-BR' : 'en';

    document.querySelectorAll('[data-i18n]').forEach(function (el) {
      el.textContent = FM.t(el.getAttribute('data-i18n'));
    });
    document.querySelectorAll('[data-i18n-html]').forEach(function (el) {
      el.innerHTML = FM.t(el.getAttribute('data-i18n-html'));
    });
    document.querySelectorAll('[data-i18n-aria]').forEach(function (el) {
      el.setAttribute('aria-label', FM.t(el.getAttribute('data-i18n-aria')));
    });
    document.querySelectorAll('[data-i18n-ph]').forEach(function (el) {
      el.setAttribute('placeholder', FM.t(el.getAttribute('data-i18n-ph')));
    });
    document.querySelectorAll('[data-idioma]').forEach(function (el) {
      el.classList.toggle('on', el.getAttribute('data-idioma') === FM.idioma);
    });
    const botao = document.querySelector('[data-acao="idioma"]');
    if (botao) botao.setAttribute('aria-label', FM.t('idioma_aria'));
  };

  const renders = [];

  FM.renderizar = function () {
    renders.forEach(function (fn) { fn(); });
    FM.aplicarIdioma();
  };

  FM.iniciar = function (fn) {
    if (window.instalarDefs) window.instalarDefs();
    FM.aplicarIdioma();
    if (fn) renders.push(fn);
    if (fn) fn();
    const botao = document.querySelector('[data-acao="idioma"]');
    if (botao) {
      botao.addEventListener('click', function () {
        FM.idioma = FM.idioma === 'pt' ? 'en' : 'pt';
        gravar(K.idioma, FM.idioma);
        FM.renderizar();
      });
    }
  };

  FM.pratoPorId = function (id) {
    for (let i = 0; i < PRATOS.length; i++) if (PRATOS[i].id === id) return PRATOS[i];
    return null;
  };

  FM.categoriaPorId = function (id) {
    for (let i = 0; i < CATEGORIAS.length; i++) if (CATEGORIAS[i].id === id) return CATEGORIAS[i];
    return null;
  };

  window.FM = FM;
})();
