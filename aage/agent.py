import sys
from collections import Counter
from dataclasses import replace

from . import candidates as cand
from . import gate
from .candidates import CandidateCache
from .config import CONFIG_FIELDS, AgentConfig
from .policy import CommitPolicy
from .rezolve import RezolveSearch
from .word_parser import Parser

_announced = set()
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
        self.commit = CommitPolicy(self.cfg, policy or gate.RuleGate(), recorder)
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
        self.commit.update(obs.kind, obs.raw_end, obs.index)

        if st.pending:
            self.commit.blocked()
            return self._why(out, "pending")
        min_slots = 1 if self.cfg.search_mode == "progressive" else self.cfg.min_slots_to_search
        if len(explicit) < min_slots:
            return self._why(out, "few_slots")

        hits = self.cache.candidates(explicit, excluded)
        if hits is None:
            return self._why(out, "no_candidates")
        hits = cand.within_options(hits, options)
        out["predicted"] = cand.predicted(explicit, hits)
        out["candidates"] = len(hits)
        out["complete"] = self.cache.complete
        if len(hits) != 1 or not self.cache.complete:
            self.commit.lost_uniqueness()
            return self._why(out, "not_unique" if self.cache.complete else "incomplete_results")
        pid = hits[0]["product_id"]
        self.commit.saw_unique(pid, n)
        committed, prob, reason = self.commit.decide(pid, obs, n, self.parser.ambiguous(st))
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
        if options:
            hits = self._across_options(filters, options, excluded, text, limit)
            if hits:
                return hits[0]["product_id"]
        elif filters:
            hits = self.cache.candidates(filters, excluded)
            if hits is None:
                hits = self.cache.candidates(filters, excluded, force=True)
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
