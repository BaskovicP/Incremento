"""Paired Incremento benchmarks. Run with the repo venv and two source roots."""

from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import importlib
from itertools import islice
import json
from pathlib import Path
import random
import sqlite3
from statistics import median
import struct
import sys
import tempfile
from time import perf_counter_ns
import tracemalloc
from types import ModuleType, SimpleNamespace

from anki.collection import Collection
from bs4 import BeautifulSoup
import pymupdf


MODULES = (
    "bookshelf_cover_cache", "config_service", "db", "document_library", "document_links",
    "document_statistics", "epub_manager", "notebook_citations", "paths",
    "pdf_context_snapshot", "pdf_manager", "reader_coverage", "supermemo_format",
)


def load_version(alias, root):
    package = ModuleType(alias)
    package.__path__ = [str(root)]
    sys.modules[alias] = package
    return SimpleNamespace(**{
        name: importlib.import_module(f"{alias}.backend.{name}") for name in MODULES
    })


def measure(name, before, after, before_result=lambda value: value, after_result=lambda value: value,
            *, repeats=7, loops=1, memory=False):
    first, second = before_result(before()), after_result(after())
    assert first == second, name
    pairs = []
    calls = (before, after)
    for trial in range(repeats):
        elapsed = [0, 0]
        for version in (trial % 2, 1 - trial % 2):
            start = perf_counter_ns()
            for _ in range(loops):
                calls[version]()
            elapsed[version] = (perf_counter_ns() - start) / loops / 1e6
        pairs.append(elapsed)
    old, new = (median(pair[version] for pair in pairs) for version in (0, 1))
    result = dict(name=name, before=old, after=new, pairs=pairs)
    if memory:
        peaks = []
        for func in calls:
            tracemalloc.start()
            func()
            peaks.append(tracemalloc.get_traced_memory()[1])
            tracemalloc.stop()
        result["peak_bytes"] = peaks
    print(json.dumps(result), flush=True)


def words(tokens):
    return [(i, 0, i + 1, 1, token, 0, 0, i) for i, token in enumerate(tokens)]


class FakePage:
    def __init__(self, tokens):
        self.words = words(tokens)

    def get_text(self, *_args, **_kwargs):
        return list(self.words)


class FakePdf:
    def __init__(self, pages):
        self.pages = pages

    def load_page(self, index):
        return self.pages[index]

    def __len__(self):
        return len(self.pages)

    def close(self):
        pass


def notebooks(baseline, changed, root):
    old, new = baseline.notebook_citations, changed.notebook_citations
    measure("Kindle: first page candidates in a 12,000-page PDF",
            lambda: old._page_candidates(400, 12_000)[:5],
            lambda: list(islice(new._page_candidates(400, 12_000), 5)))
    repeated = FakePage(["common", "phrase"] * 1600)
    following = FakePage(["the", "end"] + ["filler"] * 3198)
    measure("Kindle: build page word data",
            lambda: old._build_page_word_data(repeated, 0),
            lambda: new._build_page_word_data(repeated),
            lambda x: (x["raw_words"], [row["token"] for row in x["token_entries"]],
                       [row["word_index"] for row in x["token_entries"]]),
            lambda x: (x.raw_words, x.tokens, x.word_indexes), memory=True)
    old_page = old._build_page_word_data(repeated, 0)
    old_following = old._build_page_word_data(following, 1)
    new_page = new._build_page_word_data(repeated)
    new_following = new._build_page_word_data(following)
    measure("Kindle: first of 1,600 repeated phrases",
            lambda: old._find_page_matches(old_page, "common phrase"),
            lambda: new._first_page_match(new_page, ["common", "phrase"]),
            lambda x: [i for _, i in x[0]["word_refs"]], loops=20)
    measure("Kindle: phrase across two long pages",
            lambda: old._find_cross_page_matches(old_page, old_following, "phrase the end"),
            lambda: new._first_cross_page_match(new_page, new_following, ["phrase", "the", "end"]),
            lambda x: [i for page, i in x[0]["word_refs"] if page == 0], loops=40)

    notebook = root / "notebook.html"
    notebook.write_text("<html></html>")
    fake_path = root / "fixture.pdf"
    fake_path.touch()
    selected = [{"card_id": 1, "stored_filename": fake_path.name, "title": "Synthetic"}]
    basic_entries = [
        {"kind": "highlight", "ordinal": 2 * i, "page": i + 1, "color": "blue", "text": "synthetic quote"}
        for i in range(400)
    ]
    many_pages = [FakePage(["synthetic", "quote"] + ["text"] * 20) for _ in basic_entries]
    notes = [
        {"kind": "note", "ordinal": 2 * i + 1, "page": i + 1, "text": "margin note"}
        for i in range(len(basic_entries))
    ]
    for mod in (old, new):
        mod.load_highlights = lambda *_: []

    def fixture(module, entries, pages):
        def run():
            saved = {}
            module.add_highlight = lambda _a, _p, _cid, row: saved.__setitem__(row["id"], dict(row))
            report = module.import_notebook_citations(
                str(root), "Synthetic", str(notebook), selected, entries=entries,
                fitz_module=SimpleNamespace(open=lambda path: FakePdf(pages)),
                pdf_path_resolver=lambda _: str(fake_path),
            )
            return report, saved
        return run

    missing = [{"kind": "highlight", "ordinal": 1, "text": "specific absent phrase"}]
    historic = [FakePage(["plain", "text"] * 100) for _ in range(400)]
    measure("Kindle: search every page for an absent quote",
            fixture(old, missing, historic), fixture(new, missing, historic))
    measure("Kindle: 400 highlights with page notes",
            fixture(old, basic_entries + notes, many_pages), fixture(new, basic_entries + notes, many_pages))
    measure("Kindle: 400 highlights on their exact pages",
            fixture(old, basic_entries, many_pages), fixture(new, basic_entries, many_pages))

    old, new = baseline.pdf_context_snapshot, changed.pdf_context_snapshot
    exact_words = words(["filler"] * 14_000 + "passport detail found here at the end".split())
    fuzzy_words = words(("warm words with some noise and spaces " * 7 +
                         "anchor start river mountain blue deep green " +
                         "warm words with some noise and spaces " * 7).split())
    for name, tokens, excerpt in (
        ("no selected text", exact_words, ""),
        ("late exact passage", exact_words, "passport detail found here at the end"),
        ("fuzzy passage", fuzzy_words, "anchor start river mountain brown deep green"),
    ):
        measure(f"PDF context: {name}", lambda: old._matched_word_indexes(tokens, excerpt),
                lambda: new._matched_word_indexes(tokens, excerpt), loops=2)


