"""Exercise shipped reader controls in an isolated browser with synthetic data."""
import os
from pathlib import Path
import subprocess
from textwrap import dedent

import pytest


@pytest.mark.parametrize('scale', [1, 1.5])
def test_pdf_essential_controls_and_drawers_fit_narrow_and_wide_readers(tmp_path, scale):
    from webpage_browser import browser_runtime, _runtime_dir
    runtime = browser_runtime()
    if runtime is None:
        pytest.skip('Optional webpage browser component has not been explicitly installed')
    script = dedent(r'''
        import json, sys
        from pathlib import Path
        sys.path.insert(0, sys.argv[1])
        from playwright.sync_api import sync_playwright
        root = Path.cwd()
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=sys.argv[2], headless=True, chromium_sandbox=True)
            page = browser.new_page(viewport={'width':900, 'height':700}, device_scale_factor=float(sys.argv[3]))
            page.goto((root/'web/pdf_dock.html').as_uri())
            page.wait_for_function('typeof window.incrementoPdfStart === "function"')
            # Highlights become visible only when the first page is displayed.
            # A rejected load would leave them staged for a page that never arrives.
            page.evaluate("""() => {
                window.testCommands=[];window.pycmd=c=>window.testCommands.push(c);
                window.pdfjsLib = {...window.pdfjsLib, getDocument: () => ({
                    destroy: async () => {},
                    promise: Promise.resolve({numPages: 1, getPage: async () => ({
                        pageNumber: 1,
                        getViewport: ({scale}) => ({scale, width: 600 * scale, height: 800 * scale}),
                        render: () => ({cancel() {}, promise: Promise.resolve()}),
                    })}),
                })};
                window.incrementoPdfStart(42,'synthetic.pdf',1,1,0,1);
            }""")
            page.locator('canvas[data-pdf-card="42"]:visible').wait_for(timeout=5000)
            controls = page.locator('#pdf-controls')
            read_next = controls.get_by_role('button', name='Read next', exact=True)
            assert read_next.count() == 0
            page.evaluate("window.incrementoSetPdfReadingQueueNext({cardId:99,label:'Read next'})")
            assert read_next.count() == 0
            page.evaluate("window.incrementoSetPdfReadingQueueNext({cardId:42,label:'Read next'})")
            read_next.click()
            assert page.evaluate("testCommands.includes('incremento_pdf_read_next:42')")
            complete = controls.get_by_role('button', name='Mark complete', exact=True)
            page.evaluate("window.incrementoSetPdfReadingQueueNext({cardId:99,plan:{label:'Mark complete',complete:true}})")
            assert complete.count() == 0
            page.evaluate("window.incrementoSetPdfReadingQueueNext({cardId:42,plan:{label:'Mark complete',complete:true}})")
            complete.click()
            assert page.evaluate("testCommands.includes('incremento_pdf_plan_completion:42:1')")
            page.evaluate("window.incrementoSetPdfReadingQueueNext({cardId:42,plan:{label:'Mark unfinished',complete:false}})")
            controls.get_by_role('button', name='Mark unfinished', exact=True).click()
            assert page.evaluate("testCommands.includes('incremento_pdf_plan_completion:42:0')")
            page.evaluate("window.incrementoSetPdfReadingQueueNext({cardId:42,label:'Read next'})")
            for width in (900,350):
                page.set_viewport_size({'width':width, 'height':700})
                for label in ('Read to here','Extract','Review All'):
                    assert controls.get_by_role('button', name=label, exact=True).is_visible(), label
                assert controls.bounding_box()['height'] <= 350
                controls.get_by_role('button', name='Annotate', exact=True).click()
                controls.locator('[title="Show highlights list"]').wait_for()
                assert controls.locator('button[aria-label^="Use "]').count() == 8
                opener = controls.locator('[title="Show highlights list"]')
                page.evaluate("""window.incrementoReceivePdfHighlights(Array.from({length: 55}, (_, i) => ({
                    id: innerWidth + '-' + i, page: 1, color: 'green', rects: [{x: 0, y: i*4, w: 40, h: 3}],
                    text: 'Passage ' + i + ' ' + 'word '.repeat(130)
                })))""")
                opener.click()
                panel = page.get_by_role('region', name='PDF Highlights')
                panel.wait_for(timeout=2000)
                assert panel.evaluate('el => el.scrollWidth <= el.clientWidth')
                first = panel.get_by_role('article').first
                first.get_by_role('button', name='Show more').click()
                first.get_by_role('button', name='Show less').click()
                panel.get_by_role('button', name='Previous Highlight').click()
                active = panel.locator('[aria-current=true]')
                assert 'Passage 54 ' in active.inner_text()
                assert active.bounding_box()['y'] < panel.bounding_box()['y'] + panel.bounding_box()['height']
                page.keyboard.press('Escape')
                assert opener.evaluate('el => el === document.activeElement')
                assert controls.locator('button, input, select').evaluate_all("""nodes=>nodes.filter(el=>el.getClientRects().length).every(el=>{
                    const r=el.getBoundingClientRect();return r.left>=-1 && r.right<=innerWidth+1;
                })"""), 'Toolbar controls must fit the current pane width'
                controls.get_by_role('button', name='Annotate', exact=True).click()
                controls.get_by_role('button', name='Search', exact=True).click()
                controls.get_by_placeholder('Search this PDF').wait_for()
                assert page.evaluate("testCommands.filter(c=>c.startsWith('incremento_pdf_controls:')).length") == 0
                controls.get_by_role('button', name='Close', exact=True).click()
                controls.get_by_role('button', name='More', exact=True).click()
                assert controls.get_by_role('combobox', name='PDF appearance', exact=True).is_visible()
                controls.get_by_role('button', name='More', exact=True).click()
            controls.get_by_role('button', name='Show controls', exact=True).click()
            assert read_next.is_visible()
            assert controls.get_by_role('button', name='Minimize controls', exact=True).is_visible()
            assert page.evaluate("testCommands.filter(c=>c.startsWith('incremento_pdf_controls:'))") == ['incremento_pdf_controls:{"cardId":42,"collapsed":false}']
            assert controls.bounding_box()['height'] <= 350
            # A control below the fold must remain reachable through toolbar scrolling.
            controls.get_by_role('button', name='Finished reading', exact=False).scroll_into_view_if_needed()
            assert controls.get_by_role('button', name='Finished reading', exact=False).is_visible()
            for width in (1663, 900, 350):
                page.set_viewport_size({'width': width, 'height': 900})
                sections = controls.locator('.reader-expanded-group')
                assert sections.count() == 4, 'Expanded tools have four named, aligned sections'
                boxes = [section.bounding_box() for section in sections.all()]
                assert all(abs(box['x'] - boxes[0]['x']) < 1 and abs(box['width'] - boxes[0]['width']) < 1 for box in boxes)
                assert all(a['y'] + a['height'] <= b['y'] for a, b in zip(boxes, boxes[1:])), 'Sections keep a predictable vertical order'
                if width == 1663:
                    search = controls.get_by_role('button', name='Search', exact=True).bounding_box()
                    contents = controls.get_by_role('button', name='Contents', exact=True).bounding_box()
                    assert abs(search['y'] - contents['y']) < 1, 'Search must share the navigation button row'
                    extract = controls.get_by_role('button', name='Extract', exact=True).bounding_box()
                    snapshot = controls.get_by_role('button', name='Snapshot', exact=False).bounding_box()
                    assert abs(extract['y'] - snapshot['y']) < 1, 'Extract must share the capture button row'
                    assert controls.bounding_box()['height'] < 360, 'Full controls should fit at the screenshot width'
                assert controls.locator('button, input, select').evaluate_all("""nodes=>nodes.filter(el=>el.getClientRects().length).every(el=>{
                    const r=el.getBoundingClientRect();return r.left>=-1 && r.right<=innerWidth+1;
                })"""), 'Expanded controls must fit the current pane width'
            page.set_default_timeout(2500)
            page.set_viewport_size({'width': 900, 'height': 800})
            customize = controls.get_by_role('button', name='Edit toolbar', exact=True)
            edit = controls.locator('[data-toolbar-surface]')
            customize.click()
            assert not page.get_by_role('dialog').count()
            handle = edit.locator('[data-section-grip="read_to_here"]')
            first = edit.locator('[data-section-grip="contents"]')
            origin, destination = handle.bounding_box(), first.bounding_box()
            page.mouse.move(origin['x'] + 8, origin['y'] + 8)
            page.mouse.down()
            page.mouse.move(destination['x'] + 8, destination['y'] + 8)
            preview = edit.locator('[data-moving="section"]')
            assert preview.evaluate('el => getComputedStyle(el).outlineStyle') == 'solid'
            assert edit.locator('[data-section]').first.get_attribute('data-section') == 'read_to_here'
            page.mouse.up()
            assert preview.count() == 0
            handle.press('ArrowDown')
            assert edit.locator('[data-section]').first.get_attribute('data-section') == 'contents'
            source = edit.locator('[data-grip="zoom"]').bounding_box()
            target = edit.locator('[data-grip="contents"]').bounding_box()
            page.mouse.move(source['x'] + 10, source['y'] + 10)
            page.mouse.down()
            page.mouse.move(target['x'] + 5, target['y'] + 10)
            assert edit.locator('[data-toolbar-item]').first.get_attribute('data-toolbar-item') == 'zoom'
            page.mouse.up()
            edit.get_by_role('button', name='Larger').click()
            edit.get_by_text('Done', exact=True).click()
            bar = controls.get_by_role('group', name='My toolbar')
            assert bar.locator('[data-toolbar-item]').first.evaluate('el => el.style.zoom') == '1.1'
            assert page.evaluate("testCommands.some(c=>c.includes('\"items\":[\"zoom\",\"contents\"'))")
            customize.click()
            edit.get_by_text('Default toolbar', exact=True).click()
            edit.get_by_text('Done', exact=True).click()
            assert controls.locator('.reader-expanded-group').count() == 4
            customize.click()
            assert edit.locator('[data-toolbar-item]').first.get_attribute('data-toolbar-item') == 'zoom'
            page.keyboard.press('Escape')
            assert controls.locator('.reader-expanded-group').count() == 4
            saved = page.evaluate('window.incrementoPdfWorkspaceState()')
            assert saved['card_id'] == 42 and saved['controls']['collapsed'] is False
            controls.get_by_role('button', name='Minimize controls', exact=True).click()
            page.evaluate('state => window.incrementoPdfRestoreWorkspace(state)', saved)
            controls.get_by_role('button', name='Minimize controls', exact=True).wait_for()
            # Annotation reloads reuse the viewer and must retain the workspace view.
            page.evaluate("window.incrementoPdfStart(42,'synthetic.pdf',1,1,0,1)")
            controls.get_by_role('button', name='Minimize controls', exact=True).wait_for()
            page.evaluate("window.incrementoPdfStart(43,'other.pdf',1,1,0,1)")
            read_next.wait_for(state='hidden')
            browser.close()
    ''')
    result = subprocess.run([runtime[0], '-I', '-c', script, str(_runtime_dir()/'packages'), runtime[1], str(scale)],
        cwd=Path(__file__).resolve().parents[1], env=dict(os.environ), capture_output=True, text=True, timeout=35)
    assert result.returncode == 0, result.stdout + result.stderr


