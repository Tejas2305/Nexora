# Validation

What was checked on the storefront, with the command or method. Rerun these after a change.

| Check | How | Result |
|---|---|---|
| Product data comes from the root CSV only | `npm run validate`, and a test that compares `catalogue.json` with `../catalogue.csv` | 1,074 products, 1,074 unique ids, 0 missing image mappings, 0 fallback rows |
| Image mapping is derived from each row | `npm test` | 10 tests pass |
| Types | `npx tsc --noEmit` | no errors |
| Production build | `npm run build` | builds into `dist/` |
| Pages in a real browser | scripted headless Chrome at 1440 and 390 pixels wide | typing, results page, category replacing a search, Test Lab replay with injected faults, Benchmark run, request table, Opera notice: no console errors and no horizontal scroll on mobile |
| Agent panel and benchmark agree with the scorer | the Benchmark tab on the official dev set | score 46.0, accuracy 100%, 0 wrong commits: the same as `python3 evaluate.py --agent agent.py` |
| API documented | `python3 -m unittest tests.test_openapi` | every documented route is served and every served route is documented |

## Not verified

- The microphone itself. The code path (permission prompt, errors, Opera notice) was driven, but no speech was recognised in testing.
- Image decoding of all 416 photos was reported by the original asset pipeline (every file is a 600 by 600 WebP) and was not re-run here.
- Safari and Firefox: speech input is unavailable there, and layout was only checked in Chrome.
