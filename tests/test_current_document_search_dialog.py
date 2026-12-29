import current_document_search_dialog as dialog


def test_reader_results_capture_profile_for_workers_and_keep_open_hit_arguments():
    import ast
    from pathlib import Path
    from types import SimpleNamespace
    source = (Path(__file__).resolve().parents[1] / "__init__.py").read_text()
    function = next(node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)
                    and node.name == "_open_current_document_search_results")
    options, searches, opened = [], [], []
    pdf = SimpleNamespace(
        current_pdf_search_context=lambda: {"cardId": 7, "documentLabel": "Synthetic", "query": ""},
        current_pdf_card_id=lambda: 7,
        current_card_pdf_search_hits=lambda *args, **kwargs: searches.append((args, kwargs)) or [],
        open_current_pdf_search_hit=lambda *args, **kwargs: opened.append((args, kwargs)),
    )
    class Picker:
        def __init__(self, parent, **kwargs):
            self._hits = [{"page": 3}, {"page": 5}]
            options.append(kwargs)
        def exec(self): return 0
    main_window = SimpleNamespace(col=object(), deferred_delete_and_garbage_collect=lambda _: None)
    namespace = {"_active_profile": lambda: "Captured", "_profile_generation": 0, "_pdf_dock_mod": pdf,
                 "_CurrentDocumentSearchDialog": Picker, "mw": main_window, "_open_search_all": lambda query: None}
    exec(compile(ast.Module(body=[function], type_ignores=[]), "<reader search wiring>", "exec"), namespace)
    assert namespace[function.name]() is True
    cancel = object()
    options[0]["search_hits_fn"]("query", cancel=cancel)
    assert searches == [((7, "query"), {"profile": "Captured", "cancel": cancel})]
    options[0]["open_hit_fn"]({"page": 3}, 0, "query")
    assert opened == [(({"page": 3}, 0, "query"), {"hits": [{"page": 3}, {"page": 5}]})]


def test_document_hit_titles_translate_locations_without_changing_snippets(monkeypatch):
    monkeypatch.setattr(dialog, "t", lambda key, **values: {
        "reader_page_number": "Stranica {page}",
        "reader_section_number": "Odjeljak {number}",
    }[key].format(**values), raising=False)
    assert dialog._document_hit_summary("pdf", {"page": 3, "snippet": "用户 原文"}) == "Stranica 3  |  用户 原文"
    assert dialog._document_hit_title("epub", {"sectionIndex": 1}) == "Odjeljak 2"


def test_document_hit_summary_formats_pdf_page_and_snippet():
    summary = dialog._document_hit_summary(
        "pdf",
        {"page": 7, "snippet": "target phrase appears here"},
    )

    assert summary.startswith("Page 7")
    assert "target phrase appears here" in summary


def test_document_hit_summary_uses_epub_section_title():
    summary = dialog._document_hit_summary(
        "epub",
        {"sectionIndex": 3, "sectionTitle": "Chapter Four", "snippet": "important part"},
    )

    assert summary.startswith("Chapter Four")
    assert "important part" in summary


def test_result_picker_uses_only_its_originating_reader_and_releases_closed_windows():
    import os
    from pathlib import Path
    import subprocess
    import sys
    from textwrap import dedent

    script = dedent("""
        import ast, gc, sys
        from pathlib import Path
        from types import MethodType, ModuleType, SimpleNamespace as NS

        from aqt.main import AnkiQt
        from aqt.qt import QApplication, QCoreApplication, QEvent, QMainWindow, QObject, QTimer

        package = ModuleType('result_picker_test')
        package.__path__ = [str(Path.cwd())]
        sys.modules[package.__name__] = package
        from result_picker_test.backend import paths
        from result_picker_test.frontend import current_document_search_dialog as ui, document_query
        app = QApplication([])
        app.setQuitOnLastWindowClosed(False)
        gc.disable()  # Like Anki, do not rely on automatic collections to clean up windows.
        mw = QMainWindow()
        mw.progress = NS(single_shot=lambda *_: None)
        mw.garbage_collect_now = gc.collect
        mw.deferred_delete_and_garbage_collect = MethodType(AnkiQt.deferred_delete_and_garbage_collect, mw)
        ui.mw = document_query.mw = mw
        paths.get_active_profile = lambda: profile
        hits = [{'page': 2, 'sectionIndex': 4, 'focusOffset': 17},
                {'page': 3, 'sectionIndex': 0, 'focusOffset': 0}]
        def context(kind):
            return {'cardId': card_id, 'query': '', 'documentLabel': 'Fixture'} if kind == active else None
        def open_result(hit, index, query, **kw):
            opened.append((hit, index, query))
        pdf = NS(current_pdf_search_context=lambda: context('pdf'), current_pdf_card_id=lambda: card_id,
                 current_card_pdf_search_hits=lambda *_a, **_kw: hits, open_current_pdf_search_hit=open_result)
        epub = NS(current_epub_search_context=lambda: context('epub'), current_epub_card_id=lambda: card_id,
                  current_card_epub_search_hits=lambda *_a, **_kw: hits, open_current_epub_search_hit=open_result)
        node = next(n for n in ast.parse(Path('__init__.py').read_text()).body
                    if isinstance(n, ast.FunctionDef) and n.name == '_open_current_document_search_results')
        ns = dict(mw=mw, _CurrentDocumentSearchDialog=ui._CurrentDocumentSearchDialog,
                  _active_profile=paths.get_active_profile, _profile_generation=0,
                  _pdf_dock_mod=pdf, _epub_dock_mod=epub, _open_search_all=lambda q: handed_off.append(q))
        exec(compile(ast.Module([node], type_ignores=[]), 'open-document-results', 'exec'), ns)
        baseline = len(mw.findChildren(QObject))
        outcomes = []
        for active in ('pdf', 'epub'):
            for change in ('none', 'document', 'profile', 'reopened', 'closing'):
                profile, card_id, mw.col = 'Original', 7, object()
                opened, handed_off = [], []
                def choose():
                    global profile, card_id
                    dlg = app.activeModalWidget()
                    dlg._search.setText('fixture')
                    dlg._jobs.timer.stop()
                    dlg._render_hits(hits)
                    if change == 'document':
                        card_id = 17
                    elif change == 'profile':
                        profile = 'Replacement'
                    elif change == 'reopened':
                        mw.col = object()
                    elif change == 'closing':
                        ns['_profile_generation'] += 1
                    dlg._results.itemActivated.emit(dlg._results.item(1))
                    dlg._search_all_btn.click()
                    dlg.reject()
                QTimer.singleShot(0, choose)
                assert ns[node.name]()
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                app.processEvents()
                outcomes.append((active, change, opened, handed_off, len(mw.findChildren(QObject)) - baseline))
        for active, change, opened, handed_off, retained in outcomes:
            expected = change == 'none'
            assert opened == ([(hits[1], 1, 'fixture')] if expected else []), (active, change, opened)
            assert handed_off == (['fixture'] if expected else []), (active, change, handed_off)
        assert [row[-1] for row in outcomes] == [0] * len(outcomes)
    """)
    run = subprocess.run([sys.executable, "-c", script], cwd=Path(__file__).resolve().parents[1],
                         env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
                         text=True, capture_output=True, timeout=30)
    assert run.returncode == 0, run.stdout + run.stderr
