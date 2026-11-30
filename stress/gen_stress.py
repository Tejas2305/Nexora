"""Adversarial request generator for the AgentX Challenge 1 agent.

    python stress/gen_stress.py            # writes stress/pool_2000.json (+ .jsonl)

Every request has an exact gold target: the single catalogue product that satisfies the final constraints
(final colour/size/brand/category, max/min price, exclusions). Phrasing patterns come from public work on
code-mixed Indian e-commerce search (Hinglish transliteration, colloquial amounts, brand misspellings) and
voice-search self-repair; cue words deliberately include ones that are NOT in nexora/wordlists.json.
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from search import load_catalogue  # noqa: E402

CAT = load_catalogue()
BY_ID = {p["product_id"]: p for p in CAT}
SLOTS = ("category", "colour", "brand", "size", "price")

CATEGORY_WORDS = {
    "sneakers": ["sneakers", "kicks", "casual shoes", "sneekers", "trainers"],
    "sandals": ["sandals", "slides", "floaters", "chappals", "flip flops", "sliders"],
    "running shoes": ["running shoes", "runners", "jogging shoes", "sports shoes", "running sneakers"],
    "t-shirts": ["tshirt", "t shirt", "tee", "t-shirt", "tee shirt"],
    "shirts": ["shirt", "shirts"],
    "hoodies": ["hoodie", "hooded sweatshirt", "hoody", "hoodies"],
    "jeans": ["jeans", "denims", "denim jeans"],
    "track pants": ["joggers", "track pants", "trackpants", "trackies", "jogging pants"],
    "kurtas": ["kurta", "kurtas"],
    "dresses": ["dress", "dresses"],
    "jackets": ["jacket", "jackets"],
    "backpacks": ["backpack", "rucksack", "bag pack", "daypack", "backpacks"],
    "caps": ["cap", "caps", "baseball cap"],
    "headphones": ["headphones", "headset", "headphone"],
    "watches": ["watch", "wristwatch", "watches"],
    "wallets": ["wallet", "wallets"],
}
CATEGORY_TYPO = {"sneakers": "sneekers", "sandals": "sandels", "running shoes": "runing shoes",
                 "t-shirts": "tshrit", "shirts": "shrit", "hoodies": "hoddie", "jeans": "jeens",
                 "track pants": "trak pants", "kurtas": "kurtha", "dresses": "dreses",
                 "jackets": "jaket", "backpacks": "backpak", "caps": "capp", "headphones": "hedphones",
                 "watches": "wach", "wallets": "walet"}
COLOUR_HIN = {"black": ["kaala", "kaali", "kala"], "white": ["safed"], "red": ["laal", "lal"],
              "blue": ["neela", "nila"], "green": ["hara", "hari"], "yellow": ["peela", "pila"],
              "pink": ["gulabi"], "brown": ["bhura", "bhure"], "gold": ["sunehri"], "silver": ["chandi"]}
COLOUR_ENG = {"navy": ["navy", "navy blue"], "grey": ["grey", "gray"]}
COLOUR_TYPO = {"black": "blck", "white": "whte", "navy": "nvay", "grey": "greay", "olive": "oliv",
               "maroon": "marron", "green": "greeen", "beige": "biege", "brown": "browm", "yellow": "yelow",
               "red": "rad", "blue": "bleu", "pink": "pinkk", "tan": "tann", "gold": "gld", "silver": "silvar"}
ONES_EN = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
           "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS_EN = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty", 7: "seventy", 8: "eighty", 9: "ninety"}
ONES_HI = {1: "ek", 2: "do", 3: "teen", 4: "char", 5: "paanch", 6: "chhe", 7: "saat", 8: "aath", 9: "nau", 10: "das"}
SIZE_LETTER = {"XS": ["XS", "extra small"], "S": ["S", "small"], "M": ["M", "medium"], "L": ["L", "large"],
               "XL": ["XL", "extra large"], "XXL": ["XXL", "double XL", "2XL"]}

PRE_EN = ["show me", "I need", "looking for", "can you find me", "do you have", "get me", "hey,", "hi, I want",
          "umm,", "okay so", "pls find", "I'm after", "help me find", "I want", "quick,", "so I was thinking",
          "my friend suggested", "find me a", "any chance you have", "urgent:"]
TAIL_EN = ["for my brother", "for the gym", "please", "thanks", "if available", "asap", "for a wedding",
           "nothing too flashy", "as a gift", "for daily use", "for my dad", "for office", "if you have it"]
PRE_HI = ["mujhe", "mere liye", "bhaiya", "kya aapke paas", "bhai", "yaar mujhe", "dekho,", "arre sunna"]
TAIL_HI = ["chahiye", "dikhao na", "milega?", "jaldi chahiye", "please", "bhaiya dena", "kal tak chahiye"]
DISTRACT = ["for my 10 year old son", "I already have 2 pairs", "this is my 3rd order", "number 1 priority",
            "my brother is 6 feet tall", "I saw it at 2 shops"]
NUMTRAP = ["need delivery within 3 days", "deliver under 2 days", "ship within 5 days", "by 4 pm tomorrow"]
DISFL = ["um", "uh", "like", "so", "hmm okay", "you know", "er"]

CUE_SEEN = ["no wait", "sorry", "oops", "I mean", "actually", "scratch that", "rather", "no, change that to", "make that"]
CUE_UNSEEN = ["strike that", "scrap that", "disregard that", "never mind", "take that back", "switch to",
              "let's go with", "hold up, make it", "no no", "belay that", "hmm no", "erm make it", "or better yet",
              "on second thought", "change of plan", "forget that, make it", "wait no", "ah no, I want"]
CUE_HI = ["nahi", "nahi nahi", "arre nahi", "nahi yaar", "matlab", "ruko", "galat, matlab", "chhodo, mujhe chahiye",
          "nahi bhai", "oh nahi"]
SLOT_NAME = {"colour": ["colour", "color"], "size": ["size"], "brand": ["brand"], "price": ["budget", "price"],
             "category": ["type", "item"]}


def num_words(n):
    if n < 20:
        return ONES_EN[n]
    t, o = divmod(n, 10)
    return TENS_EN[t] + ("" if not o else " " + ONES_EN[o])


def price_en(n, rng):
    opts = [str(n), f"{n:,}", f"Rs {n}", f"₹{n:,}", f"Rs. {n:,}/-"]
    if n % 100 == 0 and n >= 1000:
        opts += [f"{n // 1000}k" if n % 1000 == 0 else f"{n / 1000:g}k"]
    if n % 100 == 0:
        h = n // 100
        if n < 1000:
            opts.append(f"{num_words(h)} hundred")
        else:
            th, rest = divmod(n, 1000)
            opts.append(f"{num_words(th)} thousand" + (f" {num_words(rest // 100)} hundred" if rest else ""))
            if h < 100 and n % 1000:
                opts.append(f"{num_words(h)} hundred")
    return rng.choice(opts)


def price_hi(n):
    if n % 250 != 0:
        return None
    if n < 1000:
        return f"{ONES_HI.get(n // 100)} sau" if n % 100 == 0 and n // 100 in ONES_HI else None
    if n % 1000 == 0 and n // 1000 in ONES_HI:
        return f"{ONES_HI[n // 1000]} hazaar"
    k, r = divmod(n, 1000)
    if r == 500:
        if k == 1:
            return "dedh hazaar"
        if k == 2:
            return "dhai hazaar"
        if k + 1 <= 10 or k <= 10:
            return f"saadhe {ONES_HI[k]} hazaar" if k in ONES_HI else None
    if r == 250 and k in ONES_HI:
        return f"sawa {ONES_HI[k]} hazaar"
    if r == 750 and k + 1 in ONES_HI:
        return f"paune {ONES_HI[k + 1]} hazaar"
    return None


def typo(word, rng):
    if len(word) < 4:
        return word
    i = rng.randrange(1, len(word) - 1)
    mode = rng.choice(["swap", "drop", "sub"])
    if mode == "swap":
        return word[:i] + word[i + 1] + word[i] + word[i + 2:] if i + 2 <= len(word) else word
    if mode == "drop":
        return word[:i] + word[i + 1:]
    return word[:i] + rng.choice("aeiou") + word[i + 1:]


def matches(f, excl=None):
    out = []
    for p in CAT:
        if any(k in f and p[k].lower() != str(f[k]).lower() for k in ("category", "colour", "brand", "size")):
            continue
        if f.get("max_price") is not None and p["price"] > f["max_price"]:
            continue
        if f.get("min_price") is not None and p["price"] < f["min_price"]:
            continue
        if excl and any(p[k].lower() in v for k, v in excl.items()):
            continue
        out.append(p)
    return out


def nice_between(lo, hi, rng, want_hin=False):
    """A round max_price in [lo, hi]; prefers multiples of 500, 250, 100, 50."""
    steps = [250, 500] if want_hin else [500, 250, 100, 50, 10]
    rng.shuffle(steps) if not want_hin else None
    for step in sorted(steps, reverse=True) if want_hin else steps:
        cands = [v for v in range(((lo + step - 1) // step) * step, hi + 1, step)]
        if cands:
            return rng.choice(cands)
    return None


def pick_filters(T, rng, tags):
    """Return (final filters, exclusions) with T as the unique match, or None."""
    for _ in range(40):
        pool = ["category", "colour", "brand"] + (["size"] if T["size"] else [])
        k = rng.choices([1, 2, 3, 4], [2, 5, 4, 2])[0]
        sub = rng.sample(pool, min(k, len(pool)))
        if rng.random() < 0.85 and "category" in pool and "category" not in sub:
            sub.append("category")
        f = {s: T[s] for s in sub}
        comp = [p for p in matches(f) if p is not T]
        want_price = rng.random() < 0.55
        if not comp:
            if want_price:
                f["max_price"] = nice_between(T["price"], T["price"] + 1500, rng) or T["price"]
            return f, {}
        if all(p["price"] > T["price"] for p in comp):
            hi = min(p["price"] for p in comp) - 1
            v = nice_between(T["price"], hi, rng)
            f["max_price"] = v if v is not None else T["price"]
            return f, {}
        if rng.random() < 0.15:
            break
    for _ in range(40):  # exclusion route: T unique once the competitors' colour (or brand) is excluded
        slot = rng.choice(["colour", "brand"])
        other = ["category"] + (["size"] if T["size"] else []) + (["brand"] if slot == "colour" else ["colour"])
        sub = rng.sample(other, rng.randint(1, len(other)))
        f = {s: T[s] for s in sub}
        comp = [p for p in matches(f) if p is not T]
        vals = {p[slot].lower() for p in comp}
        if comp and T[slot].lower() not in vals and 1 <= len(vals) <= 3:
            tags.append("negation")
            return f, {slot: sorted(vals)}
    f = {"category": T["category"], "colour": T["colour"], "brand": T["brand"]}
    if T["size"]:
        f["size"] = T["size"]
    f["max_price"] = T["price"]
    return (f, {}) if [p for p in matches(f)] == [T] else None


class Builder:
    def __init__(self, rng, hin, typos, voice):
        self.rng, self.hin, self.typos, self.voice = rng, hin, typos, voice
        self.bare = False

    def colour(self, c):
        r = self.rng
        if self.hin and c in COLOUR_HIN and r.random() < 0.8:
            w = r.choice(COLOUR_HIN[c])
        elif self.typos and c in COLOUR_TYPO and r.random() < 0.7:
            w = COLOUR_TYPO[c]
        else:
            w = r.choice(COLOUR_ENG.get(c, [c]))
        forms = ["{}", "{} wala", "{} mein"] if self.hin else ["{}", "in {}", "{} colour", "{} color"]
        if self.bare:
            forms = ["{}"]
        return r.choice(forms).format(w)

    def brand(self, b):
        r = self.rng
        w = typo(b.split()[0], r) + (" " + b.split()[1] if " " in b else "") if self.typos and r.random() < 0.7 else b
        forms = ["{}", "{} ka", "{} brand ka", "{} wala"] if self.hin else ["{}", "{} brand", "by {}", "from {}", "brand {}"]
        if self.bare:
            forms = ["{}"]
        return r.choice(forms).format(w)

    def category(self, c):
        r = self.rng
        if self.typos and c in CATEGORY_TYPO and r.random() < 0.6:
            return CATEGORY_TYPO[c]
        words = list(CATEGORY_WORDS[c])
        if self.hin and c == "sandals":
            words.append("chappal")
        return r.choice(words)

    def size(self, s, cat):
        r = self.rng
        if s in SIZE_LETTER:
            v = r.choice(SIZE_LETTER[s])
            forms = ["size {}", "{}", "{} size", "in {}"] if v in SIZE_LETTER[s][:1] else ["{}", "size {}"]
            if self.hin:
                forms = ["{} size", "size {}", "{} size ka"]
            return r.choice(forms).format(v)
        n = int(s)
        v = num_words(n) if (self.voice or r.random() < 0.25) else str(n)
        if cat in ("jeans", "track pants"):
            return r.choice(["waist {}", "size {}", "{} waist"]).format(v)
        if self.hin:
            return r.choice(["{} number", "size {}", "{} number ka"]).format(v)
        return r.choice(["size {}", "UK {}", "size {} UK", "size {}"]).format(v)

    def price(self, n):
        r = self.rng
        if self.hin:
            amt = price_hi(n)
            if amt and r.random() < 0.75:
                return r.choice(["{} tak", "{} ke andar", "budget {}", "{} se kam"]).format(amt)
            return r.choice(["{} tak", "{} ke andar", "budget {}"]).format(price_en(n, r))
        amt = price_en(n, r)
        if self.voice and n % 100 == 0 and r.random() < 0.8:
            amt = price_en(n, r) if n < 1000 else (num_words(n // 1000) + " thousand" + (f" {num_words(n % 1000 // 100)} hundred" if n % 1000 else ""))
        return r.choice(["under {}", "below {}", "within {}", "max {}", "up to {}", "not more than {}",
                         "budget {}", "less than {}", "budget of {}", "at most {}", "no more than {}",
                         "capped at {}", "{} or less"]).format(amt)

    def seg(self, slot, f):
        if slot == "category":
            return self.category(f["category"])
        if slot == "colour":
            return self.colour(f["colour"])
        if slot == "brand":
            return self.brand(f["brand"])
        if slot == "size":
            return self.size(f["size"], f.get("category"))
        return self.price(f["max_price"])

    def alt_value(self, slot, f, T):
        """A plausible wrong value for the slot."""
        r = self.rng
        if slot == "category":
            return r.choice([c for c in CATEGORY_WORDS if c != f["category"]])
        if slot == "colour":
            return r.choice([c for c in {p["colour"] for p in CAT} if c != f["colour"]])
        if slot == "brand":
            return r.choice([b for b in {p["brand"] for p in CAT} if b != f["brand"]])
        if slot == "size":
            same = sorted({p["size"] for p in CAT if p["size"] and p["size"].isdigit() == f["size"].isdigit()})
            return r.choice([s for s in same if s != f["size"]])
        return r.choice([500, 700, 800, 1000, 1200, 1500, 2000, 2500, 3000, 4000, 5000, 7500, 9000])


def build(rid, rng, T, tags_in=None):
    tags = list(tags_in or [])
    fe = pick_filters(T, rng, tags)
    if fe is None:
        return None
    f, excl = fe
    hin = rng.random() < 0.22 and not excl
    typos = rng.random() < 0.12
    voice = rng.random() < 0.15
    structure = rng.choices(["plain", "inline", "delayed", "double", "late"], [30, 26, 14, 8, 22])[0]
    if excl:
        structure = "plain" if structure in ("inline", "double") else structure
    b = Builder(rng, hin, typos, voice)
    slots = [("category" if k == "category" else "colour" if k == "colour" else "brand" if k == "brand"
              else "size" if k == "size" else "price") for k in
             [("price" if kk == "max_price" else kk) for kk in f]]
    if "price" in slots:
        f = dict(f)
    order = slots[:]
    rng.shuffle(order)
    final_val = {"category": f.get("category"), "colour": f.get("colour"), "brand": f.get("brand"),
                 "size": f.get("size"), "price": f.get("max_price")}
    cues = CUE_HI if hin else (CUE_SEEN + CUE_UNSEEN)
    segs = []  # (text, slot, role) role: final|wrong|other|excl

    def fseg(s):
        return b.seg(s, f)

    corr_slots = []
    if structure in ("inline", "delayed", "double"):
        cand = [s for s in order if s != "category"] if rng.random() < 0.7 else list(order)
        k = 2 if structure == "double" and len(cand) >= 2 else 1
        corr_slots = rng.sample(cand, k) if cand else []
        if not corr_slots:
            structure = "plain"
    late_slot = None
    if structure == "late":
        late_slot = order.pop(rng.randrange(len(order))) if len(order) > 1 else None
        if late_slot is None:
            structure = "plain"
    wrong_for = {}
    for s in corr_slots:
        best = None
        for _ in range(30):
            w = b.alt_value(s, f, T)
            ff = dict(f)
            key = "max_price" if s == "price" else s
            ff[key] = w
            m = matches(ff)
            cand_ok = len(m) == 1 and m[0] is not T
            if best is None or cand_ok:
                best = (w, cand_ok)
            if cand_ok:
                break
        wrong_for[s] = best[0]

    def wrongseg(s):
        ff = dict(f)
        ff["max_price" if s == "price" else s] = wrong_for[s]
        return b.seg(s, ff)

    for s in order:
        if s in corr_slots and structure in ("inline", "double"):
            b.bare = True
            W, R = wrongseg(s), fseg(s)
            b.bare = False
            cue = rng.choice(cues)
            pat = rng.random()
            if not hin and pat < 0.12:
                segs += [("not", None, "other"), (W, None, "other"), ("but", None, "other"), (R, s, "final")]
            elif not hin and pat < 0.22:
                segs += [(R, s, "final"), ("not", None, "other"), (W, None, "other")]
            else:
                segs += [(W + ("," if rng.random() < .5 else ""), s, "wrong"), (cue + ("," if rng.random() < .5 else ""), s, "other"), (R, s, "final")]
        elif s in corr_slots and structure == "delayed":
            segs.append((wrongseg(s), s, "wrong"))
        else:
            segs.append((fseg(s), s, "final"))
    for slot, vals in excl.items():
        words = " ".join(vals)
        t = rng.choice(["not {}", "except {}", "anything but {}", "other than {}", "excluding {}"]).format(
            " or ".join(vals) if len(vals) > 1 and rng.random() < .5 else words.split()[0] if len(vals) == 1 else vals[0])
        # state every excluded value so the gold truly is unique
        pieces = [rng.choice(["not {}", "except {}", "anything but {}", "other than {}", "excluding {}"]).format(
            v.title() if slot == "brand" else v) for v in vals]
        segs.insert(rng.randrange(len(segs) + 1), (" ".join(pieces), slot, "excl"))
    if structure == "delayed":
        for s in corr_slots:
            name = rng.choice(SLOT_NAME[s])
            b.bare = True
            R = fseg(s)
            b.bare = False
            tmpl = rng.choice(["oh wait, the {n} should be {R}", "change the {n} to {R}", "make the {n} {R} instead",
                               "actually the {n} is {R}", "sorry, I want the {n} as {R}"] if not hin else
                              ["{n} {R} kar do", "arre {n} {R} chahiye", "nahi, {n} {R} rakho"])
            pre, post = tmpl.split("{R}") if "{R}" in tmpl else (tmpl, "")
            segs.append((pre.format(n=name, R="") if False else tmpl.split("{R}")[0].format(n=name), s, "other"))
            segs.append((R, s, "final"))
            if post.strip():
                segs.append((post.strip(), s, "other"))
    if structure == "late":
        lead = rng.choice(["oh and also", "one more thing,", "also,", "and one more thing", "wait I forgot,", "ah and"]
                          if not hin else ["aur haan,", "aur ek baat,", "haan aur,"])
        tail = rng.choice(TAIL_HI if hin else TAIL_EN)
        segs.append((tail + ",", None, "other"))
        segs.append((lead, None, "other"))
        segs.append((fseg(late_slot), late_slot, "final"))
        tags.append("late_constraint")
    pre = rng.choice(PRE_HI if hin else PRE_EN) if rng.random() < 0.7 else None
    if pre:
        segs.insert(0, (pre, None, "other"))
    if rng.random() < 0.07 and structure != "late":
        segs.insert(rng.randrange(1, len(segs) + 1), (rng.choice(DISTRACT), None, "other"))
        tags.append("distractor")
    if rng.random() < 0.03:
        segs.append((rng.choice(NUMTRAP), None, "other"))
        tags.append("number_trap")
    if voice:
        out = []
        for seg in segs:
            if rng.random() < 0.15:
                out.append((rng.choice(DISFL), None, "other"))
            out.append(seg)
        segs = out
    if structure != "late" and rng.random() < 0.5:
        segs.append((rng.choice(TAIL_HI if hin else TAIL_EN), None, "other"))
    min_p = None
    if rng.random() < 0.04 and "max_price" in f and not excl:
        min_p = max(100, (T["price"] // 2 // 100) * 100)
        ff = dict(f)
        ff["min_price"] = min_p
        if matches(ff) == [T]:
            segs.append((rng.choice(["above {}", "minimum {}", "at least {}"]).format(min_p), "min", "final"))
            f = ff
            tags.append("min_price")
    # assemble words
    words, ends, end_excl = [], {}, 0
    wrong_ends = []
    for text, slot, role in segs:
        text = text.lower() if voice else text
        if voice:
            text = text.replace(",", "").replace("₹", "rs ").replace("/-", "")
        toks = text.split()
        words += toks
        if role == "final" and slot:
            ends[slot] = len(words)
        if role == "excl":
            end_excl = max(end_excl, len(words))
    # danger: some prefix state still holds a wrong value yet matches exactly one product that is not T
    state, danger = {}, False
    for text, slot, role in segs:
        if slot and role in ("final", "wrong"):
            key = "min_price" if slot == "min" else ("max_price" if slot == "price" else slot)
            state[key] = (wrong_for[slot] if role == "wrong" else
                          (min_p if slot == "min" else final_val.get(slot)))
        holds_wrong = any(state.get("max_price" if s_ == "price" else s_) == wv and role_w
                          for s_, wv in wrong_for.items() for role_w in [True]) and any(
            r_ == "wrong" and sl_ == s_ for (_, sl_, r_) in segs[:segs.index((text, slot, role)) + 1]
            for s_ in wrong_for) and not all(
            any(r2 == "final" and sl2 == s_ for (_, sl2, r2) in segs[:segs.index((text, slot, role)) + 1])
            for s_ in wrong_for)
        if holds_wrong:
            m = matches({k: v for k, v in state.items() if v is not None}, excl if any(r == "excl" for _, _, r in segs) else None)
            if len(m) == 1 and m[0] is not T:
                danger = True
    # oracle earliest: first word index at which the final-valued slots revealed so far leave only T
    n = len(words)
    earliest = n
    for t in range(1, n + 1):
        ff = {}
        for s, e in ends.items():
            if e <= t:
                ff["max_price" if s == "price" else "min_price" if s == "min" else s] = (
                    f.get("max_price") if s == "price" else min_p if s == "min" else f[s])
        ex = excl if end_excl and end_excl <= t else None
        if ff or ex:
            if matches(ff, ex) == [T]:
                earliest = t
                break
    kind = structure if structure != "plain" else ("negation" if excl else "plain")
    tags += [{"inline": "correction", "delayed": "correction", "double": "correction", "late": "late_constraint"}.get(structure, structure)]
    tags = [t for t in dict.fromkeys(tags) if t != "plain"]
    if structure in ("inline", "delayed", "double"):
        tags.append("trap" if danger else "benign_correction")
    if structure == "delayed":
        tags.append("delayed_correction")
    if structure == "double":
        tags.append("double_correction")
    if hin:
        tags.append("code_mixed")
    if typos:
        tags.append("typo")
    if voice:
        tags.append("voice_style")
    gold = {"category": f.get("category"), "colour": f.get("colour"), "size": f.get("size"), "brand": f.get("brand"),
            "max_price": f.get("max_price")}
    if min_p:
        gold["min_price"] = min_p
    return {"id": rid, "text": " ".join(words), "words": words, "filters": gold, "excluded": excl or None,
            "target": T["product_id"], "earliest": earliest, "tags": sorted(set(tags)), "kind": kind}


def generate(n, seed):
    rng = random.Random(seed)
    out, seen = [], set()
    tries = 0
    while len(out) < n and tries < n * 20:
        tries += 1
        T = rng.choice(CAT)
        r = build(f"stress-{len(out) + 1:04d}", rng, T)
        if r and r["text"] not in seen and 4 <= len(r["words"]) <= 34:
            seen.add(r["text"])
            out.append(r)
    return out


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    reqs = generate(n, seed=20261130)
    (HERE / "pool_2000.json").write_text(json.dumps(reqs, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(HERE / "pool_2000.jsonl", "w", encoding="utf-8") as fh:
        for r in reqs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    import collections
    print(len(reqs), collections.Counter(t for r in reqs for t in r["tags"]))
