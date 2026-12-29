import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';
import { createReaderLanguage, normalizeReaderLocale } from '../src/i18n.mjs';
import { normalizePdfAppearanceMode } from '../src/pdfAppearance.mjs';
import {DEFAULT_PDF_LINK_PREVIEW_ZOOM, normalizePdfLinkPreviewZoom, normalizePdfLinkPreviewSize} from '../src/pdfLinkPreview.mjs';
import {pdfFocusState} from '../src/pdfFocus.mjs';
import {capturePdfFindStartPage} from '../src/pdfFindHistory.mjs';

// Exercise the actual global bridge registration without mounting the canvas or
// PDF.js. React state setters and the render pipeline are the boundary fakes.
function registerBridge(pending = null, focus = null) {
  const source = readFileSync(new URL('../src/PdfViewer.jsx', import.meta.url), 'utf8');
  const start = source.indexOf('    const startWithHighlights = (');
  const finish = source.indexOf('    return () => {', start);
  assert.ok(start > 0 && finish > start);
  const state = { language: createReaderLanguage('en'), starts: [], appearance: 'original', showDeleteX: true, previewZoom: 1.5,
    pageLinksDocument: {cardId: 0, generation: 0}, jumps: [] };
  const scope = {
    window: { _incPdfPending: pending, _incPdfFocusState: focus },
    document: { documentElement: { lang: 'en' } },
    createReaderLanguage,
    normalizeReaderLocale,
    normalizePdfAppearanceMode,
    DEFAULT_PDF_LINK_PREVIEW_ZOOM, normalizePdfLinkPreviewZoom, normalizePdfLinkPreviewSize,
    setLinkPreviewSize: value => {state.previewSize = value;},
    setLanguage: (value) => { state.language = value; },
    setLocale: () => {},
    setAppearanceMode: (value) => { state.appearance = value; },
    setPdfFocusState: value => {state.focus = value;},
    setToolbarEdit: () => {},
    setToolbar: value => {state.toolbar = value;},
    setControlsCollapsed: value => {state.controlsCollapsed = value;},
    setSearchQuery: value => {state.query = typeof value === 'function' ? value(state.query || '') : value;},
    setSearchHits: hits => {state.hits = hits;},
    setActiveSearchHitIndex: index => {state.activeSearchHit = index;},
    capturePdfFindStartPage,
    limitAwareNav: (delta, options) => state.jumps.push([delta, options.search]),
    setFindOpen: value => {state.findOpen = value;},
    setShowHighlightDeleteButtons: (value) => { state.showDeleteX = value; },
    setLinkPreviewZoom: (value) => {state.previewZoom = value;},
    setPageLinksDocument: update => {state.pageLinksDocument = update(state.pageLinksDocument);},
    setCoverage: value => {state.coverage = value;},
    setPassageUnavailable: value => {state.passageUnavailable = value;},
    setShowHighlightsPanel: value => {state.panelOpen = value;},
    setHighlightsScope: value => {state.scope = value;},
    setHighlightsNotesOnly: value => {state.notesOnly = value;},
    setHighlightPanelOffset: value => {state.offset = value;},
    setExpandedExcerpts: value => {state.expanded = value;},
    setHighlightColorPopover: value => {state.colorPopover = value;},
    applyDefaultHighlightColor: value => {state.defaultHighlightColor = value;},
    startViewer: (...args) => state.starts.push(args),
    stageDocumentHighlights: () => () => {},
    clampScrollRatio: (value) => value,
    snapshotMode: {setActive: value => {state.snapshotActive = value;}},
    compareHighlights: () => 0,
    DEFAULT_LIMIT_STATUS: {},
  };
  for (const name of [
    'setCompactPanel', 'setLinkBackHistory', 'setHighlights', 'setNativeHighlightsVisible', 'setBookmarks',
    'setSearchPending', 'setReadAnchor',
    'setFindStartPage',
    'setActiveHighlightId', 'suppressScrollPersistence', 'setLimitStatus',
    'setLimitNotice', 'applyAutoHighlightSetting', 'applyScrollToTopOnPageChangeSetting',
    'adjustZoom', 'limitAwareMarkRead', 'openFind', 'setPageCards',
    'updateHighlightNote', 'setSearchJumpNonce', 'finishHighlightColorPicker',
    'setResizingHighlightId', 'setHighlightJumpNonce', 'setExcerptCue',
  ]) scope[name] = () => {};
  for (const name of [
    'pendingExcerptJumpRef', 'pendingHighlightScrollRef', 'pendingReadAnchorScrollRef',
    'pendingPageTopScrollRef', 'pendingResumeScrollRef', 'pendingResumePageRef',
    'pageRef', 'cardIdRef', 'suppressSearchSyncRef', 'pendingHighlightSelectionRef',
    'resizeHighlightRef', 'contentsGenerationRef', 'pendingContentsFractionRef',
    'pendingDestinationPointRef', 'snapStartRef', 'pdfDocRef',
    'lastReadingPositionRef', 'restoredScrollYRef',
  ]) scope[name] = { current: null };
  scope.searchQueryRef = {current: ''};
  scope.highlightRangeCacheRef = { current: new Map() };
  vm.runInNewContext(source.slice(start, finish), scope);
  return { scope, state };
}

