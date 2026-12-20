#!/usr/bin/env python3
"""PaperBIRB stacked construction-paper SVG builder.

Reads species.json and props.json and writes:
  - birds/<slug>.svg        (borderless transparent 512x512 stacked cardstock SVG)
  - props/<slug>.svg        (borderless transparent 512x512 composable prop SVG)
  - catalog.json            (machine-readable species + anchors + props index)
  - preview/index.html      (interactive gallery with Charcoal/Cream & Props toggles)
  - preview/collage.html    (1280x800 multi-bird shadowbox collage preview)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SPECIES_FILE = ROOT / "species.json"
PROPS_FILE = ROOT / "props.json"
BIRDS_DIR = ROOT / "birds"
PROPS_DIR = ROOT / "props"
PREVIEW_DIR = ROOT / "preview"
SCHEMAS_DIR = ROOT / "schemas"

SCHEMA_VERSION = 2

VALID_ZONES: tuple[str, ...] = ("canopy", "trunk", "ground", "water", "shore", "air")
VALID_BIOMES: tuple[str, ...] = ("forest", "wetland", "coastal", "polar", "meadow", "desert", "bush")
VALID_ACTIVITIES: tuple[str, ...] = ("diurnal", "nocturnal", "crepuscular")
VALID_REGIONS: tuple[str, ...] = ("na", "eu", "nz", "polar", "sa", "af", "au", "as")
VALID_PROP_CATEGORIES: tuple[str, ...] = (
    "natural",
    "weather",
    "seasonal",
    "fun",
    "backdrop",
    "scenery",
    "scene",
)

CANONICAL_ANCHORS: dict[str, list[int]] = {
    "crown": [254, 168],
    "eye": [228, 232],
    "neck": [246, 276],
    "feet": [265, 416],
}

ARCHETYPE_ANCHORS: dict[str, dict[str, list[int]]] = {
    "songbird": CANONICAL_ANCHORS,
    "crested": {
        "crown": [256, 138],
        "eye": [228, 232],
        "neck": [248, 278],
        "feet": [265, 416],
    },
    "wren": {
        "crown": [252, 188],
        "eye": [228, 232],
        "neck": [244, 278],
        "feet": [265, 416],
    },
    "woodpecker": {
        "crown": [248, 148],
        "eye": [232, 208],
        "neck": [246, 258],
        "feet": [265, 416],
    },
    "crow": {
        "crown": [254, 166],
        "eye": [228, 232],
        "neck": [246, 276],
        "feet": [265, 416],
    },
    "dove": {
        "crown": [236, 176],
        "eye": [228, 232],
        "neck": [240, 278],
        "feet": [265, 416],
    },
    "owl": {
        "crown": [256, 138],
        "eye": [226, 210],
        "neck": [254, 272],
        "feet": [256, 424],
    },
    "hummingbird": {
        "crown": [246, 178],
        "eye": [228, 224],
        "neck": [242, 268],
        "feet": [256, 404],
    },
    "hawk": {
        "crown": [246, 140],
        "eye": [228, 202],
        "neck": [244, 254],
        "feet": [264, 418],
    },
    "heron": {
        "crown": [236, 128],
        "eye": [222, 166],
        "neck": [252, 232],
        "feet": [268, 434],
    },
    "duck": {
        "crown": [228, 150],
        "eye": [212, 198],
        "neck": [232, 248],
        "feet": [264, 414],
    },
    "shorebird": {
        "crown": [244, 168],
        "eye": [226, 214],
        "neck": [242, 260],
        "feet": [264, 430],
    },
    "gamebird": {
        "crown": [212, 162],
        "eye": [208, 196],
        "neck": [218, 250],
        "feet": [262, 422],
    },
    "gull": {
        "crown": [236, 160],
        "eye": [218, 200],
        "neck": [236, 250],
        "feet": [264, 418],
    },
    "alcid": {
        "crown": [248, 146],
        "eye": [224, 198],
        "neck": [244, 246],
        "feet": [262, 418],
    },
    "pelican": {
        "crown": [232, 134],
        "eye": [216, 174],
        "neck": [244, 238],
        "feet": [268, 420],
    },
    "kiwi": {
        "crown": [196, 212],
        "eye": [190, 244],
        "neck": [224, 272],
        "feet": [278, 422],
    },
    "parrot": {
        "crown": [246, 136],
        "eye": [228, 196],
        "neck": [244, 254],
        "feet": [262, 418],
    },
    "kakapo": {
        "crown": [242, 148],
        "eye": [224, 204],
        "neck": [246, 266],
        "feet": [268, 420],
    },
    "takahe": {
        "crown": [228, 150],
        "eye": [216, 188],
        "neck": [234, 240],
        "feet": [270, 424],
    },
    "weka": {
        "crown": [220, 172],
        "eye": [214, 204],
        "neck": [232, 248],
        "feet": [270, 422],
    },
    "falcon": {
        "crown": [242, 114],
        "eye": [222, 166],
        "neck": [240, 222],
        "feet": [262, 424],
    },
    "honeyeater": {
        "crown": [244, 158],
        "eye": [224, 206],
        "neck": [242, 256],
        "feet": [266, 418],
    },
    "penguin": {
        "crown": [246, 134],
        "eye": [228, 178],
        "neck": [244, 230],
        "feet": [264, 422],
    },
}

VALID_MASKS = frozenset(
    {
        "eyebrow",
        "waxwing_mask",
        "pileated_stripe",
        "kestrel_face",
        "goose_cheek",
        "wood_duck_face",
        "whtspa_face",
        "barn_owl_heart",
        "jay_collar",
        "chickadee_cheek",
        "nuthatch_stripe",
        "tui_tufts",
        "kakapo_disc",
        "hoiho_band",
        "kaka_face",
        "falcon_face",
        "emperor_neck",
        "rockhopper_crest",
        "chinstrap_band",
    }
)

VALID_BEAK_STYLES = frozenset(
    {
        "grosbeak",
        "spear",
        "slender",
        "decurved",
        "upturned",
        "spoon",
        "tern",
        "puffin",
        "pouch",
        "crossbill",
        "shield",
        "nestor",
    }
)


def resolve_anchors(sp: dict[str, Any]) -> dict[str, list[int]]:
    arch = sp.get("archetype", "songbird")
    if arch not in ARCHETYPE_ANCHORS:
        raise ValueError(f"Unknown archetype {arch!r} for species {sp.get('slug')!r}")
    base = ARCHETYPE_ANCHORS[arch]
    merged = {k: list(v) for k, v in base.items()}
    overrides = sp.get("anchors") or {}
    if not isinstance(overrides, dict):
        raise ValueError(f"Malformed anchors for {sp.get('slug')!r}: expected object")
    for k, v in overrides.items():
        if k not in CANONICAL_ANCHORS:
            raise ValueError(f"Unknown anchor key {k!r} for {sp.get('slug')!r}")
        if not (isinstance(v, list) and len(v) == 2 and all(isinstance(n, (int, float)) for n in v)):
            raise ValueError(f"Malformed anchor {k!r} for {sp.get('slug')!r}: {v!r}")
        x, y = int(v[0]), int(v[1])
        if not (0 <= x <= 512 and 0 <= y <= 512):
            raise ValueError(f"Out-of-bounds anchor {k!r} for {sp.get('slug')!r}: [{x}, {y}]")
        merged[k] = [x, y]
    return merged


ARCHETYPE_DEFAULTS: dict[str, dict[str, Any]] = {
    "songbird": {"zones": ["canopy", "ground"], "biomes": ["forest", "meadow"], "activity": "diurnal"},
    "crested": {"zones": ["canopy", "ground"], "biomes": ["forest", "meadow"], "activity": "diurnal"},
    "wren": {"zones": ["canopy", "ground"], "biomes": ["forest", "bush", "meadow"], "activity": "diurnal"},
    "woodpecker": {"zones": ["trunk", "canopy"], "biomes": ["forest"], "activity": "diurnal"},
    "crow": {"zones": ["canopy", "ground"], "biomes": ["forest", "meadow"], "activity": "diurnal"},
    "dove": {"zones": ["canopy", "ground"], "biomes": ["forest", "meadow"], "activity": "diurnal"},
    "owl": {"zones": ["canopy"], "biomes": ["forest"], "activity": "nocturnal"},
    "hummingbird": {"zones": ["air", "canopy"], "biomes": ["forest", "meadow"], "activity": "diurnal"},
    "hawk": {"zones": ["canopy"], "biomes": ["forest", "meadow"], "activity": "diurnal"},
    "heron": {"zones": ["water", "shore"], "biomes": ["wetland", "coastal"], "activity": "diurnal"},
    "duck": {"zones": ["water", "shore"], "biomes": ["wetland", "coastal"], "activity": "diurnal"},
    "shorebird": {"zones": ["shore", "ground", "water"], "biomes": ["coastal", "wetland"], "activity": "diurnal"},
    "gamebird": {"zones": ["ground"], "biomes": ["forest", "meadow"], "activity": "diurnal"},
    "gull": {"zones": ["shore", "water", "ground"], "biomes": ["coastal", "wetland"], "activity": "diurnal"},
    "alcid": {"zones": ["shore", "water"], "biomes": ["coastal", "polar"], "activity": "diurnal"},
    "pelican": {"zones": ["water", "shore"], "biomes": ["coastal", "wetland"], "activity": "diurnal"},
    "kiwi": {"zones": ["ground"], "biomes": ["bush", "forest"], "activity": "nocturnal"},
    "parrot": {"zones": ["canopy"], "biomes": ["bush", "forest"], "activity": "diurnal"},
    "kakapo": {"zones": ["ground"], "biomes": ["bush", "forest"], "activity": "nocturnal"},
    "takahe": {"zones": ["ground"], "biomes": ["meadow", "bush"], "activity": "diurnal"},
    "weka": {"zones": ["ground"], "biomes": ["bush", "coastal", "meadow"], "activity": "diurnal"},
    "falcon": {"zones": ["canopy"], "biomes": ["forest", "meadow", "bush"], "activity": "diurnal"},
    "honeyeater": {"zones": ["canopy"], "biomes": ["bush", "forest"], "activity": "diurnal"},
    "penguin": {"zones": ["shore", "ground", "water"], "biomes": ["coastal", "polar"], "activity": "diurnal"},
}

NZ_ENDEMIC_ARCHS = frozenset({"kiwi", "kakapo", "takahe", "weka", "honeyeater"})


def resolve_species_meta(sp: dict[str, Any]) -> dict[str, Any]:
    """Resolve ordered zones, biomes, activity, and regions from archetype defaults + overrides."""
    arch = sp.get("archetype", "songbird")
    if arch not in ARCHETYPE_DEFAULTS:
        raise ValueError(f"Missing ARCHETYPE_DEFAULTS for archetype {arch!r}")
    base = ARCHETYPE_DEFAULTS[arch]
    zones = list(sp["zones"]) if sp.get("zones") else list(base["zones"])
    biomes = list(sp["biomes"]) if sp.get("biomes") else list(base["biomes"])
    activity = str(sp.get("activity") or base["activity"])
    if sp.get("regions"):
        regions = list(sp["regions"])
    elif _is_nz_species(sp):
        regions = ["nz"]
    else:
        regions = ["na", "eu"]
    return {
        "zones": zones,
        "biomes": biomes,
        "activity": activity,
        "regions": regions,
    }


def derive_compatible_archetypes(prop: dict[str, Any]) -> list[str]:
    """Derive v1-compatible archetype list from v2 zones/biomes for transitional consumers."""
    if prop.get("layer") != "back" or prop.get("category") in ("scenery", "scene"):
        return []
    p_zones = prop.get("zones") or []
    p_biomes = prop.get("biomes") or []
    if not p_zones and not p_biomes:
        return []
    matched: list[str] = []
    for arch, defaults in ARCHETYPE_DEFAULTS.items():
        if p_zones and not any(z in defaults["zones"] for z in p_zones):
            continue
        if p_biomes and not any(b in defaults["biomes"] for b in p_biomes):
            continue
        matched.append(arch)
    return matched


def build_json_schemas() -> dict[str, dict[str, Any]]:
    """Generate Draft 2020-12 JSON Schemas from build.py constants (single source of truth)."""
    hex_color = {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$"}
    slug_str = {"type": "string", "pattern": "^[a-z0-9]+(?:-[a-z0-9]+)*$"}
    point_2d = {
        "type": "array",
        "items": {"type": "integer", "minimum": 0, "maximum": 512},
        "minItems": 2,
        "maxItems": 2,
    }
    anchors_obj = {
        "type": "object",
        "properties": {k: point_2d for k in CANONICAL_ANCHORS},
        "additionalProperties": False,
    }
    zone_arr = {
        "type": "array",
        "items": {"type": "string", "enum": list(VALID_ZONES)},
        "minItems": 1,
        "uniqueItems": True,
    }
    biome_arr = {
        "type": "array",
        "items": {"type": "string", "enum": list(VALID_BIOMES)},
        "uniqueItems": True,
    }
    region_arr = {
        "type": "array",
        "items": {"type": "string", "enum": list(VALID_REGIONS)},
        "uniqueItems": True,
    }

    species_item_props: dict[str, Any] = {
        "slug": slug_str,
        "common_name": {"type": "string", "minLength": 1},
        "maori_name": {"type": "string", "minLength": 1},
        "scientific_name": {"type": "string", "minLength": 1},
        "ebird_code": {"type": "string", "pattern": "^[a-z0-9]{4,8}$"},
        "archetype": {"type": "string", "enum": list(ARCHETYPE_ANCHORS.keys())},
        "relative_scale": {"type": "number", "minimum": 0.30, "maximum": 1.0},
        "zones": zone_arr,
        "biomes": biome_arr,
        "activity": {"type": "string", "enum": list(VALID_ACTIVITIES)},
        "regions": region_arr,
        "anchors": anchors_obj,
        "beak_style": {"type": "string", "enum": sorted(VALID_BEAK_STYLES)},
        "tail_style": {"type": "string", "enum": ["forked", "fanned", "long"]},
        "mask": {"oneOf": [{"type": "string", "enum": sorted(VALID_MASKS)}, hex_color]},
        "epaulet": {"type": "array", "items": hex_color, "minItems": 2, "maxItems": 2},
        "breast_band": {
            "type": "array",
            "prefixItems": [hex_color, {"type": "string", "enum": ["single", "double", "collar"]}],
            "minItems": 2,
            "maxItems": 2,
        },
    }
    for ckey in (
        "body", "wing", "tail", "tail_tip", "belly", "flank", "undertail",
        "hood", "throat", "wattle", "crest", "ear_tufts", "cap", "crown_patch",
        "nape", "wing_bar", "wing_patch", "breast_patch", "breast_streaks",
        "speckles", "eye_ring", "eye_color", "beak", "beak_hi", "legs",
    ):
        species_item_props[ckey] = hex_color

    species_schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://paperbirb.perchframe.org/schemas/species.schema.json",
        "title": "PaperBIRB Species Recipes",
        "type": "array",
        "items": {
            "type": "object",
            "required": [
                "slug", "common_name", "scientific_name", "ebird_code",
                "archetype", "relative_scale", "body", "wing", "beak",
            ],
            "properties": species_item_props,
            "additionalProperties": False,
        },
    }

    prop_item = {
        "type": "object",
        "required": ["slug", "name", "layer", "category", "anchor", "triggers"],
        "properties": {
            "slug": slug_str,
            "name": {"type": "string", "minLength": 1},
            "layer": {"type": "string", "enum": ["back", "front"]},
            "category": {"type": "string", "enum": list(VALID_PROP_CATEGORIES)},
            "anchor": {"type": "string", "enum": [*CANONICAL_ANCHORS.keys(), "none"]},
            "contexts": {
                "type": "array",
                "items": {"type": "string", "enum": ["portrait", "shadowbox"]},
                "minItems": 1,
                "uniqueItems": True,
            },
            "triggers": {"type": "array", "items": {"type": "string"}},
            "zones": {
                "type": "array",
                "items": {"type": "string", "enum": list(VALID_ZONES)},
                "uniqueItems": True,
            },
            "biomes": biome_arr,
            "regions": region_arr,
            "surface_y": {"type": "number", "minimum": 0.0, "maximum": 1.0},
            "compatible_archetypes": {
                "type": "array",
                "items": {"type": "string", "enum": list(ARCHETYPE_ANCHORS.keys())},
                "uniqueItems": True,
            },
        },
        "additionalProperties": False,
    }

    props_schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://paperbirb.perchframe.org/schemas/props.schema.json",
        "title": "PaperBIRB Composable Props",
        "type": "array",
        "items": prop_item,
    }

    catalog_prop_item = json.loads(json.dumps(prop_item))
    catalog_prop_item["required"] = [*prop_item["required"], "file", "license"]
    catalog_prop_item["properties"]["file"] = {"type": "string", "pattern": "^props/[a-z0-9-]+\\.svg$"}
    catalog_prop_item["properties"]["license"] = {"type": "string"}

    catalog_schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://paperbirb.perchframe.org/schemas/catalog.schema.json",
        "title": "PaperBIRB Catalog v2",
        "type": "object",
        "required": ["schema_version", "license", "canonical_anchors", "species", "props"],
        "properties": {
            "$schema": {"type": "string"},
            "schema_version": {"type": "integer", "const": SCHEMA_VERSION},
            "license": {"type": "string"},
            "canonical_anchors": {
                "type": "object",
                "required": list(CANONICAL_ANCHORS.keys()),
                "properties": {k: point_2d for k in CANONICAL_ANCHORS},
                "additionalProperties": False,
            },
            "species": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": [
                        "slug", "common_name", "scientific_name", "ebird_code",
                        "archetype", "relative_scale", "zones", "biomes",
                        "activity", "regions", "anchors", "file", "license",
                    ],
                    "properties": {
                        "slug": slug_str,
                        "common_name": {"type": "string", "minLength": 1},
                        "maori_name": {"type": "string", "minLength": 1},
                        "scientific_name": {"type": "string", "minLength": 1},
                        "ebird_code": {"type": "string", "pattern": "^[a-z0-9]{4,8}$"},
                        "archetype": {"type": "string", "enum": list(ARCHETYPE_ANCHORS.keys())},
                        "relative_scale": {"type": "number", "minimum": 0.30, "maximum": 1.0},
                        "zones": zone_arr,
                        "biomes": biome_arr,
                        "activity": {"type": "string", "enum": list(VALID_ACTIVITIES)},
                        "regions": region_arr,
                        "anchors": {
                            "type": "object",
                            "required": list(CANONICAL_ANCHORS.keys()),
                            "properties": {k: point_2d for k in CANONICAL_ANCHORS},
                            "additionalProperties": False,
                        },
                        "file": {"type": "string", "pattern": "^birds/[a-z0-9-]+\\.svg$"},
                        "license": {"type": "string"},
                    },
                    "additionalProperties": False,
                },
            },
            "props": {"type": "array", "items": catalog_prop_item},
        },
        "additionalProperties": False,
    }

    return {
        "species.schema.json": species_schema,
        "props.schema.json": props_schema,
        "catalog.schema.json": catalog_schema,
    }


def _hc_rng(seed: str, idx: int) -> float:
    """Deterministic float in [-1.0, 1.0] for reproducible hand-cut paper wobble."""
    h = hashlib.sha256(f"{seed}:{idx}".encode("utf-8")).digest()
    return (int.from_bytes(h[:4], "big") / 0xFFFFFFFF) * 2.0 - 1.0


def _hc_circle_path(cx: float, cy: float, r: float, seed: str, amp: float) -> str:
    """Convert a geometric circle into an organic scissor-cut closed Bezier path."""
    n = 10 if r > 44 else 8
    pts = []
    for i in range(n):
        ang = (2.0 * math.pi * i) / n + _hc_rng(seed, i * 3) * (0.12 if amp > 4 else 0.07)
        rad_jit = 1.0 + _hc_rng(seed, i * 3 + 1) * (amp / max(r, 18.0))
        pts.append((cx + r * rad_jit * math.cos(ang), cy + r * rad_jit * math.sin(ang)))
    d = []
    for i in range(n):
        p0 = pts[i]
        p1 = pts[(i + 1) % n]
        mx, my = (p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0
        if i == 0:
            prev = pts[-1]
            d.append(f"M {(prev[0] + p0[0]) / 2.0:.1f} {(prev[1] + p0[1]) / 2.0:.1f}")
        d.append(f"Q {p0[0]:.1f} {p0[1]:.1f} {mx:.1f} {my:.1f}")
    d.append("Z")
    return " ".join(d)


def _hc_polygon_points(pts_str: str, seed: str, amp: float, subdivide: bool) -> str:
    """Break razor-straight polygon edges into gently hand-snipped edges."""
    raw = [p.strip() for p in pts_str.strip().split() if "," in p]
    pts = [tuple(map(float, p.split(","))) for p in raw]
    out = []
    for i, (x0, y0) in enumerate(pts):
        out.append((x0 + _hc_rng(seed, i * 5) * amp, y0 + _hc_rng(seed, i * 5 + 1) * amp))
        if subdivide:
            x1, y1 = pts[(i + 1) % len(pts)]
            if math.hypot(x1 - x0, y1 - y0) > 48:
                mx = (x0 + x1) / 2.0 + _hc_rng(seed, i * 5 + 2) * (amp * 0.8)
                my = (y0 + y1) / 2.0 + _hc_rng(seed, i * 5 + 3) * (amp * 0.8)
                out.append((mx, my))
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in out)


def _hc_path_d(d_str: str, seed: str, amp: float) -> str:
    """Gently perturb SVG path coordinates while preserving arc flags and structure."""
    tokens = re.findall(r"[A-Za-z]|[-+]?\d*\.?\d+", d_str)
    out = []
    idx = 0
    cmd = ""
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t.isalpha():
            cmd = t
            out.append(t)
            i += 1
            continue
        if cmd in ("M", "L", "T", "Q", "C", "S") and i + 1 < len(tokens) and not tokens[i + 1].isalpha():
            x = float(tokens[i]) + _hc_rng(seed, idx * 2) * amp
            y = float(tokens[i + 1]) + _hc_rng(seed, idx * 2 + 1) * amp
            out.append(f"{x:.1f}")
            out.append(f"{y:.1f}")
            idx += 1
            i += 2
            continue
        out.append(t)
        i += 1
    return " ".join(out)


def apply_handcut(svg_text: str, slug: str, amp: float, *, is_bird: bool) -> str:
    """Apply deterministic hand-cut cardstock imperfections to an SVG."""
    counter = [0]

    def repl_circle(m: re.Match[str]) -> str:
        tag = m.group(0)
        r_m = re.search(r'r="([\d.]+)"', tag)
        cx_m = re.search(r'cx="([\d.]+)"', tag)
        cy_m = re.search(r'cy="([\d.]+)"', tag)
        if not (r_m and cx_m and cy_m):
            return tag
        r = float(r_m.group(1))
        # Preserve crisp eyes, eye rings, berries, sparkles, and small blossoms
        if r <= 18.0:
            return tag
        cx, cy = float(cx_m.group(1)), float(cy_m.group(1))
        counter[0] += 1
        d = _hc_circle_path(cx, cy, r, f"{slug}:c{counter[0]}", amp * (1.25 if r > 45 else 0.9))
        attrs = re.sub(r'\s*(cx|cy|r)="[^"]*"', "", tag)
        return re.sub(r"^<circle\b", f'<path d="{d}"', attrs)

    def repl_poly(m: re.Match[str]) -> str:
        tag = m.group(0)
        pts_m = re.search(r'points="([^"]+)"', tag)
        if not pts_m:
            return tag
        counter[0] += 1
        new_pts = _hc_polygon_points(
            pts_m.group(1),
            f"{slug}:p{counter[0]}",
            amp * (0.35 if is_bird else 1.05),
            subdivide=not is_bird,
        )
        return tag.replace(pts_m.group(1), new_pts)

    def repl_path(m: re.Match[str]) -> str:
        tag = m.group(0)
        d_m = re.search(r'd="([^"]+)"', tag)
        if not d_m:
            return tag
        d_orig = d_m.group(1)
        # Hash original path string so body and matching <clipPath> wobble identically
        path_seed = f"{slug}:{hashlib.sha256(d_orig.encode('utf-8')).hexdigest()[:8]}"
        new_d = _hc_path_d(d_orig, path_seed, amp * (0.72 if is_bird else 0.85))
        return tag.replace(d_orig, new_d)

    out = re.sub(r"<circle\b[^>]*/>", repl_circle, svg_text)
    out = re.sub(r"<polygon\b[^>]*/>", repl_poly, out)
    out = re.sub(r"<path\b[^>]*/>", repl_path, out)
    return out


def _branch_base(fid: str) -> str:
    return (
        f'<path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#6D5543" filter="url(#{fid})"/>\n'
        f'  <path d="M 118 424 Q 82 396 106 376 Q 134 394 126 422 Z" fill="#4D7C5A" filter="url(#{fid})"/>\n'
        f'  <path d="M 382 418 Q 416 388 434 406 Q 412 430 384 424 Z" fill="#3D6B4A" filter="url(#{fid})"/>'
    )


def _fern_frond_svg(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    n_pairs: int,
    max_w: float,
    leaf_color: str,
    stem_color: str,
    *,
    opacity: float = 1.0,
) -> str:
    """Build a continuous arching cut-paper fern/palm frond silhouette with tapering paired pinnae."""
    x0, y0 = p0
    x1, y1 = p1
    x2, y2 = p2
    left_pts: list[tuple[float, float]] = []
    right_pts: list[tuple[float, float]] = []
    for i in range(n_pairs):
        t = 0.14 + (0.80 * i) / max(n_pairs, 1)
        mt = 1.0 - t
        bx = mt * mt * x0 + 2 * mt * t * x1 + t * t * x2
        by = mt * mt * y0 + 2 * mt * t * y1 + t * t * y2
        tx = 2 * mt * (x1 - x0) + 2 * t * (x2 - x1)
        ty = 2 * mt * (y1 - y0) + 2 * t * (y2 - y1)
        mag = math.hypot(tx, ty) or 1.0
        tx, ty = tx / mag, ty / mag
        nx, ny = -ty, tx
        env = math.sin(math.pi * min(1.0, (t - 0.04) / 0.96)) ** 0.7
        w = max_w * (0.25 + 0.75 * env) * (1.06 - 0.52 * t)
        rib = max(2.2, max_w * 0.10 * (1.0 - 0.5 * t))
        step = max(3.5, (math.hypot(x2 - x0, y2 - y0) / max(n_pairs, 1)) * 0.34)
        # Left pinna: tip -> notch back to rachis (previous notch serves as next base)
        left_pts.append((bx - nx * w + tx * w * 0.44, by - ny * w + ty * w * 0.44))
        left_pts.append((bx - nx * rib + tx * step * 0.65, by - ny * rib + ty * step * 0.65))
        # Right pinna: mirrored (collected in order, reversed on descent)
        right_pts.append((bx + nx * rib - tx * step * 0.65, by + ny * rib - ty * step * 0.65))
        right_pts.append((bx + nx * w + tx * w * 0.44, by + ny * w + ty * w * 0.44))
    poly = [(x0, y0)] + left_pts + [(x2, y2)] + list(reversed(right_pts))
    d = "M " + " L ".join(f"{int(round(px))} {int(round(py))}" for px, py in poly) + " Z"
    op_attr = f' opacity="{opacity:.2f}"' if opacity < 0.99 else ""
    return (
        f'    <path d="{d}" fill="{leaf_color}"{op_attr}/>\n'
        f'    <path d="M {int(x0)} {int(y0)} Q {int(x1)} {int(y1)} {int(x2)} {int(y2)}" '
        f'stroke="{stem_color}" stroke-width="3.2" stroke-linecap="round" fill="none"{op_attr}/>'
    )


def render_prop_svg(prop: dict[str, Any]) -> str:
    slug = prop["slug"]
    fid = f"prop-{slug}"
    if slug == "branch-twig":
        body = _branch_base(fid)
    elif slug == "branch-berries":
        body = (
            f"{_branch_base(fid)}\n"
            f'  <circle cx="134" cy="406" r="8" fill="#D9382E" filter="url(#{fid})"/>\n'
            f'  <circle cx="148" cy="414" r="7" fill="#B82920" filter="url(#{fid})"/>\n'
            f'  <circle cx="122" cy="416" r="6.5" fill="#E03C31" filter="url(#{fid})"/>'
        )
    elif slug == "branch-acorn":
        body = (
            f"{_branch_base(fid)}\n"
            f'  <g transform="translate(342 384)" filter="url(#{fid})">\n'
            f'    <ellipse cx="14" cy="22" rx="11" ry="13" fill="#B87A44"/>\n'
            f'    <path d="M 2 14 Q 14 4 26 14 L 24 20 Q 14 15 4 20 Z" fill="#6E4726"/>\n'
            f'    <line x1="14" y1="7" x2="17" y2="1" stroke="#5A391E" stroke-width="3" stroke-linecap="round"/>\n'
            f"  </g>"
        )
    elif slug == "branch-blossom":
        body = (
            f"{_branch_base(fid)}\n"
            f'  <g transform="translate(128 398)" filter="url(#{fid})">\n'
            f'    <circle cx="0" cy="-9" r="7" fill="#F9A8D4"/>\n'
            f'    <circle cx="9" cy="-2" r="7" fill="#F472B6"/>\n'
            f'    <circle cx="5" cy="8" r="7" fill="#F9A8D4"/>\n'
            f'    <circle cx="-5" cy="8" r="7" fill="#F472B6"/>\n'
            f'    <circle cx="-9" cy="-2" r="7" fill="#F9A8D4"/>\n'
            f'    <circle cx="0" cy="1" r="5" fill="#FACC15"/>\n'
            f"  </g>"
        )
    elif slug == "branch-pinecone":
        body = (
            f'<path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#5D4635" filter="url(#{fid})"/>\n'
            f'  <g stroke="#2F5D46" stroke-width="5" stroke-linecap="round" filter="url(#{fid})">\n'
            f'    <line x1="126" y1="422" x2="96" y2="394"/><line x1="126" y1="422" x2="112" y2="386"/><line x1="126" y1="422" x2="136" y2="388"/>\n'
            f'    <line x1="386" y1="418" x2="414" y2="390"/><line x1="386" y1="418" x2="404" y2="382"/><line x1="386" y1="418" x2="424" y2="406"/>\n'
            f"  </g>\n"
            f'  <g transform="translate(346 376)" filter="url(#{fid})">\n'
            f'    <ellipse cx="14" cy="24" rx="14" ry="19" fill="#7C5435"/>\n'
            f'    <path d="M 4 18 Q 14 24 24 18 M 3 26 Q 14 33 25 26 M 6 34 Q 14 39 22 34" stroke="#4F331E" stroke-width="3.5" fill="none" stroke-linecap="round"/>\n'
            f"  </g>"
        )
    elif slug == "branch-autumn":
        body = (
            f'<path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#6D5543" filter="url(#{fid})"/>\n'
            f'  <path d="M 118 424 Q 78 394 104 372 Q 134 392 126 422 Z" fill="#D97724" filter="url(#{fid})"/>\n'
            f'  <path d="M 148 418 Q 132 384 156 374 Q 176 392 158 418 Z" fill="#C93B2B" filter="url(#{fid})"/>\n'
            f'  <path d="M 380 418 Q 416 386 436 404 Q 414 430 384 424 Z" fill="#E5A93B" filter="url(#{fid})"/>'
        )
    elif slug == "branch-sunflower":
        body = (
            f"{_branch_base(fid)}\n"
            f'  <g transform="translate(378 378)" filter="url(#{fid})">\n'
            f'    <line x1="0" y1="18" x2="0" y2="46" stroke="#3D6B4A" stroke-width="6" stroke-linecap="round"/>\n'
            f'    <circle cx="0" cy="-16" r="8" fill="#FACC15"/><circle cx="14" cy="-8" r="8" fill="#EAB308"/>\n'
            f'    <circle cx="14" cy="8" r="8" fill="#FACC15"/><circle cx="0" cy="16" r="8" fill="#EAB308"/>\n'
            f'    <circle cx="-14" cy="8" r="8" fill="#FACC15"/><circle cx="-14" cy="-8" r="8" fill="#EAB308"/>\n'
            f'    <circle cx="0" cy="0" r="11" fill="#5A391E"/>\n'
            f"  </g>"
        )
    elif slug == "branch-snow":
        body = (
            f'<path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#635144" filter="url(#{fid})"/>\n'
            f'  <path d="M 94 424 Q 158 410 218 414 Q 162 424 94 430 Z" fill="#F4F7FA" filter="url(#{fid})"/>\n'
            f'  <path d="M 318 413 Q 374 410 424 419 Q 374 425 316 420 Z" fill="#E8F0F7" filter="url(#{fid})"/>'
        )
    elif slug == "branch-mushroom":
        body = (
            f"{_branch_base(fid)}\n"
            f'  <g transform="translate(348 374)" filter="url(#{fid})">\n'
            f'    <rect x="8" y="22" width="14" height="22" rx="5" fill="#EFE6D5"/>\n'
            f'    <path d="M -6 24 C -4 0, 34 0, 36 24 Z" fill="#D9382E"/>\n'
            f'    <circle cx="8" cy="12" r="3.5" fill="#F4EFE6"/>\n'
            f'    <circle cx="22" cy="15" r="3" fill="#F4EFE6"/>\n'
            f'    <circle cx="16" cy="7" r="2.5" fill="#F4EFE6"/>\n'
            f"  </g>"
        )
    elif slug == "branch-lights":
        body = (
            f"{_branch_base(fid)}\n"
            f'  <path d="M 94 436 Q 152 464 214 432 Q 282 466 346 432 Q 388 456 422 434" stroke="#2D3338" stroke-width="3" fill="none"/>\n'
            f'  <g filter="url(#{fid})">\n'
            f'    <circle cx="148" cy="450" r="6.5" fill="#FDE047"/>\n'
            f'    <circle cx="212" cy="436" r="6.5" fill="#F87171"/>\n'
            f'    <circle cx="278" cy="450" r="6.5" fill="#60A5FA"/>\n'
            f'    <circle cx="344" cy="436" r="6.5" fill="#4ADE80"/>\n'
            f'    <circle cx="394" cy="444" r="6.5" fill="#FDBA74"/>\n'
            f"  </g>"
        )
    elif slug == "branch-kowhai":
        body = (
            f'<path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#634D3C" filter="url(#{fid})"/>\n'
            f'  <g fill="#4D7C5A" filter="url(#{fid})">\n'
            f'    <ellipse cx="102" cy="404" rx="10" ry="5" transform="rotate(-28 102 404)"/>\n'
            f'    <ellipse cx="116" cy="396" rx="9" ry="4.5" transform="rotate(-14 116 396)"/>\n'
            f'    <ellipse cx="394" cy="400" rx="10" ry="5" transform="rotate(20 394 400)"/>\n'
            f'    <ellipse cx="410" cy="408" rx="9" ry="4.5" transform="rotate(32 410 408)"/>\n'
            f"  </g>\n"
            f'  <g filter="url(#{fid})">\n'
            f'    <path d="M 122 426 C 110 442, 114 464, 126 472 C 134 456, 134 438, 130 424 Z" fill="#EAB308"/>\n'
            f'    <path d="M 140 424 C 132 442, 138 462, 150 468 C 156 452, 154 434, 148 422 Z" fill="#F2C94C"/>\n'
            f'    <path d="M 120 424 Q 134 416 148 424 L 144 432 Q 134 428 124 432 Z" fill="#8C7A2E"/>\n'
            f'    <path d="M 366 420 C 356 438, 360 458, 372 466 C 380 450, 380 432, 374 418 Z" fill="#F2C94C"/>\n'
            f'    <path d="M 384 422 C 378 440, 384 458, 396 464 C 402 448, 398 432, 392 420 Z" fill="#EAB308"/>\n'
            f'    <path d="M 364 418 Q 378 412 394 420 L 390 428 Q 378 424 368 426 Z" fill="#8C7A2E"/>\n'
            f"  </g>"
        )
    elif slug == "branch-pohutukawa":
        body = (
            f'<path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#5B4638" filter="url(#{fid})"/>\n'
            f'  <g filter="url(#{fid})">\n'
            f'    <ellipse cx="104" cy="414" rx="16" ry="8" transform="rotate(-24 104 414)" fill="#2F5940"/>\n'
            f'    <ellipse cx="144" cy="414" rx="15" ry="7.5" transform="rotate(18 144 414)" fill="#3E6E4F"/>\n'
            f'    <ellipse cx="364" cy="412" rx="15" ry="7.5" transform="rotate(-18 364 412)" fill="#3E6E4F"/>\n'
            f'    <ellipse cx="406" cy="414" rx="16" ry="8" transform="rotate(22 406 414)" fill="#2F5940"/>\n'
            f'    <g stroke="#C9342B" stroke-width="4" stroke-linecap="round">\n'
            f'      <line x1="126" y1="414" x2="108" y2="386"/><line x1="126" y1="414" x2="120" y2="380"/><line x1="126" y1="414" x2="132" y2="380"/><line x1="126" y1="414" x2="144" y2="388"/>\n'
            f'      <line x1="384" y1="410" x2="366" y2="382"/><line x1="384" y1="410" x2="378" y2="376"/><line x1="384" y1="410" x2="390" y2="376"/><line x1="384" y1="410" x2="402" y2="384"/>\n'
            f"    </g>\n"
            f'    <circle cx="126" cy="400" r="14" fill="#E03C31" opacity="0.88"/>\n'
            f'    <circle cx="384" cy="396" r="14" fill="#E03C31" opacity="0.88"/>\n'
            f'    <circle cx="114" cy="384" r="3" fill="#F2C94C"/><circle cx="126" cy="378" r="3" fill="#F2C94C"/><circle cx="138" cy="384" r="3" fill="#F2C94C"/>\n'
            f'    <circle cx="372" cy="380" r="3" fill="#F2C94C"/><circle cx="384" cy="374" r="3" fill="#F2C94C"/><circle cx="396" cy="380" r="3" fill="#F2C94C"/>\n'
            f"  </g>"
        )
    elif slug == "branch-flax":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 116 428 Q 84 344 58 256 Q 92 318 134 426 Z" fill="#3D6B4A"/>\n'
            f'    <path d="M 132 426 Q 112 348 96 276 Q 124 334 150 424 Z" fill="#4E7F54"/>\n'
            f'    <path d="M 396 426 Q 428 340 454 252 Q 420 316 378 424 Z" fill="#3D6B4A"/>\n'
            f'    <path d="M 380 424 Q 400 348 416 276 Q 388 334 362 422 Z" fill="#4E7F54"/>\n'
            f'    <path d="M 102 426 Q 92 320 82 224 M 410 424 Q 420 318 430 222" stroke="#4D392E" stroke-width="5" stroke-linecap="round" fill="none"/>\n'
            f'    <path d="M 82 254 C 66 248, 62 234, 72 228 C 80 232, 86 242, 84 252 Z M 80 226 C 68 214, 72 200, 84 202 C 92 210, 90 220, 82 226 Z" fill="#B84028"/>\n'
            f'    <path d="M 430 252 C 446 246, 450 232, 440 226 C 432 230, 426 240, 428 250 Z M 432 224 C 444 212, 440 198, 428 200 C 420 208, 422 218, 430 224 Z" fill="#D4662C"/>\n'
            f"  </g>\n"
            f'  <path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#634D3C" filter="url(#{fid})"/>'
        )
    elif slug == "branch-miro":
        body = (
            f'<path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#5D4636" filter="url(#{fid})"/>\n'
            f'  <g filter="url(#{fid})">\n'
            f'    <path d="M 118 422 Q 86 404 72 378 Q 100 384 126 416 Z" fill="#2B543C"/>\n'
            f'    <path d="M 136 418 Q 124 388 134 366 Q 152 384 148 416 Z" fill="#3B6E4E"/>\n'
            f'    <path d="M 384 418 Q 416 398 434 374 Q 406 382 376 414 Z" fill="#2B543C"/>\n'
            f'    <path d="M 366 416 Q 378 386 368 364 Q 350 382 354 414 Z" fill="#3B6E4E"/>\n'
            f'    <ellipse cx="114" cy="404" rx="7.5" ry="9" fill="#B82942"/>\n'
            f'    <ellipse cx="132" cy="410" rx="7" ry="8.5" fill="#D44258"/>\n'
            f'    <ellipse cx="378" cy="402" rx="7.5" ry="9" fill="#B82942"/>\n'
            f'    <ellipse cx="394" cy="408" rx="7" ry="8.5" fill="#D44258"/>\n'
            f'    <circle cx="112" cy="400" r="2.2" fill="#F4C8D0"/><circle cx="376" cy="398" r="2.2" fill="#F4C8D0"/>\n'
            f"  </g>"
        )
    elif slug == "water-ripples":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="264" cy="422" rx="164" ry="20" fill="#3B6E8C"/>\n'
            f'    <ellipse cx="264" cy="420" rx="124" ry="13" fill="#528CAE"/>\n'
            f'    <path d="M 146 422 Q 206 414 264 422 Q 322 430 382 420" stroke="#D9E8F2" stroke-width="3.5" stroke-linecap="round" fill="none" opacity="0.72"/>\n'
            f"  </g>"
        )
    elif slug == "water-lilypad":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="264" cy="422" rx="162" ry="19" fill="#3B6E8C"/>\n'
            f'    <path d="M 326 420 C 326 404, 396 404, 396 420 C 396 436, 326 436, 326 420 M 360 420 L 398 414 L 398 426 Z" fill="#4A8058"/>\n'
            f'    <path d="M 122 418 C 122 406, 174 406, 174 418 C 174 430, 122 430, 122 418 Z" fill="#3D6B4A"/>\n'
            f'    <circle cx="358" cy="410" r="8" fill="#F472B6"/>\n'
            f'    <circle cx="358" cy="410" r="4" fill="#FACC15"/>\n'
            f"  </g>"
        )
    elif slug == "marsh-reeds":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="264" cy="424" rx="164" ry="18" fill="#4B748A"/>\n'
            f'    <path d="M 126 422 Q 114 364 102 324 M 142 422 Q 140 370 148 332 M 384 422 Q 396 362 408 322 M 368 422 Q 372 372 364 336" stroke="#3D6B4A" stroke-width="5.5" stroke-linecap="round" fill="none"/>\n'
            f'    <rect x="97" y="330" width="11" height="32" rx="5.5" transform="rotate(-12 102 346)" fill="#6D472B"/>\n'
            f'    <rect x="401" y="328" width="11" height="32" rx="5.5" transform="rotate(12 406 344)" fill="#6D472B"/>\n'
            f"  </g>"
        )
    elif slug == "ground-coastal-rock":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="264" cy="444" rx="176" ry="18" fill="#3B6E8C"/>\n'
            f'    <path d="M 96 446 L 122 414 Q 186 408 264 410 Q 344 408 408 416 L 430 446 Z" fill="#68727A"/>\n'
            f'    <path d="M 136 444 L 154 418 Q 220 412 318 414 L 382 424 L 396 444 Z" fill="#7E8890"/>\n'
            f'    <ellipse cx="264" cy="418" rx="56" ry="6" fill="#4B535A" opacity="0.55"/>\n'
            f'    <ellipse cx="152" cy="436" rx="16" ry="6" fill="#525B63"/>\n'
            f'    <ellipse cx="364" cy="438" rx="18" ry="6" fill="#5B656D"/>\n'
            f"  </g>"
        )
    elif slug == "ground-sandy-shore":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="264" cy="446" rx="178" ry="16" fill="#4B7E99"/>\n'
            f'    <path d="M 90 444 Q 160 408 264 410 Q 368 408 438 444 Z" fill="#D4BA8C"/>\n'
            f'    <path d="M 122 444 Q 204 418 326 420 Q 380 424 414 444 Z" fill="#E2CCA0"/>\n'
            f'    <ellipse cx="264" cy="418" rx="54" ry="5.5" fill="#A68B60" opacity="0.5"/>\n'
            f'    <ellipse cx="154" cy="434" rx="10" ry="5" fill="#C49A7A"/>\n'
            f'    <ellipse cx="372" cy="432" rx="9" ry="5" fill="#EAE0CE"/>\n'
            f'    <ellipse cx="348" cy="438" rx="7" ry="4" fill="#B59E7E"/>\n'
            f"  </g>"
        )
    elif slug == "ground-ice-floe":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="264" cy="448" rx="178" ry="18" fill="#2B5B78"/>\n'
            f'    <polygon points="94,424 128,412 396,412 434,426 416,448 112,448" fill="#A9CCE0"/>\n'
            f'    <polygon points="104,420 136,410 392,410 424,422 394,432 134,432" fill="#E6F1F7"/>\n'
            f'    <ellipse cx="264" cy="418" rx="56" ry="5.5" fill="#89B2CC" opacity="0.55"/>\n'
            f'    <polygon points="122,424 148,424 140,442 114,440" fill="#7EAAC6" opacity="0.65"/>\n'
            f'    <polygon points="368,424 404,424 394,442 358,440" fill="#8BB6D1" opacity="0.65"/>\n'
            f"  </g>"
        )
    elif slug == "ground-forest-floor":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 92 444 Q 170 406 264 410 Q 358 406 436 444 Z" fill="#5A4636"/>\n'
            f'    <path d="M 114 442 Q 186 414 264 416 Q 344 414 414 442 Z" fill="#4B6B46"/>\n'
            f'    <ellipse cx="264" cy="418" rx="56" ry="5.5" fill="#32472F" opacity="0.55"/>\n'
            f'    <ellipse cx="148" cy="432" rx="14" ry="6" transform="rotate(-14 148 432)" fill="#B5653A"/>\n'
            f'    <ellipse cx="374" cy="430" rx="13" ry="6" transform="rotate(16 374 430)" fill="#C97D42"/>\n'
            f'    <path d="M 122 426 Q 106 394 94 378 M 398 424 Q 414 394 424 378" stroke="#3D6B4A" stroke-width="5" stroke-linecap="round" fill="none"/>\n'
            f"  </g>"
        )
    elif slug == "ground-mossy-log":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 94 422 Q 264 406 430 420 L 424 452 Q 264 440 98 452 Z" fill="#634A37"/>\n'
            f'    <ellipse cx="98" cy="437" rx="12" ry="15" fill="#8C6E52"/>\n'
            f'    <ellipse cx="98" cy="437" rx="6" ry="8" fill="#634A37"/>\n'
            f'    <path d="M 134 420 Q 194 408 264 412 Q 332 408 388 420 Q 326 426 264 424 Q 196 426 134 420 Z" fill="#5A8252"/>\n'
            f'    <ellipse cx="264" cy="418" rx="54" ry="5.5" fill="#3B5436" opacity="0.5"/>\n'
            f'    <rect x="374" y="406" width="8" height="16" rx="3" fill="#E8DCC6"/>\n'
            f'    <path d="M 364 408 Q 378 392 392 408 Z" fill="#C45C3E"/>\n'
            f"  </g>"
        )
    elif slug == "ground-tussock-grass":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 94 446 Q 174 408 264 410 Q 354 408 434 446 Z" fill="#7D6C46"/>\n'
            f'    <path d="M 122 444 Q 204 416 324 418 Q 378 422 408 444 Z" fill="#9E8B56"/>\n'
            f'    <ellipse cx="264" cy="418" rx="54" ry="5.5" fill="#5C4F32" opacity="0.5"/>\n'
            f'    <path d="M 128 426 Q 112 384 96 364 M 142 424 Q 134 386 128 360 M 388 426 Q 402 386 416 364 M 374 424 Q 382 388 390 362" stroke="#B89F5D" stroke-width="5" stroke-linecap="round" fill="none"/>\n'
            f'    <path d="M 152 428 Q 148 398 144 380 M 364 428 Q 368 398 372 380" stroke="#7A8F52" stroke-width="4.5" stroke-linecap="round" fill="none"/>\n'
            f"  </g>"
        )
    elif slug == "trunk-bark":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 118 48 Q 108 260 116 472 L 244 472 Q 238 260 246 48 Z" fill="#5C4433"/>\n'
            f'    <path d="M 196 48 Q 192 260 198 472 L 244 472 Q 238 260 246 48 Z" fill="#6E533E"/>\n'
            f'    <path d="M 142 96 L 138 172 M 168 156 L 164 248 M 144 282 L 140 374 M 214 118 L 210 198 M 218 264 L 214 352" stroke="#453224" stroke-width="5" stroke-linecap="round"/>\n'
            f'    <path d="M 226 404 Q 282 406 336 420 L 328 440 Q 278 428 224 434 Z" fill="#5C4433"/>\n'
            f'    <ellipse cx="268" cy="418" rx="42" ry="5.5" fill="#3E2C1F" opacity="0.5"/>\n'
            f'    <path d="M 228 164 Q 264 148 286 156 Q 266 176 228 176 Z" fill="#46724D"/>\n'
            f"  </g>"
        )
    elif slug == "bg-pine-grove":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <polygon points="104,132 54,264 78,264 46,356 76,356 42,434 166,434 132,356 162,356 130,264 154,264" fill="#2A4A3A"/>\n'
            f'    <polygon points="410,118 358,256 382,256 350,352 380,352 346,434 474,434 440,352 470,352 438,256 462,256" fill="#264335"/>\n'
            f'    <polygon points="158,186 116,294 136,294 106,386 210,386 180,294 200,294" fill="#375F4A"/>\n'
            f'    <polygon points="354,196 314,302 334,302 304,390 404,390 374,302 394,302" fill="#3B6650"/>\n'
            f'    <ellipse cx="256" cy="432" rx="210" ry="24" fill="#355642"/>\n'
            f'  </g>\n'
            f'  <path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#634A38" filter="url(#{fid})"/>'
        )
    elif slug == "bg-birch-trees":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 76 432 L 88 86 L 122 86 L 114 432 Z" fill="#E6E1D6"/>\n'
            f'    <path d="M 392 432 L 382 96 L 414 96 L 426 432 Z" fill="#DDD7CA"/>\n'
            f'    <path d="M 88 148 L 106 146 M 84 218 L 112 214 M 82 288 L 104 286 M 80 356 L 110 352 M 388 164 L 410 162 M 392 246 L 414 244 M 396 322 L 418 320" stroke="#4A453E" stroke-width="4.5" stroke-linecap="round"/>\n'
            f'    <circle cx="106" cy="116" r="44" fill="#8EA65B" opacity="0.88"/>\n'
            f'    <circle cx="144" cy="140" r="32" fill="#B5B85A" opacity="0.85"/>\n'
            f'    <circle cx="396" cy="126" r="42" fill="#7D9952" opacity="0.88"/>\n'
            f'    <circle cx="358" cy="150" r="30" fill="#A9AE56" opacity="0.85"/>\n'
            f'  </g>\n'
            f'  {_branch_base(fid)}'
        )
    elif slug == "bg-oak-canopy":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <rect x="404" y="210" width="38" height="226" rx="10" fill="#5D4635"/>\n'
            f'    <circle cx="110" cy="154" r="62" fill="#2F543D"/>\n'
            f'    <circle cx="186" cy="114" r="68" fill="#3B684B"/>\n'
            f'    <circle cx="288" cy="106" r="70" fill="#355F45"/>\n'
            f'    <circle cx="384" cy="144" r="68" fill="#2F543D"/>\n'
            f'    <circle cx="430" cy="204" r="52" fill="#467657"/>\n'
            f'    <circle cx="84" cy="214" r="44" fill="#416F52"/>\n'
            f'  </g>\n'
            f'  <path d="M 88 426 Q 240 404 434 420 L 430 438 Q 240 422 84 442 Z" fill="#6D5543" filter="url(#{fid})"/>'
        )
    elif slug == "bg-autumn-woods":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <circle cx="102" cy="364" r="64" fill="#A64428"/>\n'
            f'    <circle cx="164" cy="390" r="48" fill="#C96A29"/>\n'
            f'    <circle cx="408" cy="358" r="68" fill="#9E3C24"/>\n'
            f'    <circle cx="348" cy="388" r="50" fill="#D48832"/>\n'
            f'    <circle cx="74" cy="404" r="40" fill="#D99B38"/>\n'
            f'    <circle cx="442" cy="400" r="38" fill="#C45627"/>\n'
            f'  </g>\n'
            f'  <path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#684E3B" filter="url(#{fid})"/>'
        )
    elif slug == "bg-flowering-bush":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <circle cx="104" cy="370" r="62" fill="#356347"/>\n'
            f'    <circle cx="164" cy="394" r="46" fill="#447A59"/>\n'
            f'    <circle cx="406" cy="368" r="64" fill="#325D43"/>\n'
            f'    <circle cx="346" cy="394" r="46" fill="#467E5C"/>\n'
            f'    <circle cx="96" cy="348" r="9" fill="#F49BB8"/><circle cx="96" cy="348" r="3.5" fill="#FACC15"/>\n'
            f'    <circle cx="144" cy="374" r="8" fill="#F9C5D5"/><circle cx="144" cy="374" r="3" fill="#FACC15"/>\n'
            f'    <circle cx="394" cy="344" r="9" fill="#F49BB8"/><circle cx="394" cy="344" r="3.5" fill="#FACC15"/>\n'
            f'    <circle cx="430" cy="378" r="8" fill="#F9C5D5"/><circle cx="430" cy="378" r="3" fill="#FACC15"/>\n'
            f'    <circle cx="352" cy="376" r="7.5" fill="#F49BB8"/><circle cx="352" cy="376" r="3" fill="#FACC15"/>\n'
            f'  </g>\n'
            f'  {_branch_base(fid)}'
        )
    elif slug == "bg-berry-hedge":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <circle cx="96" cy="376" r="58" fill="#234736"/>\n'
            f'    <circle cx="156" cy="396" r="44" fill="#2E5944"/>\n'
            f'    <circle cx="414" cy="374" r="60" fill="#214232"/>\n'
            f'    <circle cx="354" cy="396" r="46" fill="#2E5944"/>\n'
            f'    <circle cx="84" cy="360" r="6" fill="#D9382E"/><circle cx="96" cy="368" r="5.5" fill="#B82920"/>\n'
            f'    <circle cx="144" cy="382" r="5.5" fill="#E03C31"/>\n'
            f'    <circle cx="404" cy="356" r="6" fill="#D9382E"/><circle cx="418" cy="364" r="5.5" fill="#B82920"/>\n'
            f'    <circle cx="364" cy="380" r="5.5" fill="#E03C31"/>\n'
            f'  </g>\n'
            f'  <path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#5D4738" filter="url(#{fid})"/>'
        )
    elif slug == "bg-meadow-grass":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="258" cy="436" rx="206" ry="30" fill="#467349"/>\n'
            f'    <ellipse cx="258" cy="430" rx="166" ry="18" fill="#5A8A58"/>\n'
            f'    <path d="M 96 428 Q 84 378 72 346 M 114 426 Q 112 384 122 356 M 136 424 Q 130 392 126 368 M 384 424 Q 394 380 408 348 M 404 426 Q 416 388 428 362 M 366 422 Q 370 390 364 368" stroke="#3B6640" stroke-width="5" stroke-linecap="round" fill="none"/>\n'
            f'    <circle cx="72" cy="344" r="7" fill="#F2C94C"/>\n'
            f'    <circle cx="122" cy="354" r="6.5" fill="#C4A1E0"/>\n'
            f'    <circle cx="408" cy="346" r="7" fill="#F2C94C"/>\n'
            f'    <circle cx="428" cy="360" r="6" fill="#F49BB8"/>\n'
            f'  </g>'
        )
    elif slug == "bg-fence-post":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <circle cx="118" cy="378" r="52" fill="#3B684B"/>\n'
            f'    <circle cx="396" cy="382" r="48" fill="#355F45"/>\n'
            f'    <rect x="92" y="344" width="32" height="106" rx="4" fill="#7D624C"/>\n'
            f'    <rect x="384" y="344" width="32" height="106" rx="4" fill="#745A45"/>\n'
            f'    <rect x="66" y="410" width="380" height="22" rx="4" fill="#8C7058"/>\n'
            f'    <rect x="66" y="370" width="380" height="16" rx="3" fill="#7A5F49" opacity="0.88"/>\n'
            f'  </g>'
        )
    elif slug == "bg-birdhouse-post":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <rect x="398" y="256" width="18" height="186" rx="4" fill="#6D5440"/>\n'
            f'    <rect x="364" y="180" width="86" height="84" rx="6" fill="#C9A87C"/>\n'
            f'    <polygon points="350,186 407,132 464,186" fill="#7B4B3A"/>\n'
            f'    <circle cx="407" cy="214" r="15" fill="#2A2420"/>\n'
            f'    <rect x="398" y="238" width="18" height="6" rx="3" fill="#6D5440"/>\n'
            f'    <path d="M 400 416 Q 380 376 402 332 Q 420 296 402 262" stroke="#3D6E4C" stroke-width="5" fill="none" stroke-linecap="round"/>\n'
            f'    <ellipse cx="384" cy="364" rx="12" ry="6" transform="rotate(-24 384 364)" fill="#4D845D"/>\n'
            f'    <ellipse cx="416" cy="322" rx="12" ry="6" transform="rotate(24 416 322)" fill="#4D845D"/>\n'
            f'  </g>\n'
            f'  {_branch_base(fid)}'
        )
    elif slug == "bg-desert-cactus":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 48 432 Q 130 348 228 386 Q 320 340 462 432 Z" fill="#A66B4F" opacity="0.72"/>\n'
            f'    <rect x="92" y="198" width="28" height="230" rx="14" fill="#4F7A54"/>\n'
            f'    <path d="M 92 292 L 66 292 Q 56 292 56 280 L 56 244" stroke="#4F7A54" stroke-width="18" stroke-linecap="round" fill="none"/>\n'
            f'    <path d="M 120 264 L 144 264 Q 154 264 154 252 L 154 224" stroke="#5B8960" stroke-width="16" stroke-linecap="round" fill="none"/>\n'
            f'    <ellipse cx="402" cy="378" rx="22" ry="30" fill="#5B8960"/>\n'
            f'    <ellipse cx="428" cy="356" rx="16" ry="22" transform="rotate(18 428 356)" fill="#6A986F"/>\n'
            f'    <ellipse cx="262" cy="426" rx="166" ry="18" fill="#B8845E"/>\n'
            f'  </g>'
        )
    elif slug == "bg-coastal-rocks":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="264" cy="432" rx="200" ry="20" fill="#3B6E8C"/>\n'
            f'    <path d="M 102 428 Q 146 376 214 396 Q 266 382 324 400 Q 378 378 422 428 Z" fill="#6F7880"/>\n'
            f'    <path d="M 136 428 Q 214 400 318 408 Q 370 404 404 428 Z" fill="#848E96"/>\n'
            f'    <path d="M 118 414 Q 104 374 92 346 M 132 412 Q 128 378 136 352 M 392 414 Q 406 374 418 348" stroke="#8C9B6E" stroke-width="4.5" stroke-linecap="round" fill="none"/>\n'
            f'  </g>'
        )
    elif slug == "bg-moonlit-pines":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 404 94 A 46 46 0 1 0 434 176 A 36 36 0 1 1 404 94 Z" fill="#F2E6C2"/>\n'
            f'    <circle cx="116" cy="112" r="3.5" fill="#F2E6C2" opacity="0.85"/>\n'
            f'    <circle cx="164" cy="88" r="2.8" fill="#F2E6C2" opacity="0.72"/>\n'
            f'    <circle cx="332" cy="96" r="3" fill="#F2E6C2" opacity="0.78"/>\n'
            f'    <polygon points="94,200 54,322 72,322 44,432 144,432 116,322 134,322" fill="#233738"/>\n'
            f'    <polygon points="418,214 380,328 398,328 372,432 464,432 438,328 456,328" fill="#233738"/>\n'
            f'    <polygon points="150,256 118,354 134,354 112,432 188,432 166,354 182,354" fill="#2D4648"/>\n'
            f'  </g>\n'
            f'  <path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#4E3F35" filter="url(#{fid})"/>'
        )
    elif slug == "bg-silver-fern":
        f_left_silver = _fern_frond_svg((152, 424), (144, 344), (104, 266), 6, 22, "#C4D1C8", "#8FA396", opacity=0.90)
        f_right_silver = _fern_frond_svg((360, 424), (368, 344), (408, 266), 6, 22, "#C4D1C8", "#8FA396", opacity=0.90)
        f_left_green = _fern_frond_svg((132, 426), (112, 320), (54, 228), 8, 28, "#26543A", "#3B7050")
        f_right_green = _fern_frond_svg((380, 426), (400, 320), (458, 228), 8, 28, "#26543A", "#3B7050")
        body = (
            f'<g filter="url(#{fid})">\n'
            f"{f_left_silver}\n{f_right_silver}\n{f_left_green}\n{f_right_green}\n"
            f'    <path d="M 164 422 Q 166 382 182 372 C 194 366, 200 382, 188 388 C 180 392, 176 382, 182 378" stroke="#4D825D" stroke-width="6" stroke-linecap="round" fill="none"/>\n'
            f'  </g>\n'
            f'  <path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#5E4939" filter="url(#{fid})"/>'
        )
    elif slug == "bg-nikau-palm":
        n_left = _fern_frond_svg((134, 426), (116, 290), (52, 178), 8, 34, "#2F6644", "#4A825C")
        n_right = _fern_frond_svg((378, 426), (396, 290), (460, 178), 8, 34, "#2F6644", "#4A825C")
        n_top_l = _fern_frond_svg((154, 424), (162, 314), (126, 224), 6, 24, "#427D56", "#5A946E", opacity=0.88)
        n_top_r = _fern_frond_svg((358, 424), (350, 314), (386, 224), 6, 24, "#427D56", "#5A946E", opacity=0.88)
        body = (
            f'<g filter="url(#{fid})">\n'
            f"{n_top_l}\n{n_top_r}\n{n_left}\n{n_right}\n"
            f'  </g>\n'
            f'  <path d="M 88 426 Q 240 404 426 420 L 422 438 Q 240 422 84 442 Z" fill="#634E3C" filter="url(#{fid})"/>'
        )
    elif slug == "bg-ice-shelf":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <polygon points="48,376 112,240 184,334 246,274 334,344 406,226 468,376" fill="#9BC0D6"/>\n'
            f'    <polygon points="112,240 150,348 76,376" fill="#CFE4F0" opacity="0.8"/>\n'
            f'    <polygon points="406,226 446,376 370,356" fill="#CFE4F0" opacity="0.8"/>\n'
            f'    <ellipse cx="264" cy="444" rx="196" ry="20" fill="#2B5B78"/>\n'
            f'    <polygon points="88,424 128,410 402,410 440,424 418,448 110,448" fill="#E6F1F7"/>\n'
            f'    <ellipse cx="264" cy="418" rx="56" ry="5.5" fill="#89B2CC" opacity="0.55"/>\n'
            f"  </g>"
        )
    elif slug == "bg-forest-floor":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <rect x="74" y="132" width="38" height="292" rx="10" fill="#523D2E"/>\n'
            f'    <rect x="400" y="146" width="36" height="278" rx="10" fill="#5B4434"/>\n'
            f'    <path d="M 52 444 Q 158 388 264 402 Q 366 386 464 444 Z" fill="#3D5E3C"/>\n'
            f'    <path d="M 96 444 Q 186 410 264 412 Q 344 410 430 444 Z" fill="#52754B"/>\n'
            f'    <ellipse cx="264" cy="418" rx="56" ry="5.5" fill="#2E452B" opacity="0.55"/>\n'
            f'    <rect x="132" y="396" width="8" height="18" rx="3" fill="#E8DCC6"/>\n'
            f'    <path d="M 122 398 Q 136 382 150 398 Z" fill="#C45C3E"/>\n'
            f'    <ellipse cx="384" cy="426" rx="14" ry="6" transform="rotate(14 384 426)" fill="#C97D42"/>\n'
            f"  </g>"
        )
    elif slug == "bg-sandy-beach":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 48 404 Q 148 344 268 378 Q 372 346 466 404 L 466 434 L 48 434 Z" fill="#467A96"/>\n'
            f'    <path d="M 58 446 Q 156 396 264 408 Q 368 398 456 446 Z" fill="#D4BA8C"/>\n'
            f'    <path d="M 104 446 Q 198 416 328 418 Q 388 424 424 446 Z" fill="#E4CFA4"/>\n'
            f'    <ellipse cx="264" cy="418" rx="54" ry="5.5" fill="#A68B60" opacity="0.5"/>\n'
            f'    <path d="M 104 416 Q 92 368 80 342 M 118 416 Q 114 374 120 348 M 404 416 Q 416 372 428 346" stroke="#8C9B6E" stroke-width="4.5" stroke-linecap="round" fill="none"/>\n'
            f"  </g>"
        )
    elif slug == "scene-pine-tree":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <rect x="238" y="380" width="36" height="84" rx="6" fill="#5D4433"/>\n'
            f'    <polygon points="256,64 166,220 202,220 144,326 188,326 128,412 384,412 324,326 368,326 310,220 346,220" fill="#2B523F"/>\n'
            f'    <polygon points="256,64 256,412 384,412 324,326 368,326 310,220 346,220" fill="#234434" opacity="0.55"/>\n'
            f'  </g>'
        )
    elif slug == "scene-oak-tree":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 228 464 C 234 402, 236 336, 234 274 L 278 274 C 276 336, 278 402, 286 464 Z" fill="#634A37"/>\n'
            f'    <circle cx="176" cy="244" r="76" fill="#356347"/>\n'
            f'    <circle cx="336" cy="248" r="74" fill="#2F5940"/>\n'
            f'    <circle cx="256" cy="170" r="88" fill="#3E7252"/>\n'
            f'    <circle cx="222" cy="238" r="68" fill="#49815E"/>\n'
            f'    <circle cx="298" cy="236" r="64" fill="#3A6B4D"/>\n'
            f'  </g>'
        )
    elif slug == "scene-birch-cluster":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 184 464 L 194 114 L 228 114 L 220 464 Z" fill="#E6E1D6"/>\n'
            f'    <path d="M 284 464 L 276 144 L 308 144 L 318 464 Z" fill="#DDD7CA"/>\n'
            f'    <path d="M 196 176 L 216 174 M 192 246 L 220 242 M 190 318 L 214 316 M 188 388 L 218 384 M 280 204 L 304 202 M 284 282 L 308 280 M 288 358 L 312 356" stroke="#4A453E" stroke-width="5" stroke-linecap="round"/>\n'
            f'    <circle cx="198" cy="126" r="56" fill="#8EA65B"/>\n'
            f'    <circle cx="256" cy="150" r="46" fill="#B5B85A"/>\n'
            f'    <circle cx="312" cy="144" r="52" fill="#7D9952"/>\n'
            f'  </g>'
        )
    elif slug == "scene-autumn-tree":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 232 464 C 236 404, 238 340, 236 280 L 276 280 C 274 340, 276 404, 282 464 Z" fill="#5D4433"/>\n'
            f'    <circle cx="182" cy="248" r="74" fill="#B84A27"/>\n'
            f'    <circle cx="330" cy="252" r="72" fill="#A63E22"/>\n'
            f'    <circle cx="256" cy="176" r="84" fill="#D4762A"/>\n'
            f'    <circle cx="222" cy="240" r="64" fill="#E09434"/>\n'
            f'    <circle cx="294" cy="238" r="60" fill="#C95826"/>\n'
            f'  </g>'
        )
    elif slug == "scene-flowering-bush":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <circle cx="164" cy="376" r="74" fill="#356347"/>\n'
            f'    <circle cx="348" cy="378" r="72" fill="#2F5B41"/>\n'
            f'    <circle cx="256" cy="342" r="90" fill="#3E7353"/>\n'
            f'    <circle cx="256" cy="396" r="82" fill="#467E5C"/>\n'
            f'    <circle cx="176" cy="346" r="11" fill="#F49BB8"/><circle cx="176" cy="346" r="4.5" fill="#FACC15"/>\n'
            f'    <circle cx="246" cy="306" r="12" fill="#F9C5D5"/><circle cx="246" cy="306" r="5" fill="#FACC15"/>\n'
            f'    <circle cx="322" cy="342" r="11" fill="#F49BB8"/><circle cx="322" cy="342" r="4.5" fill="#FACC15"/>\n'
            f'    <circle cx="284" cy="388" r="10" fill="#F9C5D5"/><circle cx="284" cy="388" r="4" fill="#FACC15"/>\n'
            f'    <circle cx="206" cy="396" r="10" fill="#F49BB8"/><circle cx="206" cy="396" r="4" fill="#FACC15"/>\n'
            f'  </g>'
        )
    elif slug == "scene-berry-bush":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <circle cx="168" cy="380" r="72" fill="#234736"/>\n'
            f'    <circle cx="344" cy="382" r="70" fill="#1E3F30"/>\n'
            f'    <circle cx="256" cy="346" r="86" fill="#2B5641"/>\n'
            f'    <circle cx="256" cy="398" r="78" fill="#32624B"/>\n'
            f'    <circle cx="182" cy="356" r="8" fill="#D9382E"/><circle cx="196" cy="368" r="7" fill="#B82920"/>\n'
            f'    <circle cx="254" cy="316" r="8" fill="#E03C31"/><circle cx="270" cy="326" r="7" fill="#B82920"/>\n'
            f'    <circle cx="326" cy="356" r="8" fill="#D9382E"/><circle cx="312" cy="370" r="7" fill="#E03C31"/>\n'
            f'    <circle cx="242" cy="390" r="7.5" fill="#D9382E"/>\n'
            f'  </g>'
        )
    elif slug == "scene-wildflowers":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 212 456 Q 190 368 164 316 M 240 456 Q 232 360 226 294 M 268 456 Q 278 364 292 302 M 298 456 Q 322 374 348 326" stroke="#3E6E46" stroke-width="8" stroke-linecap="round" fill="none"/>\n'
            f'    <path d="M 222 456 Q 198 410 176 384 M 288 456 Q 312 406 336 382" stroke="#528658" stroke-width="7" stroke-linecap="round" fill="none"/>\n'
            f'    <circle cx="164" cy="312" r="16" fill="#F2C94C"/><circle cx="164" cy="312" r="6" fill="#8C5A2B"/>\n'
            f'    <circle cx="226" cy="290" r="15" fill="#C4A1E0"/><circle cx="226" cy="290" r="5.5" fill="#FACC15"/>\n'
            f'    <circle cx="292" cy="298" r="16" fill="#F49BB8"/><circle cx="292" cy="298" r="6" fill="#FACC15"/>\n'
            f'    <circle cx="348" cy="322" r="14" fill="#F2C94C"/><circle cx="348" cy="322" r="5.5" fill="#8C5A2B"/>\n'
            f'  </g>'
        )
    elif slug == "scene-mossy-boulder":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 104 446 C 102 356, 174 316, 256 322 C 344 328, 412 366, 408 446 Z" fill="#6F777E"/>\n'
            f'    <path d="M 136 446 C 144 378, 212 352, 286 364 C 348 374, 386 402, 392 446 Z" fill="#848D94"/>\n'
            f'    <path d="M 148 352 C 186 324, 248 318, 296 332 C 264 352, 206 358, 148 352 Z" fill="#4D7E54"/>\n'
            f'  </g>'
        )
    elif slug == "scene-toadstools":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <rect x="208" y="346" width="38" height="106" rx="14" fill="#EFE6D5"/>\n'
            f'    <path d="M 144 354 C 148 268, 306 268, 310 354 Z" fill="#D43B2E"/>\n'
            f'    <circle cx="196" cy="316" r="11" fill="#F4EFE6"/><circle cx="252" cy="306" r="13" fill="#F4EFE6"/><circle cx="276" cy="336" r="8" fill="#F4EFE6"/>\n'
            f'    <rect x="312" y="384" width="26" height="68" rx="10" fill="#E6DBC6"/>\n'
            f'    <path d="M 272 390 C 276 334, 374 334, 378 390 Z" fill="#C43326"/>\n'
            f'    <circle cx="312" cy="364" r="7.5" fill="#F4EFE6"/><circle cx="346" cy="372" r="6" fill="#F4EFE6"/>\n'
            f'  </g>'
        )
    elif slug == "scene-crescent-moon":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 284 128 A 104 104 0 1 0 354 316 A 82 82 0 1 1 284 128 Z" fill="#F2E6C2"/>\n'
            f'    <polygon points="348,140 354,156 370,162 354,168 348,184 342,168 326,162 342,156" fill="#F4ECCE"/>\n'
            f'    <circle cx="388" cy="224" r="7" fill="#F2E6C2" opacity="0.88"/>\n'
            f'    <circle cx="144" cy="186" r="6" fill="#F2E6C2" opacity="0.80"/>\n'
            f'  </g>'
        )
    elif slug == "scene-clouds":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 116 308 C 86 308, 74 274, 96 254 C 102 214, 152 194, 190 214 C 218 176, 286 176, 314 218 C 358 212, 398 242, 392 282 C 398 300, 384 308, 362 308 Z" fill="#E8E4DA"/>\n'
            f'    <path d="M 148 332 C 122 332, 114 302, 134 286 C 144 252, 192 242, 224 258 C 254 228, 312 232, 336 268 C 372 266, 404 290, 398 318 C 396 328, 382 332, 364 332 Z" fill="#F2EFE6" opacity="0.92"/>\n'
            f'  </g>'
        )
    elif slug == "scene-silver-fern":
        f1 = _fern_frond_svg((254, 456), (222, 314), (170, 176), 7, 32, "#C4D1C8", "#8FA396", opacity=0.92)
        f2 = _fern_frond_svg((250, 456), (190, 336), (86, 238), 8, 34, "#244F38", "#3B6E50")
        f3 = _fern_frond_svg((262, 456), (322, 336), (426, 238), 8, 34, "#2B5E42", "#437B5A")
        f4 = _fern_frond_svg((258, 456), (288, 318), (344, 188), 7, 28, "#346D4D", "#4D8866")
        body = (
            f'<g filter="url(#{fid})">\n'
            f"{f1}\n{f2}\n{f3}\n{f4}\n"
            f'    <path d="M 256 456 Q 252 372 268 322 C 278 294, 308 304, 298 328 C 290 342, 272 334, 280 318" stroke="#4D825D" stroke-width="10" stroke-linecap="round" fill="none"/>\n'
            f"  </g>"
        )
    elif slug == "scene-cabbage-tree":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 244 464 L 246 286 L 266 286 L 270 464 Z" fill="#7A6552"/>\n'
            f'    <path d="M 254 304 L 194 218 L 210 210 L 260 288 Z" fill="#6E5A48"/>\n'
            f'    <path d="M 256 300 L 316 206 L 332 214 L 264 294 Z" fill="#7A6552"/>\n'
            f'    <g fill="#4A7A4E">\n'
            f'      <path d="M 196 214 Q 134 196 108 214 Q 146 218 196 220 Z"/>\n'
            f'      <path d="M 198 212 Q 148 164 134 140 Q 168 170 202 212 Z"/>\n'
            f'      <path d="M 202 210 Q 196 144 206 118 Q 214 156 208 210 Z"/>\n'
            f'      <path d="M 206 212 Q 248 168 270 156 Q 242 184 208 218 Z"/>\n'
            f'      <path d="M 198 220 Q 154 240 132 266 Q 168 248 202 224 Z"/>\n'
            f"    </g>\n"
            f'    <g fill="#5B8E5A">\n'
            f'      <path d="M 322 210 Q 384 190 410 208 Q 372 212 322 216 Z"/>\n'
            f'      <path d="M 320 208 Q 368 158 384 134 Q 350 166 316 208 Z"/>\n'
            f'      <path d="M 316 206 Q 318 140 308 114 Q 302 152 310 206 Z"/>\n'
            f'      <path d="M 314 210 Q 272 164 252 154 Q 278 182 312 214 Z"/>\n'
            f'      <path d="M 322 216 Q 366 238 388 262 Q 352 244 318 220 Z"/>\n'
            f"    </g>\n"
            f'    <circle cx="204" cy="214" r="10" fill="#3B6440"/><circle cx="318" cy="210" r="10" fill="#3B6440"/>\n'
            f"  </g>"
        )
    elif slug == "scene-pond":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="256" cy="396" rx="228" ry="62" fill="#4B6E4A"/>\n'
            f'    <ellipse cx="256" cy="394" rx="204" ry="48" fill="#3B6E8C"/>\n'
            f'    <ellipse cx="256" cy="390" rx="164" ry="32" fill="#528CAE"/>\n'
            f'    <path d="M 118 392 Q 186 382 256 392 Q 326 402 394 390" stroke="#D9E8F2" stroke-width="4" stroke-linecap="round" fill="none" opacity="0.68"/>\n'
            f'    <ellipse cx="106" cy="384" rx="24" ry="10" fill="#4A8058"/>\n'
            f'    <ellipse cx="404" cy="388" rx="26" ry="11" fill="#3D6B4A"/>\n'
            f'    <path d="M 74 378 Q 62 326 52 292 M 88 378 Q 86 332 94 298 M 436 380 Q 448 326 458 292" stroke="#3D6B4A" stroke-width="5.5" stroke-linecap="round" fill="none"/>\n'
            f'    <rect x="48" y="298" width="10" height="28" rx="5" transform="rotate(-12 53 312)" fill="#6D472B"/>\n'
            f'    <rect x="452" y="298" width="10" height="28" rx="5" transform="rotate(12 457 312)" fill="#6D472B"/>\n'
            f"  </g>"
        )
    elif slug == "scene-coastal-rock":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="256" cy="436" rx="228" ry="42" fill="#3B6E8C"/>\n'
            f'    <path d="M 44 434 L 78 336 Q 168 320 256 326 Q 348 320 434 338 L 468 434 Z" fill="#68727A"/>\n'
            f'    <path d="M 96 432 L 122 346 Q 214 332 332 338 L 398 358 L 424 432 Z" fill="#7F8A92"/>\n'
            f'    <path d="M 88 340 Q 170 326 256 330 Q 344 326 420 342" stroke="#9AA5AD" stroke-width="5" stroke-linecap="round" fill="none" opacity="0.6"/>\n'
            f'    <ellipse cx="144" cy="408" rx="28" ry="11" fill="#545E66"/>\n'
            f'    <ellipse cx="366" cy="412" rx="30" ry="12" fill="#5D6770"/>\n'
            f"  </g>"
        )
    elif slug == "scene-ice-floe":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="256" cy="434" rx="228" ry="44" fill="#2B5B78"/>\n'
            f'    <polygon points="44,358 92,332 420,332 468,360 442,432 70,432" fill="#9BC3DA"/>\n'
            f'    <polygon points="56,350 98,328 414,328 456,352 418,376 94,376" fill="#E6F1F7"/>\n'
            f'    <polygon points="82,366 138,366 124,422 72,418" fill="#7AA7C4" opacity="0.65"/>\n'
            f'    <polygon points="366,368 430,368 416,422 354,420" fill="#82AFCB" opacity="0.65"/>\n'
            f'    <path d="M 106 438 Q 186 428 256 438 Q 332 448 408 436" stroke="#CFE4F0" stroke-width="4" stroke-linecap="round" fill="none" opacity="0.65"/>\n'
            f"  </g>"
        )
    elif slug == "scene-fallen-log":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="256" cy="434" rx="224" ry="34" fill="#466341"/>\n'
            f'    <path d="M 52 362 Q 256 336 458 358 L 450 434 Q 256 416 58 434 Z" fill="#634A37"/>\n'
            f'    <ellipse cx="58" cy="398" rx="18" ry="34" fill="#8C6E52"/>\n'
            f'    <ellipse cx="58" cy="398" rx="9" ry="18" fill="#634A37"/>\n'
            f'    <path d="M 104 358 Q 182 340 256 346 Q 334 340 412 356 Q 332 370 256 368 Q 180 370 104 358 Z" fill="#5A8252"/>\n'
            f'    <rect x="386" y="326" width="12" height="28" rx="4" fill="#E8DCC6"/>\n'
            f'    <path d="M 368 330 Q 392 304 416 330 Z" fill="#C45C3E"/>\n'
            f'    <rect x="116" y="336" width="10" height="22" rx="4" fill="#E8DCC6"/>\n'
            f'    <path d="M 102 340 Q 121 320 140 340 Z" fill="#D17842"/>\n'
            f"  </g>"
        )
    elif slug == "music-notes":
        body = (
            f'<g fill="#4ADE80" filter="url(#{fid})" opacity="0.95">\n'
            f'    <circle cx="136" cy="206" r="7"/>\n'
            f'    <rect x="141" y="176" width="4" height="30" rx="2"/>\n'
            f'    <path d="M 141 176 L 164 170 L 164 177 L 141 183 Z"/>\n'
            f'    <circle cx="159" cy="198" r="6.5"/>\n'
            f'    <rect x="161" y="170" width="4" height="28" rx="2"/>\n'
            f'    <circle cx="106" cy="240" r="5.5"/>\n'
            f'    <rect x="110" y="218" width="3.5" height="22" rx="1.5"/>\n'
            f'    <path d="M 110 218 L 122 214 L 122 220 L 110 224 Z"/>\n'
            f"  </g>"
        )
    elif slug == "sparkles":
        body = (
            f'<g fill="#FACC15" filter="url(#{fid})">\n'
            f'    <path d="M 134 152 L 138 164 L 150 168 L 138 172 L 134 184 L 130 172 L 118 168 L 130 164 Z"/>\n'
            f'    <path d="M 382 184 L 385 193 L 394 196 L 385 199 L 382 208 L 379 199 L 370 196 L 379 193 Z"/>\n'
            f'    <path d="M 114 256 L 116 263 L 123 265 L 116 267 L 114 274 L 112 267 L 105 265 L 112 263 Z" fill="#FDE68A"/>\n'
            f"  </g>"
        )
    elif slug == "snowflakes":
        body = (
            f'<g stroke="#E2EFFA" stroke-width="3.5" stroke-linecap="round" filter="url(#{fid})">\n'
            f'    <g transform="translate(132 162)"><line x1="-12" y1="0" x2="12" y2="0"/><line x1="0" y1="-12" x2="0" y2="12"/><line x1="-8" y1="-8" x2="8" y2="8"/><line x1="-8" y1="8" x2="8" y2="-8"/></g>\n'
            f'    <g transform="translate(384 182)"><line x1="-10" y1="0" x2="10" y2="0"/><line x1="0" y1="-10" x2="0" y2="10"/><line x1="-7" y1="-7" x2="7" y2="7"/><line x1="-7" y1="7" x2="7" y2="-7"/></g>\n'
            f'    <g transform="translate(114 274)"><line x1="-8" y1="0" x2="8" y2="0"/><line x1="0" y1="-8" x2="0" y2="8"/></g>\n'
            f"  </g>"
        )
    elif slug == "raindrops":
        body = (
            f'<g fill="#60A5FA" filter="url(#{fid})">\n'
            f'    <path d="M 128 148 Q 138 164 128 172 Q 118 164 128 148 Z"/>\n'
            f'    <path d="M 382 166 Q 391 180 382 188 Q 373 180 382 166 Z"/>\n'
            f'    <path d="M 110 236 Q 118 248 110 255 Q 102 248 110 236 Z"/>\n'
            f'    <path d="M 398 248 Q 406 260 398 267 Q 390 260 398 248 Z"/>\n'
            f"  </g>"
        )
    elif slug == "butterfly":
        body = (
            f'<g transform="translate(114 182) rotate(-14)" filter="url(#{fid})">\n'
            f'    <ellipse cx="-10" cy="-6" rx="13" ry="10" fill="#F59E0B"/>\n'
            f'    <ellipse cx="10" cy="-6" rx="13" ry="10" fill="#FBBF24"/>\n'
            f'    <ellipse cx="-8" cy="8" rx="9" ry="7" fill="#EA580C"/>\n'
            f'    <ellipse cx="8" cy="8" rx="9" ry="7" fill="#F97316"/>\n'
            f'    <rect x="-2" y="-12" width="4" height="26" rx="2" fill="#24201E"/>\n'
            f"  </g>"
        )
    elif slug == "scarf":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 192 268 Q 244 290 302 266 L 296 286 Q 244 308 190 286 Z" fill="#D9382E"/>\n'
            f'    <path d="M 212 276 L 222 278 L 220 293 L 210 291 Z" fill="#F5C451"/>\n'
            f'    <path d="M 248 282 L 258 282 L 258 297 L 248 297 Z" fill="#F5C451"/>\n'
            f'    <path d="M 196 282 L 178 334 L 200 338 L 214 288 Z" fill="#B82920"/>\n'
            f"  </g>"
        )
    elif slug == "bowtie":
        body = (
            f'<g transform="translate(206 276)" filter="url(#{fid})">\n'
            f'    <polygon points="0,0 -22,-13 -22,13" fill="#2E7D52"/>\n'
            f'    <polygon points="0,0 22,-13 22,13" fill="#3B9B67"/>\n'
            f'    <rect x="-6" y="-7" width="12" height="14" rx="4" fill="#1F5C3B"/>\n'
            f"  </g>"
        )
    elif slug == "bandana":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 192 268 Q 238 286 284 268 L 224 328 Z" fill="#C9342B"/>\n'
            f'    <circle cx="222" cy="292" r="3" fill="#F4EFE6"/>\n'
            f'    <circle cx="236" cy="286" r="2.5" fill="#F4EFE6"/>\n'
            f'    <circle cx="212" cy="282" r="2.5" fill="#F4EFE6"/>\n'
            f"  </g>"
        )
    elif slug == "necktie":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <polygon points="204,274 220,274 216,288 208,288" fill="#1E3A5F"/>\n'
            f'    <polygon points="208,286 216,286 222,342 212,354 202,342" fill="#264C7C"/>\n'
            f'    <path d="M 206 306 L 218 302 M 204 324 L 220 320" stroke="#EAB308" stroke-width="4"/>\n'
            f"  </g>"
        )
    elif slug == "beanie":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <circle cx="256" cy="138" r="10" fill="#F4EFE6"/>\n'
            f'    <path d="M 208 186 C 212 146, 292 142, 300 184 Z" fill="#2563EB"/>\n'
            f'    <rect x="204" y="178" width="100" height="17" rx="8" fill="#EAB308"/>\n'
            f"  </g>"
        )
    elif slug == "beret":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 198 176 C 204 142, 286 136, 306 168 C 312 178, 294 186, 250 184 C 218 184, 196 184, 198 176 Z" fill="#8B2635"/>\n'
            f'    <path d="M 250 144 L 256 132" stroke="#5E1722" stroke-width="5" stroke-linecap="round"/>\n'
            f"  </g>"
        )
    elif slug == "umbrella":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <line x1="262" y1="112" x2="262" y2="262" stroke="#5A4636" stroke-width="5" stroke-linecap="round"/>\n'
            f'    <path d="M 164 134 C 174 74, 350 74, 360 134 Q 312 118 262 134 Q 212 118 164 134 Z" fill="#E03C31"/>\n'
            f'    <path d="M 224 128 C 232 82, 292 82, 300 128 Q 262 118 224 128 Z" fill="#F4EFE6"/>\n'
            f'    <circle cx="136" cy="170" r="4" fill="#60A5FA"/>\n'
            f'    <circle cx="384" cy="186" r="4" fill="#60A5FA"/>\n'
            f'    <circle cx="150" cy="212" r="3.5" fill="#60A5FA"/>\n'
            f"  </g>"
        )
    elif slug == "top-hat":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <rect x="218" y="106" width="72" height="68" rx="6" fill="#23262A"/>\n'
            f'    <rect x="218" y="156" width="72" height="12" fill="#C9342B"/>\n'
            f'    <rect x="196" y="168" width="116" height="12" rx="6" fill="#1A1D21"/>\n'
            f"  </g>"
        )
    elif slug == "crown":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <polygon points="214,178 218,134 238,154 254,126 270,154 290,134 294,178" fill="#EAB308"/>\n'
            f'    <rect x="214" y="170" width="80" height="12" rx="4" fill="#CA8A04"/>\n'
            f'    <circle cx="254" cy="162" r="5.5" fill="#D9382E"/>\n'
            f'    <circle cx="232" cy="164" r="4" fill="#2563EB"/>\n'
            f'    <circle cx="276" cy="164" r="4" fill="#2563EB"/>\n'
            f"  </g>"
        )
    elif slug == "sun-hat":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="254" cy="176" rx="74" ry="13" fill="#E6C98C"/>\n'
            f'    <path d="M 212 174 C 216 138, 292 138, 296 174 Z" fill="#D9B773"/>\n'
            f'    <rect x="213" y="162" width="82" height="10" rx="3" fill="#2A8C82"/>\n'
            f"  </g>"
        )
    elif slug == "santa-hat":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 206 180 C 216 128, 286 122, 326 164 L 298 180 Z" fill="#D9382E"/>\n'
            f'    <rect x="200" y="172" width="106" height="18" rx="9" fill="#F4EFE6"/>\n'
            f'    <circle cx="328" cy="168" r="11" fill="#F4EFE6"/>\n'
            f"  </g>"
        )
    elif slug == "party-hat":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <polygon points="218,180 254,104 290,180" fill="#7C3AED"/>\n'
            f'    <circle cx="254" cy="136" r="5" fill="#FACC15"/>\n'
            f'    <circle cx="240" cy="160" r="5" fill="#F472B6"/>\n'
            f'    <circle cx="268" cy="162" r="5" fill="#4ADE80"/>\n'
            f'    <circle cx="254" cy="102" r="9" fill="#FACC15"/>\n'
            f"  </g>"
        )
    elif slug == "wizard-hat":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <ellipse cx="254" cy="178" rx="68" ry="12" fill="#1E2952"/>\n'
            f'    <path d="M 214 176 L 264 94 L 294 176 Z" fill="#2A3970"/>\n'
            f'    <path d="M 254 134 L 257 142 L 265 144 L 257 146 L 254 154 L 251 146 L 243 144 L 251 142 Z" fill="#FACC15"/>\n'
            f'    <circle cx="236" cy="162" r="3.5" fill="#FDE68A"/>\n'
            f"  </g>"
        )
    elif slug == "baseball-cap":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 210 182 C 214 140, 294 140, 298 182 Z" fill="#2E6F4E"/>\n'
            f'    <path d="M 214 176 Q 174 174 166 188 Q 196 190 236 184 Z" fill="#1E4D35"/>\n'
            f'    <circle cx="254" cy="144" r="5" fill="#EAB308"/>\n'
            f"  </g>"
        )
    elif slug == "flower-crown":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 206 180 Q 254 166 302 180" stroke="#3D6B4A" stroke-width="8" stroke-linecap="round" fill="none"/>\n'
            f'    <circle cx="220" cy="174" r="9" fill="#F9A8D4"/><circle cx="220" cy="174" r="4" fill="#FACC15"/>\n'
            f'    <circle cx="254" cy="168" r="10" fill="#F4EFE6"/><circle cx="254" cy="168" r="4.5" fill="#F59E0B"/>\n'
            f'    <circle cx="288" cy="174" r="9" fill="#C4B5FD"/><circle cx="288" cy="174" r="4" fill="#FACC15"/>\n'
            f"  </g>"
        )
    elif slug == "chef-hat":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <circle cx="226" cy="134" r="22" fill="#F4EFE6"/>\n'
            f'    <circle cx="254" cy="124" r="24" fill="#FAF7F0"/>\n'
            f'    <circle cx="282" cy="134" r="22" fill="#F4EFE6"/>\n'
            f'    <rect x="216" y="148" width="76" height="32" rx="6" fill="#EAE2D3"/>\n'
            f"  </g>"
        )
    elif slug == "detective-cap":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <path d="M 212 180 C 216 142, 292 142, 296 180 Z" fill="#8B7355"/>\n'
            f'    <path d="M 216 176 L 178 186 L 218 186 Z" fill="#6E5A42"/>\n'
            f'    <path d="M 292 176 L 328 186 L 290 186 Z" fill="#6E5A42"/>\n'
            f'    <circle cx="254" cy="146" r="5" fill="#4F3F2E"/>\n'
            f"  </g>"
        )
    elif slug == "sunglasses":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <rect x="210" y="222" width="34" height="20" rx="6" fill="#18181B"/>\n'
            f'    <path d="M 216 226 L 226 226 L 220 238 L 214 238 Z" fill="#38BDF8" opacity="0.45"/>\n'
            f'    <line x1="244" y1="229" x2="274" y2="225" stroke="#18181B" stroke-width="4" stroke-linecap="round"/>\n'
            f"  </g>"
        )
    elif slug == "monocle":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <circle cx="228" cy="232" r="15" fill="#38BDF8" fill-opacity="0.18" stroke="#D4A024" stroke-width="4"/>\n'
            f'    <path d="M 241 241 Q 252 266 244 294" stroke="#D4A024" stroke-width="2.5" stroke-dasharray="4 3" fill="none"/>\n'
            f"  </g>"
        )
    elif slug == "round-glasses":
        body = (
            f'<g filter="url(#{fid})">\n'
            f'    <circle cx="228" cy="232" r="15" fill="#F4EFE6" fill-opacity="0.16" stroke="#5A391E" stroke-width="4.5"/>\n'
            f'    <line x1="243" y1="230" x2="274" y2="226" stroke="#5A391E" stroke-width="4" stroke-linecap="round"/>\n'
            f"  </g>"
        )
    elif slug == "coffee":
        body = (
            f'<g transform="translate(132 368)" filter="url(#{fid})">\n'
            f'    <path d="M 10 -6 Q 6 -16 12 -24" stroke="#E5E0D5" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.7"/>\n'
            f'    <path d="M 22 -8 Q 18 -18 24 -26" stroke="#E5E0D5" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.7"/>\n'
            f'    <rect x="0" y="0" width="32" height="36" rx="6" fill="#F4EFE6"/>\n'
            f'    <path d="M 32 7 C 44 7, 44 26, 32 26" stroke="#F4EFE6" stroke-width="5" fill="none"/>\n'
            f'    <rect x="4" y="10" width="24" height="10" rx="2" fill="#D97736"/>\n'
            f"  </g>"
        )
    elif slug == "book":
        body = (
            f'<g transform="translate(116 376)" filter="url(#{fid})">\n'
            f'    <path d="M 0 12 Q 16 4 30 12 L 30 34 Q 16 26 0 34 Z" fill="#F4EFE6"/>\n'
            f'    <path d="M 30 12 Q 44 4 60 12 L 60 34 Q 44 26 30 34 Z" fill="#EAE2D3"/>\n'
            f'    <path d="M -3 14 L 30 36 L 63 14 L 63 38 L 30 40 L -3 38 Z" fill="#2E6F4E" opacity="0.9"/>\n'
            f"  </g>"
        )
    elif slug == "lantern":
        body = (
            f'<g transform="translate(118 352)" filter="url(#{fid})">\n'
            f'    <path d="M 14 0 C 14 -10, 30 -10, 30 0" stroke="#B8862B" stroke-width="3.5" fill="none"/>\n'
            f'    <rect x="10" y="0" width="24" height="8" rx="3" fill="#B8862B"/>\n'
            f'    <rect x="12" y="8" width="20" height="32" rx="4" fill="#FDE047" opacity="0.9"/>\n'
            f'    <rect x="8" y="40" width="28" height="8" rx="3" fill="#9A6E1F"/>\n'
            f"  </g>"
        )
    elif slug == "binoculars":
        body = (
            f'<g transform="translate(116 378)" filter="url(#{fid})">\n'
            f'    <rect x="4" y="6" width="16" height="28" rx="5" fill="#2A2E33"/>\n'
            f'    <rect x="26" y="6" width="16" height="28" rx="5" fill="#2A2E33"/>\n'
            f'    <rect x="18" y="14" width="10" height="8" fill="#475569"/>\n'
            f'    <circle cx="12" cy="30" r="6" fill="#38BDF8" opacity="0.7"/>\n'
            f'    <circle cx="34" cy="30" r="6" fill="#38BDF8" opacity="0.7"/>\n'
            f"  </g>"
        )
    elif slug == "pumpkin":
        body = (
            f'<g transform="translate(116 372)" filter="url(#{fid})">\n'
            f'    <path d="M 24 6 Q 26 -4 32 -2" stroke="#3D6B4A" stroke-width="5" stroke-linecap="round" fill="none"/>\n'
            f'    <ellipse cx="14" cy="24" rx="12" ry="18" fill="#D95F18"/>\n'
            f'    <ellipse cx="34" cy="24" rx="12" ry="18" fill="#D95F18"/>\n'
            f'    <ellipse cx="24" cy="24" rx="13" ry="19" fill="#EA721C"/>\n'
            f"  </g>"
        )
    elif slug == "cane":
        body = (
            f'<g transform="translate(190 318) rotate(-10 12 96)" filter="url(#{fid})">\n'
            f'    <path d="M 14 96 L 14 26 C 14 6, 38 6, 38 24" stroke="#6D4024" stroke-width="9" stroke-linecap="round" fill="none"/>\n'
            f'    <path d="M 14 26 C 14 6, 38 6, 38 24" stroke="#D9A738" stroke-width="9" stroke-linecap="round" fill="none"/>\n'
            f'    <line x1="14" y1="88" x2="14" y2="98" stroke="#D9A738" stroke-width="9" stroke-linecap="round"/>\n'
            f"  </g>"
        )
    elif slug == "candy-cane":
        body = (
            f'<g transform="translate(188 316) rotate(-10 14 98)" filter="url(#{fid})">\n'
            f'    <path d="M 14 98 L 14 26 C 14 4, 42 4, 42 26" stroke="#F4EFE6" stroke-width="11" stroke-linecap="round" fill="none"/>\n'
            f'    <path d="M 14 98 L 14 26 C 14 4, 42 4, 42 26" stroke="#D9382E" stroke-width="11" stroke-dasharray="9 11" stroke-linecap="butt" fill="none"/>\n'
            f'    <circle cx="14" cy="48" r="6" fill="#3D6B4A"/>\n'
            f'    <circle cx="22" cy="52" r="5" fill="#2E593B"/>\n'
            f'    <circle cx="17" cy="48" r="3.5" fill="#D9382E"/>\n'
            f"  </g>"
        )
    else:
        raise ValueError(f"Unknown prop slug: {slug}")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    <filter id="{fid}" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="2" dy="3" stdDeviation="2.5" flood-color="#000000" flood-opacity="0.28"/>
    </filter>
  </defs>
  {body}
</svg>
"""
    cat = prop.get("category")
    prop_amp = 4.0 if cat == "scene" else (6.2 if cat in ("natural", "backdrop", "scenery") else 2.6)
    return apply_handcut(svg, slug, prop_amp, is_bird=False)


