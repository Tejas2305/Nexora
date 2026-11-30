import json
import sys
from collections import Counter
from pathlib import Path
from dataclasses import replace

from . import candidates as cand
from . import gate
from .candidates import CandidateCache, apply_exclusions, matches, refines
from .config import CONFIG_FIELDS, AgentConfig
from .policy import CommitPolicy
from .rezolve import RezolveSearch
from .word_parser import Parser

_announced = set()
SITUATIONS = Path(__file__).with_name("situations.json")


def default_gate(cfg):
    """The rule gate, plus the learned situation table when one has been built and is switched on."""
    if cfg.situation_table and SITUATIONS.exists():
        data = json.loads(SITUATIONS.read_text(encoding="utf-8"))
        return gate.TableGate({k: bool(v["safe"]) for k, v in data["table"].items()})
    return gate.RuleGate()

RELAXATION_ORDER = ("max_price", "size", "brand", "colour", "category")
MAX_FINISH_SEARCHES = 2 + len(RELAXATION_ORDER)


class Agent:
    def __init__(self, tools, config=None, policy=None, recorder=None, **overrides):
        unknown = set(overrides) - CONFIG_FIELDS
        if unknown:
            raise TypeError(f"unknown agent settings: {sorted(unknown)}")
        self.cfg = replace(config or AgentConfig(), **overrides)
        self.tools = tools
        self.metrics = Counter()
        self.parser = Parser(self.cfg)
        self.lex = self.parser.lex
        self.cache = CandidateCache(tools, RezolveSearch.from_env(tools), self.cfg, self.metrics)
        self.commit = CommitPolicy(self.cfg, policy or default_gate(self.cfg), recorder)
        self.start("init")
        self._announce()

    @property
    def rezolve(self):
        return self.cache.rezolve

    @rezolve.setter
    def rezolve(self, value):
        self.cache.rezolve = value

    @property
    def words(self):
        return self.parser.words

    @property
    def last_state(self):
        return self.parser.last_state

    @property
    def committed(self):
        return self.commit.committed

    @property
    def unique_since(self):
        return self.commit.unique_since

    @property
    def cache_complete(self):
        return self.cache.complete

    @property
    def searches_run(self):
        return self.cache.searches_run

    @property
    def word_reason(self):
        return self.commit.reasons

    @property
    def policy(self):
        return self.commit.scorer

    def _announce(self):
        client = self.cache.rezolve
        if client is not None and not client.verified and client.available:
            client.probe()
        line = self.rezolve_status()
        if line not in _announced:
            _announced.add(line)
            print(line, file=sys.stderr)

    def rezolve_status(self):
        client = self.cache.rezolve
        return "Rezolve: off" if client is None else client.status()

    def report(self):
        out = dict(self.metrics)
        client = self.cache.rezolve
        if client is not None:
            out.update({f"rezolve_{k}": v for k, v in client.stats.items()})
        return {"rezolve": self.rezolve_status(), "counters": out}

    def start(self, request_id):
        self.request_id = request_id
        self.version = 0
        self.parser.reset()
        self.cache.reset()
        self.commit.reset()

    def _why(self, out, reason):
        self.commit.reasons.append(reason)
        out["reason"] = reason
        out["holding"] = reason == "hold"
        out["hold_left"] = self.commit.hold_left
        return out

    FREE_SLOTS = ("max_price", "min_price", "size", "colour", "brand")

    def _free_hits(self, obs):
        """The single product left when the slot this word touches is ignored, or None.

        A new value for a slot the product does not depend on cannot change which product is the answer,
        so the agent need not wait for that phrase to finish. Uses only results already fetched."""
        st, prev, cache = obs.state, obs.previous, self.cache
        if not self.cfg.free_slots or obs.kind not in ("event", "starter") or self.commit.hold_left:
            return None
        if st.conflict or st.unknown_brand or st.category_options or cache.hits is None or not cache.complete:
            return None
        f, fp = st.filters(), prev.filters()
        changed = {k for k in set(f) | set(fp) if f.get(k) != fp.get(k)}
        if obs.kind == "event":
            touched = changed
        else:
            touched = {st.pending_slot} if st.pending and st.pending_slot else set()
            if changed:
                return None
        if len(touched) != 1 or not touched <= set(self.FREE_SLOTS):
            return None
        base = {k: v for k, v in f.items() if k not in touched}
        if not base or not refines(cache.filters or {}, base):
            return None
        hits = apply_exclusions([p for p in cache.hits if matches(p, base)], st.excluded)
        return hits if len(hits) == 1 else None

    def observe(self, word):
        self.version += 1
        obs = self.parser.step(word)
        st = obs.state
        explicit = st.filters()
        excluded = st.excluded
        n = len(self.parser.words)
        options = st.category_options
        out = {"filters": explicit, "confidence": 0.0, "version": self.version}
        if options:
            out["category_any"] = list(options)
        if excluded:
            out["excluded"] = {k: sorted(v) for k, v in excluded.items()}
        free = self._free_hits(obs)
        self.commit.update("clean" if free else obs.kind, obs.raw_end, obs.index, word)

        if st.pending and not free:
            self.commit.blocked()
            return self._why(out, "pending")
        min_slots = 1 if self.cfg.search_mode == "progressive" else self.cfg.min_slots_to_search
        if len(explicit) < min_slots:
            return self._why(out, "few_slots")

        if free:
            hits = free
        else:
            hits = self.cache.candidates(explicit, excluded)
            if hits is None:
                return self._why(out, "no_candidates")
            hits = cand.within_options(hits, options)
        out["predicted"] = cand.predicted(explicit, hits)
        out["candidates"] = len(hits)
        out["complete"] = self.cache.complete
        if self.cfg.deduce_cheapest and len(hits) > 1 and self.cache.complete and not st.min_price:
            pick = cand.cheapest_of_kind(hits)
            if pick is not None:                      # only a price ceiling can still separate them, and that keeps the cheapest
                out["deduced"] = True
                hits = [pick]
        if len(hits) != 1 or not self.cache.complete:
            self.commit.lost_uniqueness()
            return self._why(out, "not_unique" if self.cache.complete else "incomplete_results")
        pid = hits[0]["product_id"]
        self.commit.saw_unique(pid, n)
        committed, prob, reason = self.commit.decide(pid, obs, n, self.parser.ambiguous(st), bool(out.get("deduced")))
        out["confidence"] = round(prob, 3) if reason not in ("already_committed", "conflict", "unknown_entity") else 0.0
        if not committed:
            return self._why(out, reason)
        self.commit.reasons.append("committed")
        out["commit"] = pid
        out["reason"] = "committed"
        out["holding"] = False
        out["hold_left"] = self.commit.hold_left
        return out

    def _across_options(self, filters, options, excluded, text, limit):
        """Best products when the shopper offered several categories: rank each category, then interleave."""
        lists = []
        for opt in options:
            found = cand.apply_exclusions(self.cache.search({**filters, "category": opt}, text, k=limit), excluded)
            if not found and filters:
                found = cand.apply_exclusions(self.cache.search({"category": opt}, text, k=limit), excluded)
            lists.append(found)
        merged = [lst[i] for i in range(max(map(len, lists), default=0)) for lst in lists if i < len(lst)]
        return merged

    def finish(self):
        st = self.parser.final_state()
        filters = st.filters()
        excluded = st.excluded
        options = st.category_options
        limit = self.cfg.candidate_limit
        hits = None
        text = " ".join(self.parser.words)
        if options and not st.soft_options:
            hits = self._across_options(filters, options, excluded, text, limit)
            if hits:
                return hits[0]["product_id"]
        elif filters:
            hits = self.cache.candidates(filters, excluded)
            if hits is None:
                hits = self.cache.candidates(filters, excluded, force=True)
        if hits and st.soft_options:
            hits = cand.within_options(hits, options)
        if not hits and st.soft_options:
            hits = cand.within_options(cand.apply_exclusions(self.cache.search(dict(filters), text, k=limit), excluded), options)
        relaxed = dict(filters)
        order = list(RELAXATION_ORDER)
        while (not hits) and order:
            relaxed.pop(order.pop(0), None)
            if not relaxed:
                break
            hits = cand.within_options(cand.apply_exclusions(self.cache.search(relaxed, text, k=limit), excluded), options)
        if not hits:
            return self.committed
        if len(hits) > 1:
            ranked = cand.within_options(
                cand.apply_exclusions(self.cache.search(filters if filters else {}, text, k=limit), excluded), options)
            hits = ranked or hits
        return hits[0]["product_id"]
