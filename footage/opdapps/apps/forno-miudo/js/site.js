/* Forno Miúdo — página inicial: o forno de seis lugares e a contagem da próxima fornada */
(function () {
  'use strict';

  const D = FM.dados;
  const F = FM.forno;
  const esc = FM.ferramentas.escapar;

  const elForno = document.getElementById('fornoArte');
  const elHora = document.getElementById('fornoHora');
  const elTempo = document.getElementById('fornoTempo');
  const elLivres = document.getElementById('fornoLivres');
  const elDestaques = document.getElementById('destaques');

  const DESTAQUES = ['canastra-brasa', 'polenta', 'quindim'];
  let assinaturaForno = '';

  function proximaFornada(agora) {
    return F.fornadaBase(agora) + F.PASSO;
  }

  function pintar(agora) {
    const f = proximaFornada(agora);
    const ocupados = F.outrosRevelados(f, agora);
    const livres = Math.max(0, F.LUGARES - ocupados);
    const estado = [];
    for (let i = 0; i < F.LUGARES; i++) estado.push(i < ocupados ? 'ocupado' : 'livre');

    const assinatura = f + ':' + ocupados + ':' + D.idioma();
    if (assinatura !== assinaturaForno) {
      assinaturaForno = assinatura;
      const rotulo = D.t('forno.rotulo');
      elForno.innerHTML = FM.fornoSVG(estado, { rotulo: rotulo });
      elHora.textContent = D.hora(f);
      elLivres.textContent = livres === 0
        ? D.t('forno.cheia')
        : D.t('forno.lugares', { n: livres });
      elLivres.dataset.cheia = livres === 0 ? 'sim' : 'nao';
    }

    const falta = f - agora;
    elTempo.textContent = falta > 0
      ? D.t('forno.abreEm') + ' ' + D.mmss(falta)
      : D.t('forno.agora');
  }

  function desenharDestaques() {
    elDestaques.innerHTML = DESTAQUES.map(function (id) {
      const p = F.pratoDe(id);
      if (!p) return '';
      return '<a class="destaque" href="cardapio.html#' + p.id + '">' +
        '<span class="destaque__arte">' + FM.pratoSVG(p.arte, { seed: p.id, sombra: true }) + '</span>' +
        '<span class="destaque__texto">' +
          '<span class="destaque__nome">' + esc(D.L(p.nome)) + '</span>' +
          '<span class="destaque__preco">' + D.reais(p.preco) + '</span>' +
          '<span class="destaque__hist">' + esc(D.L(p.historia)) + '</span>' +
        '</span>' +
      '</a>';
    }).join('');
  }

  function pintarIdioma() {
    D.traducaoEstatica();
    assinaturaForno = '';
  }

  document.getElementById('btnIdioma').addEventListener('click', function () {
    D.trocarIdioma();
    pintarIdioma();
    desenharDestaques();
    pintar(Date.now());
  });

  D.aoMudar(function () {
    /* nada aqui depende dos pedidos; o forno da casa é o mesmo para todos */
  });

  pintarIdioma();
  desenharDestaques();
  pintar(Date.now());
  D.aoTicar(pintar);
})();
