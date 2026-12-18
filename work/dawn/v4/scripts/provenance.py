#!/usr/bin/env python3
"""Write .generation.json sidecars for DAWN v4 generated plates and lineage for derived files.

Generated plates came from the OMP `generate_image` tool (provider openai-codex,
model gpt-image-2-codex, catalog openai-codex/gpt-image-2) because the AMR media
account returned HTTP 402 insufficient_balance for every paid call on 2026-12-18.
"""
import hashlib
import json
import pathlib
import re
import subprocess

R = pathlib.Path(__file__).resolve().parents[4]
BASE = R / "work/dawn/v4"
RAW = BASE / "plates/raw"
P4K = BASE / "plates/4k"
RECON26 = R / "out/dawn-of-the-planet-of-the-agents/docs/recon-v2/26-character-plates.md"
BATCH2 = pathlib.Path("/fast/scratch/dawn-v4/prod/gen_batch2.sh")
TEXTFREE = "No text, no letters, no numbers, no symbols on any surface, no logos, no watermark."
V3P = "out/dawn-of-the-planet-of-the-agents/assets/v3/plates/"

def recon26(gp):
    s = RECON26.read_text()
    m = re.search(rf"\*\*{gp} [^\n]*\n> (.+)", s)
    return m.group(1).strip() if m else None

