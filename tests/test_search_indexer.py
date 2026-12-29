import db
import search_indexer
from concurrent.futures import CancelledError
import hashlib
import json

from paths import get_mcp_library_path


def test_pdf_indexer_persists_state_and_skips_unchanged_file(tmp_path):
    addon_dir = str(tmp_path / "addon")
    pdf = tmp_path / "sample.pdf"
    pdf.write_bytes(b"pdf")
    calls = []

    def extract(path, **_kwargs):
        calls.append(path)
        return ["searchable page"]

    first = search_indexer.index_pdf_documents(
        addon_dir, "Profile", [(10, str(pdf))], extractor=extract
    )
    second = search_indexer.index_pdf_documents(
        addon_dir, "Profile", [(10, str(pdf))], extractor=extract
    )

    assert first.indexed == 1
    assert second.skipped == 1
    assert calls == [str(pdf)]
    assert db.search_pdf_text_index(addon_dir, "Profile", "searchable")[0][:2] == (10, 1)


def test_pdf_indexer_honors_cancellation_between_files(tmp_path):
    addon_dir = str(tmp_path / "addon")
    documents = []
    for index in range(2):
        path = tmp_path / f"{index}.pdf"
        path.write_bytes(b"pdf")
        documents.append((index + 1, str(path)))
    calls = []
    completed = []

    def extract(path, **_kwargs):
        calls.append(path)
        return ["text"]

    result = search_indexer.index_pdf_documents(
        addon_dir,
        "Profile",
        documents,
        extractor=extract,
        progress=lambda position, _total: completed.append(position),
        cancelled=lambda: completed == [1],
    )

    assert result.cancelled is True
    assert result.indexed == 1
    assert len(calls) == 1
    assert completed == [1]


def test_forced_pdf_index_reextracts_unchanged_file(tmp_path):
    addon_dir = str(tmp_path / "addon")
    pdf = tmp_path / "sample.pdf"
    pdf.write_bytes(b"pdf")
    calls = []

    def extract(path, **_kwargs):
        calls.append(path)
        return [f"version {len(calls)}"]

    search_indexer.index_pdf_documents(
        addon_dir, "Profile", [(10, str(pdf))], extractor=extract
    )
    search_indexer.index_pdf_documents(
        addon_dir,
        "Profile",
        [(10, str(pdf))],
        extractor=extract,
        force=True,
    )

    assert len(calls) == 2
    assert "version 2" in db.search_pdf_text_index(
        addon_dir, "Profile", "version"
    )[0][2]


def test_legacy_index_without_source_signature_is_refreshed_once(tmp_path):
    addon_dir = str(tmp_path / "addon")
    pdf = tmp_path / "sample.pdf"
    pdf.write_bytes(b"new pdf")
    db.replace_pdf_text_index(addon_dir, "Profile", 10, ["stale legacy text"])
    calls = []

    def extract(path, **_kwargs):
        calls.append(path)
        return ["fresh indexed text"]

    first = search_indexer.index_pdf_documents(
        addon_dir,
        "Profile",
        [(10, str(pdf))],
        extractor=extract,
    )
    second = search_indexer.index_pdf_documents(
        addon_dir,
        "Profile",
        [(10, str(pdf))],
        extractor=extract,
    )

    assert first.indexed == 1
    assert second.skipped == 1
    assert calls == [str(pdf)]
    assert db.search_pdf_text_index(
        addon_dir, "Profile", "fresh"
    )[0][2] == "fresh indexed text"


def test_cancel_during_extraction_preserves_previous_index_and_retry_state(tmp_path):
    addon_dir = str(tmp_path / "addon")
    path = tmp_path / "large.pdf"
    path.write_bytes(b"pdf")
    db.replace_pdf_text_index(addon_dir, "Profile", 10, ["previous searchable text"])
    stopped = False

    def extract(_path, *, cancelled, **_kwargs):
        nonlocal stopped
        stopped = True
        assert cancelled()
        raise CancelledError()

    result = search_indexer.index_pdf_documents(
        addon_dir, "Profile", [(10, str(path))], extractor=extract,
        cancelled=lambda: stopped, force=True,
    )
    assert result.cancelled
    assert result.failed == result.indexed == 0
    assert db.search_pdf_text_index(addon_dir, "Profile", "previous")[0][2] == "previous searchable text"
    assert db.get_connection(addon_dir, "Profile").execute(
        "SELECT status FROM document_index_state WHERE card_id=10"
    ).fetchone() is None


