/* =========================================================
   Bar Quinto Risco — cardápio
   Busca sem acento, filtro por tipo e por etiqueta.
   Os 18 itens (e os desenhos) vêm de dados.js e art.js.
   ========================================================= */
(function () {
  'use strict';

  var D = window.QR_DADOS;
  var A = window.QR_ARTE;
  var I = window.QR_IDIOMA;

  var estado = { q: '', cat: 'todas', tags: [] };

  var elBusca = document.getElementById('busca');
  var elLimpar = document.getElementById('limpar-busca');
  var elChipsCat = document.getElementById('chips-cat');
  var elChipsTag = document.getElementById('chips-tag');
  var elLista = document.getElementById('lista');
  var elContagem = document.getElementById('contagem');
  var elVazio = document.getElementById('vazio');
  var elVazioTitulo = document.getElementById('vazio-titulo');
  var elLimparTudo = document.getElementById('limpar-tudo');

  function normalizar(s) {
    return String(s || '')
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '');
  }

  function etiquetasUsadas() {
    var usadas = {};
    D.ITENS.forEach(function (it) {
      it.tags.forEach(function (t) { usadas[t] = (usadas[t] || 0) + 1; });
    });
    return Object.keys(D.ETIQUETAS).filter(function (t) { return usadas[t]; });
  }

  function desenharMarca() {
    document.querySelectorAll('[data-marca-risco]').forEach(function (el) {
      el.innerHTML = A.marca(false);
    });
  }

  function desenharChips() {
    var cat = '<button class="chip" type="button" data-cat="todas" aria-pressed="' + (estado.cat === 'todas') + '">' +
      I.t('cardapio.filtro.tudo') + '</button>';
    D.CATEGORIAS.forEach(function (c) {
      cat += '<button class="chip" type="button" data-cat="' + c.id + '" aria-pressed="' + (estado.cat === c.id) + '">' +
        I.par(c.nome) + '</button>';
    });
    elChipsCat.innerHTML = cat;

    elChipsTag.innerHTML = etiquetasUsadas().map(function (t) {
      var ativa = estado.tags.indexOf(t) !== -1;
      return '<button class="chip chip--etiqueta" type="button" data-tag="' + t + '" aria-pressed="' + ativa + '">' +
        I.par(D.ETIQUETAS[t]) + '</button>';
    }).join('');
  }

  function combina(it, termo) {
    if (estado.cat !== 'todas' && it.cat !== estado.cat) return false;
    for (var i = 0; i < estado.tags.length; i++) {
      if (it.tags.indexOf(estado.tags[i]) === -1) return false;
    }
    if (!termo) return true;
    var cat = D.categoria(it.cat);
    var texto = normalizar([
      it.nome[0], it.nome[1],
      it.desc[0], it.desc[1],
      cat ? cat.nome[0] + ' ' + cat.nome[1] : '',
      it.tags.map(function (t) { return D.ETIQUETAS[t] ? D.ETIQUETAS[t][0] + ' ' + D.ETIQUETAS[t][1] : ''; }).join(' ')
    ].join(' '));
    var partes = normalizar(termo).split(/\s+/).filter(Boolean);
    for (var j = 0; j < partes.length; j++) {
      if (texto.indexOf(partes[j]) === -1) return false;
    }
    return true;
  }

  function cartao(it) {
    var etiquetas = it.tags.map(function (t) {
      return '<li>' + I.par(D.ETIQUETAS[t]) + '</li>';
    }).join('');
    return '<article class="item" data-id="' + it.id + '">' +
      '<div class="item__arte">' + A.arte(it.arte) + '</div>' +
      '<div class="item__corpo">' +
        '<h3 class="item__nome">' + I.par(it.nome) + '</h3>' +
        '<p class="item__desc">' + I.par(it.desc) + '</p>' +
        '<div class="item__rodape">' +
          '<ul class="item__etiquetas">' + etiquetas + '</ul>' +
          '<p class="item__preco">' + I.preco(it.preco) + '</p>' +
        '</div>' +
      '</div>' +
    '</article>';
  }

  function desenharItens() {
    var achados = D.ITENS.filter(function (it) { return combina(it, estado.q); });

    elLista.innerHTML = achados.map(cartao).join('');
    elLista.hidden = achados.length === 0;

    elContagem.textContent = achados.length === 1
      ? I.t('cardapio.contagem.um')
      : I.t('cardapio.contagem', { n: achados.length });

    if (achados.length === 0) {
      elVazioTitulo.textContent = estado.q.trim()
        ? I.t('cardapio.vazio.q', { q: estado.q.trim() })
        : I.t('cardapio.vazio.filtro');
      elVazio.hidden = false;
    } else {
      elVazio.hidden = true;
    }

    elLimpar.hidden = estado.q === '';
  }

  function desenharTudo() {
    desenharMarca();
    elBusca.setAttribute('placeholder', I.t('cardapio.busca.dica'));
    elLimpar.setAttribute('aria-label', I.t('cardapio.busca.limpar'));
    desenharChips();
    desenharItens();
  }

  /* ---------- interação ---------- */
  elBusca.addEventListener('input', function () {
    estado.q = elBusca.value;
    desenharItens();
  });

  elLimpar.addEventListener('click', function () {
    estado.q = '';
    elBusca.value = '';
    desenharItens();
    elBusca.focus();
  });

  elChipsCat.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-cat]');
    if (!b) return;
    estado.cat = b.getAttribute('data-cat');
    desenharChips();
    desenharItens();
  });

  elChipsTag.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-tag]');
    if (!b) return;
    var t = b.getAttribute('data-tag');
    var i = estado.tags.indexOf(t);
    if (i === -1) estado.tags.push(t); else estado.tags.splice(i, 1);
    desenharChips();
    desenharItens();
  });

  elLimparTudo.addEventListener('click', function () {
    estado = { q: '', cat: 'todas', tags: [] };
    elBusca.value = '';
    desenharChips();
    desenharItens();
    elBusca.focus();
  });

  document.addEventListener('qr:idioma', desenharTudo);
  desenharTudo();
  I.iniciar();
})();