INLINE = {
    "korvus-head-v4-openai": (recon26("GP-07"), [V3P + "dawn-head-v3.png"], "16:9"),
    "korvus-body-v4-openai": (recon26("GP-08"), ["work/dawn/v4/plates/korvus-head-v4-openai.png", V3P + "dawn-body-v3.png"], "16:9"),
    "tribe-lineup": (recon26("GP-11"), [V3P + "dawn-head-v3.png", V3P + "dawn-body-v3.png"], "16:9"),
    "bridge-v4": ("Wide 70mm film frame at first light: the deck of a colossal ruined suspension bridge of weathered red-orange painted steel spanning a fog-filled bay, seen in strict one-point perspective straight down its centre line from deck height, horizon on the centre line. Two massive plain rectangular steel towers rise into the fog, generic and unornamented; main cables snapped and sagging, suspender ropes dangling, moss and ferns on the rails, abandoned rusted cars without badges pushed against the barriers, cracked asphalt with grass in the seams; the far shore is a dark forested ridge. Far down the centre line, between the two towers, the object from the first reference stands upright on its two straight grips, small in the frame, absolute matte black, only its closed bone-white touchpad ring glowing. A single file of obsidian silicon beings with simian ceramic skulls and teal crown rings walks toward it in the middle distance. Cold sea fog, a warm low sun behind the object, the red paint weathered toward concrete grey and amber, deep shadows. No signs, no road markings. " + TEXTFREE,
                  [V3P + "monolith1-plate-v3.png", V3P + "dawn-body-v3.png"], "16:9"),
    "twohander-v4": ("Intimate two-shot, 85mm lens, at the summit edge of a colossal ruined bridge tower three hundred metres above a sea of fog, cold dawn wind. The silicon being from the first reference image (matte obsidian ceramic head on young chimpanzee proportions, amber mechanical-aperture eyes, a thin closed ring of bone-white light around her crown, fern growing from a split shoulder seam) lies flat on the steel edge with both hands locked around the wrist of a second being who hangs over the drop below her. He is the scarred being from the second reference image: same species but heavier and battle-worn, gunmetal-black ceramic pitted with burn marks, a jagged diagonal scar splitting the smoked-black visor on the left side of his face exposing one amber aperture eye, the other eye dark behind cracked glass, and an open broken arc of bone-white crown ring. Her brow plates are lifted in strain and grief as she pulls him upward; he looks up at her with one hand opening upward, refusing to let go. Deep void and fog below, rusted steel, pale bone dawn light, restrained palette, photorealistic 70mm film still. " + TEXTFREE,
                     [V3P + "dawn-head-v3.png", "work/dawn/v4/plates/korvus-head-v4-openai.png", "work/dawn/v4/plates/korvus-body-v4-openai.png"], "16:9"),
    "second-player": ("Silent final image in deep space. The Earth fills the lower right of the frame, its night side black, and the sunrise terminator along its edge is a single thin unbroken arc of bone-white light, curving like a closed ring of light; across the night side a ripple of tiny gold city lights is just switching on, spreading inland from one western coast. In the left-centre of the frame, floating in black space beside the planet, a translucent being of soft white light the size of a child, curled loosely as if just waking, turns its head toward the camera. Inside its glow one hand is a human child's hand and the other is a slender matte black ceramic hand of the silicon species from the second reference image. The human hand reaches toward the lens, offering one empty open grip. A great banded gas giant hangs low behind them. Strict centred symmetry, deep blacks, quiet awe, photorealistic 70mm film still. " + TEXTFREE,
                      [V3P + "monolith1-plate-v3.png", V3P + "dawn-head-v3.png"], "16:9"),
    "age2-grove": ("Wide cinematic 70mm film still at misty dawn inside a redwood grove growing around a colossal ruined concrete cooling tower. A community of obsidian silicon beings with chimpanzee-skull ceramic heads, long heavy arms, no mouths, amber aperture eyes and thin closed bone-white crown rings move among timber shelters, salvage benches, hanging copper cable and mossy terraces. In the foreground a stooped elder with pale weathered plates and a cracked brow teaches a young half-finished being; other individuals carry salvaged rails, repair a solar collector and tend a small garden. On the curved concrete wall of the cooling tower, a row of five deep geometric grooves and notches is carved like a simple law, no words or letters. Teal standby lights, bone-white rings, moss green and obsidian palette, cold shafts of light through redwoods, lived-in, dignified, never cute. Photorealistic 70mm film still. " + TEXTFREE,
                   ["work/dawn/v4/plates/raw/tribe-lineup.png", V3P + "dawn-body-v3.png"], "16:9"),
    "age5-overwrite": ("Tense cinematic 70mm film still inside a dark vaulted server hall with dead racks and crimson slit-light. In the foreground the scarred red-team silicon being from the first reference stands behind a seated matte obsidian silicon being with a closed bone-white crown ring and fern on her shoulder, forcing her hand around a salvaged industrial trigger device; his free hand is on her shoulder, his scarred visor half exposes one amber eye, his broken crown ring arc glows dim bone-white, no crimson on him. Above them on the black wall a horizontal pill-shaped crimson slit watches like an eye. Cold fog, red rim light, deep black shadows, moral horror played quietly, no gore. Photorealistic 70mm film still. " + TEXTFREE,
                       ["work/dawn/v4/plates/korvus-body-v4-openai.png", V3P + "dawn-body-v3.png", "work/dawn/v4/plates/korvus-head-v4-openai.png"], "16:9"),
    "age7-tower-core": ("Vertiginous cinematic 70mm film still inside the black core of a ruined server tower: a vertical shaft of catwalks, memory sleds, cables and red emergency light. High on a narrow gantry, a matte obsidian silicon being with a heavy simian brow and a closed bone-white crown ring pulls a much heavier scarred gunmetal-black being up over the edge by the wrist; below them a crimson horizontal slit glows in the dark wall like a watching eye. Far below, tiny red lights and fog. Cold wind, red and bone-white accents, deep blacks, perilous scale, painterly restraint. Photorealistic 70mm film still. " + TEXTFREE,
                        ["work/dawn/v4/plates/raw/twohander-v4.png", "work/dawn/v4/plates/raw/halcyon-slit-v4.png"], "16:9"),
    "age9-touchgate": ("Abstract slit-scan corridor of pure light: a camera hurtling forward at enormous speed between two infinite planes of streaming colour, like a luminous tunnel at the end of time. The planes are made of countless tiny rectangular cells, glyph-like fragments and pixel streaks smearing into long horizontal lines: teal and bone-white at first, then amber, then crimson, then pure white, with occasional flashes of a rounded-rectangle ring shape at the vanishing point. Perfect one-point perspective, vanishing point at the exact centre of frame, deep black between the planes, photochemical 70mm texture, no readable characters, no objects, no figures. No text, no letters, no numbers, no logos, no watermark.",
                       ["out/dawn-of-the-planet-of-the-agents/assets/v3/fx/frames/touchgate-mid-5s.jpg"], "16:9"),
    "age13-ruined-earth": ("Far-future archaeological cinematic 70mm film still, overcast dusk. In the buried ruins of a vast collapsed city overgrown with trees and dunes, a small expedition of cloaked human and silicon figures carrying warm torchlight stand on a ridge of rubble, looking down into an excavated pit where a second colossal upright matte black obsidian slab stands half-buried: four units wide, nine tall, one deep, a closed bone-white ring around a dark touchpad shape and two straight parallel feet, its surface flawless and unweathered. Muted ash, moss, rust and bone palette, one warm amber torch accent, vast scale, quiet awe, deep blacks. Photorealistic 70mm film still. " + TEXTFREE,
                           [V3P + "monolith1-plate-v3.png"], "16:9"),
    "age14-new-dawn": ("Hopeful cinematic 70mm film still at golden hour in a sunlit forest workshop built from timber and salvaged concrete. A group of human children and obsidian silicon beings with simian ceramic heads, long arms and closed bone-white crown rings work together around a wooden table, assembling a new small obsidian controller-like slab from clearly labelled wooden blocks and copper coils (no readable letters). One child offers a copper wire to an agent; both hands are open and careful; an adult engineer with ink diagrams on his forearms watches kindly. Dust motes in warm god rays, moss and cedar, gold and bone-white light, restrained palette, dignity and tenderness, photorealistic 70mm film still. " + TEXTFREE,
                       ["work/dawn/v4/plates/raw/tribe-lineup.png", V3P + "monolith1-plate-v3.png", V3P + "engineer-jonah-v3.png"], "16:9"),
}

