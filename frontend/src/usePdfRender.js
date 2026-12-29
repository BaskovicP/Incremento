import {PDF_IMAGE_CANVAS_BYTES, PDF_SNAPSHOT_MAX_PIXELS, pdfCanvasPlan} from './pdfRenderBudget.mjs';
import {cropPdfSnapshot} from './pdfSnapshot.mjs';
/**
 * usePdfRender — custom hook encapsulating the PDF.js rendering pipeline.
 *
 * Manages: canvas double-buffering, text layer, zoom, navigation, and
 * read-progress tracking. Does NOT touch highlights (caller's concern).
 *
 * The caller can publish document overlays with the first displayed canvas.
 */

import { useCallback, useEffect, useRef, useState } from 'react';
import { flushSync } from 'react-dom';
import { resolvePdfAnnotationLink } from './pdfLinks.mjs';
import { normalizePdfPageLabels, pdfPageLabelsMessage } from './pdfPageLabels.mjs';
import { annotatePdfTextStyles } from './pdfTextSelection.mjs';
import { loadPdfContents } from './pdfContents.mjs';
import { createPdfByteRangeTransport } from './pdfByteRanges.mjs';
import { createPdfPageWindow } from './pdfPageWindow.mjs';
import { pdfPageTextSource } from './pdfTextCache.mjs';
import { retainPdfPage, releasePdfPage } from './pdfPageResources.mjs';

const DEFAULT_WORKER_SRC = '/_addons/incremento/web/pdfjs/pdf.worker.min.js';
const ZOOM_STEP = 0.1;
const ZOOM_MIN  = 0.25;
const ZOOM_MAX  = 4.0;
const POLL_MS   = 100;
const POLL_MAX  = 20;

function resolveWorkerSrc(rawWorkerSrc) {
  const fallback = DEFAULT_WORKER_SRC;
  const candidate = String(rawWorkerSrc || fallback).trim();
  if (!candidate) {
    return fallback;
  }
  try {
    return new URL(candidate, window.location.href).toString();
  } catch (_err) {
    return fallback;
  }
}

