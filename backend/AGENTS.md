# Backend Agent Notes

Use this file for work in `backend/`.

## Ownership

- Scheduling, persistence, browser bridge, content managers, statistics, profile-aware file handling, and migration logic live here.
- Knowledge-tree persistence, branch postpone logic, note provenance helpers, and video media/subtitle management also live here.
- Active Incremento session lifecycle also lives here, especially `backend/session.py` and `backend/scheduler_config.py`.

## Backend Module Map

- Foundations and trust boundaries: `paths.py`, `config_service.py`, `deps.py`, `content_safety.py`, and `network_safety.py`.
- SQLite and recovery: `db_connection.py`, `db_schema.py`, `db.py`, `operation_journal.py`, `reconciliation.py`, `migration.py`, `diagnostics.py`, and `export_bundle.py`.
- Anki model adapters: `cards.py`, `decks.py`, `note_metadata.py`, `note_type_updates.py`, `anki_compat.py`, `priority_manager.py`, `reviewer_buttons.py`, `reviewer_extract.py`, and `reviewer_tags.py`.
- Session and review scheduling: `scheduler.py`, `scheduler_config.py`, `scheduler_preview.py`, `session.py`, `session_selection.py`, `answer_schedule.py`, `custom_schedule.py`, `topic_scheduler.py`, `topic_a_factor_bulk.py`, `topic_postpone.py`, `item_skip.py`, and `review_time_tracker.py`.
- Imported-content managers: `pdf_manager.py`, `epub_manager.py`, `local_file_manager.py`, `video_manager.py`, `video_providers.py`, `web_manager.py`, `webpage_markdown.py`, `webpage_snapshot.py`, `writing_manager.py`, and `image_ocr.py`.
- Reader-owned supplemental data: `pdf_highlights.py`, `epub_highlights.py`, `reader_bookmarks.py`, `notebook_citations.py`, and `media_review.py`.
- Knowledge, search, and reporting: `knowledge_tree.py`, `knowledge_tree_postpone.py`, `search_indexer.py`, `search_repository.py`, `statistics.py`, and the bounded in-memory `activity_log.py`.
- Draft recovery: `extraction_drafts.py` owns the normalized, bounded, atomic per-profile extraction draft; `paths.py` owns its location.
- `bookshelf_cover_cache.py` owns disposable RGBA previews under the path in `paths.py`: worker-only file I/O, private atomic writes, checksum/shape validation, source/renderer identity keys from the frontend, and 64 MiB/512-entry eviction. Keep `export_bundle.py` exclusions aligned; never introduce a profile-open library scan for warming.

The map is an ownership index, not permission to couple every module in a group. Keep pure normalization and path helpers importable without Anki. Some legacy backend adapters still touch `aqt.mw`; new UI work belongs in the root/frontend adapter layer, and backend modules must never import frontend dialogs.

## Config-Backed Behavior

- `backend/config_service.py` is the only shipped Python boundary for `getConfig()`/`writeConfig()`. It versions and normalizes config while preserving unknown keys.
- Many backend modules expose `configured_*` helpers consumed by `frontend/settings_dialog.py` and `__init__.py`.
- If you change config semantics, keep the helper's fallback behavior backward-compatible for missing keys and older config shapes where practical.
- Changes to config-backed behavior usually require aligned updates in `config.json`, `frontend/settings_dialog.py`, `__init__.py`, `tests/test_settings_dialog.py`, and `MANUAL.md`.

## Session Scheduling

