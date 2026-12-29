# Incremento performance follow-up

The most substantial end-to-end improvements in these fixtures were the PDF and EPUB document-progress refreshes, the due-extract lookups, and matching large Kindle notebooks. The table covers 32 paired workloads. Some rows measure a component of a larger workflow shown elsewhere in the table.

## 30 bottlenecks addressed

| # | Workflow | Work removed |
|---:|---|---|
| 1 | Kindle page selection | Generate candidates lazily in the same preference order. |
| 2 | Kindle quote preparation | Tokenize the quote once for all candidate pages. |
| 3 | Kindle page inventory | Store tokens and word indexes in compact parallel lists. |
| 4 | Kindle on-page matching | Skip windows whose first token differs and stop at the first matching occurrence. |
| 5 | Kindle cross-page matching | Compare only windows that can straddle the page break. |
| 6 | Kindle highlight identity | Reuse the signature already calculated for the imported entry. |
| 7 | Kindle margin notes | Look up highlights by source page and select the nearest ordinal without sorting. |
| 8 | PDF context without a quote | Skip building the word index when there is no text to match. |
| 9 | PDF context exact matching | Jump to occurrences of the first token before testing the full sequence. |
| 10 | PDF context fuzzy matching | Score distinct windows and skip exact scoring if a cheap upper bound cannot beat the cutoff. |
| 11 | PDF progress snapshot | Read only the saved read marker for PDF card IDs. |
| 12 | EPUB progress snapshot | Read only completion fields for EPUB card IDs. |
| 13 | Document statistics titles | Use a plain-text path for titles without markup or entities. |
| 14 | PDF page totals | Cache successful page counts against the managed file signature. |
| 15 | EPUB reference pages | Cache section lengths instead of rereading and parsing metadata on every refresh. |
| 16 | Bookshelf card lookup | Find the minimum live card ID through the note's card index. |
| 17 | PDF due extracts | Use a compact native note-ID search and load matching notes and cards in batches. |
| 18 | EPUB due extracts | Use the same native search and batch read for section-linked cards. |
| 19 | Repeated coverage observations | Skip writes when the saved ranges already include the observation. |
| 20 | Empty coverage ranges | Skip JSON decoding for the stored empty representation. |
| 21 | EPUB coverage summaries | Stop walking after the last saved range and legacy read marker. |
| 22 | PDF page connections | Decode passage data only for the 200 links that can be returned. |
| 23 | PDF Find | Avoid collapsing whitespace on pages that miss a single-word query. |
| 24 | Scheduler settings reads | Avoid recopying dialog and preset data before their own normalization. |
| 25 | Cover cache RGBA buffers | Hash, read and write the header and pixels without copying an entire image buffer. |
| 26 | Cover cache eviction | Skip sorting the folder inventory when it is below both cache limits. |
| 27 | SuperMemo registry text | Validate the trailer in place and clean text without a Python loop per character. |
| 28 | SuperMemo title choice | Find the shortest valid title in one pass with the original tie order. |
| 29 | SuperMemo binary decoding | Unpack review and priority records directly from the input buffer. |
| 30 | SuperMemo fixed records | Consume element and contents records one pair at a time. |

## Before and after

Times are medians in milliseconds. “Less time” is the reduction in elapsed time. The Kindle matching fixtures simulate read pages and use in-memory highlight writes. The two statistics refreshes use real local PDF and EPUB metadata. The due-extract and bookshelf metadata fixtures use a disposable Anki collection. Very small differences, especially in the cover cache, depend on machine and filesystem load.

