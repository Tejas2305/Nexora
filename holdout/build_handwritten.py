import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SPEC_DIR = HERE / "handwritten_spec"
OUT = HERE / "data" / "handwritten.jsonl"
RECIPES = HERE / "handwritten_recipes.txt"
MARK = re.compile(r"\[([a-z]!?)=([^\]]+)\]")
TAGS = {"C": "correction", "L": "late_constraint", "H": "code_mixed"}
SLOT = {"c": "category", "o": "colour", "b": "brand", "s": "size", "p": "max_price"}

CATW = {"running shoes": ["running shoes", "runners", "jogging shoes", "running shoe"], "sneakers": ["sneakers", "kicks", "sneaker"],
        "sandals": ["sandals", "slides", "floaters", "sandal"], "t-shirts": ["t-shirt", "t shirt", "tshirt", "tee", "tees", "t-shirts", "tshirts"],
        "shirts": ["shirt", "shirts"], "hoodies": ["hoodie", "hoodies", "hooded sweatshirt"], "jeans": ["jeans", "denims", "denim"],
        "track pants": ["track pants", "joggers", "trackpants", "track pant", "trackies"], "kurtas": ["kurta", "kurtas", "kurti"],
        "dresses": ["dress", "dresses"], "jackets": ["jacket", "jackets"], "backpacks": ["backpack", "rucksack", "backpacks", "bag"],
        "caps": ["cap", "caps"], "headphones": ["headphones", "headset", "headphone"], "watches": ["watch", "wrist watch", "watches"],
        "wallets": ["wallet", "wallets"]}
COLW = {"grey": ["grey", "gray"], "gold": ["gold", "golden"], "black": ["black", "kaala", "kaale", "kala"], "white": ["white", "safed"],
        "red": ["red", "laal", "lal"], "blue": ["blue", "neela", "neeli", "nila"], "green": ["green", "hara", "hare"],
        "yellow": ["yellow", "peela", "peeli"], "pink": ["pink", "gulabi"], "brown": ["brown", "bhura", "bhoora"],
        "navy": ["navy"], "olive": ["olive"], "maroon": ["maroon"], "beige": ["beige"], "tan": ["tan"], "silver": ["silver"]}
SIZEW = {"XS": ["xs", "extra small"], "S": ["s", "small"], "M": ["m", "medium"], "L": ["l", "large"], "XL": ["xl", "extra large"],
         "XXL": ["xxl", "2xl", "double xl", "extra extra large", "xxl"],
         "6": ["six"], "7": ["seven"], "8": ["eight"], "9": ["nine"], "10": ["ten"], "11": ["eleven"]}
EN = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen",
      "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = {20: "twenty", 30: "thirty", 40: "forty", 50: "fifty", 60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety"}
HI = ["", "ek", "do", "teen", "chaar", "paanch", "chhe", "saat", "aath", "nau", "das", "gyarah", "barah", "terah", "chaudah", "pandrah",
      "solah", "satrah", "atthara", "unnis"]


def en_num(n):
    if n < 20:
        return EN[n]
    t, r = divmod(n, 10)
    return TENS[t * 10] + (" " + EN[r] if r else "")


def price_phrases(v):
    out = []
    if v % 1000 == 0:
        out += [f"{en_num(v // 1000)} thousand", f"{HI[v // 1000]} hazaar", f"{v // 1000}k"]
        if v == 1000:
            out.append("one thousand")
    if v % 100 == 0 and v < 10000:
        out.append(f"{en_num(v // 100)} hundred")
        if v < 1000 or v < 2000:
            out.append(f"{HI[v // 100]} sau")
    if v % 500 == 0 and v % 1000:
        h = (v - 500) // 1000
        out += [f"saadhe {HI[h]} hazaar", f"{v / 1000:g}k"]
        if v == 1500:
            out.append("dedh hazaar")
        if v == 2500:
            out.append("dhai hazaar")
    if v % 100 == 0 and v % 1000:
        out.append(f"{v / 1000:g}k")
    if v % 50 == 0 and v % 100:
        out += [f"{HI[v // 100]} sau pachaas", f"{en_num(v // 100)} hundred fifty"]
    return out


