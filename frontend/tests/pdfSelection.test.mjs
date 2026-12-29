import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { transformWithEsbuild } from 'vite';
import {
  installPrecisePdfSelectionDrag,
  observePdfHandleRawMoves,
  movePdfSelectionEndpoint,
  observePdfTextSelection,
  pdfSelectionMarkPosition,
} from '../src/pdfSelection.mjs';

test('raw handle moves suppress earlier standard samples but accept a newer fallback', () => {
  const listeners = new globalThis.EventTarget();
  const moves = [];
  let captured = true;
  const helper = observePdfHandleRawMoves({hasPointerCapture: () => captured}, 7,
    event => moves.push(event.clientX), {document: listeners, window: {onpointerrawupdate: null}});
  const raw = (pointerId, timeStamp, clientX) => {
    const event = new globalThis.Event('pointerrawupdate');
    for (const [name, value] of Object.entries({pointerId, timeStamp, clientX, buttons: 1})) {
      Object.defineProperty(event, name, {value});
    }
    listeners.dispatchEvent(event);
  };
  assert.equal(helper.acceptPointerMove({timeStamp: 4}), true, 'use fallback before any raw input');
  raw(8, 8, 80);
  raw(7, 10, 13);
  raw(7, 9, 12);
  assert.deepEqual(moves, [13]);
  assert.equal(helper.acceptPointerMove({timeStamp: 12, getCoalescedEvents: () => [{timeStamp: 10}]}), false);
  assert.equal(helper.acceptPointerMove({timeStamp: 11}), true);
  captured = false;
  raw(7, 12, 14);
  captured = true;
  helper.dispose();
  raw(7, 13, 15);
  assert.deepEqual(moves, [13], 'uncaptured or retired gestures must not receive raw input');
});

test('readers without raw pointer support keep ordinary handle moves available', () => {
  assert.equal(observePdfHandleRawMoves({}, 7, () => assert.fail('unexpected raw update'), {
    document: new globalThis.EventTarget(), window: {},
  }), null);
});

function selectionHarness() {
  const listeners = new Map();
  const frames = new Map();
  const changes = [];
  const node = {};
  let selection = null;
  let nextFrame = 1;
  let mutationCallback;
  let disconnected = false;
  const textLayer = {
    contains: candidate => candidate === node,
    getBoundingClientRect: () => ({ left: 100, top: 40 }),
  };
  const window = {
    getSelection: () => selection,
    requestAnimationFrame: callback => { const id = nextFrame++; frames.set(id, callback); return id; },
    cancelAnimationFrame: id => frames.delete(id),
    MutationObserver: class {
      constructor(callback) { mutationCallback = callback; }
      observe() {}
      disconnect() { disconnected = true; }
    },
  };
  const document = {
    createTreeWalker(_root) {
      return { nextNode() { return (this.currentNode = this.currentNode.next || null); } };
    },
    addEventListener: (name, callback) => listeners.set(name, callback),
    removeEventListener: (name, callback) => {
      assert.equal(listeners.get(name), callback);
      listeners.delete(name);
    },
  };
  const {dispose: stop, paint} = observePdfTextSelection(textLayer, rects => changes.push(rects), { document, window });
  return {
    textLayer, changes, frames, listeners, stop, paint,
    get disconnected() { return disconnected; },
    select(rects, ancestor = node, runs = 1) {
      const text = {nodeType: 3};
      let end = text;
      for (let i = 1; i < runs; i++) end = end.next = {nodeType: 3};
      selection = {
        isCollapsed: false, rangeCount: 1,
        getRangeAt: () => ({ commonAncestorContainer: ancestor, startContainer: text,
          endContainer: end, getClientRects: () => rects }),
      };
      listeners.get('selectionchange')?.();
    },
    clear() { selection = null; listeners.get('selectionchange')?.(); },
    collapse() { selection = { isCollapsed: true, rangeCount: 1 }; listeners.get('selectionchange')?.(); },
    mutate() { selection = null; mutationCallback(); },
    flush() {
      const callbacks = [...frames.values()];
      frames.clear();
      callbacks.forEach(callback => callback());
    },
  };
}

