import csv
import difflib
import json
import re
from pathlib import Path

from .wordlists import CORRECTION_CUES

CATALOGUE = Path(__file__).resolve().parent.parent / "catalogue.csv"

ONES = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "chhah": 6,
    "cheh": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "terah": 13,
    "chaudah": 14, "pandrah": 15, "solah": 16, "satrah": 17, "atharah": 18, "unnis": 19,
    "bees": 20, "tees": 30, "chalis": 40, "pachas": 50, "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90,
    "dhai": 2.5, "dedh": 1.5,
}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
        "eighty": 80, "ninety": 90}
HUNDRED = {"hundred", "sau"}
THOUSAND = {"thousand", "hazaar", "hazar", "hajar"}
SAADHE = {"saadhe", "sadhe", "sade"}
NUMBER_WORDS = set(ONES) | set(TENS) | HUNDRED | THOUSAND | SAADHE | {"lakh"}
JOINERS = {"and"}

SIZE_WORDS = {
    "xs": "XS", "s": "S", "m": "M", "l": "L", "xl": "XL", "xxl": "XXL", "2xl": "XXL", "3xl": "XXXL", "xxxl": "XXXL",
    "small": "S", "medium": "M", "large": "L",
}
SIZE_CUES = {"size", "uk", "waist", "number", "sz"}
PRICE_CUES_BEFORE = {"under", "below", "within", "max", "maximum", "upto", "budget", "rs", "inr", "rupees",
                     "₹", "upper", "cap", "limit", "around", "about"}
MIN_CUES = {"above", "over", "minimum", "min", "atleast", "exceeding"}
PRICE_AFTER = {"tak", "rupees", "rupaye", "rs", "inr", "andar", "kam"}

CATEGORY_SINGLE = {
    "sneakers": "sneakers", "sneaker": "sneakers", "kicks": "sneakers", "trainers": "sneakers",
    "sandals": "sandals", "sandal": "sandals", "slides": "sandals", "slide": "sandals",
    "floaters": "sandals", "floater": "sandals", "flipflops": "sandals", "chappals": "sandals",
    "runners": "running shoes", "runner": "running shoes",
    "tshirt": "t-shirts", "tshirts": "t-shirts", "t-shirt": "t-shirts", "t-shirts": "t-shirts",
    "tee": "t-shirts", "tees": "t-shirts",
    "shirt": "shirts", "shirts": "shirts",
    "hoodie": "hoodies", "hoodies": "hoodies", "sweatshirt": "hoodies", "sweatshirts": "hoodies",
    "hooded": "hoodies", "hoody": "hoodies",
    "jeans": "jeans", "jean": "jeans", "denim": "jeans", "denims": "jeans",
    "trackpants": "track pants", "trackpant": "track pants", "joggers": "track pants",
    "jogger": "track pants", "trackies": "track pants", "tracks": "track pants",
    "kurta": "kurtas", "kurtas": "kurtas", "kurti": "kurtas",
    "dress": "dresses", "dresses": "dresses", "gown": "dresses",
    "jacket": "jackets", "jackets": "jackets", "blazer": "jackets",
    "bagpack": "backpacks", "bagpacks": "backpacks", "smartwatch": "watches", "smartwatches": "watches",
    "daypack": "backpacks", "daypacks": "backpacks", "slider": "sandals", "sliders": "sandals",
    "chappal": "sandals", "backpack": "backpacks", "backpacks": "backpacks", "rucksack": "backpacks", "rucksacks": "backpacks",
    "bag": "backpacks", "bags": "backpacks", "knapsack": "backpacks",
    "cap": "caps", "caps": "caps", "hat": "caps",
    "headphones": "headphones", "headphone": "headphones", "headset": "headphones",
    "headsets": "headphones", "earphones": "headphones", "earphone": "headphones",
    "watch": "watches", "watches": "watches", "wristwatch": "watches", "wristwatches": "watches",
    "wallet": "wallets", "wallets": "wallets", "purse": "wallets",
}
CATEGORY_PHRASES = {
    ("running", "shoes"): "running shoes", ("running", "shoe"): "running shoes",
    ("running", "sneakers"): "running shoes", ("jogging", "shoes"): "running shoes",
    ("jogging", "shoe"): "running shoes", ("jogging", "sneakers"): "running shoes",
    ("sports", "shoes"): "running shoes", ("sport", "shoes"): "running shoes",
    ("casual", "shoes"): "sneakers", ("casual", "shoe"): "sneakers", ("casual", "sneakers"): "sneakers",
    ("casual", "sneaker"): "sneakers",
    ("t", "shirt"): "t-shirts", ("t", "shirts"): "t-shirts",
    ("hooded", "sweatshirt"): "hoodies",
    ("track", "pants"): "track pants", ("track", "pant"): "track pants", ("jogging", "pants"): "track pants",
    ("bag", "pack"): "backpacks", ("bag", "packs"): "backpacks",
    ("wrist", "watch"): "watches", ("wrist", "watches"): "watches",
    ("back", "pack"): "backpacks", ("back", "packs"): "backpacks", ("head", "phones"): "headphones",
    ("head", "phone"): "headphones", ("flip", "flops"): "sandals", ("flip", "flop"): "sandals", ("tee", "shirt"): "t-shirts",
    ("tee", "shirts"): "t-shirts", ("pair", "of"): None,
}
CATEGORY_HEADS = {"flip", "running", "jogging", "casual", "t", "track", "wrist", "sports", "sport", "hooded", "bag"}
COLOUR_SYN = {
    "gray": "grey", "golden": "gold", "kaala": "black", "kala": "black", "kaali": "black",
    "laal": "red", "lal": "red", "gulabi": "pink", "bhura": "brown", "bhure": "brown", "neela": "blue",
    "nila": "blue", "safed": "white", "hara": "green", "hari": "green", "peela": "yellow", "pila": "yellow",
    "sunehri": "gold", "chandi": "silver", "chaandi": "silver", "grey": "grey", "tanned": "tan",
    "khaki": "beige", "cream": "beige", "offwhite": "white",
    "blk": "black", "gld": "gold", "slv": "silver", "slvr": "silver", "wht": "white", "gry": "grey", "nvy": "navy", "grn": "green", "mrn": "maroon", "brn": "brown",
    "ylw": "yellow", "pnk": "pink", "bge": "beige", "olv": "olive",
}
EXTENDERS = {"navy": {"blue"}, "olive": {"green"}}
BRAND_HEADS = {"kesar"}
# Category vocabulary lives in categories.json: extra single-word and two-word names for one category, and "families"
# of generic words ("shoes", "outerwear", "accessories") that name several plausible categories. A family narrows the
# search ("soft" options) but never allows an early commit, because a wrong guess costs far more than a late answer.
_DATA = json.load(open(Path(__file__).with_name("categories.json"), encoding="utf-8"))
for _cat, _words in _DATA["synonyms"].items():
    for _w in _words:
        CATEGORY_SINGLE.setdefault(_w, _cat)