- Main files: `backend/session.py`, `backend/session_selection.py`, and `backend/scheduler_config.py`.
- `include_new`, `include_learning`, and `include_due` define which Anki card states are even eligible for a session build or refill. If all three are off, the normal topic/item search must match nothing; document/media pools remain intentionally state-independent.
- `auto_refill_session` means the active filtered deck should stay topped up to `session_card_count` pending cards after review answers shrink Anki's live queue below that threshold.
- Preserve the distinction between the original selected id pool and Anki's current live queue; refill should add only the missing amount and must not duplicate cards already present in the filtered deck.
- If you change refill behavior, keep `frontend/learn_dialog.py` labels/tooltips and the manual wording aligned with the backend semantics.
- The Docs/Other slider is stored as its left-to-right UI position, so backend `pdf_rate` is `1 - pdf_slider / 100`. A stored value of 100 means 0% Docs.
- A scheduler weight of 0 disables that bucket completely; smoothing/epsilon and empty-pool fallback apply only to positive-weight buckets. At a Topic/Item endpoint, report pool exhaustion instead of crossing into the disabled type. Forced card types in strict phases must not fall back and consume another type's quota.
- The tag-quota Other bucket excludes every active selected tag and its subtags, including across topic/item fallback, document/media picks, leftover-slot filling, and auto-refill. Use quoted, grouped Anki exclusions in cache keys as well as searches; return `NO_TAGS_KEY` for Other picks so cumulative quota counts remain accurate. Unrelated tags are allowed.
- `SessionPicker` caches raw Anki candidate pools plus their priority/random order for the active session, including later auto-refills. A failed deck rebuild must rewind selection cursors without discarding immutable orders. Keep exhaustion retries bounded independently of a 9,999-card request. Large filtered decks use one comma-separated `cid:` search and batch their order updates.
- Session selection is read-only and can be expensive, so run it through a no-progress `QueryOp`; do not wrap the scan in `CollectionOp`, whose application-modal progress window disables the deck browser. The bounded initial filtered-deck build uses `_run_collection_mutation_without_progress()`: a serialized `QueryOp` mutation followed by `on_op_finished`, so normal undo/UI change notifications fire without creating a native modal window. Active-session refill and larger explicit-review builds remain `CollectionOp` mutations. Every phase uses the operation-provided `col` rather than `mw.col`, and Qt/UI work stays in success callbacks. Reject stale results after a profile switch or newer launch. Enter review only after collection hooks and native modal teardown settle; do not gate activation on `ProgressManager.single_shot()`, which can wait forever on an unrelated nested progress level.
- Because Anki calls `Reviewer.nextCard()` immediately after the answer hook, auto-refill must defer that advance until its background operation finishes. Cancel that deferred advance if review closes. Do not rebuild a filtered deck after the next card is already on screen: empty/rebuild can move that active card and leave the reviewer holding stale scheduling state.
- Leaving an Incremento session must not read, empty, or rebuild its filtered deck from `reviewer_will_end`. Anki already returns completed cards and retains unfinished learning cards; synchronous exit-time collection work can freeze deck-browser clicks and race an in-flight refill.
- Resolve topic classification rules once per session scan and pass them through `SessionPicker`/scheduler/card helpers. Do not reload addon settings or fetch the same note repeatedly for every candidate card. Bound live-queue reads by the active window and cards actually admitted, never directly by a potentially 9,999-card requested maximum.

- `backend/reading_plan.py` normalizes the profile-local `bookshelf_reading_plan_by_profile`. In `session_selection.py`, only the first unfinished live plan entry is eligible under the ordinary scheduler rules. Exclude waiting and completed PDF/EPUB document cards in preview, initial selection, snapshot restoration, and auto-refill. Extracted cards retain ordinary eligibility, as do document cards outside the plan. The Bookshelf reading queue is a separate profile-local rotation for direct reading and has no scheduling effect.
- Reminder review excludes cards whose original due is zero because Anki Preview uses zero as a sentinel. Check for pending Preview retries with zero original due before emptying or reusing an affected filtered deck, also when the retry card is outside the current selection. Use the same exclusions in preview and build.
- Recheck plan eligibility when the plan changes between preview and deck build or during refill. Use the operation collection to resolve live cards and native completion markers.

## Profile and Path Rules

- Functions that touch profile data must receive `profile` after `addon_dir`.
- Examples: `db.get_connection(addon_dir, profile)`, DB helpers such as `get_*` and `set_*`, `statistics.load_stats(addon_dir, profile)`, `priority_manager.set_priority(addon_dir, profile, card_id, priority)`, and media path helpers such as `video_manager.local_video_abspath(addon_dir, profile, relpath)`.
- Keep `backend/paths.py` pure. Do not import Anki there.
- Use the preferred import pattern for `_active_profile` from `paths.py`.
- Keep `backend/migration.py` idempotent. It owns migration from legacy flat `user_files/` into per-profile layout.
- Capture the active profile before starting background work. Do not call `_active_profile()` later to decide where that worker writes.

## External Content and Network Safety

