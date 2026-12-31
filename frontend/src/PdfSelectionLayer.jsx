import { useCallback, useEffect, useRef, useState } from 'react';
import { flushSync } from 'react-dom';
import { highlightSolidColor } from './highlightColors.mjs';
import { createReaderLanguage } from './i18n.mjs';
import {
  installPrecisePdfSelectionDrag,
  createPdfSelectionRows,
  movePdfSelectionEndpoint,
  observePdfHandleRawMoves,
  observePdfTextSelection,
  pdfSelectionMarkPosition,
} from './pdfSelection.mjs';

const DEFAULT_LANGUAGE = createReaderLanguage('en');
const ACTION_SIZE = 32;
const ACTION_GAP = 4;
const selectionButtonStyle = {
  width: ACTION_SIZE, height: ACTION_SIZE, display: 'grid', placeItems: 'center',
  padding: 0, borderRadius: 8, background: '#1e293b', color: 'white',
  border: '1px solid #94a3b8', boxShadow: '0 2px 6px #0005', cursor: 'pointer',
};

// Draw the current selection above the PDF as blue rectangles with interactive
// endpoint handles. Saved annotations remain in HighlightLayer.
export default function PdfSelectionLayer({
  language = DEFAULT_LANGUAGE,
  textLayerRef,
  renderInfo,
  onTextClick = () => {},
  onMarkSelection,
  onAnnotateSelection,
  markColor,
  controlsRef,
}) {
  const [rects, setRects] = useState([]);
  const [selectionHandlesVisible, setSelectionHandlesVisible] = useState(false);
  const [markPosition, setMarkPosition] = useState(null);
  const resizeRef = useRef(null);
  const clickRef = useRef(onTextClick);
  const geometryRef = useRef(null);
  const repaintRef = useRef(null);
  const paintGestureRef = useRef(null);
  const actionWidth = onAnnotateSelection ? 2 * ACTION_SIZE + ACTION_GAP : ACTION_SIZE;
  const retireResize = useCallback(() => {
    resizeRef.current?.rawMoves?.dispose();
    resizeRef.current = null;
  }, []);
  useEffect(() => { clickRef.current = onTextClick; }, [onTextClick]);
  useEffect(() => {
    const textLayer = textLayerRef.current;
    if (!textLayer) return;
    const geometry = createPdfSelectionRows(textLayer);
    geometryRef.current = geometry;
    let showingSelection = false;
    const {schedule, paint, dispose} = observePdfTextSelection(textLayer, (boxes, bounds) => {
      if (!boxes.length && !showingSelection) return;
      showingSelection = boxes.length > 0;
      if (!showingSelection) retireResize();
      const position = boxes.length ? pdfSelectionMarkPosition(boxes, bounds, window.innerWidth,
        controlsRef?.current?.getBoundingClientRect().top ?? window.innerHeight, actionWidth) : null;
      // Commit the overlay before the browser paints the measured range.
      flushSync(() => {
        setRects(previous => boxes.length || previous.length ? boxes : previous);
        setMarkPosition(position);
      });
    });
    repaintRef.current = schedule;
    paintGestureRef.current = paint;
    const stopPreciseDrag = installPrecisePdfSelectionDrag(textLayer, {
      geometry,
      onSelectionHandlesChange: setSelectionHandlesVisible,
      onSelectionChange: paint,
      onCollapsedClick: point => clickRef.current(point),
    });
    return () => {
      stopPreciseDrag();
      dispose();
      geometry.dispose();
      geometryRef.current = repaintRef.current = paintGestureRef.current = null;
      retireResize();
    };
  }, [textLayerRef, controlsRef, retireResize, actionWidth]);
  useEffect(() => { repaintRef.current?.(); }, [renderInfo]);

  const beginResize = (endpoint, event) => {
    if (event.button !== 0 || event.isPrimary === false || resizeRef.current) return;
    const textLayer = textLayerRef.current;
    const selection = window.getSelection();
    if (!textLayer || !selection || selection.isCollapsed || !selection.rangeCount) return;
    const range = selection.getRangeAt(0);
    if (!textLayer.contains(range.commonAncestorContainer)) return;
    event.preventDefault();
    event.stopPropagation();
    try { event.currentTarget?.setPointerCapture?.(event.pointerId); } catch (_) {
      // Older hosts can still deliver ordinary moves over the handle.
    }
    resizeRef.current = {
      endpoint,
      range: range.cloneRange(),
      original: range.cloneRange(),
      pointerId: Number.isFinite(Number(event.pointerId)) ? Number(event.pointerId) : null,
      dragState: {},
      rawMoves: observePdfHandleRawMoves(event.currentTarget, event.pointerId, moveResize),
    };
  };

  const moveResize = (event) => {
    const session = resizeRef.current;
    const textLayer = textLayerRef.current;
    if (!session || !textLayer) return;
    if (session.pointerId !== null && Number(event.pointerId) !== session.pointerId) return;
    const next = movePdfSelectionEndpoint(
      textLayer,
      session.range,
      session.endpoint,
      Number(event.clientX),
      Number(event.clientY),
      { dragState: session.dragState, geometry: geometryRef.current,
        onSelectionChange: () => paintGestureRef.current?.({resize: true}) },
    );
    if (next) session.range = next;
  };

  const moveResizeWithFallback = event => {
    const raw = resizeRef.current?.rawMoves;
    if (resizeRef.current?.pointerId === event.pointerId && raw && !raw.acceptPointerMove(event.nativeEvent)) return;
    moveResize(event);
  };

  const activeResizeFor = event => {
    const session = resizeRef.current;
    return session && (session.pointerId === null || session.pointerId === event.pointerId) ? session : null;
  };

  const endResize = (event) => {
    if (!activeResizeFor(event)) return;
    moveResize(event);
    retireResize();
    if (event.currentTarget?.hasPointerCapture?.(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId);
  };

  const cancelResize = (event) => {
    const session = activeResizeFor(event);
    if (!session) return;
    retireResize();
    const selection = window.getSelection();
    if (selection) {
      selection.removeAllRanges();
      selection.addRange(session.original);
      repaintRef.current?.();
    }
    if (event.currentTarget?.hasPointerCapture?.(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId);
  };

  // Hide native fragmented paint only while we have a replacement to draw.
  // Removing this style with the overlay restores the host's native fallback.
  if (!rects.length) return null;
  const first = rects[0];
  const last = rects[rects.length - 1];
  const handles = selectionHandlesVisible ? [
    { endpoint: 'start', left: first.x - 12, top: first.y - 28, stemTop: 14, dotTop: 2 },
    { endpoint: 'end', left: last.x + last.w - 12, top: last.y + last.h, stemTop: 0, dotTop: 14 },
  ] : [];
  return (
    <>
      <style>{'#pdf-text-layer ::selection { background: transparent; }'}</style>
      <div
        id="pdf-selection-layer"
        aria-hidden={false}
        // Local rectangle coordinates are already zoomed; only offset the layer
        // to match the centered PDF. Let mouse events pass through to the text.
        style={{ position: 'absolute', left: renderInfo.tlLeft, top: 0,
                 pointerEvents: 'none', userSelect: 'none', zIndex: handles.length ? 12 : 3 }}
      >
        {rects.map((rect, index) => (
          <div
            key={index}
            style={{ position: 'absolute', left: rect.x, top: rect.y,
                     width: rect.w, height: rect.h,
                     background: 'rgba(0,100,255,0.3)', mixBlendMode: 'multiply' }}
          />
        ))}
        {onMarkSelection && (
          <div style={{ position: 'absolute', ...markPosition, display: 'flex',
            gap: ACTION_GAP, pointerEvents: 'auto' }}>
            <button type="button" aria-label={language.tr('reader_mark_selection')}
              title={language.tr('reader_mark_selection')}
              onMouseDown={event => event.preventDefault()}
              onClick={onMarkSelection}
              style={selectionButtonStyle}>
              <svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24">
                <path d="M5 14 16 3l5 5-11 11H5v-5Zm2-2 5 5" fill={highlightSolidColor(markColor)}
                  stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
                <path d="M3 22h18" stroke={highlightSolidColor(markColor)} strokeWidth="3" />
              </svg>
            </button>
            {onAnnotateSelection && (
              <button type="button" aria-label={language.tr('reader_add_note')}
                title={language.tr('reader_add_note')}
                onMouseDown={event => event.preventDefault()}
                onClick={onAnnotateSelection}
                style={selectionButtonStyle}>
                <svg aria-hidden="true" width="21" height="21" viewBox="0 0 16 16">
                  <path d="M3 2.5h6.5L13 6v7H3zM9.5 2.5V6H13M5.2 8.1h5.2M5.2 10.2h4"
                    fill="none" stroke="currentColor" strokeWidth="1.2"
                    strokeLinejoin="round" strokeLinecap="round" />
                </svg>
              </button>
            )}
          </div>
        )}
        {handles.map((handle) => (
          <button
            key={handle.endpoint}
            type="button"
            className="incremento-pdf-selection-resize-handle"
            data-endpoint={handle.endpoint}
            aria-label={language.tr(
              handle.endpoint === 'start' ? 'reader_resize_highlight_start' : 'reader_resize_highlight_end',
            )}
            title={language.tr(
              handle.endpoint === 'start' ? 'reader_resize_highlight_start' : 'reader_resize_highlight_end',
            )}
            onPointerDown={(event) => beginResize(handle.endpoint, event)}
            onPointerMove={moveResizeWithFallback}
            onPointerUp={endResize}
            onPointerCancel={cancelResize}
            onLostPointerCapture={event => { if (activeResizeFor(event)) retireResize(); }}
            style={{
              position: 'absolute',
              left: handle.left,
              top: handle.top,
              width: 24,
              height: 28,
              margin: 0,
              padding: 0,
              border: 0,
              background: 'transparent',
              cursor: 'ew-resize',
              pointerEvents: 'auto',
              touchAction: 'none',
              zIndex: 4,
            }}
          >
            <span aria-hidden="true" style={{
              position: 'absolute',
              left: 11,
              top: handle.stemTop,
              width: 2,
              height: 12,
              borderRadius: 2,
              background: 'rgb(14,116,144)',
              boxShadow: '0 0 0 1px rgba(255,255,255,0.78)',
            }} />
            <span aria-hidden="true" style={{
              position: 'absolute',
              left: 6,
              top: handle.dotTop,
              width: 12,
              height: 12,
              borderRadius: '50%',
              background: 'rgb(14,116,144)',
              border: '2px solid #fff',
              boxSizing: 'border-box',
              boxShadow: '0 1px 4px rgba(0,0,0,0.45)',
            }} />
          </button>
        ))}
      </div>
    </>
  );
}