for _phrase, _cat in _DATA["phrases"].items():
    CATEGORY_PHRASES.setdefault(tuple(_phrase.split()), _cat)
AMBIGUOUS_OPTIONS = {w: tuple(c) for w, c in _DATA["families"].items()}
FAMILY_PHRASES = {tuple(p.split()): tuple(c) for p, c in _DATA["family_phrases"].items()}


UNION_WORDS = {"or", "and", "ya", "yaa", "aur", "phir", "fir", "also", "plus", "&", "/", "along", "with", "as",
               "well", "either", "both", "dono", "bhi", "a", "an", "some", "any", "koi"}
UNION_PENDING = {"or", "ya", "yaa", "either"}
BUDGET_WORDS = {"price", "budget", "spending"}
NEGATORS = {"not", "without", "except", "excluding", "exclude", "avoid", "never", "dont", "don't"}
NEG_FILLERS = {"want", "wanted", "like", "need", "any", "a", "an", "the", "in", "with", "be", "it", "to", "prefer",
               "should", "shouldn't", "please", "have", "get", "show", "me", "i", "do", "does", "wish", "anything",
               "colour", "color", "brand", "of", "size", "uk", "number", "waist"}
NON_PRICE_UNITS = {"day", "days", "hour", "hours", "hr", "hrs", "min", "mins", "minutes", "pm", "am", "year",
                   "years", "yr", "yrs", "week", "weeks", "month", "months", "pair", "pairs", "shop", "shops",
                   "piece", "pieces", "pcs", "star", "stars", "feet", "ft", "cm", "kg", "din", "dinon", "ghante"}
BUT_LEADS = {"any", "anything", "everything", "colour", "color", "brand", "one", "all", "anyone"}
STOP_FUZZY = {"want", "need", "find", "show", "with", "this", "that", "have", "look", "looking", "like", "pair",
              "from", "make", "brand", "size", "week", "gift", "please", "thanks", "thank", "wedding", "office",
              "friend", "dikhao", "chahiye", "milega", "price", "budget", "under", "below", "within", "rupees",
              "waist", "number", "small", "medium", "large", "extra", "double", "casual", "sorry", "wait",
              "actually", "meant", "mean", "oops", "change", "flashy", "nothing", "more", "less", "than"}