| Workload | Before, ms | After, ms | Less time |
|---|---:|---:|---:|
| Kindle: first page candidates in a 12,000-page PDF | 383.14 | 0.011 | >99.9% |
| Kindle: build page word data | 1.28 | 1.16 | 9.6% |
| Kindle: first of 1,600 repeated phrases | 0.999 | 0.00046 | >99.9% |
| Kindle: phrase across two long pages | 0.579 | 0.00065 | 99.9% |
| Kindle: search every page for an absent quote | 57.83 | 29.71 | 48.6% |
| Kindle: 400 highlights with page notes | 180.51 | 5.87 | 96.8% |
| Kindle: 400 highlights on their exact pages | 178.32 | 5.83 | 96.7% |
| PDF context: no selected text | 9.56 | 0.00156 | >99.9% |
| PDF context: late exact passage | 10.52 | 9.68 | 7.9% |
| PDF context: fuzzy passage | 0.322 | 0.180 | 44.3% |
| Statistics: refresh PDF document progress | 75.96 | 43.13 | 43.2% |
| Statistics: refresh EPUB document progress | 83.33 | 46.88 | 43.7% |
| Statistics: plain document title | 0.00845 | 0.00008 | 99.1% |
| Statistics: PDF progress column projection | 0.175 | 0.100 | 43.1% |
| Statistics: EPUB progress column projection | 0.190 | 0.129 | 31.8% |
| Bookshelf: lowest live card per document note | 1.03 | 0.946 | 8.3% |
| PDF due extracts: 450 source notes and 1,800 eligible cards | 16.67 | 3.28 | 80.3% |
| EPUB due extracts: 450 source notes and 1,800 eligible cards | 16.45 | 3.30 | 79.9% |
| Coverage: unread tail after first EPUB sections | 3.36 | 0.347 | 89.7% |
| Coverage: parse empty range lists | 0.00064 | 0.00004 | 93.1% |
| Coverage: repeat observation of an already-viewed page | 0.084 | 0.078 | 7.4% |
| PDF page links: combine two full endpoint lists | 0.732 | 0.523 | 28.5% |
| PDF Find: single uncommon term over 1,201 pages | 15.96 | 4.08 | 74.4% |
| Settings: normalize 70 saved scheduler presets | 8.51 | 4.26 | 49.9% |
| Cover cache: checksum full-size RGBA preview | 0.066 | 0.062 | 6.1% |
| Cover cache: read and validate RGBA preview | 0.171 | 0.164 | 4.2% |
| Cover cache: publish RGBA preview in populated folder | 1.04 | 0.985 | 4.9% |
| SuperMemo: clean large registry text field | 14.64 | 3.04 | 79.2% |
| SuperMemo: validate and decode a large registry value | 14.62 | 2.83 | 80.6% |
| SuperMemo: choose first shortest title candidate | 35.51 | 0.270 | 99.2% |
| SuperMemo: read 50,000 review history records | 89.78 | 71.12 | 20.8% |
| SuperMemo: stream 120,000 fixed element records | 7.31 | 6.93 | 5.2% |

Peak temporary Python allocation for a 3,200-word Kindle page fell from 848 to 313 KiB. Reading a full-size cover fell from 604 to 332 KiB. Consuming 120,000 fixed SuperMemo records fell from 18.2 MiB to about 1 KiB of extra Python allocation. The fixed-record fixture allocates the input buffer before measuring either version.

## Reproduction

The baseline was a disposable copy of the working tree after the previous session-start work on top of `744cac2`. Each workload warmed both versions, compared their outputs, then ran seven paired trials in alternating order. Raw paired times are in [measurements.jsonl](measurements.jsonl). Run the harness with the repository's Python environment, supplying the original and updated source roots as arguments.

```bash
.venv/bin/python performance_audit/2026-12-28/benchmark.py /path/to/baseline /path/to/updated
```

## Verification

- All 5,946 Python tests passed across four isolated runs with the installed browser component available. Ruff, configured mypy and the whitespace check passed. The frontend and browser extension suites passed 339 and 247 tests, respectively.
- The baseline full suite exposed a session-preview test fixture that used the earlier callback and did not provide Anki's configuration writer. The corrected fixture passed against the original and updated source with its preview, selection, and actual filtered-deck assertions intact.
- A new real-Anki regression reproduced an empty due-extract result with 1,100 source notes on the baseline. The updated PDF and EPUB paths found the eligible due card and excluded the suspended card in Anki 25.09.4 and installed Anki 26.09.5. A separate regression verified that replacing PDF and EPUB source files refreshes the cached metadata.
- Four native macOS reviewer smoke trials in disposable profiles accepted a Show Answer click and a Good rating from the 3 key. The active desktop application retained foreground focus.
- Additional differential checks compared 2,257 candidate-page orders, 2,500 citation matches, 1,200 PDF context matches and 2,500 Unicode text cases against the baseline.
