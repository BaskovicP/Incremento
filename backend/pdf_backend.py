"""QtPdf access with a PyMuPDF fallback.

Anki ships QtPdf, but distribution PyQt6 builds can be compiled against a
different Qt release than the one Anki loads.  In that case importing
``PyQt6.QtPdf`` raises ``ImportError`` for a missing C++ symbol and takes the
whole add-on down.  Keep QtPdf optional and provide the small surface the
add-on uses (page count, page size, text, metadata and page rendering) through
the already-supported PyMuPDF dependency instead.
"""

from __future__ import annotations

try:  # pragma: no cover - depends on the local Qt build
    from PyQt6.QtPdf import QPdfDocument as _QtPdfDocument
except ImportError:
    _QtPdfDocument = None

try:
    from PyQt6.QtCore import QSize as _QSize
except ImportError:
    class _QSize:  # type: ignore[no-redef]
        """Minimal QSize stand-in for headless environments without QtCore."""

        __slots__ = ("_width", "_height")

        def __init__(self, width: int = 0, height: int = 0) -> None:
            self._width = int(width)
            self._height = int(height)

        def width(self) -> int:
            return self._width

        def height(self) -> int:
            return self._height

        def __repr__(self) -> str:
            return f"QSize({self._width}, {self._height})"


def qt_pdf_available() -> bool:
    """Return whether the real PyQt6 QtPdf binding imported successfully."""
    return _QtPdfDocument is not None


class _FallbackSelection:
    __slots__ = ("_text",)

    def __init__(self, text: str) -> None:
        self._text = text or ""

    def isValid(self) -> bool:
        return bool(self._text)

    def text(self) -> str:
        return self._text


class _FallbackPageSize:
    __slots__ = ("_width", "_height")

    def __init__(self, width: float, height: float) -> None:
        self._width = float(width)
        self._height = float(height)

    def width(self) -> float:
        return self._width

    def height(self) -> float:
        return self._height


def _import_pymupdf():
    try:
        import pymupdf  # type: ignore
        return pymupdf
    except Exception:
        try:
            import fitz  # type: ignore
            return fitz
        except Exception:
            return None


class _PyMuPdfDocument:
    """Small ``QPdfDocument``-compatible facade backed by PyMuPDF."""

    class Error:
        IncorrectPassword = "IncorrectPassword"
        Unknown = "Unknown"

    class MetaDataField:
        Title = "Title"

    def __init__(self, parent=None) -> None:
        del parent
        self._document = None
        self._error = None

    def load(self, path: str) -> None:
        self.close()
        pymupdf = _import_pymupdf()
        if pymupdf is None:
            self._error = self.Error.Unknown
            return
        try:
            document = pymupdf.open(str(path))
        except Exception:
            self._error = self.Error.Unknown
            return
        if getattr(document, "needs_pass", False):
            document.close()
            self._error = self.Error.IncorrectPassword
            return
        self._document = document
        self._error = None

    def error(self):
        return self._error

    def pageCount(self) -> int:
        if self._document is None:
            return 0
        try:
            return int(len(self._document))
        except Exception:
            return 0

    def pagePointSize(self, page: int):
        page_object = self._page(page)
        if page_object is None:
            return _FallbackPageSize(0.0, 0.0)
        rect = page_object.rect
        return _FallbackPageSize(rect.width, rect.height)

    def render(self, page: int, size, options=None):
        del options
        page_object = self._page(page)
        if page_object is None:
            return None
        try:
            from PyQt6.QtGui import QImage
        except ImportError:
            return None
        rect = page_object.rect
        if rect.width <= 0 or rect.height <= 0:
            return None
        width = max(1, int(size.width()))
        height = max(1, int(size.height()))
        pymupdf = _import_pymupdf()
        if pymupdf is None:
            return None
        try:
            matrix = pymupdf.Matrix(width / rect.width, height / rect.height)
            pixmap = page_object.get_pixmap(matrix=matrix, alpha=False)
            image = QImage.fromData(pixmap.tobytes("png"))
        except Exception:
            return None
        return image

    def getAllText(self, page: int):
        page_object = self._page(page)
        if page_object is None:
            return _FallbackSelection("")
        try:
            return _FallbackSelection(page_object.get_text("text"))
        except Exception:
            return _FallbackSelection("")

    def metaData(self, field) -> str:
        if self._document is None or field != self.MetaDataField.Title:
            return ""
        try:
            return str((self._document.metadata or {}).get("title") or "")
        except Exception:
            return ""

    def close(self) -> None:
        document, self._document = self._document, None
        if document is not None:
            try:
                document.close()
            except Exception:
                pass

    def _page(self, page: int):
        if self._document is None:
            return None
        try:
            index = int(page)
            if index < 0 or index >= len(self._document):
                return None
            return self._document.load_page(index)
        except Exception:
            return None


QPdfDocument = _QtPdfDocument if _QtPdfDocument is not None else _PyMuPdfDocument
QSize = _QSize