def _osa(a, b, limit):
    """Optimal-string-alignment distance (insert, delete, substitute, adjacent swap); None if above limit."""
    if abs(len(a) - len(b)) > limit:
        return None
    prev2, prev = None, list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cost = a[i - 1] != b[j - 1]
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        prev2, prev = prev, cur
    return prev[-1] if prev[-1] <= limit else None


NOT_VOCAB = {"lower", "lowers", "lowest", "grab", "track", "slipped", "topic", "topics", "coast", "coasts", "good", "hold", "cold", "told", "bold", "gone", "pick", "pins", "blur", "wavy", "nasty", "lime",
             "shut", "short", "shirt", "hood", "wood", "mean", "meant", "kids", "kind", "bags", "tags", "kurt",
             "dress", "pants", "wants", "watch", "walk", "calls", "cats", "bats", "hats", "pack", "back", "rack",
             "slide", "jack", "jacks", "phone", "shoe", "shoes", "shop", "want", "went", "send", "bring", "grew",
             "grow", "green", "brown", "browse", "roll", "gray", "great", "grand", "greet", "bear", "beer",
             "shape", "share", "short", "skirt", "sport", "sports", "sort", "street", "sleek", "sheer", "small"}


def _fuzzy_edit(t, lex):
    """One-typo match (missing, extra, wrong or swapped letter) against the catalogue's own words."""
    if t in NOT_VOCAB or t in CORRECTION_CUES or t in STOP_FUZZY or len(t) < 3 or t in lex.stop_extra:
        return None
    if len(t) <= 4:
        for v in lex.colours:
            if len(v) == 3 and t != v and t.isalpha() and ((len(t) == 3 and t[0] == v[0] and t[2] == v[2])
                                                           or (len(t) == 4 and any(t == v[:k + 1] + v[k:] for k in range(3)))):
                return ("colour", lex.colour_map[v])
    if len(t) < 4:
        return None
    best = None
    for slot, pool, conv, minlen in (("brand", lex.brand_single, lambda v: lex.brand_display[v], 5),
                                     ("colour", lex.colour_map, lambda v: lex.colour_map[v], 4),
                                     ("category", lex.cat_single, lambda v: lex.cat_single[v], 5)):
        if len(t) < minlen:
            continue
        for v in pool:
            if v[0] != t[0] or t == v or len(v) < 4:
                continue
            d = _osa(t, v, 1)
            if d is None:
                continue
            if best is None or (slot, v) != best[:2]:
                best = (slot, v, conv(v)) if best is None else (None, None, None)
    return (best[0], best[2]) if best and best[0] else None


def _fuzzy(t, lex):
    got = _fuzzy_base(t, lex)
    return got if got else _fuzzy_edit(t, lex)


def _fuzzy_base(t, lex):
    pools = (("brand", list(lex.brand_single), 0.84, lambda v: lex.brand_display[v]),
             ("colour", list(lex.colour_map), 0.86, lambda v: lex.colour_map[v]),
             ("category", list(lex.cat_single), 0.87, lambda v: lex.cat_single[v]))
    best = None
    for slot, pool, cutoff, conv in pools:
        if slot == "category" and len(t) < 5:
            continue
        m = difflib.get_close_matches(t, pool, n=1, cutoff=cutoff)
        if m and m[0][0] == t[0]:
            r = difflib.SequenceMatcher(None, t, m[0]).ratio()
            if best is None or r > best[0]:
                best = (r, slot, conv(m[0]))
    return (best[1], best[2]) if best else None


_GLUE_CUR_PRE = re.compile(r"^(rs\.?|inr)(\d[\d,]*(?:\.\d+)?k?)(?:/-?)?$", re.I)
_GLUE_CUR_POST = re.compile(r"^(\d[\d,]*(?:\.\d+)?k?)(rs\.?|inr|rupees|rupaye)$", re.I)
_GLUE_CUE_NUM = re.compile(r"^(uk|size|sz|waist|number)(\d+)$", re.I)
_GLUE_NUM_CUE = re.compile(r"^(\d+)(uk)$", re.I)
_GLUE_PRICE_CUE = re.compile(r"^(upto|max|maximum|budget|under|below|within)[.:]?(\d[\d,]*(?:\.\d+)?k?)$", re.I)
_SIZE_JOINED = {"x-large": "XL", "xx-large": "XXL", "x-small": "XS", "xx-small": "XS", "xl.": "XL"}
_TRAIL = ".,;:!?"