- `backend/content_safety.py` is the shared boundary for bounded external plain text, safe Anki-HTML/Markdown rendering, and uncredentialed HTTP(S) URL normalization. Reuse it instead of adding permissive one-off parsing in an importer; content managers remain responsible for their stricter title/filename rules.
- `backend/network_safety.py` owns outbound HTTP(S) fetch policy. It rejects credentials, non-HTTP schemes, loopback/private/link-local/multicast/reserved targets, and unsafe DNS results; it connects to the validated address, ignores ambient proxy variables, checks redirects and the final peer, and enforces bounded response reads. Preserve all-address DNS validation so a hostname cannot pass with one public answer and then select a private one.
- Webpage capture tries bounded responsive image alternatives through `webpage_resources.py` and the Chromium adapter in `webpage_browser.py`. Keep URL validation, redirect checks, and resource limits in force for each candidate. `webpage_math.py` preserves supported TeX as offline-rendered math, with editable Markdown retaining the source.
- Redirects are new trust decisions. Revalidate every hop and the final URL; never pass an already-open redirect response to a generic downloader that follows the rest implicitly.
- Browser-provided titles, selections, URLs, HTML, Markdown, media bytes, and filenames remain untrusted even after bridge authentication. Validate shape and size before collection, SQLite, or filesystem side effects.
- `backend/webpage_snapshot.py` accepts only bounded HTML snapshots (currently 16 MiB) and rewrites resources into an inert exact-origin representation. Do not turn snapshots into a remote-capable mini-browser.
- `backend/image_ocr.py` operates only on selected local Anki media, skips Incremento document/media note types, writes its hidden OCR field/index deliberately, and invokes Tesseract only when explicitly available. Do not fetch images or silently install OCR tools.

## Persistence and Recovery

- Anki is authoritative for notes/cards/decks/tags/scheduling/revlog. `incremento.db` contains only Incremento supplemental state.
- `backend/db_connection.py` owns one WAL connection per live thread/profile. Do not cache or share a raw connection outside this manager. Profile hooks close only their own thread's handle; never invalidate another live worker's connection during a profile transition.
- `backend/db_schema.py` owns `schema_migrations` plus `PRAGMA user_version`. Every new schema change needs one ordered migration; schema DDL, ledger entry, and version must commit or roll back together.
- `backend/operation_journal.py` owns imports spanning Anki, SQLite, and profile files. Journal each unique profile-relative output before the side effect, keep stable content identity in SQLite, bind Anki identities, then commit `content_items`. `Incremento_Content_ID` is optional legacy note metadata; do not require or auto-create it.
- Before a card exists, rollback may remove only paths tracked by that operation. After a card exists, preserve the data and let bounded profile-open recovery inspect that pending journal row. `backend/reconciliation.py` may rebind through an optional exact content ID or the existing exact provenance source link. Profile-open recovery must never enumerate all Anki cards/notes or scan Incremento indexes; full reconciliation may delete only rows whose Anki owner is definitely gone and must remain an explicit maintenance operation. Neither path may guess-delete legacy files.
- `backend/note_type_updates.py` owns non-mutating inspection and consent-gated changes for Incremento-owned note types. Existing types must not be updated from startup hooks or ordinary ensure calls; only the explicit UI coordinator may pass `allow_existing_update=True`.
- `backend/migration.py` is resumable and non-overwriting. Conflicts remain in the legacy location and are reported by the profile migration marker.
- `custom_learn_stats.json` remains canonical. Stats mutations, including deletes, must use the profile lock/read-modify-write path; SQLite is only mirror/fallback.

## Import and File Lifecycle

- Every external-content creation path must validate first, allocate profile-relative outputs through `paths.py`, and use `ImportOperation` before writing a managed file or creating an Anki note. Journal each output before its side effect.
- `pdf_manager.py` and `epub_manager.py` own document import/storage and note-type helpers. EPUB extraction must remain inside its per-profile extraction root; cached sanitized output is versioned, so behavior changes require a sanitizer-version bump and cache regressions.
- `local_file_manager.py` distinguishes an absolute reference to a user-owned file from a managed profile copy. Never delete or silently convert the reference target, and never treat an arbitrary path as a managed file merely because its basename matches.
- `writing_manager.py` owns Markdown files, safe unique names, atomic temporary-file replacement, per-card state, and tiered backups under the active profile. A failed save must leave the previous document readable.
- `video_manager.py` owns managed video/subtitle paths and note fields; `video_providers.py` parses supported provider URLs and metadata. Deferred download must reuse the existing bounded pipeline and may not install `yt-dlp` or another downloader on demand.
- `web_manager.py`, `webpage_markdown.py`, and `webpage_snapshot.py` own tracked-web state and browser-originated Markdown/snapshot normalization. Keep captured provenance in dedicated `Incremento_*` fields.
- `backend/deps.py` is explicit optional-dependency discovery. PyMuPDF work must remain bounded, Tesseract remains opt-in/discovered, and missing optional tools must produce a controlled unavailable path rather than a runtime installer.
- `backend/export_bundle.py` copies the selected profile tree without following symlinks and skips known lock/cache transients. Its export caller explicitly excludes the live Incremento DB/WAL/SHM while copying the checkpointed database separately. Preserve that split, keep all sources inside the selected profile root, and align backup/restore behavior with `EXPORTING.md`.