def library(baseline, changed, root):
    profile = "Synthetic"
    fixture = root / "library"
    fixture.mkdir()
    with tempfile.TemporaryDirectory(dir=root) as runtime:
        col = Collection(str(Path(runtime) / "library.anki2"))
        try:
            models = {}
            for kind in ("PDF", "EPUB"):
                model = col.models.new(f"Incremento {kind}")
                for label in ("Title", f"{kind}_Filename"):
                    col.models.add_field(model, col.models.new_field(label))
                for i in range(4):
                    template = col.models.new_template(f"Card {i}")
                    template["qfmt"] = "{{Title}}" + f"<span>{i}</span>"
                    template["afmt"] = "{{FrontSide}}"
                    col.models.add_template(model, template)
                col.models.add(model)
                models[kind] = model
            ids, note_ids = defaultdict(list), []
            for kind, model in models.items():
                for index in range(300):
                    note = col.new_note(model)
                    note.fields = [f"Library & notes {index}" if index % 20 == 0 else f"Library {index}",
                                   f"book{index % 80}.{kind.lower()}"]
                    col.add_note(note, 1)
                    ids[kind].append(col.db.scalar("SELECT min(id) FROM cards WHERE nid=?", note.id))
                    note_ids.append(note.id)
            pdf_root = baseline.paths.get_pdf_dir(str(fixture), profile)
            pdf_root.mkdir(parents=True)
            pdf = pymupdf.open()
            for _ in range(10):
                pdf.new_page()
            pdf_bytes = pdf.tobytes()
            pdf.close()
            epub_root = baseline.paths.get_epub_extract_root(str(fixture), profile)
            metadata = json.dumps({"sections": [{"text": "Text " * 750}] * 70})
            for index in range(80):
                (pdf_root / f"book{index}.pdf").write_bytes(pdf_bytes)
                path = epub_root / f"book{index}.epub"
                path.mkdir(parents=True)
                (path / "metadata.json").write_text(metadata)
            for mod in (baseline, changed):
                supplemental = mod.db.get_connection(str(fixture), profile)
                with supplemental:
                    supplemental.executemany("INSERT OR REPLACE INTO pdf_progress(card_id,read_page) VALUES(?,2)",
                                            ((cid,) for cid in ids["PDF"]))
                    supplemental.executemany(
                        "INSERT OR REPLACE INTO epub_progress(card_id,read_section_index) VALUES(?,2)",
                        ((cid,) for cid in ids["EPUB"]),
                    )

            old, new = baseline.document_statistics, changed.document_statistics
            for kind in ("PDF", "EPUB"):
                selected = ids[kind]
                measure(f"Statistics: refresh {kind} document progress",
                        lambda: old.document_progress_from_collection(col, str(fixture), profile, card_ids=selected),
                        lambda: new.document_progress_from_collection(col, str(fixture), profile, card_ids=selected))
                assert old.document_progress_from_collection(col, str(fixture), profile, card_ids=selected)
            title = "Synthetic historical reading library title"
            measure("Statistics: plain document title",
                    lambda: BeautifulSoup(title, "html.parser").get_text(" ", strip=True),
                    lambda: new._display_title(title), loops=2000)
            for kind in ("pdf", "epub"):
                conn = baseline.db.get_connection(str(fixture), profile)
                selected = ids[kind.upper()][:200]
                cols = new._PROGRESS_COLUMNS[kind]
                def relevant(rows):
                    return {cid: {key: item[key] for key in cols} for cid, item in rows.items()}
                measure(f"Statistics: {kind.upper()} progress column projection",
                        lambda: old._progress_rows(conn, kind + "_progress", selected),
                        lambda: new._progress_rows(conn, kind, selected), relevant, loops=20)

            old, new = baseline.document_library, changed.document_library
            measure("Bookshelf: lowest live card per document note",
                    lambda: list(old.load_document_notes(col, note_ids)),
                    lambda: list(new.load_document_notes(col, note_ids)),
                    lambda rows: [vars(row) for row in rows], lambda rows: [vars(row) for row in rows])
            # Use a count below the legacy OR-expression limit for paired timing.
            note_ids = note_ids[:450]
            marks = ",".join("?" for _ in note_ids)
            col.db.execute(f"UPDATE cards SET type=2,queue=2,due=0,ivl=1 WHERE nid IN ({marks})", *note_ids)
            conn = baseline.db.get_connection(str(fixture), profile)
            with conn:
                conn.executemany(
                    "INSERT INTO pdf_card_sources(pdf_card_id,page,note_id,excerpt) VALUES(1,2,?,'pdf')",
                    ((nid,) for nid in note_ids),
                )
                conn.executemany(
                    "INSERT INTO epub_card_sources(epub_card_id,section_index,note_id,excerpt) VALUES(2,3,?,'epub')",
                    ((nid,) for nid in note_ids),
                )
            for kind, owner, position in (("pdf", 1, 2), ("epub", 2, 3)):
                old = getattr(getattr(baseline, f"{kind}_manager"), f"get_due_{kind}_source_cards")
                new = getattr(getattr(changed, f"{kind}_manager"), f"get_due_{kind}_source_cards")
                measure(f"{kind.upper()} due extracts: 450 source notes and 1,800 eligible cards",
                        lambda: old(str(fixture), profile, owner, position, col=col),
                        lambda: new(str(fixture), profile, owner, position, col=col))
                assert len(new(str(fixture), profile, owner, position, col=col)) == 1800
        finally:
            col.close()


