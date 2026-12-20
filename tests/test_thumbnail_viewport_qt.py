import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent

import pytest


@pytest.mark.parametrize("surface", ["shelf", "queue"])
def test_bookshelf_decodes_only_near_viewport_and_covers_visible_rows_after_scrolling(surface):
    script = dedent("""
        import os, sys, tempfile, time
        from pathlib import Path
        from types import SimpleNamespace
        from concurrent.futures import Future
        sys.path.insert(0, str(Path.cwd() / 'backend'))
        sys.path.insert(0, str(Path.cwd() / 'frontend'))
        from aqt.qt import QApplication, QPixmap
        import pdf_bookshelf as shelf
        app = QApplication([])
        jobs, decoded = [], []
        surface = sys.argv[1]
        count = 2000 if surface == 'shelf' else 100
        with tempfile.TemporaryDirectory() as temporary:
            image = QPixmap(120, 180); image.fill()
            image.save(str(Path(temporary) / 'cover.png'))
            # Distinct sources keep this a viewport decoding test even when
            # multiple cards can reuse one cached physical cover.
            cover_bytes = (Path(temporary) / 'cover.png').read_bytes()
            for i in range(1, count + 1):
                (Path(temporary) / f'cover-{i}.png').write_bytes(cover_bytes)
            config = {'bookshelf_caption_fields': []}
            if surface == 'queue':
                config['bookshelf_reading_queue_by_profile'] = {'A': list(range(1, count + 1))}
            shelf.mw = SimpleNamespace(col=SimpleNamespace(media=SimpleNamespace(dir=lambda: temporary)),
                addonManager=SimpleNamespace(getConfig=lambda *_: config),
                taskman=SimpleNamespace(run_in_background=lambda work, done, **kwargs: jobs.append((work, done, kwargs))))
            shelf._active_profile = lambda: 'A'
            shelf._DocumentBookshelfDialog._start_pdf_metadata_scan = lambda self: None
            original = shelf.QImageReader
            def record(path):
                decoded.append(int(Path(path).stem.split('-')[-1]))
                return original(path)
            shelf.QImageReader = record
            entries = [shelf._BookshelfEntry('Book ' + str(i), i, 'EPUB', cover_filename=f'cover-{i}.png')
                       for i in range(1, count + 1)]
            dialog = shelf._DocumentBookshelfDialog(addon_dir=temporary, entries=entries)
            view = dialog._list
            if surface == 'queue':
                view = dialog._queue_list
                dialog._kind_combo.setCurrentIndex(dialog._kind_combo.findData('PDF'))
            dialog.resize(800, 700)
            dialog.show()
            deadline = time.monotonic() + 10
            while view.count() < len(entries) and time.monotonic() < deadline:
                app.processEvents()
            assert view.count() == len(entries)
            app.processEvents()
            def drain():
                dialog._thumbnail_timer.stop()
                dialog._prioritize_thumbnails()
                for _ in range(200):
                    app.processEvents()
                    if jobs:
                        work, done, options = jobs.pop(0)
                        assert options['uses_collection'] is False
                        future = Future(); future.set_result(work()); done(future)
                    elif not dialog._thumbnail_busy:
                        break
            def visible_ids():
                viewport = view.viewport().rect()
                return {view.item(i).data(shelf.Qt.ItemDataRole.UserRole).card_id
                    for i in range(view.count()) if view.visualItemRect(view.item(i)).intersects(viewport)}
            drain()
            limit = 80 if surface == 'shelf' else 10
            assert visible_ids() and visible_ids() <= set(decoded), (visible_ids(), set(decoded))
            assert len(decoded) < limit, len(decoded)
            decoded.clear()
            scrollbar = view.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum() // 2)
            drain()
            assert visible_ids() and visible_ids() <= set(decoded), (visible_ids(), set(decoded))
            assert len(decoded) < limit, len(decoded)
            assert dialog._thumbnail_cache.bytes_used <= 24 * 1024 * 1024
            dialog.reject()
    """)
    result = subprocess.run(
        [sys.executable, "-c", script, surface],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        capture_output=True,
        text=True,
        timeout=25,
    )
    assert result.returncode == 0, result.stdout + result.stderr
