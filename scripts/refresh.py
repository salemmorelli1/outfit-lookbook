"""Publish a ten-look edition every other month using the existing flat-lay catalog."""
import argparse
import hashlib
import json
import random
import re
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRST = date(2026, 12, 14)
SHOES = ("Black 1461s", "Spiced Brown Pentons", "Cream Court Visions")
ROLE_ORDER = ("Top", "Layer", "Bottom", "Belt", "Socks", "Shoes", "Hat")
UPPER = {"Top", "Layer", "Hat"}
LOWER = {"Bottom", "Belt", "Socks"}
FAMILIES = (
    {"Heritage Workwear", "Utility Streetwear", "Modern Western", "Autumn Layers", "Garage Rock"},
    {"Classic Grunge", "Garage Rock", "Post-punk and Dark Indie", "Alternative Summer"},
    {"Vintage Ivy", "Evening Casual", "Minimalist", "Autumn Layers", "Creative Casual"},
    {"Summer Shorts", "Coastal Casual", "Vintage Ivy", "Alternative Summer", "Minimalist"},
    {"Creative Casual", "Classic Grunge", "Modern Western", "Minimalist"},
)
# The first gallery predates the style labels on albums 24–93.
ORIGINAL_STYLES = (
    "Heritage Workwear", "Heritage Workwear", "Garage Rock", "Heritage Workwear",
    "Evening Casual", "Autumn Layers", "Vintage Ivy", "Utility Streetwear",
    "Vintage Ivy", "Evening Casual", "Heritage Workwear", "Garage Rock",
    "Utility Streetwear", "Heritage Workwear", "Vintage Ivy", "Summer Shorts",
    "Coastal Casual", "Garage Rock", "Minimalist", "Heritage Workwear",
    "Minimalist", "Creative Casual", "Garage Rock",
)
# Upper and lower source IDs from the earlier static Suggested rotation.
LEGACY = (
    (76,74),(73,26),(50,84),(33,42),(89,66),(55,47),
    (29,54),(28,75),(80,44),(35,34),(67,64),(87,61),
    (60,46),(24,58),(49,55),(62,30),(92,66),(70,41),
    (25,27),(78,72),(83,56),(39,40),(32,65),(52,88),
    (28,73),(62,57),(54,63),(50,51),(91,67),(38,31),
)


def read_catalog():
    page = (ROOT / "site/index.html").read_text(encoding="utf-8")
    match = re.search(r'<script id="catalog" type="application/json">(.*?)</script>', page, re.S)
    catalog = json.loads(match[1])
    digest = hashlib.sha256(match[1].encode())
    sources = {}
    for look in catalog:
        parts = {}
        for item in look["pieces"]:
            group, name = item["group"], item["name"]
            if group in parts:
                if group != "Layer":
                    raise ValueError(f'Duplicate {group} in catalog look {look["id"]}')
                name = parts[group] + " + " + name
            parts[group] = name
        required = {"Top", "Bottom", "Socks"}
        if "overalls" not in parts.get("Bottom", "").lower():
            required.add("Belt")
        if not required <= parts.keys():
            raise ValueError(f'Incomplete or ambiguous catalog look {look["id"]}')
        if look["id"] in sources:
            raise ValueError("Duplicate catalog ID")
        image = (ROOT / "site" / look["photo"]).read_bytes()
        if image[:4] != b"RIFF" or image[8:12] != b"WEBP":
            raise ValueError(f'Invalid image for look {look["id"]}')
        digest.update(hashlib.sha256(image).digest())
        style = look["style"]
        if style == "Original collection" and 1 <= look["id"] <= len(ORIGINAL_STYLES):
            style = ORIGINAL_STYLES[look["id"] - 1]
        sources[look["id"]] = dict(look, parts=parts, theme=style)
    return sources, digest.hexdigest()


def normalize(name):
    name = name.lower().replace("t-shirt", "tee").replace("t shirt", "tee")
    name = name.replace("with a true", "with").replace("gray pleated", "pleated")
    return " ".join(re.findall(r"[a-z0-9]+", name))


def pairing(top, bottom):
    return normalize(top), normalize(bottom)


def next_edition(day):
    month = day.month + 2
    return date(day.year + (month > 12), (month - 1) % 12 + 1, 14)


