# PaperBIRB — Agent & Asset Generation Rules

## Goal
Generate clean, deterministic, valid SVG (`512x512`, `viewBox="0 0 512 512"`) bird illustrations and composable cut-paper props for **PaperBIRB** (*Paper Botanical & Illustrated Repository of Birds*) using the established stacked construction-paper aesthetic.

## Core House Style Invariants
1. **Borderless & Transparent Canonical Canvas:**
   - Every canonical species file (`birds/<slug>.svg`) MUST be a borderless, transparent `512x512` cutout with no background rectangle, no outer picture frame, and no baked-in props.
   - All canonical birds face **left** so consuming apps (such as BirdFrame) can mirror horizontally (`scale(-1, 1)`) and compose them freely onto any paper backdrop or multi-bird shadowbox collage.
2. **Stacked Construction-Paper Tactility (Never Flat Vector, Never 3D CGI):**
   - Build every bird from **5 to 9 distinct cut-paper layers** stacked back-to-front:
     1. Legs (`#24201E`, clean rounded strokes)
     2. Tail cutout (`drop-<slug>`)
     3. Main body & head silhouette (`drop-<slug>`)
     4. Clipped color-field patches (belly, breast, cap/hood, collar — clipped cleanly to `bodyclip-<slug>` with `lift-<slug>`)
     5. Wing cutout (`lift-<slug>`) + optional wing bar / feather accent
     6. Facial markings (mask, eyebrow, cheek patch, eye ring)
     7. Beak cutout + subtle top highlight facet (`lift-<slug>`)
     8. Eye cutout (`#141414`) + crisp white catchlight dot
   - Use tight cut-edge drop shadows (`drop-<slug>`, `lift-<slug>`) — never blurry neon glows, never photorealistic gradients, never fake 3D bevels.
3. **Charley Harper Silhouette Rule:**
   - Every species must be recognizable from its silhouette plus 2–3 signature field marks (crest, cocked tail, chisel bill, eye stripe, breast band).
   - Avoid pinched bezier loops or razor-thin strokes that vanish at thumbnail size.
4. **Matte Dyed-Cardstock Palette:**
   - Use warm, slightly muted archival paper tones (never pure `#FF0000`, `#000000`, or `#FFFFFF`).
   - Adjacent overlapping paper layers must maintain clear tonal contrast (~12–15%+ lightness separation) so every cut edge stays legible on both IPS displays and 6-color e-ink.
5. **Composable Props & Canonical Anchor Grid (`props/<slug>.svg`):**
   - Keep birds pure and separate props into `props/<slug>.svg` (also borderless transparent `512x512` SVGs, registered in `props.json`).
   - Every prop declares `layer` (`"back"` behind the bird or `"front"` in front of the bird), `category` (`"natural"`, `"weather"`, `"seasonal"`, or `"fun"`), `anchor` (`"crown"`, `"eye"`, `"neck"`, `"feet"`, or `"none"`), and optional `triggers` (e.g. `["cold", "snow", "fun"]`).
   - Draw all props against the canonical `songbird` anchor grid: `crown: [254, 168]`, `eye: [228, 232]`, `neck: [246, 276]`, `feet: [265, 416]`.
   - Each archetype provides default `anchors` in `scripts/build.py`, and any species in `species.json` may declare an optional `anchors` object to override specific points (so crested birds, woodpeckers, wrens, doves, and owls align accurately without duplicating prop SVGs).
6. **Composability & Validation:**
   - Every `<defs>` ID (`drop-<slug>`, `lift-<slug>`, `bodyclip-<slug>`, `prop-<slug>`) MUST be prefixed or suffixed with the unique species or prop `<slug>` so multiple SVGs can be inlined together in one DOM or shadowbox collage with zero ID collisions.
   - Keep files clean and inspectable (target 2–6 KB per species, 0.5–2 KB per prop).
   - Register every bird in `species.json` and every prop in `props.json`, then run `python3 scripts/build.py` to regenerate `birds/*.svg`, `props/*.svg`, `catalog.json`, and `preview/`.
   - **Exact BirdNET-Go / eBird Taxonomy:** Every `common_name`, `scientific_name`, and 6-letter `ebird_code` MUST match BirdNET-Go / eBird Clements taxonomy verbatim (never guess codes or use informal names; e.g., `Dark-eyed Junco` / `Junco hyemalis` / `daejun`).
   - Before adding new birds or props, read `.agent/skills/paperbirb-svg/SKILL.md` and `.agent/skills/paperbirb-svg/references/anatomy-and-palette.md`.