def test_failed_native_extraction_preserves_searchable_pages_and_retries_later(tmp_path):
    addon = str(tmp_path / "addon")
    path = tmp_path / "unreadable.pdf"
    path.write_bytes(b"not a PDF document")
    db.replace_pdf_text_index(addon, "Profile", 10, ["previous searchable text"])

    result = search_indexer.index_pdf_documents(addon, "Profile", [(10, str(path))])

    assert result.failed == 1 and result.indexed == 0
    assert db.search_pdf_text_index(addon, "Profile", "previous") == [(10, 1, "previous searchable text")]
    assert db.get_connection(addon, "Profile").execute(
        "SELECT status FROM document_index_state WHERE card_id=10"
    ).fetchone() == ("error",)
    assert search_indexer.index_pdf_documents(addon, "Profile", [(10, str(path))]).skipped == 1


def test_reindex_retains_verified_ocr_for_pages_with_no_extracted_text_rows(tmp_path):
    addon = str(tmp_path / "addon")
    path = tmp_path / "scanned.pdf"
    path.write_bytes(b"scan fixture")
    registry = get_mcp_library_path(addon, "Profile", "ocr")
    registry.parent.mkdir(parents=True)
    registry.write_text(json.dumps({"version": 1, "pdfs": {"10": {
        "hash": hashlib.sha256(path.read_bytes()).hexdigest(),
        "texts": {"3": "Golden OCR words"},
    }}}))

    result = search_indexer.index_pdf_documents(
        addon, "Profile", [(10, str(path))], extractor=lambda *_args, **_kwargs: [],
    )

    assert result.indexed == 1
    assert db.search_pdf_text_index(addon, "Profile", "golden") == [(10, 3, "Golden OCR words")]


def test_already_cancelled_pdf_worker_leaves_the_profile_database_unopened(tmp_path):
    from paths import get_db_path

    addon = str(tmp_path / "addon")
    result = search_indexer.index_pdf_documents(
        addon, "Retired", [(1, str(tmp_path / "gone.pdf"))], cancelled=lambda: True,
    )
    assert result.cancelled and result.indexed == result.failed == 0
    assert not get_db_path(addon, "Retired").exists()


def test_cancellation_after_last_pdf_page_keeps_prior_index_and_signature(tmp_path, monkeypatch):
    from threading import Event

    addon = str(tmp_path / "addon")
    path = tmp_path / "source.pdf"
    path.write_bytes(b"first version")
    first = search_indexer.index_pdf_documents(
        addon, "Fixture", [(5, str(path))], extractor=lambda *args, **kw: ["Previously indexed page"],
    )
    assert first.indexed == 1
    conn = db.get_connection(addon, "Fixture")
    query = "SELECT * FROM document_index_state WHERE card_id = 5"
    previous_state = conn.execute(query).fetchone()
    path.write_bytes(b"replacement version")
    stop = Event()

    def complete_ocr(*_args):
        stop.set()
        return {}

    monkeypatch.setattr(search_indexer, "load_pdf_ocr_overrides", complete_ocr)
    result = search_indexer.index_pdf_documents(
        addon, "Fixture", [(5, str(path))], force=True, cancelled=stop.is_set,
        extractor=lambda *args, **kw: ["Unpublished replacement"],
    )
    assert result.cancelled and result.indexed == result.failed == 0
    assert conn.execute(query).fetchone() == previous_state
    assert db.search_pdf_text_index(addon, "Fixture", "Previously") == [(5, 1, "Previously indexed page")]
