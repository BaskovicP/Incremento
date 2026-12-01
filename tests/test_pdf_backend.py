"""Regression coverage for the optional QtPdf binding.

Distribution PyQt6 builds can be compiled against a different Qt release than
the one Anki loads, which makes ``from PyQt6.QtPdf import QPdfDocument`` raise
``ImportError`` for a missing C++ symbol.  The add-on must keep loading in that
case and keep PDF metadata, text extraction and page rendering working through
the already-supported PyMuPDF dependency.
"""
import importlib
import os
import sys
import types
from contextlib import contextmanager
from unittest.mock import patch

import pytest


@contextmanager
def _qt_pdf_unavailable():
    """Simulate a broken PyQt6.QtPdf import and restore the exact modules after."""
    names = ("PyQt6.QtPdf", "pdf_backend", "pdf_manager")
    saved = {name: sys.modules.get(name) for name in names}
    sys.modules["PyQt6.QtPdf"] = None
    for name in ("pdf_backend", "pdf_manager"):
        sys.modules.pop(name, None)
    try:
        yield
    finally:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


@pytest.fixture(scope="module")
def pymupdf_module():
    """Import real PyMuPDF without the test suite's backend/ path shadowing stdlib."""
    saved_path = list(sys.path)
    saved_statistics = sys.modules.pop("statistics", None)
    sys.path[:] = [
        entry for entry in sys.path
        if os.path.basename(os.path.normpath(entry)) not in ("backend", "frontend")
    ]
    try:
        import pymupdf
    finally:
        sys.path[:] = saved_path
        if saved_statistics is not None:
            sys.modules["statistics"] = saved_statistics
        else:
            sys.modules.pop("statistics", None)
    return pymupdf


def _write_pdf(path, pymupdf, pages=2):
    document = pymupdf.open()
    try:
        for index in range(pages):
            page = document.new_page()
            page.insert_text((72, 72), f"fallback page {index + 1}")
        document.save(str(path))
    finally:
        document.close()


def test_broken_qt_pdf_import_falls_back_to_pymupdf(tmp_path, pymupdf_module):
    with _qt_pdf_unavailable():
        backend = importlib.import_module("pdf_backend")
        assert backend.qt_pdf_available() is False

        path = tmp_path / "sample.pdf"
        _write_pdf(path, pymupdf_module)

        document = backend.QPdfDocument(None)
        try:
            document.load(str(path))
            assert document.error() is None
            assert document.pageCount() == 2
            assert "fallback page 1" in document.getAllText(0).text()
            size = document.pagePointSize(0)
            assert size.width() > 0
            assert size.height() > 0
            image = document.render(0, backend.QSize(120, 120))
            assert image is not None
            assert not image.isNull()
        finally:
            document.close()


def test_pdf_manager_imports_and_validates_without_qt_pdf(tmp_path, pymupdf_module):
    with _qt_pdf_unavailable():
        manager = importlib.import_module("pdf_manager")
        assert manager.QPdfDocument is not None

        path = tmp_path / "sample.pdf"
        _write_pdf(path, pymupdf_module)

        # Skip the PyMuPDF branch so the Qt-compatible fallback is exercised.
        with patch.dict(sys.modules, {"fitz": None}):
            assert manager.validate_pdf_file(str(path)) == 2


def test_text_extraction_without_qt_pdf_uses_pymupdf_fallback(tmp_path, pymupdf_module):
    with _qt_pdf_unavailable():
        manager = importlib.import_module("pdf_manager")
        path = tmp_path / "sample.pdf"
        _write_pdf(path, pymupdf_module)

        with patch.dict(sys.modules, {"fitz": None}):
            pages = manager.extract_pdf_pages_text(str(path))

        assert any("fallback page" in page for page in pages)


def test_cover_rendering_without_qt_pdf_uses_pymupdf_fallback(tmp_path, pymupdf_module):
    with _qt_pdf_unavailable():
        manager = importlib.import_module("pdf_manager")
        path = tmp_path / "sample.pdf"
        _write_pdf(path, pymupdf_module)

        class Media:
            def __init__(self):
                self.paths = []

            def add_file(self, source):
                self.paths.append(source)
                return "cover.png"

        class Collection:
            media = Media()

        assert manager.render_pdf_cover_media(Collection(), str(path), title="Sample") == "cover.png"
        assert Collection.media.paths


def test_fallback_reports_password_protected_pdf(tmp_path, pymupdf_module):
    with _qt_pdf_unavailable():
        backend = importlib.import_module("pdf_backend")
        path = tmp_path / "locked.pdf"
        document = pymupdf_module.open()
        try:
            document.new_page()
            document.save(
                str(path),
                encryption=pymupdf_module.PDF_ENCRYPT_AES_256,
                owner_pw="owner",
                user_pw="user",
            )
        finally:
            document.close()

        fallback = backend.QPdfDocument(None)
        try:
            fallback.load(str(path))
            assert fallback.error() == backend.QPdfDocument.Error.IncorrectPassword
            assert fallback.pageCount() == 0
        finally:
            fallback.close()


def test_fallback_treats_unreadable_bytes_as_an_empty_document(tmp_path):
    with _qt_pdf_unavailable():
        backend = importlib.import_module("pdf_backend")
        path = tmp_path / "broken.pdf"
        path.write_bytes(b"not a PDF")

        fallback = backend.QPdfDocument(None)
        try:
            fallback.load(str(path))
            assert fallback.error() is not None
            assert fallback.pageCount() == 0
            assert fallback.render(0, backend.QSize(10, 10)) is None
            assert fallback.getAllText(0).isValid() is False
        finally:
            fallback.close()


def test_importable_qt_pdf_binding_is_preferred(monkeypatch):
    class Marker:
        pass

    fake = types.ModuleType("PyQt6.QtPdf")
    fake.QPdfDocument = Marker
    monkeypatch.setitem(sys.modules, "PyQt6.QtPdf", fake)
    monkeypatch.delitem(sys.modules, "pdf_backend", raising=False)

    backend = importlib.import_module("pdf_backend")

    assert backend.qt_pdf_available() is True
    assert backend.QPdfDocument is Marker
