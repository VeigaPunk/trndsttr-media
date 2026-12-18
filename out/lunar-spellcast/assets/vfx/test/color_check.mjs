import { parseColor } from "/home/vgpnk/Projects/rosebuttonxxt/src/color/index.js";
const colors = {
  fg: "#ffffff", fg_alt: "#f6f6f1", bg: "#070506", border: "#f07dec", shadow: "#000000",
  accent_lunar: "#f07dec", accent_cyan: "#a3f9fd", accent_amber: "#eeac79",
  accent_red: "#de566a", accent_blue: "#6e89e5"
};
const out = {};
for (const [k,v] of Object.entries(colors)) {
  const r = parseColor(v);
  out[k] = { hex: v, ok: r.ok, notation: r.ok ? r.notation : null, error: r.ok ? null : r.error };
}
console.log(JSON.stringify(out, null, 2));
