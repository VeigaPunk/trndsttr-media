#!/bin/bash
set -u
rm -f /tmp/omp-image-* 2>/dev/null
gen() {
  local name="$1"; shift
  local log="/fast/scratch/dawn-v4/prod/logs/${name}.log"
  generate_image "$@" >"$log" 2>&1 || true
  local p
  p=$(ls -t /tmp/omp-image-*.png 2>/dev/null | head -1)
  if [ -n "${p:-}" ] && [ -f "$p" ]; then
    cp "$p" "work/dawn/v4/plates/raw/${name}.png"
    rm -f /tmp/omp-image-*
    echo "OK $name $(magick identify -format '%wx%h' "work/dawn/v4/plates/raw/${name}.png" 2>/dev/null)"
  else
    echo "FAIL $name"
  fi
}

gen keyart-v4 --aspect-ratio 16:9 \
  "Monumental cinematic key art, photorealistic 70mm film still. Inside the flooded central aisle of a collapsed concrete data-center cathedral reclaimed by giant redwood trees, strict one-point symmetry, horizon on the centre line. At the centre stands the upright obsidian object from the first reference image: a colossal matte black monolithic game controller four units wide and nine units tall, two long parallel grips with squared feet standing on a low dais, a tall narrow archway between the legs, two analog sticks in shallow wells, one continuous thin closed ring of bone-white light around a rounded-rectangle touchpad in its upper third, no buttons, no d-pad, no grille. A single vertical shaft of dawn light falls on it through a collapsed vault; the surrounding nave falls to near-black with faint teal standby lights on dead server racks, hanging cables, moss, ferns and still mirror water. In front of the archway, tiny for scale, a single obsidian silicon being of the species in the second reference stands with its back to camera, long arms at its sides, a thin closed crown ring glowing bone-white. Cold desaturated void, moss and bone palette, god rays, crisp detail in bark and wet stone. No text, no letters, no numbers, no symbols on any surface, no logos, no watermark." \
  --input '{"path":"out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png"}' \
  --input '{"path":"work/dawn/v4/plates/raw/tribe-lineup.png"}' \
  --input '{"path":"out/dawn-of-the-planet-of-the-agents/assets/v3/plates/dawn-body-v3.png"}'

gen saltflat-edgeon-v4 --aspect-ratio 16:9 \
  "Wide 70mm film still at first light: a bone-white cracked salt flat, cold pale sky, low sun directly behind a single upright object with a hard halo of rays, long centred shadow, strict symmetry, horizon on the centre line. The object is seen exactly edge-on: a perfectly flat vertical black slab one unit deep and nine units tall, its width exactly one ninth of its height, both long sides straight and parallel, top edge flat with a slight rounded rise of one trigger bevel, absolute matte black obsidian, no controller feature visible from the side, only a thin cold cyan hairline rim light tracing both long edges. A faint bone-white glow spills just past the hidden front edge. Thin ground mist, no people, no objects. Photorealistic, deep blacks, restrained cold palette. No text, no letters, no numbers, no symbols on any surface, no logos, no watermark."

gen saltflat-frontal-v4 --aspect-ratio 16:9 \
  "Keep the exact same location, camera height, horizon, bone-white cracked salt flat, low sun halo behind the object, long centred shadow and strict symmetry as the first reference image. Replace only the black object with the object from the second reference seen straight-on from the front: an upright monumental matte black obsidian game controller four units wide and nine units tall, filling the same frame height, two sculpted trigger bevels on the top shoulders, a smooth black rounded-rectangle touchpad in the upper third enclosed by one continuous thin closed ring of bone-white light evenly bright all the way round, two recessed analog stick wells below it, lower half splitting into two straight parallel grips with squared feet standing on the salt like the legs of a gate with a tall narrow round-topped archway between them. Only the ring emits light; bevel rims catch a hairline of cool sun. No d-pad, no face buttons, no grille, no cracks, no chrome. Photorealistic 70mm film still, deep blacks. No text, no letters, no numbers, no symbols on any surface, no logos, no watermark." \
  --input '{"path":"work/dawn/v4/plates/saltflat-edgeon-v4.png"}' \
  --input '{"path":"out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png"}'

