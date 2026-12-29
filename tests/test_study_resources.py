from types import SimpleNamespace
from pathlib import Path
import json

import pytest

import db
from paths import get_pdf_dir, get_videos_dir
from recording_links import add_recording_link
from study_resources import resolve_recording, load_card_resources, source_locations


class Note(dict):
    def __init__(self, kind, **fields):
        super().__init__(fields)
        self.kind = kind
        self.fields = list(fields.values())
    def note_type(self):
        return {"name": self.kind}


class Collection:
    def __init__(self, notes, media=None):
        self.notes = notes
        self.media = SimpleNamespace(dir=lambda: str(media))
    def get_card(self, cid):
        if cid not in self.notes:
            raise KeyError(cid)
        return SimpleNamespace(id=cid, nid=cid * 10, note=lambda: self.notes[cid])
    def get_note(self, nid):
        return self.notes[nid // 10]


@pytest.mark.parametrize(('kind', 'tags', 'fields', 'config', 'expected'), [
    ('Basic', [], {}, {}, False),
    ('Cloze', ['biology'], {}, {}, False),
    ('Basic', [], {'Incremento_Source_Type': '', 'Incremento_Parent_Card_ID': ''}, {}, False),
    ('Incremento PDF', [], {}, {'topic_card_types': {'pdf_epub': False}}, True),
    ('Incremento Web', [], {}, {}, True),
    ('Incremento Audio', [], {}, {}, True),
    ('Basic', ['ToPiC'], {}, {}, True),
    ('Basic', ['ItEm'], {}, {}, True),
    ('Cloze', ['study'], {}, {'add_card_item_tags': ['study']}, True),
    ('Basic', ['reading'], {}, {'topic_card_tags': ['reading']}, True),
    ('Basic', [], {'Incremento_Source_Type': 'PDF'}, {}, True),
    ('Basic', [], {'Incremento_Parent_Card_ID': '7'}, {}, True),
])
def test_reviewer_context_distinguishes_incremento_cards_from_normal_notes(
    tmp_path, kind, tags, fields, config, expected,
):
    import study_resources
    note = Note(kind, Front='Synthetic question', **fields)
    note.tags = tags
    col = Collection({1: note})
    assert study_resources.is_incremento_card(
        str(tmp_path), 'A', col, col.get_card(1), config=config,
    ) is expected


@pytest.mark.parametrize('association', ['tree', 'document', 'recording', 'legacy_source', 'video_citation'])
def test_reviewer_context_keeps_linked_standard_cards_and_isolates_profiles(tmp_path, association):
    import study_resources
    from document_links import add_document_link
    root = str(tmp_path)
    col = Collection({1: Note('Basic', Front='Synthetic question')})
    if association == 'tree':
        db.set_knowledge_tree_structure(root, 'A', [
            dict(card_id=1, parent_card_id=None, node_kind='item', sort_order=0),
        ])
    elif association == 'document':
        add_document_link(root, 'A', source_card_id=1, source_kind='card', target_card_id=7)
    elif association == 'recording':
        add_recording_link(root, 'A', dict(kind='card', card_id=1), 8, start=12, label='Passage')
    elif association == 'legacy_source':
        db.add_pdf_card_source(root, 'A', 7, 3, 10, excerpt='Passage')
    else:
        col.notes[1] = Note('Basic', Front='Synthetic question',
                            Back='<a onclick="pycmd(\'incremento_open_video:8:12\')">Source</a>')
    card = col.get_card(1)
    assert study_resources.is_incremento_card(root, 'A', col, card, config={})
    assert study_resources.is_incremento_card(root, 'B', col, card, config={}) is (association == 'video_citation')


def test_reviewer_and_resource_dialog_read_each_unlinked_source_once(tmp_path, monkeypatch):
    import study_resources
    from unittest.mock import Mock

    col = Collection({1: Note('Basic', Front='Ordinary card')})
    card = col.get_card(1)
    col.get_card = Mock(wraps=col.get_card)
    col.get_note = Mock(wraps=col.get_note)
    links = Mock(wraps=study_resources.list_document_links)
    monkeypatch.setattr(study_resources, 'list_document_links', links)

    assert not study_resources.is_incremento_card(str(tmp_path), 'A', col, card, config={})
    col.get_card.assert_not_called()
    col.get_note.assert_not_called()
    links.assert_called_once()
    links.reset_mock()
    assert load_card_resources(str(tmp_path), 'A', col, 1)['documents'] == []
    col.get_card.assert_called_once_with(1)
    col.get_note.assert_called_once_with(10)
    links.assert_called_once()


def test_reviewer_text_budget_stops_reading_fields_at_the_cutoff():
    from study_resources import _note_text

    def fields():
        yield '&amp;' + ('x' * 240_000)
        yield 'y' * 200_000
        pytest.fail('Reading fields after the 400,000-character limit')

    assert _note_text(SimpleNamespace(fields=fields())) == '&' + 'x' * 199_995 + '\n' + 'y' * 199_999


def test_card_resource_context_uses_the_note_title_without_rendered_reader_instructions(tmp_path):
    note = Note('Incremento PDF', Title='Statistics textbook', Front='PDF open in sidebar · select text to fill fields')
    result = load_card_resources(str(tmp_path), 'A', Collection({1: note}), 1)
    assert result['card_title'] == 'Statistics textbook'
    assert note['Front'] == 'PDF open in sidebar · select text to fill fields'


def test_card_resources_include_the_live_profile_scoped_tree_path_without_mutating_it(tmp_path):
    root = str(tmp_path)
    rows = [dict(card_id=cid, parent_card_id=parent, node_kind='topic', sort_order=0)
            for cid, parent in ((1, None), (2, 1), (3, 2))]
    db.set_knowledge_tree_structure(root, 'A', rows)
    col = Collection({1: Note('Basic', Front='<b>Biology &amp; life</b>'),
                      2: Note('Basic', Front='Immunology'),
                      3: Note('Basic', Front='Macrophages?', Incremento_Parent_Card_ID='99')})
    before = db.get_knowledge_tree_nodes(root, 'A')
    result = load_card_resources(root, 'A', col, 3)
    assert result['hierarchy'] == [dict(card_id=1, title='Biology & life'),
                                   dict(card_id=2, title='Immunology'),
                                   dict(card_id=3, title='Macrophages?')]
    assert load_card_resources(root, 'B', col, 3)['hierarchy'] == []
    assert db.get_knowledge_tree_nodes(root, 'A') == before
    assert col.notes[3]['Incremento_Parent_Card_ID'] == '99'


def test_tree_path_omits_deleted_ancestors_and_keeps_a_live_root(tmp_path):
    from study_resources import load_card_hierarchy
    root = str(tmp_path)
    db.set_knowledge_tree_structure(root, 'A', [
        dict(card_id=cid, parent_card_id=parent, node_kind='topic', sort_order=0)
        for cid, parent in ((1, None), (2, 1), (3, 2))])
    col = Collection({1: Note('Basic', Front='Root'), 3: Note('Basic', Front='Current')})
    assert load_card_hierarchy(root, 'A', col, 3) == [dict(card_id=1, title='Root'), dict(card_id=3, title='Current')]
    assert load_card_hierarchy(root, 'A', col, 1) == [dict(card_id=1, title='Root')]
    assert load_card_hierarchy(root, 'A', col, 99) == []


@pytest.mark.parametrize('cycle', [False, True])
def test_tree_path_bounds_deep_or_cyclic_ancestry_and_long_titles(monkeypatch, cycle):
    import study_resources
    reads = []
    def row(_root, _profile, cid):
        reads.append(cid)
        return dict(card_id=cid, parent_card_id=1 if cycle and cid==3 else cid+1)
    monkeypatch.setattr(study_resources, 'get_knowledge_tree_node', row)
    col = Collection({cid: Note('Basic', Front='x'*5000) for cid in range(1, 100)})
    path = study_resources.load_card_hierarchy('unused', 'A', col, 1)
    assert len(path) == (3 if cycle else 64)
    assert path[-1]['card_id'] == 1
    assert len(reads) == len(set(reads)) == len(path)
    assert all(len(item['title']) == 240 for item in path)


def test_card_finds_its_textbook_passage_and_the_passages_recording(tmp_path):
    root = str(tmp_path)
    pdf = get_pdf_dir(root, "A") / "geometry.pdf"
    pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf.write_bytes(b"%PDF-synthetic")
    video = get_videos_dir(root, "A") / "episode.mp4"
    video.parent.mkdir(parents=True, exist_ok=True)
    video.write_bytes(b"synthetic-media")
    source = dict(kind="pdf", card_id=7, page=3, scroll=.2, quote="Angles")
    link = add_recording_link(root, "A", source, 8, start=490, end=695, label="Angle proof")
    note = Note("Basic", Front='Why?', Back='<a onclick=\'pycmd("incremento_open_pdf_ref:' +
                json.dumps(dict(card_id=7, filename="geometry.pdf", page=3, scroll_ratio=.2)) +
                '")\'>Read</a>')
    col = Collection({1: note, 7: Note("Incremento PDF", Title="Geometry", PDF_Filename="geometry.pdf"),
                      8: Note("Incremento Video", Title="Episode", Local_Video_File="videos/episode.mp4")})
    result = load_card_resources(root, "A", col, 1)
    assert result["documents"][0]["location"]["page"] == 3
    assert result["documents"][0]["title"] == "Geometry"
    assert result["recordings"][0]["id"] == link
    assert result["recordings"][0]["available"]
    assert result["recordings"][0]["start"] == 490
    assert note["Front"] == "Why?"
    assert load_card_resources(root, "B", col, 1)["recordings"] == []


def test_legacy_extraction_sources_are_discovered_without_inline_citations(tmp_path):
    db.add_pdf_card_source(str(tmp_path), "A", 7, 3, 10, excerpt="Angles")
    col = Collection({1: Note("Basic", Front="Why?")})
    sources = source_locations(str(tmp_path), "A", col, 1)
    assert sources[0]["card_id"] == 7
    assert sources[0]["page"] == 3


@pytest.mark.parametrize("name", ["../outside.mp4", "/tmp/outside.mp4", "videos/../../../outside.mp4"])
def test_recording_cannot_escape_its_profiles_video_directory(tmp_path, name):
    col = Collection({8: Note("Incremento Video", Title="Episode", Local_Video_File=name)})
    with pytest.raises(ValueError):
        resolve_recording(str(tmp_path), "A", col, 8)


def test_audio_reference_only_accepts_regular_media_files_inside_collection_media(tmp_path):
    media = tmp_path / "media"
    media.mkdir()
    (media / "lecture.mp3").write_bytes(b"synthetic-audio")
    note = Note("Incremento Audio", Title="Lecture", Audio_Filename="lecture.mp3")
    col = Collection({8: note}, media)
    result = resolve_recording(str(tmp_path), "A", col, 8)
    assert result["kind"] == "audio"
    assert Path(result["path"]) == media / "lecture.mp3"
    note["Audio_Filename"] = "../lecture.mp3"
    with pytest.raises(ValueError):
        resolve_recording(str(tmp_path), "A", col, 8)


def test_remote_recording_and_missing_file_have_controlled_unavailable_results(tmp_path):
    col = Collection({8: Note("Incremento Video", Title="Episode", YouTube_URL="https://youtu.be/example")})
    with pytest.raises(ValueError):
        resolve_recording(str(tmp_path), "A", col, 8)


def test_deleted_recording_card_is_an_unavailable_link_not_a_failed_resource_list(tmp_path):
    from study_resources import resolve_link_rows
    class NotFound(Exception):
        pass
    def deleted(_cid):
        raise NotFound('Anki card no longer exists')
    col = SimpleNamespace(get_card=deleted, get_note=lambda nid: None)
    rows = resolve_link_rows(str(tmp_path), 'A', col, [dict(recording_card_id=8)])
    assert rows == [dict(recording_card_id=8, available=False, recording=None)]


def test_epub_link_source_has_a_verifiable_local_passage_file(tmp_path):
    from paths import get_epub_dir, get_epub_extract_root
    from epub_manager import _EPUB_SANITIZER_VERSION
    from study_resources import resolve_document, file_signature
    book = get_epub_dir(str(tmp_path), 'A') / 'geometry.epub'
    book.parent.mkdir(parents=True, exist_ok=True)
    book.write_bytes(b'synthetic')
    extracted = get_epub_extract_root(str(tmp_path), 'A') / book.name
    extracted.mkdir(parents=True)
    chapter = extracted / 'chapter.xhtml'
    chapter.write_text('<html><body>Angles</body></html>')
    (extracted / 'metadata.json').write_text(json.dumps(dict(sanitizer_version=_EPUB_SANITIZER_VERSION,
        sections=[dict(href=chapter.name, title='Angles', text='Angles')])))
    col = Collection({7: Note('Incremento EPUB', Title='Geometry', EPUB_Filename=book.name)})
    result = resolve_document(str(tmp_path), 'A', col, dict(kind='epub', card_id=7, section=0))
    assert Path(result['path']) == chapter
    assert file_signature(result['path'])[2] > 0
