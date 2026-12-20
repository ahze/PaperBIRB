#!/usr/bin/env python3
"""PaperBIRB automated catalog, schema, palette, and SVG validator."""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build import (  # noqa: E402
    ARCHETYPE_ANCHORS,
    ARCHETYPE_DEFAULTS,
    BIRDS_DIR,
    CANONICAL_ANCHORS,
    PROPS_DIR,
    PROPS_FILE,
    SCHEMA_VERSION,
    SCHEMAS_DIR,
    SPECIES_FILE,
    VALID_ACTIVITIES,
    VALID_BEAK_STYLES,
    VALID_BIOMES,
    VALID_MASKS,
    VALID_PROP_CATEGORIES,
    VALID_REGIONS,
    VALID_ZONES,
    resolve_anchors,
    resolve_species_meta,
)

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
EBIRD_RE = re.compile(r"^[a-z0-9]{4,8}$")
FORBIDDEN_HEX = {"#FF0000", "#000000", "#FFFFFF"}
COLOR_KEYS = (
    "body",
    "wing",
    "tail",
    "tail_tip",
    "belly",
    "flank",
    "undertail",
    "hood",
    "throat",
    "wattle",
    "crest",
    "ear_tufts",
    "cap",
    "crown_patch",
    "nape",
    "wing_bar",
    "wing_patch",
    "breast_patch",
    "breast_streaks",
    "speckles",
    "eye_ring",
    "eye_color",
    "beak",
    "beak_hi",
    "legs",
)


def _check_hex(val: object, ctx: str, errors: list[str]) -> None:
    if not isinstance(val, str) or not HEX_RE.match(val):
        errors.append(f"{ctx}: invalid hex color {val!r}")
    elif val.upper() in FORBIDDEN_HEX:
        errors.append(f"{ctx}: forbidden pure color {val!r} (use matte archival cardstock tones)")


