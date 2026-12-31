/* Forno Miúdo — cardápio: busca por nome ou ingrediente e filtros que se combinam */
(function () {
  'use strict';

  const D = FM.dados;
  const F = FM.forno;
  const esc = FM.ferramentas.escapar;

  const lista = document.getElementById('lista');
  const vazio = document.getElementById('vazio');
  const resultado = document.getElementById('resultado');
  const campo = document.getElementById('busca');
  const botaoLimpar = document.getElementById('limparBusca');
  const chipsCategoria = document.getElementById('chipsCategoria');
  const chipsExtras = document.getElementById('chipsExtras');

  const EXTRA_KEYS = [
    { id: 'semGluten', rot: 'filtro.semGluten' },
    { id: 'semLeite', rot: 'filtro.semLeite' },
    { id: 'veg', rot: 'filtro.vegetariano' }
  ];

  const filtro = { cat: 'tudo', semGluten: false, semLeite: false, veg: false, q: '' };

  function normalizar(s) {
    return String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }

  function palheiro(p) {
    const partes = [D.L(p.nome), D.L(p.historia)];
    p.alerge.forEach(function (a) { partes.push(D.L(FM.alergenicos[a])); });
    p.vars.forEach(function (v) { partes.push(D.L(v.rot)); });
    return normalizar(partes.join(' '));
  }

  function passa(p) {
    if (filtro.cat !== 'tudo' && p.cat !== filtro.cat) return false;
    if (filtro.semGluten && p.alerge.indexOf('gluten') >= 0) return false;
    if (filtro.semLeite && p.alerge.indexOf('leite') >= 0) return false;
    if (filtro.veg && !p.veg) return false;
    const q = normalizar(filtro.q.trim());
    if (q && palheiro(p).indexOf(q) < 0) return false;
    return true;
  }

  function cartao(p, indice) {
    const nome = esc(D.L(p.nome));
    const alerge = p.alerge.length
      ? '<p class="prato__alergia"><span>' + D.t('prato.contem') + '</span>' +
        p.alerge.map(function (a) {
          return '<span class="etq">' + esc(D.L(FM.alergenicos[a])) + '</span>';
        }).join('') + '</p>'
      : '<p class="prato__alergia"><span class="etq">' + D.t('prato.semAlerge') + '</span></p>';

    const vars = p.vars.map(function (v) {
      return '<li><span>' + esc(D.L(v.rot)) + '</span><b>' + D.reais(p.preco + v.mais) + '</b></li>';
    }).join('');

    return '<article class="prato" id="' + p.id + '" data-od-id="prato-' + p.id + '">' +
      '<div class="prato__cabeca">' +
        '<div class="prato__arte">' + FM.pratoSVG(p.arte, { seed: p.id, sombra: true }) + '</div>' +
        '<div class="prato__info">' +
          '<h2 class="prato__nome">' + nome + '</h2>' +
          '<p class="prato__preco">' + D.reais(p.preco) + '</p>' +
          alerge +
        '</div>' +
      '</div>' +
      '<div class="prato__corpo">' +
        '<p class="prato__hist">' + esc(D.L(p.historia)) + '</p>' +
        '<div class="prato__vars">' +
          '<p class="prato__vars_titulo">' + D.t('prato.variacoes') + '</p>' +
          '<ul class="vars">' + vars + '</ul>' +
        '</div>' +
        '<div class="prato__acao">' +
          '<a class="btn btn--cobalto btn--pequeno" href="app/index.html?prato=' + p.id + '" ' +
            'aria-label="' + esc(D.t('prato.pedirAria', { prato: D.L(p.nome) })) + '">' +
            D.t('prato.pedir') + '</a>' +
        '</div>' +
      '</div>' +
    '</article>';
  }

  function desenharChips() {
    chipsCategoria.innerHTML =
      '<button class="chip" type="button" data-cat="tudo" aria-pressed="' + (filtro.cat === 'tudo') + '">' +
        D.t('filtro.tudo') + '</button>' +
      FM.categorias.map(function (c) {
        return '<button class="chip" type="button" data-cat="' + c.id + '" aria-pressed="' + (filtro.cat === c.id) + '">' +
          esc(D.L(c.rot)) + '</button>';
      }).join('');

    chipsExtras.innerHTML = EXTRA_KEYS.map(function (e) {
      return '<button class="chip" type="button" data-extra="' + e.id + '" aria-pressed="' + (!!filtro[e.id]) + '">' +
        D.t(e.rot) + '</button>';
    }).join('');
  }

  function desenharLista() {
    const achados = FM.pratos.filter(passa);
    lista.innerHTML = achados.map(cartao).join('');
    lista.hidden = achados.length === 0;
    vazio.hidden = achados.length !== 0;
    resultado.textContent = achados.length === 1
      ? D.t('res.um')
      : D.t('res.varios', { n: achados.length });
  }

  function desenharTudo() {
    desenharChips();
    desenharLista();
  }

  function atualizarBotaoLimpar() {
    botaoLimpar.hidden = campo.value.length === 0;
  }

  /* ───────── eventos ───────── */
  campo.addEventListener('input', function () {
    filtro.q = campo.value;
    atualizarBotaoLimpar();
    desenharLista();
  });

  document.getElementById('formBusca').addEventListener('submit', function (ev) {
    ev.preventDefault();
    desenharLista();
  });

  botaoLimpar.addEventListener('click', function () {
    campo.value = '';
    filtro.q = '';
    atualizarBotaoLimpar();
    desenharLista();
    campo.focus();
  });

  chipsCategoria.addEventListener('click', function (ev) {
    const b = ev.target.closest('button[data-cat]');
    if (!b) return;
    filtro.cat = b.getAttribute('data-cat');
    desenharChips();
    desenharLista();
    const deNovo = chipsCategoria.querySelector('button[data-cat="' + filtro.cat + '"]');
    if (deNovo) deNovo.focus();
  });

  chipsExtras.addEventListener('click', function (ev) {
    const b = ev.target.closest('button[data-extra]');
    if (!b) return;
    const chave = b.getAttribute('data-extra');
    filtro[chave] = !filtro[chave];
    desenharChips();
    desenharLista();
    const deNovo = chipsExtras.querySelector('button[data-extra="' + chave + '"]');
    if (deNovo) deNovo.focus();
  });

  document.getElementById('limparTudo').addEventListener('click', function () {
    filtro.cat = 'tudo';
    filtro.semGluten = false;
    filtro.semLeite = false;
    filtro.veg = false;
    filtro.q = '';
    campo.value = '';
    atualizarBotaoLimpar();
    desenharTudo();
    campo.focus();
  });

  document.getElementById('btnIdioma').addEventListener('click', function () {
    D.trocarIdioma();
    D.traducaoEstatica();
    desenharTudo();
  });

  D.traducaoEstatica();
  desenharTudo();
  atualizarBotaoLimpar();
})();