- New imports and captures use the tags supplied by the caller and any classification tags required by that import path. Preserve an explicitly supplied `Incremento` tag without injecting it as a default. PDF imports add `topic`, and the Companion quick link payload supplies `topic`; SuperMemo imports retain their import marker and Topic/Item classification. Keep explicit browser and MCP tags intact.

## Reader State, Highlights, and Bookmarks

- `pdf_highlights.py` and `epub_highlights.py` store profile/card-scoped highlights with source positions. Preserve document identity and selection context across single, bulk, and citation-import workflows.
- `reader_bookmarks.py` supports `pdf`, `epub`, `web`, `writing`, and `video` locations. Normalize locations per type, make duplicate saves idempotent, keep comments bounded (currently 240 characters), and keep bookmark records separate from automatic reading progress.
- `notebook_citations.py` parses Kindle notebook exports into candidate highlights; parsing must not write cards or files until the explicit import flow accepts validated rows.
- `media_review.py` resolves linked Anki cards but never makes Incremento SQLite authoritative for scheduling. Its preview is read-only; filtered-deck mutation belongs to the explicit review operation.

## Postpone, Skip, Priority, and Preview Helpers

- `topic_postpone.py` and `item_skip.py` use temporary Anki burying plus profile-scoped expiry rows that lifecycle polling later releases. Session-mode topic postponement is runtime-only. Reset/release the correct state on profile/session boundaries and never unbury unrelated cards.
- `knowledge_tree_postpone.py` is a separate branch-planning engine: it normalizes saved presets, selects an explicit scope, computes item/topic delay adjustments, and applies approved priority/topic-state changes. It does not own the reviewer bury/expiry mechanism; keep preview and apply results aligned.
- `topic_a_factor_bulk.py` applies explicit bulk topic-state edits. Those edits must remain compatible with answer Undo/Redo reconciliation, which must not overwrite a newer manual value.
- `priority_manager.py` centralizes priority persistence and configured ordering semantics. Some configurations intentionally treat lower numbers as more important; consumers must use its comparison/order helpers instead of assuming numeric direction.
- `scheduler_preview.py` is explanatory math for labels and UI previews. The authoritative scheduled list is still produced by the real session scheduler; never claim a preview formula proves the eventual card order.

## Search and Indexing

- `backend/search_indexer.py` performs PDF extraction off the UI thread, records source signature/status, backs off errors, and checks cancellation between files.
- `backend/search_repository.py` provides bounded frontend read models. Do not add raw Incremento SQL to Search ALL.
- FTS5 mirrors are optional. Preserve plain-table fallback for Anki SQLite builds without FTS5.

## Privacy-Safe Diagnostics

- `backend/diagnostics.py` owns bounded per-profile JSONL events and the support-bundle exporter. Paths belong in `backend/paths.py`; current logs live under `user_files/<profile>/diagnostics/`.
- `DiagnosticRecorder.record()` must accept only event names and typed fields declared in `_EVENT_SCHEMAS`. Ignore undeclared fields and reject undeclared events. Never introduce a generic message/context/payload string field.
- Do not record card/note contents, raw card/note IDs, deck/tag/profile names, user/media filenames, local filesystem paths, URLs, database rows, exception messages/tracebacks, or wall-clock activity timestamps. Store exception class names only and use run-relative elapsed time. Fixed shipped-code paths are allowed only in the code-fingerprint manifest.
- Configuration export must preserve safe behavioral values while replacing private/free-text values with redaction descriptors. Support ZIP creation must parse and revalidate stored events; never copy raw logs or `meta.json`.
- Diagnostics are best-effort and must not change scheduler, reviewer, or collection control flow. `record()` must perform only schema sanitization plus a non-blocking bounded-queue enqueue; all log filesystem I/O belongs on the recorder worker. Export recorder health/drop counters and run support-bundle construction with `uses_collection=False`, so a stalled collection operation cannot hide its own diagnostics. Close recorders without delaying profile shutdown.
- `session.py`, `topic_scheduler.py`, and `custom_schedule.py` expose best-effort diagnostic callback registration. Emit fixed stages/outcomes only, after the scheduling result is known; topic results retain the original More/Same/Less choice. The root callback carries the just-committed override interval to the generic answer event in memory and clears it on consumption or the next question; do not add a per-answer collection query merely for diagnostics.

## Note Metadata

