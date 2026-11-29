from dataclasses import dataclass

from .nlu import Lexicon, State, parse
from .wordlists import AMBIGUOUS_NOUNS, BENIGN_TAIL, CLAUSE_STARTERS, CONNECTORS, CUE_WORDS, UNITS

CUE_PREVIOUS = ("make", "change", "turn")


def strip_word(word):
    return word.strip().strip("\"'()[]!?;:").rstrip(".,").lower()


@dataclass
class Observation:
    state: State
    previous: State
    kind: str
    raw_end: str
    index: int


class Parser:
    def __init__(self, cfg, lexicon=None):
        self.cfg = cfg
        self.lex = lexicon or Lexicon()
        self.reset()

    def reset(self):
        self.words = []
        self.last_state = None

    def step(self, word):
        self.words.append(word)
        previous = self.last_state
        state = parse(self.words, self.lex)
        self.last_state = state
        if previous is None:
            previous = parse(self.words[:-1], self.lex) if len(self.words) > 1 else state
        raw_end = word.rstrip()[-1:] if word else ""
        return Observation(state, previous, self.classify(word, previous, state), raw_end, len(self.words) - 1)

    def final_state(self):
        return parse(self.words, self.lex)

    def classify(self, word, before, after):
        w = strip_word(word)
        if self.cfg.cue_lexicon:
            if w in ("that", "it") and len(self.words) > 1 and strip_word(self.words[-2]) in CUE_PREVIOUS:
                return "cue"
            if w in CUE_WORDS:
                return "cue"
        if after.key() != before.key():
            return "event"
        if len(self.words) - 1 in after.covered:
            return "starter"
        if w in CONNECTORS:
            return "connector"
        if w in CLAUSE_STARTERS or w in UNITS:
            return "starter"
        if self.cfg.strict_clean and w not in BENIGN_TAIL:
            return "unknown"
        return "clean"

    def ambiguous(self, state):
        if state.category is not None:
            return False
        return any(strip_word(w) in AMBIGUOUS_NOUNS for w in self.words)