def storage(baseline, changed, root):
    profile, location = "Synthetic", str(root)
    conn = baseline.db.get_connection(location, profile)
    old, new = baseline.reader_coverage, changed.reader_coverage
    def report(mod, lengths):
        return mod.coverage_summary(location, profile, "epub", 5, "book.epub",
                                    lengths=lengths, legacy_read=7, _connection=conn)
    lengths = (1500, 3000, 1200) * 1500
    measure("Coverage: unread tail after first EPUB sections",
            lambda: report(old, lengths), lambda: report(new, lengths))
    measure("Coverage: parse empty range lists",
            lambda: old._ranges("[]"), lambda: new._ranges("[]"), loops=10_000)
    def repeated(mod):
        mod.record_coverage(location, profile, "pdf", 11, "book.pdf", position=0, start=1, end=2)
        return mod.coverage_summary(location, profile, "pdf", 11, "book.pdf", total=10)
    measure("Coverage: repeat observation of an already-viewed page",
            lambda: repeated(old), lambda: repeated(new), loops=140)

    with conn:
        conn.executemany(
            "INSERT INTO document_links(source_card_id,source_kind,source_page,target_card_id,target_page,target_scroll) "
            "VALUES(?,'pdf',1,21,3,0)",
            ((cid,) for cid in range(300, 500)),
        )
        conn.executemany(
            "INSERT INTO document_links(source_card_id,source_kind,source_page,target_card_id,target_page,target_scroll) "
            "VALUES(21,'pdf',3,?,2,0)",
            ((cid,) for cid in range(600, 800)),
        )
    measure("PDF page links: combine two full endpoint lists",
            lambda: baseline.document_links.list_pdf_page_links(location, profile, 21, 3),
            lambda: changed.document_links.list_pdf_page_links(location, profile, 21, 3), loops=15)
    page_text = ("one \t two three four five " * 100).strip()
    pages = [page_text] * 1200 + ["one rareword two"]
    baseline.db.replace_pdf_text_index(location, profile, 51, pages)
    measure("PDF Find: single uncommon term over 1,201 pages",
            lambda: baseline.db.search_pdf_text_index_for_card(location, profile, 51, "rareword"),
            lambda: changed.db.search_pdf_text_index_for_card(location, profile, 51, "rareword"))
    settings(baseline, changed, root)

    old, new = baseline.bookshelf_cover_cache, changed.bookshelf_cover_cache
    pixels = bytes((0, 127, 255, 255)) * 160 * 320
    measure("Cover cache: checksum full-size RGBA preview",
            lambda: old._checksum(160, 320, pixels), lambda: new._checksum(160, 320, pixels),
            loops=120, memory=True)
    key = ["synthetic", 50]
    assert old.write(location, profile, key, 160, 320, pixels)
    measure("Cover cache: read and validate RGBA preview",
            lambda: old.read(location, profile, key), lambda: new.read(location, profile, key),
            loops=70, memory=True)
    for index in range(165):
        old.write(location, profile, ["small", index], 16, 16, pixels[:1024])
    def publish(mod):
        assert mod.write(location, profile, key, 160, 320, pixels)
        return hashlib.sha256(mod.read(location, profile, key)[2]).digest()
    measure("Cover cache: publish RGBA preview in populated folder",
            lambda: publish(old), lambda: publish(new), loops=15, memory=True)


