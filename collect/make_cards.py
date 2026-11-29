import argparse
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from search import load_catalogue, search

MIX = {"plain": 16, "correction": 6, "late_constraint": 5, "code_mixed": 3}
TAG_OF = {"plain": [], "correction": ["correction"], "late_constraint": ["late_constraint"], "code_mixed": ["code_mixed"]}
SLOTS = ("category", "colour", "brand", "size", "max_price")


def ceilings(product):
    price = int(product["price"])
    out = []
    for step in (100, 500):
        out.append(-(-price // step) * step)
    out.append(price)
    return out


def truth_filters(product, catalogue):
    base = {"category": product["category"], "colour": product["colour"], "brand": product["brand"]}
    if product["size"]:
        base["size"] = product["size"]
    for ceiling in ceilings(product):
        filters = dict(base, max_price=ceiling)
        hits = [h["product_id"] for h in search("", filters, k=5000)]
        if hits == [product["product_id"]]:
            return filters
    return None


def other_value(rng, slot, product, catalogue, truth):
    if slot == "max_price":
        return rng.choice([v for v in (700, 1000, 1500, 2000, 3000, 4000, 6000) if v != truth])
    pool = sorted({p[slot] for p in catalogue if p["category"] == product["category"] and p[slot] and p[slot] != product[slot]})
    return rng.choice(pool) if pool else None


def describe(filters):
    parts = [filters["category"], f"colour {filters['colour']}", f"brand {filters['brand']}"]
    if "size" in filters:
        parts.append(f"size {filters['size']}")
    parts.append(f"budget up to Rs {filters['max_price']}")
    return " | ".join(parts)


def slot_phrase(slot, value):
    return f"budget Rs {value}" if slot == "max_price" else f"{slot} {value}"


def build_card(rng, contributor, number, kind, product, catalogue):
    filters = truth_filters(product, catalogue)
    if filters is None:
        return None
    card = {"id": f"{contributor}{number:02d}", "kind": kind, "tags": TAG_OF[kind], "filters": filters,
            "target": product["product_id"], "extra": ""}
    options = [s for s in ("colour", "brand", "size", "max_price") if s in filters]
    if kind == "correction":
        slot = rng.choice(options)
        wrong = other_value(rng, slot, product, catalogue, filters[slot])
        if wrong is None:
            return None
        card["extra"] = f"First ask for {slot_phrase(slot, wrong)}, then change your mind and ask for {slot_phrase(slot, filters[slot])}."
    elif kind == "late_constraint":
        slot = rng.choice([s for s in options if s != "brand"])
        card["extra"] = f"Say the rest of the request as if you were finished, then add the {slot.replace('max_price', 'budget')} at the very end as an afterthought."
    elif kind == "code_mixed":
        card["extra"] = "Mix Hindi and English the way you really talk."
    return card


def make(contributors, per, seed):
    catalogue = load_catalogue()
    cards = []
    for ci, name in enumerate(contributors):
        rng = random.Random(seed * 100 + ci)
        kinds = [k for k, n in MIX.items() for _ in range(n)]
        kinds = kinds if per == sum(MIX.values()) else [rng.choice(list(MIX)) for _ in range(per)]
        rng.shuffle(kinds)
        used = set()
        number = 1
        for kind in kinds:
            for _ in range(200):
                product = rng.choice(catalogue)
                if product["category"] in used and rng.random() < 0.7:
                    continue
                card = build_card(rng, name, number, kind, product, catalogue)
                if card:
                    used.add(product["category"])
                    cards.append(card)
                    number += 1
                    break
    return cards


def render(card):
    line = f"{card['id']}   Ask for: {describe(card['filters'])}"
    return line + (f"\n      {card['extra']}" if card["extra"] else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--contributors", default="A,B,C")
    ap.add_argument("--per", type=int, default=30)
    ap.add_argument("--seed", type=int, default=20261122)
    ap.add_argument("--out", default=str(HERE / "cards"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    names = [n.strip() for n in args.contributors.split(",") if n.strip()]
    cards = make(names, args.per, args.seed)
    (out / "cards.json").write_text(json.dumps(cards, indent=1), encoding="utf-8")
    for name in names:
        mine = [c for c in cards if c["id"].startswith(name)]
        header = (f"Cards for {name}. Say or type each request in your own words, one line each, starting with the card number.\n"
                  "Use the exact numbers and names on the card. Do not copy the card's wording. Do not look at any product list.\n\n")
        (out / f"cards_{name}.txt").write_text(header + "\n\n".join(render(c) for c in mine) + "\n", encoding="utf-8")
    print(f"{len(cards)} cards for {', '.join(names)} written to {out}")


if __name__ == "__main__":
    main()
