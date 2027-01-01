/* =========================================================
   Bar Quinto Risco — núcleo dos desenhos em SVG.
   Lápis irregular na comanda, giz na lousa, paleta e gradientes
   compartilhados com js/art-itens.js. Nada de foto.
   ========================================================= */
(function (raiz) {
  'use strict';

  var seq = 0;

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  /* ID único por instância: duas artes iguais na tela nunca brigam por gradiente. */
  function defsBase(u) {
    u = u || '';
    return '<defs>' +
      /* vidro âmbar e cervejas */
      '<linearGradient id="' + u + 'am" x1="0" y1="0" x2="1" y2="0">' +
        '<stop offset="0" stop-color="#4c2008"/><stop offset=".22" stop-color="#9c4c14"/>' +
        '<stop offset=".38" stop-color="#e69835"/><stop offset=".55" stop-color="#b85d16"/>' +
        '<stop offset=".85" stop-color="#6b2f0b"/><stop offset="1" stop-color="#3f1906"/></linearGradient>' +
      '<linearGradient id="' + u + 'amd" x1="0" y1="0" x2="1" y2="0">' +
        '<stop offset="0" stop-color="#1f0d05"/><stop offset=".28" stop-color="#5e2a10"/>' +
        '<stop offset=".42" stop-color="#934a1e"/><stop offset=".7" stop-color="#3b1708"/>' +
        '<stop offset="1" stop-color="#180903"/></linearGradient>' +
      '<linearGradient id="' + u + 'gold" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0" stop-color="#ffd869"/><stop offset=".45" stop-color="#f2b128"/>' +
        '<stop offset="1" stop-color="#bd7310"/></linearGradient>' +
      '<linearGradient id="' + u + 'ipa" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0" stop-color="#f7b23a"/><stop offset=".5" stop-color="#dc7c18"/>' +
        '<stop offset="1" stop-color="#a84a0b"/></linearGradient>' +
      '<linearGradient id="' + u + 'stout" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0" stop-color="#5b2814"/><stop offset=".35" stop-color="#34150b"/>' +
        '<stop offset="1" stop-color="#1b0905"/></linearGradient>' +
      '<linearGradient id="' + u + 'foam" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0" stop-color="#fffaf0"/><stop offset=".65" stop-color="#f0e3c6"/>' +
        '<stop offset="1" stop-color="#d8c196"/></linearGradient>' +
      '<linearGradient id="' + u + 'tanfoam" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0" stop-color="#edd5ab"/><stop offset="1" stop-color="#b98b56"/></linearGradient>' +
      /* vidro transparente */
      '<linearGradient id="' + u + 'glass" x1="0" y1="0" x2="1" y2="0">' +
        '<stop offset="0" stop-color="#d8ece4" stop-opacity=".5"/>' +
        '<stop offset=".2" stop-color="#ffffff" stop-opacity=".22"/>' +
        '<stop offset=".55" stop-color="#ffffff" stop-opacity=".05"/>' +
        '<stop offset=".85" stop-color="#cfe6dc" stop-opacity=".3"/>' +
        '<stop offset="1" stop-color="#f4fffa" stop-opacity=".6"/></linearGradient>' +
      /* metais, papel, comida */
      '<linearGradient id="' + u + 'metal" x1="0" y1="0" x2="1" y2="0">' +
        '<stop offset="0" stop-color="#8e958f"/><stop offset=".25" stop-color="#f2f4ef"/>' +
        '<stop offset=".5" stop-color="#c8cdc6"/><stop offset=".8" stop-color="#e4e7e1"/>' +
        '<stop offset="1" stop-color="#7c837d"/></linearGradient>' +
      '<linearGradient id="' + u + 'lgreen" x1="0" y1="0" x2="1" y2="0">' +
        '<stop offset="0" stop-color="#2b4d1e"/><stop offset=".25" stop-color="#6b9b3a"/>' +
        '<stop offset=".42" stop-color="#a8cc54"/><stop offset=".7" stop-color="#4c7a28"/>' +
        '<stop offset="1" stop-color="#203d14"/></linearGradient>' +
      '<linearGradient id="' + u + 'can" x1="0" y1="0" x2="1" y2="0">' +
        '<stop offset="0" stop-color="#0d271b"/><stop offset=".26" stop-color="#2b6947"/>' +
        '<stop offset=".42" stop-color="#3b825a"/><stop offset=".72" stop-color="#194831"/>' +
        '<stop offset="1" stop-color="#0a2116"/></linearGradient>' +
      '<radialGradient id="' + u + 'crust" cx=".38" cy=".3" r=".75">' +
        '<stop offset="0" stop-color="#f7c458"/><stop offset=".55" stop-color="#d48324"/>' +
        '<stop offset="1" stop-color="#8a410d"/></radialGradient>' +
      '<linearGradient id="' + u + 'skin" x1="0" y1="0" x2="1" y2="1">' +
        '<stop offset="0" stop-color="#f0a845"/><stop offset=".5" stop-color="#c46419"/>' +
        '<stop offset="1" stop-color="#783007"/></linearGradient>' +
      '<linearGradient id="' + u + 'meat" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0" stop-color="#b45c2a"/><stop offset="1" stop-color="#68270e"/></linearGradient>' +
      '<radialGradient id="' + u + 'plate" cx=".5" cy=".38" r=".65">' +
        '<stop offset="0" stop-color="#fbf4e6"/><stop offset=".7" stop-color="#eadcc2"/>' +
        '<stop offset="1" stop-color="#c6b08a"/></radialGradient>' +
      '<radialGradient id="' + u + 'halo" cx=".5" cy=".44" r=".54">' +
        '<stop offset="0" stop-color="#f5e6c4" stop-opacity=".95"/>' +
        '<stop offset=".68" stop-color="#dec292" stop-opacity=".7"/>' +
        '<stop offset="1" stop-color="#c9a97a" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="' + u + 'sombra" cx=".5" cy=".5" r=".5">' +
        '<stop offset="0" stop-color="#140b04" stop-opacity=".38"/>' +
        '<stop offset="1" stop-color="#140b04" stop-opacity="0"/></radialGradient>' +
      '</defs>';
  }

  /* Prefixo único nos ids de gradiente: cada instância inline é independente. */
  function desenhoSVG(inner) {
    seq += 1;
    var u = 'u' + seq + '-';
    var corpo = inner.replace(/\{\{u\}\}/g, u);
    return '<svg class="arte-svg" viewBox="0 0 200 200" aria-hidden="true" focusable="false">' +
      defsBase(u) + corpo + '</svg>';
  }

  function halo(x, y, rx, ry) {
    return '<ellipse cx="' + (x || 100) + '" cy="' + (y || 96) + '" rx="' + (rx || 88) + '" ry="' + (ry || 90) + '" fill="url(#{{u}}halo)"/>';
  }
  function sombra(cx, cy, rx, ry) {
    return '<ellipse cx="' + cx + '" cy="' + cy + '" rx="' + rx + '" ry="' + ry + '" fill="url(#{{u}}sombra)"/>';
  }

  /* Gotas de suor na garrafa/copo: luz em cima, sombra embaixo. */
  function gotas(lista) {
    return lista.map(function (p) {
      return '<ellipse cx="' + p[0] + '" cy="' + p[1] + '" rx="' + p[2] + '" ry="' + (p[3] || p[2]) + '" fill="#eaf7ef" fill-opacity=".36"/>' +
        '<circle cx="' + (p[0] - p[2] * 0.3) + '" cy="' + (p[1] - p[2] * 0.35) + '" r="' + (p[2] * 0.34) + '" fill="#ffffff" fill-opacity=".8"/>';
    }).join('');
  }

  function capinha(x, y, w, cor) {
    return '<path d="M' + x + ' ' + (y + 8) + ' L' + (x + 1.5) + ' ' + y + ' L' + (x + w - 1.5) + ' ' + y + ' L' + (x + w) + ' ' + (y + 8) + ' Z" fill="' + (cor || '#edb62c') + '" stroke="#4c2909" stroke-width="1.4" stroke-linejoin="round"/>' +
      '<path d="M' + (x + 2) + ' ' + (y + 7) + ' h' + (w - 4) + '" stroke="#4c2909" stroke-width="2" stroke-dasharray="2.2 2.2"/>';
  }

  /* Marca de riscos dentro dos rótulos impressos: quatro e o quinto. */
  function marcaRotulo(x, y, escala, cor) {
    return '<g transform="translate(' + x + ' ' + y + ') scale(' + escala + ')" fill="none" stroke="' + cor + '" stroke-width="2.6" stroke-linecap="round">' +
      '<path d="M4 14 L4.4 2"/><path d="M10.5 14 L10.2 2.3"/><path d="M17 14.2 L17.3 1.8"/><path d="M23.5 14 L23 2.4"/>' +
      '<path d="M1 12.5 L26.5 3.4" stroke-width="2.8"/></g>';
  }

  /* ---------------- riscos a lápis e a giz ----------------
     Cada traço nasce com leve inclinação, comprimento e peso próprios.
     A variação é determinística (semente = índice do bloco/traço):
     a comanda nunca muda de forma ao recarregar. */
  function rand(semente) {
    var x = Math.sin(semente * 127.1 + 311.7) * 43758.5453;
    return x - Math.floor(x);
  }

  function tracoVertical(i, bloco, seed) {
    var s = seed + bloco * 13 + i * 7;
    var xBase = 6 + i * 6.4;
    var x1 = xBase + (rand(s) - 0.5) * 2.1;
    var y1 = 26.5 + (rand(s + 1) - 0.5) * 2.4;
    var x2 = xBase + (rand(s + 2) - 0.5) * 2.4;
    var y2 = 3.2 + (rand(s + 3) - 0.5) * 2.6;
    var cx = (x1 + x2) / 2 + (rand(s + 4) - 0.5) * 2.2;
    var cy = (y1 + y2) / 2;
    var sw = (1.95 + rand(s + 5) * 0.55).toFixed(2);
    return { d: 'M' + x1.toFixed(2) + ' ' + y1.toFixed(2) + ' Q' + cx.toFixed(2) + ' ' + cy.toFixed(2) + ' ' + x2.toFixed(2) + ' ' + y2.toFixed(2), sw: sw };
  }

  function tracoQuinto(bloco, seed) {
    var s = seed + bloco * 29 + 101;
    var x1 = 1.6 + (rand(s) - 0.5) * 2;
    var y1 = 23.8 + (rand(s + 1) - 0.5) * 2.5;
    var x2 = 30.4 + (rand(s + 2) - 0.5) * 2.4;
    var y2 = 7.4 + (rand(s + 3) - 0.5) * 2.6;
    var cx = 16 + (rand(s + 4) - 0.5) * 3;
    var cy = 13.5 + (rand(s + 5) - 0.5) * 3;
    return { d: 'M' + x1.toFixed(2) + ' ' + y1.toFixed(2) + ' Q' + cx.toFixed(2) + ' ' + cy.toFixed(2) + ' ' + x2.toFixed(2) + ' ' + y2.toFixed(2), sw: (2.5 + rand(s + 6) * 0.4).toFixed(2) };
  }

  /* Marcações novas são riscadas uma a uma, na ordem cronológica em que as
     cervejas chegaram. animarDesde = índice global (zero-based) do primeiro
     risco novo; traços anteriores a ele ficam estáticos. */
  function atrasoAnimacao(indiceGlobal, desde) {
    if (indiceGlobal < desde) return null;
    var seq = indiceGlobal - desde;
    return Math.min(seq * 95, 760); /* teto de espera mesmo em rodadas enormes */
  }

  function blocoRiscos(qtd, o) {
    var seed = o.seed || 7;
    var desde = o.animarDesde;
    var s = '', i, t;
    for (i = 0; i < Math.min(qtd, 4); i++) {
      t = tracoVertical(i, o.indiceBloco, seed);
      var gi = o.indiceBloco * 5 + i;
      var atraso = desde !== null ? atrasoAnimacao(gi, desde) : null;
      var clsS = 'risco-sombra' + (atraso !== null ? ' risco-sombra-novo' : '');
      var clsT = 'risco' + (atraso !== null ? ' risco-novo' : '');
      var stS = atraso !== null ? ' style="animation-delay:' + atraso + 'ms"' : '';
      var stT = atraso !== null ? ' style="animation-delay:' + atraso + 'ms"' : '';
      s += '<path class="' + clsS + '" d="' + t.d + '" stroke-width="' + (parseFloat(t.sw) + 1.4).toFixed(2) + '" pathLength="10"' + stS + '/>';
      s += '<path class="' + clsT + '" d="' + t.d + '" stroke-width="' + t.sw + '" pathLength="10"' + stT + '/>';
    }
    if (qtd >= 5) {
      var q = tracoQuinto(o.indiceBloco, seed);
      var giQ = o.indiceBloco * 5 + 4;
      var atrQ = desde !== null ? atrasoAnimacao(giQ, desde) : null;
      var clsQS = 'risco-quinto-sombra' + (atrQ !== null ? ' risco-quinto-sombra-novo' : '');
      var clsQT = 'risco risco--quinto' + (atrQ !== null ? ' risco--quinto-novo' : '');
      var stQS = atrQ !== null ? ' style="animation-delay:' + atrQ + 'ms"' : '';
      var stQT = atrQ !== null ? ' style="animation-delay:' + atrQ + 'ms"' : '';
      s += '<path class="' + clsQS + '" d="' + q.d + '" stroke-width="' + (parseFloat(q.sw) + 1.6).toFixed(2) + '" pathLength="10"' + stQS + '/>';
      s += '<path class="' + clsQT + '" d="' + q.d + '" stroke-width="' + q.sw + '" pathLength="10"' + stQT + '/>';
    }
    return '<svg class="riscos__bloco" viewBox="0 -2 32 34" aria-hidden="true" focusable="false">' + s + '</svg>';
  }

  function riscos(n, opcoes) {
    var o = opcoes || {};
    n = Math.max(0, Math.floor(n) || 0);
    if (!n) return '';
    var total = Math.ceil(n / 5), blocos = [], resto = n, b, q;
    var desde = (typeof o.animarDesde === 'number' && isFinite(o.animarDesde)) ? Math.max(0, o.animarDesde) : null;
    for (b = 0; b < total; b++) {
      q = Math.min(5, resto);
      resto -= q;
      blocos.push(blocoRiscos(q, { indiceBloco: b, animarDesde: desde, seed: o.seed || 7 }));
    }
    var attrs = o.rotulo ? ' role="img" aria-label="' + esc(o.rotulo) + '"' : ' aria-hidden="true"';
    return '<span class="riscos' + (o.estilo ? ' riscos--' + o.estilo : '') + (o.classe ? ' ' + o.classe : '') + '"' + attrs + '>' + blocos.join('') + '</span>';
  }

  /* Lápis de carpinteiro: corpo hexagonal amarelo, mina escura, apontado na diagonal. */
  function lapis(classe) {
    seq += 1;
    var gid = 'lap' + seq;
    return '<svg class="arte-svg lapis-svg ' + (classe || '') + '" viewBox="0 0 220 72" aria-hidden="true" focusable="false">' +
      '<defs><linearGradient id="' + gid + '" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0" stop-color="#f8cf57"/><stop offset=".45" stop-color="#edb62c"/><stop offset="1" stop-color="#b88212"/></linearGradient></defs>' +
      '<g transform="rotate(-8 110 36)">' +
      '<ellipse cx="116" cy="57" rx="96" ry="6" fill="#0e1a13" opacity=".22"/>' +
      '<polygon points="14,22 32,18 32,52 14,48" fill="#3a332b"/>' +
      '<polygon points="14,22 32,18 32,52 14,48" fill="#4d4337" opacity=".4"/>' +
      '<rect x="32" y="18" width="126" height="34" fill="url(#' + gid + ')"/>' +
      '<rect x="32" y="18" width="126" height="10" fill="#ffe07d" opacity=".65"/>' +
      '<rect x="32" y="43" width="126" height="9" fill="#9c6c0d" opacity=".45"/>' +
      '<polygon points="158,18 198,30 198,40 158,52" fill="#e4c397"/>' +
      '<polygon points="158,18 198,30 172,32" fill="#f4dcc0"/>' +
      '<polygon points="158,41 198,40 158,52" fill="#b98f58"/>' +
      '<polygon points="198,30 211,35 198,40" fill="#2b2520"/>' +
      '<path d="M50 27 h60 M64 38 h40" stroke="#5c420d" stroke-width="1.6" opacity=".55" stroke-linecap="round"/>' +
      '<path d="M52 47 l-3 -16 M59 47 l-3 -15" stroke="#2f2822" stroke-width="2" opacity=".55" stroke-linecap="round"/>' +
      '</g></svg>';
  }

  /* Mapa da esquina, desenhado a giz */
  function mapa() {
    return '<svg class="mapa" viewBox="0 0 360 264" role="img" aria-hidden="false">' +
      '<g class="f-lousa-700">' +
      '<rect x="10" y="10" width="112" height="98" rx="4"/>' +
      '<rect x="158" y="10" width="192" height="98" rx="4"/>' +
      '<rect x="10" y="152" width="112" height="98" rx="4"/>' +
      '<rect x="158" y="152" width="192" height="98" rx="4"/>' +
      '</g>' +
      '<g class="s-giz stroke-fraco" stroke-width="1.4" fill="none">' +
      '<rect x="10" y="10" width="112" height="98" rx="4"/>' +
      '<rect x="158" y="10" width="192" height="98" rx="4"/>' +
      '<rect x="10" y="152" width="112" height="98" rx="4"/>' +
      '<rect x="158" y="152" width="192" height="98" rx="4"/>' +
      '</g>' +
      '<g class="s-giz stroke-fraco" stroke-width="1.6" fill="none" stroke-dasharray="9 9">' +
      '<path d="M0 130h360"/><path d="M140 0v264"/>' +
      '</g>' +
      '<text class="mapa__rua" x="250" y="124" text-anchor="middle">Rua do Risco</text>' +
      '<text class="mapa__rua" x="151" y="66" text-anchor="middle" transform="rotate(-90 151 66)">Rua da Ladeira</text>' +
      '<g>' +
      '<rect class="f-lousa-900" x="168" y="162" width="46" height="38" rx="3"/>' +
      '<rect class="s-giz" stroke-width="1.6" fill="none" x="168" y="162" width="46" height="38" rx="3"/>' +
      '<circle class="f-lata" cx="191" cy="178" r="7"/>' +
      '<path class="s-lousa" stroke-width="1.6" fill="none" d="M186 178h10M188.5 174v8M193.5 174v8"/>' +
      '<path class="s-giz stroke-fraco" stroke-width="1.4" fill="none" d="M214 178h24"/>' +
      '<text class="mapa__bar" x="352" y="182" text-anchor="end">Bar Quinto Risco</text>' +
      '</g>' +
      '<text class="mapa__bairro" x="22" y="243">Vila do Risco</text>' +
      '</svg>';
  }

  raiz.QR_ART_BASE = {
    desenhoSVG: desenhoSVG,
    halo: halo,
    sombra: sombra,
    gotas: gotas,
    capinha: capinha,
    marcaRotulo: marcaRotulo,
    esc: esc
  };

  raiz.QR_ARTE = {
    riscos: riscos,
    lapis: lapis,
    mapa: mapa,
    lousaCena: function () {
      var itens = raiz.QR_ART_ITENS || {};
      return itens['lousa-cena'] ? itens['lousa-cena']() : '';
    },
    arte: function (chave) {
      var reg = raiz.QR_ART_ITENS || {};
      return reg[chave] ? reg[chave](raiz.QR_ART_BASE) : desenhoSVG(halo() + '<circle cx="100" cy="100" r="50" fill="#edb62c"/>');
    },
    marca: function () {
      return riscos(5, { seed: 19 });
    }
  };
})(typeof window !== 'undefined' ? window : globalThis);
