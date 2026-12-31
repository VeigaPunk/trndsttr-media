/* Forno Miúdo — cardápio: busca sem acento, filtros por categoria e por alergênicos. */

(function () {
  'use strict';

  const elLista = document.getElementById('lista');
  const elVazio = document.getElementById('vazio');
  const elContagem = document.getElementById('contagem');
  const elLimpar = document.getElementById('limpar');
  const elBusca = document.getElementById('busca');
  const elBuscaLimpar = document.getElementById('busca-limpar');
  const elControles = document.getElementById('controles');
  const chipsCat = document.getElementById('chips-cat');
  const chipsFiltros = document.getElementById('chips-filtros');

  const estado = { q: '', cat: 'todos', veg: false, semGluten: false, semLeite: false };
  let montadoPara = null;

  const FILTROS = [
    { id: 'veg', chave: 'car_veg' },
    { id: 'semGluten', chave: 'car_sem_gluten' },
    { id: 'semLeite', chave: 'car_sem_leite' }
  ];

  function normaliza(txt) {
    return String(txt).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  }

  function montarChips() {
    if (montadoPara === FM.idioma) return;
    montadoPara = FM.idioma;

    const cats = [{ id: 'todos', rotulo: FM.t('car_todos') }].concat(
      CATEGORIAS.map(function (c) { return { id: c.id, rotulo: c.nome[FM.idioma] }; })
    );

    chipsCat.innerHTML = cats.map(function (c) {
      return '<span class="chip chip--cat">' +
        '<input type="radio" name="cat" id="cat-' + c.id + '" value="' + c.id + '"' +
        (estado.cat === c.id ? ' checked' : '') + '>' +
        '<label for="cat-' + c.id + '">' + FM.esc(c.rotulo) + '</label>' +
        '</span>';
    }).join('');

    chipsFiltros.innerHTML = FILTROS.map(function (f) {
      return '<span class="chip">' +
        '<input type="checkbox" id="f-' + f.id + '" data-filtro="' + f.id + '"' +
        (estado[f.id] ? ' checked' : '') + '>' +
        '<label for="f-' + f.id + '">' + FM.esc(FM.t(f.chave)) + '</label>' +
        '</span>';
    }).join('');
  }

  function filtrar() {
    const q = normaliza(estado.q.trim());
    return PRATOS.filter(function (p) {
      if (estado.cat !== 'todos' && p.cat !== estado.cat) return false;
      if (estado.veg && !p.veg) return false;
      if (estado.semGluten && p.alg.indexOf('gluten') >= 0) return false;
      if (estado.semLeite && p.alg.indexOf('leite') >= 0) return false;
      if (!q) return true;

      const cat = FM.categoriaPorId(p.cat);
      const texto = [
        p.nome.pt, p.nome.en,
        p.historia.pt, p.historia.en,
        cat.nome.pt, cat.nome.en,
        p.variacoes.map(function (v) { return v.pt + ' ' + v.en; }).join(' '),
        p.alg.map(function (a) { return ALERGENOS[a].pt + ' ' + ALERGENOS[a].en; }).join(' ')
      ].join(' ');
      return normaliza(texto).indexOf(q) >= 0;
    });
  }

  function itemHTML(p) {
    const cat = FM.categoriaPorId(p.cat);
    const alergicos = p.alg.length
      ? p.alg.map(function (a) { return FM.esc(ALERGENOS[a][FM.idioma]); }).join(', ')
      : FM.t('car_sem_alerg');

    const versoes = p.variacoes.map(function (v) {
      return FM.esc(v[FM.idioma]) + (v.mais ? ' (+' + FM.moeda(v.mais) + ')' : '');
    }).join(' · ');

    return '<li class="prato-item">' +
      '<a class="prato-arte" href="app/index.html?prato=' + encodeURIComponent(p.id) + '" tabindex="-1" aria-hidden="true">' +
        pratoSVG(p) + '</a>' +
      '<div class="prato-info">' +
        '<p class="prato-cat">' + FM.esc(cat.nome[FM.idioma]) + '</p>' +
        '<h2>' + FM.esc(p.nome[FM.idioma]) + '</h2>' +
        '<p class="prato-linha"><span class="preco">' + FM.moeda(p.preco) + '</span></p>' +
        '<p class="prato-hist">' + FM.esc(p.historia[FM.idioma]) + '</p>' +
        '<p class="prato-versoes"><b>' + FM.t('car_versoes_rotulo') + ':</b> ' + versoes + '</p>' +
        '<p class="prato-alerg"><b>' + FM.t('car_alerg') + ':</b> ' + alergicos +
          (p.veg ? ' <span class="tag">' + FM.t('car_veg_tag') + '</span>' : '') +
        '</p>' +
        '<a class="btn" href="app/index.html?prato=' + encodeURIComponent(p.id) + '">' +
          FM.t('car_pedir') + '</a>' +
      '</div>' +
    '</li>';
  }

  function render() {
    montarChips();
    const lista = filtrar();

    elLista.hidden = lista.length === 0;
    elLista.innerHTML = lista.map(itemHTML).join('');

    if (lista.length) {
      elVazio.innerHTML = '';
    } else {
      const q = estado.q.trim();
      elVazio.innerHTML = '<div class="vazio">' +
        '<div class="vazio-prato">' + pratoSVG({ id: 'prato-vazio', desenho: 'vazio' }) + '</div>' +
        '<h2>' + FM.t('car_nenhum_t') + '</h2>' +
        '<p>' + (q ? FM.t('car_nenhum_x', { q: FM.esc(q) }) : FM.t('car_nenhum_x2')) + '</p>' +
        '<button class="btn btn--fantasma" type="button" id="limpar-vazio">' + FM.t('car_limpar') + '</button>' +
      '</div>';
    }

    elContagem.textContent = FM.tn('car_res', lista.length);

    const temFiltro = !!(estado.q.trim() || estado.cat !== 'todos' || estado.veg || estado.semGluten || estado.semLeite);
    elLimpar.hidden = !temFiltro;
    elBuscaLimpar.hidden = !estado.q;
  }

  function limparTudo() {
    estado.q = '';
    estado.cat = 'todos';
    estado.veg = false;
    estado.semGluten = false;
    estado.semLeite = false;
    elBusca.value = '';
    montadoPara = null;
    render();
    elBusca.focus();
  }

  elBusca.addEventListener('input', function () {
    estado.q = elBusca.value;
    render();
  });

  elBuscaLimpar.addEventListener('click', function () {
    estado.q = '';
    elBusca.value = '';
    render();
    elBusca.focus();
  });

  elControles.addEventListener('change', function (ev) {
    const alvo = ev.target;
    if (alvo.name === 'cat') {
      estado.cat = alvo.value;
      render();
    } else if (alvo.dataset && alvo.dataset.filtro) {
      estado[alvo.dataset.filtro] = alvo.checked;
      render();
    }
  });

  document.addEventListener('click', function (ev) {
    const alvo = ev.target.closest ? ev.target.closest('#limpar, #limpar-vazio') : null;
    if (alvo) limparTudo();
  });

  FM.iniciar(render);
})();