def _expand_word(word, lex):
    """Split one spoken/typed word into the pieces the parser understands ("size-9", "rs2500", "Loomsy's")."""
    w = word.strip()
    core = w.rstrip(_TRAIL)
    trail = w[len(core):]
    core = core.strip("\"'()[]")
    low = core.lower()
    if not core or len(core) < 3:
        return [word]
    if low in _SIZE_JOINED:
        return [_SIZE_JOINED[low] + trail]
    known = (low in lex.brand_single or low in lex.colour_map or low in lex.cat_single or low in CATEGORY_SINGLE
             or low in SIZE_WORDS or low in COLOUR_SYN)
    parts = None
    if low.endswith(("'s", "’s")) and len(low) > 3:
        parts = [core[:-2]]
    elif not known:
        for rx in (_GLUE_CUR_PRE, _GLUE_CUR_POST, _GLUE_CUE_NUM, _GLUE_NUM_CUE, _GLUE_PRICE_CUE):
            m = rx.match(core)
            if m:
                parts = [("rs" if rx is _GLUE_CUR_PRE else m.group(1)), m.group(2)] if rx is not _GLUE_CUR_POST                     else [m.group(1), "rs"]
                if rx is _GLUE_CUR_PRE:
                    parts = ["rs", m.group(2)]
                break
        else:
            if re.search(r"[-/_]", core) and not re.fullmatch(r"[\d\W]+", core):
                sub = [p for p in re.split(r"[-/_]+", core) if p]
                if len(sub) > 1:
                    parts = sub
    if not parts:
        return [word]
    parts[-1] += trail
    return parts


def _expand(words, lex):
    out, src = [], []
    for idx, w in enumerate(words):
        for p in _expand_word(w, lex):
            out.append(p)
            src.append(idx)
    # "two and a half thousand" -> "saadhe two thousand"
    i = 0
    while i + 3 < len(out):
        if (_clean(out[i]).lower() in ONES and _clean(out[i + 1]).lower() == "and"
                and _clean(out[i + 2]).lower() == "a" and _clean(out[i + 3]).lower() == "half"):
            out[i:i + 4] = ["saadhe", out[i]]
            src[i:i + 4] = [src[i], src[i]]
        i += 1
    return out, src


def _clean(word):
    w = word.strip().strip("\"'()[]!?;:").rstrip(".,")
    return w


class Lexicon:
    def __init__(self, path=CATALOGUE):
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        rows = [{k: (v or "") for k, v in r.items() if k is not None} for r in rows]
        self.colours = {r["colour"].lower() for r in rows if r["colour"]}
        self.brands = {r["brand"].lower() for r in rows if r["brand"]}
        self.sizes = {r["size"].upper() for r in rows if r["size"]}
        self.categories = {r["category"].lower() for r in rows if r["category"]}
        cat_sizes = {}
        for r in rows:
            cat_sizes.setdefault(r["category"].lower(), set()).add(r["size"] != "")
        self.sized = {c: True in v for c, v in cat_sizes.items()}
        numeric = {}
        for r in rows:
            if r["size"].isdigit():
                numeric[r["category"].lower()] = True
        self.numeric_size_categories = set(numeric)
        self.brand_multi = {tuple(b.split()): b for b in self.brands if " " in b}
        self.brand_single = {b: b for b in self.brands if " " not in b}
        self.brand_heads = {k[0] for k in self.brand_multi}
        self.cat_single = {k: v for k, v in CATEGORY_SINGLE.items() if v in self.categories}
        for c in self.categories:
            self.cat_single.setdefault(c, c)
        self.cat_phrases = {k: v for k, v in CATEGORY_PHRASES.items() if v is None or v in self.categories}
        self.family_phrases = {k: tuple(c for c in v if c in self.categories) for k, v in FAMILY_PHRASES.items()}
        self.colour_map = {c: c for c in self.colours}
        self.colour_map.update({k: v for k, v in COLOUR_SYN.items() if v in self.colours})
        self.brand_display = {}
        for r in rows:
            self.brand_display[r["brand"].lower()] = r["brand"]
        self.cat_display = {c: c for c in self.categories}
        self.stop_extra = set(CORRECTION_CUES) | set(NUMBER_WORDS) | SIZE_CUES | PRICE_CUES_BEFORE | PRICE_AFTER