test('PDF startup restores the profile default and older startup calls reset it to yellow', () => {
  const {scope, state} = registerBridge({cardId: 42, filename: 'book.pdf', page: 1,
    defaultHighlightColor: '#123abc'});
  assert.equal(state.defaultHighlightColor, '#123abc');
  scope.window.incrementoPdfStart(99, 'other.pdf', 1, 1);
  assert.equal(state.defaultHighlightColor, 'yellow');
});

test('a new document clears old coverage and preserves a precise pending passage', () => {
  const passage = {quote: 'The linked passage', prefix: 'Relevant context'};
  const {scope, state} = registerBridge({cardId: 42, filename: 'book.pdf', page: 1, jumpPassage: passage});
  assert.equal(scope.pendingExcerptJumpRef.current, passage);
  state.coverage = {viewed_percent: 70};
  state.passageUnavailable = true;
  scope.window.incrementoPdfStart(99, 'other.pdf', 1, 1);
  assert.equal(state.coverage, null);
  assert.equal(state.passageUnavailable, false);
  assert.equal(scope.pendingExcerptJumpRef.current, '');
});

test('an empty search reply does not swallow the next query or close an open Find field', () => {
  const {scope, state} = registerBridge();
  state.findOpen = true;
  scope.window.incrementoReceivePdfSearchState({query: '', hits: [], activeIndex: -1});
  assert.equal(scope.suppressSearchSyncRef.current, null,
    'an unchanged query must not suppress the next user edit');
  assert.equal(state.findOpen, true, 'clearing the query keeps Find available for the next search');
  scope.window.incrementoReceivePdfSearchState({query: 'passage', hits: [], activeIndex: -1, replaceQuery: true});
  assert.equal(state.query, 'passage');
  assert.equal(scope.suppressSearchSyncRef.current, true, 'a replaced query must not echo back to Python');
});

test('Find ignores stale results and navigates to the chosen occurrence without starting the PDF again', () => {
  const {scope, state} = registerBridge({cardId: 42, filename: 'book.pdf', page: 3, searchQuery: 'term'});
  scope.pageRef.current = 3;
  const hits = [{page: 3, occurrence: 0}, {page: 3, occurrence: 1}, {page: 8, occurrence: 0}];
  const receive = scope.window.incrementoReceivePdfSearchState;
  receive({query: 'old term', hits, activeIndex: 2, jump: true});
  assert.equal(state.query, 'term');
  assert.deepEqual(state.jumps, []);
  receive({query: 'term', hits, activeIndex: 1, jump: true});
  assert.equal(state.hits[state.activeSearchHit].occurrence, 1);
  assert.deepEqual(state.jumps, []);
  receive({query: 'term', hits, activeIndex: 2, jump: true});
  assert.deepEqual(state.jumps, [[5, true]]);
  assert.equal(state.starts.length, 1);
});

