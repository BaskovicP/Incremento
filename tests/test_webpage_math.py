"""Render imported webpage equations using the same runtime shipped with Anki."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent


def test_offline_imports_render_mathjax_source_and_captured_math():
    script = dedent(r'''
        from concurrent.futures import ThreadPoolExecutor
        import zipfile
        from unittest.mock import patch
        from backend import markdown_manager

        from bs4 import BeautifulSoup
        from PyQt6.QtCore import QCoreApplication
        from backend.webpage_document import prepare_webpage_document
        from backend.webpage_export import prepare_export_html
        from backend.webpage_resources import build_offline_webpage_html

        app = QCoreApplication([])
        html = r"""<article><h1>Probability</h1>
        <p>Probability: \[ \left(\frac14\right)^{15} \]</p>
        <p>The fact that \(4^5 = 2^{10} = 1024\) gives an approximation.</p>
        <p><mjx-container display="true"><mjx-math aria-hidden="true">VISUAL COPY</mjx-math>
        <mjx-assistive-mml><math><mfrac><mn>1</mn><mn>1000</mn></mfrac></math></mjx-assistive-mml>
        </mjx-container></p>
        <p><span class="MathJax_Preview">OLD PREVIEW</span><script type="math/tex; mode=display">
        \sqrt{9}</script></p>
        <pre>Leave \(x^2\) as code</pre>
        <script>window.sourceScriptRan = true</script></article>"""
        url = 'https://example.test/math'

        def verify(snapshot):
            soup = BeautifulSoup(snapshot, 'html.parser')
            assert soup.select_one('p > math[display="block"] msup mfrac').get_text(strip=True) == '14'
            assert soup.select_one('p > math:not([display="block"]) msup').get_text(strip=True) == '45'
            assert [node.get_text(strip=True) for node in soup.select('math mfrac')] == ['14', '11000']
            assert soup.select_one('math[display="block"] msqrt').get_text(strip=True) == '9'
            assert len(soup.select('math')) == 4
            assert 'VISUAL COPY' not in soup.get_text()
            assert 'OLD PREVIEW' not in soup.get_text()
            assert r'\(x^2\)' in soup.pre.get_text()
            assert soup.script is None

        def prepare_imports():
            for layout in ('print', 'website', 'article'):
                verify(build_offline_webpage_html(prepare_export_html(html, url, style=layout), url, timeout_sec=0))
            with prepare_webpage_document(url, html=html, capture_format='html') as prepared:
                with zipfile.ZipFile(prepared.path) as archive:
                    verify(archive.read('OEBPS/section-1.html'))
                    assert b'frac14' in archive.read('source.md')

            with prepare_webpage_document(url, html=html, capture_format="markdown") as prepared:
                with zipfile.ZipFile(prepared.path) as archive:
                    page = BeautifulSoup(archive.read("OEBPS/section-1.xhtml"), "html.parser")
                    assert page.select_one('math[display="block"] msup mfrac').get_text(strip=True) == "14"
                    assert page.select_one('math:not([display="block"]) msup').get_text(strip=True) == "45"
                    assert page.select_one('math[display="block"] msqrt').get_text(strip=True) == "9"
                    assert r"\(x^2\)" in page.pre.get_text()
                    assert b"frac14" in archive.read("source.md")
                    assert b"<math" not in archive.read("source.md")

                    assert "OLD PREVIEW" not in page.get_text()
                    saved = markdown_manager.MarkdownDocument(
                        archive.read("source.md").decode(), "revision", {}, {}, b"", capture=prepared.capture
                    )
                with patch.object(markdown_manager, "load_markdown_document", return_value=saved):
                    exported = markdown_manager.export_markdown_document("", "Test", "math.epub", "html")
                    offline = BeautifulSoup(exported, "html.parser")
                    assert offline.select_one("msup mfrac").get_text(strip=True) == "14"
                    assert offline.script is None
                    plain = markdown_manager.export_markdown_document("", "Test", "math.epub", "txt")
                    assert b"frac14" in plain

        with ThreadPoolExecutor(max_workers=1) as executor:
            executor.submit(prepare_imports).result(timeout=20)
        print('offline math verified')
    ''')
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "QT_LOGGING_RULES": "qt.qml.usedbeforedeclared=false"},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "offline math verified" in result.stdout


def test_captured_assistive_math_retains_only_passive_presentation():
    from bs4 import BeautifulSoup
    from webpage_export import prepare_export_html

    html = """<p><mjx-container><mjx-assistive-mml><math href="/bad" onload="bad()">
    <semantics><mfrac><mi><img src="https://example.test/remote">x</mi><mn>2</mn></mfrac>
    <annotation-xml encoding="text/html"><script>bad()</script></annotation-xml>
    </semantics></math></mjx-assistive-mml></mjx-container></p>"""

    output = prepare_export_html(html, "https://example.test/math", style="website")
    soup = BeautifulSoup(output, "html.parser")

    assert str(soup.math) == '<math xmlns="http://www.w3.org/1998/Math/MathML"><mfrac><mi>x</mi><mn>2</mn></mfrac></math>'
    assert "example.test/remote" not in output
    assert not soup.find(["annotation-xml", "img", "script"])


def test_dynamic_capture_only_falls_back_for_visible_tex_source():
    from webpage_math import has_unrendered_webpage_math

    assert has_unrendered_webpage_math(r"<p>\[ 4^5 = 2^{10} = 1024 \]</p>")
    assert has_unrendered_webpage_math(r'<script type="math/tex; mode=display">\sqrt{9}</script>')
    assert not has_unrendered_webpage_math(r"<script>let delimiters = ['\(', '\)']</script><code>\(x\)</code>")
    assert not has_unrendered_webpage_math(r"<p>\[ unfinished example and a $10 price</p>")
