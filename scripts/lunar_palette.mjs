#!/usr/bin/env node
// Lunar palette extraction using the rosebuttonxxt PNG reader and color core.
//
//   node scripts/lunar_palette.mjs --frames DIR [--out FILE] [--max-frames N]
//
// Frames are PNGs named cue_<raw>_*.png (for example cue_923_t563s.png) or any
// *.png. For each frame the script decodes once with rosebuttonxxt's readPng,
// samples a deterministic grid in the top animation region (displayed portrait
// coordinates), converts each pixel with fromRgba8, formats it with formatAll
// (hex6/rgb/oklch/nearest-name), and validates every value with parseColor.
// Output JSON contains frame names only (no host paths).
//
// rosebuttonxxt module directory resolution (first match wins):
//   1. RB_XXT_DIR environment variable (must hold tools/png.mjs + src/color/index.js)
//   2. ../../rosebuttonxxt relative to this script (the Projects sibling checkout)
//   3. /home/vgpnk/Projects/rosebuttonxxt (fallback when run from a git worktree)
//
// Node >= 24 ESM, no third-party dependencies.

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const SCRIPT_DIR = path.dirname(fileURLToPath(import.meta.url));
const ROI = Object.freeze({ x0: 40, x1: 1040, y0: 120, y1: 620 });
const STEP = Object.freeze({ x: 60, y: 50 });
const DOMINANT_K = 8;
const ACCENT_K = 8;
const VIVID_RULE = Object.freeze({ min_chroma: 0.07, min_lightness: 0.22 });

function fail(message, code = 1) {
  console.error(`lunar_palette: ${message}`);
  process.exit(code);
}

function parseArgs(argv) {
  const args = { frames: null, out: null, maxFrames: null };
  for (let i = 0; i < argv.length; i++) {
    const flag = argv[i];
    if (flag === "--help" || flag === "-h") {
      console.log("Usage: node scripts/lunar_palette.mjs --frames DIR [--out FILE] [--max-frames N]");
      process.exit(0);
    }
    const value = argv[i + 1];
    if (flag === "--frames") {
      if (!value) fail("--frames requires a directory", 2);
      args.frames = value;
      i++;
    } else if (flag === "--out") {
      if (!value) fail("--out requires a file path", 2);
      args.out = value;
      i++;
    } else if (flag === "--max-frames") {
      if (!value) fail("--max-frames requires a positive integer", 2);
      const n = Number(value);
      if (!Number.isInteger(n) || n < 1) fail("--max-frames must be a positive integer", 2);
      args.maxFrames = n;
      i++;
    } else {
      fail(`unknown argument: ${flag}`, 2);
    }
  }
  if (!args.frames) fail("--frames DIR is required", 2);
  return args;
}

function resolveXxtDir() {
  const candidates = [];
  if (process.env.RB_XXT_DIR) candidates.push(path.resolve(process.env.RB_XXT_DIR));
  candidates.push(path.resolve(SCRIPT_DIR, "../../rosebuttonxxt"));
  candidates.push("/home/vgpnk/Projects/rosebuttonxxt");
  candidates.push(path.join(os.homedir(), "Projects/rosebuttonxxt"));
  for (const dir of candidates) {
    if (fs.existsSync(path.join(dir, "tools/png.mjs")) && fs.existsSync(path.join(dir, "src/color/index.js"))) {
      return dir;
    }
  }
  if (process.env.RB_XXT_DIR) {
    fail("RB_XXT_DIR does not contain tools/png.mjs and src/color/index.js");
  }
  fail("rosebuttonxxt not found; set RB_XXT_DIR");
}

function frameMeta(file) {
  const cueMatch = /^cue_(\d{3,4})(?:_|\.png$)/i.exec(file);
  const cue = cueMatch ? cueMatch[1] : null;
  let cueSeconds = null;
  if (cue) {
    const mm = Number(cue.slice(0, -2));
    const ss = Number(cue.slice(-2));
    if (ss < 60) cueSeconds = mm * 60 + ss;
  }
  const tMatch = /_t(\d+)s\.png$/i.exec(file);
  const tSeconds = tMatch ? Number(tMatch[1]) : null;
  return { cue, cue_seconds: cueSeconds, t_seconds: tSeconds };
}

