import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen

SEED = 8100
PER_KIND = 20

OPENERS = ["could you locate", "my friend wants", "I am hunting for", "pull up", "gimme", "interested in"]
TAILS = ["", "", "", "no hurry", "thank you", "for the weekend", "dhanyavaad"]

KNOWN_CUES = ["actually,", "wait,", "scratch that,", "nahi yaar,", "make that", "sorry,", "no no,", "I mean"]
NOVEL_CUES = ["strike that from the record,", "take two,", "let me redo that part,", "heh wrong one, try", "cancel that, go with",
              "update:", "revision:", "alright new pick,", "swap it out for", "oh bother,", "backspace,", "I misspoke,",
              "the other one,", "lemme rephrase:", "nvm,"]
HINGLISH_CUES = ["arre nahi yaar,", "mera matlab,", "sorry bhai,", "naa naa,", "ulta, ", "haan woh nahi,", "ek second,", "rehne do,"]

CORRECTABLE = ["colour", "brand", "size", "max_price"]


def other_value(g, slot, product, price):
    r = g.r
    if slot == "colour":
        pool = sorted({p["colour"] for p in gen.CAT if p["category"] == product["category"] and p["colour"] != product["colour"]})
        return r.choice(pool), None
    if slot == "brand":
        pool = sorted({p["brand"] for p in gen.CAT if p["category"] == product["category"] and p["brand"] != product["brand"]})
        return r.choice(pool), None
    if slot == "size":
        pool = sorted({p["size"] for p in gen.CAT if p["category"] == product["category"] and p["size"] and p["size"] != product["size"]})
        return (r.choice(pool) if pool else None), None
    options = [x for x in (700, 1000, 1500, 2000, 3000, 4000, 5000, 6000) if x != price]
    return r.choice(options), None


def phrase(g, slot, value, product):
    if slot == "colour":
        return g.col_phrase(value)
    if slot == "brand":
        return g.brand_phrase(value)
    if slot == "size":
        return g.size_phrase(value, product["category"])
    return g.price_phrase(value)


def final_constraints(product, price):
    c = {"category": product["category"], "colour": product["colour"], "brand": product["brand"]}
    if product["size"]:
        c["size"] = product["size"]
    c["max_price"] = price
    return c


def build(g, kind, index):
    r = g.r
    product = g.pick()
    price = g.roundup(product)
    if price not in gen.NUMWORDS and price % 500:
        return None
    slots = g.base_slots(product, price)
    final = final_constraints(product, price)
    sat = gen.satisfying(final)
    if len(sat) != 1:
        return None
    options = [s for s in CORRECTABLE if s in final]
    slot = r.choice(options)
    truth = final[slot]
    wrong1, _ = other_value(g, slot, product, price)
    if wrong1 is None:
        return None
    wrong2, _ = other_value(g, slot, product, price)
    if wrong2 is None or wrong2 == wrong1:
        wrong2 = wrong1
    true_phrase = phrase(g, slot, truth, product)
    wrong_phrase = phrase(g, slot, wrong1, product)
    middle_phrase = phrase(g, slot, wrong2, product)
    parts = dict(slots)
    if kind == "known_cue_new_structure":
        cue = r.choice(KNOWN_CUES)
        parts[slot] = f"{wrong_phrase} {cue} hmm {true_phrase}"
    elif kind == "novel_cue":
        cue = r.choice(NOVEL_CUES)
        parts[slot] = f"{wrong_phrase}, {cue} {true_phrase}"
    elif kind == "no_cue_reversal":
        parts[slot] = f"{wrong_phrase} {true_phrase}"
    elif kind == "correction_of_correction":
        if wrong2 == wrong1:
            return None
        c1, c2 = r.sample(NOVEL_CUES + KNOWN_CUES, 2)
        parts[slot] = f"{wrong_phrase}, {c1} {middle_phrase}, {c2} {true_phrase}"
    elif kind == "negation_replace":
        if slot in ("colour", "brand"):
            parts[slot] = f"{wrong_phrase}, not {wrong1} {true_phrase}" if r.random() < 0.5 else f"{wrong_phrase} no not {wrong1}, {true_phrase}"
        else:
            cue = r.choice(NOVEL_CUES)
            parts[slot] = f"{wrong_phrase}, {cue} {true_phrase}"
    elif kind == "hinglish_correction":
        cue = r.choice(HINGLISH_CUES)
        parts[slot] = f"{wrong_phrase}, {cue} {true_phrase}"
    else:
        return None
    order = list(parts)
    r.shuffle(order)
    if r.random() < 0.4:
        order.remove(slot)
        order.append(slot)
    text = r.choice(OPENERS) + " " + " ".join(parts[k] for k in order)
    tail = r.choice(TAILS)
    if tail:
        text += " " + tail
    words = text.split()
    edit_start = next((i for i, w in enumerate(words) if w.strip(",.:").lower() in
                       {c.split()[0].strip(",.:").lower() for c in KNOWN_CUES + NOVEL_CUES + HINGLISH_CUES} or w.lower() == "not"), None)
    rec = gen.record(f"adv-{kind}-{index}", kind, text, final, SEED, edit_start=edit_start)
    rec["corrected_slot"] = slot
    return rec


def main():
    kinds = ["known_cue_new_structure", "novel_cue", "no_cue_reversal", "correction_of_correction", "negation_replace",
             "hinglish_correction"]
    rows = []
    for ki, kind in enumerate(kinds):
        g = gen.G(SEED + ki)
        guard = 0
        mine = []
        while len(mine) < PER_KIND and guard < PER_KIND * 200:
            guard += 1
            rec = build(g, kind, len(mine))
            if rec:
                mine.append(rec)
        rows += mine
    with open(HERE / "data" / "adversarial.jsonl", "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")
    print(len(rows), "requests,", len(kinds), "kinds")


if __name__ == "__main__":
    main()
