## candidate (strict default)
| backend condition | crashed | commits | wrong commits | unique-target accuracy | searches/request | ms/request |
|---|---|---|---|---|---|---|
| normal (exact official search) | no | 280 | 0 | 100.0% | 1.49 | 1.0 |
| timeout on every call | no | 0 | 0 | 0.0% | 0.00 | 0.6 |
| exception on every 3rd call | no | 280 | 0 | 100.0% | 1.34 | 1.0 |
| empty result on every call | no | 0 | 0 | 0.0% | 5.00 | 0.6 |
| partial: 20% of hits silently missing | no | 281 | 2 | 99.4% | 1.56 | 1.0 |
| duplicate hits | no | 0 | 0 | 100.0% | 2.11 | 1.2 |
| malformed products (10% no price, 10% 'abc', 10% None) | **YES: TypeError: int() argument must be a string, a bytes-like obje** | | | | | |
| delayed: 10 ms per search | no | 280 | 0 | 100.0% | 1.49 | 22.8 |
| out-of-order: stale result 50% of the time | no | 280 | 0 | 100.0% | 1.51 | 1.0 |
| silently returns only the first 2 matches | no | 117 | 7 | 100.0% | 2.17 | 1.0 |
| returns only 3 matches AND signals has_more | no | 280 | 0 | 100.0% | 3.90 | 1.4 |
