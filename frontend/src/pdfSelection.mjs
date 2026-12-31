import { normalizePdfHighlightRects } from './pdfHighlightRects.mjs';

function caretRangeAtPoint(document, x, y) {
  if (!document || !Number.isFinite(x) || !Number.isFinite(y)) return null;
  if (typeof document.caretRangeFromPoint === 'function') {
    return document.caretRangeFromPoint(x, y);
  }
  if (typeof document.caretPositionFromPoint === 'function') {
    const position = document.caretPositionFromPoint(x, y);
    if (position?.offsetNode) {
      const range = document.createRange();
      range.setStart(position.offsetNode, position.offset);
      range.collapse(true);
      return range;
    }
  }
  return null;
}

function preciseRangeFromAnchor(document, anchor, caret) {
  if (!document || !anchor || !caret || typeof caret.compareBoundaryPoints !== 'function') return null;
  try {
    const next = document.createRange();
    const caretIsBeforeAnchor = caret.compareBoundaryPoints(0, anchor) < 0;
    if (caretIsBeforeAnchor) {
      next.setStart(caret.startContainer, caret.startOffset);
      next.setEnd(anchor.startContainer, anchor.startOffset);
    } else {
      next.setStart(anchor.startContainer, anchor.startOffset);
      next.setEnd(caret.startContainer, caret.startOffset);
    }
    return next;
  } catch (_error) {
    return null;
  }
}

function replaceSelection(window, range) {
  const selection = window?.getSelection?.();
  if (!selection || !range) return false;
  if (typeof selection.setBaseAndExtent === 'function') {
    selection.setBaseAndExtent(range.startContainer, range.startOffset, range.endContainer, range.endOffset);
  } else {
    selection.removeAllRanges();
    selection.addRange(range);
  }
  return true;
}

function caretVisualPoint(document, caret) {
  if (!document || !caret) return null;
  try {
    let rect = caret.getBoundingClientRect?.();
    let useRightEdge = false;
    if (!rect || !Number.isFinite(rect.top) || !(Number(rect.height) > 0)) {
      const node = caret.startContainer;
      const length = node?.nodeType === 3 ? String(node.nodeValue || '').length : 0;
      if (!length) return null;
      const offset = Math.max(0, Math.min(Number(caret.startOffset) || 0, length));
      const probe = document.createRange();
      if (offset < length) {
        probe.setStart(node, offset);
        probe.setEnd(node, offset + 1);
      } else {
        probe.setStart(node, offset - 1);
        probe.setEnd(node, offset);
        useRightEdge = true;
      }
      rect = probe.getBoundingClientRect?.();
    }
    if (!rect || !Number.isFinite(rect.top) || !(Number(rect.height) > 0)) return null;
    return {
      x: Number(useRightEdge ? rect.right : rect.left),
      y: Number(rect.top) + (Number(rect.height) / 2),
      height: Number(rect.height),
    };
  } catch (_error) {
    return null;
  }
}

function mergedTextRows(rects) {
  const rows = [];
  let candidates = [];
  for (const rect of rects.sort((a, b) => a.top - b.top || a.left - b.left)) {
    // Once a row ends above this rectangle it cannot overlap any later one.
    candidates = candidates.filter(row => row.bottom > rect.top);
    const row = candidates.find(candidate => {
      const overlap = Math.min(candidate.bottom, rect.bottom) - Math.max(candidate.top, rect.top);
      const minHeight = Math.min(candidate.height, rect.height);
      const horizontalGap = Math.max(0, rect.left - candidate.right, candidate.left - rect.right);
      return overlap >= minHeight * 0.45
        && horizontalGap <= Math.max(candidate.height, rect.height) * 4;
    });
    if (!row) {
      rows.push(rect);
      candidates.push(rect);
      continue;
    }
    row.top = Math.min(row.top, rect.top);
    row.bottom = Math.max(row.bottom, rect.bottom);
    row.left = Math.min(row.left, rect.left);
    row.right = Math.max(row.right, rect.right);
    row.height = Math.max(row.height, rect.height);
  }
  return rows;
}

