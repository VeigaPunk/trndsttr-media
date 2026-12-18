import fs from "node:fs";
import { readPngPixel, pngSize, readPng } from "/home/vgpnk/Projects/rosebuttonxxt/tools/png.mjs";
import { parseColor, fromRgba8, formatAll } from "/home/vgpnk/Projects/rosebuttonxxt/src/color/index.js";

const manifest = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const out = { tool: "rosebuttonxxt tools/png.mjs + src/color/index.js", items: [] };

for (const item of manifest.items) {
  const buf = fs.readFileSync(item.png);
  const size = pngSize(buf);
  const w = size.width, h = size.height;
  const points = [
    ["center", Math.floor(w / 2), Math.floor(h / 2)],
    ["top_left", 0, 0],
    ["top_right", w - 1, 0],
    ["bottom_left", 0, h - 1],
    ["bottom_right", w - 1, h - 1],
  ];
  const samples = [];
  for (const [label, x, y] of points) {
    const px = readPngPixel(buf, x, y);
    const [r, g, b, a] = px.rgba;
    const color = fromRgba8(r, g, b, a);
    const all = formatAll(color);
    const row = (id) => all.find((entry) => entry.id === id);
    const hex6 = row("hex6");
    const rgb = row("rgb");
    const oklch = row("oklch");
    const nearest = row("nearest-name");
    const hexParsed = parseColor(hex6.text);
    const oklchParsed = parseColor(oklch.text);
    const nameParsed = parseColor(nearest.text);
    const hexRound = parseColor(hex6.text).ok
      ? formatAll(parseColor(hex6.text).color).find((entry) => entry.id === "hex6").text
      : null;
    samples.push({
      label, x, y, rgba: [r, g, b, a],
      hex: hex6.text, rgb: rgb.text, oklch: oklch.text, nearest_name: nearest.text,
      parse_checks: {
        hex6_ok: hexParsed.ok === true && hexParsed.notation === "hex6",
        hex6_roundtrip: hexRound === hex6.text,
        oklch_ok: oklchParsed.ok === true && oklchParsed.notation === "oklch",
        nearest_name_ok: nameParsed.ok === true,
      },
    });
  }
  // Cross-check one point (center) between readPngPixel and full readPng.
  const full = readPng(buf);
  const cx = Math.floor(w / 2), cy = Math.floor(h / 2);
  const off = (cy * w + cx) * 4;
  const fullPx = [full.rgba[off], full.rgba[off + 1], full.rgba[off + 2], full.rgba[off + 3]];
  const center = samples.find((s) => s.label === "center");
  const cross = JSON.stringify(fullPx) === JSON.stringify(center.rgba);
  out.items.push({
    name: item.name, png: item.png, width: w, height: h,
    readPngPixel_vs_readPng_center_match: cross,
    samples,
  });
}

fs.writeFileSync(process.argv[3], JSON.stringify(out, null, 2));
console.log(JSON.stringify(out.items.map((i) => ({
  name: i.name, dims: `${i.width}x${i.height}`, cross: i.readPngPixel_vs_readPng_center_match,
  checks_ok: i.samples.every((s) => Object.values(s.parse_checks).every(Boolean)),
})), null, 2));
