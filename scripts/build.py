#!/usr/bin/env python3
"""PaperPlume stacked construction-paper SVG builder.

Reads species.json and writes:
  - birds/<slug>.svg        (borderless transparent 512x512 stacked cardstock SVG)
  - catalog.json            (machine-readable species index with ebird_code + relative_scale)
  - preview/index.html      (interactive gallery with Dark Charcoal / Cream Paper toggle)
  - preview/collage.html    (1280x800 multi-bird shadowbox collage preview)
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SPECIES_FILE = ROOT / "species.json"
BIRDS_DIR = ROOT / "birds"
PREVIEW_DIR = ROOT / "preview"


def _bird_layers(sp: dict[str, Any], sid: str) -> tuple[str, str]:
    """Build stacked paper-cut SVG layers (back-to-front) for one bird."""
    arch = sp.get("archetype", "songbird")
    body = sp["body"]
    wing = sp["wing"]
    tail = sp.get("tail", wing)
    belly = sp.get("belly")
    mask = sp.get("mask")
    cap = sp.get("cap")
    nape = sp.get("nape")
    wing_bar = sp.get("wing_bar")
    eye_ring = sp.get("eye_ring")
    beak = sp["beak"]
    beak_hi = sp.get("beak_hi", beak)
    legs = sp.get("legs", "#24201E")

    parts: list[str] = []

    # 1. Legs (back layer)
    if arch == "owl":
        parts.append(
            f'<g stroke="{legs}" stroke-width="11" stroke-linecap="round">'
            f'<line x1="234" y1="382" x2="228" y2="424"/>'
            f'<line x1="278" y1="382" x2="284" y2="424"/>'
            f"</g>"
        )
    else:
        parts.append(
            f'<g stroke="{legs}" stroke-width="10" stroke-linecap="round">'
            f'<line x1="258" y1="364" x2="246" y2="416"/>'
            f'<line x1="292" y1="362" x2="284" y2="416"/>'
            f"</g>"
        )

    # 2. Tail cutout
    if arch == "wren":
        parts.append(f'<path d="M 332 296 L 424 218 L 434 252 L 348 332 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "woodpecker":
        parts.append(f'<path d="M 326 336 L 386 438 L 352 444 L 302 356 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "dove":
        parts.append(f'<path d="M 336 328 L 468 416 L 448 438 L 312 358 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "owl":
        parts.append(f'<path d="M 294 352 L 360 416 L 326 428 L 268 372 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "crow":
        parts.append(f'<path d="M 336 320 L 438 392 L 414 420 L 314 352 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    else:
        parts.append(f'<path d="M 330 330 L 428 402 L 404 426 L 308 358 Z" fill="{tail}" filter="url(#drop-{sid})"/>')

    # 3. Main body & head silhouette
    if arch == "crested":
        body_path = (
            "M 262 126 C 276 154, 286 172, 294 196 C 338 220, 368 266, 366 318 "
            "C 364 368, 318 394, 266 390 C 214 386, 192 346, 194 294 "
            "C 196 254, 204 222, 214 194 C 226 164, 244 144, 262 126 Z"
        )
    elif arch == "wren":
        body_path = (
            "M 248 188 C 286 184, 314 206, 326 236 C 358 258, 368 296, 354 334 "
            "C 338 372, 294 388, 250 384 C 206 380, 186 346, 192 298 "
            "C 196 258, 212 192, 248 188 Z"
        )
    elif arch == "woodpecker":
        body_path = (
            "M 244 148 C 284 148, 312 178, 324 224 C 344 268, 352 320, 336 358 "
            "C 318 392, 272 396, 238 380 C 204 364, 196 322, 200 270 "
            "C 202 222, 210 148, 244 148 Z"
        )
    elif arch == "dove":
        body_path = (
            "M 234 176 C 264 176, 280 200, 290 226 C 336 244, 376 286, 372 332 "
            "C 366 376, 314 396, 256 392 C 202 388, 178 352, 188 302 "
            "C 196 264, 202 176, 234 176 Z"
        )
    elif arch == "owl":
        body_path = (
            "M 256 138 C 312 138, 344 178, 348 238 C 354 304, 336 378, 280 392 "
            "C 226 404, 176 372, 174 308 C 172 246, 188 138, 256 138 Z"
        )
    elif arch == "crow":
        body_path = (
            "M 236 162 C 274 156, 304 180, 320 218 C 356 248, 378 294, 370 338 "
            "C 362 378, 314 394, 264 386 C 218 378, 192 342, 196 292 "
            "C 198 248, 206 168, 236 162 Z"
        )
    else:
        body_path = (
            "M 248 168 C 288 166, 314 192, 324 226 C 358 250, 374 292, 364 336 "
            "C 354 378, 308 394, 260 390 C 210 386, 190 348, 194 296 "
            "C 196 250, 210 170, 248 168 Z"
        )

    parts.append(f'<path d="{body_path}" fill="{body}" filter="url(#drop-{sid})"/>')

    # 4. Clipped color-field patches (belly, cap, nape, markings)
    if belly:
        if arch == "owl":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="248" cy="330" rx="64" ry="74" fill="{belly}" filter="url(#lift-{sid})"/>'
                f'<path d="M 208 296 L 288 296 M 202 324 L 294 324 M 212 352 L 284 352" '
                f'stroke="{body}" stroke-width="6" stroke-linecap="round" opacity="0.55"/>'
                f"</g>"
            )
        else:
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="236" cy="336" rx="74" ry="76" fill="{belly}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )

    if cap:
        parts.append(
            f'<g clip-path="url(#bodyclip-{sid})">'
            f'<path d="M 176 116 L 330 116 L 320 226 C 280 242, 224 240, 176 226 Z" '
            f'fill="{cap}" filter="url(#lift-{sid})"/>'
            f"</g>"
        )

    if nape:
        parts.append(
            f'<g clip-path="url(#bodyclip-{sid})">'
            f'<ellipse cx="288" cy="186" rx="26" ry="20" fill="{nape}" filter="url(#lift-{sid})"/>'
            f"</g>"
        )

    if mask:
        if mask == "eyebrow":
            parts.append(
                f'<path d="M 218 224 Q 254 208 292 222" stroke="#F5EFE4" stroke-width="11" '
                f'stroke-linecap="round" fill="none" filter="url(#lift-{sid})"/>'
            )
        elif mask == "jay_collar":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="222" cy="242" rx="34" ry="30" fill="#F5EFE4"/>'
                f'<path d="M 206 270 Q 256 286 286 234" stroke="#1B1F24" stroke-width="12" fill="none" stroke-linecap="round"/>'
                f"</g>"
            )
        elif mask == "chickadee_cheek":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="236" cy="244" rx="44" ry="26" fill="#F5EFE4" filter="url(#lift-{sid})"/>'
                f'<ellipse cx="204" cy="264" rx="24" ry="18" fill="#1E2022"/>'
                f"</g>"
            )
        elif arch == "owl":
            parts.append(
                f'<g filter="url(#lift-{sid})">'
                f'<ellipse cx="226" cy="212" rx="36" ry="38" fill="{mask}"/>'
                f'<ellipse cx="282" cy="212" rx="36" ry="38" fill="{mask}"/>'
                f"</g>"
            )
        else:
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="212" cy="246" rx="34" ry="34" fill="{mask}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )

    # 5. Wing cutout
    if arch == "owl":
        wing_path = (
            "M 284 246 C 328 248, 358 292, 354 352 C 350 374, 332 384, 308 380 "
            "C 278 374, 262 332, 266 284 C 268 260, 272 246, 284 246 Z"
        )
    elif arch == "woodpecker":
        wing_path = (
            "M 268 228 C 310 226, 344 268, 348 332 C 350 354, 336 364, 314 362 "
            "C 276 358, 250 326, 248 280 C 246 250, 252 228, 268 228 Z"
        )
    else:
        wing_path = (
            "M 278 242 C 324 236, 376 272, 392 332 C 398 354, 388 366, 366 368 "
            "C 316 372, 266 346, 254 304 C 246 274, 254 246, 278 242 Z"
        )
    parts.append(f'<path d="{wing_path}" fill="{wing}" filter="url(#lift-{sid})"/>')

    if wing_bar:
        if arch == "woodpecker":
            parts.append(
                f'<path d="M 274 268 L 328 274 M 272 296 L 332 302 M 278 324 L 326 328" '
                f'stroke="{wing_bar}" stroke-width="8" stroke-linecap="round" opacity="0.92"/>'
            )
        else:
            parts.append(
                f'<path d="M 284 294 Q 328 286 364 304" stroke="{wing_bar}" stroke-width="10" '
                f'stroke-linecap="round" fill="none" opacity="0.92"/>'
            )

    # 6. Beak cutout
    if arch == "owl":
        parts.append(
            f'<polygon points="244,218 264,218 254,244" fill="{beak}" filter="url(#lift-{sid})"/>'
        )
    else:
        if arch == "crow":
            beak_pts = "198,224 144,238 198,252"
            beak_hi_pts = "198,224 144,238 198,238"
        elif arch == "woodpecker":
            beak_pts = "204,202 146,214 204,224"
            beak_hi_pts = "204,202 146,214 204,213"
        elif arch == "wren":
            beak_pts = "198,230 156,240 198,248"
            beak_hi_pts = "198,230 156,240 198,239"
        else:
            beak_pts = "202,226 164,240 202,254"
            beak_hi_pts = "202,226 164,240 202,240"

        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<polygon points="{beak_pts}" fill="{beak}"/>'
            f'<polygon points="{beak_hi_pts}" fill="{beak_hi}" opacity="0.55"/>'
            f"</g>"
        )

    # 7. Eye + catchlight
    if arch == "owl":
        parts.append(
            '<circle cx="226" cy="210" r="14" fill="#181512"/>'
            '<circle cx="222" cy="206" r="4" fill="#FFFFFF"/>'
            '<circle cx="282" cy="210" r="14" fill="#181512"/>'
            '<circle cx="278" cy="206" r="4" fill="#FFFFFF"/>'
        )
    else:
        ey = 208 if arch == "woodpecker" else 232
        ex = 232 if arch == "woodpecker" else 228
        if eye_ring:
            parts.append(f'<circle cx="{ex}" cy="{ey}" r="11" fill="{eye_ring}"/>')
        parts.append(
            f'<circle cx="{ex}" cy="{ey}" r="7.5" fill="#141414"/>'
            f'<circle cx="{ex - 2.5}" cy="{ey - 2.5}" r="2.6" fill="#FFFFFF"/>'
        )

    return "\n  ".join(parts), body_path


def render_bird_svg(sp: dict[str, Any]) -> str:
    sid = sp["slug"]
    layers_svg, body_path = _bird_layers(sp, sid)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    <filter id="drop-{sid}" x="-15%" y="-15%" width="135%" height="135%">
      <feDropShadow dx="4" dy="6" stdDeviation="5" flood-color="#000000" flood-opacity="0.34"/>
    </filter>
    <filter id="lift-{sid}" x="-15%" y="-15%" width="135%" height="135%">
      <feDropShadow dx="2" dy="3" stdDeviation="3" flood-color="#000000" flood-opacity="0.26"/>
    </filter>
    <clipPath id="bodyclip-{sid}">
      <path d="{body_path}"/>
    </clipPath>
  </defs>
  {layers_svg}
</svg>
"""