- Shared provenance lives in `backend/note_metadata.py`.
- Canonical fields are:
  - `Incremento_Source_Type`
  - `Incremento_Source_Title`
  - `Incremento_Source_Link`
  - `Incremento_Source_Author`
  - `Incremento_Imported_At`
  - `Incremento_Parent`
  - `Incremento_Parent_Card_ID`
- New note-creation paths should call `ensure_incremento_metadata_fields()` and `apply_incremento_metadata()` instead of appending source or parent text into content fields.
- If a frontend field picker or editor should hide those fields, use `visible_field_names()` rather than duplicating field-name filtering logic.

## Browser Bridge

- Main file: `backend/browser_bridge.py`.
- Main endpoint: `http://127.0.0.1:8766/incremento/add-content`.
- Protocol 2 uses a bodyless `POST /incremento/handshake` so Chromium supplies the real extension origin, binds that one exact origin per bridge run, and requires ephemeral token/protocol headers on every data request. Browser metadata reads also use bodyless POSTs because privileged extension GETs may omit `Origin`; keep the legacy GET handlers only for compatibility.
- Keep body-size validation before reads and preserve the bounded handler semaphore. Never expose the bridge on a non-loopback interface.
- Browser-capture metadata endpoint: `http://127.0.0.1:8766/incremento/browser-capture-meta`.
- The bridge supports single-item imports, batch `items`, direct PDF bytes via `pdfBase64`, generic browser-capture note creation, writing imports in `selection` and `webpage_markdown` modes, and tracked web-card media progress updates.
- Field mappings include `titleField`, `selectedTextField`, `urlField`, and `snapshotField`.
- If `titleField` targets the note type's first field, write a unique snapshot label.
- Duplicate first-field failures must raise an explicit error instead of relying on Anki rejection.
- Stored browser-capture image filenames must stay sanitized and capped before the UUID suffix.
- Refresh the Anki UI after successful imports.
- Browser-capture provenance now belongs in Incremento metadata fields. Do not reintroduce URL or source blocks into mapped content fields when the backend can write metadata separately.

## Anki Compatibility Boundary

- Private reviewer queue/method access belongs in `backend/anki_compat.py`; callers must not import V3 queue wrappers directly.
- Patch installation is idempotent and preserves the true original method. Missing methods skip only that patch.
- Direct selected-card review must preflight compatibility and queue construction. On failure it must leave cards unchanged and give a user-visible fallback.

## Browser Quick Tag History

- `browser_recent_tag_groups` stores up to nine complete Browser quick-tag sets per profile; it is separate from the reviewer-side single-tag history.
- Use `get_recent_browser_tag_groups()` and `touch_recent_browser_tag_group()` instead of reading or writing the table directly.
- Tag-set identity is case-insensitive and independent of tag order, while the stored display spelling/order is preserved for the picker.
- Reusing a stored set updates its display spelling without changing `used_at`, so its number remains stable. `seed_recent_browser_tag_groups()` fills empty positions below existing sets; a newly introduced tag set may be inserted at the front.
- `backend/reviewer_tags.py` owns tag-set normalization and deduplication, including the first-use conversion of newest-first Anki note-tag rows into recent sets.
- `browser_tag_colors` assigns each normalized tag a unique persistent color index plus an optional `custom_color` per profile. Use `assign_browser_tag_color_indexes()`, `get_browser_tag_custom_colors()`, and `set_browser_tag_custom_color()`; do not derive or overwrite assignments directly from dialog positions. The `topic` reservation may relocate the previous green-slot occupant without creating an index collision.
- `browser_quick_tag_settings` stores the profile's automatic-recent versus user-fixed mode and nine fixed tag-set slots. Use `get_browser_quick_tag_settings()` and `set_browser_quick_tag_settings()`; normalize each slot while preserving its position.

## Knowledge Tree

- Main files: `backend/knowledge_tree.py`, `backend/knowledge_tree_postpone.py`, and the related tables in `backend/db.py`.
- Tree rows are card-backed, not note-backed:
  - one node = one `card_id`
  - one parent max
  - many children allowed
- Use `load_knowledge_tree_nodes()` when the caller needs enriched rows with card metadata. Use raw DB rows only when working on structure persistence.
- Branch-scoped study, subset review, and postpone features all work by resolving subtree card ids from the selected root.
- Child creation and other tree-driven note creation should preserve provenance through `build_incremento_metadata(...)`.
- If you change subtree behavior, cover both selection helpers and the caller that consumes them.

## Answer Overrides and Custom Scheduling