test('pending and direct startup restore controls visibility without toggling PDF focus', () => {
  const focus = {cardId: 42, enabled: true, available: true};
  const {scope, state} = registerBridge({cardId: 42, filename: 'first.pdf', page: 1,
    controlsCollapsed: false, toolbar: {active: true, items: ['search']}}, focus);
  assert.deepEqual(state.toolbar, {active: true, items: ['search']});
  assert.equal(state.controlsCollapsed, false);
  assert.equal(state.focus, focus);
  scope.window.incrementoPdfStart(42, 'first.pdf', 1, 1, 0, 0, null, '', [], -1, '', '',
    false, null, true, true, [], 'en', null, 'original', true, 1.5, null, true, 'yellow', null, null, null);
  assert.equal(state.toolbar, null);
  assert.equal(state.controlsCollapsed, true);
  assert.equal(state.focus, focus);
  scope.window.incrementoPdfStart(43, 'second.pdf', 1, 1, 0, 0, null, '', [], -1, '', '',
    false, null, true, true, [], 'en', null, 'original', true, 1.5, null, false);
  assert.equal(state.controlsCollapsed, false);
});

test('reloading annotations in the same PDF retains its restored workspace controls', () => {
  const {scope} = registerBridge();
  const saved = {card_id: 42, controls: {collapsed: false, groups: {reading: false}}};
  const restored = [];
  scope.window._incWorkspaceActive = saved;
  scope.window.incrementoPdfRestoreWorkspace = state => restored.push(state);
  scope.window.incrementoPdfStart(42, 'first.pdf', 1, 1);
  assert.deepEqual(restored, [saved]);
  scope.window.incrementoPdfStart(43, 'second.pdf', 1, 1);
  assert.equal(scope.window._incWorkspaceActive, null);
  assert.deepEqual(restored, [saved], 'Another document must not inherit workspace controls');
});

test('remounting a side reader queues its saved controls until the new viewer is ready', () => {
  const {scope} = registerBridge();
  const saved = {card_id: 42, controls: {collapsed: false}};
  scope.window._incWorkspaceActive = saved;
  scope.window.incrementoPdfStart(42, 'first.pdf', 1, 1);
  assert.equal(scope.window._incWorkspacePending, saved);
});

for (const entry of ['pending', 'direct']) {
  test(`${entry} startup restores PDF focus and accepts committed toolbar/settings changes`, () => {
    const saved = {cardId: 42, enabled: true, available: true};
    const {scope, state} = registerBridge(entry === 'pending'
      ? {cardId: 42, filename: 'fixture.pdf', page: 1, zoom: 1} : null, saved);
    if (entry === 'direct') scope.window.incrementoPdfStart(42, 'fixture.pdf', 1, 1);
    assert.deepEqual(pdfFocusState(state.focus, state.pageLinksDocument.cardId), {enabled: true, available: true});
    scope.window.incrementoSetPdfFocusState({...saved, enabled: false});
    assert.deepEqual(pdfFocusState(state.focus, state.pageLinksDocument.cardId), {enabled: false, available: true});
    scope.window.incrementoPdfStart(43, 'next.pdf', 1, 1);
    assert.equal(pdfFocusState(state.focus, state.pageLinksDocument.cardId).available, false,
      'The old document must not enable the new toolbar before its current state arrives');
    scope.window.incrementoSetPdfFocusState({...saved, cardId: 43});
    assert.equal(pdfFocusState(state.focus, state.pageLinksDocument.cardId).available, true);
  });
}