def main() -> None:
    species_list: list[dict[str, Any]] = json.loads(SPECIES_FILE.read_text(encoding="utf-8"))
    BIRDS_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    catalog = []
    cards = []

    for sp in species_list:
        svg = render_bird_svg(sp)
        # Validate well-formed XML immediately
        ET.fromstring(svg)
        out_file = BIRDS_DIR / f"{sp['slug']}.svg"
        out_file.write_text(svg, encoding="utf-8")

        catalog.append(
            {
                "slug": sp["slug"],
                "common_name": sp["common_name"],
                "scientific_name": sp["scientific_name"],
                "ebird_code": sp["ebird_code"],
                "archetype": sp["archetype"],
                "relative_scale": sp["relative_scale"],
                "file": f"birds/{sp['slug']}.svg",
                "license": "MIT",
            }
        )
        cards.append(
            f'<div class="card">'
            f'<div class="stage">{svg}</div>'
            f'<div class="meta"><strong>{sp["common_name"]}</strong>'
            f'<span>{sp["scientific_name"]} · {sp["archetype"]} · scale {sp["relative_scale"]}</span></div>'
            f"</div>"
        )

    (ROOT / "catalog.json").write_text(json.dumps({"license": "MIT", "species": catalog}, indent=2) + "\n", encoding="utf-8")

    index_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>PaperPlume — Stacked Paper Bird Catalog ({len(catalog)} Species)</title>
