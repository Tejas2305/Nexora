"""Format-variation battery: (text, expected filters). python stress/formats.py"""
import sys
sys.path.insert(0, ".")
from nexora.nlu import Lexicon, parse
lex = Lexicon()
P = lambda v, **k: dict(max_price=v, **k)
CASES = []
for txt, v in [("Rs.2500", 2500), ("rs2500", 2500), ("2500rs", 2500), ("2500/-", 2500), ("INR 2500", 2500), ("inr2500", 2500),
               ("₹ 2500", 2500), ("₹2,500/-", 2500), ("2.5k", 2500), ("2.5 k", 2500), ("2500 rupees", 2500), ("2500 rs.", 2500),
               ("2,500 INR", 2500), ("Rs 2,500 only", 2500), ("2k", 2000), ("2 k", 2000), ("twenty five hundred", 2500),
               ("2500 rupaye", 2500), ("Rs. 2500/- or less", 2500), ("rupees 2500", 2500), ("rupees two thousand", 2000),
               ("two and a half thousand", 2500), ("2 thousand", 2000), ("2 thousand 5 hundred", 2500)]:
    CASES.append((f"black sneakers under {txt}", dict(category="sneakers", colour="black", max_price=v)))
for txt, v in [("Rs.1999 max", 1999), ("max.1999", 1999), ("budget: 1999", 1999), ("budget - 1999", 1999), ("upto1999", 1999),
               ("up-to 1999", 1999), ("1999 and below", 1999), ("1999 or under", 1999), ("not exceeding 1999", 1999),
               ("no more than 1999", 1999), ("1999 max", 1999), ("price below 1999", 1999), ("i can spend 1999", 1999),
               ("for 1999 or less", 1999), ("cheaper than 1999", 1999), ("less than 2k", 2000), ("within 2k", 2000)]:
    CASES.append((f"red kurta {txt}", dict(category="kurtas", colour="red", max_price=v)))
for txt, s in [("size: 9", "9"), ("size-9", "9"), ("UK-9", "9"), ("UK9", "9"), ("sz 9", "9"), ("size9", "9"), ("9 UK", "9"),
               ("size no. 9", "9"), ("number 9", "9"), ("9 number", "9"), ("size nine", "9"), ("uk size 9", "9"),
               ("size eight and a half", None), ("in 9", "9"), ("9 size", "9")]:
    if s: CASES.append((f"black running shoes {txt}", dict(category="running shoes", colour="black", size=s)))
for txt, s in [("size: M", "M"), ("size-XL", "XL"), ("XL.", "XL"), ("xxl", "XXL"), ("size - small", "S"), ("sz L", "L"),
               ("extra-large", "XL"), ("x-large", "XL"), ("XXL size", "XXL"), ("size xs", "XS"), ("2XL", "XXL"), ("XXXL", "XXXL"),
               ("size is medium", "M"), ("medium size", "M"), ("in L", "L"), ("size: S.", "S")]:
    CASES.append((f"navy hoodie {txt}", dict(category="hoodies", colour="navy", size=s)))
for txt, c in [("navy-blue", "navy"), ("navy blue", "navy"), ("dark blue", None), ("off-white", None), ("light grey", "grey"),
               ("gray", "grey"), ("Black", "black"), ("BLACK", "black"), ("olive-green", "olive"), ("olive green", "olive"),
               ("maroon/red", None), ("charcoal", None), ("dark green", "green"), ("bottle green", "green")]:
    if c: CASES.append((f"{txt} shirt", dict(category="shirts", colour=c)))
for txt, b in [("Kesar-Loom", "Kesar Loom"), ("kesar loom", "Kesar Loom"), ("KESAR LOOM", "Kesar Loom"), ("Kesar", None),
               ("Loomsy's", "Loomsy"), ("urbanyx", "Urbanyx"), ("URBANYX", "Urbanyx"), ("by-Urbanyx", None), ("Urbanyx.", "Urbanyx"),
               ("Urbanyx,", "Urbanyx"), ("Urbanyx!", "Urbanyx")]:
    if b: CASES.append((f"{txt} black jacket", dict(category="jackets", colour="black", brand=b)))
for txt, c in [("sneakers", "sneakers"), ("sneaker", "sneakers"), ("T-Shirt", "t-shirts"), ("t shirts", "t-shirts"), ("tees", "t-shirts"),
               ("running-shoes", "running shoes"), ("running shoe", "running shoes"), ("track-pants", "track pants"),
               ("trackpants", "track pants"), ("kurti", "kurtas"), ("hoodies", "hoodies"), ("hoody", "hoodies"), ("sweatshirt", "hoodies"),
               ("rucksack", "backpacks"), ("back pack", "backpacks"), ("bagpack", "backpacks"), ("earphones", "headphones"),
               ("head phones", "headphones"), ("wrist watch", "watches"), ("smartwatch", "watches"), ("purse", "wallets"),
               ("chappals", "sandals"), ("flipflops", "sandals"), ("sports shoes", "running shoes"), ("joggers", "track pants"),
               ("denim jeans", "jeans"), ("blazer", None), ("tshirts", "t-shirts"), ("jersey", None)]:
    if c: CASES.append((f"black {txt}", dict(category=c, colour="black")))
bad = 0
for text, want in CASES:
    got = parse(text.split(), lex).filters()
    got.pop("min_price", None)
    if {k: str(v).lower() for k, v in got.items()} != {k: str(v).lower() for k, v in want.items()}:
        bad += 1
        print(f"FAIL  {text!r:55} got {got}  want {want}")
print(f"{len(CASES) - bad}/{len(CASES)} formats parsed correctly")