def load_catalogue():
    with open(ROOT / "catalogue.csv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["price"] = int(float(r["price"]))
    return rows


def matches(rows, f):
    return [r["product_id"] for r in rows if
            f.get("category") in (None, r["category"]) and f.get("colour") in (None, r["colour"]) and
            f.get("brand") in (None, r["brand"]) and f.get("size") in (None, r["size"]) and
            (f.get("max_price") is None or r["price"] <= f["max_price"])]


def strip(text):
    spans = []
    out, last, pos = [], 0, 0
    for m in MARK.finditer(text):
        out.append(text[last:m.start()])
        pos += m.start() - last
        key, value = m.group(1), m.group(2)
        out.append(value)
        spans.append((key.rstrip("!"), pos, pos + len(value)))
        pos += len(value)
        last = m.end()
    out.append(text[last:])
    return "".join(out), spans


def norm_tok(t):
    return re.sub(r"[^\w₹.]", "", t).strip(".").lower()


def find_last(text, phrases, whole=True):
    best = None
    low = text.lower()
    for ph in phrases:
        for m in re.finditer(r"(?<![\w])" + re.escape(ph.lower()) + r"(?![\w])", low):
            if best is None or m.end() > best[1]:
                best = (m.start(), m.end())
    return best


def price_spans(text):
    spans = []
    for m in re.finditer(r"\S+", text):
        t = m.group(0).lower().strip("?!,;:").replace("₹", "").replace("rs.", "").replace("rs", "").replace(",", "").strip(".")
        mult = 1
        if t.endswith("k"):
            t, mult = t[:-1], 1000
        try:
            val = float(t) * mult
        except ValueError:
            continue
        if val >= 300:
            spans.append((int(round(val)), m.end()))
    return spans


def locate(text, name, value):
    if name == "category":
        return find_last(text, CATW[value])
    if name == "colour":
        return find_last(text, COLW[value])
    if name == "brand":
        return find_last(text, [value])
    if name == "size":
        forms = [value.lower(), f"size {value}".lower()] + SIZEW.get(value, [])
        low = text.lower()
        best = None
        for ph in forms:
            for m in re.finditer(r"(?<![\w.])" + re.escape(ph) + r"(?![\w])", low):
                if ph.startswith("size "):
                    continue
                if best is None or m.end() > best[1]:
                    best = (m.start(), m.end())
        return best
    if name == "max_price":
        best = None
        for val, end in price_spans(text):
            if val == value and (best is None or end > best[1]):
                best = (end - 1, end)
        for ph in price_phrases(value):
            r = find_last(text, [ph])
            if r and (best is None or r[1] > best[1]):
                best = r
        return best


def other_mentions(text, name, value, end):
    if name == "colour":
        return any((r := find_last(text, ws)) and c != value and r[1] > 0 for c, ws in COLW.items())
    if name == "brand":
        return False
    return False


def any_outside(text, phrases, loc):
    low = text.lower()
    for ph in phrases:
        for m in re.finditer(r"(?<![\w])" + re.escape(ph.lower()) + r"(?![\w])", low):
            if not (loc and loc[0] <= m.start() and m.end() <= loc[1]):
                return True
    return False


def corrected_end(text, name, value, spans_end, brands, loc=None):
    low = text.lower()
    if name == "colour":
        others = [w for c, ws in COLW.items() if c != value for w in ws]
        return any_outside(text, others, loc)
    if name == "brand":
        others = [b for b in brands if b.lower() != value.lower()]
        return any_outside(text, others, loc)
    if name == "size":
        others = [w for c, ws in SIZEW.items() if c != value for w in ws] + [str(x) for x in (6, 7, 8, 9, 10, 11, 28, 30, 32, 34, 36) if str(x) != value]
        return any_outside(text, others, loc)
    if name == "max_price":
        return len({v for v, _ in price_spans(text)}) > 1
    return False


def build(idx, flags, raw, recipe, rows, brands):
    text, explicit = strip(raw)
    norm = re.sub(r"(?i)navy blue", lambda m: m.group(0)[:4] + " " * 5, text)
    norm = re.sub(r"(?i)olive green", lambda m: m.group(0)[:5] + " " * 6, norm)
    tokens = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
    words = text.split()
    filters = {"category": None, "colour": None, "size": None, "brand": None, "max_price": None}
    for k, v in recipe.items():
        name = SLOT[k]
        filters[name] = int(v) if name == "max_price" else v
    target = matches(rows, filters)
    if len(target) != 1:
        raise ValueError(f"{idx}: {len(target)} matches for {filters}")
    ends = {}
    forced = 0
    for name, value in filters.items():
        if value is None:
            continue
        loc = locate(norm, name, value)
        if loc is None:
            raise ValueError(f"{idx}: cannot locate {name}={value} in: {text}")
        end = next(i for i, (a, b) in enumerate(tokens) if a <= loc[1] - 1 < b) + 1
        ends[name] = end
        if corrected_end(norm, name, value, end, brands, loc):
            forced = max(forced, end)
    earliest = len(words)
    for k in range(1, len(words) + 1):
        partial = {n: (filters[n] if ends.get(n, 10 ** 9) <= k else None) for n in filters}
        if matches(rows, partial) == target and k >= forced:
            earliest = k
            break
    tags = sorted({TAGS[c] for c in flags if c in TAGS})
    if forced and "correction" not in tags and "C" not in flags:
        raise ValueError(f"{idx}: slot mentioned twice but not flagged C: {text}")
    return {"id": f"hw-{idx:04d}", "text": text, "words": words, "filters": filters, "target": target[0],
            "earliest": earliest, "tags": tags, "source": "handwritten"}


def load_recipes(path):
    out = {}
    for line in open(path, encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        out[int(parts[0])] = dict(p.split("=", 1) for p in parts[2].split(" ") if "=" in p) if " " not in parts[2].replace("Kesar Loom", "Kesar_Loom") else {k: v.replace("_", " ") for k, v in (p.split("=", 1) for p in parts[2].replace("Kesar Loom", "Kesar_Loom").replace("running shoes", "running_shoes").replace("track pants", "track_pants").split(" ")) }
    return out


def main():
    rows = load_catalogue()
    brands = sorted({r["brand"] for r in rows})
    recipes = load_recipes(sys.argv[1] if len(sys.argv) > 1 else RECIPES)
    for r in recipes.values():
        for k in r:
            r[k] = r[k].replace("_", " ")
    out, errors = [], []
    for path in sorted(SPEC_DIR.glob("*.tsv")):
        for raw in open(path, encoding="utf-8"):
            if not raw.strip():
                continue
            idx, flags, line = raw.rstrip("\n").split("\t", 2)
            try:
                out.append(build(int(idx), flags, line, recipes[int(idx)], rows, brands))
            except (ValueError, StopIteration, KeyError) as exc:
                errors.append(f"{idx}: {exc!r}" if not isinstance(exc, ValueError) else str(exc))
    out.sort(key=lambda r: r["id"])
    with open(OUT, "w", encoding="utf-8") as fh:
        for r in out:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"built {len(out)} requests, {len(errors)} errors")
    for e in errors:
        print(e)


if __name__ == "__main__":
    main()