- Main files: `backend/answer_schedule.py`, `backend/custom_schedule.py`, and the custom-schedule tables in `backend/db.py`.
- Browser-selected cards can get per-card custom scheduling rules such as `minimum_cadence`, `fixed_repeat`, and `one_time`.
- Default custom-schedule mode and preset parsing are config-backed and surfaced in the `Review` settings tab.
- Calendar-month rules are measured from Anki's logical scheduler date, not the operating-system date, so reviews between midnight and Anki's rollover do not land a day early.
- `format_custom_schedule_rule(None)` must stay empty. Missing rules must not render as the default preset in the reviewer badge.
- Topic answers resolve custom-rule precedence inside `topic_scheduler` before anything is written. `fixed_repeat` and `one_time` replace the A-factor interval; `minimum_cadence` uses the earlier of the two intervals. The separate custom-schedule after-answer hook must skip topic answers.
- Review-time topic and non-topic interval overrides share `answer_schedule.apply_review_interval()`. Capture the latest revlog before answering, require a different positive revlog afterward, update the post-answer card, and merge into the existing Answer Card undo step. Do not call `set_due_date()` from an after-answer hook; it creates a manual revlog and a second undo operation. `apply_rule_now_to_card()` is intentionally still a manual Browser operation. A filtered deck with `resched = false` is Anki Preview: capture that state before answering, show no Incremento topic interval promise, and do not override the card, persist topic/custom review history, or consume a one-time rule.
- Track only revlogs created during the active profile session. Clear pending answers and trackers on profile close/open. Treat a missing revlog as Undo only when Anki exposes a redo action, and accept its reappearance as Redo only after that Undo was observed. When Anki clears the Redo stack without a revlog delta, retire all still-undone candidates so a later sync cannot impersonate Redo.
- One-time-rule consumption is stored transactionally in topic/custom review history. Rules have a monotonic `revision`; `custom_schedule_rule_versions` retains the last revision after the active rule is consumed or cleared and is backfilled from existing history. Undo must restore the exact consumed revision without overwriting a newer user-authored rule, and Redo may consume only that matching revision—even if an identical replacement was created before Undo.

## Topic Scheduling

- `topic_review_actions.py` owns explicit **Done** (native single-card suspension plus a note tag) and **Revisit in…** (native due-date change). Done uses config-service `topic_done_tag` (default `topic/done`), preserves existing tags, and merges tag addition into the suspension's native Undo step; rollback both on failure. Sibling cards share the note tag but retain their schedules. Revisit's `incrv` Anki custom-data day keeps due-independent reader pools paused; preserve other custom data, merge into one native undo step, and include missing/expired markers. Do not create a second SQLite suspension registry. Notification Undo must reject an intervening action or an already-undone step.
- For a planned PDF or EPUB, Reviewer Done also writes the entry-token completion marker into Anki card custom data and merges it into the same native Undo step as suspension and tagging. Preserve unrelated custom data such as `incrv`. Undo and Redo reverse and reapply all three changes. Removing, re-adding, or explicitly reopening a plan entry invalidates its old marker. Reader and Bookshelf completion through `config_service.set_reading_plan_book_complete()` changes the plan independently of card scheduling and reading position.
- Topic `More / Same / Less` choices affect the immediate next interval as well as future A-factor growth. Starting from the normal `precise_interval × A-factor` result, `More` subtracts the configured `topic_more_adjustment_percent`, `Same` uses 100%, and `Less` adds `topic_less_adjustment_percent`; `More` and `Less` apply the same multiplier to the persistent A-factor. Both percentages default to 10% and are normalized to 0–100%.
- Topic choices are frequency preferences, not Anki memory grades. The pre-answer hook must retain `more` / `same` / `less` and submit Anki `Good` (ease 3) for all three in every card state. The post-answer hook consumes that choice for A-factor scheduling and records it in `topic_review_history`. Do not map topic choices back to Hard or Easy.
- Apply the final interval by updating the post-answer card directly and merging the update into Anki's Answer Card undo step. Do not use `set_due_date()` here: it adds a manual revlog and a second undo operation. Each history row stores exact before/after topic state. Undo/Redo must compare the live topic state with the transition side it expects before writing, so a newer manual/bulk edit made between or after answers wins instead of being overwritten.
- An unseen topic card starts from its positive pre-answer `card.ivl`; only genuinely new/learning cards fall back to one day. Clamp schedules to Incremento's `topic_maximum_interval_days` alone. Deck learning steps and `rev.maxIvl` must not affect topic intervals, whether the card is in a normal or filtered deck.
- Keep the duration labels, persisted precise interval, rounded Anki due date, and `card.ivl` synchronized when changing this behavior. Item `Fail / Pass` semantics are separate.

## Statistics and Document Types

