"""Category-understanding stress set:  python stress/gen_category.py  ->  stress/category_E.jsonl

500 requests that name the product with a SYNONYM the agent was not tuned on, and 500 that use a GENERIC family word
("shoes", "pants", "tops", "outerwear", "electronics", "accessories", "clothes"). Gold = the one catalogue product that
satisfies the other filters inside the category (or family). Names are deliberately wider than the agent's own lists.
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_stress as g  # noqa: E402

SYN = {
    "sneakers": ["sneakers", "kicks", "trainers", "casual shoes", "canvas shoes", "everyday sneakers", "low-top sneakers"],
    "sandals": ["sandals", "chappals", "slides", "flip flops", "floaters", "sliders", "open sandals"],
    "running shoes": ["running shoes", "runners", "jogging shoes", "sports shoes", "gym shoes", "marathon shoes", "running sneakers"],
    "t-shirts": ["tshirt", "t shirt", "tee", "tee shirt", "t-shirts", "graphic tee", "round neck tee"],
    "shirts": ["shirt", "shirts", "formal shirt", "casual shirt", "button-down shirt"],
    "hoodies": ["hoodie", "hoodies", "sweatshirt", "pullover", "hooded sweatshirt", "hoody"],
    "jeans": ["jeans", "denims", "denim jeans", "straight jeans", "slim jeans"],
    "track pants": ["joggers", "track pants", "sweatpants", "trackies", "lowers", "jogging pants", "track-pants"],
    "kurtas": ["kurta", "kurtas", "ethnic kurta", "festive kurta", "silk kurta"],
    "dresses": ["dress", "dresses", "frock", "maxi dress", "wrap dress", "gown"],
    "jackets": ["jacket", "jackets", "coat", "windcheater", "bomber jacket", "windbreaker", "puffer jacket"],
    "backpacks": ["backpack", "rucksack", "daypack", "laptop bag", "school bag", "knapsack", "bagpack"],
    "caps": ["cap", "hat", "baseball cap", "snapback", "caps"],
    "headphones": ["headphones", "earphones", "headset", "over-ear headphones", "wireless headphones", "earbuds"],
    "watches": ["watch", "wristwatch", "smartwatch", "digital watch", "sports watch", "timepiece", "watches"],
    "wallets": ["wallet", "wallets", "billfold", "card holder", "cardholder", "leather wallet"],
}
FOOT = ("sneakers", "running shoes", "sandals")
BOTTOM = ("jeans", "track pants")
APPAREL = ("t-shirts", "shirts", "hoodies", "jeans", "track pants", "kurtas", "dresses", "jackets")
FAMILY = {
    "shoes": FOOT, "shoe": FOOT, "footwear": FOOT, "pants": BOTTOM, "trousers": BOTTOM, "bottoms": BOTTOM,
    "outerwear": ("jackets", "hoodies"), "winter wear": ("jackets", "hoodies"), "something warm": ("jackets", "hoodies"),
    "electronics": ("headphones", "watches"), "gadgets": ("headphones", "watches"), "gadget": ("headphones", "watches"),
    "accessories": ("caps", "wallets", "watches", "backpacks", "headphones"),
    "clothes": APPAREL, "clothing": APPAREL, "apparel": APPAREL, "ethnic wear": ("kurtas", "dresses"),
}
CAT = g.CAT


class CatBuilder(g.Builder):
    def category(self, c):
        w = self.rng.choice(SYN[c])
        if self.typos and self.rng.random() < 0.6 and " " not in w and len(w) >= 6:
            w = g.typo(w, self.rng)
        return w


def union_matches(cats, f):
    return [p for p in g.matches(f) if p["category"] in cats]


def render(rng, T, f, extra_text=None, hin=False, typos=False):
    """f holds the non-category filters (plus 'category' for specific requests). Returns the request fields."""
    b = CatBuilder(rng, hin, typos, False)
    slots = [("price" if k == "max_price" else k) for k in f]
    rng.shuffle(slots)
    segs = []
    for s in slots:
        segs.append((b.seg(s, f), s))
    if extra_text:
        segs.insert(rng.randrange(len(segs) + 1), (extra_text, "generic"))
    if rng.random() < 0.7:
        segs.insert(0, (rng.choice(g.PRE_HI if hin else g.PRE_EN), None))
    if rng.random() < 0.5:
        segs.append((rng.choice(g.TAIL_HI if hin else g.TAIL_EN), None))
    words, ends = [], {}
    for text, slot in segs:
        words += text.split()
        if slot:
            ends[slot] = len(words)
    return words, ends


def make(rid, rng, T, generic):
    hin, typos = rng.random() < 0.2, rng.random() < 0.12
    tags = ["generic_family" if generic else "synonym"] + (["code_mixed"] if hin else []) + (["typo"] if typos else [])
    if not generic:
        for _ in range(30):
            res = g.pick_filters(T, rng, [])
            if res is None:
                continue
            f, excl = res
            if not excl:
                break
        else:
            return None
        f = dict(f)
        f["category"] = T["category"]
        if [p for p in g.matches(f)] != [T]:
            return None
        words, ends = render(rng, T, f, None, hin, typos)
        n = len(words)
        earliest = n
        for t in range(1, n + 1):
            ff = {("max_price" if s == "price" else s): f["max_price" if s == "price" else s] for s, e in ends.items() if e <= t}
            if ff and g.matches(ff) and [p for p in g.matches(ff)] == [T]:
                earliest = t
                break
        gold = {k: f.get(k) for k in ("category", "colour", "size", "brand", "max_price")}
        return dict(id=rid, text=" ".join(words), words=words, filters=gold, target=T["product_id"], earliest=earliest, tags=tags, kind="synonym")
    terms = [t for t, u in FAMILY.items() if T["category"] in u]
    if not terms:
        return None
    term = rng.choice(terms)
    union = FAMILY[term]
    pool = ["colour", "brand"] + (["size"] if T["size"] else [])
    for _ in range(80):
        k = rng.choices([1, 2, 3, 4], [2, 5, 4, 3])[0]
        sub = rng.sample(pool, min(k, len(pool)))
        f = {s: T[s] for s in sub}
        comp = [p for p in union_matches(union, f) if p is not T]
        if not comp:
            break
        if all(p["price"] > T["price"] for p in comp):
            v = g.nice_between(T["price"], min(p["price"] for p in comp) - 1, rng)
            f["max_price"] = v if v is not None else T["price"]
            break
    else:
        return None
    if [p for p in union_matches(union, f)] != [T]:
        return None
    words, ends = render(rng, T, f, term, hin, typos)
    n = len(words)
    earliest = n
    for t in range(1, n + 1):
        if ends.get("generic", 0) <= t and ends.get("generic") is not None:
            ff = {("max_price" if s == "price" else s): f["max_price" if s == "price" else s] for s, e in ends.items() if e <= t and s != "generic"}
            if [p for p in union_matches(union, ff)] == [T]:
                earliest = t
                break
    gold = {"category": None, "colour": f.get("colour"), "size": f.get("size"), "brand": f.get("brand"), "max_price": f.get("max_price")}
    tags.append(term.replace(" ", "_"))
    return dict(id=rid, text=" ".join(words), words=words, filters=gold, target=T["product_id"], earliest=earliest, tags=tags, kind="generic:" + term)


def main():
    rng = random.Random(777)
    out, seen = [], set()
    for generic, want in ((False, 500), (True, 500)):
        k = 0
        tries = 0
        while k < want and tries < want * 40:
            tries += 1
            T = rng.choice(CAT)
            r = make(f"cat-{len(out) + 1:04d}", rng, T, generic)
            if r and r["text"] not in seen:
                seen.add(r["text"])
                out.append(r)
                k += 1
    rng.shuffle(out)
    for i, r in enumerate(out, 1):
        r["id"] = f"cat-{i:04d}"
    with open(HERE / "category_E.jsonl", "w", encoding="utf-8") as fh:
        for r in out:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    import collections
    print(len(out), collections.Counter(r["kind"].split(":")[0] for r in out), collections.Counter(r["kind"] for r in out if r["kind"].startswith("generic")).most_common(6))


if __name__ == "__main__":
    main()
