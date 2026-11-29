import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import sweep as S

NAMES = ["dev", "A", "B", "C", "D", "ADV"]
CONFIGS = [
    ("default", {}),
    ("ambiguity_gate off", {"ambiguity_gate": False}),
    ("candidate_limit 200", {"candidate_limit": 200}),
    ("candidate_limit 50", {"candidate_limit": 50}),
    ("max_searches 3", {"max_searches": 3}),
    ("max_searches 10", {"max_searches": 10}),
    ("max_searches 1", {"max_searches": 1}),
    ("lag_words 0", {"lag_words": 0}),
    ("lag_words 2", {"lag_words": 2}),
    ("cue_hold_words 3", {"cue_hold_words": 3}),
    ("cue_hold_words 10", {"cue_hold_words": 10}),
    ("min_slots_to_search 1", {"min_slots_to_search": 1}),
    ("min_slots_to_search 3", {"min_slots_to_search": 3}),
    ("fast_slots none", {"fast_slots": ()}),
    ("fast_slots price only", {"fast_slots": ("max_price",)}),
    ("search_mode progressive", {"search_mode": "progressive"}),
]


def main():
    data = {n: S.load_set(n) for n in NAMES}
    base = None
    lines = ["| setting | " + " | ".join(NAMES) + " | changes the result |", "|---|" + "---|" * (len(NAMES) + 1)]
    for label, ov in CONFIGS:
        row = {n: S.measure(data[n], ov, n in ("A", "B")) for n in NAMES}
        key = {n: (row[n]["wrong"], row[n]["commits"], round(row[n]["score"], 3)) for n in NAMES}
        base = base or key
        cells = [f"{key[n][0]}/{key[n][1]}, {key[n][2]:.1f}" for n in NAMES]
        lines.append(f"| {label} | " + " | ".join(cells) + f" | {'no' if key == base else 'yes'} |")
    text = "\n".join(lines) + "\n"
    (HERE.parent / "reports" / "knob_ablation.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
