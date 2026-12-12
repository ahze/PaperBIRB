---
name: paperplume-svg
description: Generates borderless, stacked construction-paper SVG bird illustrations for PaperPlume on a 512x512 canvas. Use when adding new bird species, refining body archetypes, or batch-generating backyard bird sets.
---

# PaperPlume Stacked-Paper SVG Skill

## When to Use
Use this skill whenever adding, refining, or batch-generating bird illustrations in `paperplume`.

## Workflow
1. **Read References First:** Load `references/anatomy-and-palette.md` to pick the matching body archetype, relative scale, beak/tail proportions, and dyed-cardstock palette.
2. **Choose or Extend an Archetype:**
   - Reuse one of the canonical silhouettes (`crested`, `songbird`, `wren`, `woodpecker`, `crow`, `dove`, `owl`, `hummingbird`) in `scripts/build.py`.
   - Only introduce a new archetype when a bird's silhouette genuinely requires it (e.g., heron, duck, hawk).
3. **Add Species Recipe to `species.json`:**
   - Include `slug`, `common_name`, `scientific_name`, `ebird_code`, `archetype`, `relative_scale` (`0.40` tiny wren/chickadee to `0.85` crow/owl), and matte cardstock hex colors (`body`, `wing`, `tail`, `beak`, `beak_hi`, plus optional `belly`, `cap`, `mask`, `wing_bar`, `eye_ring`, `nape`).
   - **Verify Taxonomy:** Confirm `common_name`, `scientific_name`, and the 6-letter `ebird_code` match BirdNET-Go / eBird Clements taxonomy verbatim (for example, `norcar`, `amerob`, `daejun`). Never guess an eBird code.
4. **Build & Validate:**
   - Run `python3 scripts/build.py` to generate `birds/<slug>.svg`, `catalog.json`, and the visual preview sheets (`preview/index.html` and `preview/collage.html`).
   - Verify every generated SVG is well-formed XML with unique `<defs>` IDs.
   - Visually inspect each new batch (5–10 birds at a time) on both dark charcoal and warm cream paper backgrounds.