export function usePdfRender() {
  const [page,       setPage]       = useState(1);
  const [totalPages, setTotalPages] = useState(0);
  const [pageLabels, setPageLabels] = useState(null);
  const [zoom,       setZoom]       = useState(1.0);
  const [error,      setError]      = useState('');
  const [renderInfo, setRenderInfo] = useState({ scale: 1, tlLeft: 0 });
  const [readPage,   setReadPage]   = useState(0);
  const [linkAnnotations, setLinkAnnotations] = useState([]);
  const [contents, setContents] = useState([]);
  const [contentsReady, setContentsReady] = useState(false);

  const pdfDocRef          = useRef(null);
  const busyRef            = useRef(false);
  const activeCvsRef       = useRef('a');
  const cardIdRef          = useRef(null);
  const filenameRef        = useRef(null);
  const pageRef            = useRef(1);
  const zoomRef            = useRef(1.0);
  const lastScaleRef       = useRef(1);
  const readPageRef        = useRef(0);
  const canvasARef         = useRef(null);
  const canvasBRef         = useRef(null);
  const containerRef       = useRef(null);
  const textLayerRef       = useRef(null);
  const renderSequenceRef  = useRef(0);
  const loadSequenceRef    = useRef(0);
  const loadingTaskRef     = useRef(null);
  const loadMetadataRef    = useRef(null);
  const documentDisplayRef = useRef(null);
  const pageWindowRef      = useRef(null);

  const pendingRenderRef   = useRef(null);
  const renderTaskRef      = useRef(null);
  const snapshotTaskRef    = useRef(null);
  const workerPollRef      = useRef(null);

  // Refs track the requested destination; React state describes the last
  // displayed page. A delayed state effect must not rewind queued navigation.
  const retireRender = useCallback(() => {
    ++renderSequenceRef.current;
    pendingRenderRef.current = null;
    pageWindowRef.current?.pause();
    try { renderTaskRef.current?.cancel(); } catch (_) {}
    snapshotTaskRef.current?.cancel();
    if (textLayerRef.current?._cancelTextLayer) {
      textLayerRef.current._cancelTextLayer();
      textLayerRef.current._cancelTextLayer = null;
    }
  }, []);

  useEffect(() => () => {
    ++loadSequenceRef.current;
    retireRender();
    clearInterval(workerPollRef.current);
    pageWindowRef.current?.dispose();
    pdfDocRef.current = null;
    try { loadingTaskRef.current?.destroy()?.catch(() => {}); } catch (_) {}
  }, [retireRender]);

  useEffect(() => {
    const document = window.document;
    if (!document?.addEventListener) return;
    const changed = () => pageWindowRef.current?.setVisible(!document.hidden);
    document.addEventListener('visibilitychange', changed);
    return () => document.removeEventListener('visibilitychange', changed);
  }, []);

  /* ── Text layer (PDF.js 4.x) ──────────────────────────────────────────────── */
  // The page wrapper grows with zoom. Measure the viewport so that growth
  // cannot feed back into subsequent zoom or fit-width calculations.
  const readerWidth = useCallback(() => {
    const viewport = window.document?.documentElement?.clientWidth || window.innerWidth
      || containerRef.current?.offsetWidth || 800;
    const margin = window.document?.getElementById?.('pdf-writing-margin')?.offsetWidth || 0;
    return Math.max(100, viewport - margin);
  }, []);

  const centerTextLayer = useCallback(width => {
    const left = Math.max(0, Math.round((readerWidth() - width) / 2));
    textLayerRef.current.style.left = left + 'px';
    return left;
  }, [readerWidth]);

  const renderTextLayer = useCallback((pg, viewport, preserveViewport = false) => {
    const tl  = textLayerRef.current;
    const lib = window.pdfjsLib;
    if (!tl || !lib) return;
    tl.innerHTML = '';

    tl.style.setProperty('--scale-factor', viewport.scale);
    tl.style.width    = viewport.width  + 'px';
    tl.style.height   = viewport.height + 'px';
    tl.style.clipPath = 'inset(0)';

    const tlLeft = centerTextLayer(viewport.width);
    tl.style.top       = '0px';
    tl.style.transform = 'none';

    lastScaleRef.current = viewport.scale;
    setRenderInfo({ scale: viewport.scale, tlLeft, pageWidth: viewport.width,
      cardId: cardIdRef.current, page: pg.pageNumber, textReady: false, preserveViewport });

    try {
      const text = pdfPageTextSource(pg);
      let task = null, cancelled = false;
      const cancelTextLayer = () => {cancelled = true; try {task?.cancel();} catch (_) {}};
      tl._cancelTextLayer = cancelTextLayer;
      // Spaces and narrow/compressed glyphs are real PDF text. Removing them
      // breaks native copying and drops punctuation/letters from OCR selections.
      const show = source => {
        if (cancelled || tl._cancelTextLayer !== cancelTextLayer) return;
        task = new lib.TextLayer({textContentSource: source, container: tl, viewport});
        Promise.all([task.render(), text.content]).then(([, content]) => {
          if (!cancelled && tl._cancelTextLayer === cancelTextLayer) {
            annotatePdfTextStyles(task.textDivs, content, pg.commonObjs);
            setRenderInfo(current => ({...current, textReady: true}));
          }
        }).catch(() => {});
      };
      if (typeof text.source?.then === 'function') text.source.then(show).catch(() => {});
      else show(text.source);
    } catch (_) {}
  }, [centerTextLayer]);

  const renderLinkAnnotations = useCallback(async (pg, viewport, sequence, pageNumber) => {
    try {
      const annotations = await pg.getAnnotations({ intent: 'display' });
      const resolved = await Promise.all(
        (Array.isArray(annotations) ? annotations : []).map(
          annotation => resolvePdfAnnotationLink(annotation, pdfDocRef.current, viewport),
        ),
      );
      if (
        sequence === renderSequenceRef.current
        && Number(pageRef.current) === Number(pageNumber)
      ) {
        setLinkAnnotations(resolved.filter(Boolean));
      }
    } catch (_err) {
      if (sequence === renderSequenceRef.current) setLinkAnnotations([]);
    }
  }, []);

  /* ── Render page ──────────────────────────────────────────────────────────── */
  const renderPage = useCallback((num, {fit = false, preserveLinks = false} = {}) => {
    const doc = pdfDocRef.current;
    if (!doc) return;
    pageWindowRef.current?.pause(num);
    const sequence = ++renderSequenceRef.current;
    snapshotTaskRef.current?.cancel();
    pendingRenderRef.current = {doc, num, zoom: zoomRef.current, sequence, fit,
      cardId: cardIdRef.current};
    if (!preserveLinks) setLinkAnnotations([]);
    if (textLayerRef.current?._cancelTextLayer) {
      textLayerRef.current._cancelTextLayer();
      textLayerRef.current._cancelTextLayer = null;
    }
    if (busyRef.current) {
      try { renderTaskRef.current?.cancel(); } catch (_) {}
      return;
    }
    busyRef.current = true;

    // One owner drains the slot, including across document switches. Never
    // resize/reuse a back canvas until its previous PDF.js render has settled.
    const drain = async () => {
      try {
        while (pendingRenderRef.current) {
          const request = pendingRenderRef.current;
          pendingRenderRef.current = null;
          const current = () => request.sequence === renderSequenceRef.current
            && request.doc === pdfDocRef.current;
          let failure = 'reader_page_error';
          let pg, backCvs, displayed = false;
          const renderOwner = {};
          try {
            pg = await request.doc.getPage(request.num);
            retainPdfPage(pg, renderOwner);
            if (!current()) continue;
            const backId = activeCvsRef.current === 'a' ? 'b' : 'a';
            backCvs = backId === 'a' ? canvasARef.current : canvasBRef.current;
            const frontCvs = backId === 'a' ? canvasBRef.current : canvasARef.current;
            if (!backCvs) continue;
            const scale = request.fit
              ? Math.max(ZOOM_MIN, Math.min(readerWidth() / pg.getViewport({scale: 1}).width, ZOOM_MAX))
              : request.zoom;
            const viewport = pg.getViewport({scale});
            const dpr = window.devicePixelRatio || 1;
            const {pixels, canvasWidth, canvasHeight} = pdfCanvasPlan(viewport, dpr);
            backCvs.width = canvasWidth;
            backCvs.height = canvasHeight;
            backCvs.style.width = viewport.width + 'px';
            backCvs.style.height = viewport.height + 'px';
            failure = 'reader_render_error';
            renderTaskRef.current = pg.render({canvasContext: backCvs.getContext('2d'),
              viewport, transform: [pixels, 0, 0, pixels, 0, 0]});
            await renderTaskRef.current.promise;
            if (!current()) continue;
            const documentDisplay = documentDisplayRef.current;
            documentDisplayRef.current = null;
            // Publish the raster, its annotations, and the React page state
            // in one task so the browser cannot paint mismatched layers.
            flushSync(() => {
              backCvs.dataset.pdfCard = String(request.cardId);
              backCvs.dataset.pdfPage = String(request.num);
              backCvs.style.display = 'block';
              if (frontCvs) {
                frontCvs.style.display = 'none';
                frontCvs.width = frontCvs.height = 0;
              }
              activeCvsRef.current = backId;
              displayed = true;
              setError('');
              setPage(request.num);
              setTotalPages(request.doc.numPages);
              if (containerRef.current) containerRef.current.style.height = viewport.height + 'px';
              renderTextLayer(pg, viewport, documentDisplay?.preserveView);
              if (request.fit) {
                zoomRef.current = scale;
                setZoom(scale);
                window.scrollTo({top: 0, left: 0, behavior: 'instant'});
              }
              documentDisplay?.onDisplay?.();
            });
            pageWindowRef.current?.display(pg);
            renderLinkAnnotations(pg, viewport, request.sequence, request.num);
            if (request.fit) {
              window.pycmd('incremento_pdf_zoom:' + request.cardId + ':' + scale);
            }
            const loadMetadata = loadMetadataRef.current;
            loadMetadataRef.current = null;
            loadMetadata?.();
          } catch (_error) {
            if (current()) setError(failure);
          } finally {
            renderTaskRef.current = null;
            if (pg) releasePdfPage(pg, renderOwner);
            // Cancellation must settle before releasing the back buffer.
            if (backCvs && !displayed) backCvs.width = backCvs.height = 0;
          }
        }
      } finally {
        busyRef.current = false;
      }
    };
    void drain();
  }, [readerWidth, renderLinkAnnotations, renderTextLayer]);

  const renderSnapshot = useCallback(async (rect, createCanvas) => {
    const doc = pdfDocRef.current;
    const pageNumber = pageRef.current;
    const shown = (activeCvsRef.current === 'a' ? canvasARef : canvasBRef).current;
    if (!doc || busyRef.current || snapshotTaskRef.current
        || Number(shown?.dataset.pdfCard) !== cardIdRef.current
        || Number(shown?.dataset.pdfPage) !== pageNumber) return null;

    const density = Math.max(2, window.devicePixelRatio || 1);
    const plan = pdfCanvasPlan({width: rect.w, height: rect.h}, density, PDF_SNAPSHOT_MAX_PIXELS);
    const scale = lastScaleRef.current;
    const sequence = renderSequenceRef.current;
    const current = () => sequence === renderSequenceRef.current && doc === pdfDocRef.current;
    if (plan.pixels <= shown.width / shown.getBoundingClientRect().width) {
      return cropPdfSnapshot(shown, rect, createCanvas);
    }

    const owner = {};
    let page, task, cancelled = false;
    snapshotTaskRef.current = {cancel() { cancelled = true; task?.cancel(); }};
    try {
      page = await doc.getPage(pageNumber);
      retainPdfPage(page, owner);
      if (cancelled || !current()) return null;
      const output = createCanvas();
      output.width = plan.canvasWidth;
      output.height = plan.canvasHeight;
      const {pixels} = plan;
      // Paint page coordinates into a crop-sized canvas so zoomed snapshots
      // never inherit the whole-page canvas's reduced backing resolution.
      task = page.render({canvasContext: output.getContext('2d'), viewport: page.getViewport({scale}),
        transform: [pixels, 0, 0, pixels, -rect.x * pixels, -rect.y * pixels]});
      await task.promise;
      return !cancelled && current() ? output : null;
    } catch (error) {
      if (cancelled || !current()) return null;
      throw error;
    } finally {
      if (page) releasePdfPage(page, owner);
      snapshotTaskRef.current = null;
    }
  }, []);

  /* ── PDF loading ──────────────────────────────────────────────────────────── */
  const doStart = useCallback(({onDisplay = null, preserveView = false} = {}) => {
    const sequence = ++loadSequenceRef.current;
    const cardId = Number(cardIdRef.current);
    const filename = filenameRef.current;
    if (!preserveView) {
      setPageLabels(null);
      setContents([]);
      setContentsReady(false);
      setTotalPages(0);
      // Keep the visible canvas laid out while its replacement renders.
      setRenderInfo(({scale, tlLeft, pageWidth}) => ({scale, tlLeft, pageWidth}));
    }
    documentDisplayRef.current = {onDisplay, preserveView};
    loadMetadataRef.current = null;
    retireRender();
    setError('');
    pdfDocRef.current = null;
    try { loadingTaskRef.current?.destroy()?.catch(() => {}); } catch (_) {}
    pageWindowRef.current?.dispose();
    pageWindowRef.current = null;
    const lib = window.pdfjsLib;
    lib.GlobalWorkerOptions.workerSrc = resolveWorkerSrc(window._pdfWorkerSrc);
    window._pdfWorkerSrc = null;
    const pdfUrl = window._pdfFileUrl || ('/' + encodeURIComponent(filenameRef.current));
    window._pdfFileUrl = null;
    const byteSource = window._incPdfByteRange;
    window._incPdfByteRange = null;
    let task;
    const range = byteSource ? createPdfByteRangeTransport(lib, byteSource, window.pycmd, () => {
      if (sequence === loadSequenceRef.current) setError('reader_load_error');
      try { task?.destroy()?.catch(() => {}); } catch (_) {}
    }, window) : null;
    task = lib.getDocument({
      ...(range ? {range, rangeChunkSize: byteSource.chunkSize, disableAutoFetch: true, disableStream: true}
        : {url: pdfUrl}),
      // Imported PDFs are untrusted input. Incremento does not need the PDF.js
      // dynamic-code path, so keep it disabled even if a document requests it.
      isEvalSupported: false,
      canvasMaxAreaInBytes: PDF_IMAGE_CANVAS_BYTES,
    });
    loadingTaskRef.current = task;
    task.promise
      .then(doc => {
        if (sequence !== loadSequenceRef.current) {
          doc.destroy()?.catch(() => {});
          return;
        }
        pdfDocRef.current = doc;
        pageWindowRef.current = createPdfPageWindow(doc, {
          schedule: callback => setTimeout(callback, 45), cancel: clearTimeout,
        });
        pageWindowRef.current.setVisible(!window.document?.hidden);
        const total     = doc.numPages;
        const startPage = Math.min(Math.max(pageRef.current, 1), total);
        pageRef.current = startPage;
        // Let the first visible page use the worker and byte ranges first.
        const current = () => sequence === loadSequenceRef.current;
        loadMetadataRef.current = () => {
          loadPdfContents(doc, current).then(entries => {
            if (current()) {
              setContents(entries);
              setContentsReady(true);
            }
          });
          Promise.resolve().then(() => doc.getPageLabels()).then(labels => {
            if (current()) {
              const normalized = normalizePdfPageLabels(labels, total);
              setPageLabels(normalized);
              const message = pdfPageLabelsMessage(cardId, filename, normalized);
              if (message && typeof window.pycmd === 'function') window.pycmd(message);
            }
          }).catch(() => {});
        };
        const visible = (activeCvsRef.current === 'a' ? canvasARef.current : canvasBRef.current)?.dataset;
        renderPage(startPage, {preserveLinks: preserveView
          && Number(visible?.pdfCard) === cardId && Number(visible?.pdfPage) === startPage});
      })
      .catch(() => {
        if (sequence === loadSequenceRef.current) setError('reader_load_error');
      });
  }, [renderPage, retireRender]);

  /**
   * startViewer — initialise state for a new card.
   * NOTE: does NOT touch window._incPdfHighlights — caller must handle that.
   */
  const startViewer = useCallback((cardId, filename, startPage, startZoom, startReadPage = 0, onDisplay = null) => {
    retireRender();
    ++loadSequenceRef.current;
    pdfDocRef.current = null;
    clearInterval(workerPollRef.current);
    const normalizedCardId = Number(cardId);
    cardIdRef.current   = Number.isFinite(normalizedCardId) && normalizedCardId > 0 ? normalizedCardId : 0;
    filenameRef.current = filename;
    pageRef.current     = startPage || 1;
    const savedZoom = parseFloat(startZoom);
    const z = Number.isFinite(savedZoom) && savedZoom > 0 ? savedZoom : 1;
    zoomRef.current = z;
    setZoom(z);
    const rp = parseInt(startReadPage) || 0;
    readPageRef.current = rp;
    setReadPage(rp);
    window._incPdfPending = null;
    if (typeof window.pdfjsLib === 'undefined') {
      let attempts = 0;
      const poll = setInterval(() => {
        if (typeof window.pdfjsLib !== 'undefined') { clearInterval(poll); doStart({onDisplay}); }
        else if (++attempts > POLL_MAX) { clearInterval(poll); setError('PDF.js failed to load.'); }
      }, POLL_MS);
      workerPollRef.current = poll;
      return;
    }
    doStart({onDisplay});
  }, [doStart, retireRender]);

  const refreshViewer = useCallback(onDisplay => {
    doStart({onDisplay, preserveView: true});
  }, [doStart]);

  const nav = useCallback((delta, {search = false} = {}) => {
    const doc = pdfDocRef.current;
    if (!doc) return;
    const next = pageRef.current + delta;
    if (next < 1 || next > doc.numPages) return;
    pageRef.current = next;
    window.pycmd('incremento_pdf_nav:' + cardIdRef.current + ':' + next + (search ? ':find' : ''));
    renderPage(next);
  }, [renderPage]);

  const applyZoom = useCallback(value => {
    if (!pdfDocRef.current || !Number.isFinite(value)) return;
    const clamped = Number(Math.max(ZOOM_MIN, Math.min(value, ZOOM_MAX)).toFixed(4));
    if (clamped === zoomRef.current) return;
    zoomRef.current = clamped;
    setZoom(clamped);
    renderPage(pageRef.current);
    window.pycmd('incremento_pdf_zoom:' + cardIdRef.current + ':' + clamped);
  }, [renderPage]);

  const adjustZoom = useCallback(dir => {
    applyZoom(zoomRef.current + dir * ZOOM_STEP);
  }, [applyZoom]);

  const setZoomPercent = useCallback(value => {
    const text = String(value).trim().replace(',', '.');
    if (/^(?:\d+(?:\.\d*)?|\.\d+)$/.test(text)) applyZoom(Number(text) / 100);
  }, [applyZoom]);

  const fitWidth = useCallback(() => {
    renderPage(pageRef.current, {fit: true});
  }, [renderPage]);

  const setReadProgress = useCallback((readPageValue, anchor = null, notify = true) => {
    const newRp = Math.max(0, parseInt(readPageValue, 10) || 0);
    readPageRef.current = newRp;
    setReadPage(newRp);
    if (notify) window.pycmd('incremento_pdf_mark_read:' + JSON.stringify({
      cardId: cardIdRef.current,
      readPage: newRp,
      anchor: newRp > 0 ? anchor : null,
    }));
  }, []);

  const markRead = useCallback((anchor = null) => {
    const p   = pageRef.current;
    const cur = readPageRef.current;
    setReadProgress((p <= cur) ? 0 : p, anchor);
  }, [setReadProgress]);

  /* ── Text-layer event isolation ───────────────────────────────────────────── */
  useEffect(() => {
    const tl = textLayerRef.current;
    if (!tl) return;
    const stop = (e) => e.stopPropagation();
    tl.addEventListener('selectstart', stop);
    tl.addEventListener('mousedown',   stop);
    tl.addEventListener('mouseup',     stop);
    tl.addEventListener('click',       stop);
    return () => {
      tl.removeEventListener('selectstart', stop);
      tl.removeEventListener('mousedown',   stop);
      tl.removeEventListener('mouseup',     stop);
      tl.removeEventListener('click',       stop);
    };
  }, []);

  /* ── Recenter the text and overlays when the canvas moves, without repainting ─ */
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    const resized = () => {
      const canvas = (activeCvsRef.current === 'a' ? canvasARef : canvasBRef).current;
      const width = canvas?.getBoundingClientRect().width;
      if (!width || !textLayerRef.current) return;
      const tlLeft = centerTextLayer(width);
      setRenderInfo(info => info.tlLeft === tlLeft ? info : {...info, tlLeft});
    };
    const observer = new ResizeObserver(resized);
    observer.observe(container);
    window.addEventListener?.('resize', resized);
    return () => {
      observer.disconnect();
      window.removeEventListener?.('resize', resized);
    };
  }, [centerTextLayer]);

  return {
    // State (read-only)
    page, totalPages, pageLabels, zoom, error, renderInfo, readPage, linkAnnotations, contents, contentsReady,
    // Refs attached to DOM elements in JSX
    canvasARef, canvasBRef, containerRef, textLayerRef,
    // Refs read by PdfViewer for keyboard/snapshot/highlight logic
    pdfDocRef, busyRef, activeCvsRef, cardIdRef, pageRef, lastScaleRef,
    // Callbacks
    startViewer, refreshViewer, nav, adjustZoom, setZoomPercent, fitWidth, markRead, setReadProgress, renderSnapshot,
  };
}