def parse_number(tokens):
    total, cur, seen, half = 0.0, 0.0, False, False
    for t in tokens:
        if t in JOINERS:
            continue
        if t in SAADHE:
            half = True
            continue
        if t in ONES:
            v = ONES[t]
            if half:
                v += 0.5
                half = False
            cur += v
            seen = True
        elif t in TENS:
            cur += TENS[t]
            seen = True
        elif t in HUNDRED:
            cur = (cur or 1) * 100
            seen = True
        elif t in THOUSAND:
            total += (cur or 1) * 1000
            cur = 0
            seen = True
        else:
            return None
    if not seen:
        return None
    return int(round(total + cur))


def numeric_value_float(tok):
    t = re.sub(r"/-?$", "", tok.replace("₹", "").replace(",", ""))
    m = re.fullmatch(r"(\d+(?:\.\d+)?)", t)
    return float(m.group(1)) if m else None


def numeric_value(tok):
    t = tok.replace("₹", "").replace(",", "")
    t = re.sub(r"/-?$", "", t)
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(k?)", t)
    if not m:
        return None
    v = float(m.group(1))
    if m.group(2):
        v *= 1000
    return int(round(v))


CAP_BUDGET_PREV = BUDGET_WORDS | {"max", "maximum", "upper", "limit", "hard", "cost", "spend"}
CAP_LINKERS = {"at", "of", "to", "is", "on", "around", "about", "upto"}


def _amountish(tok):
    """An amount of money: 1600, 1,600, 1.6k, a rupee sign, or a spoken number ("hundred", "twenty")."""
    if not tok:
        return False
    v = numeric_value(tok)
    return (v is not None and v >= 100) or tok in NUMBER_WORDS


def _is_budget_cap(low, i, has_other_cat):
    """Is this "cap" a ceiling on the price ("cap at 1600", "1600 cap", "price cap") and not a hat?

    A hat is the default ("black cap", "white Pacevo cap under 400"). It is a ceiling when it follows a
    budget word, or when the request is clearly about something else (a jacket, shoes) and the word sits
    next to an amount."""
    prev = low[i - 1] if i > 0 else ""
    nxt = low[i + 1] if i + 1 < len(low) else ""
    nxt2 = low[i + 2] if i + 2 < len(low) else ""
    if prev in CAP_BUDGET_PREV:
        return True
    if nxt == "on" and nxt2 in BUDGET_WORDS:
        return True
    if not has_other_cat:
        return False
    return _amountish(prev) or _amountish(nxt) or (nxt in CAP_LINKERS and _amountish(nxt2))


class State:
    def __init__(self):
        self.category = None
        self.category_options = []
        self.soft_options = False
        self.cat_end = None
        self.colour = None
        self.brand = None
        self.size = None
        self.max_price = None
        self.min_price = None
        self.pending = False
        self.pending_why = None
        self.pending_slot = None
        self.touched = {}
        self.cue_seen = False
        self.last_set = None
        self.excluded = {}
        self.conflict = False
        self.unknown_brand = []
        self.covered = set()

    def filters(self):
        f = {}
        if self.category:
            f["category"] = self.category
        if self.colour:
            f["colour"] = self.colour
        if self.brand:
            f["brand"] = self.brand
        if self.size:
            f["size"] = self.size
        if self.max_price:
            f["max_price"] = self.max_price
        if self.min_price:
            f["min_price"] = self.min_price
        return f

    def key(self):
        return tuple(sorted(self.filters().items())) + (("category_any", tuple(sorted(self.category_options))),)




