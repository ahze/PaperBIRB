# PaperBIRB

*Paper Botanical & Illustrated Repository of Birds*

Open-source, MIT-licensed **stacked construction-paper SVG bird illustrations and composable cut-paper props** designed for digital bird frames (**BirdFrame**), e-ink displays, and natural-history shadowbox collages.

## Design Philosophy

- **Borderless & Transparent (`512×512`):** Every bird in `birds/<slug>.svg` is a clean transparent cutout facing left — drop it onto dark charcoal cardstock, warm archival cream paper, or compose multiple species onto layered branches.
- **Composable Props (`props/<slug>.svg`):** Perch branches, foliage, musical notes, and playful weather/seasonal accessories live as separate `back` and `front` `512×512` SVGs so canonical birds stay pure while apps can layer props cleanly using each species' `anchors` (`crown`, `eye`, `neck`, `feet`) in `catalog.json`.
- **Tactile Layered Cardstock:** Built from 5–9 overlapping paper shapes with tight cut-edge drop shadows (`drop` / `lift`) and matte dyed-paper palettes.
- **Tiny & Composable:** ~2–5 KB per bird and ~0.5–2 KB per prop with unique `<defs>` IDs (safe to inline multiple SVGs on one page with zero ID collisions).

## Usage

Regenerate all bird SVGs, prop SVGs, `catalog.json`, and the local preview gallery from `species.json` and `props.json`:

```sh
python3 scripts/build.py
python3 -m http.server 8092 --directory preview
```

## License

All artwork and code in this repository are released under the **MIT License**.
