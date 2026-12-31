import PdfToolbarEditor from './PdfToolbarEditor.jsx';
import {pdfReaderGroups} from './sharedPdfReader.mjs';
import {revealPdfExcerpt, capturePdfPassage} from './pdfExcerptReveal.mjs';
import {observeSearchText} from './pdfSearchObserver.mjs';
import {pageWindow} from './pagedRows.mjs';
import { createPdfSnapshotMode, encodePdfSnapshot, paintPdfSnapshotPreview } from './pdfSnapshot.mjs';
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import {buildPdfHighlightIndex, pdfDisplayHighlights} from './pdfHighlightIndex.mjs';
import {createPdfHighlightTooltip} from './pdfHighlightTooltip.mjs';
import PdfHighlightTooltip from './PdfHighlightTooltip.jsx';
import AnnotationNote from './AnnotationNote.jsx';
import { usePdfRender } from './usePdfRender.js';
import HighlightLayer, { isResizableTextHighlight } from './HighlightLayer.jsx';
import PdfSelectionLayer from './PdfSelectionLayer.jsx';
import PdfSnapshotPreview from './PdfSnapshotPreview.jsx';
import PdfSnapshotLayer, { PdfSnapshotButton } from './PdfSnapshotLayer.jsx';
import PdfLinkPreview from './PdfLinkPreview.jsx';
import PdfPageLinks, {usePdfPageLinks, PdfWritingMargin} from './PdfPageLinks.jsx';
import {observePdfToolbarHeight, pdfPageLinksViewport} from './pdfPageLinks.mjs';
import {pdfDestinationScrollRatio} from './pdfDestination.mjs';
import {DEFAULT_PDF_LINK_PREVIEW_ZOOM, normalizePdfLinkPreviewZoom, normalizePdfLinkPreviewSize} from './pdfLinkPreview.mjs';
import { normalizePdfHighlightRects, pdfHighlightAtClientPoint } from './pdfHighlightRects.mjs';
import { HL_COLORS, HL_SOLID, highlightSolidColor, normalizeHighlightColor } from './highlightColors.mjs';
import {ANNOTATION_STYLES, annotationStyle, withAnnotationStyle} from './annotationStyles.mjs';
import {hasAnnotationNote} from './annotationNote.mjs';
import { pushPdfLinkHistory, takePdfLinkHistory } from './pdfLinkHistory.mjs';
import { capturePdfFindStartPage, pdfFindReturnDelta } from './pdfFindHistory.mjs';
import { pdfAnchorScrollRatio } from './pdfAnchorLocation.mjs';
import { pdfImagePoint } from './pdfImagePoint.mjs';
import { pdfPageLocation } from './pdfPageLabels.mjs';
import { resolvePdfContentsLocation } from './pdfContents.mjs';
import { createReaderLanguage } from './i18n.mjs';
import { pdfFocusState, pdfFocusCommand } from './pdfFocus.mjs';
import { joinPdfTextParts, truncatePdfText } from './pdfCjkText.mjs';
import { selectionCleaned, selectionFormatted } from './pdfTextSelection.mjs';
import { stablePdfEndpointCaret } from './pdfSelection.mjs';
import {
  PDF_APPEARANCE_MODES,
  normalizePdfAppearanceMode,
  pdfPageAppearance,
} from './pdfAppearance.mjs';

const CONTROLS_HEIGHT = 250;
const COLLAPSED_CONTROLS_HEIGHT = 138;
const NO_HIGHLIGHTS = [];

const DEFAULT_LIMIT_STATUS = {
  enabled: false,
  daily_page_limit: 0,
  enforcement_mode: 'warning',
  enforcement_label: 'Warning',
  current_page: 1,
  baseline_page: 0,
  highest_page: 0,
  pages_used: 0,
  pages_remaining: 0,
  allowed_max_page: null,
  override_enabled: false,
  limit_reached: false,
  blocking_active: false,
  can_override: false,
};

const TOOLBAR_GROUP_STYLE = {
  display: 'grid',
  alignItems: 'center',
  gridTemplateColumns: '110px minmax(0, 1fr)',
  gap: 12,
  padding: '6px 8px',
  flexWrap: 'wrap',
  width: '100%',
  boxSizing: 'border-box',
  minWidth: 0,
  borderTop: '1px solid #39393e',
};

const TOOLBAR_LABEL_STYLE = {
  fontSize: 11,
  fontWeight: 600,
  color: '#a7a7af',
};

const TOOLBAR_STACK_STYLE = {
  display: 'flex',
  alignItems: 'center',
  flexWrap: 'wrap',
  gap: 8,
};

const TOOLBAR_SEPARATOR_STYLE = {
  width: 1,
  height: 24,
  alignSelf: 'center',
  background: '#454548',
};

const PDF_APPEARANCE_SELECT_STYLE = {
  colorScheme: 'dark',
  color: '#f4f4f5',
  backgroundColor: '#27272a',
  border: '1px solid rgba(180,180,180,0.46)',
  borderRadius: 8,
  padding: '0 8px',
};

const PDF_APPEARANCE_OPTION_STYLE = {
  color: '#f4f4f5',
  backgroundColor: '#27272a',
};

const CONTROL_GROUPS = [
  ['navigation', 'reader_navigation'],
  ['reading', 'reader_reading'],
  ['annotation', 'reader_annotation_capture'],
  ['review', 'reader_review_cards'],
];

const DEFAULT_CONTROL_VISIBILITY = {
  navigation: true,
  reading: true,
  annotation: true,
  review: true,
};

function isSelectionInside(sel, container) {
  if (!sel || !container || !sel.rangeCount) return false;
  for (let i = 0; i < sel.rangeCount; i += 1) {
    const node = sel.getRangeAt(i).commonAncestorContainer;
    if (!container.contains(node)) return false;
  }
  return true;
}

function findTextSpan(node, container) {
  let current = node;
  while (current && current !== container) {
    if (current.nodeType === Node.ELEMENT_NODE && current.tagName === 'SPAN') {
      return current;
    }
    current = current.parentNode;
  }
  return null;
}

function rectToPdfCoords(rect, layerRect, scale) {
  if (!rect || !layerRect || !scale) return null;
  const width = rect.width / scale;
  const height = rect.height / scale;
  if (width <= 0 || height <= 0) return null;
  return {
    x: (rect.left - layerRect.left) / scale,
    y: (rect.top - layerRect.top) / scale,
    w: width,
    h: height,
  };
}

function caretRangeAtClientPoint(doc, x, y) {
  if (!doc || !Number.isFinite(x) || !Number.isFinite(y)) return null;
  if (typeof doc.caretRangeFromPoint === 'function') {
    return doc.caretRangeFromPoint(x, y);
  }
  if (typeof doc.caretPositionFromPoint === 'function') {
    const position = doc.caretPositionFromPoint(x, y);
    if (position?.offsetNode) {
      const range = doc.createRange();
      range.setStart(position.offsetNode, position.offset);
      range.collapse(true);
      return range;
    }
  }
  return null;
}

function textRangeForPdfHighlight(highlight, textLayer, scale) {
  const rects = normalizePdfHighlightRects(highlight?.rects);
  const doc = textLayer?.ownerDocument;
  if (!doc || !rects.length || !Number.isFinite(scale) || scale <= 0) return null;
  const layerRect = textLayer.getBoundingClientRect();
  const first = rects[0];
  const last = rects[rects.length - 1];
  const start = caretRangeAtClientPoint(
    doc,
    layerRect.left + (first.x * scale) + 1,
    layerRect.top + ((first.y + first.h / 2) * scale),
  );
  const end = caretRangeAtClientPoint(
    doc,
    layerRect.left + ((last.x + last.w) * scale) - 1,
    layerRect.top + ((last.y + last.h / 2) * scale),
  );
  if (!start?.startContainer || !end?.startContainer) return null;
  if (!textLayer.contains(start.startContainer) || !textLayer.contains(end.startContainer)) return null;
  try {
    const range = doc.createRange();
    range.setStart(start.startContainer, start.startOffset);
    range.setEnd(end.startContainer, end.startOffset);
    return range.collapsed ? null : range;
  } catch (_error) {
    return null;
  }
}

function resizedPdfHighlight(highlight, range, textLayer, scale) {
  if (!highlight || !range || !textLayer || !Number.isFinite(scale) || scale <= 0) return null;
  const layerRect = textLayer.getBoundingClientRect();
  const rects = normalizePdfHighlightRects(Array.from(range.getClientRects())
    .map((rect) => rectToPdfCoords(rect, layerRect, scale))
    .filter(Boolean));
  const text = selectionCleaned({ rangeCount: 1, getRangeAt: () => range }, textLayer);
  if (!rects.length || !text) return null;
  const next = { ...highlight, text, rects };
  if (highlight.pdf_annotation && typeof highlight.pdf_annotation === 'object') {
    next.pdf_annotation = { ...highlight.pdf_annotation };
    // Resizing changes the PDF geometry. Preserve the stable annotation name and
    // appearance, but let the sync layer rebuild its quads and native xref.
    delete next.pdf_annotation.quads;
    delete next.pdf_annotation.xref;
  }
  return next;
}

function makeClientHighlightId(prefix = 'hl') {
  return `${prefix}-${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`;
}