def test_pdf_refresh_keeps_a_zoomed_page_in_place_until_its_replacement_is_ready():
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
            page = browser.new_page(viewport={'width': 800, 'height': 700})
            page.goto((Path.cwd()/'web/pdf_dock.html').as_uri())
            page.wait_for_function('typeof window.incrementoPdfStart === "function"')
            page.evaluate("""() => {
                window.pycmd = () => {};
                let loads = 0;
                window.pdfjsLib = {...window.pdfjsLib, getDocument() {
                    const refresh = loads++ > 0;
                    return {destroy: async () => {}, promise: Promise.resolve({
                        numPages: 1, getPage: async () => ({
                            pageNumber: 1,
                            getViewport: ({scale}) => ({scale, width: 600 * scale, height: 800 * scale}),
                            render: () => ({
                                cancel() {},
                                promise: refresh ? new Promise(resolve => {window.finishRefresh = resolve;}) : Promise.resolve(),
                            }),
                        }),
                    })};
                }};
                window.incrementoPdfStart(42, 'synthetic.pdf', 1, 2);
            }""")
            page.locator('#pdf-canvas-wrapper > canvas[data-pdf-page]:visible').wait_for()
            page.evaluate('window.scrollTo(350, 0)')
            page.wait_for_function('window.scrollX === 350')
            measure = """() => {
                const wrapper = document.querySelector('#pdf-canvas-wrapper');
                const canvas = [...wrapper.querySelectorAll('canvas')].find(c => c.getClientRects().length);
                return [window.scrollX, wrapper.offsetWidth, canvas.getBoundingClientRect().left];
            }"""
            before = page.evaluate(measure)
            page.evaluate("window.incrementoPdfStart(42, 'synthetic.pdf', 1, 2)")
            page.wait_for_function('typeof window.finishRefresh === "function"')
            # Leave time for the browser to paint while the replacement is stalled.
            page.evaluate('async () => {await new Promise(requestAnimationFrame); await new Promise(requestAnimationFrame);}')
            during = page.evaluate(measure)
            assert during == before, f'the visible page moved while rendering: {before} → {during}'
            page.evaluate('window.finishRefresh()')
            page.locator('#pdf-canvas-a[data-pdf-page]:visible').wait_for()
            assert page.evaluate(measure) == before
            browser.close()
    ''')
    result = subprocess.run([runtime[0], '-I', '-c', script, str(_runtime_dir()/'packages'), runtime[1]],
        cwd=Path(__file__).resolve().parents[1], env=dict(os.environ), capture_output=True, text=True, timeout=35)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize('scenario', ['restore', 'capture'])
def test_pdf_reading_position_uses_the_rendered_page(scenario):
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
            page.goto((Path.cwd()/'web/pdf_dock.html').as_uri())
            page.wait_for_function('typeof window.incrementoPdfStart === "function"')
            page.evaluate("""() => {
                window.scrollReports = [];
                window.pycmd = command => {
                    if (command.startsWith('incremento_pdf_scroll:')) scrollReports.push(command);
                };
                window.pdfjsLib = {...window.pdfjsLib, getDocument: () => ({
                    destroy: async () => {},
                    promise: Promise.resolve({
                        numPages: 2, getPage: async n => ({
                            pageNumber: n,
                            getViewport: ({scale}) => ({scale, width: 600 * scale,
                                                        height: (n === 1 ? 1400 : 2600) * scale}),
                            render: () => ({
                                cancel() {},
                                promise: new Promise(resolve => {window.finishPage = resolve;}),
                            }),
                        }),
                    }),
                })};
            }""")
            paint = 'async () => {await new Promise(requestAnimationFrame); await new Promise(requestAnimationFrame);}'

            def start(card, number, ratio):
                page.evaluate("""([card, number, ratio]) => {
                    window.finishPage = null;
                    window.incrementoPdfStart(card, 'synthetic.pdf', number, 1, ratio);
                }""", [card, number, ratio])
                page.wait_for_function('typeof window.finishPage === "function"')
                page.evaluate(paint)

            def finish(number):
                page.evaluate('window.finishPage()')
                page.locator(f'canvas[data-pdf-page="{number}"]:visible').wait_for()
                page.evaluate(paint)

            if sys.argv[3] == 'restore':
                ratio = """() => {
                    const rect = document.querySelector('#pdf-canvas-wrapper').getBoundingClientRect();
                    const controls = parseInt(getComputedStyle(document.documentElement)
                        .getPropertyValue('--pdf-controls-height'), 10);
                    return -rect.top / (rect.height - (innerHeight - controls));
                }"""
                start(42, 1, .6)
                finish(1)
                first = page.evaluate(ratio)
                start(42, 2, .6)
                finish(2)
                second = page.evaluate(ratio)
                assert all(abs(value - .6) < .002 for value in (first, second)), (first, second)
            else:
                start(42, 1, .35)
                finish(1)
                state = page.evaluate("""() => {
                    const beforeScroll = window.incrementoPdfCaptureResumePosition?.();
                    window.scrollTo(0, 500);
                    window.dispatchEvent(new Event('scroll'));
                    const captured = window.incrementoPdfCaptureResumePosition?.();
                    Object.defineProperty(document, 'hidden', {value: true, configurable: true});
                    window.scrollTo(0, 650);
                    window.dispatchEvent(new Event('scroll'));
                    const afterHide = window.incrementoPdfCaptureResumePosition?.();
                    delete document.hidden;
                    return {beforeScroll, reports: scrollReports.length, captured, afterHide};
                }""")
                assert state['beforeScroll'] is None, state
                assert state['reports'] == 0, state
                assert state['captured']['cardId'] == 42 and state['captured']['page'] == 1, state
                assert .5 < state['captured']['scrollRatio'] < .75, state
                assert state['afterHide'] == state['captured'], state
                start(43, 1, 0)
                assert page.evaluate('window.incrementoPdfCaptureResumePosition()') is None
            browser.close()
    ''')
    result = subprocess.run([runtime[0], '-I', '-c', script, str(_runtime_dir()/'packages'), runtime[1], scenario],
        cwd=Path(__file__).resolve().parents[1], env=dict(os.environ), capture_output=True, text=True, timeout=35)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize('scenario', ['viewport', 'find', 'highlight'])
