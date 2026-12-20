import sys
from unittest.mock import MagicMock

_PYQT_MODULES = (
    "PyQt6",
    "PyQt6.QtCore",
    "PyQt6.QtGui",
    "PyQt6.QtPdf",
)
_ORIGINAL_PYQT_MODULES = {name: sys.modules.get(name) for name in _PYQT_MODULES}

sys.modules["PyQt6"] = MagicMock()
sys.modules["PyQt6.QtCore"] = MagicMock()
sys.modules["PyQt6.QtGui"] = MagicMock()
sys.modules["PyQt6.QtPdf"] = MagicMock()
sys.modules.setdefault(
    "knowledge_tree_priority_dialog",
    MagicMock(
        KnowledgeTreePriorityDialog=object,
        OP_FADE_CHILDREN="fade",
        OP_FOCUS_BRANCH="focus",
        OP_LINEAR_SPREAD="spread",
        OP_RANDOMIZE="randomize",
        OP_SET_SELECTED="selected",
        OP_SHIFT_SUBTREE="shift",
),
)
sys.modules.setdefault(
    "knowledge_tree_postpone_dialog",
    MagicMock(
        KnowledgeTreePostponeDialog=object,
        resolve_current_browser_card_ids=lambda: [],
),
)
sys.modules.setdefault(
    "knowledge_tree_subset_dialog",
    MagicMock(KnowledgeTreeSubsetDialog=object),
)

import knowledge_tree_dialog

for _name, _original in _ORIGINAL_PYQT_MODULES.items():
    if _original is None:
        sys.modules.pop(_name, None)
    else:
        sys.modules[_name] = _original


def test_default_branch_study_defers_collection_reads_until_worker(monkeypatch):
    import ast
    from pathlib import Path
    from types import SimpleNamespace
    from unittest.mock import Mock
    import background_reads
    import knowledge_tree
    queued, opened = [], []
    class Reads:
        def __init__(self, *args): pass
        def submit(self, work, success, failure=None): queued.append((work, success))
    monkeypatch.setattr(background_reads, "BackgroundReads", Reads)
    build = Mock(return_value={"root_card_id": 7})
    monkeypatch.setattr(knowledge_tree, "build_branch_study_scope", build)
    monkeypatch.setitem(sys.modules, "session_launcher", SimpleNamespace(learnFunction=lambda **kw: opened.append(kw)))
    node = next(n for n in ast.walk(ast.parse(Path(knowledge_tree_dialog.__file__).read_text()))
                if isinstance(n, ast.FunctionDef) and n.name == "_study_selected_branch")
    ns = dict(vars(knowledge_tree_dialog), __package__="")
    exec(compile(ast.Module(body=[node], type_ignores=[]), "<branch-action>", "exec"), ns)
    dialog = SimpleNamespace(_single_selected_card_id=lambda: 7, _open_branch_study=None,
                             _addon_dir="temporary", _profile="A")
    ns["_study_selected_branch"](dialog)
    build.assert_not_called()
    assert opened == [] and len(queued) == 1
    collection = object()
    cancellation = object()
    queued[0][1](queued[0][0](collection, cancellation))
    build.assert_called_once_with("temporary", "A", 7, col=collection, cancel=cancellation)
    assert opened == [{"branch_scope": {"root_card_id": 7}}]


def test_open_pdf_action_state_enables_only_for_single_pdf_linked_node():
    enabled, tool_tip = knowledge_tree_dialog._open_pdf_action_state(1, {"kind": "pdf"})

    assert enabled is True
    assert "existing PDF dock" in tool_tip


def test_search_result_translates_match_metadata_but_preserves_user_fields(monkeypatch):
    from backend.i18n import Translator
    translator = Translator('hr')
    monkeypatch.setattr(knowledge_tree_dialog, 't', translator.t)
    result = {'card_id': 42, 'match_source': 'metadata',
              'matched_fields': ['deck_name', 'note_type_name'],
              'match_reason': 'Metadata: deck, note type',
              'deck_name': 'English deck', 'note_type_name': 'Basic'}
    # The shared Qt stub cannot instantiate QDialog subclasses; execute the
    # actual rendering method while keeping its real module helpers.
    import ast
    from pathlib import Path
    tree = ast.parse(Path(knowledge_tree_dialog.__file__).read_text())
    method = next(node for node in ast.walk(tree)
                  if isinstance(node, ast.FunctionDef) and node.name == '_search_result_secondary_text')
    namespace = dict(vars(knowledge_tree_dialog))
    exec(compile(ast.Module(body=[method], type_ignores=[]), '<search-result-renderer>', 'exec'), namespace)
    text = namespace['_search_result_secondary_text'](None, result)
    assert 'Metapodaci:' in text and 'vrsta bilješke' in text
    assert 'English deck' in text and 'Basic' in text
    assert 'kartica 42' in text and result['match_reason'] == 'Metadata: deck, note type'


def test_open_pdf_action_state_disables_for_non_pdf_and_multiselect():
    enabled, tool_tip = knowledge_tree_dialog._open_pdf_action_state(1, {"kind": ""})
    assert enabled is False
    assert "does not link to a PDF" in tool_tip

    enabled, tool_tip = knowledge_tree_dialog._open_pdf_action_state(2, {"kind": "pdf"})
    assert enabled is False
    assert "exactly one" in tool_tip


def test_priority_indicator_uses_configurable_urgency_bands_and_direction():
    indicator = knowledge_tree_dialog._priority_indicator

    assert indicator(11, lower_is_more_important=True, thresholds=(25, 75)) == (89, "#d85b55")
    assert indicator(50, lower_is_more_important=True, thresholds=(25, 75)) == (50, "#d49a35")
    assert indicator(90, lower_is_more_important=True, thresholds=(25, 75)) == (10, "#2aa84a")
    assert indicator(90, lower_is_more_important=False, thresholds=(25, 75)) == (90, "#d85b55")
    assert indicator(75, lower_is_more_important=True, thresholds=(25, 75)) == (25, "#d49a35")
    assert indicator(25, lower_is_more_important=True, thresholds=(25, 75)) == (75, "#d85b55")
    assert indicator(None, lower_is_more_important=True, thresholds=(25, 75)) is None


def test_detail_text_shows_visible_fields_and_source_without_provenance_fields():
    class Note:
        def note_type(self):
            return {"flds": [{"name": name} for name in ("Front", "Back", "Incremento_Source_Title", "Incremento_Source_Author")]}

        def __getitem__(self, name):
            return {
                "Front": "<p>Question &amp; context</p>",
                "Back": "<div>Full answer</div>",
                "Incremento_Source_Title": "A reference",
                "Incremento_Source_Author": "An author",
            }[name]

    text, source = knowledge_tree_dialog._card_detail_text_and_source(
        Note(), {"kind": "pdf", "page": 23, "has_inline_citation": True}
    )

    assert text == "Question & context\n\nFull answer"
    assert source == "A reference — An author, p. 23"
