import logging
from collections import Counter

from .normalise import norm_size, norm_text, parse_price
from .rezolve import RezolveError, TRANSPORT_ERRORS

log = logging.getLogger("agent")
PREDICT_SLOTS = ("category", "colour", "brand", "size")


def matches(product, f):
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


def refines(old, new):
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


def apply_exclusions(hits, excluded):
    if not excluded:
        return hits
    banned = {slot: {v.lower() for v in values} for slot, values in excluded.items()}
    return [p for p in hits if all(norm_text(p.get(slot)) not in vals for slot, vals in banned.items())]


def cheapest_of_kind(hits):
    """The one product the shopper must mean when every candidate is alike in category, colour, size and brand.

    Nothing the shopper can still say separates such products except a price ceiling, and a ceiling keeps the cheaper
    ones, so a single remaining target is always the cheapest. Returns None when the candidates differ in any of those
    four things, or when the two cheapest cost the same."""
    if len(hits) < 2:
        return None
    kind = {(norm_text(p.get("category")), norm_text(p.get("colour")), norm_text(p.get("brand")), norm_size(p.get("size")).lower()) for p in hits}
    if len(kind) != 1:
        return None
    priced = sorted((parse_price(p.get("price")), i) for i, p in enumerate(hits) if parse_price(p.get("price")) is not None)
    if len(priced) != len(hits) or priced[0][0] == priced[1][0]:
        return None
    return hits[priced[0][1]]


def within_options(hits, options):
    """Keep only products in one of the categories the shopper offered ("jeans or track pants")."""
    if not options or hits is None:
        return hits
    wanted = {norm_text(o) for o in options}
    return [p for p in hits if norm_text(p.get("category")) in wanted]


def predicted(explicit, hits):
    if not hits:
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


class CandidateCache:
    def __init__(self, tools, rezolve, cfg, metrics):
        self.tools = tools
        self.rezolve = rezolve
        self.cfg = cfg
        self.metrics = metrics
        self.reset()

    def reset(self):
        self.filters = None
        self.hits = None
        self.key = None
        self.complete = False
        self.searches_run = 0
        self.failed = False

    def note(self, kind, exc):
        self.metrics[kind] += 1
        if self.metrics[kind] == 1:
            log.warning("%s: %s: %s", kind, type(exc).__name__, exc)

    def search(self, filters, query="", k=None):
        k = k or self.cfg.candidate_limit
        self.searches_run += 1
        self.failed = False
        if self.rezolve is not None and self.rezolve.available:
            try:
                return self.rezolve.search(query, filters, k)
            except (RezolveError, *TRANSPORT_ERRORS) as exc:
                self.metrics["fallbacks"] += 1
                self.note("rezolve_fallback_errors", exc)
        try:
            return self.tools.search(query, filters, k=k)
        except Exception as exc:
            self.note("search_errors", exc)
            self.failed = True
            return []

    def pool_filters(self, filters):
        """What to fetch: one pool per category (else per brand, else per colour), narrowed locally.

        A later colour, size, brand or price change then never needs another search; only a change of category does."""
        if not self.cfg.pool_by_category:
            return filters
        if "category" in filters:
            return {"category": filters["category"]}
        for slot in ("brand", "colour"):                     # the steadiest slot we have; every pool is smaller than pool_limit
            if slot in filters:
                return {slot: filters[slot]}
        return None

    def fetch(self, filters):
        pooled = filters
        limit = self.cfg.candidate_limit
        if self.cfg.pool_by_category and len(filters) == 1 and set(filters) <= {"category", "brand", "colour"}:
            limit = self.cfg.pool_limit
        hits = self.search(filters, k=limit)
        if self.failed:
            self.filters = self.key = self.hits = None
            self.complete = False
            return []
        self.filters = dict(filters)
        self.key = tuple(sorted(filters.items()))
        self.hits = hits
        self.complete = len(hits) < limit and not getattr(hits, "has_more", False)
        return hits

    def candidates(self, filters, excluded=None, force=False):
        key = tuple(sorted(filters.items()))
        if self.cfg.search_mode == "progressive" and not force:
            if not (key == self.key and self.hits is not None):
                self.fetch(filters)
            hits = [p for p in self.hits if matches(p, filters)]
        elif self.hits is not None and key == self.key:
            hits = self.hits
        elif not force and self.filters is not None and self.complete and refines(self.filters, filters):
            hits = [p for p in self.hits if matches(p, filters)]
        else:
            if self.searches_run >= self.cfg.max_searches and not force:
                return None
            pool = self.pool_filters(filters)
            if pool is None and not force:
                return None                                  # too early: nothing worth fetching yet
            hits = self.fetch(pool if pool is not None else filters)
            hits = [p for p in hits if matches(p, filters)]
        if excluded and not (self.complete or key != self.key):
            return None
        return apply_exclusions(hits, excluded)
