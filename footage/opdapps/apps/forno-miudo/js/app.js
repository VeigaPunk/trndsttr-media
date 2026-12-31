/* Forno Miúdo — app: poucos toques com uma mão só.
   Os seis lugares são os protagonistas; cada prato adicionado voa até o seu lugar e lá fica.
   A demonstração corre sozinha: entra no forno em 5 s e, da entrada no forno à mesa, leva 40 s. */

(function () {
  'use strict';

  const K = FM.CHAVES;
  const elApp = document.getElementById('app');
  const elBarra = document.getElementById('barra');
  const dlgPrato = document.getElementById('dlg-prato');
  const dlgRevisao = document.getElementById('dlg-revisao');

  let pedido = FM.ler(K.pedido, null);
  let rascunho = FM.ler(K.rascunho, null);
  let etapaApp = 'fornada';
  let tsVista = null;
  let busca = '';
  let erroRevisao = '';
  let ficha = null;
  let avisoGlobal = '';
  const cacheAssentos = {};
  const voando = {};
  let enviando = false;

  if (!pedido || typeof pedido.fornadaTs !== 'number' || !Array.isArray(pedido.itens)) pedido = null;
  if (!rascunho || !Array.isArray(rascunho.itens)) rascunho = { ts: null, itens: [] };
  if (typeof rascunho.ts !== 'number') rascunho.ts = null;
  rascunho.itens.forEach(function (it) {
    if (!Array.isArray(it.assentos)) it.assentos = [];
  });

  /* ---------- utilidades ---------- */

  function normaliza(txt) {
    return String(txt).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  }

  function contarItens(itens) {
    return itens.reduce(function (s, i) { return s + i.qtd; }, 0);
  }

  function variacaoDe(prato, id) {
    return prato.variacoes.filter(function (v) { return v.id === id; })[0] || prato.variacoes[0];
  }

  function precoUnit(prato, variacaoId) {
    return prato.preco + (variacaoDe(prato, variacaoId).mais || 0);
  }

  function totalItens(itens) {
    return itens.reduce(function (s, it) {
      const p = FM.pratoPorId(it.pratoId);
      return p ? s + precoUnit(p, it.variacaoId) * it.qtd : s;
    }, 0);
  }

  function meusAssentos() {
    const s = new Set();
    rascunho.itens.forEach(function (it) {
      (it.assentos || []).forEach(function (n) { if (n >= 0 && n < 6) s.add(n); });
    });
    return Array.from(s).sort(function (a, b) { return a - b; });
  }

  function pratoPorAssentoMeu() {
    const mapa = {};
    rascunho.itens.forEach(function (it) {
      const p = FM.pratoPorId(it.pratoId);
      if (!p) return;
      (it.assentos || []).forEach(function (n) { mapa[n] = p; });
    });
    return mapa;
  }

  function gerarId() {
    return String(100 + Math.floor(Math.random() * 899));
  }

  function salvarRascunho() {
    if (rascunho.itens.length && rascunho.ts) {
      FM.gravar(K.rascunho, { ts: rascunho.ts, itens: rascunho.itens, vista: etapaApp });
    } else FM.apagar(K.rascunho);
  }

  function restaurarTelaSalva() {
    const salvo = FM.ler(K.rascunho, null);
    if (salvo && salvo.vista === 'pratos') etapaApp = 'pratos';
  }

  function topoTela() {
    if (window.scrollTo) { try { window.scrollTo(0, 0); } catch (e) { /* ok */ } }
    const h1 = elApp.querySelector('h1');
    if (h1) { h1.setAttribute('tabindex', '-1'); h1.focus({ preventScroll: true }); }
  }

  function mudarTela(nova, empurra) {
    etapaApp = nova;
    if (nova === 'pratos' && !rascunho.ts) ajustarRascunho();
    salvarRascunho();
    if (empurra !== false) {
      try { history.pushState({ tela: nova }, '', window.location.href); } catch (e) { /* modo sem history */ }
    }
    render();
    topoTela();
  }

  function ajustarRascunho() {
    if (!rascunho.ts) {
      rascunho.ts = FM.proximasFornadas(3)[0];
      salvarRascunho();
      return false;
    }
    if (rascunho.ts <= FM.agora()) {
      const prox = FM.proximasFornadas(3)[0];
      rascunho.ts = prox;
      realocarMeusAssentos();
      salvarRascunho();
      avisoGlobal = FM.t('app_aviso_passou', { h: FM.hora(prox) });
      return true;
    }
    return false;
  }

  /* mantém meus lugares como estão; nunca corta pratos nem diminui quantidades */
  function realocarMeusAssentos() {
    const todosLivres = FM.estadoFornada(rascunho.ts, {}).indicesLivres;
    const usados = [];
    rascunho.itens.forEach(function (it) {
      /* preserva assentos válidos e sem repetição (se a fornada mudou, remapeia para livres) */
      it.assentos = (it.assentos || []).filter(function (a) {
        if (todosLivres.indexOf(a) < 0 || usados.indexOf(a) >= 0) return false;
        usados.push(a);
        return true;
      });
      while (it.assentos.length < it.qtd) {
        const prox = todosLivres.filter(function (a) { return usados.indexOf(a) < 0; })[0];
        if (prox === undefined) break;
        it.assentos.push(prox);
        usados.push(prox);
      }
      while (it.assentos.length > it.qtd) it.assentos.pop();
    });
  }

  function aplicarMudancaNoRascunho(novoTs) {
    if (novoTs <= FM.agora()) {
      avisoGlobal = FM.t('app_aviso_passou', { h: FM.hora(FM.proximasFornadas(3)[0]) });
      return false;
    }
    rascunho.ts = novoTs;
    /* limpa os índices antigos antes de escolher livres na fornada nova */
    rascunho.itens.forEach(function (it) { it.assentos = []; });
    realocarMeusAssentos();
    salvarRascunho();
    return true;
  }

  function textoLivres(meus, livres) {
    if (FM.idioma === 'en') {
      const sM = meus === 1 ? '1 yours' : meus + ' yours';
      const sL = livres === 1 ? '1 of 6 free' : livres + ' of 6 free';
      return sM + ' · ' + sL;
    }
    const sMeu = meus === 1 ? '1 seu' : meus + ' seus';
    const sLivre = livres === 1 ? '1 livre' : livres + ' livres';
    return sMeu + ', ' + sLivre;
  }

  /* ---------- os seis lugares grandes ---------- */

  function pintarAssentos(ts, assentosAlvo, mostrarMeus) {
    const meusDesta = ts === rascunho.ts ? meusAssentos() : [];
    const est = FM.estadoFornada(ts, mostrarMeus ? { meus: meusDesta } : {});
    const mapaMeus = mostrarMeus ? pratoPorAssentoMeu() : {};
    /* para o forno do outro quando estou só olhando outra fornada, pratos variados para os ocupados */
    const basePratos = [0, 1, 2, 3, 4, 5].map(function (i) { return PRATOS[(Math.round(ts / 120000) + i * 5) % PRATOS.length]; });
    const alvos = assentosAlvo || [0, 1, 2, 3, 4, 5];

    alvos.forEach(function (i) {
      if (voando[i]) return;
      const estado = est.assentos[i].estado;
      const p = estado === 'meu' ? mapaMeus[i] : (estado === 'outro' ? basePratos[i] : null);
      const chave = estado + ':' + (p ? p.id + ':' + (p.nome[FM.idioma]) : '');
      const art = document.querySelector('[data-assento-arte="' + i + '"]');
      const nomeEl = document.querySelector('[data-assento-nome="' + i + '"]');
      const caixa = document.querySelector('.assento[data-assento="' + i + '"]');
      if (!art || !caixa) return;
      if (cacheAssentos[i] === chave) return;
      cacheAssentos[i] = chave;
      art.innerHTML = p ? pratoSVG(p) : pratoVazioSVG();
      caixa.classList.remove('assento--livre', 'assento--outro', 'assento--meu');
      caixa.classList.add('assento--' + estado);
      if (nomeEl) {
        /* rótulo curto e limpo: só "seu" nos lugares meus, nada de nomes longos se encostando */
        nomeEl.textContent = estado === 'meu' ? FM.t('app_seu') : (estado === 'outro' ? FM.t('app_ocupado_curto') : FM.t('app_livre_rotulo'));
      }
    });

    const resumo = document.getElementById('seis-resumo');
    if (resumo) {
      if (mostrarMeus) resumo.textContent = textoLivres(meusDesta.length, est.livres);
      else resumo.textContent = FM.tn('app_livres', est.livres);
    }
    return est;
  }



  function limparCache() {
    for (const k in cacheAssentos) delete cacheAssentos[k];
  }

  /* o prato sai de onde a pessoa tocou e desliza até o seu lugar na fornada */
  function voarPratoParaLugar(prato, origemEl, indiceLugar) {
    const destino = document.querySelector('[data-assento-arte="' + indiceLugar + '"]');
    const reduzir = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const terminar = function () {
      delete voando[indiceLugar];
      pintarAssentos(rascunho.ts, [indiceLugar], true);
      const caixa = document.querySelector('.assento[data-assento="' + indiceLugar + '"]');
      if (caixa && !reduzir) {
        caixa.classList.remove('assento--pousou');
        /* força reflow para reiniciar a animação */
        void caixa.offsetWidth;
        caixa.classList.add('assento--pousou');
      }
    };

    if (reduzir || !origemEl || !origemEl.getBoundingClientRect || !destino || !destino.getBoundingClientRect || !document.body || !document.body.appendChild) {
      terminar();
      return;
    }

    const r0 = origemEl.getBoundingClientRect();
    const r1 = destino.getBoundingClientRect();
    if (!r0 || !r1 || (!r0.width && !r1.width)) { terminar(); return; }

    voando[indiceLugar] = true;
    const voo = document.createElement('div');
    voo.className = 'prato-voo';
    voo.setAttribute('aria-hidden', 'true');
    voo.innerHTML = pratoSVG(prato);
    const tamanho = Math.max(56, Math.min(120, r1.width || 88));
    voo.style.position = 'fixed';
    voo.style.left = (r0.left + r0.width / 2 - tamanho / 2) + 'px';
    voo.style.top = (r0.top + r0.height / 2 - tamanho / 2) + 'px';
    voo.style.width = tamanho + 'px';
    voo.style.zIndex = '90';
    voo.style.pointerEvents = 'none';
    voo.style.transition = 'transform .42s cubic-bezier(.2,.8,.25,1), opacity .42s ease';
    voo.style.margin = '0';
    document.body.appendChild(voo);

    const dx = (r1.left + r1.width / 2) - (r0.left + r0.width / 2);
    const dy = (r1.top + r1.height / 2) - (r0.top + r0.height / 2);
    const alvoTransform = 'translate(' + dx + 'px,' + dy + 'px)';

    let acabou = false;
    const fim = function () {
      if (acabou) return;
      acabou = true;
      if (voo.parentNode) voo.parentNode.removeChild(voo);
      terminar();
    };
    voo.addEventListener('transitionend', fim);
    window.setTimeout(fim, 480);

    const raf = window.requestAnimationFrame || function (fn) { return window.setTimeout(fn, 20); };
    raf(function () { raf(function () { voo.style.transform = alvoTransform; }); });
  }

  /* ---------- horários de fornada ---------- */

  function horariosHTML(tsSelecionado, compacto, agora) {
    const fornadas = FM.proximasFornadas(3, agora);
    return fornadas.map(function (ts) {
      const meusTs = ts === rascunho.ts ? meusAssentos() : [];
      const est = FM.estadoFornada(ts, { meus: meusTs });
      const cheia = est.livres === 0;
      const sel = ts === tsSelecionado;
      return '<button type="button" class="' + (compacto ? 'hora-mini' : 'hora-btn') + (sel ? ' hora-sel' : '') + '" data-hora-ts="' + ts + '"' +
        ' aria-pressed="' + (sel ? 'true' : 'false') + '"' + (cheia ? ' disabled' : '') + '>' +
        '<span class="hora-valor">' + FM.hora(ts) + '</span>' +
        (compacto ? '' : '<span class="hora-livres">' + (cheia ? FM.t('app_cheia') : FM.tn('app_livres', est.livres)) + '</span>') +
      '</button>';
    }).join('');
  }

  /* ---------- tela 1: fornada ---------- */

  function avisoHTML() {
    return avisoGlobal ? '<p class="aviso-app" role="alert" id="aviso-app">' + FM.esc(avisoGlobal) + '</p>' : '';
  }

  function renderEscolhaFornada() {
    ajustarRascunho();
    limparCache();
    const agora = FM.agora();
    if (!tsVista) tsVista = rascunho.ts;
    const fornadas = FM.proximasFornadas(3, agora);
    if (fornadas.indexOf(tsVista) < 0) tsVista = rascunho.ts;

    elApp.innerHTML =
      '<section class="etapa-tela" data-tela="fornada" aria-labelledby="titulo-app">' +
        '<div class="app-cab">' +
          '<h1 id="titulo-app">' + FM.t('app_fornada_titulo') + '</h1>' +
          '<p class="app-sub">' + FM.t('app_fornada_texto') + '</p>' +
        '</div>' +
        '<div class="area-aviso" id="area-aviso">' + avisoHTML() + '</div>' +
        '<div class="horarios" id="horarios-grande" role="group" aria-label="' + FM.esc(FM.t('app_fornada_titulo')) + '">' +
          horariosHTML(tsVista, false, agora) +
        '</div>' +
        '<div class="seis-palco">' +
          '<div class="seis-cab">' +
            '<span class="seis-titulo" id="seis-hora">' + FM.t('app_fornada_escolhida', { h: FM.hora(tsVista) }) + '</span>' +
            '<span class="seis-resumo" id="seis-resumo"></span>' +
          '</div>' +
          '<div class="seis-grade" id="seis-grade-grande">' + assentosVaziosHTML() + '</div>' +
        '</div>' +
      '</section>';

    document.body.classList.add('app-com-barra');
    pintarAssentos(tsVista, null, tsVista === rascunho.ts);
    renderBarraFornada();
  }

  function assentosVaziosHTML() {
    return [0, 1, 2, 3, 4, 5].map(function (i) {
      return '<div class="assento assento--livre" data-assento="' + i + '">' +
        '<div class="assento-arte" data-assento-arte="' + i + '">' + pratoVazioSVG() + '</div>' +
        '<span class="assento-nome" data-assento-nome="' + i + '"></span>' +
      '</div>';
    }).join('');
  }

  /* A barra é conferida duas vezes por segundo. Só troca o botão quando algo muda: um toque no meio da troca se perdia. */
  let barraAtual = null;
  function porNaBarra(html) {
    if (html === barraAtual) return;
    barraAtual = html;
    elBarra.innerHTML = html;
  }

  function renderBarraFornada() {
    const tsAlvo = tsVista || rascunho.ts;
    const est = FM.estadoFornada(tsAlvo, { meus: tsAlvo === rascunho.ts ? meusAssentos() : [] });
    const qtd = contarItens(rascunho.itens);
    const cheia = est.livres === 0 && tsVista !== rascunho.ts;
    elBarra.hidden = false;
    porNaBarra('<div class="barra-acao-in">' +
      '<div class="barra-txt">' +
        '<p class="barra-total">' + FM.hora(tsVista || rascunho.ts) + '</p>' +
        '<p class="barra-sub">' + FM.tn('tabua_livres', est.livres) + '</p>' +
      '</div>' +
      '<button class="btn" type="button" id="btn-ir-pratos"' + (cheia ? ' disabled' : '') + '>' + FM.t('app_usar_esta') + '</button>' +
    '</div>');
  }

  /* ---------- tela 2: montar os pratos ---------- */

  function itemLinhaHTML(p) {
    const qtdNo = rascunho.itens.filter(function (i) { return i.pratoId === p.id; })
      .reduce(function (s, i) { return s + i.qtd; }, 0);
    return '<li class="linha-prato" data-linha-prato="' + p.id + '">' +
      '<button class="app-prato" type="button" data-prato="' + p.id + '" aria-label="' + FM.esc(FM.t('app_abrir_prato', { nome: p.nome[FM.idioma] })) + '">' +
        '<span class="app-prato-arte">' + pratoSVG(p) + '</span>' +
        '<span class="app-prato-txt">' +
          '<span class="app-prato-nome">' + FM.esc(p.nome[FM.idioma]) + '</span>' +
          '<span class="app-prato-preco">' + FM.moeda(p.preco) + (qtdNo ? ' · <b class="qtd-pedida">' + FM.tn('app_na_fornada', qtdNo) + '</b>' : '') + '</span>' +
        '</span>' +
      '</button>' +
      '<button class="app-add" type="button" data-add="' + p.id + '" aria-label="' + FM.esc(FM.t('app_adicionar_rapido', { nome: p.nome[FM.idioma] })) + '">+</button>' +
    '</li>';
  }

  function renderPratos() {
    ajustarRascunho();
    tsVista = rascunho.ts;
    limparCache();
    const qtd = contarItens(rascunho.itens);
    const est = FM.estadoFornada(rascunho.ts, { meus: meusAssentos() });

    elApp.innerHTML =
      '<section class="etapa-tela" data-tela="pratos" aria-labelledby="titulo-app">' +
        '<div class="faixa-fornada">' +
          '<div class="faixa-topo">' +
            '<button class="link-voltar" type="button" id="btn-voltar-fornada"><span aria-hidden="true">←</span> ' + FM.t('app_voltar') + '</button>' +
            '<div class="horarios-mini" id="horarios-mini">' + horariosHTML(rascunho.ts, true, FM.agora()) + '</div>' +
          '</div>' +
          '<div class="seis-grade seis-grade--faixa" id="seis-grade-faixa">' + assentosVaziosHTML() + '</div>' +
          '<p class="seis-resumo faixa-resumo" id="seis-resumo"></p>' +
        '</div>' +
        '<div class="app-cab">' +
          '<h1 id="titulo-app">' + FM.t('app_pratos_titulo') + '</h1>' +
          '<p class="app-sub" id="app-sub2"></p>' +
        '</div>' +
        '<div class="area-aviso" id="area-aviso">' + avisoHTML() + '</div>' +
        '<div class="app-busca">' +
          '<input id="app-busca" type="search" autocomplete="off" value="' + FM.esc(busca) + '"' +
          ' aria-label="' + FM.esc(FM.t('app_busca_ph')) + '" placeholder="' + FM.esc(FM.t('app_busca_ph')) + '">' +
        '</div>' +
        '<ul class="app-pratos" id="app-pratos" aria-label="' + FM.esc(FM.t('app_lista_rotulo')) + '"></ul>' +
      '</section>';

    renderLista();
    document.body.classList.add('app-com-barra');
    pintarAssentos(rascunho.ts, null, true);
    atualizarTextoPratos(qtd, est);
    renderBarra();
  }

  function renderLista() {
    const cont = document.getElementById('app-pratos');
    if (!cont) return;
    const q = normaliza(busca.trim());
    const lista = PRATOS.filter(function (p) {
      if (!q) return true;
      const texto = [p.nome.pt, p.nome.en, p.historia.pt, p.historia.en].join(' ');
      return normaliza(texto).indexOf(q) >= 0;
    });
    cont.innerHTML = lista.length
      ? lista.map(itemLinhaHTML).join('')
      : '<li class="app-vazio">' + FM.t('car_nenhum_t') + '</li>';
  }

  function atualizarTextoPratos(qtd, est) {
    const sub = document.getElementById('app-sub2');
    const elQtd = est || FM.estadoFornada(rascunho.ts, { meus: meusAssentos() });
    if (!sub) return;
    if (qtd >= 6 || elQtd.livres === 0) {
      sub.textContent = FM.t('app_passo2_cheia');
      sub.setAttribute('data-alerta', 'sim');
      return;
    }
    sub.textContent = FM.tn('app_passo2_sub', elQtd.livres);
    sub.removeAttribute('data-alerta');
  }

  function ocultarBarra() {
    elBarra.hidden = true;
    porNaBarra('');
    document.body.classList.remove('app-com-barra');
  }

  function renderBarra() {
    if (pedido) { ocultarBarra(); return; }
    if (etapaApp === 'fornada') {
      renderBarraFornada();
      return;
    }
    const qtd = contarItens(rascunho.itens);
    const total = totalItens(rascunho.itens);
    elBarra.hidden = false;
    porNaBarra('<div class="barra-acao-in">' +
      '<div class="barra-txt">' +
        '<p class="barra-total">' + (qtd ? FM.tn('app_barra', qtd, { total: FM.moeda(total) }) : FM.t('app_barra_vazia')) + '</p>' +
        '<p class="barra-sub">' + FM.t('app_fornada_escolhida', { h: FM.hora(rascunho.ts) }) + '</p>' +
      '</div>' +
      '<button class="btn" type="button" id="btn-revisar"' + (qtd ? '' : ' disabled') + '>' + FM.t('app_revisar') + '</button>' +
    '</div>');
  }

  /* ---------- adicionar pratos (um toque ou ficha com versões) ---------- */

  function inserirNoRascunho(pratoId, variacaoId, n) {
    if (!rascunho.ts || rascunho.ts <= FM.agora()) ajustarRascunho();
    const livresTodos = FM.estadoFornada(rascunho.ts, {}).indicesLivres;
    const livres = livresTodos.filter(function (a) { return meusAssentos().indexOf(a) < 0; });
    if (contarItens(rascunho.itens) >= FORNO.lugares || livres.length < 1) return [];
    const qtdReal = Math.min(n, livres.length);
    const novos = livres.slice(0, qtdReal);
    const igual = rascunho.itens.filter(function (i) {
      return i.pratoId === pratoId && i.variacaoId === variacaoId;
    })[0];
    if (igual) {
      igual.qtd += qtdReal;
      igual.assentos = (igual.assentos || []).concat(novos);
    } else {
      rascunho.itens.push({ pratoId: pratoId, variacaoId: variacaoId, qtd: qtdReal, assentos: novos });
    }
    salvarRascunho();
    return novos;
  }

  function atualizarIndicadoresPosAdd(novoLugar, origemEl, prato) {
    pintarAssentos(rascunho.ts, null, true);
    renderBarra();
    atualizarTextoPratos(contarItens(rascunho.itens));
    const st = document.getElementById('horarios-mini');
    if (st) st.innerHTML = horariosHTML(rascunho.ts, true, FM.agora());
    renderListaQuantidadesNaLista();

    if (prato) {
      if (novoLugar !== undefined && novoLugar !== null) {
        voarPratoParaLugar(prato, origemEl, novoLugar);
        anunciar(FM.t('app_anuncio_add', { nome: prato.nome[FM.idioma], n: novoLugar + 1 }));
      }
    }
  }

  function renderListaQuantidadesNaLista() {
    PRATOS.forEach(function (p) {
      const linha = document.querySelector('[data-linha-prato="' + p.id + '"]');
      if (!linha) return;
      const qtdNo = rascunho.itens.filter(function (i) { return i.pratoId === p.id; })
        .reduce(function (s, i) { return s + i.qtd; }, 0);
      const precoEl = linha.querySelector('.app-prato-preco');
      if (precoEl) {
        precoEl.innerHTML = FM.moeda(p.preco) + (qtdNo ? ' · <b class="qtd-pedida">' + FM.tn('app_na_fornada', qtdNo) + '</b>' : '');
      }
    });
  }

  function anunciar(txt) {
    let el = document.getElementById('anuncio-vivo');
    if (!el) {
      el = document.createElement('p');
      el.id = 'anuncio-vivo';
      el.className = 'sr';
      el.setAttribute('aria-live', 'polite');
      document.body.appendChild(el);
    }
    el.textContent = txt;
  }

  function mostrarAvisoNaTela(txt) {
    avisoGlobal = txt;
    const area = document.getElementById('area-aviso');
    if (area) area.innerHTML = avisoHTML();
  }

  function adicionarRapido(pratoId, origemEl) {
    const prato = FM.pratoPorId(pratoId);
    if (!prato) return;
    if (contarItens(rascunho.itens) >= FORNO.lugares) {
      mostrarAvisoNaTela(FM.t('app_aviso_7'));
      return;
    }
    const novos = inserirNoRascunho(pratoId, prato.variacoes[0].id, 1);
    if (!novos.length) {
      mostrarAvisoNaTela(FM.t('app_erro_cheia_acao'));
      return;
    }
    if (avisoGlobal) { avisoGlobal = ''; mostrarAvisoNaTela(''); }
    atualizarIndicadoresPosAdd(novos[0], origemEl, prato);
  }

  /* ---------- ficha do prato ---------- */

  function abrirFicha(pratoId) {
    const prato = FM.pratoPorId(pratoId);
    if (!prato) return;
    const est = FM.estadoFornada(rascunho.ts, { meus: meusAssentos() });
    ficha = { pratoId: pratoId, variacaoId: prato.variacoes[0].id, qtd: 1, max: Math.max(0, est.livres) };
    renderFicha();
    if (!dlgPrato.open) dlgPrato.showModal();
  }

  function renderFicha() {
    const prato = FM.pratoPorId(ficha.pratoId);
    const alergicos = prato.alg.length
      ? prato.alg.map(function (a) { return FM.esc(ALERGENOS[a][FM.idioma]); }).join(', ')
      : FM.t('car_sem_alerg');

    const opcoes = prato.variacoes.map(function (v) {
      return '<label class="opcao">' +
        '<input type="radio" name="variacao" value="' + v.id + '"' + (v.id === ficha.variacaoId ? ' checked' : '') + '>' +
        '<span class="opcao-ponto" aria-hidden="true"></span>' +
        '<span class="opcao-nome">' + FM.esc(v[FM.idioma]) + '</span>' +
        (v.mais ? '<span class="opcao-mais">+ ' + FM.moeda(v.mais) + '</span>' : '') +
      '</label>';
    }).join('');

    dlgPrato.innerHTML = '<div class="folha-in">' +
      '<button class="folha-fechar" type="button" data-fechar aria-label="' + FM.esc(FM.t('app_fechar')) + '">×</button>' +
      '<div class="folha-arte">' + pratoSVG(prato) + '</div>' +
      '<div class="folha-txt">' +
        '<h2 id="dlg-prato-titulo">' + FM.esc(prato.nome[FM.idioma]) + '</h2>' +
        '<p class="folha-hist">' + FM.esc(prato.historia[FM.idioma]) + '</p>' +
        '<p class="prato-alerg"><b>' + FM.t('app_ficha_alerg') + ':</b> ' + alergicos + '</p>' +
      '</div>' +
      '<fieldset class="grupo">' +
        '<legend class="grupo-legenda">' + FM.t('app_ficha_variacoes') + '</legend>' +
        '<div class="opcoes">' + opcoes + '</div>' +
      '</fieldset>' +
      '<div class="ficha-fim">' +
        '<div class="qtd">' +
          '<span class="grupo-legenda" id="qtd-rot">' + FM.t('app_ficha_qtd') + '</span>' +
          '<div class="qtd-botoes" role="group" aria-labelledby="qtd-rot">' +
            '<button type="button" data-qtd="-1" aria-label="' + FM.esc(FM.t('app_menos')) + '">−</button>' +
            '<output id="qtd-valor" aria-live="polite">' + ficha.qtd + '</output>' +
            '<button type="button" data-qtd="1" aria-label="' + FM.esc(FM.t('app_mais')) + '">+</button>' +
          '</div>' +
        '</div>' +
        '<p class="ficha-aviso" id="ficha-aviso" hidden></p>' +
        '<button class="btn btn--bloco" type="button" id="add"></button>' +
      '</div>' +
    '</div>';

    atualizarFicha();
  }

  function atualizarFicha() {
    if (!ficha) return;
    const prato = FM.pratoPorId(ficha.pratoId);
    const preco = precoUnit(prato, ficha.variacaoId) * ficha.qtd;
    const valor = document.getElementById('qtd-valor');
    const menos = dlgPrato.querySelector('[data-qtd="-1"]');
    const mais = dlgPrato.querySelector('[data-qtd="1"]');
    const add = document.getElementById('add');
    const aviso = document.getElementById('ficha-aviso');
    if (valor) valor.textContent = ficha.qtd;
    if (menos) menos.disabled = ficha.qtd <= 1;
    if (mais) mais.disabled = ficha.qtd >= ficha.max;
    if (!add) return;
    if (ficha.max < 1) {
      add.disabled = true;
      add.textContent = FM.t('app_adicionar_cheio');
      if (aviso) { aviso.hidden = false; aviso.textContent = FM.t('app_passo2_cheia'); }
    } else {
      add.disabled = false;
      add.textContent = FM.t('app_adicionar', { n: ficha.qtd, total: FM.moeda(preco) });
      if (aviso) { aviso.hidden = true; aviso.textContent = ''; }
    }
  }

  function adicionarDaFicha(origemEl) {
    if (!ficha || ficha.max < 1) return;
    const id = ficha.pratoId, varId = ficha.variacaoId, qtd = ficha.qtd;
    const prato = FM.pratoPorId(id);
    ficha = null;
    if (dlgPrato.open) dlgPrato.close();
    const novos = inserirNoRascunho(id, varId, qtd);
    avisoGlobal = novos.length < qtd ? FM.t('app_aviso_7') : '';
    atualizarIndicadoresPosAdd(novos[0], origemEl, prato);
    const area = document.getElementById('area-aviso');
    if (area) area.innerHTML = avisoHTML();
  }

  /* ---------- revisão ---------- */

  function itensHTML(itens, comRemover, comArte) {
    return itens.map(function (it, i) {
      const prato = FM.pratoPorId(it.pratoId);
      if (!prato) return '';
      const v = variacaoDe(prato, it.variacaoId);
      const total = precoUnit(prato, it.variacaoId) * it.qtd;
      return '<li>' +
        (comArte ? '<span class="item-arte" aria-hidden="true">' + pratoSVG(prato) + '</span>' : '') +
        '<div>' +
          '<p class="item-nome">' + FM.esc(prato.nome[FM.idioma]) +
            (it.qtd > 1 ? ' <span class="item-qtd">×' + it.qtd + '</span>' : '') + '</p>' +
          '<p class="item-var">' + FM.esc(v[FM.idioma]) + '</p>' +
        '</div>' +
        '<div class="item-dir">' +
          '<span class="item-preco">' + FM.moeda(total) + '</span>' +
          (comRemover
            ? '<button class="item-remover" type="button" data-remover="' + i + '" aria-label="' +
              FM.esc(FM.t('app_revisao_remover', { nome: prato.nome[FM.idioma] })) + '">×</button>'
            : '') +
        '</div>' +
      '</li>';
    }).join('');
  }

  function renderRevisao() {
    const lugares = meusAssentos().map(function (i) { return i + 1; }).join(', ');
    dlgRevisao.innerHTML = '<div class="folha-in">' +
      '<button class="folha-fechar" type="button" data-fechar aria-label="' + FM.esc(FM.t('app_fechar')) + '">×</button>' +
      '<h2 id="dlg-revisao-titulo">' + FM.t('app_revisao_t') + '</h2>' +
      '<p class="pedido-sub"><b>' + FM.t('app_revisao_fornada') + ':</b> ' + FM.hora(rascunho.ts) +
        ' · <b>' + FM.t('app_revisao_lugares') + ':</b> ' + lugares + '</p>' +
      '<ul class="pedido-itens pedido-itens--revisao">' + itensHTML(rascunho.itens, true, false) + '</ul>' +
      '<p class="pedido-total"><span>' + FM.t('app_revisao_total') + '</span><b>' + FM.moeda(totalItens(rascunho.itens)) + '</b></p>' +
      '<p class="revisao-demo">' + FM.t('app_demo_40s') + '</p>' +
      (erroRevisao ? '<p class="erro" role="alert">' + FM.esc(erroRevisao) + '</p>' : '') +
      '<button class="btn btn--bloco btn--brasa" type="button" id="btn-enviar">' + FM.t('app_revisao_enviar') + '</button>' +
    '</div>';
  }

  function abrirRevisao() {
    if (!contarItens(rascunho.itens)) return;
    erroRevisao = '';
    renderRevisao();
    if (!dlgRevisao.open) dlgRevisao.showModal();
  }

  function enviar() {
    if (enviando) return;
    enviando = true;
    try {
      /* idempotência: se já existe pedido, nunca cria outro nem duplica itens */
      const existente = FM.ler(K.pedido, null);
      if (pedido || existente) {
        if (existente) { pedido = existente; FM.gravar(K.pedido, existente); }
        if (dlgRevisao.open) dlgRevisao.close();
        render();
        return;
      }

      const qtd = contarItens(rascunho.itens);
      if (!qtd || !rascunho.ts || rascunho.ts <= FM.agora()) {
        ajustarRascunho();
        erroRevisao = FM.t('app_aviso_passou', { h: FM.hora(rascunho.ts || FM.proximasFornadas(3)[0]) });
        renderRevisao();
        render();
        return;
      }

      /* meus lugares são meus até eu enviar: nada é cortado nem revalidado contra clientes externos */
      const meus = meusAssentos();
      if (meus.length !== qtd || qtd > FORNO.lugares) {
        realocarMeusAssentos();
        salvarRascunho();
      }

    const agora = FM.agora();
    const tEntra = agora + FORNO.demoFilaSeg * 1000;
    const tSai = tEntra + FORNO.demoFornoSeg * 1000;
    const tMesa = tEntra + FORNO.demoMesaSeg * 1000;

    pedido = {
      id: gerarId(),
      criadoEm: agora,
      fornadaTs: rascunho.ts,
      tEntra: tEntra,
      tSai: tSai,
      tMesa: tMesa,
      itens: rascunho.itens.map(function (i) {
        return { pratoId: i.pratoId, variacaoId: i.variacaoId, qtd: i.qtd, assentos: (i.assentos || []).slice() };
      }),
      assentos: meus.slice(),
      total: totalItens(rascunho.itens)
    };
    FM.gravar(K.pedido, pedido);

    rascunho = { ts: null, itens: [] };
    etapaApp = 'fornada';
    tsVista = null;
    FM.apagar(K.rascunho);
    erroRevisao = '';

    if (dlgPrato.open) dlgPrato.close();
    if (dlgRevisao.open) dlgRevisao.close();
    try { history.pushState({ tela: 'pedido' }, '', window.location.href); } catch (e) { /* ok */ }
    render();
    topoTela();
    } finally { enviando = false; }
  }

  /* ---------- tela 3: acompanhar do forno à mesa (40 segundos) ---------- */

  function temposPedido(p) {
    if (typeof p.tEntra === 'number' && typeof p.tMesa === 'number') {
      return { tEntra: p.tEntra, tSai: p.tSai || (p.tEntra + (p.tMesa - p.tEntra) * 0.7), tMesa: p.tMesa };
    }
    const base = typeof p.criadoEm === 'number' ? p.criadoEm : FM.agora();
    const tEntra = base + FORNO.demoFilaSeg * 1000;
    const tMesa = tEntra + FORNO.demoMesaSeg * 1000;
    return { tEntra: tEntra, tSai: tEntra + FORNO.demoFornoSeg * 1000, tMesa: tMesa };
  }

  function fmtSeg(ms) {
    return Math.max(1, Math.ceil(ms / 1000)) + ' s';
  }

  function estadoPedido(p, agora) {
    const t = temposPedido(p);
    let idx = 0;
    if (agora >= t.tMesa) idx = 3;
    else if (agora >= t.tSai) idx = 2;
    else if (agora >= t.tEntra) idx = 1;

    let contagem = '';
    let progresso = 0;
    if (idx === 0) contagem = FM.t('app_falta_entrar', { t: fmtSeg(Math.max(0, t.tEntra - agora)) });
    else if (idx === 1) {
      contagem = FM.t('app_falta_forno', { t: fmtSeg(Math.max(0, t.tSai - agora)) });
      progresso = Math.min(100, Math.max(0, (agora - t.tEntra) / (t.tSai - t.tEntra) * 100));
    } else if (idx === 2) contagem = FM.t('app_falta_mesa', { t: fmtSeg(Math.max(0, t.tMesa - agora)) });
    else contagem = FM.t('app_feito');
    return { idx: idx, contagem: contagem, progresso: progresso, tEntra: t.tEntra, tSai: t.tSai, tMesa: t.tMesa };
  }

  const TITULOS = ['app_etapa_fila', 'app_etapa_forno', 'app_etapa_saiu', 'app_etapa_mesa'];

  function lugaresDoPedido(p) {
    const mapaMeus = {};
    p.itens.forEach(function (it) {
      const prato = FM.pratoPorId(it.pratoId);
      (it.assentos || []).forEach(function (n) { mapaMeus[n] = prato; });
    });
    /* se o pedido antigo não tiver assentos por item, distribui pelos assentos da lista */
    const fila = [];
    p.itens.forEach(function (it) {
      const prato = FM.pratoPorId(it.pratoId);
      for (let k = 0; k < it.qtd; k++) fila.push(prato || PRATOS[0]);
    });
    p.assentos.forEach(function (a, idx) {
      if (!mapaMeus[a]) mapaMeus[a] = fila[idx] || PRATOS[0];
    });

    return [0, 1, 2, 3, 4, 5].map(function (i) {
      if (mapaMeus[i]) return { i: i, estado: 'meu', prato: mapaMeus[i] };
      return { i: i, estado: 'outro', prato: PRATOS[(Math.round(p.fornadaTs / 120000) + i * 5) % PRATOS.length] };
    });
  }

  function renderPedido() {
    limparCache();
    const agora = FM.agora();
    const st = estadoPedido(pedido, agora);
    const quandos = [
      FM.t('app_etapa_fila_x', { h: FM.horaSeg(st.tEntra) }),
      FM.t('app_etapa_forno_x', { h: FM.horaSeg(st.tSai) }),
      FM.t('app_etapa_saiu_x', { h: FM.horaSeg(st.tMesa) }),
      FM.t('app_etapa_mesa_x', { h: FM.horaSeg(st.tMesa) })
    ];

    const etapas = TITULOS.map(function (chave, i) {
      const cls = i < st.idx ? 'etapa--feita' : (i === st.idx ? 'etapa--atual' : 'etapa--futura');
      return '<li class="etapa ' + cls + '" data-etapa="' + i + '"' + (i === st.idx ? ' aria-current="step"' : '') + '>' +
        '<span class="etapa-ponto" aria-hidden="true">' + (i + 1) + '</span>' +
        '<h3>' + FM.t(chave) + '</h3>' +
        '<p data-etapa-quando="' + i + '">' + quandos[i] + '</p>' +
      '</li>';
    }).join('');

    const cenaInicial = st.idx === 3
      ? '<div class="mesa-palco" id="cena-palco">' + mesaPostaHTML(pedido, { aria: FM.t('mesa_posta_aria') }) + '</div>'
      : '<div class="palco-forno palco-s' + st.idx + '" id="palco-forno">' + fornoBocaHTML({ id: 'forno-pedido', lugares: lugaresDoPedido(pedido), pedra: true, aria: FM.t('forno_aria') }) + '</div>';

    elApp.innerHTML =
      '<section class="pedido-tela" aria-labelledby="pedido-status">' +
        /* duas metades: em tela larga ficam lado a lado; no telefone a ordem é título, cena, etapas */
        '<div class="pedido-lado">' +
          '<header class="pedido-cab">' +
            '<h1 id="pedido-status" aria-live="polite">' + FM.t(TITULOS[st.idx]) + '</h1>' +
            '<p class="pedido-contagem" id="pedido-contagem">' + FM.esc(st.contagem) + '</p>' +
            '<p class="pedido-sub" id="pedido-tempos">' + FM.t('app_demo_40s') + '</p>' +
            '<div class="barra-assa" id="barra-assa" aria-hidden="true"' + (st.idx === 1 ? '' : ' hidden') + '><span id="barra-assa-preench" style="width:' + st.progresso.toFixed(1) + '%"></span></div>' +
          '</header>' +
          '<ol class="linha-tempo">' + etapas + '</ol>' +
          '<section class="pedido-mesa" id="pedido-mesa"' + (st.idx === 3 ? '' : ' hidden') + '>' +
            /* "Pronto. Bom apetite." já está no alto da tela: aqui fica só o convite */
            '<p class="pedido-mesa-txt">' + FM.t('app_novo_nota') + '</p>' +
            '<button class="btn" type="button" id="btn-novo">' + FM.t('app_novo') + '</button>' +
          '</section>' +
        '</div>' +
        '<div class="pedido-cena">' +
          '<div id="palco-mesa-wrap">' + cenaInicial + '</div>' +
          '<p class="palco-legenda" id="palco-legenda">' + FM.t('app_cena_' + st.idx) + '</p>' +
        '</div>' +
        '<section class="pedido-resumo" aria-label="' + FM.esc(FM.t('app_sacola_rotulo')) + '">' +
          '<h2>' + FM.t('app_sacola_rotulo') + '</h2>' +
          '<ul class="pedido-itens">' + itensHTML(pedido.itens, false, true) + '</ul>' +
          '<p class="pedido-total"><span>' + FM.t('app_total') + '</span><b>' + FM.moeda(pedido.total) + '</b></p>' +
          '<p class="pedido-cod">' + FM.t('app_pedido_t', { id: pedido.id }) + '</p>' +
        '</section>' +
        '<p class="demo app-nota">' + FM.t('app_rodape') + '</p>' +
      '</section>';

    ocultarBarra();
    atualizarPedido(true);
  }

  function atualizarPedido(forcar) {
    if (!pedido) return;
    const st = estadoPedido(pedido, FM.agora());
    const titulo = document.getElementById('pedido-status');
    if (!titulo) { render(); return; }

    /* na última etapa, a cena é a mesa posta — nunca o forno com os pratos dentro.
       Da fila até sair do forno a cena é o mesmo desenho: só a classe muda, e os pratos
       deslizam da pedra para dentro e de volta, em vez de pular de um lugar para o outro. */
    const wrap = document.getElementById('palco-mesa-wrap');
    if (wrap && (forcar || wrap.dataset.cena !== String(st.idx))) {
      const eraForno = !forcar && wrap.dataset.cena !== undefined && wrap.dataset.cena !== '3' && !!document.getElementById('palco-forno');
      wrap.dataset.cena = String(st.idx);
      if (st.idx === 3) {
        wrap.innerHTML = '<div class="mesa-palco">' + mesaPostaHTML(pedido, { aria: FM.t('mesa_posta_aria') }) + '</div>';
      } else if (!eraForno) {
        wrap.innerHTML = '<div class="palco-forno palco-s' + st.idx + '" id="palco-forno">' + fornoBocaHTML({ id: 'forno-pedido', lugares: lugaresDoPedido(pedido), pedra: true, aria: FM.t('forno_aria') }) + '</div>';
      }
    }

    if (titulo.textContent !== FM.t(TITULOS[st.idx])) titulo.textContent = FM.t(TITULOS[st.idx]);

    const contagem = document.getElementById('pedido-contagem');
    if (contagem && contagem.textContent !== st.contagem) contagem.textContent = st.contagem;

    const tempos = document.getElementById('pedido-tempos');
    if (tempos) tempos.textContent = FM.t('app_demo_40s');

    const palco = document.getElementById('palco-forno');
    if (palco) palco.className = 'palco-forno palco-s' + st.idx;
    const legenda = document.getElementById('palco-legenda');
    if (legenda) legenda.textContent = FM.t('app_cena_' + st.idx);

    const barra = document.getElementById('barra-assa');
    const preench = document.getElementById('barra-assa-preench');
    if (barra) barra.hidden = st.idx !== 1;
    if (preench) preench.style.width = st.progresso.toFixed(1) + '%';

    const etapas = document.querySelectorAll('.etapa');
    for (let i = 0; i < etapas.length; i++) {
      const li = etapas[i];
      li.classList.toggle('etapa--feita', i < st.idx);
      li.classList.toggle('etapa--atual', i === st.idx);
      li.classList.toggle('etapa--futura', i > st.idx);
      if (i === st.idx) li.setAttribute('aria-current', 'step');
      else li.removeAttribute('aria-current');
    }

    const mesa = document.getElementById('pedido-mesa');
    if (mesa) mesa.hidden = st.idx !== 3;
  }

  /* ---------- atualização ao vivo sem reconstruir a tela ---------- */

  function atualizarAoVivo() {
    if (pedido) { atualizarPedido(false); return; }
    const agora = FM.agora();
    /* horário que passou: remarca para a próxima fornada e avisa o que aconteceu */
    if (!rascunho.ts || rascunho.ts <= agora) {
      const prox = FM.proximasFornadas(3, agora)[0];
      rascunho.ts = prox;
      realocarMeusAssentos();
      salvarRascunho();
      tsVista = prox;
      avisoGlobal = FM.t('app_aviso_passou', { h: FM.hora(prox) });
      render();
      return;
    }

    if (etapaApp === 'fornada') {
      pintarAssentos(tsVista, null, tsVista === rascunho.ts);
      renderBarraFornada();
      const hor = document.getElementById('horarios-grande');
      if (hor) {
        /* atualiza texto de livres sem destruir foco */
        hor.querySelectorAll('.hora-btn').forEach(function (b) {
          const ts = Number(b.dataset.horaTs);
          const e = FM.estadoFornada(ts, { meus: ts === rascunho.ts ? meusAssentos() : [] });
          const s = b.querySelector('.hora-livres');
          if (s) s.textContent = e.livres === 0 ? FM.t('app_cheia') : FM.tn('app_livres', e.livres);
          b.disabled = e.livres === 0;
        });
      }
    } else {
      const est = pintarAssentos(rascunho.ts, null, true);
      atualizarTextoPratos(contarItens(rascunho.itens), est);
      renderBarra();
    }
  }

  function render() {
    if (pedido) renderPedido();
    else if (etapaApp === 'fornada') renderEscolhaFornada();
    else renderPratos();
  }

  /* ---------- eventos ---------- */

  elApp.addEventListener('click', function (ev) {
    const alvo = ev.target.closest ? function (s) { return ev.target.closest(s); } : function () { return null; };

    const btnHora = alvo('[data-hora-ts]');
    if (btnHora) {
      const ts = Number(btnHora.dataset.horaTs);
      if (etapaApp === 'fornada') {
        tsVista = ts;
        limparCache();
        elApp.querySelectorAll('#horarios-grande .hora-btn').forEach(function (b) {
          const s = Number(b.dataset.horaTs) === ts;
          b.classList.toggle('hora-sel', s);
          b.setAttribute('aria-pressed', s ? 'true' : 'false');
        });
        const tEl = document.getElementById('seis-hora');
        if (tEl) tEl.textContent = FM.t('app_fornada_escolhida', { h: FM.hora(ts) });
        pintarAssentos(ts, null, ts === rascunho.ts);
        renderBarraFornada();
      } else {
        /* na tela de pratos, tocar noutro horário troca a fornada e mostra os lugares dela */
        if (!aplicarMudancaNoRascunho(ts)) {
          renderPratos();
          return;
        }
        tsVista = ts;
        limparCache();
        renderPratos();
        anunciar(FM.t('app_fornada_escolhida', { h: FM.hora(ts) }));
      }
      return;
    }

    const btnAdd = alvo('[data-add]');
    if (btnAdd) {
      adicionarRapido(btnAdd.dataset.add, btnAdd);
      return;
    }

    const botaoPrato = alvo('[data-prato]');
    if (botaoPrato) { abrirFicha(botaoPrato.dataset.prato); return; }

    if (alvo('#btn-ir-pratos')) {
      aplicarMudancaNoRascunho(tsVista || rascunho.ts);
      mudarTela('pratos', true);
      return;
    }
    if (alvo('#btn-voltar-fornada')) {
      /* voltar nunca perde os pratos já escolhidos */
      salvarRascunho();
      tsVista = rascunho.ts;
      mudarTela('fornada', true);
      return;
    }

    if (alvo('#btn-novo')) {
      pedido = null;
      FM.apagar(K.pedido);
      rascunho = { ts: null, itens: [] };
      etapaApp = 'fornada';
      tsVista = null;
      busca = '';
      FM.apagar(K.rascunho);
      render();
      topoTela();
    }
  });

  elApp.addEventListener('input', function (ev) {
    if (ev.target && ev.target.id === 'app-busca') {
      busca = ev.target.value;
      renderLista();
    }
  });

  elBarra.addEventListener('click', function (ev) {
    if (!ev.target.closest) return;
    if (ev.target.closest('#btn-revisar')) abrirRevisao();
    if (ev.target.closest('#btn-ir-pratos')) {
      aplicarMudancaNoRascunho(tsVista || rascunho.ts);
      mudarTela('pratos', true);
    }
  });

  dlgPrato.addEventListener('click', function (ev) {
    const t = ev.target;
    if (!t.closest) return;
    if (t.closest('[data-fechar]')) { dlgPrato.close(); return; }
    const passo = t.closest('[data-qtd]');
    if (passo && ficha) {
      if (ficha.max < 1) return;
      ficha.qtd = Math.min(ficha.max, Math.max(1, ficha.qtd + Number(passo.dataset.qtd)));
      atualizarFicha();
      return;
    }
    const addBtn = t.closest('#add');
    if (addBtn) adicionarDaFicha(addBtn);
  });

  dlgPrato.addEventListener('change', function (ev) {
    if (ev.target && ev.target.name === 'variacao' && ficha) {
      ficha.variacaoId = ev.target.value;
      atualizarFicha();
    }
  });

  dlgPrato.addEventListener('close', function () {
    if (ficha) ficha = null;
  });

  dlgRevisao.addEventListener('click', function (ev) {
    const t = ev.target;
    if (!t.closest) return;
    if (t.closest('[data-fechar]')) { dlgRevisao.close(); return; }

    const remover = t.closest('[data-remover]');
    if (remover) {
      rascunho.itens.splice(Number(remover.dataset.remover), 1);
      salvarRascunho();
      erroRevisao = '';
      if (!rascunho.itens.length) { dlgRevisao.close(); render(); return; }
      renderBarra();
      renderRevisao();
      const alvo = dlgRevisao.querySelector('[data-remover]') || dlgRevisao.querySelector('[data-fechar]');
      if (alvo) alvo.focus({ preventScroll: true });
      return;
    }

    if (t.closest('#btn-enviar')) enviar();
  });

  /* voltar do navegador mantém tudo salvo */
  if (window.addEventListener) {
    window.addEventListener('popstate', function (ev) {
      if (dlgPrato.open) { dlgPrato.close(); return; }
      if (dlgRevisao.open) { dlgRevisao.close(); return; }
      if (pedido) { renderPedido(); return; }
      const t = ev.state && ev.state.tela;
      etapaApp = t === 'pratos' ? 'pratos' : 'fornada';
      if (etapaApp === 'pratos') tsVista = rascunho.ts;
      salvarRascunho();
      render();
    });
    window.addEventListener('pagehide', salvarRascunho);
  }

  window.setInterval(atualizarAoVivo, 500);

  /* ---------- início ---------- */

  try { history.replaceState({ tela: pedido ? 'pedido' : etapaApp }, '', window.location.href); } catch (e) { /* ok */ }

  if (pedido) {
    /* pedido em aberto: qualquer recarga abre direto no acompanhamento, sem rascunho sujo */
    rascunho = { ts: null, itens: [] };
  } else {
    restaurarTelaSalva();
    if (etapaApp === 'pratos') ajustarRascunho();
  }

  FM.iniciar(render);

  if (!pedido) {
    try {
      const id = new URLSearchParams(window.location.search).get('prato');
      if (id && FM.pratoPorId(id)) {
        if (etapaApp !== 'pratos') mudarTela('pratos', false);
        abrirFicha(id);
      }
    } catch (e) { /* sem parâmetro */ }
  }
})();
