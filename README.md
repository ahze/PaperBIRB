<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/icon-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/icon-light.svg">
    <img src="assets/icon-transparent.svg" alt="PaperBIRB" width="128" height="128">
  </picture>
</p>

# PaperBIRB

*Paper Botanical & Illustrated Repository of Birds* · **[paperbirb.perchframe.org](https://paperbirb.perchframe.org)**

Open-source, MIT-licensed **stacked construction-paper SVG bird illustrations and composable cut-paper props** designed for digital bird frames (**PerchFrame**), BirdNET-Go dashboards, e-ink displays, and natural-history shadowbox collages.

## Design Philosophy

- **Borderless & Transparent (`512×512`):** Every bird in `birds/<slug>.svg` is a clean transparent cutout facing left — drop it onto dark charcoal cardstock, warm archival cream paper, or compose multiple species onto layered branches.
- **Composable Props (`props/<slug>.svg`):** Perch branches, water/marsh habitats, musical notes, and playful weather/seasonal accessories live as separate `back` and `front` `512×512` SVGs so canonical birds stay pure while apps layer props cleanly using each species' `anchors` (`crown`, `eye`, `neck`, `feet`) in `catalog.json`.
- **Tactile Layered Cardstock:** Built from 5–9 overlapping paper shapes with tight cut-edge drop shadows (`drop` / `lift`) and matte dyed-paper palettes.
- **Tiny & Composable:** ~1.5–3 KB per bird and ~0.5–2 KB per prop with unique `<defs>` IDs (safe to inline multiple SVGs on one page with zero ID collisions).

## Consuming `catalog.json` (Mirroring, Scale & Anchors)

All birds and props share a canonical `512×512` coordinate space. Place the `back` prop, bird, and `front` prop inside one shared container (so mirroring `scaleX(-1)` and `relative_scale` apply together automatically), and offset each prop by its species anchor delta:

```js
// Inside a shared 512x512 stage container (apply mirror + relative_scale to the container):
const dx = species.anchors[prop.anchor][0] - catalog.canonical_anchors[prop.anchor][0];
const dy = species.anchors[prop.anchor][1] - catalog.canonical_anchors[prop.anchor][1];
propEl.style.transform = `translate(${(dx / 5.12).toFixed(2)}%, ${(dy / 5.12).toFixed(2)}%)`;

// Optional horizontal flip (birds face left by default) + relative species sizing:
stageEl.style.transform = `scale(${faceRight ? -species.relative_scale : species.relative_scale}, ${species.relative_scale})`;
```

`catalog.json` uses **`schema_version: 2`** (formal Draft 2020-12 JSON Schemas live in `schemas/`):
- **Species habitat metadata:** Each species includes ordered `zones` (`canopy`, `trunk`, `ground`, `water`, `shore`, `air` — index `0` primary, later entries fallbacks), `biomes`, `activity` (`diurnal`, `nocturnal`, `crepuscular`), and `regions`.
- **Prop & scene matching:** Portrait perches (`layer: "back"`, excluding `backdrop`/`scenery`/`scene`) and backdrops (`category: "backdrop"`) declare `zones`, `biomes`, `regions`, and `triggers`. Full-zone Shadowbox scenes use `category: "scene"` with normalized `surface_y` (`0..1`) for ground/waterline bird placement. Derived `compatible_archetypes` is also emitted for v1 consumers.

## Usage & Validation

Regenerate all bird SVGs, prop SVGs, `catalog.json`, and the local QC preview gallery from `species.json` and `props.json`, then run the automated validator:

```sh
python3 scripts/build.py
python3 scripts/validate.py
python3 -m http.server 8099 --directory preview
```

## License

All artwork and code in this repository are released under the **MIT License**.
