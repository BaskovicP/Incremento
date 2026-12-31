from types import SimpleNamespace
import sqlite3
from pdf_source_index import PdfSourceIndex
from pdf_manager import PDF_COVER_FIELD


def test_source_lookup_batches_notes_and_preserves_exact_and_unique_fuzzy_matches():
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        "CREATE TABLE cards(id INTEGER,nid INTEGER); CREATE TABLE notes(id INTEGER,mid INTEGER,flds TEXT);"
    )
    filenames = ["paper-" + "a" * 32 + ".pdf", "paper-" + "b" * 32 + ".pdf", "unique-" + "c" * 32 + ".pdf"]
    for i, filename in enumerate(filenames, 1):
        conn.execute("INSERT INTO notes VALUES(?,?,?)", (i, 10, f"Title {i}\x1f{filename}\x1fcover-{i}.png"))
        conn.execute("INSERT INTO cards VALUES(?,?)", (i, i))
    calls = []

    def all_rows(query, *args):
        calls.append(query)
        return conn.execute(query, args).fetchall()

    col = SimpleNamespace(
        find_cards=lambda query: [1, 2, 3],
        db=SimpleNamespace(all=all_rows),
        models=SimpleNamespace(
            get=lambda mid: {"flds": [{"name": name} for name in ("Title", "PDF_Filename", PDF_COVER_FIELD)]}
        ),
        get_note=lambda *_: (_ for _ in ()).throw(AssertionError("per-note lookup")),
    )
    index = PdfSourceIndex.build(col)
    assert index.get(filenames[1]) == (2, "Title 2", "cover-2.png")
    assert index.get("paper.pdf") is None
    assert index.get("unique.pdf")[0] == 3
    assert index.get("missing.pdf") is None
    for _ in range(1000):
        index.get(filenames[0])
    assert len(calls) == 1