test('a handle move within one text run paints before the next browser selection event', () => {
  const harness = selectionHarness();
  harness.flush();
  harness.select([{left: 100, top: 40, width: 40, height: 20}]);
  harness.paint();
  assert.deepEqual(harness.changes.at(-1), [{x: 0, y: 0, w: 40, h: 20}]);
  assert.equal(harness.frames.size, 0, 'the same overlay should not be painted twice');
  harness.stop();
});

test('a handle crossing a few text runs paints immediately while long ranges remain frame-coalesced', () => {
  const harness = selectionHarness();
  harness.flush();
  harness.select([{left: 100, top: 40, width: 40, height: 20}], undefined, 3);
  harness.paint({resize: true});
  assert.deepEqual(harness.changes.at(-1), [{x: 0, y: 0, w: 40, h: 20}]);
  assert.equal(harness.frames.size, 0);
  harness.select([{left: 100, top: 40, width: 80, height: 20}], undefined, 30);
  harness.paint({resize: true});
  assert.equal(harness.frames.size, 1);
  harness.flush();
  assert.equal(harness.changes.at(-1)[0].w, 80);
  harness.stop();
});

test('dragging over fragmented PDF words paints a continuous selection per row with exact endpoints', () => {
  const harness = selectionHarness();
  harness.select([
    { left: 120, top: 80, width: 80, height: 38 },
    { left: 212, top: 80, width: 32, height: 38 },
    { left: 256, top: 80, width: 150, height: 38 },
    { left: 110, top: 120, width: 220, height: 38 },
    { left: 343, top: 122, width: 60, height: 34 },
    { left: 417, top: 120, width: 72, height: 38 },
  ]);
  harness.flush();

  assert.deepEqual(harness.changes.at(-1), [
    { x: 20, y: 40, w: 286, h: 38 },
    { x: 10, y: 80, w: 379, h: 38 },
  ]);
  harness.stop();
});

test('a live PDF selection keeps column gutters clear', () => {
  const harness = selectionHarness();
  harness.select([
    { left: 110, top: 80, width: 80, height: 20 },
    { left: 280, top: 80, width: 80, height: 20 },
  ]);
  harness.flush();
  assert.deepEqual(harness.changes.at(-1), [
    { x: 10, y: 40, w: 80, h: 20 },
    { x: 180, y: 40, w: 80, h: 20 },
  ]);
  harness.stop();
});

test('a live selection joins justified spaces wider than half the text height', () => {
  const harness = selectionHarness();
  harness.select([
    { left: 120, top: 80, width: 80, height: 37 },
    { left: 223, top: 80, width: 32, height: 37 },
    { left: 276, top: 80, width: 150, height: 37 },
    { left: 110, top: 120, width: 220, height: 37 },
    { left: 352, top: 120, width: 60, height: 37 },
  ]);
  harness.flush();
  assert.deepEqual(harness.changes.at(-1), [
    { x: 20, y: 40, w: 306, h: 37 },
    { x: 10, y: 80, w: 302, h: 37 },
  ]);
  harness.stop();
});

for (const action of ['clear', 'collapse', 'mutate']) {
  test(`${action} removes the previous PDF selection preview`, () => {
    const harness = selectionHarness();
    harness.select([{ left: 110, top: 80, width: 80, height: 20 }]);
    harness.flush();
    assert.equal(harness.changes.at(-1).length, 1);
    harness[action]();
    harness.flush();
    assert.deepEqual(harness.changes.at(-1), []);
    harness.stop();
  });
}

test('selection outside the PDF text layer does not create a PDF preview', () => {
  const harness = selectionHarness();
  harness.select([{ left: 110, top: 80, width: 80, height: 20 }], {});
  harness.flush();
  assert.deepEqual(harness.changes.at(-1), []);
  harness.stop();
});

test('rapid drag updates share one animation frame and closing cancels pending work', () => {
  const harness = selectionHarness();
  harness.select([{ left: 110, top: 80, width: 80, height: 20 }]);
  harness.select([{ left: 110, top: 80, width: 120, height: 20 }]);
  assert.equal(harness.frames.size, 1);
  harness.flush();
  assert.deepEqual(harness.changes.at(-1), [{ x: 10, y: 40, w: 120, h: 20 }]);
  harness.select([{ left: 110, top: 80, width: 160, height: 20 }]);
  const changeCount = harness.changes.length;
  harness.stop();
  harness.flush();
  assert.equal(harness.changes.length, changeCount);
  assert.equal(harness.listeners.size, 0);
  assert.equal(harness.frames.size, 0);
  assert.equal(harness.disconnected, true);
});