function collectTextRowRects(document, root, left = 0, top = 0) {
  if (!document || !root || typeof document.createTreeWalker !== 'function') return [];
  const rows = [];
  try {
    const showText = document.defaultView?.NodeFilter?.SHOW_TEXT ?? 4;
    const walker = document.createTreeWalker(root, showText);
    const range = document.createRange();
    while (walker.nextNode() && rows.length < 4000) {
      const node = walker.currentNode;
      if (!node?.nodeValue?.length) continue;
      range.selectNodeContents(node);
      for (const rect of range.getClientRects?.() || []) {
        if (!rect || !(Number(rect.height) > 0) || !(Number(rect.width) >= 0)) continue;
        rows.push({
          top: Number(rect.top) - top,
          bottom: Number(rect.bottom) - top,
          left: Number(rect.left) - left,
          right: Number(rect.right) - left,
          height: Number(rect.height),
        });
      }
    }
  } catch (_error) {
    return [];
  }
  return mergedTextRows(rows);
}

export function createPdfSelectionRows(textLayer, {document = globalThis.document, window = globalThis.window} = {}) {
  let rows = null, width, height;
  const invalidate = () => { rows = null; };
  const observer = typeof window.MutationObserver === 'function'
    ? new window.MutationObserver(invalidate) : null;
  observer?.observe(textLayer, {childList: true, subtree: true, characterData: true});
  return {
    read() {
      if (observer?.takeRecords().length) invalidate();
      const {left = 0, top = 0, width: nextWidth, height: nextHeight} = textLayer.getBoundingClientRect?.() || {};
      if (!rows || width !== nextWidth || height !== nextHeight) {
        rows = collectTextRowRects(document, textLayer, left, top);
        width = nextWidth;
        height = nextHeight;
      }
      return {rows, left, top};
    },
    dispose() {
      observer?.disconnect();
      invalidate();
    },
  };
}

function nearestTextRow(rows, x, y) {
  let nearest = null;
  let nearestDistance = Infinity;
  for (const row of rows) {
    const verticalDistance = y < row.top ? row.top - y : (y > row.bottom ? y - row.bottom : 0);
    const horizontalDistance = x < row.left ? row.left - x : (x > row.right ? x - row.right : 0);
    const distance = verticalDistance * 10000 + horizontalDistance;
    if (distance < nearestDistance) {
      nearest = row;
      nearestDistance = distance;
    }
  }
  return nearest;
}

function stickyTextRow(session, candidate, y) {
  const active = session.activeRow;
  if (!active || active === candidate) {
    session.activeRow = candidate;
    return candidate;
  }
  const goingDown = candidate.top > active.top;
  const gap = goingDown
    ? Math.max(0, candidate.top - active.bottom)
    : Math.max(0, active.top - candidate.bottom);
  const hysteresis = Math.min(gap * 0.2, Math.max(active.height, candidate.height) * 0.25);
  const midpoint = goingDown
    ? (active.bottom + candidate.top) / 2 + hysteresis
    : (candidate.bottom + active.top) / 2 - hysteresis;
  if ((goingDown && y < midpoint) || (!goingDown && y > midpoint)) return active;
  session.activeRow = candidate;
  return candidate;
}

