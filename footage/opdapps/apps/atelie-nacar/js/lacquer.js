/* The Lacquer Bar.
   Five nails in lacquer-hand.jpg. One continuous, soft matte per nail made from
   the photo's green at native photo resolution: no hard thresholds anywhere,
   a 2–3 px smooth edge, and background colour put back where the green was
   (wall beside wall, skin beside skin). Lacquer covers the whole nail through
   that matte, and the specular shine is one clean, unbroken shape. */
(function (root) {
  'use strict';

  /* Native photo crop: all five nails framed cleanly. */
  var VIEW = { x: 118, y: 32, w: 604, h: 460 };
  var ORDER = ['thumb', 'index', 'middle', 'ring', 'little'];
  var BRUSH_MS = 330;   /* cuticle to tip in a third of a second */

  function clamp01(v) { return !(v > 0) ? 0 : v > 1 ? 1 : v; }
  function smooth(a, b, x) { var t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }
  function mix(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; }

  function rgbOf(hex) {
    var h = String(hex).replace('#', '');
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }

  var prepared = typeof WeakMap === 'function' ? new WeakMap() : null;
  function prepare(lac) {
    if (prepared && prepared.has(lac)) return prepared.get(lac);
    var p = { id: lac.id, finish: lac.finish, name: lac.name, src: lac };
    if (lac.color) p.rgb = rgbOf(lac.color);
    if (lac.ramp) p.rampRgb = lac.ramp.map(rgbOf);
    if (lac.chrome) {
      p.chromeRgb = {
        lo: rgbOf(lac.chrome.lo), mid: rgbOf(lac.chrome.mid),
        hi: rgbOf(lac.chrome.hi), white: rgbOf(lac.chrome.white)
      };
      p.chromeRgb.loDark = [p.chromeRgb.lo[0] * 0.8, p.chromeRgb.lo[1] * 0.8, p.chromeRgb.lo[2] * 0.8];
    }
    if (prepared) prepared.set(lac, p);
    return p;
  }

  function rampAt(stops, t) {
    var n = stops.length - 1;
    var p = clamp01(t) * n;
    var i = Math.min(n - 1, Math.floor(p));
    return mix(stops[i], stops[i + 1], p - i);
  }

  var CH_STOPS = [0.02, 0.18, 0.34, 0.52, 0.72, 0.86, 0.99];
  function chromeEnv(p, t) {
    var c = p.chromeRgb;
    var cols = [c.mid, c.hi, c.mid, c.lo, c.loDark, c.mid, c.hi];
    t = clamp01(t);
    if (t <= CH_STOPS[0]) return cols[0];
    if (t >= CH_STOPS[CH_STOPS.length - 1]) return cols[cols.length - 1];
    for (var i = 0; i < CH_STOPS.length - 1; i++) {
      if (t <= CH_STOPS[i + 1]) {
        var f = (t - CH_STOPS[i]) / (CH_STOPS[i + 1] - CH_STOPS[i]);
        f = f * f * (3 - 2 * f);
        return mix(cols[i], cols[i + 1], f);
      }
    }
    return cols[cols.length - 1];
  }

  function clampRgb(c) {
    return [Math.max(0, Math.min(255, c[0])), Math.max(0, Math.min(255, c[1])), Math.max(0, Math.min(255, c[2]))];
  }

  /* Clean, unbroken finishes. shine (shade) is broad-smoothed illumination from the photo.
     phase turns pearl under the nacre light; lx, ly is the finger's light on pearl/chrome. */
  function paintColor(p, shade, u, v, phase, lx, ly) {
    var c, spec, out;
    if (p.finish === 'cream') {
      var d = Math.min(shade, 1.12);
      c = [p.rgb[0] * d, p.rgb[1] * d, p.rgb[2] * d];
      /* one clean shine: wide smooth shoulder, no speckles, no holes */
      spec = smooth(1.24, 1.62, shade) * 0.84;
      return clampRgb(mix(c, [255, 250, 244], spec));
    }
    if (p.finish === 'pearl') {
      var shift = Math.sin((phase || 0) * Math.PI * 2) * 0.2 + (lx || 0) * 0.1;
      var t = 0.5 + 0.32 * v + 0.14 * u + 0.38 * (shade - 1) + shift;
      c = rampAt(p.rampRgb, t);
      var cLum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2];
      var k = (Math.min(shade, 1.25) * 206) / Math.max(45, cLum);
      out = [c[0] * k, c[1] * k, c[2] * k];
      spec = smooth(1.28, 1.66, shade) * 0.84;
      return clampRgb(mix(out, [253, 252, 255], spec));
    }
    /* chrome: a mirror band along the nail that slides with the finger's light */
    var lightShift = (lx != null ? lx * 0.34 : 0);
    var env = clamp01(0.48 + 0.46 * v + 0.12 * u + lightShift);
    c = chromeEnv(p, env);
    var kc = 0.78 + 0.22 * Math.min(shade, 1.4);
    out = [c[0] * kc, c[1] * kc, c[2] * kc];
    spec = smooth(1.24, 1.62, shade) * 0.7;
    return clampRgb(mix(out, p.chromeRgb.white, spec));
  }

  function blendPixel(c, a, dr, dg, db) {
    return [dr + (c[0] - dr) * a, dg + (c[1] - dg) * a, db + (c[2] - db) * a];
  }

  function swatchCss(lac) {
    if (lac.finish === 'cream') return lac.color;
    if (lac.finish === 'pearl') return 'linear-gradient(135deg, ' + lac.ramp.join(', ') + ')';
    var c = lac.chrome;
    return 'linear-gradient(160deg, ' + c.lo + ' 0%, ' + c.hi + ' 22%, ' + c.mid + ' 46%, ' + c.lo + ' 68%, ' + c.hi + ' 90%)';
  }

  var dropUid = 0;
  function dropMarkup(lac) {
    var u = 'dlq' + (++dropUid);
    var p = prepare(lac);
    var defs = '';
    var shape = 'M31.5 5.5 C42.8 5.5 57.5 20.5 57.5 34.8 C57.5 48.6 46.2 58.5 32 58.5 C17.8 58.5 6.5 48.6 6.5 34.8 C6.5 20.5 20.2 5.5 31.5 5.5 Z';
    if (lac.finish === 'cream') {
      var rgb = p.rgb;
      var hi = clampRgb(mix(rgb, [255, 248, 242], 0.36)).map(Math.round).join(',');
      var mid = rgb.map(Math.round).join(',');
      var lo = rgb.map(function (v) { return Math.round(v * 0.58); }).join(',');
      defs += '<radialGradient id="' + u + 'b" cx="36%" cy="26%" r="76%">' +
        '<stop offset="0%" stop-color="rgb(' + hi + ')"/>' +
        '<stop offset="48%" stop-color="rgb(' + mid + ')"/>' +
        '<stop offset="100%" stop-color="rgb(' + lo + ')"/></radialGradient>';
    } else if (lac.finish === 'pearl') {
      defs += '<linearGradient id="' + u + 'b" x1="12%" y1="4%" x2="88%" y2="96%">' +
        lac.ramp.map(function (col, i) {
          return '<stop offset="' + Math.round(i / (lac.ramp.length - 1) * 100) + '%" stop-color="' + col + '"/>';
        }).join('') + '</linearGradient>';
    } else {
      var c = p.chromeRgb;
      function h(a) { return 'rgb(' + a.map(Math.round).join(',') + ')'; }
      defs += '<linearGradient id="' + u + 'b" x1="8%" y1="4%" x2="40%" y2="100%">' +
        '<stop offset="0%" stop-color="' + h(c.mid) + '"/>' +
        '<stop offset="18%" stop-color="' + h(c.hi) + '"/>' +
        '<stop offset="34%" stop-color="' + h(c.mid) + '"/>' +
        '<stop offset="52%" stop-color="' + h(c.lo) + '"/>' +
        '<stop offset="70%" stop-color="' + h(c.loDark) + '"/>' +
        '<stop offset="86%" stop-color="' + h(c.mid) + '"/>' +
        '<stop offset="100%" stop-color="' + h(c.hi) + '"/></linearGradient>';
    }
    defs += '<linearGradient id="' + u + 'r" x1="0" y1="0" x2="0.6" y2="1">' +
      '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.65"/>' +
      '<stop offset="45%" stop-color="#FFFFFF" stop-opacity="0.06"/>' +
      '<stop offset="100%" stop-color="#000000" stop-opacity="0.28"/></linearGradient>' +
      '<linearGradient id="' + u + 's" x1="0" y1="0" x2="0.4" y2="1">' +
      '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.95"/>' +
      '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.28"/></linearGradient>';

    var body = '<svg class="drop-svg" viewBox="0 0 64 64" aria-hidden="true" focusable="false">' +
      '<defs>' + defs + '</defs>' +
      '<path d="' + shape + '" fill="url(#' + u + 'b)" stroke="url(#' + u + 'r)" stroke-width="1.3"/>' +
      '<path d="M14 46.5 C21 54.5 44 55 51 44 C46.5 55.5 21 56.5 14 46.5 Z" fill="#FFFFFF" opacity="0.26"/>' +
      '<path d="M16.5 23.5 C20 15.5 28 11.4 34.6 12.2 C36 12.4 36.2 14.3 34.6 15 C28.5 16 22.5 19.5 19 25.2 C17.8 26.8 15.8 25.4 16.5 23.5 Z" fill="url(#' + u + 's)"/>' +
      '<ellipse cx="21.2" cy="30.8" rx="2.2" ry="1.4" transform="rotate(-24 21.2 30.8)" fill="#FFFFFF" opacity="0.78"/>' +
      '<circle cx="40.6" cy="48.4" r="1.5" fill="#FFFFFF" opacity="0.42"/>' +
      '</svg>';
    if (lac.finish === 'pearl') body += '<span class="drop-pearl-sheen" aria-hidden="true"></span>';
    return body;
  }

  /* ---------- smooth image processing (separable, O(n)) ---------- */

  function boxPass(src, dst, W, H, r, horiz) {
    var i, j, acc, n;
    if (horiz) {
      for (j = 0; j < H; j++) {
        var row = j * W;
        acc = 0;
        for (i = -r; i <= r; i++) acc += src[row + Math.min(W - 1, Math.max(0, i))];
        n = 2 * r + 1;
        for (i = 0; i < W; i++) {
          dst[row + i] = acc / n;
          var outI = Math.min(W - 1, Math.max(0, i - r));
          var inI = Math.min(W - 1, Math.max(0, i + r + 1));
          acc += src[row + inI] - src[row + outI];
        }
      }
    } else {
      for (i = 0; i < W; i++) {
        acc = 0;
        for (j = -r; j <= r; j++) acc += src[Math.min(H - 1, Math.max(0, j)) * W + i];
        n = 2 * r + 1;
        for (j = 0; j < H; j++) {
          dst[j * W + i] = acc / n;
          var outJ = Math.min(H - 1, Math.max(0, j - r));
          var inJ = Math.min(H - 1, Math.max(0, j + r + 1));
          acc += src[inJ * W + i] - src[outJ * W + i];
        }
      }
    }
  }

  function blur(arr, W, H, r, passes) {
    var a = Float32Array.from(arr), b = new Float32Array(W * H), i;
    var times = passes || 2;
    for (i = 0; i < times; i++) {
      boxPass(a, b, W, H, r, true);
      boxPass(b, a, W, H, r, false);
    }
    return a;
  }

  function morphSep(arr, W, H, r, isMax) {
    var tmp = new Float32Array(W * H), out = new Float32Array(W * H), i, j, k, best;
    for (j = 0; j < H; j++) {
      for (i = 0; i < W; i++) {
        best = arr[j * W + i];
        for (k = Math.max(0, i - r); k <= Math.min(W - 1, i + r); k++) {
          var v = arr[j * W + k];
          best = isMax ? (v > best ? v : best) : (v < best ? v : best);
        }
        tmp[j * W + i] = best;
      }
    }
    for (j = 0; j < H; j++) {
      for (i = 0; i < W; i++) {
        best = tmp[j * W + i];
        for (k = Math.max(0, j - r); k <= Math.min(H - 1, j + r); k++) {
          var v2 = tmp[k * W + i];
          best = isMax ? (v2 > best ? v2 : best) : (v2 < best ? v2 : best);
        }
        out[j * W + i] = best;
      }
    }
    return out;
  }

  /* ---------- full-resolution nail mattes & background restoration ---------- */

  var masterCache = null;

  function buildMaster(img) {
    if (masterCache && masterCache.src === img.src) return masterCache;

    var W = VIEW.w, H = VIEW.h, N = W * H;
    var cnv = document.createElement('canvas');
    cnv.width = W; cnv.height = H;
    var cctx = cnv.getContext('2d', { willReadFrequently: true });
    cctx.imageSmoothingEnabled = true;
    cctx.imageSmoothingQuality = 'high';
    cctx.drawImage(img, VIEW.x, VIEW.y, VIEW.w, VIEW.h, 0, 0, W, H);
    var imgData = cctx.getImageData(0, 0, W, H);
    var d = imgData.data;

    /* 1. Continuous green coverage from g - r: grey wall is ~0–4, warm skin ~-45,
       the bright highlight stripe on green is ~58 and solid screen green ~138.
       Smoothstep over a wide band -> highlight is covered 100%, zero interior holes. */
    var mRaw = new Float32Array(N);
    var i, x, y;
    for (i = 0; i < N; i++) {
      var gr = d[i * 4 + 1] - d[i * 4];
      mRaw[i] = smooth(10, 52, gr);
    }
    /* close small interior holes smoothly, then soften to a 2–3 px edge */
    var mClose = morphSep(morphSep(mRaw, W, H, 3, true), W, H, 3, false);
    var mComb = new Float32Array(N);
    for (i = 0; i < N; i++) mComb[i] = Math.max(mRaw[i], mClose[i] * mClose[i]);
    var mSmooth = blur(mComb, W, H, 1, 2);
    for (i = 0; i < N; i++) mSmooth[i] = clamp01(mSmooth[i]);

    /* label core blobs (m > 0.5) to find the five nail centres.
       Label values are zero-based indices into comps; a separate visited array
       marks membership so 0 is a valid label, and comps order never changes after. */
    var lab = new Int32Array(N), visited = new Uint8Array(N), comps = [];
    var stack = new Int32Array(N);
    for (var s = 0; s < N; s++) {
      if (visited[s] || mSmooth[s] < 0.5) continue;
      var cid = comps.length, sp = 0, sx = 0, sy = 0, area = 0;
      stack[sp++] = s; visited[s] = 1; lab[s] = cid;
      while (sp) {
        var q = stack[--sp], qx = q % W, qy = (q - qx) / W;
        area++; sx += qx; sy += qy;
        for (var dy = -1; dy <= 1; dy++) {
          var ny = qy + dy; if (ny < 0 || ny >= H) continue;
          for (var dx = -1; dx <= 1; dx++) {
            var nx = qx + dx; if (nx < 0 || nx >= W) continue;
            var nq = ny * W + nx;
            if (visited[nq] || mSmooth[nq] < 0.5) continue;
            visited[nq] = 1; lab[nq] = cid; stack[sp++] = nq;
          }
        }
      }
      comps.push({ id: cid, area: area, cx: sx / area, cy: sy / area });
    }
    var ranked = comps.slice().sort(function (a, b) { return b.area - a.area; }).slice(0, 5);
    var isTop = new Uint8Array(comps.length);
    ranked.forEach(function (c) { isTop[c.id] = 1; });
    comps = ranked.map(function (c) {
      return { origIndex: c.id, area: c.area, cx: c.cx, cy: c.cy, id: c.id };
    });

    /* Map slots: thumb..index..middle..ring..little.
       In this photo the thumb is on the right, so little is the leftmost finger. */
    var thumbIdx = 0;
    for (i = 1; i < comps.length; i++) if (comps[i].cy > comps[thumbIdx].cy) thumbIdx = i;
    var others = [];
    for (i = 0; i < comps.length; i++) if (i !== thumbIdx) others.push(comps[i]);
    others.sort(function (a, b) { return a.cx - b.cx; });
    var thumbC = comps[thumbIdx];
    var meanFingersCx = others.reduce(function (s, c) { return s + c.cx; }, 0) / Math.max(1, others.length);
    var leftToRightNames = thumbC.cx > meanFingersCx
      ? ['little', 'ring', 'middle', 'index']
      : ['index', 'middle', 'ring', 'little'];
    var byName = { thumb: thumbC };
    others.forEach(function (c, k) { byName[leftToRightNames[k]] = c; });

    /* per-slot full-size continuous fields */
    var slotMask = [], slotShade = [], slotU = [], slotV = [];
    for (var si = 0; si < 5; si++) {
      slotMask.push(new Float32Array(N));
      slotShade.push(new Float32Array(N));
      slotU.push(new Float32Array(N));
      slotV.push(new Float32Array(N));
    }
    /* map discovery index (lab value, used only when visited[i] is 1) to slot */
    var labToSlot = new Int8Array(comps.length).fill(-1);
    ORDER.forEach(function (name, slot) { labToSlot[byName[name].id] = slot; });

    for (i = 0; i < N; i++) {
      var m = mSmooth[i];
      if (m <= 0.0005) continue;
      var sl;
      if (visited[i] && isTop[lab[i]]) {
        sl = labToSlot[lab[i]];          /* core pixel: exact component -> slot */
      } else {
        /* soft edge pixel: the SAME nail as its core (nearest nail centre) */
        var bestSl = 0, bestD = Infinity;
        var xx2 = i % W, yy2 = (i - xx2) / W;
        for (var k = 0; k < 5; k++) {
          var cc = byName[ORDER[k]], ddx = xx2 - cc.cx, ddy = yy2 - cc.cy;
          var dd2 = ddx * ddx + ddy * ddy;
          if (dd2 < bestD) { bestD = dd2; bestSl = k; }
        }
        sl = bestSl;
      }
      slotMask[sl][i] = m;
    }

    /* principal axis of each nail, oriented from cuticle (v=-1) to tip (v=+1) away from hand body */
    var bodyCx = 0, bodyCy = 0, bodyN = 0;
    for (i = 0; i < N; i++) {
      var r0 = d[i * 4], g0 = d[i * 4 + 1], b0 = d[i * 4 + 2];
      if (mSmooth[i] < 0.05 && r0 - b0 > 30 && g0 - r0 < -10) { bodyCx += i % W; bodyCy += (i / W) | 0; bodyN++; }
    }
    if (bodyN) { bodyCx /= bodyN; bodyCy /= bodyN; }

    for (var s2 = 0; s2 < 5; s2++) {
      var mArr = slotMask[s2], cInfo = byName[ORDER[s2]];
      var cx = cInfo.cx, cy = cInfo.cy;
      var mxx = 0, myy = 0, mxy = 0;
      for (i = 0; i < N; i++) {
        if (mArr[i] < 0.5) continue;
        var dxp = (i % W) - cx, dyp = ((i / W) | 0) - cy;
        mxx += dxp * dxp * mArr[i]; myy += dyp * dyp * mArr[i]; mxy += dxp * dyp * mArr[i];
      }
      var theta = 0.5 * Math.atan2(2 * mxy, mxx - myy);
      var ax = Math.cos(theta), ay = Math.sin(theta);
      if (ax * (cx - bodyCx) + ay * (cy - bodyCy) < 0) { ax = -ax; ay = -ay; }
      var bx = -ay, by = ax;
      var vmin = Infinity, vmax = -Infinity, umin = Infinity, umax = -Infinity, j;
      for (i = 0; i < N; i++) {
        if (mArr[i] < 0.5) continue;
        var ex = (i % W) - cx, ey = ((i / W) | 0) - cy;
        var vr = ex * ax + ey * ay, ur = ex * bx + ey * by;
        if (vr < vmin) vmin = vr; if (vr > vmax) vmax = vr;
        if (ur < umin) umin = ur; if (ur > umax) umax = ur;
      }
      var halfV = Math.max(1, (vmax - vmin) / 2), halfU = Math.max(1, (umax - umin) / 2);
      var cv = (vmin + vmax) / 2, cu = (umin + umax) / 2;

      /* illumination: smooth the green-channel luminance with normalized box blur (broad, clean) */
      var Lm = new Float32Array(N), Wm = new Float32Array(N);
      for (i = 0; i < N; i++) {
        var mm = mArr[i];
        if (mm > 0) {
          Lm[i] = (0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2]) * mm;
          Wm[i] = mm;
        }
      }
      var bL = blur(Lm, W, H, 5, 2), bW = blur(Wm, W, H, 5, 2);
      var meanL = 0, meanM = 0;
      for (i = 0; i < N; i++) if (mArr[i] > 0.9) { meanL += bL[i]; meanM += mArr[i]; }
      meanL /= Math.max(1e-6, meanM);

      for (i = 0; i < N; i++) {
        var ex2 = (i % W) - cx, ey2 = ((i / W) | 0) - cy;
        /* fill u, v, shade EVERYWHERE in the nail's neighbourhood so bilinear
           interpolation at the soft edge never mixes in zero values */
        slotU[s2][i] = Math.max(-1.2, Math.min(1.2, (ex2 * bx + ey2 * by - cu) / halfU));
        slotV[s2][i] = Math.max(-1.2, Math.min(1.2, (ex2 * ax + ey2 * ay - cv) / halfV));
        var shadeVal = (bW[i] > 0.15 && meanL > 1) ? (bL[i] / bW[i] / meanL) : 1;
        if (!(shadeVal >= 0.55)) shadeVal = 1;
        slotShade[s2][i] = Math.max(0.55, Math.min(1.85, shadeVal));
      }
    }

    /* 2. Background restoration zone: slightly beyond the matte so green spill AND
       warm spill crumbs sitting on the grey wall get replaced by their surroundings. */
    var mTot = new Float32Array(N);
    for (i = 0; i < N; i++) {
      var mt = 0;
      for (var s3 = 0; s3 < 5; s3++) if (slotMask[s3][i] > mt) mt = slotMask[s3][i];
      mTot[i] = mt;
    }
    var dilZone = morphSep(mTot, W, H, 5, true);
    var rz = blur(dilZone, W, H, 4, 2);
    for (i = 0; i < N; i++) rz[i] = clamp01(rz[i] * 3);

    /* local clean wall (neutral grey) and clean skin (warm) colour fields outside the zone */
    var wR = new Float32Array(N), wG = new Float32Array(N), wB = new Float32Array(N), wN = new Float32Array(N);
    var sR = new Float32Array(N), sG = new Float32Array(N), sB = new Float32Array(N), sN = new Float32Array(N);
    var gWR = 0, gWG = 0, gWB = 0, gnW = 0, gSR = 0, gSG = 0, gSB = 0, gnS = 0;
    for (i = 0; i < N; i++) {
      var wgt = Math.pow(clamp01(1 - rz[i] / 0.25), 2);
      if (wgt <= 0) continue;
      var rr = d[i * 4], gg = d[i * 4 + 1], bb = d[i * 4 + 2];
      var isW = (Math.abs(gg - bb) <= 9 && rr - bb <= 15 && gg - rr <= 5 && rr >= 150);
      var isS = (rr - bb >= 30 && rr - gg >= 18 && gg - rr <= -12);
      if (isW) {
        wR[i] = rr * wgt; wG[i] = gg * wgt; wB[i] = bb * wgt; wN[i] = wgt;
        gWR += rr * wgt; gWG += gg * wgt; gWB += bb * wgt; gnW += wgt;
      }
      if (isS) {
        sR[i] = rr * wgt; sG[i] = gg * wgt; sB[i] = bb * wgt; sN[i] = wgt;
        gSR += rr * wgt; gSG += gg * wgt; gSB += bb * wgt; gnS += wgt;
      }
    }
    var bWR = blur(wR, W, H, 11, 2), bWG = blur(wG, W, H, 11, 2), bWB = blur(wB, W, H, 11, 2), bWN = blur(wN, W, H, 11, 2);
    var bSR = blur(sR, W, H, 11, 2), bSG = blur(sG, W, H, 11, 2), bSB = blur(sB, W, H, 11, 2), bSN = blur(sN, W, H, 11, 2);
    var meanWR = gnW ? gWR / gnW : 216, meanWG = gnW ? gWG / gnW : 214, meanWB = gnW ? gWB / gnW : 210;
    var meanSR = gnS ? gSR / gnS : 194, meanSG = gnS ? gSG / gnS : 148, meanSB = gnS ? gSB / gnS : 127;

    var restored = new Uint8ClampedArray(d.length);
    for (i = 0; i < N; i++) {
      var nWall = bWN[i], nSkin = bSN[i];
      var ww = (nWall + nSkin) > 1e-7 ? nWall / (nWall + nSkin) : 0.5;
      var wrC = nWall > 1e-6 ? bWR[i] / nWall : meanWR;
      var wgC = nWall > 1e-6 ? bWG[i] / nWall : meanWG;
      var wbC = nWall > 1e-6 ? bWB[i] / nWall : meanWB;
      var srC = nSkin > 1e-6 ? bSR[i] / nSkin : meanSR;
      var sgC = nSkin > 1e-6 ? bSG[i] / nSkin : meanSG;
      var sbC = nSkin > 1e-6 ? bSB[i] / nSkin : meanSB;
      var bgR = wrC * ww + srC * (1 - ww), bgG = wgC * ww + sgC * (1 - ww), bgB = wbC * ww + sbC * (1 - ww);
      var rzf = rz[i], p4 = i * 4;
      restored[p4] = d[p4] * (1 - rzf) + bgR * rzf;
      restored[p4 + 1] = d[p4 + 1] * (1 - rzf) + bgG * rzf;
      restored[p4 + 2] = d[p4 + 2] * (1 - rzf) + bgB * rzf;
      restored[p4 + 3] = 255;
    }
    cctx.putImageData(new ImageData(restored, W, H), 0, 0);

    /* crop tight boxes per slot so rendering only touches nail pixels */
    var boxes = [];
    for (var sb = 0; sb < 5; sb++) {
      var x0 = W, x1 = 0, y0 = H, y1 = 0, count = 0;
      var arrM = slotMask[sb];
      for (y = 0; y < H; y++) {
        for (x = 0; x < W; x++) {
          if (arrM[y * W + x] > 0.0005) {
            if (x < x0) x0 = x; if (x > x1) x1 = x;
            if (y < y0) y0 = y; if (y > y1) y1 = y;
            count++;
          }
        }
      }
      var bw = Math.max(1, x1 - x0 + 1), bh = Math.max(1, y1 - y0 + 1);
      var mLocal = new Float32Array(bw * bh), sLocal = new Float32Array(bw * bh), uLocal = new Float32Array(bw * bh), vLocal = new Float32Array(bw * bh);
      for (y = 0; y < bh; y++) {
        for (x = 0; x < bw; x++) {
          var srcI = (y0 + y) * W + (x0 + x), dstI = y * bw + x;
          mLocal[dstI] = arrM[srcI];
          sLocal[dstI] = slotShade[sb][srcI];
          uLocal[dstI] = slotU[sb][srcI];
          vLocal[dstI] = slotV[sb][srcI];
        }
      }
      boxes.push({ x: x0, y: y0, w: bw, h: bh, m: mLocal, s: sLocal, u: uLocal, v: vLocal, count: count });
    }

    masterCache = {
      src: img.src,
      baseCanvas: cnv,           /* photo with wall/skin restored under and around nails */
      baseData: restored,        /* restored RGBA at master resolution */
      W: W, H: H,
      boxes: boxes,
      slots: boxes.map(function (b, k) { return { cx: b.x + b.w / 2, cy: b.y + b.h / 2, x0: b.x, y0: b.y, x1: b.x + b.w, y1: b.y + b.h }; })
    };
    return masterCache;
  }

  /* Bilinear sample from a slot's local grid */
  function sampleGrid(arr, b, fx, fy) {
    var x = Math.min(b.w - 1.001, Math.max(0, fx)), y = Math.min(b.h - 1.001, Math.max(0, fy));
    var xi = x | 0, yi = y | 0, tx = x - xi, ty = y - yi;
    var i00 = yi * b.w + xi;
    var v00 = arr[i00], v10 = arr[i00 + 1], v01 = arr[i00 + b.w], v11 = arr[i00 + b.w + 1];
    var r = (v00 * (1 - tx) + v10 * tx) * (1 - ty) + (v01 * (1 - tx) + v11 * tx) * ty;
    return typeof r === 'number' && r === r ? r : 1;
  }

  function isStill() {
    return (root.NacarNacre && root.NacarNacre.isStill()) ||
      !!(root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  /* ---------- interactive bar ---------- */

  function create(mount, options) {
    options = options || {};
    var NACAR = root.NACAR, I18N = root.I18N;
    var lacquers = options.lacquers || NACAR.lacquers;
    var finishes = options.finishes || NACAR.finishes;
    var byId = {};
    lacquers.forEach(function (l) { byId[l.id] = l; });
    var defaultId = options.defaultLacquer || NACAR.defaultLacquer;
    var compact = !!options.compact;

    var state = {
      nails: (options.initial || []).length === 5 ? options.initial.slice() : [defaultId, defaultId, defaultId, defaultId, defaultId],
      selected: 0,
      finishTab: 'pearl',
      touched: !!options.touched,
      raw: false
    };
    state.finishTab = byId[state.nails[state.selected]] ? byId[state.nails[state.selected]].finish : 'pearl';

    mount.innerHTML = '';
    var bar = document.createElement('div');
    bar.className = 'bar' + (compact ? ' bar--compact' : '');
    bar.innerHTML =
      '<figure class="bar__stage">' +
        '<div class="bar__frame">' +
          '<canvas class="bar__canvas"></canvas>' +
          '<span class="bar__ring" aria-hidden="true"></span>' +
          '<span class="bar__swell" aria-hidden="true"></span>' +
        '</div>' +
      '</figure>' +
      '<div class="bar__panel"></div>';
    mount.appendChild(bar);

    var frame = bar.querySelector('.bar__frame');
    var canvas = bar.querySelector('.bar__canvas');
    var ring = bar.querySelector('.bar__ring');
    var swell = bar.querySelector('.bar__swell');
    var panel = bar.querySelector('.bar__panel');
    var ctx = canvas.getContext('2d', { willReadFrequently: true });

    var img = new Image();
    var master = null;
    var W = 0, H = 0;
    var baseScaled = null, baseScaledData = null, work = null, outImage = null;
    var sizeTimer = null, strokeTimer = null, lastLoop = 0, destroyed = false;
    var strokes = {};
    var lightPos = { x: 0, y: 0, active: false, last: 0 };
    var swellTimer = null;

    function tt(v) { return I18N ? I18N.t(v) : (typeof v === 'string' ? v : v && v.en); }
    function ui(path, vars) { return I18N ? I18N.ui(path, vars) : path; }
    function barText() { return (NACAR && NACAR.text) ? (NACAR.text[I18N ? I18N.lang : 'en'].bar) : {}; }

    function swatchesHTML(list) {
      var out = '<div class="bar__swatches">';
      list.forEach(function (l) {
        out += '<button type="button" class="swatch" data-lacquer="' + esc(l.id) + '" data-finish="' + esc(l.finish) + '" aria-pressed="false">' +
          '<span class="swatch__chip" aria-hidden="true">' + dropMarkup(l) + '</span>' +
          '<span class="swatch__name">' + esc(tt(l.name)) + '</span>' +
          '</button>';
      });
      return out + '</div>';
    }

    function buildPanel() {
      var bt = barText();
      var names = bt.nailNames || [];
      var html = '';
      if (!compact) html += '<p class="bar__hint">' + esc(bt.hint || '') + '</p>';

      html += '<div class="bar__nails" role="group" aria-label="' + esc(bt.nails || '') + '">';
      for (var i = 0; i < 5; i++) {
        html += '<button type="button" class="nailbtn" data-nail="' + i + '" aria-pressed="' + (state.selected === i) + '">' +
          '<span class="nailbtn__oval" data-oval="' + i + '" aria-hidden="true"></span>' +
          '<span class="nailbtn__name">' + esc(names[i] || '') + '</span>' +
          '</button>';
      }
      html += '</div>';

      html += '<div class="bar__finishtabs" role="group" aria-label="' + esc(bt.lacquersLabel || '') + '">';
      finishes.forEach(function (f) {
        html += '<button type="button" class="finishtab" data-finish-tab="' + esc(f.id) + '" aria-pressed="' + (state.finishTab === f.id) + '">' +
          '<span class="finishtab__label">' + esc(tt(f.label)) + '</span>' +
        '</button>';
      });
      html += '</div>';

      var curFinish = finishes.filter(function (f) { return f.id === state.finishTab; })[0] || finishes[0];
      html += '<div class="bar__swatcharea">' +
        (compact ? '' : '<p class="bar__fnote">' + esc(tt(curFinish.note)) + '</p>') +
        swatchesHTML(lacquers.filter(function (l) { return l.finish === curFinish.id; })) +
        '</div>';

      html += '<p class="bar__status" role="status"></p>';
      html += '<div class="bar__actions"></div>';
      panel.innerHTML = html;

      var actions = panel.querySelector('.bar__actions');
      function addAct(id, text) {
        var b = document.createElement('button');
        b.type = 'button'; b.className = 'btn btn--ghost btn--sm';
        b.dataset.act = id; b.textContent = text;
        actions.appendChild(b);
      }
      if (!compact) {
        addAct('repeat', bt.repeatAll || '');
        addAct('reset', bt.reset || '');
        var raw = document.createElement('button');
        raw.type = 'button'; raw.className = 'btn btn--ghost btn--sm';
        raw.dataset.act = 'raw'; raw.setAttribute('aria-pressed', String(state.raw));
        raw.textContent = bt.greenScreen || '';
        actions.appendChild(raw);
      }

      (options.actions || []).forEach(function (a) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'btn btn--sm ' + (a.kind === 'link' ? 'btn--ghost' : '');
        b.dataset.act = 'host';
        b.dataset.host = a.id || '';
        actions.appendChild(b);
      });
    }

    function esc(s) {
      return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
        return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
      });
    }

    function triggerSwell(slot) {
      if (!master || isStill()) return;
      var n = master.slots[slot];
      if (!n) return;
      var cx = (n.cx / master.W) * 100, cy = (n.cy / master.H) * 100;
      swell.style.left = cx + '%';
      swell.style.top = cy + '%';
      swell.classList.remove('is-swell');
      void swell.offsetWidth;
      swell.classList.add('is-swell');
      if (swellTimer) clearTimeout(swellTimer);
      swellTimer = setTimeout(function () { swell.classList.remove('is-swell'); }, 400);
    }

    function applyLacquerToSlots(id, slots, animate) {
      var changedAny = false;
      slots.forEach(function (slot) {
        var prev = state.nails[slot];
        state.nails[slot] = id;
        if (prev !== id) changedAny = true;
        if (animate && prev !== id && !isStill()) {
          strokes[slot] = { from: prev, to: id, start: performance.now(), dur: BRUSH_MS };
        } else {
          delete strokes[slot];
        }
      });
      state.touched = true;
      paint();
      refreshPanelState();
      announce(barText());
      changed();
      startLoop();
      if (slots.length === 1) triggerSwell(slots[0]);
    }

    function onPanelClick(e) {
      var btn = e.target.closest ? e.target.closest('button') : null;
      if (!btn || !panel.contains(btn)) return;
      var bt = barText();
      if (btn.dataset.finishTab) {
        state.finishTab = btn.dataset.finishTab;
        buildPanel();
        refreshPanelState();
        announce(bt);
        startLoop();
        return;
      }
      if (btn.dataset.nail != null) {
        state.selected = +btn.dataset.nail;
        var lac = byId[state.nails[state.selected]];
        if (lac) state.finishTab = lac.finish;
        buildPanel();
        refreshPanelState();
        placeRing();
        triggerSwell(state.selected);
        announce(bt);
        return;
      }
      if (btn.dataset.lacquer) {
        applyLacquerToSlots(btn.dataset.lacquer, [state.selected], true);
        return;
      }
      var act = btn.dataset.act;
      if (act === 'repeat') {
        applyLacquerToSlots(state.nails[state.selected], [0, 1, 2, 3, 4], true);
      } else if (act === 'reset') {
        state.nails = [defaultId, defaultId, defaultId, defaultId, defaultId];
        state.touched = false;
        state.finishTab = 'pearl';
        strokes = {};
        paint(); buildPanel(); refreshPanelState(); announce(bt);
        startLoop(); changed();
      } else if (act === 'raw') {
        state.raw = !state.raw;
        paint(); refreshPanelState(); announce(bt);
      } else if (act === 'host') {
        var hostAct = (options.actions || []).filter(function (a) { return (a.id || '') === btn.dataset.host; })[0];
        if (hostAct && hostAct.onClick) hostAct.onClick(getState());
      }
    }

    function announce(bt) {
      var status = panel.querySelector('.bar__status');
      if (!status) return;
      if (state.raw) { status.textContent = bt.rawShowing || ''; return; }
      var names = bt.nailNames || [];
      var p = byId[state.nails[state.selected]];
      if (!p) return;
      var fin = finishes.filter(function (f) { return f.id === p.finish; })[0];
      status.textContent = ui('bar.status', {
        nail: names[state.selected] || '',
        lacquer: tt(p.name),
        finish: fin ? tt(fin.label).toLowerCase() : p.finish
      });
    }

    function refreshPanelState() {
      panel.querySelectorAll('.finishtab').forEach(function (b) {
        var on = b.dataset.finishTab === state.finishTab;
        b.setAttribute('aria-pressed', String(on));
      });
      panel.querySelectorAll('.nailbtn').forEach(function (b) {
        var i = +b.dataset.nail;
        var lac = byId[state.nails[i]];
        b.setAttribute('aria-pressed', String(state.selected === i));
        b.setAttribute('aria-label', (btName(i)) + ': ' + tt(lac.name));
        var oval = b.querySelector('.nailbtn__oval');
        if (oval) oval.style.background = swatchCss(lac);
      });
      var current = state.nails[state.selected];
      panel.querySelectorAll('.swatch').forEach(function (b) {
        b.setAttribute('aria-pressed', String(b.dataset.lacquer === current));
      });
      var raw = panel.querySelector('[data-act="raw"]');
      if (raw) raw.setAttribute('aria-pressed', String(state.raw));
      (options.actions || []).forEach(function (a) {
        var b = panel.querySelector('[data-act="host"][data-host="' + (a.id || '') + '"]');
        if (!b) return;
        b.textContent = typeof a.label === 'function' ? a.label() : a.label;
        if (a.disabled) b.disabled = !!a.disabled(getState());
      });
    }

    function btName(i) {
      var names = barText().nailNames || [];
      return names[i] || '';
    }

    /* ----- rendering ----- */

    function resize() {
      if (!master) return;
      var cssW = frame.clientWidth;
      if (cssW < 20) return;
      var dpr = Math.min(root.devicePixelRatio || 1, 2.5);
      /* render up to 1.5x master width so 3x zoom stays smooth */
      var w = Math.min(906, Math.round(cssW * dpr));
      w = Math.max(VIEW.w, w);
      var h = Math.round(w * master.H / master.W);
      if (w === W && h === H && baseScaledData) return;
      W = w; H = h;
      canvas.width = W; canvas.height = H;

      baseScaled = document.createElement('canvas');
      baseScaled.width = W; baseScaled.height = H;
      var bctx = baseScaled.getContext('2d', { willReadFrequently: true });
      bctx.imageSmoothingEnabled = true;
      bctx.imageSmoothingQuality = 'high';
      bctx.drawImage(master.baseCanvas, 0, 0, master.W, master.H, 0, 0, W, H);
      baseScaledData = bctx.getImageData(0, 0, W, H).data;
      work = new Uint8ClampedArray(baseScaledData);
      outImage = new ImageData(work, W, H);
      strokes = {};
      paint();
      refreshPanelState();
      if (master) announce(barText());
    }

    function paintNailAt(paintData, slot, p, phase, fromP, progress) {
      var b = master.boxes[slot];
      if (!b) return;
      var sx = W / master.W, sy = H / master.H;
      var ox = b.x * sx, oy = b.y * sy, ow = b.w * sx, oh = b.h * sy;
      var xStart = Math.max(0, Math.floor(ox) - 1), xEnd = Math.min(W - 1, Math.ceil(ox + ow));
      var yStart = Math.max(0, Math.floor(oy) - 1), yEnd = Math.min(H - 1, Math.ceil(oy + oh));
      var lx = null, ly = null;
      if ((p.finish === 'pearl' || p.finish === 'chrome') && lightPos.active) {
        lx = lightPos.x; ly = lightPos.y;
      }
      var ph = phase || 0;
      var front = progress != null ? (-1.16 + progress * 2.32) : 10;
      for (var yy = yStart; yy <= yEnd; yy++) {
        var fy = ((yy + 0.5) - oy) / oh * b.h - 0.5;
        for (var xx = xStart; xx <= xEnd; xx++) {
          var fx = ((xx + 0.5) - ox) / ow * b.w - 0.5;
          var a = sampleGrid(b.m, b, fx, fy);
          if (a <= 0.003) continue;
          var idx = (yy * W + xx) * 4;
          var sh = sampleGrid(b.s, b, fx, fy);
          var u = sampleGrid(b.u, b, fx, fy);
          var v = sampleGrid(b.v, b, fx, fy);
          var col;
          if (progress != null) {
            var f = smooth(0, 1, clamp01((front - v) / 0.24));
            if (f <= 0) {
              col = paintColor(fromP, sh, u, v, ph, lx, ly);
            } else if (f >= 1) {
              col = paintColor(p, sh, u, v, ph, lx, ly);
            } else {
              var cF = paintColor(fromP, sh, u, v, ph, lx, ly);
              var cT = paintColor(p, sh, u, v, ph, lx, ly);
              col = mix(cF, cT, f);
            }
          } else {
            col = paintColor(p, sh, u, v, ph, lx, ly);
          }
          var out = blendPixel(col, a, work[idx], work[idx + 1], work[idx + 2]);
          paintData[idx] = out[0]; paintData[idx + 1] = out[1]; paintData[idx + 2] = out[2];
        }
      }
    }

    function renderFrame(now) {
      if (!master || !work) return;
      work.set(baseScaledData);
      var phase = root.NacarNacre ? root.NacarNacre.getPhase() : 0;
      if (state.raw) {
        ctx.putImageData(outImage, 0, 0);
        /* raw green base: draw straight from the original photo */
        ctx.drawImage(img, VIEW.x, VIEW.y, VIEW.w, VIEW.h, 0, 0, W, H);
        placeRing();
        return;
      }
      for (var i = 0; i < 5; i++) {
        var st = strokes[i];
        if (st) {
          var pr = clamp01((now - st.start) / st.dur);
          paintNailAt(work, i, prepare(byId[st.to]), phase, prepare(byId[st.from]), pr);
        } else {
          paintNailAt(work, i, prepare(byId[state.nails[i]]), phase, null, null);
        }
      }
      ctx.putImageData(outImage, 0, 0);
      placeRing();
    }

    function hasActiveStroke() {
      var now = performance.now();
      for (var s in strokes) if (Object.prototype.hasOwnProperty.call(strokes, s)) {
        if (now - strokes[s].start < strokes[s].dur) return true;
      }
      return false;
    }

    function needsLoop() {
      if (state.raw) return false;
      if (hasActiveStroke()) return true;
      if (isStill()) return false;
      if (lightPos.active && performance.now() - lightPos.last < 2200) return true;
      for (var i = 0; i < 5; i++) {
        var l = byId[state.nails[i]];
        if (l && l.finish === 'pearl') return true;
      }
      return false;
    }

    function startLoop() {
      if (destroyed || strokeTimer) return;
      strokeTimer = root.setInterval(function () {
        if (destroyed) { root.clearInterval(strokeTimer); strokeTimer = null; return; }
        if (state.raw) return;
        if (!needsLoop()) {
          strokes = {};
          renderFrame(performance.now());
          root.clearInterval(strokeTimer);
          strokeTimer = null;
          return;
        }
        if (!hasActiveStroke() && performance.now() - lastLoop < 70) return;
        lastLoop = performance.now();
        renderFrame(lastLoop);
      }, 16);
    }

    function paint() {
      if (!master || !work) return;
      renderFrame(performance.now());
      startLoop();
    }

    function placeRing() {
      var n = master && master.slots[state.selected];
      if (!n) { ring.classList.remove('is-on'); return; }
      /* fit tightly around the chosen nail with a small even margin */
      var padX = 3 / master.W, padY = 3 / master.H;
      ring.style.left = ((n.x0 / master.W) - padX) * 100 + '%';
      ring.style.top = ((n.y0 / master.H) - padY) * 100 + '%';
      ring.style.width = ((n.x1 - n.x0) / master.W + padX * 2) * 100 + '%';
      ring.style.height = ((n.y1 - n.y0) / master.H + padY * 2) * 100 + '%';
      ring.classList.add('is-on');
    }

    /* ----- touch & mouse on the hand ----- */

    function pointerToNail(ev) {
      if (!master || !W) return -1;
      var r = canvas.getBoundingClientRect();
      var x = (ev.clientX - r.left) / r.width * master.W;
      var y = (ev.clientY - r.top) / r.height * master.H;
      var best = -1, bestD = Infinity;
      for (var i = 0; i < 5; i++) {
        var n = master.slots[i];
        var inBox = x >= n.x0 - 4 && x <= n.x1 + 4 && y >= n.y0 - 4 && y <= n.y1 + 4;
        if (!inBox) continue;
        var d = Math.hypot(x - n.cx, y - n.cy);
        if (d < bestD) { bestD = d; best = i; }
      }
      if (best >= 0) return best;
      var reach = 44 * (master.W / r.width);
      bestD = Infinity;
      for (var j = 0; j < 5; j++) {
        var m = master.slots[j];
        var dj = Math.hypot(x - m.cx, y - m.cy);
        if (dj < bestD) { bestD = dj; best = j; }
      }
      return (best >= 0 && bestD <= reach * 0.55) ? best : -1;
    }

    var drag = null;

    canvas.addEventListener('pointerdown', function (ev) {
      if (!master) return;
      var slot = pointerToNail(ev);
      drag = { startX: ev.clientX, startY: ev.clientY, moved: false, slot: slot };
      if (slot >= 0) {
        state.selected = slot;
        var lac = byId[state.nails[slot]];
        if (lac && lac.finish !== state.finishTab) {
          state.finishTab = lac.finish;
          buildPanel();
        }
        refreshPanelState();
        placeRing();
        triggerSwell(slot);
        announce(barText());
      }
      if (canvas.setPointerCapture) { try { canvas.setPointerCapture(ev.pointerId); } catch (e) {} }
    });

    canvas.addEventListener('pointermove', function (ev) {
      if (drag) {
        var dx = ev.clientX - drag.startX, dy = ev.clientY - drag.startY;
        if (!drag.moved && Math.hypot(dx, dy) > 8) drag.moved = true;
      } else if (ev.pointerType !== 'mouse') return;
      var r = canvas.getBoundingClientRect();
      lightPos.x = (ev.clientX - r.left) / r.width * 2 - 1;
      lightPos.y = (ev.clientY - r.top) / r.height * 2 - 1;
      lightPos.active = true;
      lightPos.last = performance.now();
      startLoop();
    });

    canvas.addEventListener('pointerleave', function () {
      if (!drag) lightPos.active = false;
    });

    function endDrag() {
      if (drag && !drag.moved && drag.slot >= 0) triggerSwell(drag.slot);
      drag = null;
      paint();
    }
    canvas.addEventListener('pointerup', endDrag);
    canvas.addEventListener('pointercancel', endDrag);

    canvas.addEventListener('keydown', function (ev) {
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft') {
        ev.preventDefault();
        state.selected = (state.selected + (ev.key === 'ArrowRight' ? 1 : 4)) % 5;
        var lac = byId[state.nails[state.selected]];
        if (lac) state.finishTab = lac.finish;
        buildPanel();
        refreshPanelState(); placeRing(); triggerSwell(state.selected); announce(barText());
      }
    });

    function changed() {
      if (options.onChange) options.onChange(getState());
    }

    function getState() {
      return {
        nails: state.nails.slice(), selected: state.selected,
        touched: state.touched, raw: state.raw,
        look: state.touched ? state.nails.slice() : null
      };
    }

    function renderStill(target, lookIds, phase) {
      if (!master) return false;
      /* draw at native photo resolution (crisp keepsake portrait) */
      var TW = master.W, TH = master.H;
      target.width = TW; target.height = TH;
      var tctx = target.getContext('2d', { willReadFrequently: true });
      tctx.drawImage(master.baseCanvas, 0, 0);
      var imgOut = tctx.getImageData(0, 0, TW, TH);
      var data = imgOut.data;
      var savedW = W, savedH = H, savedWork = work, savedImage = outImage;
      W = TW; H = TH; work = data; outImage = imgOut;
      for (var i = 0; i < 5; i++) {
        var id = lookIds && lookIds[i] ? lookIds[i] : defaultId;
        paintNailAt(data, i, prepare(byId[id] || byId[defaultId]), phase || 0, null, null);
      }
      tctx.putImageData(imgOut, 0, 0);
      W = savedW; H = savedH; work = savedWork; outImage = savedImage;
      return true;
    }

    buildPanel();
    panel.addEventListener('click', onPanelClick);
    refreshPanelState();

    img.onload = function () {
      master = buildMaster(img);
      resize();
    };
    img.src = options.src || 'lacquer-hand.jpg';

    var ro = null;
    if (typeof ResizeObserver === 'function') {
      ro = new ResizeObserver(function () {
        if (sizeTimer) clearTimeout(sizeTimer);
        sizeTimer = setTimeout(resize, 100);
      });
      ro.observe(frame);
    } else {
      root.addEventListener('resize', function () {
        if (sizeTimer) clearTimeout(sizeTimer);
        sizeTimer = setTimeout(resize, 100);
      });
    }

    canvas.setAttribute('tabindex', '0');
    canvas.setAttribute('role', 'img');
    canvas.setAttribute('aria-label', barText().canvasLabel || '');

    return {
      refresh: function () {
        buildPanel();
        refreshPanelState();
        canvas.setAttribute('aria-label', barText().canvasLabel || '');
        if (master) announce(barText());
      },
      getState: getState,
      nailCount: function () { return master ? 5 : 0; },
      setLook: function (ids, touched) {
        state.nails = (ids && ids.length === 5) ? ids.slice() : [defaultId, defaultId, defaultId, defaultId, defaultId];
        state.touched = touched !== false;
        strokes = {};
        var lac = byId[state.nails[state.selected]];
        if (lac) state.finishTab = lac.finish;
        paint();
        buildPanel();
        refreshPanelState();
      },
      clearLook: function () {
        state.nails = [defaultId, defaultId, defaultId, defaultId, defaultId];
        state.touched = false;
        state.finishTab = 'pearl';
        state.selected = 0;
        strokes = {};
        paint();
        buildPanel();
        refreshPanelState();
      },
      renderStill: renderStill,
      ready: function () { return !!master && !!work; },
      destroy: function () {
        destroyed = true;
        if (strokeTimer) root.clearInterval(strokeTimer);
        if (swellTimer) clearTimeout(swellTimer);
        if (ro) ro.disconnect();
        if (sizeTimer) clearTimeout(sizeTimer);
      }
    };
  }

  root.NacarLacquer = {
    VIEW: VIEW, ORDER: ORDER, BRUSH_MS: BRUSH_MS,
    create: create, prepare: prepare, paintColor: paintColor,
    blendPixel: blendPixel, swatchCss: swatchCss, dropMarkup: dropMarkup, rgbOf: rgbOf
  };
})(typeof window !== 'undefined' ? window : globalThis);