def settings(baseline, changed, _root):
    config = json.loads((Path(__file__).parents[2] / "config.json").read_text())
    config["dialog"]["day_end_time"] = "05:30"
    config["scheduler_presets"] = {
        f"Preset {index}": {"tag_rows": [{"tag": f"tag{tag}", "weight": 4} for tag in range(60)],
                            "session_card_count": index + 1}
        for index in range(70)
    }
    config["profiles"] = json.loads(json.dumps(config["scheduler_presets"]))
    measure("Settings: normalize 70 saved scheduler presets",
            lambda: baseline.config_service.normalize_config(config),
            lambda: changed.config_service.normalize_config(config))


def supermemo(baseline, changed, root):
    old, new = baseline.supermemo_format, changed.supermemo_format
    text = ("Readable Unicode quotes ‘piñata’ in the imported body.\r\n" * 8000) + "\x01"
    measure("SuperMemo: clean large registry text field",
            lambda: old._clean_text(text), lambda: new._clean_text(text))
    record = text.encode("utf-8") + struct.pack("<BI", 0, 17) + b"\0"
    measure("SuperMemo: validate and decode a large registry value",
            lambda: old._decode_registry_text(record, 1, len(record), 17),
            lambda: new._decode_registry_text(record, 1, len(record), 17), memory=True)
    candidates = [f"Document source phrase {i} from registry component" for i in range(3500)]
    measure("SuperMemo: choose first shortest title candidate",
            lambda: old._best_title(candidates, "fallback"), lambda: new._best_title(candidates, "fallback"))
    history = root / "history.dat"
    rng = random.Random(21)
    with history.open("wb") as stream:
        for index in range(50_000):
            stream.write(struct.pack("<IHHHd6xBh11xB", rng.randrange(1, 5001), 2, 0, 7,
                                     45_000 + index / 3600, 4, 5000, 90))
    measure("SuperMemo: read 50,000 review history records",
            lambda: old._parse_history(history, 5000), lambda: new._parse_history(history, 5000),
            lambda rows: {cid: [vars(row) for row in group] for cid, group in rows.items()},
            lambda rows: {cid: [vars(row) for row in group] for cid, group in rows.items()})
    data = b"\0" * (118 * 120_000)
    def parse_records(mod):
        records = mod._fixed_records(data, 118, 120_000, "ElementInfo.dat")
        return sum(record[0] for record in records)
    measure("SuperMemo: stream 120,000 fixed element records",
            lambda: parse_records(old), lambda: parse_records(new), memory=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--group", choices=("notebooks", "library", "storage", "supermemo", "settings"))
    args = parser.parse_args()
    baseline = load_version("perf_before", args.before.resolve())
    changed = load_version("perf_after", args.after.resolve())
    with tempfile.TemporaryDirectory(prefix="incremento-perf-fixtures-") as path:
        root = Path(path)
        groups = (settings,) if args.group == "settings" else (notebooks, library, storage, supermemo)
        for group in groups:
            if args.group and group.__name__ != args.group:
                continue
            directory = root / group.__name__
            directory.mkdir()
            group(baseline, changed, directory)


if __name__ == "__main__":
    main()