def validate() -> list[str]:
    errors: list[str] = []
    species_list = json.loads(SPECIES_FILE.read_text(encoding="utf-8"))
    props_list = json.loads(PROPS_FILE.read_text(encoding="utf-8"))
    catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))

    # 1. Validate species.json
    seen_slugs: set[str] = set()
    seen_ebird: set[str] = set()
    seen_sci: set[str] = set()
    beak_style_archs: dict[str, set[str]] = {
        "grosbeak": {"songbird", "crested", "wren", "crow", "dove"},
        "spear": {"songbird", "crested", "crow", "woodpecker", "heron", "shorebird", "gull"},
        "slender": {"songbird", "crested", "wren", "woodpecker", "dove", "shorebird"},
        "decurved": {"heron", "shorebird", "songbird"},
        "upturned": {"shorebird"},
        "spoon": {"heron"},
        "tern": {"gull"},
        "puffin": {"alcid"},
        "pouch": {"pelican"},
        "crossbill": {"songbird"},
        "shield": {"shorebird"},
        "nestor": {"parrot"},
    }
    for idx, sp in enumerate(species_list):
        slug = sp.get("slug", f"<index {idx}>")
        for req in ("slug", "common_name", "scientific_name", "ebird_code", "archetype", "relative_scale", "body", "wing", "beak"):
            if req not in sp:
                errors.append(f"species[{slug}]: missing required field {req!r}")
        if not isinstance(slug, str) or not SLUG_RE.match(slug):
            errors.append(f"species[{slug}]: invalid slug format")
        elif slug in seen_slugs:
            errors.append(f"species[{slug}]: duplicate slug")
        seen_slugs.add(str(slug))

        code = sp.get("ebird_code", "")
        if not isinstance(code, str) or not EBIRD_RE.match(code):
            errors.append(f"species[{slug}]: invalid ebird_code {code!r}")
        elif code in seen_ebird:
            errors.append(f"species[{slug}]: duplicate ebird_code {code!r}")
        seen_ebird.add(str(code))

        sci = sp.get("scientific_name", "")
        if isinstance(sci, str) and sci:
            sci_low = sci.lower()
            if sci_low in seen_sci:
                errors.append(f"species[{slug}]: duplicate scientific_name {sci!r}")
            seen_sci.add(sci_low)

        arch = sp.get("archetype")
        if arch not in ARCHETYPE_ANCHORS:
            errors.append(f"species[{slug}]: unknown archetype {arch!r}")

        sc = sp.get("relative_scale")
        if not isinstance(sc, (int, float)) or not (0.30 <= float(sc) <= 1.0):
            errors.append(f"species[{slug}]: relative_scale {sc!r} outside [0.30, 1.0]")

        bs = sp.get("beak_style")
        if bs is not None:
            if bs not in VALID_BEAK_STYLES:
                errors.append(f"species[{slug}]: unknown beak_style {bs!r}")
            elif arch in ARCHETYPE_ANCHORS and bs in beak_style_archs and arch not in beak_style_archs[bs]:
                errors.append(f"species[{slug}]: beak_style {bs!r} is not supported on archetype {arch!r}")

        if sp.get("tail_tip") and arch not in ("songbird", "crested", "hawk", "falcon", "dove", "gamebird", "gull", "parrot", "honeyeater"):
            errors.append(f"species[{slug}]: tail_tip is ignored by archetype {arch!r}")
        if sp.get("tail_style") == "forked" and arch not in ("songbird", "crested", "gull", "pelican"):
            errors.append(f"species[{slug}]: tail_style='forked' is ignored by archetype {arch!r}")
        if sp.get("tail_style") == "fanned" and arch not in ("songbird", "crested"):
            errors.append(f"species[{slug}]: tail_style='fanned' is ignored by archetype {arch!r}")
        if sp.get("tail_style") == "long" and arch != "gamebird":
            errors.append(f"species[{slug}]: tail_style='long' is only supported on 'gamebird' (got {arch!r})")
        if sp.get("ear_tufts") and arch != "owl":
            errors.append(f"species[{slug}]: ear_tufts is only supported on 'owl' (got {arch!r})")
        if sp.get("wattle") and arch not in ("gamebird", "crow", "songbird"):
            errors.append(f"species[{slug}]: wattle is only supported on 'gamebird', 'crow', or 'songbird' (got {arch!r})")

        allowed_species_keys = {
            "slug", "common_name", "maori_name", "scientific_name", "ebird_code",
            "archetype", "relative_scale", "zones", "biomes", "activity", "regions",
            "anchors", "beak_style", "tail_style", "mask", "epaulet", "breast_band",
            *COLOR_KEYS,
        }
        unknown_sp_keys = sorted(set(sp.keys()) - allowed_species_keys)
        if unknown_sp_keys:
            errors.append(f"species[{slug}]: unknown field(s) {unknown_sp_keys}")

        if "zones" in sp:
            zv = sp["zones"]
            if not isinstance(zv, list) or not zv or not all(z in VALID_ZONES for z in zv):
                errors.append(f"species[{slug}]: invalid zones {zv!r}")
        if "biomes" in sp:
            bv = sp["biomes"]
            if not isinstance(bv, list) or not all(b in VALID_BIOMES for b in bv):
                errors.append(f"species[{slug}]: invalid biomes {bv!r}")
        if "activity" in sp and sp["activity"] not in VALID_ACTIVITIES:
            errors.append(f"species[{slug}]: invalid activity {sp['activity']!r}")
        if "regions" in sp:
            rv = sp["regions"]
            if not isinstance(rv, list) or not all(r in VALID_REGIONS for r in rv):
                errors.append(f"species[{slug}]: invalid regions {rv!r}")

        mask = sp.get("mask")
        if mask is not None and mask not in VALID_MASKS:
            _check_hex(mask, f"species[{slug}].mask", errors)

        for key in COLOR_KEYS:
            if key in sp:
                _check_hex(sp[key], f"species[{slug}].{key}", errors)

        if "epaulet" in sp:
            ep = sp["epaulet"]
            if not (isinstance(ep, list) and len(ep) == 2):
                errors.append(f"species[{slug}].epaulet: expected [main_hex, trim_hex]")
            else:
                _check_hex(ep[0], f"species[{slug}].epaulet[0]", errors)
                _check_hex(ep[1], f"species[{slug}].epaulet[1]", errors)

        if "breast_band" in sp:
            bb = sp["breast_band"]
            if not (isinstance(bb, list) and len(bb) == 2 and bb[1] in ("single", "double", "collar")):
                errors.append(f"species[{slug}].breast_band: expected [hex, 'single'|'double'|'collar']")
            else:
                _check_hex(bb[0], f"species[{slug}].breast_band[0]", errors)

        try:
            resolve_anchors(sp)
        except ValueError as exc:
            errors.append(str(exc))

    # 2. Validate props.json
    seen_props: set[str] = set()
    valid_anchors = set(CANONICAL_ANCHORS) | {"none"}
    for idx, prop in enumerate(props_list):
        slug = prop.get("slug", f"<index {idx}>")
        for req in ("slug", "name", "layer", "category", "anchor", "triggers"):
            if req not in prop:
                errors.append(f"prop[{slug}]: missing required field {req!r}")
        if not isinstance(slug, str) or not SLUG_RE.match(slug):
            errors.append(f"prop[{slug}]: invalid slug format")
        elif slug in seen_props:
            errors.append(f"prop[{slug}]: duplicate slug")
        seen_props.add(str(slug))

        if prop.get("layer") not in ("back", "front"):
            errors.append(f"prop[{slug}]: invalid layer {prop.get('layer')!r}")
        if prop.get("category") not in VALID_PROP_CATEGORIES:
            errors.append(f"prop[{slug}]: invalid category {prop.get('category')!r}")
        if prop.get("anchor") not in valid_anchors:
            errors.append(f"prop[{slug}]: invalid anchor {prop.get('anchor')!r}")
        if not isinstance(prop.get("triggers"), list):
            errors.append(f"prop[{slug}]: triggers must be a list (got {prop.get('triggers')!r})")
        contexts = prop.get("contexts")
        if contexts is not None:
            if not isinstance(contexts, list) or not contexts or not all(c in ("portrait", "shadowbox") for c in contexts):
                errors.append(f"prop[{slug}]: invalid contexts {contexts!r}")
        if "zones" in prop:
            zv = prop["zones"]
            if not isinstance(zv, list) or not all(z in VALID_ZONES for z in zv):
                errors.append(f"prop[{slug}]: invalid zones {zv!r}")
        if "biomes" in prop:
            bv = prop["biomes"]
            if not isinstance(bv, list) or not all(b in VALID_BIOMES for b in bv):
                errors.append(f"prop[{slug}]: invalid biomes {bv!r}")
        if "regions" in prop:
            rv = prop["regions"]
            if not isinstance(rv, list) or not all(r in VALID_REGIONS for r in rv):
                errors.append(f"prop[{slug}]: invalid regions {rv!r}")
        if "surface_y" in prop:
            sy = prop["surface_y"]
            if not isinstance(sy, (int, float)) or not (0.0 <= float(sy) <= 1.0):
                errors.append(f"prop[{slug}]: invalid surface_y {sy!r}")
        for ca in prop.get("compatible_archetypes", []):
            if ca not in ARCHETYPE_ANCHORS:
                errors.append(f"prop[{slug}]: unknown compatible_archetype {ca!r}")
        allowed_prop_keys = {
            "slug", "name", "layer", "category", "anchor", "contexts",
            "triggers", "zones", "biomes", "regions", "surface_y", "compatible_archetypes",
        }
        unknown_prop_keys = sorted(set(prop.keys()) - allowed_prop_keys)
        if unknown_prop_keys:
            errors.append(f"prop[{slug}]: unknown field(s) {unknown_prop_keys}")

    # 3. Validate generated SVGs, uniqueness of <defs> IDs, sizes, and orphans
    seen_ids: dict[str, str] = {}
    expected_birds = {f"{s}.svg" for s in seen_slugs}
    actual_birds = {p.name for p in BIRDS_DIR.glob("*.svg")}
    for missing in sorted(expected_birds - actual_birds):
        errors.append(f"birds/{missing}: missing generated SVG")
    for orphan in sorted(actual_birds - expected_birds):
        errors.append(f"birds/{orphan}: orphaned SVG not in species.json")

    expected_props = {f"{s}.svg" for s in seen_props}
    actual_props = {p.name for p in PROPS_DIR.glob("*.svg")}
    for missing in sorted(expected_props - actual_props):
        errors.append(f"props/{missing}: missing generated SVG")
    for orphan in sorted(actual_props - expected_props):
        errors.append(f"props/{orphan}: orphaned SVG not in props.json")

    assets_dir = ROOT / "assets"
    asset_svgs = sorted(assets_dir.glob("*.svg")) if assets_dir.exists() else []
    for svg_path in sorted(list(BIRDS_DIR.glob("*.svg")) + list(PROPS_DIR.glob("*.svg")) + asset_svgs):
        rel = svg_path.relative_to(ROOT).as_posix()
        raw = svg_path.read_text(encoding="utf-8")
        try:
            root = ET.fromstring(raw)
        except ET.ParseError as exc:
            errors.append(f"{rel}: malformed XML ({exc})")
            continue
        if root.attrib.get("viewBox") != "0 0 512 512":
            errors.append(f"{rel}: expected viewBox='0 0 512 512', got {root.attrib.get('viewBox')!r}")
        max_bytes = 6144 if rel.startswith("birds/") else 3072
        size = len(raw.encode("utf-8"))
        if size > max_bytes:
            errors.append(f"{rel}: size {size}B exceeds {max_bytes}B limit")
        for match in re.findall(r'id="([^"]+)"', raw):
            if match in seen_ids:
                errors.append(f"{rel}: duplicate SVG ID {match!r} (also in {seen_ids[match]})")
            seen_ids[match] = rel
        if rel.startswith("birds/") and ('fill="#FFFFFF"' in raw or 'fill="#FF0000"' in raw):
            errors.append(f"{rel}: contains forbidden pure #FFFFFF or #FF0000 fill")

    # 4. Catalog consistency, schema_version, archetype perch coverage, and generated schemas
    if catalog.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"catalog.json schema_version={catalog.get('schema_version')!r}, expected {SCHEMA_VERSION}")
    if len(catalog.get("species", [])) != len(species_list):
        errors.append("catalog.json species count does not match species.json")
    if len(catalog.get("props", [])) != len(props_list):
        errors.append("catalog.json props count does not match props.json")

    portrait_perches = [
        p for p in catalog.get("props", [])
        if p.get("layer") == "back"
        and p.get("category") not in ("backdrop", "scenery", "scene")
        and "portrait" in p.get("contexts", ["portrait"])
    ]
    for arch, defaults in ARCHETYPE_DEFAULTS.items():
        if not any(
            any(z in p.get("zones", []) for z in defaults["zones"])
            for p in portrait_perches
        ):
            errors.append(f"archetype[{arch}]: no portrait perch matches zones {defaults['zones']}")

    for sp in species_list:
        meta = resolve_species_meta(sp)
        if not any(
            any(z in p.get("zones", []) for z in meta["zones"])
            for p in portrait_perches
        ):
            errors.append(f"species[{sp['slug']}]: no portrait perch matches zones {meta['zones']}")

    for sname in ("species.schema.json", "props.schema.json", "catalog.schema.json"):
        spath = SCHEMAS_DIR / sname
        if not spath.exists():
            errors.append(f"schemas/{sname}: missing generated JSON schema")
        else:
            try:
                json.loads(spath.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"schemas/{sname}: invalid JSON ({exc})")

    return errors


def main() -> int:
    errors = validate()
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1
    species_count = len(json.loads(SPECIES_FILE.read_text(encoding="utf-8")))
    props_count = len(json.loads(PROPS_FILE.read_text(encoding="utf-8")))
    print(f"OK: validated {species_count} species, {props_count} props, all SVGs, anchors, palette rules, and unique IDs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
