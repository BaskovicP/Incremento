import {useEffect, useState} from 'react';
import PdfViewer from './PdfViewer.jsx';
import {sharedPdfReaderStartup} from './sharedPdfReader.mjs';
import {createReaderLanguage} from './i18n.mjs';

/** The side pane mounts the actual reader; only its Python bridge and scope differ. */
export default function SharedReferencePdfViewer() {
  const [config, setConfig] = useState(null);
  const [generation, setGeneration] = useState(0);
  useEffect(() => {
    let current;
    const setSource = data => {
      window._pdfWorkerSrc = data.worker;
      window._pdfFileUrl = data.url;
      window._incPdfByteRange = data.byte_range || null;
    };
    const start = data => {
      const {pending, highlights} = sharedPdfReaderStartup(data);
      current = data;
      setSource(data);
      window._incPdfHighlights = highlights;
      window._pdfNativeHighlightsVisible = data.native_highlights_visible === true;
      window._incPdfPending = pending;
      setConfig(data);
      setGeneration(value => value + 1);
    };
    window.incrementoReferenceStart = start;
    window.incrementoReferenceReload = start;
    window.incrementoReferenceRefresh = data => {
      if (!current) {
        start(data);
        return;
      }
      if (data.card_id !== current.card_id || data.filename !== current.filename) return;
      const highlights = data.highlights || [];
      const nativeHighlightsVisible = data.native_highlights_visible === true;
      setSource(data);
      if (window._incPdfPending?.cardId === data.card_id) {
        // Keep the explicit navigation while the new inner viewer mounts.
        window._incPdfHighlights = highlights;
        window._pdfNativeHighlightsVisible = nativeHighlightsVisible;
      } else if (!window.incrementoPdfRefresh?.({cardId: data.card_id, highlights, nativeHighlightsVisible})) {
        start(data);
      }
    };
    if (window._incReferencePending) {
      start(window._incReferencePending);
      window._incReferencePending = null;
    }
    return () => {
      delete window.incrementoReferenceStart;
      delete window.incrementoReferenceReload;
      delete window.incrementoReferenceRefresh;
    };
  }, []);
  if (!config) return null;
  const tr = createReaderLanguage(config.locale, config.custom_language).tr;
  const send = (action, location) => window.incrementoReferenceCommand?.({action, ...location});
  return <PdfViewer key={generation} readingOnly referenceControls={({ready, copyLocation}) => <>
    <button disabled={!ready} onMouseDown={event => event.preventDefault()}
      onClick={() => {
        const location = copyLocation();
        if (location) send('copy', location);
      }}>{tr('reader_copy_link_to_place')}</button>
    <button onClick={() => send('pin')}>{tr('reader_reference_pin')}</button>
    <button disabled={!ready} onClick={() => send('open')}>{tr('reader_reference_open')}</button>
    <button onClick={() => send('close')}>{tr('reader_close')}</button>
  </>} />;
}