function listFrames(dir, maxFrames) {
  let entries;
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true });
  } catch (error) {
    fail(`cannot read --frames directory: ${error.message}`);
  }
  const files = entries
    .filter((e) => e.isFile() && /\.png$/i.test(e.name))
    .map((e) => e.name);
  if (files.length === 0) fail("no PNG frames found in --frames directory");
  const decorated = files.map((file) => {
    const meta = frameMeta(file);
    const time = meta.t_seconds ?? meta.cue_seconds;
    return { file, ...meta, sort_time: time };
  });
  decorated.sort((a, b) => {
    if (a.sort_time !== null && b.sort_time !== null) {
      return a.sort_time - b.sort_time || a.file.localeCompare(b.file);
    }
    if (a.sort_time !== null) return -1;
    if (b.sort_time !== null) return 1;
    return a.file.localeCompare(b.file);
  });
  return maxFrames ? decorated.slice(0, maxFrames) : decorated;
}

function gridPoints() {
  const points = [];
  for (let y = ROI.y0; y <= ROI.y1; y += STEP.y) {
    for (let x = ROI.x0; x <= ROI.x1; x += STEP.x) points.push({ x, y });
  }
  return points;
}

function parseOklch(text) {
  const m = /^oklch\(([\d.]+) ([\d.]+) ([\d.]+|none)\)$/.exec(text);
  if (!m) return null;
  const L = Number(m[1]);
  const C = Number(m[2]);
  const h = m[3] === "none" ? null : Number(m[3]);
  const rad = h === null ? 0 : (h * Math.PI) / 180;
  return { L, C, h, a: C * Math.cos(rad), b: C * Math.sin(rad) };
}

function hueFamily(ok) {
  if (ok.C < 1e-6 || ok.h === null) return "neutral";
  const h = ok.h;
  if (h >= 310 || h < 20) return "pink/magenta";
  if (h < 35) return "red";
  if (h < 75) return "orange";
  if (h < 110) return "yellow";
  if (h < 175) return "green";
  if (h < 220) return "cyan";
  if (h < 285) return "blue";
  return "purple";
}