test('dragging a live selection handle moves only that endpoint and cannot cross the other', () => {
  const textNode = {};
  const foreignNode = {};
  let caretNode = textNode;
  const selected = [];
  const createRange = () => {
    let startOffset = 0;
    let endOffset = 0;
    return {
      startContainer: textNode,
      endContainer: textNode,
      commonAncestorContainer: textNode,
      get startOffset() { return startOffset; },
      get endOffset() { return endOffset; },
      get collapsed() { return startOffset === endOffset; },
      setStart(_node, value) {
        startOffset = value;
        if (startOffset > endOffset) endOffset = startOffset;
      },
      setEnd(_node, value) {
        endOffset = value;
        if (endOffset < startOffset) startOffset = endOffset;
      },
    };
  };
  const document = {
    caretRangeFromPoint: (x) => ({ startContainer: caretNode, startOffset: x }),
    createRange,
  };
  const window = { getSelection: () => ({
    removeAllRanges: () => selected.splice(0),
    addRange: range => selected.push(range),
  }) };
  const textLayer = { contains: node => node === textNode };
  const current = { startContainer: textNode, startOffset: 2, endContainer: textNode, endOffset: 6 };

  const extended = movePdfSelectionEndpoint(textLayer, current, 'end', 9, 10, { document, window });
  assert.equal(extended.startOffset, 2);
  assert.equal(extended.endOffset, 9);
  assert.equal(selected[0], extended);

  const nativeEndpoints = [];
  movePdfSelectionEndpoint(textLayer, current, 'start', 1, 10, { document, window: {
    getSelection: () => ({
      setBaseAndExtent: (...points) => nativeEndpoints.push(points),
      removeAllRanges: () => assert.fail('keep the live selection in place during the update'),
    }),
  } });
  assert.deepEqual(nativeEndpoints, [[textNode, 1, textNode, 6]]);

  const crossed = movePdfSelectionEndpoint(textLayer, extended, 'start', 10, 10, { document, window });
  assert.equal(crossed, null);
  assert.equal(selected[0], extended, 'a crossed endpoint must leave the prior selection unchanged');

  caretNode = foreignNode;
  assert.equal(movePdfSelectionEndpoint(textLayer, extended, 'end', 11, 10, { document, window }), null);
  assert.equal(selected[0], extended, 'dragging outside the PDF text layer must fail closed');
});

test('dragging the PDF end handle into the right margin stays on its row until moving down', () => {
  const textNode = { nodeType: 3, nodeValue: 'hello world again' };
  const selected = [];
  const visualTop = offset => (offset <= 5 ? 20 : (offset <= 11 ? 40 : 200));
  const makeRange = (start = 0, end = start) => ({
    startContainer: textNode,
    endContainer: textNode,
    startOffset: start,
    endOffset: end,
    commonAncestorContainer: textNode,
    get collapsed() { return this.startOffset === this.endOffset; },
    setStart(node, offset) { this.startContainer = node; this.startOffset = offset; },
    setEnd(node, offset) { this.endContainer = node; this.endOffset = offset; },
    collapse() { this.endContainer = this.startContainer; this.endOffset = this.startOffset; },
    selectNodeContents(node) { this.selectedNode = node; },
    getClientRects() {
      if (!this.selectedNode) return [];
      return [20, 40].map(top => ({ left: 0, right: 10, top, bottom: top + 18, width: 10, height: 18 }));
    },
    getBoundingClientRect() {
      return { left: this.startOffset, right: this.startOffset, top: visualTop(this.startOffset), height: 18 };
    },
  });
  const document = {
    caretRangeFromPoint: (x, y) => {
      const offset = x > 10 ? 15 : (x >= 9 ? (y < 40 ? 5 : 11) : Math.trunc(x));
      return makeRange(offset, offset);
    },
    createRange: () => makeRange(),
    createTreeWalker: () => {
      let visited = false;
      return {
        currentNode: null,
        nextNode() {
          if (visited) return false;
          visited = true;
          this.currentNode = textNode;
          return true;
        },
      };
    },
  };
  const window = { getSelection: () => ({
    removeAllRanges: () => selected.splice(0),
    addRange: range => selected.push(range),
  }) };
  const textLayer = { contains: node => node === textNode };
  const dragState = {};
  const current = makeRange(0, 3);

  const sameRow = movePdfSelectionEndpoint(
    textLayer, current, 'end', 50, 30, { document, window, dragState },
  );
  assert.equal(sameRow.endOffset, 5, 'the right margin must resolve to the current row end');

  const stillSameRow = movePdfSelectionEndpoint(
    textLayer, sameRow, 'end', 50, 39, { document, window, dragState },
  );
  assert.equal(stillSameRow.endOffset, 5, 'the interline boundary must retain the active row');

  const nextRow = movePdfSelectionEndpoint(
    textLayer, stillSameRow, 'end', 50, 45, { document, window, dragState },
  );
  assert.equal(nextRow.endOffset, 11, 'vertical movement must deliberately advance to the next row');
});

