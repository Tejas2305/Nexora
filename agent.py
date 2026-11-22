import json
import logging
import os
import sys
import time
from collections import Counter
from pathlib import Path

import llm
from nlu import Lexicon, parse, CORRECTION_CUES
from normalise import norm_size, norm_text, parse_price
from rezolve import RezolveSearch, RezolveError, TRANSPORT_ERRORS

log = logging.getLogger("agent")
_announced = set()
LLM_ERRORS = (OSError, ValueError, AttributeError, TypeError)

CUE_WORDS = set(CORRECTION_CUES) | {"scratch", "ignore", "forget", "replace", "swap", "instead", "kidding"}
CONNECTORS = {"i", "make", "oh", "um", "uh", "hmm", "er", "and", "also", "aur", "haan", "ek", "but", "or", "so",
              "like", "ya", "toh", "to", "that", "it", "is", "the", "a", "only", "my", "on", "let", "me", "wait",
              "hold", "sorry", "not", "never"}
CLAUSE_STARTERS = {"size", "uk", "waist", "number", "brand", "rupees", "rs", "tak", "se", "ke", "ka", "under",
                   "below", "within", "max", "maximum", "budget", "upto", "up", "less", "not", "than", "more", "to"}
UNITS = {"uk", "size", "number", "waist", "brand", "rupees", "rs", "tak", "kam", "andar"}
BENIGN_TAIL = {"for", "please", "pls", "thanks", "thank", "thx", "as", "if", "need", "needed", "nothing", "too", "flashy",
               "this", "week", "asap", "today", "tomorrow", "chahiye", "milega", "milegi", "hai", "kya", "dikhao",
               "dikhaiye", "do", "na", "ji", "aap", "paas", "dena", "show", "any", "some", "soon", "you", "have", "available",
               "stock", "gift", "wedding", "office", "gym", "trip", "party", "birthday", "college", "school", "daily",
               "dad", "brother", "sister", "mom", "friend", "cousin", "wife", "husband", "son", "daughter", "uncle", "aunty",
               "kal", "aaj", "jaldi", "bas", "shukriya", "dhanyavad", "warna", "nahi_hai"}
AMBIGUOUS_NOUNS = {"shoes", "shoe", "footwear", "pants", "trousers", "top", "tops", "jersey", "bottoms"}
CALIBRATION_PATH = Path(__file__).with_name("calibration.json")
PREDICT_SLOTS = ("category", "colour", "brand", "size")


