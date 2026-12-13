---
name: paperbirb-svg
description: Generates borderless, stacked construction-paper SVG bird illustrations and composable cut-paper props for PaperBIRB on a 512x512 canvas. Use when adding new bird species, adding cut-paper props, refining body archetypes, or batch-generating backyard bird sets.
---

# PaperBIRB Stacked-Paper SVG Skill

## When to Use
Use this skill whenever adding, refining, or batch-generating bird illustrations or cut-paper props in `paperbirb`.

## Adding Birds
1. **Read References First:** Load `references/anatomy-and-palette.md` to choose the matching body archetype, `beak_style`, `mask` preset, relative scale, and matte dyed-cardstock palette.
2. **Choose or Extend an Archetype:**
   - Reuse one of the canonical silhouettes in `scripts/build.py` (`songbird`, `crested`, `wren`, `woodpecker`, `crow`, `dove`, `owl`, `hummingbird`, `hawk`, `heron`, `duck`, `shorebird`, `gamebird`, `gull`).
   - Only introduce a new archetype when a bird's silhouette genuinely requires it, and define its `ARCHETYPE_ANCHORS` entry (`crown`, `eye`, `neck`, `feet`) in `scripts/build.py` (the single source of truth).
3. **Add Species Recipe to `species.json`:**
   - **Required fields:** `slug`, `common_name`, `scientific_name`, `ebird_code`, `archetype`, `relative_scale` (`0.36` tiny hummingbird to `0.90` heron/eagle), `body`, `wing`, `beak`.
   - **Optional palette & anatomy fields:** `tail`, `tail_tip`, `tail_style` (`"forked"`), `beak_style` (`"grosbeak"`, `"spear"`, `"slender"`), `beak_hi`, `belly`, `flank`, `undertail`, `hood`, `cap`, `crown_patch`, `throat`, `wattle`, `nape`, `crest`, `ear_tufts`, `wing_bar`, `wing_patch`, `epaulet` (`[main_hex, trim_hex]`), `breast_band` (`[hex, "single"|"double"|"collar"]`), `breast_patch`, `breast_streaks`, `speckles`, `eye_ring`, `eye_color`, `legs`.
   - **`mask` field:** Either a hex color (e.g. cardinal face mask or owl facial disc) or one of the built-in presets in `VALID_MASKS` (`eyebrow`, `waxwing_mask`, `pileated_stripe`, `kestrel_face`, `goose_cheek`, `wood_duck_face`, `whtspa_face`, `barn_owl_heart`, `jay_collar`, `chickadee_cheek`, `nuthatch_stripe`). Adding a new unique facial pattern requires adding a branch in `_bird_layers` and registering the name in `VALID_MASKS` in `scripts/build.py`.
   - **Optional `anchors` override:** Only add `anchors` (e.g. `{"crown": [258, 114]}`) when a species' crest or ear tufts deviate from its archetype defaults.
   - **Verify Taxonomy:** Confirm `common_name`, `scientific_name`, and the 6-letter `ebird_code` match BirdNET-Go / eBird Clements taxonomy verbatim (for example, `norcar`, `daejun`, `grbher3`). Never guess an eBird code.

## Adding Props
1. **Draw on the Canonical `512x512` Anchor Grid:**
   - Align prop geometry to `CANONICAL_ANCHORS` in `scripts/build.py` (`songbird` baseline).
   - Use the same stacked matte-cardstock aesthetic and unique filter ID (`prop-<slug>`) so props compose cleanly with any bird without ID collisions.
2. **Register in `props.json` and `scripts/build.py`:**
   - Set `slug`, `name`, `layer` (`"back"` or `"front"`), `category` (`"natural"`, `"weather"`, `"seasonal"`, or `"fun"`), `anchor` (`"crown"`, `"eye"`, `"neck"`, `"feet"`, or `"none"`), `triggers`, and optional `compatible_archetypes` (for habitat-specific back props such as water/marsh).
   - Never bake props into `birds/<slug>.svg`; keep birds and props strictly decoupled.

## Build, Validate & Definition of Done
1. Changes land via a fresh PR branch from `origin/main` (the repo owner runs all git commit, push, and `gh pr create` commands; merging to `main` triggers `.github/workflows/pages.yml` and auto-deploys `https://paperbirb.perchframe.org/`).
2. Maintain clear cut-paper contrast (~12–15% lightness separation, minimum `ΔL ≥ 10%` on dark charcoal/black birds such as `#343A42`–`#384152` body over `#171A1E`–`#1D222D` wing so edges remain legible on dark backdrops and 6-color e-ink).
3. Run `python3 scripts/build.py` to generate `birds/*.svg`, `props/*.svg`, `catalog.json`, and `preview/`.
4. Run `python3 scripts/validate.py` — it must exit `0` with zero errors (schema, eBird code format, archetype-key compatibility, matte palette rules, unique `<defs>` IDs, anchor bounds, size budgets, and zero orphaned SVGs).
5. Visually inspect every new or modified bird/prop in `preview/index.html`:
   - Check both **Charcoal** and **Cream** paper backdrops (dark plumage must remain clearly legible).
   - Toggle **Size: Full / 128px / 64px** to verify silhouette and field-mark readability at thumbnail scale.
   - Toggle **Anchors: On** and **Props: Fun / Natural** (and test the **Props Showcase** bird picker) to verify hats, eyewear, neckwear, and habitat perches align cleanly.
6. Never declare a bird or prop done solely because its XML parses cleanly.
