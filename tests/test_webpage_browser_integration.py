"""Optional real Chromium check with deterministic, brokered network responses."""

import os
from pathlib import Path
import subprocess
import sys
from textwrap import dedent

import pytest
from bs4 import BeautifulSoup

from webpage_browser import browser_runtime, _runtime_dir, render_browser_pdf
from webpage_export import prepare_export_html
from webpage_resources import build_offline_webpage_html


def test_disposable_worker_timeout_removes_its_temporary_output(tmp_path, monkeypatch):
    if browser_runtime() is None:
        pytest.skip("Optional webpage browser component has not been explicitly installed")
    import tempfile
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))

    with pytest.raises(TimeoutError, match="timed out"):
        render_browser_pdf("https://93.184.216.34/article", "<script>while(true){}</script>",
                           style="website", include_links=False, links_heading="Links", timeout_sec=1)

    assert list(tmp_path.iterdir()) == []


def test_zap_snapshot_embeds_the_responsive_image_loaded_by_chromium(tmp_path):
    runtime = browser_runtime()
    if runtime is None:
        pytest.skip("Optional webpage browser component has not been explicitly installed")
    script = dedent('''
        import base64, io, sys
        from pathlib import Path
        sys.path[:0] = sys.argv[1:3]
        import webpage_browser as module

        gif = base64.b64decode('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7')
        def fetch(request, *, timeout):
            assert request.full_url == 'https://93.184.216.34/chart.gif', request.full_url
            response = io.BytesIO(gif)
            response.headers = {'Content-Type': 'image/gif'}
            response.geturl = lambda: request.full_url
            return response

        module.open_public_http = fetch
        html = ('<nav>Remove this banner</nav><article><picture>'
                '<source srcset="/chart.gif"><img src="/unavailable.gif" alt="Chart">'
                '</picture></article>')
        request = dict(url='https://93.184.216.34/article', html=html, output_kind='html', timeout_sec=20)
        Path(sys.argv[4]).write_bytes(module._capture(request, sys.argv[3]))
    ''')
    root = Path(__file__).resolve().parents[1]
    snapshot_path = tmp_path / "capture.html"
    result = subprocess.run([runtime[0], "-I", "-c", script, str(_runtime_dir() / "packages"),
                             str(root / "backend"), runtime[1], str(snapshot_path)],
                            capture_output=True, text=True, timeout=25)
    assert result.returncode == 0, result.stdout + result.stderr
    base_url, captured = snapshot_path.read_text().split("\n", 1)

    # The offline preview can open after the original image URL stops responding.
    prepared = prepare_export_html(captured, base_url, style="website")
    offline = build_offline_webpage_html(prepared, base_url, timeout_sec=0)

    preview = BeautifulSoup(offline, "html.parser")
    assert preview.nav.get_text() == "Remove this banner"
    assert preview.find("img", alt="Chart").get("src") == (
        "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
    )


