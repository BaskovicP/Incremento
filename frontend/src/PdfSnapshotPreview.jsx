import {useEffect, useLayoutEffect, useRef, useState} from 'react';
import {renderSavedSnapshot} from './pdfSnapshot.mjs';

function SnapshotImage({doc, page, rect, large, tr}) {
  const host = useRef(null);
  const [status, setStatus] = useState('loading');
  useEffect(() => {
    const node = host.current;
    const controller = new globalThis.AbortController();
    const {signal} = controller;
    setStatus('loading');
    const paint = async () => {
      const canvas = document.createElement('canvas');
      try {
        await renderSavedSnapshot(doc, page, rect, canvas, large ? 3200 : 800, signal);
        if (signal.aborted) return;
        canvas.style.cssText = 'display:block;width:100%;height:100%;object-fit:contain';
        node.replaceChildren(canvas);
        setStatus('ready');
      } catch {
        if (!signal.aborted) setStatus('error');
      }
    };
    let observer;
    if (large) void paint();
    else {
      observer = new globalThis.IntersectionObserver(entries => {
        if (signal.aborted || !entries.some(entry => entry.isIntersecting)) return;
        observer.disconnect();
        void paint();
      });
      observer.observe(node);
    }
    return () => {
      controller.abort();
      observer?.disconnect();
      node.replaceChildren();
    };
  }, [doc, page, rect, large]);
  return <div style={{position: 'relative', height: '100%'}}>
    <div role="img" aria-label={tr('reader_snapshot')} ref={host} style={{height: '100%'}} />
    {status !== 'ready' && <span role="status" style={{position: 'absolute', inset: 0, display: 'grid', placeItems: 'center'}}>
      {tr(status === 'error' ? 'reader_render_error' : 'reader_link_preview_loading')}
    </span>}
  </div>;
}

function SnapshotDialog({tr, onClose, ...image}) {
  const dialog = useRef(null);
  const pane = useRef(null);
  const drag = useRef(null);
  const [zoom, setZoom] = useState(1);
  const previous = useRef(1);
  const adjust = delta => setZoom(value => Math.min(8, Math.max(1, value + delta)));
  useLayoutEffect(() => {
    const node = dialog.current;
    node.showModal();
    return () => node.close();
  }, []);
  useLayoutEffect(() => {
    const node = pane.current;
    const ratio = zoom / previous.current;
    node.scrollLeft = (node.scrollLeft + node.clientWidth / 2) * ratio - node.clientWidth / 2;
    node.scrollTop = (node.scrollTop + node.clientHeight / 2) * ratio - node.clientHeight / 2;
    previous.current = zoom;
  }, [zoom]);
  const label = tr('reader_snapshot') + ' · ' + tr('reader_page_number', {page: image.page});
  return <dialog ref={dialog} aria-label={label} onClose={onClose}
    onClick={e => e.stopPropagation()}
    onKeyDown={e => {
      e.stopPropagation();
      if (['+', '=', '-', '0'].includes(e.key)) {
        e.preventDefault();
        if (e.key === '0') setZoom(1);
        else adjust(e.key === '-' ? -0.5 : 0.5);
      }
    }}
    style={{width: '94vw', height: '90vh', background: '#202124', color: '#eee',
      border: '1px solid #666', borderRadius: 10, padding: 0, overflow: 'hidden'}}>
    <div style={{height: '100%', display: 'flex', flexDirection: 'column'}}>
      <div style={{display: 'flex', alignItems: 'center', flexWrap: 'wrap', padding: 10, gap: 8}}>
        <strong style={{marginRight: 'auto'}}>{label}</strong>
        <button aria-label={tr('reader_zoom_out')} title={tr('reader_zoom_out')} disabled={zoom <= 1} onClick={() => adjust(-0.5)}>−</button>
        <output>{zoom * 100}%</output>
        <button aria-label={tr('reader_zoom_in')} title={tr('reader_zoom_in')} disabled={zoom >= 8} onClick={() => adjust(0.5)}>+</button>
        <button title={tr('reader_zoom') + ' 100% (0)'} onClick={() => setZoom(1)}>100%</button>
        <button onClick={() => dialog.current.close()}>{tr('reader_close')}</button>
      </div>
      <div ref={pane} tabIndex={0} style={{flex: 1, overflow: 'auto', background: '#141414',
        cursor: zoom > 1 ? 'grab' : 'default', touchAction: 'none', userSelect: 'none'}}
        onPointerDown={e => {
          if (e.button !== 0 || zoom === 1) return;
          const node = e.currentTarget;
          node.setPointerCapture(e.pointerId);
          drag.current = {x: node.scrollLeft + e.clientX, y: node.scrollTop + e.clientY};
        }}
        onPointerMove={e => {
          if (!drag.current || !e.currentTarget.hasPointerCapture(e.pointerId)) return;
          e.currentTarget.scrollTo(drag.current.x - e.clientX, drag.current.y - e.clientY);
        }}
        onLostPointerCapture={() => {drag.current = null;}}>
        <div style={{width: zoom * 100 + '%', height: zoom * 100 + '%'}}>
          <SnapshotImage {...image} tr={tr} large />
        </div>
      </div>
    </div>
  </dialog>;
}

export default function PdfSnapshotPreview({doc, page, rect, tr}) {
  const [open, setOpen] = useState(false);
  const label = tr('reader_snapshot') + ' · ' + tr('reader_zoom_in');
  return <>
    <button type="button" aria-label={label} title={label}
      style={{width: '100%', height: 'clamp(90px, 22vh, 180px)', padding: 4, cursor: 'zoom-in'}}
      onClick={e => {e.stopPropagation(); setOpen(true);}}>
      <SnapshotImage doc={doc} page={page} rect={rect} tr={tr} />
    </button>
    {open && <SnapshotDialog doc={doc} page={page} rect={rect} tr={tr} onClose={() => setOpen(false)} />}
  </>;
}
