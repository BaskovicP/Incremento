import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';
import { transformWithEsbuild } from 'vite';

const sourceUrl = new URL('../src/PdfViewer.jsx', import.meta.url);
const { code } = await transformWithEsbuild(readFileSync(sourceUrl, 'utf8'), sourceUrl.pathname, {
  loader: 'jsx', jsx: 'automatic', format: 'cjs',
});
const editorUrl = new URL('../src/PdfToolbarEditor.jsx', import.meta.url);
const {code: editorCode} = await transformWithEsbuild(readFileSync(editorUrl, 'utf8'), editorUrl.pathname, {
  loader: 'jsx', jsx: 'automatic', format: 'cjs',
});
const imports = {};
for (const [, specifier] of code.matchAll(/require\("([^"]+)"\)/g)) {
  if (specifier === 'react' || specifier.endsWith('.jsx') || specifier === './usePdfRender.js') continue;
  imports[specifier] = await import(specifier.startsWith('.') ? new URL(specifier, sourceUrl).href : specifier);
}
const highlightUrl = new URL('../src/HighlightLayer.jsx', import.meta.url);
const highlightCode = (await transformWithEsbuild(readFileSync(highlightUrl, 'utf8'), highlightUrl.pathname, {
  loader: 'jsx', jsx: 'automatic',
})).code.replace(/from (["'])([^"']+)\1/g, (_match, _quote, specifier) => (
  `from ${JSON.stringify(specifier.startsWith('.') ? new URL(specifier, highlightUrl).href : import.meta.resolve(specifier))}`
));
const { isResizableTextHighlight } = await import(`data:text/javascript;base64,${Buffer.from(highlightCode).toString('base64')}`);

// Keep actual JSX, translations, and state transitions. Only React's lifecycle
// and PDF.js/DOM effects are replaced so the panel can be used without Anki.
function viewer(props = {}, startup = {}) {
  const slots = [], effects = [];
  let cursor = 0, stateWrites = 0;
  const useState = initial => {
    const index = cursor++;
    if (!(index in slots)) slots[index] = typeof initial === 'function' ? initial() : initial;
    return [slots[index], update => { stateWrites++; slots[index] = typeof update === 'function' ? update(slots[index]) : update; }];
  };
  const commands = [];
  const renderState = {
    page: 1, totalPages: 2, pageLabels: [], zoom: 1, readPage: 0, linkAnnotations: [],
    renderInfo: { scale: 1, tlLeft: 0, pageWidth: 600 },
  };
  for (const key of ['canvasARef', 'canvasBRef', 'containerRef', 'textLayerRef', 'pdfDocRef',
    'activeCvsRef', 'cardIdRef', 'pageRef', 'lastScaleRef']) renderState[key] = { current: null };
  renderState.cardIdRef.current = 42;
  renderState.pageRef.current = 1;
  renderState.containerRef.current = { getBoundingClientRect: () => ({ left: 0, top: 0 }) };
  const HighlightLayer = () => null;
  const PdfLinkPreview = () => null;
  const PdfPageLinks = () => null;
  const module = { exports: {} };
  const dom = {innerWidth: 1200, innerHeight: 900, _incPdfPending: {controlsCollapsed: false}, ...startup,
    scrollY: 0, getComputedStyle: () => ({getPropertyValue: () => '58px'}),
    getSelection: () => ({ isCollapsed: true }),
    setTimeout: callback => callback(), pycmd: command => commands.push(command)};
  dom.requestAnimationFrame = () => 1; dom.cancelAnimationFrame = () => {};
  const editor = {exports: {}};
  const context = {
    module, exports: module.exports,
    window: dom,
    document: {documentElement: {}, elementFromPoint: () => dom.hit},
    require: specifier => ({
      ...imports,
      react: { useState, useRef: initial => useState({ current: initial })[0],
        useMemo: (create, dependencies) => {
          const index = cursor++, previous = slots[index];
          if (!previous || dependencies.some((value, i) => value !== previous.dependencies[i])) {
            slots[index] = {value: create(), dependencies};
          }
          return slots[index].value;
        },
        useEffect: run => effects.push(run), useLayoutEffect: run => effects.push(run),
        useCallback: callback => callback },
      './PdfToolbarEditor.jsx': editor.exports,
      './usePdfRender.js': { usePdfRender: () => renderState },
      './HighlightLayer.jsx': { __esModule: true, default: HighlightLayer, isResizableTextHighlight },
      './PdfSelectionLayer.jsx': { __esModule: true, default: () => null },
      './PdfSnapshotLayer.jsx': { __esModule: true, default: () => null, PdfSnapshotButton: () => null },
      './PdfHighlightTooltip.jsx': { __esModule: true, default: () => null },
      './PdfLinkPreview.jsx': { __esModule: true, default: PdfLinkPreview },
      './PdfPageLinks.jsx': { __esModule: true, default: PdfPageLinks, PdfWritingMargin: () => null, usePdfPageLinks: () => ({}) },
    })[specifier],
  };
  vm.runInNewContext(editorCode, {...context, module: editor, exports: editor.exports});
  vm.runInNewContext(code, context);
  function elements(node) {
    if (Array.isArray(node)) return node.flatMap(elements);
    if (!node || typeof node !== 'object') return [];
    if (node.type === editor.exports.default) return elements(editor.exports.default(node.props));
    return [node, ...elements(node.props?.children)];
  }
  const render = () => {
    cursor = 0;
    return elements(module.exports.default(props));
  };
  const layer = nodes => nodes.find(node => node.type === HighlightLayer);
  const button = (nodes, text) => nodes.find(node => node.type === 'button' && (
    node.props.children === text || node.props.title === text
  ));
  const select = () => {
    const node = {};
    renderState.textLayerRef.current = {contains: value => value === node,
      getBoundingClientRect: () => ({left: 0, top: 0})};
    renderState.lastScaleRef.current = 1;
    dom.getSelection = () => ({isCollapsed: false, rangeCount: 1,
      toString: () => 'Selected passage', removeAllRanges: () => {},
      getRangeAt: () => ({commonAncestorContainer: node,
        getClientRects: () => [{left: 10, top: 20, width: 100, height: 20}]})});
  };
  return { render, layer, button, commands, renderState, select, stateWrites: () => stateWrites,
    highlight: () => {
      select();
      let handler;
      dom.addEventListener = (name, callback) => { if (name === 'keydown') handler = callback; };
      effects.findLast(run => run.toString().includes('e.code === "KeyH"'))();
      handler({code: 'KeyH', ctrlKey: true, preventDefault() {}, stopPropagation() {}});
      return JSON.parse(commands.at(-1).slice('incremento_pdf_hl_add:'.length)).highlight;
    },
    bridge: () => {
      dom._incPdfPending = null;
      effects.findLast(run => run.toString().includes('window.incrementoPdfStart ='))();
      return dom;
    },
    workspace: () => {
      effects.findLast(run => run.toString().includes('window.incrementoPdfWorkspaceState ='))();
      return dom;
    },
    openFind: () => {
      dom._incPdfPending = null;
      effects.find(run => run.toString().includes('window.incrementoPdfStart ='))();
      dom.incrementoPdfOpenFind();
    },
    pageLinks: nodes => nodes.filter(node => node.type === PdfPageLinks), elements,
    preview: nodes => nodes.find(node => node.type === PdfLinkPreview),
    tooltip: nodes => nodes.find(node => node.props?.tooltip)?.props.tooltip };
}

for (const readingOnly of [false, true]) {
  for (const controlsCollapsed of [false, true]) {
    test(`Fit Width is available beside zoom in ${controlsCollapsed ? 'compact' : 'expanded'} ${readingOnly ? 'side' : 'main'} controls`, () => {
      const ui = viewer({readingOnly}, {_incPdfPending: {controlsCollapsed}});
      let clicks = 0;
      ui.renderState.fitWidth = () => clicks++;
      const button = ui.render().find(node => node.type === 'button' && node.props.children === 'Fit Width');
      assert.ok(button, 'Fit Width must be directly available');
      assert.equal(button.props['aria-label'], 'Fit Width');
      button.props.onClick();
      assert.equal(clicks, 1);
    });
  }

  test(`hovering a highlight reveals only its action group without rerendering the reader (${readingOnly ? 'side' : 'main'})`, () => {
    const ui = viewer({readingOnly});
    ui.render();
    ui.bridge().incrementoReceivePdfHighlights([
      {id: 'first', page: 1, color: 'yellow', rects: [{x: 10, y: 20, w: 100, h: 20}]},
      {id: 'second', page: 1, color: 'green', rects: [{x: 10, y: 70, w: 100, h: 20}]},
    ]);
    const actions = ['first', 'second'].map(id => ({dataset: {highlightId: id}, hovered: false,
      setAttribute() {this.hovered = true;}, removeAttribute() {this.hovered = false;}}));
    ui.renderState.containerRef.current.querySelectorAll = () => actions;
    const wrapper = ui.render().find(node => node.props?.id === 'pdf-canvas-wrapper');
    const writes = ui.stateWrites();
    wrapper.props.onMouseMove({clientX: 30, clientY: 25});
    assert.deepEqual(actions.map(action => action.hovered), [true, false]);
    for (let x = 30; x < 100; x++) wrapper.props.onMouseMove({clientX: x, clientY: 25});
    wrapper.props.onMouseMove({clientX: 500, clientY: 5,
      target: {closest: () => actions[0]}});
    assert.deepEqual(actions.map(action => action.hovered), [true, false], 'Moving onto the action group keeps its buttons clickable');
    wrapper.props.onMouseMove({clientX: 30, clientY: 25, buttons: 1});
    assert.deepEqual(actions.map(action => action.hovered), [false, false], 'Text selection must not reveal overlapping buttons');
    wrapper.props.onMouseMove({clientX: 30, clientY: 75});
    assert.deepEqual(actions.map(action => action.hovered), [false, true]);
    wrapper.props.onMouseLeave();
    assert.deepEqual(actions.map(action => action.hovered), [false, false]);
    assert.equal(ui.stateWrites(), writes);
    assert.deepEqual(ui.commands, []);
  });

  test(`the annotation circle chooses an ad hoc color and keeps the shortcut default (${readingOnly ? 'side' : 'main'})`, () => {
    const ui = viewer({readingOnly});
    ui.render();
    const original = {id: 'saved', page: 1, color: 'green', text: 'Passage', note: 'Keep note',
      linked_note_id: 9, rects: [{x: 10, y: 20, w: 100, h: 20}]};
    ui.bridge().incrementoReceivePdfHighlights([original]);
    ui.layer(ui.render()).props.editHighlightColor(original);
    assert.equal(ui.commands.at(-1), 'incremento_pdf_hl_color:{"cardId":42,"currentColor":"green"}');
    assert.equal(ui.render().some(node => node.props?.role === 'dialog'), false,
      'The circle opens the full picker directly, as in EPUB');
    ui.bridge().incrementoPickPdfHighlightColor('#123abc');
    const saved = JSON.parse(ui.commands.at(-1).slice('incremento_pdf_hl_update:'.length));
    assert.deepEqual(saved, {cardId: 42, highlight: {...original, color: '#123abc'}});
    assert.equal(ui.highlight().color, 'yellow');
  });

  test(`floating pen previews and applies the toolbar color (${readingOnly ? 'side' : 'main'})`, () => {
    const ui = viewer({readingOnly});
    const pen = () => ui.render().find(node => node.props?.onTextClick).props;
    ui.render();
    ui.bridge().incrementoSetDefaultHighlightColor('#123456');
    assert.equal(pen().markColor, '#123456');
    ui.render().find(node => node.props?.['aria-label'] === 'Use blue highlight color').props.onClick();
    ui.select();
    assert.equal(pen().markColor, 'blue');
    pen().onMarkSelection();
    const add = ui.commands.at(-1);
    assert.equal(JSON.parse(add.slice('incremento_pdf_hl_add:'.length)).highlight.color, 'blue');
    assert.equal(ui.highlight().color, '#123456');
  });

  test(`shortcut highlights keep the default after a one-off toolbar color (${readingOnly ? 'side' : 'main'})`, () => {
    const ui = viewer({readingOnly});
    const blue = ui.render().find(node => node.props?.['aria-label'] === 'Use blue highlight color');
    blue.props.onClick();
    assert.equal(ui.highlight().color, 'yellow');
  });

  test(`the default color button changes future highlights without recoloring a selection (${readingOnly ? 'side' : 'main'})`, () => {
    const ui = viewer({readingOnly});
    ui.render();
    ui.bridge().incrementoSetDefaultHighlightColor('yellow');
    ui.select();
    const button = ui.render().find(node => node.type === 'button'
      && node.props['aria-label'] === 'Default color');
    assert.ok(button, 'the palette needs an explicit default color control');
    button.props.onClick();
    assert.deepEqual(JSON.parse(ui.commands.at(-1).split(':').slice(1).join(':')),
      {cardId: 42, currentColor: 'yellow', defaultColor: true});
    ui.bridge().incrementoPickPdfHighlightColor('#123456');
    assert.equal(ui.commands.some(command => command.startsWith('incremento_pdf_hl_add:')), false);
    assert.equal(ui.highlight().color, '#123456');
  });
}

test('a saved workspace captures and restores the actual PDF toolbar without writing a new preference', () => {
  const ui = viewer({}, {_incPdfPending: {controlsCollapsed: true}});
  ui.render();
  const saved = ui.workspace().incrementoPdfWorkspaceState();
  assert.equal(saved.card_id, 42);
  assert.equal(saved.page, 1);
  assert.equal(saved.controls.collapsed, true);
  const controls = {...saved.controls, collapsed: false, groups: {navigation: false, annotation: true}};
  ui.workspace().incrementoPdfRestoreWorkspace({card_id: 42, controls});
  const nodes = ui.render();
  assert.ok(ui.button(nodes, 'Minimize controls'));
  assert.equal(ui.button(nodes, 'Contents'), undefined);
  assert.equal(ui.workspace().incrementoPdfWorkspaceState().controls.groups.navigation, false);
  assert.deepEqual(ui.commands, [], 'Restoring layout cannot write annotations or a global preference');
  ui.workspace().incrementoPdfRestoreWorkspace({card_id: 99, controls: {collapsed: true}});
  assert.ok(ui.button(ui.render(), 'Minimize controls'), 'A stale workspace cannot change another document');
});

test('hovering notes and unrelated toolbar updates reuse the page annotation index without updating reader state', () => {
  const ui = viewer(); ui.render();
  const annotation = {id: 'note', page: 1, color: 'yellow', note: 'Useful note',
    rects: [{x: 1, y: 2, w: 3, h: 4}]};
  ui.bridge().incrementoReceivePdfHighlights([annotation]);
  ui.renderState.containerRef.current.querySelectorAll = () => [];
  const first = ui.layer(ui.render()).props;
  const wrapper = ui.render().find(node => node.props?.id === 'pdf-canvas-wrapper');
  const tooltip = ui.tooltip(ui.render());
  const writes = ui.stateWrites();
  wrapper.props.onMouseMove({clientX: 2, clientY: 3});
  assert.equal(tooltip.getSnapshot().note, 'Useful note');
  for (let i = 0; i < 100; i++) wrapper.props.onMouseMove({clientX: 2, clientY: 3});
  ui.render()[0].props.onPointerDown();
  assert.equal(tooltip.getSnapshot(), null, 'starting a selection hides the preview immediately');
  assert.equal(ui.stateWrites(), writes, 'pointer movement must not rerender the reader and all its annotations');
  assert.equal(ui.layer(ui.render()).props.pageHighlights, first.pageHighlights);
  ui.bridge().incrementoReceivePdfHighlights([{...annotation, note: 'Updated'}]);
  assert.equal(ui.layer(ui.render()).props.pageHighlights[0].note, 'Updated');
});

for (const readingOnly of [false, true]) {
  for (const [kind, note, html] of [
    ['plain', 'Arabic العربية\n\nA saved note', ''],
    ['blank', ' \n ', ''],
    ['image', '', '<img src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAIAAAABCAIAAAB7QOjdAAAAD0lEQVR4nGP4z8DA8J8BAAf/Af8Bf4mnAAAAAElFTkSuQmCC" width="2" height="1" alt="">'],
  ]) {
    test(`hovering ${kind} notes uses a custom preview without obstructing a selection (${readingOnly ? 'side' : 'main'})`, () => {
      const ui = viewer({readingOnly}); ui.render();
      ui.bridge().incrementoReceivePdfHighlights([{id: 'saved', page: 1, color: 'yellow', note, note_html: html,
        rects: [{x: 10, y: 20, w: 100, h: 20}]}]);
      ui.renderState.containerRef.current.querySelectorAll = () => [];
      const nodes = ui.render(), tooltip = ui.tooltip(nodes);
      const wrapper = nodes.find(node => node.props?.id === 'pdf-canvas-wrapper');
      wrapper.props.onMouseMove({clientX: 30, clientY: 25});
      if (kind === 'blank') assert.equal(tooltip.getSnapshot(), null);
      else {
        assert.deepEqual(tooltip.getSnapshot(), {id: 'saved', note: note.trim(),
          ...(html ? {html} : {}), x: 30, y: 25});
        wrapper.props.onMouseLeave();
        assert.ok(tooltip.getSnapshot(), 'leaving the text allows time to move onto the scrollable preview');
        tooltip.cancelHide();
      }
      wrapper.props.onMouseMove({clientX: 40, clientY: 25, buttons: 1});
      assert.equal(tooltip.getSnapshot(), null, 'dragging must keep the PDF clear for selection');
      assert.deepEqual(ui.commands, [], 'hovering and selecting cannot edit the saved annotation');
    });
  }
}

// Contract: a plain annotation click exposes a small in-page palette. Recoloring
// updates only that annotation, keeps its metadata, and cannot target another page.
test('restyling a passage keeps its notes, links, color, and range in the current reader', () => {
  const ui = viewer();
  ui.render();
  const original = {id: 'saved', page: 1, color: 'blue', note: 'Keep note', linked_note_id: 9,
    rects: [{x: 10, y: 20, w: 100, h: 20}]};
  ui.bridge().incrementoReceivePdfHighlights([original]);
  ui.render().find(node => node.props?.id === 'pdf-canvas-wrapper').props.onClick({clientX: 30, clientY: 25});
  ui.button(ui.render(), 'Squiggly').props.onClick();
  const update = JSON.parse(ui.commands.at(-1).split(':').slice(1).join(':'));
  assert.deepEqual(update, {cardId: 42, highlight: {...original,
    style: 'squiggly', pdf_annotation: {kind: 'Squiggly', incremento_style: 'squiggly', opacity: 1}}});
  assert.equal(ui.layer(ui.render()).props.pageHighlights[0].note, 'Keep note');
});

for (const readingOnly of [false, true]) {
  test(`clicking a saved PDF annotation offers quick colors and preserves its metadata (${readingOnly ? 'side' : 'main'})`, () => {
    const ui = viewer({ readingOnly });
    ui.render();
    const original = { id: 'saved', page: 1, color: 'yellow', text: 'Passage', note: 'Keep note',
      linked_note_id: 9, rects: [{ x: 10, y: 20, w: 100, h: 20 }] };
    ui.bridge().incrementoReceivePdfHighlights([original]);
    ui.render().find(node => node.props?.id === 'pdf-canvas-wrapper').props.onClick({ clientX: 30, clientY: 25 });
    const popup = ui.render().find(node => node.props?.role === 'dialog'
      && node.props['aria-label'] === 'Annotation appearance');
    assert.ok(popup, 'clicking the annotation must open its color palette');
    const colors = ui.elements(popup).filter(node => node.type === 'button' && node.props['aria-pressed'] !== undefined && node.props.title?.startsWith('Highlight '));
    assert.equal(colors.length, 8);
    assert.equal(ui.button(ui.elements(popup), 'Highlight yellow').props['aria-pressed'], true);
    ui.button(ui.elements(popup), 'Highlight blue').props.onClick();
    assert.deepEqual(JSON.parse(ui.commands.at(-1).split(':').slice(1).join(':')), {
      cardId: 42, highlight: { ...original, color: 'blue' },
    });
    assert.equal(original.color, 'yellow');
    assert.equal(ui.render().some(node => node.props?.role === 'dialog'), false);
  });
}

test('the annotation palette supports imported markup and custom colors through the existing picker', () => {
  const ui = viewer();
  ui.render();
  const original = { id: 'native', page: 1, color: 'yellow', text: 'Passage', note: 'Note',
    pdf_annotation: { kind: 'Underline', name: 'stable', color: [1, 1, 0], opacity: 0.5 },
    rects: [{ x: 10, y: 20, w: 100, h: 20 }] };
  ui.bridge().incrementoReceivePdfHighlights([original]);
  ui.render().find(node => node.props?.id === 'pdf-canvas-wrapper').props.onClick({ clientX: 30, clientY: 25 });
  const popup = ui.render().find(node => node.props?.role === 'dialog');
  assert.ok(popup);
  ui.button(ui.elements(popup), 'More colors…').props.onClick();
  assert.equal(ui.commands.at(-1), 'incremento_pdf_hl_color:{"cardId":42,"currentColor":"yellow"}');
  ui.render();
  ui.bridge().incrementoPickPdfHighlightColor('#123456');
  const update = JSON.parse(ui.commands.at(-1).split(':').slice(1).join(':')).highlight;
  assert.deepEqual(update, { ...original, color: '#123456',
    pdf_annotation: { ...original.pdf_annotation, color: [18 / 255, 52 / 255, 86 / 255] } });
});

test('annotation color controls disappear on page changes, deletion, and hidden controls', () => {
  for (const action of ['page', 'delete', 'hide']) {
    const ui = viewer();
    ui.render();
    ui.bridge().incrementoReceivePdfHighlights([{ id: 'saved', page: 1, color: 'yellow',
      rects: [{ x: 10, y: 20, w: 100, h: 20 }] }]);
    ui.render().find(node => node.props?.id === 'pdf-canvas-wrapper').props.onClick({ clientX: 30, clientY: 25 });
    assert.ok(ui.render().some(node => node.props?.role === 'dialog'));
    if (action === 'page') ui.renderState.page = ui.renderState.pageRef.current = 2;
    if (action === 'delete') ui.bridge().incrementoReceivePdfHighlights([]);
    if (action === 'hide') {
      ui.button(ui.render(), 'Show highlights list').props.onClick();
      ui.button(ui.render(), 'Hide highlight controls').props.onClick();
    }
    assert.equal(ui.render().some(node => node.props?.role === 'dialog'), false, action);
    assert.deepEqual(ui.commands, []);
  }
});

test('compact PDF keeps daily actions visible and opens secondary tools without changing the saved view', () => {
  const ui = viewer({}, {_incPdfPending: {controlsCollapsed: true}});
  const labels = nodes => nodes.filter(node => node.type === 'button').map(node => node.props['aria-label']);
  assert.ok(labels(ui.render()).includes('Extract'));
  assert.ok(labels(ui.render()).includes('Read to here'));
  assert.ok(labels(ui.render()).includes('Review All'));
  ui.button(ui.render(), 'Annotate').props.onClick();
  assert.ok(ui.button(ui.render(), 'Show highlights list'));
  assert.equal(ui.render().filter(node => node.type === 'button' && node.props.children === 'Extract').length, 1);
  assert.ok(ui.button(ui.render(), 'Show controls'));
  ui.button(ui.render(), 'Annotate').props.onClick();
  assert.ok(ui.button(ui.render(), 'Show highlights list'));
  assert.equal(ui.button(ui.render(), 'Default color'), undefined);
  ui.button(ui.render(), 'More').props.onClick();
  assert.ok(ui.button(ui.render(), 'Customize controls'));
  assert.deepEqual(ui.commands, [], 'Opening drawers must not change stored compact/expanded preference');
});

test('Find in compact PDF is visible without expanding or overwriting the saved preference', () => {
  const ui = viewer({}, {_incPdfPending: {controlsCollapsed: true}});
  ui.render();
  ui.openFind();
  assert.ok(ui.render().some(node => node.type === 'input' && node.props.placeholder === 'Search this PDF'));
  assert.ok(ui.button(ui.render(), 'Show controls'));
  assert.deepEqual(ui.commands, []);
});

test('Find opens visibly from a minimized side reader even when the Reading group was hidden', () => {
  const ui = viewer({readingOnly: true});
  ui.button(ui.render(), 'Customize controls').props.onClick();
  const labels = ui.render().filter(node => node.type === 'label');
  const reading = labels.find(node => ui.elements(node).some(child => child.props?.children === 'Reading'));
  ui.elements(reading).find(node => node.type === 'input').props.onChange({target: {checked: false}});
  ui.button(ui.render(), 'Done').props.onClick();
  ui.button(ui.render(), 'Minimize controls').props.onClick();
  ui.openFind();
  assert.ok(ui.button(ui.render(), 'Show controls'), 'Find must retain the compact presentation');
  assert.ok(ui.render().find(node => node.type === 'input' && node.props.placeholder === 'Search this PDF'),
    'Find must restore the Reading group and display the search field');
});

test('side-reader Highlights and Bookmarks panels stay above the bottom toolbar in a short window', () => {
  for (const title of ['Show highlights list', 'Show saved interesting-place bookmarks']) {
    const ui = viewer({readingOnly: true});
    ui.button(ui.render(), title).props.onClick();
    const panel = ui.render().find(node => node.props?.style?.overflowY === 'auto'
      && node.props.style.position === 'fixed');
    assert.equal(panel.props.style.top, 8);
    assert.equal(panel.props.style.maxHeight, 'calc(100vh - var(--pdf-controls-height, 58px) - 24px)');
  }
});

for (const readingOnly of [false, true]) {
  test(`PDF controls restore the saved open/closed choice after reopening (${readingOnly ? 'side' : 'main'})`, () => {
    const open = viewer({readingOnly}, {innerWidth: 600, innerHeight: 500,
      _incPdfPending: {controlsCollapsed: false}});
    assert.ok(open.button(open.render(), 'Minimize controls'), 'saved open wins over narrow size');
    assert.deepEqual(open.commands, [], 'restoring a preference must not write it back');
    open.button(open.render(), 'Minimize controls').props.onClick();
    assert.deepEqual(open.commands, ['incremento_pdf_controls:{"cardId":42,"collapsed":true}']);

    const closed = viewer({readingOnly}, {_incPdfPending: {controlsCollapsed: true}});
    assert.ok(closed.button(closed.render(), 'Show controls'), 'saved closed wins over wide size');
    closed.button(closed.render(), 'Show controls').props.onClick();
    assert.deepEqual(closed.commands, ['incremento_pdf_controls:{"cardId":42,"collapsed":false}']);
  });
}

test('a reader with no saved controls preference starts compact at every window size', () => {
  const compact = viewer({}, {innerWidth: 600, innerHeight: 500, _incPdfPending: null});
  assert.ok(compact.button(compact.render(), 'Show controls'));
  const wide = viewer({}, {_incPdfPending: null});
  assert.ok(wide.button(wide.render(), 'Show controls'));
  assert.deepEqual(compact.commands, []);
});

test('page links live inside the existing toolbar in both expanded and compact modes', () => {
  const {render, elements, pageLinks, button} = viewer();
  for (let compact = false; ; compact = true) {
    const nodes = render();
    const toolbar = nodes.find(node => node.props?.id === 'pdf-controls');
    assert.equal(pageLinks(nodes).length, 1);
    assert.equal(pageLinks(elements(toolbar)).length, 1, 'page links must not reserve a strip above the PDF');
    if (compact) break;
    button(nodes, 'Minimize controls').props.onClick();
  }
});

test('changing footnote preview zoom updates the open preview and persists only that preference for the active card', () => {
  const {render, preview, commands} = viewer();
  assert.equal(preview(render()).props.zoom, 1.5);
  preview(render()).props.onZoom(2.5);
  assert.equal(preview(render()).props.zoom, 2.5);
  assert.deepEqual(commands, ['incremento_pdf_link_preview_zoom:{"cardId":42,"zoom":2.5}']);
});

test('resizing a footnote preview retains its dimensions and saves only its profile preference', () => {
  const {render, preview, commands} = viewer();
  preview(render()).props.onResize({width: 760, height: 500});
  assert.deepEqual(preview(render()).props.size, {width: 760, height: 500});
  assert.deepEqual(commands, ['incremento_pdf_link_preview_size:{"cardId":42,"size":{"width":760,"height":500}}']);
  assert.equal(preview(render()).props.zoom, 1.5);
});

test('the Highlights panel hides controls across pages and restores them without writing annotations', () => {
  const { render, layer, button, commands, renderState } = viewer();
  let nodes = render();
  assert.equal(layer(nodes).props.showHighlightControls, true);
  button(nodes, 'Show highlights list').props.onClick();
  nodes = render();
  const hide = button(nodes, 'Hide highlight controls');
  assert.ok(hide, 'the Highlights panel must offer a clean screenshot action');
  hide.props.onClick();
  nodes = render();
  assert.equal(layer(nodes).props.showHighlightControls, false);
  renderState.page = 2;
  nodes = render();
  assert.equal(layer(nodes).props.showHighlightControls, false, 'page navigation keeps the chosen visibility');
  button(nodes, 'Show highlights list').props.onClick();
  nodes = render();
  button(nodes, 'Show highlight controls').props.onClick();
  assert.equal(layer(render()).props.showHighlightControls, true);
  assert.deepEqual(commands, [], 'visibility changes must not delete or rewrite annotations');
});


test('side reading keeps navigation, reading and annotation tools but cannot expose review controls', () => {
  const {render, button, elements, layer, commands} = viewer({readingOnly: true});
  let nodes = render();
  assert.ok(button(nodes, 'Contents'));
  assert.ok(button(nodes, 'Show highlights list'));
  assert.ok(button(nodes, 'Bookmark the current page as an interesting place'));
  assert.ok(layer(nodes));
  const text = nodes.flatMap(node => typeof node.props?.children === 'string' ? [node.props.children] : []);
  for (const label of ['Review', 'Review All', 'Add card', 'Finished reading', 'Cards']) {
    assert.ok(!text.includes(label), label + ' must not appear in side reading');
  }
  button(nodes, 'Customize controls').props.onClick();
  nodes = render();
  const chooser = nodes.find(node => node.props?.['aria-label'] === 'Customize PDF controls');
  assert.ok(chooser);
  const checkboxLabels = elements(chooser).filter(node => node.type === 'label')
    .flatMap(node => elements(node).flatMap(child => typeof child.props?.children === 'string' ? [child.props.children] : []));
  assert.ok(!checkboxLabels.includes('Review & cards'));
  assert.deepEqual(commands, []);
});

function highlightsPanel(readingOnly = false) {
  const ui = viewer({readingOnly});
  ui.button(ui.render(), 'Show highlights list').props.onClick();
  ui.bridge().incrementoReceivePdfHighlights(['first', 'middle', 'last', 'other page'].map((id, i) => ({
    id, page: i === 3 ? 2 : 1, color: 'green', text: id, note: i === 1 ? '' : 'Saved',
    rects: [{x: 10, y: 10 + i * 30, w: 80, h: 12}],
  })));
  const panel = () => ui.elements(ui.render().find(node => node.props?.['aria-label'] === 'PDF Highlights'));
  return {...ui, panel, click: label => ui.button(panel(), label).props.onClick()};
}

test('highlight navigation starts at the first match, skips hidden passages and wraps inside this page', () => {
  const {panel, click, commands, elements} = highlightsPanel();
  click('This page');
  click('With notes');
  const current = () => panel().find(node => node.props?.['aria-current'] === 'true');
  for (const [action, text] of [['Next Highlight','first'], ['Next Highlight','last'],
    ['Next Highlight','first'], ['Previous Highlight','last']]) {
    click(action);
    assert.ok(elements(current()).some(node => node.props?.children === text));
    assert.equal(panel().find(node => node.props?.role === 'status').props.children,
      text === 'first' ? '1 / 2' : '2 / 2');
  }
  assert.deepEqual(commands, []);
});

test('each passage has one card action in the main panel and none in the side pane', () => {
  for (const side of [true, false]) {
    const {panel} = highlightsPanel(side);
    assert.equal(panel().filter(node => node.props?.children === 'Create Card').length, side ? 0 : 4);
  }
});

test('canceling a highlight deletion preserves the passage and confirmation deletes only that highlight', () => {
  const {click, commands, panel} = highlightsPanel();
  click('Delete');
  click('Cancel');
  assert.deepEqual(commands, []);
  click('Delete');
  click('Delete this highlight');
  assert.deepEqual(commands, ['incremento_pdf_hl_del:{"cardId":42,"id":"first"}']);
  assert.ok(!panel().some(node => node.props?.children === 'first'));
});

test('long excerpts expand in place, keep their full card source, and do not navigate', () => {
  const {panel, click, bridge, commands} = highlightsPanel();
  const text = 'Start '.repeat(100) + 'End';
  bridge().incrementoReceivePdfHighlights([{id: 'long', text, page: 1, color: 'green'}]);
  assert.ok(!panel().some(node => node.props?.children === text));
  click('Show more');
  assert.ok(panel().some(node => node.props?.children === text));
  click('Show less');
  assert.ok(!panel().some(node => node.props?.children === text));
  click('Create Card');
  assert.deepEqual(commands, ['incremento_pdf_hl_card:{"id":"long"}']);
});

test('Escape cancels deletion first, then closes the panel and returns focus to Highlights', () => {
  const {panel, click, render, button, commands} = highlightsPanel();
  let focused = false;
  button(render(), 'Show highlights list').ref.current = {focus() {focused = true;}};
  const escape = () => panel()[0].props.onKeyDown({key: 'Escape', preventDefault() {}, stopPropagation() {}});
  click('Delete');
  escape();
  assert.ok(button(panel(), 'Delete'));
  assert.ok(!button(panel(), 'Cancel'));
  assert.equal(focused, false);
  escape();
  assert.equal(panel().length, 0);
  assert.equal(focused, true);
  assert.deepEqual(commands, []);
});

test('an empty page filter can recover all highlights without leaving the panel', () => {
  const {panel, click, bridge, commands} = highlightsPanel();
  bridge().incrementoReceivePdfHighlights([{id: 'other', text: 'Elsewhere', page: 2, color: 'green'}]);
  click('This page');
  click('With notes');
  click('Show all highlights');
  assert.ok(panel().some(node => node.props?.children === 'Elsewhere'));
  assert.deepEqual(commands, []);
});

test('adding a note directly to a fresh PDF selection requests one highlight with an editor', () => {
  const ui = viewer();
  const selection = ui.render().find(node => node.props?.onTextClick);
  ui.select();
  selection.props.onAnnotateSelection();
  const adds = ui.commands.filter(command => command.startsWith('incremento_pdf_hl_add:'));
  assert.equal(adds.length, 1);
  const {cardId, highlight, openNote} = JSON.parse(adds[0].slice('incremento_pdf_hl_add:'.length));
  assert.equal(cardId, 42);
  assert.equal(highlight.text, 'Selected passage');
  assert.equal(highlight.color, selection.props.markColor);
  assert.equal(openNote, true);
});

test('marking a fresh selection creates one PDF highlight without opening the annotation editor', () => {
  const ui = viewer();
  const selection = ui.render().find(node => node.props?.onTextClick);
  ui.select();
  assert.equal(typeof selection.props.onMarkSelection, 'function');
  selection.props.onMarkSelection();
  const adds = ui.commands.filter(command => command.startsWith('incremento_pdf_hl_add:'));
  assert.equal(adds.length, 1);
  const {cardId, highlight, openNote} = JSON.parse(adds[0].slice('incremento_pdf_hl_add:'.length));
  assert.equal(openNote, undefined);
  assert.equal(cardId, 42);
  assert.equal(highlight.text, 'Selected passage');
  assert.equal(highlight.color, selection.props.markColor);
  assert.deepEqual(highlight.rects, [{x: 10, y: 20, w: 100, h: 20}]);
});

for (const readingOnly of [false, true]) {
  test(`compact ${readingOnly ? 'side' : 'main'} PDF marks with the default and opens highlights directly`, () => {
    const ui = viewer({readingOnly}, {_incPdfPending: {controlsCollapsed: true}});
    ui.render();
    ui.bridge().incrementoSetDefaultHighlightColor('#123456');
    ui.select();
    const mark = ui.render().find(node => node.type === 'button' && node.props['aria-label'] === 'Highlight');
    assert.ok(mark);
    let preserved = false;
    mark.props.onMouseDown({preventDefault: () => { preserved = true; }});
    assert.ok(preserved);
    mark.props.onClick();
    assert.equal(ui.commands.length, 1);
    assert.equal(JSON.parse(ui.commands[0].slice('incremento_pdf_hl_add:'.length)).highlight.color, '#123456');
    ui.button(ui.render(), 'Show highlights list').props.onClick();
    assert.equal(ui.button(ui.render(), 'Show highlights list').props['aria-expanded'], true);
    assert.equal(ui.button(ui.render(), 'Annotate').props['aria-expanded'], false);
  });
}

test('saved PDF tools replace only expanded groups and keep their chosen order', () => {
  const toolbar = {active: true, items: ['extract', 'search']};
  const ui = viewer({}, {_incPdfPending: {controlsCollapsed: false, toolbar}});
  const nodes = ui.render();
  assert.deepEqual(nodes.filter(n => n.props?.['data-toolbar-item']).map(n => n.props['data-toolbar-item']), toolbar.items);
  assert.ok(ui.button(nodes, 'Customize controls'));
  assert.equal(ui.button(nodes, 'Contents'), undefined);
  ui.button(nodes, 'Minimize controls').props.onClick();
  assert.ok(ui.button(ui.render(), 'Contents'));
  ui.button(ui.render(), 'Show controls').props.onClick();
  assert.ok(ui.button(ui.render(), 'Extract'));
});

test('dragging the real toolbar previews the new order before Done and Cancel discards removals', () => {
  const ui = viewer();
  ui.render();
  const dom = ui.bridge();
  const click = label => ui.button(ui.render(), label).props.onClick();
  const tools = () => ui.render().filter(n => n.props?.['data-toolbar-item']);
  const order = () => tools().map(n => n.props['data-toolbar-item']);
  const surface = () => ui.render().find(n => n.props?.['data-toolbar-surface']).props;
  click('Edit toolbar');
  assert.ok(!ui.render().some(n => n.type === 'dialog'));
  assert.ok(ui.button(ui.elements(tools()[1]), 'Search'));
  const grip = ui.render().find(n => n.props?.['data-grip'] === 'snapshot');
  grip.props.onPointerDown({button: 0, pointerId: 1, clientX: 200, clientY: 40, preventDefault() {},
    currentTarget: {closest: () => ({setPointerCapture() {}})}});
  dom.hit = {closest: () => ({dataset: {toolbarItem: 'search'},
    getBoundingClientRect: () => ({left: 0, width: 60})})};
  surface().onPointerMove({pointerId: 1, clientX: 5, clientY: 10});
  assert.deepEqual(order().slice(0, 3), ['contents', 'snapshot', 'search']);
  assert.equal(tools()[1].props['data-moving'], 'tool');
  surface().onPointerUp({pointerId: 1});
  click('Split row');
  click('Larger');
  assert.equal(tools()[1].props.style.zoom, 1.1);
  assert.deepEqual(ui.commands, []);
  click('Done');
  const saved = JSON.parse(ui.commands.at(-1).slice('incremento_pdf_controls:'.length));
  assert.deepEqual(saved.toolbar.items.slice(1, 3), ['snapshot', 'search']);
  assert.ok(saved.toolbar.breaks.includes('snapshot'));
  assert.equal(saved.toolbar.sizes.snapshot, 110);
  assert.equal(saved.toolbar.active, true);
  click('Edit toolbar');
  click('Remove');
  assert.equal(order().includes('contents'), false);
  click('Cancel');
  assert.equal(ui.commands.length, 1);
  assert.ok(order().includes('contents'));
  assert.equal(tools()[1].props.style.zoom, 1.1);
});

test('compact editing is temporary until Done and old custom layouts remain available', () => {
  const toolbar = {active: false, items: ['zoom', 'search']};
  const ui = viewer({}, {_incPdfPending: {controlsCollapsed: true, toolbar}});
  const click = label => ui.button(ui.render(), label).props.onClick();
  click('More');
  click('Edit toolbar');
  assert.ok(ui.button(ui.render(), 'Done'));
  click('Cancel');
  assert.ok(ui.button(ui.render(), 'Show controls'));
  assert.deepEqual(ui.commands, []);
  click('Edit toolbar');
  click('Done');
  assert.deepEqual(ui.render().filter(n => n.props?.['data-toolbar-item']).map(n => n.props['data-toolbar-item']), toolbar.items);
});

test('dragging a resize edge clamps the scale, and a cancelled drag restores the previous size', () => {
  const ui = viewer();
  ui.button(ui.render(), 'Edit toolbar').props.onClick();
  const surface = () => ui.render().find(n => n.props?.['data-toolbar-surface']).props;
  const zoom = () => ui.render().find(n => n.props?.['data-toolbar-item'] === 'contents').props.style.zoom;
  const edge = () => ui.button(ui.render(), 'Resize tool').props;
  const down = {pointerId: 7, button: 0, clientX: 310, clientY: 41, preventDefault() {},
    currentTarget: {closest: () => ({setPointerCapture() {}})}};
  edge().onPointerDown(down);
  surface().onPointerMove({pointerId: 7, clientX: 499, clientY: 41});
  assert.equal(zoom(), 1.5);
  surface().onPointerCancel({pointerId: 7});
  assert.equal(zoom(), 1);
  edge().onPointerDown(down);
  surface().onPointerMove({pointerId: 7, clientX: 1, clientY: 41});
  surface().onPointerUp({pointerId: 7});
  assert.equal(zoom(), 0.8);
});

test('dragging into empty row space appends to that row and retains the next row boundary', () => {
  const ui = viewer();
  ui.render();
  const dom = ui.bridge();
  ui.button(ui.render(), 'Edit toolbar').props.onClick();
  const surface = () => ui.render().find(n => n.props?.['data-toolbar-surface']).props;
  ui.render().find(n => n.props?.['data-grip'] === 'extract').props.onPointerDown({
    pointerId: 7, button: 0, clientX: 17, clientY: 140, preventDefault() {},
    currentTarget: {closest: () => ({setPointerCapture() {}})}});
  dom.hit = {closest: () => ({dataset: {rowEnd:'pdf_appearance'}, getBoundingClientRect: () => ({left:0, width:400})})};
  surface().onPointerMove({pointerId: 7, clientX: 388, clientY: 64});
  surface().onPointerUp({pointerId: 7});
  ui.button(ui.render(), 'Done').props.onClick();
  const {toolbar} = JSON.parse(ui.commands[0].slice('incremento_pdf_controls:'.length));
  assert.deepEqual(toolbar.items.slice(5, 8), ['pdf_appearance', 'extract', 'read_to_here']);
  assert.deepEqual(toolbar.breaks, ['read_to_here', 'annotation_style', 'review_due']);
});

test('moving an outlined section keeps its tools, sizes and explicit boundaries through cancellation and save', () => {
  const toolbar = {active:true, items:['search','page','zoom','extract','snapshot','bookmark'],
    breaks:['zoom','bookmark'], sizes:{snapshot:125}};
  const ui = viewer({}, {_incPdfPending:{controlsCollapsed:false, toolbar}});
  ui.render();
  const dom = ui.bridge();
  ui.button(ui.render(), 'Edit toolbar').props.onClick();
  const surface = () => ui.render().find(n => n.props?.['data-toolbar-surface']).props;
  const order = () => ui.render().filter(n => n.props?.['data-toolbar-item']).map(n => n.props['data-toolbar-item']);
  const drag = (target, y) => {
    const handle = ui.render().find(n => n.props?.['data-section-grip'] === 'zoom');
    assert.ok(handle);
    handle.props.onPointerDown({pointerId:5, button:0, clientX:5, clientY:80, preventDefault() {},
      currentTarget:{closest: () => ({setPointerCapture() {}})}});
    dom.hit = {closest: () => ({dataset:{section:target}, getBoundingClientRect: () => ({top: y - 10, height:20})})};
    surface().onPointerMove({pointerId:5, clientX:5, clientY:y});
    assert.equal(ui.render().find(n => n.props?.['data-moving'] === 'section').props['data-section'], 'zoom');
  };
  drag('bookmark', 160);
  assert.deepEqual(order(), ['search','page','bookmark','zoom','extract','snapshot']);
  surface().onPointerCancel({pointerId:5});
  assert.deepEqual(order(), toolbar.items);
  drag('search', 20);
  assert.deepEqual(order(), ['zoom','extract','snapshot','search','page','bookmark']);
  surface().onPointerUp({pointerId:5});
  assert.ok(!ui.render().some(n => n.props?.['data-moving']));
  assert.deepEqual(ui.commands, []);
  ui.button(ui.render(), 'Done').props.onClick();
  const saved = JSON.parse(ui.commands[0].slice('incremento_pdf_controls:'.length)).toolbar;
  assert.deepEqual(saved, {...toolbar, items:order(), breaks:['search','bookmark']});
});