function isWordCharacter(character) {
  return !!character && !/[\s.,;:!?()[\]{}"“”‘’/\\|…—–-]/u.test(character);
}

function magneticWordCaret(document, caret, clientX) {
  const node = caret?.startContainer;
  if (!node || node.nodeType !== 3) return caret;
  const text = String(node.nodeValue || '');
  const offset = Math.max(0, Math.min(Number(caret.startOffset) || 0, text.length));
  const candidates = [];
  for (let boundary = Math.max(0, offset - 1); boundary <= Math.min(text.length, offset + 1); boundary += 1) {
    if (isWordCharacter(text[boundary - 1]) === isWordCharacter(text[boundary])) continue;
    const range = document.createRange();
    range.setStart(node, boundary);
    range.collapse(true);
    const point = caretVisualPoint(document, range);
    if (!point) continue;
    const threshold = Math.max(2, Math.min(6, point.height * 0.22));
    const distance = Math.abs(point.x - Number(clientX));
    if (distance <= threshold) candidates.push({ range, distance });
  }
  candidates.sort((a, b) => a.distance - b.distance);
  return candidates[0]?.range || caret;
}

function caretAtStablePoint(document, root, session, clientX, clientY, layout) {
  const x = Number(clientX);
  const y = Number(clientY);
  const nativeCaret = caretRangeAtPoint(document, x, y);
  const {rows, left, top} = layout;
  if (session.textRows !== rows) {
    session.textRows = rows;
    session.activeRow = null;
  }
  if (!rows.length) return nativeCaret;
  const localX = x - left, localY = y - top;
  const nearest = nearestTextRow(rows, localX, localY);
  if (!nearest) return nativeCaret;
  const targetRow = stickyTextRow(session, nearest, localY);
  const pointerInsideTarget = localX >= targetRow.left && localX <= targetRow.right
    && localY >= targetRow.top && localY <= targetRow.bottom;
  if (pointerInsideTarget && targetRow === nearest) {
    const nativePoint = caretVisualPoint(document, nativeCaret);
    if (nativePoint && Math.abs(nativePoint.y - y) <= Math.max(6, nativePoint.height * 1.5)) {
      return magneticWordCaret(document, nativeCaret, x);
    }
  }
  const inset = Math.min(1, Math.max(0, targetRow.height / 4));
  const probeX = left + Math.max(targetRow.left + inset, Math.min(localX, targetRow.right - inset));
  const probeY = top + Math.max(targetRow.top + inset, Math.min(localY, targetRow.bottom - inset));
  const snapped = caretRangeAtPoint(document, probeX, probeY);
  const resolved = snapped?.startContainer && root.contains(snapped.startContainer) ? snapped : nativeCaret;
  if (localX < targetRow.left || localX > targetRow.right) return resolved;
  return magneticWordCaret(document, resolved, probeX);
}

function caretMovementMatchesPointer(document, session, caret, clientY) {
  const nextPointerY = Number(clientY);
  const nextPoint = caretVisualPoint(document, caret);
  const previousPointerY = session.lastPointerY;
  const previousPoint = session.lastCaretPoint;
  session.lastPointerY = nextPointerY;
  if (!nextPoint) return true;
  if (!previousPoint || !Number.isFinite(previousPointerY) || !Number.isFinite(nextPointerY)) {
    session.lastCaretPoint = nextPoint;
    return true;
  }
  const pointerDelta = nextPointerY - previousPointerY;
  const caretDelta = nextPoint.y - previousPoint.y;
  const lineHeight = Math.max(1, previousPoint.height, nextPoint.height);
  const movesOpposite = Math.abs(pointerDelta) >= 1
    && pointerDelta * caretDelta < 0
    && Math.abs(caretDelta) > lineHeight * 0.75;
  const leapsPastPointer = Math.abs(caretDelta) > Math.abs(pointerDelta) + lineHeight * 2.25;
  if (movesOpposite || leapsPastPointer) return false;
  session.lastCaretPoint = nextPoint;
  return true;
}

/**
 * Replace Chromium's initial text-drag tracking with exact caret hit-testing.
 * Qt WebEngine can jump several PDF.js rows during a trackpad drag, while
 * caretRangeFromPoint remains character-accurate (the resize handles use it too).
 */
export function installPrecisePdfSelectionDrag(textLayer, {
  document = globalThis.document,
  window = globalThis.window,
  onSelectionHandlesChange = () => {},
  onCollapsedClick = () => {},
  onSelectionChange = () => {},
  geometry = null,
} = {}) {
  if (!textLayer || !document || !window) return () => {};
  let session = null;
  const rows = geometry || createPdfSelectionRows(textLayer, {document, window});
  const usePointerEvents = typeof window.PointerEvent === 'function';
  const startEvent = usePointerEvents ? 'pointerdown' : 'mousedown';
  const moveEvent = usePointerEvents ? 'pointermove' : 'mousemove';
  const endEvent = usePointerEvents ? 'pointerup' : 'mouseup';

  const releasePointer = () => {
    const pointerId = session?.pointerId;
    if (pointerId === null || pointerId === undefined
        || typeof textLayer.releasePointerCapture !== 'function') return;
    try {
      textLayer.releasePointerCapture(pointerId);
    } catch (_error) {
      // The browser may already have released capture as the pointer ended.
    }
  };

  const blockNativeSelection = (event) => {
    if (session) event.preventDefault?.();
  };

  const hideHandlesOutsideSelection = (event) => {
    const target = event?.target;
    if (target?.closest?.('.incremento-pdf-selection-resize-handle')) return;
    onSelectionHandlesChange(false);
  };

  const update = (event) => {
    if (!session) return false;
    event.preventDefault?.();
    const caret = caretAtStablePoint(document, textLayer, session, event.clientX, event.clientY, rows.read());
    if (!caret?.startContainer || !textLayer.contains(caret.startContainer)) return false;
    if (!caretMovementMatchesPointer(document, session, caret, event.clientY)) return false;
    if (session.caretNode === caret.startContainer && session.caretOffset === caret.startOffset) return true;
    const next = preciseRangeFromAnchor(document, session.anchor, caret);
    if (!next || !textLayer.contains(next.commonAncestorContainer)) return false;
    const replaced = replaceSelection(window, next);
    if (replaced) {
      session.caretNode = caret.startContainer;
      session.caretOffset = caret.startOffset;
      if (!session.moved && !next.collapsed) {
        session.moved = true;
        onSelectionHandlesChange(true);
      }
      onSelectionChange();
    }
    return replaced;
  };

  const finish = (event) => {
    if (!session) return;
    update(event);
    const clickPoint = session.moved ? null : {
      clientX: Number(event?.clientX),
      clientY: Number(event?.clientY),
    };
    releasePointer();
    session = null;
    if (clickPoint) onCollapsedClick(clickPoint);
  };

  const cancel = () => {
    if (!session) return;
    releasePointer();
    session = null;
    onSelectionHandlesChange(false);
  };

  const start = (event) => {
    if (event.button !== 0 || Number(event.detail || 1) > 1
        || (usePointerEvents && event.isPrimary === false)
        || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    const initialSession = {};
    const caret = caretAtStablePoint(
      document,
      textLayer,
      initialSession,
      event.clientX,
      event.clientY,
      rows.read(),
    );
    if (!caret?.startContainer || !textLayer.contains(caret.startContainer)) return;
    event.preventDefault?.();
    const anchor = typeof caret.cloneRange === 'function' ? caret.cloneRange() : caret;
    anchor.collapse?.(true);
    if (!replaceSelection(window, anchor)) return;
    const pointerId = usePointerEvents && Number.isFinite(event.pointerId) ? event.pointerId : null;
    session = {
      anchor,
      pointerId,
      lastPointerY: Number(event.clientY),
      lastCaretPoint: caretVisualPoint(document, caret),
      textRows: initialSession.textRows,
      activeRow: initialSession.activeRow,
      caretNode: caret.startContainer,
      caretOffset: caret.startOffset,
      moved: false,
    };
    onSelectionHandlesChange(false);
    onSelectionChange();
    if (pointerId !== null && typeof textLayer.setPointerCapture === 'function') {
      try {
        textLayer.setPointerCapture(pointerId);
      } catch (_error) {
        // Document-level listeners still keep the drag active without capture.
      }
    }
  };

  textLayer.addEventListener(startEvent, start, true);
  document.addEventListener(startEvent, hideHandlesOutsideSelection, true);
  document.addEventListener(moveEvent, update, true);
  document.addEventListener(endEvent, finish, true);
  if (usePointerEvents) document.addEventListener('pointercancel', cancel, true);
  document.addEventListener('mousedown', blockNativeSelection, true);
  document.addEventListener('selectstart', blockNativeSelection, true);
  document.addEventListener('dragstart', blockNativeSelection, true);
  return () => {
    if (!geometry) rows.dispose();
    releasePointer();
    session = null;
    onSelectionHandlesChange(false);
    textLayer.removeEventListener(startEvent, start, true);
    document.removeEventListener(startEvent, hideHandlesOutsideSelection, true);
    document.removeEventListener(moveEvent, update, true);
    document.removeEventListener(endEvent, finish, true);
    if (usePointerEvents) document.removeEventListener('pointercancel', cancel, true);
    document.removeEventListener('mousedown', blockNativeSelection, true);
    document.removeEventListener('selectstart', blockNativeSelection, true);
    document.removeEventListener('dragstart', blockNativeSelection, true);
  };
}

/** Resolve an endpoint drag while keeping blank horizontal space on the active row. */
export function stablePdfEndpointCaret(textLayer, currentRange, endpoint, clientX, clientY, {
  document = globalThis.document,
  dragState = {},
  geometry = null,
} = {}) {
  if (!textLayer || !currentRange || !['start', 'end'].includes(endpoint)) return null;
  if (dragState && typeof dragState === 'object') {
    const layout = geometry?.read() || {
      rows: dragState.textRows || collectTextRowRects(document, textLayer), left: 0, top: 0,
    };
    if (dragState.textRows !== layout.rows) {
      dragState.textRows = layout.rows;
      dragState.activeRow = null;
    }
    if (!dragState.activeRow && layout.rows.length) {
      try {
        const boundary = document.createRange();
        const container = endpoint === 'start' ? currentRange.startContainer : currentRange.endContainer;
        const offset = endpoint === 'start' ? currentRange.startOffset : currentRange.endOffset;
        boundary.setStart(container, offset);
        boundary.collapse(true);
        const point = caretVisualPoint(document, boundary);
        if (point) dragState.activeRow = nearestTextRow(layout.rows, point.x - layout.left, point.y - layout.top);
      } catch (_error) {
        // Fall through to pointer-based row resolution below.
      }
    }
    return caretAtStablePoint(document, textLayer, dragState, clientX, clientY, layout);
  }
  return caretRangeAtPoint(document, Number(clientX), Number(clientY));
}

/** Listen for earlier samples only while the live handle owns pointer capture. */
export function observePdfHandleRawMoves(handle, pointerId, move, {
  document = globalThis.document,
  window = globalThis.window,
} = {}) {
  if (!Number.isFinite(pointerId) || !('onpointerrawupdate' in window) || !handle?.hasPointerCapture) return null;
  let latestSample = -Infinity;
  let latestRawSample = -Infinity;
  const rawMove = event => {
    if (event.pointerId !== pointerId || !(event.buttons & 1)
        || !handle.hasPointerCapture(pointerId) || event.timeStamp < latestSample) return;
    latestSample = latestRawSample = event.timeStamp;
    move(event);
  };
  const options = {capture: true};
  document.addEventListener('pointerrawupdate', rawMove, options);
  return {
    acceptPointerMove(event) {
      // The dispatched pointermove timestamp can be frame-aligned. Compare
      // its newest original sample so an older position cannot undo a raw move.
      const stamp = event.getCoalescedEvents?.().at(-1)?.timeStamp ?? event.timeStamp;
      if (stamp <= latestRawSample || stamp < latestSample) return false;
      latestSample = stamp;
      return true;
    },
    dispose() {
      document.removeEventListener('pointerrawupdate', rawMove, options);
    },
  };
}

/** Move one endpoint of the real browser selection and retain the other. */
export function movePdfSelectionEndpoint(textLayer, currentRange, endpoint, clientX, clientY, {
  document = globalThis.document,
  window = globalThis.window,
  dragState = null,
  geometry = null,
  onSelectionChange = () => {},
} = {}) {
  if (!textLayer || !currentRange || !['start', 'end'].includes(endpoint)) return null;
  const caret = stablePdfEndpointCaret(
    textLayer,
    currentRange,
    endpoint,
    clientX,
    clientY,
    { document, dragState, geometry },
  );
  if (!caret?.startContainer || !textLayer.contains(caret.startContainer)) return null;
  const atStart = endpoint === 'start';
  if (caret.startContainer === (atStart ? currentRange.startContainer : currentRange.endContainer)
      && caret.startOffset === (atStart ? currentRange.startOffset : currentRange.endOffset)) {
    return !currentRange.collapsed && textLayer.contains(currentRange.commonAncestorContainer)
      ? currentRange : null;
  }
  try {
    const next = document.createRange();
    if (endpoint === 'start') {
      next.setStart(caret.startContainer, caret.startOffset);
      next.setEnd(currentRange.endContainer, currentRange.endOffset);
    } else {
      next.setStart(currentRange.startContainer, currentRange.startOffset);
      next.setEnd(caret.startContainer, caret.startOffset);
    }
    if (next.collapsed || !textLayer.contains(next.commonAncestorContainer)) return null;
    if (!replaceSelection(window, next)) return null;
    onSelectionChange();
    return next;
  } catch (_error) {
    return null;
  }
}

/**
 * Observe the native selection and publish merged geometry for its blue overlay.
 * CSS ::selection paints each PDF.js span separately, leaving word spaces clear;
 * the overlay fills those spaces using the same merge rule as saved highlights.
 * The browser's Range stays intact so copying, extraction, and highlight creation
 * continue to receive the original selected text and exact selection endpoints.
 */
// A resize crossing a word or line boundary should still paint in the same
// input turn. Keep long passages on the frame-coalesced path.
function isShortResizeRange(document, range) {
  const walker = document.createTreeWalker(range.commonAncestorContainer, 4); // SHOW_TEXT
  walker.currentNode = range.startContainer;
  for (let count = 1; count < 8; count++) {
    const node = walker.nextNode();
    if (!node) break;
    if (node === range.endContainer) return true;
  }
  return false;
}

export function observePdfTextSelection(textLayer, onChange, {
  document = globalThis.document,
  window = globalThis.window,
} = {}) {
  let frame = null;
  let geometryChanged = false;
  let previous = null;
  const update = (selection = window.getSelection()) => {
    frame = null;
    const force = geometryChanged;
    geometryChanged = false;
    if (!selection || selection.isCollapsed || !selection.rangeCount) {
      if (force || previous !== null) onChange([]);
      previous = null;
      return;
    }
    const singleRange = selection.rangeCount === 1 ? selection.getRangeAt(0) : null;
    const endpoints = singleRange?.startContainer && [
      singleRange.startContainer, singleRange.startOffset, singleRange.endContainer, singleRange.endOffset,
    ];
    if (!force && endpoints && previous && endpoints.every((value, index) => previous[index] === value)) return;
    previous = endpoints || [];
    const rects = [];
    const layerRect = textLayer.getBoundingClientRect();
    for (let index = 0; index < selection.rangeCount; index += 1) {
      const range = singleRange || selection.getRangeAt(index);
      // A selection in the toolbar or another document must clear this preview.
      if (!textLayer.contains(range.commonAncestorContainer)) {
        onChange([]);
        return;
      }
      // DOM rectangles already include zoom. Subtract the text-layer origin to
      // get local CSS pixels; the live overlay must not scale them a second time.
      rects.push(...Array.from(range.getClientRects(), rect => ({
        x: rect.left - layerRect.left,
        y: rect.top - layerRect.top,
        w: rect.width,
        h: rect.height,
      })));
    }
    onChange(normalizePdfHighlightRects(rects), layerRect);
  };
  const selectionChanged = () => {
    // Dragging can emit many selection changes. Read layout once per frame and
    // use the latest Range rather than queueing an update for every mouse move.
    if (frame === null) frame = window.requestAnimationFrame(() => update());
  };
  const schedule = () => {
    geometryChanged = true;
    selectionChanged();
  };
  const paint = ({resize = false} = {}) => {
    const selection = window.getSelection();
    const range = selection?.rangeCount === 1 ? selection.getRangeAt(0) : null;
    if (!range || range.startContainer?.nodeType !== 3 || range.endContainer?.nodeType !== 3
        || (range.startContainer !== range.endContainer
          && !(resize && textLayer.contains(range.commonAncestorContainer) && isShortResizeRange(document, range)))) {
      selectionChanged();
      return;
    }
    // These short ranges have bounded layout work. Keep the handle and overlay
    // attached to the pointer without waiting for another refresh cycle.
    if (frame !== null) window.cancelAnimationFrame(frame);
    update(selection);
  };
  // PDF.js replaces spans on page/document changes. Re-read the Range then too,
  // so a preview cannot keep painting boxes from text that has been removed.
  const observer = new window.MutationObserver(schedule);
  observer.observe(textLayer, { childList: true, subtree: true, characterData: true });
  document.addEventListener('selectionchange', selectionChanged);
  schedule();

  const dispose = () => {
    // Closing the reader or restarting observation after a render change must
    // detach listeners and cancel pending work before it can update stale state.
    document.removeEventListener('selectionchange', selectionChanged);
    observer.disconnect();
    if (frame !== null) window.cancelAnimationFrame(frame);
  };
  return {schedule, paint, dispose};
}

// Coordinates are local to the zoomed text layer. Keep the selection actions
// clear of the 24px endpoint pins and the fixed toolbar.
export function pdfSelectionMarkPosition(boxes, bounds, viewportWidth, toolbarTop, width = 32) {
  const first = boxes[0];
  const last = boxes[boxes.length - 1];
  const right = viewportWidth - bounds.left;
  const bottom = toolbarTop - bounds.top;
  const below = last.y + last.h + 6;
  const above = first.y - 38;
  const useStart = below + 32 > bottom && above + bounds.top >= 4;
  const x = useStart ? first.x : last.x + last.w;
  return {
    left: Math.max(4 - bounds.left, Math.min(right - width - 4,
      x + 20 + width <= right ? x + 16 : x - width - 16)),
    top: useStart ? above : Math.max(4 - bounds.top, Math.min(bottom - 36, below)),
  };
}
