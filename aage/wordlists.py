import json
from pathlib import Path

PATH = Path(__file__).with_name("wordlists.json")
LISTS = ("correction_cues", "connectors", "clause_starters", "units", "benign_tail", "ambiguous_nouns")


def load(path=PATH):
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    missing = [name for name in LISTS if name not in raw]
    if missing:
        raise ValueError(f"wordlists missing {missing}")
    return {name: frozenset(raw[name]) for name in LISTS}


WORDS = load()
CORRECTION_CUES = WORDS["correction_cues"]
CUE_WORDS = WORDS["correction_cues"]
CONNECTORS = WORDS["connectors"]
CLAUSE_STARTERS = WORDS["clause_starters"]
UNITS = WORDS["units"]
BENIGN_TAIL = WORDS["benign_tail"]
AMBIGUOUS_NOUNS = WORDS["ambiguous_nouns"]
