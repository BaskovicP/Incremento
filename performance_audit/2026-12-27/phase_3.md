# Incremento phase 3 session selection

Selecting 50 cards from 20,000 due cards took **37 ms instead of 147 ms** in the 50-tag random Item session. In the 50-tag session with a 50/50 Topic/Item mix and both selection modes, it took **84 ms instead of 288 ms**.

| Active tags | Session mix | Before | After | Time saved | Anki searches |
|---:|---|---:|---:|---:|---:|
| 0 | Items, random | 37.97 ms | 37.90 ms | 0.2% | 1 → 1 |
| 5 | Items, random | 15.92 ms | 16.03 ms | −0.7% | 5 → 5 |
| 20 | Items, random | 60.33 ms | 26.09 ms | 56.8% | 20 → 6 |
| 50 | Items, random | 147.38 ms | 36.84 ms | 75.0% | 50 → 6 |
| 20 | Topics and Items, mixed modes | 122.59 ms | 59.61 ms | 51.4% | 34 → 12 |
| 50 | Topics and Items, mixed modes | 287.65 ms | 83.93 ms | 70.8% | 81 → 12 |
| 50 | Topics and Items, priority | 290.67 ms | 88.79 ms | 69.5% | 81 → 12 |

These are paired medians for selection in a disposable Anki collection. The fixture distributed 20,000 due cards across 99 tags with equal due dates. Each configuration selected 50 cards. For mixed Topic/Item sessions, every third note had the Topic tag and the configured mix was 50/50. Mixed modes assigned 70% to random and 30% to priority. After one warmup, 11 pairs used the same seeds on the two versions and alternated their execution order. Each pair compared the exact selected order, metadata, counters and random generator state. The original source was captured from the working tree before phase 3. The tests used macOS arm64, Anki 25.09.4 and Python 3.14.5. Timings cover selection through its Python entry point, excluding filtered-deck creation and reviewer rendering.

For compatible literal tags, a shared Anki search supplies candidates, then each card's due date, classification and tags are read together. Pools retain their due ordering and use the native search order to break ties before the existing random shuffle. Small sessions, media pools, complex tags and live admission checks retain their original searches. The combined search uses Anki's native tag search in the same position in the filter. [Anki search implementation](https://github.com/ankitects/anki/blob/main/rslib/src/search/sqlwriter.rs)

The real-Anki regression compares selection with and without batching across random, priority and mixed sessions. It covers tied due dates, case-insensitive subtags, Anki's special tag syntax, grouped deck filters and a refill where a cached candidate became suspended.

The full Python suite passed all 5,938 tests in a single run, with 27 warnings. Ruff, configured mypy and the whitespace check also passed.

## Installed Anki from Start to the first card

The installed Anki 26.09.5 runtime ran offscreen with disposable profiles. Each trial used the actual **Start Incremental Learning** menu action and a Qt mouse click on **OK** in the setup dialog. The timer ended after Anki's reviewer webview displayed the expected question at a visible size and completed two animation frames. This includes saving the setup, session selection or preview reuse, creating a new filtered deck, entering review and rendering the question. The user's running Anki window and collection were left alone.

| Setup | Preview at click | Before Phase 3 | After Phase 3 | Change |
|---|---|---:|---:|---:|
| 5 tags, random Items | Pending | 192 ms | 185 ms | 6 ms less |
| 50 tags, random Items | Pending | 334 ms | 213 ms | 121 ms less (36%) |
| 50 tags, mixed Topics and Items | Pending | 475 ms | 261 ms | 214 ms less (45%) |
| 50 tags, random Items | Ready | 191 ms | 192 ms | Within 1 ms |
| 50 tags, mixed Topics and Items | Ready | 194 ms | 195 ms | Within 2 ms |

With the preview pending, session selection fell from 158 to 39 ms for random Items and from 299 to 85 ms for the mixed session. The median for actual filtered-deck creation was about 2–3 ms in every condition. The launch also includes a 100 ms delay before reviewer activation to let the Qt dialog and collection-operation hooks settle.

With the preview ready, the setup dialog reused the preselected cards. Timing from opening setup to both the preview and counts being ready fell from **550 to 422 ms** for the 50-tag Item session and from **689 to 478 ms** for the 50-tag mixed session. These times include opening the dialog and exclude the click-to-card interval.

There were 12 paired trials per condition across four process blocks, with before and after runs in reversed order for the second half. Each version had a warmup in each process. The two add-on copies differed only in the three Phase 3 backend files. Each run selected 50 cards from 20,000 due Basic cards with shared due dates and tags spread across 99 labels. The test confirmed the same 50 filtered-deck members, same selection order and same first question in all 60 pairs. Timing differences use the underlying medians before rounding.

## Guarded reviewer startup

A ready preview now restores the selected cards and builds the filtered deck in one serialized operation. The setup dialog saves its settings once. Reviewer activation waits for Anki's change hooks, the Qt window and the prior screen's WebEngine redraw. The original 100 ms delay remains the fallback when the shorter readiness check cannot confirm that startup can proceed.

| Setup | Preview at click | Before startup changes | After startup changes | Time saved |
|---|---|---:|---:|---:|
| 50 tags, random Items | Ready | 195.2 ms | 132.7 ms | 62.5 ms (32.0%) |
| 50 tags, mixed Topics and Items | Ready | 205.8 ms | 143.7 ms | 62.1 ms (30.2%) |
| 5 tags, random Items | Pending | 193.9 ms | 130.0 ms | 63.9 ms (33.0%) |
| 50 tags, random Items | Pending | 220.0 ms | 151.3 ms | 68.7 ms (31.2%) |
| 50 tags, mixed Topics and Items | Pending | 262.8 ms | 201.4 ms | 61.4 ms (23.4%) |

These are medians from 12 pairs per condition on installed Anki 26.09.5 using the native macOS Qt platform in the background. The matching disposable profiles had 20,000 due cards and selected 50 per launch. The timer covered the setup confirmation click through filtered-deck creation and rendering of the expected first question, with two animation frames to confirm the render. Both versions already included Phase 3. All 60 pairs matched the selected card order, actual filtered-deck membership and first question.

With the preview ready, the handoff from selection to deck creation fell from 14–16 ms to under 0.1 ms. The median time between scheduling reviewer activation and entering the activation callback fell from about 101 ms to 43–51 ms. Native deck creation stayed around 2–3 ms.

In four separate input trials, the native reviewer accepted a Qt mouse click on **Show Answer** and the **3** shortcut. Anki recorded a **Good** answer and moved to the next card each time. The trials covered ready and pending previews for Item-only and mixed sessions. The disposable Anki instance never became the foreground macOS app.