function escapeHtml(text) {
  return String(text || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function findBestVisibleTextSpan(textLayer) {
  if (!textLayer) return null;
  const spans = Array.from(textLayer.querySelectorAll('span')).filter((span) => /\S/.test(span.textContent || ''));
  if (!spans.length) return null;

  const viewportMid = window.innerHeight / 2;
  let best = null;
  let bestDistance = Infinity;
  for (const span of spans) {
    const rect = span.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) continue;
    if (rect.bottom < 0 || rect.top > window.innerHeight) continue;
    const spanMid = rect.top + (rect.height / 2);
    const distance = Math.abs(spanMid - viewportMid);
    if (distance < bestDistance) {
      best = span;
      bestDistance = distance;
    }
  }
  return best || spans[0];
}

function firstHighlightRect(highlight) {
  const rects = Array.isArray(highlight?.rects) ? highlight.rects : [];
  const first = rects[0] || {};
  return {
    x: Number(first.x ?? Number.MAX_SAFE_INTEGER),
    y: Number(first.y ?? Number.MAX_SAFE_INTEGER),
  };
}

function compareHighlights(a, b) {
  const pageDiff = Number(a?.page || 0) - Number(b?.page || 0);
  if (pageDiff !== 0) return pageDiff;
  const aRect = firstHighlightRect(a);
  const bRect = firstHighlightRect(b);
  if (aRect.y !== bRect.y) return aRect.y - bRect.y;
  if (aRect.x !== bRect.x) return aRect.x - bRect.x;
  return String(a?.id || '').localeCompare(String(b?.id || ''));
}

function clearSearchHitStyles(textLayer) {
  if (!textLayer) return;
  textLayer.querySelectorAll('span').forEach((span) => {
    if (span.dataset.incSearchHit === '1') {
      if (typeof span.dataset.incSearchOriginalText === 'string') {
        // PDF.js may replace this text between render passes.
        if (span.textContent === span.dataset.incSearchOriginalText) {
          span.textContent = span.dataset.incSearchOriginalText;
        }
        delete span.dataset.incSearchOriginalText;
      }
      span.dataset.incSearchHit = '0';
      delete span.dataset.incSearchQuery;
    }
  });
}

function buildSearchHighlightRegex(query) {
  const phrase = String(query || '').trim();
  if (!phrase) return null;
  const parts = [phrase, ...phrase.split(/\s+/).filter((token) => token.length >= 2)]
    .map((part) => part.trim())
    .filter(Boolean)
    .sort((a, b) => b.length - a.length);
  const unique = Array.from(new Set(parts.map((part) => part.toLowerCase())))
    .map((lowered) => parts.find((part) => part.toLowerCase() === lowered))
    .filter(Boolean);
  if (!unique.length) return null;
  const pattern = unique
    .map((part) => part.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
    .join('|');
  return new RegExp(`(${pattern})`, 'gi');
}

function highlightSpanText(span, regex) {
  if (!span || !regex) return false;
  const originalText = String(span.textContent || '');
  if (!originalText) return false;

  regex.lastIndex = 0;
  if (!regex.test(originalText)) {
    if (span.textContent !== originalText) span.textContent = originalText;
    delete span.dataset.incSearchOriginalText;
    return false;
  }
  regex.lastIndex = 0;

  span.dataset.incSearchOriginalText = originalText;
  span.innerHTML = escapeHtml(originalText).replace(
    regex,
    '<span data-inc-search-fragment="1" style="background: rgba(59, 130, 246, 0.28); outline: 1px solid rgba(37, 99, 235, 0.9); border-radius: 2px;">$1</span>',
  );
  return true;
}

function applySearchHitStyles(textLayer, query) {
  if (!textLayer) return null;

  const q = String(query || '').trim().toLowerCase();
  if (!q) { clearSearchHitStyles(textLayer); return null; }

  const spans = Array.from(textLayer.querySelectorAll('span')).filter(
    (span) => span.dataset.incSearchFragment !== '1',
  );
  const regex = buildSearchHighlightRegex(query);
  let firstHit = null;
  for (const span of spans) {
    if (span.dataset.incSearchQuery === q
      && span.textContent === span.dataset.incSearchOriginalText) {
      if (!firstHit) firstHit = span;
      continue;
    }
    const hit = highlightSpanText(span, regex);
    if (!hit) { span.dataset.incSearchHit = '0'; delete span.dataset.incSearchQuery; continue; }
    span.dataset.incSearchHit = '1';
    span.dataset.incSearchQuery = q;
    if (!firstHit) firstHit = span;
  }
  return firstHit;
}

function clampScrollRatio(value) {
  const ratio = Number(value);
  if (!Number.isFinite(ratio)) return 0;
  return Math.max(0, Math.min(ratio, 1));
}

function getPdfViewportMetrics(wrapper) {
  if (!wrapper) return null;
  const rect = wrapper.getBoundingClientRect();
  const pageHeight = Math.max(0, wrapper.offsetHeight || rect.height || 0);
  const configuredControlsHeight = Number.parseInt(
    window.getComputedStyle(document.documentElement).getPropertyValue('--pdf-controls-height'),
    10,
  );
  const controlsHeight = Number.isFinite(configuredControlsHeight)
    ? configuredControlsHeight
    : CONTROLS_HEIGHT;
  return pdfPageLinksViewport({scrollY: window.scrollY, wrapperTop: rect.top, pageHeight,
    windowHeight: window.innerHeight, controlsHeight});
}

export default function PdfViewer({readingOnly = false, referenceControls = null} = {}) {
  const [language, setLanguage] = useState(() => createReaderLanguage('en'));
  const [buttonHints, setButtonHints] = useState(() => window._incPdfButtonHints);
  const buttonHint = (action, fallback) => buttonHints ? buttonHints[action] : fallback;
  useEffect(() => {
    window.incrementoSetPdfButtonHints = hints => {
      window._incPdfButtonHints = hints;
      window._incButtonHoverHelpEnabled = Object.keys(hints).length > 0;
      setButtonHints(hints);
    };
    setButtonHints(window._incPdfButtonHints);
    return () => { delete window.incrementoSetPdfButtonHints; };
  }, []);
  const [pageLinksDocument, setPageLinksDocument] = useState({cardId: 0, generation: 0});
  const { tr, plural } = language;
  // ── Rendering pipeline (text layer, canvases, zoom, navigation) ────────────
  const {
    page, totalPages, pageLabels, zoom, error, renderInfo, readPage, linkAnnotations, contents, contentsReady,
    canvasARef, canvasBRef, containerRef, textLayerRef,
    pdfDocRef, busyRef, activeCvsRef, cardIdRef, pageRef, lastScaleRef,
    startViewer, refreshViewer, nav: rawNav, adjustZoom, setZoomPercent, fitWidth,
    setReadProgress: rawSetReadProgress, renderSnapshot,
  } = usePdfRender();
  const sourceSelection = useRef(null);
  const sourceSelectionKey = `${pageLinksDocument.cardId}:${pageLinksDocument.generation}:${page}`;
  const captureSourcePassage = () => {
    const passage = capturePdfPassage(containerRef.current, textLayerRef.current);
    if (passage.quote) sourceSelection.current = {key: sourceSelectionKey, passage};
    return sourceSelection.current?.key === sourceSelectionKey ? sourceSelection.current.passage : passage;
  };
  useEffect(() => {
    const remember = () => {
      const passage = capturePdfPassage(containerRef.current, textLayerRef.current);
      if (passage.quote) sourceSelection.current = {key: sourceSelectionKey, passage};
    };
    const clear = event => {
      if (containerRef.current?.contains(event.target)) sourceSelection.current = null;
    };
    document.addEventListener('selectionchange', remember);
    document.addEventListener('pointerdown', clear, true);
    return () => {document.removeEventListener('selectionchange', remember); document.removeEventListener('pointerdown', clear, true);};
  }, [sourceSelectionKey, containerRef, textLayerRef]);
  const pageLinksState = usePdfPageLinks({cardId: pageLinksDocument.cardId, page,
    generation: pageLinksDocument.generation,
    captureSource: captureSourcePassage,
    enabled: !!pdfDocRef.current && !error && renderInfo.cardId === pageLinksDocument.cardId && renderInfo.page === page,
    onCommand: message => {
      const metrics = getPdfViewportMetrics(containerRef.current);
      const point = metrics?.pageHeight > 0 ? clampScrollRatio((window.scrollY - metrics.pageTop) / metrics.pageHeight) : null;
      window.pycmd?.('incremento_pdf_page_links:' + JSON.stringify({...message, page_y: point,
        passage: message.passage || captureSourcePassage()}));
    }});
  const pageLocationText = error && !totalPages ? tr('reader_pdf_page') : pdfPageLocation(page, totalPages, pageLabels, tr);
  const zoomPercent = String(Number((zoom * 100).toFixed(2)));
  const zoomInput = <span className="reader-control-cluster" style={{gap: 2}}>
    <input key={zoomPercent} type="text" inputMode="decimal" aria-label={tr('reader_zoom')}
      defaultValue={zoomPercent} disabled={!totalPages} maxLength={7} style={{width: 48, minWidth: 0, textAlign: 'right'}}
      onFocus={event => event.currentTarget.select()}
      onBlur={event => {
        setZoomPercent(event.currentTarget.value);
        event.currentTarget.value = zoomPercent;
      }}
      onKeyDown={event => {
        if (event.key !== 'Enter' && event.key !== 'Escape') return;
        event.preventDefault();
        if (event.key === 'Escape') event.currentTarget.value = zoomPercent;
        event.currentTarget.blur();
      }} />%
  </span>;
  const pageLocationTitle = tr('reader_page_jump') + '\n' + tr(
    pageLabels?.[page - 1] ? 'reader_page_numbering_hint' : 'reader_printed_page_unavailable',
  );

  // ── Highlight state ────────────────────────────────────────────────────────
  const [highlights, setVisibleHighlights] = useState([]);
  const [nativeHighlightsVisible, setNativeHighlightsVisible] = useState(false);
  const pendingDocumentHighlights = useRef(null);
  const setHighlights = useCallback(update => {
    const pending = pendingDocumentHighlights.current;
    if (pending) {
      pending.highlights = typeof update === 'function' ? update(pending.highlights) : update;
      if (!pending.preserveView) return;
    }
    setVisibleHighlights(update);
  }, []);
  const stageDocumentHighlights = useCallback((items, nativeVisible, preserveView = false) => {
    const pending = {highlights: Array.isArray(items) ? items.slice().sort(compareHighlights) : [],
      nativeVisible: nativeVisible === true, preserveView};
    pendingDocumentHighlights.current = pending;
    return () => {
      if (pendingDocumentHighlights.current !== pending) return;
      pendingDocumentHighlights.current = null;
      setVisibleHighlights(pending.highlights);
      setNativeHighlightsVisible(pending.nativeVisible);
    };
  }, []);
  const [showHighlightControls, setShowHighlightControls] = useState(true);
  const [showHighlightDeleteButtons, setShowHighlightDeleteButtons] = useState(true);
  const [hlColor,       setHlColor]       = useState('yellow');
  const hlColorRef = useRef('yellow');
  const [defaultHighlightColor, setDefaultHighlightColor] = useState('yellow');
  const defaultHighlightColorRef = useRef('yellow');
  const applyDefaultHighlightColor = useCallback(value => {
    const color = normalizeHighlightColor(value) || 'yellow';
    defaultHighlightColorRef.current = color;
    setDefaultHighlightColor(color);
    hlColorRef.current = color;
    setHlColor(color);
  }, []);
  const [autoHighlight, setAutoHighlight] = useState(false);
  const [markStyle, setMarkStyle] = useState('highlight');
  const markStyleRef = useRef('highlight');
  const [resizingHighlightId, setResizingHighlightId] = useState(null);
  const [highlightColorPopover, setHighlightColorPopover] = useState(null);
  const highlightColorPopoverRef = useRef(null);
  const hoveredHighlightActionRef = useRef(null);
  const hoveredHighlightPointRef = useRef(null);
  const resizeHighlightRef = useRef(null);
  const highlightRangeCacheRef = useRef(new Map());
  const scrollToTopOnPageChangeRef = useRef(true);
  const pendingHighlightSelectionRef = useRef(null);
  const autoHighlightRef = useRef(false);
  const applyAutoHighlightSetting = useCallback((value) => {
    const enabled = !!value;
    autoHighlightRef.current = enabled;
    setAutoHighlight(enabled);
  }, []);
  const applyScrollToTopOnPageChangeSetting = useCallback((value) => {
    scrollToTopOnPageChangeRef.current = !!value;
  }, []);

  // ── Snapshot state ─────────────────────────────────────────────────────────
  const [snapshotMode] = useState(createPdfSnapshotMode);
  const snapPreviewRef = useRef(null);
  const snapStartRef = useRef(null);

  // ── Page card panel state ──────────────────────────────────────────────────
  const [pageCards,     setPageCards]     = useState([]);
  const [showHighlightsPanel, setShowHighlightsPanel] = useState(false);
  const [highlightPanelOffset, setHighlightPanelOffset] = useState(0);
  const [bookmarks, setBookmarks] = useState([]);
  const [showBookmarksPanel, setShowBookmarksPanel] = useState(false);
  const [findOpen, setFindOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchHits, setSearchHits] = useState([]);
  const [activeSearchHitIndex, setActiveSearchHitIndex] = useState(-1);
  const [searchPending, setSearchPending] = useState(false);
  const searchQueryRef = useRef('');
  const [findStartPage, setFindStartPage] = useState(null);
  const [readAnchor, setReadAnchor] = useState(null);
  const [limitStatus, setLimitStatus] = useState(DEFAULT_LIMIT_STATUS);
  const [limitNotice, setLimitNotice] = useState(null);
  const [highlightTooltip] = useState(() => createPdfHighlightTooltip({
    schedule: run => window.requestAnimationFrame(run), cancel: id => window.cancelAnimationFrame(id),
  }));
  useEffect(() => () => highlightTooltip.hide(), [highlightTooltip]);
  const [highlightsScope, setHighlightsScope] = useState('all');
  const [highlightsNotesOnly, setHighlightsNotesOnly] = useState(false);
  const [focusedHighlightId, setFocusedHighlightId] = useState(null);
  const [activeHighlightId, setActiveHighlightId] = useState(null);
  const [highlightJumpNonce, setHighlightJumpNonce] = useState(0);
  const [pageJumpEditing, setPageJumpEditing] = useState(false);
  const [pageJumpValue, setPageJumpValue] = useState('');
  const pendingHighlightScrollRef = useRef(null);
  const pendingExcerptJumpRef = useRef('');
  const [excerptCue, setExcerptCue] = useState(null);
  const pendingReadAnchorScrollRef = useRef(false);
  const pendingPageTopScrollRef = useRef(false);
  const pendingResumeScrollRef = useRef(null);
  const pendingContentsFractionRef = useRef(null);
  const pendingDestinationPointRef = useRef(null);
  const contentsGenerationRef = useRef(0);
  const pendingResumePageRef = useRef(null);
  const suppressScrollPersistUntilRef = useRef(0);
  const restoredScrollYRef = useRef(null);
  const lastReadingPositionRef = useRef(null);
  const lastReadAnchorSpanRef = useRef(null);
  const pageJumpInputRef = useRef(null);
  const findInputRef = useRef(null);
  const suppressSearchSyncRef = useRef(false);
  const [toolbarEdit, setToolbarEdit] = useState(null);
  const [savedCollapsed, setControlsCollapsed] = useState(() => (
    typeof window._incPdfPending?.controlsCollapsed === 'boolean'
      ? window._incPdfPending.controlsCollapsed
      : true
  ));
  const controlsCollapsed = !toolbarEdit && savedCollapsed;
  const [compactPanel, setCompactPanel] = useState(null);
  const applyControlsCollapsed = useCallback(collapsed => {
    setControlsCollapsed(collapsed);
    setCompactPanel(null);
    const cardId = Number(cardIdRef.current || 0);
    if (cardId > 0) window.pycmd('incremento_pdf_controls:' + JSON.stringify({cardId, collapsed}));
  }, [cardIdRef]);
  const [savedPdfFocusState, setPdfFocusState] = useState(null);
  const focusState = pdfFocusState(savedPdfFocusState, pageLinksDocument.cardId);
  const focusButton = readingOnly ? null : (
    <button
      type="button"
      aria-pressed={focusState.enabled}
      disabled={!focusState.available}
      title={tr('reader_pdf_focus_mode_hint')}
      onClick={() => {
        const command = pdfFocusCommand(savedPdfFocusState, cardIdRef.current);
        if (command) window.pycmd(command);
      }}
      style={{
        border: focusState.enabled ? '1px solid rgba(96,165,250,0.78)' : '1px solid rgba(180,180,180,0.35)',
        background: focusState.enabled ? 'rgba(59,130,246,0.20)' : 'rgba(255,255,255,0.04)',
        color: focusState.enabled ? 'rgb(147,197,253)' : 'inherit',
        fontWeight: focusState.enabled ? 700 : 400,
        ...(controlsCollapsed ? {} : {padding: '2px 9px', fontSize: 11}),
      }}
    >
      {tr('reader_pdf_focus_mode')}
    </button>
  );
  const controlsRef = useRef(null);
  const [measuredControlsHeight, setMeasuredControlsHeight] = useState(0);
  const [toolbar, setToolbar] = useState(() => window._incPdfPending?.toolbar);
  const [controlVisibility, setControlVisibility] = useState(DEFAULT_CONTROL_VISIBILITY);
  const [clickableLinks, setClickableLinks] = useState(false);
  const [linkPreviewZoom, setLinkPreviewZoom] = useState(DEFAULT_PDF_LINK_PREVIEW_ZOOM);
  const [linkPreviewSize, setLinkPreviewSize] = useState(null);
  const applyLinkPreviewSize = useCallback((value) => {
    const size = normalizePdfLinkPreviewSize(value);
    if (!size) return;
    setLinkPreviewSize(size);
    const cardId = Number(cardIdRef.current || 0);
    if (cardId > 0) window.pycmd('incremento_pdf_link_preview_size:' + JSON.stringify({cardId, size}));
  }, []);
  const applyLinkPreviewZoom = useCallback((value) => {
    const zoom = normalizePdfLinkPreviewZoom(value);
    setLinkPreviewZoom(zoom);
    const cardId = Number(cardIdRef.current || 0);
    if (cardId > 0) window.pycmd('incremento_pdf_link_preview_zoom:' + JSON.stringify({cardId, zoom}));
  }, [cardIdRef]);
  const [linkBackHistory, setLinkBackHistory] = useState([]);
  const [documentBackAvailable, setDocumentBackAvailable] = useState(false);
  const [queueNext, setQueueNext] = useState(null);
  const [coverage, setCoverage] = useState(null);
  const [passageUnavailable, setPassageUnavailable] = useState(false);
  useEffect(() => {
    // Coverage is page-based. Ignore same-page scroll events after the first
    // visible report, but allow retries if the bridge wasn't ready or failed.
    let retryAfter = 0;
    window.incrementoReceiveCoverage = value => {
      if (value?.error) retryAfter = 0;
      else if (retryAfter) retryAfter = Infinity;
      setCoverage(previous => previous && value && previous.error === value.error &&
        previous.viewed_percent === value.viewed_percent && previous.marked_percent === value.marked_percent
        ? previous : value);
    };
    const report = event => {
      if (event?.type === 'visibilitychange') retryAfter = 0;
      if (Date.now() < retryAfter || !window.pycmd) return;
      const bounds = containerRef.current?.getBoundingClientRect();
      if (document.hidden || !bounds || bounds.bottom <= 0 || bounds.top >= window.innerHeight
          || renderInfo.page !== page || renderInfo.cardId !== cardIdRef.current || !totalPages) return;
      retryAfter = Date.now() + 1000;
      window.pycmd('incremento_reader_coverage:' + JSON.stringify({cardId: cardIdRef.current,
        position: 0, start: page - 1, end: page, totalPages}));
    };
    report();
    document.addEventListener('visibilitychange', report);
    window.addEventListener('scroll', report, {passive: true});
    return () => {
      delete window.incrementoReceiveCoverage;
      document.removeEventListener('visibilitychange', report);
      window.removeEventListener('scroll', report);
    };
  }, [page, totalPages, renderInfo, cardIdRef, containerRef]);
  useEffect(() => {
    window.incrementoSetDocumentBackAvailable = value => setDocumentBackAvailable(value === true);
    setDocumentBackAvailable(window._incDocumentBackAvailable === true);
    return () => {delete window.incrementoSetDocumentBackAvailable;};
  }, []);
  useEffect(() => {
    if (readingOnly) return;
    window.incrementoSetPdfReadingQueueNext = setQueueNext;
    setQueueNext(window._incPdfReadingQueueNext ?? null);
    return () => {delete window.incrementoSetPdfReadingQueueNext;};
  }, [readingOnly]);
  const [linkBackScrollNonce, setLinkBackScrollNonce] = useState(0);
  const [appearanceMode, setAppearanceMode] = useState('original');
  const pageAppearance = pdfPageAppearance(appearanceMode);
  const applyAppearanceMode = useCallback((value) => {
    const mode = normalizePdfAppearanceMode(value);
    setAppearanceMode(mode);
    const cardId = Number(cardIdRef.current || 0);
    if (cardId > 0) {
      window.pycmd('incremento_pdf_appearance:' + JSON.stringify({ cardId, mode }));
    }
  }, [cardIdRef]);

  const visibleControlsHeight = measuredControlsHeight || (controlsCollapsed ? COLLAPSED_CONTROLS_HEIGHT : CONTROLS_HEIGHT);
  useEffect(() => observePdfToolbarHeight(controlsRef.current, setMeasuredControlsHeight, window.ResizeObserver), []);
  useEffect(() => {
    document.documentElement.style.setProperty('--pdf-controls-height', `${visibleControlsHeight}px`);
    return () => document.documentElement.style.removeProperty('--pdf-controls-height');
  }, [visibleControlsHeight]);

  const clearPendingResumeScroll = useCallback(() => {
    pendingResumeScrollRef.current = null;
    pendingResumePageRef.current = null;
    pendingContentsFractionRef.current = null;
    pendingDestinationPointRef.current = null;
  }, []);

  const openFind = useCallback(() => {
    setControlVisibility(current => ({...current, reading: true}));
    setToolbarEdit(null);
    setFindOpen(true);
    window.setTimeout(() => {
      if (findInputRef.current) {
        findInputRef.current.focus();
        findInputRef.current.select();
      }
    }, 0);
  }, []);

  const suppressScrollPersistence = useCallback((ms = 500) => {
    suppressScrollPersistUntilRef.current = Date.now() + Math.max(0, Number(ms) || 0);
  }, []);
  const restorePdfScroll = useCallback(top => {
    window.scrollTo({ top: Math.max(0, top), left: window.scrollX, behavior: 'instant' });
    // Ignore the scroll event from restoring this coordinate, while allowing
    // the first manual scroll immediately after the page appears.
    restoredScrollYRef.current = window.scrollY;
    suppressScrollPersistUntilRef.current = 0;
  }, []);

  // ── Highlights for the current page ───────────────────────────────────────
  const highlightIndex = useMemo(() => buildPdfHighlightIndex(highlights, compareHighlights), [highlights]);
  const pageHighlights = highlightIndex.byPage.get(page) || NO_HIGHLIGHTS;
  const clearHoveredHighlight = useCallback(() => {
    hoveredHighlightActionRef.current?.removeAttribute('data-highlight-hovered');
    hoveredHighlightActionRef.current = null;
  }, []);
  const hoverHighlightAtClientPoint = useCallback(event => {
    hoveredHighlightPointRef.current = {clientX: event.clientX, clientY: event.clientY, buttons: event.buttons || 0};
    const wrapper = containerRef.current;
    if (!showHighlightControls || !wrapper || snapshotMode.getSnapshot()) {
      clearHoveredHighlight();
      highlightTooltip.hide();
      return;
    }
    if (event.buttons) {
      clearHoveredHighlight();
      highlightTooltip.hide();
      return;
    }
    const actions = event.target?.closest?.('.incremento-pdf-highlight-actions');
    if (actions && actions === hoveredHighlightActionRef.current) return;
    const highlight = pdfHighlightAtClientPoint(pdfDisplayHighlights(pageHighlights), renderInfo,
      wrapper.getBoundingClientRect(), event.clientX, event.clientY, {normalizedRects: true});
    if (hasAnnotationNote(highlight)) {
      if (highlightTooltip.getSnapshot()?.id === String(highlight.id ?? '')) {
        highlightTooltip.cancelHide();
        highlightTooltip.move(event);
      } else {
        highlightTooltip.show(highlight, event);
      }
    } else if (highlightTooltip.getSnapshot()) {
      highlightTooltip.scheduleHide();
    }
    const id = highlight && highlight.color !== 'snapshot' ? String(highlight.id ?? '') : null;
    if (id !== null && hoveredHighlightActionRef.current?.dataset.highlightId === id) return;
    clearHoveredHighlight();
    if (id === null) return;
    const target = Array.from(wrapper.querySelectorAll('.incremento-pdf-highlight-actions'))
      .find(node => node.dataset.highlightId === id);
    // Pointer movement updates only the action cluster, not the full reader.
    target?.setAttribute('data-highlight-hovered', 'true');
    hoveredHighlightActionRef.current = target || null;
  }, [clearHoveredHighlight, containerRef, highlightTooltip, pageHighlights, renderInfo, showHighlightControls, snapshotMode]);
  const leaveHighlightHover = useCallback(() => {
    hoveredHighlightPointRef.current = null;
    clearHoveredHighlight();
    highlightTooltip.scheduleHide();
  }, [clearHoveredHighlight, highlightTooltip]);
  useEffect(() => {
    clearHoveredHighlight();
    if (hoveredHighlightPointRef.current) hoverHighlightAtClientPoint(hoveredHighlightPointRef.current);
    return () => {clearHoveredHighlight(); highlightTooltip.hide();};
  }, [clearHoveredHighlight, highlightTooltip, hoverHighlightAtClientPoint]);
  const minViewerWidth = renderInfo?.pageWidth ? Math.ceil(renderInfo.pageWidth) : 0;
  const showReadMarker = (
    readAnchor
    && readPage > 0
    && page === readPage
    && Number(readAnchor.page || 0) === page
  );
  const readMarkerRect = (
    showReadMarker
    && Number.isFinite(Number(readAnchor.x))
    && Number.isFinite(Number(readAnchor.y))
    && Number.isFinite(Number(readAnchor.w))
    && Number.isFinite(Number(readAnchor.h))
  )
    ? {
        x: Number(readAnchor.x || 0),
        y: Number(readAnchor.y || 0),
        w: Number(readAnchor.w || 0),
        h: Number(readAnchor.h || 0),
      }
    : null;
  const progressPct = (totalPages > 0 && readPage > 0)
    ? Math.max(0, Math.min(100, Math.round((readPage / totalPages) * 100)))
    : 0;
  const progressSegments = 10;
  const filledSegments = Math.round((progressPct / 100) * progressSegments);
  const sortedHighlights = highlightIndex.sorted;
  const scopedHighlightsForPanel = highlightsScope === 'page'
    ? (highlightIndex.sortedByPage.get(page) || NO_HIGHLIGHTS)
    : sortedHighlights;
  const highlightsForPanel = useMemo(() => highlightsNotesOnly
    ? scopedHighlightsForPanel.filter(hasAnnotationNote)
    : scopedHighlightsForPanel, [scopedHighlightsForPanel, highlightsNotesOnly]);
  const missingCardHighlightCount = highlightIndex.missingCards;
  const highlightPanelPage = pageWindow(highlightsForPanel.length, highlightPanelOffset);
  const highlightOpener = useRef(null);
  const closeHighlightsButton = useRef(null);
  const highlightList = useRef(null);
  const [confirmDeleteId, setConfirmDeleteId] = useState(null);
  const [expandedExcerpts, setExpandedExcerpts] = useState(new Set());
  const currentHighlightIndex = useMemo(() => !activeHighlightId ? -1 :
    highlightsForPanel.findIndex(hl => String(hl.id) === String(activeHighlightId)),
  [activeHighlightId, highlightsForPanel]);
  const scopePage = highlightsScope === 'page' ? page : null;
  useLayoutEffect(() => {
    setHighlightPanelOffset(0);
    setExpandedExcerpts(new Set());
  }, [scopePage, highlightsScope, highlightsNotesOnly]);
  useLayoutEffect(() => {
    setConfirmDeleteId(null);
    if (highlightList.current) highlightList.current.scrollTop = 0;
  }, [showHighlightsPanel, highlightPanelPage.start, scopePage, highlightsScope, highlightsNotesOnly]);
  useLayoutEffect(() => {
    highlightList.current?.querySelector('[aria-current="true"]')?.scrollIntoView({block: 'nearest'});
  }, [showHighlightsPanel, highlightJumpNonce, highlightPanelPage.start]);
  const closeHighlightPanel = useCallback(() => {
    setShowHighlightsPanel(false);
    highlightOpener.current?.focus({preventScroll: true});
  }, []);
  const limitEnabled = !!limitStatus?.enabled;
  const limitMode = String(limitStatus?.enforcement_mode || 'warning');
  const limitUsed = Number(limitStatus?.pages_used || 0);
  const limitTotal = Number(limitStatus?.daily_page_limit || 0);
  const limitRemaining = Number(limitStatus?.pages_remaining || 0);
  const allowedMaxPage = limitStatus?.allowed_max_page == null ? null : Number(limitStatus.allowed_max_page);
  const limitReached = !!limitStatus?.limit_reached;
  const overrideEnabled = !!limitStatus?.override_enabled;
  const previewMaxPage = limitEnabled && limitMode !== 'warning' && !overrideEnabled && allowedMaxPage != null
          ? Math.max(page, allowedMaxPage) : null;
  const hasPdfCard = Number(cardIdRef.current || 0) > 0;

  const clearLimitNotice = useCallback(() => setLimitNotice(null), []);

  const refreshBookmarks = useCallback(() => {
    if (!cardIdRef.current) return;
    window.pycmd(`incremento_pdf_bookmark_list:${cardIdRef.current}`);
  }, [cardIdRef]);

  const addBookmark = useCallback(() => {
    if (!cardIdRef.current) return;
    window.pycmd('incremento_pdf_bookmark_add:' + JSON.stringify({
      cardId: cardIdRef.current,
      page: pageRef.current,
    }));
    setShowBookmarksPanel(true);
  }, [cardIdRef, pageRef]);

  const deleteBookmark = useCallback((id) => {
    if (!cardIdRef.current || !id) return;
    window.pycmd('incremento_pdf_bookmark_delete:' + JSON.stringify({
      cardId: cardIdRef.current,
      id,
    }));
  }, [cardIdRef]);

  const hideHighlightNote = highlightTooltip.hide;

  const describeLimitReached = useCallback(() => {
    const prefix = limitTotal > 0
      ? tr('reader_limit_reached_pages', { used: Math.max(limitUsed, limitTotal), total: limitTotal })
      : tr('reader_limit_reached_pdf');
    if (limitMode === 'hard_stop') {
      return tr('reader_limit_reached_hard', { prefix });
    }
    return tr('reader_limit_reached_soft', { prefix });
  }, [limitMode, limitTotal, limitUsed, tr]);

  const canMoveToPage = useCallback((targetPage) => {
    if (!limitEnabled || targetPage <= pageRef.current) {
      return true;
    }
    if (overrideEnabled || allowedMaxPage == null) {
      return true;
    }
    if (targetPage <= allowedMaxPage) {
      return true;
    }
    if (limitMode === 'warning') {
      setLimitNotice({
        kind: 'warning',
        text: tr('reader_moving_past_limit', { count: limitTotal }),
      });
      return true;
    }
    setLimitNotice({
      kind: limitMode === 'soft_lock' ? 'soft_lock' : 'hard_stop',
      text: describeLimitReached(),
    });
    return false;
  }, [allowedMaxPage, describeLimitReached, limitEnabled, limitMode, limitTotal, overrideEnabled, pageRef, tr]);

  const canMarkReadAtPage = useCallback((targetPage) => {
    if (!limitEnabled) {
      return true;
    }
    if (overrideEnabled || allowedMaxPage == null || targetPage <= allowedMaxPage) {
      return true;
    }
    if (limitMode === 'warning') {
      setLimitNotice({
        kind: 'warning',
        text: tr('reader_read_past_limit', { count: limitTotal }),
      });
      return true;
    }
    setLimitNotice({
      kind: limitMode === 'soft_lock' ? 'soft_lock' : 'hard_stop',
      text: describeLimitReached(),
    });
    return false;
  }, [allowedMaxPage, describeLimitReached, limitEnabled, limitMode, limitTotal, overrideEnabled, tr]);

  const buildReadAnchor = useCallback(() => {
    const tl = textLayerRef.current;
    const scale = Number(lastScaleRef.current || 0);
    if (!tl || !scale) return null;

    const tlRect = tl.getBoundingClientRect();
    const selection = window.getSelection();
    if (selection && !selection.isCollapsed && selection.rangeCount && isSelectionInside(selection, tl)) {
      const range = selection.getRangeAt(0);
      const rects = Array.from(range.getClientRects()).filter((rect) => rect.width > 0 && rect.height > 0);
      const targetRect = rects.length ? rects[rects.length - 1] : null;
      const coords = rectToPdfCoords(targetRect, tlRect, scale);
      if (coords) {
        return {
          page: pageRef.current,
          ...coords,
          text: truncatePdfText(selectionCleaned(selection, tl), 240),
        };
      }
    }

    let span = lastReadAnchorSpanRef.current;
    if (!span || !tl.contains(span)) {
      span = findBestVisibleTextSpan(tl);
    }
    if (!span) return null;

    const coords = rectToPdfCoords(span.getBoundingClientRect(), tlRect, scale);
    if (!coords) return null;
    return {
      page: pageRef.current,
      ...coords,
      text: truncatePdfText(String(span.textContent || '').trim(), 240),
    };
  }, [lastScaleRef, pageRef, textLayerRef]);

  const requestLimitOverride = useCallback(() => {
    if (!cardIdRef.current) return;
    window.pycmd(`incremento_pdf_limit_override:${cardIdRef.current}`);
  }, [cardIdRef]);

  useEffect(() => {
    if (!limitEnabled) {
      setLimitNotice(null);
      return;
    }
    if (overrideEnabled && limitReached) {
      setLimitNotice({
        kind: 'info',
        text: tr('reader_override_notice'),
      });
      return;
    }
    if (!limitReached && limitNotice?.kind !== 'warning') {
      setLimitNotice(null);
    }
  }, [limitEnabled, limitNotice?.kind, limitReached, overrideEnabled, tr]);

  useLayoutEffect(() => {
    const pendingId = pendingHighlightScrollRef.current;
    const wrapper = containerRef.current;
    if (!wrapper || renderInfo.cardId !== cardIdRef.current
        || renderInfo.page !== page || page !== pageRef.current) return;

    const scrollToPdfRect = (rect, leftBias = 0.25, topPad = 24) => {
      if (!rect) return false;
      const wrapperRect = wrapper.getBoundingClientRect();
      const scale = renderInfo?.scale || 1;
      const tlLeft = renderInfo?.tlLeft || 0;
      const pageTop = getPdfViewportMetrics(wrapper)?.pageTop ?? window.scrollY + wrapperRect.top;
      const targetTop = pageTop + (rect.y * scale) - topPad;
      const targetLeft = Math.max(
        0,
        window.scrollX + tlLeft + (rect.x * scale) - (window.innerWidth * leftBias),
      );
      window.scrollTo({
        top: Math.max(0, targetTop),
        left: targetLeft,
        behavior: 'smooth',
      });
      return true;
    };

    if (pendingId) {
      const target = highlights.find((h) => h.id === pendingId);
      if (!target || target.page !== page || !target.rects?.length) return;
      if (!scrollToPdfRect(target.rects[0])) return;
      clearPendingResumeScroll();
      suppressScrollPersistence(900);
      setActiveHighlightId(String(pendingId));
      setFocusedHighlightId(pendingId);
      window.setTimeout(() => setFocusedHighlightId(null), 1400);
      pendingHighlightScrollRef.current = null;
      return;
    }

    const jumpExcerpt = pendingExcerptJumpRef.current;
    if (jumpExcerpt) {
      if (!renderInfo?.textReady || renderInfo.page !== pageRef.current
          || renderInfo.page !== page || renderInfo.cardId !== cardIdRef.current) return;
      setExcerptCue({quote: jumpExcerpt, page, cardId: cardIdRef.current, until: Date.now() + 4000});
      pendingExcerptJumpRef.current = '';
      pendingReadAnchorScrollRef.current = false;
    }

    if (pendingReadAnchorScrollRef.current && showReadMarker) {
      if (readMarkerRect) {
        clearPendingResumeScroll();
        suppressScrollPersistence(900);
        scrollToPdfRect(readMarkerRect, 0.15, 80);
      }
      pendingReadAnchorScrollRef.current = false;
      return;
    }

    if (pendingPageTopScrollRef.current) {
      pendingPageTopScrollRef.current = false;
      clearPendingResumeScroll();
      restorePdfScroll(getPdfViewportMetrics(wrapper)?.pageTop || 0);
      return;
    }

    const pendingResumePage = pendingResumePageRef.current;
    const pendingResumeScroll = pendingResumeScrollRef.current;
    if (
      pendingResumePage != null
      && pendingResumeScroll != null
      && Number(pendingResumePage) === page
    ) {
      const metrics = getPdfViewportMetrics(wrapper);
      if (!metrics) return;
      const pageFraction = pendingContentsFractionRef.current;
      const destinationPoint = pendingDestinationPointRef.current;
      const ratio = destinationPoint != null ? pdfDestinationScrollRatio(destinationPoint, metrics.pageHeight, metrics.visibleHeight)
        : pageFraction == null ? clampScrollRatio(pendingResumeScroll)
        : metrics.maxOffset > 0 ? clampScrollRatio(pageFraction * metrics.pageHeight / metrics.maxOffset) : 0;
      clearPendingResumeScroll();
      restorePdfScroll(metrics.pageTop + (ratio * metrics.maxOffset));
    }
  }, [
    page,
    renderInfo,
    highlights,
    containerRef,
    highlightJumpNonce,
    showReadMarker,
    readMarkerRect,
    textLayerRef,
    clearPendingResumeScroll,
    restorePdfScroll,
    suppressScrollPersistence,
    linkBackScrollNonce,
    cardIdRef,
    pageRef,
  ]);

  const revealedExcerptRef = useRef(null);
  useEffect(() => {
    if (!excerptCue) return;
    const remaining = excerptCue.until - Date.now();
    if (remaining <= 0 || excerptCue.cardId !== cardIdRef.current || excerptCue.page !== pageRef.current) {
      setExcerptCue(null);
      return;
    }
    if (!renderInfo?.textReady || renderInfo.page !== excerptCue.page
        || renderInfo.cardId !== excerptCue.cardId || !textLayerRef.current || !containerRef.current) return;
    const scroll = !renderInfo.preserveViewport || revealedExcerptRef.current !== excerptCue;
    const clear = revealPdfExcerpt(textLayerRef.current, containerRef.current, excerptCue.quote,
      {scroll, duration: remaining, onDismiss: () => setExcerptCue(current => current === excerptCue ? null : current)});
    if (clear) {
      revealedExcerptRef.current = excerptCue;
      setPassageUnavailable(false);
      if (scroll) {
        clearPendingResumeScroll();
        suppressScrollPersistence(900);
      }
    } else {
      setPassageUnavailable(true);
    }
    // Repaint after automatic page-width changes, keeping the original expiry.
    return () => clear?.(false);
  }, [excerptCue, page, renderInfo, cardIdRef, pageRef, textLayerRef, containerRef,
    clearPendingResumeScroll, suppressScrollPersistence]);

  const revealedSearchHitRef = useRef(null);
  useEffect(() => {
    const tl = textLayerRef.current;
    if (!tl || !searchQuery || searchPending) return;
    const hit = searchHits[activeSearchHitIndex];
    if (hit?.page === pageRef.current && hit.page !== page) return;
    if (hit?.page === page) {
      if (!renderInfo?.textReady || renderInfo.page !== page || pageRef.current !== page
          || renderInfo.cardId !== cardIdRef.current || !containerRef.current) return;
      const scroll = !renderInfo.preserveViewport || revealedSearchHitRef.current !== hit;
      const clear = revealPdfExcerpt(tl, containerRef.current, searchQuery,
        {scroll, searchOccurrence: hit.occurrence ?? 0, duration: null, scrollBehavior: 'instant'});
      if (clear) {
        revealedSearchHitRef.current = hit;
        if (scroll) {
          clearPendingResumeScroll();
          suppressScrollPersistence(900);
        }
      }
      return clear || undefined;
    }
    if (!searchHits.some(result => result.page === page)) return;
    return observeSearchText(tl, {
      render: () => applySearchHitStyles(tl, searchQuery),
      clear: () => clearSearchHitStyles(tl),
    });
  }, [searchQuery, searchPending, searchHits, activeSearchHitIndex, page, renderInfo, cardIdRef,
    pageRef, containerRef, textLayerRef, clearPendingResumeScroll, suppressScrollPersistence]);

  useEffect(() => {
    if (String(searchQuery || '').trim()) {
      const currentPage = pageRef.current;
      setFindStartPage((startPage) => capturePdfFindStartPage(startPage, currentPage));
    } else {
      setFindStartPage(null);
    }
    if (suppressSearchSyncRef.current) {
      suppressSearchSyncRef.current = false;
      return;
    }
    if (typeof window.pycmd === 'function') {
      window.pycmd('incremento_pdf_find:' + JSON.stringify({ query: searchQuery || '' }));
    }
  }, [pageRef, searchQuery]);

  useEffect(() => {
    const onKeyDown = (event) => {
      if (event.target?.closest?.('dialog')) return;
      if (!window._incrementoNativeReaderShortcuts && (event.metaKey || event.ctrlKey) && String(event.key || '').toLowerCase() === 'f') {
        event.preventDefault();
        event.stopPropagation();
        openFind();
        return;
      }
      if (event.key === 'Escape' && findOpen && !event.target?.closest?.('.pdf-highlights')) {
        event.preventDefault();
        setFindOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown, true);
    return () => window.removeEventListener('keydown', onKeyDown, true);
  }, [findOpen, openFind]);

  useEffect(() => {
    let timer = 0;
    const captureReadingPosition = () => {
      const position = lastReadingPositionRef.current;
      return position?.cardId === cardIdRef.current && position?.page === pageRef.current ? position : null;
    };
    window.incrementoPdfCaptureResumePosition = captureReadingPosition;
    const scheduleReport = () => {
      const cardId = cardIdRef.current;
      const page = pageRef.current;
      const canvas = (activeCvsRef.current === 'a' ? canvasARef : canvasBRef).current;
      if (!cardId || document.hidden || window.innerHeight <= 0 || busyRef.current
          || Number(canvas?.dataset.pdfCard) !== cardId || Number(canvas?.dataset.pdfPage) !== page
          || pendingResumePageRef.current === page || Date.now() < suppressScrollPersistUntilRef.current
          || restoredScrollYRef.current === window.scrollY) return;
      const wrapper = containerRef.current;
      const metrics = getPdfViewportMetrics(wrapper);
      if (!metrics?.pageHeight) return;
      restoredScrollYRef.current = null;
      const scrollRatio = metrics.maxOffset <= 0
        ? 0
        : clampScrollRatio((window.scrollY - metrics.pageTop) / metrics.maxOffset);
      lastReadingPositionRef.current = {cardId, page, scrollRatio};
      if (timer) window.clearTimeout(timer);
      timer = window.setTimeout(() => {
        timer = 0;
        const position = captureReadingPosition();
        if (position) window.pycmd('incremento_pdf_scroll:' + JSON.stringify(position));
      }, 180);
    };
    window.addEventListener('scroll', scheduleReport, { passive: true });
    return () => {
      if (timer) window.clearTimeout(timer);
      delete window.incrementoPdfCaptureResumePosition;
      window.removeEventListener('scroll', scheduleReport);
    };
  }, [activeCvsRef, busyRef, canvasARef, canvasBRef, cardIdRef, containerRef, pageRef]);

  useEffect(() => {
    const tl = textLayerRef.current;
    if (!tl) return;
    const rememberSpan = (event) => {
      const span = findTextSpan(event.target, tl);
      if (span) {
        lastReadAnchorSpanRef.current = span;
      }
    };
    tl.addEventListener('mousedown', rememberSpan, true);
    tl.addEventListener('click', rememberSpan, true);
    return () => {
      tl.removeEventListener('mousedown', rememberSpan, true);
      tl.removeEventListener('click', rememberSpan, true);
    };
  }, [page, textLayerRef]);

  // ── Snapshot handlers ──────────────────────────────────────────────────────
  const handleSnapStart = useCallback((e) => {
    const rect = e.currentTarget.getBoundingClientRect();
    snapStartRef.current = { x: e.clientX - rect.left, y: e.clientY - rect.top };
    paintPdfSnapshotPreview(snapPreviewRef.current, null);
    e.preventDefault();
  }, []);

  const handleSnapMove = useCallback((e) => {
    if (!snapStartRef.current) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const cx = e.clientX - rect.left;
    const cy = e.clientY - rect.top;
    const { x: sx, y: sy } = snapStartRef.current;
    paintPdfSnapshotPreview(snapPreviewRef.current, { x: Math.min(sx, cx), y: Math.min(sy, cy),
                  w: Math.abs(cx - sx), h: Math.abs(cy - sy) });
  }, []);

  const makeSnapshotHighlight = useCallback((canvasRect) => {
    const cardId = Number(cardIdRef.current || 0);
    const scale = Number(lastScaleRef.current || 0);
    if (!cardId || !scale || !canvasRect) return false;

    const rect = {
      x: canvasRect.x / scale,
      y: canvasRect.y / scale,
      w: canvasRect.w / scale,
      h: canvasRect.h / scale,
    };
    if (rect.w <= 0 || rect.h <= 0) return false;

    const hl = {
      id: makeClientHighlightId('snapshot'),
      page: pageRef.current,
      color: 'snapshot',
      text: 'Snapshot region',
      note: '',
      rects: [rect],
    };
    setHighlights(prev => [...prev, hl]);
    window.pycmd('incremento_pdf_hl_add:' + JSON.stringify({ cardId, highlight: hl }));
    return true;
  }, [cardIdRef, lastScaleRef, pageRef]);

  const handleSnapEnd = useCallback((e) => {
    if (!snapStartRef.current) return;
    const overlayRect = e.currentTarget.getBoundingClientRect();
    const ex = e.clientX - overlayRect.left;
    const ey = e.clientY - overlayRect.top;
    const { x: sx, y: sy } = snapStartRef.current;
    snapStartRef.current = null;
    snapshotMode.setActive(false);
    paintPdfSnapshotPreview(snapPreviewRef.current, null);

    const rx = Math.min(sx, ex), ry = Math.min(sy, ey);
    const rw = Math.abs(ex - sx), rh = Math.abs(ey - sy);
    if (rw < 5 || rh < 5) return;

    const cvs = activeCvsRef.current === 'a' ? canvasARef.current : canvasBRef.current;
    if (!cvs) return;

    const cvsRect = cvs.getBoundingClientRect();
    const cvsLeft = cvsRect.left - overlayRect.left;
    const cvsTop  = cvsRect.top  - overlayRect.top;

    const cx  = Math.max(0, rx - cvsLeft);
    const cy  = Math.max(0, ry - cvsTop);
    const cx2 = Math.min(rx + rw - cvsLeft, cvsRect.width);
    const cy2 = Math.min(ry + rh - cvsTop,  cvsRect.height);
    const cw  = cx2 - cx;
    const ch  = cy2 - cy;
    if (cw < 5 || ch < 5) return;

    const selection = {x: cx, y: cy, w: cw, h: ch};
    const cardId = cardIdRef.current;
    const page = pageRef.current;
    const scale = lastScaleRef.current;
    const generation = contentsGenerationRef.current;
    const isCurrent = () => !!containerRef.current?.isConnected
      && cardId === cardIdRef.current && page === pageRef.current
      && scale === lastScaleRef.current
      && generation === contentsGenerationRef.current;
    renderSnapshot(selection, () => document.createElement('canvas')).then(canvas => {
      if (!canvas || !isCurrent()) return null;
      return encodePdfSnapshot(canvas, isCurrent);
    }).then(image => {
      if (!image || !isCurrent()) return;
      makeSnapshotHighlight(selection);
      window.pycmd('incremento_pdf_snapshot:' + JSON.stringify({ cardId, page, image }));
    }).catch(() => { console.warn('PDF snapshot capture failed'); });
  }, [activeCvsRef, canvasARef, canvasBRef, cardIdRef, containerRef, lastScaleRef, makeSnapshotHighlight, pageRef, renderSnapshot, snapshotMode]);

  // ── Highlight helpers ──────────────────────────────────────────────────────
  const deleteHighlight = useCallback((id) => {
    setHighlights(prev => prev.filter(h => h.id !== id));
    highlightRangeCacheRef.current.delete(String(id || ''));
    if (resizeHighlightRef.current?.id === String(id || '')) {
      resizeHighlightRef.current = null;
      setResizingHighlightId(null);
    }
    window.pycmd('incremento_pdf_hl_del:' + JSON.stringify({ cardId: cardIdRef.current, id }));
  }, [cardIdRef]);

  const editHighlightNote = useCallback((id) => {
    window.pycmd('incremento_pdf_hl_note:' + JSON.stringify({ id }));
  }, []);

  const updateHighlightNote = useCallback((id, note, noteHtml) => {
    setHighlights(prev => prev.map((h) => (
      h.id === id ? { ...h, note: String(note || ''), note_html: String(noteHtml || '') } : h
    )));
  }, []);

  const activateHighlightResize = useCallback((highlight) => {
    const tl = textLayerRef.current;
    const scale = Number(lastScaleRef.current || 0);
    if (!highlight || !tl || !scale) return false;
    const id = String(highlight.id || '');
    let range = highlightRangeCacheRef.current.get(id) || null;
    if (!range?.commonAncestorContainer || !tl.contains(range.commonAncestorContainer)) {
      highlightRangeCacheRef.current.delete(id);
      range = textRangeForPdfHighlight(highlight, tl, scale);
      if (range) highlightRangeCacheRef.current.set(id, range.cloneRange());
    }
    if (!range) return false;
    resizeHighlightRef.current = {
      id,
      range: range.cloneRange(),
      original: highlight,
      preview: highlight,
      dragging: false,
      pointerId: null,
      dragState: {},
    };
    setResizingHighlightId(id);
    return true;
  }, [lastScaleRef, textLayerRef]);

  const deactivateHighlightResize = useCallback(() => {
    resizeHighlightRef.current = null;
    setResizingHighlightId(null);
  }, []);

  const showHighlightColorPopover = useCallback((highlight, point) => {
    if (!showHighlightControls || !highlight || highlight.color === 'snapshot') {
      setHighlightColorPopover(null);
      return;
    }
    hideHighlightNote();
    setHighlightColorPopover({ id: highlight.id, page: pageRef.current, cardId: cardIdRef.current,
      x: Number(point.clientX), y: Number(point.clientY) });
  }, [cardIdRef, hideHighlightNote, pageRef, showHighlightControls]);

  const activateHighlightAtClientPoint = useCallback((point) => {
    if (!showHighlightControls) return false;
    const wrapper = containerRef.current;
    if (!wrapper) return false;
    const highlight = pdfHighlightAtClientPoint(
      pageHighlights,
      renderInfo,
      wrapper.getBoundingClientRect(),
      Number(point?.clientX),
      Number(point?.clientY),
    );
    showHighlightColorPopover(highlight, point);
    if (isResizableTextHighlight(highlight)) return activateHighlightResize(highlight);
    deactivateHighlightResize();
    return false;
  }, [activateHighlightResize, containerRef, deactivateHighlightResize, pageHighlights, renderInfo, showHighlightControls, showHighlightColorPopover]);

  const activateHighlightFromPageClick = useCallback((event) => {
    if (snapshotMode.getSnapshot() || event?.defaultPrevented) return;
    const interactive = event?.target?.closest?.('button,a,input,textarea,select,[contenteditable="true"]');
    if (interactive) return;
    const selection = window.getSelection?.();
    if (selection && !selection.isCollapsed) {
      setHighlightColorPopover(null);
      deactivateHighlightResize();
      return;
    }
    activateHighlightAtClientPoint(event);
  }, [activateHighlightAtClientPoint, deactivateHighlightResize, snapshotMode]);

  const colorPopoverHighlight = showHighlightControls
    && highlightColorPopover?.page === page
    && highlightColorPopover?.cardId === cardIdRef.current
    ? pageHighlights.find(h => h.id === highlightColorPopover.id && h.color !== 'snapshot') : null;

  useEffect(() => {
    if (!colorPopoverHighlight) return undefined;
    const dismiss = () => setHighlightColorPopover(null);
    const outside = event => {
      if (!highlightColorPopoverRef.current?.contains(event.target)) dismiss();
    };
    const onKey = event => {
      if (event.key === 'Escape') {
        event.preventDefault();
        dismiss();
      }
    };
    // Keyboard focus can queue a scroll event before the palette opens. Ignore
    // that delayed notification unless the viewport has actually moved since.
    const scrollX = window.scrollX;
    const scrollY = window.scrollY;
    const onScroll = event => {
      if (event.target !== document || window.scrollX !== scrollX || window.scrollY !== scrollY) dismiss();
    };
    const popup = highlightColorPopoverRef.current;
    (popup?.querySelector('button[aria-pressed="true"]') || popup?.querySelector('button'))?.focus({ preventScroll: true });
    document.addEventListener('pointerdown', outside, true);
    document.addEventListener('keydown', onKey);
    window.addEventListener('scroll', onScroll, true);
    window.addEventListener('resize', dismiss);
    return () => {
      document.removeEventListener('pointerdown', outside, true);
      document.removeEventListener('keydown', onKey);
      window.removeEventListener('scroll', onScroll, true);
      window.removeEventListener('resize', dismiss);
    };
  }, [colorPopoverHighlight, highlightColorPopover]);

  useEffect(() => {
    if (!resizingHighlightId) return undefined;
    const dismissHighlightResizeOutside = (event) => {
      const target = event?.target;
      if (target?.closest?.('.incremento-pdf-highlight-resize-handle, .incremento-pdf-highlight-actions')) return;
      if (target && containerRef.current?.contains(target)) return;
      deactivateHighlightResize();
    };
    document.addEventListener('pointerdown', dismissHighlightResizeOutside, true);
    return () => document.removeEventListener('pointerdown', dismissHighlightResizeOutside, true);
  }, [containerRef, deactivateHighlightResize, resizingHighlightId]);

  const updateHighlightResizePreview = useCallback((event) => {
    const session = resizeHighlightRef.current;
    const tl = textLayerRef.current;
    const scale = Number(lastScaleRef.current || 0);
    if (!session?.dragging || !tl || !scale) return false;
    if (session.pointerId !== null && Number(event?.pointerId) !== session.pointerId) return false;
    const caret = stablePdfEndpointCaret(
      tl,
      session.range,
      session.endpoint,
      Number(event?.clientX),
      Number(event?.clientY),
      { document: tl.ownerDocument, dragState: session.dragState },
    );
    if (!caret?.startContainer || !tl.contains(caret.startContainer)) return false;
    try {
      const nextRange = tl.ownerDocument.createRange();
      if (session.endpoint === 'start') {
        nextRange.setStart(caret.startContainer, caret.startOffset);
        nextRange.setEnd(session.range.endContainer, session.range.endOffset);
      } else {
        nextRange.setStart(session.range.startContainer, session.range.startOffset);
        nextRange.setEnd(caret.startContainer, caret.startOffset);
      }
      if (nextRange.collapsed) return false;
      const nextHighlight = resizedPdfHighlight(session.preview, nextRange, tl, scale);
      if (!nextHighlight) return false;
      session.range = nextRange;
      session.preview = nextHighlight;
      setHighlights((previous) => previous.map((item) => (
        String(item.id || '') === session.id ? nextHighlight : item
      )));
      return true;
    } catch (_error) {
      return false;
    }
  }, [lastScaleRef, textLayerRef]);

  const beginHighlightResize = useCallback((highlight, endpoint, event) => {
    // Prefer the exact saved range, but reconstruct it when PDF.js has replaced
    // the text spans after a zoom or render change.
    if (!activateHighlightResize(highlight)) return;
    setHighlightColorPopover(null);
    const session = resizeHighlightRef.current;
    if (!session || (endpoint !== 'start' && endpoint !== 'end')) return;
    event?.preventDefault?.();
    event?.stopPropagation?.();
    event?.currentTarget?.setPointerCapture?.(event.pointerId);
    session.original = highlight;
    session.preview = highlight;
    session.endpoint = endpoint;
    session.dragging = true;
    session.pointerId = Number.isFinite(Number(event?.pointerId)) ? Number(event.pointerId) : null;
    hideHighlightNote();
  }, [activateHighlightResize, hideHighlightNote]);

  const moveHighlightResize = useCallback((event) => {
    updateHighlightResizePreview(event);
  }, [updateHighlightResizePreview]);

  const endHighlightResize = useCallback((event) => {
    const session = resizeHighlightRef.current;
    if (!session?.dragging) return;
    updateHighlightResizePreview(event);
    session.dragging = false;
    event?.currentTarget?.releasePointerCapture?.(event.pointerId);
    if (session.preview && String(session.preview.id || '') === session.id) {
      window.pycmd('incremento_pdf_hl_update:' + JSON.stringify({
        cardId: cardIdRef.current,
        highlight: session.preview,
      }));
      session.original = session.preview;
      highlightRangeCacheRef.current.set(session.id, session.range.cloneRange());
    }
    session.pointerId = null;
    session.endpoint = null;
    session.dragState = {};
  }, [cardIdRef, updateHighlightResizePreview]);

  const cancelHighlightResize = useCallback((event) => {
    const session = resizeHighlightRef.current;
    if (!session?.dragging) return;
    session.dragging = false;
    event?.currentTarget?.releasePointerCapture?.(event.pointerId);
    const original = session.original;
    setHighlights((previous) => previous.map((item) => (
      String(item.id || '') === session.id ? original : item
    )));
    session.preview = original;
    session.pointerId = null;
    resizeHighlightRef.current = null;
    setResizingHighlightId(null);
  }, []);

  useEffect(() => {
    const session = resizeHighlightRef.current;
    if (session?.dragging && session.original) {
      setHighlights((previous) => previous.map((item) => (
        String(item.id || '') === session.id ? session.original : item
      )));
    }
    resizeHighlightRef.current = null;
    setResizingHighlightId(null);
    setHighlightColorPopover(null);
    highlightRangeCacheRef.current.clear();
  }, [page]);

  const recolorHighlight = useCallback((id, value) => {
    const color = normalizeHighlightColor(value);
    const original = highlights.find(h => h.id === id);
    if (!color || !original || original.color === 'snapshot') return;
    const highlight = { ...original, color };
    if (original.pdf_annotation) {
      const hex = highlightSolidColor(color);
      highlight.pdf_annotation = { ...original.pdf_annotation,
        color: [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255) };
    }
    setHighlights(previous => previous.map(h => h.id === id ? highlight : h));
    window.pycmd('incremento_pdf_hl_update:' + JSON.stringify({ cardId: cardIdRef.current, highlight }));
  }, [highlights, cardIdRef]);

  const restyleHighlight = useCallback((id, style) => {
    const original = highlights.find(h => h.id === id);
    if (!original) return;
    const highlight = withAnnotationStyle(original, style);
    if (!highlight) return;
    setHighlights(previous => previous.map(h => h.id === id ? highlight : h));
    deactivateHighlightResize();
    window.pycmd('incremento_pdf_hl_update:' + JSON.stringify({
      cardId: cardIdRef.current, highlight: {...highlight, style},
    }));
  }, [highlights, cardIdRef, deactivateHighlightResize]);

  const makeHighlight = useCallback((sel, forcedColor = null, openNote = false) => {
    if (!sel || sel.isCollapsed || !sel.rangeCount) return false;
    const tl = textLayerRef.current;
    const range = sel.getRangeAt(0);
    if (!tl || !tl.contains(range.commonAncestorContainer)) return false;
    const tlRect = tl.getBoundingClientRect();
    const scale = lastScaleRef.current;
    // Saved highlights use unscaled PDF coordinates so they survive zoom changes.
    // Merge their word boxes with the same rule as the live blue selection; the
    // saved annotation therefore keeps the continuous appearance after reopening.
    const rects = normalizePdfHighlightRects(Array.from(range.getClientRects())
      .map(r => ({
        x: (r.left - tlRect.left) / scale,
        y: (r.top  - tlRect.top)  / scale,
        w: r.width  / scale,
        h: r.height / scale,
      })))
      .filter(r => r.w > 0 && r.h > 0);
    if (!rects.length) return false;
    const id = Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
    let hl = {
      id,
      page: pageRef.current,
      color: forcedColor || defaultHighlightColorRef.current,
      text: selectionCleaned(sel, tl),
      rects,
    };
    if (markStyleRef.current !== 'highlight') hl = withAnnotationStyle(hl, markStyleRef.current);
    setHighlights(prev => [...prev, hl]);
    highlightRangeCacheRef.current.set(
      id,
      typeof range.cloneRange === 'function' ? range.cloneRange() : range,
    );
    resizeHighlightRef.current = null;
    setResizingHighlightId(null);
    sel.removeAllRanges?.();
    window.pycmd('incremento_pdf_hl_add:' + JSON.stringify({
      cardId: cardIdRef.current, highlight: hl, ...(openNote ? { openNote: true } : {}),
    }));
    return true;
  }, [textLayerRef, lastScaleRef, pageRef, cardIdRef]);

  const pickHighlightColor = useCallback((color, applyNow = false) => {
    color = normalizeHighlightColor(color);
    if (!color) return;
    hlColorRef.current = color;
    setHlColor(color);
    if (!applyNow) return;
    const sel = window.getSelection();
    if (makeHighlight(sel, color) && sel?.removeAllRanges) {
      sel.removeAllRanges();
    }
  }, [makeHighlight]);

  const openHighlightColorPicker = useCallback((highlight = null, chooseDefault = false) => {
    const sel = window.getSelection();
    const range = sel && !sel.isCollapsed && sel.rangeCount ? sel.getRangeAt(0) : null;
    pendingHighlightSelectionRef.current = chooseDefault
      ? { defaultColor: true, page: pageRef.current, cardId: cardIdRef.current }
      : highlight ? { id: highlight.id, page: pageRef.current, cardId: cardIdRef.current } : range && textLayerRef.current?.contains(range.commonAncestorContainer)
      ? { range: range.cloneRange(), page: pageRef.current, cardId: cardIdRef.current } : null;
    window.pycmd('incremento_pdf_hl_color:' + JSON.stringify({
      cardId: cardIdRef.current,
      currentColor: chooseDefault ? defaultHighlightColorRef.current : highlight?.color || hlColorRef.current,
      ...(chooseDefault ? {defaultColor: true} : {}),
    }));
  }, [cardIdRef, textLayerRef, pageRef]);

  const finishHighlightColorPicker = useCallback((value) => {
    const pending = pendingHighlightSelectionRef.current;
    pendingHighlightSelectionRef.current = null;
    const color = normalizeHighlightColor(value);
    if (!color) return;
    if (pending?.defaultColor) {
      if (pending.page === pageRef.current && pending.cardId === cardIdRef.current) applyDefaultHighlightColor(color);
      return;
    }
    pickHighlightColor(color);
    if (!pending || pending.page !== pageRef.current || pending.cardId !== cardIdRef.current) return;
    if (pending.id) {
      recolorHighlight(pending.id, color);
      return;
    }
    const range = pending.range;
    if (range && makeHighlight({
      rangeCount: 1, isCollapsed: range.collapsed,
      getRangeAt: () => range, toString: () => range.toString(),
    }, color)) window.getSelection()?.removeAllRanges();
  }, [applyDefaultHighlightColor, pickHighlightColor, makeHighlight, recolorHighlight, pageRef, cardIdRef]);

  const limitAwareNav = useCallback((delta, options = {}) => {
    const scrollToTop = options.scrollToTop !== undefined
      ? !!options.scrollToTop
      : delta > 0;
    if (delta > 0) {
      const nextPage = pageRef.current + delta;
      if (!canMoveToPage(nextPage)) {
        return false;
      }
    }
    clearPendingResumeScroll();
    if (delta) {
      lastReadingPositionRef.current = null;
      restoredScrollYRef.current = null;
    }
    if (readingOnly && delta && !options.search) setSearchPending(false);
    pendingPageTopScrollRef.current = !!(scrollToTop && scrollToTopOnPageChangeRef.current);
    suppressScrollPersistence(600);
    rawNav(delta, {search: options.search});
    return true;
  }, [canMoveToPage, clearPendingResumeScroll, pageRef, rawNav, readingOnly, suppressScrollPersistence]);

  const returnToFindStartPage = useCallback(() => {
    const delta = pdfFindReturnDelta(findStartPage, pageRef.current);
    if (delta === null) return false;
    if (delta === 0) return true;
    return limitAwareNav(delta, { scrollToTop: false, search: true });
  }, [findStartPage, limitAwareNav, pageRef]);

  const capturePdfLinkLocation = useCallback(() => {
    const currentPage = Number(pageRef.current || 0);
    if (!Number.isInteger(currentPage) || currentPage < 1) return null;
    const metrics = getPdfViewportMetrics(containerRef.current);
    const scrollRatio = !metrics || metrics.maxOffset <= 0
      ? 0
      : clampScrollRatio((window.scrollY - metrics.pageTop) / metrics.maxOffset);
    return { page: currentPage, scrollRatio };
  }, [containerRef, pageRef]);

  const referenceToolbar = referenceControls?.({
    ready: !error && renderInfo.cardId === cardIdRef.current && renderInfo.page === page
      && renderInfo.textReady === true && !busyRef.current,
    copyLocation: () => {
      if (busyRef.current || renderInfo.page !== pageRef.current || renderInfo.cardId !== cardIdRef.current) return null;
      const location = capturePdfLinkLocation();
      return location && {...location, cardId: cardIdRef.current, passage: captureSourcePassage()};
    },
  });

  useEffect(() => {
    window.incrementoPdfImagePointAtPoint = (x, y) => {
      if (!pdfDocRef.current || busyRef.current) return null;
      const canvas = activeCvsRef.current === 'a' ? canvasARef.current : canvasBRef.current;
      if (!canvas || Number(canvas.dataset.pdfCard) !== cardIdRef.current
        || Number(canvas.dataset.pdfPage) !== pageRef.current) return null;
      return pdfImagePoint(x, y, canvas.getBoundingClientRect());
    };
    return () => { delete window.incrementoPdfImagePointAtPoint; };
  }, [activeCvsRef, busyRef, canvasARef, canvasBRef, cardIdRef, pageRef, pdfDocRef]);

  useEffect(() => {
    window.incrementoPdfAnchorAtPoint = (clientX, clientY) => {
      const wrapper = containerRef.current;
      const cardId = Number(cardIdRef.current || 0);
      const currentPage = Number(pageRef.current || 0);
      const canvas = activeCvsRef.current === 'a' ? canvasARef.current : canvasBRef.current;
      if (!wrapper || !Number.isInteger(cardId) || cardId <= 0) return null;
      if (!Number.isInteger(currentPage) || currentPage <= 0) return null;
      if (!pdfDocRef.current || Number(canvas?.dataset.pdfCard) !== cardId
          || Number(canvas?.dataset.pdfPage) !== currentPage) return null;

      const x = Number(clientX);
      const y = Number(clientY);
      if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
      const target = document.elementFromPoint(x, y);
      if (!target || !wrapper.contains(target)) return null;

      const rect = wrapper.getBoundingClientRect();
      const metrics = getPdfViewportMetrics(wrapper);
      const scrollRatio = pdfAnchorScrollRatio({
        clientY: y,
        wrapperTop: rect.top,
        pageHeight: metrics?.pageHeight,
        visibleHeight: metrics?.visibleHeight,
      });
      if (scrollRatio === null) return null;
      const passage = capturePdfPassage(wrapper, textLayerRef.current);
      let highlightText;
      if (renderInfo.cardId === cardId && renderInfo.page === currentPage) {
        const textHighlights = pdfDisplayHighlights(pageHighlights).filter(highlight =>
          highlight.color !== 'snapshot' && typeof highlight.text === 'string' && highlight.text.trim());
        const highlight = pdfHighlightAtClientPoint(textHighlights, renderInfo, rect, x, y, {normalizedRects: true});
        highlightText = highlight?.text;
      }
      return { cardId, page: currentPage, pageLabel: pageLabels?.[currentPage - 1] || '', scrollRatio,
        ...(Object.keys(passage).length ? {passage} : {}),
        ...(highlightText ? {highlightText} : {}) };
    };
    return () => {
      delete window.incrementoPdfAnchorAtPoint;
    };
  }, [activeCvsRef, canvasARef, canvasBRef, cardIdRef, containerRef, pageHighlights, pageLabels,
    pageRef, pdfDocRef, renderInfo, textLayerRef]);

  const jumpBackFromPdfLink = useCallback(() => {
    const taken = takePdfLinkHistory(linkBackHistory);
    const target = taken.location;
    if (!target) {
      if (documentBackAvailable) window.pycmd?.('incremento_pdf_passage_back:');
      return;
    }

    const delta = target.page - pageRef.current;
    if (delta !== 0 && !limitAwareNav(delta, { scrollToTop: false })) return;

    pendingHighlightScrollRef.current = null;
    pendingExcerptJumpRef.current = '';
    pendingReadAnchorScrollRef.current = false;
    pendingPageTopScrollRef.current = false;
    pendingResumePageRef.current = target.page;
    pendingResumeScrollRef.current = target.scrollRatio;
    pendingContentsFractionRef.current = null;
    suppressScrollPersistence(700);
    setLinkBackHistory(taken.history);
    if (delta === 0) setLinkBackScrollNonce(value => value + 1);
  }, [limitAwareNav, linkBackHistory, documentBackAvailable, pageRef, suppressScrollPersistence]);

  const openContents = useCallback(() => {
    if (!contentsReady || !cardIdRef.current) return;
    window.pycmd('incremento_pdf_contents:' + JSON.stringify({
      cardId: cardIdRef.current, totalPages, token: contentsGenerationRef.current,
      location: capturePdfLinkLocation(),
      entries: contents.map(({id, title, depth, page: targetPage}) => ({id, title, depth, page: targetPage})),
    }));
  }, [cardIdRef, capturePdfLinkLocation, contents, contentsReady, totalPages]);

  useEffect(() => {
    window.incrementoPdfOpenContents = openContents;
    window.incrementoPdfContentsJump = async (entry, token) => {
      if (token !== contentsGenerationRef.current) return;
      const doc = pdfDocRef.current;
      const source = capturePdfLinkLocation();
      if (!doc || !source) return;
      const target = entry.saved_place
        ? {page: Number(entry.page), scrollRatio: clampScrollRatio(entry.scroll_ratio)}
        : await resolvePdfContentsLocation(doc, contents.find(item => item.id === entry.id));
      if (!target || doc !== pdfDocRef.current || token !== contentsGenerationRef.current || pageRef.current !== source.page) return;
      if (!Number.isInteger(target.page) || target.page < 1 || target.page > doc.numPages) return;
      const delta = target.page - source.page;
      if (delta !== 0 && !limitAwareNav(delta, {scrollToTop: false})) return;
      pendingHighlightScrollRef.current = null;
      pendingExcerptJumpRef.current = '';
      pendingReadAnchorScrollRef.current = false;
      pendingPageTopScrollRef.current = false;
      pendingResumePageRef.current = target.page;
      pendingResumeScrollRef.current = target.scrollRatio ?? 0;
      pendingContentsFractionRef.current = target.pageFraction ?? null;
      suppressScrollPersistence(700);
      setLinkBackHistory(history => pushPdfLinkHistory(history, source));
      if (delta === 0) setLinkBackScrollNonce(value => value + 1);
    };
    return () => {
      delete window.incrementoPdfOpenContents;
      delete window.incrementoPdfContentsJump;
    };
  }, [capturePdfLinkLocation, contents, limitAwareNav, openContents, pageRef, pdfDocRef, suppressScrollPersistence]);

  const activatePdfLink = useCallback((event, link) => {
    if (!clickableLinks || !event?.nativeEvent?.isTrusted || !link) return;
    event.preventDefault();
    event.stopPropagation();
    if (link.kind === 'internal') {
      const targetPage = Number(link.targetPage || 0);
      const delta = targetPage - pageRef.current;
      if (Number.isInteger(targetPage) && targetPage > 0 && delta !== 0) {
        const sourceLocation = capturePdfLinkLocation();
        if (limitAwareNav(delta, { scrollToTop: false }) && sourceLocation) {
          setLinkBackHistory(history => pushPdfLinkHistory(history, sourceLocation));
        }
      }
      return;
    }
    if (link.kind === 'external' && link.url && cardIdRef.current) {
      window.pycmd('incremento_pdf_open_link:' + JSON.stringify({
        cardId: cardIdRef.current,
        url: String(link.url),
      }));
    }
  }, [cardIdRef, capturePdfLinkLocation, clickableLinks, limitAwareNav, pageRef]);

  const jumpToHighlight = useCallback((highlight, { closePanel = false } = {}) => {
    if (!highlight?.id) return;
    const targetPage = Math.max(1, parseInt(highlight.page || 1, 10));
    const delta = targetPage - pageRef.current;
    pendingHighlightScrollRef.current = String(highlight.id);
    setActiveHighlightId(String(highlight.id));
    setHighlightJumpNonce((n) => n + 1);
    if (delta !== 0) {
      limitAwareNav(delta, { scrollToTop: false });
    }
    if (closePanel) closeHighlightPanel();
  }, [closeHighlightPanel, limitAwareNav, pageRef]);

  const moveHighlightCursor = (direction) => {
    const count = highlightsForPanel.length;
    if (!count) return;
    let next = currentHighlightIndex + direction;
    if (currentHighlightIndex < 0) {
      const first = highlightsForPanel.findIndex(hl => Number(hl.page) >= page);
      next = (first < 0 ? count : first) - (direction < 0 ? 1 : 0);
    }
    const index = (next + count) % count;
    setConfirmDeleteId(null);
    setHighlightPanelOffset(index);
    jumpToHighlight(highlightsForPanel[index]);
  };

  const openPageJump = useCallback(() => {
    if (totalPages <= 0) return;
    setPageJumpValue(String(pageRef.current || page || 1));
    setPageJumpEditing(true);
  }, [page, pageRef, totalPages]);

  const commitPageJump = useCallback(() => {
    const target = parseInt(pageJumpValue, 10);
    setPageJumpEditing(false);
    if (!Number.isFinite(target)) return;
    const clamped = Math.max(1, Math.min(target, totalPages || target));
    const delta = clamped - pageRef.current;
    if (delta !== 0) {
      limitAwareNav(delta, { scrollToTop: false });
    }
  }, [limitAwareNav, pageJumpValue, pageRef, totalPages]);

  const cancelPageJump = useCallback(() => {
    setPageJumpEditing(false);
    setPageJumpValue('');
  }, []);

  useEffect(() => {
    if (!pageJumpEditing) return;
    const input = pageJumpInputRef.current;
    if (!input) return;
    input.focus();
    input.select();
  }, [pageJumpEditing]);

  const jumpToBookmark = useCallback((bookmark) => {
    const targetPage = Number(bookmark?.location?.page || 0);
    if (!Number.isFinite(targetPage) || targetPage < 1) return;
    limitAwareNav(targetPage - pageRef.current, { scrollToTop: false });
  }, [limitAwareNav, pageRef]);

  const limitAwareMarkRead = useCallback(() => {
    if (!canMarkReadAtPage(pageRef.current)) {
      return;
    }
    const nextReadPage = pageRef.current <= readPage ? 0 : pageRef.current;
    setReadAnchor(null);
    rawSetReadProgress(nextReadPage, null);
  }, [canMarkReadAtPage, pageRef, rawSetReadProgress, readPage]);

  const clearReadAnchor = useCallback(() => {
    const currentPage = pageRef.current;
    if (!canMarkReadAtPage(currentPage)) {
      return;
    }
    setReadAnchor(null);
    rawSetReadProgress(currentPage, null);
  }, [canMarkReadAtPage, pageRef, rawSetReadProgress]);

  const limitAwareMarkReadAnchor = useCallback((event = null) => {
    const currentPage = pageRef.current;
    if (!canMarkReadAtPage(currentPage)) {
      return;
    }
    if (event?.shiftKey) {
      clearReadAnchor();
      return;
    }
    const anchor = buildReadAnchor();
    if (!anchor) {
      return;
    }
    setReadAnchor(anchor);
    rawSetReadProgress(currentPage, anchor);
  }, [buildReadAnchor, canMarkReadAtPage, clearReadAnchor, pageRef, rawSetReadProgress]);

  // ── Register globals + consume pending ────────────────────────────────────
  useEffect(() => {
    // Wrap startViewer to also consume pending highlights.
    const startWithHighlights = (
      cardId,
      filename,
      startPage,
      startZoom,
      startScrollRatio = 0.0,
      startReadPage = 0,
      startReadAnchor = null,
      startSearchQuery = '',
      startSearchHits = [],
      startActiveSearchHitIndex = -1,
      startJumpExcerpt = '',
      startJumpHighlightId = '',
      startScrollToReadAnchor = false,
      startLimitStatus = null,
      startAutoHighlightOnExtract = undefined,
      startScrollToTopOnPageChange = true,
      startBookmarks = null,
      startLocale = 'en',
      startCustomLanguage = null,
      startAppearanceMode = 'original',
      startShowHighlightDeleteButtons = true,
      startLinkPreviewZoom = DEFAULT_PDF_LINK_PREVIEW_ZOOM,
      startPageY = null,
      startControlsCollapsed = null,
      startDefaultHighlightColor = 'yellow',
      startLinkPreviewSize = null,
      startPassage = null,
      startToolbar = undefined,
    ) => {
      setExcerptCue(null);
      setCoverage(null);
      setPassageUnavailable(false);
      setPageLinksDocument(current => ({cardId: Number(cardId), generation: current.generation + 1}));
      contentsGenerationRef.current += 1;
      snapshotMode.setActive(false);
      snapStartRef.current = null;
      pendingContentsFractionRef.current = null;
      pendingDestinationPointRef.current = typeof startPageY === 'number' && Number.isFinite(startPageY)
        && startPageY >= 0 && startPageY <= 1 ? startPageY : null;
      if (Number(cardIdRef.current || 0) !== Number(cardId || 0)) {
        setFindStartPage(null);
        setShowHighlightsPanel(false);
        setHighlightsScope('all');
        setHighlightsNotesOnly(false);
        setHighlightPanelOffset(0);
        setExpandedExcerpts(new Set());
      }
      const nextLanguage = createReaderLanguage(startLocale, startCustomLanguage);
      setLanguage(nextLanguage);
      document.documentElement.lang = nextLanguage.locale;
      setAppearanceMode(normalizePdfAppearanceMode(startAppearanceMode));
      setPdfFocusState(window._incPdfFocusState);
      if (startToolbar !== undefined) setToolbar(startToolbar);
      setToolbarEdit(null);
      setControlsCollapsed(typeof startControlsCollapsed === 'boolean' ? startControlsCollapsed : true);
      setCompactPanel(null);
      applyDefaultHighlightColor(startDefaultHighlightColor);
      setShowHighlightDeleteButtons(startShowHighlightDeleteButtons !== false);
      setLinkPreviewZoom(normalizePdfLinkPreviewZoom(startLinkPreviewZoom));
      setLinkPreviewSize(normalizePdfLinkPreviewSize(startLinkPreviewSize));
      setLinkBackHistory([]);
      const showHighlights = stageDocumentHighlights(window._incPdfHighlights, window._pdfNativeHighlightsVisible);
      resizeHighlightRef.current = null;
      highlightRangeCacheRef.current.clear();
      setResizingHighlightId(null);
      setHighlightColorPopover(null);
      window._pdfNativeHighlightsVisible = null;
      window._incPdfHighlights = null;
      setBookmarks(Array.isArray(startBookmarks) ? startBookmarks : (window._incPdfBookmarks || []));
      window._incPdfBookmarks = null;
      setFindOpen(!!startSearchQuery);
      if (searchQueryRef.current !== (startSearchQuery || '')) suppressSearchSyncRef.current = true;
      searchQueryRef.current = startSearchQuery || '';
      setSearchQuery(startSearchQuery || '');
      setSearchPending(false);
      setSearchHits(Array.isArray(startSearchHits) ? startSearchHits : []);
      setActiveSearchHitIndex(Number.isInteger(startActiveSearchHitIndex) ? startActiveSearchHitIndex : -1);
      setReadAnchor(startReadAnchor && typeof startReadAnchor === 'object' ? startReadAnchor : null);
      pendingExcerptJumpRef.current = startPassage?.quote || startPassage?.rects?.length
        ? startPassage : String(startJumpExcerpt || '').trim();
      pendingHighlightScrollRef.current = String(startJumpHighlightId || '').trim();
      setActiveHighlightId(String(startJumpHighlightId || '').trim() || null);
      pendingReadAnchorScrollRef.current = !!startScrollToReadAnchor;
      pendingPageTopScrollRef.current = false;
      pendingResumeScrollRef.current = clampScrollRatio(startScrollRatio);
      pendingResumePageRef.current = Math.max(1, parseInt(startPage, 10) || 1);
      lastReadingPositionRef.current = null;
      restoredScrollYRef.current = null;
      suppressScrollPersistence(700);
      setLimitStatus(startLimitStatus || DEFAULT_LIMIT_STATUS);
      pendingHighlightSelectionRef.current = null;
      setLimitNotice(null);
      if (typeof startAutoHighlightOnExtract === 'boolean') {
        applyAutoHighlightSetting(startAutoHighlightOnExtract);
      }
      applyScrollToTopOnPageChangeSetting(startScrollToTopOnPageChange);
      startViewer(cardId, filename, startPage, startZoom, startReadPage, showHighlights);
      const workspace = window._incWorkspaceActive;
      if (workspace?.card_id === Number(cardId)) {
        window._incWorkspacePending = workspace;
        window.incrementoPdfRestoreWorkspace?.(workspace);
      } else {
        window._incWorkspaceActive = null;
        if (window._incWorkspacePending?.card_id !== Number(cardId)) window._incWorkspacePending = null;
      }
    };

    window.incrementoPickPdfHighlightColor = finishHighlightColorPicker;
    window.incrementoSetDefaultHighlightColor = applyDefaultHighlightColor;
    window.incrementoPdfStart = startWithHighlights;
    window.incrementoPdfRefresh = ({cardId, highlights: items, nativeHighlightsVisible: nativeVisible} = {}) => {
      if (!Number.isSafeInteger(cardId) || cardId <= 0 || cardId !== cardIdRef.current || !window.pdfjsLib) return false;
      const visibleCanvas = (activeCvsRef.current === 'a' ? canvasARef : canvasBRef).current;
      refreshViewer(stageDocumentHighlights(items, nativeVisible, Number(visibleCanvas?.dataset.pdfCard) === cardId));
      return true;
    };
    window.incrementoSetPdfFocusState = setPdfFocusState;
    window.incrementoSetPdfLinkPreviewZoom = value => setLinkPreviewZoom(normalizePdfLinkPreviewZoom(value));
    window.incrementoPdfNav   = limitAwareNav;
    window.incrementoRevealPdfExcerpt = value => {
      if (value?.cardId !== cardIdRef.current || !Number.isInteger(value.page)
          || value.page < 1 || value.page > (pdfDocRef.current?.numPages || 0)) return false;
      const delta = value.page - pageRef.current;
      if (delta !== 0 && !limitAwareNav(delta, {scrollToTop: false})) return false;
      setExcerptCue(null);
      pendingExcerptJumpRef.current = value.passage || String(value.excerpt || '').slice(0, 2000);
      pendingHighlightScrollRef.current = null;
      pendingReadAnchorScrollRef.current = false;
      pendingPageTopScrollRef.current = false;
      pendingResumeScrollRef.current = clampScrollRatio(value.scrollRatio);
      pendingResumePageRef.current = value.page;
      pendingContentsFractionRef.current = Number.isFinite(value.pageY) ? value.pageY : null;
      setHighlightJumpNonce(nonce => nonce + 1);
      return true;
    };
    window.incrementoPdfZoom  = adjustZoom;
    window.incrementoPdfMarkRead = limitAwareMarkRead;
    window.incrementoPdfOpenFind = openFind;
    window.incrementoSetAutoHighlightOnExtract = (value) => {
      applyAutoHighlightSetting(value);
    };
    window.incrementoSetScrollToTopOnPageChange = (value) => {
      applyScrollToTopOnPageChangeSetting(value);
    };
    window.incrementoSetPdfAppearanceMode = (mode) => {
      setAppearanceMode(normalizePdfAppearanceMode(mode));
    };
    window.incrementoSetPdfHighlightDeleteButtons = (value) => {
      setShowHighlightDeleteButtons(value !== false);
    };

    window.incrementoReceivePageCards = (data) => {
      if (data.page === pageRef.current) {
        setPageCards(data.cards || []);
      }
    };
    window.incrementoReceivePdfReadProgress = (data) => {
      setReadAnchor(data.anchor || null);
      rawSetReadProgress(data.page || 0, data.anchor || null, false);
    };
    window.incrementoReceivePdfHighlights = (items) => {
      setHighlights(Array.isArray(items) ? items.slice().sort(compareHighlights) : []);
    };
    window.incrementoReceivePdfLimitStatus = (status) => {
      setLimitStatus(status || DEFAULT_LIMIT_STATUS);
    };
    window.incrementoReceivePdfBookmarks = (items) => {
      setBookmarks(Array.isArray(items) ? items : []);
    };
    window.incrementoUpdatePdfHighlightNote = (id, note, noteHtml) => {
      updateHighlightNote(String(id || ''), String(note || ''), String(noteHtml || ''));
    };
    window.incrementoReceivePdfSearchState = (state) => {
      const payload = state && typeof state === 'object' ? state : {};
      const query = String(payload.query || '');
      if (query !== searchQueryRef.current) {
        if (!payload.replaceQuery) return;
        suppressSearchSyncRef.current = true;
        searchQueryRef.current = query;
        setSearchQuery(query);
      }
      const hits = Array.isArray(payload.hits) ? payload.hits : [];
      const hit = hits[payload.activeIndex];
      if (payload.jump && hit) {
        const startPage = pageRef.current;
        setFindStartPage(current => capturePdfFindStartPage(current, startPage));
        const delta = hit.page - startPage;
        if (delta) limitAwareNav(delta, {scrollToTop: true, search: true});
      }
      setSearchPending(payload.pending === true);
      setSearchHits(hits);
      setActiveSearchHitIndex(Number.isInteger(payload.activeIndex) ? payload.activeIndex : -1);
      if (query) setFindOpen(true);
    };

    const pending = window._incPdfPending;
    if (pending) {
      window._incPdfPending = null;
      startWithHighlights(
        pending.cardId,
        pending.filename,
        pending.page,
        pending.zoom,
        pending.scrollRatio || 0.0,
        pending.readPage || 0,
        pending.readAnchor || null,
        pending.searchQuery || '',
        pending.searchHits || [],
        pending.activeSearchHitIndex ?? -1,
        pending.jumpExcerpt || '',
        pending.jumpHighlightId || '',
        pending.scrollToReadAnchor || false,
        pending.limitStatus || DEFAULT_LIMIT_STATUS,
        pending.autoHighlightOnExtract,
        pending.scrollToTopOnPageChange,
        pending.bookmarks || [],
        pending.locale || 'en',
        pending.customLanguage || null,
        pending.appearanceMode || 'original',
        pending.showHighlightDeleteButtons,
        pending.linkPreviewZoom,
        pending.pageY,
        pending.controlsCollapsed,
        pending.defaultHighlightColor,
        pending.linkPreviewSize,
        pending.jumpPassage,
        pending.toolbar,
      );
    }
    return () => {
      delete window.incrementoPickPdfHighlightColor;
      delete window.incrementoSetDefaultHighlightColor;
      delete window.incrementoPdfStart;
      delete window.incrementoPdfRefresh;
      delete window.incrementoSetPdfFocusState;
      delete window.incrementoSetPdfLinkPreviewZoom;
      delete window.incrementoPdfNav;
      delete window.incrementoRevealPdfExcerpt;
      delete window.incrementoPdfZoom;
      delete window.incrementoPdfMarkRead;
      delete window.incrementoPdfOpenFind;
      delete window.incrementoSetAutoHighlightOnExtract;
      delete window.incrementoSetScrollToTopOnPageChange;
      delete window.incrementoSetPdfAppearanceMode;
      delete window.incrementoSetPdfHighlightDeleteButtons;
      delete window.incrementoReceivePageCards;
      delete window.incrementoReceivePdfHighlights;
      delete window.incrementoReceivePdfReadProgress;
      delete window.incrementoReceivePdfLimitStatus;
      delete window.incrementoReceivePdfBookmarks;
      delete window.incrementoUpdatePdfHighlightNote;
      delete window.incrementoReceivePdfSearchState;
    };
  }, [
    startViewer,
    refreshViewer,
    stageDocumentHighlights,
    setHighlights,
    cardIdRef,
    activeCvsRef,
    canvasARef,
    canvasBRef,
    finishHighlightColorPicker,
    applyDefaultHighlightColor,
    limitAwareNav,
    adjustZoom,
    limitAwareMarkRead,
    pageRef,
    updateHighlightNote,
    applyAutoHighlightSetting,
    applyScrollToTopOnPageChangeSetting,
    openFind,
    suppressScrollPersistence,
    snapshotMode,
  ]);

  // Workspace snapshots contain view settings only; annotations and content
  // remain with the document. A startup pending value survives host-page loads.
  useEffect(() => {
    window.incrementoPdfWorkspaceState = () => {
      const metrics = getPdfViewportMetrics(containerRef.current);
      return {
        card_id: Number(cardIdRef.current || 0), page: pageRef.current, zoom,
        scroll: metrics && metrics.maxOffset > 0
          ? clampScrollRatio((window.scrollY - metrics.pageTop) / metrics.maxOffset) : 0,
        controls: {collapsed: savedCollapsed, groups: {...controlVisibility},
          links: clickableLinks, appearance: appearanceMode},
      };
    };
    window.incrementoPdfRestoreWorkspace = state => {
      if (!state || state.card_id !== Number(cardIdRef.current || 0)) return;
      const controls = state.controls || {};
      if (typeof controls.collapsed === 'boolean') setControlsCollapsed(controls.collapsed);
      if (typeof controls.links === 'boolean') setClickableLinks(controls.links);
      if (['original', 'dark', 'night'].includes(controls.appearance)) setAppearanceMode(controls.appearance);
      const groups = controls.groups || {};
      setControlVisibility(current => Object.fromEntries(Object.keys(current).map(key => (
        [key, typeof groups[key] === 'boolean' ? groups[key] : current[key]]
      ))));
      setCompactPanel(null);
      window._incWorkspaceActive = state;
      window._incWorkspacePending = null;
    };
    if (window._incWorkspacePending) window.incrementoPdfRestoreWorkspace(window._incWorkspacePending);
    else if (window._incWorkspaceActive?.card_id === Number(cardIdRef.current || 0)) {
      window._incWorkspaceActive = window.incrementoPdfWorkspaceState();
    }
    return () => {
      delete window.incrementoPdfWorkspaceState;
      delete window.incrementoPdfRestoreWorkspace;
    };
  }, [appearanceMode, cardIdRef, clickableLinks, containerRef, savedCollapsed, controlVisibility,
    pageLinksDocument.generation, pageRef, zoom]);

  // ── Request card sources for current page ─────────────────────────────────
  useEffect(() => {
    if (!pdfDocRef.current || !cardIdRef.current) return;
    setPageCards([]);
    window.pycmd('incremento_get_page_cards:' + cardIdRef.current + ':' + page);
  }, [page, pdfDocRef, cardIdRef]);

  // ── Keyboard: Ctrl/Cmd+1–4 fill field / Ctrl/Cmd/Alt+H highlight ───────────────
  useEffect(() => {
    const idxFromShortcut = (e) => {
      const byCode = {
        Digit1: 0,
        Digit2: 1,
        Digit3: 2,
        Digit4: 3,
      };
      if (Object.prototype.hasOwnProperty.call(byCode, e.code)) {
        return byCode[e.code];
      }
      const n = parseInt(e.key, 10);
      if (Number.isNaN(n) || n < 1 || n > 4) return null;
      return n - 1;
    };

    const handler = (e) => {
      if (window._incrementoNativeReaderShortcuts || e.target?.closest?.('dialog')) return;
      // Ctrl/Cmd+H or Option/Alt+H — highlight current selection
      if (!e.shiftKey && (e.altKey || e.ctrlKey || e.metaKey) && e.code === 'KeyH') {
        if (!highlightSelectedText()) return;
        e.preventDefault();
        e.stopPropagation();
        return;
      }
      // Cmd/Ctrl+1–4 — fill Add Card field (+ auto-highlight if enabled)
      if (!(e.metaKey || e.ctrlKey)) return;
      const idx = idxFromShortcut(e);
      if (idx === null) return;

      // Prevent browser/app tab-switch behavior (notably Cmd+1 on macOS).
      e.preventDefault();
      e.stopPropagation();

      performExtraction(idx);
    };

    const highlightSelectedText = () => {
      const sel = window.getSelection();
      const tl = textLayerRef.current;
      if (window.document?.activeElement?.closest?.('dialog') || !sel || sel.isCollapsed || !sel.rangeCount
          || !tl?.contains(sel.getRangeAt(0).commonAncestorContainer)) return false;
      makeHighlight(sel);
      sel.removeAllRanges();
      return true;
    };

    const performExtraction = (idx) => {
      if (window.document?.activeElement?.closest?.('dialog')) return false;
      const selObj  = window.getSelection();
      const tl = textLayerRef.current;
      if (!tl || !selObj || !selObj.rangeCount || !isSelectionInside(selObj, tl)) return false;
      const formatted = selectionFormatted(selObj, tl);
      if (!formatted.text) return false;
      if (autoHighlightRef.current) makeHighlight(selObj);
      window.pycmd('incremento_fill_field:' + JSON.stringify({ idx, ...formatted }));
      return true;
    };

    window.incrementoHandleExtractShortcut = (idx) => {
      const n = Number(idx);
      if (!Number.isInteger(n) || n < 0 || n > 3) return false;
      return performExtraction(n);
    };
    window.incrementoHighlightPdfSelection = highlightSelectedText;

    window.addEventListener('keydown', handler, true);
    return () => {
      window.removeEventListener('keydown', handler, true);
      delete window.incrementoHandleExtractShortcut;
      delete window.incrementoHighlightPdfSelection;
    };
  }, [textLayerRef, makeHighlight]);

  // ── Copy cleaned selection from PDF text layer ─────────────────────────────
  useEffect(() => {
    const onCopy = (e) => {
      const tl = textLayerRef.current;
      const sel = window.getSelection();
      if (!tl || !sel || !sel.rangeCount || !isSelectionInside(sel, tl)) return;
      const cleaned = selectionCleaned(sel, tl);
      if (!cleaned) return;
      e.clipboardData?.setData('text/plain', cleaned);
      e.preventDefault();
    };
    document.addEventListener('copy', onCopy);
    return () => document.removeEventListener('copy', onCopy);
  }, [textLayerRef]);

  /* ── Render ────────────────────────────────────────────────────────────────── */
  const highlightsButton = (
    <button type="button" ref={highlightOpener} aria-expanded={showHighlightsPanel}
      title={tr('reader_show_highlights')}
      onClick={() => {
        if (!showHighlightsPanel && currentHighlightIndex >= 0) setHighlightPanelOffset(currentHighlightIndex);
        setShowHighlightsPanel(open => !open);
      }}>
      {!controlsCollapsed && '📑 '}{tr('reader_highlights_count', {count: highlights.length})}
    </button>
  );
  const bookActions = !readingOnly && queueNext?.cardId === pageLinksDocument.cardId ? queueNext : null;
  const planAction = bookActions?.plan;
  const toolbarTools = {
    contents: (<>
      <button type="button" disabled={!contentsReady} onClick={openContents}
        title={buttonHint('contents', tr('reader_contents_hint'))} aria-haspopup="dialog">
        {tr('reader_contents')}
      </button>
    </>),
    search: (<>
      <button type="button" onClick={openFind} title={buttonHint('search')}>{tr('reader_search')}</button>
    </>),
    page: (<>
      <button
        aria-label={tr("reader_previous_pdf_page")}
        title={buttonHint('previous')}
        onClick={() => limitAwareNav(-1)}
      >
        &#8592; {tr('reader_prev_short')}
      </button>
      {pageJumpEditing ? (
        <span style={{ minWidth: 170, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', gap: 6, fontSize: 15, fontWeight: 700 }}>
          <span>{tr('reader_pdf_page')}</span>
          <input
            ref={pageJumpInputRef}
            aria-label={tr("reader_pdf_page_number")}
            type="number"
            min="1"
            max={totalPages || undefined}
            value={pageJumpValue}
            onChange={(event) => setPageJumpValue(event.target.value)}
            onBlur={commitPageJump}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault();
                commitPageJump();
              } else if (event.key === 'Escape') {
                event.preventDefault();
                cancelPageJump();
              }
            }}
            style={{
              width: 64,
              height: 30,
              boxSizing: 'border-box',
              textAlign: 'center',
              fontSize: 15,
              fontWeight: 700,
              color: '#f4f4f5',
              background: 'rgba(255,255,255,0.08)',
              border: '1px solid rgba(180,180,180,0.46)',
              borderRadius: 8,
              outline: 'none',
            }}
          />
          <span>/ {totalPages}</span>
        </span>
      ) : (
        <button
          type="button"
          disabled={!totalPages}
          onClick={openPageJump}
          title={totalPages > 0 ? pageLocationTitle : undefined}
          style={{
            minWidth: 170,
            height: 32,
            padding: '0 8px',
            textAlign: 'center',
            fontSize: 15,
            fontWeight: 700,
            color: 'inherit',
            background: 'transparent',
            border: '1px solid transparent',
            borderRadius: 8,
            cursor: totalPages > 0 ? 'pointer' : 'default',
          }}
        >
          {pageLocationText}
        </button>
      )}
      <button
        aria-label={tr("reader_next_pdf_page")}
        title={buttonHint('next')}
        onClick={() => limitAwareNav(1)}
      >
        {tr('reader_next_short')} &#8594;
      </button>
    </>),
    zoom: (<>
      <button aria-label={tr("reader_zoom_out")} title={buttonHint('zoom_out')} onClick={() => adjustZoom(-1)}>
        &#8722;
      </button>
      {zoomInput}
      <button aria-label={tr("reader_zoom_in")} title={buttonHint('zoom_in')} onClick={() => adjustZoom(1)}>
        &#43;
      </button>
    </>),
    fit_width: (<>
      <button type="button" aria-label={tr('reader_fit_width')} title={tr('reader_fit_width_hint')}
        disabled={!totalPages} onClick={fitWidth}>{tr('reader_fit_width')}</button>
    </>),
    pdf_appearance: (<>
      <label htmlFor="pdf-appearance-mode" style={TOOLBAR_LABEL_STYLE}>
        {tr('reader_pdf_appearance')}
      </label>
      <select
        id="pdf-appearance-mode"
        aria-label={tr("reader_pdf_appearance")}
        title={tr("reader_pdf_appearance_hint")}
        value={appearanceMode}
        onChange={(event) => applyAppearanceMode(event.target.value)}
        style={{
          ...PDF_APPEARANCE_SELECT_STYLE,
          height: 32,
          minWidth: 104,
        }}
      >
        {PDF_APPEARANCE_MODES.map((mode) => (
          <option key={mode} value={mode} style={PDF_APPEARANCE_OPTION_STYLE}>
            {tr(`reader_pdf_appearance_${mode}`)}
          </option>
        ))}
      </select>
    </>),
    read_to_here: (<>
      <button
        title={buttonHint('mark_read', readPage > 0 ? tr('reader_read_to_page', {page: readPage}) : tr('reader_mark_read_to_here'))}
        style={{
          background:  readPage > 0 && page <= readPage ? 'rgba(34,197,94,0.3)' : 'transparent',
          border:      '1px solid rgba(34,197,94,0.6)', borderRadius: 8,
          color:       readPage > 0 && page <= readPage ? '#9ce7b7' : 'inherit',
          cursor:      'pointer', padding: '4px 10px', fontSize: 12,
          fontWeight:  readPage > 0 && page <= readPage ? 'bold' : 'normal',
        }}
        onClick={limitAwareMarkRead}
      >
        ✓ {tr('reader_read_to_here')}
      </button>
    </>),
    exact_read_marker: (<>
      <button
        title={showReadMarker ? tr("reader_move_exact_marker") : tr("reader_place_exact_marker")}
        aria-label={tr("reader_set_exact_marker")}
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          justifyContent: 'center',
          minWidth: 34,
          minHeight: 30,
          padding: '4px 10px',
          fontSize: 12,
          fontWeight: 400,
          borderRadius: 8,
          cursor: 'pointer',
          background: showReadMarker ? 'rgba(14,165,233,0.22)' : 'rgba(255,255,255,0.03)',
          color: showReadMarker ? 'rgb(125,211,252)' : 'inherit',
          border: showReadMarker ? '1px solid rgba(14,165,233,0.75)' : '1px solid rgba(180,180,180,0.32)',
          boxShadow: showReadMarker ? '0 0 0 1px rgba(14,165,233,0.12) inset' : 'none',
        }}
        onClick={limitAwareMarkReadAnchor}
      >
        {tr('reader_exact_read_marker')}
      </button>
    </>),
    links_back: (<>
      <button
        type="button"
        aria-pressed={clickableLinks}
        title={clickableLinks ? tr("reader_links_disable") : tr("reader_links_enable")}
        onClick={() => setClickableLinks(value => !value)}
        style={{
          background: clickableLinks ? 'rgba(59,130,246,0.22)' : 'rgba(255,255,255,0.03)',
          border: clickableLinks ? '1px solid rgba(96,165,250,0.78)' : '1px solid rgba(180,180,180,0.32)',
          borderRadius: 8,
          color: clickableLinks ? 'rgb(147,197,253)' : 'inherit',
          cursor: 'pointer',
          padding: '4px 10px',
          fontSize: 12,
          fontWeight: clickableLinks ? 700 : 400,
        }}
      >
        {tr('reader_links_state', { state: clickableLinks ? tr('reader_on') : tr('reader_off') })}
      </button>
      <button
        type="button"
        disabled={linkBackHistory.length === 0 && !documentBackAvailable}
        onClick={jumpBackFromPdfLink}
        title={linkBackHistory.length > 0 ? tr("reader_jump_back_page", { page: linkBackHistory.at(-1).page }) : tr("reader_jump_back_hint")}
        style={{
          background: 'rgba(255,255,255,0.03)',
          border: '1px solid rgba(180,180,180,0.32)',
          borderRadius: 8,
          color: 'inherit',
          cursor: linkBackHistory.length > 0 || documentBackAvailable ? 'pointer' : 'default',
          opacity: linkBackHistory.length > 0 || documentBackAvailable ? 1 : 0.48,
          padding: '4px 10px',
          fontSize: 12,
        }}
      >
        ↩ {tr('reader_jump_back')}
      </button>
    </>),
    page_links: (<>
      <PdfPageLinks linksState={pageLinksState} tr={tr} />
    </>),
    read_progress: (<>
      <span
        title={totalPages > 0 ? tr("reader_read_progress_pages", { read: readPage, total: totalPages }) : tr("reader_read_progress")}
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 8,
          padding: '6px 8px',
          borderRadius: 10,
          background: 'rgba(20,20,20,0.45)',
          border: '1px solid rgba(120,120,120,0.35)',
        }}
      >
        <span style={{ minWidth: 36, textAlign: 'right', fontWeight: 'bold', fontSize: 12 }}>
          {progressPct}%
        </span>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 3 }}>
          {Array.from({ length: progressSegments }).map((_, idx) => (
            <span
              key={idx}
              style={{
                width: 14,
                height: 20,
                borderRadius: 4,
                background: idx < filledSegments ? 'rgba(14,165,233,0.85)' : 'rgba(80,80,80,0.28)',
                border: idx < filledSegments ? '1px solid rgba(14,165,233,0.95)' : '1px solid rgba(130,130,130,0.55)',
                boxSizing: 'border-box',
              }}
            />
          ))}
        </span>
      </span>
    </>),
    annotation_style: (<>
      <label style={{display: 'inline-flex', alignItems: 'center', gap: 6}}>
        {tr('reader_annotation_style')}
        <select aria-label={tr('reader_annotation_style')} value={markStyle}
          title={tr('reader_annotation_style_help')}
          onChange={event => {
            markStyleRef.current = event.target.value;
            setMarkStyle(event.target.value);
          }}>
          {ANNOTATION_STYLES.map(style => <option key={style} value={style}>
            {tr(`reader_style_${style}`)}
          </option>)}
        </select>
      </label>
    </>),
    mark_selection: (<>
      <button type="button" onMouseDown={event => event.preventDefault()}
        title={buttonHint('highlight', tr('reader_annotation_style_help'))}
        onClick={() => makeHighlight(window.getSelection(), hlColorRef.current)}>
        {tr('reader_mark_selection')}
      </button>
    </>),
    default_annotation_color: (<>
      <button
        aria-label={tr('reader_default_annotation_color')}
        title={tr('reader_default_annotation_color_help')}
        onMouseDown={e => e.preventDefault()}
        onClick={() => openHighlightColorPicker(null, true)}
        style={{ background: 'transparent', border: '1px solid rgba(138,138,138,0.4)',
          color: '#ddd', borderRadius: 6, padding: '5px 8px', cursor: 'pointer' }}
      >
        <span aria-hidden="true" style={{ display: 'inline-block', width: 12, height: 12,
          background: highlightSolidColor(defaultHighlightColor), borderRadius: 3, marginRight: 6 }} />
        {tr('reader_default_annotation_color')}
      </button>
    </>),
    palette: (<>
      <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8, padding: '2px 4px' }}>
        {Object.keys(HL_COLORS).map(c => (
          <button
            key={c}
            aria-label={tr('reader_use_highlight_color', { color: tr(`reader_color_${c}`) })}
            aria-pressed={hlColor === c}
            title={tr('reader_highlight_color', { color: tr(`reader_color_${c}`) })}
            onMouseDown={(e) => {
              e.preventDefault();
            }}
            onClick={() => pickHighlightColor(c, true)}
            style={{
              background:  HL_SOLID[c],
              border:      hlColor === c ? '2px solid white' : '2px solid transparent',
              width: 22, height: 22, minHeight: 22,
              borderRadius: 6, padding: 0, cursor: 'pointer',
              boxShadow: hlColor === c ? '0 0 0 2px rgba(255,255,255,0.12)' : 'none',
            }}
          />
        ))}
      </span>
    </>),
    more_colors: (<>
      <button
        title={`${tr('reader_choose_annotation_color')} (${highlightSolidColor(hlColor)})`}
        onMouseDown={e => e.preventDefault()}
        onClick={() => openHighlightColorPicker()}
        style={{ background: 'transparent', border: '1px solid rgba(138,138,138,0.4)',
          color: '#ddd', borderRadius: 6, padding: '5px 8px', cursor: 'pointer' }}
      >
        <span aria-hidden="true" style={{ display: 'inline-block', width: 12, height: 12,
          background: highlightSolidColor(hlColor), borderRadius: 3, marginRight: 6 }} />
        {tr('reader_more_colors')}
      </button>
    </>),
    highlight_when_extracting: (<>
      <label style={{
        fontSize: 12,
        cursor: 'pointer',
        display: 'flex',
        alignItems: 'center',
        gap: 6,
        padding: '6px 10px',
        borderRadius: 999,
        background: 'rgba(255,255,255,0.04)',
        border: '1px solid rgba(255,255,255,0.08)',
      }}>
        <input
          type="checkbox"
          checked={autoHighlight}
          onChange={e => applyAutoHighlightSetting(e.target.checked)}
        />
        {tr('reader_highlight_when_extracting')}
      </label>
    </>),
    extract: (<>
      {!controlsCollapsed && <button type="button" title={buttonHint('extract')} onMouseDown={event => event.preventDefault()} onClick={() => window.incrementoHandleExtractShortcut?.(0)}>{tr('reader_extract')}</button>}
    </>),
    snapshot: (<>
      <PdfSnapshotButton mode={snapshotMode} tr={tr} onToggle={() => {
        paintPdfSnapshotPreview(snapPreviewRef.current, null);
        snapStartRef.current = null;
      }} />
    </>),
    show_highlights: (<>
      {!controlsCollapsed && highlightsButton}
    </>),
    bookmark: (<>
      {!controlsCollapsed && <button
        title={buttonHint('bookmark', tr('reader_bookmark_current'))}
        onClick={addBookmark}
      >
        &#9733; {tr('reader_bookmark')}
      </button>}
    </>),
    show_bookmarks: (<>
      <button
        title={tr("reader_show_bookmarks")}
        style={{
          background: showBookmarksPanel ? 'rgba(250,204,21,0.18)' : 'transparent',
          border: showBookmarksPanel ? '1px solid rgba(250,204,21,0.55)' : '1px solid #555',
          borderRadius: 8,
          color: showBookmarksPanel ? 'rgb(234,179,8)' : 'inherit',
          cursor: 'pointer',
          padding: '4px 10px',
          fontSize: 12,
          fontWeight: showBookmarksPanel ? 'bold' : 'normal',
        }}
        onClick={() => {
          refreshBookmarks();
          setShowBookmarksPanel(o => !o);
        }}
      >
        {tr('reader_bookmarks_count', { count: bookmarks.length })}
      </button>
    </>),
    review_due: (<>
      <button onClick={() => window.pycmd(`incremento_pdf_due_review:${cardIdRef.current}:${pageRef.current}`)}>
        &#x1F9E0; {tr('reader_review_due')}
      </button>
    </>),
    review_all: (<>
      {!controlsCollapsed && <button
        title={buttonHint('review_all', tr('reader_review_all_tooltip'))}
        onClick={() => window.pycmd(`incremento_pdf_review_all:${cardIdRef.current}:${pageRef.current}`)}
      >
        &#x25B6; {tr('reader_review_all')}
      </button>}
    </>),
    reading_limit: (<>
      <button onClick={() => window.pycmd(`incremento_pdf_limit_settings:${cardIdRef.current}`)}>
        &#x1F4D6; {tr('reader_reading_limit')}
      </button>
    </>),
    regenerate_cover: (<>
      <button onClick={() => window.pycmd(`incremento_pdf_regenerate_cover:${cardIdRef.current}`)}>
        {tr('reader_regenerate_cover')}
      </button>
    </>),
    open_all_in_browser: (<>
      <button
        title={tr("reader_open_all_cards")}
        onClick={() => window.pycmd('incremento_open_all_pdf_cards:' + cardIdRef.current)}
      >
        {tr('reader_open_all_in_browser')}
      </button>
    </>),
    page_cards: (<>
      {pageCards.length === 0 && (toolbarEdit || toolbar?.active) && (
        <button disabled>{tr('reader_page_cards_count', {count: 0})}</button>
      )}
      {pageCards.length > 0 && (
        <button
          title={plural('reader_page_cards_tooltip', pageCards.length)}
          onClick={() => window.pycmd('incremento_open_page_cards:' + JSON.stringify(
            pageCards
              .map((card) => Number(card.note_id || 0))
              .filter((noteId) => Number.isInteger(noteId) && noteId > 0),
          ))}
          style={{
            background:  'rgba(74,144,217,0.12)',
            border:      '1px solid rgba(74,144,217,0.6)', borderRadius: 8,
            color:       'rgb(74,144,217)', cursor: 'pointer',
            padding:     '4px 10px', fontSize: 12, fontWeight: 'bold',
          }}
        >
          &#x1F4C4; {tr('reader_page_cards_count', { count: pageCards.length })}
        </button>
      )}
    </>),
    add_card: (<>
      <button onClick={() => window.pycmd('incremento_open_add_card')}>
        &#43; {tr('reader_add_card')}
      </button>
    </>),
    finished_reading: !planAction && (<>
      <button
        title={tr("reader_finished_tooltip")}
        style={{
          background:  'transparent',
          border:      '1px solid rgba(220,50,50,0.45)', borderRadius: 8,
          color:       'rgba(220,70,70,0.9)', cursor: 'pointer',
          padding:     '4px 10px', fontSize: 12,
        }}
        onClick={() => {
          if (window.confirm(tr("reader_finished_confirm"))) {
            window.pycmd('incremento_pdf_finished:' + cardIdRef.current);
          }
        }}
      >
        ✓ {tr('reader_finished_reading')}
      </button>
    </>),
  };
  const allowCustom = !readingOnly && hasPdfCard;
  const layout = toolbarEdit?.layout ?? toolbar;
  const personal = allowCustom && !controlsCollapsed && layout?.active;
  const shown = toolbarEdit?.visible ?? controlVisibility;
  const editButton = (
    <button type="button" onClick={() => {
      const initial = toolbar ?? {items: Object.keys(toolbarTools), breaks: ['read_to_here', 'annotation_style', 'review_due']};
      setToolbarEdit({layout: {...initial, active: allowCustom}, selected: initial.items[0], visible: controlVisibility});
      if (controlsRef.current) controlsRef.current.scrollTop = 0;
    }} title={tr('reader_customize_controls')} style={{padding: '3px 9px'}}>
      {tr('reader_edit_toolbar')}
    </button>
  );

  function saveToolbar() {
    setControlVisibility(shown);
    if (allowCustom) {
      setToolbar(layout);
      window.pycmd('incremento_pdf_controls:' + JSON.stringify({cardId: Number(cardIdRef.current), toolbar: layout}));
    }
    setToolbarEdit(null);
    if (savedCollapsed) applyControlsCollapsed(false);
  }


  return (
    <div
      className={readingOnly ? 'incremento-pdf-reading-only' : undefined}
      onPointerDown={hideHighlightNote}
      style={{
        width: '100%',
        minHeight: '100vh',
        minWidth: minViewerWidth > 0 ? `${minViewerWidth}px` : undefined,
        paddingBottom: `${visibleControlsHeight}px`,
        background: pageAppearance.background,
      }}
    >
      <style>{`
        #pdf-controls { container-type: inline-size; max-height: min(50vh, 360px); overflow-y: auto; }
        #pdf-controls div, #pdf-controls span { min-width: 0; flex-wrap: wrap; }
        #pdf-controls button, #pdf-controls select { max-width: 100%; min-height: 28px; }
        #pdf-controls .reader-control-row { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; padding: 4px 0; }
        #pdf-controls .reader-control-cluster { display: inline-flex; align-items: center; gap: 5px; flex-wrap: wrap; }
        #pdf-controls .reader-zoom { margin-left: auto; }
        #pdf-controls .reader-primary-actions { border-bottom: 1px solid #454545; padding-bottom: 8px; }
        #pdf-controls .reader-mark-read { background: #17452e; border: 1px solid #328059; color: #9ce7b7; }
        #pdf-controls .reader-status-row { justify-content: space-between; font-size: 12px; color: #c8c8cf; }
        #pdf-controls .reader-essential-controls button:not(.reader-mark-read),
        #pdf-controls .reader-personal button:not([aria-pressed]),
        #pdf-controls .reader-expanded-group button:not([aria-pressed]) {
          background: #333338; border: 1px solid #62626a; border-radius: 6px; padding: 3px 8px;
        }
        #pdf-controls .reader-personal { padding: 8px 0; }
        #pdf-controls .reader-personal button { font-size: 12px; }
        #pdf-controls button:disabled { opacity: .48; }
        #pdf-controls button:focus-visible { outline: 2px solid #86caff; outline-offset: 1px; }
        #pdf-controls .reader-personal .reader-control-cluster > .reader-control-cluster button:enabled:hover,
        #pdf-controls .reader-essential-controls button:enabled:hover,
        #pdf-controls .reader-expanded-group button:enabled:hover { background-color: #474750; border-color: #92929c; }
        #pdf-controls .reader-essential-controls button[aria-expanded=true],
        #pdf-controls .reader-expanded-group button[aria-expanded=true],
        #pdf-controls .reader-status-row button[aria-pressed=true] { background: #20394f; border-color: #487da5; color: #bde2ff; }
        #pdf-controls .reader-essential-controls button.reader-quick-mark {
          background: #343438; border-color: #515157; font-weight: 600;
        }
        #pdf-controls .reader-quick-mark span { display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 6px; vertical-align: middle; }
        #pdf-controls .reader-status-row button { font-size: 12px; }

        #pdf-controls .reader-progress { display: flex; flex-direction: column; gap: 4px; min-width: 140px; color: #c8c8cf; }
        #pdf-controls .reader-progress-track { display: block; height: 4px; width: 100%; background: #444; border-radius: 3px; }
        #pdf-controls .reader-progress-track > span { display: block; height: 100%; background: #6bc694; border-radius: 3px; }
        #pdf-controls .reader-options { padding: 10px 0; }
        #pdf-controls .reader-expanded-rows { display: flex; flex-direction: column; gap: 6px; }
        #pdf-controls .reader-expanded-heading { color: #c7c7cd; font-size: 11px; font-weight: 600; line-height: 14px; }
        #pdf-controls .reader-expanded-group button, #pdf-controls .reader-expanded-group select { box-sizing: border-box; min-height: 28px; }
        #pdf-controls .reader-expanded-group button { height: 30px; font-size: 12px; }
        #pdf-controls .reader-expanded-body { display: flex; align-items: center; flex-wrap: wrap; gap: 8px 14px; }
        @container (max-width: 1050px) {
          #pdf-controls .reader-expanded-group { grid-template-columns: minmax(0, 1fr) !important; gap: 8px !important; }
        }
        #pdf-controls .reader-expanded-group button[aria-pressed='true'] { border-color: #70a9dc; }


        .incremento-pdf-reading-only #pdf-controls div,
        .incremento-pdf-reading-only #pdf-controls span { min-width: 0; flex-wrap: wrap; }
        #pdf-controls button:focus-visible,
        #pdf-controls input:focus-visible,
        #pdf-controls select:focus-visible,
        #pdf-controls [tabindex]:focus-visible,
        .incremento-pdf-highlight-controls-toggle:focus-visible {
          outline: 3px solid #60a5fa !important;
          outline-offset: 2px;
        }
        #pdf-controls select {
          color-scheme: dark;
        }
        #pdf-controls select option {
          color: #f4f4f5;
          background-color: #27272a;
        }
        @media (prefers-reduced-motion: reduce) {
          #pdf-controls *,
          #pdf-controls *::before,
          #pdf-controls *::after {
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            scroll-behavior: auto !important;
            transition-duration: 0.01ms !important;
          }
        }
      `}</style>

      {/* Controls */}
      <div
        id="pdf-controls"
        ref={controlsRef}
        role="toolbar"
        aria-label={tr("reader_pdf_controls")}
        style={{
          position: 'fixed',
          bottom: 0,
          left: 0,
          right: 0,
          zIndex: 50,
          width: '100vw',
          boxSizing: 'border-box',
          padding: '6px 8px 6px',
          userSelect: 'none',
          background: 'rgba(30, 30, 30, 0.96)',
          backdropFilter: 'blur(4px)',
          WebkitBackdropFilter: 'blur(4px)',
          borderTop: '1px solid rgba(130,130,130,0.35)',
          boxShadow: '0 -3px 10px rgba(0,0,0,0.28)',
        }}
      >

        {(coverage || passageUnavailable) && <div role="status" aria-live="polite" data-reader-coverage="true"
          style={{fontSize: 11, color: '#cbd5e1', width: '100%', flexBasis: '100%', padding: '2px 6px'}}>
          {coverage && (coverage.error ? tr('reader_coverage_unavailable') : tr('reader_coverage_summary', {
            viewed: Number(coverage.viewed_percent || 0).toFixed(1).replace(/\.0$/, ''),
            marked: Number(coverage.marked_percent || 0).toFixed(1).replace(/\.0$/, ''),
          }))}
          {passageUnavailable && ` · ${tr('reader_passage_unavailable')}`}
        </div>}
        {(bookActions?.label || planAction) && (
          <div className="reader-control-row">
            {bookActions.label && (
              <button type="button" onClick={() => window.pycmd?.(`incremento_pdf_read_next:${bookActions.cardId}`)}>
                {bookActions.label}
              </button>
            )}
            {planAction && (
              <button type="button" onClick={() => window.pycmd?.(
                `incremento_pdf_plan_completion:${bookActions.cardId}:${planAction.complete ? 1 : 0}`
              )}>
                {planAction.label}
              </button>
            )}
          </div>
        )}
        {controlsCollapsed && (
          <div className="reader-essential-controls">
            <div className="reader-control-row reader-navigation">
              <button type="button" disabled={!contentsReady} onClick={openContents}
                title={buttonHint('contents', tr('reader_contents_hint'))} aria-haspopup="dialog">{tr('reader_contents')}</button>
              <button type="button" onClick={openFind} title={buttonHint('search')}>{tr('reader_search')}</button>
              <span className="reader-control-cluster">
                <button aria-label={tr('reader_previous_pdf_page')} title={buttonHint('previous')} onClick={() => limitAwareNav(-1)}>← {tr('reader_prev_short')}</button>
                {pageJumpEditing ? (
                  <label className="reader-control-cluster">{tr('reader_pdf_page')}
                    <input ref={pageJumpInputRef} aria-label={tr('reader_pdf_page_number')} type="number"
                      min="1" max={totalPages || undefined} value={pageJumpValue}
                      onChange={event => setPageJumpValue(event.target.value)} onBlur={commitPageJump}
                      onKeyDown={event => {
                        if (event.key === 'Enter') { event.preventDefault(); commitPageJump(); }
                        else if (event.key === 'Escape') { event.preventDefault(); cancelPageJump(); }
                      }} style={{width: 64, minWidth: 0}} />
                    <span>/ {totalPages}</span>
                  </label>
                ) : <button type="button" disabled={!totalPages} onClick={openPageJump} title={pageLocationTitle}>{pageLocationText}</button>}
                <button aria-label={tr('reader_next_pdf_page')} title={buttonHint('next')} onClick={() => limitAwareNav(1)}>{tr('reader_next_short')} →</button>
              </span>
              <span className="reader-control-cluster reader-zoom">
                <button aria-label={tr('reader_zoom_out')} title={buttonHint('zoom_out')} onClick={() => adjustZoom(-1)}>−</button>
                {zoomInput}
                <button aria-label={tr('reader_zoom_in')} title={buttonHint('zoom_in')} onClick={() => adjustZoom(1)}>+</button>
                <button type="button" aria-label={tr('reader_fit_width')} title={tr('reader_fit_width_hint')}
                  disabled={!totalPages} onClick={fitWidth}>{tr('reader_fit_width')}</button>
              </span>
            </div>
            <div className="reader-control-row reader-primary-actions">
              <button type="button" className="reader-mark-read" aria-label={tr('reader_read_to_here')}
                title={buttonHint('mark_read')} aria-pressed={readPage > 0 && page <= readPage} onClick={limitAwareMarkRead}>✓ {tr('reader_read_to_here')}</button>
              {hasPdfCard && <>
                <button type="button" className="reader-quick-mark" aria-label={tr(`reader_style_${markStyle}`)}
                  aria-description={tr('reader_mark_selection')}
                  title={buttonHint('highlight', tr('reader_annotation_style_help'))}
                  onMouseDown={event => event.preventDefault()} onClick={() => makeHighlight(window.getSelection(), defaultHighlightColorRef.current)}>
                  <span aria-hidden="true" style={{background: highlightSolidColor(defaultHighlightColor)}} />
                  {tr(`reader_style_${markStyle}`)}
                </button>
                <button type="button" aria-expanded={compactPanel === 'annotation'} aria-controls="pdf-secondary-controls"
                  onClick={() => setCompactPanel(value => value === 'annotation' ? null : 'annotation')}>{tr('reader_annotate')}</button>
                {highlightsButton}
              </>}
              <button type="button" aria-label={tr('reader_extract')} onMouseDown={event => event.preventDefault()}
                title={buttonHint('extract')} onClick={() => window.incrementoHandleExtractShortcut?.(0)}>{tr('reader_extract')}</button>
              <button type="button" aria-label={tr('reader_bookmark')} title={buttonHint('bookmark', tr('reader_bookmark_current'))} onClick={addBookmark}>☆ {tr('reader_bookmark')}</button>
              {!readingOnly && <span className="reader-control-cluster">
                <button type="button" aria-label={tr('reader_review_all')} title={buttonHint('review_all', tr('reader_review_all_tooltip'))}
                  onClick={() => window.pycmd(`incremento_pdf_review_all:${cardIdRef.current}:${pageRef.current}`)}>{tr('reader_review_all')}</button>
                <button type="button" aria-label={tr('reader_review_cards')} aria-expanded={compactPanel === 'review'}
                  aria-controls="pdf-secondary-controls" onClick={() => setCompactPanel(value => value === 'review' ? null : 'review')}>▾</button>
              </span>}
            </div>
            <div className="reader-control-row reader-status-row">
              <span className="reader-control-cluster">
                <button type="button" aria-pressed={clickableLinks} onClick={() => setClickableLinks(value => !value)}
                  title={clickableLinks ? tr('reader_links_disable') : tr('reader_links_enable')}>
                  {tr('reader_links_state', {state: clickableLinks ? tr('reader_on') : tr('reader_off')})}
                </button>
                <button type="button" disabled={!linkBackHistory.length && !documentBackAvailable} onClick={jumpBackFromPdfLink}
                  title={linkBackHistory.length ? tr('reader_jump_back_page', {page: linkBackHistory.at(-1).page}) : tr('reader_jump_back_hint')}>
                  ↩ {tr('reader_jump_back')}
                </button>
                <PdfPageLinks linksState={pageLinksState} tr={tr} />
              </span>
              <span className="reader-progress" title={tr('reader_read_progress_pages', {read: readPage, total: totalPages})}>
                <span>{tr('reader_linear_progress', {percent: progressPct})}</span>
                <span className="reader-progress-track" role="progressbar" aria-label={tr('reader_read_progress')}
                  aria-valuemin="0" aria-valuemax="100" aria-valuenow={progressPct}><span style={{width: `${progressPct}%`}} /></span>
              </span>
              <button type="button" aria-expanded={compactPanel === 'more'} aria-controls="pdf-secondary-controls"
                onClick={() => setCompactPanel(value => value === 'more' ? null : 'more')}>{tr('reader_more')}</button>
              <button type="button" onClick={() => applyControlsCollapsed(false)} aria-expanded="false">{tr('reader_show_controls')}</button>
            </div>
          </div>
        )}
        {findOpen && (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8, marginBottom: 8, flexWrap: 'wrap' }}>
            <span style={{ color: '#d4d4d8', fontWeight: 600 }}>{tr('reader_find')}</span>
            <input
              ref={findInputRef}
              type="text"
              value={searchQuery}
              maxLength={200}
              onChange={(event) => {
                const value = event.target.value;
                suppressSearchSyncRef.current = false;
                searchQueryRef.current = value;
                setSearchQuery(value);
                setSearchHits([]);
                setActiveSearchHitIndex(-1);
                setSearchPending(!!value.trim());
              }}
              placeholder={tr("reader_search_pdf")}
              style={{
                width: 260,
                height: 32,
                padding: '0 10px',
                borderRadius: 8,
                border: '1px solid rgba(180,180,180,0.35)',
                background: 'rgba(255,255,255,0.08)',
                color: '#f5f5f5',
              }}
            />
            <span
              role="status"
              aria-live="polite"
              style={{ minWidth: 64, textAlign: 'center', color: '#a1a1aa', fontSize: 12 }}
            >
              {searchPending ? tr('reader_reference_searching') : searchQuery.trim()
                ? (searchHits.length ? tr('reader_search_position', { current: Math.max(0, activeSearchHitIndex + 1), total: searchHits.length })
                  : tr('reader_zero_results')) : ''}
            </span>
            <button
              type="button"
              disabled={!searchHits.length}
              onClick={() => window.pycmd('incremento_pdf_find_nav:' + JSON.stringify({ direction: -1 }))}
            >
              {tr('reader_prev_short')}
            </button>
            <button
              type="button"
              disabled={!searchHits.length}
              onClick={() => window.pycmd('incremento_pdf_find_nav:' + JSON.stringify({ direction: 1 }))}
            >
              {tr('reader_next_short')}
            </button>
            {findStartPage !== null && (
              <button
                type="button"
                disabled={Number(page) === Number(findStartPage)}
                onClick={returnToFindStartPage}
              >
                {tr('reader_return_to_search_page', { page: findStartPage })}
              </button>
            )}
            <button
              type="button"
              onClick={() => {
                setFindOpen(false);
                suppressSearchSyncRef.current = false;
                searchQueryRef.current = '';
                setSearchQuery('');
                setSearchHits([]);
                setActiveSearchHitIndex(-1);
                setSearchPending(false);
                setFindStartPage(null);
              }}
            >
              {tr('reader_close')}
            </button>
            <button
              type="button"
              onClick={() => window.pycmd('incremento_pdf_open_find_dialog')}
            >
              {tr('reader_all')}
            </button>
          </div>
        )}

        {/* ── Row 3: Daily reading limit ── */}
        {limitEnabled && (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10, marginBottom: 6, flexWrap: 'wrap' }}>
            <span
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: 8,
                padding: '4px 10px',
                borderRadius: 999,
                background: limitReached ? 'rgba(245,158,11,0.18)' : 'rgba(34,197,94,0.12)',
                border: limitReached ? '1px solid rgba(245,158,11,0.45)' : '1px solid rgba(34,197,94,0.35)',
                fontSize: 12,
                fontWeight: 600,
              }}
              title={tr("reader_daily_limit")}
            >
              <span>{tr('reader_today_pages', { used: limitUsed, total: limitTotal })}</span>
              <span style={{ opacity: 0.72 }}>•</span>
              <span>{tr('reader_remaining', { count: Math.max(0, limitRemaining) })}</span>
              <span style={{ opacity: 0.72 }}>•</span>
              <span>{tr(`reader_limit_${limitStatus?.enforcement_mode || 'warning'}`)}</span>
              {overrideEnabled && (
                <>
                  <span style={{ opacity: 0.72 }}>•</span>
                  <span style={{ color: 'rgb(96,165,250)' }}>{tr('reader_override_active')}</span>
                </>
              )}
            </span>
            {allowedMaxPage != null && (
              <span style={{ fontSize: 11, color: '#c8c8c8' }}>
                {tr('reader_stop_point', { page: allowedMaxPage })}
              </span>
            )}
          </div>
        )}

        {limitNotice && (
          <div
            role="status"
            aria-live="polite"
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: 8,
              marginBottom: 6,
              padding: '6px 10px',
              borderRadius: 8,
              background:
                limitNotice.kind === 'warning'
                  ? 'rgba(245,158,11,0.16)'
                  : limitNotice.kind === 'info'
                    ? 'rgba(59,130,246,0.15)'
                    : 'rgba(239,68,68,0.14)',
              border:
                limitNotice.kind === 'warning'
                  ? '1px solid rgba(245,158,11,0.40)'
                  : limitNotice.kind === 'info'
                    ? '1px solid rgba(59,130,246,0.40)'
                    : '1px solid rgba(239,68,68,0.40)',
              fontSize: 12,
            }}
          >
            <span>{limitNotice.text}</span>
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
              {limitNotice.kind === 'soft_lock' && !overrideEnabled && (
                <button onClick={requestLimitOverride}>
                  {tr('reader_override_today')}
                </button>
              )}
              <button onClick={clearLimitNotice}>
                {tr('reader_dismiss')}
              </button>
            </span>
          </div>
        )}

        {(!controlsCollapsed || compactPanel) && (
          <div id="pdf-secondary-controls">
            {controlsCollapsed && compactPanel === 'more' && <div className="reader-control-row reader-options">
              <select aria-label={tr("reader_pdf_appearance")} value={appearanceMode}
                onChange={(event) => applyAppearanceMode(event.target.value)} style={PDF_APPEARANCE_SELECT_STYLE}>
                {PDF_APPEARANCE_MODES.map(mode => <option key={mode} value={mode} style={PDF_APPEARANCE_OPTION_STYLE}>{tr(`reader_pdf_appearance_${mode}`)}</option>)}
              </select>
              {focusButton}
              {referenceToolbar}
              {editButton}
              <button type="button" onClick={limitAwareMarkReadAnchor} title={tr('reader_place_exact_marker')}>{tr('reader_exact_read_marker')}</button>
              {!readingOnly && <>
                <button type="button" onClick={() => window.pycmd(`incremento_pdf_limit_settings:${cardIdRef.current}`)}>{tr('reader_reading_limit')}</button>
                <button type="button" onClick={() => window.pycmd(`incremento_pdf_regenerate_cover:${cardIdRef.current}`)}>{tr('reader_regenerate_cover')}</button>
              </>}
            </div>}
            {!controlsCollapsed && <>
            {!toolbarEdit && (
              <div style={{ display: 'flex', justifyContent: 'flex-end', flexWrap: 'wrap', gap: 6, marginBottom: 4 }}>
                {focusButton}
                {referenceToolbar}
                {editButton}
                <button
                  type="button"
                  onClick={() => applyControlsCollapsed(true)}
                  aria-expanded="true"
                  title={tr("reader_minimize_controls")}
                  style={{
                    border: '1px solid rgba(180,180,180,0.35)',
                    background: 'rgba(255,255,255,0.04)',
                    color: 'rgba(235,235,235,0.82)',
                    padding: '2px 9px',
                    fontSize: 11,
                  }}
                >
                  {tr('reader_minimize_controls_label')}
                </button>
              </div>
            )}
            {(toolbarEdit || personal) && <PdfToolbarEditor
              tools={toolbarTools} tr={tr} layout={layout} edit={toolbarEdit} setEdit={setToolbarEdit}
              groups={CONTROL_GROUPS.filter(([key]) => pdfReaderGroups(readingOnly).includes(key))}
              allowCustom={allowCustom} onSave={saveToolbar} />}
        <div className="reader-expanded-rows" style={{marginBottom: 6}}>
          {!personal && shown.navigation && <div className="reader-expanded-group" role="group" aria-label={tr('reader_navigation')} style={TOOLBAR_GROUP_STYLE}>
            <span className="reader-expanded-heading">{tr('reader_navigation')}</span>
            <div className="reader-expanded-body">
            <div style={TOOLBAR_STACK_STYLE}>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
                {toolbarTools.contents}
                {toolbarTools.search}
                {toolbarTools.page}
              </span>
            </div>
            <span style={TOOLBAR_SEPARATOR_STYLE} />
            <div style={TOOLBAR_STACK_STYLE}>
              <span style={TOOLBAR_LABEL_STYLE}>{tr('reader_zoom')}</span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
                {toolbarTools.zoom}
                {toolbarTools.fit_width}
              </span>
            </div>
            <span style={TOOLBAR_SEPARATOR_STYLE} />
            <div style={TOOLBAR_STACK_STYLE}>
              {toolbarTools.pdf_appearance}
            </div>
            </div>
          </div>}

          {!personal && shown.reading && <div className="reader-expanded-group" role="group" aria-label={tr('reader_reading')} style={TOOLBAR_GROUP_STYLE}>
            <span className="reader-expanded-heading">{tr('reader_reading')}</span>
            <div className="reader-expanded-body">
            <div style={TOOLBAR_STACK_STYLE}>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                {toolbarTools.read_to_here}
                {toolbarTools.exact_read_marker}
                {toolbarTools.links_back}
                {toolbarTools.page_links}
                {readPage > 0 && (
                  <span style={{
                    fontSize: 11,
                    color: 'rgb(22,163,74)',
                    fontWeight: 'bold',
                    padding: '4px 8px',
                    borderRadius: 999,
                    background: 'rgba(22,163,74,0.12)',
                    border: '1px solid rgba(22,163,74,0.24)',
                  }}>
                    {tr('reader_read_range', { page: readPage })}
                  </span>
                )}
              </span>
            </div>
            <span style={TOOLBAR_SEPARATOR_STYLE} />
            {toolbarTools.read_progress}
            </div>
          </div>}
        </div>

            </>}
        {/* ── Row 4: Tools + card management ── */}
        <div className="reader-expanded-rows">
          {hasPdfCard && (controlsCollapsed ? compactPanel === 'annotation' : !personal && shown.annotation) && (
            <div className="reader-expanded-group" role="group" aria-label={tr('reader_annotation_capture')} style={TOOLBAR_GROUP_STYLE}>
              <span className="reader-expanded-heading">{tr('reader_annotation_capture')}</span>
            <div className="reader-expanded-body">
              <div style={TOOLBAR_STACK_STYLE}>
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                  {toolbarTools.annotation_style}
                  {toolbarTools.mark_selection}
                  {toolbarTools.default_annotation_color}
                  {toolbarTools.palette}
                  {toolbarTools.more_colors}
                  {toolbarTools.highlight_when_extracting}
                </span>
              </div>
              <span style={TOOLBAR_SEPARATOR_STYLE} />
              <div style={TOOLBAR_STACK_STYLE}>
                <span style={TOOLBAR_LABEL_STYLE}>{tr('reader_capture')}</span>
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                  {toolbarTools.extract}
                  {toolbarTools.snapshot}
                  {toolbarTools.show_highlights}
                  {toolbarTools.bookmark}
                  {toolbarTools.show_bookmarks}
                </span>
              </div>
            </div>
            </div>
          )}

          {!readingOnly && (controlsCollapsed ? compactPanel === 'review' : !personal && shown.review) && <div className="reader-expanded-group" role="group" aria-label={tr('reader_review_cards')} style={TOOLBAR_GROUP_STYLE}>
            <span className="reader-expanded-heading">{tr('reader_review_cards')}</span>
            <div className="reader-expanded-body">
            {hasPdfCard && (
              <>
                <div style={TOOLBAR_STACK_STYLE}>
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                    {toolbarTools.review_due}
                    {toolbarTools.review_all}
                    {toolbarTools.reading_limit}
                    {toolbarTools.regenerate_cover}
                  </span>
                </div>
                <span style={TOOLBAR_SEPARATOR_STYLE} />
                <div style={TOOLBAR_STACK_STYLE}>
                  <span style={TOOLBAR_LABEL_STYLE}>{tr('reader_cards')}</span>
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                    {toolbarTools.open_all_in_browser}
                    {toolbarTools.page_cards}
                    {toolbarTools.add_card}
                  </span>
                </div>
                {!planAction && (<>
                  <span style={TOOLBAR_SEPARATOR_STYLE} />
                  <div style={TOOLBAR_STACK_STYLE}>
                    <span style={TOOLBAR_LABEL_STYLE}>{tr('reader_status')}</span>
                    {toolbarTools.finished_reading}
                  </div>
                </>)}
              </>
            )}
            {!hasPdfCard && (
              <div style={TOOLBAR_STACK_STYLE}>
                <span style={TOOLBAR_LABEL_STYLE}>{tr('reader_cards')}</span>
                <button onClick={() => window.pycmd('incremento_open_add_card')}>
                  &#43; {tr('reader_add_card')}
                </button>
              </div>
            )}
            </div>
          </div>}
        </div>

          </div>
        )}

      </div>

      {/* Bookmarks panel */}
      {hasPdfCard && (controlsCollapsed || personal || shown.annotation) && showBookmarksPanel && (
        <div
          style={{
            position: 'fixed',
            top: 8,
            right: 12,
            width: 'min(420px, calc(100vw - 24px))',
            maxHeight: 'calc(100vh - var(--pdf-controls-height, 58px) - 24px)',
            boxSizing: 'border-box',
            overflowY: 'auto',
            background: 'rgba(25,25,25,0.97)',
            border: '1px solid rgba(250,204,21,0.40)',
            borderRadius: 8,
            boxShadow: '0 8px 20px rgba(0,0,0,0.35)',
            padding: 10,
            zIndex: 65,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
            <strong style={{ fontSize: 13 }}> {tr("reader_pdf_bookmarks")}</strong>
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
              <button onClick={addBookmark} style={{ fontSize: 12, padding: '1px 8px' }}>
                {tr('reader_add_current_page')}
              </button>
              <button onClick={() => setShowBookmarksPanel(false)} style={{ fontSize: 12, padding: '1px 8px' }}>
                {tr('reader_close')}
              </button>
            </span>
          </div>
          {bookmarks.length === 0 ? (
            <div style={{ fontSize: 12, opacity: 0.75 }}> {tr("reader_no_bookmarks")}</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              {bookmarks.map((bookmark) => (
                <div
                  key={bookmark.id}
                  style={{
                    border: '1px solid rgba(90,90,90,0.55)',
                    borderRadius: 6,
                    background: 'rgba(35,35,35,0.75)',
                    color: 'inherit',
                    padding: '8px 10px',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8, alignItems: 'center' }}>
                    <span style={{ fontSize: 12, fontWeight: 700 }}>
                      {bookmark.label || tr('reader_page_number', { page: bookmark?.location?.page || 1 })}
                    </span>
                    <span style={{ display: 'inline-flex', gap: 6, flexShrink: 0 }}>
                      <button
                        onClick={() => {
                          jumpToBookmark(bookmark);
                          setShowBookmarksPanel(false);
                        }}
                        style={{ fontSize: 11, padding: '1px 7px' }}
                      >
                        {tr('reader_jump')}
                      </button>
                      <button
                        onClick={() => deleteBookmark(bookmark.id)}
                        style={{
                          border: '1px solid rgba(220,70,70,0.55)',
                          borderRadius: 4,
                          background: 'rgba(220,70,70,0.12)',
                          color: 'rgba(248,113,113,0.95)',
                          cursor: 'pointer',
                          fontSize: 11,
                          padding: '1px 7px',
                        }}
                      >
                        {tr('reader_delete')}
                      </button>
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Highlights panel */}
      {hasPdfCard && (controlsCollapsed || personal || shown.annotation) && showHighlightsPanel && (
        <div className="pdf-highlights" role="region" aria-label={tr('reader_pdf_highlights')}
          onKeyDown={event => {
            if (event.key !== 'Escape') return;
            event.preventDefault();
            event.stopPropagation();
            if (confirmDeleteId != null) {
              highlightList.current?.querySelector('.remove[aria-expanded=true]')?.focus({preventScroll: true});
              setConfirmDeleteId(null);
            } else closeHighlightPanel();
          }}
          style={{
            position: 'fixed', top: 8, right: 12, zIndex: 60,
            width: 'min(520px, calc(100vw - 24px))',
            maxHeight: 'calc(100vh - var(--pdf-controls-height, 58px) - 24px)',
            overflowY: 'auto', display: 'flex', flexDirection: 'column',
            boxSizing: 'border-box', background: '#202124', color: '#edf0f4',
            border: '1px solid #494b50', borderRadius: 10, boxShadow: '0 8px 24px #0006',
          }}>
          <style>{`
            .pdf-highlights { font-size: 13px; overflow-wrap: anywhere; overscroll-behavior: contain; }
            .pdf-highlights header { padding: 10px 12px; border-bottom: 1px solid #45474d; flex: none; }
            .pdf-highlights .line { display: flex; flex-wrap: wrap; align-items: center; gap: 5px; }
            .pdf-highlights button, .pdf-highlights summary {
              background: transparent; border: 1px solid transparent; border-radius: 6px;
              color: #cbd1db; font-size: 12px; padding: 5px 7px; cursor: pointer; min-height: 28px;
              box-sizing: border-box; max-width: 100%;
            }
            .pdf-highlights button:hover, .pdf-highlights summary:hover { background: #41444a; color: white; }
            .pdf-highlights :focus-visible { outline: 2px solid #ffca69; outline-offset: 1px; }
            .pdf-highlights button:disabled { opacity: .5; cursor: default; }
            .pdf-highlights button[aria-pressed] { border-color: #50535a; }
            .pdf-highlights button[aria-pressed=true], .pdf-highlights button.card-action {
              background: #243f5c; border-color: #4376a8; color: #cce6ff;
            }
            .pdf-highlights button[aria-pressed=true]:hover, .pdf-highlights button.card-action:hover { background: #315377; }
            .pdf-highlights button.link { color: #a4d2ff; }
            .pdf-highlights button.remove { margin-inline-start: auto; }
            .pdf-highlights button.remove:hover, .pdf-highlights button.danger { color: #ffb8b8; background: #592e35; }
            .pdf-highlights article { background: #292b2f; border: 1px solid #404247; border-radius: 8px; padding: 9px 12px; }
            .pdf-highlights article + article { margin-top: 8px; }
            .pdf-highlights article[aria-current=true] { border-color: #81bfff; background: #233344; }
            .pdf-highlights .passage { line-height: 1.55; margin: 6px 0 10px; user-select: text; }
            .pdf-highlights .annotation { border-inline-start: 2px solid #8bb9e7; color: #bedcff; padding-inline-start: 10px; margin: 8px 0; }
            .pdf-highlights .entries { padding: 10px; overflow-y: auto; min-height: 90px; overscroll-behavior: contain; }
            @media (max-height: 560px) {
              .pdf-highlights .entries { overflow-y: visible; flex: none; }
            }
          `}</style>
          <header>
            <div className="line">
              <strong style={{fontSize: 15, marginInlineEnd: 'auto'}}>{tr('reader_pdf_highlights')}</strong>
              <button title={tr('reader_previous_highlight')} aria-label={tr('reader_previous_highlight')}
                disabled={!highlightsForPanel.length} onClick={() => moveHighlightCursor(-1)}>↑</button>
              <span role="status" aria-live="polite" style={{fontVariantNumeric: 'tabular-nums'}}>
                {currentHighlightIndex < 0 ? String(highlightsForPanel.length) : `${currentHighlightIndex + 1} / ${highlightsForPanel.length}`}
              </span>
              <button title={tr('reader_next_highlight')} aria-label={tr('reader_next_highlight')}
                disabled={!highlightsForPanel.length} onClick={() => moveHighlightCursor(1)}>↓</button>
              <button ref={closeHighlightsButton} autoFocus aria-keyshortcuts="Escape" onClick={closeHighlightPanel}>{tr('reader_close')}</button>
            </div>
            <div className="line" style={{marginTop: 7}}>
              <button aria-pressed={highlightsScope === 'all'} onClick={() => setHighlightsScope('all')}>{tr('reader_whole_pdf')}</button>
              <button aria-pressed={highlightsScope === 'page'} onClick={() => setHighlightsScope('page')}>{tr('reader_this_page')}</button>
              <button aria-pressed={highlightsNotesOnly} onClick={() => setHighlightsNotesOnly(value => !value)}>
                {tr('reader_notes_only')}
              </button>
            </div>
            <div className="line" style={{marginTop: 4}}>
              {!readingOnly && <button className="link" onClick={() => window.pycmd('incremento_pdf_hl_bulk_cards')}
                disabled={!missingCardHighlightCount}
                title={missingCardHighlightCount ? plural('reader_create_missing_tooltip', missingCardHighlightCount) : tr('reader_no_unlinked_highlights')}>
                {tr('reader_create_missing_cards', {count: missingCardHighlightCount})}
              </button>}
              <details style={{marginInlineStart: 'auto'}}>
                <summary>{tr('reader_pdf_tools')}</summary>
                <div className="line">
                  <button onClick={() => window.pycmd?.('incremento_pdf_annotations')}>{tr('reader_pdf_sync_title')}</button>
                  <button className="incremento-pdf-highlight-controls-toggle" title={tr('reader_highlight_controls_hint')}
                    onClick={() => {
                      setShowHighlightControls(value => !value);
                      deactivateHighlightResize();
                      setHighlightColorPopover(null);
                      hideHighlightNote();
                      setFocusedHighlightId(null);
                      closeHighlightPanel();
                    }}>
                    {tr(showHighlightControls ? 'reader_hide_highlight_controls' : 'reader_show_highlight_controls')}
                  </button>
                </div>
              </details>
            </div>
            {highlightsForPanel.length > 50 && <nav className="line" style={{justifyContent: 'space-between'}}>
              <button disabled={!highlightPanelPage.start} onClick={() => setHighlightPanelOffset(highlightPanelPage.previous)}>
                {tr('reader_previous_page')}
              </button>
              <span>{highlightPanelPage.start + 1}–{highlightPanelPage.end} / {highlightsForPanel.length}</span>
              <button disabled={highlightPanelPage.end === highlightsForPanel.length} onClick={() => setHighlightPanelOffset(highlightPanelPage.next)}>
                {tr('reader_next_page')}
              </button>
            </nav>}
          </header>
          <div className="entries" ref={highlightList}>
            {!highlightsForPanel.length && <div role="status" style={{padding: 10}}>
              {highlightsNotesOnly
                ? (highlightsScope === 'page' ? tr('reader_no_highlight_notes_page') : tr('reader_no_highlight_notes'))
                : tr(highlightsScope === 'page' ? 'reader_empty_highlight_page' : 'reader_no_highlights')}
              {sortedHighlights.length > 0 && <div><button className="link" onClick={() => {
                setHighlightsScope('all');
                setHighlightsNotesOnly(false);
              }}>{tr('reader_reset_filters')}</button></div>}
            </div>}
            {highlightsForPanel.slice(highlightPanelPage.start, highlightPanelPage.end).map((hl) => {
                const note = String(hl.note || '').trim();
                const hasNote = hasAnnotationNote(hl);
                const excerpt = String(hl.text || tr('reader_no_text')).trim();
                const linkedNoteId = Number(hl.linked_note_id || 0);
                const hasLinkedCard = Number.isInteger(linkedNoteId) && linkedNoteId > 0;
                const isActive = String(hl.id || '') === String(activeHighlightId || '');
                const preview = hl.color === 'snapshot' && (
                  previewMaxPage != null && hl.page > previewMaxPage ? tr('reader_link_preview_limit') :
                  pdfDocRef.current && renderInfo.cardId === cardIdRef.current ?
                    <PdfSnapshotPreview key={contentsGenerationRef.current} doc={pdfDocRef.current}
                      page={hl.page} rect={hl.rects?.[0]} tr={tr} /> : tr('reader_link_preview_loading')
                );
                const expanded = expandedExcerpts.has(hl.id);
                const long = excerpt.length > 360;
                const annotation = hasNote && (
                  <div className="annotation">
                    <AnnotationNote note={note} html={hl.note_html} onOpenLink={url => window.pycmd(
                      'incremento_pdf_open_link:' + JSON.stringify({cardId: cardIdRef.current, url}))} />
                  </div>
                );
                return (
                  <article key={hl.id} aria-current={isActive ? 'true' : undefined}>
                    <div className="line">
                      <span style={{width: 10, height: 10, borderRadius: '50%', background: highlightSolidColor(hl.color),
                        border: '1px solid #ffffff55'}} />
                      <button className="link" onClick={() => jumpToHighlight(hl, {closePanel: true})}>
                        {tr('reader_go_to_page', {page: hl.page || 1})}
                      </button>
                      {hl.color === 'snapshot' && typeof preview !== 'string' && <span>{tr('reader_snapshot')} · {tr('reader_zoom_in')}</span>}
                    </div>
                    <div className="passage">
                      {highlightsNotesOnly && annotation}
                      {preview || <>
                        <span dir="auto">{long && !expanded ? excerpt.slice(0, 360).replace(/[\uD800-\uDBFF]$/, '').trimEnd() + '…' : excerpt}</span>
                        {long && <button className="link" aria-expanded={expanded}
                          onClick={() => setExpandedExcerpts(previous => {
                            const next = new Set(previous);
                            if (next.has(hl.id)) next.delete(hl.id);
                            else next.add(hl.id);
                            return next;
                          })}>{tr(expanded ? 'reader_show_less' : 'reader_show_more')}</button>}
                      </>}
                      {!highlightsNotesOnly && annotation}
                    </div>
                    <div className="line">
                      {!readingOnly && <button className="card-action"
                        title={tr(hasLinkedCard ? 'reader_preview_linked_card' : 'reader_prefill_card')}
                        onClick={() => window.pycmd(hasLinkedCard ? `incremento_open_card:${linkedNoteId}`
                          : 'incremento_pdf_hl_card:' + JSON.stringify({id: hl.id}))}>
                        {tr(hasLinkedCard ? 'reader_preview_card' : 'reader_create_card')}
                      </button>}
                      <button title={tr(hasNote ? 'reader_edit_note_tooltip' : 'reader_add_note_tooltip')}
                        onClick={() => editHighlightNote(hl.id)}>
                        {tr(hasNote ? 'reader_edit_note' : 'reader_add_note')}
                      </button>
                      {hl.color !== 'snapshot' && <button title={tr('reader_choose_annotation_color')}
                        aria-label={tr('reader_choose_annotation_color')} onClick={() => openHighlightColorPicker(hl)}>
                        {tr('reader_color')}
                      </button>}
                      <button className="remove" aria-expanded={confirmDeleteId === hl.id}
                        onClick={() => setConfirmDeleteId(confirmDeleteId === hl.id ? null : hl.id)}>
                        {tr(confirmDeleteId === hl.id ? 'reader_cancel' : 'reader_delete')}
                      </button>
                    </div>
                    {confirmDeleteId === hl.id && <div className="line" style={{marginTop: 6, justifyContent: 'flex-end'}}>
                      <button className="danger" onClick={event => {
                        const row = event?.currentTarget.closest('article');
                        const neighbor = row?.nextElementSibling || row?.previousElementSibling;
                        (neighbor?.querySelector('button') || closeHighlightsButton.current)?.focus({preventScroll: true});
                        setConfirmDeleteId(null);
                        deleteHighlight(hl.id);
                      }}>{tr('reader_delete_highlight')}</button>
                    </div>}
                  </article>
                );
            })}
          </div>
        </div>
      )}

      {error && (
        <div
          role="alert"
          aria-live="assertive"
          style={{ color: '#fca5a5', padding: '12px 16px', textAlign: 'center' }}
        >
          <p>{tr(error)}</p>
          {error === 'reader_load_error' && !readingOnly && (
            <button type="button"
              onClick={() => window.pycmd?.(`incremento_pdf_repair_missing:${cardIdRef.current}`)}>
              {tr('reader_choose_replacement_pdf')}
            </button>
          )}
        </div>
      )}

      {colorPopoverHighlight && (
        <div
          ref={highlightColorPopoverRef}
          className="incremento-pdf-highlight-color-popover"
          role="dialog"
          aria-label={tr('reader_annotation_appearance')}
          style={{ position: 'fixed', zIndex: 130,
            left: Math.max(8, Math.min(highlightColorPopover.x - 124, window.innerWidth - 256)),
            top: Math.max(8, Math.min(highlightColorPopover.y + 16, window.innerHeight - 310)),
            width: 248, maxWidth: 'calc(100vw - 16px)', boxSizing: 'border-box',
            maxHeight: 'calc(100vh - 16px)', overflowY: 'auto',
            padding: 10, borderRadius: 10, background: '#1f2937', color: '#f9fafb',
            border: '1px solid #64748b', boxShadow: '0 4px 16px rgba(0,0,0,0.35)' }}
        >
          <style>{`.incremento-pdf-highlight-color-popover button:focus-visible {
            outline: 2px solid #fff; outline-offset: 2px;
          }`}</style>
          {annotationStyle(colorPopoverHighlight) !== null && <>
            <div style={{fontSize: 12, marginBottom: 6}}>{tr('reader_annotation_style')}</div>
            <div role="group" aria-label={tr('reader_annotation_style')}
              style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 4, marginBottom: 10}}>
              {ANNOTATION_STYLES.map(style => <button key={style} type="button"
                aria-label={tr(`reader_style_${style}`)} title={tr(`reader_style_${style}`)} aria-pressed={annotationStyle(colorPopoverHighlight) === style}
                onClick={() => restyleHighlight(colorPopoverHighlight.id, style)}
                style={{display: 'flex', alignItems: 'center', gap: 6, minHeight: 34,
                  padding: '5px 6px', fontSize: 12, cursor: 'pointer', color: 'inherit', borderRadius: 5,
                  background: annotationStyle(colorPopoverHighlight) === style ? '#334155' : 'transparent',
                  border: annotationStyle(colorPopoverHighlight) === style ? '1px solid #93c5fd' : '1px solid #64748b'}}>
                <span aria-hidden="true" style={{fontSize: 16, lineHeight: '22px',
                  background: style === 'highlight' ? highlightSolidColor(colorPopoverHighlight.color) : 'transparent',
                  color: style === 'highlight' ? '#111827' : 'inherit',
                  textDecorationLine: style === 'highlight' ? 'none' : style === 'strikeout' ? 'line-through' : 'underline',
                  textDecorationStyle: style === 'squiggly' ? 'wavy' : ['dashed', 'dotted'].includes(style) ? style : 'solid',
                  textDecorationColor: highlightSolidColor(colorPopoverHighlight.color), textUnderlineOffset: 3}}>Aa</span>
                {tr(`reader_style_${style}`)}
              </button>)}
            </div>
          </>}
          <div style={{ fontSize: 12, marginBottom: 8 }}>{tr('reader_choose_annotation_color')}</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
            {Object.keys(HL_COLORS).map(color => (
              <button key={color} type="button"
                title={tr('reader_highlight_color', { color: tr(`reader_color_${color}`) })}
                aria-label={tr('reader_highlight_color', { color: tr(`reader_color_${color}`) })}
                aria-pressed={highlightSolidColor(colorPopoverHighlight.color) === highlightSolidColor(color)}
                onClick={() => {
                  recolorHighlight(colorPopoverHighlight.id, color);
                  deactivateHighlightResize();
                  setHighlightColorPopover(null);
                }}
                style={{ width: 24, height: 24, minWidth: 24, padding: 0,
                  background: highlightSolidColor(color), border: '1px solid rgba(255,255,255,0.6)',
                  borderRadius: '50%', color: '#111827', cursor: 'pointer' }}
              >{highlightSolidColor(colorPopoverHighlight.color) === highlightSolidColor(color) ? '✓' : ''}</button>
            ))}
          </div>
          <button type="button" onClick={() => {
            openHighlightColorPicker(colorPopoverHighlight);
            deactivateHighlightResize();
            setHighlightColorPopover(null);
          }} style={{ marginTop: 8, padding: '2px 6px', background: 'transparent',
            border: '1px solid #94a3b8', borderRadius: 4, color: 'inherit', cursor: 'pointer', fontSize: 12 }}>
            {tr('reader_more_colors')}
          </button>
        </div>
      )}

      {showHighlightControls && !colorPopoverHighlight && (
        <PdfHighlightTooltip tooltip={highlightTooltip} />
      )}

      <PdfLinkPreview containerRef={containerRef} pdfDocRef={pdfDocRef}
        links={linkAnnotations} tlLeft={renderInfo.tlLeft} sourcePage={page}
        documentToken={contentsGenerationRef.current} snapshotMode={snapshotMode} disabled={!!resizingHighlightId}
        maxPage={previewMaxPage}
        pageLabels={pageLabels} appearance={pageAppearance} tr={tr}
        zoom={linkPreviewZoom} onZoom={applyLinkPreviewZoom}
        size={linkPreviewSize} onResize={applyLinkPreviewSize} />

      <div style={{display: 'flex', alignItems: 'flex-start'}}>
      {/* Canvas wrapper */}
      <div
        id="pdf-canvas-wrapper"
        ref={containerRef}
        onClick={activateHighlightFromPageClick}
        onMouseMove={hoverHighlightAtClientPoint}
        onMouseLeave={leaveHighlightHover}
        style={{
          position: 'relative',
          display: 'block',
          flex: 1,
          minWidth: minViewerWidth || 0,
          textAlign: 'center',
          background: pageAppearance.background,
        }}
      >
        <canvas ref={canvasARef} id="pdf-canvas-a"
          style={{
            display: 'block',
            margin: '0 auto',
            pointerEvents: 'none',
            filter: pageAppearance.filter,
          }} />
        <canvas ref={canvasBRef} id="pdf-canvas-b"
          style={{ display: 'none', position: 'absolute', top: 0, left: '50%',
                   transform: 'translateX(-50%)', pointerEvents: 'none',
                   filter: pageAppearance.filter }} />

        {showReadMarker && readMarkerRect && (
          <div
            style={{
              position: 'absolute',
              top: Math.max(8, (readMarkerRect.y * renderInfo.scale) + ((readMarkerRect.h * renderInfo.scale) / 2) - 18),
              left: Math.max(8, renderInfo.tlLeft + (readMarkerRect.x * renderInfo.scale) - 178),
              zIndex: 4,
              display: 'inline-flex',
              alignItems: 'center',
              gap: 10,
              padding: '10px 12px 10px 10px',
              borderRadius: 14,
              background: 'linear-gradient(135deg, rgba(8,145,178,0.96), rgba(14,116,144,0.96))',
              color: '#ecfeff',
              fontSize: 12,
              fontWeight: 800,
              letterSpacing: '0.05em',
              textTransform: 'uppercase',
              border: '1px solid rgba(103,232,249,0.6)',
              boxShadow: '0 10px 24px rgba(0,0,0,0.28)',
              pointerEvents: 'none',
            }}
            title={readAnchor?.text ? tr('reader_stopped_at', { text: readAnchor.text }) : tr('reader_stopping_page', { page: readPage })}
          >
            <span style={{ fontSize: 26, lineHeight: 1 }}>↦</span>
            <span>{tr('reader_read_marker')}</span>
          </div>
        )}

        {showReadMarker && !readMarkerRect && (
          <div
            style={{
              position: 'absolute',
              top: 18,
              left: Math.max(10, renderInfo.tlLeft - 6),
              zIndex: 4,
              display: 'inline-flex',
              alignItems: 'center',
              gap: 10,
              padding: '10px 12px 10px 10px',
              borderRadius: 14,
              background: 'linear-gradient(135deg, rgba(8,145,178,0.96), rgba(14,116,144,0.96))',
              color: '#ecfeff',
              fontSize: 12,
              fontWeight: 800,
              letterSpacing: '0.05em',
              textTransform: 'uppercase',
              border: '1px solid rgba(103,232,249,0.6)',
              boxShadow: '0 10px 24px rgba(0,0,0,0.28)',
              pointerEvents: 'none',
            }}
            title={tr('reader_stopping_page', { page: readPage })}
          >
            <span style={{ fontSize: 26, lineHeight: 1 }}>↦</span>
            <span>{tr('reader_read_marker')}</span>
          </div>
        )}

        <div
          id="pdf-link-layer"
          aria-hidden={!clickableLinks}
          style={{
            position: 'absolute',
            inset: 0,
            zIndex: 3,
            pointerEvents: 'none',
          }}
        >
          {linkAnnotations.map((link, index) => (
            <button
              key={`${link.kind}-${link.url || link.targetPage || ''}-${index}`}
              type="button"
              data-pdf-link-index={index}
              tabIndex={clickableLinks ? 0 : -1}
              aria-label={link.label || (link.kind === 'external' ? tr('reader_open_external_link') : tr('reader_go_to_page', { page: link.targetPage }))}
              title={link.label || (link.kind === 'external' ? link.url : tr('reader_go_to_page', { page: link.targetPage }))}
              onClick={(event) => activatePdfLink(event, link)}
              style={{
                position: 'absolute',
                left: renderInfo.tlLeft + link.left,
                top: link.top,
                width: link.width,
                height: link.height,
                minWidth: 0,
                minHeight: 0,
                margin: 0,
                padding: 0,
                borderRadius: 2,
                border: clickableLinks ? '1px solid rgba(59,130,246,0.42)' : 'none',
                background: clickableLinks ? 'rgba(59,130,246,0.07)' : 'transparent',
                color: 'transparent',
                cursor: clickableLinks ? 'pointer' : 'text',
                pointerEvents: clickableLinks ? 'auto' : 'none',
              }}
            />
          ))}
        </div>

        <PdfSelectionLayer
          language={language}
          textLayerRef={textLayerRef}
          renderInfo={renderInfo}
          onTextClick={activateHighlightAtClientPoint}
          controlsRef={controlsRef}
          markColor={hlColor}
          onMarkSelection={showHighlightControls ? () => makeHighlight(window.getSelection(), hlColor) : null}
          onAnnotateSelection={showHighlightControls ? () => makeHighlight(window.getSelection(), hlColor, true) : null}
        />

        <HighlightLayer
          nativeHighlightsVisible={nativeHighlightsVisible}
          showHighlightControls={showHighlightControls}
          showHighlightDeleteButtons={showHighlightDeleteButtons}
          language={language}
          pageHighlights={pageHighlights}
          renderInfo={renderInfo}
          deleteHighlight={deleteHighlight}
          editHighlightNote={editHighlightNote}
          editHighlightColor={openHighlightColorPicker}
          activateHighlightResize={activateHighlightResize}
          resizingHighlightId={resizingHighlightId}
          beginHighlightResize={beginHighlightResize}
          moveHighlightResize={moveHighlightResize}
          endHighlightResize={endHighlightResize}
          cancelHighlightResize={cancelHighlightResize}
          focusedHighlightId={focusedHighlightId}
        />
        <PdfSnapshotLayer mode={snapshotMode} previewRef={snapPreviewRef}
          onStart={handleSnapStart} onMove={handleSnapMove} onEnd={handleSnapEnd} />

        <div
          ref={textLayerRef}
          id="pdf-text-layer"
          style={{
            position: 'absolute', top: 0, left: 0,
            overflow: 'hidden', lineHeight: 1, zIndex: 2,
            pointerEvents: 'auto',
            userSelect: 'text', WebkitUserSelect: 'text',
            cursor: 'text',
          }}
        />
      </div>
      <PdfWritingMargin linksState={pageLinksState} tr={tr}
        textLayer={textLayerRef} wrapper={containerRef} renderInfo={renderInfo} />
      </div>

    </div>
  );
}
