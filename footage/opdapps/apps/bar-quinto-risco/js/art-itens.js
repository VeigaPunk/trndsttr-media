/* =========================================================
   Bar Quinto Risco — os 18 desenhos (200 × 200).
   Cada item tem silhueta, vasilhame, rótulo e iluminação próprios.
   Desenhado para fundo de papel pardo e lousa, sem foto e sem texto.
   ========================================================= */
(function (raiz) {
  'use strict';

  var B = raiz.QR_ART_BASE;
  var capinha = B.capinha;

  function wrap(inner, semHalo) {
    return function () {
      return B.desenhoSVG((semHalo ? '' : B.halo()) + inner);
    };
  }

  function sombraMesa(cx, cy, rx, ry) {
    return B.sombra(cx, cy, rx, ry);
  }

  /* Contorno de tinta estilo litografia antiga: fino, escuro, nunca pesado demais */
  var TINTA = 'stroke="#2a190d" stroke-opacity=".55" stroke-width="1.5" stroke-linejoin="round"';

  /* ---------------- CERVEJAS 600 ML ---------------- */

  /* Garrafa 600 ml tradicional: ombro longo, corpo largo e pesado, tampinha coroa. */
  function garrafa600(longNeckTipo, label, extra) {
    return '<g transform="' + (extra && extra.transform ? extra.transform : '') + '">' +
      sombraMesa(100, 180, 48, 9) +
      /* corpo principal */
      '<path d="M82 18 L118 18 L118 52 C118 66 146 70 146 96 L146 165 C146 175 138 181 128 181 L72 181 C62 181 54 175 54 165 L54 96 C54 70 82 66 82 52 Z" fill="url(#{{u}}am)" ' + TINTA + '/>' +
      /* halo interno da cerveja */
      '<path d="M60 98 C60 79 85 72 86 55 L114 55 C115 72 140 79 140 98 L140 162 C140 171 134 175 126 175 L74 175 C66 175 60 171 60 162 Z" fill="#f7b33d" opacity="' + (longNeckTipo === 'clara' ? '.42' : longNeckTipo === 'pilsen' ? '.5' : '.12') + '"/>' +
      /* faixa escura no lado direito (volume cilíndrico) */
      '<path d="M126 76 C136 80 143 86 143 98 L143 164 C143 173 136 178 126 178 L122 178 C129 174 131 169 131 160 L131 100 C131 88 129 82 126 76 Z" fill="#2e1204" opacity=".48"/>' +
      /* reflexo especular longo na curva do ombro e corpo */
      '<path d="M70 91 C71 78 88 71 89 54 L93 54 C93 73 76 81 75 95 L75 150 C75 154 72 156 70 154 Z" fill="#fff7e0" opacity=".72"/>' +
      '<path d="M81 84 C83 78 89 75 91 69" stroke="#fff7e0" stroke-width="3" stroke-linecap="round" opacity=".55" fill="none"/>' +
      /* brilho pontiagudo no gargalo */
      '<rect x="86" y="22" width="5" height="28" rx="2.5" fill="#fff7e0" opacity=".6"/>' +
      /* anel de gargalo */
      '<rect x="80" y="15" width="40" height="7" rx="2" fill="#7d3d10" ' + TINTA + '/>' +
      capinha(xCap(), yCap(), 44, longNeckTipo === 'malte' ? '#2b4b35' : '#edb62c') +
      label +
      (extra && extra.gotas ? B.gotas(extra.gotas) : '') +
      '</g>';
  }
  function xCap() { return 78; }
  function yCap() { return 7; }

  /* Copo americano listrado (tumbler clássico de boteco) */
  function copoAmericano(x, y, escala, liquidoUrl, nivelY, espumaH) {
    return '<g transform="translate(' + x + ' ' + y + ') scale(' + escala + ')">' +
      '<ellipse cx="40" cy="118" rx="34" ry="6" fill="#140b04" opacity=".25"/>' +
      '<path d="M10 12 L70 12 L63 112 Q62 116 56 116 L24 116 Q18 116 17 112 Z" fill="url(#{{u}}glass)" stroke="#233c30" stroke-opacity=".6" stroke-width="1.6"/>' +
      '<path d="M15 ' + (nivelY || 32) + ' L65 ' + (nivelY || 32) + ' L59.5 108 Q59 112 55 112 L25 112 Q21 112 20.5 108 Z" fill="' + (liquidoUrl || 'url(#{{u}}gold)') + '"/>' +
      /* listras verticais do copo americano */
      '<g stroke="#ffffff" stroke-opacity=".34" stroke-width="1.3">' +
      '<line x1="22" y1="' + ((nivelY || 32) + 6) + '" x2="26" y2="106"/>' +
      '<line x1="31" y1="' + ((nivelY || 32) + 6) + '" x2="34" y2="108"/>' +
      '<line x1="40" y1="' + ((nivelY || 32) + 6) + '" x2="40" y2="108"/>' +
      '<line x1="49" y1="' + ((nivelY || 32) + 6) + '" x2="46" y2="108"/>' +
      '<line x1="58" y1="' + ((nivelY || 32) + 6) + '" x2="54" y2="106"/>' +
      '</g>' +
      (espumaH
        ? '<path d="M12 ' + (nivelY || 32) + ' Q11 ' + ((nivelY || 32) - espumaH) + ' 22 ' + ((nivelY || 32) - espumaH + 1) +
          ' Q30 ' + ((nivelY || 32) - espumaH - 4) + ' 40 ' + ((nivelY || 32) - espumaH + 1) +
          ' Q52 ' + ((nivelY || 32) - espumaH - 3) + ' 61 ' + ((nivelY || 32) - espumaH + 2) +
          ' Q69 ' + ((nivelY || 32) - espumaH) + ' 68 ' + (nivelY || 32) + ' Q56 ' + ((nivelY || 32) + 5) + ' 40 ' + ((nivelY || 32) + 4) +
          ' Q24 ' + ((nivelY || 32) + 5) + ' 12 ' + (nivelY || 32) + ' Z" fill="url(#{{u}}foam)"/>'
        : '') +
      '<ellipse cx="40" cy="12" rx="30" ry="4.5" fill="none" stroke="#f6fff9" stroke-opacity=".85" stroke-width="2"/>' +
      '<path d="M14 20 L20 102" stroke="#ffffff" stroke-width="4" stroke-linecap="round" opacity=".62"/>' +
      '</g>';
  }

  var ITENS_ARTE = {};

  ITENS_ARTE['g600-clara'] = wrap(
    garrafa600('clara',
      /* rótulo clássico da casa: papel creme, faixa verde-lousa e cinco riscos */
      '<g transform="rotate(-2 100 126)">' +
        '<path d="M52 105 Q100 100 148 105 L148 148 Q100 153 52 148 Z" fill="#f3e4c4" ' + TINTA + '/>' +
        '<path d="M52 105 Q100 100 148 105 L148 114 Q100 109 52 114 Z" fill="#1b3b29"/>' +
        '<path d="M52 141 Q100 146 148 141 L148 148 Q100 153 52 148 Z" fill="#1b3b29"/>' +
        '<rect x="54" y="117" width="92" height="3" fill="#edb62c"/>' +
        B.marcaRotulo(87, 121, 1.0, '#2a231a') +
        '<path d="M66 136 h68" stroke="#8c6f44" stroke-width="1.6" stroke-linecap="round"/>' +
      '</g>',
      {
        gotas: [[63, 95, 2.6], [132, 96, 2.2], [68, 156, 2.4], [139, 156, 3], [72, 66, 2.1], [130, 69, 2], [64, 118, 1.8], [136, 122, 2.4]],
        transform: ''
      }
    ) +
    /* tampinha tirada, apoiada na mesa ao lado */
    '<g transform="translate(158 169) rotate(22)"><ellipse cx="0" cy="5" rx="11" ry="3.5" fill="#1b0e05" opacity=".3"/><path d="M-10 -2 L10 -2 L8 5 L-8 5 Z" fill="#edb62c" stroke="#5b350b" stroke-width="1.2"/><ellipse cx="0" cy="-2" rx="10" ry="3.2" fill="#c9961a"/></g>'
  );

  ITENS_ARTE['g600-malte'] = wrap(
    /* garrafa de malte: âmbar bem escuro, rótulo preto-verde com filete cobre */
    '<g>' +
    sombraMesa(100, 180, 50, 9) +
    '<path d="M78 22 L122 22 L122 54 C122 70 150 73 150 100 L150 165 C150 175 141 181 130 181 L70 181 C59 181 50 175 50 165 L50 100 C50 73 78 70 78 54 Z" fill="url(#{{u}}amd)" ' + TINTA + '/>' +
    '<path d="M62 98 C62 84 84 77 85 58" stroke="#d4833b" stroke-width="4" stroke-linecap="round" fill="none" opacity=".65"/>' +
    '<path d="M57 104 L58 158" stroke="#f6c78a" stroke-width="4" stroke-linecap="round" opacity=".5"/>' +
    '<rect x="84" y="27" width="4.5" height="24" rx="2" fill="#f6c78a" opacity=".42"/>' +
    '<rect x="76" y="19" width="48" height="7" rx="2" fill="#3b1d0c" ' + TINTA + '/>' +
    capinha(74, 10, 52, '#1e3d2b') +
    /* rótulo largo preto e verde com moldura dourada */
    '<g transform="rotate(1.5 100 128)">' +
      '<rect x="48" y="102" width="104" height="48" rx="4" fill="#152a1f" ' + TINTA + '/>' +
      '<rect x="53" y="107" width="94" height="38" rx="2" fill="none" stroke="#d8a24a" stroke-width="1.6"/>' +
      '<rect x="53" y="107" width="94" height="7" fill="#d8a24a"/>' +
      B.marcaRotulo(87, 118, 1.0, '#f1e3c5') +
      '<path d="M66 140 h68" stroke="#d8a24a" stroke-width="2" stroke-linecap="round"/>' +
    '</g>' +
    /* faixa de gargalo escura */
    '<rect x="79" y="32" width="42" height="11" rx="1.5" fill="#152a1f"/>' +
    B.gotas([[60, 92, 2.2], [141, 96, 2.4], [62, 156, 2], [138, 159, 2.6], [70, 70, 1.8]]) +
    '</g>' +
    /* grãos de malte torrados na base */
    '<g fill="#5a2d12" stroke="#2a1206" stroke-width=".8">' +
    '<ellipse cx="32" cy="178" rx="5" ry="3" transform="rotate(25 32 178)"/>' +
    '<ellipse cx="41" cy="181" rx="5" ry="3" transform="rotate(-15 41 181)"/>' +
    '<ellipse cx="166" cy="180" rx="5" ry="3" transform="rotate(40 166 180)"/>' +
    '</g>'
  );

  ITENS_ARTE['g600-esquina'] = wrap(
    /* 600 ml clara dourada, rótulo oval pardo inclinado, tampinha de tiras */
    garrafa600('pilsen',
      '<g transform="rotate(-7 100 126)">' +
        '<ellipse cx="100" cy="127" rx="48" ry="25" fill="#e3c795" ' + TINTA + '/>' +
        '<ellipse cx="100" cy="127" rx="42" ry="19.5" fill="none" stroke="#a63c1e" stroke-width="2"/>' +
        B.marcaRotulo(87, 118, 1.0, '#a63c1e') +
        '<path d="M76 139 h48" stroke="#5a3b1d" stroke-width="2" stroke-linecap="round"/>' +
      '</g>',
      { gotas: [[66, 92, 2.8], [135, 94, 2.4], [61, 158, 2.5], [140, 155, 2.2]] }
    ) +
    /* bolhas subindo na cerveja clara */
    '<g fill="#fff6d6" opacity=".65"><circle cx="112" cy="160" r="1.6"/><circle cx="115" cy="151" r="1.2"/><circle cx="110" cy="156" r="1"/><circle cx="122" cy="162" r="1.4"/></g>' +
    '<g transform="translate(156 172) rotate(-16)"><path d="M-10 -3 L10 -3 L8 5 L-8 5 Z" fill="#a63c1e" stroke="#4a1a0b" stroke-width="1.2"/><ellipse cx="0" cy="-3" rx="10" ry="3" fill="#d65534"/></g>'
  );

  /* ---------------- LONG NECKS (4 silhuetas distintas) ---------------- */

  function garrafaLong(o) {
    /* corpo mais esbelto e gargalo comprido: x de 60..140, topo y=14, base y=180 */
    var corpoGrad = o.grad || 'url(#{{u}}am)';
    var base = '<g' + (o.transform ? ' transform="' + o.transform + '"' : '') + '>' +
      sombraMesa(100, 180, 38, 7.5) +
      '<path d="M85 16 L115 16 L115 58 C115 71 134 76 134 94 L134 165 C134 175 128 180 119 180 L81 180 C72 180 66 175 66 165 L66 94 C66 76 85 71 85 58 Z" fill="' + corpoGrad + '" ' + TINTA + '/>' +
      (o.liquido || '') +
      '<path d="M72 94 C72 80 89 74 90 58 L90 22" stroke="#fff7e0" stroke-width="4.2" stroke-linecap="round" fill="none" opacity=".65"/>' +
      '<path d="M124 82 C130 86 131 91 131 100 L131 162" stroke="#2b1204" stroke-width="5" stroke-linecap="round" fill="none" opacity=".35"/>' +
      '<rect x="82" y="16" width="36" height="6" rx="2" fill="#8a4412" ' + TINTA + '/>' +
      capinha(81, 8, 38, o.tampa || '#edb62c') +
      (o.rotulo || '') +
      (o.gotas ? B.gotas(o.gotas) : '') +
      '</g>';
    return base;
  }

  ITENS_ARTE['long-ipa'] = wrap(
    /* long neck lupulada com copo de IPA ambarada ao lado */
    garrafaLong({
      transform: 'translate(-12 0)',
      tampa: '#e0652b',
      liquido: '<path d="M70 96 C70 83 89 78 89 62 L111 62 C111 78 130 83 130 96 L130 162 C130 171 125 175 118 175 L82 175 C75 175 70 171 70 162 Z" fill="#f28c1b" opacity=".36"/>',
      rotulo:
        '<rect x="65" y="104" width="70" height="38" rx="3" fill="#e96a2c" ' + TINTA + '/>' +
        '<path d="M65 116 Q80 110 95 116 T125 116 T135 116 L135 126 Q120 120 105 126 T75 126 T65 126 Z" fill="#f7c94c"/>' +
        '<path d="M65 136 L135 128 L135 142 L65 142 Z" fill="#173d2b"/>',
      gotas: [[72, 98, 2.2], [126, 102, 2.1], [70, 156, 2.4]]
    }) +
    /* copo americano com cerveja IPA e colarinho */
    copoAmericano(112, 86, 0.82, 'url(#{{u}}ipa)', 32, 15) +
    /* gotas de suco/casca de laranja? não: lúpulo estilizado na base */
    '<g transform="translate(40 170)">' +
      '<path d="M0 -10 C9 -10 12 -2 0 10 C-12 -2 -9 -10 0 -10 Z" fill="#5d8a3a" stroke="#27401a" stroke-width="1.3"/>' +
      '<path d="M0 -9 C5 -5 5 2 0 9 C-5 2 -5 -5 0 -9 Z" fill="#86b358"/>' +
      '<path d="M-8 -2 Q0 1 8 -2 M-6 3 Q0 6 6 3" stroke="#27401a" stroke-width="1.1" fill="none"/>' +
    '</g>'
  );

  ITENS_ARTE['long-stout'] = wrap(
    /* garrafa stubby baixa e larga de stout, com copo escuro de creme alto */
    '<g>' +
    sombraMesa(78, 180, 44, 8) +
    '<path d="M61 30 L95 30 L95 52 C95 64 121 68 121 88 L121 166 C121 175 114 180 105 180 L51 180 C42 180 35 175 35 166 L35 88 C35 68 61 64 61 52 Z" fill="url(#{{u}}amd)" ' + TINTA + '/>' +
    '<path d="M41 92 C41 76 62 70 65 54" stroke="#b86a30" stroke-width="4.5" stroke-linecap="round" fill="none" opacity=".5"/>' +
    '<rect x="44" y="96" width="4.5" height="42" rx="2" fill="#f2d1a4" opacity=".38"/>' +
    '<rect x="59" y="29" width="38" height="6" rx="2" fill="#2a1208" ' + TINTA + '/>' +
    capinha(57, 21, 42, '#b8551f') +
    '<rect x="35" y="110" width="86" height="38" rx="3" fill="#efe2c6" ' + TINTA + '/>' +
    '<rect x="35" y="110" width="86" height="8" fill="#4a1f0e"/>' +
    '<rect x="35" y="140" width="86" height="8" fill="#4a1f0e"/>' +
    B.marcaRotulo(65, 118, 0.95, '#3d1c0e') +
    B.gotas([[43, 90, 2.1], [112, 94, 2.3], [47, 158, 2.2]]) +
    '</g>' +
    /* tulipa de stout com colarinho cor de creme */
    '<g transform="translate(108 68)">' +
      '<ellipse cx="36" cy="111" rx="32" ry="6" fill="#140b04" opacity=".26"/>' +
      '<path d="M8 12 H64 C64 46 56 72 43 82 L44 102 H50 Q53 107 45 108 H27 Q19 107 22 102 H28 L29 82 C16 72 8 46 8 12 Z" fill="url(#{{u}}glass)" stroke="#233c30" stroke-opacity=".6" stroke-width="1.6"/>' +
      '<path d="M13 30 H59 C58 53 51 71 36 80 C21 71 14 53 13 30 Z" fill="url(#{{u}}stout)"/>' +
      '<path d="M9 12 H63 V26 Q55 31 46 27 Q36 31 26 27 Q17 31 9 26 Z" fill="url(#{{u}}tanfoam)"/>' +
      '<path d="M12 17 L18 70" stroke="#ffffff" stroke-width="3" opacity=".5" stroke-linecap="round"/>' +
      '<ellipse cx="36" cy="12" rx="28" ry="4" fill="none" stroke="#f6fff9" stroke-opacity=".8" stroke-width="1.8"/>' +
    '</g>'
  );

  ITENS_ARTE['long-lager'] = wrap(
    /* long neck lager verde-clara: vidro esverdeado, rótulo amarelo simples, sem copo */
    garrafaLong({
      grad: 'url(#{{u}}lgreen)',
      tampa: '#c43d25',
      liquido: '<path d="M70 98 C70 84 89 79 89 64 L111 64 C111 79 130 84 130 98 L130 162 C130 171 125 175 118 175 L82 175 C75 175 70 171 70 162 Z" fill="#f4cb3b" opacity=".5"/>',
      rotulo:
        '<rect x="66" y="110" width="68" height="28" rx="4" fill="#edb62c" ' + TINTA + '/>' +
        '<rect x="66" y="110" width="68" height="5" fill="#1c442b"/>' +
        '<path d="M76 128 h48" stroke="#1c442b" stroke-width="3" stroke-linecap="round"/>',
      gotas: [[71, 95, 2.6], [126, 98, 2.3], [72, 156, 2.8], [125, 158, 2.1], [95, 48, 1.8], [107, 56, 2]]
    }) +
    /* bolhas de lager na parte visível acima do rótulo */
    '<g fill="#fff7d6" opacity=".8">' +
      '<circle cx="98" cy="96" r="1.6"/><circle cx="103" cy="86" r="1.3"/><circle cx="96" cy="79" r="1.2"/>' +
      '<circle cx="106" cy="101" r="1.1"/><circle cx="101" cy="69" r="1"/><circle cx="96" cy="92" r="1.2"/>' +
    '</g>'
  );

  ITENS_ARTE['long-weiss'] = wrap(
    /* long neck âmbar + copo de weiss alto com montanha de espuma branca */
    garrafaLong({
      transform: 'translate(-12 4)',
      tampa: '#1b3b29',
      rotulo:
        '<rect x="66" y="106" width="68" height="36" rx="18" fill="#efe1bf" ' + TINTA + '/>' +
        '<path d="M72 118 Q100 111 128 118" stroke="#2a5470" stroke-width="3.2" fill="none" stroke-linecap="round"/>' +
        '<circle cx="100" cy="130" r="4.5" fill="#c87c24"/>' +
        '<circle cx="88" cy="130" r="3.2" fill="#c87c24"/><circle cx="112" cy="130" r="3.2" fill="#c87c24"/>',
      gotas: [[71, 96, 2.2], [126, 100, 2.2]]
    }) +
    /* copo de weizen alto com cúpula de espuma */
    '<g transform="translate(110 36)">' +
      '<ellipse cx="36" cy="144" rx="30" ry="5.5" fill="#140b04" opacity=".25"/>' +
      '<path d="M13 30 H59 C63 56 57 84 45 98 L45 136 H53 Q56 142 45 142 H27 Q16 142 19 136 H27 L27 98 C15 84 9 56 13 30 Z" fill="url(#{{u}}glass)" stroke="#233c30" stroke-opacity=".6" stroke-width="1.6"/>' +
      '<path d="M17 52 H55 C57 71 52 88 36 97 C20 88 15 71 17 52 Z" fill="#eab549" opacity=".88"/>' +
      /* turbidez da weiss */
      '<ellipse cx="35" cy="73" rx="15" ry="14" fill="#fff0c2" opacity=".32"/>' +
      /* espuma alta abaulada acima da borda */
      '<path d="M13 46 Q7 28 16 18 Q19 6 31 9 Q39 1 48 9 Q62 10 59 23 Q65 32 59 46 Q52 51 45 47 Q37 52 30 47 Q21 51 13 46 Z" fill="url(#{{u}}foam)"/>' +
      '<circle cx="24" cy="20" r="3" fill="#ffffff" opacity=".8"/><circle cx="41" cy="16" r="2.4" fill="#ffffff" opacity=".8"/>' +
      '<path d="M18 54 L23 90" stroke="#ffffff" stroke-width="3.2" opacity=".6" stroke-linecap="round"/>' +
    '</g>'
  );

  /* ---------------- CHOPE (3 tulipas diferentes) ---------------- */

  function tulipaChope(cfg) {
    var corpo = 'M46 34 H154 C154 82 138 118 112 134 L112 164 H128 Q136 174 122 176 H78 Q64 174 72 164 H88 L88 134 C62 118 46 82 46 34 Z';
    return '<g>' +
      '<ellipse cx="100" cy="178" rx="46" ry="7" fill="#140b04" opacity=".28"/>' +
      '<path d="' + corpo + '" fill="url(#{{u}}glass)" stroke="#233c30" stroke-opacity=".62" stroke-width="2"/>' +
      '<path d="' + cfg.liquido + '" fill="' + cfg.corLiquido + '"/>' +
      /* brilho interno na cerveja */
      '<path d="' + cfg.luz + '" fill="#ffd97a" opacity=".32"/>' +
      cfg.espuma +
      /* reflexo de vidro no bojo */
      '<path d="M56 44 C56 82 67 111 86 126" stroke="#ffffff" stroke-width="6" stroke-linecap="round" fill="none" opacity=".62"/>' +
      '<path d="M142 50 C141 76 133 103 120 116" stroke="#ffffff" stroke-width="2.4" stroke-linecap="round" fill="none" opacity=".42"/>' +
      '<ellipse cx="100" cy="34" rx="54" ry="6.5" fill="none" stroke="#f6fff9" stroke-opacity=".88" stroke-width="2.4"/>' +
      (cfg.bolhas || '') +
      (cfg.gotas ? B.gotas(cfg.gotas) : '') +
      '</g>';
  }

  ITENS_ARTE['chope-pilsen'] = wrap(tulipaChope({
    corLiquido: 'url(#{{u}}gold)',
    liquido: 'M52 58 H148 C147 92 133 118 108 129 L92 129 C67 118 53 92 52 58 Z',
    luz: 'M64 64 L82 64 L92 122 L78 114 Z',
    espuma:
      /* dois dedos de colarinho, borda irregular e penas de espuma na parede do copo */
      '<path d="M47 54 Q43 36 56 30 Q68 20 83 25 Q99 17 114 24 Q130 19 140 29 Q157 35 153 54 Q138 62 121 58 Q103 64 86 58 Q65 63 47 54 Z" fill="url(#{{u}}foam)"/>' +
      '<path d="M58 59 Q62 72 67 62 M86 62 Q90 75 95 62" stroke="#efe3c6" stroke-width="5" stroke-linecap="round" fill="none"/>' +
      '<circle cx="72" cy="38" r="3.4" fill="#ffffff" opacity=".85"/><circle cx="112" cy="33" r="2.8" fill="#ffffff" opacity=".85"/>',
    bolhas: '<g fill="#fff8de" opacity=".55"><circle cx="90" cy="114" r="1.7"/><circle cx="92" cy="102" r="1.4"/><circle cx="88" cy="91" r="1.2"/><circle cx="91" cy="79" r="1"/><circle cx="118" cy="118" r="1.6"/><circle cx="120" cy="105" r="1.2"/><circle cx="117" cy="94" r="1"/></g>',
    gotas: [[62, 82, 2.4], [136, 86, 2.6], [68, 102, 1.9], [128, 108, 2.2]]
  }));

  ITENS_ARTE['chope-ipa'] = wrap(tulipaChope({
    corLiquido: 'url(#{{u}}ipa)',
    liquido: 'M52 52 H148 C148 88 134 118 108 130 L92 130 C66 118 52 88 52 52 Z',
    luz: 'M62 58 L80 58 L90 122 L74 112 Z',
    espuma:
      /* copo IPA de boca levemente aberta com colarinho cremoso denso */
      '<path d="M46 48 Q42 30 54 25 Q66 16 82 21 Q99 14 116 20 Q132 16 144 25 Q158 31 154 48 Q138 55 120 51 Q100 57 82 51 Q62 56 46 48 Z" fill="url(#{{u}}tanfoam)"/>' +
      '<path d="M46 43 Q62 50 82 46 Q100 52 120 46 Q138 50 154 43 L154 50 Q138 56 120 52 Q100 58 82 52 Q62 57 46 50 Z" fill="#f4e4c4"/>',
    bolhas: '<g fill="#ffe7ad" opacity=".45"><circle cx="104" cy="112" r="1.4"/><circle cx="106" cy="100" r="1.2"/><circle cx="103" cy="88" r="1"/></g>',
    gotas: [[60, 76, 2.5], [138, 80, 2.4]]
  }));

  ITENS_ARTE['chope-escuro'] = wrap(tulipaChope({
    corLiquido: 'url(#{{u}}stout)',
    liquido: 'M52 56 H148 C147 90 133 118 108 129 L92 129 C67 118 53 90 52 56 Z',
    luz: 'M58 60 L69 60 L79 118 L68 111 Z',
    espuma:
      '<path d="M48 52 Q45 38 58 33 Q72 26 86 30 Q102 24 116 30 Q132 26 142 34 Q155 39 152 52 Q136 60 120 56 Q100 62 82 56 Q64 60 48 52 Z" fill="url(#{{u}}tanfoam)"/>' +
      '<path d="M50 48 Q66 55 84 51 Q100 57 118 51 Q136 55 150 48 L150 54 Q136 61 118 57 Q100 63 82 57 Q64 61 50 54 Z" fill="#e8cfa2" opacity=".8"/>',
    luzExtra: ''
  }).replace('opacity=".32"', 'opacity=".16"') +
  /* reflexo rubi do chope escuro na borda direita */
  '<path d="M140 64 C139 88 130 109 117 121" stroke="#c4461c" stroke-width="5" stroke-linecap="round" fill="none" opacity=".55"/>'
  );

  /* ---------------- PETISCOS (4 pratos bem diferentes) ---------------- */

  function pratoOval(cx, cy, rx, ry) {
    return '<ellipse cx="' + cx + '" cy="' + (cy + 8) + '" rx="' + (rx + 2) + '" ry="' + ry + '" fill="#1b1006" opacity=".26"/>' +
      '<ellipse cx="' + cx + '" cy="' + cy + '" rx="' + rx + '" ry="' + ry + '" fill="url(#{{u}}plate)" stroke="#9e845d" stroke-width="1.6"/>' +
      '<ellipse cx="' + cx + '" cy="' + (cy - 2) + '" rx="' + (rx * 0.8) + '" ry="' + (ry * 0.72) + '" fill="#d9c5a1" opacity=".45"/>';
  }

  function bolinhoUnidade(cx, cy, rot, s) {
    return '<g transform="translate(' + cx + ' ' + cy + ') rotate(' + rot + ') scale(' + (s || 1) + ')">' +
      '<ellipse cx="2" cy="6" rx="21" ry="10" fill="#4d2005" opacity=".32"/>' +
      '<ellipse cx="0" cy="0" rx="21" ry="13" fill="url(#{{u}}crust)" stroke="#6d2f08" stroke-width="1.2"/>' +
      '<ellipse cx="-4" cy="-4" rx="11" ry="5" fill="#ffd77a" opacity=".45"/>' +
      /* textura crocante */
      '<g fill="#7c3609" opacity=".65"><circle cx="-10" cy="3" r="1.2"/><circle cx="-3" cy="5" r="1"/><circle cx="5" cy="3" r="1.3"/><circle cx="11" cy="-1" r="1.1"/><circle cx="2" cy="-6" r="1"/><circle cx="-8" cy="-3" r="1.1"/><circle cx="13" cy="4" r=".9"/></g>' +
      '<g fill="#f9cf6a" opacity=".7"><circle cx="-5" cy="1" r=".9"/><circle cx="7" cy="-3" r="1"/><circle cx="-13" cy="-1" r=".8"/></g>' +
      '</g>';
  }

  ITENS_ARTE['prato-bolinho'] = wrap(
    pratoOval(100, 126, 86, 44) +
    /* 6 bolinhos: 4 inteiros e 1 aberto mostrando a carne seca + ramequin */
    bolinhoUnidade(62, 124, -16, 1) +
    bolinhoUnidade(100, 112, 4, 1) +
    bolinhoUnidade(138, 125, 18, 1) +
    bolinhoUnidade(82, 138, -6, 1) +
    /* bolinho partido ao meio: casquinha + recheio claro de carne seca */
    '<g transform="translate(118 142) rotate(8)">' +
      '<ellipse cx="0" cy="4" rx="20" ry="12" fill="url(#{{u}}crust)" stroke="#6d2f08" stroke-width="1.2"/>' +
      '<ellipse cx="0" cy="0" rx="17" ry="10" fill="#f3dfb4"/>' +
      '<path d="M-12 -2 q5 4 10 0 q5 -4 12 1 M-10 3 q6 -3 11 2 q4 3 10 -1 M-6 -5 q4 3 9 0" stroke="#8f4d26" stroke-width="2" stroke-linecap="round" fill="none"/>' +
    '</g>' +
    bolinhoUnidade(46, 140, -24, 0.92) +
    /* molhinho amarelo de pimenta no cantinho */
    '<g transform="translate(158 98)">' +
      '<ellipse cx="0" cy="6" rx="18" ry="9" fill="#1b1006" opacity=".22"/>' +
      '<ellipse cx="0" cy="0" rx="19" ry="11" fill="#f4ead4" stroke="#8c7250" stroke-width="1.4"/>' +
      '<ellipse cx="0" cy="-1" rx="14" ry="7.5" fill="#e9a926"/>' +
      '<circle cx="-4" cy="-2" r="1.2" fill="#b52b15"/><circle cx="4" cy="1" r="1.1" fill="#b52b15"/><circle cx="6" cy="-3" r=".9" fill="#3e7c2f"/>' +
    '</g>'
  );

  function cuboTorresmo(cx, cy, rot, s) {
    return '<g transform="translate(' + cx + ' ' + cy + ') rotate(' + rot + ') scale(' + (s || 1) + ')">' +
      /* sombra projetada */
      '<path d="M-15 6 L12 8 L22 15 L-6 16 Z" fill="#2a1204" opacity=".3"/>' +
      /* camada de carne */
      '<path d="M-16 -2 L12 -4 L14 13 L-14 14 Z" fill="url(#{{u}}meat)" stroke="#4d1d08" stroke-width="1.1"/>' +
      /* faixa branca de gordura entre a carne e o couro */
      '<path d="M-16 -9 L13 -11 L12 -4 L-16 -2 Z" fill="#f2d7ae" stroke="#8d5b2d" stroke-width=".8"/>' +
      /* couro crocante dourado por cima */
      '<path d="M-15 -17 L14 -18 L13 -11 L-16 -9 Z" fill="url(#{{u}}skin)" stroke="#6d2a06" stroke-width="1.1"/>' +
      /* face superior */
      '<path d="M-15 -17 L-6 -23 L21 -23 L14 -18 Z" fill="#f2b450" stroke="#8a420e" stroke-width="1"/>' +
      '<path d="M14 -18 L21 -23 L21 -15 L14 -5 Z" fill="#9c4a11" opacity=".85"/>' +
      /* bolhas do couro frito */
      '<g fill="#5b2205" opacity=".65"><circle cx="-8" cy="-13" r="1.4"/><circle cx="0" cy="-14" r="1.2"/><circle cx="8" cy="-13" r="1.5"/><circle cx="-4" cy="-11" r="1"/></g>' +
      '<g fill="#ffe08a" opacity=".75"><circle cx="-9" cy="-19.5" r="1.1"/><circle cx="4" cy="-20" r="1.2"/></g>' +
    '</g>';
  }

  ITENS_ARTE['prato-torresmo'] = wrap(
    pratoOval(100, 130, 86, 42) +
    /* fatia de limão no fundo esquerdo e cebola roxa picada */
    '<g transform="translate(40 112) rotate(-20)">' +
      '<path d="M-16 10 A18 18 0 0 1 18 6 L-16 10 Z" fill="#8bbf3a" stroke="#3d6b17" stroke-width="1.4"/>' +
      '<path d="M-12 9 A14 14 0 0 1 14 6 Z" fill="#e6f2a8"/>' +
      '<path d="M1 7 L-6 0 M1 7 L2 -3 M1 7 L9 0" stroke="#8bbf3a" stroke-width="1.2"/>' +
    '</g>' +
    /* pilha de torresmo de barriga */
    cuboTorresmo(64, 130, -10, 1.05) +
    cuboTorresmo(106, 124, 8, 1.1) +
    cuboTorresmo(142, 136, 22, 0.98) +
    cuboTorresmo(88, 142, -6, 1.05) +
    cuboTorresmo(86, 104, 5, 1.0) +
    cuboTorresmo(122, 108, -14, 0.95) +
    /* sal grosso e pedacinhos de couro estourado */
    '<g fill="#fff8ea" opacity=".9"><rect x="54" y="146" width="3" height="2.4" transform="rotate(20 55 147)"/><rect x="72" y="153" width="2.6" height="2.2"/><rect x="136" y="150" width="3" height="2.4"/><rect x="152" y="124" width="2.5" height="2"/></g>'
  );

  ITENS_ARTE['prato-amendoim'] = wrap(
    /* cumbuca esmaltada verde-lousa com borda branca, transbordando amendoim */
    '<ellipse cx="100" cy="164" rx="58" ry="13" fill="#140b04" opacity=".28"/>' +
    /* montanha de amendoim de trás */
    '<g fill="#d79a45" stroke="#6b3a12" stroke-width="1.3">' +
      '<ellipse cx="66" cy="98" rx="13" ry="8.5" transform="rotate(-30 66 98)"/>' +
      '<ellipse cx="88" cy="88" rx="13" ry="8.5" transform="rotate(15 88 88)"/>' +
      '<ellipse cx="112" cy="88" rx="13" ry="8.5" transform="rotate(-12 112 88)"/>' +
      '<ellipse cx="134" cy="98" rx="13" ry="8.5" transform="rotate(28 134 98)"/>' +
    '</g>' +
    /* corpo da tigela */
    '<path d="M36 110 C38 148 64 165 100 165 C136 165 162 148 164 110 Z" fill="#1d4a33" ' + TINTA + '/>' +
    '<path d="M48 118 C52 143 68 155 88 158" stroke="#5fa07b" stroke-width="5" stroke-linecap="round" fill="none" opacity=".6"/>' +
    /* borda branca esmaltada */
    '<ellipse cx="100" cy="110" rx="64" ry="20" fill="#f3ead8" stroke="#233c30" stroke-width="2"/>' +
    '<ellipse cx="100" cy="110" rx="57" ry="16" fill="#8b5a24"/>' +
    /* amendoim por cima da borda, com ranhura central */
    '<g stroke="#5d3010" stroke-width="1.2">' +
      [[60,110,-18],[78,103,12],[97,106,-8],[116,102,20],[136,111,-24],[70,116,6],[90,115,25],[108,117,-15],[126,118,10]].map(function (p) {
        return '<g transform="translate(' + p[0] + ' ' + p[1] + ') rotate(' + p[2] + ')">' +
          '<ellipse cx="0" cy="0" rx="12.5" ry="8" fill="#dda44e"/>' +
          '<path d="M-9 -1 Q-3 2 3 -1 Q6 -2 10 0" fill="none" stroke="#8a4f1c" stroke-width="1.2"/>' +
          '<ellipse cx="-3" cy="-3" rx="4" ry="2" fill="#f4cb7c" opacity=".65" stroke="none"/>' +
        '</g>';
      }).join('') +
    '</g>' +
    /* lascas de alho frito e flocos de sal */
    '<g fill="#f5e3b0" stroke="#9c6c24" stroke-width=".8">' +
      '<ellipse cx="84" cy="98" rx="5" ry="2.8" transform="rotate(-20 84 98)"/>' +
      '<ellipse cx="116" cy="110" rx="5" ry="2.8" transform="rotate(32 116 110)"/>' +
      '<ellipse cx="104" cy="121" rx="4.5" ry="2.5" transform="rotate(-8 104 121)"/>' +
    '</g>' +
    /* amendoim caído na mesa ao lado da cumbuca */
    '<g transform="translate(160 168) rotate(-30)"><ellipse cx="0" cy="0" rx="11" ry="7" fill="#dda44e" stroke="#5d3010" stroke-width="1.2"/><path d="M-8 0 Q0 2 8 0" stroke="#8a4f1c" fill="none" stroke-width="1.1"/></g>' +
    '<g transform="translate(35 170) rotate(18)"><ellipse cx="0" cy="0" rx="10" ry="6.5" fill="#c98d38" stroke="#5d3010" stroke-width="1.2"/><path d="M-7 0 Q0 2 7 0" stroke="#8a4f1c" fill="none" stroke-width="1.1"/></g>'
  );

  ITENS_ARTE['prato-linguica'] = wrap(
    /* tábua/prato oval de metal esmaltado com linguiça aberta na chapa + pão de alho */
    pratoOval(100, 126, 88, 44) +
    /* duas fatias de pão de alho tostado atrás */
    '<g transform="translate(132 98) rotate(16)">' +
      '<rect x="-26" y="-19" width="52" height="38" rx="10" fill="#9c5a1e" stroke="#4f2909" stroke-width="1.4"/>' +
      '<rect x="-22" y="-15" width="44" height="30" rx="8" fill="#f1d18c"/>' +
      '<ellipse cx="-5" cy="-3" rx="9" ry="5" fill="#e8b94f" opacity=".75"/>' +
      '<g fill="#3d7a2c"><circle cx="-10" cy="3" r="1.6"/><circle cx="5" cy="-7" r="1.5"/><circle cx="12" cy="5" r="1.4"/><circle cx="-2" cy="8" r="1.4"/></g>' +
    '</g>' +
    '<g transform="translate(160 114) rotate(28)">' +
      '<rect x="-24" y="-17" width="48" height="34" rx="9" fill="#9c5a1e" stroke="#4f2909" stroke-width="1.4"/>' +
      '<rect x="-20" y="-13" width="40" height="26" rx="7" fill="#f5d998"/>' +
      '<g fill="#3d7a2c"><circle cx="-8" cy="2" r="1.5"/><circle cx="6" cy="-4" r="1.4"/><circle cx="10" cy="6" r="1.4"/></g>' +
    '</g>' +
    /* anéis de cebola dourados na chapa */
    '<g fill="none" stroke="#f2dcac" stroke-width="4" opacity=".92">' +
      '<ellipse cx="52" cy="106" rx="14" ry="7" transform="rotate(-14 52 106)"/>' +
      '<ellipse cx="74" cy="100" rx="11" ry="5.5" transform="rotate(12 74 100)"/>' +
    '</g>' +
    /* linguiça aberta (butterflied): formato S aberto, couro dourado e miolo marcado na chapa */
    '<g>' +
      '<path d="M34 138 C24 112 62 108 92 120 C122 132 152 126 150 144 C148 162 112 158 84 148 C62 140 40 152 34 138 Z" fill="#6b260d" ' + TINTA + '/>' +
      '<path d="M38 134 C32 115 62 113 91 124 C120 135 145 131 145 143 C144 155 113 152 86 142 C63 134 43 145 38 134 Z" fill="url(#{{u}}meat)"/>' +
      /* incisões da chapa na carne aberta */
      '<g stroke="#341006" stroke-width="3" stroke-linecap="round" opacity=".8">' +
        '<path d="M50 121 l-4 13"/><path d="M65 122 l-4 13"/><path d="M80 127 l-4 12"/>' +
        '<path d="M98 132 l-4 12"/><path d="M115 134 l-3 12"/><path d="M131 135 l-2 11"/>' +
      '</g>' +
      '<path d="M42 128 C52 118 72 120 90 127" stroke="#f0934b" stroke-width="2.4" stroke-linecap="round" fill="none" opacity=".65"/>' +
    '</g>' +
    /* brilho de óleo da chapa */
    '<g fill="#ffe7b3" opacity=".5"><ellipse cx="62" cy="153" rx="7" ry="2"/><ellipse cx="138" cy="154" rx="6" ry="1.8"/></g>'
  );

  /* ---------------- DOSES ---------------- */

  ITENS_ARTE['dose-cachaca'] = wrap(
    /* copo de dose cônico tradicional de base grossa, cachaça dourada clara de bálsamo */
    '<g>' +
    '<ellipse cx="100" cy="176" rx="48" ry="9" fill="#140b04" opacity=".28"/>' +
    /* refratação da luz na mesa sob o copo */
    '<ellipse cx="108" cy="171" rx="34" ry="7" fill="#f5c453" opacity=".45"/>' +
    '<path d="M54 52 L146 52 L134 160 Q132 174 118 174 L82 174 Q68 174 66 160 Z" fill="url(#{{u}}glass)" stroke="#233c30" stroke-opacity=".65" stroke-width="2"/>' +
    /* cachaça envelhecida em bálsamo: palha dourada */
    '<path d="M61 74 L139 74 L130 155 Q129 162 120 162 L80 162 Q71 162 70 155 Z" fill="#efd082" opacity=".88"/>' +
    '<path d="M61 74 L139 74 L130 155 Q129 162 120 162 L80 162 Q71 162 70 155 Z" fill="url(#{{u}}am)" opacity=".16"/>' +
    '<ellipse cx="100" cy="74" rx="39" ry="5" fill="#fbe5a8" stroke="#b58935" stroke-width="1"/>' +
    /* base espessa do copo de dose */
    '<path d="M69 156 L131 156 L132 162 Q130 172 118 172 L82 172 Q70 172 68 162 Z" fill="#ffffff" opacity=".42"/>' +
    '<path d="M60 58 L68 152" stroke="#ffffff" stroke-width="6" stroke-linecap="round" opacity=".78"/>' +
    '<path d="M138 60 L130 146" stroke="#ffffff" stroke-width="2.5" stroke-linecap="round" opacity=".5"/>' +
    '<ellipse cx="100" cy="52" rx="46" ry="6.5" fill="none" stroke="#f6fff9" stroke-width="2.5"/>' +
    '</g>' +
    /* pinga de cachaça escorrendo na mesa / sal? Não: pequena vagem de baunilha não. Puro e grande. */
    '<g transform="translate(144 166) rotate(-8)"><ellipse cx="0" cy="0" rx="18" ry="5" fill="#d6a13d" opacity=".5"/><ellipse cx="-4" cy="-1" rx="8" ry="2" fill="#f6d786" opacity=".6"/></g>'
  );

  ITENS_ARTE['dose-whisky'] = wrap(
    /* copo baixo old fashioned com base facetada pesada, uísque âmbar e gelão */
    '<g>' +
    '<ellipse cx="100" cy="176" rx="60" ry="11" fill="#140b04" opacity=".3"/>' +
    '<ellipse cx="112" cy="170" rx="40" ry="8" fill="#e89d2b" opacity=".5"/>' +
    '<path d="M40 82 L160 82 L153 164 Q151 175 138 175 L62 175 Q49 175 47 164 Z" fill="url(#{{u}}glass)" stroke="#233c30" stroke-opacity=".65" stroke-width="2"/>' +
    /* whisky */
    '<path d="M45 106 L155 106 L149 152 Q148 158 138 158 L62 158 Q52 158 51 152 Z" fill="url(#{{u}}am)"/>' +
    '<ellipse cx="100" cy="106" rx="55" ry="6" fill="#e69a2e"/>' +
    /* gelo grande atrás da superfície, meio submerso */
    '<g>' +
      '<path d="M72 88 L114 80 L128 120 L84 132 Z" fill="#e8f8f2" opacity=".52" stroke="#ffffff" stroke-opacity=".75" stroke-width="1.4"/>' +
      '<path d="M114 80 L134 88 L146 124 L128 120 Z" fill="#bde3d6" opacity=".38"/>' +
      '<path d="M76 92 L110 86" stroke="#ffffff" stroke-width="2.5" opacity=".8" stroke-linecap="round"/>' +
    '</g>' +
    /* facetas do fundo pesado do copo */
    '<g stroke="#233c30" stroke-opacity=".35" stroke-width="1.6">' +
      '<line x1="54" y1="159" x2="58" y2="173"/><line x1="73" y1="159" x2="75" y2="174"/>' +
      '<line x1="92" y1="159" x2="92" y2="174"/><line x1="111" y1="159" x2="109" y2="174"/><line x1="130" y1="159" x2="126" y2="174"/>' +
    '</g>' +
    '<path d="M46 90 L52 158" stroke="#ffffff" stroke-width="5.5" stroke-linecap="round" opacity=".7"/>' +
    '<ellipse cx="100" cy="82" rx="60" ry="7.5" fill="none" stroke="#f6fff9" stroke-width="2.5"/>' +
    '</g>'
  );

  /* ---------------- SEM ÁLCOOL ---------------- */

  ITENS_ARTE['lata-guarana'] = wrap(
    '<g>' +
    '<ellipse cx="102" cy="178" rx="44" ry="8" fill="#140b04" opacity=".3"/>' +
    /* corpo da lata 350 ml */
    '<path d="M68 28 Q68 40 61 48 L61 162 Q61 172 72 174 L128 174 Q139 172 139 162 L139 48 Q132 40 132 28 Z" fill="url(#{{u}}can)" stroke="#0c2317" stroke-width="1.6"/>' +
    /* topo prateado e abertura com lacre */
    '<ellipse cx="100" cy="28" rx="32" ry="7.5" fill="url(#{{u}}metal)" stroke="#5b635c" stroke-width="1.3"/>' +
    '<ellipse cx="100" cy="28" rx="26" ry="5" fill="none" stroke="#737b74" stroke-width="1.4"/>' +
    '<path d="M93 27 Q100 23 108 27 Q107 31 100 31 Q93 31 93 27 Z" fill="#7d857e" stroke="#4d544e" stroke-width="1"/>' +
    /* borda inferior */
    '<path d="M62 163 Q100 170 138 163" stroke="#cfd6d0" stroke-width="3" fill="none"/>' +
    /* faixa amarela diagonal da lata */
    '<path d="M61 84 Q100 92 139 80 L139 134 Q100 146 61 136 Z" fill="#edb62c"/>' +
    '<path d="M61 84 Q100 92 139 80" stroke="#f9dc77" stroke-width="2.5" fill="none"/>' +
    /* fruta do guaraná: olho vermelho e branco (símbolo clássico de guaraná, desenho próprio) */
    '<circle cx="100" cy="112" r="15" fill="#c9321e" stroke="#6d160b" stroke-width="1.5"/>' +
    '<circle cx="100" cy="114" r="9.5" fill="#fbf4e4"/>' +
    '<circle cx="100" cy="115" r="4.8" fill="#231710"/>' +
    /* folhas verdes na faixa */
    '<path d="M114 98 C126 90 134 96 128 104 C122 108 117 105 114 98 Z" fill="#2b7a3e" stroke="#164422" stroke-width="1"/>' +
    /* reflexo vertical especular na lata */
    '<path d="M73 52 L73 158" stroke="#ffffff" stroke-width="5" stroke-linecap="round" opacity=".36"/>' +
    B.gotas([[84, 58, 2.3], [122, 62, 2.1], [80, 148, 2.6], [124, 150, 2.2], [130, 114, 1.8]]) +
    /* canudo de papel listrado saindo da lata */
    '<g transform="rotate(14 100 30)">' +
      '<rect x="96" y="-2" width="8" height="32" fill="#fbf6ea" stroke="#8c7d64" stroke-width="1"/>' +
      '<path d="M96 4 l8 4 M96 12 l8 4 M96 20 l8 4" stroke="#c9321e" stroke-width="2.4"/>' +
    '</g>' +
    '</g>'
  );

  ITENS_ARTE['copo-limonada'] = wrap(
    /* copo americano grande listrado com limonada, gelo, rodelas de limão e canudo */
    '<g>' +
    /* canudo atrás */
    '<g transform="rotate(11 96 40)">' +
      '<rect x="92" y="6" width="9" height="92" fill="#f7f3e8" stroke="#7e7462" stroke-width="1"/>' +
      '<path d="M92 12 l9 5 M92 22 l9 5 M92 32 l9 5 M92 42 l9 5" stroke="#2c7a45" stroke-width="2.4"/>' +
    '</g>' +
    copoAmericano(58, 46, 1.05, '#d8e892', 30, 0) +
    /* cubos de gelo dentro da limonada */
    '<g fill="#f4fff6" opacity=".72" stroke="#ffffff" stroke-width="1.4">' +
      '<rect x="80" y="86" width="22" height="20" rx="3" transform="rotate(-12 91 96)"/>' +
      '<rect x="104" y="98" width="22" height="20" rx="3" transform="rotate(14 115 108)"/>' +
    '</g>' +
    /* polpa de limão e sementes na bebida */
    '<g fill="#9cb63c" opacity=".55"><circle cx="86" cy="128" r="1.5"/><circle cx="108" cy="136" r="1.4"/><circle cx="96" cy="146" r="1.3"/><circle cx="114" cy="122" r="1.2"/></g>' +
    /* rodela de limão na borda do copo */
    '<g transform="translate(130 50) rotate(16)">' +
      '<circle cx="0" cy="0" r="24" fill="#8dbb2d" stroke="#3f6611" stroke-width="1.6"/>' +
      '<circle cx="0" cy="0" r="19.5" fill="#f2f7c8"/>' +
      '<circle cx="0" cy="0" r="3" fill="#f2f7c8"/>' +
      '<path d="M0 -3 L0 -19 M2 -2 L15 -12 M3 0 L19 0 M2 2 L15 12 M0 3 L0 19 M-2 2 L-15 12 M-3 0 L-19 0 M-2 -2 L-15 -12" stroke="#8dbb2d" stroke-width="1.6"/>' +
      '<path d="M-3 -6 L3 -6 L0 0 Z" fill="#8dbb2d"/>' +
    '</g>' +
    B.gotas([[72, 96, 2.2], [74, 130, 2.5], [126, 92, 2.2], [122, 136, 2]]) +
    '</g>'
  );

  /* ---------------- CENA DA LOUSA (capa do site) ---------------- */
  /* Desenhada inteiramente a giz na lousa: mesa redonda de lata amarela em
     perspectiva com uma 600 ml e um copo americano em cima, e os blocos de cinco
     riscos anotados à mão do lado. */
  function tracoGiz(d, largura, cor, opac) {
    var c = cor || '#f2ecdc';
    return '<path d="' + d + '" fill="none" stroke="' + c + '" stroke-opacity="' + ((opac || 0.2)) + '" stroke-width="' + (largura + 4) + '" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<path d="' + d + '" fill="none" stroke="' + c + '" stroke-opacity="' + (opac || 0.92) + '" stroke-width="' + largura + '" stroke-linecap="round" stroke-linejoin="round"/>';
  }

  function riscoGizBloco(x, y, qtd, escala, comQuinto) {
    var out = '<g transform="translate(' + x + ' ' + y + ') scale(' + escala + ')" filter="url(#{{u}}giz)">';
    var desvios = [[0, 0, 1.5, 31], [8.4, 1, 7, 31.5], [16.5, -0.8, 15.8, 30], [25, 0.6, 25.6, 32]];
    for (var i = 0; i < Math.min(qtd, 4); i++) {
      var d = desvios[i];
      out += tracoGiz('M' + (d[0] + 0) + ' ' + (31 + d[1]) + ' Q' + (d[2] - 0.8) + ' 17 ' + d[3] + ' ' + d[1], 2.5);
    }
    if (qtd >= 5 && comQuinto !== false) {
      out += tracoGiz('M1.5 25.5 Q16 18 32 6', 2.8, '#f4c94c', 0.95);
    }
    return out + '</g>';
  }

  ITENS_ARTE['lousa-cena'] = function () {
    var filtros = '<filter id="{{u}}giz" x="-8%" y="-8%" width="116%" height="116%">' +
      '<feTurbulence type="fractalNoise" baseFrequency="0.55" numOctaves="2" result="ruido"/>' +
      '<feDisplacementMap in="SourceGraphic" in2="ruido" scale="2.4" xChannelSelector="R" yChannelSelector="G"/></filter>';

    /* grade de 23 riscos na lousa (4 cheios de 5 + 3) */
    var grupos = [];
    var pos = [[30, 64], [112, 64], [30, 114], [112, 114], [30, 164]];
    pos.forEach(function (p, i) {
      grupos.push(riscoGizBloco(p[0], p[1], i < 4 ? 5 : 3, 2.0));
    });

    /* mesa de lata amarela vista em perspectiva, desenhada a giz amarelo e branco */
    var mesa = '<g filter="url(#{{u}}giz)">' +
      /* sombra / pés da mesa na calçada */
      tracoGiz('M390 272 L372 352 M470 276 L492 352 M430 280 L432 358', 2.6, '#efe9db', 0.55) +
      tracoGiz('M372 352 h22 M480 352 h22 M422 358 h20', 2.2, '#efe9db', 0.45) +
      /* tampo redondo de lata amarela: preenchimento de giz amarelo esbatido */
      '<ellipse cx="430" cy="252" rx="118" ry="38" fill="#edb62c" fill-opacity=".22"/>' +
      '<ellipse cx="430" cy="247" rx="118" ry="36" fill="#edb62c" fill-opacity=".18"/>' +
      tracoGiz('M312 247 a118 36 0 1 0 236 0 a118 36 0 1 0 -236 0', 2.8, '#f3c641') +
      tracoGiz('M314 258 C325 295 535 295 546 258 L546 268 C534 304 326 304 314 268 Z', 2.4, '#f3c641', 0.85) +
      tracoGiz('M338 240 C364 224 424 218 476 224', 2, '#f7d96c', 0.55) +
      '</g>';

    /* garrafa 600 ml a giz em cima da mesa */
    var garrafa = '<g filter="url(#{{u}}giz)">' +
      /* sombra da base na lata */
      tracoGiz('M372 240 Q396 250 420 240', 3, '#173325', 0.8) +
      '<path d="M382 104 L405 104 L405 134 C405 145 419 149 419 165 L419 236 Q419 243 410 243 L377 243 Q368 243 368 236 L368 165 C368 149 382 145 382 134 Z" fill="#14241c" fill-opacity=".7"/>' +
      tracoGiz('M382 104 L405 104 L405 134 C405 145 419 149 419 165 L419 236 Q419 243 410 243 L377 243 Q368 243 368 236 L368 165 C368 149 382 145 382 134 Z', 2.5) +
      tracoGiz('M380 110 h27', 2.4) +
      tracoGiz('M381 103 h25 v5 h-25 Z', 2) +
      /* luz âmbar desenhada a giz amarelo na garrafa */
      tracoGiz('M376 162 L375 232', 3.4, '#f3c641', 0.85) +
      tracoGiz('M387 118 L387 138', 2, '#f3c641', 0.6) +
      /* rótulo */
      '<rect x="369" y="175" width="49" height="32" rx="2" fill="#efe9db" fill-opacity=".16"/>' +
      tracoGiz('M369 175 h49 v32 h-49 Z', 1.8) +
      riscoGizBloco(376, 179, 5, 1.05) +
      '</g>';

    /* copo americano com colarinho de giz */
    var copo = '<g filter="url(#{{u}}giz)">' +
      '<path d="M444 176 L494 176 L488 241 Q487 245 480 245 L458 245 Q451 245 450 241 Z" fill="#14241c" fill-opacity=".55"/>' +
      tracoGiz('M444 176 L494 176 L488 241 Q487 245 480 245 L458 245 Q451 245 450 241 Z', 2.5) +
      '<ellipse cx="469" cy="176" rx="25" ry="4.5" fill="none" stroke="#efe9db" stroke-width="2"/>' +
      /* cerveja a giz amarelo */
      '<path d="M450 194 L488 194 L484 236 L454 236 Z" fill="#edb62c" fill-opacity=".42"/>' +
      tracoGiz('M452 194 Q469 198 486 194', 1.8, '#f3c641') +
      /* colarinho */
      '<path d="M446 188 Q450 180 458 184 Q465 178 472 184 Q480 178 486 184 Q493 182 492 190 Q468 195 446 188 Z" fill="#efe9db" fill-opacity=".85"/>' +
      /* listras do copo americano a giz */
      tracoGiz('M460 200 L462 234 M469 201 L469 234 M478 200 L476 234', 1.5, '#efe9db', 0.55) +
      tracoGiz('M452 200 L456 234', 2.6) +
      '</g>';

    /* comanda de papel pardo na mesa (quadrinho branco inclinado) + lápis */
    var papel = '<g filter="url(#{{u}}giz)">' +
      '<g transform="rotate(-9 510 262)">' +
      tracoGiz('M494 248 h34 v28 h-34 Z', 1.8, '#efe9db', 0.75) +
      tracoGiz('M499 256 v10 M504 256 v10 M509 256 v10 M514 256 v10 M497 264 l19 -8', 1.4, '#efe9db', 0.7) +
      '</g>' +
      /* pedaço de giz amarelo no peitoril da lousa */
      tracoGiz('M96 300 L148 296 L149 304 L97 308 Z', 2.2, '#f3c641', 0.85) +
      tracoGiz('M80 312 Q108 306 130 312 T170 310', 1.4, '#efe9db', 0.3) +
      '</g>';

    var svg = '<svg class="arte-svg lousa-cena" viewBox="0 0 560 372" aria-hidden="true" focusable="false">' +
      '<defs>' + filtros + '<linearGradient id="{{u}}pad" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity=".12"/><stop offset=".5" stop-color="#fff" stop-opacity=".02"/><stop offset="1" stop-color="#fff" stop-opacity=".08"/></linearGradient></defs>' +
      /* marcas leves de giz apagado na lousa */
      '<ellipse cx="120" cy="130" rx="110" ry="95" fill="url(#{{u}}pad)"/>' +
      grupos.join('') +
      '<g filter="url(#{{u}}giz)">' +
        /* anotação sublinhada a giz sob os 23 riscos */
        tracoGiz('M28 202 Q82 198 186 203', 2.4, '#f3c641') +
        tracoGiz('M30 208 Q90 206 168 209', 1.4, '#efe9db', 0.5) +
        /* peitoril da lousa */
        tracoGiz('M0 354 L560 354', 3, '#efe9db', 0.55) +
      '</g>' +
      mesa + garrafa + copo + papel +
      '</svg>';
    return svg.replace(/\{\{u\}\}/g, 'lc' + (seqLocal++));
  };

  var seqLocal = 0;

  /* ---------------- mesa de lata amarela vista de cima (comanda vazia) ---------------- */
  ITENS_ARTE['mesa-lata'] = wrap(
    '<circle cx="100" cy="100" r="84" fill="#edb62c" stroke="#6e4a0b" stroke-width="2.5"/>' +
    '<circle cx="100" cy="100" r="76" fill="none" stroke="#ffe38a" stroke-width="3" opacity=".6"/>' +
    '<path d="M40 60 A74 74 0 0 1 104 26" stroke="#fff2b8" stroke-width="5" fill="none" stroke-linecap="round" opacity=".65"/>' +
    /* garrafa vista de cima */
    '<circle cx="66" cy="74" r="22" fill="#5e2b0c" stroke="#2f1304" stroke-width="2"/>' +
    '<circle cx="66" cy="74" r="14" fill="#9c5217"/>' +
    '<circle cx="66" cy="74" r="7" fill="#edb62c"/>' +
    /* copo americano cheio visto de cima */
    '<circle cx="76" cy="136" r="24" fill="#e9fff4" opacity=".65" stroke="#f8fffb" stroke-width="3"/>' +
    '<circle cx="76" cy="136" r="17" fill="url(#{{u}}gold)"/>' +
    '<path d="M62 126 Q66 118 74 122 Q82 117 90 123 Q94 130 86 132 Q76 128 62 126 Z" fill="#fff8ea"/>' +
    /* comanda em papel pardo com lápis */
    '<g transform="rotate(-8 138 120)">' +
      '<rect x="112" y="88" width="56" height="68" rx="2" fill="#efe1c0" stroke="#6b4b24" stroke-width="1.6"/>' +
      B.marcaRotulo(124, 98, 0.95, '#3a3025') +
      B.marcaRotulo(124, 118, 0.95, '#3a3025') +
      '<path d="M122 140 h34 M122 147 h22" stroke="#5c4a33" stroke-width="2" stroke-linecap="round"/>' +
    '</g>' +
    /* lápis de carpinteiro apoiado na mesa */
    '<g transform="rotate(32 156 64)">' +
      '<rect x="146" y="30" width="9" height="58" fill="#f5c63b" stroke="#5e410a" stroke-width="1.2"/>' +
      '<polygon points="146,30 155,30 150.5,20" fill="#e4c397"/><polygon points="149,23 152,23 150.5,20" fill="#2c2823"/>' +
      '<rect x="146" y="88" width="9" height="8" fill="#3a332b"/>' +
    '</g>'
  );

  raiz.QR_ART_ITENS = ITENS_ARTE;
})(typeof window !== 'undefined' ? window : globalThis);
