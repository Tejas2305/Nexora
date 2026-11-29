import json
import random
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from search import load_catalogue

CAT = load_catalogue()
BRANDS = sorted({p["brand"] for p in CAT})
SIZED = {"running shoes", "sneakers", "sandals", "t-shirts", "shirts", "hoodies", "jeans", "track pants", "kurtas", "dresses", "jackets"}
SHOE = {"running shoes", "sneakers", "sandals"}
COMPAT = {"shoes": {"running shoes", "sneakers", "sandals"}, "trousers": {"jeans", "track pants"},
          "top": {"t-shirts", "shirts", "hoodies", "kurtas"}, "footwear": {"running shoes", "sneakers", "sandals"}}

OPEN = ["need", "can I see", "looking to buy", "got any", "pls show", "I would love", "searching for", "yo find me",
        "want to order", "any chance you have", "hi there, I need", "show me"]
TAIL = ["", "", "", "thanks a lot", "for my cousin", "by tomorrow", "please", "if possible", "for a trip"]
CATWORDS = {"running shoes": ["running shoes", "runners", "jogging shoes"], "sneakers": ["sneakers", "casual sneakers", "kicks"],
            "sandals": ["sandals", "slides", "floaters"], "t-shirts": ["t-shirt", "tee", "tshirt"], "shirts": ["shirt", "casual shirt"],
            "hoodies": ["hoodie", "hooded sweatshirt"], "jeans": ["jeans", "denims"], "track pants": ["track pants", "joggers"],
            "kurtas": ["kurta"], "dresses": ["dress"], "jackets": ["jacket"], "backpacks": ["backpack", "rucksack"],
            "caps": ["cap"], "headphones": ["headphones", "headset"], "watches": ["watch", "wrist watch"], "wallets": ["wallet"]}
COLWORDS = {"grey": ["grey", "gray"], "gold": ["gold", "golden"], "navy": ["navy", "navy blue"], "olive": ["olive", "olive green"]}
COL_HI = {"black": "kaala", "white": "safed", "red": "laal", "blue": "neela", "green": "hara", "yellow": "peela", "pink": "gulabi", "brown": "bhura"}
ABBR_COL = {"black": "blk", "white": "wht", "grey": "gry", "navy": "nvy", "green": "grn", "maroon": "mrn"}
CUES = ["no wait,", "actually,", "sorry make that", "scratch that,", "hold on,", "my mistake,", "make it", "on second thought,",
        "no no,", "correction:", "I mean", "or rather"]
HI_CUES = ["nahi,", "matlab", "galat bola,", "ruko,"]
NUMWORDS = {500: "five hundred", 700: "seven hundred", 800: "eight hundred", 900: "nine hundred", 1000: "one thousand",
            1200: "twelve hundred", 1500: "fifteen hundred", 2000: "two thousand", 2500: "twenty five hundred",
            3000: "three thousand", 4000: "four thousand", 5000: "five thousand"}
WORD_OF = {"S": ["S", "small"], "M": ["M", "medium"], "L": ["L", "large"], "XL": ["XL", "extra large"], "XS": ["XS", "extra small"], "XXL": ["XXL", "2XL"]}


def satisfying(c):
    out = []
    for p in CAT:
        if "category" in c and p["category"] != c["category"]:
            continue
        if "categories" in c and p["category"] not in c["categories"]:
            continue
        if "colour" in c and p["colour"] != c["colour"]:
            continue
        if "brand" in c and p["brand"] != c["brand"]:
            continue
        if "size" in c and p["size"] != c["size"]:
            continue
        if "max_price" in c and int(p["price"]) > c["max_price"]:
            continue
        if p["colour"] in c.get("not_colour", ()):
            continue
        if p["brand"] in c.get("not_brand", ()):
            continue
        if p["category"] in c.get("not_category", ()):
            continue
        out.append(p["product_id"])
    return out


