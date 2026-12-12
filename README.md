# PaperPlume

Open-source, MIT-licensed **stacked construction-paper SVG bird illustrations** designed for digital bird frames (**BirdFrame**), e-ink displays, and natural-history shadowbox collages.

## Design Philosophy

- **Borderless & Transparent (`512×512`):** Every bird in `birds/<slug>.svg` is a clean transparent cutout facing left — drop it onto dark charcoal cardstock, warm archival cream paper, or compose multiple species onto layered branches.
- **Tactile Layered Cardstock:** Built from 5–9 overlapping paper shapes with tight cut-edge drop shadows (`drop` / `lift`) and matte dyed-paper palettes.
- **Tiny & Composable:** ~2–5 KB per SVG with unique per-species `<defs>` IDs (safe to inline multiple birds on one page with zero ID collisions) and `relative_scale` metadata in `catalog.json`.

## Usage

Regenerate all SVGs, `catalog.json`, and the local preview gallery from `species.json`:

```sh
python3 scripts/build.py
python3 -m http.server 8092 --directory preview
```

## License

All artwork and code in this repository are released under the **MIT License**.
