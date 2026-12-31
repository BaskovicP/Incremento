# Exporting and Restoring Incremento

Use **Incremento -> Export Full Backup -> Export Now…** to create a single ZIP for moving Incremento to a new computer. The same chooser offers **Automatic Backups…**.

## What the backup contains

MCP connection tokens (`mcp_token`) are excluded. Pair Codex or Claude again after restoring into a new profile or installation; enabling MCP still requires its saved opt-in preference and the open profile.

The ZIP now includes:

- `anki/all_decks.apkg` - all cards from the currently open Anki profile, with scheduling and referenced Anki media
- `user_files/<ProfileName>/` - the Incremento runtime folder for the currently open Anki profile, including:
  - `incremento.db`
  - `mcp_history.json` and `mcp_undo_files/` (private persistent undo/redo history and recovery copies, when present)
  - `pdfs/`
  - `epubs/` (including managed Markdown learning documents)
  - `markdown_backups/` (one previous edited version per Markdown document)
  - `videos/`
  - `writing/`
  - `web_profile/`
  - `search_profile/` (website logins saved by the search popup, when enabled)
  - `search_bookmarks.json` (saved lookup pages, when present)
  - `knowledge_tree_folds.json` (saved Knowledge Tree and Mind Map fold choices, when present)
  - `video_profile/`
- `config.json` - Incremento add-on config
- `data/*.json` - human-readable exports of priorities, PDF progress, highlights, and stats
- `manifest.json` - summary metadata
- `restore.txt` - quick restore steps

The profile snapshot includes saved statistics and completed database checkpoints. It skips runtime lock files and temporary statistics or checkpoint files created while a write is in progress.

Before export, Incremento opens a dedicated read-only connection to the active profile database and creates its database copy through SQLite's backup API. It checks both the source and the completed database copy with SQLite's integrity check, so stale search-index state in a reused background connection cannot block a healthy backup. A failed check stops the export and leaves the previous backup intact. The completed ZIP is reopened for validation before it atomically replaces the selected destination. Automatic exports build their temporary ZIP outside the selected folder when the filesystem permits, so desktop sync services see only the validated final slot instead of uploading a temporary `.incremento-backup-*.zip` as an additional cloud file.

Manual **Export Now…** and automatic full backups both show an animated progress bar and the current stage. The window stays visible through media export, profile copying, ZIP writing, and the final integrity check, then closes when the backup succeeds or fails.

## Temporary disk space and interrupted exports

Manual exports build the Anki package, database snapshot, profile copy, and temporary ZIP in the selected destination folder. Automatic exports keep these work files together outside that folder only when the system temporary folder is on the same filesystem; an external-drive destination keeps this staging work on the external drive. MCP exports also build their package and ZIP beside their selected destination. An unavailable destination causes an error instead of falling back to the internal drive.

Allow room for the temporary profile copy, Anki package and database snapshot **plus** the completed ZIP. An existing backup also remains on disk until its replacement has been validated. Normal completion and handled errors remove the work files; a crash or forced quit can leave them behind.

The ZIP streams the validated database snapshot directly from disk. Its manifest records the sizes of the staged profile files, so subsequent edits to the originals do not invalidate the backup. If Incremento cannot read a profile subfolder during copying, it stops the export and preserves the previous backup.

Native and MCP full backups capture the statistics file and the committed SQLite view together. In a native backup, the readable priority, progress, highlight and statistics exports and their manifest counts come from those captured files. Later changes to these records appear in a subsequent backup. Before replacing a previous ZIP, the native exporter also compares the archived profile file count and byte total with the staged copy.

Older versions staged the full profile under the system temporary folder even when exporting to an external drive. On Linux this is usually `/tmp`, but a custom temporary-directory environment setting can select another location. After closing Anki, inspect that folder for `incremento_export_*` directories containing `all_decks.apkg`, `incremento.db`, and/or a `bundle/` profile copy. Remove only confirmed abandoned export directories to reclaim space. New versions use the same directory prefix in the staging location described above; an abandoned `.incremento-backup-*.zip` there can also be removed after closing Anki. Do not delete your original Anki profile or Incremento `user_files/` folder.