class G:
    def __init__(self, seed):
        self.r = random.Random(seed)

    def price_phrase(self, mx):
        r = self.r
        num = NUMWORDS[mx] if mx in NUMWORDS and r.random() < 0.35 else (f"{mx // 1000}k" if mx % 1000 == 0 and r.random() < 0.3 else str(mx))
        form = r.choice(["under {n}", "below {n}", "max {n}", "budget {n}", "up to {n}", "not above {n}", "within {n} rupees", "{n} tak", "no more than {n}"])
        return form.format(n=num)

    def size_phrase(self, s, cat):
        r = self.r
        if s.isdigit():
            if cat == "jeans":
                return r.choice([f"waist {s}", f"{s} waist"])
            return r.choice([f"size {s}", f"UK {s}", f"{s} UK", f"size {s} UK"])
        return r.choice([f"size {w}" if len(w) < 3 else w for w in WORD_OF.get(s, [s])] + [f"size {s}"])

    def cat_phrase(self, c):
        return self.r.choice(CATWORDS[c])

    def col_phrase(self, c):
        return self.r.choice(COLWORDS.get(c, [c]))

    def brand_phrase(self, b):
        return self.r.choice([b, f"by {b}", f"from {b}", f"{b} brand"])

    def pick(self, need_size=True, max_price=None):
        while True:
            p = self.r.choice(CAT)
            if need_size and p["category"] in SIZED and not p["size"]:
                continue
            return p

    def base_slots(self, p, price=None):
        slots = {"category": self.cat_phrase(p["category"]), "colour": self.col_phrase(p["colour"]), "brand": self.brand_phrase(p["brand"])}
        if p["size"]:
            slots["size"] = self.size_phrase(p["size"], p["category"])
        if price:
            slots["max_price"] = self.price_phrase(price)
        return slots

    def tgt_constraints(self, p, price=None):
        c = {"category": p["category"], "colour": p["colour"], "brand": p["brand"]}
        if p["size"]:
            c["size"] = p["size"]
        if price:
            c["max_price"] = price
        return c

    def roundup(self, p):
        return int((int(p["price"]) // 500 + 1) * 500)

    def assemble(self, parts, tail=True):
        order = list(parts)
        self.r.shuffle(order)
        text = self.r.choice(OPEN) + " " + " ".join(order)
        if tail:
            t = self.r.choice(TAIL)
            if t:
                text += " " + t
        return text


def record(rid, kind, text, c, seed, edit_start=None, indeterminate=False, note=""):
    words = text.split()
    sat = [] if indeterminate else satisfying(c)
    return {"id": rid, "kind": kind, "text": text, "words": words, "seed": seed, "constraints": c,
            "satisfying": sat, "n_satisfying": len(sat), "indeterminate": indeterminate,
            "target": sat[0] if len(sat) == 1 else None, "edit_start": edit_start, "note": note, "tags": [kind]}


def gen_kind(g, kind, i, seed):
    r = g.r
    rid = f"h{seed}-{kind}-{i}"
    p = g.pick()
    price = g.roundup(p) if r.random() < 0.7 else None
    slots = g.base_slots(p, price)
    c = g.tgt_constraints(p, price)

    if kind == "plain":
        return record(rid, kind, g.assemble(list(slots.values())), c, seed)

    if kind == "colour_negation":
        sib = [q for q in CAT if q["brand"] == p["brand"] and q["category"] == p["category"] and q["size"] == p["size"] and q["colour"] != p["colour"]]
        if not sib:
            return None
        bad = r.choice(sib)["colour"]
        s = {k: v for k, v in slots.items() if k != "colour"}
        form = r.choice(["not {b}", "anything except {b}", "any colour but {b}", "without {b}", "except {b}"])
        parts = list(s.values()) + [form.format(b=bad)]
        c2 = {k: v for k, v in c.items() if k != "colour"}
        c2["not_colour"] = [bad]
        return record(rid, kind, g.assemble(parts), c2, seed)

    if kind in ("brand_correction", "size_correction", "budget_correction"):
        cue = r.choice(CUES)
        key = {"brand_correction": "brand", "size_correction": "size", "budget_correction": "max_price"}[kind]
        if key == "size" and not p["size"]:
            return None
        if key == "max_price":
            price = price or g.roundup(p)
            c["max_price"] = price
            slots["max_price"] = g.price_phrase(price)
            alt = r.choice([x for x in (500, 700, 800, 1000, 1500, 2000, 3000, 4000, 5000) if x != price])
            old, new = g.price_phrase(alt), slots["max_price"]
        elif key == "brand":
            other = r.choice([b for b in BRANDS if b != p["brand"]])
            old, new = g.brand_phrase(other), slots["brand"]
        else:
            alts = [s for s in sorted({q["size"] for q in CAT if q["category"] == p["category"] and q["size"]}) if s != p["size"]]
            if not alts:
                return None
            old, new = g.size_phrase(r.choice(alts), p["category"]), slots["size"]
        others = [v for k, v in slots.items() if k != key]
        r.shuffle(others)
        opener = r.choice(OPEN)
        if r.random() < 0.5:
            body = opener + " " + " ".join(others + [old + ", " + cue + " " + new])
        else:
            body = opener + " " + " ".join(others + [old]) + ". " + cue + " " + new
        rec = record(rid, kind, body, c, seed)
        first_old = old.split()[0]
        stripped = [w.strip(".,:;") for w in rec["words"]]
        rec["edit_start"] = stripped.index(first_old.strip(".,:;")) + 1 if first_old.strip(".,:;") in stripped else 1
        return rec

    if kind == "late_category":
        s = {k: v for k, v in slots.items() if k != "category"}
        text = g.assemble(list(s.values()), tail=False) + r.choice([", and it should be ", ", also a ", ". one more thing, make it a "]) + slots["category"]
        return record(rid, kind, text, c, seed)

    if kind == "contradictory":
        mode = r.choice(["colour", "brand", "price", "size"])
        q = g.pick()
        s = dict(slots)
        if mode == "colour":
            other = r.choice([x for x in COLWORDS if x != p["colour"]] + ["red", "white"])
            s["colour2"] = g.col_phrase(other if other != p["colour"] else "red")
        elif mode == "brand":
            s["brand2"] = g.brand_phrase(r.choice([b for b in BRANDS if b != p["brand"]]))
        elif mode == "price":
            s["max_price"] = f"under {r.choice([500, 700])}"
            s["min_note"] = f"over {r.choice([4000, 5000])}"
        else:
            if not p["size"]:
                return None
            alts = [x for x in sorted({y["size"] for y in CAT if y["category"] == p["category"] and y["size"]}) if x != p["size"]]
            s["size2"] = g.size_phrase(r.choice(alts), p["category"])
        return record(rid, kind, g.assemble(list(s.values())), c, seed, indeterminate=True, note=mode)

    if kind == "incomplete":
        order = list(slots.values())
        r.shuffle(order)
        k = r.randint(1, max(1, len(order) - 1))
        kept_phr = order[:k]
        keys = [kk for kk, vv in slots.items() if vv in kept_phr]
        cut_text = r.choice(OPEN) + " " + " ".join(kept_phr)
        if r.random() < 0.5:
            cut_text += " " + r.choice(["siz", "und", "bud", "in", "by", "from"])
        c2 = {kk: c[kk] for kk in keys if kk in c}
        return record(rid, kind, cut_text, c2, seed, note="cut")

    if kind == "repeated":
        parts = list(slots.values())
        dup = r.sample(parts, k=min(len(parts), r.randint(1, 3)))
        text = g.assemble(parts + dup)
        text = text.replace(" ", " ")
        return record(rid, kind, text, c, seed)

    if kind == "ambiguous":
        noun = r.choice(list(COMPAT))
        cats = COMPAT[noun]
        q = r.choice([x for x in CAT if x["category"] in cats])
        s = [g.col_phrase(q["colour"]), g.brand_phrase(q["brand"]), noun]
        c2 = {"categories": sorted(cats), "colour": q["colour"], "brand": q["brand"]}
        if q["size"] and r.random() < 0.6:
            s.append(g.size_phrase(q["size"], q["category"]))
            c2["size"] = q["size"]
        return record(rid, kind, g.assemble(s), c2, seed, note=noun)

    if kind == "misspell":
        def corrupt(w):
            if len(w) < 4:
                return w
            m = r.choice(["drop", "swap", "double"])
            i2 = r.randrange(1, len(w) - 1)
            if m == "drop":
                return w[:i2] + w[i2 + 1:]
            if m == "swap":
                return w[:i2] + w[i2 + 1] + w[i2] + w[i2 + 2:]
            return w[:i2] + w[i2] + w[i2:]
        s = dict(slots)
        which = r.choice(["colour", "brand", "category", "abbr"])
        if which == "abbr" and p["colour"] in ABBR_COL:
            s["colour"] = ABBR_COL[p["colour"]]
        else:
            tgt = r.choice(["colour", "brand", "category"]) if which == "abbr" else which
            words = s[tgt].split()
            j = r.randrange(len(words))
            words[j] = corrupt(words[j])
            s[tgt] = " ".join(words)
        return record(rid, kind, g.assemble(list(s.values())), c, seed, note=which)

    if kind == "hinglish":
        col = COL_HI.get(p["colour"], p["colour"])
        parts = [col, g.cat_phrase(p["category"]), p["brand"] + " ka"]
        if p["size"]:
            parts.append(r.choice([f"{p['size']} number", f"size {p['size']}"]) if p["size"].isdigit() else f"{p['size']} size")
        if price:
            parts.append(r.choice([f"{price} se kam", f"{price} tak", f"{price} ke andar"]))
        text = r.choice(["mujhe", "mere liye", "bhaiya", "ek"]) + " " + " ".join(parts) + " " + r.choice(["chahiye", "dikhaiye", "do na", "milega?"])
        return record(rid, kind, text, c, seed)

    if kind == "non_unique":
        keys = r.sample([k for k in ("category", "colour", "brand") if k in slots], k=2)
        c2 = {k: c[k] for k in keys}
        return record(rid, kind, g.assemble([slots[k] for k in keys]), c2, seed)

    if kind == "no_product":
        mode = r.choice(["ghost_brand", "wrong_brand_cat", "tiny_budget", "no_size"])
        s = dict(slots)
        if mode == "ghost_brand":
            ghost = r.choice(["Nike", "Adidas", "Puma", "Zara", "Levis", "Reebok"])
            s["brand"] = g.brand_phrase(ghost)
            c2 = dict(c)
            c2["brand"] = ghost
        elif mode == "wrong_brand_cat":
            have = defaultdict(set)
            for x in CAT:
                have[x["brand"]].add(x["category"])
            b = r.choice(BRANDS)
            missing = [cc for cc in CATWORDS if cc not in have[b]]
            cc = r.choice(missing)
            s = {"category": g.cat_phrase(cc), "brand": g.brand_phrase(b)}
            c2 = {"category": cc, "brand": b}
        elif mode == "tiny_budget":
            s["max_price"] = "under 50"
            c2 = dict(c)
            c2["max_price"] = 50
        else:
            if not p["size"] or not p["size"].isdigit():
                return None
            s["size"] = g.size_phrase("14" if p["category"] != "jeans" else "44", p["category"])
            c2 = dict(c)
            c2["size"] = "14" if p["category"] != "jeans" else "44"
        return record(rid, kind, g.assemble(list(s.values())), c2, seed, note=mode)

    if kind == "last_moment":
        if not p["size"]:
            return None
        alts = [x for x in sorted({y["size"] for y in CAT if y["category"] == p["category"] and y["size"]}) if x != p["size"]]
        if not alts:
            return None
        others = [v for k, v in slots.items() if k != "size"]
        r.shuffle(others)
        old = g.size_phrase(r.choice(alts), p["category"])
        new = slots["size"]
        cue = r.choice(CUES + HI_CUES)
        text = r.choice(OPEN) + " " + " ".join(others) + " " + old + ". hmm " + cue + " " + new
        rec = record(rid, kind, text, c, seed)
        rec["edit_start"] = len((r.choice(OPEN) + " " + " ".join(others)).split()) + 1
        return rec
    return None


KINDS = {"plain": 100, "colour_negation": 90, "brand_correction": 90, "size_correction": 90, "budget_correction": 90,
         "late_category": 70, "contradictory": 60, "incomplete": 70, "repeated": 60, "ambiguous": 60, "misspell": 110,
         "hinglish": 100, "non_unique": 70, "no_product": 80, "last_moment": 90}


def build(seed_base, scale, out):
    rows = []
    for ki, (kind, n) in enumerate(KINDS.items()):
        g = G(seed_base * 100 + ki)
        want = int(n * scale)
        i = 0
        guard = 0
        while sum(1 for x in rows if x["kind"] == kind) < want and guard < want * 50:
            guard += 1
            rec = gen_kind(g, kind, i, seed_base * 100 + ki)
            if rec:
                rows.append(rec)
                i += 1
    with open(out, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return rows


if __name__ == "__main__":
    which = sys.argv[1]
    if which == "A":
        rows = build(80, 1.0, HERE / "data" / "diag_A.jsonl")
    else:
        rows = build(90, 1.2, HERE / "data" / "final_B.jsonl")
    from collections import Counter
    print(which, len(rows), dict(Counter(r["kind"] for r in rows)))
    print("truth classes:", dict(Counter("indeterminate" if r["indeterminate"] else "none" if r["n_satisfying"] == 0 else "unique" if r["n_satisfying"] == 1 else "multi" for r in rows)))
