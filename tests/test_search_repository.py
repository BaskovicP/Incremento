import db
import search_repository

import pytest


def test_search_excerpt_rows_is_ranked_and_bounded(tmp_path):
    addon_dir = str(tmp_path)
    conn = db.get_connection(addon_dir, "Profile")
    conn.executemany(
        "INSERT INTO pdf_highlights(id, card_id, page, text) VALUES (?, ?, ?, ?)",
        [
            ("a", 1, 1, "prefix searchable material"),
            ("b", 2, 2, "searchable"),
            ("c", 3, 3, "unrelated"),
        ],
    )
    conn.commit()

    rows = search_repository.search_excerpt_rows(
        addon_dir, "Profile", "pdf_highlights", "search", limit=1
    )

    assert rows == [(2, 2, "searchable")]


@pytest.mark.parametrize("query", ["common četvrt", "četvrt", "strass"])
def test_excerpt_candidates_respect_unicode_and_later_query_terms(tmp_path, query):
    addon = str(tmp_path)
    conn = db.get_connection(addon, "Profile")
    conn.executemany(
        "INSERT INTO epub_highlights(id,card_id,section_index,text) VALUES (?,?,?,?)",
        ((str(index), 7, index, "Common introduction") for index in range(505)),
    )
    passage = "Common on Četvrtak, Straße"
    conn.execute(
        "INSERT INTO epub_highlights(id,card_id,section_index,text) VALUES (?,?,?,?)",
        ("match", 7, 505, passage),
    )
    conn.commit()

    assert search_repository.search_excerpt_rows(
        addon, "Profile", "epub_highlights", query, limit=1,
    ) == [(7, 505, passage)]


def test_document_preview_read_model(tmp_path):
    addon_dir = str(tmp_path)
    db.replace_pdf_text_index(addon_dir, "Profile", 7, ["one", "two"])
    db.replace_epub_text_index(
        addon_dir,
        "Profile",
        8,
        [("Start", "body")],
    )

    assert 7 in search_repository.pdf_candidate_card_ids(addon_dir, "Profile")
    assert search_repository.pdf_page_text(addon_dir, "Profile", 7, 2) == "two"
    assert search_repository.epub_section_text(addon_dir, "Profile", 8, 0) == (
        "Start",
        "body",
    )


def test_pdf_page_text_can_bound_hover_preview_reads(tmp_path):
    addon_dir = str(tmp_path)
    db.replace_pdf_text_index(addon_dir, "Profile", 7, ["0123456789"])

    assert search_repository.pdf_page_text(
        addon_dir,
        "Profile",
        7,
        1,
        max_chars=6,
    ) == "012345"


def test_epub_section_text_can_bound_annotation_preview_reads(tmp_path):
    addon_dir = str(tmp_path)
    db.replace_epub_text_index(addon_dir, "Profile", 8, [("Chapter", "0123456789")])

    assert search_repository.epub_section_text(addon_dir, "Profile", 8, 0, max_chars=6) == ("Chapter", "012345")


@pytest.mark.parametrize(
    ("insert_sql", "values", "kind", "expected"),
    [
        (
            "INSERT INTO pdf_card_sources(pdf_card_id, page, note_id, excerpt) "
            "VALUES (?, ?, ?, ?)",
            (7, 9, 101, "faithful PDF source"),
            "pdf_sources",
            (7, 9, "faithful PDF source", 101),
        ),
        (
            "INSERT INTO epub_card_sources(epub_card_id, section_index, note_id, excerpt) "
            "VALUES (?, ?, ?, ?)",
            (8, 2, 202, "faithful EPUB source"),
            "epub_sources",
            (8, 2, "faithful EPUB source", 202),
        ),
    ],
)
def test_source_search_rows_include_source_note_identity(
    tmp_path,
    insert_sql,
    values,
    kind,
    expected,
):
    addon_dir = str(tmp_path)
    conn = db.get_connection(addon_dir, "Profile")
    conn.execute(insert_sql, values)
    conn.commit()

    rows = search_repository.search_excerpt_rows(
        addon_dir,
        "Profile",
        kind,
        "faith",
    )

    assert rows == [expected]


@pytest.mark.parametrize("media,position", [("pdf", "page"), ("epub", "section_index")])
def test_highlight_search_finds_annotation_notes_and_preserves_location(tmp_path, media, position):
    addon_dir = str(tmp_path)
    conn = db.get_connection(addon_dir, "Profile")
    conn.execute(
        f"INSERT INTO {media}_highlights(id, card_id, {position}, text, note, color) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        ("diary", 7, 3, "A saved passage", "My thoughts about failure mode today", "green"),
    )
    conn.commit()

    rows = search_repository.search_excerpt_rows(
        addon_dir, "Profile", f"{media}_annotations", "failure mode"
    )

    assert rows == [(7, 3, "My thoughts about failure mode today", "A saved passage", "green", "")]
    assert search_repository.search_excerpt_rows(
        addon_dir, "OtherProfile", f"{media}_annotations", "failure mode"
    ) == []
    assert search_repository.search_excerpt_rows(
        addon_dir, "Profile", f"{media}_annotations", "absent phrase"
    ) == []

    # Highlight and annotation filters search independent fields.
    assert search_repository.search_excerpt_rows(
        addon_dir, "Profile", f"{media}_highlights", "failure mode"
    ) == []
    assert search_repository.search_excerpt_rows(
        addon_dir, "Profile", f"{media}_annotations", "saved passage"
    ) == []
    assert search_repository.search_excerpt_rows(
        addon_dir, "Profile", f"{media}_highlights", "saved passage"
    ) == [(7, 3, "A saved passage")]
