"""Prepare local colour-matched photos for the 12 apparel/accessory categories.

Requires Pillow. Run manually after replacing the bundled generated contact sheet.
Normal app builds only validate/use these prepared assets and do not require Python.
"""

import colorsys
import csv
import json
import re
from pathlib import Path

from PIL import Image


SHEET = Path("public/assets/generated/apparel-accessories.png")
CATEGORIES = [
    "t-shirts", "shirts", "jeans",
    "dresses", "kurtas", "hoodies",
    "jackets", "track pants", "caps",
    "headphones", "watches", "wallets",
]
PALETTE = {
    "green": "#67816a", "navy": "#303d57", "black": "#303236",
    "grey": "#929693", "blue": "#5c86ac", "white": "#e5e4dc",
    "olive": "#7c8054", "red": "#b9584b", "maroon": "#79424c",
    "beige": "#cabb9f", "brown": "#8b6753", "yellow": "#e0bd65",
    "pink": "#dca4ad", "tan": "#b68b60", "gold": "#c5a45c",
    "silver": "#b9c0c5",
}
PRODUCT_DIR = Path("public/assets/products")
sheet = Image.open(SHEET).convert("RGB")
with open("public/data/catalogue.csv", newline="") as source:
    products = list(csv.DictReader(source))
sources = json.loads(Path("public/data/asset-sources.json").read_text())
provenance = []
seen = set()

for product in products:
    key = re.sub(
        r"[^a-z0-9]+", "-",
        "-".join(product[field] for field in ("brand", "title", "category", "colour")).lower(),
    )
    if key in seen:
        continue
    seen.add(key)
    old = PRODUCT_DIR / f"{key}.webp"
    destination = PRODUCT_DIR / f"{key}.photo.webp"
    category = product["category"]
    if category in CATEGORIES:
        position = CATEGORIES.index(category)
        column, row = position % 3, position // 3
        crop = [
            column * sheet.width // 3 + 3,
            row * sheet.height // 4 + 3,
            (column + 1) * sheet.width // 3 - 3,
            (row + 1) * sheet.height // 4 - 3,
        ]
        photo = sheet.crop(crop)
        colour = PALETTE[product["colour"]].lstrip("#")
        rgb = tuple(int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4))
        target_hue, target_saturation, target_value = colorsys.rgb_to_hsv(*rgb)
        pixels = []
        for red, green, blue in photo.getdata():
            hue, saturation, value = colorsys.rgb_to_hsv(red / 255, green / 255, blue / 255)
            # Modify the generated cobalt material, preserving background,
            # neutral hardware, stitching, watch faces, shadows and highlights.
            if 0.48 < hue < 0.80 and saturation > 0.16:
                new_value = min(1, target_value * (0.45 + 0.85 * value))
                new_saturation = target_saturation
                if product["colour"] == "white":
                    new_value, new_saturation = 0.68 + 0.30 * value, 0.035
                elif product["colour"] in ("grey", "silver"):
                    new_value, new_saturation = 0.38 + 0.46 * value, 0.035
                elif product["colour"] == "black":
                    new_value, new_saturation = 0.07 + 0.22 * value, 0.08
                mapped = colorsys.hsv_to_rgb(target_hue, new_saturation, new_value)
                pixels.append(tuple(round(channel * 255) for channel in mapped))
            else:
                pixels.append((red, green, blue))
        photo.putdata(pixels)
        photo.resize((600, 600), Image.Resampling.LANCZOS).save(
            destination, "WEBP", quality=93,
        )
        source_sheet = "/" + str(SHEET.relative_to("public"))
        sources[key] = "AI-generated category photograph, colour-adapted; representative model"
    else:
        # The previous turn already generated photographic footwear/bag assets.
        if "photograph" not in sources.get(key, ""):
            raise ValueError(f"Cannot carry forward a non-photographic asset: {key}")
        if old.exists():
            old.replace(destination)
        if not destination.exists():
            raise FileNotFoundError(destination)
        source_sheet = "/assets/generated/footwear-bags.png"
        crop = None
    with Image.open(destination) as check:
        check.load()
        if check.format != "WEBP" or check.size != (600, 600):
            raise ValueError(f"Invalid product image: {destination}")
    provenance.append({
        "model_key": key,
        "category": category,
        "colour": product["colour"],
        "image": "/" + str(destination.relative_to("public")),
        "source_sheet": source_sheet,
        "source_crop": crop,
        "image_type": "AI-generated representative category photography",
        "processing": "Local crop and material colour adaptation; size variants share a photo",
    })
    # Remove only the superseded, catalogue-owned illustration path.
    if old.exists():
        old.unlink()

Path("public/data/asset-sources.json").write_text(json.dumps(sources, indent=2) + "\n")
Path("public/data/photo-provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
print(f"PHOTOGRAPHIC_MODELS: {len(provenance)}")
print(f"PHOTOGRAPHIC_CATEGORIES: {len({p['category'] for p in provenance})}")
print(f"CATALOGUE_ROWS: {len(products)}")
print("ILLUSTRATION_FALLBACKS: 0")
