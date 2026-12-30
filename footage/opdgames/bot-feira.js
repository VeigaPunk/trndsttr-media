// Plays a match of Feira Furiosa with two thumbs: left moves, right aims and fires, and the super button. For ../opdcode/play.js.
// VENDOR (a name or its number), MODE (crate or storm), ARENA (0-2), GAME_LANG (pt or en), MENU (seconds on the menu first).
const think = () => {
  const w = window.__ff && window.__ff.state.world, me = w && w.player;
  if (!w || window.__ff.state.name !== "playing") return { state: window.__ff && window.__ff.state.name, over: w && w.over };
  if (!me.alive) return { state: "playing", dead: true };
  const foes = w.units.filter(u => u.alive && u !== me && (w.mode === "crate" ? u.team !== me.team : true) && !u.hidden);
  const far = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
  const near = foes.sort((a, b) => far(a, me) - far(b, me))[0];
  const range = (me.v.attack.range || me.v.attack.reach || 6);
  let goal = { x: 0, z: 0 };
  if (w.mode === "crate" && w.crate) {
    const c = w.crate.carrier, drop = w.arena.drops[me.team];
    const who = c && typeof c === "object" ? c : w.units.find(u => u.id === c) || (c && w.units.find(u => u.carrier));
    if (me.carrier || who === me) goal = drop;
    else if (who) goal = who.team === me.team && near ? near : who;
    else goal = w.crate;
  } else if (near) {
    const out = w.storm && Math.hypot(me.x, me.z) > (w.storm.r || w.storm.radius || 99) - 2.5;
    goal = out ? { x: 0, z: 0 } : near;
    if (!out && far(near, me) < range * 0.6) goal = { x: me.x * 2 - near.x, z: me.z * 2 - near.z };
  }
  // The way there on a grid, around walls and stalls.
  const W = w.arena.halfW, D = w.arena.halfD, step = 1, cols = 2 * W + 1, rows = 2 * D + 1, r = (me.radius || 0.7) + 0.15;
  const solid = [...w.arena.walls, ...w.stalls.filter(s => s.alive)];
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
  const to = next === undefined ? goal : { x: next % cols - W, z: Math.floor(next / cols) - D };
  let mx = to.x - me.x, mz = to.z - me.z; const m = Math.hypot(mx, mz) || 1; mx /= m; mz /= m;
  if (far(goal, me) < 0.5) { mx = Math.cos(w.time * 2) * 0.5; mz = Math.sin(w.time * 2) * 0.5; }
  const hit = near && far(near, me) < range * 1.02;
  return { state: "playing", x: +me.x.toFixed(1), z: +me.z.toFixed(1), near: near && [+near.x.toFixed(1), +near.z.toFixed(1)], in: [w.input.mx, w.input.mz].map(v => +(v || 0).toFixed(2)), go: [goal.x, goal.z].map(v => +v.toFixed(1)), mx, mz, ax: hit ? (near.x - me.x) / far(near, me) : 0, az: hit ? (near.z - me.z) / far(near, me) : 0, hit: !!hit, sup: me.superCharge >= 100 && near && far(near, me) < range * 0.95, time: w.time, score: w.score, over: w.over, hp: me.hp, kills: me.kills };
};
module.exports = async g => {
  const s = g.state, page = g.page;
  const click = q => page.evaluate(q => { const e = typeof q === "string" && document.querySelector(q); if (e) e.click(); return !!e; }, q);
  if (!s.begun) {
    if (!(await page.evaluate(() => !!window.__ff))) return;
    s.menu ??= g.frame;
    if (g.frame === s.menu && process.env.GAME_LANG) await click(`[data-lang="${process.env.GAME_LANG}"]`);
    if (g.frame < s.menu + g.fps * +(process.env.MENU || 0.2)) return;
    if (!s.setup) { await click("#btn-play"); s.setup = g.frame; return; }
    if (g.frame === s.setup + 4) await page.evaluate(({ v, mode, arena }) => {
      const strip = [...document.querySelectorAll("#vendor-strip > *")];
      const pick = strip.find(e => e.dataset.vendor === v || e.dataset.id === v) || strip[+v || 0];
      if (pick) pick.click();
      const m = document.querySelector(`[data-mode="${mode}"]`); if (m) m.click();
      const a = document.querySelector(`[data-arena="${arena}"]`); if (a) a.click();
    }, { v: process.env.VENDOR || "0", mode: process.env.MODE || "crate", arena: process.env.ARENA || "0" });
    // With time to spare on that screen, it shows one vendor after the other.
    if (process.env.SETUP && (g.frame - s.setup) % g.fps === 0) await page.evaluate(n => { const all = document.querySelectorAll("#vendor-strip > *"); all[n % all.length].click(); }, (g.frame - s.setup) / g.fps);
    if (g.frame > s.setup + 6 + g.fps * +(process.env.SETUP || 0.1)) { await click("#btn-fight"); s.begun = g.frame; }
    return;
  }
  const look = await page.evaluate(think);
  if (g.frame % (g.fps * +(process.env.TELL || 5)) === 0) console.log(JSON.stringify(look));
  // Two thumbs. Touches sent through the browser drop the left one when the right one lets go, so the pads get their own events.
  const { width: w, height: h } = page.viewportSize(), L = [w * 0.24, h * 0.78], R = [w * 0.74, h * 0.78], todo = [];
  const pad = (side, type, x, y) => todo.push([side, type, x, y]);
  if (look.state !== "playing" || look.dead) {
    if (s.down) pad("L", "pointerup", ...L); if (s.aim) pad("R", "pointerup", ...R);
    s.down = s.aim = false;
  } else {
    s.m ??= [0, 0]; s.m = [s.m[0] + (look.mx - s.m[0]) * 0.35, s.m[1] + (look.mz - s.m[1]) * 0.35];
    if (!s.down) { pad("L", "pointerdown", ...L); s.down = true; }
    pad("L", "pointermove", L[0] + s.m[0] * 50, L[1] + s.m[1] * 50);
    if (look.hit && !s.aim) { pad("R", "pointerdown", ...R); s.aim = true; s.shot = g.frame; }
    if (s.aim) pad("R", "pointermove", R[0] + look.ax * 48, R[1] + look.az * 48);
    if (s.aim && (!look.hit || g.frame - s.shot > 9)) { pad("R", "pointerup", ...R); s.aim = false; }  // let go, and press again for the next shot
  }
  if (todo.length) await page.evaluate(todo => { for (const [side, type, x, y] of todo) document.getElementById("zone" + side).dispatchEvent(new PointerEvent(type, { bubbles: true, cancelable: true, pointerId: side === "L" ? 21 : 22, pointerType: "touch", clientX: x, clientY: y })); }, todo);
  if (look.state !== "playing" || look.dead) return;
  if (look.sup && g.frame - (s.sup || -99) > 30) { s.sup = g.frame; await page.evaluate(() => { const b = document.getElementById("super-btn"); b.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true, cancelable: true })); b.dispatchEvent(new PointerEvent("pointerup", { bubbles: true })); }); }
};