def test_browser_pdf_includes_javascript_content_links_and_screen_or_article_layout(tmp_path):
    runtime = browser_runtime()
    if runtime is None:
        pytest.skip("Optional webpage browser component has not been explicitly installed")
    script = dedent('''
        import base64, io, json, sys, time
        from pathlib import Path
        sys.path[:0] = [sys.argv[1], sys.argv[2]]
        import webpage_browser as module
        from playwright.async_api import Page
        calls = []
        image_wait_budgets = []
        original_evaluate = Page.evaluate

        async def measure_image_wait(self, expression, arg=None):
            if expression == module._PREPARE_PAGE:
                image_wait_budgets.append(arg)
            return await original_evaluate(self, expression, arg)

        Page.evaluate = measure_image_wait
        diagram = 'https://93.184.216.34/older/diagram.gif'
        responsive_diagram = 'https://93.184.216.34/responsive.gif'
        broken_variant = 'https://93.184.216.34/unavailable.webp'
        gif = base64.b64decode(
            'R0lGODlhKAAYAPABAAAA/////yH5BAAAAAAALAAAAAAoABgAAAJPjI+py+0P4wOyNoCtPrhv63nfJIoj01Fcdiqpy7bG'
            'u5inXccfjuqgfwFGeA5iUEhSQWgbI4K5Q86cFSP1p3ymttyuF/cNi7mJsfkrS6sfBQA7'
        )
        def fetch(request, *, timeout):
            calls.append(request.full_url)
            if request.full_url == diagram:
                # The lazy image starts loading during page preparation. Model
                # a server response after the former 2.5-second image wait.
                time.sleep(3.2)
            body = {
                'https://93.184.216.34/dynamic.js': ('text/javascript', b'setTimeout(()=>fetch("/api").then(r=>r.json()).then(data=>{const p=document.createElement("p");p.textContent=data.text;document.querySelector("article").append(p)}),200)'),
                'https://93.184.216.34/api': ('application/json', b'{"text":"Loaded by JavaScript"}'),
                diagram: ('image/gif', gif),
                responsive_diagram: ('image/gif', gif),
                broken_variant: ('text/html', b'Image unavailable'),
            }
            mime, data = body[request.full_url]
            response = io.BytesIO(data)
            response.headers = {'Content-Type': mime}
            response.geturl = lambda: request.full_url.replace('/older/', '/newer/')
            return response
        module.open_public_http = fetch
        html = ('<html><head><title>Article fixture</title>'
                '<style>h1{color:#123456}@media print{.screen-only{display:none}}</style></head>'
                '<body><nav>WEBSITE MENU</nav><article><h1>Article fixture</h1>'
                '<p class="screen-only">Screen appearance text</p><a href="/reference">A reference</a>'
                '<details><summary>More</summary><p>Expanded detail text</p></details>'
                '<img data-src="/older/diagram.gif"><img data-src="/older/diagram.gif">'
                '<picture><source type="image/webp" srcset="/unavailable.webp">'
                '<img src="/responsive.gif" alt="Responsive diagram"></picture>'
                '</article><script src="/dynamic.js"></script></body></html>')
        for style in ('website', 'article'):
            request = dict(url='https://93.184.216.34/article', html=html, style=style,
                           include_links=True, links_heading='Links', timeout_sec=45,
                           extend_image_wait=(style == 'website'))
            pdf = module._capture(request, sys.argv[3])
            Path(sys.argv[4], style + '.pdf').write_bytes(pdf)
        assert calls.count('https://93.184.216.34/dynamic.js') == 2, calls
        assert calls.count('https://93.184.216.34/api') == 2, calls
        assert calls.count(broken_variant) == calls.count(responsive_diagram) == 2, calls
        assert len(image_wait_budgets) == 3, image_wait_budgets
        assert image_wait_budgets[0] > 20000, image_wait_budgets
        assert all(budget <= 20000 for budget in image_wait_budgets[1:]), image_wait_budgets
        print('Dynamic capture verified')
    ''')
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run([runtime[0], "-I", "-c", script, str(_runtime_dir() / "packages"),
                             str(root / "backend"), runtime[1], str(tmp_path)],
                            capture_output=True, text=True, timeout=45, env=dict(os.environ))
    assert result.returncode == 0, result.stdout + result.stderr
    inspect = dedent('''
        import sys, pymupdf
        from pathlib import Path
        for style in ('website', 'article'):
            with pymupdf.open(Path(sys.argv[1]) / (style + '.pdf')) as doc:
                text = ''.join(page.get_text() for page in doc)
                assert 'Loaded by JavaScript' in text, text
                assert 'Expanded detail text' in text, text
                assert 'Screen appearance text' in text, text
                assert ('WEBSITE MENU' in text) == (style == 'website'), text
                links = [link.get('uri') for page in doc for link in page.get_links()]
                assert 'https://93.184.216.34/reference' in links, links
                assert 'https://93.184.216.34/reference' in text, text
                sizes = [(image['width'], image['height']) for page in doc for image in page.get_image_info()]
                assert sizes.count((40, 24)) == 3, sizes
                doc[0].get_pixmap().save(Path(sys.argv[1]) / (style + '.png'))
    ''')
    result = subprocess.run([sys.executable, "-c", inspect, str(tmp_path)], capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stdout + result.stderr
