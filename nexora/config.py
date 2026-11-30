from dataclasses import dataclass, fields

FAST_SLOTS_DEFAULT = ("max_price", "category")


@dataclass(frozen=True)
class AgentConfig:
    min_slots_to_search: int = 2
    lag_words: int = 1
    cue_hold_words: int = 6
    candidate_limit: int = 100
    max_searches: int = 6
    fast_slots: tuple = FAST_SLOTS_DEFAULT
    search_mode: str = "lean"
    ambiguity_gate: bool = True
    strict_clean: bool = True
    cue_lexicon: bool = True
    deduce_cheapest: bool = True
    situation_table: bool = True
    pool_by_category: bool = True
    pool_limit: int = 250
    free_slots: bool = False


CONFIG_FIELDS = {f.name for f in fields(AgentConfig)}
