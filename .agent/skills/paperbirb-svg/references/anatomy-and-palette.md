# PaperBIRB Species Archetypes, Anchor Grid & Dyed-Cardstock Palettes

## Canonical Body Archetypes (`512x512` viewBox, facing left)

| Archetype | Silhouette Character | Example Species | Typical `relative_scale` |
| :--- | :--- | :--- | :--- |
| `crested` | Plump breast, distinct pointed head crest, angled tail | Northern Cardinal, Blue Jay, Tufted Titmouse | `0.48` – `0.66` |
| `songbird` | Classic rounded crown and breast, balanced tail | American Robin, Dark-eyed Junco, House Finch, Eastern Bluebird, Goldfinch, Chickadee | `0.44` – `0.62` |
| `wren` | Compact plump body, **cocked-up tail**, slender slightly curved bill | Carolina Wren, House Wren | `0.42` – `0.45` |
| `woodpecker` | Upright clinging torso, stiff braced tail, straight **chisel bill**, nape patch | Downy Woodpecker, Red-bellied Woodpecker | `0.48` – `0.60` |
| `crow` | Sleeker corvid profile, sloped forehead, stout heavy bill, broad tail | American Crow, Fish Crow | `0.72` – `0.80` |
| `dove` | Small rounded head, plump low-slung breast, long tapered tail | Mourning Dove | `0.62` – `0.66` |
| `owl` | Broad rounded nocturnal torso, prominent facial disc, large amber eyes, hooked bill | Barred Owl, Eastern Screech-Owl | `0.76` – `0.84` |
| `hummingbird` | Compact upright jewel body, swept wing, long needle bill | Ruby-throated Hummingbird | `0.36` – `0.40` |
| `hawk` | Upright proud raptor torso, broad fanned tail, hooked raptor bill, strong brow | Red-tailed Hawk, Bald Eagle, American Kestrel | `0.60` – `0.88` |
| `heron` | Long stilt legs, graceful S-curved neck, swept occipital plume, long dagger bill | Great Blue Heron | `0.86` – `0.92` |
| `duck` | Buoyant horizontal waterfowl body, arched neck, flat spatulate bill, compact tail | Mallard, Wood Duck, Canada Goose, Mute Swan | `0.60` – `0.92` |
| `shorebird` | Sleek horizontal plover body, longer slender legs, tapered tail, straight shorebird bill | Killdeer | `0.44` – `0.72` |
| `gamebird` | Plump ground-bird torso, slender neck, fanned display tail, optional wattle | Wild Turkey, Indian Peafowl | `0.60` – `0.92` |
| `gull` | Coastal seabird torso, long tapered wing, stout seabird bill, webbed feet | Ring-billed Gull, Royal Tern, Black Skimmer | `0.64` – `0.88` |

## Optional Beak Styles (`beak_style`)
- `grosbeak`: Stout seed-cracking conical bill (Northern Cardinal, Rose-breasted Grosbeak)
- `spear`: Long heavy diving spear bill (Belted Kingfisher)
- `slender`: Fine insectivore/warbler bill (Yellow Warbler, Northern Mockingbird, Gray Catbird, Eastern Phoebe)

## Canonical Prop Anchor Grid (`512x512` coordinates)

Props in `props/<slug>.svg` are drawn relative to the canonical `songbird` anchors below. Consuming apps translate each prop by `species.anchors[anchor] - canonical_anchors[anchor]`.

| Archetype | `crown` | `eye` | `neck` | `feet` | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Canonical (`songbird`)** | `[254, 168]` | `[228, 232]` | `[246, 276]` | `[265, 416]` | Baseline prop reference |
| `crested` | `[256, 138]` | `[228, 232]` | `[248, 278]` | `[265, 416]` | Raised crown clears pointed crest |
| `wren` | `[252, 188]` | `[228, 232]` | `[244, 278]` | `[265, 416]` | Compact lower crown |
| `woodpecker` | `[248, 148]` | `[232, 208]` | `[246, 258]` | `[265, 416]` | Upright head & higher eye |
| `crow` | `[254, 166]` | `[228, 232]` | `[246, 276]` | `[265, 416]` | Centered over sloped forehead |
| `dove` | `[236, 176]` | `[228, 232]` | `[240, 278]` | `[265, 416]` | Smaller forward head |
| `owl` | `[256, 138]` | `[226, 210]` | `[254, 272]` | `[256, 424]` | Broad head, left-eye anchor, lower feet |
| `hummingbird` | `[246, 178]` | `[228, 224]` | `[242, 268]` | `[256, 404]` | Compact jewel body, needle bill |
| `hawk` | `[246, 140]` | `[228, 202]` | `[244, 254]` | `[264, 418]` | Upright raptor head, hooked bill |
| `heron` | `[236, 128]` | `[222, 166]` | `[252, 232]` | `[268, 434]` | Tall S-neck, dagger bill, stilt legs |
| `duck` | `[228, 150]` | `[212, 198]` | `[232, 248]` | `[264, 414]` | Forward arched waterfowl head |
| `shorebird` | `[244, 168]` | `[226, 214]` | `[242, 260]` | `[264, 430]` | Longer slender shorebird legs |
| `gamebird` | `[212, 162]` | `[208, 196]` | `[218, 250]` | `[262, 422]` | Tall neck, fanned display tail |
| `gull` | `[236, 160]` | `[218, 200]` | `[236, 250]` | `[264, 418]` | Sleek seabird head, webbed feet |

*(Authoritative values live in `ARCHETYPE_ANCHORS` in `scripts/build.py` and are exported to `catalog.json`.)*

## Dyed-Cardstock Color Rules
- **Reds / Rusts:** `#E03C31` (cardinal), `#B82920` (deep crimson), `#D96636` (robin brick), `#D4423C` (finch rose)
- **Blues / Slates:** `#3B7DD8` (jay blue), `#2563EB` (bluebird), `#4E565E` (junco slate), `#8C98A3` (titmouse gray)
- **Yellows / Golds:** `#EAB308` (goldfinch), `#F29E0B` (cardinal beak), `#E8B778` (warm buff)
- **Browns / Taupes:** `#B35D2E` (wren cinnamon), `#A68F7B` (dove fawn), `#8C6239` (owl umber)
- **Prop Accents:** `#6D5543` (branch bark), `#4D7C5A` / `#3D6B4A` (foliage), `#4ADE80` (music notes), `#8B2635` (beret burgundy), `#F472B6` (blossom)
- **Neutrals (never pure black/white):** `#1D1A18` / `#25292E` (charcoal cardstock), `#F4EFE6` / `#EFE6D5` (warm cream cardstock)
