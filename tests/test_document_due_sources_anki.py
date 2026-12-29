"""Large reader extract lists still use Anki's native due and learning checks."""

from pathlib import Path
import subprocess
import sys
import textwrap


def test_large_pdf_and_epub_source_lists_keep_only_native_due_cards(tmp_path):
    script = textwrap.dedent("""
        from pathlib import Path
        import sys

        from anki.collection import Collection
        from backend import db
        from backend.epub_manager import get_due_epub_source_cards
        from backend.pdf_manager import get_due_pdf_source_cards

        root = Path(sys.argv[1])
        profile = "Synthetic"
        collection = Collection(str(root / "synthetic.anki2"))
        try:
            model = collection.models.by_name("Basic")
            note_ids = []
            for index in range(1100):
                note = collection.new_note(model)
                note.fields = [f"<b>Question {index}</b>", "Answer"]
                collection.add_note(note, 1)
                note_ids.append(note.id)
            cid = collection.db.scalar("SELECT id FROM cards WHERE nid=?", note_ids[-1])
            collection.db.execute("UPDATE cards SET type=2, queue=2, due=0, ivl=1 WHERE id=?", cid)
            suspended = collection.db.scalar("SELECT id FROM cards WHERE nid=?", note_ids[0])
            collection.db.execute("UPDATE cards SET type=2, queue=-1, due=1, ivl=1 WHERE id=?", suspended)
            supplemental = db.get_connection(str(root), profile)
            with supplemental:
                supplemental.executemany(
                    "INSERT INTO pdf_card_sources(pdf_card_id,page,note_id,excerpt) VALUES(1,2,?,'pdf')",
                    ((nid,) for nid in note_ids),
                )
                supplemental.executemany(
                    "INSERT INTO epub_card_sources(epub_card_id,section_index,note_id,excerpt) VALUES(2,3,?,'epub')",
                    ((nid,) for nid in note_ids),
                )
            for lookup, kind, owner, position in (
                (get_due_pdf_source_cards, "page", 1, 2),
                (get_due_epub_source_cards, "section_index", 2, 3),
            ):
                rows = lookup(str(root), profile, owner, position, col=collection)
                assert [row["card_id"] for row in rows] == [cid], rows
                assert rows[0][kind] == position
                assert rows[0]["title"] == "Question 1099"
                assert rows[0]["due_state"] == "due"
        finally:
            collection.close()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