def make_edition(day, sources, seen):
    rng = random.Random(day.isoformat())
    candidates = []
    for upper in sources.values():
        for lower in sources.values():
            if lower["shoe"] not in SHOES or not any(
                {upper["theme"], lower["theme"]} <= family for family in FAMILIES
            ):
                continue
            is_shorts = "shorts" in lower["parts"]["Bottom"].lower()
            if is_shorts != ("shorts" in upper["parts"]["Bottom"].lower()):
                continue
            key = pairing(upper["parts"]["Top"], lower["parts"]["Bottom"])
            if key not in seen:
                candidates.append((upper, lower, key, is_shorts))

    # Sample a range of styles and sources with a seasonal preference for shorts.
    rng.shuffle(candidates)
    shoes = list(SHOES)
    rng.shuffle(shoes)
    shoe_order = (shoes * 4)[:10]
    shorts_target = {2: 1, 4: 3, 6: 5, 8: 5, 10: 2, 12: 1}[day.month]
    garments, styles, sources_used = set(), Counter(), Counter()
    chosen = []
    for position, shoe in enumerate(shoe_order):
        want_shorts = (position + 1) * shorts_target // 10 > position * shorts_target // 10
        options = [c for c in candidates if c[1]["shoe"] == shoe and c[2] not in seen]
        if not options:
            raise ValueError(f"Add catalog pieces before publishing {day}; {shoe} has no new pairings.")
        def cost(candidate):
            upper, lower, key, short = candidate
            return (sum(piece in garments for piece in key), short != want_shorts,
                    styles[upper["theme"]], sources_used[upper["id"]] + sources_used[lower["id"]])
        upper, lower, key, _ = min(options, key=cost)
        pieces = {g: n for g, n in upper["parts"].items() if g in UPPER}
        pieces.update({g: n for g, n in lower["parts"].items() if g in LOWER})
        pieces["Shoes"] = shoe
        chosen.append({
            "id": f"{day.isoformat()}-{position+1:02d}",
            "style": upper["theme"],
            "upper": upper["id"], "lower": lower["id"],
            "pieces": {g: pieces[g] for g in ROLE_ORDER if g in pieces},
        })
        seen.add(key)
        garments.update(key)
        styles[upper["theme"]] += 1
        sources_used.update((upper["id"], lower["id"]))
    return {"date": day.isoformat(), "outfits": chosen}


def write_changed(path, content):
    if path.exists() and path.read_bytes() == content.encode("utf-8"):
        return
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(content.encode("utf-8"))
    temporary.replace(path)


def pretty(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def validate(edition, day, sources, seen):
    if edition["date"] != str(day) or len(edition["outfits"]) != 10:
        raise ValueError(f"Expected ten outfits for {day}")
    used_shoes = set()
    for i, look in enumerate(edition["outfits"], 1):
        parts = look["pieces"]
        top, bottom = sources[look["upper"]], sources[look["lower"]]
        expected = {g: n for g, n in top["parts"].items() if g in UPPER}
        expected.update({g: n for g, n in bottom["parts"].items() if g in LOWER})
        expected["Shoes"] = bottom["shoe"]
        key = pairing(parts["Top"], parts["Bottom"])
        if (look["id"] != f"{day}-{i:02d}" or parts != expected or key in seen
                or parts["Shoes"] not in SHOES):
            raise ValueError(f"Invalid or repeated outfit {look['id']}")
        used_shoes.add(parts["Shoes"])
        seen.add(key)
    if used_shoes != set(SHOES):
        raise ValueError(f"Missing a shoe style in {day}")


def refresh(today):
    sources, digest = read_catalog()
    seen = {pairing(l["parts"]["Top"], l["parts"]["Bottom"]) for l in sources.values()}
    seen.update(pairing(sources[u]["parts"]["Top"], sources[b]["parts"]["Bottom"]) for u, b in LEGACY)
    archive = ROOT / "data/editions"
    archive.mkdir(parents=True, exist_ok=True)
    for path in archive.glob("*.json"):
        stamped = date.fromisoformat(path.stem)
        if stamped > today or stamped < FIRST or stamped.day != 14 or stamped.month % 2:
            raise ValueError(f"Archive date outside this publication window: {path.name}")
    editions = []
    day = FIRST
    while day <= today:
        path = archive / f"{day}.json"
        if path.exists():
            edition = json.loads(path.read_text(encoding="utf-8"))
        else:
            edition = make_edition(day, sources, seen.copy())
        validate(edition, day, sources, seen)
        if not path.exists():
            write_changed(path, pretty(edition))
        editions.append(edition)
        day = next_edition(day)
    script = "window.lookbookEditions = " + json.dumps(
        {"next": str(day), "editions": editions}, ensure_ascii=False, indent=2) + ";\n"
    write_changed(ROOT / "site/editions.js", script)
    # The monthly status records a real catalog+photo check in long gaps between issues.
    audit = {"checked_month_utc": today.strftime("%Y-%m"), "catalog_looks": len(sources),
             "catalog_and_photos_sha256": digest, "published_editions": len(editions),
             "latest_edition": editions[-1]["date"] if editions else None, "next_edition": str(day)}
    write_changed(ROOT / "data/catalog-check.json", pretty(audit))
    print(f"{len(sources)} source looks verified; {len(editions)} editions; next edition {day}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=date.fromisoformat, help="UTC date for local testing in a copy")
    args = parser.parse_args()
    refresh(args.as_of or datetime.now(timezone.utc).date())
