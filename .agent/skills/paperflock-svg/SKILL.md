---
name: paperflock-svg
description: Generates borderless, stacked construction-paper SVG bird illustrations and composable cut-paper props for PaperFlock on a 512x512 canvas. Use when adding new bird species, adding cut-paper props, refining body archetypes, or batch-generating backyard bird sets.
---

# PaperFlock Stacked-Paper SVG Skill

## When to Use
Use this skill whenever adding, refining, or batch-generating bird illustrations or cut-paper props in `paperflock`.

## Adding Birds
1. **Read References First:** Load `references/anatomy-and-palette.md` to pick the matching body archetype, canonical anchor coordinates, relative scale, beak/tail proportions, and dyed-cardstock palette.
2. **Choose or Extend an Archetype:**
   - Reuse one of the canonical silhouettes (`crested`, `songbird`, `wren`, `woodpecker`, `crow`, `dove`, `owl`, `hummingbird`) in `scripts/build.py`.
   - Only introduce a new archetype when a bird's silhouette genuinely requires it (e.g., heron, duck, hawk), and define its `ARCHETYPE_ANCHORS` entry (`crown`, `eye`, `neck`, `feet`) in `scripts/build.py`.
3. **Add Species Recipe to `species.json`:**
   - Include `slug`, `common_name`, `scientific_name`, `ebird_code`, `archetype`, `relative_scale` (`0.40` tiny wren/chickadee to `0.85` crow/owl), and matte cardstock hex colors (`body`, `wing`, `tail`, `beak`, `beak_hi`, plus optional `belly`, `cap`, `mask`, `wing_bar`, `eye_ring`, `nape`).
   - Add an optional `anchors` override (e.g. `{"crown": [256, 134]}`) only if the species deviates from its archetype defaults.
   - **Verify Taxonomy:** Confirm `common_name`, `scientific_name`, and the 6-letter `ebird_code` match BirdNET-Go / eBird Clements taxonomy verbatim (for example, `norcar`, `amerob`, `daejun`). Never guess an eBird code.

## Adding Props
1. **Draw on the Canonical `512x512` Anchor Grid:**
   - Align prop geometry to the canonical `songbird` anchors: `crown: [254, 168]`, `eye: [228, 232]`, `neck: [246, 276]`, `feet: [265, 416]`.
   - Use the same stacked matte-cardstock aesthetic and unique filter ID (`prop-<slug>`) so props compose cleanly with any bird without ID collisions.
2. **Register in `props.json` and `scripts/build.py`:**
   - Set `slug`, `name`, `layer` (`"back"` behind the bird or `"front"` in front of the bird), `category` (`"natural"`, `"weather"`, `"seasonal"`, or `"fun"`), `anchor` (`"crown"`, `"eye"`, `"neck"`, `"feet"`, or `"none"`), and `triggers`.
   - Never bake props into `birds/<slug>.svg`; keep birds and props strictly decoupled.

## Build & Validate
1. Run `python3 scripts/build.py` to generate `birds/<slug>.svg`, `props/<slug>.svg`, `catalog.json`, and the visual preview sheets (`preview/index.html` and `preview/collage.html`).
2. Verify every generated bird and prop SVG is well-formed XML with unique `<defs>` IDs.
3. Visually inspect each new batch (5–10 birds or props at a time) on both dark charcoal and warm cream paper backgrounds, and toggle **Props: Natural / Fun** in `preview/index.html` to verify anchor alignment across crested, small, and upright archetypes.
