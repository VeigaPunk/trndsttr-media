/* =========================================================
   Bar Quinto Risco — página inicial
   Desenha a lousa da capa, o mapa a giz e a tabela de horários
   com o estado "aberto agora" calculado de verdade.
   ========================================================= */
(function () {
  'use strict';

  var D = window.QR_DADOS;
  var A = window.QR_ARTE;
  var I = window.QR_IDIOMA;

  /* ---------- marca e lousa ---------- */
  function desenharMarca() {
    document.querySelectorAll('[data-marca-risco]').forEach(function (el) {
      el.innerHTML = A.marca(false);
    });
  }

  function desenharLousa() {
    var alvo = document.getElementById('hero-lousa');
    if (!alvo) return;
    alvo.setAttribute('aria-label', I.t('hero.lousa.rotulo'));
    alvo.innerHTML = A.lousaCena();
  }

  function desenharMapa() {
    var alvo = document.getElementById('mapa-alvo');
    if (!alvo) return;
    alvo.innerHTML = A.mapa();
    var svg = alvo.querySelector('svg');
    if (svg) {
      svg.setAttribute('role', 'img');
      svg.setAttribute('aria-label', I.t('onde.mapa.rotulo'));
    }
  }

  /* ---------- horários ---------- */
  function minutosDe(hhmm) {
    var p = String(hhmm).split(':');
    return parseInt(p[0], 10) * 60 + parseInt(p[1], 10);
  }

  function comoHora(minutos) {
    var m = ((minutos % 1440) + 1440) % 1440;
    return ('0' + Math.floor(m / 60)).slice(-2) + ':' + ('0' + (m % 60)).slice(-2);
  }

  var DIAS = [1, 2, 3, 4, 5, 6, 0];

  function semanaDeIntervalos() {
    var lista = [];
    D.HORARIOS.forEach(function (h) {
      if (!h.abre) return;
      var abre = minutosDe(h.abre), fecha = minutosDe(h.fecha);
      var duracao = fecha > abre ? fecha - abre : 1440 - abre + fecha;
      var inicio = h.dia * 1440 + abre;
      lista.push({ inicio: inicio, fim: inicio + duracao, inicioSemana: inicio });
    });
    return lista;
  }

  function situacao(agora) {
    var semana = semanaDeIntervalos();
    var W = agora.getDay() * 1440 + agora.getHours() * 60 + agora.getMinutes();
    var aberto = null, proximo = null, i, iv, ini;

    for (i = 0; i < semana.length; i++) {
      iv = semana[i];
      if (W >= iv.inicio && W < iv.fim) { aberto = iv; break; }
    }

    if (aberto) {
      return { aberto: true, fechaMin: aberto.fim % 1440 };
    }

    for (i = 0; i < semana.length; i++) {
      iv = semana[i];
      for (var v = 0; v < 2; v++) {
        ini = iv.inicio + v * 10080;
        if (ini > W && (!proximo || ini < proximo.ini)) {
          proximo = { ini: ini, abreMin: ini % 1440 };
        }
      }
    }
    return { aberto: false, proximo: proximo, dias: proximo ? Math.floor(proximo.ini / 1440) - Math.floor(W / 1440) : 99 };
  }

  function desenharHorarios() {
    var corpo = document.getElementById('corpo-horarios');
    if (corpo) {
      var hoje = new Date().getDay();
      corpo.innerHTML = D.HORARIOS.slice().sort(function (a, b) {
        return DIAS.indexOf(a.dia) - DIAS.indexOf(b.dia);
      }).map(function (h) {
        var nome = I.t('horarios.dia.' + h.dia);
        var valor = h.abre
          ? h.abre + '–' + h.fecha
          : I.t('horarios.fechado');
        return '<tr' +
          (h.dia === hoje ? ' data-hoje="sim" data-hoje-texto="' + I.t('horarios.hoje') + '"' : '') +
          (h.abre ? '' : ' data-fechado="sim"') + '>' +
          '<th scope="row">' + nome + '</th>' +
          '<td>' + valor + '</td>' +
          '</tr>';
      }).join('');
    }
    desenharEstado();
  }

  function desenharEstado() {
    var bloco = document.getElementById('estado-agora');
    var texto = document.getElementById('estado-texto');
    var detalhe = document.getElementById('estado-detalhe');
    if (!bloco || !texto) return;

    var s = situacao(new Date());
    bloco.setAttribute('data-aberto', s.aberto ? 'sim' : 'nao');
    texto.textContent = s.aberto ? I.t('horarios.abertoAgora') : I.t('horarios.fechadoAgora');

    if (s.aberto) {
      detalhe.textContent = '— ' + I.t('horarios.fechaAs', { hora: comoHora(s.fechaMin) });
      return;
    }
    if (!s.proximo) {
      detalhe.textContent = '';
      return;
    }
    var hora = comoHora(s.proximo.abreMin);
    var frase;
    if (s.dias === 0) frase = I.t('horarios.abreHoje', { hora: hora });
    else if (s.dias === 1) frase = I.t('horarios.abreAmanha', { hora: hora });
    else {
      var diaSemana = Math.floor((s.proximo.ini % 10080) / 1440);
      var nomeDia = I.t('horarios.dia.' + diaSemana);
      if (I.atual() !== 'en') nomeDia = nomeDia.toLowerCase();
      frase = I.t('horarios.abreDia', { dia: nomeDia, hora: hora });
    }
    detalhe.textContent = '— ' + frase;
  }

  /* ---------- ciclo ---------- */
  function desenharTudo() {
    desenharMarca();
    desenharLousa();
    desenharMapa();
    desenharHorarios();
  }

  document.addEventListener('qr:idioma', desenharTudo);
  desenharTudo();
  I.iniciar();
  window.setInterval(desenharEstado, 60000);
})();
