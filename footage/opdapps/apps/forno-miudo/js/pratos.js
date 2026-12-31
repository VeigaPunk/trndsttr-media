/* Forno Miúdo — os desenhos. Louça esmaltada vista de cima, comida em cima.
   Paleta: ágata, cobalto, tinta e a brasa. Nenhuma foto, nenhum vermelho. */
window.FM = window.FM || {};

(function () {
  'use strict';

  const RAD = Math.PI / 180;

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
  }

  function semente(str) {
    let h = 2166136261;
    for (let i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }

  function rndDe(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const f = (n) => (Math.round(n * 10) / 10).toString();
  const pt = (cx, cy, r, deg) => [cx + Math.cos(deg * RAD) * r, cy + Math.sin(deg * RAD) * r];

  function arco(cx, cy, r, a1, a2) {
    const [x1, y1] = pt(cx, cy, r, a1);
    const [x2, y2] = pt(cx, cy, r, a2);
    const grande = Math.abs(a2 - a1) > 180 ? 1 : 0;
    return `M${f(x1)} ${f(y1)} A${r} ${r} 0 ${grande} 1 ${f(x2)} ${f(y2)}`;
  }

  function crescente(cx, cy, r1, r2, a1, a2) {
    const [x1, y1] = pt(cx, cy, r1, a1);
    const [x2, y2] = pt(cx, cy, r1, a2);
    const [x3, y3] = pt(cx, cy, r2, a2);
    const [x4, y4] = pt(cx, cy, r2, a1);
    const grande = Math.abs(a2 - a1) > 180 ? 1 : 0;
    return `M${f(x1)} ${f(y1)} A${r1} ${r1} 0 ${grande} 1 ${f(x2)} ${f(y2)} L${f(x3)} ${f(y3)} A${r2} ${r2} 0 ${grande} 0 ${f(x4)} ${f(y4)} Z`;
  }

  function linha(x1, y1, x2, y2, cor, w, extra) {
    return `<line x1="${f(x1)}" y1="${f(y1)}" x2="${f(x2)}" y2="${f(y2)}" stroke="${cor}" stroke-width="${w}" stroke-linecap="round" ${extra || ''}/>`;
  }

  /* pintinhas do esmalte + uma lasca na borda */
  function pintinhas(rnd) {
    let s = '';
    for (let i = 0; i < 16; i++) {
      const a = rnd() * 360;
      const r = Math.sqrt(rnd()) * 48;
      const [x, y] = pt(60, 60, r, a);
      s += `<circle cx="${f(x)}" cy="${f(y)}" r="${f(0.7 + rnd() * 0.9)}" fill="var(--cobalt)" opacity=".2"/>`;
    }
    return s;
  }

  function lasca(rnd) {
    const a1 = -150 + rnd() * 300;
    const a2 = a1 + 9 + rnd() * 6;
    const [mx, my] = pt(60, 60, 55.5, (a1 + a2) / 2);
    const [nx, ny] = pt(60, 60, 57, a1);
    const [ox, oy] = pt(60, 60, 57, a2);
    return (
      `<path d="M${f(nx)} ${f(ny)} A57 57 0 0 1 ${f(ox)} ${f(oy)}" fill="none" stroke="var(--chip)" stroke-width="5"/>` +
      `<circle cx="${f(mx)}" cy="${f(my)}" r="3.4" fill="var(--chip)"/>`
    );
  }

  /* ───────── os catorze recheios ───────── */
  const ARTE = {};

  ARTE.pao = function () {
    return `
      <ellipse cx="60" cy="62" rx="31" ry="27" fill="var(--agate)" stroke="var(--ink)" stroke-width="2.4"/>
      <ellipse cx="60" cy="62" rx="31" ry="27" fill="none" stroke="var(--ember)" stroke-width="2.6" stroke-dasharray="44 400" stroke-dashoffset="-62"/>
      <path d="M46 47 C 50 55, 52 62, 50 70" fill="none" stroke="var(--ink)" stroke-width="2.4" stroke-linecap="round"/>
      <path d="M59 42 C 63 52, 65 60, 63 70" fill="none" stroke="var(--ink)" stroke-width="2.4" stroke-linecap="round"/>
      <path d="M72 46 C 76 54, 78 62, 76 70" fill="none" stroke="var(--ink)" stroke-width="2.4" stroke-linecap="round"/>
      <path d="${arco(60, 62, 24, 200, 262)}" fill="none" stroke="var(--agate)" stroke-width="4" opacity=".85" stroke-linecap="round"/>
      <circle cx="66" cy="76" r="1.1" fill="var(--ink)" opacity=".5"/>
      <circle cx="73" cy="72" r="0.9" fill="var(--ink)" opacity=".4"/>
      <circle cx="44" cy="52" r="0.9" fill="var(--ink)" opacity=".4"/>`;
  };

  ARTE.pastel = function () {
    let crimpa = '';
    for (let x = 32; x < 90; x += 6) {
      crimpa += `<path d="M${x} 70 l3 4.5 l3 -4.5" fill="none" stroke="var(--ink)" stroke-width="1.6" stroke-linejoin="round"/>`;
    }
    return `
      <g transform="rotate(16 60 62)">
        <path d="M34 74 A28 28 0 0 1 90 74 Z" fill="var(--agate-2)" stroke="var(--ink)" stroke-width="2.2"/>
      </g>
      <g transform="rotate(-8 60 60)">
        <path d="M28 68 A32 32 0 0 1 92 68 Z" fill="var(--agate)" stroke="var(--ink)" stroke-width="2.4"/>
        <path d="M40 60 C 50 52, 66 50, 78 58" fill="none" stroke="var(--cobalt)" stroke-width="1.6" opacity=".55"/>
        <path d="M44 52 C 52 46, 62 44, 72 46" fill="none" stroke="var(--ink)" stroke-width="1.4" opacity=".35"/>
        ${crimpa}
        <ellipse cx="52" cy="64" rx="7" ry="3.4" fill="var(--ember-hot)" opacity=".9"/>
      </g>`;
  };

  ARTE.queijo = function () {
    let rindo = '';
    for (let i = 0; i < 9; i++) {
      const a = i * 40 + 10;
      const [x1, y1] = pt(52, 58, 20, a);
      const [x2, y2] = pt(52, 58, 24.5, a);
      rindo += linha(x1, y1, x2, y2, 'var(--ink)', 1.2, 'opacity=".45"');
    }
    return `
      <circle cx="52" cy="58" r="26" fill="var(--agate-2)" stroke="var(--ink)" stroke-width="2.4"/>
      ${rindo}
      <path d="M52 58 L78 47 A26 26 0 0 0 74 74 Z" fill="var(--ember-hot)" stroke="var(--ink)" stroke-width="2"/>
      <path d="M58 58 C 64 60, 68 62, 72 62" fill="none" stroke="var(--ember)" stroke-width="1.6" opacity=".8"/>
      <path d="M84 50 L97 56 L86 71 Z" fill="var(--ember-hot)" stroke="var(--ink)" stroke-width="2.2" stroke-linejoin="round"/>
      <rect x="30" y="70" width="11" height="9" rx="2" fill="var(--ember-ink)" stroke="var(--ink)" stroke-width="1.6" transform="rotate(-12 35 74)"/>
      <rect x="43" y="80" width="11" height="9" rx="2" fill="var(--ember-ink)" stroke="var(--ink)" stroke-width="1.6" transform="rotate(8 48 84)"/>`;
  };

  ARTE.abobora = function () {
    let fatias = '';
    [0, 120, 240].forEach((rot) => {
      const a1 = rot + 8;
      const a2 = rot + 78;
      const [s1x, s1y] = pt(60, 60, 27, a1 + 16);
      const [s2x, s2y] = pt(60, 60, 27, a2 - 16);
      fatias += `
        <g>
          <path d="${crescente(60, 60, 35, 22, a1, a2)}" fill="var(--ember)" stroke="var(--ink)" stroke-width="2.2" stroke-linejoin="round"/>
          <path d="${arco(60, 60, 31.5, a1 + 4, a2 - 4)}" fill="none" stroke="var(--ember-hot)" stroke-width="2.6" opacity=".85"/>
          <circle cx="${f(s1x)}" cy="${f(s1y)}" r="1.7" fill="var(--ink)" opacity=".65"/>
          <circle cx="${f(s2x)}" cy="${f(s2y)}" r="1.7" fill="var(--ink)" opacity=".65"/>
        </g>`;
    });
    return `${fatias}
      <path d="${arco(60, 60, 39, -70, 40)}" fill="none" stroke="var(--agate)" stroke-width="2" stroke-linecap="round" opacity=".9"/>
      <circle cx="60" cy="60" r="9" fill="none" stroke="var(--ink)" stroke-width="1.4" opacity=".3"/>`;
  };

  ARTE.polenta = function () {
    return `
      <circle cx="60" cy="60" r="33" fill="var(--ember-hot)" stroke="var(--ink)" stroke-width="2.4"/>
      <circle cx="60" cy="60" r="29.5" fill="none" stroke="var(--ember)" stroke-width="3" stroke-dasharray="7 5" opacity=".8"/>
      <path d="M44 54 C 50 44, 68 42, 76 52 C 82 60, 70 68, 58 66 C 48 64, 40 62, 44 54 Z" fill="var(--ember-ink)" opacity=".8"/>
      <path d="M46 76 C 56 72, 70 74, 78 70 C 80 76, 66 82, 52 82 Z" fill="var(--ember-ink)" opacity=".55"/>
      <path d="M58 44 L62 50 M68 50 L66 57 M54 68 L58 63 M74 64 L70 60 M48 62 L52 58" stroke="var(--agate)" stroke-width="2" stroke-linecap="round"/>
      <path d="M72 78 C 78 76, 82 78, 84 82 C 78 84, 74 82, 72 78 Z" fill="var(--cobalt)"/>
      <path d="M40 86 C 36 82, 36 78, 40 76 C 44 80, 44 84, 40 86 Z" fill="var(--cobalt)"/>`;
  };

  ARTE.frango = function () {
    return `
      <path d="M34 64 C 32 46, 46 34, 60 36 C 76 38, 86 48, 84 62 C 82 78, 68 86, 54 84 C 42 82, 36 76, 34 64 Z" fill="var(--ember)" stroke="var(--ink)" stroke-width="2.4"/>
      <circle cx="89" cy="50" r="8" fill="var(--ember)" stroke="var(--ink)" stroke-width="2.2"/>
      <circle cx="91" cy="48" r="2.8" fill="var(--agate)" stroke="var(--ink)" stroke-width="1.4"/>
      <circle cx="84" cy="76" r="7" fill="var(--ember)" stroke="var(--ink)" stroke-width="2.2"/>
      <circle cx="86" cy="78" r="2.4" fill="var(--agate)" stroke="var(--ink)" stroke-width="1.4"/>
      <g stroke="var(--ink)" stroke-width="1.7" opacity=".5" stroke-linecap="round">
        <line x1="44" y1="50" x2="56" y2="72"/>
        <line x1="56" y1="44" x2="68" y2="68"/>
        <line x1="68" y1="46" x2="78" y2="66"/>
      </g>
      <path d="${arco(58, 60, 22, 196, 254)}" fill="none" stroke="var(--ember-hot)" stroke-width="3.4" stroke-linecap="round"/>
      <path d="M40 72 C 46 78, 52 81, 58 81" fill="none" stroke="var(--ink)" stroke-width="1.6" opacity=".35"/>`;
  };

  ARTE.costela = function () {
    let ossos = '';
    [48, 57.5, 67, 76.5].forEach((y) => {
      ossos += `<rect x="27" y="${y - 3.4}" width="66" height="6.8" rx="3.4" fill="var(--agate)" stroke="var(--ink)" stroke-width="1.8"/>`;
      ossos += `<circle cx="27" cy="${y}" r="4" fill="var(--agate)" stroke="var(--ink)" stroke-width="1.8"/>`;
      ossos += `<circle cx="93" cy="${y}" r="4" fill="var(--agate)" stroke="var(--ink)" stroke-width="1.8"/>`;
    });
    return `
      <rect x="31" y="40" width="58" height="46" rx="16" fill="var(--ember-ink)" stroke="var(--ink)" stroke-width="2.4"/>
      ${ossos}
      <path d="${arco(60, 63, 17, 205, 250)}" fill="none" stroke="var(--agate)" stroke-width="2.6" opacity=".7" stroke-linecap="round"/>
      <path d="${arco(60, 63, 17, 265, 300)}" fill="none" stroke="var(--agate)" stroke-width="2.2" opacity=".45" stroke-linecap="round"/>`;
  };

  ARTE.peixe = function () {
    let escamas = '';
    [56, 66, 76].forEach((x) => {
      escamas += `<path d="M${x} 52 a5 5 0 0 1 0 9" fill="none" stroke="var(--ink)" stroke-width="1.3" opacity=".5"/>`;
    });
    return `
      <path d="M60 24 C 86 36, 94 62, 60 96 C 26 62, 34 36, 60 24 Z" fill="var(--cobalt)" stroke="var(--cobalt-deep)" stroke-width="2"/>
      <path d="M60 30 L60 90" stroke="var(--agate)" stroke-width="1.6" opacity=".35"/>
      <g stroke="var(--agate)" stroke-width="1.3" opacity=".25">
        <line x1="60" y1="42" x2="42" y2="36"/>
        <line x1="60" y1="42" x2="78" y2="36"/>
        <line x1="60" y1="58" x2="36" y2="54"/>
        <line x1="60" y1="58" x2="84" y2="54"/>
        <line x1="60" y1="72" x2="42" y2="78"/>
        <line x1="60" y1="72" x2="78" y2="78"/>
      </g>
      <ellipse cx="58" cy="58" rx="19" ry="11" fill="var(--agate)" stroke="var(--ink)" stroke-width="2.2"/>
      <path d="M76 58 L90 49 L90 67 Z" fill="var(--agate)" stroke="var(--ink)" stroke-width="2.2" stroke-linejoin="round"/>
      <circle cx="47" cy="55" r="1.9" fill="var(--ink)"/>
      ${escamas}
      <circle cx="42" cy="76" r="5.6" fill="var(--ember-hot)" stroke="var(--ink)" stroke-width="1.6"/>
      <circle cx="58" cy="82" r="5.6" fill="var(--ember-hot)" stroke="var(--ink)" stroke-width="1.6"/>`;
  };

  ARTE.batata = function () {
    return `
      <g transform="rotate(-7 60 62)">
        <ellipse cx="60" cy="63" rx="34" ry="21" fill="var(--ember)" stroke="var(--ink)" stroke-width="2.4"/>
        <path d="M34 60 C 44 54, 76 54, 86 60 C 78 68, 44 68, 34 60 Z" fill="var(--ember-hot)"/>
        <path d="M36 61 C 46 56, 74 56, 84 61" fill="none" stroke="var(--ember-ink)" stroke-width="1.6" opacity=".7"/>
        <ellipse cx="66" cy="58" rx="14" ry="6.5" fill="var(--agate)" opacity=".95"/>
        <circle cx="52" cy="60" r="2.2" fill="var(--agate)"/>
        <circle cx="46" cy="64" r="1.4" fill="var(--agate)" opacity=".85"/>
        <circle cx="74" cy="63" r="1.6" fill="var(--agate)" opacity=".85"/>
        <g stroke="var(--cobalt)" stroke-width="1.8" stroke-linecap="round">
          <line x1="58" y1="52" x2="60" y2="48"/>
          <line x1="68" y1="52" x2="70" y2="47"/>
          <line x1="76" y1="54" x2="79" y2="50"/>
        </g>
      </g>`;
  };

  ARTE.linguica = function () {
    const gomos = [
      [44, 44, -22],
      [66, 48, 14],
      [46, 64, 30],
      [70, 66, -28],
      [58, 82, 4]
    ];
    let s = '';
    gomos.forEach(([x, y, rot]) => {
      s += `
        <g transform="translate(${x} ${y}) rotate(${rot})">
          <rect x="-14" y="-8" width="28" height="16" rx="7" fill="var(--ember-ink)" stroke="var(--ink)" stroke-width="2.2"/>
          <ellipse cx="12" cy="0" rx="3.6" ry="7.2" fill="var(--ember-hot)" stroke="var(--ink)" stroke-width="1.6"/>
          <path d="M-9 -4 C -4 -6, 2 -6, 6 -4" fill="none" stroke="var(--agate)" stroke-width="1.8" opacity=".5"/>
        </g>`;
    });
    return `${s}
      <circle cx="86" cy="86" r="12" fill="var(--agate)" stroke="var(--cobalt)" stroke-width="2.6"/>
      <circle cx="82" cy="82" r="1.9" fill="var(--ink)"/>
      <circle cx="89" cy="84" r="1.9" fill="var(--ink)"/>
      <circle cx="84" cy="89" r="1.9" fill="var(--ink)"/>
      <circle cx="90" cy="90" r="1.7" fill="var(--agate)" stroke="var(--ink)" stroke-width="1.2"/>`;
  };

  ARTE.bolo = function () {
    return `
      <circle cx="58" cy="60" r="31" fill="var(--agate-2)" stroke="var(--ink)" stroke-width="2.4"/>
      <path d="M58 60 L86 50 A29 29 0 1 0 84 76 Z" fill="var(--ember-hot)" stroke="var(--ink)" stroke-width="2.2" stroke-linejoin="round"/>
      <path d="M58 60 L86 50 L86 50" fill="none" stroke="var(--ink)" stroke-width="1.6"/>
      <path d="${arco(58, 60, 24, 120, 240)}" fill="none" stroke="var(--ember)" stroke-width="3.4" opacity=".85" stroke-linecap="round"/>
      <circle cx="46" cy="70" r="1.4" fill="var(--ink)" opacity=".55"/>
      <circle cx="54" cy="76" r="1.2" fill="var(--ink)" opacity=".45"/>
      <circle cx="40" cy="62" r="1.1" fill="var(--ink)" opacity=".45"/>
      <path d="M82 74 L97 80 L90 94 Z" fill="var(--ember-hot)" stroke="var(--ink)" stroke-width="2.2" stroke-linejoin="round"/>
      <circle cx="90" cy="83" r="1.2" fill="var(--ink)" opacity=".5"/>`;
  };

  ARTE.quindim = function () {
    let frisos = '';
    for (let i = 0; i < 14; i++) {
      const a = i * (360 / 14);
      const [x1, y1] = pt(48, 54, 17, a);
      const [x2, y2] = pt(48, 54, 21.5, a);
      frisos += linha(x1, y1, x2, y2, 'var(--ember-ink)', 1.3, 'opacity=".55"');
    }
    return `
      <circle cx="48" cy="54" r="22" fill="var(--ember)" stroke="var(--ink)" stroke-width="2.2"/>
      ${frisos}
      <circle cx="48" cy="54" r="12" fill="var(--ember-hot)" opacity=".85"/>
      <path d="${arco(48, 54, 8.5, 200, 250)}" fill="none" stroke="var(--agate)" stroke-width="3" stroke-linecap="round" opacity=".9"/>
      <circle cx="84" cy="78" r="15" fill="var(--ember)" stroke="var(--ink)" stroke-width="2.2"/>
      <circle cx="84" cy="78" r="7" fill="var(--ember-hot)" opacity=".85"/>
      <path d="${arco(84, 78, 5, 200, 250)}" fill="none" stroke="var(--agate)" stroke-width="2.4" stroke-linecap="round" opacity=".9"/>`;
  };

  ARTE.pessego = function () {
    const queijos = [
      'M74 46 l6 -3 l4 5 l-5 4 z',
      'M86 62 l7 1 l1 6 l-5 2 z',
      'M62 74 l7 2 l-2 6 l-6 -2 z',
      'M92 44 l5 3 l-3 5 l-4 -4 z'
    ];
    return `
      <circle cx="46" cy="50" r="18" fill="var(--ember-hot)" stroke="var(--ink)" stroke-width="2.2"/>
      <circle cx="46" cy="50" r="8.5" fill="var(--ember-ink)"/>
      <path d="${arco(46, 50, 13, 195, 255)}" fill="none" stroke="var(--ember)" stroke-width="3" opacity=".9" stroke-linecap="round"/>
      <circle cx="76" cy="76" r="15" fill="var(--ember-hot)" stroke="var(--ink)" stroke-width="2.2"/>
      <circle cx="76" cy="76" r="7" fill="var(--ember-ink)"/>
      <path d="${arco(76, 76, 11, 195, 255)}" fill="none" stroke="var(--ember)" stroke-width="2.6" opacity=".9" stroke-linecap="round"/>
      ${queijos.map((d) => `<path d="${d}" fill="var(--agate)" stroke="var(--ink)" stroke-width="1.4"/>`).join('')}
      <circle cx="70" cy="60" r="1.5" fill="var(--ink)"/>
      <circle cx="88" cy="72" r="1.4" fill="var(--ink)"/>
      <circle cx="60" cy="40" r="1.3" fill="var(--ink)"/>`;
  };

  ARTE.curau = function () {
    return `
      <circle cx="60" cy="60" r="32" fill="var(--agate)" stroke="var(--cobalt)" stroke-width="4"/>
      <circle cx="60" cy="60" r="25.5" fill="var(--agate-2)"/>
      <circle cx="60" cy="60" r="22.5" fill="none" stroke="var(--ember-hot)" stroke-width="3" stroke-dasharray="9 6" opacity=".9"/>
      <path d="M60 60 m-13 0 a13 13 0 1 0 13 -13 a8 8 0 1 0 -8 8 a3.6 3.6 0 1 0 3.6 -3.6" fill="none" stroke="var(--ink)" stroke-width="1.9" stroke-linecap="round" opacity=".8"/>
      <circle cx="52" cy="46" r="1.3" fill="var(--ink)" opacity=".5"/>
      <circle cx="74" cy="66" r="1.2" fill="var(--ink)" opacity=".5"/>
      <path d="${arco(60, 60, 28.5, 200, 250)}" fill="none" stroke="var(--agate)" stroke-width="3" opacity=".9" stroke-linecap="round"/>`;
  };

  /* ───────── o prato esmaltado que segura tudo ───────── */
  function pratoSVG(arte, opcoes) {
    const o = opcoes || {};
    const seed = semente(o.seed || arte);
    const rnd = rndDe(seed);
    const recheio = (ARTE[arte] || ARTE.pao)();
    const rotulo = o.rotulo
      ? `role="img" aria-label="${esc(o.rotulo)}"`
      : 'role="presentation" aria-hidden="true"';
    return `<svg class="arte${o.sombra ? ' arte--sombra' : ''}" viewBox="0 0 120 120" ${rotulo} focusable="false">
      <circle cx="60" cy="60" r="58" fill="var(--agate)"/>
      <circle cx="60" cy="60" r="46" fill="var(--agate-2)"/>
      <circle cx="60" cy="60" r="46" fill="none" stroke="var(--cobalt)" stroke-width="1" opacity=".3"/>
      <path d="${arco(60, 60, 44, 196, 250)}" fill="none" stroke="var(--agate)" stroke-width="3.6" stroke-linecap="round" opacity=".85"/>
      ${pintinhas(rnd)}
      ${recheio}
      <circle cx="60" cy="60" r="57" fill="none" stroke="var(--cobalt)" stroke-width="5"/>
      <circle cx="60" cy="60" r="52.5" fill="none" stroke="var(--cobalt)" stroke-width="1.1" opacity=".45"/>
      ${lasca(rnd)}
    </svg>`;
  }

  /* ───────── bandeja de seis lugares ───────── */
  function bandejaSVG(estado, opcoes) {
    const o = opcoes || {};
    let s = '';
    for (let i = 0; i < 6; i++) {
      const cx = 11 + i * 19.6;
      const e = estado[i] || 'livre';
      if (e === 'meu') {
        s += `<circle cx="${f(cx)}" cy="12" r="8.4" fill="var(--ember)" stroke="var(--ember-ink)" stroke-width="2"/>`;
        s += `<circle cx="${f(cx)}" cy="12" r="3" fill="var(--agate)" opacity=".9"/>`;
      } else if (e === 'ocupado') {
        s += `<circle cx="${f(cx)}" cy="12" r="8.4" fill="var(--ink-2)"/>`;
      } else {
        s += `<circle cx="${f(cx)}" cy="12" r="8.4" fill="var(--agate)" stroke="var(--cobalt)" stroke-width="2"/>`;
      }
    }
    return `<svg class="arte bandeja" viewBox="0 0 120 24" ${o.rotulo ? `role="img" aria-label="${esc(o.rotulo)}"` : 'aria-hidden="true"'} focusable="false">${s}</svg>`;
  }

  /* ───────── o forno visto de cima, com seis lugares em volta da brasa ───────── */
  function fornoSVG(estado, opcoes) {
    const o = opcoes || {};
    let furos = '';
    for (let i = 0; i < 6; i++) {
      const a = -90 + i * 60;
      const [x, y] = pt(60, 60, 34, a);
      const e = estado[i] || 'livre';
      if (e === 'ocupado' || e === 'meu') {
        furos += `<circle cx="${f(x)}" cy="${f(y)}" r="12.5" fill="var(--ink)" opacity=".8"/>`;
        furos += `<circle cx="${f(x)}" cy="${f(y)}" r="10.2" fill="var(--agate)" stroke="var(--cobalt)" stroke-width="2.6"/>`;
        furos += `<circle cx="${f(x)}" cy="${f(y)}" r="4.4" fill="var(--ember-hot)" opacity=".85"/>`;
      } else {
        furos += `<circle cx="${f(x)}" cy="${f(y)}" r="10.2" fill="var(--chip)" stroke="var(--line)" stroke-width="1.6" opacity=".85"/>`;
      }
    }
    let bracas = '';
    [[-90, 1], [-30, 0.75], [30, 0.9], [90, 0.7], [150, 0.85], [210, 0.72]].forEach(([a, op]) => {
      const [x, y] = pt(60, 60, 13, a);
      bracas += `<path d="M60 60 L${f(x)} ${f(y)}" stroke="var(--ember)" stroke-width="5" stroke-linecap="round" opacity="${op}"/>`;
    });
    return `<svg class="arte forno-arte" viewBox="0 0 120 120" ${o.rotulo ? `role="img" aria-label="${esc(o.rotulo)}"` : 'aria-hidden="true"'} focusable="false">
      <circle cx="60" cy="60" r="58" fill="var(--chip)"/>
      <circle cx="60" cy="60" r="51" fill="var(--ink)"/>
      <circle cx="60" cy="60" r="54.5" fill="none" stroke="var(--line)" stroke-width="1.4" stroke-dasharray="3 4" opacity=".55"/>
      ${bracas}
      <circle cx="60" cy="60" r="11" fill="var(--ember)"/>
      <circle cx="60" cy="60" r="6" fill="var(--ember-hot)"/>
      <circle cx="60" cy="60" r="2.4" fill="var(--agate)" opacity=".9"/>
      ${furos}
    </svg>`;
  }

  FM.pratoSVG = pratoSVG;
  FM.bandejaSVG = bandejaSVG;
  FM.fornoSVG = fornoSVG;
})();
