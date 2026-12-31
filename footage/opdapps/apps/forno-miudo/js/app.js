/* Forno Miúdo — app: montar o pedido, escolher a fornada, acompanhar até a mesa */
(function () {
  'use strict';

  const D = FM.dados;
  const F = FM.forno;
  const esc = FM.ferramentas.escapar;
  const $ = function (id) { return document.getElementById(id); };

  const abaMontar = $('abaMontar');
  const abaAcompanhar = $('abaAcompanhar');
  const painelMontar = $('painelMontar');
  const painelAcompanhar = $('painelAcompanhar');
  const listaPratos = $('listaPratos');
  const listaVazia = $('listaVazia');
  const campoBusca = $('buscaApp');
  const carrinhoEl = $('carrinho');
  const btnEsvaziar = $('btnEsvaziar');
  const fornadasEl = $('fornadas');
  const gruposEl = $('grupos');
  const acompVazio = $('acompanharVazio');
  const btnApagar = $('btnApagar');
  const contaPedidos = $('contaPedidos');
  const barra = $('barra');
  const barraLugares = $('barraLugares');
  const barraTotal = $('barraTotal');
  const btnConfirmar = $('btnConfirmar');
  const barraErro = $('barraErro');
  const avisoEl = $('aviso');
  const folha = $('folha');
  const folhaTitulo = $('folhaTitulo');
  const folhaCorpo = $('folhaCorpo');
  const folhaAdd = $('folhaAdd');
  const toastEl = $('toast');

  let tela = 'montar';
  let busca = '';
  let pratoNaFolha = null;
  const assinaturas = { pratos: '', carrinho: '', fornadas: '', grupos: '' };
  let relogioErro = null;
  let relogioToast = null;

  function normalizar(s) {
    return String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }
  function plural(n, um, varios) {
    return n === 1 ? D.t(um) : D.t(varios, { n: n });
  }

  /* ───────── mensagens ───────── */
  function mostrarErro(msg) {
    barraErro.textContent = msg;
    barraErro.hidden = false;
    if (relogioErro) clearTimeout(relogioErro);
    relogioErro = setTimeout(function () {
      barraErro.hidden = true;
    }, 7000);
  }
  function limparErro() {
    barraErro.hidden = true;
    if (relogioErro) clearTimeout(relogioErro);
  }
  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.setAttribute('data-visivel', 'sim');
    if (relogioToast) clearTimeout(relogioToast);
    relogioToast = setTimeout(function () {
      toastEl.setAttribute('data-visivel', 'nao');
    }, 3200);
  }

  /* ───────── lista de pratos ───────── */
  function desenharPratos() {
    const assinatura = busca + '|' + D.idioma();
    if (assinatura === assinaturas.pratos) return;
    assinaturas.pratos = assinatura;

    const q = normalizar(busca.trim());
    const achados = FM.pratos.filter(function (p) {
      if (!q) return true;
      return normalizar(D.L(p.nome) + ' ' + D.L(p.historia)).indexOf(q) >= 0;
    });

    listaPratos.innerHTML = achados.map(function (p) {
      return '<li><button class="linha-prato" type="button" data-prato="' + p.id + '" aria-label="' +
        esc(D.t('lista.abrir', { prato: D.L(p.nome) })) + '">' +
        '<span class="linha-prato__arte">' + FM.pratoSVG(p.arte, { seed: p.id }) + '</span>' +
        '<span class="linha-prato__texto">' +
          '<span class="linha-prato__nome">' + esc(D.L(p.nome)) + '</span>' +
          '<span class="linha-prato__preco">' + D.reais(p.preco) + '</span>' +
        '</span>' +
        '<span class="linha-prato__mais" aria-hidden="true">+</span>' +
      '</button></li>';
    }).join('');
    listaVazia.hidden = achados.length > 0;
  }

  /* ───────── carrinho ───────── */
  function desenharCarrinho() {
    const itens = D.carrinho().itens;
    const assinatura = itens.map(function (i) { return i.uid; }).join(',') + '|' + D.idioma();
    if (assinatura === assinaturas.carrinho) return;
    assinaturas.carrinho = assinatura;

    btnEsvaziar.hidden = itens.length === 0;
    if (!itens.length) {
      carrinhoEl.innerHTML = '<p class="carrinho__vazio">' + D.t('carrinho.vazio') + '</p>';
      return;
    }
    carrinhoEl.innerHTML = itens.map(function (it) {
      const p = F.pratoDe(it.pratoId);
      const v = F.variacaoDe(p, it.varId);
      return '<div class="item">' +
        '<div class="item__arte">' + FM.pratoSVG(p.arte, { seed: p.id }) + '</div>' +
        '<div>' +
          '<span class="item__nome">' + esc(D.L(p.nome)) + '</span>' +
          (v ? '<span class="item__var">' + esc(D.L(v.rot)) + '</span>' : '') +
          '<span class="item__preco">' + D.reais(D.precoDoItem(it)) + '</span>' +
        '</div>' +
        '<button class="item__tirar" type="button" data-uid="' + it.uid + '" aria-label="' +
          esc(D.t('carrinho.remover', { prato: D.L(p.nome) })) + '"><span aria-hidden="true">×</span></button>' +
      '</div>';
    }).join('');
  }

  /* ───────── fornadas ───────── */
  function banda(estado, rotulo) {
    return FM.bandejaSVG(estado, rotulo ? { rotulo: rotulo } : {});
  }

  function desenharFornadas(agora) {
    const itens = D.carrinho().itens.length;
    const lista = itens ? F.proximasFornadas(agora, 4) : [];
    const escolhida = D.fornadaEscolhida();

    const assinatura = lista.map(function (ts) {
      return ts + ':' + F.livresPara(ts, agora) + ':' + F.outrosRevelados(ts, agora) + ':' +
        (ts === escolhida ? '1' : '0') + ':' + itens;
    }).join('|') + '|' + D.idioma();

    if (assinatura === assinaturas.fornadas) return;
    assinaturas.fornadas = assinatura;

    if (!itens) {
      fornadasEl.innerHTML = '<p class="carrinho__vazio">' + D.t('fornada.espera') + '</p>';
      return;
    }

    fornadasEl.innerHTML = lista.map(function (ts) {
      const livres = F.livresPara(ts, agora);
      const cabe = livres >= itens;
      const sel = cabe && ts === escolhida;
      const livresVisiveis = Math.max(0, livres - (sel ? itens : 0));

      let texto;
      if (sel && livresVisiveis === 0) texto = D.t('fornada.cheiaComVoce');
      else if (livres === 0) texto = D.t('fornada.cheia');
      else if (!cabe) texto = D.t('fornada.naoCabe', { n: livres });
      else if (livresVisiveis === 1) texto = D.t('fornada.livreUm');
      else texto = D.t('fornada.livres', { n: livresVisiveis });

      const h = D.hora(ts);
      const estado = F.lugaresDaFornada(ts, agora);
      return '<label class="fornada">' +
        '<input type="radio" name="fornada" value="' + ts + '"' + (sel ? ' checked' : '') + (cabe ? '' : ' disabled') + '>' +
        '<span class="fornada__corpo">' +
          '<span class="fornada__lado">' +
            '<span class="fornada__hora">' + h + '</span>' +
            '<span class="fornada__em" data-conta="' + ts + '" data-formato="curto"></span>' +
          '</span>' +
          '<span class="fornada__bandeja">' + banda(estado, D.t('fornada.tituloOpcao', { h: h }) + ', ' + texto) + '</span>' +
          '<span class="fornada__estado">' + texto + '</span>' +
        '</span>' +
      '</label>';
    }).join('');
  }

  /* ───────── acompanhar ───────── */
  function desenharGrupos(agora) {
    const grupos = D.fornadasComPedidos();
    acompVazio.hidden = grupos.length > 0;

    let assinatura = D.idioma();
    const linhas = grupos.map(function (g) {
      const etapas = g.itens.map(function (x) {
        return D.etapaDoItem(x.pedido, x.indice, agora);
      });
      assinatura += '|' + g.fornada + ':' + etapas.join(',') + ':' + F.lugaresDaFornada(g.fornada, agora).join(',');
      return { g: g, etapas: etapas };
    });

    const temServido = grupos.some(function (g) { return D.fornadaServida(g.fornada, agora); });
    btnApagar.hidden = !temServido;

    if (assinatura === assinaturas.grupos) return;
    assinaturas.grupos = assinatura;

    if (!grupos.length) {
      gruposEl.innerHTML = '';
      return;
    }

    gruposEl.innerHTML = linhas.map(function (linha) {
      const g = linha.g;
      const servida = D.fornadaServida(g.fornada, agora);
      const h = D.hora(g.fornada);
      const n = g.itens.length;
      const estado = F.lugaresDaFornada(g.fornada, agora);

      const itens = g.itens.map(function (x, i) {
        const p = F.pratoDe(x.item.pratoId);
        const v = F.variacaoDe(p, x.item.varId);
        const etapa = linha.etapas[i];
        const idx = D.ETAPAS.indexOf(etapa);
        const lugar = D.indiceNaFornada(x.pedido, x.indice) + 1;
        const barras = D.ETAPAS.map(function (e, k) {
          return '<li data-feita="' + (k <= idx ? 'sim' : 'nao') + '" data-agora="' + (k === idx ? 'sim' : 'nao') + '"></li>';
        }).join('');
        return '<li class="etapa-item">' +
          '<div class="etapa-item__topo">' +
            '<span class="etapa-item__nome">' + esc(D.L(p.nome)) +
              (v ? ' <span class="etapa-item__lugar">· ' + esc(D.L(v.rot)) + '</span>' : '') +
            '</span>' +
            '<span class="etapa-item__lugar">' + esc(D.t('acomp.lugar', { n: lugar })) + '</span>' +
          '</div>' +
          '<span class="etapa-item__agora">' + D.t('etapa.' + etapa) + '</span>' +
          '<ol class="etapas" aria-hidden="true">' + barras + '</ol>' +
        '</li>';
      }).join('');

      return '<article class="grupo' + (servida ? ' grupo--servido' : '') + '">' +
        '<div class="grupo__cabeca">' +
          '<h2 class="grupo__titulo">' + esc(D.t('acomp.fornada', { h: h })) + '</h2>' +
          '<p class="grupo__tempo" data-conta="' + g.fornada + '" data-formato="restante"></p>' +
        '</div>' +
        '<div class="grupo__bandeja">' + banda(estado) + '</div>' +
        '<p class="grupo__seus">' + esc(plural(n, 'acomp.seusLugaresUm', 'acomp.seusLugares')) + '</p>' +
        '<ul class="grupo__itens">' + itens + '</ul>' +
        '<p class="grupo__demo">' + D.t('acomp.demo') + '</p>' +
      '</article>';
    }).join('');
  }

  function atualizarContas(agora) {
    document.querySelectorAll('[data-conta]').forEach(function (el) {
      const ts = Number(el.getAttribute('data-conta'));
      const formato = el.getAttribute('data-formato');
      const falta = ts - agora;
      let txt;
      if (formato === 'restante') {
        txt = falta > 0 ? D.t('tempo.restante', { t: D.mmss(falta) }) : D.t('tempo.servido');
      } else {
        txt = falta > 0 ? D.t('fornada.em', { t: D.mmss(falta) }) : D.t('fornada.agora');
      }
      if (el.textContent !== txt) el.textContent = txt;
    });
  }

  /* ───────── barra de baixo ───────── */
  function desenharBarra() {
    const itens = D.carrinho().itens;
    const fornada = D.fornadaEscolhida();
    let texto = plural(itens.length, 'carrinho.lugarUm', 'carrinho.lugares');
    if (itens.length && fornada) texto += ' · ' + D.t('fornada.curta', { h: D.hora(fornada) });
    barraLugares.textContent = texto;
    barraTotal.textContent = D.reais(D.totalDoCarrinho());
    barra.hidden = tela !== 'montar';
    document.body.classList.toggle('sem-barra', tela !== 'montar');
  }

  function desenharAbas() {
    const grupos = D.fornadasComPedidos();
    const ativos = grupos.filter(function (g) { return !D.fornadaServida(g.fornada, Date.now()); }).length;
    contaPedidos.hidden = ativos === 0;
    contaPedidos.textContent = String(ativos);
  }

  /* ───────── tela ───────── */
  function mostrarTela(nova, doHash) {
    tela = nova;
    abaMontar.setAttribute('aria-selected', String(nova === 'montar'));
    abaAcompanhar.setAttribute('aria-selected', String(nova === 'acompanhar'));
    painelMontar.hidden = nova !== 'montar';
    painelAcompanhar.hidden = nova !== 'acompanhar';
    if (!doHash) {
      try {
        if (location.hash !== '#' + nova) history.replaceState(null, '', '#' + nova);
      } catch (e) { /* origem sem histórico: segue sem mexer na URL */ }
    }
    pintarTudo(Date.now());
  }

  function pintarTudo(agora) {
    desenharAbas();
    desenharPratos();
    desenharCarrinho();
    desenharFornadas(agora);
    desenharGrupos(agora);
    desenharBarra();
    atualizarContas(agora);
    const av = D.aviso();
    if (av && av.tipo === 'remarcado') {
      avisoEl.textContent = D.t('remarcado', { de: D.hora(av.de), para: D.hora(av.para) });
      avisoEl.hidden = false;
    } else {
      avisoEl.hidden = true;
    }
  }

  /* ───────── folha de variação ───────── */
  function tentarAbrirFolha(pratoId) {
    const p = F.pratoDe(pratoId);
    if (!p) return;
    if (D.carrinho().itens.length >= F.LUGARES) {
      mostrarErro(D.t('erro.seis'));
      return;
    }
    abrirFolha(p);
  }

  function abrirFolha(p) {
    pratoNaFolha = p;
    folhaTitulo.textContent = D.L(p.nome);

    const alerge = p.alerge.length
      ? '<p class="folha__alergia"><span>' + D.t('folha.contem') + '</span>' +
        p.alerge.map(function (a) {
          return '<span class="etq">' + esc(D.L(FM.alergenicos[a])) + '</span>';
        }).join('') + '</p>'
      : '';

    const opcoes = p.vars.map(function (v, i) {
      return '<label class="opcao">' +
        '<input type="radio" name="variacao" value="' + v.id + '"' + (i === 0 ? ' checked' : '') + '>' +
        '<span class="opcao__corpo"><span>' + esc(D.L(v.rot)) + '</span><b>' + D.reais(p.preco + v.mais) + '</b></span>' +
      '</label>';
    }).join('');

    folhaCorpo.innerHTML =
      '<div class="folha__peca">' +
        '<div>' + FM.pratoSVG(p.arte, { seed: p.id, sombra: true }) + '</div>' +
        '<div>' +
          '<p class="folha__hist">' + esc(D.L(p.historia)) + '</p>' +
          alerge +
        '</div>' +
      '</div>' +
      '<fieldset><legend>' + D.t('folha.titulo') + '</legend>' + opcoes + '</fieldset>';

    if (typeof folha.showModal === 'function') folha.showModal();
    else folha.setAttribute('open', '');
  }

  function fecharFolha() {
    if (typeof folha.close === 'function') folha.close();
    else folha.removeAttribute('open');
  }

  /* ───────── eventos ───────── */
  listaPratos.addEventListener('click', function (ev) {
    const b = ev.target.closest('button[data-prato]');
    if (b) tentarAbrirFolha(b.getAttribute('data-prato'));
  });

  campoBusca.addEventListener('input', function () {
    busca = campoBusca.value;
    desenharPratos();
  });

  carrinhoEl.addEventListener('click', function (ev) {
    const b = ev.target.closest('button[data-uid]');
    if (!b) return;
    D.remover(b.getAttribute('data-uid'));
    limparErro();
  });

  btnEsvaziar.addEventListener('click', function () {
    D.esvaziar();
    limparErro();
  });

  fornadasEl.addEventListener('change', function (ev) {
    const input = ev.target.closest('input[name="fornada"]');
    if (!input) return;
    const r = D.escolherFornada(Number(input.value));
    if (!r.ok) mostrarErro(D.t(r.motivo));
    else limparErro();
  });

  folhaAdd.addEventListener('click', function () {
    if (!pratoNaFolha) return;
    const marcado = folhaCorpo.querySelector('input[name="variacao"]:checked');
    const r = D.adicionar(pratoNaFolha.id, marcado ? marcado.value : null);
    fecharFolha();
    if (!r.ok) mostrarErro(D.t(r.motivo));
    else {
      limparErro();
      toast(D.t('toast.add', { prato: D.L(pratoNaFolha.nome) }));
    }
  });

  $('folhaFechar').addEventListener('click', fecharFolha);
  folha.addEventListener('click', function (ev) {
    if (ev.target === folha) fecharFolha();
  });

  btnConfirmar.addEventListener('click', function () {
    limparErro();
    const r = D.confirmar();
    if (!r.ok) {
      mostrarErro(D.t(r.motivo));
      return;
    }
    mostrarTela('acompanhar');
    if (r.motivo) toast(D.t(r.motivo));
    else toast(D.t('ok.texto', { h: D.hora(r.pedido.fornada) }));
  });

  $('btnIrMontar').addEventListener('click', function () {
    mostrarTela('montar');
  });

  btnApagar.addEventListener('click', function () {
    D.apagarServidos();
    limparErro();
    toast(D.t('acomp.apagado'));
  });

  abaMontar.addEventListener('click', function () { mostrarTela('montar'); });
  abaAcompanhar.addEventListener('click', function () { mostrarTela('acompanhar'); });

  document.querySelector('.abas').addEventListener('keydown', function (ev) {
    if (ev.key !== 'ArrowRight' && ev.key !== 'ArrowLeft') return;
    ev.preventDefault();
    const alvo = (tela === 'montar') ? abaAcompanhar : abaMontar;
    alvo.focus();
    alvo.click();
  });

  $('btnIdioma').addEventListener('click', function () {
    D.trocarIdioma();
    D.traducaoEstatica();
    assinaturas.pratos = assinaturas.carrinho = assinaturas.fornadas = assinaturas.grupos = '';
    pintarTudo(Date.now());
  });

  window.addEventListener('hashchange', function () {
    const alvo = location.hash === '#acompanhar' ? 'acompanhar' : 'montar';
    if (alvo !== tela) mostrarTela(alvo, true);
  });

  D.aoMudar(function () {
    pintarTudo(Date.now());
  });

  /* ───────── de onde a pessoa veio ───────── */
  function telaInicial() {
    if (location.hash === '#acompanhar') return 'acompanhar';
    if (location.hash === '#montar') return 'montar';
    if (D.carrinho().itens.length > 0) return 'montar';
    if (D.fornadasComPedidos().length > 0) return 'acompanhar';
    return 'montar';
  }

  /* ───────── começo ───────── */
  D.traducaoEstatica();
  F.ajustarFornada(Date.now());
  mostrarTela(telaInicial(), true);
  atualizarContas(Date.now());

  let veioDePrato = null;
  try {
    const params = new URLSearchParams(location.search);
    veioDePrato = params.get('prato');
  } catch (e) { veioDePrato = null; }

  if (veioDePrato && F.pratoDe(veioDePrato)) {
    mostrarTela('montar', true);
    tentarAbrirFolha(veioDePrato);
    try { history.replaceState(null, '', location.pathname + '#montar'); } catch (e) { /* nada */ }
  }

  /* ───────── um segundo de cada vez ───────── */
  D.aoTicar(function (agora) {
    F.ajustarFornada(agora);
    desenharFornadas(agora);
    desenharGrupos(agora);
    atualizarContas(agora);
    desenharAbas();
  });
})();
