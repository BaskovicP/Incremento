"""Large-document resource lifecycle in the shipped viewer, with synthetic PDFs."""
import os
from pathlib import Path
import subprocess
from textwrap import dedent

import pytest


@pytest.mark.parametrize('side_reader', [False, True], ids=['main', 'side'])
def test_large_pdf_keeps_rendering_bounded_and_snapshot_crops_correct(tmp_path, side_reader):
    from webpage_browser import browser_runtime, _runtime_dir

    runtime = browser_runtime()
    if runtime is None:
        pytest.skip('Optional webpage browser component has not been explicitly installed')
    script = dedent(r'''
        import base64, sys
        from pathlib import Path
        from urllib.parse import urlsplit
        sys.path.insert(0, sys.argv[1])
        from playwright.sync_api import sync_playwright, expect
        import pymupdf

        root = Path.cwd()
        sys.path.insert(0, str(root/'backend'))
        from pdf_byte_ranges import PdfByteRangeSource
        target = Path(sys.argv[4]) / 'user_files' / 'Synthetic' / 'pdfs' / 'textbook.pdf'
        target.parent.mkdir(parents=True)
        with pymupdf.open() as pdf:
            for number in range(1, 1748):
                sheet = pdf.new_page(width=600, height=800)
                sheet.insert_text((40, 40), f'Synthetic page {number}', fontsize=18)
                if number == 1:
                    sheet.insert_text((40, 70), 'Repeated search marker', fontsize=18)
                    sheet.insert_text((40, 780), 'Repeated search marker', fontsize=18)
                if number <= 12:
                    width, height = (2560, 3300) if number == 2 else (1600, 1680)
                    image = pymupdf.Pixmap(pymupdf.csRGB, width, height,
                        bytes((pixel * 37 + number) % 256 for pixel in range(256)) * (width * height * 3 // 256),
                        False)
                    sheet.insert_image(pymupdf.Rect(40, 180, 560, 760), pixmap=image)
                sheet.draw_rect(pymupdf.Rect(270, 80, 330, 130), color=(1, 0, 0), fill=(1, 0, 0))
            pdf.save(target)
        source = PdfByteRangeSource(sys.argv[4], 'Synthetic', 42, target)
        assert target.stat().st_size > 96_000_000
        reads = []
        def read_range(request):
            reads.append((request['begin'], request['end']))
            return {**request, 'data': base64.b64encode(source.read(request['begin'], request['end'])).decode()}

        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=sys.argv[2], headless=True, chromium_sandbox=True)
            page = browser.new_page(viewport={'width': 1400, 'height': 1000}, device_scale_factor=2)
            page.set_default_timeout(10000)
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('console', lambda message: errors.append(message.text) if message.type == 'error' else None)
            page.expose_function('testReadPdfRange', read_range)
            assets = {f'/web/{name}': root/'web'/name for name in (
                'pdf_dock.html', 'dist/pdf_viewer.js', 'pdfjs/pdf.min.js', 'pdfjs/pdf.worker.min.js')}
            def respond(route):
                path = urlsplit(route.request.url).path
                if path == '/textbook.pdf':
                    raise AssertionError('Local PDFs must not fall back to a whole-file fetch')
                elif path in assets:
                    route.fulfill(path=str(assets[path]),
                        content_type='text/html' if path.endswith('.html') else 'text/javascript')
                else:
                    route.abort()
            page.route('**/*', respond)
            side = sys.argv[3] == '1'
            page.goto('http://incremento.test/web/pdf_dock.html' + ('?reference=reader' if side else ''))
            page.wait_for_function('() => typeof window.' + ('incrementoReferenceStart' if side else 'incrementoPdfStart') + ' === "function"')
            page.evaluate("""({side, metadata}) => {
                window.testReferenceCommands = [];
                window.incrementoReferenceCommand = value => window.testReferenceCommands.push(value);
                window.testCommands = []; window.pycmd = c => {
                    if (c.startsWith('incremento_pdf_range:')) {
                        window.testReadPdfRange(JSON.parse(c.slice('incremento_pdf_range:'.length)))
                            .then(reply => window.incrementoReceivePdfRange?.(reply));
                    } else window.testCommands.push(c);
                };
                window.testPages = new Map(); window.testDocumentLoads = 0;
                // PDF.js exports getters: clone them into writable properties
                // so this instrumentation actually captures the library pages.
                window.pdfjsLib = {...window.pdfjsLib};
                const original = window.pdfjsLib.getDocument;
                window.pdfjsLib.getDocument = options => {
                    window.testDocumentLoads++;
                    const task = original(options);
                    task.promise.then(doc => {
                        const getPage = doc.getPage.bind(doc);
                        doc.getPage = number => getPage(number).then(sheet => {
                            window.testPages.set(number, sheet); return sheet;
                        });
                    });
                    return task;
                };
                if (window.pdfjsLib.getDocument === original) throw new Error('PDF.js instrumentation did not install');
                const worker = 'http://incremento.test/web/pdfjs/pdf.worker.min.js';
                const url = 'http://incremento.test/textbook.pdf';
                if (side) window.incrementoReferenceStart({card_id: 42, filename: 'textbook.pdf',
                    page: 1, zoom: 4, url, worker, highlights: [], byte_range: metadata});
                else {
                    window._pdfWorkerSrc = worker; window._pdfFileUrl = url;
                    window._incPdfByteRange = metadata;
                    window.incrementoPdfStart(42, 'textbook.pdf', 1, 4);
                }
            }""", {'side': side, 'metadata': source.descriptor})

            def ready(number):
                try:
                    page.wait_for_function("""number => {
                        const canvas = [...document.querySelectorAll('#pdf-canvas-wrapper > canvas')]
                            .find(c => c.style.display === 'block' && +c.dataset.pdfPage === number);
                        return canvas && document.querySelector('#pdf-text-layer')?.textContent.includes(`Synthetic page ${number}`);
                    }""", arg=number)
                except Exception as error:
                    raise AssertionError({'page': number, 'errors': errors, 'reads': reads[-10:],
                        'bytes': sum(end-begin for begin, end in reads),
                        'view': page.locator('body').inner_text()[:500]}) from error

            ready(1)
            assert page.evaluate('() => testPages.has(1)'), 'resource checks require a captured page proxy'
            assert sum(end-begin for begin, end in reads) < target.stat().st_size * .75, reads
            assert all(end-begin <= 262144 for begin, end in reads)
            canvas = page.locator('#pdf-canvas-wrapper > canvas:visible')
            geometry = canvas.evaluate('c => ({width: c.width, height: c.height, css: c.getBoundingClientRect().toJSON()})')
            assert geometry['width'] * geometry['height'] <= 8_000_000, geometry
            assert geometry['css']['width'] == 600 * 4, geometry
            page.get_by_role('button', name='Annotate', exact=True).click()
            page.locator('button').filter(has_text='Snapshot').first.click()
            page.locator('[data-pdf-snapshot-overlay]').wait_for()
            # At 4x width the marked passage is beyond the initial viewport.
            canvas.evaluate("""c => {
                const rect = c.getBoundingClientRect();
                window.scrollTo({
                    left: window.scrollX + rect.left + rect.width * .5 - window.innerWidth / 2,
                    top: window.scrollY + rect.top + rect.height * .125 - window.innerHeight / 2,
                    behavior: 'instant'
                });
            }""")
            box = canvas.bounding_box()
            x1, y1 = box['x'] + box['width'] * .48, box['y'] + box['height'] * .115
            x2, y2 = box['x'] + box['width'] * .52, box['y'] + box['height'] * .135
            page.mouse.move(x1, y1); page.mouse.down()
            page.mouse.move(x2, y2, steps=2); page.mouse.up()
            page.wait_for_function("() => testCommands.some(c => c.startsWith('incremento_pdf_snapshot:'))")
            capture = page.evaluate("""async () => {
                const command = testCommands.find(c => c.startsWith('incremento_pdf_snapshot:'));
                const {image} = JSON.parse(command.slice('incremento_pdf_snapshot:'.length));
                const bitmap = new Image(); bitmap.src = image; await bitmap.decode();
                const canvas = document.createElement('canvas'); canvas.width = bitmap.width; canvas.height = bitmap.height;
                const ctx = canvas.getContext('2d'); ctx.drawImage(bitmap, 0, 0);
                return {width: bitmap.width, height: bitmap.height,
                    pixel: [...ctx.getImageData(bitmap.width >> 1, bitmap.height >> 1, 1, 1).data]};
            }""")
            assert abs(capture['width'] - 2 * (x2 - x1)) <= 2, 'The region is rendered at display density'
            assert capture['pixel'] == [255, 0, 0, 255], capture

            for number in [*range(2, 13), 1747, 1]:
                current = int(canvas.get_attribute('data-pdf-page'))
                page.evaluate('delta => window.incrementoPdfNav(delta)', number - current)
                ready(number)
                assert page.evaluate('number => testPages.has(number)', number)
                if number == 2:
                    assert page.evaluate("""() => {
                        const sheet = testPages.get(2);
                        return [...sheet._intentStates.values()].some(({operatorList}) =>
                            operatorList.argsArray.some(args => {
                                const id = args?.[0];
                                const image = typeof id === 'string' && sheet.objs.has(id) && sheet.objs.get(id);
                                return image?.width === 2560 && image?.height === 3300;
                            }));
                    }"""), 'The full-resolution scan must survive PDF.js image decoding'
                surfaces = page.locator('#pdf-canvas-wrapper > canvas').evaluate_all('nodes => nodes.map(c => c.width * c.height)')
                assert sum(surfaces) <= 8_000_000, surfaces
                # Inspect actual PDF.js resources; the library's cleanup must
                # clear operator lists rather than only evict our own handles.
                retained = page.evaluate('[...testPages.values()].filter(p => p._intentStates.size > 0).length')
                assert retained <= 11, retained
                assert page.evaluate("""number => [...testPages.entries()].every(([n, p]) =>
                    p._intentStates.size === 0 || Math.abs(n - number) <= 5)""", number)
            expect(page.locator('#pdf-text-layer')).to_contain_text('Synthetic page 1')
            zoom = page.get_by_role('textbox', name='Zoom', exact=True)
            zoom.fill('72.5')
            zoom.press('Enter')
            page.wait_for_function("testCommands.includes('incremento_pdf_zoom:42:0.725')")
            expect(zoom).to_have_value('72.5')
            # Keep part of the 580 px page below the viewport so the search
            # location can also exercise the reference pane's scroll ratio.
            page.set_viewport_size({'width': 1400, 'height': 500})
            page.get_by_role('button', name='Search', exact=True).click()
            page.get_by_placeholder('Search this PDF').fill('Repeated search marker')
            page.wait_for_function("""testCommands.includes(
                'incremento_pdf_find:{"query":"Repeated search marker"}')""")
            matches = {'query': 'Repeated search marker', 'jump': True, 'hits': [
                {'page': 1, 'occurrence': 0}, {'page': 1, 'occurrence': 1},
            ]}
            page.evaluate('state => window.incrementoReceivePdfSearchState(state)', {**matches, 'activeIndex': 0})
            reveal = page.locator('[data-inc-excerpt-reveal="1"]')
            expect(reveal).to_have_count(1)
            top = reveal.evaluate('e => parseFloat(e.style.top)')
            page.get_by_role('button', name='Next', exact=True).click()
            page.wait_for_function("""testCommands.includes('incremento_pdf_find_nav:{"direction":1}')""")
            page.evaluate('state => window.incrementoReceivePdfSearchState(state)', {**matches, 'activeIndex': 1})
            page.wait_for_function("""top => parseFloat(
                document.querySelector('[data-inc-excerpt-reveal="1"]')?.style.top) > top + 300""", arg=top)
            assert page.evaluate('testDocumentLoads') == 1
            if side:
                page.get_by_role('button', name='More', exact=True).click()
                page.get_by_role('button', name='Copy Link to This Place', exact=True).click()
                copied = page.evaluate('testReferenceCommands.at(-1)')
                assert (copied['action'], copied['cardId'], copied['page']) == ('copy', 42, 1)
                assert 0 < copied['scrollRatio'] <= 1
            browser.close()
    ''')
    result = subprocess.run(
        [runtime[0], '-I', '-c', script, str(_runtime_dir()/'packages'), runtime[1],
         '1' if side_reader else '0', str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1], env=dict(os.environ),
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
