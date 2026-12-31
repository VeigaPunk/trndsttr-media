/* Forno Miúdo — capa: forno vivo (mesma ocupação do app), destaques e convite do app. */

(function () {
  'use strict';

  const elPalco = document.getElementById('forno-palco');
  const elHora = document.getElementById('tabua-hora');
  const elFaltam = document.getElementById('tabua-faltam');
  const elStatus = document.getElementById('tabua-status');
  const elDestaques = document.getElementById('destaques');
  const elProximas = document.getElementById('proximas-lista');
  const elConvite = document.getElementById('convite-app');

  let fornadaAtual = null;
  let cacheLugares = null;

  /* o convite aparece só no navegador (http/https); some dentro do app Android e iPhone */
  function estaNoNavegador() {
    const loc = window.location || {};
    const protocolo = String(loc.protocol || '').toLowerCase();
    const host = String(loc.hostname || '').toLowerCase();
    const ehHttp = protocolo === 'http:' || protocolo === 'https:';
    const ehAndroidApp = host === 'appassets.androidplatform.net';
    return ehHttp && !ehAndroidApp;
  }

  function renderDestaques() {
    if (!elDestaques) return;
    const lista = PRATOS.filter(function (p) { return p.destaque; });
    elDestaques.innerHTML = lista.map(function (p, i) {
      return '<article class="destaque destaque--' + i + '">' +
        '<a class="destaque-arte" href="app/index.html?prato=' + encodeURIComponent(p.id) + '" tabindex="-1" aria-hidden="true">' +
          pratoSVG(p) + '</a>' +
        '<div class="destaque-txt">' +
          '<h3><a href="app/index.html?prato=' + encodeURIComponent(p.id) + '">' + FM.esc(p.nome[FM.idioma]) + '</a></h3>' +
          '<p class="destaque-hist">' + FM.esc(p.historia[FM.idioma]) + '</p>' +
          '<p class="destaque-preco">' +
            '<span class="preco">' + FM.moeda(p.preco) + '</span>' +
            '<span class="destaque-versoes">' + FM.tn('car_versoes', p.variacoes.length) + '</span>' +
          '</p>' +
          '<a class="link-texto" href="app/index.html?prato=' + encodeURIComponent(p.id) + '">' +
            FM.t('car_pedir') + '</a>' +
        '</div>' +
      '</article>';
    }).join('');
  }

  let proximasAtual = null;
  function renderProximas(fornadas, agora) {
    if (!elProximas) return;
    const html = fornadas.map(function (t) {
      const e = FM.estadoFornada(t, { agora: agora });
      return '<li><a href="app/index.html"><b>' + FM.hora(t) + '</b><span>' +
        FM.tn('tabua_livres', e.livres) + '</span></a></li>';
    }).join('');
    /* só troca os links quando algo muda, para nenhum toque se perder no meio da troca */
    if (html === proximasAtual) return;
    proximasAtual = html;
    elProximas.innerHTML = html;
  }

  function renderForno() {
    const agora = FM.agora();
    const fornadas = FM.proximasFornadas(3, agora);
    const ts = fornadas[0];
    const rascunho = FM.ler(FM.CHAVES.rascunho, null);
    const meus = FM.assentosDoRascunho(rascunho, ts);
    const estado = FM.estadoFornada(ts, { agora: agora });

    elHora.textContent = FM.hora(ts);
    elFaltam.textContent = FM.tempo(ts - agora);
    elStatus.textContent = estado.livres === 0 ? FM.t('tabua_cheia') : FM.tn('tabua_livres', estado.livres);
    document.querySelector('.tabua').classList.toggle('tabua--cheia', estado.livres === 0);

    renderProximas(fornadas.slice(1), agora);

    const meusPratos = [];
    if (rascunho && rascunho.ts === ts && Array.isArray(rascunho.itens)) {
      /* meus pratos ficam desenhados por cima dos meus lugares reservados, sem mudar a contagem dos outros */
      rascunho.itens.forEach(function (it) {
        const p = FM.pratoPorId(it.pratoId);
        if (p) for (let k = 0; k < it.qtd; k++) meusPratos.push(p);
      });
    }
    const lugares = pratosParaFornada(ts, estado, meusPratos, meus);
    const chaves = lugares.map(function (l) { return l.estado + ':' + (l.prato ? l.prato.id : ''); });
    if (fornadaAtual !== ts || !cacheLugares) {
      elPalco.innerHTML = fornoBocaHTML({ id: 'forno-capa', lugares: lugares, aria: FM.t('forno_aria') });
      cacheLugares = chaves.slice();
      fornadaAtual = ts;
      return;
    }

    /* atualiza só os lugares que mudaram — novo prato entra com movimento curto */
    lugares.forEach(function (l, idx) {
      const chave = chaves[idx];
      if (cacheLugares[idx] === chave) return;
      const alvo = elPalco.querySelector('.fb-lugar[data-indice="' + idx + '"]');
      if (alvo) {
        alvo.innerHTML = window.lugarFornoInner(Object.assign({}, l, { _idx: idx }));
        alvo.setAttribute('class', 'fb-lugar fb-lugar--' + l.estado);
        const anim = alvo.querySelector('.fb-anim');
        if (anim) anim.setAttribute('class', 'fb-anim fb-entra');
      }
      cacheLugares[idx] = chave;
    });
  }

  FM.iniciar(function () {
    if (elConvite) elConvite.hidden = !estaNoNavegador();
    const elCasaForno = document.getElementById('casa-forno');
    if (elCasaForno) {
      const ts = FM.proximasFornadas(1)[0];
      elCasaForno.innerHTML = fornoBocaHTML({ id: 'forno-casa', lugares: pratosParaFornada(ts, FM.estadoFornada(ts), null), aria: FM.t('forno_aria') });
    }
    renderDestaques();
    renderForno();
  });

  window.setInterval(renderForno, 1000);
})();
