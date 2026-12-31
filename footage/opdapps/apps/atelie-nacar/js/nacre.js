/* The nacre light.
   A slow iridescent light that answers the scroll and the finger.
   It lives ONLY on the logo mark, the pearls and the pearl finish —
   CSS reads --nacre-angle, --nacre-x and --nacre-y on :root, and the
   Lacquer Bar reads NacarNacre.getPhase() for the pearl finish.
   With prefers-reduced-motion: reduce the light stands completely still. */
(function (root) {
  'use strict';

  var doc = root.document;
  var rootStyle = doc.documentElement.style;
  var mq = root.matchMedia ? root.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false, addEventListener: null };

  var state = { x: 34, y: 28, angle: 118 };
  var cur = { x: 34, y: 28 };
  var pointer = { x: 34, y: 28, active: false, lastMove: 0 };
  var scrollY = root.scrollY || 0;
  var lastScrollY = scrollY;
  var scrollAngle = 0;
  var scrollPhase = 0;
  var phase = 0;
  var listeners = [];
  var raf = null;
  var lastNotify = 0;

  function writeCSS() {
    rootStyle.setProperty('--nacre-angle', state.angle.toFixed(2) + 'deg');
    rootStyle.setProperty('--nacre-x', state.x.toFixed(1) + '%');
    rootStyle.setProperty('--nacre-y', state.y.toFixed(1) + '%');
  }

  function notify(now) {
    if (now - lastNotify < 42) return;   /* ~24 fps is plenty for wet lacquer */
    lastNotify = now;
    for (var i = 0; i < listeners.length; i++) listeners[i](phase);
  }

  function tick(now) {
    if (!raf && mq.matches) return;
    var t = now * 0.001;
    var idle = !pointer.active || (now - pointer.lastMove > 3200);

    /* target position: the finger, or a slow tide when no finger is near */
    var tx = idle ? 50 + 24 * Math.sin(t * 0.21) : pointer.x;
    var ty = idle ? 40 + 22 * Math.cos(t * 0.17) : pointer.y;
    cur.x += (tx - cur.x) * 0.06;
    cur.y += (ty - cur.y) * 0.06;

    state.x = cur.x;
    state.y = cur.y;
    state.angle = (118 + scrollAngle + t * 3.2 + (cur.x - 50) * 1.4 + 3600) % 360;
    phase = ((scrollPhase + t * 0.0085 + (cur.x - 50) * 0.0018) % 1 + 1) % 1;

    writeCSS();
    notify(now);
    if (!mq.matches) raf = root.requestAnimationFrame(tick);
    else raf = null;
  }

  function onPointer(ev) {
    if (mq.matches) return;
    if (ev.clientX == null) return;
    var w = root.innerWidth || 1, h = root.innerHeight || 1;
    pointer.x = (ev.clientX / w) * 100;
    pointer.y = (ev.clientY / h) * 100;
    pointer.active = true;
    pointer.lastMove = performance.now();
  }

  function onScroll() {
    if (mq.matches) return;
    scrollY = root.scrollY || (doc.documentElement ? doc.documentElement.scrollTop : 0) || 0;
    var d = scrollY - lastScrollY;
    lastScrollY = scrollY;
    scrollAngle += d * 0.055;
    scrollPhase += d * 0.00045;
  }

  function stop() {
    if (raf) { root.cancelAnimationFrame(raf); raf = null; }
    root.removeEventListener('pointermove', onPointer);
    root.removeEventListener('pointerdown', onPointer);
    root.removeEventListener('scroll', onScroll);
  }

  function start() {
    stop();
    if (mq.matches) {
      /* reduced motion: one calm, fixed gleam and nothing that moves */
      state.x = 34; state.y = 28; state.angle = 118;
      phase = 0;
      writeCSS();
      return;
    }
    writeCSS();
    root.addEventListener('pointermove', onPointer, { passive: true });
    root.addEventListener('pointerdown', onPointer, { passive: true });
    root.addEventListener('scroll', onScroll, { passive: true });
    if (!raf) raf = root.requestAnimationFrame(tick);
  }

  if (mq.addEventListener) mq.addEventListener('change', start);
  else if (mq.addListener) mq.addListener(start);
  start();

  root.NacarNacre = {
    getPhase: function () { return mq.matches ? 0 : phase; },
    isStill: function () { return !!mq.matches; },
    onLight: function (fn) { listeners.push(fn); }
  };
})(window);
