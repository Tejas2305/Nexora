import json
import math

SLOTS = ("category", "colour", "brand", "size", "max_price")
KINDS = ("cue", "event", "connector", "starter", "unknown", "clean")


def moment_features(agent, st, kind, raw_end, fast):
    n = len(agent.words)
    slots = st.filters()
    f = {"n_slots": float(len(slots))}
    for s in SLOTS:
        f["has_" + s] = 1.0 if s in slots else 0.0
    last = st.last_set[0] if st.last_set else "none"
    for s in SLOTS + ("none",):
        f["last_" + s] = 1.0 if last == s else 0.0
    f["since_last_set"] = float(min(n - 1 - st.last_set[1], 6)) if st.last_set else 6.0
    f["word_index"] = float(n)
    f["clean_words"] = float(min(agent.clean_words, 6))
    f["hold_left"] = float(min(agent.hold_left, 6))
    f["fast"] = 1.0 if fast else 0.0
    for k in KINDS:
        f["kind_" + k] = 1.0 if kind == k else 0.0
    f["cue_seen"] = 1.0 if st.cue_seen else 0.0
    f["touched"] = float(min(sum(st.touched.values()), 3))
    f["excluded"] = 1.0 if st.excluded else 0.0
    f["period"] = 1.0 if raw_end == "." else 0.0
    f["comma"] = 1.0 if raw_end == "," else 0.0
    f["ambiguous"] = 1.0 if (agent.AMBIGUITY_GATE and agent._ambiguous(st)) else 0.0
    f["unique_age"] = float(min(n - agent.unique_since[1], 6)) if agent.unique_since else 0.0
    f["recent_unknown"] = float(sum(1 for k in agent.kind_hist[-3:] if k in ("unknown", "cue")))
    f["since_event"] = float(min(n - 1 - agent.last_event_idx, 8)) if agent.last_event_idx is not None else 8.0
    lag_ok = agent.clean_words >= agent.LAG_WORDS or fast
    f["rule_ok"] = 1.0 if (agent.hold_left == 0 and lag_ok and not f["ambiguous"]) else 0.0
    return f


def break_even(w_early, p_wrong, mean_words, mean_early_words):
    gain = w_early / mean_words
    return (p_wrong + gain * mean_early_words) / (p_wrong + gain * (mean_early_words + 1.0))


def _sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


class RuleGate:
    threshold = 0.5

    def probability(self, f):
        return f["rule_ok"]

    def reason(self, f):
        if f["hold_left"] > 0:
            return "hold"
        if f["ambiguous"]:
            return "ambiguous"
        return "lag"


class LogisticGate:
    def __init__(self, names, means, scales, weights, bias, threshold, require_rule=False):
        self.names = list(names)
        self.means = list(means)
        self.scales = list(scales)
        self.weights = list(weights)
        self.bias = bias
        self.threshold = threshold
        self.require_rule = require_rule

    def probability(self, f):
        if self.require_rule and not f["rule_ok"]:
            return 0.0
        z = self.bias
        for name, mean, scale, w in zip(self.names, self.means, self.scales, self.weights):
            z += w * (f[name] - mean) / scale
        return _sigmoid(z)

    def reason(self, f):
        return "below_threshold"

    def to_dict(self):
        return {"kind": "logistic", "names": self.names, "means": self.means, "scales": self.scales,
                "weights": self.weights, "bias": self.bias}

    @classmethod
    def from_dict(cls, d, threshold, require_rule=False):
        return cls(d["names"], d["means"], d["scales"], d["weights"], d["bias"], threshold, require_rule)


class StumpGate:
    def __init__(self, base, stumps, rate, threshold, require_rule=False):
        self.base = base
        self.stumps = [tuple(s) for s in stumps]
        self.rate = rate
        self.threshold = threshold
        self.require_rule = require_rule

    def probability(self, f):
        if self.require_rule and not f["rule_ok"]:
            return 0.0
        z = self.base
        for name, cut, left, right in self.stumps:
            z += self.rate * (left if f[name] <= cut else right)
        return _sigmoid(z)

    def reason(self, f):
        return "below_threshold"

    def to_dict(self):
        return {"kind": "stumps", "base": self.base, "stumps": [list(s) for s in self.stumps], "rate": self.rate}

    @classmethod
    def from_dict(cls, d, threshold, require_rule=False):
        return cls(d["base"], d["stumps"], d["rate"], threshold, require_rule)


def load_gate(path, which, threshold, require_rule=False):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    model = data["models"][which]
    cls = LogisticGate if model["kind"] == "logistic" else StumpGate
    return cls.from_dict(model, threshold, require_rule)