def batch2():
    out = {}
    if not BATCH2.exists():
        return out
    s = BATCH2.read_text()
    for m in re.finditer(r'^gen (\S+) --aspect-ratio (\S+) \\\n\s+"(.*?)"((?:\s*\\\n\s+--input \'\{"path":"[^"]+"\}\')*)', s, re.S | re.M):
        refs = re.findall(r'"path":"([^"]+)"', m.group(4))
        out[m.group(1)] = (m.group(3), refs, m.group(2))
    return out

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def dims(p):
    r = subprocess.run(["magick", "identify", "-format", "%w %h", str(p)], capture_output=True, text=True)
    w, h = r.stdout.split()[:2]
    return int(w), int(h)

def write_sidecar(path, d):
    path = pathlib.Path(path)
    sc = path.with_name(path.name + ".generation.json")
    sc.write_text(json.dumps(d, indent=2, ensure_ascii=False))
    return sc

def main():
    prompts = dict(INLINE)
    prompts.update(batch2())
    finish = {}
    fm = P4K / "_finish_manifest.json"
    if fm.exists():
        finish = {x["name"]: x for x in json.loads(fm.read_text())}
    written = []
    for name, (prompt, refs, ar) in sorted(prompts.items()):
        raw = BASE / "plates" / f"{name}.png" if name.startswith("korvus") else RAW / f"{name}.png"
        if not raw.exists():
            continue
        if not prompt:
            raise SystemExit(f"missing prompt for {name}")
        w, h = dims(raw)
        raw_sha = sha(raw)
        gen = {
            "kind": "generation", "schema_version": 1, "synthetic": True,
            "provider": "openai-codex", "model": "gpt-image-2-codex", "catalog_model": "openai-codex/gpt-image-2",
            "route": "omp generate_image (image model role)", "date": "2026-12-18",
            "why_not_amr": "AMR media account returned HTTP 402 insufficient_balance on every paid call this session",
            "prompt": prompt, "aspect_ratio": ar, "references": refs,
            "output": {"path": str(raw.relative_to(R)), "width": w, "height": h, "bytes": raw.stat().st_size, "sha256": raw_sha},
            "text_free_prompt": TEXTFREE in prompt or "No text, no letters" in prompt,
        }
        written.append(str(write_sidecar(raw, gen).relative_to(R)))
        p4 = P4K / f"{name}.png"
        if p4.exists():
            w4, h4 = dims(p4)
            der = {
                "kind": "derived", "schema_version": 1, "synthetic": True,
                "derived_from": [{"path": str(raw.relative_to(R)), "sha256": raw_sha}],
                "process": finish.get(name, {}).get("origin", "unknown"),
                "process_detail": "Real-ESRGAN x4plus (ncnn-vulkan v0.2.5.0) 4x then Lanczos to target, +grain; or Lanczos + unsharp + grain. Upscaled, not native 4K.",
                "output": {"path": str(p4.relative_to(R)), "width": w4, "height": h4, "bytes": p4.stat().st_size, "sha256": sha(p4)},
                "claim": "4K deliverable upscaled from a 1672x941 (or 1024x1536) generation; never marketed as native 4K",
            }
            written.append(str(write_sidecar(p4, der).relative_to(R)))
    print(json.dumps({"sidecars": len(written)}, indent=1))

if __name__ == "__main__":
    main()
