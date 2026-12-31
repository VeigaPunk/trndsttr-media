/* =========================================================
   Bar Quinto Risco — app da comanda
   Entrar pela mesa, pedir em dois toques, repetir a última
   rodada com "Mais uma" e fechar do jeito que a mesa quiser.
   Toda a gravação é local (localStorage) e cada toque é travado
   por alguns milissegundos, para toque duplo não virar risco dobrado.
   ========================================================= */
(function () {
  'use strict';

  var D = window.QR_DADOS;
  var A = window.QR_ARTE;
  var I = window.QR_IDIOMA;
  var C = window.QR_COMANDA;

  var estado = null;         /* a comanda da mesa */
  var tela = 'entrar';       /* entrar | pedir | comanda | fechar */
  var busca = '';
  var catAtiva = 'todas';
  var acompanhantes = [];
  var folha = null;          /* {id, itemId, qtd, pessoaId} */
  var folhaSeq = 0;
  var travas = {};
  var enviou = false;
  var falhaSalvar = false;
  var avisoTimer = null;
  var destaqueTotalTimer = null;
  var ultimaAdicao = null;   /* {pessoaId, antes} — só vale para um desenho */
  var ultimoMaisUma = null;  /* {qtd} — riscos que aparecem no próprio botão */
  var novaPessoa = '';
  var ultimoFoco = null;

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function normalizar(s) {
    return String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }
  function mesaBonita(m) { return ('0' + String(m)).slice(-2); }

  var el = {
    entrar: $('tela-entrar'), mesa: $('tela-mesa'), barra: $('app-barra'),
    pedir: $('vista-pedir'), comanda: $('vista-comanda'), fechar: $('vista-fechar'),
    lista: $('app-lista'), chips: $('app-chips'), busca: $('app-busca'),
    comandaConteudo: $('comanda-conteudo'), fecharConteudo: $('fechar-conteudo'),
    avisoBarra: $('aviso-barra'), avisoMarca: $('aviso-marca'), avisoTexto: $('aviso-texto'),
    avisoSalvar: $('aviso-salvar'),
    folhaFundo: $('folha-fundo'), folha: $('folha'),
    form: $('form-entrar'), campoMesa: $('campo-mesa'), campoNome: $('campo-nome'),
    erroMesa: $('erro-mesa'), erroNome: $('erro-nome'),
    acompanhe: $('acompanhe'), conflito: $('entrar-conflito'),
    conflitoTexto: $('conflito-texto'), btnContinuar: $('btn-continuar'),
    maisuma: $('btn-maisuma'), maisumaRotulo: $('btn-maisuma-rotulo'),
    maisumaSub: $('maisuma-sub'), maisumaRisco: $('maisuma-risco'), abaConta: $('aba-conta'),
    mesaTitulo: $('mesa-titulo'), mesaHora: $('mesa-hora'),
    entrarLapis: $('entrar-lapis'), topoLapis: $('topo-lapis'),
    abaFechar: document.querySelector('[data-aba-fechar]')
  };

  /* ---------------- utilidades ---------------- */
  function pode(chave, ms) {
    var t = Date.now();
    if (travas[chave] && t - travas[chave] < ms) return false;
    travas[chave] = t;
    return true;
  }

  function persistir() {
    if (!estado) return false;
    var ok = C.salvar(estado);
    if (!ok && !falhaSalvar) {
      falhaSalvar = true;
      el.avisoSalvar.hidden = false;
    }
    return ok;
  }

  /* Aviso na faixa abaixo do topo: empurra o conteúdo para baixo, nunca flutua
     por cima do total nem de botão e não captura toques. Some sozinho. */
  function avisar(texto, iconeQtd) {
    if (!el.avisoBarra) return;
    el.avisoTexto.textContent = texto;
    el.avisoMarca.innerHTML = iconeQtd
      ? A.riscos(Math.min(iconeQtd, 5), { rotulo: '' })
      : '';
    el.avisoMarca.hidden = !iconeQtd;
    el.avisoBarra.hidden = false;
    clearTimeout(avisoTimer);
    avisoTimer = setTimeout(function () {
      el.avisoBarra.hidden = true;
    }, 2400);
  }

  function esconderAviso() {
    clearTimeout(avisoTimer);
    if (el.avisoBarra) el.avisoBarra.hidden = true;
  }

  /* destaca o total mudando na hora (só cor, sem movimento em reduced-motion) */
  function destacarTotal() {
    var elT = el.comandaConteudo ? el.comandaConteudo.querySelector('.comanda__total') : null;
    if (!elT) return;
    elT.classList.remove('total-mudou');
    /* força reflow para permitir repetir o destaque em pedidos seguidos */
    void elT.offsetWidth;
    elT.classList.add('total-mudou');
    clearTimeout(destaqueTotalTimer);
    destaqueTotalTimer = setTimeout(function () {
      elT.classList.remove('total-mudou');
    }, 700);
  }

  function textoRiscos(n) {
    if (!n) return I.t('app.comanda.riscos.zero');
    if (n === 1) return I.t('app.comanda.risco.um');
    return I.t('app.comanda.riscos', { n: n });
  }

  function pessoaPorId(id) {
    for (var i = 0; i < estado.pessoas.length; i++) if (estado.pessoas[i].id === id) return estado.pessoas[i];
    return null;
  }

  function euId() {
    return (estado.euId && pessoaPorId(estado.euId)) ? estado.euId : estado.pessoas[0].id;
  }

  function contarRiscosDe(pessoaId) {
    var n = 0;
    for (var i = 0; i < estado.itens.length; i++) if (estado.itens[i].pessoaId === pessoaId) n++;
    return n;
  }

  function anotarAdicao(pessoaId, antes) {
    ultimaAdicao = { pessoaId: pessoaId, antes: antes };
  }

  /* destrava o botão de idioma a cada toque real (a trava fica no i18n.js) */

  /* ---------------- marca ---------------- */
  function renderMarca() {
    document.querySelectorAll('[data-marca-risco]').forEach(function (elM) {
      elM.innerHTML = A.marca(false);
    });
    if (el.maisumaRisco) el.maisumaRisco.innerHTML = A.riscos(5, { quinto: true, seed: 19 });
    if (el.entrarLapis) el.entrarLapis.innerHTML = A.lapis('lapis--grande');
    if (el.topoLapis) el.topoLapis.innerHTML = A.lapis('lapis--pequeno');
  }

  /* ---------------- tela de entrada ---------------- */
  function lerMesa() {
    var v = el.campoMesa.value.replace(/\D/g, '');
    var n = parseInt(v, 10);
    return (v && n >= 1 && n <= 99) ? String(n) : null;
  }

  function mostrarErro(qual, msg) {
    var erro = qual === 'mesa' ? el.erroMesa : el.erroNome;
    var campo = qual === 'mesa' ? el.campoMesa : el.campoNome;
    if (msg) {
      erro.textContent = msg;
      erro.hidden = false;
      campo.setAttribute('aria-invalid', 'true');
    } else {
      erro.textContent = '';
      erro.hidden = true;
      campo.removeAttribute('aria-invalid');
    }
  }

  function renderAcompanhantes() {
    el.acompanhe.innerHTML = acompanhantes.map(function (nome, i) {
      return '<li class="acompanhe__linha">' +
        '<input class="campo__entrada" type="text" maxlength="24" autocomplete="off" data-indice="' + i + '" ' +
        'aria-label="' + esc(I.t('app.entrar.acompanhe.titulo')) + ' ' + (i + 1) + '" ' +
        'placeholder="' + esc(I.t('app.entrar.nome.rotulo')) + '" value="' + esc(nome) + '">' +
        '<button class="icone-btn" type="button" data-acao="tirar-acompanhante" data-indice="' + i + '" ' +
        'aria-label="' + esc(I.t('app.entrar.remover')) + '">×</button>' +
        '</li>';
    }).join('');
  }

  function renderEntrar() {
    if (estado && estado.estado === 'aberta') {
      el.conflito.hidden = false;
      el.conflitoTexto.textContent = I.t('app.entrar.conflito', { mesa: mesaBonita(estado.mesa) });
      el.btnContinuar.textContent = I.t('app.entrar.continuar', { mesa: mesaBonita(estado.mesa) });
    } else {
      el.conflito.hidden = true;
    }
    renderAcompanhantes();
  }

  function sincronizarAcompanhantes() {
    var campos = el.acompanhe.querySelectorAll('input');
    for (var i = 0; i < campos.length && i < acompanhantes.length; i++) {
      acompanhantes[i] = campos[i].value;
    }
  }

  function addAcompanhante() {
    if (!pode('acomp-add', 450)) return;
    sincronizarAcompanhantes();
    if (acompanhantes.length >= C.MAX_PESSOAS - 1) {
      avisar(I.t('app.comanda.pessoas.limite'));
      return;
    }
    acompanhantes.push('');
    renderAcompanhantes();
    var campos = el.acompanhe.querySelectorAll('input');
    if (campos.length) campos[campos.length - 1].focus();
  }

  function tirarAcompanhante(indice) {
    if (isNaN(indice)) return;
    if (!pode('acomp-rm', 450)) return;
    sincronizarAcompanhantes();
    acompanhantes.splice(indice, 1);
    renderAcompanhantes();
  }

  function enviarForm(ev) {
    ev.preventDefault();
    enviou = true;
    var mesa = lerMesa();
    var nome = el.campoNome.value.trim().replace(/\s+/g, ' ');

    mostrarErro('mesa', mesa ? null : I.t('app.entrar.mesa.erro'));
    mostrarErro('nome', nome.length >= 2 ? null : I.t('app.entrar.nome.erro'));

    if (!mesa) { el.campoMesa.focus(); return; }
    if (nome.length < 2) { el.campoNome.focus(); return; }
    if (!pode('entrar', 600)) return;

    sincronizarAcompanhantes();
    var extras = acompanhantes.map(function (n) { return n.trim(); }).filter(function (n) { return n.length > 0; });

    if (estado && estado.estado === 'aberta' && estado.mesa !== mesa) {
      confirmarTroca(mesa, nome, extras);
      return;
    }
    abrirComanda(mesa, nome, extras);
  }

  function abrirComanda(mesa, nome, extras) {
    var entrandoNaExistente = estado && estado.estado === 'aberta' && estado.mesa === mesa;
    if (entrandoNaExistente) {
      juntarPessoas([nome].concat(extras));
    } else {
      estado = C.nova(mesa);
      var primeira = C.addPessoa(estado, nome);
      if (primeira.ok) estado.euId = primeira.pessoa.id;
      extras.forEach(function (n) { C.addPessoa(estado, n); });
      persistir();
    }
    acompanhantes = [];
    enviou = false;
    el.campoNome.value = '';
    mostrarErro('mesa', null);
    mostrarErro('nome', null);
    ultimaAdicao = null;
    tela = (estado.itens.length || entrandoNaExistente) ? 'comanda' : 'pedir';
    mostrar();
    window.scrollTo(0, 0);
  }

  function juntarPessoas(nomes) {
    nomes.forEach(function (n) {
      var limpo = String(n || '').trim();
      if (!limpo) return;
      for (var i = 0; i < estado.pessoas.length; i++) {
        if (normalizar(estado.pessoas[i].nome) === normalizar(limpo)) {
          estado.euId = estado.pessoas[i].id;
          return;
        }
      }
      var r = C.addPessoa(estado, limpo);
      if (r.ok) estado.euId = r.pessoa.id;
    });
    persistir();
  }

  function confirmarTroca(mesaNova, nome, extras) {
    var r = C.resumo(estado, D);
    abrirFolha(
      '<h2 class="folha__titulo" id="folha-titulo">' + esc(I.t('app.confirmar.titulo', { mesa: mesaBonita(estado.mesa) })) + '</h2>' +
      '<p class="folha__texto">' + esc(I.t('app.confirmar.texto', { n: r.riscos, nova: mesaBonita(mesaNova) })) + '</p>',
      '<button class="botao botao--lata botao--bloco" type="button" data-acao="apagar-abrir" data-foco ' +
      'data-mesa="' + esc(mesaNova) + '" data-nome="' + esc(nome) + '" data-extras="' + esc(JSON.stringify(extras)) + '">' +
      esc(I.t('app.confirmar.sim', { nova: mesaBonita(mesaNova) })) + '</button>' +
      '<button class="botao botao--texto botao--bloco folha__cancelar" type="button" data-acao="fechar-folha">' +
      esc(I.t('app.confirmar.nao', { mesa: mesaBonita(estado.mesa) })) + '</button>'
    );
  }

  function apagarEAbrir(botao) {
    if (!pode('apagar', 600)) return;
    var mesa = botao.getAttribute('data-mesa');
    var nome = botao.getAttribute('data-nome');
    var extras = [];
    try { extras = JSON.parse(botao.getAttribute('data-extras') || '[]'); } catch (e) { extras = []; }
    fecharFolha();
    estado = null;
    C.apagar();
    abrirComanda(mesa, nome, extras);
  }

  /* ---------------- folha (item e confirmação) ---------------- */
  function abrirFolha(html, rodapeHtml) {
    ultimoFoco = document.activeElement;
    el.folha.innerHTML =
      '<div class="folha__corpo">' + html + '</div>' +
      (rodapeHtml ? '<div class="folha__rodape">' + rodapeHtml + '</div>' : '');
    el.folhaFundo.hidden = false;
    document.body.style.overflow = 'hidden';
    var alvo = el.folha.querySelector('[data-foco]') || el.folha.querySelector('button, input') || el.folha;
    if (alvo) alvo.focus();
  }

  function fecharFolha() {
    el.folhaFundo.hidden = true;
    document.body.style.overflow = '';
    folha = null;
    if (ultimoFoco && typeof ultimoFoco.focus === 'function') {
      try { ultimoFoco.focus(); } catch (e) { /* ignora */ }
    }
    ultimoFoco = null;
  }

  function htmlFolhaItemCorpo(item) {
    var quem = '';
    if (estado.pessoas.length > 1) {
      quem = '<div class="folha__bloco">' +
        '<p class="folha__rotulo">' + esc(I.t('app.folha.quem')) + '</p>' +
        '<div class="chips chips--papel">' + estado.pessoas.map(function (p) {
          return '<button class="chip" type="button" data-acao="folha-pessoa" data-pessoa="' + esc(p.id) + '" ' +
            'aria-pressed="' + (p.id === folha.pessoaId) + '">' + esc(p.nome) + '</button>';
        }).join('') + '</div>' +
        '</div>';
    }
    return '<div class="folha__topo">' +
        '<span class="folha__arte">' + A.arte(item.arte) + '</span>' +
        '<button class="folha__fechar" type="button" data-acao="fechar-folha" aria-label="' + esc(I.t('app.folha.fechar')) + '">×</button>' +
      '</div>' +
      '<h2 class="folha__titulo" id="folha-titulo">' + esc(I.par(item.nome)) + '</h2>' +
      '<p class="folha__desc">' + esc(I.par(item.desc)) + '</p>' +
      '<div class="folha__bloco">' +
        '<p class="folha__rotulo">' + esc(I.t('app.folha.qtde')) + '</p>' +
        '<div class="passo-qtd">' +
          '<button class="icone-btn icone-btn--escuro" type="button" data-acao="folha-menos" aria-label="' + esc(I.t('app.folha.menos')) + '">−</button>' +
          '<span class="passo-qtd__num" id="folha-qtd">' + folha.qtd + '</span>' +
          '<button class="icone-btn icone-btn--escuro" type="button" data-acao="folha-mais" aria-label="' + esc(I.t('app.folha.mais')) + '">+</button>' +
        '</div>' +
      '</div>' +
      quem;
  }

  function htmlFolhaItemRodape(item) {
    return '<button class="botao botao--lata botao--bloco folha__add" id="folha-add" type="button" data-acao="folha-add" data-foco>' +
      esc(I.t('app.folha.add', { valor: I.preco(item.preco * folha.qtd) })) + '</button>';
  }

  function abrirItem(itemId) {
    var item = D.item(itemId);
    if (!item || !estado || !estado.pessoas.length) return;
    folha = { id: ++folhaSeq, itemId: itemId, qtd: 1, pessoaId: euId() };
    abrirFolha(htmlFolhaItemCorpo(item), htmlFolhaItemRodape(item));
  }

  function atualizarFolha() {
    if (!folha) return;
    var item = D.item(folha.itemId);
    var qtd = $('folha-qtd');
    if (qtd) qtd.textContent = folha.qtd;
    var botao = $('folha-add');
    if (botao) botao.textContent = I.t('app.folha.add', { valor: I.preco(item.preco * folha.qtd) });
    el.folha.querySelectorAll('[data-acao="folha-pessoa"]').forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-pessoa') === folha.pessoaId ? 'true' : 'false');
    });
  }

  function adicionarDaFolha() {
    if (!folha || !pode('add#' + folha.id, 500)) return;
    var item = D.item(folha.itemId);
    var pessoa = pessoaPorId(folha.pessoaId) || estado.pessoas[0];
    if (!item || !pessoa) return;
    var antes = contarRiscosDe(pessoa.id);
    var qtdPedida = folha.qtd;
    var rodada = C.addRodada(estado, { itemId: folha.itemId, pessoaId: pessoa.id, qtd: qtdPedida });
    if (!rodada) return;
    anotarAdicao(pessoa.id, antes);
    persistir();
    fecharFolha();
    avisar(I.t('app.aviso.add', { item: I.par(item.nome), pessoa: pessoa.nome }), qtdPedida);
    renderBarra();
    if (tela === 'comanda') {
      renderComanda();
      destacarTotal();
    }
  }

  function maisUma() {
    if (!pode('maisuma', 450)) return;
    if (!estado || !estado.ultimaRodada || estado.estado !== 'aberta') return;
    var r = estado.ultimaRodada;
    var item = D.item(r.itemId);
    var pessoa = pessoaPorId(r.pessoaId) || estado.pessoas[0];
    if (!item || !pessoa) return;
    var antes = contarRiscosDe(pessoa.id);
    C.repetirUltima(estado);
    /* resposta imediata: riscos da rodada riscando dentro do próprio botão */
    ultimoMaisUma = { qtd: r.qtd, seq: (ultimoMaisUma ? ultimoMaisUma.seq : 0) + 1 };
    anotarAdicao(pessoa.id, antes);
    persistir();
    renderBarra(true);
    avisar(I.t('app.aviso.maisumaCurto', { n: r.qtd, pessoa: pessoa.nome }), r.qtd);
    if (tela === 'comanda') {
      renderComanda();
      destacarTotal();
    } else {
      /* pulso na aba Comanda para mostrar que o risco chegou lá */
      var badge = el.abaConta;
      if (badge) {
        badge.classList.remove('badge-pulso');
        void badge.offsetWidth;
        badge.classList.add('badge-pulso');
      }
    }
  }

  /* ---------------- cardápio do app ---------------- */
  function renderChips() {
    var html = '<button class="chip" type="button" data-cat="todas" aria-pressed="' + (catAtiva === 'todas') + '">' +
      esc(I.t('cardapio.filtro.tudo')) + '</button>';
    D.CATEGORIAS.forEach(function (c) {
      html += '<button class="chip" type="button" data-cat="' + c.id + '" aria-pressed="' + (catAtiva === c.id) + '">' +
        esc(I.par(c.nome)) + '</button>';
    });
    el.chips.innerHTML = html;
  }

  function renderLista() {
    var termo = normalizar(busca);
    var partes = termo.split(/\s+/).filter(Boolean);
    var achados = D.ITENS.filter(function (it) {
      if (catAtiva !== 'todas' && it.cat !== catAtiva) return false;
      if (!partes.length) return true;
      var texto = normalizar([
        it.nome[0], it.nome[1], it.desc[0], it.desc[1],
        it.tags.map(function (t) {
          var e = D.ETIQUETAS[t] || ['', ''];
          return e[0] + ' ' + (e[1] || '');
        }).join(' ')
      ].join(' '));
      return partes.every(function (p) { return texto.indexOf(p) !== -1; });
    });

    if (!achados.length) {
      el.lista.innerHTML = '<p class="pedir-vazio">' +
        esc(busca.trim() ? I.t('cardapio.vazio.q', { q: busca.trim() }) : I.t('cardapio.vazio.filtro')) +
        ' ' + esc(I.t('cardapio.vazio.texto')) + '</p>';
      return;
    }

    el.lista.innerHTML = achados.map(function (it) {
      return '<button class="pedir__item" type="button" data-acao="item" data-item="' + it.id + '">' +
        '<span class="pedir__arte">' + A.arte(it.arte) + '</span>' +
        '<span class="pedir__texto">' +
          '<span class="pedir__nome">' + esc(I.par(it.nome)) + '</span>' +
          '<span class="pedir__desc">' + esc(I.par(it.desc)) + '</span>' +
          '<span class="pedir__rodape">' +
            '<span class="pedir__preco">' + esc(I.preco(it.preco)) + '</span>' +
            '<span class="pedir__mais" aria-hidden="true">+</span>' +
          '</span>' +
        '</span>' +
      '</button>';
    }).join('');
  }

  function renderPedir() {
    renderChips();
    renderLista();
  }

  /* ---------------- comanda ---------------- */
  function renderGente() {
    var linhas = estado.pessoas.map(function (p) {
      var n = estado.itens.filter(function (it) { return it.pessoaId === p.id; }).length;
      return '<li class="gente__linha">' +
        '<span class="gente__nome">' + esc(p.nome) +
          (p.id === euId() ? ' <span class="pessoa__eu">' + esc(I.t('app.comanda.voce')) + '</span>' : '') +
        '</span>' +
        '<span class="gente__riscos">' + esc(textoRiscos(n)) + '</span>' +
        '<button class="icone-btn" type="button" data-acao="remover-pessoa" data-pessoa="' + esc(p.id) + '" ' +
        'aria-label="' + esc(I.t('app.comanda.pessoas.remover', { nome: p.nome })) + '">×</button>' +
      '</li>';
    }).join('');

    return '<section class="gente">' +
      '<h3 class="gente__titulo">' + esc(I.t('app.comanda.pessoas.titulo')) + '</h3>' +
      '<ul class="gente__lista">' + linhas + '</ul>' +
      '<div class="gente__add">' +
        '<label class="sr" for="nova-pessoa">' + esc(I.t('app.comanda.pessoas.dica')) + '</label>' +
        '<input class="campo__entrada" id="nova-pessoa" type="text" maxlength="24" autocomplete="off" ' +
        'placeholder="' + esc(I.t('app.comanda.pessoas.dica')) + '" value="' + esc(novaPessoa) + '">' +
        '<button class="botao botao--sub-lapis" type="button" data-acao="add-pessoa">' + esc(I.t('app.comanda.pessoas.add')) + '</button>' +
      '</div>' +
    '</section>';
  }

  function renderComanda() {
    if (!estado) return;
    var r = C.resumo(estado, D);
    var adicao = ultimaAdicao;
    ultimaAdicao = null;   /* os riscos novos só animam uma vez, nunca a cada redesenho */

    var colunas = r.pessoas.map(function (p, idx) {
      var desde = (adicao && adicao.pessoaId === p.id) ? adicao.antes : null;
      var linhas = p.linhas.map(function (l) {
        var item = D.item(l.itemId);
        var uid = l.uids[l.uids.length - 1];
        return '<li>' +
          '<span class="pessoa__item-nome">' + l.qtd + '× ' + esc(I.par(item.nome)) + '</span>' +
          '<span class="pessoa__item-acoes">' +
            '<span class="pessoa__linha-preco">' + esc(I.preco(l.subtotal)) + '</span>' +
            '<button class="icone-btn icone-btn--escuro" type="button" data-acao="tirar" data-uid="' + esc(uid) + '" ' +
            'aria-label="' + esc(I.t('app.comanda.tirar', { item: I.par(item.nome) })) + '">−</button>' +
          '</span>' +
        '</li>';
      }).join('');

      return '<section class="pessoa' + (idx > 0 ? ' pessoa--dividida' : '') + '">' +
        '<h3 class="pessoa__nome">' + esc(p.nome) +
          (p.id === euId() ? ' <span class="pessoa__eu">' + esc(I.t('app.comanda.voce')) + '</span>' : '') +
        '</h3>' +
        '<div class="pessoa__riscos-area">' +
          (p.riscos
            ? '<div class="pessoa__riscos">' + A.riscos(p.riscos, { animarDesde: desde, rotulo: textoRiscos(p.riscos), seed: 7 + idx * 31 }) + '</div>'
            : '<p class="pessoa__vazio">' + esc(I.t('app.comanda.riscos.zero')) + '</p>') +
        '</div>' +
        (linhas ? '<ul class="pessoa__itens">' + linhas + '</ul>' : '') +
        '<p class="pessoa__total">' + esc(I.preco(p.subtotal)) + '</p>' +
      '</section>';
    }).join('');

    el.comandaConteudo.innerHTML =
      '<section class="comanda' + (r.riscos ? '' : ' comanda--vazia') + '">' +
        '<div class="comanda__cabeca">' +
          '<div class="comanda__titulo-grupo">' +
            '<span class="comanda__carimbo">' + esc(I.t('app.comanda.carimbo')) + '</span>' +
            '<h2>' + esc(I.t('app.mesa.titulo', { mesa: mesaBonita(estado.mesa) })) + '</h2>' +
            '<p class="comanda__riscos">' + esc(textoRiscos(r.riscos)) + '</p>' +
          '</div>' +
          '<span class="comanda__lapis" aria-hidden="true">' + A.lapis() + '</span>' +
        '</div>' +
        '<div class="comanda__colunas comanda__colunas--' + (r.pessoas.length === 1 ? '1' : '2') + '">' + colunas + '</div>' +
        '<div class="comanda__rodape">' +
          '<p class="comanda__total"><span>' + esc(I.t('app.comanda.total')) + '</span><strong>' +
            esc(I.preco(r.total)) + '</strong></p>' +
          '<p class="comanda__nota">' + esc(I.t('cardapio.nota')) + '</p>' +
          (estado.estado === 'aberta' && r.riscos
            ? '<button class="botao botao--grafite botao--bloco" type="button" data-acao="abrir-fechar">' +
              esc(I.t('app.comanda.fechar')) + '</button>'
            : '') +
        '</div>' +
      '</section>' +
      (!r.riscos
        ? '<div class="comanda-vazia">' +
            '<h2>' + esc(I.t('app.comanda.vazia.titulo')) + '</h2>' +
            '<p>' + esc(I.t('app.comanda.vazia.texto')) + '</p>' +
            '<button class="botao botao--sub-lapis" type="button" data-acao="ir" data-vista="pedir">' +
              esc(I.t('app.comanda.vazia.cta')) + '</button>' +
          '</div>'
        : '') +
      renderGente();
  }

  function tirarRisco(uid) {
    /* trava global: duplo toque no botão − (que muda de uid ao redesenhar) tira só 1 risco */
    if (!pode('tirar-qualquer', 420)) return;
    var tirado = C.removerUm(estado, uid);
    if (!tirado) return;
    ultimaAdicao = null;
    persistir();
    var item = D.item(tirado.itemId);
    if (item) avisar(I.t('app.aviso.tirou', { item: I.par(item.nome) }));
    renderComanda();
    destacarTotal();
    renderBarra();
  }

  function adicionarPessoaNaComanda() {
    if (!pode('pessoa-add', 400)) return;
    var campo = $('nova-pessoa');
    var nome = (campo ? campo.value : novaPessoa).trim();
    var r = C.addPessoa(estado, nome);
    if (!r.ok) {
      avisar(r.motivo === 'limite' ? I.t('app.comanda.pessoas.limite') : I.t('app.comanda.pessoas.sem.nome'));
      return;
    }
    novaPessoa = '';
    persistir();
    avisar(I.t('app.aviso.entrou', { nome: r.pessoa.nome }));
    renderComanda();
    var campo = $('nova-pessoa');
    if (campo) campo.focus();
  }

  function removerPessoaDaComanda(id) {
    if (!pode('pessoa-rem#' + id, 400)) return;
    var r = C.removerPessoa(estado, id);
    if (!r.ok) {
      if (r.motivo === 'tem-itens') {
        var p = pessoaPorId(id);
        avisar(I.t('app.comanda.pessoas.bloqueio', { nome: p ? p.nome : '', n: r.quantos }));
      } else if (r.motivo === 'ultima') {
        avisar(I.t('app.comanda.pessoas.ultima'));
      }
      return;
    }
    persistir();
    avisar(I.t('app.aviso.saiu', { nome: r.nome }));
    renderComanda();
    renderBarra();
  }

  /* ---------------- fechar a conta ---------------- */
  /* caixa marcável de papel a lápis (quadradinho desenhado + X feito à mão) */
  function caixaLapis(marcado, quadradoExtra) {
    return '<span class="caixa-lapis' + (marcado ? ' caixa-lapis--on' : '') + (quadradoExtra ? ' ' + quadradoExtra : '') + '" aria-hidden="true">' +
      '<svg viewBox="0 0 32 32" focusable="false">' +
      '<path class="caixa-lapis__quadrado" d="M3.4 3.1 L28.6 2.6 L29.1 28.8 L2.8 29.2 Z"/>' +
      (marcado
        ? '<path class="caixa-lapis__x" d="M7.2 8.4 Q16 14.5 24.6 23.8" pathLength="10"/>' +
          '<path class="caixa-lapis__x caixa-lapis__x--2" d="M24.4 7.6 Q15.2 16.8 7.4 24.2" pathLength="10"/>'
        : '') +
      '</svg>' +
    '</span>';
  }

  function opcaoModo(valor, chaveTitulo, chaveSub) {
    var marcado = estado.modo === valor;
    return '<label class="opcao-papel' + (marcado ? ' opcao-papel--on' : '') + '">' +
      '<input type="radio" name="modo" value="' + valor + '"' + (marcado ? ' checked' : '') + '>' +
      caixaLapis(marcado) +
      '<span class="opcao-papel__texto">' +
        '<span class="opcao-papel__titulo">' + esc(I.t(chaveTitulo)) + '</span>' +
        '<span class="opcao-papel__sub">' + esc(chaveSub) + '</span>' +
      '</span>' +
    '</label>';
  }

  function atualizarResumoFechar(destaque) {
    var alvo = $('fechar-resumo');
    if (!alvo) return;
    var f = C.fechamento(estado, D);
    alvo.innerHTML =
      '<div class="fechar__resumo">' +
        f.linhas.map(function (l) {
          return '<div class="fechar__linha">' +
            '<span class="fechar__nome">' + esc(l.nome) + '</span>' +
            '<strong class="fechar__valor' + (destaque ? ' valor-mudou' : '') + '" data-pessoa-valor="' + esc(l.id) + '">' + esc(I.preco(l.valor)) + '</strong>' +
          '</div>';
        }).join('') +
        '<div class="fechar__linha fechar__linha--detalhe"><span>' + esc(I.t('app.fechar.subtotal')) + '</span><strong>' + esc(I.preco(f.subtotal)) + '</strong></div>' +
        (f.gorjeta
          ? '<div class="fechar__linha fechar__linha--detalhe"><span>' + esc(I.t('app.fechar.gorjeta.valor')) + '</span><strong>' + esc(I.preco(f.gorjetaValor)) + '</strong></div>'
          : '') +
        '<div class="fechar__linha fechar__linha--total"><span>' + esc(I.t('app.fechar.total')) + '</span><strong>' + esc(I.preco(f.total)) + '</strong></div>' +
      '</div>';
    if (el.maisumaSub && tela === 'fechar' && estado.estado === 'aberta') {
      el.maisumaSub.textContent = I.t('app.fechar.total') + ': ' + I.preco(f.total);
    }
  }

  function renderFechar() {
    if (!estado) return;

    if (estado.estado === 'fechada') {
      var f = C.fechamento(estado, D);
      var res = C.resumo(estado, D);
      var pessoasItens = res.pessoas.map(function (p) {
        var linhaF = f.linhas.filter(function (x) { return x.id === p.id; })[0] || { valor: 0, subtotal: p.subtotal };
        return { nome: p.nome, riscos: p.riscos, subtotal: p.subtotal, valor: linhaF.valor };
      });

      el.fecharConteudo.innerHTML =
        '<section class="recibo" data-od-id="conta-fechada" aria-label="' + esc(I.t('app.recibo.titulo', { mesa: mesaBonita(estado.mesa) })) + '">' +
          '<div class="recibo__topo">' +
            '<p class="recibo__casa">Bar Quinto Risco</p>' +
            '<h2 class="recibo__titulo">' + esc(I.t('app.recibo.titulo', { mesa: mesaBonita(estado.mesa) })) + '</h2>' +
            '<p class="recibo__hora">' + esc(I.hora(estado.criadaEm)) + ' · ' + esc(I.t('app.comanda.carimbo')) + '</p>' +
          '</div>' +
          '<ul class="recibo__pessoas">' +
            pessoasItens.map(function (p, i) {
              return '<li class="recibo__pessoa">' +
                '<div class="recibo__pessoa-linha">' +
                  '<span class="recibo__nome">' + esc(p.nome) + '</span>' +
                  '<strong class="recibo__valor">' + esc(I.preco(p.valor)) + '</strong>' +
                '</div>' +
                '<div class="recibo__riscos">' +
                  (p.riscos
                    ? A.riscos(p.riscos, { rotulo: textoRiscos(p.riscos), seed: 11 + i * 23 })
                    : '<span class="recibo__semriscos">' + esc(I.t('app.comanda.riscos.zero')) + '</span>') +
                '</div>' +
                (estado.modo === 'igual' || estado.gorjeta
                  ? '<p class="recibo__base">' + esc(textoRiscos(p.riscos)) + ' · ' + esc(I.t('app.fechar.subtotal')) + ': ' + esc(I.preco(p.subtotal)) + '</p>'
                  : '') +
              '</li>';
            }).join('') +
          '</ul>' +
          '<div class="recibo__totais">' +
            '<p class="recibo__detalhe"><span>' + esc(I.t('app.fechar.subtotal')) + '</span><strong>' + esc(I.preco(f.subtotal)) + '</strong></p>' +
            (f.gorjeta ? '<p class="recibo__detalhe"><span>' + esc(I.t('app.fechar.gorjeta.valor')) + '</span><strong>' + esc(I.preco(f.gorjetaValor)) + '</strong></p>' : '') +
            '<p class="recibo__total"><span>' + esc(I.t('app.fechar.total')) + '</span><strong>' + esc(I.preco(f.total)) + '</strong></p>' +
          '</div>' +
          '<p class="recibo__demo">' + esc(I.t('app.fechado.demo')) + '</p>' +
          '<p class="recibo__aviso">' + esc(I.t('app.fechado.aviso')) + '</p>' +
          '<div class="recibo__acoes">' +
            '<button class="botao botao--lata botao--bloco" type="button" data-acao="nova-comanda">' +
              esc(I.t('app.fechado.nova')) + '</button>' +
          '</div>' +
        '</section>';
      return;
    }

    el.fecharConteudo.innerHTML =
      '<section class="fechar" data-od-id="fechar-conta">' +
        '<h2>' + esc(I.t('app.fechar.titulo')) + '</h2>' +
        '<p class="fechar__sub">' + esc(I.t('app.fechar.sub')) + '</p>' +
        '<fieldset class="fechar__opcoes">' +
          '<legend class="fechar__legenda">' + esc(I.t('app.fechar.modo')) + '</legend>' +
          opcaoModo('cada', 'app.fechar.cada', I.t('app.fechar.cada.sub')) +
          opcaoModo('igual', 'app.fechar.igual', I.t('app.fechar.igual.sub', { n: estado.pessoas.length })) +
        '</fieldset>' +
        '<label class="opcao-papel opcao-papel--gorjeta' + (estado.gorjeta ? ' opcao-papel--on' : '') + '" id="label-gorjeta">' +
          '<input type="checkbox" id="chk-gorjeta"' + (estado.gorjeta ? ' checked' : '') + '>' +
          caixaLapis(estado.gorjeta) +
          '<span class="opcao-papel__texto">' +
            '<span class="opcao-papel__titulo">' + esc(I.t('app.fechar.gorjeta')) + '</span>' +
            '<span class="opcao-papel__sub">' + esc(I.t('app.fechar.gorjeta.sub')) + '</span>' +
          '</span>' +
        '</label>' +
        '<div id="fechar-resumo" aria-live="polite"></div>' +
        '<div class="fechar__acoes">' +
          '<button class="botao botao--grafite botao--bloco" type="button" data-acao="ir" data-vista="comanda">' +
            esc(I.t('app.fechar.voltar')) + '</button>' +
        '</div>' +
        '<p class="fechar__demo-nota">' + esc(I.t('app.fechar.rodapeDemo')) + '</p>' +
        '<p class="fechar__leis-nota">' + esc(I.t('app.fechar.rodapeLegal')) + '</p>' +
      '</section>';
    atualizarResumoFechar(false);
  }

  /* redesenha só as caixas a lápis e os valores (não recria os inputs -> toque continua leve) */
  function atualizarCaixasLapis() {
    var labels = el.fecharConteudo.querySelectorAll('.opcao-papel');
    labels.forEach(function (lb) {
      var input = lb.querySelector('input');
      var caixaAntiga = lb.querySelector('.caixa-lapis');
      var on = input.checked;
      lb.classList.toggle('opcao-papel--on', on);
      if (caixaAntiga) caixaAntiga.outerHTML = caixaLapis(on);
    });
  }

  function confirmarFechamento() {
    if (!pode('confirmar', 800)) return;
    if (!estado || !estado.itens.length) return;
    estado.estado = 'fechada';
    persistir();
    renderFechar();
    renderBarra();
    window.scrollTo(0, 0);
  }

  function novaComanda() {
    if (!pode('nova', 800)) return;
    estado = null;
    C.apagar();
    novaPessoa = '';
    acompanhantes = [];
    ultimaAdicao = null;
    falhaSalvar = false;
    el.avisoSalvar.hidden = true;
    el.campoNome.value = '';
    tela = 'entrar';
    mostrar();
    window.scrollTo(0, 0);
  }

  /* ---------------- topo e barra ---------------- */
  function renderTopo() {
    if (!estado) return;
    el.mesaTitulo.textContent = I.t('app.mesa.titulo', { mesa: mesaBonita(estado.mesa) });
    el.mesaHora.textContent = I.t('app.mesa.aberta', { hora: I.hora(estado.criadaEm) });
  }

  function renderIconeMaisUma(animaAgora, qtd) {
    if (!el.maisumaRisco) return;
    if (animaAgora && qtd) {
      /* os riscos da última rodada sendo riscados a lápis dentro do botão */
      el.maisumaRisco.innerHTML = A.riscos(qtd, { rotulo: '', animarDesde: 0, seed: 41 });
      el.maisumaRisco.classList.add('maisuma__risco--papel');
    } else {
      el.maisumaRisco.innerHTML = A.riscos(5, { seed: 19 });
      el.maisumaRisco.classList.remove('maisuma__risco--papel');
    }
  }

  function renderBarra(animaMaisUma) {
    if (!estado || tela === 'entrar') { el.barra.hidden = true; ajustarBarraCss(); return; }
    el.barra.hidden = false;

    var res = C.resumo(estado, D);
    var temRodada = !!estado.ultimaRodada && estado.estado === 'aberta';
    el.maisuma.hidden = false;
    el.maisuma.disabled = false;
    el.maisuma.removeAttribute('aria-disabled');

    if (animaMaisUma) {
      renderIconeMaisUma(true, ultimoMaisUma ? ultimoMaisUma.qtd : 1);
    } else {
      renderIconeMaisUma(false, 0);
    }

    if (tela === 'fechar') {
      if (estado.estado === 'fechada') {
        /* nunca colocar "apagar comanda" debaixo do dedo que acabou de confirmar */
        el.maisuma.hidden = true;
      } else {
        el.maisuma.setAttribute('data-acao', 'confirmar');
        el.maisuma.removeAttribute('data-vista');
        el.maisumaRotulo.textContent = I.t('app.fechar.confirmar');
        var f = C.fechamento(estado, D);
        el.maisumaSub.textContent = I.t('app.fechar.total') + ': ' + I.preco(f.total);
        if (!estado.itens.length) el.maisuma.disabled = true;
      }
    } else if (temRodada) {
      var r = estado.ultimaRodada;
      var item = D.item(r.itemId);
      var pessoa = pessoaPorId(r.pessoaId) || estado.pessoas[0];
      el.maisuma.setAttribute('data-acao', 'mais-uma');
      el.maisuma.removeAttribute('data-vista');
      el.maisumaRotulo.textContent = I.t('app.maisuma');
      el.maisumaSub.textContent = I.t('app.maisuma.sub', {
        item: item ? I.par(item.nome) : '',
        qtd: r.qtd,
        pessoa: pessoa ? pessoa.nome : ''
      });
    } else if (tela === 'comanda') {
      el.maisuma.setAttribute('data-acao', 'ir');
      el.maisuma.setAttribute('data-vista', 'pedir');
      el.maisumaRotulo.textContent = I.t('app.maisuma.primeira');
      el.maisumaSub.textContent = I.t('app.maisuma');
    } else {
      el.maisuma.setAttribute('data-acao', 'mais-uma');
      el.maisuma.removeAttribute('data-vista');
      el.maisumaRotulo.textContent = I.t('app.maisuma');
      el.maisumaSub.textContent = I.t('app.maisuma.aguarde');
      el.maisuma.disabled = true;
      el.maisuma.setAttribute('aria-disabled', 'true');
    }

    el.abaConta.hidden = res.riscos === 0;
    el.abaConta.textContent = res.riscos;
    if (el.abaFechar) el.abaFechar.hidden = estado.estado === 'fechada' || !res.riscos;

    document.querySelectorAll('.aba').forEach(function (b) {
      var v = b.getAttribute('data-vista');
      var ativa = (tela === 'pedir' && v === 'pedir') || (tela === 'fechar' && v === 'fechar') ||
        (tela === 'comanda' && v === 'comanda');
      b.setAttribute('aria-current', ativa ? 'page' : 'false');
    });
    ajustarBarraCss();
  }

  /* A barra inferior muda de altura (com ou sem Mais uma). Guardamos a altura
     exata em --barra-h para o último botão de qualquer tela conseguir subir
     inteiro para cima dela, sem nunca ficar escondido. */
  function ajustarBarraCss() {
    var h = 0;
    if (el.barra && !el.barra.hidden) h = Math.ceil(el.barra.getBoundingClientRect().height);
    document.documentElement.style.setProperty('--barra-h', h + 'px');
  }

  if (window.ResizeObserver) {
    var ro = new window.ResizeObserver(function () { ajustarBarraCss(); });
    ro.observe(el.barra);
  }
  window.addEventListener('resize', ajustarBarraCss);

  var ultimoControleFechar = { id: '', tempo: 0 };
  function tratarControleFecharUnico(t) {
    var chave = (t.name || t.id) + '=' + (t.type === 'checkbox' ? t.checked : t.value);
    var agora = Date.now();
    /* mesmo estado aplicado em input+change no mesmo toque conta uma vez;
       duas mudanças reais seguidas (<40ms, ex: duplo toque) valem uma só */
    if (chave === ultimoControleFechar.id && agora - ultimoControleFechar.tempo < 60) return;
    ultimoControleFechar = { id: chave, tempo: agora };
    tratarControleFechar(t);
  }

  /* ---------------- troca de tela ---------------- */
  function mostrar() {
    el.entrar.hidden = tela !== 'entrar';
    el.mesa.hidden = tela === 'entrar';
    el.pedir.hidden = tela !== 'pedir';
    el.comanda.hidden = tela !== 'comanda';
    el.fechar.hidden = tela !== 'fechar';
    document.body.setAttribute('data-tela', tela);

    if (tela === 'entrar') {
      renderEntrar();
    } else {
      renderTopo();
      if (tela === 'pedir') renderPedir();
      if (tela === 'comanda') renderComanda();
      if (tela === 'fechar') renderFechar();
    }
    renderBarra();
  }

  function irPara(vista) {
    if (!estado) return;
    if (vista === 'fechar' && (!estado.itens.length || estado.estado !== 'aberta')) {
      if (estado.estado !== 'fechada') vista = 'comanda';
    }
    if (!pode('vista#' + vista, 240)) return;
    tela = vista;
    novaPessoa = '';
    mostrar();
    window.scrollTo(0, 0);
  }

  /* ---------------- eventos ---------------- */
  var folhaFechadaEm = 0;

  function flashBotao(b) {
    if (!b || !b.classList) return;
    b.classList.remove('tocou-agora');
    void b.offsetWidth;
    b.classList.add('tocou-agora');
    setTimeout(function () { b.classList.remove('tocou-agora'); }, 220);
  }

  document.addEventListener('click', function (ev) {
    var alvo = ev.target.closest ? ev.target.closest('[data-acao]') : null;
    if (!alvo) {
      if (ev.target === el.folhaFundo) fecharFolha();
      return;
    }
    var acao = alvo.getAttribute('data-acao');
    if (acao !== 'folha-mais' && acao !== 'folha-menos') flashBotao(alvo);

    /* trocar abas com flash instantâneo para o olho saber que o toque pegou */
    if (acao === 'ir') {
      irPara(alvo.getAttribute('data-vista'));
      return;
    }

    if (acao === 'item') {
      if (Date.now() - folhaFechadaEm < 160) return; /* evita "toque fantasma" imediato ao fechar a folha */
      abrirItem(alvo.getAttribute('data-item'));
      return;
    }
    if (acao === 'fechar-folha') {
      folhaFechadaEm = Date.now();
      fecharFolha();
      return;
    }
    if (acao === 'folha-menos') {
      var btnM = alvo;
      flashBotao(btnM);
      if (folha) {
        if (folha.qtd > 1) { folha.qtd -= 1; atualizarFolha(); }
        else {
          var num = $('folha-qtd');
          if (num) { num.classList.remove('limite-toque'); void num.offsetWidth; num.classList.add('limite-toque'); }
        }
      }
      return;
    }
    if (acao === 'folha-mais') {
      flashBotao(alvo);
      if (folha) {
        if (folha.qtd < 20) { folha.qtd += 1; atualizarFolha(); }
        else {
          var num2 = $('folha-qtd');
          if (num2) { num2.classList.remove('limite-toque'); void num2.offsetWidth; num2.classList.add('limite-toque'); }
        }
      }
      return;
    }
    if (acao === 'folha-pessoa') { if (folha) { folha.pessoaId = alvo.getAttribute('data-pessoa'); atualizarFolha(); } return; }
    if (acao === 'folha-add') { adicionarDaFolha(); return; }
    if (acao === 'mais-uma') { maisUma(); return; }
    if (acao === 'abrir-fechar') { irPara('fechar'); return; }
    if (acao === 'confirmar') { confirmarFechamento(); return; }
    if (acao === 'nova-comanda') { novaComanda(); return; }
    if (acao === 'tirar') { if (estado) tirarRisco(alvo.getAttribute('data-uid')); return; }
    if (acao === 'add-pessoa') { if (estado) adicionarPessoaNaComanda(); return; }
    if (acao === 'remover-pessoa') { if (estado) removerPessoaDaComanda(alvo.getAttribute('data-pessoa')); return; }
    if (acao === 'add-acompanhante') { addAcompanhante(); return; }
    if (acao === 'tirar-acompanhante') { tirarAcompanhante(parseInt(alvo.getAttribute('data-indice'), 10)); return; }
    if (acao === 'trocar-mesa') {
      if (!pode('trocar-mesa', 350)) return;
      tela = 'entrar'; mostrar(); window.scrollTo(0, 0); return;
    }
    if (acao === 'continuar-comanda') {
      if (!pode('continuar', 350)) return;
      tela = estado.itens.length ? 'comanda' : 'pedir';
      mostrar();
      window.scrollTo(0, 0);
      return;
    }
    if (acao === 'apagar-abrir') { apagarEAbrir(alvo); return; }
  });

  /* Todo botão (inclusive chips de filtro e Adicionar) responde ao toque na hora */
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest ? ev.target.closest('button') : null;
    if (b && !b.hasAttribute('data-acao')) flashBotao(b);
  });

  document.addEventListener('click', function (ev) {
    var chip = ev.target.closest ? ev.target.closest('[data-cat]') : null;
    if (!chip) return;
    var novaCat = chip.getAttribute('data-cat');
    if (novaCat === catAtiva) { flashBotao(chip); return; }
    catAtiva = novaCat;
    renderPedir();
  });

  document.addEventListener('input', function (ev) {
    var t = ev.target;
    if (t === el.busca) { busca = t.value; renderLista(); return; }
    if (t === el.campoMesa) {
      if (!el.erroMesa.hidden && lerMesa()) mostrarErro('mesa', null);
      return;
    }
    if (t === el.campoNome) {
      if (!el.erroNome.hidden && t.value.trim().length >= 2) mostrarErro('nome', null);
      return;
    }
    if (t.id === 'nova-pessoa') { novaPessoa = t.value; return; }
    if (t.hasAttribute && t.hasAttribute('data-indice')) {
      acompanhantes[parseInt(t.getAttribute('data-indice'), 10)] = t.value;
    }
  });

  function tratarControleFechar(t) {
    if (!estado) return;
    if (t.name === 'modo') {
      estado.modo = t.value === 'igual' ? 'igual' : 'cada';
      persistir();
      atualizarCaixasLapis();
      atualizarResumoFechar(true);
    } else if (t.id === 'chk-gorjeta') {
      estado.gorjeta = t.checked;
      persistir();
      atualizarCaixasLapis();
      atualizarResumoFechar(true);
    }
  }

  document.addEventListener('change', function (ev) { tratarControleFecharUnico(ev.target); });
  document.addEventListener('input', function (ev) {
    var t = ev.target;
    if (t.name === 'modo' || t.id === 'chk-gorjeta') tratarControleFecharUnico(t);
  });

  document.addEventListener('focusout', function (ev) {
    var t = ev.target;
    if (t === el.campoMesa) {
      if ((enviou || t.value !== '') && !lerMesa()) mostrarErro('mesa', I.t('app.entrar.mesa.erro'));
    } else if (t === el.campoNome) {
      if ((enviou || t.value !== '') && t.value.trim().length < 2) mostrarErro('nome', I.t('app.entrar.nome.erro'));
    }
  });

  document.addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape' && !el.folhaFundo.hidden) { fecharFolha(); return; }
    if (ev.key === 'Enter' && ev.target && ev.target.id === 'nova-pessoa') {
      ev.preventDefault();
      adicionarPessoaNaComanda();
    }
  });

  el.form.addEventListener('submit', enviarForm);

  /* a comanda é a mesma em outra aba: recarrega quando ela muda */
  window.addEventListener('storage', function (ev) {
    if (ev.key !== C.CHAVE) return;
    var nova = C.carregar();
    if (!nova) { estado = null; tela = 'entrar'; mostrar(); return; }
    estado = nova;
    if (tela === 'entrar') { mostrar(); return; }
    mostrar();
  });

  /* ---------------- idioma ---------------- */
  document.addEventListener('qr:idioma', function () {
    renderMarca();
    if (folha && estado) {
      var item = D.item(folha.itemId);
      if (item) {
        el.folha.innerHTML = '<div class="folha__corpo">' + htmlFolhaItemCorpo(item) + '</div>' +
          '<div class="folha__rodape">' + htmlFolhaItemRodape(item) + '</div>';
      }
    }
    mostrar();
  });

  /* ---------------- arranque ---------------- */
  function lerParametroMesa() {
    var bruto = null;
    try {
      bruto = new URLSearchParams(window.location.search).get('mesa');
    } catch (e) { bruto = null; }
    if (bruto === null) return { presente: false, valor: '', valido: false };
    var digs = String(bruto).replace(/\D/g, '');
    var n = digs ? parseInt(digs, 10) : 0;
    var valido = n >= 1 && n <= 99;
    return { presente: true, valor: valido ? String(n) : '', valido: valido };
  }

  function iniciar() {
    estado = C.carregar();
    esconderAviso();
    ajustarBarraCss();
    var url = lerParametroMesa();

    if (url.presente && !url.valido) {
      el.campoMesa.value = '';
      mostrarErro('mesa', I.t('app.entrar.mesa.erro'));
    } else if (url.presente) {
      el.campoMesa.value = url.valor;
    }

    if (estado && estado.estado === 'fechada') {
      tela = 'fechar';
    } else if (estado && estado.estado === 'aberta') {
      if (url.presente && url.valido && estado.mesa !== url.valor) {
        tela = 'entrar';
      } else {
        tela = estado.itens.length ? 'comanda' : 'pedir';
      }
    } else {
      tela = 'entrar';
    }

    renderMarca();
    I.iniciar();   /* aplica os textos e dispara qr:idioma -> mostrar() */

    if (tela === 'entrar' && url.presente && url.valido) el.campoNome.focus();
  }

  iniciar();
})();