def _bird_layers(sp: dict[str, Any], sid: str) -> tuple[str, str]:
    """Build stacked paper-cut SVG layers (back-to-front) for one bird."""
    arch = sp.get("archetype", "songbird")
    body = sp["body"]
    wing = sp["wing"]
    tail = sp.get("tail", wing)
    tail_tip = sp.get("tail_tip")
    tail_style = sp.get("tail_style")
    belly = sp.get("belly")
    flank = sp.get("flank")
    undertail = sp.get("undertail")
    hood = sp.get("hood")
    throat = sp.get("throat")
    wattle = sp.get("wattle")
    crest = sp.get("crest")
    ear_tufts = sp.get("ear_tufts")
    breast_band = sp.get("breast_band")
    breast_patch = sp.get("breast_patch")
    mask = sp.get("mask")
    cap = sp.get("cap")
    crown_patch = sp.get("crown_patch")
    nape = sp.get("nape")
    wing_bar = sp.get("wing_bar")
    wing_patch = sp.get("wing_patch")
    epaulet = sp.get("epaulet")
    breast_streaks = sp.get("breast_streaks")
    speckles = sp.get("speckles")
    eye_ring = sp.get("eye_ring")
    eye_color = sp.get("eye_color", "#141414")
    beak_style = sp.get("beak_style")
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
    elif arch == "hummingbird":
        parts.append(
            f'<g stroke="{legs}" stroke-width="6" stroke-linecap="round">'
            f'<line x1="248" y1="362" x2="244" y2="404"/>'
            f'<line x1="268" y1="362" x2="270" y2="404"/>'
            f"</g>"
        )
    elif arch == "hawk":
        parts.append(
            f'<g stroke="{legs}" stroke-width="12" stroke-linecap="round">'
            f'<line x1="248" y1="362" x2="242" y2="418"/>'
            f'<line x1="286" y1="362" x2="286" y2="418"/>'
            f"</g>"
        )
    elif arch == "heron":
        parts.append(
            f'<g stroke="{legs}" stroke-width="7.5" stroke-linecap="round">'
            f'<line x1="256" y1="334" x2="248" y2="434"/>'
            f'<line x1="286" y1="334" x2="288" y2="434"/>'
            f"</g>"
        )
    elif arch == "duck":
        parts.append(
            f'<g stroke="{legs}" stroke-width="11" stroke-linecap="round">'
            f'<line x1="250" y1="364" x2="244" y2="414"/>'
            f'<line x1="284" y1="364" x2="286" y2="414"/>'
            f'<line x1="230" y1="414" x2="256" y2="414"/>'
            f'<line x1="272" y1="414" x2="298" y2="414"/>'
            f"</g>"
        )
    elif arch == "shorebird":
        parts.append(
            f'<g stroke="{legs}" stroke-width="7.5" stroke-linecap="round">'
            f'<line x1="252" y1="342" x2="244" y2="430"/>'
            f'<line x1="284" y1="342" x2="286" y2="430"/>'
            f"</g>"
        )
    elif arch == "gamebird":
        parts.append(
            f'<g stroke="{legs}" stroke-width="11" stroke-linecap="round">'
            f'<line x1="248" y1="364" x2="242" y2="422"/>'
            f'<line x1="282" y1="364" x2="284" y2="422"/>'
            f"</g>"
        )
    elif arch == "gull":
        parts.append(
            f'<g stroke="{legs}" stroke-width="9" stroke-linecap="round">'
            f'<line x1="250" y1="354" x2="244" y2="418"/>'
            f'<line x1="284" y1="354" x2="286" y2="418"/>'
            f'<line x1="232" y1="418" x2="254" y2="418"/>'
            f'<line x1="274" y1="418" x2="296" y2="418"/>'
            f"</g>"
        )
    elif arch == "alcid":
        parts.append(
            f'<g stroke="{legs}" stroke-width="10" stroke-linecap="round">'
            f'<line x1="246" y1="378" x2="242" y2="418"/>'
            f'<line x1="280" y1="378" x2="282" y2="418"/>'
            f'<line x1="228" y1="418" x2="254" y2="418"/>'
            f'<line x1="268" y1="418" x2="294" y2="418"/>'
            f"</g>"
        )
    elif arch == "pelican":
        parts.append(
            f'<g stroke="{legs}" stroke-width="11" stroke-linecap="round">'
            f'<line x1="254" y1="368" x2="248" y2="420"/>'
            f'<line x1="288" y1="368" x2="290" y2="420"/>'
            f'<line x1="234" y1="420" x2="262" y2="420"/>'
            f'<line x1="276" y1="420" x2="304" y2="420"/>'
            f"</g>"
        )
    elif arch == "kiwi":
        parts.append(
            f'<g stroke="{legs}" stroke-width="13" stroke-linecap="round">'
            f'<line x1="262" y1="362" x2="254" y2="422"/>'
            f'<line x1="302" y1="362" x2="304" y2="422"/>'
            f'<line x1="234" y1="422" x2="266" y2="422"/>'
            f'<line x1="286" y1="422" x2="318" y2="422"/>'
            f"</g>"
        )
    elif arch == "parrot":
        parts.append(
            f'<g stroke="{legs}" stroke-width="11" stroke-linecap="round">'
            f'<line x1="246" y1="364" x2="240" y2="418"/>'
            f'<line x1="280" y1="364" x2="282" y2="418"/>'
            f"</g>"
        )
    elif arch == "kakapo":
        parts.append(
            f'<g stroke="{legs}" stroke-width="13" stroke-linecap="round">'
            f'<line x1="248" y1="372" x2="244" y2="420"/>'
            f'<line x1="288" y1="372" x2="290" y2="420"/>'
            f'<line x1="228" y1="420" x2="258" y2="420"/>'
            f'<line x1="274" y1="420" x2="304" y2="420"/>'
            f"</g>"
        )
    elif arch == "takahe":
        parts.append(
            f'<g stroke="{legs}" stroke-width="15" stroke-linecap="round">'
            f'<line x1="252" y1="360" x2="246" y2="424"/>'
            f'<line x1="294" y1="360" x2="296" y2="424"/>'
            f'<line x1="228" y1="424" x2="260" y2="424"/>'
            f'<line x1="280" y1="424" x2="312" y2="424"/>'
            f"</g>"
        )
    elif arch == "weka":
        parts.append(
            f'<g stroke="{legs}" stroke-width="13" stroke-linecap="round">'
            f'<line x1="252" y1="364" x2="246" y2="422"/>'
            f'<line x1="292" y1="364" x2="294" y2="422"/>'
            f'<line x1="228" y1="422" x2="260" y2="422"/>'
            f'<line x1="278" y1="422" x2="310" y2="422"/>'
            f"</g>"
        )
    elif arch == "falcon":
        parts.append(
            f'<g stroke="{legs}" stroke-width="11" stroke-linecap="round">'
            f'<line x1="242" y1="366" x2="236" y2="424"/>'
            f'<line x1="282" y1="366" x2="284" y2="424"/>'
            f'<line x1="220" y1="424" x2="250" y2="424"/>'
            f'<line x1="270" y1="424" x2="300" y2="424"/>'
            f"</g>"
        )
    elif arch == "honeyeater":
        parts.append(
            f'<g stroke="{legs}" stroke-width="9.5" stroke-linecap="round">'
            f'<line x1="256" y1="358" x2="246" y2="418"/>'
            f'<line x1="288" y1="358" x2="284" y2="418"/>'
            f"</g>"
        )
    elif arch == "penguin":
        parts.append(
            f'<g stroke="{legs}" stroke-width="11" stroke-linecap="round">'
            f'<line x1="248" y1="386" x2="244" y2="422"/>'
            f'<line x1="282" y1="386" x2="284" y2="422"/>'
            f'<line x1="228" y1="422" x2="258" y2="422"/>'
            f'<line x1="270" y1="422" x2="300" y2="422"/>'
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
        if tail_tip:
            parts.append(f'<path d="M 432 392 L 468 416 L 448 438 L 412 414 Z" fill="{tail_tip}"/>')
    elif arch == "owl":
        parts.append(f'<path d="M 294 352 L 360 416 L 326 428 L 268 372 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "crow":
        parts.append(f'<path d="M 336 320 L 438 392 L 414 420 L 314 352 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "hummingbird":
        parts.append(
            f'<path d="M 306 324 L 392 384 L 368 390 L 382 414 L 292 352 Z" fill="{tail}" filter="url(#drop-{sid})"/>'
        )
    elif arch == "hawk":
        parts.append(f'<path d="M 318 338 L 414 434 L 366 446 L 286 364 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
        if tail_tip:
            parts.append(f'<path d="M 392 412 L 414 434 L 366 446 L 348 424 Z" fill="{tail_tip}"/>')
    elif arch == "heron":
        parts.append(f'<path d="M 346 286 L 414 328 L 390 350 L 324 316 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "duck":
        parts.append(f'<path d="M 358 310 L 434 292 L 422 332 L 348 352 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "shorebird":
        parts.append(f'<path d="M 342 308 L 432 344 L 414 368 L 324 336 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "gamebird":
        if tail_style == "long":
            parts.append(
                f'<path d="M 326 308 L 474 264 L 466 292 L 324 342 Z" fill="{tail}" filter="url(#drop-{sid})"/>'
            )
            if tail_tip:
                parts.append(f'<path d="M 434 276 L 474 264 L 466 292 L 426 304 Z" fill="{tail_tip}"/>')
        else:
            parts.append(
                f'<path d="M 314 278 C 362 162, 466 190, 464 304 C 462 368, 396 392, 326 362 Z" fill="{tail}" filter="url(#drop-{sid})"/>'
            )
            if tail_tip:
                parts.append(
                    f'<path d="M 378 206 C 430 212, 464 252, 464 304 C 462 340, 434 366, 398 372 '
                    f'C 424 346, 438 318, 436 286 C 434 248, 412 220, 378 206 Z" fill="{tail_tip}"/>'
                )
    elif arch == "gull":
        if tail_style == "forked":
            parts.append(
                f'<path d="M 352 316 L 474 342 L 412 352 L 462 384 L 336 346 Z" fill="{tail}" filter="url(#drop-{sid})"/>'
            )
        else:
            parts.append(f'<path d="M 352 316 L 456 348 L 442 374 L 336 346 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
            if tail_tip:
                parts.append(f'<path d="M 424 338 L 456 348 L 442 374 L 410 364 Z" fill="{tail_tip}"/>')
    elif arch == "alcid":
        parts.append(f'<path d="M 326 350 L 378 378 L 364 402 L 310 378 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "pelican":
        if tail_style == "forked":
            parts.append(
                f'<path d="M 366 318 L 474 338 L 418 352 L 464 388 L 352 350 Z" fill="{tail}" filter="url(#drop-{sid})"/>'
            )
        else:
            parts.append(f'<path d="M 366 318 L 444 336 L 430 364 L 352 350 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "kiwi":
        # Kiwis are tailless flightless birds — omit tail cutout
        pass
    elif arch == "parrot":
        parts.append(f'<path d="M 318 330 L 424 446 L 386 456 L 288 358 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
        if tail_tip:
            parts.append(f'<path d="M 392 412 L 424 446 L 386 456 L 358 422 Z" fill="{tail_tip}"/>')
    elif arch == "kakapo":
        # Short, broad, drooping brush-like ground-parrot tail
        parts.append(f'<path d="M 330 340 L 408 400 L 376 418 L 304 370 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "takahe":
        # Short cocked rail tail with prominent fluffy white undertail puff
        parts.append(f'<path d="M 356 296 L 418 264 L 422 298 L 358 334 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
        if undertail:
            parts.append(
                f'<path d="M 342 320 C 374 316, 404 306, 420 296 C 414 334, 382 362, 336 356 Z" '
                f'fill="{undertail}" filter="url(#lift-{sid})"/>'
            )
    elif arch == "weka":
        # Stubby cocked flightless rail tail
        parts.append(f'<path d="M 356 300 L 416 270 L 420 302 L 356 334 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif arch == "falcon":
        # Long, narrow, straight-edged athletic falcon tail
        parts.append(f'<path d="M 326 322 L 434 456 L 390 468 L 292 350 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
        if tail_tip:
            parts.append(f'<path d="M 404 420 L 434 456 L 390 468 L 364 434 Z" fill="{tail_tip}"/>')
    elif arch == "honeyeater":
        # Sleek long broad sweeping honeyeater tail
        parts.append(f'<path d="M 326 322 L 450 416 L 418 442 L 298 354 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
        if tail_tip:
            parts.append(f'<path d="M 420 394 L 450 416 L 418 442 L 390 420 Z" fill="{tail_tip}"/>')
    elif arch == "penguin":
        parts.append(f'<path d="M 318 364 L 368 400 L 350 416 L 302 386 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
    elif tail_style == "fanned":
        fan_accent = tail_tip or "#F4EFE6"
        parts.append(
            f'<g filter="url(#drop-{sid})">'
            f'<path d="M 320 308 L 434 176 C 470 218, 480 284, 454 344 L 318 352 Z" fill="{fan_accent}"/>'
            f'<path d="M 324 316 L 456 218 C 464 236, 468 256, 468 274 L 324 332 Z" fill="{tail}"/>'
            f'<path d="M 324 334 L 464 294 C 460 310, 456 324, 448 338 L 322 348 Z" fill="{tail}"/>'
            f'<path d="M 322 310 L 434 178 C 442 188, 448 198, 452 208 L 326 322 Z" fill="{tail}" opacity="0.88"/>'
            f"</g>"
        )
    elif tail_style == "forked":
        parts.append(
            f'<path d="M 326 328 L 464 386 L 394 388 L 446 436 L 304 358 Z" fill="{tail}" filter="url(#drop-{sid})"/>'
        )
    else:
        parts.append(f'<path d="M 330 330 L 428 402 L 404 426 L 308 358 Z" fill="{tail}" filter="url(#drop-{sid})"/>')
        if tail_tip:
            parts.append(f'<path d="M 404 384 L 428 402 L 404 426 L 382 410 Z" fill="{tail_tip}"/>')

    # 2b. Optional swept-back crest / occipital plume / owl ear tufts
    if crest:
        if arch == "heron":
            parts.append(
                f'<path d="M 244 132 C 282 124, 324 134, 358 156 C 322 152, 286 154, 256 158 Z" '
                f'fill="{crest}" filter="url(#drop-{sid})"/>'
            )
        elif arch in ("duck", "gamebird"):
            parts.append(
                f'<path d="M 218 156 C 254 138, 294 148, 316 176 C 284 182, 260 188, 240 190 Z" '
                f'fill="{crest}" filter="url(#drop-{sid})"/>'
            )
        elif arch == "penguin":
            parts.append(
                f'<path d="M 244 150 C 276 128, 314 134, 336 154 C 312 158, 294 166, 276 174 Z" '
                f'fill="{crest}" filter="url(#drop-{sid})"/>'
            )
        else:
            parts.append(
                f'<path d="M 214 176 C 234 128, 282 110, 326 122 C 306 154, 294 180, 276 202 Z" '
                f'fill="{crest}" filter="url(#drop-{sid})"/>'
            )

    if ear_tufts and arch == "owl":
        parts.append(
            f'<g fill="{ear_tufts}" filter="url(#drop-{sid})">'
            f'<path d="M 212 162 L 184 106 L 240 144 Z"/>'
            f'<path d="M 300 162 L 328 106 L 272 144 Z"/>'
            f"</g>"
        )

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
    elif arch == "hummingbird":
        body_path = (
            "M 244 178 C 278 178, 298 202, 306 236 C 328 268, 334 316, 314 350 "
            "C 296 380, 254 384, 228 364 C 204 344, 198 304, 202 260 "
            "C 206 220, 212 178, 244 178 Z"
        )
    elif arch == "hawk":
        body_path = (
            "M 242 140 C 284 140, 308 168, 316 206 C 350 242, 366 296, 354 344 "
            "C 340 386, 294 400, 248 390 C 202 380, 184 338, 190 282 "
            "C 194 234, 202 140, 242 140 Z"
        )
    elif arch == "heron":
        body_path = (
            "M 234 128 C 266 128, 278 152, 272 178 C 266 204, 286 222, 318 242 "
            "C 364 268, 384 304, 362 336 C 340 364, 284 366, 244 350 "
            "C 206 334, 204 294, 226 258 C 244 228, 240 202, 218 188 "
            "C 198 176, 198 128, 234 128 Z"
        )
    elif arch == "duck":
        body_path = (
            "M 226 150 C 260 150, 274 180, 266 218 C 262 242, 288 258, 332 268 "
            "C 380 280, 396 318, 376 352 C 356 384, 292 392, 238 384 "
            "C 184 376, 166 336, 184 292 C 196 262, 208 244, 198 214 "
            "C 188 184, 194 150, 226 150 Z"
        )
    elif arch == "shorebird":
        body_path = (
            "M 240 168 C 276 168, 298 192, 304 226 C 344 244, 374 274, 366 312 "
            "C 356 348, 304 360, 250 354 C 198 348, 180 314, 190 272 "
            "C 198 234, 204 168, 240 168 Z"
        )
    elif arch == "gamebird":
        body_path = (
            "M 212 162 C 240 162, 248 186, 242 216 C 240 242, 272 254, 316 266 "
            "C 366 280, 384 322, 364 358 C 344 392, 284 402, 232 390 "
            "C 184 378, 166 336, 182 290 C 194 256, 202 238, 190 212 "
            "C 180 186, 184 162, 212 162 Z"
        )
    elif arch == "gull":
        body_path = (
            "M 232 160 C 268 160, 286 186, 290 222 C 336 244, 382 276, 376 318 "
            "C 368 358, 308 372, 246 364 C 192 356, 174 318, 188 272 "
            "C 198 236, 196 160, 232 160 Z"
        )
    elif arch == "alcid":
        body_path = (
            "M 246 146 C 284 146, 308 176, 316 218 C 344 264, 354 328, 336 372 "
            "C 318 402, 266 408, 224 394 C 188 380, 184 328, 194 270 "
            "C 202 222, 210 146, 246 146 Z"
        )
    elif arch == "pelican":
        body_path = (
            "M 230 134 C 264 134, 276 160, 270 192 C 266 220, 294 240, 336 254 "
            "C 386 272, 404 314, 384 352 C 364 388, 296 396, 240 386 "
            "C 186 376, 174 334, 196 286 C 214 248, 228 220, 208 196 "
            "C 192 178, 196 134, 230 134 Z"
        )
    elif arch == "kiwi":
        # Forward-leaning tapered head & sloping neck rising into a high rounded tailless back
        body_path = (
            "M 192 214 C 216 212, 234 220, 260 202 C 304 176, 368 192, 392 252 "
            "C 406 294, 394 344, 354 374 C 318 396, 260 396, 224 372 "
            "C 190 350, 178 310, 174 274 C 170 244, 172 216, 192 214 Z"
        )
    elif arch == "parrot":
        body_path = (
            "M 244 136 C 288 136, 314 166, 322 208 C 350 246, 362 302, 344 352 "
            "C 328 388, 282 400, 240 388 C 198 376, 184 334, 192 278 "
            "C 196 242, 196 198, 206 168 C 214 146, 226 136, 244 136 Z"
        )
    elif arch == "kakapo":
        # Heavy, squat, rotund ground owl-parrot with wide puffy lower cheeks/jowls
        body_path = (
            "M 240 148 C 296 148, 328 178, 344 226 C 378 264, 388 326, 364 368 "
            "C 340 400, 282 404, 226 392 C 174 380, 162 332, 174 278 "
            "C 178 258, 164 238, 170 212 C 176 184, 198 148, 240 148 Z"
        )
    elif arch == "takahe":
        # Chunky heavy-bodied flightless giant rail: thick neck, massive rounded barrel torso
        body_path = (
            "M 226 150 C 260 150, 276 174, 278 206 C 324 214, 376 246, 386 296 "
            "C 394 342, 354 384, 288 386 C 222 388, 174 354, 178 298 "
            "C 180 260, 194 234, 194 206 C 194 176, 198 150, 226 150 Z"
        )
    elif arch == "weka":
        # Plump hen-sized flightless forest rail: forward-sloping neck into full rounded pear torso
        body_path = (
            "M 218 172 C 250 170, 268 192, 276 222 C 324 230, 372 262, 380 314 "
            "C 386 356, 344 388, 282 388 C 220 388, 176 356, 182 302 "
            "C 186 266, 194 238, 192 208 C 190 184, 196 174, 218 172 Z"
        )
    elif arch == "falcon":
        # Proud, angular, broad-shouldered athletic raptor: flat brow, tapered waist, tall stance
        body_path = (
            "M 234 114 C 276 112, 302 134, 312 172 C 354 202, 372 256, 356 318 "
            "C 340 364, 294 388, 246 382 C 198 374, 178 326, 184 264 "
            "C 188 220, 194 180, 198 150 C 202 126, 212 116, 234 114 Z"
        )
    elif arch == "honeyeater":
        # Sleek athletic NZ honeyeater (Tui, Bellbird): longer neck, streamlined chest & back
        body_path = (
            "M 242 158 C 280 158, 302 184, 310 220 C 344 248, 364 292, 354 338 "
            "C 342 374, 298 388, 254 382 C 210 376, 192 338, 198 286 "
            "C 202 246, 206 160, 242 158 Z"
        )
    elif arch == "penguin":
        body_path = (
            "M 244 134 C 280 134, 302 162, 308 202 C 334 250, 344 316, 330 374 "
            "C 318 402, 270 408, 224 398 C 186 388, 176 336, 188 272 "
            "C 196 226, 206 196, 208 168 C 210 144, 222 134, 244 134 Z"
        )
    else:
        body_path = (
            "M 248 168 C 288 166, 314 192, 324 226 C 358 250, 374 292, 364 336 "
            "C 354 378, 308 394, 260 390 C 210 386, 190 348, 194 296 "
            "C 196 250, 210 170, 248 168 Z"
        )

    parts.append(f'<path d="{body_path}" fill="{body}" filter="url(#drop-{sid})"/>')

    # 4. Clipped color-field patches (belly, flank, undertail, cap, hood, throat, nape, markings)
    if belly:
        if arch == "owl":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="248" cy="330" rx="64" ry="74" fill="{belly}" filter="url(#lift-{sid})"/>'
                f'<path d="M 208 296 L 288 296 M 202 324 L 294 324 M 212 352 L 284 352" '
                f'stroke="{body}" stroke-width="6" stroke-linecap="round" opacity="0.55"/>'
                f"</g>"
            )
        elif arch == "hummingbird":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="230" cy="322" rx="46" ry="58" fill="{belly}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch in ("duck", "gamebird"):
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="236" cy="334" rx="84" ry="62" fill="{belly}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch == "penguin":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="222" cy="316" rx="64" ry="102" fill="{belly}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        else:
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="236" cy="336" rx="74" ry="76" fill="{belly}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )

    if flank:
        parts.append(
            f'<g clip-path="url(#bodyclip-{sid})">'
            f'<ellipse cx="272" cy="340" rx="56" ry="52" fill="{flank}" filter="url(#lift-{sid})"/>'
            f"</g>"
        )

    if undertail and arch not in ("takahe", "falcon"):
        parts.append(
            f'<g clip-path="url(#bodyclip-{sid})">'
            f'<ellipse cx="326" cy="368" rx="42" ry="28" fill="{undertail}" filter="url(#lift-{sid})"/>'
            f"</g>"
        )
    elif undertail and arch == "falcon":
        # Feathered rufous falcon "trousers" (thighs)
        parts.append(
            f'<g clip-path="url(#bodyclip-{sid})">'
            f'<path d="M 206 332 C 238 334, 284 338, 314 354 L 304 396 L 210 392 Z" fill="{undertail}" filter="url(#lift-{sid})"/>'
            f"</g>"
        )

    if breast_streaks:
        parts.append(
            f'<g clip-path="url(#bodyclip-{sid})">'
            f'<path d="M 206 290 L 200 344 M 224 294 L 220 356 M 244 296 L 242 358 M 262 304 L 262 352" '
            f'stroke="{breast_streaks}" stroke-width="7" stroke-linecap="round" opacity="0.72"/>'
            f'<ellipse cx="228" cy="316" rx="14" ry="11" fill="{breast_streaks}" opacity="0.88"/>'
            f"</g>"
        )

    if hood:
        if arch in ("hawk", "parrot", "kakapo"):
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 170 116 L 340 116 L 330 240 C 282 262, 224 264, 172 246 Z" '
                f'fill="{hood}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch == "falcon":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 174 106 L 336 106 L 324 214 C 280 228, 226 226, 180 212 Z" '
                f'fill="{hood}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch == "takahe":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 170 132 L 302 132 L 292 244 C 254 262, 208 260, 174 242 Z" '
                f'fill="{hood}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch == "honeyeater":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 176 132 L 324 132 L 316 244 C 276 268, 222 268, 178 248 Z" '
                f'fill="{hood}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch in ("duck", "gamebird"):
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 164 128 L 296 128 L 286 242 C 248 256, 206 256, 174 242 Z" '
                f'fill="{hood}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch == "gull":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 168 136 L 306 136 L 296 226 C 256 240, 212 240, 174 226 Z" '
                f'fill="{hood}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch == "alcid":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 176 126 L 324 126 L 316 232 C 272 248, 220 248, 180 234 Z" '
                f'fill="{hood}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch == "pelican":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 176 116 L 306 116 L 294 218 C 254 232, 210 232, 178 218 Z" '
                f'fill="{hood}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch == "penguin":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 184 120 L 318 120 L 308 216 C 268 232, 224 232, 190 218 Z" '
                f'fill="{hood}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        else:
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 172 116 L 336 116 L 326 254 C 282 288, 224 292, 174 268 Z" '
                f'fill="{hood}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )

    if breast_band:
        bb_color, bb_style = breast_band
        if bb_style == "double":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 184 276 Q 238 294 296 276" stroke="{bb_color}" stroke-width="11" fill="none" stroke-linecap="round"/>'
                f'<path d="M 182 304 Q 238 322 298 304" stroke="{bb_color}" stroke-width="11" fill="none" stroke-linecap="round"/>'
                f"</g>"
            )
        elif bb_style == "collar":
            cy = 268 if arch == "dove" else 242
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 190 {cy} Q 234 {cy + 14} 278 {cy}" stroke="{bb_color}" stroke-width="11" fill="none" stroke-linecap="round"/>'
                f"</g>"
            )
        else:
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 184 296 Q 242 316 306 296" stroke="{bb_color}" stroke-width="18" fill="none" stroke-linecap="round"/>'
                f"</g>"
            )

    if breast_patch:
        parts.append(
            f'<g clip-path="url(#bodyclip-{sid})">'
            f'<path d="M 192 266 L 266 266 L 228 338 Z" fill="{breast_patch}" filter="url(#lift-{sid})"/>'
            f"</g>"
        )

    if cap:
        if arch in ("heron", "pelican"):
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 186 116 L 296 116 L 288 158 C 254 166, 214 164, 186 154 Z" '
                f'fill="{cap}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch == "alcid":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 186 126 L 316 126 L 308 190 C 268 202, 224 200, 186 190 Z" '
                f'fill="{cap}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch == "parrot":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 188 124 L 318 124 L 310 184 C 272 194, 226 190, 192 182 Z" '
                f'fill="{cap}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch == "penguin":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 192 122 L 312 122 L 304 176 C 268 184, 228 182, 196 174 Z" '
                f'fill="{cap}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        else:
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 176 116 L 330 116 L 320 226 C 280 242, 224 240, 176 226 Z" '
                f'fill="{cap}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )

    if crown_patch:
        parts.append(
            f'<g clip-path="url(#bodyclip-{sid})">'
            f'<ellipse cx="254" cy="178" rx="22" ry="10" fill="{crown_patch}" filter="url(#lift-{sid})"/>'
            f"</g>"
        )

    if throat:
        if arch == "hummingbird":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="216" cy="264" rx="30" ry="22" fill="{throat}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        else:
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="218" cy="268" rx="36" ry="26" fill="{throat}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )

    if nape:
        if arch == "duck":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="244" cy="184" rx="28" ry="22" fill="{nape}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif arch == "parrot":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="300" cy="212" rx="28" ry="20" fill="{nape}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        else:
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="288" cy="186" rx="26" ry="20" fill="{nape}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )

    if mask:
        dx = ARCHETYPE_ANCHORS.get(arch, CANONICAL_ANCHORS)["eye"][0] - CANONICAL_ANCHORS["eye"][0]
        dy = ARCHETYPE_ANCHORS.get(arch, CANONICAL_ANCHORS)["eye"][1] - CANONICAL_ANCHORS["eye"][1]
        if mask == "eyebrow":
            parts.append(
                f'<path d="M {218 + dx} {224 + dy} Q {254 + dx} {208 + dy} {292 + dx} {222 + dy}" stroke="#F5EFE4" stroke-width="11" '
                f'stroke-linecap="round" fill="none" filter="url(#lift-{sid})"/>'
            )
        elif mask == "waxwing_mask":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M {192 + dx} {224 + dy} Q {234 + dx} {212 + dy} {276 + dx} {228 + dy} L {270 + dx} {246 + dy} Q {230 + dx} {236 + dy} {190 + dx} {248 + dy} Z" fill="#1A1918" filter="url(#lift-{sid})"/>'
                f'<path d="M {198 + dx} {222 + dy} Q {236 + dx} {210 + dy} {274 + dx} {224 + dy}" stroke="#F4EFE6" stroke-width="4.5" stroke-linecap="round" fill="none"/>'
                f"</g>"
            )
        elif mask == "pileated_stripe":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 198 226 Q 246 232 292 276 L 280 296 Q 238 256 194 252 Z" fill="#F4EFE6" filter="url(#lift-{sid})"/>'
                f'<path d="M 200 242 Q 234 248 256 266" stroke="#D9382E" stroke-width="8" stroke-linecap="round" fill="none"/>'
                f"</g>"
            )
        elif mask == "kestrel_face":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="234" cy="216" rx="40" ry="30" fill="#F4EFE6" filter="url(#lift-{sid})"/>'
                f'<path d="M 222 206 L 216 244 M 252 204 L 250 242" stroke="#1E2022" stroke-width="8" stroke-linecap="round"/>'
                f"</g>"
            )
        elif mask == "goose_cheek":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="222" cy="208" rx="18" ry="26" transform="rotate(-18 222 208)" fill="#F4EFE6" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif mask == "wood_duck_face":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 194 218 Q 222 224 244 206 M 196 236 Q 226 242 252 224" stroke="#F4EFE6" stroke-width="7" stroke-linecap="round" fill="none"/>'
                f"</g>"
            )
        elif mask == "whtspa_face":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 200 210 Q 246 192 292 210" stroke="#F4EFE6" stroke-width="10" stroke-linecap="round" fill="none"/>'
                f'<circle cx="212" cy="226" r="7" fill="#EAB308"/>'
                f'<ellipse cx="218" cy="264" rx="30" ry="18" fill="#F4EFE6" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif mask == "barn_owl_heart" and arch == "owl":
            parts.append(
                f'<path d="M 254 248 C 214 244, 192 214, 198 186 C 204 164, 236 164, 254 186 '
                f'C 272 164, 304 164, 310 186 C 316 214, 294 244, 254 248 Z" '
                f'fill="#F4EFE6" stroke="#B58B5A" stroke-width="6" filter="url(#lift-{sid})"/>'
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
        elif mask == "nuthatch_stripe":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M {196 + dx} {220 + dy} Q {242 + dx} {204 + dy} {292 + dx} {220 + dy}" stroke="#F4EFE6" stroke-width="11" stroke-linecap="round" fill="none" filter="url(#lift-{sid})"/>'
                f'<path d="M {194 + dx} {234 + dy} Q {240 + dx} {226 + dy} {290 + dx} {236 + dy}" stroke="#1E2022" stroke-width="9" stroke-linecap="round" fill="none"/>'
                f"</g>"
            )
        elif mask == "tui_tufts":
            # Lacy silvery-white filamentous neck collar + prominent twin curled white poi at throat
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 244 214 Q 278 220 310 236 M 240 226 Q 274 234 314 250 '
                f'M 236 238 Q 270 246 312 262 M 246 248 Q 278 256 306 270" '
                f'stroke="#E6ECEF" stroke-width="3.2" stroke-linecap="round" fill="none" opacity="0.78"/>'
                f"</g>"
                f'<g filter="url(#lift-{sid})">'
                f'<circle cx="195" cy="256" r="12.5" fill="#F6F2E8"/>'
                f'<circle cx="211" cy="264" r="11.5" fill="#ECE6D8"/>'
                f'<path d="M 188 254 Q 196 248 202 256 M 205 262 Q 213 256 218 264" stroke="#D2CCB8" stroke-width="2" fill="none" stroke-linecap="round"/>'
                f"</g>"
            )
        elif mask == "kakapo_disc":
            # Lush, extra-wide puffy owl-parrot cheeks/jowls + radiating sensory vibrissae
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 222 162 C 266 162, 286 196, 278 234 C 272 262, 240 272, 208 264 '
                f'C 172 256, 158 228, 168 196 C 176 172, 196 162, 222 162 Z" fill="#B2C076" filter="url(#lift-{sid})"/>'
                f'<ellipse cx="228" cy="226" rx="38" ry="30" fill="#CBD596" opacity="0.72"/>'
                f"</g>"
                f'<g stroke="#5C6832" stroke-width="2.6" stroke-linecap="round" fill="none" opacity="0.84">'
                f'<path d="M 192 204 Q 170 198 154 196"/>'
                f'<path d="M 190 216 Q 168 218 152 224"/>'
                f'<path d="M 196 228 Q 176 238 164 250"/>'
                f"</g>"
            )
        elif mask == "falcon_face":
            # Pale buff cheek framed by fierce dark falcon malar tear-stripe & strong brow
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<ellipse cx="232" cy="184" rx="36" ry="26" fill="#E6D2AE" filter="url(#lift-{sid})"/>'
                f'<path d="M 188 156 Q 222 148 258 158" stroke="#24201E" stroke-width="9" stroke-linecap="round" fill="none"/>'
                f'<path d="M 218 172 L 212 214" stroke="#24201E" stroke-width="11" stroke-linecap="round"/>'
                f"</g>"
            )
        elif mask == "kaka_face":
            # Smooth ash-gray Kaka crown/forehead + warm golden-amber ear/cheek patch
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 194 130 L 310 130 C 304 164, 286 184, 256 184 C 228 184, 206 186, 192 178 Z" fill="#CCC6B8" filter="url(#lift-{sid})"/>'
                f'<ellipse cx="250" cy="212" rx="20" ry="14" transform="rotate(-12 250 212)" fill="#C98938" opacity="0.92"/>'
                f"</g>"
            )
        elif mask == "hoiho_band":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 194 184 Q 246 168 308 186 L 306 202 Q 248 186 196 198 Z" fill="#EBD96B" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif mask == "emperor_neck":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 244 184 C 272 178, 294 196, 286 224 C 278 244, 250 256, 222 252 C 232 228, 240 206, 244 184 Z" fill="#E5982F" filter="url(#lift-{sid})"/>'
                f'<path d="M 214 238 C 238 234, 266 238, 274 252 C 254 268, 222 268, 204 254 Z" fill="#F2C864" opacity="0.9"/>'
                f"</g>"
            )
        elif mask == "rockhopper_crest":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 204 170 Q 242 158 294 174 L 292 184 Q 242 170 204 178 Z" fill="#E8C64A" filter="url(#lift-{sid})"/>'
                f"</g>"
            )
        elif mask == "chinstrap_band":
            parts.append(
                f'<g clip-path="url(#bodyclip-{sid})">'
                f'<path d="M 192 186 C 216 174, 256 174, 278 190 C 276 216, 248 230, 206 226 Z" fill="#F2EFE8" filter="url(#lift-{sid})"/>'
                f'<path d="M 202 214 Q 238 228 274 206" stroke="#22272D" stroke-width="5.5" stroke-linecap="round" fill="none"/>'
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
                f'<ellipse cx="{212 + dx}" cy="{246 + dy}" rx="34" ry="34" fill="{mask}" filter="url(#lift-{sid})"/>'
                f"</g>"
            )

    if speckles:
        parts.append(
            f'<g clip-path="url(#bodyclip-{sid})" fill="{speckles}" opacity="0.82">'
            f'<circle cx="226" cy="294" r="4"/><circle cx="248" cy="312" r="4"/>'
            f'<circle cx="216" cy="326" r="3.5"/><circle cx="238" cy="344" r="4"/>'
            f'<circle cx="264" cy="336" r="3.5"/><circle cx="256" cy="284" r="3.5"/>'
            f'<circle cx="228" cy="364" r="3.5"/>'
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
    elif arch == "hummingbird":
        wing_path = (
            "M 264 252 C 316 218, 392 214, 424 256 C 430 270, 412 292, 378 310 "
            "C 332 334, 278 334, 258 302 C 248 282, 250 262, 264 252 Z"
        )
    elif arch == "hawk":
        wing_path = (
            "M 268 228 C 318 228, 362 276, 372 346 C 374 368, 358 378, 332 374 "
            "C 288 368, 254 328, 250 278 C 248 250, 254 228, 268 228 Z"
        )
    elif arch == "heron":
        wing_path = (
            "M 278 246 C 326 244, 376 266, 392 308 C 396 324, 380 338, 354 342 "
            "C 308 348, 266 328, 258 294 C 254 270, 262 248, 278 246 Z"
        )
    elif arch == "duck":
        wing_path = (
            "M 264 276 C 316 266, 374 282, 396 322 C 402 336, 388 352, 360 358 "
            "C 312 368, 260 356, 246 324 C 238 302, 246 280, 264 276 Z"
        )
    elif arch == "shorebird":
        wing_path = (
            "M 272 242 C 322 238, 374 260, 394 304 C 398 320, 386 334, 358 338 "
            "C 310 344, 264 324, 254 292 C 248 268, 254 244, 272 242 Z"
        )
    elif arch == "gamebird":
        wing_path = (
            "M 260 272 C 312 264, 364 286, 380 332 C 384 350, 368 366, 338 370 "
            "C 292 376, 246 356, 238 320 C 232 294, 242 276, 260 272 Z"
        )
    elif arch == "gull":
        wing_path = (
            "M 266 244 C 324 238, 390 264, 424 322 C 430 338, 412 350, 376 350 "
            "C 320 350, 264 326, 250 292 C 242 268, 248 246, 266 244 Z"
        )
    elif arch == "alcid":
        wing_path = (
            "M 264 236 C 310 236, 344 282, 348 348 C 348 370, 332 380, 306 376 "
            "C 266 370, 240 332, 240 282 C 240 254, 248 236, 264 236 Z"
        )
    elif arch == "pelican":
        wing_path = (
            "M 268 256 C 324 250, 384 274, 408 320 C 414 338, 396 352, 366 356 "
            "C 314 364, 260 346, 248 310 C 242 284, 250 258, 268 256 Z"
        )
    elif arch == "kiwi":
        # Layered shaggy hair-like kiwi feather cloak (NOT a smooth flying wing oval)
        wing_path = (
            "M 252 206 C 304 186, 366 208, 388 264 C 398 302, 384 344, 344 364 "
            "C 312 378, 266 372, 240 342 C 218 314, 222 248, 252 206 Z"
        )
    elif arch == "parrot":
        wing_path = (
            "M 268 228 C 314 226, 356 274, 366 346 C 368 370, 352 382, 326 376 "
            "C 284 366, 252 326, 250 278 C 248 248, 254 228, 268 228 Z"
        )
    elif arch == "kakapo":
        # Short, rounded stubby flightless wing hugged closely to barrel torso
        wing_path = (
            "M 274 238 C 320 238, 364 274, 366 330 C 364 358, 338 372, 304 368 "
            "C 266 362, 244 326, 246 280 C 248 252, 258 238, 274 238 Z"
        )
    elif arch == "takahe":
        # Short rounded flightless rail wing over chunky torso
        wing_path = (
            "M 264 224 C 318 220, 374 252, 384 306 C 386 334, 364 352, 328 352 "
            "C 280 352, 244 320, 242 276 C 240 246, 248 226, 264 224 Z"
        )
    elif arch == "weka":
        # Short rounded flightless Weka wing nestled over plump chestnut body
        wing_path = (
            "M 264 240 C 314 234, 366 264, 374 316 C 376 342, 354 358, 318 356 "
            "C 276 354, 244 324, 242 284 C 240 256, 248 242, 264 240 Z"
        )
    elif arch == "falcon":
        # Long, sharp, pointed swept falcon wing extending past the rump
        wing_path = (
            "M 268 196 C 324 200, 378 264, 410 368 C 388 384, 344 374, 304 344 "
            "C 264 312, 246 258, 250 212 C 252 200, 258 196, 268 196 Z"
        )
    elif arch == "honeyeater":
        # Sleek elongated folded honeyeater wing
        wing_path = (
            "M 272 228 C 318 226, 370 264, 388 326 C 394 348, 382 362, 358 362 "
            "C 308 364, 260 334, 250 290 C 244 260, 252 230, 272 228 Z"
        )
    elif arch == "penguin":
        wing_path = (
            "M 274 228 C 300 232, 324 278, 338 358 C 340 372, 328 380, 314 370 "
            "C 288 348, 264 300, 258 252 C 256 236, 262 226, 274 228 Z"
        )
    else:
        wing_path = (
            "M 278 242 C 324 236, 376 272, 392 332 C 398 354, 388 366, 366 368 "
            "C 316 372, 266 346, 254 304 C 246 274, 254 246, 278 242 Z"
        )
    parts.append(f'<path d="{wing_path}" fill="{wing}" filter="url(#lift-{sid})"/>')
    if arch == "kiwi":
        # Hair-like shaggy kiwi plumage texture lines across the feather cloak
        parts.append(
            f'<g stroke="{speckles or body}" stroke-width="4.5" stroke-linecap="round" fill="none" opacity="0.58">'
            f'<path d="M 270 232 Q 306 236 346 254"/>'
            f'<path d="M 256 264 Q 304 270 362 292"/>'
            f'<path d="M 254 298 Q 304 306 362 326"/>'
            f'<path d="M 268 332 Q 308 340 348 352"/>'
            f"</g>"
        )
    elif arch == "kakapo":
        # Distinctive mottled dark moss barring across Kakapo's short flightless wing
        parts.append(
            f'<g stroke="{speckles or "#2C3818"}" stroke-width="5" stroke-linecap="round" fill="none" opacity="0.62">'
            f'<path d="M 272 266 Q 306 260 336 272"/>'
            f'<path d="M 266 294 Q 306 288 346 302"/>'
            f'<path d="M 270 322 Q 308 318 346 330"/>'
            f'<path d="M 284 348 Q 312 346 338 352"/>'
            f"</g>"
        )
    elif arch == "weka":
        # Bold mottled chestnut-umber feather streaks across plump Weka wing
        parts.append(
            f'<g stroke="{speckles or "#3A2416"}" stroke-width="5" stroke-linecap="round" fill="none" opacity="0.56">'
            f'<path d="M 270 264 Q 308 268 342 282"/>'
            f'<path d="M 262 292 Q 306 298 354 312"/>'
            f'<path d="M 268 322 Q 308 328 348 338"/>'
            f"</g>"
        )

    if epaulet:
        ep_main, ep_trim = epaulet
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 272 252 C 296 244, 326 256, 336 278 C 312 288, 284 286, 268 272 Z" fill="{ep_main}"/>'
            f'<path d="M 274 274 Q 306 286 336 278" stroke="{ep_trim}" stroke-width="8" stroke-linecap="round" fill="none"/>'
            f"</g>"
        )

    if wing_patch:
        parts.append(
            f'<path d="M 272 288 C 306 286, 338 308, 344 344 C 330 356, 304 358, 280 344 C 266 330, 264 304, 272 288 Z" '
            f'fill="{wing_patch}" filter="url(#lift-{sid})"/>'
        )

    if wing_bar:
        if arch == "woodpecker":
            parts.append(
                f'<path d="M 274 268 L 328 274 M 272 296 L 332 302 M 278 324 L 326 328" '
                f'stroke="{wing_bar}" stroke-width="8" stroke-linecap="round" opacity="0.92"/>'
            )
        elif arch in ("duck", "gamebird"):
            parts.append(
                f'<path d="M 284 326 Q 326 318 362 328" stroke="{wing_bar}" stroke-width="13" '
                f'stroke-linecap="round" fill="none" opacity="0.95"/>'
            )
        elif arch == "gull":
            parts.append(
                f'<path d="M 378 290 C 402 302, 418 314, 424 324 C 428 338, 412 349, 380 350 C 378 330, 376 308, 378 290 Z" '
                f'fill="{wing_bar}" opacity="0.95"/>'
            )
        elif arch == "parrot":
            parts.append(
                f'<path d="M 276 298 Q 314 292 346 308" stroke="{wing_bar}" stroke-width="10" '
                f'stroke-linecap="round" fill="none" opacity="0.92"/>'
            )
        elif arch == "takahe":
            parts.append(
                f'<path d="M 264 236 C 296 226, 336 236, 354 262 C 324 274, 286 272, 258 256 Z" '
                f'fill="{wing_bar}" opacity="0.92"/>'
            )
        elif arch == "honeyeater":
            parts.append(
                f'<path d="M 276 262 Q 308 256 332 272" stroke="{wing_bar}" stroke-width="9" '
                f'stroke-linecap="round" fill="none" opacity="0.92"/>'
            )
        else:
            parts.append(
                f'<path d="M 284 294 Q 328 286 364 304" stroke="{wing_bar}" stroke-width="10" '
                f'stroke-linecap="round" fill="none" opacity="0.92"/>'
            )

    if speckles:
        parts.append(
            f'<g fill="{speckles}" opacity="0.78">'
            f'<circle cx="296" cy="278" r="3.5"/><circle cx="326" cy="296" r="3.5"/>'
            f'<circle cx="308" cy="322" r="3.5"/><circle cx="348" cy="326" r="3.5"/>'
            f"</g>"
        )

    # 6. Beak cutout
    if arch == "owl":
        parts.append(
            f'<polygon points="244,218 264,218 254,244" fill="{beak}" filter="url(#lift-{sid})"/>'
        )
    elif arch == "hawk":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 204 196 C 176 194, 154 206, 150 230 C 166 220, 184 222, 204 222 Z" fill="{beak}"/>'
            f'<path d="M 204 196 C 180 194, 162 204, 154 218 C 172 212, 188 212, 204 210 Z" fill="{beak_hi}" opacity="0.55"/>'
            f"</g>"
        )
    elif arch == "duck":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 196 196 L 138 202 C 126 206, 126 220, 140 222 L 198 220 Z" fill="{beak}"/>'
            f'<path d="M 196 196 L 140 202 C 132 204, 132 211, 142 211 L 196 209 Z" fill="{beak_hi}" opacity="0.55"/>'
            f"</g>"
        )
    elif arch == "pelican" and beak_style == "pouch":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 200 182 L 96 184 C 98 214, 146 226, 202 206 Z" fill="{beak_hi}"/>'
            f'<path d="M 202 164 L 92 174 C 86 178, 88 186, 98 186 L 202 184 Z" fill="{beak}"/>'
            f"</g>"
        )
    elif arch == "pelican":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 200 166 L 114 176 C 106 180, 108 192, 118 190 L 200 188 Z" fill="{beak}"/>'
            f'<path d="M 200 166 L 116 176 C 110 178, 110 183, 120 182 L 200 178 Z" fill="{beak_hi}" opacity="0.55"/>'
            f"</g>"
        )
    elif arch == "kiwi":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 176 248 C 132 258, 90 276, 56 308 C 94 288, 136 272, 178 264 Z" fill="{beak}"/>'
            f'<path d="M 176 248 C 134 258, 94 274, 60 302 C 98 282, 138 264, 176 256 Z" fill="{beak_hi}" opacity="0.55"/>'
            f"</g>"
            f'<g stroke="{speckles or "#4A2B18"}" stroke-width="2" stroke-linecap="round" opacity="0.65">'
            f'<line x1="176" y1="250" x2="156" y2="242"/><line x1="174" y1="260" x2="154" y2="262"/>'
            f"</g>"
        )
    elif arch == "parrot" and beak_style == "nestor":
        # Long, sleek, deeply arched Nestor parrot upper mandible (Kea & Kaka)
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 200 210 C 186 212, 178 220, 184 228 C 192 230, 200 226, 204 220 Z" fill="{beak}"/>'
            f'<path d="M 204 188 C 168 184, 140 206, 138 250 C 154 224, 172 212, 204 214 Z" fill="{beak}"/>'
            f'<path d="M 204 188 C 172 186, 148 202, 144 234 C 160 212, 178 202, 204 202 Z" fill="{beak_hi}" opacity="0.48"/>'
            f"</g>"
        )
    elif arch == "parrot":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 202 212 C 186 212, 178 222, 182 232 C 190 234, 198 230, 204 224 Z" fill="{beak}"/>'
            f'<path d="M 204 190 C 172 186, 148 206, 152 242 C 164 224, 178 216, 204 216 Z" fill="{beak}"/>'
            f'<path d="M 204 190 C 176 188, 156 202, 154 228 C 168 210, 184 204, 204 204 Z" fill="{beak_hi}" opacity="0.50"/>'
            f"</g>"
        )
    elif arch == "kakapo":
        # Heavy blunt pale ivory parrot bill nestled into Kakapo's whiskered facial disc
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 204 202 C 178 198, 160 214, 166 240 C 178 234, 194 232, 206 226 Z" fill="{beak}"/>'
            f'<path d="M 204 202 C 182 200, 166 212, 168 228 C 180 218, 194 214, 204 214 Z" fill="{beak_hi}" opacity="0.55"/>'
            f"</g>"
        )
    elif arch == "takahe":
        # Massive, deep-based triangular scarlet bill + broad frontal shield
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 224 156 C 204 158, 190 174, 188 190 L 132 210 L 194 228 L 204 202 C 216 190, 232 172, 224 156 Z" fill="{beak}"/>'
            f'<path d="M 188 190 L 132 210 L 184 214 Z" fill="{beak_hi}" opacity="0.55"/>'
            f"</g>"
        )
    elif arch == "falcon":
        # Fierce hooked falcon beak with crisp yellow cere at base
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 198 160 C 166 158, 140 174, 138 202 C 156 188, 176 190, 198 190 Z" fill="{beak}"/>'
            f'<path d="M 198 160 C 184 160, 176 168, 174 182 L 198 182 Z" fill="{beak_hi}"/>'
            f"</g>"
        )
    elif arch == "honeyeater":
        # Graceful gently decurved honeyeater nectar bill
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 204 202 C 174 200, 148 210, 132 230 C 154 218, 178 214, 204 218 Z" fill="{beak}"/>'
            f'<path d="M 204 202 C 176 200, 152 210, 138 224 C 158 214, 180 209, 204 210 Z" fill="{beak_hi}" opacity="0.48"/>'
            f"</g>"
        )
    elif beak_style == "shield" and arch == "shorebird":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 222 184 C 210 186, 202 198, 200 212 L 152 224 L 202 236 L 210 218 C 218 208, 228 196, 222 184 Z" fill="{beak}"/>'
            f'<path d="M 222 184 C 210 186, 202 198, 200 212 L 154 224 L 202 222 C 212 208, 224 196, 222 184 Z" fill="{beak_hi}" opacity="0.50"/>'
            f"</g>"
        )
    elif beak_style == "decurved" and arch == "songbird":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 202 228 C 178 228, 158 236, 144 250 C 162 242, 180 238, 202 242 Z" fill="{beak}"/>'
            f'<path d="M 202 228 C 180 228, 162 236, 148 246 C 166 238, 182 234, 202 235 Z" fill="{beak_hi}" opacity="0.50"/>'
            f"</g>"
        )
    elif arch == "alcid" and beak_style == "puffin":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 204 184 C 176 184, 146 196, 144 212 C 156 224, 182 226, 204 222 Z" fill="{beak}"/>'
            f'<path d="M 182 186 C 174 198, 174 212, 182 224 L 192 223 C 185 212, 185 198, 192 185 Z" fill="{beak_hi}"/>'
            f"</g>"
        )
    elif beak_style == "decurved" and arch == "heron":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 206 158 C 166 158, 132 178, 112 216 C 134 194, 166 178, 206 176 Z" fill="{beak}"/>'
            f'<path d="M 206 158 C 168 158, 136 176, 116 208 C 140 184, 170 170, 206 168 Z" fill="{beak_hi}" opacity="0.50"/>'
            f"</g>"
        )
    elif beak_style == "spoon" and arch == "heron":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 206 160 L 118 168 C 98 164, 96 188, 118 184 L 206 178 Z" fill="{beak}"/>'
            f'<ellipse cx="110" cy="176" rx="14" ry="11" fill="{beak_hi}" opacity="0.65"/>'
            f"</g>"
        )
    elif beak_style == "decurved" and arch == "shorebird":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 202 210 C 164 210, 132 224, 114 252 C 136 234, 166 224, 202 226 Z" fill="{beak}"/>'
            f'<path d="M 202 210 C 166 210, 136 222, 118 244 C 142 226, 170 218, 202 217 Z" fill="{beak_hi}" opacity="0.50"/>'
            f"</g>"
        )
    elif beak_style == "upturned" and arch == "shorebird":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 202 214 C 168 216, 136 212, 114 196 C 136 218, 168 228, 202 228 Z" fill="{beak}"/>'
            f'<path d="M 202 214 C 170 216, 140 212, 118 198 C 142 214, 172 221, 202 220 Z" fill="{beak_hi}" opacity="0.50"/>'
            f"</g>"
        )
    elif beak_style == "crossbill":
        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<path d="M 204 224 L 160 246 L 204 244 Z" fill="{beak}"/>'
            f'<path d="M 204 234 L 162 232 L 204 254 Z" fill="{beak_hi}"/>'
            f"</g>"
        )
    else:
        if beak_style == "grosbeak":
            beak_pts = "204,220 158,240 204,260"
            beak_hi_pts = "204,220 158,240 204,240"
        elif beak_style == "spear":
            beak_pts = "204,220 124,236 204,250"
            beak_hi_pts = "204,220 124,236 204,235"
        elif beak_style == "tern":
            beak_pts = "198,198 124,208 198,215"
            beak_hi_pts = "198,198 124,208 198,206"
        elif beak_style == "slender":
            if arch == "woodpecker":
                beak_pts = "204,206 154,216 204,222"
                beak_hi_pts = "204,206 154,216 204,214"
            else:
                beak_pts = "200,230 158,239 200,247"
                beak_hi_pts = "200,230 158,239 200,238"
        elif arch == "crow":
            beak_pts = "198,224 144,238 198,252"
            beak_hi_pts = "198,224 144,238 198,238"
        elif arch == "woodpecker":
            beak_pts = "204,202 146,214 204,224"
            beak_hi_pts = "204,202 146,214 204,213"
        elif arch == "wren":
            beak_pts = "198,230 156,240 198,248"
            beak_hi_pts = "198,230 156,240 198,239"
        elif arch == "hummingbird":
            beak_pts = "208,224 106,232 208,236"
            beak_hi_pts = "208,224 106,232 208,230"
        elif arch == "heron":
            beak_pts = "206,158 108,172 206,180"
            beak_hi_pts = "206,158 108,172 206,169"
        elif arch == "shorebird":
            beak_pts = "202,212 156,222 202,230"
            beak_hi_pts = "202,212 156,222 202,221"
        elif arch == "gamebird":
            beak_pts = "188,196 154,206 188,214"
            beak_hi_pts = "188,196 154,206 188,205"
        elif arch == "gull":
            beak_pts = "198,198 138,210 198,218"
            beak_hi_pts = "198,198 138,210 198,208"
        elif arch == "alcid":
            beak_pts = "202,190 150,204 202,216"
            beak_hi_pts = "202,190 150,204 202,203"
        elif arch == "penguin":
            beak_pts = "208,176 150,188 208,198"
            beak_hi_pts = "208,176 150,188 208,187"
        elif arch == "weka":
            beak_pts = "194,196 138,210 194,222"
            beak_hi_pts = "194,196 138,210 194,209"
        else:
            beak_pts = "202,226 164,240 202,254"
            beak_hi_pts = "202,226 164,240 202,240"

        parts.append(
            f'<g filter="url(#lift-{sid})">'
            f'<polygon points="{beak_pts}" fill="{beak}"/>'
            f'<polygon points="{beak_hi_pts}" fill="{beak_hi}" opacity="0.55"/>'
            f"</g>"
        )

    if wattle:
        if arch == "gamebird":
            parts.append(
                f'<path d="M 192 214 C 178 228, 178 248, 190 256 C 202 256, 206 236, 202 216 Z" '
                f'fill="{wattle}" filter="url(#lift-{sid})"/>'
            )
        elif arch in ("crow", "songbird"):
            # Teardrop fleshy gape wattle tucked beneath the bill corner (Kokako & Saddleback)
            parts.append(
                f'<path d="M 198 242 C 192 252, 194 268, 204 270 C 214 270, 214 256, 208 244 Z" '
                f'fill="{wattle}" filter="url(#lift-{sid})"/>'
            )

    # 7. Eye + catchlight
    if arch == "owl":
        if eye_ring:
            parts.append(
                f'<circle cx="226" cy="210" r="18" fill="{eye_ring}"/>'
                f'<circle cx="282" cy="210" r="18" fill="{eye_ring}"/>'
            )
        parts.append(
            '<circle cx="226" cy="210" r="12" fill="#181512"/>'
            '<circle cx="222" cy="206" r="3.6" fill="#FAF7F0"/>'
            '<circle cx="282" cy="210" r="12" fill="#181512"/>'
            '<circle cx="278" cy="206" r="3.6" fill="#FAF7F0"/>'
        )
    else:
        if arch == "woodpecker":
            ex, ey = 232, 208
        elif arch == "hummingbird":
            ex, ey = 228, 224
        elif arch == "hawk":
            ex, ey = 228, 202
        elif arch == "heron":
            ex, ey = 222, 166
        elif arch == "duck":
            ex, ey = 212, 198
        elif arch == "shorebird":
            ex, ey = 226, 214
        elif arch == "gamebird":
            ex, ey = 208, 196
        elif arch == "gull":
            ex, ey = 218, 200
        elif arch == "alcid":
            ex, ey = 224, 198
        elif arch == "pelican":
            ex, ey = 216, 174
        elif arch == "kiwi":
            ex, ey = 190, 244
        elif arch == "parrot":
            ex, ey = 228, 196
        elif arch == "kakapo":
            ex, ey = 224, 204
        elif arch == "takahe":
            ex, ey = 216, 188
        elif arch == "weka":
            ex, ey = 214, 204
        elif arch == "falcon":
            ex, ey = 222, 166
        elif arch == "honeyeater":
            ex, ey = 224, 206
        elif arch == "penguin":
            ex, ey = 228, 178
        else:
            ex, ey = 228, 232
        if eye_ring:
            parts.append(f'<circle cx="{ex}" cy="{ey}" r="11" fill="{eye_ring}"/>')
        parts.append(
            f'<circle cx="{ex}" cy="{ey}" r="7.5" fill="{eye_color}"/>'
            f'<circle cx="{ex - 2.5}" cy="{ey - 2.5}" r="2.6" fill="#FAF7F0"/>'
        )

    return "\n  ".join(parts), body_path


