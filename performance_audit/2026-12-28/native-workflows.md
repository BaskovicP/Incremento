# Native Anki click-to-result measurements

The benchmarks used the installed Anki 26.09.5 macOS application runtime with the native Cocoa Qt platform and real Incremento dialogs and readers. Setup used cloned disposable profiles with the same collection, files and preferences. The two add-on copies used the exact before and after production code from the 30-bottleneck audit. The measured runs remained in the background.

## Matching results

| Action and fixture | Pairs | Before | After | Less time |
|---|---:|---:|---:|---:|
| Kindle Import, 400 highlights and 400 notes | 8 | 638.5 ms | 564.0 ms | 11.7% |
| Statistics → Documents, first opening | 4 | 128.7 ms | 113.8 ms | 11.6% |
| Statistics → Documents, reopening | 8 | 107.6 ms | 61.7 ms | 42.7% |
| PDF Review Due, 450 linked notes | 8 | 43.6 ms | 29.8 ms | 31.5% |
| EPUB Review Due, 450 linked notes | 8 | 56.3 ms | 37.3 ms | 33.7% |

The timer started with a mouse click on **Import**, the **Documents** tab, or **Review Due**. It stopped after the result widget painted. The Kindle measurement includes matching against a real 400-page PDF and writing the highlights and notes to SQLite. The harness supplied the fixture path to the file picker before the Import click, and the normal dialog parsed the file and previewed its entries. The Statistics test loaded all 601 documents and painted the first 50 rows. First opening means the first Documents tab visit in that Anki process. Reopening measures a new Statistics dialog in the same process, with the file metadata cache available. For due extracts, the PDF and EPUB were already open at the tested position. The due prompt and visible details are the endpoint in the table.

The versions matched the full Kindle summary and all 400 persisted annotations with their margin notes, all 601 document totals and the visible table, and the due results and ordering for all 1,797 eligible cards per reader. The due fixtures included cards that were suspended, new, or due later and a linked note beyond the current reading position.

A separate **Review Now** click in one PDF and one EPUB trial per version built the same 1,797-card filtered decks and rendered the same first question. Those trials used positive home due dates to make the first card deterministic. The click-to-prompt measurements end before that additional click.

## 1,100 linked notes

Both readers showed **No due extracted cards** before the changes even though eligible cards existed. Afterward, both prompts listed the correct total of **4,397** eligible cards. The results are different, so the times describe what each version displayed.

| Reader | Pairs | Before, incorrect empty-result message | After, correct due prompt |
|---|---:|---:|---:|
| PDF | 4 | 10.4 ms | 30.7 ms |
| EPUB | 4 | 36.8 ms | 47.4 ms |

## Trial design

There were four paired process blocks with the before and after order reversed for two blocks. Each process began with a fresh disposable copy, ran the first and repeated Statistics views, then ran the import and reader workflows in the same shuffled order as its counterpart. Timings are medians. The [paired measurements](native-workflow-measurements.json) include the elapsed time for every click and the recorded operation phases. A pilot that opened first-run onboarding was discarded, and the benchmark fixtures marked onboarding complete before the measured runs. No production code was changed.
