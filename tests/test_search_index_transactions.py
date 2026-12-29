"""Each index replacement preserves previous text and its optional FTS mirror on failure."""

from contextlib import closing
import sqlite3

import pytest

import db
from paths import get_db_path


@pytest.fixture(params=["pdf", "epub", "ocr"])
def index(request, tmp_path):
    kind = request.param
    addon, profile = str(tmp_path), "Fixture"
    conn = db.get_connection(addon, profile)
    if kind == "pdf":
        table, mirror = "pdf_text_index", "pdf_text_fts"
        def replace(texts):
            db.replace_pdf_text_index(addon, profile, 7, texts)
    elif kind == "epub":
        table, mirror = "epub_text_index", "epub_text_fts"
        def replace(texts):
            db.replace_epub_text_index(addon, profile, 7, [("", text) for text in texts])
    else:
        table, mirror = "note_ocr_index", "note_ocr_fts"
        def replace(texts):
            db.replace_note_ocr_index(addon, profile, 7, [8], [(f"{i}.png", text) for i, text in enumerate(texts)])

    replace(["original"])
    with closing(sqlite3.connect(get_db_path(addon, profile))) as reader:
        yield conn, reader, table, mirror, replace
    db.close_connection(addon, profile)


@pytest.mark.parametrize("nested", [False, True])
def test_failed_replacement_survives_unrelated_commit(index, nested):
    conn, reader, table, mirror, replace = index
    conn.execute(f"CREATE TEMP TRIGGER reject_text BEFORE INSERT ON {table} WHEN NEW.text='rejected' "
                 "BEGIN SELECT RAISE(ABORT, 'injected failure'); END")
    if nested:
        conn.execute("INSERT INTO priorities VALUES (1, 2)")
    with pytest.raises(sqlite3.IntegrityError, match="injected failure"):
        replace(["partial", "rejected"])
    assert conn.in_transaction is nested
    conn.execute("INSERT INTO priorities VALUES (3, 4)")
    conn.commit()
    assert reader.execute(f"SELECT text FROM {table}").fetchall() == [("original",)]
    if reader.execute("SELECT 1 FROM sqlite_master WHERE name=?", (mirror,)).fetchone():
        for term, count in (("original", 1), ("partial", 0)):
            assert reader.execute(f"SELECT count(*) FROM {mirror} WHERE {mirror} MATCH ?", (term,)).fetchone() == (count,)
    assert reader.execute("SELECT count(*) FROM priorities").fetchone() == (2 if nested else 1,)


def test_successful_replacement_joins_outer_work_without_committing_it(index):
    conn, reader, table, _, replace = index
    conn.execute("INSERT INTO priorities VALUES(1, 2)")
    replace(["changed"])
    assert conn.in_transaction
    assert conn.execute(f"SELECT text FROM {table}").fetchone() == ("changed",)
    assert reader.execute(f"SELECT text FROM {table}").fetchone() == ("original",)
    conn.rollback()
    assert conn.execute(f"SELECT text FROM {table}").fetchone() == ("original",)
    assert reader.execute("SELECT count(*) FROM priorities").fetchone() == (0,)


def test_epub_deferred_replacement_can_be_rolled_back_by_its_file_importer(tmp_path):
    addon = str(tmp_path)
    conn = db.get_connection(addon, "Fixture")
    try:
        db.replace_epub_text_index(addon, "Fixture", 7, [("", "original")])
        db.replace_epub_text_index(addon, "Fixture", 7, [("", "pending")], commit=False)
        assert conn.in_transaction
        conn.rollback()
        assert db.search_epub_text_index(addon, "Fixture", "original") == [(7, 0, "", "original")]
    finally:
        db.close_connection(addon, "Fixture")


@pytest.mark.parametrize("kind", ["pdf", "epub", "ocr"])
def test_invalid_replacement_input_cannot_erase_existing_text(tmp_path, kind):
    addon, profile = str(tmp_path), "Fixture"
    conn = db.get_connection(addon, profile)
    try:
        if kind == "pdf":
            db.replace_pdf_text_index(addon, profile, 7, ["original"])
            def invalid():
                db.replace_pdf_text_index(addon, profile, 7, ["partial", object()])
            search = db.search_pdf_text_index
        elif kind == "epub":
            db.replace_epub_text_index(addon, profile, 7, [("", "original")])
            def invalid():
                db.replace_epub_text_index(addon, profile, 7, [("", "partial"), ("missing text",)], commit=False)
            search = db.search_epub_text_index
        else:
            db.replace_note_ocr_index(addon, profile, 7, [8], [("image.png", "original")])
            def invalid():
                db.replace_note_ocr_index(addon, profile, 7, ["invalid"], [])
            search = db.search_note_ocr_index
        with pytest.raises((ValueError, AttributeError)):
            invalid()
        conn.execute("INSERT INTO priorities VALUES (5, 82)")
        conn.commit()
        assert len(search(addon, profile, "original")) == 1
        assert search(addon, profile, "partial") == []
    finally:
        db.close_connection(addon, profile)
