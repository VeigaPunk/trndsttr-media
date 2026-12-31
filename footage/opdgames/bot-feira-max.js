// Plays the Feira Furiosa of the max effort run with two thumbs, for ../opdcode/play.js. The first run's game has bot-feira.js.
// The game keeps its match to itself, so film a copy whose js/main.js ends with:  window.__ff = () => match;
// VENDOR (coco wok umbrella flor pipa robo), MODE (crate or last), ARENA (mercado largo rio), GAME_LANG (pt or en), MENU and SETUP (seconds there).
const think = () => {
  const m = window.__ff && window.__ff();
  if (!m) return { state: "menu" };
  const me = m.player, far = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
  if (m.over || !me.alive) return { state: m.over ? "over" : "dead", score: m.score, time: m.time };
  const near = m.entities.filter(e => e.alive && e.team !== me.team && !e.hidden).sort((a, b) => far(a, me) - far(b, me))[0];
  const range = { coco: 10, wok: 3, umbrella: 3.8, flor: 9, pipa: 10, robo: 10 }[me.vendor] || 6;
  let goal = { x: 0, z: 0 };
  if (m.crate) {
    const who = m.crate.state === "carried" && m.crate.carrier;
    if (me.carrying) goal = { x: Math.max(-2.5, Math.min(2.5, me.x)), z: m.hh - 1.9 };
    else if (who) goal = who.team === me.team && near ? near : who;
    else goal = m.crate;
  } else if (near) {
    const out = m.ring && Math.hypot(me.x, me.z) > m.ring.r - 2.5;
    goal = out ? { x: 0, z: 0 } : near;
    if (!out && far(near, me) < range * 0.55) goal = { x: me.x * 2 - near.x, z: me.z * 2 - near.z };
  }
  // The way there on a grid, around walls and stalls.
  const W = m.hw, D = m.hh, cols = 2 * W + 1, rows = 2 * D + 1, r = me.r + 0.15;
  const solid = m.props.filter(p => !p.dead && (p.type === "stall" || p.type === "wall"));
  const shut = (x, z) => Math.abs(x) > W - r || Math.abs(z) > D - r || solid.some(s => Math.abs(x - s.x) < s.w / 2 + r && Math.abs(z - s.z) < s.d / 2 + r);
  const cell = (x, z) => Math.round(z + D) * cols + Math.round(x + W), clamp = (v, m) => Math.max(-m + 1, Math.min(m - 1, v));
  const from = new Map(), queue = [cell(clamp(goal.x, W), clamp(goal.z, D))], start = cell(me.x, me.z);
  from.set(queue[0], queue[0]);
  for (let i = 0; i < queue.length && !from.has(start); i++) {
    const c = queue[i], cx = c % cols, cz = Math.floor(c / cols);
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
      const nx = cx + dx, nz = cz + dz, n = nz * cols + nx;
      if (nx < 0 || nz < 0 || nx >= cols || nz >= rows || from.has(n) || (n !== start && shut(nx - W, nz - D))) continue;
      if (dx && dz && (shut(nx - W, cz - D) || shut(cx - W, nz - D))) continue;  // no cutting corners
      from.set(n, c); queue.push(n);
    }
  }
  let next = from.get(start), hop = 0;
  while (next !== undefined && hop++ < 1 && from.get(next) !== next) next = from.get(next);
  const to = next === undefined || far(goal, me) < 1.6 ? goal : { x: next % cols - W, z: Math.floor(next / cols) - D };
  let mx = to.x - me.x, mz = to.z - me.z; const d = Math.hypot(mx, mz) || 1; mx /= d; mz /= d;
  if (far(goal, me) < 0.5) { mx = Math.cos(m.time * 2) * 0.5; mz = Math.sin(m.time * 2) * 0.5; }
  const hit = near && far(near, me) < range;
  return { state: "playing", mx, mz, hit: !!hit, ax: hit ? (near.x - me.x) / far(near, me) : 0, az: hit ? (near.z - me.z) / far(near, me) : 0, sup: me.superCharge >= 100 && !!hit, time: +m.time.toFixed(1), score: m.score, hp: Math.round(me.hp), kills: me.stats.kills, brought: me.stats.deliveries, carrying: me.carrying };
};
module.exports = async g => {
  const s = g.state, page = g.page, env = process.env;
  const click = q => page.evaluate(q => document.querySelector(q).click(), q);
  if (!s.begun) {
    if (g.frame === 0 && env.GAME_LANG) await page.evaluate(want => { if (!document.documentElement.lang.startsWith(want)) document.getElementById("btn-lang").click(); }, env.GAME_LANG);
    const menu = Math.ceil(g.fps * +(env.MENU || 0.2)), setup = menu + 12, each = Math.ceil(g.fps * +(env.SETUP || 0.2));
    if (g.frame === menu) await click("#btn-play");
    if (g.frame === menu + 4) await page.evaluate(([mode, arena]) => {
      document.querySelectorAll("#mode-list > *")[mode === "last" ? 1 : 0].click();
      document.querySelectorAll("#arena-list > *")[["mercado", "largo", "rio"].indexOf(arena)].click();
    }, [env.MODE || "crate", env.ARENA || "mercado"]);
    if (g.frame === menu + 10) await click("#btn-mode-next");
    if (g.frame === setup) await click(`[data-vendor="${env.VENDOR || "coco"}"]`);
    // With time to spare on that screen, it shows one vendor after the other.
    if (env.SETUP && g.frame > setup && (g.frame - setup) % g.fps === 0) await page.evaluate(n => { const all = document.querySelectorAll("#vendor-strip > *"); all[n % all.length].click(); }, (g.frame - setup) / g.fps);
    if (g.frame === setup + each) { await click("#btn-select-start"); s.begun = true; }
    return;
  }
  const look = await page.evaluate(think);
  if (g.frame % (g.fps * +(env.TELL || 5)) === 0) console.log(JSON.stringify(look));
  // Touches sent through the browser drop the left one when the right one lets go, so the pads get their own events.
  const { width: w, height: h } = page.viewportSize(), L = [w * 0.24, h * 0.78], R = [w * 0.74, h * 0.78], todo = [];
  const pad = (side, type, x, y) => todo.push([side, type, x, y]);
  if (look.state !== "playing") {
    if (s.down) pad("move", "pointerup", ...L);
    if (s.aim) pad("aim", "pointerup", ...R);
    s.down = s.aim = false;
  } else {
    s.m ??= [0, 0]; s.m = [s.m[0] + (look.mx - s.m[0]) * 0.35, s.m[1] + (look.mz - s.m[1]) * 0.35];
    if (!s.down) { pad("move", "pointerdown", ...L); s.down = true; }
    pad("move", "pointermove", L[0] + s.m[0] * 50, L[1] + s.m[1] * 50);
    if (look.hit && !s.aim) { pad("aim", "pointerdown", ...R); s.aim = true; }
    if (s.aim && look.hit) pad("aim", "pointermove", R[0] + look.ax * 48, R[1] + look.az * 48);
    if (s.aim && !look.hit) { pad("aim", "pointerup", ...R); s.aim = false; }
  }
  if (todo.length) await page.evaluate(todo => { for (const [side, type, x, y] of todo) document.getElementById("zone-" + side).dispatchEvent(new PointerEvent(type, { bubbles: true, cancelable: true, pointerId: side === "move" ? 21 : 22, pointerType: "touch", clientX: x, clientY: y })); }, todo);
  if (look.sup && g.frame - (s.sup ?? -99) > 30) { s.sup = g.frame; await page.evaluate(() => document.getElementById("btn-super").dispatchEvent(new PointerEvent("pointerdown", { bubbles: true, cancelable: true }))); }
};
