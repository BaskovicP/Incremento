"""Browser cover actions act once per chosen document, on the original profile."""

import ast
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest


@pytest.mark.parametrize("kind", ["pdf", "epub"])
@pytest.mark.parametrize("scenario", ["snapshot", "metadata", "reopen", "closing"])
def test_browser_regenerates_covers_only_for_the_original_document_selection(tmp_path, kind, scenario):
    result = subprocess.run(
        [sys.executable, __file__, kind, scenario, str(tmp_path)],
        capture_output=True, text=True, timeout=20,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
    )
    assert result.returncode == 0, result.stderr


def exercise(kind, scenario, tmp_path):
    from anki.collection import Collection
    from PyQt6.QtCore import QEvent
    from PyQt6.QtGui import QAction
    from PyQt6.QtWidgets import QApplication, QMenu

    app = QApplication([])
    source = Path(__file__).resolve().parents[1] / "__init__.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    model_names = {"pdf": "Incremento PDF", "epub": "Incremento EPUB"}
    col = Collection(str(tmp_path / "original.anki2"))
    replacement = Collection(str(tmp_path / "replacement.anki2"))
    try:
        basic = col.models.by_name("Basic (and reversed card)")
        models = {}
        for key, name in model_names.items():
            model = col.models.copy(basic)
            model.update(id=0, name=name)
            col.models.add(model)
            models[key] = col.models.by_name(name)

        def add(model, title):
            note = col.new_note(model)
            note["Front"], note["Back"] = title, "answer"
            col.add_note(note, 1)
            return sorted(note.card_ids())

        first = add(models[kind], "first")
        second = add(models[kind], "second")
        never_selected = add(models[kind], "never selected")
        other_format = add(models["epub" if kind == "pdf" else "pdf"], "another format")
        ordinary = add(basic, "ordinary")
        missing = list(range(1, 1002)) if scenario == "metadata" else [1]
        selected = [second[1], *missing, first[1], second[0], other_format[0], ordinary[0]]
        calls, messages, refreshes, finished = [], [], [], []

        def update(label):
            if len(calls) == 1:
                if scenario == "reopen":
                    main.col = replacement
                elif scenario == "closing":
                    namespace["_profile_generation"] += 1

        def regenerate(_addon_dir, collection, cid):
            calls.append((collection, cid))
            return "cover.png"

        progress = SimpleNamespace(start=lambda **kwargs: None, update=update,
                                   finish=lambda: finished.append(True))
        main = SimpleNamespace(col=col, progress=progress)
        browser = SimpleNamespace(search=lambda: refreshes.append(True))
        namespace = dict(
            QMenu=QMenu, QAction=QAction, qconnect=lambda signal, cb: signal.connect(cb),
            _active_profile=lambda: "Original", _profile_generation=1, mw=main,
            _browser_selected_incremento_card_ids=lambda _browser: selected.copy(),
            _t=lambda key, **kwargs: key, _tn=lambda key, count: f"{key}={count}",
            PDF_NOTE_TYPE=model_names["pdf"], EPUB_NOTE_TYPE=model_names["epub"],
            regenerate_pdf_card_cover=regenerate, regenerate_epub_card_cover=regenerate,
            _ADDON_DIR=str(tmp_path), tooltip=messages.append, showInfo=messages.append,
        )
        scope = [f for f in tree.body if isinstance(f, ast.FunctionDef) and
                 (f.name == "_on_browser_context_menu" or
                  f.name.startswith(("_browser_document_cover", "_regenerate_", "_browser_selected_pdf",
                                     "_browser_selected_epub")))]
        exec(compile(ast.Module(body=scope, type_ignores=[]), str(source), "exec"), namespace)
        menu = QMenu()
        namespace["_on_browser_context_menu"](browser, menu)
        if scenario == "snapshot":
            selected[:] = [never_selected[0]]
        elif scenario == "metadata":
            def reject_content_read(*_):
                raise AssertionError("Cover eligibility should use metadata only")
            col.get_card = col.get_note = reject_content_read
        action = next(a for a in menu.actions()[-1].menu().actions()
                      if a.text() == f"root_browser_regenerate_{kind}_covers")
        action.trigger()
        if scenario in {"reopen", "closing"}:
            assert calls == [(col, second[1])], calls
            assert not refreshes and not messages
        else:
            assert calls == [(col, second[1]), (col, first[1])], calls
            assert refreshes == [True]
            assert messages == [f"root_browser_cover_summary_{kind} root_browser_skipped_non_{kind}={len(missing) + 2}"]
        assert finished == [True]
        menu.deleteLater()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    finally:
        col.close()
        replacement.close()


if __name__ == "__main__":
    exercise(sys.argv[1], sys.argv[2], Path(sys.argv[3]))