def render_bird_svg(sp: dict[str, Any]) -> str:
    sid = sp["slug"]
    layers_svg, body_path = _bird_layers(sp, sid)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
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
    return apply_handcut(svg, sid, 2.8, is_bird=True)


NZ_VISITOR_SLUGS = {
    "masked-lapwing",
    "song-thrush",
    "australian-magpie",
    "common-myna",
    "eastern-rosella",
    "common-chaffinch",
    "european-greenfinch",
    "yellowhammer",
    "spotted-dove",
    "welcome-swallow",
}

RAPTOR_ARCHS = {"owl", "hawk", "falcon"}
WATER_ARCHS = {"duck", "heron", "shorebird", "gull", "pelican", "alcid", "penguin"}
SONGBIRD_ARCHS = {"songbird", "crested", "wren", "honeyeater"}


def _is_nz_species(sp: dict[str, Any]) -> bool:
    return bool(sp.get("maori_name")) or sp["slug"] in NZ_VISITOR_SLUGS or sp["archetype"] in {
        "kiwi",
        "kakapo",
        "takahe",
        "weka",
    }


def _species_group(sp: dict[str, Any]) -> str:
    arch = sp["archetype"]
    if arch in RAPTOR_ARCHS:
        return "raptors"
    if arch in WATER_ARCHS:
        return "water"
    if arch in SONGBIRD_ARCHS:
        return "songbirds"
    return "woodland"