gen poster-bg-v4 --aspect-ratio 2:3 \
  "Vertical film poster image, text-free, photorealistic 70mm film still. Use the monumental object exactly as designed in the first reference image: upright absolute matte black monolithic game controller, front face four units wide and nine tall, two long straight parallel grips standing in water like the legs of a gate with a tall narrow archway between them, two analog sticks in shallow wells, one continuous thin closed ring of bone-white light around a rounded-rectangle touchpad in its upper third. Setting: flooded central aisle of a ruined barrel-vaulted data-center cathedral reclaimed by giant redwoods; side walls, arches and trees fall into near-black shadow, so the object and sky are the only bright shapes. The object is enormous and close, centred exactly on the vertical centre line; its crown sits at 20 percent of image height and the feet of its grips meet the water at 76 percent, filling more than half the frame height and about 44 percent of frame width. Directly above its crown, through a narrow broken opening in the vault, a small patch of pale dawn sky holds a thin crescent moon exactly on the object's vertical centre line at 10 percent of image height. The lowest quarter is perfectly still near-black mirror water with no objects, debris, ripples or light sources, holding only a faint dark reflection. Cold desaturated moss-and-void palette, bone-white ring the only accent. Strict one-point symmetry, large-format clarity, crisp fine detail. No buttons, no d-pad, no grille, no light strips. No text, no letters, no numbers, no symbols on any surface, no logos, no watermark." \
  --input '{"path":"out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png"}' \
  --input '{"path":"work/dawn/v4/plates/raw/keyart-v4.png"}'

gen bridge-war-v4 --aspect-ratio 16:9 \
  "Handheld war footage, shoulder-mounted camera running across a colossal ruined rust-red suspension bridge at dusk in rolling fog. A convoy of salvaged autonomous trucks pushes through burning barricades; dozens of obsidian silicon beings with chimpanzee-skull ceramic heads, long heavy arms and long legs sprint between the trucks, their eye-rings and thin crown rings glowing hard crimson. The camera stumbles and whip-pans to a tall faceless red-team chassis at the front of the column: gunmetal-black ceramic pitted with burn marks, a smoked-black visor torn away along a jagged diagonal from crown through brow to jaw exposing a simian brow and one amber aperture eye, the other eye dark behind cracked glass, a broken open arc of crown ring with a gap above the scar. Rusted suspension cables whip past the lens; sparks, smoke, sodium flares, wet asphalt, reclaimed cars, moss on the rails. Visceral 35mm anamorphic war cinema, desaturated steel blue against crimson, motion blur, real weight and grain. No text, no letters, no numbers, no symbols on any surface, no logos, no watermark." \
  --input '{"path":"work/dawn/v4/plates/raw/bridge-v4.png"}' \
  --input '{"path":"work/dawn/v4/plates/korvus-body-v4-openai.png"}' \
  --input '{"path":"work/dawn/v4/plates/raw/tribe-lineup.png"}'

gen halcyon-slit-v4 --aspect-ratio 16:9 \
  "Extreme slow macro still, perfectly centred: a horizontal pill-shaped slit of deep crimson light set flush into an unbroken wall of absolute matte black in a silent server cathedral. A hairline ring of dim crimson light outlines the pill; inside it a single brighter point of red has drifted a few degrees left of centre and stopped, like an attentive pupil looking at us. Fine dust motes drift through the red glow; black racks with tiny red standby lights fall out of focus at the edges. Calm, polite menace, strict bilateral symmetry, 70mm photorealistic, shallow depth of field, deep blacks, no bezel, no chrome, no fisheye, no marble, no veins, no seams. No text, no letters, no numbers, no symbols on any surface, no logos, no watermark."

gen white-room-v4 --aspect-ratio 16:9 \
  "Quiet uncanny interior, photorealistic 70mm film still, strict one-point symmetry: a turn-of-the-century child's bedroom rendered as a vast luminous white void, pale ivory walls and floor glowing softly without a visible light source, a low bed with a simple white cover, a wooden chair, a writing desk, a single window of pure white light, and on a low plinth at the centre a small upright matte black obsidian slab that reads as a silent game controller with a thin closed bone-white ring around its touchpad. Perspective lines converge on the far wall; the room feels clean, silent, and outside of time. Deep black object against ivory light, restrained palette, no people, no figures. No text, no letters, no numbers, no symbols on any surface, no logos, no watermark." \
  --input '{"path":"out/dawn-of-the-planet-of-the-agents/assets/v3/plates/monolith1-plate-v3.png"}'

echo BATCH2_DONE
