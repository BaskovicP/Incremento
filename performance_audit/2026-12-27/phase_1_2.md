# Incremento performance measurements for phases 1 and 2

The largest reductions in waiting time were **1.18 seconds** for the 60,000-review history and **437 ms** for a linked-card count across 500 documents. The adjacent-word search was effectively unchanged. A one-tag review saved about a third of a millisecond.

## Measured times

The table shows median milliseconds for each operation. The final column is the percentage reduction in elapsed time, rounded to the nearest percent.

| Workload | Before | After | Time saved |
|---|---:|---:|---:|
| Free review, 1 tag per populated group | 1.94 | 1.61 | 17% |
| Free review, 32 tags | 5.27 | 2.80 | 47% |
| Free review, 128 tags | 15.31 | 6.13 | 60% |
| Free review, 512 tags | 56.14 | 19.81 | 65% |
| Today tag chart, 100 reviewed cards | 1.78 | 0.84 | 53% |
| Today tag chart, 500 reviewed cards | 6.89 | 1.85 | 73% |
| Today tag chart, 1,000 reviewed cards | 13.21 | 3.06 | 77% |
| 60 days, 6,000 reviews | 54.97 | 34.51 | 37% |
| 60 days, 30,000 reviews | 387.61 | 81.36 | 79% |
| 60 days, 60,000 reviews | 1,314.58 | 139.22 | 89% |
| Bookshelf, 40 documents | 124.66 | 37.02 | 70% |
| Bookshelf, 100 documents | 176.10 | 40.81 | 77% |
| Bookshelf, 500 documents | 494.56 | 57.62 | 88% |
| PDF search, rare word | 7.66 | 3.40 | 56% |
| PDF search, adjacent words | 375.93 | 363.23 | 3% |
| PDF search, separated words | 808.78 | 408.92 | 49% |
| PDF search, reverse order | 890.98 | 462.47 | 48% |

In headless Chromium, both builds issued two initial coverage messages while rendering a generated PDF. After the simulated bridge acknowledged coverage, 600 same-page scroll events caused 600 additional messages before the change and zero afterward. This measures bridge traffic. Frame rate and live Anki window latency were outside the benchmark.

## Method and scope

The baseline was a copy of the working files before implementation, including existing edits on top of `86ce898`. Tests ran locally on macOS with Python 3.14.5, SQLite 3.53.2 and Anki 25.9.4. Each paired benchmark warmed both versions, alternated their execution order, and compared outputs. Some tests ran concurrently, so small differences may reflect system load. All fixtures used disposable data.

- **Free review** used 25 pairs of the tracker's time and answer callbacks with fixed classification, profile, focus and scheduler settings. Each cycle recorded ten seconds and one answer. The seed shape follows [the earlier statistics benchmark](../2026-10-25/benchmark.py). The benchmark verified matching final persisted aggregates. Each event retains its own atomic file replacement and SQLite mirror update.
- **Statistics** used 20,000 cards in an Anki collection with 100, 500 or 1,000 distinct cards sampled each day for 60 days. Each review was graded Good. The daily tag calculation used 15 pairs and the history calculation used seven. Both grade and tag reads now run together in a background collection operation for the dialog.
- **Bookshelf** counted 10,000 live linked notes distributed evenly across the specified number of parent document IDs, using seven pairs. This measures attachment lookup and counting, excluding cover decoding and page counting.
- **PDF search** used seven pairs on a warm FTS5 index of 12,000 pages. Each page contained `alpha`, 50 repetitions of `intermediate details and examples`, then `beta` and a page number. Every hundredth page also contained `rareword`. The queries were `rareword`, `alpha intermediate`, `alpha beta` and `beta alpha`. The candidate result limit was 1,200, matching the PDF search stage before live filtering.

A separate check compared 50,000 generated search scores, including overlapping prefixes and Unicode text. A mixed collection with 50,000 review records also produced matching daily grades, 60-day history, tag breakdowns and bookshelf card, review and due counts. Session selection and scheduling rules were unchanged.

## Verification

The initial sandboxed Python run recorded 5,789 passes, 92 failures and 56 setup errors. All 148 affected test IDs passed in targeted reruns outside the sandbox, covering the full set of 5,937 tests across runs. Two of the PDF toolbar cases timed out on both the original and updated viewers until the test fixture supplied a renderable page. The earlier fixture deliberately rejected the PDF load, leaving highlights pending. Both scale factors passed with the original assertions intact.

All 339 frontend tests passed. Ruff, configured mypy, frontend lint and the whitespace check passed. A second build produced a byte-identical PDF viewer bundle. No personal collection or live Anki window was used.