def parse(words, lex):
    raw, src = _expand(list(words), lex)
    toks = [_clean(w) for w in raw]
    low = [t.lower() for t in toks]
    st = State()
    n = len(toks)
    i = 0

    def setv(slot, value, idx):
        if value is None:
            return
        old = getattr(st, slot)
        if old is not None and old != value:
            st.touched[slot] = st.touched.get(slot, 0) + 1
        setattr(st, slot, value)
        st.last_set = (slot, idx)

    def span_number(j):
        k = j
        while k < n and (low[k] in NUMBER_WORDS or (low[k] in JOINERS and k + 1 < n and low[k + 1] in NUMBER_WORDS
                                                    and k > j and not between)):
            k += 1
            if raw[k - 1].rstrip()[-1:] in ".,;":
                break
        if k == j:
            return None, j
        v = parse_number([t for t in low[j:k]])
        return v, k

    def negated(idx):
        j = idx - 1
        while j >= 0 and low[j] in NEG_FILLERS:
            j -= 1
        if j < 0:
            return False
        if low[j] == "but":
            return j > 0 and low[j - 1] in BUT_LEADS and raw[j].rstrip()[-1:] not in ".,;"
        if (low[j] == "than" and j > 0 and low[j - 1] == "other") or                 (low[j] == "from" and j > 0 and low[j - 1] == "apart") or low[j] == "besides":
            return raw[j].rstrip()[-1:] not in ".,;"
        if (low[j] == "than" and j > 0 and low[j - 1] == "rather") or \
                low[j] == "instead":
            return raw[j].rstrip()[-1:] not in ".,;"
        if low[j] not in NEGATORS:
            return False
        return raw[j].rstrip()[-1:] not in ".,;"

    def put(slot, value, idx):
        if value is not None and negated(idx):
            st.excluded.setdefault(slot, set()).add(value)
        else:
            setv(slot, value, idx)

    def put_category(value, start, end):
        if value is None:
            return
        if negated(start):
            st.excluded.setdefault("category", set()).add(value)
            return
        before = st.category_options or ([st.category] if st.category else [])
        joined = (before and st.cat_end is not None and start > st.cat_end + 1
                  and all(low[k] in UNION_WORDS for k in range(st.cat_end + 1, start)))
        if joined and value not in before:
            st.soft_options = False
            st.category_options = list(before) + [value]
            st.category = None
            st.last_set = ("category", start)
        elif joined:
            pass
        else:
            if st.category_options:
                st.touched["category"] = st.touched.get("category", 0) + 1
            st.category_options = []
            st.soft_options = False
            setv("category", value, start)
        st.cat_end = end

    has_other_cat = any(
        (low[k] in lex.cat_single and lex.cat_single[low[k]] != "caps")
        or (k + 1 < n and (low[k], low[k + 1]) in lex.cat_phrases
            and lex.cat_phrases[(low[k], low[k + 1])] not in (None, "caps"))
        for k in range(n)
    )
    between = False
    prev_i = 0
    while i < n:
        if i - prev_i > 1:
            st.covered.update(range(prev_i + 1, i))
        prev_i = i
        t = low[i]
        orig = toks[i]
        if not t:
            i += 1
            continue
        if t in CORRECTION_CUES:
            st.cue_seen = True
        if t == "between":
            between = True

        if i + 1 < n and (t, low[i + 1]) in lex.brand_multi:
            put("brand", lex.brand_display[lex.brand_multi[(t, low[i + 1])]], i)
            i += 2
            continue
        if i + 1 < n and t not in lex.brand_single and len(t) >= 4:
            hit = next((b for (head, tail), b in lex.brand_multi.items()
                        if low[i + 1] == tail and t[0] == head[0] and _osa(t, head, 1) is not None), None)
            if hit:
                put("brand", lex.brand_display[hit], i)
                i += 2
                continue
        if t in lex.brand_single:
            put("brand", lex.brand_display[t], i)
            i += 1
            continue

        if (i + 1 < n and (t, low[i + 1]) in lex.family_phrases and not st.category and not st.category_options
                and len(lex.family_phrases[(t, low[i + 1])]) > 1 and not negated(i)):
            st.category_options, st.soft_options, st.cat_end = list(lex.family_phrases[(t, low[i + 1])]), True, i + 1
            st.last_set = ("category", i)
            i += 2
            continue
        if i + 1 < n and (t, low[i + 1]) in lex.cat_phrases:
            v = lex.cat_phrases[(t, low[i + 1])]
            if v:
                put_category(v, i, i + 1)
                i += 2
                continue
            i += 2
            continue
        if t in ("capped", "capping") or (t in ("cap", "caps") and _is_budget_cap(low, i, has_other_cat)):
            # a ceiling on the price ("capped at 1600", "cap of 1600", "1600 cap"), not a hat
            i += 1
            continue
        if t in AMBIGUOUS_OPTIONS and not st.category and not st.category_options and not negated(i):
            opts = [c for c in AMBIGUOUS_OPTIONS[t] if c in lex.categories]
            if len(opts) > 1:
                st.category_options, st.soft_options, st.cat_end = opts, True, i
                st.last_set = ("category", i)
                i += 1
                continue
        if t in lex.cat_single and not (t == "bag" and i + 1 < n and low[i + 1] in ("pack", "packs")):
            put_category(lex.cat_single[t], i, i)
            i += 1
            continue
        if t == "bag":
            put_category("backpacks", i, i)
            i += 1
            continue

        if t in lex.colour_map:
            put("colour", lex.colour_map[t], i)
            if t in EXTENDERS and i + 1 < n and low[i + 1] in EXTENDERS[t]:
                i += 2
            else:
                i += 1
            continue

        if t == "extra" and i + 1 < n:
            nxt = low[i + 1]
            if nxt in ("small", "large"):
                put("size", "XS" if nxt == "small" else "XL", i)
                i += 2
                continue
            if nxt == "extra" and i + 2 < n and low[i + 2] == "large":
                put("size", "XXL", i)
                i += 3
                continue
        if t in ("double", "triple") and i + 2 < n and low[i + 1] == "extra" and low[i + 2] in ("large", "l"):
            put("size", "XXL" if t == "double" else "XXXL", i)
            i += 3
            continue
        if t == "double" and i + 1 < n and low[i + 1] in ("xl", "x"):
            put("size", "XXL", i)
            i += 2
            continue
        if t in ("triple",) and i + 1 < n and low[i + 1] == "xl":
            put("size", "XXXL", i)
            i += 2
            continue
        if t in SIZE_WORDS and (orig.isupper() or len(t) > 1 or (i > 0 and low[i - 1] in SIZE_CUES)
                                or (i + 1 < n and low[i + 1] in SIZE_CUES)
                                or (len(t) == 1 and i > 0 and low[i - 1] == "in")):
            if t in ("s", "m", "l") and not (orig.isupper() or (i > 0 and low[i - 1] in SIZE_CUES)
                                               or (i + 1 < n and low[i + 1] in SIZE_CUES)
                                               or (i > 0 and low[i - 1] == "in" and st.size is None
                                                   and (i + 1 >= n or low[i + 1] not in lex.colour_map))):
                i += 1
                continue
            if t in ("small", "medium", "large") and i > 0 and low[i - 1] == "extra":
                i += 1
                continue
            put("size", SIZE_WORDS[t], i)
            i += 1
            continue

        is_digit = numeric_value(t) is not None
        is_word = t in NUMBER_WORDS and t not in ("no",)
        if is_digit or is_word:
            if is_digit:
                val, j = numeric_value(t), i + 1
                base = numeric_value_float(t)
                if base is not None and base < 1000 and j < n and "k" not in t:
                    if low[j] == "k":
                        val, j = int(round(base * 1000)), j + 1
                    elif low[j] in THOUSAND:
                        val, j = int(round(base * 1000)), j + 1
                        while j + 1 < n and numeric_value(low[j]) is not None and low[j + 1] in HUNDRED:
                            val += numeric_value(low[j]) * 100
                            j += 2
                    elif low[j] in HUNDRED and base < 10:
                        val, j = int(round(base * 100)), j + 1
            else:
                val, j = span_number(i)
                if val is None:
                    i += 1
                    continue
            prev = low[i - 1] if i > 0 else ""
            prev2 = low[i - 2] if i > 1 else ""
            nxt = low[j] if j < n else ""
            nxt2 = low[j + 1] if j + 1 < n else ""
            raw_tok = raw[i]
            if nxt in NON_PRICE_UNITS or (nxt == "year" or nxt2 == "old" and nxt in ("year", "years")):
                i = j
                continue
            price_before = prev in PRICE_CUES_BEFORE or prev2 in PRICE_CUES_BEFORE or prev.endswith("₹") \
                or prev in ("than", "to", "for") and prev2 in ("less", "more", "up", "under", "within", "only") \
                or raw_tok.startswith("₹")
            if prev in ("than", "to") and prev2 in ("more", "less", "up"):
                price_before = True
            price_after = nxt in PRICE_AFTER or (nxt == "se" and nxt2 in ("kam", "neeche")) \
                or (nxt == "ke" and nxt2 == "andar") or (nxt in ("rupees", "rupaye", "rs"))
            size_before = prev in SIZE_CUES
            size_after = nxt in ("size", "waist", "uk", "number")
            if is_digit and val >= 100:
                price = True
            elif is_digit and val < 100 and (price_before or price_after) and not (size_before or size_after):
                price = True
            elif is_word and val is not None and val >= 100:
                price = True
            else:
                price = False
            min_ctx = (prev in MIN_CUES and prev2 not in NEGATORS and prev2 != "no") or (prev == "least" and prev2 == "at") \
                or (prev == "than" and prev2 == "more" and (i < 3 or low[i - 3] not in ("not", "no")))
            if prev == "than" and prev2 == "less" and i > 2 and low[i - 3] in ("not", "no"):
                min_ctx = True
            if between and st.min_price is None and (price_before or prev == "between" or val >= 100):
                min_ctx = True
            if prev == "from" and nxt == "to" and (is_digit or is_word):
                min_ctx = True
                price = True
            if price and (min_ctx or (st.max_price is None and st.min_price is not None and prev in ("and", "to"))):
                if min_ctx:
                    setv("min_price", val, i)
                else:
                    setv("max_price", val, i)
                i = j
                continue
            if price and (price_before or price_after or val >= 100):
                setv("max_price", val, i)
                if j >= n and is_word and low[j - 1] not in HUNDRED:
                    st.pending = True
                    st.pending_why = "number-extending"
                i = j
                continue
            if is_word and val is not None and val < 100 and price_before and j >= n:
                st.pending = True
                st.pending_why = "number-extending"
            recent_cue = any(low[q] in CORRECTION_CUES for q in range(max(0, i - 3), i))
            follows_size = st.last_set is not None and st.last_set[0] == "size" and st.last_set[1] >= i - 2
            bare_fix = ((recent_cue or follows_size) and st.size is not None and str(val) in lex.sizes
                        and not (price_before or price_after))
            bare_size = ((is_digit or is_word) and not price and val < 100 and str(val) in lex.sizes and st.size is None
                         and not (price_before or price_after) and st.category in lex.numeric_size_categories)
            if size_before or size_after or bare_fix or bare_size:
                if str(val) in lex.sizes:
                    put("size", str(val), i)
                    if is_word and j >= n and val % 10 == 0 and 20 <= val < 100:
                        st.pending = True                       # "thirty" may still become "thirty two"
                        st.pending_why = "number-extending"
                i = j
                continue
            i = j
            continue
        if len(t) >= 3 and t.isalpha() and t not in STOP_FUZZY:
            m = _fuzzy(t, lex)
            if m:
                slot, value = m
                if slot == "category":
                    put_category(value, i, i)
                else:
                    setv(slot, value, i)
                i += 1
                continue
        i += 1

    if n - prev_i > 1:
        st.covered.update(range(prev_i + 1, n))
    for slot, values in st.excluded.items():
        if getattr(st, slot) in values:
            st.conflict = True
    if st.category_options:
        keep = [c for c in st.category_options if c not in st.excluded.get("category", ())]
        st.category_options = keep if len(keep) > 1 else []
        if len(keep) == 1:
            st.category = keep[0]
    for k in range(1, n):
        tok = toks[k]
        if not tok or not tok[0].isupper() or len(tok) < 3 or tok.isupper() or not tok.isalpha():
            continue
        marker = low[k - 1] in ("by", "from") or (k + 1 < n and low[k + 1] in ("brand", "ka"))
        if not marker:
            continue
        w = low[k]
        known = (w in lex.brand_single or w in lex.brand_heads or w in lex.colour_map or w in lex.cat_single
                 or (low[k - 1], w) in lex.brand_multi or w in NUMBER_WORDS or w in STOP_FUZZY)
        if not known:
            fz = _fuzzy(w, lex)
            known = fz is not None
        if not known:
            st.unknown_brand.append(tok)
    last = low[-1] if low else ""
    if last in UNION_PENDING and (st.category or st.category_options):
        st.pending = True
        st.pending_why = "awaiting-value"
    if last in CATEGORY_HEADS and last not in lex.cat_single:
        st.pending = True
        st.pending_why = "category-head"
    if last in lex.brand_heads:
        st.pending = True
        st.pending_why = "brand-head"
    if last in ("extra", "double", "triple"):
        st.pending = True
        st.pending_why = "size-head"
    if last in ("size", "uk", "waist", "number", "budget", "under", "below", "within", "max", "upto", "than"):
        st.pending = True
        st.pending_why = "awaiting-value"
    if last in ("saadhe", "sadhe", "sade"):
        st.pending = True
        st.pending_why = "number-extending"
    if last in ("running", "jogging", "casual") or (last == "t"):
        st.pending = True
    if st.last_set:
        st.last_set = (st.last_set[0], src[st.last_set[1]] if st.last_set[1] < len(src) else st.last_set[1])
    by_orig = {}
    for k, o in enumerate(src):
        by_orig.setdefault(o, []).append(k)
    st.covered = {o for o, ks in by_orig.items() if all(k in st.covered for k in ks)}
    if st.pending:
        why, ls = st.pending_why, (st.last_set[0] if st.last_set else None)
        if last in ("size", "uk", "waist", "number") or why == "size-head":
            st.pending_slot = "size"
        elif why == "number-extending" or last in ("budget", "under", "below", "within", "max", "upto", "than"):
            st.pending_slot = ls if ls in ("max_price", "min_price") else "max_price"
        elif why == "brand-head":
            st.pending_slot = "brand"
    return st
