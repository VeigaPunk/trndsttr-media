/* Forno Miúdo — boca do forno em tijolo com seis lugares em perspectiva sobre a pedra,
   e a cena da mesa posta quando o pedido chega. */

(function () {
  'use strict';

  const f1 = (n) => n.toFixed(1);

  function semente(s) {
    return function () {
      s = (s + 0x6D2B79F5) | 0;
      let t = Math.imul(s ^ (s >>> 15), 1 | s);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function hash(txt) {
    let h = 2166136261;
    for (let i = 0; i < txt.length; i++) { h ^= txt.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }

  function fiadas(x0, x1, y0, y1, passo, larg) {
    let s = '';
    for (let y = y0, fila = 0; y < y1; y += passo, fila++) {
      s += '<path d="M' + x0 + ' ' + y + ' H' + x1 + '"/>';
      const base = x0 + (fila % 2 ? larg / 2 : 0);
      for (let x = base; x < x1; x += larg) s += '<path d="M' + f1(x) + ' ' + y + ' V' + (y + passo) + '"/>';
    }
    return s;
  }

  function voussoirs() {
    const cx = 320, cy = 340, n = 15, a0 = Math.PI, a1 = Math.PI * 2;
    let s = '';
    for (let i = 0; i < n; i++) {
      const t0 = a0 + (a1 - a0) * (i / n) + 0.006, t1 = a0 + (a1 - a0) * ((i + 1) / n) - 0.006;
      const chave = i === Math.floor(n / 2);
      const orx = chave ? 252 : 244, ory = chave ? 250 : 240;
      const irx = 220, iry = 214;
      const ix0 = cx + Math.cos(t0) * irx, iy0 = cy + Math.sin(t0) * iry;
      const ox0 = cx + Math.cos(t0) * orx, oy0 = cy + Math.sin(t0) * ory;
      const ox1 = cx + Math.cos(t1) * orx, oy1 = cy + Math.sin(t1) * ory;
      const ix1 = cx + Math.cos(t1) * irx, iy1 = cy + Math.sin(t1) * iry;
      s += '<path d="M' + f1(ix0) + ' ' + f1(iy0) + ' L' + f1(ox0) + ' ' + f1(oy0) +
        ' A' + orx + ' ' + ory + ' 0 0 1 ' + f1(ox1) + ' ' + f1(oy1) +
        ' L' + f1(ix1) + ' ' + f1(iy1) +
        ' A' + irx + ' ' + iry + ' 0 0 0 ' + f1(ix0) + ' ' + f1(iy0) + ' Z" fill="' + (chave ? '#e4ebf8' : (i % 2 ? '#fbfcfe' : '#eef3fb')) + '"/>' +
        '<path d="M' + f1(ox0) + ' ' + f1(oy0) + ' A' + orx + ' ' + ory + ' 0 0 1 ' + f1(ox1) + ' ' + f1(oy1) + '" fill="none" stroke="#ffffff" stroke-width="2" opacity=".85"/>';
    }
    return '<g stroke="#1c3f94" stroke-width="2.2" stroke-linejoin="round">' + s + '</g>';
  }

  function jambas() {
    let s = '<g fill="#f8faff" stroke="#1c3f94" stroke-width="2.2">';
    for (let y = 340; y < 520; y += 30) {
      s += '<rect x="76" y="' + f1(y) + '" width="24" height="30"/><rect x="540" y="' + f1(y) + '" width="24" height="30"/>';
    }
    return s + '</g>';
  }

  /* carvão aceso: pedras de brasa cheias de laranja vivo e núcleos amarelos quentes, não só contornos */
  function brasas() {
    const rnd = semente(2026);
    let pedras = '';
    const tonos = ['#ff8a1e', '#f26a12', '#ffb347', '#d9480f', '#ff9f2e'];
    for (let i = 0; i < 34; i++) {
      const x = 112 + rnd() * 416;
      const y = 318 + rnd() * 26;
      const rx = 12 + rnd() * 16, ry = 7 + rnd() * 6;
      const cor = tonos[Math.floor(rnd() * tonos.length)];
      pedras += '<ellipse cx="' + f1(x) + '" cy="' + f1(y) + '" rx="' + f1(rx) + '" ry="' + f1(ry) + '" fill="' + cor + '" opacity=".95"/>' +
        '<ellipse cx="' + f1(x - rx * .15) + '" cy="' + f1(y - ry * .2) + '" rx="' + f1(rx * .48) + '" ry="' + f1(ry * .5) + '" fill="#ffe08a" opacity=".9"/>';
    }
    return '<g class="brasa-grupo">' +
      '<ellipse cx="320" cy="328" rx="228" ry="32" fill="url(#fm-forno-brilho)"/>' +
      pedras +
      /* dois tocos de lenha tombados com brasa nas fendas */
      '<g transform="translate(124 402) rotate(-18)">' +
      '<rect x="-12" y="-44" width="24" height="88" rx="8" fill="#3b2114"/>' +
      '<path d="M-4 -36 V36 M3 -28 V40" stroke="#ff8a1e" stroke-width="3" stroke-linecap="round"/>' +
      '<rect x="6" y="-32" width="4" height="60" fill="#ffd27a" opacity=".8"/>' +
      '</g>' +
      '<g transform="translate(518 406) rotate(22)">' +
      '<rect x="-11" y="-38" width="22" height="76" rx="8" fill="#341d12"/>' +
      '<path d="M0 -30 V30" stroke="#ff8a1e" stroke-width="3" stroke-linecap="round"/>' +
      '</g>' +
      /* chamas orgânicas e finas (curvas assimétricas, pontas irregulares — nada de triângulos) */
      '<g class="labaredas">' +
      '<path class="chama chama-a" d="M108 368 C102 346 118 336 111 312 C124 322 126 336 130 324 C136 340 130 356 126 368 C120 360 116 358 108 368 Z" fill="url(#fm-brasa-nucleo)" opacity=".88"/>' +
      '<path class="chama chama-b" d="M506 364 C500 346 516 338 512 318 C522 328 524 338 528 330 C533 344 528 356 524 364 Z" fill="url(#fm-brasa-nucleo)" opacity=".82"/>' +
      '</g></g>';
  }

  /* seis lugares grandes preenchendo a boca */
  const POS = [
    { x: 206, y: 372, w: 126 }, { x: 320, y: 366, w: 126 }, { x: 434, y: 372, w: 126 },
    { x: 190, y: 464, w: 146 }, { x: 320, y: 458, w: 146 }, { x: 450, y: 464, w: 146 }
  ];

  function lugarInnerHTML(l) {
    const l0 = l || { estado: 'livre', prato: null };
    const idx = l0._idx || 0;
    const p = POS[idx];
    const sx = p.w / 200, sy = sx * 0.44;
    const svg = l0.estado === 'livre' || !l0.prato ? window.pratoVazioSVG() : window.pratoSVG(l0.prato);
    const miolo = svg.replace(/^<svg[^>]*>/, '').replace(/<\/svg>$/, '');
    const temComida = l0.estado !== 'livre' && !!l0.prato;
    const halo = l0.estado === 'meu'
      ? '<ellipse cx="' + p.x + '" cy="' + p.y + '" rx="' + f1(p.w * .55) + '" ry="' + f1(p.w * .25) + '" fill="none" stroke="#ff9a3c" stroke-width="3" opacity=".9"/>'
      : '';
    /* calor subindo só de prato com comida: ondas finas e transparentes, nunca nos pratos vazios */
    const calor = temComida
      ? '<g class="calor-prato" stroke="#ffffff" stroke-width="2.4" fill="none" stroke-linecap="round" opacity=".55">' +
        '<path d="M' + (p.x - 22) + ' ' + (p.y - 22) + ' c-7 -10 7 -16 0 -26"/>' +
        '<path d="M' + p.x + ' ' + (p.y - 26) + ' c-7 -10 7 -16 0 -26"/>' +
        '<path d="M' + (p.x + 22) + ' ' + (p.y - 22) + ' c-7 -10 7 -16 0 -26"/>' +
        '</g>'
      : '';
    return '<g class="fb-anim">' +
      '<ellipse class="fb-sombra" cx="' + (p.x + 3) + '" cy="' + (p.y + 7) + '" rx="' + f1(p.w * .5) + '" ry="' + f1(p.w * .22) + '" fill="#0c0604" opacity=".52" filter="url(#fm-b4)"/>' +
      halo +
      '<g transform="translate(' + p.x + ' ' + p.y + ') scale(' + sx.toFixed(3) + ' ' + sy.toFixed(3) + ') translate(-100 -100)">' + miolo + '</g>' +
      calor +
      '</g>';
  }

  /* a pedra da boca: onde os pratos do pedido esperam a vez e para onde voltam ao sair.
     Ficam lado a lado na frente do forno, todos à vista: grandes quando são poucos,
     mais juntos quando são seis. */
  function naPedraDe(k, n) {
    const w = Math.min(128, Math.floor(576 / n) - 8);
    return { x: 320 + (k - (n - 1) / 2) * (w + 8), y: 541 - w * .22, w: w };
  }

  function slotCompletoHTML(l, naPedra) {
    const est = l ? l.estado : 'livre';
    const i = l && l.i !== undefined ? l.i : 0;
    let estilo = '';
    if (naPedra) {
      const p = POS[i];
      const d = naPedraDe(naPedra.k, naPedra.n);
      estilo = ' style="--px:' + f1(d.x - p.x) + 'px;--py:' + f1(d.y - p.y) + 'px;--pk:' + (d.w / p.w).toFixed(3) +
        ';--ordem:' + naPedra.k + ';transform-origin:' + p.x + 'px ' + p.y + 'px"';
    }
    return '<g class="fb-lugar fb-lugar--' + est + '" data-indice="' + i + '"' + estilo + '>' +
      lugarInnerHTML(Object.assign({}, l, { _idx: i })) + '</g>';
  }

  function fornoBocaHTML(opcoes) {
    const id = (opcoes && opcoes.id) || 'fb';
    const lugares = (opcoes && opcoes.lugares) || [];
    const byIdx = [];
    lugares.forEach(function (l) { byIdx[l.i !== undefined ? l.i : byIdx.length] = l; });

    /* no acompanhamento do pedido (opcoes.pedra), os meus pratos são desenhados por último,
       na frente da pedra da boca, para nunca sumirem atrás dela */
    const naFrente = [];
    if (opcoes && opcoes.pedra) {
      for (let idx = 0; idx < 6; idx++) if (byIdx[idx] && byIdx[idx].estado === 'meu') naFrente.push(idx);
    }
    let pratosHTML = '', frenteHTML = '';
    [0, 1, 2, 3, 4, 5].forEach(function (idx) {
      const l = Object.assign({}, byIdx[idx] || { estado: 'livre', prato: null }, { i: idx });
      const k = naFrente.indexOf(idx);
      if (k >= 0) frenteHTML += slotCompletoHTML(l, { k: k, n: naFrente.length });
      else pratosHTML += slotCompletoHTML(l);
    });

    return '<svg class="forno-boca ' + (opcoes && opcoes.classe ? opcoes.classe : '') + '" viewBox="0 0 640 590" role="img" aria-label="' + FM.esc(opcoes && opcoes.aria ? opcoes.aria : '') + '" focusable="false">' +
      '<defs>' +
      '<linearGradient id="' + id + '-volume" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".6" stop-color="#f4f7fc"/><stop offset="1" stop-color="#dbe4f3"/></linearGradient>' +
      '<clipPath id="' + id + '-clip"><path d="M36 520 V336 C36 164 160 36 320 36 C480 36 604 164 604 336 V520 Z"/></clipPath>' +
      '</defs>' +
      /* chaminé de tijolo, sem fumaça desenhada */
      '<rect x="262" y="28" width="116" height="86" fill="#eef3fb" stroke="#1c3f94" stroke-width="3"/>' +
      '<g fill="none" stroke="#1c3f94" stroke-width="1.6" opacity=".45">' +
      '<path d="M262 50 H378 M262 72 H378 M262 94 H378 M294 28 V50 M340 28 V50 M280 50 V72 M326 50 V72 M294 72 V94 M340 72 V94"/></g>' +
      '<rect x="248" y="18" width="144" height="16" rx="3" fill="#ffffff" stroke="#1c3f94" stroke-width="3"/>' +
      /* cúpula de tijolo */
      '<path d="M36 520 V336 C36 164 160 36 320 36 C480 36 604 164 604 336 V520 Z" fill="url(#' + id + '-volume)"/>' +
      '<g clip-path="url(#' + id + '-clip)" fill="none" stroke="#1c3f94" stroke-width="1.5" opacity=".26">' +
      fiadas(28, 612, 60, 520, 26, 52) + '</g>' +
      '<ellipse cx="320" cy="414" rx="300" ry="190" fill="url(#fm-forno-brilho)" opacity=".28" class="reflexo-brasa"/>' +
      '<path d="M36 520 V336 C36 164 160 36 320 36 C480 36 604 164 604 336 V520 Z" fill="none" stroke="#1c3f94" stroke-width="4"/>' +
      /* boca */
      '<path d="M100 520 V340 A220 214 0 0 1 540 340 V520 Z" fill="url(#fm-forno-fundo)"/>' +
      '<path d="M96 520 L544 520 L534 340 L106 340 Z" fill="#3b2418"/>' +
      '<path d="M96 520 L544 520 L534 340 L106 340 Z" fill="url(#fm-forno-brilho)" class="brasa-respira"/>' +
      '<g stroke="#d4571a" stroke-width="1.4" opacity=".26" fill="none">' +
      '<path d="M108 384 H532 M104 428 H536 M102 476 H538 M236 340 L218 520 M320 340 V520 M404 340 L422 520"/></g>' +
      brasas() +
      '<g class="fb-pratos">' + pratosHTML + '</g>' +
      voussoirs() + jambas() +
      '<path d="M100 520 V340 A220 214 0 0 1 540 340 V520" fill="none" stroke="#122b66" stroke-width="3.5"/>' +
      '<path d="M22 516 H618 L630 566 H10 Z" fill="#fbfcfe" stroke="#1c3f94" stroke-width="3.5" stroke-linejoin="round"/>' +
      '<path d="M16 548 H624" stroke="#1c3f94" stroke-width="1.6" opacity=".4"/>' +
      (frenteHTML ? '<g class="fb-frente">' + frenteHTML + '</g>' : '') +
      '<g fill="#ff9a3c" class="faiscas">' +
      '<circle class="faisca faisca-1" cx="134" cy="350" r="2.4"/><circle class="faisca faisca-2" cx="508" cy="342" r="2.2"/>' +
      '</g>' +
      '</svg>';
  }

  /* última cena: a mesa posta com os pratos do pedido */
  function mesaPostaHTML(pedido, opcoes) {
    const meusItens = [];
    (pedido.itens || []).forEach(function (it) {
      const p = FM.pratoPorId ? FM.pratoPorId(it.pratoId) : null;
      const prato = p || PRATOS.filter(function (x) { return x.id === it.pratoId; })[0];
      if (!prato) return;
      for (let k = 0; k < it.qtd; k++) meusItens.push(prato);
    });

    /* lugares na toalha em perspectiva, para até 6 pratos: a mesa fica sempre equilibrada.
       Até três pratos, uma fileira só no meio; quatro são dois e dois; cinco, três atrás e dois na frente. */
    function lugaresNaMesa(n) {
      const fileira = function (qtd, y, w, passo) {
        const l = [];
        for (let k = 0; k < qtd; k++) l.push({ x: 320 + (k - (qtd - 1) / 2) * passo, y: y, w: w });
        return l;
      };
      if (n <= 2) return fileira(n, 300, 184, 230);
      if (n === 3) return fileira(3, 300, 152, 176);
      const atras = Math.ceil(n / 2);
      return fileira(atras, 236, 136, atras === 2 ? 200 : 154).concat(fileira(n - atras, 354, 156, n - atras === 2 ? 224 : 172));
    }
    const assentos = pedido.assentos && pedido.assentos.length ? pedido.assentos.slice().sort(function (a, b) { return a - b; }) : [];
    let pratosNaMesa = '';
    if (meusItens.length) {
      const LUGARES = lugaresNaMesa(Math.min(6, meusItens.length));
      meusItens.slice(0, 6).forEach(function (p, idx) {
        const pos = [LUGARES[idx].x, LUGARES[idx].y];
        const w = LUGARES[idx].w;
        const sy = (w / 200) * 0.48;
        const svg = pratoSVG(p).replace(/^<svg[^>]*>/, '').replace(/<\/svg>$/, '');
        /* talheres acompanham cada lugar posto */
        const tx = pos[0], ty = pos[1];
        pratosNaMesa +=
          '<g class="mesa-lugar mesa-lugar--' + idx + '">' +
            '<ellipse cx="' + tx + '" cy="' + (ty + 10) + '" rx="' + (w * .5) + '" ry="' + (w * .24) + '" fill="#102a68" opacity=".14" filter="url(#fm-b4)"/>' +
            /* garfo à esquerda */
            '<g stroke="#1c3f94" stroke-width="2.4" fill="none" stroke-linecap="round">' +
            '<path d="M' + (tx - w * .58) + ' ' + (ty - 14) + ' V' + (ty + 22) + '"/>' +
            '<path d="M' + (tx - w * .58 - 6) + ' ' + (ty - 14) + ' V' + (ty - 4) + ' M' + (tx - w * .58 + 6) + ' ' + (ty - 14) + ' V' + (ty - 4) + ' M' + (tx - w * .58 - 6) + ' ' + (ty - 5) + ' H' + (tx - w * .58 + 6) + '"/>' +
            '</g>' +
            /* faca à direita */
            '<path d="M' + (tx + w * .58) + ' ' + (ty - 16) + ' V' + (ty + 22) + ' M' + (tx + w * .58 - 6) + ' ' + (ty - 16) + ' Q' + (tx + w * .58 + 4) + ' ' + (ty - 14) + ' ' + (tx + w * .58) + ' ' + (ty + 2) + '" stroke="#1c3f94" stroke-width="2.4" fill="none" stroke-linecap="round"/>' +
            '<g transform="translate(' + tx + ' ' + ty + ') scale(' + (w / 200).toFixed(3) + ' ' + sy.toFixed(3) + ') translate(-100 -100)">' + svg + '</g>' +
            /* guardanapo dobrado ao lado de cima */
            '<rect x="' + (tx - 24) + '" y="' + (ty - w * .31) + '" width="48" height="14" rx="2" fill="#f3f6fb" stroke="#1c3f94" stroke-width="1.6" transform="rotate(-6 ' + tx + ' ' + (ty - w * .3) + ')"/>' +
          '</g>';
      });
    }

    return '<svg class="mesa-svg" viewBox="0 0 640 540" role="img" aria-label="' + FM.esc(opcoes && opcoes.aria ? opcoes.aria : FM.t('app_cena_3')) + '" focusable="false">' +
      /* parede limpa de ágata e piso */
      '<rect x="0" y="0" width="640" height="540" fill="#f3f6fb"/>' +
      '<path d="M0 430 H640" stroke="#1c3f94" stroke-width="2" opacity=".3"/>' +
      /* topo da mesa com toalha branca de ágata e bordado de cobalto */
      '<path d="M60 140 L580 140 L634 446 L6 446 Z" fill="#ffffff" stroke="#1c3f94" stroke-width="4" stroke-linejoin="round"/>' +
      '<path d="M66 156 L574 156 L622 428 L18 428 Z" fill="none" stroke="#1c3f94" stroke-width="2" stroke-dasharray="7 7" opacity=".55"/>' +
      /* saia da toalha caindo */
      '<path d="M6 446 L634 446 L614 486 L26 486 Z" fill="#e7eefb" stroke="#1c3f94" stroke-width="3.5" stroke-linejoin="round"/>' +
      '<g stroke="#1c3f94" stroke-width="1.6" opacity=".35">' +
      '<path d="M90 446 L94 484 M190 446 L192 485 M290 446 L290 486 M390 446 L388 486 M490 446 L486 485 M580 446 L574 484"/></g>' +
      /* pé da mesa */
      '<rect x="110" y="486" width="28" height="34" fill="#dbe4f3" stroke="#1c3f94" stroke-width="3"/>' +
      '<rect x="502" y="486" width="28" height="34" fill="#dbe4f3" stroke="#1c3f94" stroke-width="3"/>' +
      /* jarra de água e copos no fundo */
      '<g stroke="#1c3f94" stroke-width="2.4" fill="#f7faff">' +
      '<path d="M298 84 L342 84 L350 130 L290 130 Z"/>' +
      '<path d="M342 92 C358 92 358 116 346 118" fill="none"/>' +
      '<path d="M292 106 H348" stroke="#5a78c4" stroke-width="2"/>' +
      '</g>' +
      '<g stroke="#1c3f94" stroke-width="2.2" fill="#ffffff">' +
      '<path d="M248 100 L266 100 L264 128 L250 128 Z"/><path d="M376 100 L394 100 L392 128 L378 128 Z"/>' +
      '</g>' +
      pratosNaMesa +
      '</svg>';
  }

  function pratosParaFornada(ts, estado, meusPratos, meusIndices) {
    const h = hash(String(ts));
    const ordem = PRATOS.map(function (p, i) { return { p: p, k: hash(ts + ':' + i) }; })
      .sort(function (a, b) { return a.k - b.k; })
      .map(function (x) { return x.p; });
    const meusSet = new Set(meusIndices || []);
    let posOutro = 0, posMeu = 0;
    return estado.assentos.map(function (a) {
      if (a.estado === 'meu' || meusSet.has(a.i)) {
        const meu = (meusPratos && meusPratos[posMeu]) || PRATOS[(h + posMeu) % PRATOS.length];
        posMeu++;
        return { i: a.i, estado: 'meu', prato: meu };
      }
      if (a.estado === 'outro') {
        const prato = ordem[(h % 7) + posOutro] || ordem[posOutro % PRATOS.length];
        posOutro++;
        return { i: a.i, estado: 'outro', prato: prato };
      }
      return { i: a.i, estado: 'livre', prato: null };
    });
  }

  window.fornoBocaHTML = fornoBocaHTML;
  window.mesaPostaHTML = mesaPostaHTML;
  window.lugarFornoInner = lugarInnerHTML;
  window.pratosParaFornada = pratosParaFornada;
})();
