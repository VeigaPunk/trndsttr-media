/* Forno Miúdo — louça esmaltada e os 14 pratos vistos de cima.
   Volume com gradientes radiais, sombra macia, brilho especular e esmalte de verdade:
   fundo branco vítreo, pintinhas de cobalto, borda azul pintada irregular e UMA lasca.
   Todas as definições (gradientes, filtros, padrão) ficam num <svg> único em instalarDefs(). */

(function () {
  'use strict';

  function hash(txt) {
    let h = 2166136261;
    for (let i = 0; i < txt.length; i++) { h ^= txt.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }

  function seminare(seed) {
    let s = seed >>> 0;
    return function () {
      s = (s + 0x6D2B79F5) | 0;
      let t = Math.imul(s ^ (s >>> 15), 1 | s);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const f1 = (n) => n.toFixed(1);

  /* sombra macia de contato sobre o esmalte */
  function sombra(cx, cy, rx, ry, op) {
    return '<ellipse cx="' + f1(cx) + '" cy="' + f1(cy) + '" rx="' + f1(rx) + '" ry="' + f1(ry) + '" fill="#141c2e" opacity="' + (op || .26) + '" filter="url(#fm-b4)"/>';
  }

  /* reflexo branco especular — o que dá gordura, molho e brilho de forno */
  function brilho(cx, cy, rx, ry, rot, op) {
    return '<ellipse cx="' + f1(cx) + '" cy="' + f1(cy) + '" rx="' + f1(rx) + '" ry="' + f1(ry) + '" fill="#ffffff" opacity="' + (op === undefined ? .62 : op) + '"' +
      (rot ? ' transform="rotate(' + rot + ' ' + f1(cx) + ' ' + f1(cy) + ')"' : '') + '/>';
  }

  /* pintas soltas (farinha, sal grosso, pimenta, ervas) */
  function pontos(seed, n, cx, cy, alcance, rMin, rMax, cor, op) {
    const rnd = seminare(seed);
    let s = '';
    for (let i = 0; i < n; i++) {
      const a = rnd() * Math.PI * 2;
      const d = Math.sqrt(rnd()) * alcance;
      s += '<circle cx="' + f1(cx + Math.cos(a) * d) + '" cy="' + f1(cy + Math.sin(a) * d) + '" r="' + f1(rMin + rnd() * (rMax - rMin)) + '" fill="' + cor + '" opacity="' + (op || .85) + '"/>';
    }
    return s;
  }

  /* manjericão, hortelã ou folha verde com nervura e sombra */
  function folha(x, y, rot, esc, corA, corB) {
    const g = 'url(#' + (corA || 'fm-folha') + ')';
    return '<g transform="translate(' + x + ' ' + y + ') rotate(' + rot + ') scale(' + (esc || 1) + ')">' +
      '<path d="M-15 4 C-12 -11 8 -16 17 -2 C9 11 -9 13 -15 4 Z" fill="#1d2b14" opacity=".26" transform="translate(1.5 3)" filter="url(#fm-b15)"/>' +
      '<path d="M-16 0 C-12 -14 9 -17 18 0 C9 13 -10 14 -16 0 Z" fill="' + g + '"/>' +
      '<path d="M-14 0 C-4 -3 6 -2 15 0" fill="none" stroke="' + (corB || '#b9d484') + '" stroke-width="1.3" opacity=".7"/>' +
      '<path d="M-7 -3 C-2 -8 6 -9 11 -6" fill="none" stroke="#e8f6c8" stroke-width="1.4" opacity=".38"/>' +
      '</g>';
  }

  /* alecrim / tomilho: raminho fino com agulhas */
  function raminho(x, y, rot, esc) {
    let agulhas = '';
    for (let i = -14; i <= 14; i += 4) {
      agulhas += '<path d="M' + i + ' 0 l-3 -6 M' + i + ' 0 l3 6"/>';
    }
    return '<g transform="translate(' + x + ' ' + y + ') rotate(' + rot + ') scale(' + (esc || 1) + ')">' +
      '<g fill="none" stroke="#355428" stroke-width="1.8" stroke-linecap="round">' + agulhas +
      '<path d="M-18 0 H18" stroke-width="1.6"/>' +
      '<path d="M-15 -2 L-10 -7 M2 -2 L7 -7" stroke="#76975a" stroke-width="1.2"/>' +
      '</g></g>';
  }

  /* fatia de limão vista de cima */
  function limao(x, y, r) {
    return '<g transform="translate(' + x + ' ' + y + ')">' +
      '<circle r="' + r + '" fill="#c99c1e"/><circle r="' + (r - 2.5) + '" fill="#fff7cf"/>' +
      '<circle r="' + (r - 5) + '" fill="#f2cf45"/>' +
      '<g stroke="#fff7cf" stroke-width="2" fill="none">' +
      '<path d="M0 -' + (r - 5) + ' V' + (r - 5) + ' M-' + (r - 5) + ' 0 H' + (r - 5) + ' M-' + (r - 4) + ' -' + (r - 4) + ' L' + (r - 4) + ' ' + (r - 4) + ' M-' + (r - 4) + ' ' + (r - 4) + ' L' + (r - 4) + ' -' + (r - 4) + '"/>' +
      '</g>' + brilho(-r * .35, -r * .35, r * .22, r * .1, -40, .7) + '</g>';
  }

  /* --------- os catorze pratos --------- */

  function fatiaPao(cx, cy, rot, w, h) {
    const rx = w / 2, ry = h / 2;
    let alveolos = '';
    const rnd = seminare(Math.round(cx * 13 + cy * 7));
    for (let i = 0; i < 22; i++) {
      const a = rnd() * Math.PI * 2, d = Math.sqrt(rnd());
      const px = Math.cos(a) * d * (rx - 14), py = Math.sin(a) * d * (ry - 12);
      const r = 1.6 + rnd() * 3.2;
      alveolos += '<ellipse cx="' + f1(px) + '" cy="' + f1(py) + '" rx="' + f1(r * 1.3) + '" ry="' + f1(r) + '" fill="#b98945"/>' +
        '<path d="M' + f1(px - r) + ' ' + f1(py - r * .6) + ' q' + f1(r) + ' -' + f1(r * .8) + ' ' + f1(r * 2) + ' 0" fill="none" stroke="#fff2cf" stroke-width="1" opacity=".8"/>';
    }
    return '<g transform="translate(' + cx + ' ' + cy + ') rotate(' + rot + ')">' +
      sombra(3, 6, rx + 2, ry + 2, .3) +
      '<rect x="' + (-rx) + '" y="' + (-ry) + '" width="' + w + '" height="' + h + '" rx="' + (h * .46) + '" fill="url(#fm-casca)"/>' +
      '<rect x="' + (-rx + 6.5) + '" y="' + (-ry + 6.5) + '" width="' + (w - 13) + '" height="' + (h - 13) + '" rx="' + (h * .36) + '" fill="url(#fm-migalha)"/>' +
      alveolos +
      '<path d="M' + (-rx + 12) + ' ' + (-ry + 10) + ' q' + f1(rx * .9) + ' -8 ' + f1(w - 34) + ' 2" fill="none" stroke="#ffffff" stroke-width="3" opacity=".38" stroke-linecap="round"/>' +
      pontos(Math.round(cx), 18, 0, 0, Math.min(rx, ry) - 8, .8, 1.7, '#ffffff', .55) +
      '</g>';
  }

  function massaCrusta(rx, ry, cor) {
    return '<ellipse cx="0" cy="0" rx="' + rx + '" ry="' + ry + '" fill="' + (cor || 'url(#fm-dourado)') + '"/>';
  }

  const DESENHOS = {
    /* 1. Pão de Fornada: três fatias grossas de pão rústico, migalha aberta e manteiga derretendo */
    pao: function () {
      return '<g>' +
        fatiaPao(82, 80, -14, 80, 56) +
        fatiaPao(114, 100, -8, 80, 56) +
        fatiaPao(90, 122, -5, 80, 56) +
        /* manteiga de garrafa derretendo por cima */
        '<path d="M68 62 q20 -10 42 0 q8 10 -4 17 q-22 7 -38 -2 q-8 -8 0 -15 z" fill="url(#fm-manteiga)" opacity=".9"/>' +
        '<rect x="76" y="56" width="28" height="19" rx="4" fill="url(#fm-manteiga)" transform="rotate(-10 90 65)"/>' +
        brilho(85, 61, 9, 2.6, -12, .8) +
        pontos(5, 16, 100, 104, 66, .7, 1.5, '#8a5a22', .55) +
        '</g>';
    },

    /* 2. Focaccia: chapa dourada alta, covas fundas com azeite, cebola caramelizada e alecrim */
    focaccia: function () {
      let covas = '';
      const pos = [[-38, -26], [0, -32], [38, -26], [-44, 4], [-6, 2], [34, 4], [-34, 34], [6, 32], [42, 32]];
      pos.forEach(([dx, dy]) => {
        const x = 100 + dx, y = 100 + dy;
        covas += '<ellipse cx="' + x + '" cy="' + y + '" rx="10" ry="8" fill="#a8651f" opacity=".85"/>' +
          '<ellipse cx="' + (x + 1) + '" cy="' + (y + 1.5) + '" rx="6.5" ry="4.5" fill="#d99b2b"/>' +
          brilho(x - 2, y - 1, 3, 1.6, -20, .7);
      });
      return '<g transform="rotate(-6 100 100)">' +
        sombra(102, 108, 64, 50, .32) +
        '<rect x="34" y="50" width="132" height="100" rx="18" fill="url(#fm-casca)"/>' +
        '<rect x="40" y="56" width="120" height="88" rx="14" fill="url(#fm-dourado)"/>' +
        '<g fill="#f7c855" opacity=".32">' +
        '<circle cx="62" cy="86" r="12"/><circle cx="118" cy="76" r="14"/><circle cx="96" cy="118" r="13"/><circle cx="140" cy="122" r="10"/>' +
        '</g>' + covas +
        /* cebola em pétalas caramelizadas */
        '<g fill="none" stroke-linecap="round">' +
        '<path d="M48 66 Q76 50 102 64" stroke="#8d4d18" stroke-width="9"/><path d="M48 65 Q76 49 102 63" stroke="#d88d3a" stroke-width="6"/>' +
        '<path d="M86 94 Q118 76 148 92" stroke="#8d4d18" stroke-width="9"/><path d="M86 93 Q118 75 148 91" stroke="#df9a47" stroke-width="6"/>' +
        '<path d="M50 124 Q78 110 106 126" stroke="#8d4d18" stroke-width="9"/><path d="M50 123 Q78 109 106 125" stroke="#d88d3a" stroke-width="6"/>' +
        '<path d="M116 138 Q136 128 152 134" stroke="#8d4d18" stroke-width="7"/><path d="M116 137 Q136 127 152 133" stroke="#e5a453" stroke-width="4.5"/>' +
        '</g>' +
        raminho(74, 96, 28, .8) + raminho(128, 118, -24, .75) + raminho(124, 62, 12, .7) +
        brilho(76, 70, 22, 7, -18, .35) +
        pontos(19, 26, 100, 100, 58, .9, 1.9, '#fffdf4', .92) +
        '</g>';
    },

    /* 3. Pastel de Vento: massa lisa e bolhas douradas, borda pressionada redonda (sem dentes de serra) */
    pastel: function (cx, cy, rot, rasgado) {
      let prensa = '';
      for (let x = -38; x <= 38; x += 7.6) {
        const y = 11 + (1 - (x / 48) * (x / 48)) * 5.5;
        prensa += '<path d="M' + f1(x) + ' ' + f1(y - 3) + ' L' + f1(x) + ' ' + f1(y + 3.5) + '" stroke="#a45c1c" stroke-width="2" stroke-linecap="round" opacity=".75"/>';
      }
      return '<g transform="translate(' + cx + ' ' + cy + ') rotate(' + rot + ')">' +
        sombra(3, 7, 48, 28, .28) +
        '<path d="M-48 12 A48 46 0 0 1 48 12 Q0 25 -48 12 Z" fill="url(#fm-dourado)"/>' +
        /* borda selada redonda e lisa */
        '<path d="M-47 12 Q0 24 47 12" fill="none" stroke="#b97022" stroke-width="9" stroke-linecap="round"/>' +
        '<path d="M-46 10 Q0 21 46 10" fill="none" stroke="#f5d184" stroke-width="4.5" stroke-linecap="round"/>' +
        prensa +
        '<path d="M-44 8 A44 42 0 0 1 44 8" fill="none" stroke="#a45e1b" stroke-width="1.8" opacity=".55"/>' +
        /* bolhas arredondadas de massa */
        '<g fill="#c27b28" opacity=".42">' +
        '<ellipse cx="-26" cy="-12" rx="7" ry="4.5"/><ellipse cx="8" cy="-25" rx="5.5" ry="4"/><ellipse cx="28" cy="-10" rx="7.5" ry="5"/><ellipse cx="-6" cy="-3" rx="4.5" ry="3.2"/>' +
        '</g>' +
        brilho(-18, -25, 15, 5, -20, .55) + brilho(18, -20, 8, 3, 20, .45) +
        (rasgado ? '<path d="M24 -14 Q40 -4 49 10 Q38 14 26 8 Q20 0 24 -14 Z" fill="#6b3810"/>' +
          '<path d="M23 -13 Q36 -4 53 17 Q42 13 33 12 Q26 4 20 -6 Z" fill="url(#fm-queijo)"/>' +
          '<path d="M25 -8 Q42 5 60 20 M28 -3 Q45 11 57 25" fill="none" stroke="#fff4cc" stroke-width="4.5" stroke-linecap="round"/>' +
          brilho(36, 6, 6, 2, 35, .8) : '') +
        '</g>';
    },

    /* 4. Margherita: borda alta leopardo, molho de tomate, mussarela derretida e manjericão */
    margherita: function () {
      let manchas = '';
      for (let i = 0; i < 24; i++) {
        const a = i / 24 * Math.PI * 2;
        const r = 71 + (i % 3) * 3;
        manchas += '<circle cx="' + f1(100 + Math.cos(a) * r) + '" cy="' + f1(100 + Math.sin(a) * r) + '" r="' + (2.2 + (i % 4)) + '" fill="#3b210d" opacity=".72"/>';
      }
      const piscinas = [[78, 76, 22, 18], [126, 82, 20, 17], [96, 122, 24, 18], [138, 120, 14, 12], [62, 112, 15, 13]];
      let queijos = '';
      piscinas.forEach(([x, y, rx, ry], i) => {
        queijos += '<ellipse cx="' + (x + 2) + '" cy="' + (y + 3) + '" rx="' + (rx + 3) + '" ry="' + (ry + 3) + '" fill="#d98b25" opacity=".45"/>' +
          '<path d="M' + (x - rx) + ' ' + y + ' C' + (x - rx) + ' ' + (y - ry * 1.2) + ' ' + (x + rx * .4) + ' ' + (y - ry * 1.2) + ' ' + (x + rx) + ' ' + (y - 2) +
          ' C' + (x + rx * 1.15) + ' ' + (y + ry) + ' ' + (x - rx * .3) + ' ' + (y + ry * 1.2) + ' ' + (x - rx) + ' ' + y + ' Z" fill="url(#fm-queijo)"/>' +
          brilho(x - rx * .3, y - ry * .35, rx * .42, ry * .25, -20, .75) +
          '<circle cx="' + (x + rx * .3) + '" cy="' + (y + ry * .3) + '" r="3.2" fill="#c97b2a" opacity=".45"/>';
      });
      return '<g>' +
        '<circle cx="100" cy="100" r="80" fill="url(#fm-pizza-crust)"/>' +
        '<circle cx="100" cy="100" r="79" fill="none" stroke="#8f4715" stroke-width="1.6" opacity=".6"/>' +
        manchas +
        '<circle cx="100" cy="100" r="63" fill="url(#fm-tomate)"/>' +
        '<circle cx="100" cy="100" r="63" fill="none" stroke="#8f2312" stroke-width="3" opacity=".5"/>' +
        queijos +
        '<path d="M100 37 A63 63 0 0 1 156 86" fill="none" stroke="#ff9b6b" stroke-width="3" opacity=".45" stroke-linecap="round"/>' +
        folha(104, 94, -24, 1.25) + folha(70, 102, 152, 1.05) + folha(126, 108, 22, 1.0) + folha(94, 66, -70, .85) +
        '<g fill="#f4bd35" opacity=".72">' + '<circle cx="112" cy="114" r="4"/><circle cx="86" cy="96" r="3"/><circle cx="122" cy="66" r="3.5"/><circle cx="68" cy="88" r="2.6"/>' + '</g>' +
        pontos(77, 22, 100, 100, 56, .8, 1.8, '#5e1e0c', .4) +
        '</g>';
    },

    /* 5. Beringela na Brasa: duas metades tostadas, tahine batido, ervas e limão */
    beringela: function (cx, cy, rot) {
      return '<g transform="translate(' + cx + ' ' + cy + ') rotate(' + rot + ')">' +
        sombra(3, 7, 54, 27, .3) +
        '<ellipse rx="56" ry="28" fill="url(#fm-berinjela)"/>' +
        '<ellipse rx="49" ry="22" fill="url(#fm-berinjela-polpa)"/>' +
        /* grelhado em losango na polpa */
        '<g stroke="#4b2b18" stroke-width="2.4" opacity=".55" fill="none">' +
        '<path d="M-36 -16 L-12 20 M-18 -20 L6 20 M0 -21 L24 18 M18 -20 L40 14"/>' +
        '<path d="M-36 16 L-12 -20 M-18 20 L6 -21 M0 21 L24 -18 M18 20 L40 -14"/>' +
        '</g>' +
        '<path d="M-44 -12 A48 22 0 0 1 40 -14" fill="none" stroke="#d79a52" stroke-width="3" opacity=".35"/>' +
        /* fio de tahine cremoso */
        '<path d="M-42 4 C-28 -14 -16 16 -2 -4 C12 -20 24 14 44 -4" fill="none" stroke="#9c7e4d" stroke-width="9" opacity=".35" stroke-linecap="round"/>' +
        '<path d="M-42 3 C-28 -15 -16 15 -2 -5 C12 -21 24 13 44 -5" fill="none" stroke="url(#fm-tahine)" stroke-width="7.5" stroke-linecap="round"/>' +
        '<path d="M-38 12 C-24 -2 -8 18 10 6 C22 -2 32 10 40 6" fill="none" stroke="#efe3c4" stroke-width="4.5" stroke-linecap="round"/>' +
        '</g>';
    },

    /* 6. Sardinha: três peixes inteiros na brasa, sal grosso, limão e pão */
    sardinha: function (cx, cy, rot) {
      return '<g transform="translate(' + cx + ' ' + cy + ') rotate(' + rot + ')">' +
        sombra(3, 6, 56, 16, .28) +
        /* nadadeira caudal */
        '<path d="M44 0 L68 -16 L63 0 L68 16 Z" fill="url(#fm-peixe-escuro)"/>' +
        /* corpo */
        '<path d="M-52 0 C-34 -19 14 -21 48 0 C14 21 -34 19 -52 0 Z" fill="url(#fm-peixe)"/>' +
        '<path d="M-48 -2 C-26 -16 16 -16 46 0" fill="none" stroke="#465b68" stroke-width="5" opacity=".55"/>' +
        /* marcas da brasa */
        '<g stroke="#2d1d13" stroke-width="4" opacity=".72" stroke-linecap="round">' +
        '<path d="M-14 -14 L-10 13 M4 -15 L8 14 M22 -12 L25 11"/>' +
        '</g>' +
        '<path d="M-28 -8 C-8 -12 20 -11 36 -3" fill="none" stroke="#f4f8fb" stroke-width="2.2" opacity=".7"/>' +
        '<path d="M-36 2 Q-32 12 -26 12" fill="none" stroke="#5a6c78" stroke-width="1.8"/>' +
        '<circle cx="-41" cy="-3" r="4.2" fill="#1a2026"/><circle cx="-42.2" cy="-4.3" r="1.4" fill="#ffffff"/>' +
        pontos(Math.round(cx + cy), 9, 0, 0, 28, 1, 1.9, '#fffef8', .95) +
        '</g>';
    },

    /* 7. Cabotiá: fatia em cunha (ponta e casca verde curva), para alinhar no prato */
    cabotia: function (x, y, rot) {
      return '<g transform="translate(' + x + ' ' + y + ') rotate(' + rot + ')">' +
        sombra(2, 8, 34, 20, .26) +
        '<path d="M-34 22 L-14 -22 A42 42 0 0 1 40 -10 Z" fill="url(#fm-abobora)"/>' +
        '<path d="M-14 -22 A42 42 0 0 1 40 -10" fill="none" stroke="#2d4a23" stroke-width="9" stroke-linecap="round"/>' +
        '<path d="M-15 -25 A45 45 0 0 1 43 -11" fill="none" stroke="#5c8347" stroke-width="2" opacity=".8" stroke-linecap="round"/>' +
        /* gomos internos da polpa */
        '<path d="M-34 22 L4 -26 M-34 22 L20 -20" fill="none" stroke="#c86b15" stroke-width="2" opacity=".45"/>' +
        '<path d="M-26 12 L-8 -12 M6 -4 L24 -10" fill="none" stroke="#7a380b" stroke-width="3" stroke-linecap="round" opacity=".6"/>' +
        '<path d="M-30 18 L-14 -16" fill="none" stroke="#ffd07a" stroke-width="2.4" opacity=".45" stroke-linecap="round"/>' +
        '</g>';
    },

    /* 8. Polenta com ragu: quadrado dourado gratinado coberto de ragu brilhante */
    polenta: function () {
      let fiapos = '';
      const rnd = seminare(808);
      for (let i = 0; i < 26; i++) {
        const a = rnd() * Math.PI * 2, d = Math.sqrt(rnd()) * 34;
        const x = 101 + Math.cos(a) * d, y = 102 + Math.sin(a) * d;
        const rot = Math.round(rnd() * 180);
        fiapos += '<rect x="' + f1(x - 7) + '" y="' + f1(y - 2.6) + '" width="14" height="5.2" rx="2.6" fill="' + (i % 3 ? '#7b3519' : '#a8542d') + '" transform="rotate(' + rot + ' ' + f1(x) + ' ' + f1(y) + ')"/>';
      }
      return '<g>' +
        '<g transform="rotate(-9 100 100)">' +
        sombra(102, 112, 60, 54, .32) +
        '<rect x="46" y="46" width="108" height="108" rx="16" fill="url(#fm-polenta-casca)"/>' +
        '<rect x="53" y="53" width="94" height="94" rx="11" fill="url(#fm-polenta)"/>' +
        /* queijo gratinado queimadinho nas bordas */
        '<g fill="#b56a18" opacity=".55"><circle cx="65" cy="64" r="6"/><circle cx="136" cy="68" r="5"/><circle cx="62" cy="134" r="7"/><circle cx="134" cy="134" r="6"/></g>' +
        '<rect x="53" y="53" width="94" height="94" rx="11" fill="none" stroke="#fff2ae" stroke-width="2" opacity=".5"/>' +
        '</g>' +
        /* ragu por cima */
        '<ellipse cx="101" cy="102" rx="47" ry="42" fill="url(#fm-ragu)"/>' +
        '<ellipse cx="101" cy="102" rx="47" ry="42" fill="none" stroke="#4a1c0b" stroke-width="3" opacity=".6"/>' +
        fiapos +
        '<path d="M72 82 Q96 66 124 78" fill="none" stroke="#e88b58" stroke-width="3.5" opacity=".55" stroke-linecap="round"/>' +
        brilho(84, 86, 12, 4, -22, .5) +
        /* lascas de canastra */
        '<g fill="#fff2c9" stroke="#d9b46b" stroke-width=".8">' +
        '<path d="M84 92 q12 -8 22 -2 q-10 6 -22 2z"/><path d="M104 116 q14 -6 20 4 q-12 4 -20 -4z"/><path d="M78 118 q10 -8 18 -2 q-8 8 -18 2z"/>' +
        '</g>' + raminho(116, 92, 40, .6) + pontos(41, 14, 100, 100, 38, 1, 2, '#4c6b39', .85) +
        '</g>';
    },

    /* 9. Frango na panela de ferro: panela escura, caldo dourado, pedaços dourados e alho */
    frango: function (cx, cy, rot, rx, ry) {
      return '<g transform="translate(' + cx + ' ' + cy + ') rotate(' + rot + ')">' +
        sombra(3, 7, rx, ry, .3) +
        '<path d="M' + (-rx) + ' 0 C' + (-rx) + ' ' + (-ry * 1.1) + ' ' + (rx * .5) + ' ' + (-ry * 1.1) + ' ' + rx + ' ' + (-ry * .3) +
        ' C' + (rx * 1.1) + ' ' + (ry * .6) + ' ' + (-rx * .3) + ' ' + (ry * 1.15) + ' ' + (-rx) + ' 0 Z" fill="url(#fm-frango)"/>' +
        /* pele crocante tostada */
        '<path d="M' + (-rx * .7) + ' ' + (-ry * .4) + ' Q0 ' + (-ry * .95) + ' ' + (rx * .7) + ' ' + (-ry * .25) + '" fill="none" stroke="#9c4e16" stroke-width="4" opacity=".6" stroke-linecap="round"/>' +
        brilho(-rx * .25, -ry * .42, rx * .42, ry * .2, -10, .5) +
        pontos(Math.round(cx * 3), 10, 0, 0, Math.min(rx, ry) * .7, 1, 2.2, '#8a3f10', .55) +
        '</g>';
    },

    /* 10. Costelinha: costelas laqueadas na panela de ferro com rodelas de laranja */
    costelinha: function (x, y, rot) {
      return '<g transform="translate(' + x + ' ' + y + ') rotate(' + rot + ')">' +
        sombra(2, 5, 34, 14, .32) +
        '<rect x="-30" y="-12" width="56" height="24" rx="10" fill="url(#fm-ragu-brilho)"/>' +
        '<rect x="-28" y="-10" width="50" height="20" rx="9" fill="none" stroke="#3a1206" stroke-width="2" opacity=".5"/>' +
        '<ellipse cx="27" cy="0" rx="6" ry="7.5" fill="#efe3c8"/>' +
        '<ellipse cx="27" cy="-1" rx="3" ry="4" fill="#cbb48a"/>' +
        brilho(-10, -5, 14, 2.8, 0, .72) +
        '<path d="M-22 3 H14" stroke="#2c0d04" stroke-width="2.5" opacity=".5" stroke-linecap="round"/>' +
        '</g>';
    },

    /* 11. Torta: borda sablée canelada, cebola dourada e tomates confit partidos */
    torta: function () {
      let borda = '';
      for (let i = 0; i < 28; i++) {
        const a = (i / 28) * Math.PI * 2;
        const x = 100 + Math.cos(a) * 70, y = 100 + Math.sin(a) * 70;
        borda += '<ellipse cx="' + f1(x) + '" cy="' + f1(y) + '" rx="10.5" ry="8.5" transform="rotate(' + f1(i / 28 * 360) + ' ' + f1(x) + ' ' + f1(y) + ')"/>';
      }
      const toms = [[80, 70, -22], [124, 76, 26], [132, 118, -14], [98, 132, 8], [66, 110, 30], [98, 98, -40]];
      let tom = '';
      toms.forEach(([x, y, r]) => {
        tom += '<g transform="translate(' + x + ' ' + y + ') rotate(' + r + ')">' +
          '<ellipse cx="1.5" cy="2.5" rx="19" ry="14" fill="#5e160d" opacity=".35"/>' +
          '<ellipse rx="19" ry="14" fill="url(#fm-tomate)"/>' +
          '<ellipse rx="14" ry="9.5" fill="#b82e1b"/>' +
          '<ellipse rx="11" ry="7" fill="#d95335"/>' +
          '<g fill="#f6c78d"><ellipse cx="-5" cy="-2" rx="2.4" ry="1.2"/><ellipse cx="5" cy="2" rx="2.4" ry="1.2"/><ellipse cx="4" cy="-3" rx="2" ry="1.1"/><ellipse cx="-4" cy="3" rx="2" ry="1.1"/></g>' +
          brilho(-6, -5, 6, 2.2, -20, .75) + '</g>';
      });
      return '<g>' +
        '<circle cx="100" cy="100" r="78" fill="url(#fm-casca)"/>' +
        '<g fill="url(#fm-dourado)" stroke="#b06c22" stroke-width="1.2">' + borda + '</g>' +
        '<circle cx="100" cy="100" r="60" fill="url(#fm-cebola-base)"/>' +
        '<g fill="none" stroke="#9c5b1e" stroke-width="4.5" opacity=".65" stroke-linecap="round">' +
        '<path d="M52 88 A48 48 0 0 1 122 56"/><path d="M138 80 A46 46 0 0 1 128 138"/><path d="M90 144 A44 44 0 0 1 58 118"/>' +
        '</g>' +
        tom +
        folha(112, 64, 30, .65) + folha(74, 92, 160, .6) + folha(114, 112, -50, .55) +
        pontos(66, 20, 100, 100, 50, .8, 1.6, '#fffef6', .85) +
        '</g>';
    },

    /* 12. Queijo na telha: telha escura rústica e roda de canastra borbulhando com melado */
    queijo: function () {
      return '<g>' +
        '<g transform="rotate(-8 100 100)">' +
        sombra(104, 114, 62, 54, .34) +
        '<rect x="38" y="46" width="124" height="108" rx="8" fill="#4a3730"/>' +
        '<rect x="40" y="46" width="120" height="104" rx="7" fill="#674d42"/>' +
        '<rect x="40" y="46" width="120" height="104" rx="7" fill="url(#fm-telha-luz)"/>' +
        '<path d="M44 50 H156" stroke="#a88470" stroke-width="2.5" opacity=".55"/>' +
        pontos(19, 45, 100, 98, 56, .7, 1.6, '#3b2a23', .45) +
        '</g>' +
        /* queijo derretido escorrendo pela telha */
        '<path d="M62 118 C56 134 72 146 88 138 C100 150 122 146 126 134 C144 132 146 116 134 108 Z" fill="url(#fm-queijo)"/>' +
        '<circle cx="100" cy="96" r="46" fill="url(#fm-queijo-casca)"/>' +
        '<circle cx="100" cy="94" r="38" fill="url(#fm-queijo)"/>' +
        /* bolhas de derretimento */
        '<g fill="#dca348" opacity=".65"><circle cx="88" cy="84" r="6"/><circle cx="114" cy="98" r="7"/><circle cx="96" cy="110" r="5"/><circle cx="118" cy="80" r="4"/></g>' +
        brilho(86, 78, 15, 5, -25, .65) +
        /* fio de melado brilhante */
        '<path d="M68 104 C82 88 98 118 114 96 C124 84 132 96 134 104" fill="none" stroke="#6b340b" stroke-width="8" opacity=".3" stroke-linecap="round"/>' +
        '<path d="M68 102 C82 86 98 116 114 94 C124 82 132 94 134 102" fill="none" stroke="url(#fm-melado)" stroke-width="6" stroke-linecap="round"/>' +
        '<path d="M70 100 C82 88 98 112 112 94" fill="none" stroke="#f9c568" stroke-width="1.8" opacity=".8" stroke-linecap="round"/>' +
        '</g>';
    },

    /* 13. Romeu e Julieta: queijo gratinado, goiabada escorrendo e sorvete de creme */
    romeu: function (cx, cy, rot) {
      return '<g transform="translate(' + cx + ' ' + cy + ') rotate(' + rot + ')">' +
        sombra(3, 8, 46, 36, .3) +
        '<rect x="-42" y="-32" width="84" height="66" rx="13" fill="url(#fm-casca)"/>' +
        '<rect x="-37" y="-28" width="74" height="58" rx="10" fill="url(#fm-queijo-queimado)"/>' +
        /* goiabada derretendo */
        '<path d="M-22 -26 C-2 -30 26 -28 34 -16 C40 -4 32 8 34 20 C26 26 16 22 8 26 C-6 28 -26 24 -28 12 C-32 0 -28 -18 -22 -26 Z" fill="url(#fm-goiabada)"/>' +
        '<path d="M-18 -20 C-4 -24 14 -22 24 -16" fill="none" stroke="#f48285" stroke-width="3" opacity=".65" stroke-linecap="round"/>' +
        brilho(-12, -12, 7, 3, -30, .55) +
        '</g>';
    },

    /* 14. Banana na brasa: banana aberta na casca queimada, rapadura ralada e canela */
    banana: function (cx, cy, rot) {
      return '<g transform="translate(' + cx + ' ' + cy + ') rotate(' + rot + ')">' +
        sombra(2, 6, 56, 18, .3) +
        /* casca escura assada */
        '<path d="M-58 0 C-42 -22 34 -24 60 -4 C44 18 -36 22 -58 0 Z" fill="#2e2016"/>' +
        '<path d="M-56 -2 C-40 -20 34 -21 58 -4" fill="none" stroke="#63401e" stroke-width="3" opacity=".7"/>' +
        /* polpa caramelizada */
        '<path d="M-50 0 C-34 -15 30 -17 52 -3 C38 13 -30 15 -50 0 Z" fill="url(#fm-banana)"/>' +
        '<path d="M-36 -4 Q0 -11 36 -3 M-30 4 Q2 -2 30 4" fill="none" stroke="#c98d32" stroke-width="2.6" opacity=".6" stroke-linecap="round"/>' +
        brilho(-14, -6, 18, 3, -4, .45) +
        '</g>';
    }
  };

  /* montagem de cada prato: compõe as peças e temperos finais */

  function beringelaComp() {
    return DESENHOS.beringela(98, 66, -10) + DESENHOS.beringela(100, 118, 12) +
      folha(68, 92, 20, .7) + folha(128, 94, -40, .65) + folha(90, 128, 60, .6) +
      limao(148, 138, 16) +
      pontos(55, 18, 100, 96, 44, .9, 2, '#b83224', .85) +
      pontos(56, 18, 100, 96, 48, .8, 1.8, '#4f7536', .9);
  }

  function sardinhaComp() {
    return '<g>' +
      '<g transform="translate(114 56) scale(.8)">' + DESENHOS.sardinha(0, 0, -10) + '</g>' +
      '<g transform="translate(112 96) scale(.8)">' + DESENHOS.sardinha(0, 0, -2) + '</g>' +
      '<g transform="translate(114 134) scale(.8)">' + DESENHOS.sardinha(0, 0, 6) + '</g>' +
      limao(128, 46, 13) + limao(132, 132, 13) +
      /* pão tostado na lateral esquerda, para passar no azeite */
      '<g transform="translate(48 100) rotate(-12)">' + sombra(2, 4, 20, 13, .25) +
      '<rect x="-20" y="-13" width="40" height="26" rx="8" fill="url(#fm-casca)"/>' +
      '<rect x="-15" y="-9" width="30" height="18" rx="5" fill="url(#fm-migalha)"/>' +
      pontos(12, 10, 0, 0, 12, .7, 1.3, '#b98945', .8) + '</g>' +
      raminho(66, 36, -20, .55) +
      '</g>';
    }

  function frangoComp() {
    let alhos = '';
    [[62, 66], [138, 70], [66, 134], [126, 134]].forEach(([x, y]) => {
      alhos += '<ellipse cx="' + (x + 1) + '" cy="' + (y + 2) + '" rx="8" ry="6" fill="#5b3410" opacity=".4"/>' +
        '<ellipse cx="' + x + '" cy="' + y + '" rx="7.5" ry="5.5" fill="url(#fm-manteiga)"/>' + brilho(x - 2, y - 2, 3, 1.4, -20, .8);
    });
    return '<g>' +
      /* panela de ferro com duas alças que saem para o esmalte branco */
      '<rect x="24" y="90" width="18" height="20" rx="6" fill="#202329" stroke="#434954" stroke-width="1.5"/>' +
      '<rect x="158" y="90" width="18" height="20" rx="6" fill="#202329" stroke="#434954" stroke-width="1.5"/>' +
      '<circle cx="100" cy="100" r="71" fill="url(#fm-ferro)"/>' +
      '<circle cx="100" cy="100" r="71" fill="none" stroke="#0e0f13" stroke-width="3"/>' +
      '<circle cx="100" cy="100" r="59" fill="url(#fm-caldo)"/>' +
      '<path d="M44 68 A60 60 0 0 1 86 41" fill="none" stroke="#9aa1ad" stroke-width="2.6" opacity=".55" stroke-linecap="round"/>' +
      /* gotas de gordura dourada no caldo */
      '<g fill="#f3be4a" opacity=".65"><circle cx="76" cy="100" r="5"/><circle cx="120" cy="96" r="4.5"/><circle cx="104" cy="130" r="4.5"/><circle cx="96" cy="62" r="4"/></g>' +
      frangoPeca(78, 78, -18, 25, 17) + frangoPeca(122, 80, 32, 24, 16) +
      frangoPeca(78, 120, 14, 24, 16) + frangoPeca(122, 122, -26, 22, 15) +
      alhos +
      /* farofa de pão */
      pontos(93, 50, 100, 100, 50, 1, 2.2, '#e7bf6c', .9) +
      pontos(94, 25, 100, 100, 54, .8, 1.6, '#4f7536', .95) +
      raminho(104, 100, -22, .85) +
      '</g>';
  }

  function frangoPeca(cx, cy, rot, rx, ry) {
    return '<g transform="translate(' + cx + ' ' + cy + ') rotate(' + rot + ')">' +
      sombra(2, 5, rx, ry, .35) +
      '<path d="M' + (-rx) + ' 0 C' + (-rx) + ' ' + (-ry * 1.2) + ' ' + (rx * .6) + ' ' + (-ry * 1.1) + ' ' + rx + ' ' + (-ry * .2) +
      ' C' + (rx * 1.15) + ' ' + (ry * .8) + ' ' + (-rx * .4) + ' ' + (ry * 1.2) + ' ' + (-rx) + ' 0 Z" fill="url(#fm-frango)"/>' +
      '<path d="M' + (-rx * .6) + ' ' + (-ry * .35) + ' Q0 ' + (-ry * .85) + ' ' + (rx * .6) + ' ' + (-ry * .2) + '" fill="none" stroke="#9b4710" stroke-width="3.5" opacity=".65" stroke-linecap="round"/>' +
      brilho(-rx * .25, -ry * .4, rx * .4, ry * .18, -12, .5) +
      pontos(Math.round(cx), 12, 0, 0, rx * .7, .9, 2, '#7e370c', .6) +
      '</g>';
  }

  function costelinhaComp() {
    return '<g>' +
      '<rect x="24" y="90" width="18" height="20" rx="6" fill="#202329" stroke="#434954" stroke-width="1.5"/>' +
      '<rect x="158" y="90" width="18" height="20" rx="6" fill="#202329" stroke="#434954" stroke-width="1.5"/>' +
      '<circle cx="100" cy="100" r="71" fill="url(#fm-ferro)"/>' +
      '<circle cx="100" cy="100" r="59" fill="url(#fm-ragu)"/>' +
      '<circle cx="100" cy="100" r="59" fill="none" stroke="#3b1407" stroke-width="3"/>' +
      DESENHOS.costelinha(98, 70, -6) +
      DESENHOS.costelinha(100, 100, -2) +
      DESENHOS.costelinha(98, 128, 6) +
      /* rodelas de laranja */
      '<g transform="translate(130 128)">' +
      '<circle r="18" fill="#c96612"/><circle r="15.5" fill="#fff0cf"/><circle r="13" fill="#f39c2b"/>' +
      '<g stroke="#ffe8b8" stroke-width="2"><path d="M0 -13 V13 M-13 0 H13 M-9 -9 L9 9 M-9 9 L9 -9"/></g>' +
      brilho(-5, -6, 4.5, 2, -30, .65) + '</g>' +
      '<g transform="translate(64 122)">' +
      '<circle r="14" fill="#c96612"/><circle r="12" fill="#fff0cf"/><circle r="10" fill="#f39c2b"/>' +
      '<g stroke="#ffe8b8" stroke-width="1.8"><path d="M0 -12 V12 M-12 0 H12 M-8 -8 L8 8"/></g>' +
      '</g>' +
      pontos(17, 20, 100, 100, 62, .9, 1.8, '#6e9b47', .9) +
      '</g>';
  }

  function romeuComp() {
    return '<g>' +
      DESENHOS.romeu(82, 112, -12) +
      DESENHOS.romeu(114, 92, 14) +
      /* bola de sorvete de creme ao lado */
      sombra(144, 68, 22, 20, .3) +
      '<ellipse cx="144" cy="66" rx="23" ry="21" fill="url(#fm-sorvete)"/>' +
      '<path d="M132 58 C138 46 158 46 164 58 M130 68 C140 60 156 62 166 68" fill="none" stroke="#e6d3a8" stroke-width="2.5" opacity=".7" stroke-linecap="round"/>' +
      brilho(139, 54, 8, 4, -30, .8) +
      /* goiabada extra derretida */
      '<path d="M58 150 C74 140 96 150 110 142" fill="none" stroke="#b32935" stroke-width="5" opacity=".85" stroke-linecap="round"/>' +
      '</g>';
  }

  function bananaComp() {
    return '<g>' +
      DESENHOS.banana(100, 68, -10) +
      DESENHOS.banana(100, 108, -4) +
      DESENHOS.banana(100, 146, 6) +
      /* fio de calda de rapadura e rapadura ralada */
      '<path d="M48 74 C78 58 112 86 150 68 M46 116 C84 102 114 128 152 110" fill="none" stroke="url(#fm-melado)" stroke-width="5" stroke-linecap="round"/>' +
      rapaduraRalada() +
      pontos(71, 50, 100, 106, 56, .6, 1.3, '#8c3f16', .65) +
      '</g>';
  }

  function rapaduraRalada() {
    const rnd = seminare(1414);
    let s = '';
    for (let i = 0; i < 68; i++) {
      const x = 52 + rnd() * 96;
      const y = 46 + rnd() * 118;
      if (Math.hypot(x - 100, (y - 106) * 1.4) > 54) continue;
      const w = 5 + rnd() * 5, r = Math.round(rnd() * 180);
      s += '<rect x="' + f1(x - w / 2) + '" y="' + f1(y - 1.6) + '" width="' + f1(w) + '" height="3.2" rx="1.6" fill="' + (i % 3 ? '#8a4c1e' : '#c07b37') + '" stroke="#5c2f0e" stroke-width=".4" transform="rotate(' + r + ' ' + f1(x) + ' ' + f1(y) + ')"/>';
    }
    return s;
  }

  const COMPOSICAO = {
    pao: () => DESENHOS.pao(),
    focaccia: () => DESENHOS.focaccia(),
    pastel: () => '<g>' + DESENHOS.pastel(88, 76, -10, true) + DESENHOS.pastel(108, 132, 12, false) + '</g>',
    margherita: () => DESENHOS.margherita(),
    beringela: beringelaComp,
    sardinha: sardinhaComp,
    cabotia: () => '<g transform="translate(100 100) scale(1.2) translate(-100 -100)">' +
      /* três fatias alinhadas e levemente sobrepostas, todas com a casca para cima */
      DESENHOS.cabotia(82, 74, -10) +
      DESENHOS.cabotia(108, 100, -4) +
      DESENHOS.cabotia(86, 128, 4) +
      /* canastra derretido por cima das fatias */
      '<path d="M66 82 C74 66 104 68 114 80 C126 84 128 100 116 104 C108 114 90 110 86 102 C72 104 60 94 66 82 Z" fill="url(#fm-queijo)"/>' +
      '<path d="M74 124 C86 114 106 118 110 130 C104 138 84 138 74 124 Z" fill="url(#fm-queijo)"/>' +
      brilho(82, 80, 11, 3.5, -12, .7) + brilho(86, 125, 7, 2.5, -10, .6) +
      '<circle cx="104" cy="94" r="3.2" fill="#c77c22" opacity=".55"/>' +
      '<path d="M62 96 Q96 112 134 88 M72 132 Q100 142 124 126" fill="none" stroke="url(#fm-melado)" stroke-width="4.5" stroke-linecap="round"/>' +
      /* sementes de abóbora tostadas */
      '<g fill="#6b7f3e" stroke="#e8dca8" stroke-width=".7">' +
      '<ellipse cx="68" cy="112" rx="4" ry="2.2" transform="rotate(-25 68 112)"/><ellipse cx="128" cy="108" rx="4" ry="2.2" transform="rotate(30 128 108)"/>' +
      '<ellipse cx="114" cy="60" rx="3.8" ry="2.1" transform="rotate(15 114 60)"/><ellipse cx="76" cy="144" rx="3.8" ry="2.1" transform="rotate(-15 76 144)"/>' +
      '</g></g>',
    polenta: () => DESENHOS.polenta(),
    frango: frangoComp,
    costelinha: costelinhaComp,
    torta: () => DESENHOS.torta(),
    queijo: () => DESENHOS.queijo(),
    romeu: romeuComp,
    banana: bananaComp
  };

  /* --------- a louça esmaltada --------- */

  /* borda azul pintada à mão: raio oscila levemente ao redor de 88,5 */
  function anelCobalto(seed) {
    const rnd = seminare(seed);
    const n = 40;
    const pts = [];
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2;
      const r = 88.4 + (rnd() - .5) * 2.4 + Math.sin(a * 3 + seed) * .45;
      pts.push([100 + Math.cos(a) * r, 100 + Math.sin(a) * r]);
    }
    let d = 'M' + f1((pts[n - 1][0] + pts[0][0]) / 2) + ' ' + f1((pts[n - 1][1] + pts[0][1]) / 2);
    for (let i = 0; i < n; i++) {
      const p = pts[i], q = pts[(i + 1) % n];
      d += ' Q' + f1(p[0]) + ' ' + f1(p[1]) + ' ' + f1((p[0] + q[0]) / 2) + ' ' + f1((p[1] + q[1]) / 2);
    }
    return d + ' Z';
  }

  function cascaEsmalte(seed) {
    return '<circle cx="100" cy="100" r="97" fill="#c8d1df"/>' +
      '<circle cx="100" cy="100" r="96" fill="url(#fm-esmalte)"/>' +
      '<circle cx="100" cy="100" r="96" fill="url(#pintas)" transform="rotate(' + (seed % 360) + ' 100 100)" opacity=".85"/>';
  }

  function brilhoEsmalte() {
    return '<ellipse cx="74" cy="52" rx="54" ry="22" transform="rotate(-32 74 52)" fill="#ffffff" opacity=".30" filter="url(#fm-b4)"/>' +
      '<path d="M28 78 A75 75 0 0 1 88 24" fill="none" stroke="#ffffff" stroke-width="3" opacity=".8" stroke-linecap="round"/>' +
      '<path d="M164 138 A78 78 0 0 1 116 172" fill="none" stroke="#ffffff" stroke-width="2.4" opacity=".55" stroke-linecap="round"/>';
  }

  function pratoSVG(prato, opcoes) {
    opcoes = opcoes || {};
    const seed = hash(prato.id);
    const desenho = (COMPOSICAO[prato.desenho] || function () { return ''; })();
    const alt = opcoes.alt;
    const a11y = alt
      ? 'role="img" aria-label="' + String(alt).replace(/"/g, '&quot;') + '"'
      : 'aria-hidden="true"';
    return '<svg class="prato' + (opcoes.classe ? ' ' + opcoes.classe : '') + '" viewBox="0 0 200 200" ' + a11y + ' focusable="false">' +
      cascaEsmalte(seed) +
      /* a borda azul vai ANTES da comida: nunca passa por cima do pão nem do limão */
      '<path d="' + anelCobalto(seed) + '" fill="none" stroke="#1c3f94" stroke-width="6.2" stroke-linejoin="round"/>' +
      '<path d="' + anelCobalto(seed + 7) + '" fill="none" stroke="#4d71bf" stroke-width="1.2" opacity=".34"/>' +
      '<circle cx="100" cy="100" r="82" fill="none" stroke="#1c3f94" stroke-width="1.1" opacity=".09"/>' +
      (desenho ? '<g class="pl-comida">' + desenho + '</g>' : '<circle cx="100" cy="100" r="62" fill="none" stroke="#1c3f94" stroke-width="1.4" stroke-dasharray="3 6" opacity=".22"/>') +
      brilhoEsmalte() +
      '</svg>';
  }

  function pratoVazioSVG(classe) {
    return pratoSVG({ id: 'prato-livre-esmalte', desenho: 'vazio' }, { classe: classe || '' });
  }

  function instalarDefs() {
    if (document.getElementById('fm-defs')) return;
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('id', 'fm-defs');
    svg.setAttribute('class', 'defs-svg');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('focusable', 'false');
    svg.innerHTML = '<defs>' +
      '<pattern id="pintas" width="38" height="38" patternUnits="userSpaceOnUse">' +
      '<g fill="#1c3f94">' +
      '<circle cx="5" cy="7" r="1.1" opacity=".20"/><circle cx="19" cy="4" r=".8" opacity=".24"/><circle cx="31" cy="12" r="1.2" opacity=".17"/>' +
      '<circle cx="11" cy="24" r=".9" opacity=".22"/><circle cx="26" cy="22" r="1" opacity=".15"/><circle cx="35" cy="30" r=".8" opacity=".2"/>' +
      '<circle cx="18" cy="34" r="1.1" opacity=".18"/><circle cx="3" cy="33" r=".7" opacity=".2"/>' +
      '</g></pattern>' +

      '<radialGradient id="fm-esmalte" cx="42%" cy="36%" r="68%">' +
      '<stop offset="0" stop-color="#ffffff"/><stop offset=".62" stop-color="#fbfcfe"/><stop offset=".88" stop-color="#eef2f8"/><stop offset="1" stop-color="#d8e0ee"/>' +
      '</radialGradient>' +

      '<filter id="fm-b4" x="-25%" y="-25%" width="150%" height="150%"><feGaussianBlur stdDeviation="3.4"/></filter>' +
      '<filter id="fm-b15" x="-25%" y="-25%" width="150%" height="150%"><feGaussianBlur stdDeviation="1.4"/></filter>' +

      /* pães e massas */
      '<radialGradient id="fm-casca" cx="35%" cy="28%" r="75%"><stop offset="0" stop-color="#e7ad57"/><stop offset=".55" stop-color="#c47b29"/><stop offset=".85" stop-color="#9a5419"/><stop offset="1" stop-color="#773c0f"/></radialGradient>' +
      '<radialGradient id="fm-dourado" cx="34%" cy="26%" r="76%"><stop offset="0" stop-color="#f8d98c"/><stop offset=".5" stop-color="#e5ad4c"/><stop offset=".86" stop-color="#c5802a"/><stop offset="1" stop-color="#a4621d"/></radialGradient>' +
      '<radialGradient id="fm-migalha" cx="38%" cy="32%" r="72%"><stop offset="0" stop-color="#fff1d2"/><stop offset=".65" stop-color="#f1d59c"/><stop offset="1" stop-color="#d6ae66"/></radialGradient>' +
      '<radialGradient id="fm-manteiga" cx="35%" cy="30%" r="70%"><stop offset="0" stop-color="#fffbe2"/><stop offset=".6" stop-color="#f7df88"/><stop offset="1" stop-color="#e4b94c"/></radialGradient>' +
      '<radialGradient id="fm-pizza-crust" cx="38%" cy="32%" r="70%"><stop offset="0" stop-color="#f8d998"/><stop offset=".72" stop-color="#e5ad50"/><stop offset=".9" stop-color="#c67c27"/><stop offset="1" stop-color="#9d5417"/></radialGradient>' +

      /* molhos, queijos, carnes */
      '<radialGradient id="fm-queijo" cx="35%" cy="30%" r="72%"><stop offset="0" stop-color="#fffbe6"/><stop offset=".55" stop-color="#fae79e"/><stop offset="1" stop-color="#e6be59"/></radialGradient>' +
      '<radialGradient id="fm-queijo-queimado" cx="35%" cy="28%" r="74%"><stop offset="0" stop-color="#fff1bd"/><stop offset=".55" stop-color="#ecc36a"/><stop offset=".88" stop-color="#c88a2d"/><stop offset="1" stop-color="#a86b1d"/></radialGradient>' +
      '<radialGradient id="fm-queijo-casca" cx="35%" cy="30%" r="72%"><stop offset="0" stop-color="#f9df8e"/><stop offset=".75" stop-color="#e3b049"/><stop offset="1" stop-color="#b57c22"/></radialGradient>' +
      '<radialGradient id="fm-tomate" cx="36%" cy="30%" r="72%"><stop offset="0" stop-color="#ee5c3c"/><stop offset=".55" stop-color="#c9321b"/><stop offset="1" stop-color="#8e1d0d"/></radialGradient>' +
      '<radialGradient id="fm-cebola-base" cx="38%" cy="30%" r="74%"><stop offset="0" stop-color="#f3c46e"/><stop offset=".6" stop-color="#d4913b"/><stop offset="1" stop-color="#9e5b1c"/></radialGradient>' +
      '<radialGradient id="fm-polenta" cx="36%" cy="30%" r="74%"><stop offset="0" stop-color="#ffe478"/><stop offset=".65" stop-color="#efc33f"/><stop offset="1" stop-color="#cc9820"/></radialGradient>' +
      '<radialGradient id="fm-polenta-casca" cx="34%" cy="28%" r="76%"><stop offset="0" stop-color="#e8bd4f"/><stop offset=".7" stop-color="#c98f26"/><stop offset="1" stop-color="#9c6415"/></radialGradient>' +
      '<radialGradient id="fm-ragu" cx="36%" cy="30%" r="74%"><stop offset="0" stop-color="#a8542b"/><stop offset=".55" stop-color="#782e14"/><stop offset="1" stop-color="#4c1a08"/></radialGradient>' +
      '<radialGradient id="fm-ragu-brilho" cx="32%" cy="28%" r="75%"><stop offset="0" stop-color="#b85a2c"/><stop offset=".45" stop-color="#8a3516"/><stop offset=".85" stop-color="#561c08"/><stop offset="1" stop-color="#3c1104"/></radialGradient>' +
      '<radialGradient id="fm-frango" cx="35%" cy="28%" r="76%"><stop offset="0" stop-color="#f5c46d"/><stop offset=".5" stop-color="#d98d33"/><stop offset=".85" stop-color="#a85516"/><stop offset="1" stop-color="#7e380d"/></radialGradient>' +
      '<radialGradient id="fm-caldo" cx="38%" cy="32%" r="72%"><stop offset="0" stop-color="#d18d38"/><stop offset=".6" stop-color="#a85c1f"/><stop offset="1" stop-color="#6e3710"/></radialGradient>' +
      '<radialGradient id="fm-ferro" cx="38%" cy="30%" r="75%"><stop offset="0" stop-color="#565b64"/><stop offset=".65" stop-color="#2f333a"/><stop offset="1" stop-color="#17191e"/></radialGradient>' +
      '<linearGradient id="fm-telha-luz" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".22"/><stop offset=".4" stop-color="#ffffff" stop-opacity="0"/><stop offset="1" stop-color="#000000" stop-opacity=".28"/></linearGradient>' +

      /* vegetais e peixe */
      '<linearGradient id="fm-folha" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7fa34c"/><stop offset=".55" stop-color="#4d7a2d"/><stop offset="1" stop-color="#2e5220"/></linearGradient>' +
      '<radialGradient id="fm-berinjela" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#7d5487"/><stop offset=".6" stop-color="#4a2855"/><stop offset="1" stop-color="#27112e"/></radialGradient>' +
      '<radialGradient id="fm-berinjela-polpa" cx="38%" cy="32%" r="72%"><stop offset="0" stop-color="#ead09b"/><stop offset=".6" stop-color="#c49a58"/><stop offset="1" stop-color="#8d622e"/></radialGradient>' +
      '<linearGradient id="fm-tahine" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbf3dc"/><stop offset="1" stop-color="#d8c398"/></linearGradient>' +
      '<linearGradient id="fm-peixe" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fa3b0"/><stop offset=".35" stop-color="#d7e2e8"/><stop offset=".6" stop-color="#f4f8fa"/><stop offset="1" stop-color="#9fb1bc"/></linearGradient>' +
      '<linearGradient id="fm-peixe-escuro" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#9fb2bd"/><stop offset="1" stop-color="#596b77"/></linearGradient>' +
      '<radialGradient id="fm-abobora" cx="36%" cy="30%" r="74%"><stop offset="0" stop-color="#ffc163"/><stop offset=".6" stop-color="#ec8c28"/><stop offset="1" stop-color="#c25f12"/></radialGradient>' +

      /* doces */
      '<radialGradient id="fm-goiabada" cx="34%" cy="26%" r="76%"><stop offset="0" stop-color="#e0525b"/><stop offset=".55" stop-color="#b32734"/><stop offset="1" stop-color="#7d1420"/></radialGradient>' +
      '<linearGradient id="fm-melado" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#d98c24"/><stop offset=".5" stop-color="#b56714"/><stop offset="1" stop-color="#8a450a"/></linearGradient>' +
      '<radialGradient id="fm-banana" cx="38%" cy="30%" r="72%"><stop offset="0" stop-color="#fff4c6"/><stop offset=".6" stop-color="#f2d577"/><stop offset="1" stop-color="#c99e44"/></radialGradient>' +
      '<radialGradient id="fm-sorvete" cx="36%" cy="28%" r="72%"><stop offset="0" stop-color="#fffdf6"/><stop offset=".6" stop-color="#f7ebcb"/><stop offset="1" stop-color="#d9c18e"/></radialGradient>' +

      /* forno */
      '<radialGradient id="fm-forno-fundo" cx="50%" cy="78%" r="72%"><stop offset="0" stop-color="#6e2b0e"/><stop offset=".35" stop-color="#3c1d10"/><stop offset=".7" stop-color="#201614"/><stop offset="1" stop-color="#121013"/></radialGradient>' +
      '<radialGradient id="fm-forno-brilho" cx="50%" cy="82%" r="62%"><stop offset="0" stop-color="#ff8c24" stop-opacity=".75"/><stop offset=".45" stop-color="#e85d12" stop-opacity=".35"/><stop offset="1" stop-color="#e85d12" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="fm-brasa-nucleo" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#ffd27a"/><stop offset=".45" stop-color="#ff8a1e"/><stop offset="1" stop-color="#b8340b"/></radialGradient>' +
      '</defs>';

    document.body.insertBefore(svg, document.body.firstChild);
  }

  window.DESENHOS = DESENHOS;
  window.pratoSVG = pratoSVG;
  window.pratoVazioSVG = pratoVazioSVG;
  window.instalarDefs = instalarDefs;
})();
