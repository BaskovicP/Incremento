import db
from threading import Event
from concurrent.futures import CancelledError
from functools import partial
from unicodedata import normalize
import pytest


def test_compiled_search_keeps_phrase_prefix_unicode_and_repeated_term_semantics():
    texts = ["alpha beta", "alpha something beta", "beta alpha", "alphabet betamax", "Straße café", "alpha alpha"]
    for query in ["alpha beta", "strass caf", "alpha alpha", "missing"]:
        expected = [db.search_text_match_score(text, query) for text in texts]
        compiled = db.CompiledSearch(query)
        assert [db.search_text_match_score(text, compiled) for text in texts] == expected
        assert compiled.terms == tuple(db.split_search_terms(query))


def test_unordered_match_assigns_a_narrow_prefix_before_its_overlapping_broad_prefix():
    assert db.search_text_match_score("cardinal careful", "car cardinal") == (2, 1, 0, 2)
    assert db.search_text_match_score("cardinal only", "car cardinal") is None


def test_index_query_handles_a_combining_character_that_folds_into_a_letter(tmp_path):
    addon = str(tmp_path)
    db.replace_pdf_text_index(addon, "A", 10, ["ιa"])
    assert db.search_pdf_text_index(addon, "A", "\u0345a") == [(10, 1, "ιa")]


def test_search_streams_candidates_and_retains_only_requested_ranking(tmp_path, monkeypatch):
    addon = str(tmp_path)
    db.replace_pdf_text_index(addon, "A", 1, [f"alpha beta word {i}" for i in range(1000)])
    conn = db.get_connection(addon, "A")
    class Cursor:
        def __init__(self, cursor): self.cursor = cursor
        def fetchone(self): return self.cursor.fetchone()
        def fetchall(self): raise AssertionError("eager candidate materialization")
        def fetchmany(self, amount):
            assert amount <= 128
            return self.cursor.fetchmany(amount)
    class Connection:
        def execute(self, *args): return Cursor(conn.execute(*args))
        def set_progress_handler(self, *args): return conn.set_progress_handler(*args)
    monkeypatch.setattr(db, "get_connection", lambda *args: Connection())
    result = db.search_pdf_text_index(addon, "A", "alpha beta", limit=10)
    assert len(result) == 10
    cancel = Event()
    query = db.CompiledSearch("alpha", cancel=cancel)
    cancel.set()
    with pytest.raises(CancelledError):
        db.search_pdf_text_index(addon, "A", query)


def test_bounded_ranking_matches_stable_sort_with_ties_and_repeated_terms():
    values = [(i % 5, i % 3, i) for i in reversed(range(300))]
    ranking = db._BoundedSearchRanking(17, key=lambda value: value[:2])
    for value in values:
        ranking.append(value)
    assert ranking[:] == sorted(values, key=lambda value: value[:2])[:17]


def test_ranking_honors_an_explicit_large_result_limit():
    ranking = db._BoundedSearchRanking(30001, key=lambda value: value)
    for value in range(30002):
        ranking.append(value)
    assert ranking[:] == list(range(30001))


def test_scoring_does_not_normalize_whitespace_twice(monkeypatch):
    # Regex word extraction already ignores whitespace; avoid allocating a
    # second page-sized normalized string during each candidate score.
    query = db.CompiledSearch("ALPH bet")
    original = db.normalize_search_text
    def normalize(text):
        assert len(text) < 100, "candidate text normalized a second time"
        return original(text)
    monkeypatch.setattr(db, "normalize_search_text", normalize)
    assert query.score("alpha\t\nbeta " + "tail "*1000) == (0, 1, 0, 1002)