function countBy(list, pick) {
  const counts = new Map();
  for (const item of list) {
    const key = pick(item);
    counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  return [...counts.entries()]
    .sort((a, b) => b[1] - a[1] || String(a[0]).localeCompare(String(b[0])))
    .map(([key, count]) => ({ key, count }));
}

function dist2(p, q) {
  const dL = p.L - q.L;
  const da = p.a - q.a;
  const db = p.b - q.b;
  return dL * dL + da * da + db * db;
}

function meanPoint(points) {
  let L = 0;
  let a = 0;
  let b = 0;
  for (const p of points) {
    L += p.L;
    a += p.a;
    b += p.b;
  }
  const n = points.length;
  L /= n;
  a /= n;
  b /= n;
  const C = Math.hypot(a, b);
  let h = null;
  if (C >= 1e-6) {
    h = (Math.atan2(b, a) * 180) / Math.PI;
    if (h < 0) h += 360;
  }
  return { L, C, h, a, b };
}

// Deterministic k-means in OKLab: darkest sample seeds the first center, then
// farthest-point initialization; each cluster is represented by its medoid.
function kmeans(samples, k) {
  if (samples.length === 0) return [];
  const actualK = Math.min(k, samples.length);
  const centers = [];
  let first = 0;
  for (let i = 1; i < samples.length; i++) {
    if (samples[i].oklch_num.L < samples[first].oklch_num.L) first = i;
  }
  centers.push({ ...samples[first].oklch_num });
  const minD = samples.map((s) => dist2(s.oklch_num, centers[0]));
  while (centers.length < actualK) {
    let best = -1;
    let bestD = -1;
    for (let i = 0; i < samples.length; i++) {
      if (minD[i] > bestD) {
        bestD = minD[i];
        best = i;
      }
    }
    centers.push({ ...samples[best].oklch_num });
    for (let i = 0; i < samples.length; i++) {
      const d = dist2(samples[i].oklch_num, centers[centers.length - 1]);
      if (d < minD[i]) minD[i] = d;
    }
  }
  const assign = new Array(samples.length).fill(-1);
  for (let iter = 0; iter < 100; iter++) {
    let changed = false;
    for (let i = 0; i < samples.length; i++) {
      let best = 0;
      let bestD = Infinity;
      for (let c = 0; c < centers.length; c++) {
        const d = dist2(samples[i].oklch_num, centers[c]);
        if (d < bestD) {
          bestD = d;
          best = c;
        }
      }
      if (assign[i] !== best) {
        assign[i] = best;
        changed = true;
      }
    }
    if (!changed) break;
    for (let c = 0; c < centers.length; c++) {
      const members = [];
      for (let i = 0; i < samples.length; i++) if (assign[i] === c) members.push(samples[i].oklch_num);
      if (members.length > 0) centers[c] = meanPoint(members);
    }
  }
  const clusters = centers.map((center, c) => {
    const members = [];
    for (let i = 0; i < samples.length; i++) if (assign[i] === c) members.push(samples[i]);
    if (members.length === 0) return null;
    let medoid = members[0];
    let bestD = Infinity;
    for (const m of members) {
      const d = dist2(m.oklch_num, center);
      if (d < bestD) {
        bestD = d;
        medoid = m;
      }
    }
    const names = countBy(members, (m) => m.nearest_name).slice(0, 5).map(({ key, count }) => ({ name: key, count }));
    return {
      count: members.length,
      share: Number((members.length / samples.length).toFixed(4)),
      hex: medoid.hex,
      oklch: medoid.oklch,
      nearest_name: medoid.nearest_name,
      rgb: medoid.rgb,
      centroid_oklch: {
        L: Number(center.L.toFixed(4)),
        C: Number(center.C.toFixed(5)),
        h: center.h === null ? null : Number(center.h.toFixed(2)),
      },
      medoid: { frame: medoid.frame, cue: medoid.cue, x: medoid.x, y: medoid.y },
      top_nearest_names: names,
    };
  }).filter(Boolean);
  clusters.sort((a, b) => b.count - a.count || a.hex.localeCompare(b.hex));
  return clusters;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const xxtDir = resolveXxtDir();
  const { readPng } = await import(pathToFileURL(path.join(xxtDir, "tools/png.mjs")).href);
  const { parseColor, fromRgba8, formatAll } = await import(pathToFileURL(path.join(xxtDir, "src/color/index.js")).href);

  const frameList = listFrames(args.frames, args.maxFrames);
  const points = gridPoints();
  const samples = [];
  const frames = [];
  let parseFailures = 0;
  let hexRoundtripFailures = 0;

  for (const meta of frameList) {
    const buf = fs.readFileSync(path.join(args.frames, meta.file));
    let img;
    try {
      img = readPng(buf);
    } catch (error) {
      fail(`PNG decode failed for ${meta.file}: ${error.message}`);
    }
    const { width, height, rgba } = img;
    if (points.some((p) => p.x >= width || p.y >= height)) {
      fail(`${meta.file}: ${width}x${height} is smaller than the sampling ROI`);
    }
    const frameSamples = [];
    for (const pt of points) {
      const idx = (pt.y * width + pt.x) * 4;
      const r = rgba[idx];
      const g = rgba[idx + 1];
      const b = rgba[idx + 2];
      const a = rgba[idx + 3];
      const color = fromRgba8(r, g, b, a);
      const rows = new Map(formatAll(color).map((row) => [row.id, row]));
      const hex = rows.get("hex6")?.text ?? "";
      const rgb = rows.get("rgb")?.text ?? "";
      const oklch = rows.get("oklch")?.text ?? "";
      const nearestName = rows.get("nearest-name")?.text ?? "";
      const named = rows.get("named")?.text ?? "";

      const pHex = parseColor(hex);
      const pRgb = parseColor(rgb);
      const pOklch = parseColor(oklch);
      const pName = parseColor(nearestName);
      const ok = Boolean(
        /^#[0-9a-f]{6}$/.test(hex)
        && pHex.ok && pHex.notation === "hex6"
        && /^rgb\(\d+ \d+ \d+\)$/.test(rgb) && rgb === `rgb(${r} ${g} ${b})`
        && pRgb.ok && pRgb.notation === "rgb"
        && /^oklch\([\d.]+ [\d.]+ ([\d.]+|none)\)$/.test(oklch)
        && pOklch.ok && pOklch.notation === "oklch"
        && nearestName.length > 0 && pName.ok && pName.notation === "named"
        && (named === "" || (parseColor(named).ok && parseColor(named).notation === "named")),
      );
      let hexRoundtrip = false;
      if (pHex.ok) {
        const back = formatAll(pHex.color).find((row) => row.id === "hex6")?.text;
        hexRoundtrip = back === hex;
      }
      if (!hexRoundtrip) hexRoundtripFailures++;
      if (!ok) parseFailures++;
      const okParts = parseOklch(oklch);
      const sample = {
        frame: meta.file,
        cue: meta.cue,
        cue_seconds: meta.cue_seconds,
        x: pt.x,
        y: pt.y,
        hex,
        rgb,
        oklch,
        nearest_name: nearestName,
        parse_ok: ok && hexRoundtrip,
        oklch_num: okParts,
      };
      frameSamples.push(sample);
      samples.push(sample);
    }
    const mean = meanPoint(frameSamples.map((s) => s.oklch_num));
    frames.push({
      frame: meta.file,
      cue: meta.cue,
      cue_seconds: meta.cue_seconds,
      t_seconds: meta.t_seconds,
      width,
      height,
      sample_count: frameSamples.length,
      parse_failures: frameSamples.filter((s) => !s.parse_ok).length,
      mean_oklch: `oklch(${mean.L.toFixed(4)} ${mean.C.toFixed(5)} ${mean.h === null ? "none" : mean.h.toFixed(2)})`,
      dominant: kmeans(frameSamples, 4).map((c) => ({
        count: c.count,
        hex: c.hex,
        oklch: c.oklch,
        nearest_name: c.nearest_name,
      })),
    });
  }

  const dominant = kmeans(samples, DOMINANT_K);
  const vivid = samples.filter((s) => s.oklch_num.C >= VIVID_RULE.min_chroma && s.oklch_num.L >= VIVID_RULE.min_lightness);
  const accents = kmeans(vivid, ACCENT_K).map((c) => ({
    ...c,
    share_of_accents: c.share,
    share_of_all: Number((c.count / samples.length).toFixed(4)),
  }));
  const byFamily = (list) => countBy(list, (s) => hueFamily(s.oklch_num)).map(({ key, count }) => ({
    family: key,
    count,
    share: Number((count / list.length).toFixed(4)),
  }));
  const byName = (list, key) => countBy(list, (s) => s.nearest_name).map(({ key: name, count }) => ({
    name,
    count,
    [key]: Number((count / list.length).toFixed(4)),
  }));

  const cleanSamples = samples.map((s) => ({
    frame: s.frame,
    cue: s.cue,
    cue_seconds: s.cue_seconds,
    x: s.x,
    y: s.y,
    hex: s.hex,
    rgb: s.rgb,
    oklch: s.oklch,
    nearest_name: s.nearest_name,
    ok: s.parse_ok,
  }));

  const checks = [
    { id: "frames_nonempty", ok: frames.length > 0, detail: `${frames.length} frame(s)` },
    { id: "parse_failures_zero", ok: parseFailures === 0, detail: `${parseFailures} failure(s) in ${samples.length} samples` },
    { id: "hex6_roundtrip", ok: hexRoundtripFailures === 0, detail: `${hexRoundtripFailures} failure(s)` },
    { id: "png_reader_read_png", ok: true, detail: "rosebuttonxxt/tools/png.mjs readPng decoded every frame" },
    { id: "color_core_parse_format", ok: parseFailures === 0, detail: "rosebuttonxxt parseColor/fromRgba8/formatAll validated" },
  ];
  const ok = checks.every((c) => c.ok);

  const result = {
    kind: "lunar-palette",
    schema_version: 1,
    frames,
    palette: {
      method: "oklab-kmeans-farthest-point-medoid",
      k: DOMINANT_K,
      sample_count: samples.length,
      roi: ROI,
      step: STEP,
      dominant,
      vivid_rule: VIVID_RULE,
      vivid_sample_count: vivid.length,
      vivid_share_of_all: Number((vivid.length / samples.length).toFixed(4)),
      nearest_name_frequency: byName(samples, "share").slice(0, 15),
      hue_families: {
        all: byFamily(samples),
        vivid: byFamily(vivid),
      },
    },
    accents,
    samples: cleanSamples,
    checks,
    ok,
  };

  const json = JSON.stringify(result, null, 2) + "\n";
  if (args.out) {
    const outPath = path.resolve(args.out);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    const tmp = `${outPath}.tmp-${process.pid}`;
    fs.writeFileSync(tmp, json);
    fs.renameSync(tmp, outPath);
  }

  console.log(`frames: ${frames.length} (${frames.map((f) => f.frame).join(", ")})`);
  console.log(`samples: ${samples.length} (${points.length}/frame), parse_failures: ${parseFailures}, hex6_roundtrip_failures: ${hexRoundtripFailures}`);
  console.log("dominant palette:");
  for (const c of dominant) {
    console.log(`  ${(c.share * 100).toFixed(1)}% ${c.hex} ${c.oklch} ${c.nearest_name} (${c.count})`);
  }
  console.log(`accents (C>=${VIVID_RULE.min_chroma}, L>=${VIVID_RULE.min_lightness}; ${vivid.length}/${samples.length} samples):`);
  for (const c of accents) {
    console.log(`  ${(c.share_of_accents * 100).toFixed(1)}% of accents / ${(c.share_of_all * 100).toFixed(1)}% all ${c.hex} ${c.oklch} ${c.nearest_name} (${c.count})`);
  }
  console.log(`checks: ${checks.map((c) => `${c.id}=${c.ok ? "ok" : "FAIL"}`).join(" ")}`);
  if (args.out) console.log(`wrote: ${path.basename(path.resolve(args.out))}`);
  if (!ok) process.exitCode = 1;
}

main().catch((error) => fail(error?.stack || String(error)));
