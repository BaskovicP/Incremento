"""Exercise same-document refresh in the shipped PDF reference pane."""

import os
from pathlib import Path
import subprocess
from textwrap import dedent

import pytest


def test_reference_refresh_keeps_the_live_page_painted_while_the_new_canvas_renders():
    from webpage_browser import browser_runtime, _runtime_dir

    runtime = browser_runtime()
    if runtime is None:
        pytest.skip('Optional webpage browser component has not been explicitly installed')
    script = dedent(r'''
        import sys
        from pathlib import Path
        sys.path.insert(0, sys.argv[1])
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=sys.argv[2], headless=True, chromium_sandbox=True)
            page = browser.new_page(viewport={'width': 800, 'height': 700}, offline=True)
            page.goto((Path.cwd()/'web/pdf_dock.html').as_uri() + '?reference=reader')
            page.wait_for_function('typeof window.incrementoReferenceStart === "function"')
            page.evaluate("""() => {
                window.pycmd = () => {};
                window.pdfjsLib = {...window.pdfjsLib, getDocument: ({url}) => ({
                    destroy: async () => {},
                    promise: Promise.resolve({
                        numPages: 2, getPage: async n => ({
                            pageNumber: n,
                            getViewport: ({scale}) => ({scale, width: 600 * scale, height: 1600 * scale}),
                            render: ({canvasContext}) => {
                                const paint = () => {
                                    canvasContext.fillStyle = url === 'before.pdf' ? 'red' : 'blue';
                                    canvasContext.fillRect(0, 0, 40, 40);
                                };
                                return {cancel() {}, promise: url === 'before.pdf' ? Promise.resolve().then(paint)
                                    : new Promise(resolve => {window.finishRefresh = () => {paint(); resolve();};})};
                            },
                        }),
                    }),
                })};
                window.referenceConfig = {card_id: 42, filename: 'book.pdf', page: 2, zoom: 1,
                    scroll_ratio: .35, max_page: 2, url: 'before.pdf'};
                window.incrementoReferenceStart(referenceConfig);
            }""")
            page.locator('canvas[data-pdf-page="2"]:visible').wait_for()
            page.evaluate('window.scrollTo(0, 720)')
            page.wait_for_function('window.scrollY === 720')
            read = """() => {
                const canvas = document.querySelector('canvas[data-pdf-page]:not([style*="display: none"])');
                return canvas && [Number(canvas.dataset.pdfPage), window.scrollY, canvas.offsetWidth,
                    Array.from(canvas.getContext('2d').getImageData(5, 5, 1, 1).data)];
            }"""
            before = [2, 720, 600, [255, 0, 0, 255]]
            assert page.evaluate(read) == before
            page.evaluate("""() => {
                const refresh = window.incrementoReferenceRefresh || window.incrementoReferenceReload;
                refresh({...window.referenceConfig, page: 1, zoom: .5, scroll_ratio: .1, url: 'after.pdf'});
            }""")
            page.wait_for_function('typeof window.finishRefresh === "function"')
            page.evaluate('async () => {await new Promise(requestAnimationFrame); await new Promise(requestAnimationFrame);}')
            during = page.evaluate(read)
            assert during == before, f'The old painted page must stay in place during refresh: {during}'
            page.evaluate('window.finishRefresh()')
            page.wait_for_function("""() => [...document.querySelectorAll('canvas[data-pdf-page]')].some(canvas =>
                canvas.getClientRects().length && canvas.getContext('2d').getImageData(5, 5, 1, 1).data[2] === 255)""")
            assert page.evaluate(read) == [2, 720, 600, [0, 0, 255, 255]]
            browser.close()
    ''')
    result = subprocess.run(
        [runtime[0], '-I', '-c', script, str(_runtime_dir() / 'packages'), runtime[1]],
        cwd=Path(__file__).resolve().parents[1], env=dict(os.environ), capture_output=True, text=True, timeout=35,
    )
    assert result.returncode == 0, result.stdout + result.stderr
