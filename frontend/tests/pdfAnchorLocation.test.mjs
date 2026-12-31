import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

import { pdfAnchorScrollRatio } from '../src/pdfAnchorLocation.mjs';
import { pdfDisplayHighlights } from '../src/pdfHighlightIndex.mjs';
import { pdfHighlightAtClientPoint } from '../src/pdfHighlightRects.mjs';


function contextAnchor(pageLabels, page = 7, renderedPage = page, pageHighlights = []) {
  const source = readFileSync(new URL('../src/PdfViewer.jsx', import.meta.url), 'utf8');
  const start = source.indexOf('    window.incrementoPdfAnchorAtPoint =');
  const end = source.indexOf('    return () => {', start);
  const scope = {
    window: {},
    document: { elementFromPoint: () => ({}) },
    containerRef: { current: { contains: () => true, getBoundingClientRect: () => ({ left: 0, top: 0 }) } },
    cardIdRef: { current: 55 }, pageRef: { current: page }, pageLabels,
    pdfDocRef: {current: {}}, activeCvsRef: {current: 'a'}, canvasBRef: {current: null},
    canvasARef: {current: {dataset: {pdfCard: '55', pdfPage: String(renderedPage)}}},
    getPdfViewportMetrics: () => ({ pageHeight: 2000, visibleHeight: 800 }),
    pdfAnchorScrollRatio, pdfDisplayHighlights, pdfHighlightAtClientPoint, pageHighlights,
    renderInfo: {cardId: 55, page: renderedPage, scale: 1, tlLeft: 0},
    capturePdfPassage: () => ({}), textLayerRef: {current: null},
  };
  vm.runInNewContext(source.slice(start, end), scope);
  return JSON.parse(JSON.stringify(scope.window.incrementoPdfAnchorAtPoint(100, 500)));
}


test('Copy Link to This Place carries printed v separately from physical PDF page 7', () => {
  assert.deepEqual(contextAnchor(['', '', 'i', 'ii', 'iii', 'iv', 'v']), {
    cardId: 55, page: 7, pageLabel: 'v', scrollRatio: 0.25,
  });
});

test('copying a location waits for the requested page to replace the old canvas', () => {
  assert.equal(contextAnchor(null, 8, 7), null);
});


test('right-clicking the second line of a PDF highlight resolves its whole saved passage', () => {
  const text = 'Saved passage\nSecond line';
  const firstLine = {x: 90, y: 475, w: 70, h: 10};
  const secondLine = {x: 90, y: 495, w: 50, h: 10};
  const textHighlight = {text, color: 'yellow', rects: [firstLine, secondLine]};
  const snapshot = {text: 'Snapshot region', color: 'snapshot', rects: [secondLine]};
  assert.equal(contextAnchor(null, 7, 7, [textHighlight, snapshot]).highlightText, text);
  assert.equal(contextAnchor(null, 7, 7, [snapshot]).highlightText, undefined);
});


test('right-click citations use the clicked page label and clear unavailable labels', () => {
  assert.equal(contextAnchor(['i', 'A-12'], 2).pageLabel, 'A-12');
  assert.equal(contextAnchor(null).pageLabel, '');
  assert.equal(contextAnchor([''], 1).pageLabel, '');
});


test('PDF right-click anchor restores the clicked row near the upper reading area', () => {
  assert.equal(pdfAnchorScrollRatio({
    clientY: 500,
    wrapperTop: -300,
    pageHeight: 2000,
    visibleHeight: 800,
  }), 0.5);
});


test('PDF right-click anchor clamps page boundaries and rejects invalid geometry', () => {
  assert.equal(pdfAnchorScrollRatio({
    clientY: -100,
    wrapperTop: 0,
    pageHeight: 2000,
    visibleHeight: 800,
  }), 0);
  assert.equal(pdfAnchorScrollRatio({
    clientY: 5000,
    wrapperTop: -300,
    pageHeight: 2000,
    visibleHeight: 800,
  }), 1);
  assert.equal(pdfAnchorScrollRatio({
    clientY: 10,
    wrapperTop: 0,
    pageHeight: 0,
    visibleHeight: 800,
  }), null);
});
