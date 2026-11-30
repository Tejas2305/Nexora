from . import gate


# Words that open an afterthought ("oh, and in blue", "also, size M", "one more thing ...", "aur haan ..."). A value that follows
# one is a new constraint rather than a change of mind, and in practice it is rarely taken back.
LATE_WORDS = {"also", "oh", "plus", "additionally", "btw", "forgot", "aur", "haan", "thing", "besides"}


class CommitPolicy:
    def __init__(self, cfg, scorer=None, recorder=None):
        self.cfg = cfg
        self.scorer = scorer or gate.RuleGate()
        self.recorder = recorder
        self.reset()

    def reset(self):
        self.committed = None
        self.late_idx = None
        self.prev_end = ""
        self.clean_words = 0
        self.hold_left = 0
        self.unique_since = None
        self.kind_hist = []
        self.last_event_idx = None
        self.reasons = []

    def update(self, kind, raw_end, index, word=""):
        w = word.strip().strip("\"'()[]!?;:").rstrip(".,").lower()
        if w in LATE_WORDS or (w == "and" and self.prev_end in ",." and index > 0):
            self.late_idx = index
        self.prev_end = raw_end
        self.kind_hist.append(kind)
        if kind == "event":
            self.last_event_idx = index
        if kind == "cue":
            self.hold_left = self.cfg.cue_hold_words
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
        if raw_end == "." and kind != "cue":
            self.clean_words = 0
            self.hold_left = max(self.hold_left, 2)

    def blocked(self):
        self.clean_words = 0

    def lost_uniqueness(self):
        self.unique_since = None

    def saw_unique(self, pid, n_words):
        if self.unique_since is None or self.unique_since[0] != pid:
            self.unique_since = (pid, n_words)

    def is_fast(self, obs, n_words):
        st = obs.state
        return (obs.kind == "event" and obs.raw_end not in ".," and st.last_set is not None
                and st.last_set[0] in self.cfg.fast_slots and not st.touched.get(st.last_set[0])
                and n_words - 1 - st.last_set[1] <= 3)

    def decide(self, pid, obs, n_words, ambiguous, deduced=False):
        st = obs.state
        fast = self.is_fast(obs, n_words)
        if pid == self.committed:
            return False, 0.0, "already_committed"
        if st.conflict:
            return False, 0.0, "conflict"
        if st.unknown_brand:
            return False, 0.0, "unknown_entity"
        feats = gate.moment_features(self, st, obs.kind, obs.raw_end, fast, ambiguous, n_words, deduced)
        if self.recorder is not None:
            self.recorder.append((n_words, pid, feats))
        prob = self.scorer.probability(feats)
        if prob < self.scorer.threshold:
            return False, prob, self.scorer.reason(feats)
        self.committed = pid
        return True, prob, "committed"
