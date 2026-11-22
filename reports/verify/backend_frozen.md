## frozen implementation
| backend condition | crashed | commits | wrong commits | unique-target accuracy | searches/request | ms/request |
|---|---|---|---|---|---|---|
| normal (exact official search) | no | 277 | 12 | 91.9% | 1.70 | 1.0 |
| timeout on every call | **YES: TimeoutError: search timed out** | | | | | |
| exception on every 3rd call | **YES: RuntimeError: backend error** | | | | | |
| empty result on every call | no | 0 | 0 | 0.0% | 5.08 | 0.5 |
| partial: 20% of hits silently missing | no | 281 | 15 | 90.4% | 1.73 | 1.0 |
| duplicate hits | no | 0 | 0 | 91.9% | 2.30 | 1.1 |
| malformed products (10% no price, 10% 'abc', 10% None) | **YES: TypeError: int() argument must be a string, a bytes-like obje** | | | | | |
| delayed: 10 ms per search | no | 277 | 12 | 91.9% | 1.70 | 26.1 |
| out-of-order: stale result 50% of the time | no | 276 | 11 | 92.2% | 1.67 | 1.0 |
| silently returns only the first 2 matches | no | 124 | 16 | 91.9% | 2.34 | 1.0 |
| returns only 3 matches AND signals has_more | no | 174 | 23 | 91.9% | 2.19 | 1.0 |