- Main files: `backend/statistics.py`, `backend/db.py`, `backend/cards.py`, and `backend/review_time_tracker.py`.
- `StatsManager` owns transient `session` counts plus persisted `daily` and `lifetime` counts. Count blocks are always `{"type": {}, "tags": {}, "mode": {}}`.
- Review time is tracked separately as seconds. Time blocks are always `{"type": {}, "tags": {}}`; persisted scopes are `time.daily.seconds` and `time.lifetime`.
- `custom_learn_stats.json` is the canonical file-backed store. `load_stats()`, `save_stats()`, and `export_stats_json()` normalize bad values and internal keys before returning data.
- The DB `stats` table remains a backward-compatible transactional mirror/fallback. A healthy stats file wins; a malformed file may recover from the last committed mirror. Keep failed mirror writes rolled back so the thread-local connection remains usable.
- `stats_daily_history` owns normalized per-logical-day count/time snapshots, while `reading_page_history` owns idempotent unique `(date, document type, card, page)` observations. These are SQLite-owned trend data, not a competing current/lifetime aggregate. Reads must stay bounded and zero-filled through `load_daily_history()`.
- `statistics_goals` owns the three optional daily targets (`cards`, `pages`, and `minutes`). Normalize unknown/invalid metrics away, enforce DB constraints, update all requested metrics in one transaction, and derive progress from the current logical-day history row.
- CSV export is a deterministic projection of normalized daily history. Keep a stable header, zero-fill missing metrics, distinguish PDF and EPUB pages, and never expose internal profile paths or raw database rows.
- Reader page observations are profile-aware, accept only PDF/EPUB plus positive identifiers, and use the configured scheduler `day_end_time`. Repeated page/progress messages must not inflate totals.
- `study_focus.py` owns the monotonic study and video clocks. The root Qt adapter requires an active application and matching native focus window and study widget. Require review state for the reviewer views and allow recognized docked/floating study panes. Browser, Settings, editors, and other windows are outside the study views. Only spontaneous key, mouse, wheel, or touch input extends the 60-second inactivity window. Keep auto-repeat and background updates from extending it. The video clock is scoped to the video pane so focused reading cannot accrue watch time.
- Use `review_time_limit(card)` in both the regular reviewer tracker and session timing. Each card contributes at most the shorter of 60 seconds and Anki's maximum answer time, including unanswered timing flushed on exit and media cards reviewed as cards. This cap is independent of the inactivity pause for continuing reader and video activity.
- Use `StatsManager.record_time_only()` for reader or dock time that must not increment card counts. Runtime review-time mirrors should keep the same concrete type/tag attribution.
- `get_document_card_type()` returns concrete document types: `pdf` for `Incremento PDF`, `epub` for `Incremento EPUB`, and `None` otherwise. Do not collapse EPUB cards into PDF stats or scheduling results.

## Extraction Drafts and Activity

- `backend/extraction_drafts.py` stores at most one `extraction_draft.json` per profile through `backend/paths.py`. Reject unsupported versions and non-mappings, bound nested metadata/content/tags and total bytes, refuse symlink reads, and use fsync plus same-directory `os.replace()` for durable autosave.
- Draft load failures are recoverable UI states and must not prevent Add Cards from opening. Never clear the draft merely because the dock reopened; clear it after successful note creation or an explicit user discard.
- `backend/activity_log.py` is thread-safe, bounded, and process-local. Snapshots contain presentation state only. Final states cannot accept progress updates; retry returns a failed/cancelled entry to running, and a retried cancellable task must remain cancellable.
- Do not use the Activity Center as a substitute for privacy-safe support diagnostics. It may show current-user task detail in the local UI, but it is not persisted or exported.

## Card and Media Rules