def test_pdf_annotation_refresh_preserves_the_visible_view_until_the_replacement_renders(scenario):
    from webpage_browser import browser_runtime, _runtime_dir

    runtime = browser_runtime()
    if runtime is None:
        pytest.skip('Optional webpage browser component has not been explicitly installed')
    script = dedent(r'''
        from base64 import b64encode
        import sys
        from pathlib import Path
        sys.path.insert(0, sys.argv[1])
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=sys.argv[2], headless=True, chromium_sandbox=True)
            page = browser.new_page(viewport={'width': 800, 'height': 700}, offline=True)
            page.goto((Path.cwd()/'web/pdf_dock.html').as_uri())
            page.wait_for_function('typeof window.incrementoPdfStart === "function"')
            page.evaluate("""() => {
                window.pycmd = () => {};
                window.syntheticHighlights = [{id: 'highlight', page: 1, text: 'synthetic', color: 'yellow',
                    rects: [{x: 100, y: 100, w: 200, h: 50}],
                    pdf_annotation: {kind: 'Highlight', xref: 1, color: [1, .8, .5], opacity: .5}}];
                let loads = 0;
                window.pdfjsLib = {...window.pdfjsLib, TextLayer: class {
                    constructor({container}) {
                        this.container = container;
                        const span = document.createElement('span');
                        span.style.cssText = 'position:absolute;left:100px;top:100px;font-size:16px';
                        span.textContent = 'needle';
                        this.textDivs = [span];
                    }
                    render() {
                        this.container.append(...this.textDivs);
                        return Promise.resolve();
                    }
                    cancel() {}
                }, getDocument() {
                    const initial = loads++ === 0;
                    return {destroy: async () => {}, promise: Promise.resolve({
                        numPages: 1, getPage: async () => ({
                            pageNumber: 1,
                            getTextContent: async () => ({items: [{str: 'needle'}]}),
                            getViewport: ({scale}) => ({scale, width: 600 * scale, height: 1100 * scale}),
                            render({canvasContext}) {
                                const ctx = canvasContext;
                                const paint = () => {
                                    ctx.fillStyle = 'white';
                                    ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height);
                                    if (initial) {
                                        ctx.fillStyle = '#ffe5bf';
                                        ctx.fillRect(100, 100, 200, 50);
                                    }
                                };
                                if (initial) paint();
                                const promise = initial ? Promise.resolve() : new Promise(resolve => {
                                    window.finishRefresh = () => {paint(); resolve();};
                                });
                                return {cancel() {}, promise};
                            }
                        })
                    })};
                }};
                window._incPdfHighlights = syntheticHighlights;
                window._pdfNativeHighlightsVisible = true;
                window.incrementoPdfStart(42, 'synthetic.pdf', 1, 1);
            }""")
            page.locator("canvas[data-pdf-card='42']:visible").wait_for()
            paint = 'async () => {await new Promise(requestAnimationFrame); await new Promise(requestAnimationFrame);}'
            controls = page.locator('#pdf-controls')
            appearance = controls.get_by_role('combobox', name='PDF appearance', exact=True)
            check_viewport = sys.argv[3] == 'viewport'
            check_find = sys.argv[3] == 'find'
            if check_viewport:
                controls.get_by_role('button', name='More', exact=True).click()
                appearance.wait_for()
            elif check_find:
                page.evaluate("""window.incrementoReceivePdfSearchState({
                    query: 'needle', replaceQuery: true, hits: [{page: 1, occurrence: 0}], activeIndex: 0, jump: true,
                })""")
                page.locator('[data-inc-excerpt-reveal]').wait_for()
            if check_viewport or check_find:
                page.evaluate('window.scrollTo(0, document.scrollingElement.scrollHeight)')
            page.evaluate(paint)
            before = page.evaluate('window.scrollY')

            def highlight_pixel():
                png = page.screenshot(clip={'x': 220, 'y': 125, 'width': 1, 'height': 1})
                return page.evaluate("""async png => {
                    const bytes = Uint8Array.from(atob(png), c => c.charCodeAt(0));
                    const image = await createImageBitmap(new Blob([bytes], {type: 'image/png'}));
                    const canvas = document.createElement('canvas');
                    canvas.width = canvas.height = 1;
                    const ctx = canvas.getContext('2d');
                    ctx.drawImage(image, 0, 0);
                    return Array.from(ctx.getImageData(0, 0, 1, 1).data);
                }""", b64encode(png).decode())

            if not check_viewport and not check_find:
                assert highlight_pixel() == [255, 229, 191, 255]
            accepted = page.evaluate("""() => {
                if (window.incrementoPdfRefresh) return window.incrementoPdfRefresh({
                    cardId: 42, highlights: syntheticHighlights, nativeHighlightsVisible: false,
                });
                const scroll = window.incrementoPdfWorkspaceState().scroll;
                window._incPdfHighlights = syntheticHighlights;
                window._pdfNativeHighlightsVisible = false;
                window.incrementoPdfStart(42, 'synthetic.pdf', 1, 1, scroll);
                return false;
            }""")
            page.wait_for_function('typeof window.finishRefresh === "function"')
            page.evaluate(paint)
            if check_viewport:
                assert appearance.is_visible(), 'Background annotation refresh closed the live More drawer'
                assert page.evaluate('window.scrollY') == before
            elif not check_find:
                assert highlight_pixel() == [255, 229, 191, 255], 'Native highlight and HTML overlay were both painted'
                page.evaluate("""() => {
                    window.incrementoReceivePdfHighlights([
                        ...syntheticHighlights, {...syntheticHighlights[0], id: 'newer', rects:[{x:100,y:180,w:100,h:25}]},
                    ]);
                }""")
            page.evaluate('window.finishRefresh()')
            page.locator('canvas[data-pdf-card="42"]:visible#pdf-canvas-a').wait_for()
            page.evaluate(paint)
            if check_viewport:
                assert appearance.is_visible()
                assert page.evaluate('window.scrollY') == before
            elif check_find:
                assert page.locator('[data-inc-excerpt-reveal]').count() > 0, 'The active match must remain marked'
                assert page.evaluate('window.scrollY') == before, 'The match pulled the viewport back after a refresh'
            else:
                assert highlight_pixel() == [255, 229, 191, 255]
                assert page.locator('[data-highlight-id="newer"]').count() == 1
            assert accepted is True
            browser.close()
    ''')
    result = subprocess.run([runtime[0], '-I', '-c', script, str(_runtime_dir()/'packages'), runtime[1], scenario],
        cwd=Path(__file__).resolve().parents[1], env=dict(os.environ), capture_output=True, text=True, timeout=35)
    assert result.returncode == 0, result.stdout + result.stderr