test('initial trackpad drag follows the nearest character instead of accepting native row jumps', () => {
  const textNode = { nodeType: 3, nodeValue: 'hello world' };
  const foreignNode = {};
  const layerListeners = new Map();
  const documentListeners = new Map();
  const selected = [];
  const activeStates = [];
  let immediateUpdates = 0;
  const collapsedClicks = [];
  let caretNode = textNode;
  let rowScans = 0;
  let geometry = { left: 0, top: 0, width: 100, height: 100 };
  let invalidateText;
  let disconnected = false;
  const visualTop = offset => ({ 1: 10, 2: 20, 3: 20, 4: 40, 5: 60, 9: 260 }[offset] ?? 20);
  const makeRange = (start = 0, end = start) => ({
    startContainer: textNode,
    endContainer: textNode,
    startOffset: start,
    endOffset: end,
    commonAncestorContainer: textNode,
    get collapsed() { return this.startOffset === this.endOffset; },
    setStart(node, offset) { this.startContainer = node; this.startOffset = offset; },
    setEnd(node, offset) { this.endContainer = node; this.endOffset = offset; },
    collapse() { this.endContainer = this.startContainer; this.endOffset = this.startOffset; },
    cloneRange() { return makeRange(this.startOffset, this.endOffset); },
    compareBoundaryPoints(_how, source) { return this.startOffset - source.startOffset; },
    selectNodeContents(node) { this.selectedNode = node; },
    getClientRects() {
      if (!this.selectedNode) return [];
      return [20, 40, 60].map(top => ({ left: 0, right: 10, top, bottom: top + 18, width: 10, height: 18 }));
    },
    getBoundingClientRect() {
      return { left: this.startOffset, top: visualTop(this.startOffset), width: 0, height: 18 };
    },
  });
  const document = {
    caretRangeFromPoint: (x, y) => {
      let offset = Math.trunc(x);
      if (x === 9 && y === 57) offset = 4;
      if (x === 8 && y === 55) offset = 3;
      if (x === 9 && y === 21) offset = 3;
      if (x === 1 && y === 21) offset = 0;
      const range = makeRange(offset, offset);
      range.startContainer = caretNode;
      range.endContainer = caretNode;
      range.commonAncestorContainer = caretNode;
      return range;
    },
    createRange: () => makeRange(),
    createTreeWalker: () => {
      rowScans++;
      let visited = false;
      return {
        currentNode: null,
        nextNode() {
          if (visited) return false;
          visited = true;
          this.currentNode = textNode;
          return true;
        },
      };
    },
    addEventListener: (name, callback) => documentListeners.set(name, callback),
    removeEventListener: (name, callback) => {
      assert.equal(documentListeners.get(name), callback);
      documentListeners.delete(name);
    },
  };
  const window = {
    MutationObserver: class {
      constructor(callback) { invalidateText = callback; }
      observe() {}
      takeRecords() { return []; }
      disconnect() { disconnected = true; }
    },
    PointerEvent: function PointerEvent() {},
    getSelection: () => ({
      removeAllRanges: () => selected.splice(0),
      addRange: range => selected.push(range),
    }),
  };
  let capturedPointer = null;
  const textLayer = {
    getBoundingClientRect: () => geometry,
    contains: node => node === textNode,
    setPointerCapture: pointerId => { capturedPointer = pointerId; },
    releasePointerCapture: pointerId => {
      assert.equal(pointerId, capturedPointer);
      capturedPointer = null;
    },
    addEventListener: (name, callback) => layerListeners.set(name, callback),
    removeEventListener: (name, callback) => {
      assert.equal(layerListeners.get(name), callback);
      layerListeners.delete(name);
    },
  };
  const event = (x, overrides = {}) => ({
    button: 0,
    buttons: 1,
    isPrimary: true,
    pointerId: 12,
    clientX: x,
    clientY: 20,
    target: {},
    preventDefault() { this.defaultPrevented = true; },
    ...overrides,
  });

  const stop = installPrecisePdfSelectionDrag(textLayer, {
    document,
    window,
    onSelectionHandlesChange: visible => activeStates.push(visible),
    onSelectionChange: () => { immediateUpdates++; },
    onCollapsedClick: point => collapsedClicks.push([point.clientX, point.clientY]),
  });
  const down = event(2, { target: textNode });
  documentListeners.get('pointerdown')(down);
  layerListeners.get('pointerdown')(down);
  assert.equal(down.defaultPrevented, true);
  assert.equal(capturedPointer, 12);
  assert.equal(activeStates.at(-1), false, 'a simple press must not display pins before a selection exists');
  assert.equal(selected[0].collapsed, true);
  assert.equal(selected[0].startOffset, 2);

  const nativeSelection = event(2);
  documentListeners.get('selectstart')(nativeSelection);
  assert.equal(nativeSelection.defaultPrevented, true, 'native selection must not overwrite the precise range');

  const oneCharacter = event(3);
  documentListeners.get('pointermove')(oneCharacter);
  assert.equal(oneCharacter.defaultPrevented, true);
  assert.equal(activeStates.at(-1), true, 'pins appear once the pointer creates a real selection');
  assert.deepEqual([selected[0].startOffset, selected[0].endOffset], [2, 3]);
  assert.equal(immediateUpdates, 2, 'press and move queue paint directly without waiting for selectionchange');
  documentListeners.get('pointermove')(event(3));
  assert.equal(immediateUpdates, 2, 'repeated pointer events at the same caret need no paint');

  documentListeners.get('pointermove')(event(5, { clientY: 60 }));
  assert.deepEqual([selected[0].startOffset, selected[0].endOffset], [2, 5]);

  documentListeners.get('pointermove')(event(9, { clientY: 59 }));
  assert.deepEqual(
    [selected[0].startOffset, selected[0].endOffset],
    [2, 5],
    'the active row must remain sticky near the midpoint of an interline gap',
  );

  documentListeners.get('pointermove')(event(8, { clientY: 55 }));
  assert.deepEqual(
    [selected[0].startOffset, selected[0].endOffset],
    [2, 3],
    'crossing the row-lock threshold must advance to the adjacent row',
  );

  documentListeners.get('pointermove')(event(9, { clientY: 55 }));
  assert.deepEqual(
    [selected[0].startOffset, selected[0].endOffset],
    [2, 3],
    'reversing upward must reject a caret that spuriously jumps many rows downward',
  );

  documentListeners.get('pointermove')(event(1, { clientY: 10 }));
  assert.deepEqual([selected[0].startOffset, selected[0].endOffset], [0, 2]);

  caretNode = foreignNode;
  documentListeners.get('pointermove')(event(9));
  assert.deepEqual([selected[0].startOffset, selected[0].endOffset], [0, 2]);

  documentListeners.get('pointerup')(event(1, { buttons: 0 }));
  assert.equal(capturedPointer, null);
  assert.deepEqual(collapsedClicks, [], 'a real drag must not be treated as a saved-highlight click');
  assert.equal(activeStates.at(-1), true, 'pins remain available while the live selection is still focused');
  documentListeners.get('pointerdown')({ target: foreignNode });
  assert.equal(activeStates.at(-1), false, 'temporary pins must hide after clicking away');
  const selectionAfterRelease = event(1);
  documentListeners.get('selectstart')(selectionAfterRelease);
  assert.equal(selectionAfterRelease.defaultPrevented, undefined);

  caretNode = textNode;
  const blankRight = event(50, { clientY: 20 });
  layerListeners.get('pointerdown')(blankRight);
  documentListeners.get('pointerup')(event(50, { buttons: 0, clientY: 20 }));
  assert.deepEqual(collapsedClicks, [[50, 20]], 'a simple text click is forwarded to saved-highlight hit testing');
  assert.deepEqual(
    [selected[0].startOffset, selected[0].endOffset],
    [3, 3],
    'a plain click to the right of a line must collapse at that line end',
  );

  const blankLeft = event(-50, { clientY: 20 });
  layerListeners.get('pointerdown')(blankLeft);
  documentListeners.get('pointerup')(event(-50, { buttons: 0, clientY: 20 }));
  assert.deepEqual(
    [selected[0].startOffset, selected[0].endOffset],
    [0, 0],
    'a plain click to the left of a line must collapse at that line start',
  );

  const nearWordEnd = event(4.9, { clientY: 20 });
  layerListeners.get('pointerdown')(nearWordEnd);
  documentListeners.get('pointerup')(event(4.9, { buttons: 0, clientY: 20 }));
  assert.deepEqual(
    [selected[0].startOffset, selected[0].endOffset],
    [5, 5],
    'a caret within the magnetic threshold must snap to the nearby word boundary',
  );
  assert.equal(rowScans, 1, 'repeated clicks on unchanged text must reuse row geometry');
  geometry = { ...geometry, top: -30 };
  layerListeners.get('pointerdown')(event(2, { clientY: -10 }));
  documentListeners.get('pointerup')(event(2, { clientY: -10, buttons: 0 }));
  assert.equal(rowScans, 1, 'scrolling changes the origin without rescanning the text');
  for (const change of [
    () => { geometry = { ...geometry, width: 200, height: 200 }; },
    () => invalidateText(),
  ]) {
    const previousScans = rowScans;
    change();
    layerListeners.get('pointerdown')(event(2));
    documentListeners.get('pointerup')(event(2, { buttons: 0 }));
    assert.equal(rowScans, previousScans + 1, 'changed text/viewport must rebuild rows');
    assert.equal(selected[0].collapsed, true);
  }
  stop();
  assert.equal(disconnected, true);
  assert.equal(layerListeners.size, 0);
  assert.equal(documentListeners.size, 0);
});

