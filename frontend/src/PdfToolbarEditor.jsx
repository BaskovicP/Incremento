import {useEffect, useRef, useState} from 'react';

// Only explicit row boundaries are stored. CSS handles wrapping within a row.
function rowsOf({items, breaks = []}) {
  const rows = [];
  for (const key of items) {
    if (!rows.length || breaks.includes(key)) rows.push([]);
    rows.at(-1).push(key);
  }
  return rows;
}

function moveSection(layout, key, destination) {
  const rows = rowsOf(layout);
  const from = rows.findIndex(row => row[0] === key);
  if (from < 0 || from === destination || destination < 0 || destination >= rows.length) return layout;
  const [section] = rows.splice(from, 1);
  rows.splice(destination, 0, section);
  return {...layout, items: rows.flat(), breaks: rows.slice(1).map(row => row[0])};
}

function arrange(layout, key, target, after = false) {
  if (key === target) return layout;
  const rows = rowsOf(layout).map(row => row.filter(id => id !== key)).filter(row => row.length);
  if (target === 'new') rows.push([key]);
  else if (target !== 'remove') {
    const row = rows.find(group => group.includes(target));
    if (!row) return layout;
    row.splice(row.indexOf(target) + Number(after), 0, key);
  }
  const sizes = {...layout.sizes};
  if (target === 'remove') delete sizes[key];
  return {...layout, items: rows.flat(), breaks: rows.slice(1).map(row => row[0]), sizes};
}

function resized(layout, key, percent) {
  const size = Math.min(150, Math.max(80, Math.round(percent)));
  return {...layout, sizes: {...layout.sizes, [key]: size}};
}