## Automatic backups

Open **Incremento -> Export Full Backup -> Automatic Backups…** (or **Configure Automatic Full Backups…**) for the active Anki profile. Choose an existing destination folder, enable backups, and select on-profile-open, on-profile-close, and/or an interval (1–720 hours while Anki remains open; 0 disables the interval). Choose 1–20 rolling automatic versions (5 by default). Incremento creates slot files only until that count is reached; afterward, each new validated backup atomically replaces the oldest automatic ZIP at the same path. With five selected, the sixth backup replaces the first. Existing timestamp-named automatic ZIPs count toward the selected limit and are reused, so upgrading does not create a second set of slots. The on-open backup begins shortly after the profile is ready. Timed backups are checked while Anki is open and do not run while Anki is closed. The export runs off the UI thread and shows a progress window; collection operations may queue until its read finishes. A close-triggered full backup holds the collection open until the backup attempt finishes, so Anki shutdown or profile switching waits for success or failure. A previously running backup also completes before the profile unloads. A failed close backup is flagged when that profile next opens. Manual exports and other profiles' archives are never rotated. If the chosen folder becomes unavailable, Incremento reports an error and does not fall back to a different location.

To upload through Google Drive, Dropbox, or another sync app, choose a folder already synced by that app. Incremento keeps the temporary automatic archive outside that folder when possible and exposes only the final fixed slot to the sync app. Incremento does not authenticate to a cloud provider or confirm remote delivery. Temporary `.incremento-backup-*.zip` items uploaded by an older version may require one cleanup in the provider's web interface because they may already have disappeared from the local sync folder. Because the archives contain private cards and media, review the cloud account's security and keep an independent copy when needed.

## Restore a full backup

1. Install Anki and Incremento, then open the Anki profile you want to restore into. You can create a fresh profile first to keep an existing collection untouched.
2. Choose **Incremento -> Restore Full Backup…**. The file picker starts in this profile’s configured automatic-backup folder when it is available; you can browse to any full Incremento ZIP elsewhere.
3. Wait for the pre-check and staging progress window. Large backups can take time to validate and extract. Incremento reads both ZIP layers, checks every member’s CRC, rejects unsafe or duplicate paths and media names, verifies both SQLite databases, checks the embedded collection structure and orphan cards, opens a disposable copy with the installed Anki version, and compares file/card counts and database version with the manifest. It warns if a PDF or EPUB card references a cover image missing from the package. A damaged or unsupported archive is rejected before the current profile is changed.
4. Review the backup profile name and file counts. Confirm only if this is the backup you intend to restore. The current profile’s collection, Anki media folder, and Incremento profile folder will be replaced, including newer changes. If the source profile name differs, the runtime snapshot is placed under the current profile name.
5. Incremento creates an Anki safety backup, turns off automatic collection sync and periodic media sync, closes the profile, replaces the files, and reopens it. Progress appears during the safety backup and replacement; wait for the **Full backup restored** message or an error, rather than treating a usable Anki window as proof of completion. A failed replacement or reopen triggers rollback and restores the previous sync preferences; if rollback itself fails, Incremento keeps the prior files in its restore staging folders and reports their locations. Verify cards, media, audio, PDFs, EPUBs, videos, writing notes, highlights, and reading progress before re-enabling sync.

You can restore after reinstalling Incremento into the same Anki profile; a fresh Anki installation is not required. Removing the add-on can remove its local `user_files/` data while leaving Anki's cards in the collection. Reinstalling alone does not recover those files: select a full Incremento ZIP and confirm the replacement after the pre-check. Keep the original ZIP until recovery is verified. If no confirmation or result appears, report the Anki and Incremento versions and the last visible restore stage; a brief wait or an unchanged card list does not identify which step ran.

ZIP validation and staging run independently of Anki's collection-operation queue. After confirmation, the safety backup and file replacement remain serialized with collection work. Before confirmation, no current collection or Incremento profile files have been replaced.