<style>
  :root {{ --bg: #171d1b; --card: #212926; --stage: #262f2b; --text: #f3efe6; --muted: #9aa5a0; }}
  body.cream {{ --bg: #efe8da; --card: #f8f4eb; --stage: #ebe3d3; --text: #1c2620; --muted: #5d6b63; }}
  body {{ margin: 0; padding: 28px 34px; background: var(--bg); color: var(--text); font-family: system-ui, sans-serif; transition: background .2s; }}
  header {{ display: flex; justify-content: space-between; align-items: flex-end; flex-wrap: wrap; gap: 16px; margin-bottom: 24px; }}
  h1 {{ margin: 0; font-family: Georgia, serif; font-size: 34px; }}
  p {{ margin: 4px 0 0; color: var(--muted); }}
  .btns {{ display: flex; gap: 10px; }}
  button, a.btn {{ background: var(--card); color: var(--text); border: 1px solid rgba(128,128,128,0.28); border-radius: 10px; padding: 9px 15px; font-weight: 700; font-size: 13px; cursor: pointer; text-decoration: none; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(225px, 1fr)); gap: 20px; }}
  .card {{ background: var(--card); border: 1px solid rgba(128,128,128,0.16); border-radius: 18px; padding: 14px; }}
  .stage {{ background: var(--stage); border-radius: 14px; padding: 8px; }}
  .stage svg {{ width: 100%; height: auto; display: block; }}
  .meta {{ margin-top: 12px; display: flex; flex-direction: column; gap: 2px; }}
  .meta strong {{ font-family: Georgia, serif; font-size: 18px; }}
  .meta span {{ font-family: Georgia, serif; font-style: italic; font-size: 12px; color: var(--muted); }}
</style>
</head>
<body>
  <header>
    <div>
      <h1>PaperPlume</h1>
      <p>{len(catalog)} borderless stacked-paper SVG birds · MIT License · ~2–4 KB each</p>
    </div>
    <div class="btns">
      <button onclick="document.body.classList.toggle('cream')">Toggle Charcoal / Cream Paper</button>
      <a class="btn" href="collage.html">View 1280×800 Shadowbox Collage →</a>
    </div>
  </header>
  <div class="grid">{''.join(cards)}</div>
</body>
</html>
"""
    (PREVIEW_DIR / "index.html").write_text(index_html, encoding="utf-8")

    # 1280x800 shadowbox collage preview with 10 birds perched on 2 branches
    by_slug = {s["slug"]: s for s in species_list}
    placements = [
        ("barred-owl", 920, 62, 0.72, True),
        ("blue-jay", 82, 118, 0.62, False),
        ("northern-cardinal", 405, 165, 0.60, False),
        ("red-bellied-woodpecker", 675, 175, 0.56, True),
        ("american-robin", 180, 382, 0.58, False),
        ("eastern-bluebird", 455, 422, 0.48, False),
        ("american-goldfinch", 665, 444, 0.44, True),
        ("carolina-chickadee", 830, 456, 0.42, False),
        ("carolina-wren", 1015, 444, 0.44, True),
        ("mourning-dove", 4, 376, 0.56, False),
    ]
    placed = []
    defs_extra = []
    for slug, x, y, sc, flip in placements:
        sp = by_slug[slug]
        inner, bpath = _bird_layers(sp, f"c-{slug}")
        defs_extra.append(
            f'<filter id="drop-c-{slug}" x="-15%" y="-15%" width="135%" height="135%">'
            f'<feDropShadow dx="4" dy="7" stdDeviation="5" flood-color="#000" flood-opacity="0.38"/></filter>'
            f'<filter id="lift-c-{slug}" x="-15%" y="-15%" width="135%" height="135%">'
            f'<feDropShadow dx="2" dy="3" stdDeviation="3" flood-color="#000" flood-opacity="0.28"/></filter>'
            f'<clipPath id="bodyclip-c-{slug}"><path d="{bpath}"/></clipPath>'
        )
        tf = f"translate({x + int(512 * sc)}, {y}) scale({-sc}, {sc})" if flip else f"translate({x}, {y}) scale({sc})"
        placed.append(f'<g transform="{tf}">{inner}</g>')

    collage_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 800" width="1280" height="800">
  <defs>
    <filter id="bg-grain" x="0%" y="0%" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.65" numOctaves="2" stitchTiles="stitch" result="noise"/>
      <feColorMatrix type="saturate" values="0"/>
      <feBlend in="SourceGraphic" in2="noise" mode="multiply"/>
    </filter>
    <filter id="branch-drop" x="-10%" y="-10%" width="120%" height="140%">
      <feDropShadow dx="3" dy="8" stdDeviation="6" flood-color="#000" flood-opacity="0.35"/>
    </filter>
    {''.join(defs_extra)}
  </defs>
  <rect width="1280" height="800" fill="#18201d"/>
  <rect width="1280" height="800" fill="#18201d" filter="url(#bg-grain)" opacity="0.36"/>
  <path d="M -20 820 Q 240 660 560 760 Q 920 840 1300 680 L 1300 820 Z" fill="#1e2a24" filter="url(#branch-drop)"/>
  <path d="M -10 385 Q 340 355 760 415 Q 1040 445 1290 360 L 1290 388 Q 1040 472 755 442 Q 340 382 -10 412 Z" fill="#3a2f27" filter="url(#branch-drop)"/>
  <path d="M -10 618 Q 420 578 860 638 Q 1120 662 1290 612 L 1290 640 Q 1120 688 855 664 Q 420 604 -10 644 Z" fill="#47382e" filter="url(#branch-drop)"/>
  {''.join(placed)}
  <text x="48" y="756" fill="#e8e1d3" font-family="Georgia, serif" font-size="26" font-weight="700">PaperPlume — Backyard Shadowbox</text>
  <text x="1232" y="756" text-anchor="end" fill="#9aa8a0" font-family="Georgia, serif" font-style="italic" font-size="18">10 species · borderless stacked-paper SVGs</text>
</svg>
"""
    collage_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>PaperPlume — 1280×800 Shadowbox Collage</title>
<style>
  body {{ margin: 0; padding: 24px; background: #0d1110; color: #f3efe6; font-family: system-ui, sans-serif; display: flex; flex-direction: column; align-items: center; gap: 14px; }}
  .frame {{ max-width: 1280px; width: 100%; border-radius: 16px; overflow: hidden; box-shadow: 0 28px 80px rgba(0,0,0,0.7); border: 10px solid #1b1e1d; }}
  svg {{ display: block; width: 100%; height: auto; }}
  a {{ color: #4ade80; font-weight: 600; text-decoration: none; }}
</style>
</head>
<body>
  <div><strong>PaperPlume — 1280×800 Shadowbox Collage</strong> &nbsp;·&nbsp; <a href="index.html">← Back to 16-Bird Catalog</a></div>
  <div class="frame">{collage_svg}</div>
</body>
</html>
"""
    (PREVIEW_DIR / "collage.html").write_text(collage_html, encoding="utf-8")
    print(f"Built & XML-validated {len(catalog)} PaperPlume birds in {BIRDS_DIR}")


if __name__ == "__main__":
    main()
