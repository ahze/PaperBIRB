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
| `alcid` | Upright diving seabird torso, compact wing, webbed feet | Atlantic Puffin, Common Murre | `0.54` – `0.72` |
| `pelican` | Large coastal waterbird torso, long curved neck, webbed feet | American White Pelican, Great Cormorant | `0.74` – `0.94` |
| `kiwi` | Tailless pear-shaped flightless body with forward-sloping head, shaggy feather cloak, long decurved bill | North Island Brown Kiwi | `0.64` – `0.78` |
| `parrot` | Upright domed-head parrot torso, heavy deeply hooked bill (or `nestor` arched bill), long tapered tail | Kea, New Zealand Kaka, Red-crowned Parakeet, Eastern Rosella | `0.50` – `0.78` |
| `kakapo` | Heavy squat ground owl-parrot barrel body, stubby flightless wing, short low tail, blunt ivory bill, whiskered facial disc | Kakapo | `0.80` – `0.88` |
| `takahe` | Rotund heavy flightless giant rail, thick stout legs, massive deep scarlet shield bill, stubby cocked tail with white undertail puff | South Island Takahe (Takahē) | `0.82` – `0.90` |
| `weka` | Plump hen-sized flightless forest rail, sturdy ground legs, stout pointed bill, stubby cocked tail, streaked chestnut plumage | Weka | `0.72` – `0.82` |
| `falcon` | Tall proud athletic raptor, broad squared shoulders, flat fierce brow, long pointed wings, long narrow banded tail, rufous thighs | New Zealand Falcon (Kārearea) | `0.78` – `0.88` |
| `honeyeater` | Sleek athletic forest honeyeater, streamlined chest, long broad sweeping tail, curved nectar bill | Tui (Tūī), New Zealand Bellbird (Kōrimako) | `0.48` – `0.66` |
| `penguin` | Upright marine teardrop body, tapered downward flipper, short brace tail, webbed feet | Little Penguin, Yellow-eyed Penguin | `0.50` – `0.84` |

## Optional Beak Styles (`beak_style`)
- `grosbeak`: Stout seed-cracking conical bill (Northern Cardinal, Rose-breasted Grosbeak)
- `spear`: Long heavy diving spear bill (Belted Kingfisher, Sacred Kingfisher)
- `slender`: Fine insectivore/warbler bill (Yellow Warbler, Silvereye, New Zealand Fantail)
- `decurved`: Gently curved probing/nectar bill (herons, shorebirds, songbirds)
- `shield`: Heavy bill extending up onto the forehead as a frontal shield (Australasian Swamphen / Pūkeko)
- `nestor`: Long, sleek, deeply arched upper mandible for *Nestor* parrots (Kea, New Zealand Kaka)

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
| `alcid` | `[248, 146]` | `[224, 198]` | `[244, 246]` | `[262, 418]` | Upright seabird stance, webbed feet |
| `pelican` | `[232, 134]` | `[216, 174]` | `[244, 238]` | `[268, 420]` | Long curved neck, webbed feet |
| `kiwi` | `[196, 212]` | `[190, 244]` | `[224, 272]` | `[278, 422]` | Forward head, tailless shaggy pear body |
| `parrot` | `[246, 136]` | `[228, 196]` | `[244, 254]` | `[262, 418]` | Domed head, hooked or `nestor` parrot bill |
| `kakapo` | `[242, 148]` | `[224, 204]` | `[246, 266]` | `[268, 420]` | Squat rotund ground owl-parrot |
| `takahe` | `[228, 150]` | `[216, 188]` | `[234, 240]` | `[270, 424]` | Heavy rotund flightless rail, thick red legs |
| `weka` | `[220, 172]` | `[214, 204]` | `[232, 248]` | `[270, 422]` | Plump flightless forest rail, sturdy legs |
| `falcon` | `[242, 114]` | `[222, 166]` | `[240, 222]` | `[262, 424]` | Proud angular raptor, long pointed wing & tail |
| `honeyeater` | `[244, 158]` | `[224, 206]` | `[242, 256]` | `[266, 418]` | Sleek forest honeyeater, curved nectar bill |
| `penguin` | `[246, 134]` | `[228, 178]` | `[244, 230]` | `[264, 422]` | Upright marine stance, webbed feet |

*(Authoritative values live in `ARCHETYPE_ANCHORS` in `scripts/build.py` and are exported to `catalog.json`.)*

## Dyed-Cardstock Color Rules
- **Reds / Rusts:** `#E03C31` (cardinal), `#B82920` (deep crimson), `#D96636` (robin brick), `#D4423C` (finch rose)
- **Blues / Slates:** `#3B7DD8` (jay blue), `#2563EB` (bluebird), `#4E565E` (junco slate), `#8C98A3` (titmouse gray)
- **Yellows / Golds:** `#EAB308` (goldfinch), `#F29E0B` (cardinal beak), `#E8B778` (warm buff)
- **Browns / Taupes:** `#B35D2E` (wren cinnamon), `#A68F7B` (dove fawn), `#8C6239` (owl umber)
- **Prop Accents:** `#6D5543` (branch bark), `#4D7C5A` / `#3D6B4A` (foliage), `#4ADE80` (music notes), `#8B2635` (beret burgundy), `#F472B6` (blossom)
- **Neutrals (never pure black/white):** `#1D1A18` / `#25292E` (charcoal cardstock), `#F4EFE6` / `#EFE6D5` (warm cream cardstock)