const sourceUrl = new URL('../src/PdfSelectionLayer.jsx', import.meta.url);
const { code } = await transformWithEsbuild(readFileSync(sourceUrl, 'utf8'), sourceUrl.pathname, {
  loader: 'jsx', jsx: 'automatic',
});
let previewRects = [];
const hooks = 'data:text/javascript,' + encodeURIComponent(
  'export const useState = initial => Array.isArray(initial) ? [globalThis.__pdfSelectionTestRects, () => {}] : [globalThis.__pdfSelectionTestDragActive ?? initial, () => {}]; export const useEffect = () => {}; export const useCallback = callback => callback; export const useRef = value => ({ current: value });',
);
const resolvedCode = code.replace(/from (["'])([^"']+)\1/g, (_match, _quote, specifier) => (
  `from ${JSON.stringify(specifier === 'react' ? hooks : specifier.startsWith('.')
    ? new URL(specifier, sourceUrl).href : import.meta.resolve(specifier))}`
));
const { default: PdfSelectionLayer } = await import(`data:text/javascript;base64,${Buffer.from(resolvedCode).toString('base64')}`);

function elements(node) {
  if (Array.isArray(node)) return node.flatMap(elements);
  if (!node || typeof node !== 'object') return [];
  return [node, ...elements(node.props?.children)];
}

test('the joined live preview replaces native fragmented paint without blocking text selection', () => {
  previewRects = [{ x: 20, y: 40, w: 286, h: 38 }];
  globalThis.__pdfSelectionTestRects = previewRects;
  globalThis.__pdfSelectionTestDragActive = true;
  try {
    const nodes = elements(PdfSelectionLayer({ textLayerRef: { current: {} }, renderInfo: { tlLeft: 30 } }));
    const overlay = nodes.find(node => node.props?.id === 'pdf-selection-layer');
    assert.ok(overlay);
    assert.equal(overlay.props['aria-hidden'], false);
    assert.equal(overlay.props.style.pointerEvents, 'none');
    assert.equal(overlay.props.style.left, 30);
    const painted = elements(overlay.props.children).filter(node => node.type === 'div');
    assert.equal(painted.length, 1);
    assert.deepEqual(painted[0].props.style, {
      position: 'absolute', left: 20, top: 40, width: 286, height: 38,
      background: 'rgba(0,100,255,0.3)', mixBlendMode: 'multiply',
    });
    const handles = nodes.filter(node => node.props?.className === 'incremento-pdf-selection-resize-handle');
    assert.equal(handles.length, 2);
    assert.ok(overlay.props.style.zIndex > 10, 'saved highlight actions must not intercept live handles');
    assert.deepEqual(handles.map(node => node.props['data-endpoint']), ['start', 'end']);
    assert.deepEqual(handles.map(node => [node.props.style.left, node.props.style.top]), [[8, 12], [294, 78]]);
    assert.ok(handles.every(node => node.props.style.pointerEvents === 'auto'));
    assert.ok(handles.every(node => node.props.style.touchAction === 'none'));
    assert.match(nodes.find(node => node.type === 'style').props.children,
      /#pdf-text-layer ::selection\s*\{\s*background:\s*transparent/);
    globalThis.__pdfSelectionTestRects = [];
    assert.equal(PdfSelectionLayer({ textLayerRef: { current: {} }, renderInfo: { tlLeft: 30 } }), null);
  } finally {
    delete globalThis.__pdfSelectionTestRects;
    delete globalThis.__pdfSelectionTestDragActive;
  }
});

test('temporary PDF selection pins stay hidden after clicking away from the selection', () => {
  globalThis.__pdfSelectionTestRects = [{ x: 20, y: 40, w: 286, h: 38 }];
  globalThis.__pdfSelectionTestDragActive = false;
  try {
    const nodes = elements(PdfSelectionLayer({ textLayerRef: { current: {} }, renderInfo: { tlLeft: 30 } }));
    assert.ok(nodes.find(node => node.props?.id === 'pdf-selection-layer'));
    assert.equal(
      nodes.filter(node => node.props?.className === 'incremento-pdf-selection-resize-handle').length,
      0,
    );
  } finally {
    delete globalThis.__pdfSelectionTestRects;
    delete globalThis.__pdfSelectionTestDragActive;
  }
});

test('fresh PDF text offers one-click marking without taking focus from the selection', () => {
  globalThis.__pdfSelectionTestRects = [{x: 40, y: 80, w: 240, h: 20}];
  try {
    let marked = 0, preserved = false;
    const props = {textLayerRef: {current: {}}, renderInfo: {tlLeft: 0},
      onMarkSelection: () => marked++, markColor: 'green'};
    const findMark = options => elements(PdfSelectionLayer(options))
      .find(node => node.props?.['aria-label'] === 'Mark selection');
    const button = findMark(props);
    assert.ok(button);
    const paths = elements(button).filter(node => node.type === 'path');
    assert.equal(paths[0].props.fill, '#00C850');
    assert.equal(paths[1].props.stroke, '#00C850');
    button.props.onMouseDown({preventDefault() { preserved = true; }});
    assert.equal(preserved, true);
    assert.equal(marked, 0);
    button.props.onClick();
    assert.equal(marked, 1);
    assert.equal(findMark({...props, onMarkSelection: null}), undefined);
    globalThis.__pdfSelectionTestRects = [];
    assert.equal(findMark(props), undefined);
  } finally {
    delete globalThis.__pdfSelectionTestRects;
  }
});

test('the marker clears the right edge, bottom toolbar and both selection pins', () => {
  const bounds = {left: 100, top: -50};
  const first = {x: 40, y: 180, w: 215, h: 20};
  const last = {x: 10, y: 210, w: 245, h: 20};
  assert.deepEqual(pdfSelectionMarkPosition([first, last], bounds, 370, 300),
    {left: 207, top: 236});
  assert.deepEqual(pdfSelectionMarkPosition([first, last], bounds, 370, 190),
    {left: 56, top: 142});
});