def _env_int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def _env_float(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


def _strip(word):
    return word.strip().strip("\"'()[]!?;:").rstrip(".,").lower()


def _matches(product, f):
    for k in ("category", "colour", "brand"):
        if k in f and norm_text(product.get(k)) != norm_text(f[k]):
            return False
    if "size" in f and norm_size(product.get("size")).lower() != norm_size(f["size"]).lower():
        return False
    price = parse_price(product.get("price"))
    if price is not None:
        if "max_price" in f and price > f["max_price"]:
            return False
        if "min_price" in f and price < f["min_price"]:
            return False
    return True


def _load_calibration():
    try:
        with open(CALIBRATION_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


class Agent:
    MIN_SLOTS_TO_SEARCH = 2
    LAG_WORDS = 1
    CUE_HOLD_WORDS = 6
    CANDIDATE_LIMIT = 100
    MAX_SEARCHES = _env_int("AGENT_MAX_SEARCHES", 6)
    FAST_SLOTS = ("max_price", "category")
    SEARCH_MODE = os.environ.get("AGENT_SEARCH_MODE", "lean")
    COMMIT_THRESHOLD = _env_float("AGENT_COMMIT_THRESHOLD", 0.0)
    LLM_MODE = os.environ.get("AGENT_LLM_MODE", "fallback")
    PREDICT = True
    AMBIGUITY_GATE = True
    CALIBRATION_ENABLED = True
    LLM_COOLDOWN = 30.0
    STRICT_CLEAN = os.environ.get("AGENT_STRICT_CLEAN", "0") == "1"
    CORRECTION_HOLD = 0
    REPEAT_RULE = "off"
    CUE_LEXICON = True
    COLLECT = None

    def __init__(self, tools, correction_hold=None, repeat_rule=None, cue_lexicon=None, strict_clean=None):
        self.tools = tools
        self.correction_hold = self.CORRECTION_HOLD if correction_hold is None else correction_hold
        self.repeat_rule = self.REPEAT_RULE if repeat_rule is None else repeat_rule
        self.cue_lexicon = self.CUE_LEXICON if cue_lexicon is None else cue_lexicon
        if strict_clean is not None:
            self.STRICT_CLEAN = strict_clean
        self.lex = Lexicon()
        self.rezolve = RezolveSearch.from_env(tools)
        self.calibration = _load_calibration() if self.CALIBRATION_ENABLED else {}
        self.metrics = Counter()
        self._llm_cache = {}
        self._llm_block_until = 0.0
        self.start("init")
        self._announce()

    def _announce(self):
        if self.rezolve is not None and not self.rezolve.verified and self.rezolve.available:
            self.rezolve.probe()
        line = self.rezolve_status()
        if line not in _announced:
            _announced.add(line)
            print(line, file=sys.stderr)

    def rezolve_status(self):
        return "Rezolve: off" if self.rezolve is None else self.rezolve.status()

    def report(self):
        out = dict(self.metrics)
        if self.rezolve is not None:
            out.update({f"rezolve_{k}": v for k, v in self.rezolve.stats.items()})
        return {"rezolve": self.rezolve_status(), "counters": out}

    def _note(self, kind, exc):
        self.metrics[kind] += 1
        if self.metrics[kind] == 1:
            log.warning("%s: %s: %s", kind, type(exc).__name__, exc)

    def start(self, request_id):
        self.request_id = request_id
        self.version = 0
        self.words = []
        self.committed = None
        self.cache_filters = None
        self.cache_hits = None
        self.cache_complete = False
        self.searches_run = 0
        self.clean_words = 0
        self.hold_left = 0
        self.last_state = None
        self.unique_since = None
        self.last_search_key = None
        self.cache_key = None
        self.search_failed = False
        self.word_reason = []

    def _search(self, filters, query="", k=None):
        k = k or self.CANDIDATE_LIMIT
        self.searches_run += 1
        self.search_failed = False
        if self.rezolve is not None and self.rezolve.available:
            try:
                return self.rezolve.search(query, filters, k)
            except (RezolveError, *TRANSPORT_ERRORS) as exc:
                self.metrics["fallbacks"] += 1
                self._note("rezolve_fallback_errors", exc)
        try:
            return self.tools.search(query, filters, k=k)
        except Exception as exc:
            self._note("search_errors", exc)
            self.search_failed = True
            return []

    @staticmethod
    def _apply_exclusions(hits, excluded):
        if not excluded:
            return hits
        banned = {slot: {v.lower() for v in values} for slot, values in excluded.items()}
        return [p for p in hits if all(norm_text(p.get(slot)) not in vals for slot, vals in banned.items())]

    def _fetch(self, filters):
        hits = self._search(filters)
        if self.search_failed:
            self.cache_filters = self.cache_key = self.cache_hits = None
            self.cache_complete = False
            return []
        self.cache_filters = dict(filters)
        self.cache_key = tuple(sorted(filters.items()))
        self.cache_hits = hits
        self.cache_complete = len(hits) < self.CANDIDATE_LIMIT and not getattr(hits, "has_more", False)
        return hits

    def _candidates(self, filters, excluded=None, force=False):
        key = tuple(sorted(filters.items()))
        if self.SEARCH_MODE == "progressive" and not force:
            if not (key == self.cache_key and self.cache_hits is not None):
                self._fetch(filters)
            hits = [p for p in self.cache_hits if _matches(p, filters)]
        elif self.cache_hits is not None and key == self.cache_key:
            hits = self.cache_hits
        elif (not force and self.cache_filters is not None and self.cache_complete
              and self._refines(self.cache_filters, filters)):
            hits = [p for p in self.cache_hits if _matches(p, filters)]
        else:
            if self.searches_run >= self.MAX_SEARCHES and not force:
                return None
            hits = self._fetch(filters)
        if excluded and not (self.cache_complete or key != self.cache_key):
            return None
        return self._apply_exclusions(hits, excluded)

    @staticmethod
    def _refines(old, new):
        for k, v in old.items():
            if k == "max_price":
                if "max_price" not in new or new["max_price"] > v:
                    return False
            elif k == "min_price":
                if "min_price" not in new or new["min_price"] < v:
                    return False
            elif new.get(k) is None or str(new[k]).lower() != str(v).lower():
                return False
        return True

    def _word_kind(self, word, before_state, after_state):
        w = _strip(word)
        if self.cue_lexicon:
            if w in ("that", "it") and len(self.words) > 1 and _strip(self.words[-2]) in ("make", "change", "turn"):
                return "cue"
            if w in CUE_WORDS:
                return "cue"
        if len(self.words) > 1 and (w, _strip(self.words[-2])) in (("blue", "navy"), ("green", "olive")):
            return "starter"
        if after_state.key() != before_state.key():
            return "event"
        if w in CONNECTORS:
            return "connector"
        if w in CLAUSE_STARTERS or w in UNITS:
            return "starter"
        if self.STRICT_CLEAN and w not in BENIGN_TAIL:
            return "unknown"
        return "clean"

    def _repeat_event(self, prev, st):
        if self.repeat_rule == "off":
            return False
        if sum(st.touched.values()) > sum(prev.touched.values()):
            return True
        if st.neg_touch > prev.neg_touch:
            return True
        if self.repeat_rule == "assigned":
            again = lambda state: sum(max(0, c - 1) for c in state.assigned.values())
            return again(st) > again(prev)
        return False

    def _predicted(self, explicit, hits):
        if not self.PREDICT or not hits:
            return {}
        out = {}
        for slot in PREDICT_SLOTS:
            if slot in explicit:
                continue
            counts = Counter(str(p.get(slot)) for p in hits if p.get(slot))
            total = sum(counts.values())
            if total:
                out[slot] = [{"value": v, "p": round(c / total, 3)} for v, c in counts.most_common(3)]
        return out

    def _features(self, st, raw_end, fast):
        slot = st.last_set[0] if st.last_set else "none"
        punct = "." if raw_end == "." else "," if raw_end == "," else "n"
        return f"{'fast' if fast else 'lag'}|{slot}|{punct}|{int(st.cue_seen)}"

    def _calibrated(self, feat):
        right, total = self.calibration.get(feat, [0, 0])
        return (right + 1) / (total + 2)

    def _ambiguous(self, st):
        if st.category is not None:
            return False
        return any(_strip(w) in AMBIGUOUS_NOUNS for w in self.words)

    def _llm_view(self, text):
        if text in self._llm_cache:
            return self._llm_cache[text]
        if time.monotonic() < self._llm_block_until:
            self.metrics["llm_skipped"] += 1
            return None
        self.metrics["llm_calls"] += 1
        try:
            view = llm.extract(text, self.lex)
        except LLM_ERRORS as exc:
            self._note("llm_errors", exc)
            self._llm_block_until = time.monotonic() + self.LLM_COOLDOWN
            view = None
        self._llm_cache[text] = view
        return view

    def _llm_conflict(self, filters):
        if self.LLM_MODE not in ("veto", "every") or not llm.enabled():
            return False
        view = self._llm_view(" ".join(self.words))
        if not view:
            return False
        for k, v in filters.items():
            if k in view and str(view[k]).lower() != str(v).lower():
                self.metrics["llm_vetoes"] += 1
                return True
        return False

    def observe(self, word):
        self.words.append(word)
        self.version += 1
        prev = self.last_state
        st = parse(self.words, self.lex)
        self.last_state = st
        explicit = st.filters()
        excluded = st.excluded
        out = {"filters": explicit, "confidence": 0.0, "version": self.version}
        if excluded:
            out["excluded"] = {k: sorted(v) for k, v in excluded.items()}
        if prev is None:
            prev = parse(self.words[:-1], self.lex) if len(self.words) > 1 else st
        kind = self._word_kind(word, prev, st)
        raw_end = word.rstrip()[-1:] if word else ""

        if kind == "cue":
            self.hold_left = self.CUE_HOLD_WORDS
            self.clean_words = 0
        elif kind == "event":
            self.clean_words = 0
            if self.hold_left:
                self.hold_left = 0
        else:
            if self.hold_left:
                self.hold_left -= 1
            if kind == "clean":
                self.clean_words += 1

        if self.correction_hold > 0 and self._repeat_event(prev, st):
            self.hold_left = max(self.hold_left, self.correction_hold + 1)
            self.clean_words = 0
            self.metrics["repeat_holds"] += 1

        if raw_end == "." and kind != "cue":
            self.clean_words = 0
            self.hold_left = max(self.hold_left, 2)

        if self.LLM_MODE == "every" and llm.enabled() and not st.pending and explicit:
            self._llm_view(" ".join(self.words))

        if st.pending:
            self.clean_words = 0
            return self._why(out, "pending")
        min_slots = 1 if self.SEARCH_MODE == "progressive" else self.MIN_SLOTS_TO_SEARCH
        if len(explicit) < min_slots:
            return self._why(out, "few_slots")

        hits = self._candidates(explicit, excluded)
        if hits is None:
            return self._why(out, "no_candidates")
        out["predicted"] = self._predicted(explicit, hits)
        if len(hits) != 1 or not self.cache_complete:
            self.unique_since = None
            return self._why(out, "not_unique" if self.cache_complete else "incomplete_results")
        pid = hits[0]["product_id"]
        if self.unique_since is None or self.unique_since[0] != pid:
            self.unique_since = (pid, len(self.words))
        fast = (kind == "event" and raw_end not in ".," and st.last_set is not None
                and st.last_set[0] in self.FAST_SLOTS and not st.touched.get(st.last_set[0])
                and len(self.words) - 1 - st.last_set[1] <= 3)
        feat = self._features(st, raw_end, fast)
        p = self._calibrated(feat) if self.calibration else 0.5 + 0.1 * min(self.clean_words, 4)
        out["confidence"] = round(p, 3)
        if pid == self.committed:
            return self._why(out, "already_committed")
        if self.hold_left > 0:
            return self._why(out, "hold")
        if not (self.clean_words >= self.LAG_WORDS or fast):
            return self._why(out, "lag")
        if st.conflict:
            return self._why(out, "conflict")
        if st.unknown_brand:
            return self._why(out, "unknown_entity")
        if self.AMBIGUITY_GATE and self._ambiguous(st):
            return self._why(out, "ambiguous")
        if self.COMMIT_THRESHOLD and self.calibration and p < self.COMMIT_THRESHOLD:
            return self._why(out, "threshold")
        if self._llm_conflict(explicit):
            return self._why(out, "llm_veto")
        self.committed = pid
        self.word_reason.append("committed")
        out["commit"] = pid
        if self.COLLECT is not None:
            self.COLLECT.append((feat, pid))
        return out

    def _why(self, out, reason):
        self.word_reason.append(reason)
        return out

    def finish(self):
        st = parse(self.words, self.lex)
        filters = st.filters()
        excluded = st.excluded
        hits = None
        if filters:
            hits = self._candidates(filters, excluded)
            if hits is None:
                hits = self._candidates(filters, excluded, force=True)
        order = ["max_price", "size", "brand", "colour", "category"]
        relaxed = dict(filters)
        while (not hits) and order:
            relaxed.pop(order.pop(0), None)
            if not relaxed:
                break
            hits = self._apply_exclusions(self._search(relaxed, " ".join(self.words), k=self.CANDIDATE_LIMIT),
                                          excluded)
        if llm.enabled() and self.LLM_MODE != "off" and (not hits or len(hits) != 1):
            alt = self._llm_view(" ".join(self.words)) or {}
            if alt:
                merged = dict(filters)
                merged.update(alt)
                got = self._apply_exclusions(self._search(merged, "", k=self.CANDIDATE_LIMIT), excluded)
                if len(got) == 1:
                    return got[0]["product_id"]
                if got and not hits:
                    hits = got
        if not hits:
            return self.committed
        if len(hits) > 1:
            text = " ".join(self.words)
            ranked = self._apply_exclusions(self._search(filters if filters else {}, text, k=self.CANDIDATE_LIMIT),
                                            excluded)
            hits = ranked or hits
        return hits[0]["product_id"]
