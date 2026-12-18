import fs from "node:fs";
import crypto from "node:crypto";
import { pngSize, readPng, readPngPixel } from "/home/vgpnk/Projects/rosebuttonxxt/tools/png.mjs";
const base = "/home/vgpnk/Projects/ytchan/out/lunar-spellcast/assets/vfx";
const checks = [];
for (const name of ["lunar-sigil.png", "chidori-bolt.png"]) {
  const buf = fs.readFileSync(`${base}/${name}`);
  const sha256 = crypto.createHash("sha256").update(buf).digest("hex");
  const size = pngSize(buf);
  const png = readPng(buf);
  const samples = [
    [Math.floor(png.width/2), Math.floor(png.height/2)],
    [Math.floor(png.width*0.15), Math.floor(png.height*0.5)],
    [10, 10],
  ];
  const pixels = samples.map(([x,y]) => ({x, y, ...readPngPixel(buf, x, y)}));
  // alpha stats + nonzero bbox
  let minX=png.width, minY=png.height, maxX=-1, maxY=-1, nonzero=0, maxA=0;
  for (let y=0;y<png.height;y++) for (let x=0;x<png.width;x++) {
    const a = png.rgba[(y*png.width+x)*4+3];
    if (a>0) { nonzero++; if (x<minX) minX=x; if (x>maxX) maxX=x; if (y<minY) minY=y; if (y>maxY) maxY=y; if (a>maxA) maxA=a; }
  }
  checks.push({name, sha256, bytes: buf.length, width: png.width, height: png.height, mode: "RGBA8", alphaNonZeroPixels: nonzero, alphaBBox: {minX,minY,maxX,maxY}, maxAlpha: maxA, samples: pixels});
}
console.log(JSON.stringify(checks, null, 2));