test('PDF startup keeps the selected physical page spot and clears it for a normal open', () => {
  const {scope} = registerBridge({cardId: 8, filename: 'other.pdf', page: 42, zoom: 1, pageY: .65});
  assert.equal(scope.pendingDestinationPointRef.current, .65);
  scope.window.incrementoPdfStart(9, 'next.pdf', 1, 1);
  assert.equal(scope.pendingDestinationPointRef.current, null);
});

test('PDF startup and live settings hide the delete X without changing the highlight data', () => {
  const { scope, state } = registerBridge({
    cardId: 10, filename: 'source.pdf', page: 1, zoom: 1,
    showHighlightDeleteButtons: false,
  });
  assert.equal(state.showDeleteX, false);
  scope.window.incrementoSetPdfHighlightDeleteButtons(true);
  assert.equal(state.showDeleteX, true);
  scope.window.incrementoPdfStart(
    10, 'source.pdf', 1, 1, 0, 0, null, '', [], -1, '', '',
    false, null, false, true, [], 'en', null, 'original', false,
  );
  assert.equal(state.showDeleteX, false);
});

test('PDF startup restores profile preview zoom, accepts live Settings changes, and clears the previous profile value', () => {
  const {scope, state} = registerBridge({cardId: 42, filename: 'source.pdf', page: 1, zoom: 1, linkPreviewZoom: 2.5});
  assert.equal(state.previewZoom, 2.5);
  scope.window.incrementoSetPdfLinkPreviewZoom(3);
  assert.equal(state.previewZoom, 3);
  scope.window.incrementoPdfStart(43, 'next.pdf', 1, 1);
  assert.equal(state.previewZoom, 1.5);
});

test('pending and direct PDF startup restore preview dimensions and an unsaved profile starts with defaults', () => {
  const size = {width: 760, height: 500};
  const {scope, state} = registerBridge({cardId: 42, filename: 'source.pdf', page: 1, linkPreviewSize: size});
  assert.deepEqual(state.previewSize, size);
  scope.window.incrementoPdfStart(43, 'next.pdf', 1, 1, ...Array(21), size);
  assert.deepEqual(state.previewSize, size);
  scope.window.incrementoPdfStart(44, 'other-profile.pdf', 1, 1);
  assert.equal(state.previewSize, null);
});

test('starting another PDF retires the visible page-link document generation', () => {
  const {scope, state} = registerBridge({cardId: 7, filename: 'first.pdf', page: 3, zoom: 1});
  assert.equal(state.pageLinksDocument.cardId, 7);
  const previous = state.pageLinksDocument.generation;
  scope.window.incrementoPdfStart(8, 'second.pdf', 42, 1);
  assert.equal(state.pageLinksDocument.cardId, 8);
  assert.equal(state.pageLinksDocument.generation, previous + 1);
});

const customLanguage = { locale: 'de', messages: {
  reader_previous_page: 'Vorherige Seite',
  reader_add_highlight_note: 'Notiz hinzufügen',
} };

function startDirect(scope, payload = customLanguage) {
  scope.window.incrementoPdfStart(
    10, '<title>我的.pdf', 1, 1, 0, 0, null, '', [], -1, '', '',
    false, null, false, true, [], 'de', payload, 'night',
  );
}

for (const entry of ['pending', 'direct']) {
  test(`${entry} PDF startup installs custom language, preserves user filename, and clears it on next start`, () => {
    const { scope, state } = registerBridge(entry === 'pending' ? {
      cardId: 10, filename: '<title>我的.pdf', page: 1, zoom: 1,
      locale: 'de', customLanguage, appearanceMode: 'night',
    } : null);
    if (entry === 'direct') startDirect(scope);
    assert.equal(scope.document.documentElement.lang, 'de');
    assert.equal(state.language.tr('reader_previous_page'), 'Vorherige Seite');
    assert.equal(state.language.tr('reader_add_highlight_note'), 'Notiz hinzufügen');
    assert.equal(state.starts[0][1], '<title>我的.pdf');
    assert.equal(state.appearance, 'night');
    assert.equal(scope.window._incPdfPending, null);

    startDirect(scope, null);
    assert.equal(scope.document.documentElement.lang, 'en');
    assert.equal(state.language.tr('reader_previous_page'), 'Previous page');
  });
}

