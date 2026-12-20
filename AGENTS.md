# PaperBIRB — Agent & Asset Generation Rules

## Goal
Generate clean, deterministic, valid SVG (`512x512`, `viewBox="0 0 512 512"`) bird illustrations and composable cut-paper props for **PaperBIRB** (*Paper Botanical & Illustrated Repository of Birds*) using the established stacked construction-paper aesthetic.

## Core House Style Invariants
1. **Borderless & Transparent Canonical Canvas:**
   - Every canonical species file (`birds/<slug>.svg`) MUST be a borderless, transparent `512x512` cutout with no background rectangle, no outer picture frame, and no baked-in props.
   - All canonical birds face **left** so consuming apps (such as BirdFrame) can mirror horizontally (`scale(-1, 1)`) and compose them freely onto any paper backdrop or multi-bird shadowbox collage.
2. **Stacked Construction-Paper Tactility (Never Flat Vector, Never 3D CGI):**
   - Build every bird from **5 to 9 distinct cut-paper layers** stacked back-to-front:
     1. Legs (`#24201E` or species leg color, clean rounded strokes)
     2. Tail cutout + optional crest/ear-tufts (`drop-<slug>`)
     3. Main body & head silhouette (`drop-<slug>`)
     4. Clipped color-field patches (belly, flank, undertail, breast band/patch/streaks, hood/cap, throat, nape — clipped cleanly to `bodyclip-<slug>` with `lift-<slug>`)
     5. Facial markings (mask, eyebrow, cheek patch, eye ring)
     6. Wing cutout (`lift-<slug>`) + optional epaulet / wing bar / speckles
     7. Beak cutout + subtle top highlight facet (`lift-<slug>`)
     8. Eye cutout (`#141414` or `eye_color`) + warm-white catchlight dot (`#FAF7F0`)
   - Use tight cut-edge drop shadows (`drop-<slug>`, `lift-<slug>`) — never blurry neon glows, never per-bird `<feTurbulence>` paper grain (keep texture on backdrops only so e-ink and low-power tablets stay fast), never photorealistic gradients, and never fake 3D bevels.
3. **Charley Harper Silhouette Rule:**
   - Every species must be recognizable from its silhouette plus 2–3 signature field marks (crest, cocked tail, chisel/spear/grosbeak bill, eye stripe, breast band, epaulet).
   - Avoid pinched bezier loops or razor-thin strokes that vanish at 64×64 thumbnail size.
4. **Matte Dyed-Cardstock Palette:**
   - Use warm, slightly muted archival paper tones (never pure `#FF0000`, `#000000`, or `#FFFFFF` fills; use `#FAF7F0` for catchlights and `#181B1F`–`#25292E` for charcoal).
   - Adjacent overlapping paper layers must maintain clear tonal contrast (~12–15%+ lightness separation) so every cut edge stays legible on both IPS displays and 6-color e-ink.
5. **Composable Props & Single-Source Anchor Grid (`props/<slug>.svg`):**
   - Keep birds pure and separate props into `props/<slug>.svg` (borderless transparent `512x512` SVGs registered in `props.json`).
   - `ARCHETYPE_ANCHORS` and `ARCHETYPE_DEFAULTS` in `scripts/build.py` (exported to `catalog.json` v2 and auto-generated `schemas/*.schema.json`) are the single source of truth for anchor coordinates (`crown`, `eye`, `neck`, `feet`) and default `zones`, `biomes`, and `activity`.
   - Any species in `species.json` may declare optional `anchors`, `zones`, `biomes`, `activity`, or `regions` overrides; habitat-scoped `back` props declare `zones`, `biomes`, `regions` (and `surface_y` for `category: "scene"` Shadowbox scenes) in `props.json`, while `scripts/build.py` auto-derives transitional `compatible_archetypes` in `catalog.json`.
6. **Composability, Taxonomy & Validation:**
   - Every `<defs>` ID (`drop-<slug>`, `lift-<slug>`, `bodyclip-<slug>`, `prop-<slug>`) MUST be unique and slug-scoped so multiple SVGs can be inlined together with zero ID collisions.
   - Keep files compact and inspectable (target 1.5–5 KB per species, 0.5–3 KB per prop).
   - **Exact BirdNET-Go / eBird Taxonomy:** Every `common_name`, `scientific_name`, and 6-letter `ebird_code` MUST match BirdNET-Go / eBird Clements taxonomy verbatim (never guess codes).
   - After any edit, run `python3 scripts/build.py && python3 scripts/validate.py` and visually inspect `preview/index.html`.
   - Before adding new birds or props, read `.agent/skills/paperbirb-svg/SKILL.md` and `.agent/skills/paperbirb-svg/references/anatomy-and-palette.md`.