def _eval_quad_y(x: float, segments: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]]) -> float:
    """Evaluate y(x) on a piecewise quadratic Bezier curve."""
    for (x0, y0), (x1, y1), (x2, y2) in segments:
        if x0 <= x <= x2 or (x < x0 and (x0, y0) == segments[0][0]) or (x > x2 and (x2, y2) == segments[-1][2]):
            a = x0 - 2.0 * x1 + x2
            b = 2.0 * (x1 - x0)
            c = x0 - x
            if abs(a) < 1e-6:
                t = -c / b if abs(b) > 1e-6 else 0.0
            else:
                disc = max(0.0, b * b - 4.0 * a * c)
                sqrt_d = math.sqrt(disc)
                t1 = (-b + sqrt_d) / (2.0 * a)
                t2 = (-b - sqrt_d) / (2.0 * a)
                t = t1 if 0.0 <= t1 <= 1.0 else t2
            t = max(0.0, min(1.0, t))
            return (1.0 - t) ** 2 * y0 + 2.0 * (1.0 - t) * t * y1 + t * t * y2
    return segments[-1][2][1]


def _build_shadowbox_svg(
    scene_id: str,
    title: str,
    subtitle: str,
    by_slug: dict[str, dict[str, Any]],
    prop_svgs: dict[str, str],
    placements: list[tuple[str, float, float, float, bool]],
    scenery_items: list[tuple[str, int, int, float]],
    branches_svg: str,
) -> str:
    placed = []
    defs_extra = []
    scenery_layers = []
    for idx, (pslug, sx, sy, ssc) in enumerate(scenery_items):
        raw = prop_svgs.get(pslug, "")
        if not raw:
            continue
        ns_svg = raw.replace(f"prop-{pslug}", f"sb-{scene_id}-{idx}-{pslug}")
        inner_start = ns_svg.find(">") + 1
        inner_end = ns_svg.rfind("</svg>")
        if inner_start > 0 and inner_end > inner_start:
            scenery_layers.append(
                f'<g transform="translate({sx}, {sy}) scale({ssc})">{ns_svg[inner_start:inner_end]}</g>'
            )

    for slug, foot_x, foot_y, sc, flip in placements:
        sp = by_slug[slug]
        sid = f"c-{scene_id}-{slug}"
        fx, fy = resolve_anchors(sp)["feet"]
        inner, bpath = _bird_layers(sp, sid)
        defs_extra.append(
            f'<filter id="drop-{sid}" x="-15%" y="-15%" width="135%" height="135%">'
            f'<feDropShadow dx="4" dy="7" stdDeviation="5" flood-color="#000" flood-opacity="0.34"/></filter>'
            f'<filter id="lift-{sid}" x="-15%" y="-15%" width="135%" height="135%">'
            f'<feDropShadow dx="2" dy="3" stdDeviation="3" flood-color="#000" flood-opacity="0.25"/></filter>'
            f'<clipPath id="bodyclip-{sid}"><path d="{bpath}"/></clipPath>'
        )
        if flip:
            tx = foot_x + fx * sc
            ty = foot_y - fy * sc
            tf = f"translate({tx:.1f}, {ty:.1f}) scale({-sc}, {sc})"
        else:
            tx = foot_x - fx * sc
            ty = foot_y - fy * sc
            tf = f"translate({tx:.1f}, {ty:.1f}) scale({sc})"
        placed.append(f'<g class="sb-bird" data-name="{sp["common_name"]}" transform="{tf}">{inner}</g>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 800" width="1280" height="800" id="svg-{scene_id}">
  <defs>
    <filter id="bg-grain-{scene_id}" x="0%" y="0%" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.65" numOctaves="2" stitchTiles="stitch" result="noise"/>
      <feColorMatrix type="saturate" values="0"/>
      <feBlend in="SourceGraphic" in2="noise" mode="multiply"/>
    </filter>
    <filter id="branch-drop-{scene_id}" x="-10%" y="-10%" width="120%" height="140%">
      <feDropShadow dx="3" dy="8" stdDeviation="6" flood-color="#000" flood-opacity="0.32"/>
    </filter>
    {''.join(defs_extra)}
  </defs>
  <rect class="sb-bg" width="1280" height="800" fill="#18201d"/>
  <rect class="sb-grain" width="1280" height="800" fill="#18201d" filter="url(#bg-grain-{scene_id})" opacity="0.34"/>
  {''.join(scenery_layers)}
  {branches_svg}
  {''.join(placed)}
  <text class="sb-title" x="48" y="756" fill="#e8e1d3" font-family="Georgia, serif" font-size="25" font-weight="700">{title}</text>
  <text class="sb-sub" x="1232" y="756" text-anchor="end" fill="#9aa8a0" font-family="Georgia, serif" font-style="italic" font-size="17">{subtitle}</text>
</svg>"""


def _build_html_pages(
    catalog: list[dict[str, Any]],
    props_catalog: list[dict[str, Any]],
    cards: list[str],
    arch_options: str,
    group_counts: dict[str, int],
    shadowbox_scenes: dict[str, str],
    asset_prefix: str,
) -> tuple[str, str]:
    default_sp = next((s for s in catalog if s["slug"] == "northern-cardinal"), catalog[0])
    default_slug = default_sp["slug"]
    water_demo_sp = next((s for s in catalog if s["slug"] == "mallard"), default_sp)
    water_demo_slug = water_demo_sp["slug"]
    sorted_species = sorted(catalog, key=lambda s: s["common_name"])

    prop_bird_menu = "".join(
        f'<button type="button" class="bird-opt{" active" if s["slug"] == default_slug else ""}" '
        f'data-slug="{s["slug"]}" data-arch="{s["archetype"]}" '
        f'data-search="{s["common_name"].lower()} {s.get("maori_name", "").lower()} {s["ebird_code"]} {s["archetype"]}" '
        f'data-label="{s["common_name"]} ({s["archetype"]})" '
        f'onclick="selectPropBird(\'{s["slug"]}\')">'
        f'<img src="{asset_prefix}birds/{s["slug"]}.svg" alt="" loading="lazy" decoding="async">'
        f'<span><strong>{s["common_name"]}</strong> <em>({s["archetype"]})</em></span>'
        f"</button>"
        for s in sorted_species
    )

    studio_bird_opts = "".join(
        f'<option value="{s["slug"]}"{" selected" if s["slug"] == default_slug else ""}>'
        f'{s["common_name"]}{" · " + s["maori_name"] if s.get("maori_name") else ""} ({s["ebird_code"]})'
        f"</option>"
        for s in sorted_species
    )
    perch_props = [
        p for p in props_catalog
        if p["layer"] == "back" and p["category"] != "backdrop" and "portrait" in p.get("contexts", ["portrait"])
    ]
    backdrop_props = [p for p in props_catalog if p["category"] == "backdrop"]
    front_props = [p for p in props_catalog if p["layer"] == "front"]

    studio_back_opts = (
        '<option value="">Pure Cutout (No Perch / Backdrop)</option>'
        '<optgroup label="Portrait Backdrops">'
        + "".join(f'<option value="{p["slug"]}">{p["name"]}</option>' for p in backdrop_props)
        + '</optgroup><optgroup label="Perches &amp; Water Habitats">'
        + "".join(
            f'<option value="{p["slug"]}"{" selected" if p["slug"] == "branch-berries" else ""}>{p["name"]}</option>'
            for p in perch_props
        )
        + "</optgroup>"
    )
    studio_front_opts = (
        '<option value="">None</option>'
        '<optgroup label="Weather &amp; Atmosphere">'
        + "".join(
            f'<option value="{p["slug"]}"{" selected" if p["slug"] == "snowflakes" else ""}>{p["name"]}</option>'
            for p in front_props
            if p["category"] in ("weather", "natural", "seasonal")
        )
        + '</optgroup><optgroup label="Fun Hats, Eyewear &amp; Props">'
        + "".join(
            f'<option value="{p["slug"]}">{p["name"]}</option>'
            for p in front_props
            if p["category"] == "fun"
        )
        + "</optgroup>"
    )

    species_meta_json = json.dumps(
        {
            s["slug"]: {
                "n": s["common_name"],
                "m": s.get("maori_name", ""),
                "sci": s["scientific_name"],
                "c": s["ebird_code"],
                "a": s["archetype"],
                "sc": s["relative_scale"],
                "z": s.get("zones", []),
                "b": s.get("biomes", []),
                "act": s.get("activity", "diurnal"),
                "r": s.get("regions", []),
                "anc": s["anchors"],
            }
            for s in catalog
        },
        separators=(",", ":"),
    )
    props_meta_json = json.dumps(
        {
            p["slug"]: {
                "n": p["name"],
                "l": p["layer"],
                "cat": p["category"],
                "anc": p["anchor"],
                "ctx": p.get("contexts", ["portrait"]),
                "tr": p.get("triggers", []),
                "z": p.get("zones", []),
                "b": p.get("biomes", []),
                "r": p.get("regions", []),
                "ca": p.get("compatible_archetypes", []),
            }
            for p in props_catalog
        },
        separators=(",", ":"),
    )
    canonical_anchors_json = json.dumps(CANONICAL_ANCHORS, separators=(",", ":"))

    by_slug_cat = {s["slug"]: s for s in catalog}

    def _demo_slug_for_prop(p: dict[str, Any]) -> str:
        p_zones = p.get("zones") or []
        p_biomes = p.get("biomes") or []
        p_regions = p.get("regions") or []
        if "polar" in p_biomes and "emperor-penguin" in by_slug_cat:
            return "emperor-penguin"
        if "trunk" in p_zones and "canopy" not in p_zones and "downy-woodpecker" in by_slug_cat:
            return "downy-woodpecker"
        if "desert" in p_biomes and "greater-roadrunner" in by_slug_cat:
            return "greater-roadrunner"
        if "shore" in p_zones and "coastal" in p_biomes and "little-penguin" in by_slug_cat:
            return "little-penguin"
        if "ground" in p_zones and "canopy" not in p_zones and "north-island-brown-kiwi" in by_slug_cat:
            return "north-island-brown-kiwi"
        if "water" in p_zones and "canopy" not in p_zones:
            return water_demo_slug
        if "nz" in p_regions and "tui" in by_slug_cat:
            return "tui"
        return default_slug

    prop_cat_counts = {"all": len(props_catalog), "perch": 0, "backdrop": 0, "weather": 0, "fun": 0, "scenery": 0}
    prop_cards = []
    for p in props_catalog:
        slug = p["slug"]
        anc = p["anchor"]
        cat = p["category"]
        contexts = p.get("contexts", ["portrait"])
        is_scenery_only = contexts == ["shadowbox"] or cat in ("scenery", "scene")
        compat = p.get("compatible_archetypes", [])
        demo_slug = _demo_slug_for_prop(p)

        if is_scenery_only:
            ui_cat = "scenery"
        elif cat == "backdrop":
            ui_cat = "backdrop"
        elif p["layer"] == "back":
            ui_cat = "perch"
        elif cat in ("weather", "natural") and p["layer"] == "front":
            ui_cat = "weather"
        else:
            ui_cat = "fun"
        prop_cat_counts[ui_cat] += 1

        prop_img = (
            f'<div class="show-layer {p["layer"]} prop-demo-overlay" data-anchor="{anc}">'
            f'<img src="{asset_prefix}props/{slug}.svg" alt="{p["name"]}" loading="lazy" decoding="async">'
            f"</div>"
        )
        if is_scenery_only:
            stage_inner = prop_img
            badge = cat
        else:
            init_bird = demo_slug if (compat and default_sp["archetype"] not in compat) else (demo_slug if p.get("biomes") or p.get("regions") else default_slug)
            compat_attr = f' data-compat="{",".join(compat)}"' if compat else ""
            demo_attr = f' data-demo="{demo_slug}"'
            dx = dy = 0
            init_anc = by_slug_cat.get(init_bird, default_sp)["anchors"]
            if anc in init_anc and anc in CANONICAL_ANCHORS:
                dx = init_anc[anc][0] - CANONICAL_ANCHORS[anc][0]
                dy = init_anc[anc][1] - CANONICAL_ANCHORS[anc][1]
            tf = f' style="transform:translate({dx / 5.12:.2f}%,{dy / 5.12:.2f}%)"' if (dx or dy) else ""
            prop_img = (
                f'<div class="show-layer {p["layer"]} prop-demo-overlay" data-anchor="{anc}"{compat_attr}{demo_attr}{tf}>'
                f'<img src="{asset_prefix}props/{slug}.svg" alt="{p["name"]}" loading="lazy" decoding="async">'
                f"</div>"
            )
            bird_img = (
                f'<div class="bird-layer">'
                f'<img class="prop-demo-bird"{compat_attr}{demo_attr} src="{asset_prefix}birds/{init_bird}.svg" alt="" loading="lazy" decoding="async">'
                f"</div>"
            )
            stage_inner = f"{prop_img}{bird_img}" if p["layer"] == "back" else f"{bird_img}{prop_img}"
            badge = f'{p["layer"]} · {anc}'

        trig = ", ".join(p.get("triggers", []))
        p_search = f'{p["name"]} {slug} {cat} {anc} {trig}'.lower()
        prop_cards.append(
            f'<div class="card prop-card" data-prop="{slug}" data-pcat="{ui_cat}" data-psearch="{p_search}">'
            f'<div class="stage">{stage_inner}</div>'
            f'<div class="meta">'
            f'<div class="meta-top"><strong>{p["name"]}</strong><code class="code-pill">{badge}</code></div>'
            f'<span>{trig or cat}</span>'
            f"</div></div>"
        )

    init_back_dx = default_sp["anchors"]["feet"][0] - CANONICAL_ANCHORS["feet"][0]
    init_back_dy = default_sp["anchors"]["feet"][1] - CANONICAL_ANCHORS["feet"][1]
    init_back_tf = (
        f"transform:translate({init_back_dx / 5.12:.2f}%,{init_back_dy / 5.12:.2f}%)"
        if (init_back_dx or init_back_dy)
        else ""
    )

    index_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="PaperBIRB — Paper Botanical &amp; Illustrated Repository of Birds. {len(catalog)} open-source stacked construction-paper SVG birds and {len(props_catalog)} composable cut-paper props for PerchFrame, BirdNET-Go, and e-ink displays.">
<meta property="og:title" content="PaperBIRB — {len(catalog)} Open-Source Cut-Paper SVG Birds">
<meta property="og:description" content="Stacked construction-paper SVG bird illustrations, portrait backdrops, perches, and weather/seasonal props for PerchFrame, BirdNET-Go, and e-ink displays.">
<meta property="og:type" content="website">
<meta property="og:url" content="https://paperbirb.perchframe.org/">
<link rel="icon" type="image/svg+xml" href="{asset_prefix}assets/icon-dark.svg" media="(prefers-color-scheme: dark)">
<link rel="icon" type="image/svg+xml" href="{asset_prefix}assets/icon-light.svg" media="(prefers-color-scheme: light)">
<title>PaperBIRB — Paper Botanical &amp; Illustrated Repository of Birds</title>
<style>
  :root {{
    --bg: #121816;
    --surface: #19211e;
    --surface-2: #212b27;
    --card: #1f2825;
    --stage: #2d3833;
    --border: rgba(243, 239, 230, 0.11);
    --text: #f3efe6;
    --muted: #98a69f;
    --accent: #52d987;
    --accent-ink: #0b1710;
    --accent-bg: rgba(82, 217, 135, 0.14);
    --code-bg: #0f1412;
  }}
  body.cream {{
    --bg: #efe8da;
    --surface: #f7f2e7;
    --surface-2: #ebe3d3;
    --card: #fbf7ef;
    --stage: #e8dfd0;
    --border: rgba(28, 38, 32, 0.13);
    --text: #1b251f;
    --muted: #56645c;
    --accent: #1f7a49;
    --accent-ink: #faf6ee;
    --accent-bg: rgba(31, 122, 73, 0.12);
    --code-bg: #e5dccb;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; background: var(--bg); color: var(--text);
    font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    line-height: 1.55; transition: background .18s ease, color .18s ease;
  }}
  .wrap {{ max-width: 1340px; margin: 0 auto; padding: 0 24px 64px; }}
  nav.topbar {{
    position: sticky; top: 0; z-index: 30;
    backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
    background: color-mix(in srgb, var(--bg) 88%, transparent);
    border-bottom: 1px solid var(--border);
  }}
  .topbar-inner {{
    max-width: 1340px; margin: 0 auto; padding: 11px 24px;
    display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  }}
  .brand {{ display: flex; align-items: center; gap: 11px; text-decoration: none; color: var(--text); }}
  .brand img {{ width: 36px; height: 36px; border-radius: 10px; display: block; box-shadow: 0 4px 12px rgba(0,0,0,0.24); }}
  .brand strong {{ font-family: Georgia, "Iowan Old Style", serif; font-size: 20px; letter-spacing: -0.01em; }}
  .brand-tag {{ font-size: 11.5px; color: var(--muted); font-weight: 600; padding-left: 8px; border-left: 1px solid var(--border); }}
  @media (max-width: 640px) {{ .brand-tag {{ display: none; }} }}
  .logo-light {{ display: none !important; }}
  body.cream .logo-dark {{ display: none !important; }}
  body.cream .logo-light {{ display: block !important; }}
  .nav-links {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
  .nav-links a.nav-text {{
    color: var(--muted); text-decoration: none; font-size: 13px; font-weight: 600;
    padding: 6px 9px; border-radius: 8px; transition: color .15s, background .15s;
  }}
  .nav-links a.nav-text:hover {{ color: var(--text); background: var(--surface); }}
  button, a.btn, input, select {{
    background: var(--card); color: var(--text); border: 1px solid var(--border);
    border-radius: 10px; padding: 8px 13px; font-weight: 600; font-size: 13px;
    text-decoration: none; font-family: inherit;
  }}
  button, a.btn, select {{ cursor: pointer; }}
  button:hover, a.btn:hover {{ border-color: color-mix(in srgb, var(--text) 32%, transparent); }}
  a.btn-primary, button.btn-primary {{ background: var(--accent); color: var(--accent-ink); border-color: transparent; font-weight: 700; }}
  a.btn-primary:hover, button.btn-primary:hover {{ filter: brightness(1.06); }}

  /* Hero + Interactive Paper Studio */
  .hero {{
    margin-top: 26px; padding: 34px 36px;
    background: var(--surface); border: 1px solid var(--border); border-radius: 26px;
    display: grid; grid-template-columns: 1.25fr minmax(300px, 380px); gap: 34px; align-items: center;
  }}
  @media (max-width: 960px) {{
    .hero {{ grid-template-columns: 1fr; padding: 26px 22px; }}
  }}
  .eyebrow-row {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }}
  .eyebrow {{
    display: inline-flex; align-items: center; gap: 6px; font-size: 11.5px; font-weight: 800;
    letter-spacing: 0.06em; text-transform: uppercase;
    color: var(--accent); background: var(--accent-bg); padding: 4px 11px; border-radius: 999px;
  }}
  .sister-pill {{
    font-size: 12px; font-weight: 600; color: var(--muted); text-decoration: none;
    padding: 3px 10px; border-radius: 999px; border: 1px solid var(--border); background: var(--card);
  }}
  .sister-pill:hover {{ color: var(--text); border-color: var(--accent); }}
  .hero h1 {{ margin: 0; font-family: Georgia, "Iowan Old Style", serif; font-size: clamp(32px, 4.2vw, 48px); line-height: 1.06; letter-spacing: -0.02em; }}
  .hero .lead {{ margin: 12px 0 0; max-width: 64ch; color: var(--muted); font-size: 15.5px; line-height: 1.6; }}
  .hero .lead a {{ color: var(--accent); text-decoration: none; font-weight: 700; }}
  .hero .lead a:hover {{ text-decoration: underline; }}
  .stats {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 18px; }}
  .stat {{
    background: var(--card); border: 1px solid var(--border); border-radius: 999px;
    padding: 4px 12px; font-size: 12px; font-weight: 600; color: var(--text);
  }}
  .hero-actions {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 22px; }}

  /* Hero Studio Card */
  .studio-box {{
    background: var(--card); border: 1px solid var(--border); border-radius: 22px;
    padding: 16px; display: flex; flex-direction: column; gap: 11px;
    box-shadow: 0 18px 46px rgba(0,0,0,0.22);
  }}
  .studio-head {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
  .studio-head span {{ font-size: 11.5px; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase; color: var(--accent); }}
  .studio-stage {{
    position: relative; width: 100%; aspect-ratio: 1;
    background: var(--stage); border-radius: 16px; overflow: hidden;
    border: 1px solid var(--border);
  }}
  .studio-stage .s-layer {{ position: absolute; inset: 10px; pointer-events: none; }}
  .studio-stage .s-layer img, .studio-stage .s-layer svg {{ width: 100%; height: 100%; display: block; }}
  .studio-stage.flipped .s-flip-wrap {{ transform: scaleX(-1); }}
  .s-flip-wrap {{ position: absolute; inset: 0; transition: transform .18s ease; }}
  .studio-controls {{ display: grid; grid-template-columns: 1fr 1fr; gap: 7px; }}
  .studio-controls select {{ width: 100%; padding: 7px 9px; font-size: 12px; border-radius: 9px; background: var(--surface); }}
  .studio-controls select.full {{ grid-column: 1 / -1; }}
  .studio-btns {{ display: flex; gap: 6px; flex-wrap: wrap; justify-content: space-between; }}
  .studio-btns button, .studio-btns a.btn {{ flex: 1; padding: 7px 9px; font-size: 12px; text-align: center; white-space: nowrap; }}

  /* Pillars */
  .pillars {{
    margin-top: 20px; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px;
  }}
  @media (max-width: 860px) {{ .pillars {{ grid-template-columns: 1fr; }} }}
  .pillar {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 18px; padding: 20px 22px;
  }}
  .pillar h3 {{ margin: 0 0 6px; font-family: Georgia, serif; font-size: 18px; }}
  .pillar p {{ margin: 0; font-size: 13.5px; color: var(--muted); }}

  /* Section headings & Filter Bars */
  .section-head {{
    margin: 46px 0 14px; display: flex; justify-content: space-between; align-items: flex-end; flex-wrap: wrap; gap: 14px;
  }}
  .section-head h2 {{ margin: 0; font-family: Georgia, serif; font-size: 28px; }}
  .section-head p {{ margin: 4px 0 0; color: var(--muted); font-size: 14px; }}

  .pill-row {{ display: flex; flex-wrap: wrap; gap: 7px; margin-bottom: 12px; align-items: center; }}
  .filter-pill {{
    padding: 6px 13px; border-radius: 999px; font-size: 12.5px; font-weight: 700;
    background: var(--surface); color: var(--muted); border: 1px solid var(--border);
    transition: background .14s, color .14s, border-color .14s;
  }}
  .filter-pill:hover {{ color: var(--text); }}
  .filter-pill.active {{ background: var(--accent); color: var(--accent-ink); border-color: transparent; }}

  .qc-bar {{
    display: flex; gap: 10px; flex-wrap: wrap; align-items: center;
    padding: 12px 14px; background: var(--surface); border: 1px solid var(--border);
    border-radius: 16px; margin-bottom: 18px;
  }}
  .search-wrap {{ position: relative; display: inline-flex; align-items: center; flex: 1; min-width: 230px; max-width: 340px; }}
  .search-wrap input {{ width: 100%; padding-right: 32px; font-weight: 500; }}
  .search-clear {{
    position: absolute; right: 7px; border: 0; background: transparent; color: var(--muted);
    padding: 2px 6px; font-size: 14px; display: none;
  }}
  .search-clear.show {{ display: block; }}
  .seg {{
    display: inline-flex; background: var(--code-bg); border: 1px solid var(--border);
    border-radius: 11px; padding: 3px; gap: 2px;
  }}
  .seg button {{
    border: 0; background: transparent; color: var(--muted); padding: 5px 10px;
    border-radius: 8px; font-size: 12px; font-weight: 700;
  }}
  .seg button:hover {{ color: var(--text); }}
  .seg button.active {{ background: var(--card); color: var(--text); box-shadow: 0 1px 4px rgba(0,0,0,0.22); }}
  .count-note {{ font-size: 12.5px; color: var(--muted); margin-left: auto; font-weight: 600; }}

  .anchor-legend {{
    display: none; align-items: center; gap: 12px; flex-wrap: wrap;
    font-size: 12px; color: var(--muted); margin: -6px 0 14px 4px;
  }}
  body.show-anchors .anchor-legend {{ display: flex; }}
  .al-dot {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; margin-right: 5px; border: 1.5px solid #111; vertical-align: middle; }}

  /* Grids & Cards */
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 18px; }}
  body.size-128 .bird-grid {{ grid-template-columns: repeat(auto-fill, minmax(152px, 1fr)); gap: 13px; }}
  body.size-64 .bird-grid {{ grid-template-columns: repeat(auto-fill, minmax(96px, 1fr)); gap: 10px; }}
  body.size-64 .bird-grid .meta span,
  body.size-64 .bird-grid .code-pill,
  body.size-64 .bird-grid .maori-tag {{ display: none; }}
  body.size-64 .bird-grid .meta strong {{ font-size: 12px; }}
  .card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 18px; padding: 13px;
    cursor: pointer; transition: transform 0.14s ease, border-color 0.14s ease;
    display: flex; flex-direction: column;
  }}
  .card:hover {{ transform: translateY(-2px); border-color: color-mix(in srgb, var(--accent) 48%, var(--border)); }}
  body.size-64 .bird-card {{ padding: 8px; border-radius: 12px; }}

  .stage {{ position: relative; aspect-ratio: 1; background: var(--stage); border-radius: 14px; padding: 8px; overflow: hidden; }}
  .stage-inner {{ position: relative; width: 100%; height: 100%; transition: transform 0.2s ease; transform-origin: 50% 82%; }}
  body.true-scale .bird-card .stage-inner {{ transform: scale(var(--sp-scale, 1)); }}
  .bird-layer, .prop-layer, .show-layer, .anchor-layer {{ position: absolute; inset: 8px; }}
  .bird-layer {{ z-index: 2; }}
  .prop-perch, .prop-backdrop, .show-layer.back {{ z-index: 1; }}
  .prop-front, .show-layer.front {{ z-index: 3; }}
  .anchor-layer {{ z-index: 4; display: none; pointer-events: none; }}
  body.show-anchors .anchor-layer {{ display: block; }}
  .prop-perch, .prop-backdrop, .prop-front {{ display: none; }}
  body.mode-perch .prop-perch {{ display: block; }}
  body.mode-backdrop .prop-backdrop {{ display: block; }}
  body.mode-fun .prop-perch, body.mode-fun .prop-front {{ display: block; }}
  .stage img, .stage svg {{ width: 100%; height: 100%; display: block; }}

  .meta {{ margin-top: 11px; display: flex; flex-direction: column; gap: 3px; }}
  .meta-top {{ display: flex; align-items: baseline; justify-content: space-between; gap: 6px; }}
  .meta strong {{ font-family: Georgia, serif; font-size: 16.5px; line-height: 1.22; }}
  .maori-tag {{ font-size: 12px; font-weight: 700; color: var(--accent); line-height: 1.2; }}
  .code-pill {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11px;
    padding: 1px 6px; border-radius: 6px; background: var(--surface); color: var(--muted);
    border: 1px solid var(--border); flex-shrink: 0;
  }}
  .meta span {{ font-family: Georgia, serif; font-style: italic; font-size: 12px; color: var(--muted); }}

  .empty-state {{
    display: none; text-align: center; padding: 38px 20px; background: var(--surface);
    border: 1px dashed var(--border); border-radius: 18px; color: var(--muted);
  }}

  /* Inspector Lightbox */
  .lightbox {{
    position: fixed; inset: 0; z-index: 1000;
    background: rgba(9, 13, 11, 0.84); backdrop-filter: blur(7px); -webkit-backdrop-filter: blur(7px);
    display: none; align-items: center; justify-content: center; padding: 18px;
  }}
  .lightbox.open {{ display: flex; }}
  .lb-panel {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 24px;
    padding: 22px; width: min(94vw, 820px); max-height: 92vh; overflow-y: auto;
    display: grid; grid-template-columns: minmax(260px, 1fr) 1fr; gap: 22px;
    box-shadow: 0 28px 72px rgba(0,0,0,0.58);
  }}
  @media (max-width: 720px) {{
    .lb-panel {{ grid-template-columns: 1fr; padding: 16px; gap: 14px; }}
  }}
  .lb-stage-col {{ display: flex; flex-direction: column; gap: 10px; }}
  .lb-stage {{
    position: relative; width: 100%; aspect-ratio: 1;
    background: var(--stage); border-radius: 18px; overflow: hidden; border: 1px solid var(--border);
  }}
  .lb-stage .s-layer {{ position: absolute; inset: 12px; pointer-events: none; }}
  .lb-stage .s-layer img, .lb-stage .s-layer svg {{ width: 100%; height: 100%; display: block; }}
  .lb-stage.flipped .s-flip-wrap {{ transform: scaleX(-1); }}
  .lb-quick {{ display: flex; gap: 6px; flex-wrap: wrap; }}
  .lb-quick button {{ flex: 1; padding: 7px 10px; font-size: 12px; }}

  .lb-info-col {{ display: flex; flex-direction: column; justify-content: space-between; gap: 14px; }}
  .lb-head {{ display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }}
  .lb-head h3 {{ margin: 0; font-family: Georgia, serif; font-size: 26px; line-height: 1.12; }}
  .lb-maori {{ font-size: 14px; font-weight: 700; color: var(--accent); margin-top: 3px; }}
  .lb-sci {{ font-family: Georgia, serif; font-style: italic; font-size: 14.5px; color: var(--muted); margin-top: 3px; }}
  .lb-specs {{
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px;
    background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 11px 13px;
    font-size: 12.5px;
  }}
  .lb-specs div span {{ display: block; font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); font-weight: 700; }}
  .lb-specs div strong {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.5px; }}
  .lb-dress {{ display: flex; flex-direction: column; gap: 7px; }}
  .lb-dress label {{ font-size: 11.5px; font-weight: 700; color: var(--muted); display: flex; flex-direction: column; gap: 4px; }}
  .lb-dress select {{ width: 100%; padding: 7px 10px; font-size: 12.5px; }}
  .lb-downloads {{ display: flex; flex-wrap: wrap; gap: 8px; }}
  .lb-downloads a.btn, .lb-downloads button {{ flex: 1; text-align: center; padding: 8px 11px; font-size: 12.5px; white-space: nowrap; }}
  .lb-nav {{ display: flex; justify-content: space-between; align-items: center; padding-top: 10px; border-top: 1px solid var(--border); gap: 8px; }}

  /* Searchable Bird Picker for Props */
  .bird-picker {{ position: relative; }}
  .bird-picker-btn {{
    display: inline-flex; align-items: center; gap: 8px;
    padding: 6px 12px 6px 7px; min-width: 240px; justify-content: space-between;
  }}
  .bird-picker-btn .bp-left {{ display: inline-flex; align-items: center; gap: 8px; }}
  .bird-picker-btn img {{ width: 26px; height: 26px; border-radius: 7px; background: var(--stage); padding: 2px; display: block; }}
  .bird-menu {{
    position: absolute; top: calc(100% + 6px); left: 0; z-index: 40;
    width: 310px; max-height: 380px; display: none; flex-direction: column;
    background: var(--card); border: 1px solid var(--border); border-radius: 14px;
    box-shadow: 0 18px 44px rgba(0,0,0,0.45); padding: 8px; gap: 6px;
  }}
  .bird-picker.open .bird-menu {{ display: flex; }}
  .bird-menu input {{ width: 100%; min-width: 0; padding: 6px 10px; font-size: 12.5px; background: var(--surface); }}
  .bird-menu-list {{ overflow-y: auto; max-height: 310px; display: flex; flex-direction: column; gap: 2px; }}
  .bird-opt {{
    width: 100%; display: flex; align-items: center; gap: 10px;
    padding: 6px 8px; border: 0; border-radius: 9px; background: transparent;
    color: var(--text); text-align: left; font-size: 13px; cursor: pointer;
  }}
  .bird-opt:hover {{ background: var(--stage); }}
  .bird-opt.active {{ background: var(--accent-bg); }}
  .bird-opt img {{ width: 28px; height: 28px; border-radius: 7px; background: var(--stage); padding: 2px; flex-shrink: 0; display: block; }}
  .bird-opt em {{ font-style: normal; color: var(--muted); font-size: 12px; font-weight: 500; }}
  .preset-chips {{ display: inline-flex; gap: 5px; flex-wrap: wrap; }}
  .preset-chips button {{ padding: 6px 10px; font-size: 12px; border-radius: 999px; }}

  /* Info panels (Use & Contribute) */
  .two-col {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 20px; margin-top: 48px; }}
  .panel {{ background: var(--surface); border: 1px solid var(--border); border-radius: 22px; padding: 26px 28px; }}
  .panel h2 {{ margin: 0 0 8px; font-family: Georgia, serif; font-size: 24px; }}
  .panel p {{ margin: 0 0 14px; color: var(--muted); font-size: 14px; }}
  .panel ol {{ margin: 0 0 16px; padding-left: 20px; display: flex; flex-direction: column; gap: 8px; font-size: 14px; }}
  .panel li strong {{ color: var(--text); }}
  pre {{
    margin: 0 0 14px; padding: 13px 15px; border-radius: 12px;
    background: var(--code-bg); border: 1px solid var(--border);
    overflow-x: auto; font-size: 12.5px; line-height: 1.5;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace; color: var(--text);
  }}
  code {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.92em; }}
  .inline-links {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 12px; }}

  footer {{
    margin-top: 56px; padding-top: 20px; border-top: 1px solid var(--border);
    display: flex; justify-content: space-between; flex-wrap: wrap; gap: 12px;
    color: var(--muted); font-size: 13px;
  }}
  footer a {{ color: var(--text); text-decoration: none; font-weight: 600; }}
  footer a:hover {{ color: var(--accent); }}
</style>
</head>
<body class="mode-perch">
  <script>
    if (localStorage.getItem('paperbirb-theme') === 'cream') document.body.classList.add('cream');
  </script>
  <nav class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="#">
        <img class="logo-dark" src="{asset_prefix}assets/icon-dark.svg" alt="PaperBIRB">
        <img class="logo-light" src="{asset_prefix}assets/icon-light.svg" alt="PaperBIRB">
        <strong>PaperBIRB</strong>
        <span class="brand-tag">Cut-Paper Bird SVGs</span>
      </a>
      <div class="nav-links">
        <a class="nav-text" href="#flock">Flock ({len(catalog)})</a>
        <a class="nav-text" href="#props-showcase">Props ({len(props_catalog)})</a>
        <a class="nav-text" href="collage.html">Shadowbox</a>
        <a class="nav-text" href="#use">Use API</a>
        <a class="nav-text" href="#contribute">Contribute</a>
        <a class="nav-text" href="https://perchframe.org" target="_blank" rel="noopener">PerchFrame ↗</a>
        <button type="button" onclick="togglePaperTheme()" id="theme-btn">Charcoal / Cream</button>
        <a class="btn" href="https://github.com/ahze/PaperBIRB" target="_blank" rel="noopener">GitHub</a>
      </div>
    </div>
  </nav>

  <div class="wrap">
    <section class="hero">
      <div>
        <div class="eyebrow-row">
          <span class="eyebrow">Open-Source MIT SVG Library</span>
          <a class="sister-pill" href="https://perchframe.org" target="_blank" rel="noopener">Built for PerchFrame ↗</a>
        </div>
        <h1>PaperBIRB</h1>
        <p class="lead">
          <strong>Paper Botanical &amp; Illustrated Repository of Birds</strong> — {len(catalog)} borderless, stacked construction-paper SVG bird illustrations across North America, Europe, and Aotearoa New Zealand, paired with {len(props_catalog)} composable perches, forest backdrops, and weather props for <a href="https://perchframe.org" target="_blank" rel="noopener">PerchFrame</a>, <strong>BirdNET-Go</strong>, and e-ink displays.
        </p>
        <div class="stats">
          <span class="stat">{len(catalog)} Species</span>
          <span class="stat">{len(props_catalog)} Composable Props</span>
          <span class="stat">{len(ARCHETYPE_ANCHORS)} Body Archetypes</span>
          <span class="stat">NA · Europe · NZ · Polar</span>
          <span class="stat">Schema v2</span>
          <span class="stat">~2 KB per SVG</span>
          <span class="stat">MIT License</span>
        </div>
        <div class="hero-actions">
          <a class="btn btn-primary" href="#flock">Explore {len(catalog)} Birds ↓</a>
          <a class="btn" href="collage.html">Interactive Shadowboxes →</a>
          <a class="btn" href="{asset_prefix}catalog.json">catalog.json</a>
          <a class="btn" href="#contribute">Contribute a Bird</a>
        </div>
      </div>

      <div class="studio-box" aria-label="Interactive PaperBIRB Specimen Composer">
        <div class="studio-head">
          <span>Interactive Paper Studio</span>
          <code class="code-pill" id="studio-code">norcar</code>
        </div>
        <div class="studio-stage" id="studio-stage">
          <div class="s-flip-wrap">
            <div class="s-layer" id="studio-back" style="{init_back_tf}">
              <img id="studio-back-img" src="{asset_prefix}props/branch-berries.svg" alt="">
            </div>
            <div class="s-layer" id="studio-bird">
              <img id="studio-bird-img" src="{asset_prefix}birds/{default_slug}.svg" alt="{default_sp["common_name"]}">
            </div>
            <div class="s-layer" id="studio-front">
              <img id="studio-front-img" src="{asset_prefix}props/snowflakes.svg" alt="">
            </div>
            <div class="s-layer" id="studio-anchors" style="display:none"></div>
          </div>
        </div>
        <div class="studio-controls">
          <select id="studio-bird-sel" class="full" aria-label="Choose species" onchange="updateStudio()">{studio_bird_opts}</select>
          <select id="studio-back-sel" aria-label="Choose backdrop or perch" onchange="updateStudio()">{studio_back_opts}</select>
          <select id="studio-front-sel" aria-label="Choose front prop" onchange="updateStudio()">{studio_front_opts}</select>
        </div>
        <div class="studio-btns">
          <button type="button" class="btn-primary" onclick="shuffleStudio()">Shuffle</button>
          <button type="button" onclick="document.getElementById('studio-stage').classList.toggle('flipped')">Flip</button>
          <button type="button" onclick="toggleStudioAnchors()" id="studio-anc-btn">Anchors</button>
          <a class="btn" id="studio-dl" href="{asset_prefix}birds/{default_slug}.svg" download="{default_slug}.svg">⬇ SVG</a>
        </div>
      </div>
    </section>

    <section class="pillars" aria-label="Design highlights">
      <div class="pillar">
        <h3>Stacked Construction-Paper Tactility</h3>
        <p>Every bird is cut from 5–9 matte dyed-cardstock layers with hand-cut paper edges, tight cut-edge shadows, and bold Charley Harper silhouettes — legible at 64px and crisp on 6-color e-ink.</p>
      </div>
      <div class="pillar">
        <h3>Composable Backdrops, Perches &amp; Props</h3>
        <p>Birds stay pure and borderless. Native flora perches, woodland backdrops, pond ripples, rain umbrellas, and hats align automatically via per-species <code>crown</code>, <code>eye</code>, <code>neck</code>, and <code>feet</code> anchors.</p>
      </div>
      <div class="pillar">
        <h3>BirdNET-Go, eBird &amp; Māori Taxonomy</h3>
        <p>Indexed by exact eBird Clements <code>common_name</code>, <code>scientific_name</code>, 6-letter <code>ebird_code</code>, <code>maori_name</code> (Te Reo Māori), and <code>relative_scale</code> for zero-glue acoustic birding integration.</p>
      </div>
    </section>

    <div class="section-head" id="flock">
      <div>
        <h2>The Flock ({len(catalog)} Species)</h2>
        <p>Click any bird to inspect anchors, try backdrops &amp; props live, copy its URL, or download the raw <code>512×512</code> SVG.</p>
      </div>
    </div>

    <div class="pill-row" role="tablist" aria-label="Filter species by group">
      <button type="button" class="filter-pill active" data-group="" onclick="setGroupFilter(this, '')">All ({len(catalog)})</button>
      <button type="button" class="filter-pill" data-group="nz" onclick="setGroupFilter(this, 'nz')">Aotearoa / NZ ({group_counts["nz"]})</button>
      <button type="button" class="filter-pill" data-group="songbirds" onclick="setGroupFilter(this, 'songbirds')">Songbirds &amp; Crested ({group_counts["songbirds"]})</button>
      <button type="button" class="filter-pill" data-group="water" onclick="setGroupFilter(this, 'water')">Waterfowl &amp; Coast ({group_counts["water"]})</button>
      <button type="button" class="filter-pill" data-group="raptors" onclick="setGroupFilter(this, 'raptors')">Owls &amp; Raptors ({group_counts["raptors"]})</button>
      <button type="button" class="filter-pill" data-group="woodland" onclick="setGroupFilter(this, 'woodland')">Woodland &amp; Flightless ({group_counts["woodland"]})</button>
    </div>

    <div class="qc-bar">
      <div class="search-wrap">
        <input id="search" type="search" placeholder="Search bird, Māori, or eBird (/)" oninput="filterBirds()">
        <button type="button" class="search-clear" id="search-clear" onclick="clearSearch()" aria-label="Clear search">✕</button>
      </div>
      <select id="arch-filter" aria-label="Filter by body archetype" onchange="filterBirds()">
        <option value="">All archetypes ({len(ARCHETYPE_ANCHORS)})</option>
        {arch_options}
      </select>
      <select id="zone-filter" aria-label="Filter by habitat zone" onchange="filterBirds()">
        <option value="">All zones</option>
        <option value="canopy">Canopy (branches)</option>
        <option value="trunk">Trunk (clinging)</option>
        <option value="ground">Ground (floor/meadow)</option>
        <option value="shore">Shore (coast/ice)</option>
        <option value="water">Water (pond/sea)</option>
        <option value="air">Air (hovering)</option>
      </select>
      <select id="biome-filter" aria-label="Filter by biome" onchange="filterBirds()">
        <option value="">All biomes</option>
        <option value="forest">Forest</option>
        <option value="meadow">Meadow</option>
        <option value="wetland">Wetland</option>
        <option value="coastal">Coastal</option>
        <option value="polar">Polar</option>
        <option value="bush">NZ Bush</option>
        <option value="desert">Desert</option>
        <option value="nocturnal">Nocturnal only</option>
      </select>
      <select id="sort-select" aria-label="Sort species" onchange="sortBirds()">
        <option value="catalog">Sort: Catalog</option>
        <option value="name-asc">Name (A → Z)</option>
        <option value="name-desc">Name (Z → A)</option>
        <option value="size-asc">Size: Small → Large</option>
        <option value="size-desc">Size: Large → Small</option>
        <option value="arch">Archetype (A → Z)</option>
        <option value="zone">Primary Zone</option>
        <option value="code">eBird Code (A → Z)</option>
      </select>
      <div class="seg" role="group" aria-label="Stage styling mode">
        <button type="button" data-mode="cutout" onclick="setFlockMode('cutout')">Cutout</button>
        <button type="button" class="active" data-mode="perch" onclick="setFlockMode('perch')">Perches</button>
        <button type="button" data-mode="backdrop" onclick="setFlockMode('backdrop')">Backdrops</button>
        <button type="button" data-mode="fun" onclick="setFlockMode('fun')">Weather &amp; Fun</button>
      </div>
      <button type="button" id="scale-btn" onclick="toggleTrueScale()">Scale: Uniform</button>
      <button type="button" id="anchors-btn" onclick="toggleAnchors()">Anchors: Off</button>
      <button type="button" id="size-btn" onclick="cycleSize()">Grid: Large</button>
      <span class="count-note" id="count-note">Showing {len(catalog)} of {len(catalog)}</span>
    </div>

    <div class="anchor-legend">
      <strong>Anchor Grid (512×512):</strong>
      <span><i class="al-dot" style="background:#FACC15"></i>Crown (hats/umbrellas)</span>
      <span><i class="al-dot" style="background:#38BDF8"></i>Eye (glasses/monocle)</span>
      <span><i class="al-dot" style="background:#FB7185"></i>Neck (scarves/bowties)</span>
      <span><i class="al-dot" style="background:#4ADE80"></i>Feet (branches/backdrops/ponds)</span>
    </div>

    <div class="grid bird-grid" id="bird-grid">{''.join(cards)}</div>
    <div class="empty-state" id="bird-empty">
      No species matched your filter. <button type="button" onclick="resetBirdFilters()" style="margin-left:8px">Reset filters</button>
    </div>

    <div class="section-head" id="props-showcase">
      <div>
        <h2>Composable Cut-Paper Props ({len(props_catalog)})</h2>
        <p>Botanical perches, full portrait backdrops, weather effects, playful accessories, and standalone shadowbox scenery.</p>
      </div>
    </div>

    <div class="pill-row" role="tablist" aria-label="Filter props by category">
      <button type="button" class="filter-pill active" data-pcat="" onclick="setPropCat(this, '')">All ({prop_cat_counts["all"]})</button>
      <button type="button" class="filter-pill" data-pcat="perch" onclick="setPropCat(this, 'perch')">Perches &amp; Water ({prop_cat_counts["perch"]})</button>
      <button type="button" class="filter-pill" data-pcat="backdrop" onclick="setPropCat(this, 'backdrop')">Portrait Backdrops ({prop_cat_counts["backdrop"]})</button>
      <button type="button" class="filter-pill" data-pcat="weather" onclick="setPropCat(this, 'weather')">Weather &amp; Atmosphere ({prop_cat_counts["weather"]})</button>
      <button type="button" class="filter-pill" data-pcat="fun" onclick="setPropCat(this, 'fun')">Fun &amp; Seasonal ({prop_cat_counts["fun"]})</button>
      <button type="button" class="filter-pill" data-pcat="scenery" onclick="setPropCat(this, 'scenery')">Shadowbox Scenery ({prop_cat_counts["scenery"]})</button>
    </div>

    <div class="qc-bar">
      <span style="font-size:13px;color:var(--muted);font-weight:600">Preview portrait props on:</span>
      <div class="bird-picker" id="bird-picker">
        <button type="button" class="bird-picker-btn" id="bird-picker-btn" onclick="toggleBirdMenu(event)" aria-haspopup="listbox" aria-expanded="false">
          <span class="bp-left">
            <img id="prop-bird-thumb" src="{asset_prefix}birds/{default_slug}.svg" alt="">
            <span id="prop-bird-label">{default_sp["common_name"]} ({default_sp["archetype"]})</span>
          </span>
          <span style="opacity:0.7">▾</span>
        </button>
        <div class="bird-menu" id="bird-menu" role="listbox" onclick="event.stopPropagation()">
          <input type="search" id="prop-bird-search" placeholder="Filter {len(catalog)} species..." oninput="filterPropBirdMenu()">
          <div class="bird-menu-list">{prop_bird_menu}</div>
        </div>
      </div>
      <div class="preset-chips">
        <button type="button" onclick="selectPropBird('northern-cardinal')">Cardinal</button>
        <button type="button" onclick="selectPropBird('emperor-penguin')">Emperor Penguin</button>
        <button type="button" onclick="selectPropBird('downy-woodpecker')">Woodpecker</button>
        <button type="button" onclick="selectPropBird('barred-owl')">Barred Owl</button>
        <button type="button" onclick="selectPropBird('mallard')">Mallard</button>
        <button type="button" onclick="selectPropBird('tui')">Tūī</button>
        <button type="button" onclick="selectPropBird('kakapo')">Kākāpō</button>
        <button type="button" onclick="randomPropBird()">Random</button>
      </div>
      <input id="prop-search" type="search" placeholder="Search props or triggers..." oninput="filterProps()" style="margin-left:auto;min-width:210px">
    </div>
    <div class="grid" id="prop-grid">{''.join(prop_cards)}</div>

    <section class="two-col">
      <div class="panel" id="use">
        <h2>Use PaperBIRB in Your App</h2>
        <p>Fetch <code>catalog.json</code> directly from <code>paperbirb.perchframe.org</code> (CORS enabled) or vendor the SVGs locally. Place the back prop, bird, and front prop inside one shared <code>512×512</code> stage so mirroring and scale apply together:</p>
        <pre><code>GET https://paperbirb.perchframe.org/catalog.json
GET https://paperbirb.perchframe.org/birds/northern-cardinal.svg
GET https://paperbirb.perchframe.org/props/bg-silver-fern.svg</code></pre>
        <pre><code>const dx = sp.anchors[prop.anchor][0] - catalog.canonical_anchors[prop.anchor][0];
const dy = sp.anchors[prop.anchor][1] - catalog.canonical_anchors[prop.anchor][1];
propEl.style.transform = `translate(${{(dx / 5.12).toFixed(2)}}%, ${{(dy / 5.12).toFixed(2)}}%)`;</code></pre>
        <div class="inline-links">
          <a class="btn" href="{asset_prefix}catalog.json">Inspect catalog.json</a>
          <a class="btn" href="{asset_prefix}schemas/catalog.schema.json">JSON Schema v2</a>
          <a class="btn" href="https://perchframe.org/custom-art-packs/" target="_blank" rel="noopener">PerchFrame Custom Packs</a>
          <a class="btn" href="https://github.com/ahze/PaperBIRB#consuming-catalogjson-mirroring-scale--anchors" target="_blank" rel="noopener">Full Docs</a>
        </div>
      </div>

      <div class="panel" id="contribute">
        <h2>Contribute a Bird or Regional Flock</h2>
        <p>New species, regional flocks, native flora perches, and seasonal props are welcome — whether handcrafted or built with an AI coding agent using the repo's built-in SVG skill.</p>
        <ol>
          <li><strong>Fork &amp; clone</strong> <code>github.com/ahze/PaperBIRB</code> and read <code>AGENTS.md</code> + <code>.agent/skills/paperbirb-svg/SKILL.md</code>.</li>
          <li><strong>Add your recipe</strong> to <code>species.json</code> (with verified eBird Clements taxonomy &amp; 6-letter code) or add a prop to <code>props.json</code> + <code>scripts/build.py</code>.</li>
          <li><strong>Build &amp; validate locally:</strong>
            <pre style="margin-top:8px"><code>python3 scripts/build.py
python3 scripts/validate.py</code></pre>
          </li>
          <li><strong>Open a Pull Request</strong> — CI checks schema, matte cardstock palette rules, anchor bounds, unique SVG IDs, and deterministic builds automatically.</li>
        </ol>
        <div class="inline-links">
          <a class="btn btn-primary" href="https://github.com/ahze/PaperBIRB/pulls" target="_blank" rel="noopener">Open a PR on GitHub</a>
          <a class="btn" href="https://github.com/ahze/PaperBIRB/blob/main/AGENTS.md" target="_blank" rel="noopener">Read Style Rules</a>
        </div>
      </div>
    </section>

    <footer>
      <span>PaperBIRB · MIT Licensed · Sister project of <a href="https://perchframe.org" target="_blank" rel="noopener">PerchFrame</a></span>
      <span><a href="{asset_prefix}catalog.json">catalog.json</a> · <a href="collage.html">Shadowboxes</a> · <a href="https://perchframe.org/demo/" target="_blank" rel="noopener">PerchFrame Live Demo</a> · <a href="https://github.com/ahze/PaperBIRB" target="_blank" rel="noopener">github.com/ahze/PaperBIRB</a></span>
    </footer>
  </div>

  <div class="lightbox" id="lightbox" onclick="if(event.target===this) closeLightbox()">
    <div class="lb-panel" role="dialog" aria-modal="true" aria-labelledby="lb-name">
      <div class="lb-stage-col">
        <div class="lb-stage" id="lb-stage">
          <div class="s-flip-wrap">
            <div class="s-layer" id="lb-back"></div>
            <div class="s-layer" id="lb-bird"></div>
            <div class="s-layer" id="lb-front"></div>
            <div class="s-layer" id="lb-anchors" style="display:none"></div>
          </div>
        </div>
        <div class="lb-quick">
          <button type="button" onclick="document.getElementById('lb-stage').classList.toggle('flipped')">⇄ Flip</button>
          <button type="button" id="lb-anc-btn" onclick="toggleLbAnchors()">⊕ Anchors</button>
          <button type="button" onclick="togglePaperTheme()">Charcoal / Cream</button>
        </div>
      </div>
      <div class="lb-info-col">
        <div>
          <div class="lb-head">
            <div>
              <h3 id="lb-name"></h3>
              <div class="lb-maori" id="lb-maori"></div>
              <div class="lb-sci" id="lb-sci"></div>
            </div>
            <button type="button" onclick="closeLightbox()" aria-label="Close">✕</button>
          </div>
          <div class="lb-specs" id="lb-specs" style="margin-top:12px"></div>
          <div class="lb-dress" id="lb-dress" style="margin-top:12px">
            <label>Backdrop / Perch
              <select id="lb-back-sel" onchange="updateLbProps()">{studio_back_opts}</select>
            </label>
            <label>Weather / Accessory
              <select id="lb-front-sel" onchange="updateLbProps()">{studio_front_opts}</select>
            </label>
          </div>
        </div>
        <div>
          <div class="lb-downloads">
            <a class="btn btn-primary" id="lb-dl" href="#" download>⬇ Download SVG</a>
            <button type="button" id="lb-copy-url" onclick="copyLbAssetUrl()">Copy SVG URL</button>
            <button type="button" id="lb-copy-link" onclick="copyLbShareLink()">Copy Link</button>
          </div>
          <div class="lb-nav" style="margin-top:12px">
            <button type="button" onclick="stepLightbox(-1)">← Previous</button>
            <span id="lb-pos" style="font-size:12px;color:var(--muted);font-weight:600"></span>
            <button type="button" onclick="stepLightbox(1)">Next →</button>
          </div>
        </div>
      </div>
    </div>
  </div>

  <script>
    const ASSET_PREFIX = {json.dumps(asset_prefix)};
    const CANONICAL_ANCHORS = {canonical_anchors_json};
    const SPECIES_META = {species_meta_json};
    const PROPS_META = {props_meta_json};
    const WATER_DEMO_SLUG = {json.dumps(water_demo_slug)};

    function togglePaperTheme() {{
      const cream = document.body.classList.toggle('cream');
      localStorage.setItem('paperbirb-theme', cream ? 'cream' : 'charcoal');
    }}

    function anchorTransform(anchors, anchorName) {{
      if (!anchorName || anchorName === 'none' || !anchors || !anchors[anchorName] || !CANONICAL_ANCHORS[anchorName]) return '';
      const dx = anchors[anchorName][0] - CANONICAL_ANCHORS[anchorName][0];
      const dy = anchors[anchorName][1] - CANONICAL_ANCHORS[anchorName][1];
      return (dx || dy) ? `translate(${{(dx / 5.12).toFixed(2)}}%, ${{(dy / 5.12).toFixed(2)}}%)` : '';
    }}

    function anchorSvg(anchors) {{
      if (!anchors) return '';
      return `<svg viewBox="0 0 512 512">` +
        `<circle cx="${{anchors.crown[0]}}" cy="${{anchors.crown[1]}}" r="8" fill="#FACC15" stroke="#111" stroke-width="2.5"/>` +
        `<circle cx="${{anchors.eye[0]}}" cy="${{anchors.eye[1]}}" r="8" fill="#38BDF8" stroke="#111" stroke-width="2.5"/>` +
        `<circle cx="${{anchors.neck[0]}}" cy="${{anchors.neck[1]}}" r="8" fill="#FB7185" stroke="#111" stroke-width="2.5"/>` +
        `<circle cx="${{anchors.feet[0]}}" cy="${{anchors.feet[1]}}" r="8" fill="#4ADE80" stroke="#111" stroke-width="2.5"/>` +
        `</svg>`;
    }}

    // Interactive Hero Paper Studio
    const STUDIO_PRESETS = [
      ['northern-cardinal', 'branch-berries', 'snowflakes'],
      ['tui', 'branch-kowhai', 'music-notes'],
      ['barred-owl', 'bg-moonlit-pines', 'round-glasses'],
      ['kakapo', 'bg-silver-fern', 'party-hat'],
      ['mallard', 'water-lilypad', 'raindrops'],
      ['blue-jay', 'bg-autumn-woods', 'scarf'],
      ['new-zealand-fantail', 'branch-pohutukawa', 'butterfly'],
      ['atlantic-puffin', 'bg-coastal-rocks', 'top-hat'],
      ['american-goldfinch', 'branch-sunflower', 'sunglasses'],
      ['north-island-brown-kiwi', 'bg-nikau-palm', 'lantern']
    ];
    let studioPresetIdx = 0;
    let studioAnchorsOn = false;

    function updateStudio() {{
      const slug = document.getElementById('studio-bird-sel').value;
      const backSlug = document.getElementById('studio-back-sel').value;
      const frontSlug = document.getElementById('studio-front-sel').value;
      const sp = SPECIES_META[slug];
      if (!sp) return;
      document.getElementById('studio-code').textContent = sp.c;
      const birdImg = document.getElementById('studio-bird-img');
      birdImg.src = `${{ASSET_PREFIX}}birds/${{slug}}.svg`;
      birdImg.alt = sp.n;
      const dl = document.getElementById('studio-dl');
      dl.href = `${{ASSET_PREFIX}}birds/${{slug}}.svg`;
      dl.setAttribute('download', `${{slug}}.svg`);

      const backWrap = document.getElementById('studio-back');
      const backImg = document.getElementById('studio-back-img');
      if (backSlug && PROPS_META[backSlug]) {{
        backImg.src = `${{ASSET_PREFIX}}props/${{backSlug}}.svg`;
        backWrap.style.display = '';
        backWrap.style.transform = anchorTransform(sp.anc, PROPS_META[backSlug].anc);
      }} else {{
        backWrap.style.display = 'none';
      }}

      const frontWrap = document.getElementById('studio-front');
      const frontImg = document.getElementById('studio-front-img');
      if (frontSlug && PROPS_META[frontSlug]) {{
        frontImg.src = `${{ASSET_PREFIX}}props/${{frontSlug}}.svg`;
        frontWrap.style.display = '';
        frontWrap.style.transform = anchorTransform(sp.anc, PROPS_META[frontSlug].anc);
      }} else {{
        frontWrap.style.display = 'none';
      }}

      const ancWrap = document.getElementById('studio-anchors');
      ancWrap.innerHTML = studioAnchorsOn ? anchorSvg(sp.anc) : '';
      ancWrap.style.display = studioAnchorsOn ? '' : 'none';
    }}

    function shuffleStudio() {{
      studioPresetIdx = (studioPresetIdx + 1) % (STUDIO_PRESETS.length + 3);
      let b, bk, fr;
      if (studioPresetIdx < STUDIO_PRESETS.length) {{
        [b, bk, fr] = STUDIO_PRESETS[studioPresetIdx];
      }} else {{
        const slugs = Object.keys(SPECIES_META);
        b = slugs[Math.floor(Math.random() * slugs.length)];
        const arch = SPECIES_META[b].a;
        const backs = Object.keys(PROPS_META).filter(k => {{
          const pm = PROPS_META[k];
          return pm.l === 'back' && pm.ctx.includes('portrait') && (!pm.ca.length || pm.ca.includes(arch));
        }});
        const fronts = ['', ...Object.keys(PROPS_META).filter(k => PROPS_META[k].l === 'front')];
        bk = backs[Math.floor(Math.random() * backs.length)] || '';
        fr = fronts[Math.floor(Math.random() * fronts.length)] || '';
      }}
      if (SPECIES_META[b]) document.getElementById('studio-bird-sel').value = b;
      document.getElementById('studio-back-sel').value = PROPS_META[bk] ? bk : '';
      document.getElementById('studio-front-sel').value = PROPS_META[fr] ? fr : '';
      updateStudio();
    }}

    function toggleStudioAnchors() {{
      studioAnchorsOn = !studioAnchorsOn;
      document.getElementById('studio-anc-btn').classList.toggle('btn-primary', studioAnchorsOn);
      updateStudio();
    }}

    // Flock Filters & Modes
    let activeGroup = '';
    let extrasHydrated = false;
    function hydrateCardExtras() {{
      if (extrasHydrated) return;
      extrasHydrated = true;
      document.querySelectorAll('.bird-card').forEach(card => {{
        const slug = card.dataset.slug;
        const sp = SPECIES_META[slug];
        if (!sp) return;
        const stage = card.querySelector('.stage-inner') || card.querySelector('.stage');
        const bgSlug = card.dataset.bg;
        if (bgSlug && PROPS_META[bgSlug]) {{
          const d = document.createElement('div');
          d.className = 'prop-layer prop-backdrop';
          d.style.transform = anchorTransform(sp.anc, PROPS_META[bgSlug].anc);
          d.innerHTML = `<img src="${{ASSET_PREFIX}}props/${{bgSlug}}.svg" alt="" loading="lazy" decoding="async">`;
          stage.appendChild(d);
        }}
        const frSlug = card.dataset.front;
        if (frSlug && PROPS_META[frSlug]) {{
          const d = document.createElement('div');
          d.className = 'prop-layer prop-front';
          d.style.transform = anchorTransform(sp.anc, PROPS_META[frSlug].anc);
          d.innerHTML = `<img src="${{ASSET_PREFIX}}props/${{frSlug}}.svg" alt="" loading="lazy" decoding="async">`;
          stage.appendChild(d);
        }}
      }});
    }}

    function setFlockMode(mode) {{
      if (mode === 'backdrop' || mode === 'fun') hydrateCardExtras();
      document.body.classList.remove('mode-cutout', 'mode-perch', 'mode-backdrop', 'mode-fun');
      document.body.classList.add('mode-' + mode);
      document.querySelectorAll('.seg button[data-mode]').forEach(btn => {{
        btn.classList.toggle('active', btn.dataset.mode === mode);
      }});
    }}

    function syncArchetypeDropdown() {{
      const sel = document.getElementById('arch-filter');
      const prev = sel.value;
      const counts = Object.create(null);
      document.querySelectorAll('.bird-card').forEach(c => {{
        const grpOk = !activeGroup || (activeGroup === 'nz' ? c.dataset.nz === '1' : c.dataset.grp === activeGroup);
        if (grpOk) counts[c.dataset.arch] = (counts[c.dataset.arch] || 0) + 1;
      }});
      const names = Object.keys(counts).sort();
      sel.innerHTML = `<option value="">All archetypes (${{names.length}})</option>` +
        names.map(a => `<option value="${{a}}">${{a}} (${{counts[a]}})</option>`).join('');
      sel.value = (prev && counts[prev]) ? prev : '';
    }}

    function setGroupFilter(btn, grp) {{
      activeGroup = grp;
      document.querySelectorAll('#flock ~ .pill-row [data-group]').forEach(b => b.classList.toggle('active', b === btn));
      syncArchetypeDropdown();
      filterBirds();
    }}

    let anchorsHydrated = false;
    function toggleAnchors() {{
      if (!anchorsHydrated) {{
        anchorsHydrated = true;
        document.querySelectorAll('.bird-card').forEach(card => {{
          const sp = SPECIES_META[card.dataset.slug];
          if (!sp) return;
          const d = document.createElement('div');
          d.className = 'anchor-layer';
          d.innerHTML = anchorSvg(sp.anc);
          (card.querySelector('.stage-inner') || card.querySelector('.stage')).appendChild(d);
        }});
      }}
      const on = document.body.classList.toggle('show-anchors');
      document.getElementById('anchors-btn').textContent = 'Anchors: ' + (on ? 'On' : 'Off');
    }}

    const sizes = ['', 'size-128', 'size-64'];
    const sizeLabels = ['Large', 'Medium', 'Compact'];
    let si = 0;
    function cycleSize() {{
      si = (si + 1) % sizes.length;
      document.body.classList.remove('size-128', 'size-64');
      if (sizes[si]) document.body.classList.add(sizes[si]);
      document.getElementById('size-btn').textContent = 'Grid: ' + sizeLabels[si];
    }}

    function toggleTrueScale() {{
      const on = document.body.classList.toggle('true-scale');
      document.getElementById('scale-btn').textContent = 'Scale: ' + (on ? 'True Size' : 'Uniform');
    }}

    function sortBirds() {{
      const grid = document.getElementById('bird-grid');
      const mode = document.getElementById('sort-select').value;
      const cards = Array.from(grid.querySelectorAll('.bird-card'));
      const cmp = (a, b) => {{
        if (mode === 'name-asc') return a.dataset.name.localeCompare(b.dataset.name);
        if (mode === 'name-desc') return b.dataset.name.localeCompare(a.dataset.name);
        if (mode === 'size-asc') {{
          const diff = parseFloat(a.dataset.scale) - parseFloat(b.dataset.scale);
          return diff !== 0 ? diff : a.dataset.name.localeCompare(b.dataset.name);
        }}
        if (mode === 'size-desc') {{
          const diff = parseFloat(b.dataset.scale) - parseFloat(a.dataset.scale);
          return diff !== 0 ? diff : a.dataset.name.localeCompare(b.dataset.name);
        }}
        if (mode === 'arch') return a.dataset.arch.localeCompare(b.dataset.arch) || a.dataset.name.localeCompare(b.dataset.name);
        if (mode === 'zone') return a.dataset.zone.localeCompare(b.dataset.zone) || a.dataset.name.localeCompare(b.dataset.name);
        if (mode === 'code') return a.dataset.code.localeCompare(b.dataset.code);
        return parseInt(a.dataset.idx, 10) - parseInt(b.dataset.idx, 10);
      }};
      cards.sort(cmp);
      const frag = document.createDocumentFragment();
      cards.forEach(c => frag.appendChild(c));
      grid.appendChild(frag);
    }}

    function clearSearch() {{
      document.getElementById('search').value = '';
      filterBirds();
    }}

    function resetBirdFilters() {{
      document.getElementById('search').value = '';
      document.getElementById('arch-filter').value = '';
      document.getElementById('zone-filter').value = '';
      document.getElementById('biome-filter').value = '';
      document.getElementById('sort-select').value = 'catalog';
      sortBirds();
      const firstPill = document.querySelector('[data-group=""]');
      if (firstPill) setGroupFilter(firstPill, '');
      else filterBirds();
    }}

    function filterBirds() {{
      const rawQ = document.getElementById('search').value;
      document.getElementById('search-clear').classList.toggle('show', rawQ.length > 0);
      const q = rawQ.trim().toLowerCase();
      const arch = document.getElementById('arch-filter').value;
      const zone = document.getElementById('zone-filter').value;
      const biome = document.getElementById('biome-filter').value;
      const all = document.querySelectorAll('.bird-card');
      let shown = 0;
      all.forEach(c => {{
        const grpOk = !activeGroup || (activeGroup === 'nz' ? c.dataset.nz === '1' : c.dataset.grp === activeGroup);
        const zoneOk = !zone || (c.dataset.zones || '').split(',').includes(zone);
        const biomeOk = !biome || (biome === 'nocturnal' ? c.dataset.activity === 'nocturnal' : (c.dataset.biomes || '').split(',').includes(biome));
        const ok = grpOk && (!arch || c.dataset.arch === arch) && zoneOk && biomeOk && (!q || c.dataset.search.includes(q));
        c.style.display = ok ? '' : 'none';
        if (ok) shown++;
      }});
      document.getElementById('count-note').textContent = `Showing ${{shown}} of ${{all.length}}`;
      document.getElementById('bird-empty').style.display = shown === 0 ? 'block' : 'none';
    }}

    // Props Showcase Filters & Bird Picker
    let activePropCat = '';
    let currentPropBird = {json.dumps(default_slug)};

    function setPropCat(btn, cat) {{
      activePropCat = cat;
      btn.parentElement.querySelectorAll('.filter-pill').forEach(b => b.classList.toggle('active', b === btn));
      filterProps();
    }}

    function filterProps() {{
      const q = document.getElementById('prop-search').value.trim().toLowerCase();
      document.querySelectorAll('.prop-card').forEach(c => {{
        const ok = (!activePropCat || c.dataset.pcat === activePropCat) && (!q || c.dataset.psearch.includes(q));
        c.style.display = ok ? '' : 'none';
      }});
    }}

    function toggleBirdMenu(e) {{
      e.stopPropagation();
      const picker = document.getElementById('bird-picker');
      const open = picker.classList.toggle('open');
      document.getElementById('bird-picker-btn').setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open) {{
        const inp = document.getElementById('prop-bird-search');
        if (inp) setTimeout(() => inp.focus(), 20);
      }}
    }}

    function filterPropBirdMenu() {{
      const q = document.getElementById('prop-bird-search').value.trim().toLowerCase();
      document.querySelectorAll('.bird-opt').forEach(o => {{
        o.style.display = (!q || o.dataset.search.includes(q)) ? '' : 'none';
      }});
    }}

    document.addEventListener('click', () => {{
      const picker = document.getElementById('bird-picker');
      if (picker) picker.classList.remove('open');
    }});

    function selectPropBird(slug) {{
      const picker = document.getElementById('bird-picker');
      if (picker) picker.classList.remove('open');
      setPropBird(slug);
    }}

    function setPropBird(slug) {{
      const sp = SPECIES_META[slug];
      if (!sp) return;
      currentPropBird = slug;
      const src = `${{ASSET_PREFIX}}birds/${{slug}}.svg`;
      const thumb = document.getElementById('prop-bird-thumb');
      if (thumb) thumb.src = src;
      document.querySelectorAll('.bird-opt').forEach(o => {{
        const match = o.dataset.slug === slug;
        o.classList.toggle('active', match);
        if (match) {{
          const lbl = document.getElementById('prop-bird-label');
          if (lbl) lbl.textContent = o.dataset.label;
        }}
      }});

      document.querySelectorAll('.prop-demo-bird').forEach(img => {{
        const compat = img.dataset.compat ? img.dataset.compat.split(',') : [];
        const fallback = img.dataset.demo || WATER_DEMO_SLUG;
        const effSlug = (compat.length && !compat.includes(sp.a)) ? fallback : slug;
        img.src = `${{ASSET_PREFIX}}birds/${{effSlug}}.svg`;
      }});
      document.querySelectorAll('.prop-demo-overlay').forEach(el => {{
        const anc = el.dataset.anchor;
        const compat = el.dataset.compat ? el.dataset.compat.split(',') : [];
        const fallback = el.dataset.demo || WATER_DEMO_SLUG;
        const effSlug = (compat.length && !compat.includes(sp.a)) ? fallback : slug;
        const effAnc = SPECIES_META[effSlug] ? SPECIES_META[effSlug].anc : sp.anc;
        el.style.transform = anchorTransform(effAnc, anc);
      }});
    }}

    function randomPropBird() {{
      const slugs = Object.keys(SPECIES_META);
      setPropBird(slugs[Math.floor(Math.random() * slugs.length)]);
    }}

    // Specimen & Prop Lightbox Inspector
    let lbCards = [];
    let lbIndex = -1;
    let lbMode = 'bird';
    let lbSlug = '';
    let lbAnchorsOn = false;

    function openLightbox(card) {{
      const grid = card.closest('.grid');
      lbCards = Array.from(grid.querySelectorAll('.card')).filter(c => c.style.display !== 'none');
      lbIndex = lbCards.indexOf(card);
      lbMode = card.classList.contains('prop-card') ? 'prop' : 'bird';
      renderLightbox(true);
      document.getElementById('lightbox').classList.add('open');
      document.body.style.overflow = 'hidden';
    }}

    function renderLightbox(resetProps) {{
      const card = lbCards[lbIndex];
      if (!card) return;
      document.getElementById('lb-stage').classList.remove('flipped');
      document.getElementById('lb-pos').textContent = `${{lbIndex + 1}} of ${{lbCards.length}}`;

      if (lbMode === 'bird') {{
        const slug = card.dataset.slug;
        const sp = SPECIES_META[slug];
        if (!sp) return;
        lbSlug = slug;
        history.replaceState(null, '', `#bird=${{slug}}`);
        document.getElementById('lb-name').textContent = sp.n;
        const maoriEl = document.getElementById('lb-maori');
        maoriEl.textContent = sp.m ? `Te Reo Māori: ${{sp.m}}` : '';
        maoriEl.style.display = sp.m ? '' : 'none';
        document.getElementById('lb-sci').textContent = sp.sci;
        document.getElementById('lb-specs').innerHTML =
          `<div><span>eBird Code</span><strong>${{sp.c}}</strong></div>` +
          `<div><span>Archetype</span><strong>${{sp.a}}</strong></div>` +
          `<div><span>Zones</span><strong>${{(sp.z || []).join(' → ')}}</strong></div>` +
          `<div><span>Biomes</span><strong>${{(sp.b || []).join(', ')}}</strong></div>` +
          `<div><span>Activity / Regions</span><strong>${{sp.act || 'diurnal'}} · ${{(sp.r || []).join(', ')}}</strong></div>` +
          `<div><span>Scale / Feet</span><strong>${{sp.sc}}× · [${{sp.anc.feet}}]</strong></div>`;

        document.getElementById('lb-dress').style.display = '';
        document.getElementById('lb-anc-btn').style.display = '';
        if (resetProps) {{
          let defBack = '';
          if (document.body.classList.contains('mode-backdrop')) defBack = card.dataset.bg || '';
          else if (!document.body.classList.contains('mode-cutout')) defBack = card.dataset.perch || '';
          const defFront = document.body.classList.contains('mode-fun') ? (card.dataset.front || '') : '';
          document.getElementById('lb-back-sel').value = defBack;
          document.getElementById('lb-front-sel').value = defFront;
        }}
        document.getElementById('lb-bird').innerHTML = `<img src="${{ASSET_PREFIX}}birds/${{slug}}.svg" alt="${{sp.n}}">`;
        const dl = document.getElementById('lb-dl');
        dl.href = `${{ASSET_PREFIX}}birds/${{slug}}.svg`;
        dl.setAttribute('download', `${{slug}}.svg`);
        dl.textContent = '⬇ Download Bird SVG';
        updateLbProps();
      }} else {{
        const pslug = card.dataset.prop;
        const pm = PROPS_META[pslug];
        if (!pm) return;
        lbSlug = pslug;
        history.replaceState(null, '', `#prop=${{pslug}}`);
        document.getElementById('lb-name').textContent = pm.n;
        document.getElementById('lb-maori').style.display = 'none';
        document.getElementById('lb-sci').textContent = `props/${{pslug}}.svg`;
        document.getElementById('lb-specs').innerHTML =
          `<div><span>Category</span><strong>${{pm.cat}}</strong></div>` +
          `<div><span>Layer</span><strong>${{pm.l}}</strong></div>` +
          `<div><span>Anchor</span><strong>${{pm.anc}}</strong></div>` +
          `<div><span>Contexts</span><strong>${{pm.ctx.join(', ')}}</strong></div>` +
          `<div style="grid-column:1/-1"><span>Triggers</span><strong>${{pm.tr.join(', ') || 'manual'}}</strong></div>`;
        document.getElementById('lb-dress').style.display = 'none';
        document.getElementById('lb-anc-btn').style.display = 'none';
        document.getElementById('lb-anchors').style.display = 'none';

        const isScenery = pm.ctx.length === 1 && pm.ctx[0] === 'shadowbox';
        if (isScenery) {{
          document.getElementById('lb-back').innerHTML = `<img src="${{ASSET_PREFIX}}props/${{pslug}}.svg" alt="${{pm.n}}">`;
          document.getElementById('lb-back').style.transform = '';
          document.getElementById('lb-bird').innerHTML = '';
          document.getElementById('lb-front').innerHTML = '';
        }} else {{
          const sp = SPECIES_META[currentPropBird] || SPECIES_META[{json.dumps(default_slug)}];
          const bSlug = (pm.ca.length && !pm.ca.includes(sp.a)) ? WATER_DEMO_SLUG : currentPropBird;
          const bMeta = SPECIES_META[bSlug];
          const tf = anchorTransform(bMeta.anc, pm.anc);
          document.getElementById('lb-bird').innerHTML = `<img src="${{ASSET_PREFIX}}birds/${{bSlug}}.svg" alt="${{bMeta.n}}">`;
          if (pm.l === 'back') {{
            document.getElementById('lb-back').innerHTML = `<img src="${{ASSET_PREFIX}}props/${{pslug}}.svg" alt="${{pm.n}}">`;
            document.getElementById('lb-back').style.transform = tf;
            document.getElementById('lb-front').innerHTML = '';
          }} else {{
            document.getElementById('lb-back').innerHTML = '';
            document.getElementById('lb-front').innerHTML = `<img src="${{ASSET_PREFIX}}props/${{pslug}}.svg" alt="${{pm.n}}">`;
            document.getElementById('lb-front').style.transform = tf;
          }}
        }}
        const dl = document.getElementById('lb-dl');
        dl.href = `${{ASSET_PREFIX}}props/${{pslug}}.svg`;
        dl.setAttribute('download', `${{pslug}}.svg`);
        dl.textContent = '⬇ Download Prop SVG';
      }}
    }}

    function updateLbProps() {{
      if (lbMode !== 'bird') return;
      const sp = SPECIES_META[lbSlug];
      if (!sp) return;
      const backSlug = document.getElementById('lb-back-sel').value;
      const frontSlug = document.getElementById('lb-front-sel').value;
      const backEl = document.getElementById('lb-back');
      if (backSlug && PROPS_META[backSlug]) {{
        backEl.innerHTML = `<img src="${{ASSET_PREFIX}}props/${{backSlug}}.svg" alt="">`;
        backEl.style.transform = anchorTransform(sp.anc, PROPS_META[backSlug].anc);
      }} else {{
        backEl.innerHTML = '';
        backEl.style.transform = '';
      }}
      const frontEl = document.getElementById('lb-front');
      if (frontSlug && PROPS_META[frontSlug]) {{
        frontEl.innerHTML = `<img src="${{ASSET_PREFIX}}props/${{frontSlug}}.svg" alt="">`;
        frontEl.style.transform = anchorTransform(sp.anc, PROPS_META[frontSlug].anc);
      }} else {{
        frontEl.innerHTML = '';
        frontEl.style.transform = '';
      }}
      const ancEl = document.getElementById('lb-anchors');
      ancEl.innerHTML = lbAnchorsOn ? anchorSvg(sp.anc) : '';
      ancEl.style.display = lbAnchorsOn ? '' : 'none';
    }}

    function toggleLbAnchors() {{
      lbAnchorsOn = !lbAnchorsOn;
      document.getElementById('lb-anc-btn').classList.toggle('btn-primary', lbAnchorsOn);
      updateLbProps();
    }}

    function flashBtn(id, label) {{
      const btn = document.getElementById(id);
      if (!btn) return;
      const prev = btn.textContent;
      btn.textContent = 'Copied ✓';
      setTimeout(() => {{ btn.textContent = label || prev; }}, 1400);
    }}

    function copyLbAssetUrl() {{
      const folder = lbMode === 'bird' ? 'birds' : 'props';
      const url = new URL(`${{ASSET_PREFIX}}${{folder}}/${{lbSlug}}.svg`, window.location.href).href;
      navigator.clipboard.writeText(url);
      flashBtn('lb-copy-url', 'Copy SVG URL');
    }}

    function copyLbShareLink() {{
      navigator.clipboard.writeText(window.location.href);
      flashBtn('lb-copy-link', 'Copy Link');
    }}

    function closeLightbox() {{
      document.getElementById('lightbox').classList.remove('open');
      document.body.style.overflow = '';
      if (location.hash.startsWith('#bird=') || location.hash.startsWith('#prop=')) {{
        history.replaceState(null, '', location.pathname + location.search);
      }}
    }}

    function stepLightbox(delta) {{
      if (!lbCards.length) return;
      lbIndex = (lbIndex + delta + lbCards.length) % lbCards.length;
      renderLightbox(true);
    }}

    document.addEventListener('click', (e) => {{
      const card = e.target.closest('.card');
      if (card && !e.target.closest('#lightbox')) {{
        openLightbox(card);
      }}
    }});

    document.addEventListener('keydown', (e) => {{
      const lb = document.getElementById('lightbox');
      const isOpen = lb && lb.classList.contains('open');
      if (isOpen) {{
        if (e.key === 'Escape') closeLightbox();
        else if (e.key === 'ArrowRight') stepLightbox(1);
        else if (e.key === 'ArrowLeft') stepLightbox(-1);
        return;
      }}
      if (e.key === 'Escape') {{
        const picker = document.getElementById('bird-picker');
        if (picker) picker.classList.remove('open');
      }} else if (e.key === '/' && !['INPUT', 'SELECT', 'TEXTAREA'].includes(document.activeElement.tagName)) {{
        e.preventDefault();
        document.getElementById('search').focus();
      }}
    }});

    // Open deep-linked #bird=<slug> or #prop=<slug> on load
    window.addEventListener('DOMContentLoaded', () => {{
      const h = location.hash;
      if (h.startsWith('#bird=')) {{
        const slug = decodeURIComponent(h.slice(6));
        const card = document.querySelector(`.bird-card[data-slug="${{CSS.escape(slug)}}"]`);
        if (card) openLightbox(card);
      }} else if (h.startsWith('#prop=')) {{
        const slug = decodeURIComponent(h.slice(6));
        const card = document.querySelector(`.prop-card[data-prop="${{CSS.escape(slug)}}"]`);
        if (card) openLightbox(card);
      }}
    }});
  </script>
</body>
</html>
"""
    collage_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" type="image/svg+xml" href="{asset_prefix}assets/icon-dark.svg" media="(prefers-color-scheme: dark)">
<link rel="icon" type="image/svg+xml" href="{asset_prefix}assets/icon-light.svg" media="(prefers-color-scheme: light)">
<title>PaperBIRB — Interactive 1280×800 Shadowbox Gallery</title>
<style>
  :root {{
    --bg: #101614; --surface: #19211e; --card: #212b27;
    --border: rgba(243,239,230,0.12); --text: #f3efe6; --muted: #98a69f;
    --accent: #52d987; --accent-ink: #0b1710;
  }}
  body.cream {{
    --bg: #efe8da; --surface: #f7f2e7; --card: #fbf7ef;
    --border: rgba(28,38,32,0.14); --text: #1b251f; --muted: #56645c;
    --accent: #1f7a49; --accent-ink: #faf6ee;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--text); font-family: system-ui, -apple-system, sans-serif; min-height: 100vh; transition: background .18s, color .18s; }}
  nav.topbar {{
    border-bottom: 1px solid var(--border); background: var(--surface);
  }}
  .topbar-inner {{
    max-width: 1320px; margin: 0 auto; padding: 12px 24px;
    display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  }}
  .brand {{ display: flex; align-items: center; gap: 10px; text-decoration: none; color: var(--text); }}
  .brand img {{ width: 34px; height: 34px; border-radius: 9px; }}
  .brand strong {{ font-family: Georgia, serif; font-size: 19px; }}
  .logo-light {{ display: none !important; }}
  body.cream .logo-dark {{ display: none !important; }}
  body.cream .logo-light {{ display: block !important; }}
  .controls {{
    max-width: 1280px; margin: 22px auto 14px; padding: 0 20px;
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  }}
  .tabs {{ display: flex; gap: 8px; flex-wrap: wrap; }}
  button, a.btn {{
    background: var(--card); color: var(--text); border: 1px solid var(--border);
    border-radius: 999px; padding: 8px 15px; font-weight: 700; font-size: 13px;
    cursor: pointer; text-decoration: none; font-family: inherit;
  }}
  button.active {{ background: var(--accent); color: var(--accent-ink); border-color: transparent; }}
  .stage-wrap {{ max-width: 1320px; margin: 0 auto; padding: 0 20px 44px; }}
  .frame {{
    max-width: 1280px; margin: 0 auto; width: 100%; border-radius: 20px; overflow: hidden;
    box-shadow: 0 28px 80px rgba(0,0,0,0.48); border: 10px solid #222926;
  }}
  body.cream .frame {{ border-color: #d5c8b4; box-shadow: 0 24px 60px rgba(45,35,22,0.18); }}
  .scene {{ display: none; }}
  .scene.active {{ display: block; }}
  .scene svg {{ display: block; width: 100%; height: auto; }}
  body.cream .sb-bg, body.cream .sb-grain {{ fill: #efe7d6; }}
  body.cream .sb-hill {{ fill: #dfd5c1; }}
  body.cream .sb-title {{ fill: #1d2821; }}
  body.cream .sb-sub {{ fill: #5b6960; }}
</style>
</head>
<body>
  <script>
    if (localStorage.getItem('paperbirb-theme') === 'cream') document.body.classList.add('cream');
  </script>
  <nav class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="index.html">
        <img class="logo-dark" src="{asset_prefix}assets/icon-dark.svg" alt="PaperBIRB">
        <img class="logo-light" src="{asset_prefix}assets/icon-light.svg" alt="PaperBIRB">
        <strong>PaperBIRB Shadowbox Gallery</strong>
      </a>
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
        <a class="btn" href="index.html">← All {len(catalog)} Species</a>
        <a class="btn" href="https://perchframe.org/demo/?view=shadowbox" target="_blank" rel="noopener">Live PerchFrame Shadowbox ↗</a>
        <button type="button" onclick="toggleTheme()">Charcoal / Cream</button>
      </div>
    </div>
  </nav>
  <div class="controls">
    <div class="tabs" role="tablist">
      <button type="button" class="active" data-scene="na" onclick="showScene(this, 'na')">Backyard Oak (North America)</button>
      <button type="button" data-scene="nz" onclick="showScene(this, 'nz')">Aotearoa Bush (New Zealand)</button>
      <button type="button" data-scene="water" onclick="showScene(this, 'water')">Wetland &amp; Coast</button>
      <button type="button" data-scene="polar" onclick="showScene(this, 'polar')">Polar &amp; Penguins</button>
    </div>
    <button type="button" onclick="downloadCurrentSvg()">⬇ Download 1280×800 SVG</button>
  </div>
  <div class="stage-wrap">
    <div class="frame">
      <div class="scene active" id="scene-na">{shadowbox_scenes["na"]}</div>
      <div class="scene" id="scene-nz">{shadowbox_scenes["nz"]}</div>
      <div class="scene" id="scene-water">{shadowbox_scenes["water"]}</div>
      <div class="scene" id="scene-polar">{shadowbox_scenes["polar"]}</div>
    </div>
  </div>
  <script>
    let currentScene = 'na';
    function toggleTheme() {{
      const cream = document.body.classList.toggle('cream');
      localStorage.setItem('paperbirb-theme', cream ? 'cream' : 'charcoal');
    }}
    function showScene(btn, id) {{
      currentScene = id;
      document.querySelectorAll('.tabs button').forEach(b => b.classList.toggle('active', b === btn));
      document.querySelectorAll('.scene').forEach(s => s.classList.toggle('active', s.id === 'scene-' + id));
    }}
    function downloadCurrentSvg() {{
      const svg = document.querySelector('#scene-' + currentScene + ' svg').cloneNode(true);
      if (document.body.classList.contains('cream')) {{
        svg.querySelectorAll('.sb-bg, .sb-grain').forEach(el => el.setAttribute('fill', '#efe7d6'));
        svg.querySelectorAll('.sb-hill').forEach(el => el.setAttribute('fill', '#dfd5c1'));
        svg.querySelectorAll('.sb-title').forEach(el => el.setAttribute('fill', '#1d2821'));
        svg.querySelectorAll('.sb-sub').forEach(el => el.setAttribute('fill', '#5b6960'));
      }}
      const blob = new Blob([new XMLSerializer().serializeToString(svg)], {{ type: 'image/svg+xml' }});
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `paperbirb-shadowbox-${{currentScene}}.svg`;
      a.click();
      URL.revokeObjectURL(a.href);
    }}
  </script>
</body>
</html>
"""
    return index_html, collage_html


def main() -> None:
    parser = argparse.ArgumentParser(description="Build PaperBIRB SVGs, catalog.json, and preview/Pages site.")
    parser.add_argument("--pages", type=Path, default=None, help="Optional output directory for GitHub Pages site bundle.")
    parser.add_argument("--cname", type=str, default="paperbirb.perchframe.org", help="CNAME domain written when --pages is set.")
    args = parser.parse_args()
    species_list: list[dict[str, Any]] = json.loads(SPECIES_FILE.read_text(encoding="utf-8"))
    props_list: list[dict[str, Any]] = json.loads(PROPS_FILE.read_text(encoding="utf-8")) if PROPS_FILE.exists() else []
    BIRDS_DIR.mkdir(parents=True, exist_ok=True)
    PROPS_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    catalog = []
    props_catalog = []
    prop_svgs: dict[str, str] = {}
    cards = []

    for prop in props_list:
        psvg = render_prop_svg(prop)
        ET.fromstring(psvg)
        out_prop = PROPS_DIR / f"{prop['slug']}.svg"
        out_prop.write_text(psvg, encoding="utf-8")
        prop_svgs[prop["slug"]] = psvg
        prop_entry: dict[str, Any] = {
            "slug": prop["slug"],
            "name": prop["name"],
            "layer": prop["layer"],
            "category": prop["category"],
            "anchor": prop["anchor"],
            "contexts": list(prop.get("contexts", ["portrait"])),
            "triggers": list(prop.get("triggers", [])),
            "file": f"props/{prop['slug']}.svg",
            "license": "MIT",
        }
        if "zones" in prop:
            prop_entry["zones"] = list(prop["zones"])
        if "biomes" in prop:
            prop_entry["biomes"] = list(prop["biomes"])
        if "regions" in prop:
            prop_entry["regions"] = list(prop["regions"])
        if "surface_y" in prop:
            prop_entry["surface_y"] = prop["surface_y"]
        derived_compat = (
            list(prop["compatible_archetypes"])
            if prop.get("compatible_archetypes")
            else derive_compatible_archetypes(prop)
        )
        if derived_compat:
            prop_entry["compatible_archetypes"] = derived_compat
        props_catalog.append(prop_entry)

    perch_props = [
        p for p in props_catalog
        if p["layer"] == "back"
        and p["category"] not in ("backdrop", "scenery", "scene")
        and "portrait" in p.get("contexts", ["portrait"])
    ]
    backdrop_props = [
        p for p in props_catalog
        if p["category"] == "backdrop" and "portrait" in p.get("contexts", ["portrait"])
    ]
    fun_props = [p for p in props_catalog if p["layer"] == "front" and p["category"] in ("fun", "weather", "seasonal")]

    def _pick_habitat_props(
        pool: list[dict[str, Any]],
        meta: dict[str, Any],
        is_nocturnal: bool,
    ) -> list[dict[str, Any]]:
        sp_zones = meta["zones"]
        sp_biomes = meta["biomes"]
        sp_regions = meta["regions"]

        for zone in sp_zones:
            candidates = [p for p in pool if zone in p.get("zones", [])]
            if not candidates:
                continue
            # Prefer regional match (e.g. NZ flora for NZ birds) or global props
            reg_specific = [p for p in candidates if p.get("regions") and any(r in sp_regions for r in p["regions"])]
            if reg_specific:
                candidates = reg_specific
            else:
                global_reg = [p for p in candidates if not p.get("regions")]
                if global_reg:
                    candidates = global_reg
            # Filter by biome (empty prop.biomes means universal)
            biome_specific = [p for p in candidates if p.get("biomes") and any(b in sp_biomes for b in p["biomes"])]
            if biome_specific:
                candidates = biome_specific
            else:
                universal_biome = [p for p in candidates if not p.get("biomes")]
                if universal_biome:
                    candidates = universal_biome
            if is_nocturnal:
                night_props = [p for p in candidates if any(t in ("night", "evening") for t in p.get("triggers", []))]
                if night_props:
                    candidates = night_props
            if candidates:
                return candidates
        return [p for p in pool if not p.get("zones")] or pool

    def _build_bird_cards(asset_prefix: str) -> tuple[list[str], dict[str, int]]:
        built_cards: list[str] = []
        counts = {"nz": 0, "songbirds": 0, "water": 0, "raptors": 0, "woodland": 0}
        for idx, sp in enumerate(species_list):
            anchors = resolve_anchors(sp)
            meta = resolve_species_meta(sp)
            arch = sp["archetype"]
            is_nz = "nz" in meta["regions"]
            is_nocturnal = meta["activity"] == "nocturnal"
            grp = _species_group(sp)
            counts[grp] += 1
            if is_nz:
                counts["nz"] += 1

            compat_perch = _pick_habitat_props(perch_props, meta, is_nocturnal=False)

            perch_slug = ""
            perch_layer = ""
            if compat_perch:
                bp = compat_perch[idx % len(compat_perch)]
                perch_slug = bp["slug"]
                dx = anchors["feet"][0] - CANONICAL_ANCHORS["feet"][0]
                dy = anchors["feet"][1] - CANONICAL_ANCHORS["feet"][1]
                tf = f' style="transform:translate({dx / 5.12:.2f}%,{dy / 5.12:.2f}%)"' if (dx or dy) else ""
                perch_layer = (
                    f'<div class="prop-layer prop-perch"{tf}>'
                    f'<img src="{asset_prefix}props/{perch_slug}.svg" alt="" loading="lazy" decoding="async">'
                    f"</div>"
                )

            compat_bg = _pick_habitat_props(backdrop_props, meta, is_nocturnal=is_nocturnal)

            bg_slug = compat_bg[idx % len(compat_bg)]["slug"] if compat_bg else ""
            front_slug = fun_props[idx % len(fun_props)]["slug"] if fun_props else ""

            maori = sp.get("maori_name", "")
            maori_ascii = unicodedata.normalize("NFKD", maori).encode("ascii", "ignore").decode("ascii") if maori else ""
            zones_csv = ",".join(meta["zones"])
            biomes_csv = ",".join(meta["biomes"])
            regions_csv = ",".join(meta["regions"])
            search_key = (
                f"{sp['common_name']} {maori} {maori_ascii} {sp['scientific_name']} "
                f"{sp['ebird_code']} {arch} {' '.join(meta['zones'])} {' '.join(meta['biomes'])} "
                f"{meta['activity']} {' '.join(meta['regions'])}"
            ).lower()
            maori_html = (
                f'<div class="maori-tag">{maori}</div>'
                if maori and maori_ascii.lower() != sp["common_name"].lower()
                else ""
            )
            title_text = maori if (maori and maori_ascii.lower() == sp["common_name"].lower()) else sp["common_name"]
            bird_img = (
                f'<div class="bird-layer">'
                f'<img src="{asset_prefix}birds/{sp["slug"]}.svg" alt="{sp["common_name"]}" loading="lazy" decoding="async">'
                f"</div>"
            )
            built_cards.append(
                f'<div class="card bird-card" data-idx="{idx}" data-slug="{sp["slug"]}" '
                f'data-name="{sp["common_name"].lower()}" data-scale="{sp["relative_scale"]}" '
                f'data-code="{sp["ebird_code"]}" data-arch="{arch}" data-grp="{grp}" '
                f'data-zone="{meta["zones"][0]}" data-zones="{zones_csv}" data-biomes="{biomes_csv}" '
                f'data-activity="{meta["activity"]}" data-regions="{regions_csv}" '
                f'data-nz="{"1" if is_nz else "0"}" data-perch="{perch_slug}" data-bg="{bg_slug}" '
                f'data-front="{front_slug}" data-search="{search_key}">'
                f'<div class="stage"><div class="stage-inner" style="--sp-scale:{sp["relative_scale"]}">{perch_layer}{bird_img}</div></div>'
                f'<div class="meta">'
                f'<div class="meta-top"><strong>{title_text}</strong><code class="code-pill">{sp["ebird_code"]}</code></div>'
                f"{maori_html}"
                f'<span>{sp["scientific_name"]} · {arch} · {sp["relative_scale"]}×</span>'
                f"</div></div>"
            )
        return built_cards, counts

    for sp in species_list:
        svg = render_bird_svg(sp)
        # Validate well-formed XML immediately
        ET.fromstring(svg)
        out_file = BIRDS_DIR / f"{sp['slug']}.svg"
        out_file.write_text(svg, encoding="utf-8")
        anchors = resolve_anchors(sp)
        meta = resolve_species_meta(sp)

        entry: dict[str, Any] = {
            "slug": sp["slug"],
            "common_name": sp["common_name"],
            "scientific_name": sp["scientific_name"],
            "ebird_code": sp["ebird_code"],
            "archetype": sp["archetype"],
            "relative_scale": sp["relative_scale"],
            "zones": meta["zones"],
            "biomes": meta["biomes"],
            "activity": meta["activity"],
            "regions": meta["regions"],
            "anchors": anchors,
            "file": f"birds/{sp['slug']}.svg",
            "license": "MIT",
        }
        if sp.get("maori_name"):
            entry["maori_name"] = sp["maori_name"]
        catalog.append(entry)

    SCHEMAS_DIR.mkdir(parents=True, exist_ok=True)
    for schema_name, schema_obj in build_json_schemas().items():
        (SCHEMAS_DIR / schema_name).write_text(
            json.dumps(schema_obj, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    (ROOT / "catalog.json").write_text(
        json.dumps(
            {
                "$schema": "./schemas/catalog.schema.json",
                "schema_version": SCHEMA_VERSION,
                "license": "MIT",
                "canonical_anchors": CANONICAL_ANCHORS,
                "species": catalog,
                "props": props_catalog,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    arch_counts: dict[str, int] = {}
    for s in species_list:
        arch_counts[s["archetype"]] = arch_counts.get(s["archetype"], 0) + 1
    arch_options = "".join(
        f'<option value="{a}">{a} ({arch_counts[a]})</option>' for a in sorted(arch_counts)
    )

    # Interactive 1280x800 shadowbox collage scenes (anchor-aligned via feet)
    by_slug = {s["slug"]: s for s in species_list}
    na_top = [((-10, 385), (340, 355), (760, 415)), ((760, 415), (1040, 445), (1290, 360))]
    na_bot = [((-10, 618), (420, 578), (860, 638)), ((860, 638), (1120, 662), (1290, 612))]
    na_branches = (
        '<path class="sb-hill" d="M -20 820 Q 240 660 560 760 Q 920 840 1300 680 L 1300 820 Z" fill="#1e2a24" filter="url(#branch-drop-na)"/>'
        '<path d="M -10 385 Q 340 355 760 415 Q 1040 445 1290 360 L 1290 388 Q 1040 472 755 442 Q 340 382 -10 412 Z" fill="#3a2f27" filter="url(#branch-drop-na)"/>'
        '<path d="M -10 618 Q 420 578 860 638 Q 1120 662 1290 612 L 1290 640 Q 1120 688 855 664 Q 420 604 -10 644 Z" fill="#47382e" filter="url(#branch-drop-na)"/>'
    )
    nz_top = [((-10, 378), (360, 342), (770, 405)), ((770, 405), (1045, 438), (1290, 352))]
    nz_bot = [((-10, 605), (390, 568), (760, 622))]
    nz_branches = (
        '<path class="sb-hill" d="M -20 820 Q 320 645 690 735 Q 1020 810 1300 660 L 1300 820 Z" fill="#1c2b22" filter="url(#branch-drop-nz)"/>'
        '<ellipse cx="1010" cy="706" rx="220" ry="34" fill="#2d4434" filter="url(#branch-drop-nz)"/>'
        '<path d="M -10 378 Q 360 342 770 405 Q 1045 438 1290 352 L 1290 380 Q 1045 466 765 433 Q 360 370 -10 406 Z" fill="#433429" filter="url(#branch-drop-nz)"/>'
        '<path d="M -10 605 Q 390 568 760 622 L 760 648 Q 390 594 -10 631 Z" fill="#513f32" filter="url(#branch-drop-nz)"/>'
    )
    water_top = [((-10, 372), (300, 346), (580, 392))]
    water_branches = (
        '<path class="sb-hill" d="M -20 820 Q 260 675 640 720 Q 980 760 1300 670 L 1300 820 Z" fill="#1a2c32" filter="url(#branch-drop-water)"/>'
        '<ellipse cx="560" cy="680" rx="540" ry="68" fill="#234857" opacity="0.72"/>'
        '<path d="M 880 718 L 930 656 Q 1055 642 1190 654 L 1246 718 Z" fill="#545e66" filter="url(#branch-drop-water)"/>'
        '<path d="M -10 372 Q 300 346 580 392 L 580 418 Q 300 372 -10 398 Z" fill="#45372d" filter="url(#branch-drop-water)"/>'
    )
    polar_branches = (
        '<polygon points="40,660 220,380 380,550 560,420 760,570 980,350 1240,660" fill="#2c4456" opacity="0.55"/>'
        '<ellipse cx="640" cy="700" rx="630" ry="84" fill="#1e4259" opacity="0.82"/>'
        '<polygon points="46,646 130,618 760,618 820,652 778,708 92,708" fill="#8cb4cc" filter="url(#branch-drop-polar)"/>'
        '<polygon points="64,638 140,614 750,614 804,644 748,666 136,666" fill="#dcebf4"/>'
        '<path d="M 852 710 L 896 636 Q 1045 620 1196 636 L 1244 710 Z" fill="#5e6870" filter="url(#branch-drop-polar)"/>'
        '<path d="M 896 644 Q 1045 628 1188 644 L 1212 678 L 882 678 Z" fill="#77828a"/>'
    )
    shadowbox_scenes = {
        "na": _build_shadowbox_svg(
            "na",
            "PaperBIRB — Backyard Oak Shadowbox",
            "10 North American species · feet-anchor aligned on branches",
            by_slug,
            prop_svgs,
            [
                ("blue-jay", 242, _eval_quad_y(242, na_top) + 6, 0.62, False),
                ("northern-cardinal", 558, _eval_quad_y(558, na_top) + 6, 0.60, False),
                ("red-bellied-woodpecker", 792, _eval_quad_y(792, na_top) + 6, 0.56, True),
                ("barred-owl", 1072, _eval_quad_y(1072, na_top) + 6, 0.72, True),
                ("mourning-dove", 152, _eval_quad_y(152, na_bot) + 6, 0.56, False),
                ("american-robin", 336, _eval_quad_y(336, na_bot) + 6, 0.58, False),
                ("eastern-bluebird", 576, _eval_quad_y(576, na_bot) + 6, 0.48, False),
                ("american-goldfinch", 760, _eval_quad_y(760, na_bot) + 6, 0.44, True),
                ("carolina-chickadee", 932, _eval_quad_y(932, na_bot) + 6, 0.42, False),
                ("carolina-wren", 1106, _eval_quad_y(1106, na_bot) + 6, 0.44, True),
            ],
            [("scene-clouds", 520, -35, 0.65), ("scene-wildflowers", 870, 540, 0.52)],
            na_branches,
        ),
        "nz": _build_shadowbox_svg(
            "nz",
            "PaperBIRB — Aotearoa Bush Shadowbox",
            "9 New Zealand native species · canopy branches & bush floor",
            by_slug,
            prop_svgs,
            [
                ("new-zealand-pigeon", 268, _eval_quad_y(268, nz_top) + 6, 0.68, False),
                ("tui", 560, _eval_quad_y(560, nz_top) + 6, 0.60, False),
                ("kea", 815, _eval_quad_y(815, nz_top) + 6, 0.66, True),
                ("morepork", 1085, _eval_quad_y(1085, nz_top) + 6, 0.64, False),
                ("new-zealand-fantail", 232, _eval_quad_y(232, nz_bot) + 6, 0.46, False),
                ("sacred-kingfisher", 448, _eval_quad_y(448, nz_bot) + 6, 0.50, True),
                ("silvereye", 650, _eval_quad_y(650, nz_bot) + 6, 0.43, False),
                ("kakapo", 928, 704, 0.66, False),
                ("north-island-brown-kiwi", 1138, 706, 0.58, False),
            ],
            [("scene-cabbage-tree", 975, 360, 0.82), ("scene-silver-fern", -15, 455, 0.66)],
            nz_branches,
        ),
        "water": _build_shadowbox_svg(
            "water",
            "PaperBIRB — Wetland & Coast Shadowbox",
            "8 waterfowl, shorebird & coastal seabird archetypes",
            by_slug,
            prop_svgs,
            [
                ("belted-kingfisher", 224, _eval_quad_y(224, water_top) + 6, 0.54, False),
                ("wood-duck", 224, 686, 0.58, False),
                ("mallard", 460, 692, 0.60, False),
                ("pied-stilt", 674, 684, 0.56, True),
                ("royal-spoonbill", 812, 668, 0.70, False),
                ("great-blue-heron", 964, 654, 0.74, False),
                ("atlantic-puffin", 1072, 656, 0.52, True),
                ("little-penguin", 1178, 658, 0.50, False),
            ],
            [("scene-clouds", 580, -30, 0.68)],
            water_branches,
        ),
        "polar": _build_shadowbox_svg(
            "polar",
            "PaperBIRB — Polar & Coastal Penguin Shadowbox",
            "7 penguin species & Snowy Owl · grounded on ice floe & rocky shore",
            by_slug,
            prop_svgs,
            [
                ("emperor-penguin", 214, 636, 0.68, False),
                ("king-penguin", 374, 636, 0.64, False),
                ("adelie-penguin", 516, 636, 0.54, True),
                ("gentoo-penguin", 636, 636, 0.56, False),
                ("chinstrap-penguin", 748, 636, 0.54, True),
                ("southern-rockhopper-penguin", 954, 638, 0.52, False),
                ("magellanic-penguin", 1072, 638, 0.54, False),
                ("snowy-owl", 1172, 636, 0.58, False),
            ],
            [("scene-clouds", 480, -35, 0.65)],
            polar_branches,
        ),
    }

    preview_cards, group_counts = _build_bird_cards("../")
    index_html, collage_html = _build_html_pages(
        catalog, props_catalog, preview_cards, arch_options, group_counts, shadowbox_scenes, asset_prefix="../"
    )
    (PREVIEW_DIR / "index.html").write_text(index_html, encoding="utf-8")
    (PREVIEW_DIR / "collage.html").write_text(collage_html, encoding="utf-8")

    if args.pages:
        site_dir = args.pages.resolve()
        site_dir.mkdir(parents=True, exist_ok=True)
        for child in site_dir.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
        site_cards, site_group_counts = _build_bird_cards("")
        site_index, site_collage = _build_html_pages(
            catalog, props_catalog, site_cards, arch_options, site_group_counts, shadowbox_scenes, asset_prefix=""
        )
        (site_dir / "index.html").write_text(site_index, encoding="utf-8")
        (site_dir / "collage.html").write_text(site_collage, encoding="utf-8")
        (site_dir / ".nojekyll").write_text("", encoding="utf-8")
        if args.cname:
            (site_dir / "CNAME").write_text(args.cname.strip() + "\n", encoding="utf-8")
        shutil.copy2(ROOT / "catalog.json", site_dir / "catalog.json")
        shutil.copytree(BIRDS_DIR, site_dir / "birds")
        shutil.copytree(PROPS_DIR, site_dir / "props")
        if SCHEMAS_DIR.exists():
            shutil.copytree(SCHEMAS_DIR, site_dir / "schemas")
        if (ROOT / "assets").exists():
            shutil.copytree(ROOT / "assets", site_dir / "assets")
        print(f"Built GitHub Pages site bundle in {site_dir}")

    print(f"Built & XML-validated {len(catalog)} birds in {BIRDS_DIR} and {len(props_catalog)} props in {PROPS_DIR}")


if __name__ == "__main__":
    main()
