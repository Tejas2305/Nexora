import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "holdout"))
import gen

SEED = {"E": 5100, "F1": 5200, "F2": 5300}


def alt_old(g, p, key, price):
    r = g.r
    if key == "colour":
        other = r.choice([c for c in ["red", "white", "black", "green", "blue", "grey"] if c != p["colour"]])
        return g.col_phrase(other)
    if key == "brand":
        return g.brand_phrase(r.choice([b for b in gen.BRANDS if b != p["brand"]]))
    if key == "size":
        alts = [s for s in sorted({q["size"] for q in gen.CAT if q["category"] == p["category"] and q["size"]}) if s != p["size"]]
        return g.size_phrase(r.choice(alts), p["category"]) if alts else None
    alt = r.choice([x for x in (500, 700, 800, 1000, 1500, 2000, 3000, 4000, 5000) if x != price])
    return g.price_phrase(alt)


FAMILIES = {
    "changed_mind": "{B}. Actually, I changed my mind, {N}.",
    "another_option": "{B}. Let's go with another option, {N}",
    "not_wanted": "{B}. That isn't what I wanted, I want {N}",
    "should_have_said": "{B}. I should have said {N}",
    "replace_requirement": "{B}. Replace that requirement with {N}",
    "forget_earlier": "{B}. Forget the earlier choice, {N}",
    "no_longer_applies": "{B}. The previous condition no longer applies, {N}",
    "embedded_in_sentence": "{B}, though thinking it over, the better fit for me would honestly be {N}, if that works",
    "no_trigger_words": "{B}. {N} is the one I need.",
    "multi_constraint": "{B}. Replace those with {N}",
    "hinglish_structure": "{H}",
    "after_polite_tail": "{B} thanks a lot. On reflection the right one is {N}",
}


def make_E(g, family, i):
    r = g.r
    while True:
        p = g.pick()
        price = g.roundup(p)
        slots = g.base_slots(p, price)
        c = g.tgt_constraints(p, price)
        pool = [k for k in ("colour", "brand", "size", "max_price") if k in slots]
        n_keys = 2 if family == "multi_constraint" else 1
        if len(pool) < n_keys:
            continue
        keys = r.sample(pool, n_keys)
        olds = [alt_old(g, p, k, price) for k in keys]
        if any(o is None for o in olds):
            continue
        news = [slots[k] for k in keys]
        others = [v for k, v in slots.items() if k not in keys]
        r.shuffle(others)
        parts = others + olds
        r.shuffle(parts)
        opener = r.choice(gen.OPEN)
        body = opener + " " + " ".join(parts)
        if family == "hinglish_structure":
            text = f"mujhe {' '.join(others)}, pehle {olds[0]} bola tha, lekin ab {news[0]} chahiye"
        elif family == "multi_constraint":
            text = FAMILIES[family].format(B=body, N=" and ".join(news))
        else:
            text = FAMILIES[family].format(B=body, N=news[0])
        rec = gen.record(f"e{i}-{family}", family, text, c, SEED["E"])
        return rec


def build_E(n_per=100):
    g = gen.G(SEED["E"])
    rows = []
    for fam in FAMILIES:
        for j in range(n_per):
            rows.append(make_E(g, fam, len(rows)))
    return rows


def build_ordinary(tag, n, unfamiliar):
    if unfamiliar:
        gen.OPEN = ["kindly find", "could you pull up", "i am after", "wanna grab", "help me get", "do you stock", "any luck with",
                    "would like", "be a dear and find"]
        gen.TAIL = ["", "", "whenever you get a chance", "just browsing really", "it is a surprise", "my budget is tight",
                    "do let me know", "kindly confirm stock", "for tonight's party", "mujhe jaldi chahiye", "bas yehi chahiye",
                    "any discount available", "cash on delivery", "deliver to Pune"]
    g = gen.G(SEED[tag])
    mix = [("plain", int(n * 0.7)), ("hinglish", int(n * 0.15)), ("late_category", n - int(n * 0.7) - int(n * 0.15))]
    rows = []
    for kind, cnt in mix:
        made, guard = 0, 0
        while made < cnt and guard < cnt * 60:
            guard += 1
            rec = gen.gen_kind(g, kind, len(rows), SEED[tag])
            if rec:
                rec["id"] = f"{tag}-{rec['id']}"
                rows.append(rec)
                made += 1
    return rows


def dump(rows, name):
    with open(HERE / name, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return len(rows)


if __name__ == "__main__":
    rows = build_E()
    print("E", dump(rows, "E_corrections.jsonl"))
    print("F1", dump(build_ordinary("F1", 600, False), "F1_ordinary.jsonl"))
    print("F2", dump(build_ordinary("F2", 600, True), "F2_ordinary_unfamiliar.jsonl"))