test('starting another PDF exits snapshot selection and clears an unfinished drag', () => {
  const {scope, state} = registerBridge(null);
  state.snapshotActive = true;
  scope.snapStartRef.current = {x: 10, y: 20};
  scope.window.incrementoPdfStart(17, 'fixture.pdf', 1, 1);
  assert.equal(state.snapshotActive, false);
  assert.equal(scope.snapStartRef.current, null);
});

test('starting another PDF dismisses the previous annotation color palette', () => {
  const {scope, state} = registerBridge();
  state.colorPopover = {id: 'saved', page: 1, cardId: 42};
  scope.window.incrementoPdfStart(43, 'next.pdf', 1, 1);
  assert.equal(state.colorPopover, null);
});

test('same-document refresh preserves highlight filters and switching PDFs clears them', () => {
  const {scope, state} = registerBridge();
  scope.cardIdRef.current = 42;
  Object.assign(state, {panelOpen: true, scope: 'page', notesOnly: true, offset: 50, expanded: new Set(['old'])});
  scope.window.incrementoPdfStart(42, 'same.pdf', 1, 1);
  assert.equal(state.panelOpen, true);
  assert.equal(state.scope, 'page');
  assert.equal(state.notesOnly, true);
  assert.equal(state.offset, 50);
  assert.ok(state.expanded.has('old'));
  scope.window.incrementoPdfStart(43, 'new.pdf', 1, 1);
  assert.equal(state.panelOpen, false);
  assert.equal(state.scope, 'all');
  assert.equal(state.notesOnly, false);
  assert.equal(state.offset, 0);
  assert.equal(state.expanded.size, 0);
});

test('PDF coverage avoids duplicate scroll messages and retries after a failed save', () => {
  const {EventTarget, Event} = globalThis;
  const source = readFileSync(new URL('../src/PdfViewer.jsx', import.meta.url), 'utf8');
  const start = source.lastIndexOf('  useEffect(', source.indexOf('window.incrementoReceiveCoverage ='));
  const end = source.indexOf('  useEffect(', source.indexOf('incremento_reader_coverage:'));
  assert.ok(start > 0 && end > start);
  const window = new EventTarget();
  const document = new EventTarget();
  const sent = [];
  const cleanups = [];
  window.innerHeight = 500;
  window.pycmd = msg => sent.push(msg);
  document.hidden = true;
  let now = 100;
  const scope = {
    Date: {now: () => now},
    window, document, page: 2, totalPages: 12, cardIdRef: {current: 7},
    containerRef: {current: {getBoundingClientRect: () => ({top: 0, bottom: 300})}},
    renderInfo: {page: 2, cardId: 7}, useEffect: fn => cleanups.push(fn()), setCoverage: () => {},
  };
  vm.runInNewContext(source.slice(start, end), scope);
  assert.equal(sent.length, 0);
  document.hidden = false;
  document.dispatchEvent(new Event('visibilitychange'));
  window.incrementoReceiveCoverage({viewed_percent: 8.33, marked_percent: 0});
  now += 10000;
  for (let i = 0; i < 600; i++) window.dispatchEvent(new Event('scroll'));
  assert.deepEqual(sent, ['incremento_reader_coverage:{"cardId":7,"position":0,"start":1,"end":2,"totalPages":12}']);
  window.incrementoReceiveCoverage({error: true});
  window.dispatchEvent(new Event('scroll'));
  assert.equal(sent.length, 2);
  now += 1100;
  window.dispatchEvent(new Event('scroll'));
  assert.equal(sent.length, 3);
  scope.cardIdRef.current = 8;
  document.dispatchEvent(new Event('visibilitychange'));
  assert.equal(sent.length, 3);
  cleanups.forEach(fn => fn());
  assert.equal(window.incrementoReceiveCoverage, undefined);
});
