"""Copy a game made in the takes and let the capture read its state.   python watch.py GAME_DIR COPY expressa|nove

bot.js plays by looking at the obstacles, and play.js records the music and the effects apart. Both need a way in that
the games do not have, so a few lines go at the end of the copy's js/main.js. The sound code also gets a random source of
its own: music keeps the real clock, so with a shared one it would take numbers from the game at moments that differ from
run to run, and the recorded effects would belong to another run than the picture. The rules, the speed and the pictures
stay as the model wrote them. This fits the two games of runner.json only: each has names of its own.
"""
import re
import shutil
import sys
from pathlib import Path

NOVE = r'''
{ const init = sound.init; sound.init = function (...a) { const had = !!this.ctx, r = init.apply(this, a); if (!had && this.ctx) { if (window.__stem === "music") this.sfxBus.disconnect(); if (window.__stem === "fx") this.duckBus.disconnect(); } return r; }; }
window.__read = () => { const g = window.__game, p = g.player; return { state: g.state === "run" ? "run" : g.state, x: p.x, y: p.y, lane: p.lane, sp: g.speed, lanes: [-2.35, 0, 2.35], grounded: p.grounded, jet: g.power.jetpack > 0, dist: g.distance, score: g.score, runCoins: g.runCoins, on: Object.entries(g.power).filter(e => e[1] > 0).map(e => e[0]).join(),
  obs: g.obstacles.filter(o => !o.dead).map(o => ({ kind: o.kind, x: o.x, top: o.top, front: p.z - (o.z + o.hd), back: p.z - (o.z - o.hd) })), coins: g.coins.map(c => ({ x: c.x, a: p.z - c.z })), powers: g.powers.map(c => ({ x: c.x, a: p.z - c.z })) }; };
'''
EXPRESSA = r'''
{ const init = audio.init; audio.init = function (...a) { const had = !!this.ctx, r = init.apply(this, a); if (!had && this.ctx) { if (window.__stem === "music") this.sfxGain.disconnect(); if (window.__stem === "fx") this.musicGain.disconnect(); } return r; }; }
window.__read = () => { const p = player, K = { train: "train", low: "barrier", high: "beam", gantry: "beam", ramp: "ramp" }, S = { playing: "run", over: "over" }; const E = track.entities; return { state: S[G.state] || G.state, x: p.x, y: p.y, lane: p.targetLane, sp: G.speed, lanes: CFG.lanes, grounded: p.grounded, jet: p.jetT > 0, rampGap: 8, dist: G.distance, score: G.score, runCoins: G.runCoins ?? G.coins, on: [p.jetT > 0 && "jet", p.shieldT > 0 && "shield", p.magnetT > 0 && "magnet", p.doubleT > 0 && "double"].filter(Boolean).join(),
  obs: E.filter(e => K[e.kind]).map(e => ({ kind: K[e.kind], x: (e.kind === "high" || e.kind === "gantry") ? null : e.x, top: e.top ?? 3, front: -e.z - e.halfD, back: -e.z + e.halfD })), coins: E.filter(e => e.kind === "coin").map(e => ({ x: e.x, a: -e.z })), powers: E.filter(e => e.kind === "power").map(e => ({ x: e.x, a: -e.z })) }; };
'''


def main(source, copy, game):
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(source, copy)
    path = Path(copy) / "js/main.js"
    code = path.read_text()
    if game == "nove":
        code, found = re.subn(r"^(\s*)game = new Game\(", r"\1game = window.__game = new Game(", code, flags=re.M)
        if found != 1:
            raise SystemExit(f"{path}: `game = new Game(` found {found} times")
    path.write_text(code + (NOVE if game == "nove" else EXPRESSA))
    sound = Path(copy) / "js/audio.js"
    sound.write_text(sound.read_text().replace("Math.random()", "(window.__chance || Math.random)()"))


if __name__ == "__main__":
    main(*sys.argv[1:])