export default function PdfToolbarEditor({tr, tools, layout, edit, setEdit, groups, allowCustom, onSave}) {
  const drag = useRef(null);
  const [moving, setMoving] = useState(null);
  const rows = rowsOf(layout);
  const header = useRef(null);
  const ghost = useRef(null);
  const {items, breaks = [], sizes = {}} = layout;
  const selected = edit?.selected;
  const index = items.indexOf(selected);
  const size = sizes[selected] ?? 100;
  const editing = !!edit;
  const available = Object.keys(tools).filter(key => !items.includes(key));

  useEffect(() => {
    if (!editing) {
      setMoving(null);
      return;
    }
    header.current?.focus({preventScroll: true});
    function escape(event) {
      if (event.key !== 'Escape') return;
      event.preventDefault();
      event.stopPropagation();
      drag.current = null;
      setEdit(null);
    }
    window.addEventListener('keydown', escape, true);
    return () => {
      drag.current = null;
      window.removeEventListener('keydown', escape, true);
    };
  }, [editing, setEdit]);

  function update(next, key = selected) {
    setEdit({...edit, layout: next, selected: key});
  }

  function start(event, key, kind = 'tool') {
    if (event.button !== 0 || drag.current) return;
    event.preventDefault();
    // Capture on the stable surface. A tool can change parents as it crosses rows.
    event.currentTarget.closest('[data-toolbar-surface]').setPointerCapture(event.pointerId);
    drag.current = {id: event.pointerId, key, kind, start: layout, x: event.clientX, y: event.clientY};
    update(layout, key);
  }

  function move(event) {
    const d = drag.current;
    if (!d || d.id !== event.pointerId) return;
    const dx = event.clientX - d.x;
    if (d.kind === 'resize') {
      update(resized(d.start, d.key, (d.start.sizes?.[d.key] ?? 100) + dx), d.key);
      return;
    }
    if (!d.moving && Math.hypot(dx, event.clientY - d.y) < 4) return;
    if (!d.moving) {
      d.moving = true;
      setMoving({key:d.key, kind:d.kind});
    }
    const pane = event.currentTarget?.closest('#pdf-controls');
    if (pane) {
      const bounds = pane.getBoundingClientRect();
      if (event.clientY < bounds.top + header.current.offsetHeight + 20) pane.scrollTop -= 14;
      if (event.clientY > bounds.bottom - 24) pane.scrollTop += 14;
    }
    if (ghost.current) {
      const area = event.currentTarget.getBoundingClientRect();
      const label = ghost.current;
      label.hidden = false;
      label.style.left = Math.max(0, Math.min(event.clientX - area.left + 12, area.width - label.offsetWidth)) + 'px';
      label.style.top = (event.clientY - area.top - label.offsetHeight - 8) + 'px';
    }
    const underPointer = document.elementFromPoint(event.clientX, event.clientY);
    if (d.kind === 'section') {
      const section = underPointer?.closest('[data-section]');
      if (!section || (event.currentTarget && !event.currentTarget.contains(section))) return;
      const from = rows.findIndex(row => row[0] === d.key);
      const to = rows.findIndex(row => row[0] === section.dataset.section);
      if (to < 0 || to === from) return;
      const rect = section.getBoundingClientRect();
      const midpoint = rect.top + rect.height / 2;
      if (to < from ? event.clientY <= midpoint : event.clientY >= midpoint) {
        update(moveSection(layout, d.key, to), d.key);
      }
      return;
    }
    const hit = underPointer?.closest('[data-toolbar-item], [data-new-row], [data-row-end]');
    if (!hit || (event.currentTarget && !event.currentTarget.contains(hit))) return;
    const target = hit.dataset.toolbarItem ?? hit.dataset.rowEnd ?? 'new';
    if (target === d.key) return;
    const rect = hit.getBoundingClientRect();
    const after = !!hit.dataset.rowEnd || event.clientX > rect.left + rect.width / 2;
    const next = arrange(layout, d.key, target, after);
    if (next.items.join() !== items.join() || next.breaks.join() !== breaks.join()) update(next, d.key);
  }

  function finish(event, cancel = false) {
    const d = drag.current;
    if (!d || d.id !== event.pointerId) return;
    drag.current = null;
    setMoving(null);
    if (ghost.current) ghost.current.hidden = true;
    if (cancel) update(d.start, d.key);
  }

  function split() {
    update({...layout, breaks: breaks.includes(selected)
      ? breaks.filter(key => key !== selected) : [...breaks, selected]});
  }

  function add(key) {
    const next = arrange(layout, key, selected, true);
    update(next, key);
  }

  return <div data-toolbar-surface="true" style={{position:'relative'}} role="group"
    aria-label={edit ? tr('reader_customize_pdf_controls') : tr('reader_pdf_tools')}
    onPointerMove={move} onPointerUp={finish} onPointerCancel={event => finish(event, true)}
    onLostPointerCapture={event => finish(event, true)}>
    <style>{`
      #pdf-controls .drag-label { position:absolute; z-index:6; pointer-events:none; padding:5px 9px;
        color:white; background:#235785; border:1px solid #8cc9ff; border-radius:6px; font-size:12px;
        max-width:80%; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; box-shadow:0 3px 8px #0007; }
      #pdf-controls .edit-header { position:sticky; top:-6px; background:#242428; z-index:4;
        border-bottom:1px solid #52525a; padding:5px 0; display:flex; align-items:center; gap:5px; }
      #pdf-controls .edit-header button { padding:3px 8px; font-size:12px; }
      #pdf-controls .edit-header button[aria-pressed=true], #pdf-controls .edit-header .save {
        background:#214a6e; border-color:#64aff2; color:#def1ff; }
      #pdf-controls .edit-header button:disabled { cursor:default; }
      #pdf-controls .tool-row { display:flex; align-items:center; gap:8px; padding:5px 2px; }
      #pdf-controls .tool-section { display:grid; grid-template-columns:24px minmax(0,1fr);
        align-items:stretch; gap:7px; padding:4px; border-radius:6px; }
      #pdf-controls .tool-section + .tool-section { margin-top:4px; }
      #pdf-controls .tool-section .section-grip { padding:0; cursor:grab; touch-action:none;
        color:#bcd8f4; font-size:17px; background:#303941; border:1px solid #536373; border-radius:5px; }
      #pdf-controls .tool-section .section-grip:hover { background:#385471; border-color:#83bdff; }
      #pdf-controls [data-moving] { outline:2px solid #83caff; outline-offset:0;
        background:rgba(60,153,242,.14); box-shadow:inset 0 0 0 1px #152c40; }
      #pdf-controls [data-moving=section] .section-grip { cursor:grabbing; }
      #pdf-controls .saved-section + .saved-section { border-top:1px solid #47474f; }
      #pdf-controls .tool-slot { position:relative; max-width:100%; border-radius:6px; }
      #pdf-controls .tool-slot.selected { outline:2px solid #74bbff; outline-offset:1px; }
      #pdf-controls .tool-slot .grip, #pdf-controls .tool-slot .resize {
        position:absolute; inset:0; width:100%; height:100%; min-height:0; padding:0;
        border:0; border-radius:6px; background:transparent; cursor:grab; touch-action:none; }
      #pdf-controls .tool-slot .grip:hover { background:#7abaff21; outline:1px solid #74bbff; }
      #pdf-controls .tool-slot .resize { left:auto; right:-3px; width:9px; cursor:ew-resize; }
      #pdf-controls .resize::after { content:''; position:absolute; right:2px; top:22%; bottom:22%;
        width:3px; background:#80c6ff; border-radius:3px; }
      #pdf-controls .tool-drop { border:1px dashed #737987; padding:6px; color:#bbdafa;
        border-radius:6px; text-align:center; font-size:12px; }
      #pdf-controls .tool-help { color:#c6c7d0; font-size:12px; padding:6px 0; }
      #pdf-controls .tool-options { display:flex; align-items:center; gap:6px; padding:5px 0; }
    `}</style>
    {edit && <>
      <span className="drag-label" hidden aria-hidden="true" ref={ghost}>
        {moving?.kind === 'section'
          ? tr('reader_move_section', {number: rows.findIndex(row => row[0] === moving.key) + 1})
          : tr(`reader_${selected}`)}
      </span>
      <div className="edit-header" ref={header} tabIndex={-1}>
        {allowCustom && <>
          <button aria-pressed={!layout.active} onClick={() => update({...layout, active:false})}>{tr('reader_default_toolbar')}</button>
          <button aria-pressed={layout.active} onClick={() => update({...layout, active:true})}>{tr('reader_my_toolbar')}</button>
        </>}
        <button style={{marginLeft:'auto'}} onClick={() => setEdit(null)}>{tr('reader_cancel')}</button>
        <button className="save" onClick={onSave}>{tr('reader_done')}</button>
        {layout.active && <div className="reader-control-cluster">
          <button title={tr('reader_earlier')} aria-label={tr('reader_earlier')} disabled={index <= 0}
            onClick={() => update(arrange(layout, selected, items[index - 1]))}>←</button>
          <button title={tr('reader_later')} aria-label={tr('reader_later')} disabled={index >= items.length - 1}
            onClick={() => update(arrange(layout, selected, items[index + 1], true))}>→</button>
          <button disabled={index <= 0} onClick={split}>{tr(breaks.includes(selected) ? 'reader_join_row' : 'reader_split_row')}</button>
          <button title={tr('reader_smaller')} aria-label={tr('reader_smaller')} disabled={size <= 80}
            onClick={() => update(resized(layout, selected, size - 10))}>−</button>
          <span style={{fontSize:12}}>{size}%</span>
          <button title={tr('reader_larger')} aria-label={tr('reader_larger')} disabled={size >= 150}
            onClick={() => update(resized(layout, selected, size + 10))}>+</button>
          <button disabled={items.length === 1} onClick={() =>
            update(arrange(layout, selected, 'remove'), items[index + 1] ?? items[index - 1])}>{tr('reader_remove_tool')}</button>
        </div>}
      </div>
      {layout.active ? <div className="tool-help">{tr('reader_toolbar_help')}</div> :
        <div className="tool-options">
          {groups.map(([key, label]) => <label key={key}>
            <input type="checkbox" checked={edit.visible[key]} onChange={event =>
              setEdit({...edit, visible:{...edit.visible, [key]:event.target.checked}})} /> <span>{tr(label)}</span>
          </label>)}
          <button onClick={() => setEdit({...edit, visible:Object.fromEntries(groups.map(([key]) => [key, true]))})}>
            {tr('reader_show_all')}
          </button>
        </div>}
    </>}
    {layout.active && <div className="reader-personal" role="group" aria-label={tr('reader_my_toolbar')}>
      {rows.map((row, i) => <div key={row[0]} data-section={row[0]}
        className={edit ? 'tool-section' : 'saved-section'}
        data-moving={edit && moving?.kind === 'section' && moving.key === row[0] ? 'section' : undefined}>
        {edit && <button className="section-grip" data-section-grip={row[0]}
          aria-label={tr('reader_move_section', {number:i + 1})}
          title={tr('reader_move_section', {number:i + 1})}
          aria-keyshortcuts="ArrowUp ArrowDown" disabled={rows.length === 1}
          onPointerDown={event => start(event, row[0], 'section')}
          onKeyDown={event => {
            if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return;
            event.preventDefault();
            update(moveSection(layout, row[0], i + (event.key === 'ArrowUp' ? -1 : 1)), row[0]);
          }}>⠿</button>}
        <div className="tool-row">
          {row.map(key => <span key={key} data-toolbar-item={key}
            data-moving={edit && moving?.kind === 'tool' && moving.key === key ? 'tool' : undefined}
            className={'tool-slot reader-control-cluster' + (key === selected && !moving ? ' selected' : '')}
            style={{zoom:(sizes[key] ?? 100) / 100}}>
            <span className="reader-control-cluster" inert={edit ? '' : undefined}>{tools[key]}</span>
            {edit && <>
              <button data-grip={key} className="grip" aria-pressed={key === selected}
                aria-label={tr(`reader_${key}`)} title={tr(`reader_${key}`)}
                onPointerDown={event => start(event, key)}
                onClick={event => { if (!event.detail) update(layout, key); }} />
              {selected === key && <button className="resize" aria-pressed="false" title={tr('reader_resize_tool')}
                aria-label={tr('reader_resize_tool')} tabIndex={-1} onPointerDown={event => start(event, key, 'resize')} />}
            </>}
          </span>)}
          {edit && <span data-row-end={row.at(-1)} style={{alignSelf:'stretch', flexGrow:1}} />}
        </div>
      </div>)}
      {edit && <>
        <div className="tool-drop" data-new-row="true">＋ {tr('reader_new_row')}</div>
        {!!available.length && <div className="tool-options">
          <strong>{tr('reader_available_tools')}</strong>
          {available.map(key => <button key={key} onClick={() => add(key)}>＋ {tr(`reader_${key}`)}</button>)}
        </div>}
      </>}
    </div>}
  </div>;
}