Switching or reopening a profile during the pre-check or safety backup stops that pending restore without changing the newly opened profile's sync preferences. If a replacement or cleanup task cannot start, Incremento reports the failure and releases the progress window; prior recovery files remain available whenever cleanup or rollback is incomplete.

The backup’s add-on configuration is restored through Incremento’s normal config writer. Existing automatic-backup folder settings are retained, so restoring a ZIP from another computer does not redirect scheduled backups to an old path. The pre-check catches structural and integrity problems; it cannot prove that every card’s content or external reference is correct. Keep the original ZIP until you have inspected the restored profile.

New full backups explicitly include PDF and EPUB cover images referenced by Incremento's plain filename fields. Older ZIPs may lack these covers even when their cards and source documents are intact; the restore warning counts the missing images. The reviewer shows a compact title-only source panel when a cover cannot load. A missing PDF cover can be regenerated from the document in the PDF reader.

The pre-check does not contact AnkiWeb or compare the backup with the server. A restore replaces the open **local** profile, including cards that may have been added since the backup. If you then perform an ordinary sync, newer server changes or deletions may be merged with the restored cards. If the restored collection must become the authoritative copy, force a one-way **Upload** on the first manual sync; **Download** replaces the restored local collection. Anki media sync is separate and always merges files, even during a one-way card sync. A different AnkiWeb account remains linked to the current profile; restoring this ZIP does not change its login. To inspect both collections without replacing the current one, restore into a fresh unsynced Anki profile first.

Common add-on paths:

| Platform | Incremento add-on path |
|---|---|
| macOS | `~/Library/Application Support/Anki2/addons21/incremento/` |
| Windows | `%APPDATA%\\Anki2\\addons21\\incremento\\` |
| Linux | `~/.local/share/Anki2/addons21/incremento/` |

## Notes

- The Anki package is generated from the currently open profile.
- The APKG and `user_files/<ProfileName>/` snapshot both cover the profile that was open when the backup started.
- The runtime folder is exported as a full profile snapshot so local PDFs, EPUBs, downloaded videos, writing files, and browser session data can be restored together.
- Legacy SimpleTex credentials and their temporary writes remain excluded. Local LaTeX-OCR software and model caches are outside the profile backup; run **Set up / repair local LaTeX-OCR** after moving to another computer.
- Disposable bookshelf preview files under `bookshelf_cover_cache/` are excluded; covers in Anki media and original PDF/EPUB documents remain included. Previews rebuild automatically after restore.
- The export is read-only. It does not delete or modify existing data.
- If the active Anki profile changes while export is running, Incremento aborts instead of combining two profiles.

MCP 1.4 full profile backups also retain the private semantic corpus (`mcp_semantic_index.json`), smart-list rules (`mcp_smart_lists.json`), OCR source fingerprints/text (`mcp_ocr_sources.json`), and compressed/native recovery assets under `mcp_undo_files/`. These contain private study content. Connection tokens remain excluded and must be paired again after restore. Installed OCR executables remain external dependencies and are not bundled.

## Reversible MCP exports and restores

`preview_operation` exposes selected APKG/CSV export, full backup ZIP export/restore, automatic backup policy, and privacy-safe support ZIP export. Outputs require new filenames and remain reversible through persistent MCP history. MCP-created full backups use the same native-compatible schema-2 format. Restore preflights/stages the ZIP, preserves the current MCP token, permissions, history and retained recovery assets, and checkpoints the collection, supplemental state, settings and affected files first. Undo/redo after restart uses retained bytes without rereading the source ZIP. Leave review and close writing editors before restoring; with a configured sync account, turn automatic collection and media sync off first. The MCP does not initiate sync. The bounded MCP restoration requires matching current supplemental schema; migrate older backups in a separate profile using the native restore workflow.

Native workflow limits are documented in **AI connections (MCP)** in `MANUAL.md`: full collection and file checkpoints have explicit count/byte ceilings and reject intervening edits. These retained collection packages and UI receipts contain private data and must not be shared as support artifacts.
