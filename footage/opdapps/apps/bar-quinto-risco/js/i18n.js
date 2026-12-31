/* =========================================================
   Bar Quinto Risco — idioma (PT / EN)
   Troca os textos marcados com data-i18n e avisa as páginas
   pelo evento "qr:idioma" para elas redesenharem o que é dinâmico.
   ========================================================= */
(function (raiz) {
  'use strict';

  var D = raiz.QR_DADOS;
  var CHAVE = 'quinto-risco-idioma';
  var idioma = 'pt';

  function ler() {
    try {
      var salvo = raiz.localStorage.getItem(CHAVE);
      if (salvo === 'pt' || salvo === 'en') return salvo;
    } catch (e) { /* navegador sem armazenamento */ }
    try {
      var q = new URLSearchParams(raiz.location.search).get('lang');
      if (q === 'en' || q === 'pt') return q;
    } catch (e2) { /* sem URLSearchParams */ }
    return null;
  }

  function t(chave, variaveis) {
    var par = D.TEXTOS[chave];
    var s = par ? (idioma === 'en' ? par[1] : par[0]) : chave;
    if (variaveis) {
      s = s.replace(/\{(\w+)\}/g, function (m, k) {
        return Object.prototype.hasOwnProperty.call(variaveis, k) ? variaveis[k] : m;
      });
    }
    return s;
  }

  /* par([pt, en]) devolve o texto no idioma atual; par([pt, en], 0|1) força um deles */
  function par(conjunto, indice) {
    if (!conjunto) return '';
    var i = (indice === 0 || indice === 1) ? indice : (idioma === 'en' ? 1 : 0);
    return conjunto[i] != null ? conjunto[i] : (conjunto[0] || '');
  }

  function preco(centavos) {
    var locale = idioma === 'en' ? 'en-US' : 'pt-BR';
    try {
      return new Intl.NumberFormat(locale, { style: 'currency', currency: 'BRL' }).format(centavos / 100);
    } catch (e) {
      return 'R$ ' + (centavos / 100).toFixed(2).replace('.', ',');
    }
  }

  function hora(marca) {
    var locale = idioma === 'en' ? 'en-GB' : 'pt-BR';
    try {
      return new Intl.DateTimeFormat(locale, { hour: '2-digit', minute: '2-digit' }).format(new Date(marca));
    } catch (e) {
      var d = new Date(marca);
      return ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2);
    }
  }

  function aplicar() {
    document.documentElement.lang = idioma === 'en' ? 'en' : 'pt-BR';
    document.documentElement.setAttribute('data-idioma', idioma);

    document.querySelectorAll('[data-i18n]').forEach(function (el) {
      el.textContent = t(el.getAttribute('data-i18n'));
    });
    document.querySelectorAll('[data-i18n-html]').forEach(function (el) {
      el.innerHTML = t(el.getAttribute('data-i18n-html'));
    });
    document.querySelectorAll('[data-i18n-attr]').forEach(function (el) {
      el.getAttribute('data-i18n-attr').split(';').forEach(function (parAttr) {
        var partes = parAttr.split(':');
        if (partes.length === 2) el.setAttribute(partes[0].trim(), t(partes[1].trim()));
      });
    });
    document.querySelectorAll('[data-lang-toggle]').forEach(function (b) {
      var rotulo = t('lang.rotulo');
      b.setAttribute('aria-label', rotulo);
      b.setAttribute('title', rotulo);
      b.setAttribute('lang', idioma === 'en' ? 'pt-BR' : 'en');
      var sigla = b.querySelector('.lang__sigla');
      if (sigla) sigla.textContent = t('lang.sigla');
    });
  }

  function definir(novo, silencioso) {
    idioma = (novo === 'en') ? 'en' : 'pt';
    try { raiz.localStorage.setItem(CHAVE, idioma); } catch (e) { /* ignora */ }
    aplicar();
    if (!silencioso) document.dispatchEvent(new CustomEvent('qr:idioma'));
  }

  var ultimaTroca = 0;
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest ? ev.target.closest('[data-lang-toggle]') : null;
    if (!b) return;
    ev.preventDefault();
    var agora = Date.now();
    if (agora - ultimaTroca < 350) return; /* toque duplo não desfaz a troca */
    ultimaTroca = agora;
    definir(idioma === 'pt' ? 'en' : 'pt');
  });

  /* indicador de foco para quem navega por teclado (complemento garantido a :focus-visible) */
  document.addEventListener('keydown', function (ev) {
    if (ev.key === 'Tab') document.documentElement.classList.add('usando-teclado');
  }, true);
  document.addEventListener('pointerdown', function () {
    document.documentElement.classList.remove('usando-teclado');
  }, true);

  function iniciar() {
    idioma = ler() || 'pt';
    aplicar();
    document.dispatchEvent(new CustomEvent('qr:idioma'));
  }

  raiz.QR_IDIOMA = {
    t: t,
    par: par,
    preco: preco,
    hora: hora,
    aplicar: aplicar,
    iniciar: iniciar,
    definir: definir,
    atual: function () { return idioma; }
  };
})(window);