@pytest.mark.parametrize("source", ["pdf", "epub", "epub_card", "ocr"])
def test_plain_document_search_finds_compound_unicode_query_after_common_first_word(tmp_path, monkeypatch, source):
    addon = str(tmp_path)
    monkeypatch.setattr(db, "_fts_table_available", lambda *_args: False)
    text = "Common Četvrtak Straße"
    entries = ["Common introduction"] * 505 + [text]
    query = "common četvrt strass"
    if source == "pdf":
        db.replace_pdf_text_index(addon, "A", 10, entries)
        result = db.search_pdf_text_index(addon, "A", query, limit=1)
        expected = [(10, 506, text)]
    elif source == "ocr":
        db.replace_note_ocr_index(addon, "A", 30, [10], [(f"{i:04d}", entry) for i, entry in enumerate(entries)])
        result = db.search_note_ocr_index(addon, "A", query, limit=1)
        expected = [(30, 10, "0505", text)]
    else:
        db.replace_epub_text_index(addon, "A", 10, [("", entry) for entry in entries])
        if source == "epub":
            result = db.search_epub_text_index(addon, "A", query, limit=1)
            expected = [(10, 505, "", text)]
        else:
            result = db.search_epub_text_index_for_card(addon, "A", 10, query, limit=1)
            expected = [(505, "", text)]

    assert result == expected


@pytest.mark.parametrize("use_fts", [True, False], ids=["fts", "ordinary"])
@pytest.mark.parametrize("source", ["pdf", "epub", "epub_card", "ocr"])
def test_document_search_matches_literal_casefold_expansions_and_canonical_accents(tmp_path, monkeypatch, source, use_fts):
    addon = str(tmp_path)
    conn = db.get_connection(addon, "A")
    if use_fts and not db._fts_table_available(conn, "pdf_text_fts"):
        pytest.skip("SQLite build has no FTS5")
    if not use_fts:
        monkeypatch.setattr(db, "_fts_table_available", lambda *_: False)
    texts = ["Straße ulica", "STRASSE ulica", "Straße drugdje", "Četvrtak šuma",
             normalize("NFD", "Četvrtak šuma"), "četka sama", "İstanbul grad"]
    if source == "pdf":
        db.replace_pdf_text_index(addon, "A", 10, texts)
        run = partial(db.search_pdf_text_index, addon, "A")
    elif source == "ocr":
        db.replace_note_ocr_index(addon, "A", 11, [10], [(f"pic{i}", s) for i, s in enumerate(texts)])
        run = partial(db.search_note_ocr_index, addon, "A")
    else:
        db.replace_epub_text_index(addon, "A", 10, [("", s) for s in texts])
        if source == "epub":
            run = partial(db.search_epub_text_index, addon, "A")
        else:
            run = partial(db.search_epub_text_index_for_card, addon, "A", 10)
    for query, matching in [("Straße uli", texts[:2]), ("Četvr šum", texts[3:5]),
                            (normalize("NFD", "Četvr šum"), texts[3:5]), ("İstanbul", texts[6:])]:
        assert [row[-1] for row in run(query)] == matching


def test_two_prefix_ranking_avoids_repeated_full_scans_for_reverse_order(monkeypatch):
    checks = []

    class Word(str):
        def startswith(self, prefix):
            checks.append(prefix)
            return super().startswith(prefix)

    query = db.CompiledSearch("alpha beta")
    words = [Word("beta")] + [Word("middle")] * 1000 + [Word("alphabet")]
    monkeypatch.setattr(db, "_SEARCH_WORD_RE", type("Words", (), {"findall": lambda self, text: words})())
    assert query.score("synthetic") == (2, 1001, 0, 1002)
    assert len(checks) <= 2 * len(words)


@pytest.mark.parametrize("query,text,expected", [
    ("car cardinal", "cardinal careful", (2, 1, 0, 2)),
    ("car cardinal", "cardinal word cardinal", (1, 2, 0, 3)),
    ("cardinal car", "cardinal only", None),
    ("alpha alpha", "alpha word alphabet alpha", (0, 1, 2, 4)),
    ("aa bb", "aa other bb aa bb", (0, 1, 3, 5)),
    ("alpha beta gamma", "alpha alpha beta gamma", (0, 2, 1, 4)),
])
def test_prefix_ranking_keeps_first_match_and_distinct_token_rules(query, text, expected):
    assert db.CompiledSearch(query).score(text) == expected