- Default target deck for bridge and extension imports is usually `Topics`.
- Card creators recreate the deck if it is missing.
- PDF, video, webpage, and writing imports use visible duplicate-title suffixes such as `Title [2]`; do not reintroduce zero-width duplicate markers.
- UUID-backed saved filenames keep a short sanitized stem first, then the UUID.
- The current stem cap is `80` characters across writing, PDF, EPUB, video, and browser-capture media helpers.
- Some `.pdf` URLs return HTML challenge pages to Python; extension-side PDF fetch is the correct fallback there.
- EPUB sanitization may retain local `<a href>` targets and uncredentialed HTTP(S) anchors for the reader's opt-in link bridge, but remote resource URLs, scripts, active attributes, unsupported schemes, and escaping paths remain blocked. Bump the sanitizer version whenever that cached-output contract changes.
- Local-file cards can either reference the original absolute path or store a managed copy under the active profile. Preserve that distinction when changing relink or storage behavior.
- `backend/media_review.py` resolves Review All cards for PDF, EPUB, and video sources. It unions legacy positioned PDF/EPUB source rows, exact `Incremento_Parent_Card_ID` matches, saved reader links, recent explicit video card positions, and knowledge-tree descendants. Traverse from both the media card and every direct attachment, because an attached card may be a standalone knowledge-tree root; its children are nested links and inherit its media position. Preserve Topic/Item classification through one resolved classifier per scan; direct/nested depth; inherited media position; Anki due-state search; suspended, buried, missing, and other-filtered-deck diagnostics; post-filter limits; deterministic preview/build random order; and exact selected order in the filtered deck. Review All defaults to rescheduling; its explicit reminder mode passes `reschedule=False` through `start_explicit_review_from_selector()` to the shared deck builder. Keep selection independent of this mode and reset the deck configuration on every build. Preview answers must preserve card schedules, topic state, and custom rules. Reclaiming a selected card from another filtered deck must be explicit and use Anki's supported whole-deck empty operation: return every card in each conflicting deck to its original deck, retain the filtered-deck definition, and only then build the target deck. Never mutate an active reviewer deck underneath the displayed card.
- Large linked-media reviews must resolve and build through `start_explicit_review_from_selector()` in a background `CollectionOp`. Preserve the caller's order when creating the filtered deck, and let Anki grade each reviewed card normally.

## Writing Cards

- Writing editor state lives in `writing_progress`; writing word baselines/totals live in `writing_word_stats`.
- Writing stats are per card, not global. Daily stats are baseline-based; session stats are runtime-only and reset when the card is reopened.
- Keep logical-date handling local/profile-safe when changing writing stats. Do not derive progress from file history snapshots.

## Video Cards

- Main backend file: `backend/video_manager.py`.
- `ensure_video_note_type()` now owns both local-video and subtitle fields. Reuse it instead of adding video fields ad hoc.
- Use `get_video_note_media()` and `update_video_note_media()` for note-field reads and writes rather than poking subtitle fields by hand.
- Managed subtitle files live under the profile `videos/` area beside local video assets.
- Deferred local download should reuse the existing download/compression pipeline; do not create a second downloader path.
- Dual-caption playback is currently a local-playback feature. Backend subtitle acquisition should not assume remote providers can host the overlay reliably.

## Web Cards

- Main backend file: `backend/web_manager.py`.
- Tracked `Incremento Web` cards persist the latest embedded-media resume state per card.
- If `prefer_web_card_resume_in_original_page` is enabled, resume should reopen the original page and ask the extension to seek there.
- Otherwise, resume should prefer a direct resumable media URL when one can be built.
- Avoid putting resume metadata in the server-facing query string; use the fragment-based Incremento marker instead.

## Backend Checks

- If you change browser import behavior, verify both bridge normalization tests and the extension runtime behavior.
- Useful focused suite:

```bash
.venv/bin/python -m pytest -o addopts= tests/test_browser_bridge.py tests/test_pdf_manager.py tests/test_video_web.py -q
.venv/bin/python -m pytest -o addopts= tests/test_knowledge_tree.py tests/test_knowledge_tree_postpone.py tests/test_db.py tests/test_session_selection.py -q
.venv/bin/python -m pytest -o addopts= tests/test_session.py tests/test_session_selection.py tests/test_learn_dialog.py -q
.venv/bin/python -m pytest -o addopts= tests/test_settings_dialog.py tests/test_custom_schedule.py -q
.venv/bin/python -m pytest -o addopts= tests/test_note_metadata.py -q
.venv/bin/python -m pytest -o addopts= tests/test_custom_schedule.py tests/test_db.py -q
.venv/bin/python -m pytest -o addopts= tests/test_content_safety.py tests/test_network_safety.py tests/test_browser_bridge.py tests/test_diagnostics.py tests/test_export_bundle.py -q
.venv/bin/python -m pytest -o addopts= tests/test_pdf_manager.py tests/test_epub_manager.py tests/test_local_file_manager.py tests/test_writing_manager.py tests/test_operation_journal.py tests/test_reconciliation.py -q
.venv/bin/python -m pytest -o addopts= tests/test_reader_bookmarks.py tests/test_highlights.py tests/test_epub_highlights.py tests/test_notebook_citations.py tests/test_media_review.py -q
.venv/bin/python -m pytest -o addopts= tests/test_priority_manager.py tests/test_topic_a_factor_bulk.py tests/test_topic_postpone.py tests/test_item_skip.py tests/test_scheduler_preview.py -q
```
