import { extensionApi as chrome } from "../shared/extensionApi.js";
import { installCompanionButtonHoverHelp } from "../shared/buttonHoverHelp.js";
import {
  buildLinkSaveTitleFromCandidates,
  DEFAULT_LINK_SAVE_SETTINGS,
  eventMatchesLinkSaveModifier,
  isSupportedLinkSaveUrl,
  LINK_SAVE_SETTINGS_KEY,
  normalizeLinkSaveSettings,
} from "../shared/linkSaveModel.js";
import { supportedVideoIdentity } from "../shared/url.js";
import {
  MAX_BROWSER_CAPTURE_HTML_CHARS,
  MAX_BROWSER_CAPTURE_IMAGE_BYTES,
  MAX_BROWSER_CAPTURE_SCREENSHOT_BYTES,
  MAX_BROWSER_CAPTURE_SELECTED_TEXT_CHARS,
  MAX_BROWSER_CAPTURE_SNAPSHOTS,
  buildBrowserCapturePayload,
  normalizeFieldMappings,
  normalizeBrowserCaptureSettings,
  updateMappingsForNoteType,
  normalizeBrowserCaptureSelectedText,
  validateBrowserCapturePayload,
  validateBrowserCaptureScreenshotDataUrl,
} from "../shared/browserCaptureModel.js";
import { readCaptureSelection } from "../shared/captureSelection.js";
import { capturePreviewDocument, captureResultKind } from "../shared/captureReview.js";
import { readPageContextFromTab } from "../shared/pageContext.js";
import {
  applyTagSuggestion,
  getTagSuggestions,
  normalizeAvailableTags,
} from "../shared/tagAutocomplete.js";
import { formatNumber, initializeLanguage, subscribeLanguage, t, tn, watchLanguageStorage } from "../shared/i18n.js";
import { refreshTrackingBadgeLanguage } from "../shared/trackingBadge.js";
import { focusCaptureSubmitButton, handleCaptureSubmitKey } from "../shared/captureFormKeyboard.js";
import { snapshotPageShortcutFallback } from "../shared/snapshotCapture.js";
import { requestExtensionRuntime } from "../shared/runtimeMessaging.js";
import { dismissPageToast, showPageToast } from "./toast.js";

(() => {
  const CONTENT_SCRIPT_VERSION = "browser-capture-v14";
  const BROWSER_CAPTURE_ROOT_ID = "incremento-browser-capture-root";
  const scriptState = (
    window.__incrementoContentScriptState
    && typeof window.__incrementoContentScriptState === "object"
  ) ? window.__incrementoContentScriptState : {};
  if (scriptState.version === CONTENT_SCRIPT_VERSION && scriptState.ready) {
    return;
  }
  window.__incrementoContentScriptState = {
    ...scriptState,
    version: CONTENT_SCRIPT_VERSION,
    ready: false,
  };
  window.__incrementoContentScriptVersion = CONTENT_SCRIPT_VERSION;

  const BROWSER_CAPTURE_SETTINGS_KEY = "incremento_browser_capture_settings";
  const DEFAULT_PRIORITY = 50;
  let linkSaveSettings = DEFAULT_LINK_SAVE_SETTINGS;
  let lastContextLinkInfo = null;
  let lastSavedBrowserMediaReference = null;
  let lastTrackingBadgeMode = "";
  const captureValidationMessage = (result) => {
    if (!result?.errorCode) return String(result?.error || "");
    const params = { ...result.errorParams };
    if (params.count != null) params.count = formatNumber(params.count);
    return t(result.errorCode, params, result.error);
  };
  globalThis.__incrementoLastSelectedText = String(globalThis.__incrementoLastSelectedText || "").trim();

  function getTrackedSelectionText() {
    const current = String(window.getSelection?.().toString() || "").trim();
    if (current) {
      globalThis.__incrementoLastSelectedText = current;
      return current;
    }
    return String(globalThis.__incrementoLastSelectedText || "").trim();
  }

  function rememberSelection() {
    if (isBrowserCaptureOpen()) return;
    const selection = window.getSelection?.();
    const text = String(selection?.toString() || "").trim();
    if (!text) return;
    globalThis.__incrementoLastSelectedText = text;
    try {
      const captured = readCaptureSelection(selection);
      globalThis.__incrementoLastSelection = { ...captured, url: window.location.href };
      globalThis.__incrementoSelectionError = "";
    } catch (error) {
      globalThis.__incrementoLastSelection = null;
      globalThis.__incrementoSelectionError = error.message;
    }
  }

  function selectionContext(selectedText) {
    const previous = globalThis.__incrementoLastSelection;
    if (globalThis.__incrementoSelectionError && !previous) {
      throw new Error(t("selected_text_too_large", {count: MAX_BROWSER_CAPTURE_SELECTED_TEXT_CHARS}));
    }
    return {
      originalSelectedText: selectedText,
      selectedHtml: previous?.selectedText === selectedText && previous?.url === window.location.href
        ? previous.selectedHtml : "",
    };
  }

  function showToast(text, options = {}) {
    return showPageToast(text, {...options, request: runtimeRequest});
  }

  async function loadLinkSaveSettings() {
    try {
      const data = await chrome.storage.local.get(LINK_SAVE_SETTINGS_KEY);
      linkSaveSettings = normalizeLinkSaveSettings(data?.[LINK_SAVE_SETTINGS_KEY]);
    } catch (_error) {
      linkSaveSettings = normalizeLinkSaveSettings(null);
    }
  }

  function findSupportedAnchor(target) {
    const element = target instanceof Element ? target : target?.parentElement || null;
    const anchor = element?.closest?.("a[href]");
    if (!anchor) {
      return null;
    }
    const href = String(anchor.href || anchor.getAttribute?.("href") || "").trim();
    if (!isSupportedLinkSaveUrl(href)) {
      return null;
    }
    return anchor;
  }

  function buildAnchorLinkInfo(anchor) {
    if (!anchor) {
      return null;
    }
    const url = String(anchor.href || anchor.getAttribute?.("href") || "").trim();
    if (!isSupportedLinkSaveUrl(url)) {
      return null;
    }
    const videoTitleCandidates = collectMatchingVideoTitleCandidates(anchor, url);
    const titleCandidates = [
      ...videoTitleCandidates,
      anchor.getAttribute?.("aria-label"),
      anchor.getAttribute?.("title"),
      anchor.querySelector?.("img[alt]")?.getAttribute?.("alt"),
      anchor.querySelector?.("[aria-label]")?.getAttribute?.("aria-label"),
      anchor.querySelector?.("[title]")?.getAttribute?.("title"),
      anchor.textContent,
    ];
    return {
      url,
      title: buildLinkSaveTitleFromCandidates(titleCandidates, url),
    };
  }

  function appendElementTitleCandidates(candidates, element) {
    if (!element) {
      return;
    }
    candidates.push(
      element.getAttribute?.("title"),
      element.getAttribute?.("data-title-no-tooltip"),
      element.textContent,
      element.getAttribute?.("aria-label"),
    );
  }

  function collectMatchingVideoTitleCandidates(anchor, url) {
    const identity = supportedVideoIdentity(url);
    if (!identity) {
      return [];
    }
    const candidates = [];
    const card = anchor.closest?.([
      "ytd-rich-item-renderer",
      "ytd-video-renderer",
      "ytd-grid-video-renderer",
      "ytd-compact-video-renderer",
      "ytd-playlist-video-renderer",
      "ytd-playlist-panel-video-renderer",
      "ytd-reel-item-renderer",
      "yt-lockup-view-model",
      "ytm-shorts-lockup-view-model",
      "[data-video-id]",
    ].join(", ")) || null;
    const scopes = card ? [card, document] : [document];
    for (const scope of scopes) {
      const links = scope === document ? document.links || [] : scope.querySelectorAll?.("a[href]") || [];
      const limit = Math.min(Number(links.length) || 0, scope === document ? 2_000 : 200);
      for (let index = 0; index < limit; index += 1) {
        const candidateLink = links[index];
        if (candidateLink === anchor) {
          continue;
        }
        const candidateUrl = String(
          candidateLink?.href || candidateLink?.getAttribute?.("href") || ""
        ).trim();
        if (supportedVideoIdentity(candidateUrl) !== identity) {
          continue;
        }
        appendElementTitleCandidates(candidates, candidateLink);
        appendElementTitleCandidates(
          candidates,
          candidateLink.querySelector?.("#video-title, #video-title-link, [data-title-no-tooltip]"),
        );
      }
    }
    return candidates;
  }

  function ensureTrackingBadge() {
    let badge = document.getElementById("incremento-tracking-badge");
    if (badge) {
      return badge;
    }
    badge = document.createElement("div");
    badge.id = "incremento-tracking-badge";
    Object.assign(badge.style, {
      position: "fixed",
      zIndex: 2147483646,
      top: "52px",
      right: "10px",
      display: "none",
      alignItems: "center",
      gap: "8px",
      padding: "8px 12px",
      background: "linear-gradient(135deg, rgba(10, 34, 64, 0.94), rgba(17, 83, 126, 0.94))",
      color: "#fff",
      fontSize: "12px",
      fontWeight: "700",
      fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
      letterSpacing: "0.08em",
      textTransform: "uppercase",
      borderRadius: "999px",
      boxShadow: "0 4px 14px rgba(0, 0, 0, 0.28)",
      backdropFilter: "blur(6px)",
      WebkitBackdropFilter: "blur(6px)",
      pointerEvents: "none",
    });

    const dot = document.createElement("span");
    dot.textContent = "●";
    Object.assign(dot.style, {
      color: "#53f2a5",
      fontSize: "13px",
      lineHeight: "1",
      textShadow: "0 0 8px rgba(83, 242, 165, 0.85)",
    });
    badge.appendChild(dot);

    const warning = document.createElement("span");
    warning.textContent = "⚠";
    Object.assign(warning.style, {
      color: "#ffd166",
      fontSize: "13px",
      lineHeight: "1",
      textShadow: "0 0 8px rgba(255, 209, 102, 0.55)",
    });
    badge.appendChild(warning);

    const label = document.createElement("span");
    label.id = "incremento-tracking-badge-label";
    label.textContent = t("tracking");
    badge.appendChild(label);

    document.documentElement.appendChild(badge);
    return badge;
  }

  function setTrackingBadge(visible, mode = "") {
    lastTrackingBadgeMode = visible ? mode : "";
    const badge = ensureTrackingBadge();
    const label = document.getElementById("incremento-tracking-badge-label");
    if (!badge || !label) {
      return;
    }
    if (!visible) {
      badge.style.display = "none";
      return;
    }
    label.textContent = mode === "web" ? t("tracking_web_card") : t("tracking");
    badge.style.display = "inline-flex";
  }

  function formatMediaTime(totalSeconds) {
    const t = Math.max(0, Math.floor(Number(totalSeconds) || 0));
    const h = Math.floor(t / 3600);
    const m = Math.floor((t % 3600) / 60);
    const s = t % 60;
    if (h > 0) {
      return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
    }
    return `${m}:${String(s).padStart(2, "0")}`;
  }

  function ensureSavedBrowserMediaBadge() {
    let badge = document.getElementById("incremento-browser-media-ref-badge");
    if (badge) {
      return badge;
    }
    badge = document.createElement("div");
    badge.id = "incremento-browser-media-ref-badge";
    Object.assign(badge.style, {
      position: "fixed",
      zIndex: 2147483645,
      top: "96px",
      right: "10px",
      display: "none",
      alignItems: "center",
      gap: "8px",
      maxWidth: "320px",
      padding: "9px 12px",
      background: "linear-gradient(135deg, rgba(28, 32, 48, 0.96), rgba(34, 62, 96, 0.96))",
      color: "#eef5ff",
      fontSize: "12px",
      fontWeight: "700",
      fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
      borderRadius: "14px",
      boxShadow: "0 5px 18px rgba(0, 0, 0, 0.30)",
      backdropFilter: "blur(6px)",
      WebkitBackdropFilter: "blur(6px)",
      pointerEvents: "auto",
    });

    const icon = document.createElement("span");
    icon.textContent = "▶";
    Object.assign(icon.style, {
      color: "#8fd3ff",
      fontSize: "11px",
      lineHeight: "1",
    });
    badge.appendChild(icon);

    const label = document.createElement("span");
    label.id = "incremento-browser-media-ref-badge-label";
    label.textContent = "";
    Object.assign(label.style, {
      flex: "1 1 auto",
      minWidth: "0",
    });
    badge.appendChild(label);

    const close = document.createElement("button");
    close.type = "button";
    close.textContent = "×";
    close.setAttribute("aria-label", t("saved_time_badge_dismiss"));
    Object.assign(close.style, {
      appearance: "none",
      border: "0",
      background: "transparent",
      color: "#a9bfdc",
      cursor: "pointer",
      fontSize: "16px",
      fontWeight: "700",
      lineHeight: "1",
      padding: "0 0 0 4px",
      margin: "0",
      pointerEvents: "auto",
    });
    close.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      savedBrowserMediaBadgeDismissed = true;
      badge.style.display = "none";
    });
    badge.appendChild(close);
    installCompanionButtonHoverHelp(badge);

    document.documentElement.appendChild(badge);
    return badge;
  }

  function setSavedBrowserMediaBadge(reference) {
    lastSavedBrowserMediaReference = reference;
    const badge = ensureSavedBrowserMediaBadge();
    const label = document.getElementById("incremento-browser-media-ref-badge-label");
    if (!badge || !label) {
      return;
    }
    const hasReference = Boolean(reference?.hasReference);
    if (!hasReference) {
      badge.style.display = "none";
      return;
    }
    if (savedBrowserMediaBadgeDismissed) {
      return;
    }
    const timeText = String(reference?.timeText || formatMediaTime(reference?.seconds));
    label.textContent = timeText ? t("last_saved_time", { time: timeText }) : t("last_saved");
    badge.style.display = "inline-flex";
  }

  function getRuntime() {
    try {
      return chrome?.runtime || null;
    } catch (_err) {
      return null;
    }
  }

  watchLanguageStorage();
  void initializeLanguage();
  subscribeLanguage(() => {
    const trackingBadge = document.getElementById("incremento-tracking-badge");
    refreshTrackingBadgeLanguage(trackingBadge, () => setTrackingBadge(true, lastTrackingBadgeMode));
    if (lastSavedBrowserMediaReference) setSavedBrowserMediaBadge(lastSavedBrowserMediaReference);
    const close = document.querySelector("#incremento-browser-media-ref-badge button");
    close?.setAttribute("aria-label", t("saved_time_badge_dismiss"));
    browserCaptureUi?.refreshLanguage?.();
  });
  void loadLinkSaveSettings();
  try {
    chrome?.storage?.onChanged?.addListener((changes, areaName) => {
      if (areaName !== "local" || !changes || !Object.prototype.hasOwnProperty.call(changes, LINK_SAVE_SETTINGS_KEY)) {
        return;
      }
      linkSaveSettings = normalizeLinkSaveSettings(changes[LINK_SAVE_SETTINGS_KEY]?.newValue);
    });
  } catch (_error) {
    // stale/invalidated context
  }

  try {
    const rt = getRuntime();
    rt?.onMessage?.addListener((msg, _sender, sendResponse) => {
      if (!msg || !msg.type) {
        return false;
      }
      if (msg.type === "SHOW_TOAST") {
        showToast(msg.text || "", {action: msg.action});
        sendResponse?.({ ok: true });
        return false;
      }
      if (msg.type === "TRIGGER_BROWSER_CAPTURE") {
        const mode = String(msg.mode || "").trim().toLowerCase();
        if (mode === "snapshot") {
          void startSnapshotCapture();
          sendResponse?.({ ok: true });
          return false;
        }
        const selectedText = getTrackedSelectionText();
        if (!selectedText) {
          showToast(t("select_page_text"));
          sendResponse?.({ ok: false });
          return false;
        }
        void openBrowserCaptureDialog({ mode: "selection", selectedText, snapshots: [] }).then(
          () => sendResponse?.({ ok: true }),
          (error) => {
            showToast(error?.message || t("open_capture_failed"));
            closeBrowserCaptureUi();
            sendResponse?.({ ok: false, error: String(error?.message || "") });
          }
        );
        return true;
      }
      if (msg.type === "GET_PAGE_CONTEXT") {
        const context = readPageContextFromTab(
          MAX_BROWSER_CAPTURE_HTML_CHARS,
          MAX_BROWSER_CAPTURE_SELECTED_TEXT_CHARS,
          {
            includeHtml: msg.includeHtml !== false,
            htmlScope: msg.htmlScope,
            preserveStyles: msg.preserveStyles === true,
          },
        );
        if (!context.ok) {
          sendResponse?.({ ...context, error: captureValidationMessage(context) });
          return false;
        }
        sendResponse?.(context);
        return false;
      }
      if (msg.type === "GET_CONTEXT_LINK_INFO") {
        const requestedUrl = String(msg.url || "").trim();
        let linkInfo = lastContextLinkInfo;
        if (requestedUrl && String(linkInfo?.url || "") !== requestedUrl) {
          let matchingAnchor = null;
          const links = document.links || [];
          const limit = Math.min(Number(links.length) || 0, 2_000);
          for (let index = 0; index < limit; index += 1) {
            const anchor = links[index];
            if (String(anchor?.href || anchor?.getAttribute?.("href") || "").trim() === requestedUrl) {
              matchingAnchor = anchor;
              break;
            }
          }
          linkInfo = buildAnchorLinkInfo(matchingAnchor || null);
        }
        sendResponse?.({
          ok: true,
          url: String(linkInfo?.url || ""),
          title: String(linkInfo?.title || ""),
        });
        return false;
      }
      if (msg.type === "GET_CURRENT_MEDIA_CONTEXT") {
        sendResponse?.(getCurrentMediaContext());
        return false;
      }
      if (msg.type === "APPLY_MEDIA_RESUME") {
        const ok = applyMediaResume(msg.seconds);
        sendResponse?.({ ok });
        return false;
      }
      if (msg.type === "UPDATE_BROWSER_MEDIA_REF_BADGE") {
        savedBrowserMediaBadgeDismissed = false;
        setSavedBrowserMediaBadge(msg.reference || null);
        sendResponse?.({ ok: true });
        return false;
      }
      return false;
    });
  } catch (_err) {
    // stale/invalidated context
  }

  let browserCaptureUi = null;
  let browserCaptureState = null;

  function runtimeRequest(message) {
    return requestExtensionRuntime(message, getRuntime());
  }

  async function loadBrowserCaptureMeta() {
    const response = await runtimeRequest({ type: "LOAD_BROWSER_CAPTURE_META" });
    if (!response?.ok) {
      throw new Error(String(response?.error || t("load_capture_meta_failed")));
    }
    return response;
  }

  async function submitBrowserCapture(payload) {
    const response = await runtimeRequest({ type: "SUBMIT_BROWSER_CAPTURE", payload });
    if (!response?.ok) {
      throw new Error(String(response?.error || t("failed_submit_capture")));
    }
    return response;
  }

  async function captureVisibleTabPng() {
    const response = await runtimeRequest({ type: "CAPTURE_VISIBLE_TAB" });
    if (!response?.ok || !response?.dataUrl) {
      const error = new Error(String(response?.error || t("failed_capture_tab")));
      error.code = response?.errorCode || "";
      throw error;
    }
    return response.dataUrl;
  }

  async function loadBrowserCaptureSettings(meta) {
    let stored = {};
    try {
      const data = await chrome.storage.local.get(BROWSER_CAPTURE_SETTINGS_KEY);
      stored = data?.[BROWSER_CAPTURE_SETTINGS_KEY] || {};
    } catch (_err) {
      stored = {};
    }
    return normalizeBrowserCaptureSettings(stored, meta);
  }

  async function saveBrowserCaptureSettings(settings) {
    try {
      await chrome.storage.local.set({
        [BROWSER_CAPTURE_SETTINGS_KEY]: {
          noteTypeName: String(settings?.noteTypeName || ""),
          deckName: String(settings?.deckName || ""),
          priority: Number(settings?.priority ?? DEFAULT_PRIORITY),
          tagsText: String(settings?.tagsText || ""),
          mappingsByNoteType: settings?.mappingsByNoteType || {},
          linkToPassage: settings?.linkToPassage !== false,
        },
      });
    } catch (_err) {
      // ignore storage write failures
    }
  }

  async function loadSnapshotCaptureState(selectedText = "", snapshots = []) {
    const meta = browserCaptureState?.meta || await loadBrowserCaptureMeta();
    if (!Array.isArray(meta?.noteTypes) || meta.noteTypes.length === 0) {
      throw new Error(t("no_note_types"));
    }
    if (!Array.isArray(meta?.deckNames) || meta.deckNames.length === 0) {
      throw new Error(t("no_decks"));
    }
    const currentSettings = browserCaptureState?.form || await loadBrowserCaptureSettings(meta);
    browserCaptureState = {
      mode: "snapshot",
      meta,
      form: currentSettings,
      context: {
        url: window.location.href || "",
        title: document.title || "",
        selectedText: normalizeBrowserCaptureSelectedText("snapshot", selectedText, getTrackedSelectionText()),
        profileToken: meta.profileToken || "",
      },
      snapshots: Array.isArray(snapshots) ? snapshots : [],
      statusKind: "",
      statusText: "",
      submitting: false,
    };
    return browserCaptureState;
  }

  async function quickCreateSnapshotNote(selectedText = "", snapshots = []) {
    const state = await loadSnapshotCaptureState(selectedText, snapshots);
    const payload = buildBrowserCapturePayload(
      {
        ...state.context,
        snapshots: state.snapshots.map((snapshot) => ({
          filename: snapshot.filename,
          base64: snapshot.base64,
        })),
      },
      state.form
    );
    const validation = validateBrowserCapturePayload(payload);
    if (!validation.ok) {
      throw new Error(
        t("continue_choose_fields", { error: captureValidationMessage(validation) })
      );
    }
    const result = await submitBrowserCapture(payload);
    if (captureResultKind(result) === "duplicate") throw new Error(t("capture_duplicate_found"));
    await saveBrowserCaptureSettings(state.form);
    return result;
  }

  function isEditableTarget(target) {
    const element = target instanceof Element ? target : target?.parentElement || null;
    if (!element) {
      return false;
    }
    if (element.closest("input, textarea, select")) {
      return true;
    }
    return !!element.closest('[contenteditable=""], [contenteditable="true"]');
  }

  function isBrowserCaptureOpen() {
    return !!browserCaptureUi;
  }

  function isBrowserCaptureKey(event) {
    return String(event?.code || "").toLowerCase() === "keyx";
  }

  function trapBrowserCaptureKeyboardEvent(event) {
    const shell = browserCaptureUi?.shell;
    const target = event?.target;
    if (!shell || !(target instanceof Node) || !shell.contains(target)) {
      return;
    }
    if (event.type === "keydown" && browserCaptureUi?.handleTagAutocompleteKeyDown?.(event)) {
      event.stopPropagation();
      return;
    }
    if (event.type === "keydown" && event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      closeBrowserCaptureUi();
      return;
    }
    if (event.type === "keydown" && handleCaptureSubmitKey(event, {
      form: browserCaptureUi.form,
      submitting: browserCaptureState?.submitting,
    })) {
      event.stopPropagation();
      return;
    }
    event.stopPropagation();
  }

  function ensureBrowserCaptureUiRoot() {
    if (browserCaptureUi) {
      return browserCaptureUi;
    }
    const host = document.createElement("div");
    host.id = BROWSER_CAPTURE_ROOT_ID;
    host.style.all = "initial";
    const shadow = host.attachShadow({ mode: "open" });
    document.documentElement.appendChild(host);
    shadow.addEventListener("keydown", trapBrowserCaptureKeyboardEvent, true);
    shadow.addEventListener("keypress", trapBrowserCaptureKeyboardEvent, true);
    shadow.addEventListener("keyup", trapBrowserCaptureKeyboardEvent, true);

    const style = document.createElement("style");
    style.textContent = `
      :host { all: initial; }
      *, *::before, *::after { box-sizing: border-box; }
      .shell {
        position: fixed;
        inset: 0;
        z-index: 2147483645;
        font-family: "Avenir Next", "Segoe UI", sans-serif;
        color: #1f2328;
      }
      .backdrop {
        position: absolute;
        inset: 0;
        background: rgba(12, 18, 26, 0.42);
      }
      .panel {
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        width: min(760px, calc(100vw - 32px));
        max-height: calc(100vh - 32px);
        overflow: auto;
        border-radius: 24px;
        border: 1px solid rgba(90, 74, 47, 0.18);
        background:
          radial-gradient(circle at top left, rgba(255, 219, 161, 0.7), transparent 42%),
          linear-gradient(170deg, rgba(255, 251, 244, 0.98), rgba(245, 236, 223, 0.97));
        box-shadow: 0 28px 80px rgba(22, 23, 25, 0.32);
        padding: 22px;
      }
      .capture-shell {
        position: absolute;
        inset: 0;
        cursor: crosshair;
      }
      .capture-toolbar {
        position: absolute;
        top: 14px;
        left: 50%;
        transform: translateX(-50%);
        display: flex;
        align-items: center;
        gap: 10px;
        min-width: min(860px, calc(100vw - 24px));
        max-width: calc(100vw - 24px);
        padding: 12px 14px;
        border-radius: 18px;
        background: rgba(17, 25, 34, 0.92);
        color: #fff;
        box-shadow: 0 16px 34px rgba(0, 0, 0, 0.3);
      }
      .capture-toolbar strong {
        font-size: 13px;
        letter-spacing: 0.05em;
        text-transform: uppercase;
      }
      .capture-toolbar span {
        font-size: 13px;
        opacity: 0.82;
      }
      .capture-toolbar .spacer {
        flex: 1;
      }
      .toolbar-btn,
      .primary-btn,
      .secondary-btn,
      .ghost-btn {
        border: 0;
        border-radius: 13px;
        padding: 10px 14px;
        font: inherit;
        cursor: pointer;
      }
      .toolbar-btn {
        background: rgba(255, 255, 255, 0.12);
        color: #fff;
      }
      .toolbar-btn.primary {
        background: linear-gradient(135deg, #b86a17, #e0932f);
      }
      .eyebrow {
        margin: 0 0 6px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: #8f5a1e;
      }
      h2 {
        margin: 0 0 12px;
        font-size: 24px;
        line-height: 1.08;
      }
      .lead, .status, .field-note {
        margin: 0;
        font-size: 13px;
        line-height: 1.45;
        color: #5c5b57;
      }
      .status.error { color: #ab2f2f; }
      .status.success { color: #216c3f; }
      .grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
        margin-top: 16px;
      }
      .field {
        display: flex;
        flex-direction: column;
        gap: 6px;
      }
      .field.full { grid-column: 1 / -1; }
      .field label {
        font-size: 12px;
        font-weight: 700;
        color: #433720;
      }
      .field input,
      .field textarea,
      .field select {
        width: 100%;
        border: 1px solid rgba(82, 68, 45, 0.18);
        border-radius: 13px;
        background: rgba(255, 255, 255, 0.9);
        padding: 11px 12px;
        font: inherit;
        color: inherit;
      }
      .field textarea {
        min-height: 110px;
        resize: vertical;
      }
      .field input[type="range"] {
        padding: 0;
      }
      .tag-autocomplete {
        position: relative;
      }
      .tag-suggestions {
        position: absolute;
        z-index: 10;
        top: calc(100% + 4px);
        right: 0;
        left: 0;
        max-height: 210px;
        overflow-y: auto;
        border: 1px solid rgba(82, 68, 45, 0.18);
        border-radius: 13px;
        background: #fffdf8;
        box-shadow: 0 14px 30px rgba(66, 48, 22, 0.2);
        padding: 4px;
      }
      .tag-suggestions[hidden] { display: none; }
      .tag-suggestions button {
        display: block;
        width: 100%;
        border: 0;
        border-radius: 9px;
        background: transparent;
        padding: 9px 10px;
        color: inherit;
        font: inherit;
        text-align: left;
        cursor: pointer;
      }
      .tag-suggestions button:hover,
      .tag-suggestions button.is-active {
        background: rgba(184, 106, 23, 0.13);
      }
      .field input:focus,
      .field textarea:focus,
      .field select:focus {
        outline: 2px solid rgba(184, 106, 23, 0.2);
        border-color: rgba(184, 106, 23, 0.38);
      }
      .snapshots {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
        gap: 10px;
      }
      .snapshot-card {
        overflow: hidden;
        border: 1px solid rgba(82, 68, 45, 0.14);
        border-radius: 16px;
        background: rgba(255, 255, 255, 0.72);
      }
      .snapshot-card img {
        display: block;
        width: 100%;
        height: 108px;
        object-fit: cover;
        background: #e8dfd2;
      }
      .snapshot-footer {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        padding: 8px 10px 10px;
      }
      .snapshot-footer span {
        font-size: 12px;
        color: #4d4b46;
      }
      .snapshot-footer button {
        border: 0;
        border-radius: 10px;
        padding: 6px 8px;
        background: rgba(171, 47, 47, 0.1);
        color: #8f2222;
        font: inherit;
        cursor: pointer;
      }
      .actions {
        display: flex;
        align-items: center;
        justify-content: flex-end;
        gap: 10px;
        margin-top: 18px;
      }
      .primary-btn {
        background: linear-gradient(135deg, #9e5d12 0%, #d88219 100%);
        color: #fffdf8;
        font-weight: 700;
      }
      .secondary-btn {
        background: rgba(88, 73, 44, 0.09);
        color: #473a24;
        font-weight: 600;
      }
      .ghost-btn {
        background: rgba(88, 73, 44, 0.08);
        color: #473a24;
      }
      .selection-rect {
        position: absolute;
        border: 2px solid rgba(255, 171, 64, 0.96);
        background: rgba(255, 193, 101, 0.2);
        box-shadow: 0 0 0 1px rgba(20, 20, 20, 0.24), 0 12px 32px rgba(0, 0, 0, 0.16);
      }
      .selection-rect::after {
        content: attr(data-label);
        position: absolute;
        top: -26px;
        left: 0;
        padding: 4px 8px;
        border-radius: 999px;
        background: rgba(17, 25, 34, 0.9);
        color: #fff;
        font-size: 11px;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }
      @media (max-width: 720px) {
        .grid {
          grid-template-columns: 1fr;
        }
        .panel {
          width: calc(100vw - 16px);
          padding: 18px;
        }
        .capture-toolbar {
          flex-wrap: wrap;
          justify-content: center;
        }
        .capture-toolbar .spacer {
          display: none;
        }
      }
    `;
    shadow.appendChild(style);

    const shell = document.createElement("div");
    shell.className = "shell";
    shadow.appendChild(shell);
    installCompanionButtonHoverHelp(shell);

    browserCaptureUi = { host, shadow, shell };
    return browserCaptureUi;
  }

  function closeBrowserCaptureUi() {
    if (browserCaptureUi?.host?.isConnected) {
      browserCaptureUi.host.remove();
    }
    browserCaptureUi = null;
    browserCaptureState = null;
  }

  function clearShell() {
    const ui = ensureBrowserCaptureUiRoot();
    ui.handleTagAutocompleteKeyDown = null;
    ui.form = null;
    ui.shell.textContent = "";
  }

  function createTagAutocompleteControl(value, availableTags, onChange) {
    const wrap = document.createElement("div");
    wrap.className = "tag-autocomplete";

    const input = document.createElement("input");
    input.id = "incremento-browser-capture-tags";
    input.type = "text";
    input.value = String(value || "");
    input.placeholder = "tag-one tag-two";
    input.autocomplete = "off";
    input.spellcheck = false;
    input.setAttribute("role", "combobox");
    input.setAttribute("aria-autocomplete", "list");

    const list = document.createElement("div");
    list.id = "incremento-browser-capture-tag-suggestions";
    list.className = "tag-suggestions";
    list.setAttribute("role", "listbox");
    list.hidden = true;
    input.setAttribute("aria-controls", list.id);
    input.setAttribute("aria-expanded", "false");

    const tags = normalizeAvailableTags(availableTags);
    let open = false;
    let activeIndex = 0;
    let suggestions = [];

    const syncActiveOption = () => {
      Array.from(list.children).forEach((option, index) => {
        option.classList.toggle("is-active", index === activeIndex);
        option.setAttribute("aria-selected", index === activeIndex ? "true" : "false");
      });
      if (!list.hidden && suggestions.length > 0) {
        input.setAttribute("aria-activedescendant", `${list.id}-${activeIndex}`);
        list.children[activeIndex]?.scrollIntoView({ block: "nearest" });
      } else {
        input.removeAttribute("aria-activedescendant");
      }
    };

    const renderSuggestions = () => {
      const cursor = input.selectionStart ?? input.value.length;
      suggestions = getTagSuggestions(tags, input.value, cursor);
      activeIndex = suggestions.length > 0
        ? Math.min(activeIndex, suggestions.length - 1)
        : 0;
      list.textContent = "";
      list.hidden = !open || suggestions.length === 0;
      input.setAttribute("aria-expanded", list.hidden ? "false" : "true");
      if (list.hidden) {
        syncActiveOption();
        return;
      }
      suggestions.forEach((tag, index) => {
        const option = document.createElement("button");
        option.id = `${list.id}-${index}`;
        option.type = "button";
        option.setAttribute("role", "option");
        option.setAttribute("aria-selected", index === activeIndex ? "true" : "false");
        option.className = index === activeIndex ? "is-active" : "";
        option.textContent = tag;
        option.addEventListener("mouseenter", () => {
          activeIndex = index;
          syncActiveOption();
        });
        option.addEventListener("mousedown", (event) => {
          event.preventDefault();
          chooseSuggestion(tag);
        });
        list.appendChild(option);
      });
      syncActiveOption();
    };

    const chooseSuggestion = (tag) => {
      const result = applyTagSuggestion(
        input.value,
        tag,
        input.selectionStart ?? input.value.length,
        input.selectionEnd ?? input.value.length
      );
      input.value = result.value;
      onChange(result.value);
      open = false;
      activeIndex = 0;
      input.focus();
      input.setSelectionRange(result.cursor, result.cursor);
      renderSuggestions();
    };

    const handleKeyDown = (event) => {
      if (event.target !== input) {
        return false;
      }
      if (event.key === "Escape" && open) {
        event.preventDefault();
        open = false;
        renderSuggestions();
        return true;
      }
      if (!suggestions.length) {
        return false;
      }
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        const direction = event.key === "ArrowDown" ? 1 : -1;
        if (!open) {
          open = true;
          activeIndex = direction > 0 ? 0 : suggestions.length - 1;
        } else {
          activeIndex = (activeIndex + direction + suggestions.length) % suggestions.length;
          syncActiveOption();
          return true;
        }
        renderSuggestions();
        return true;
      }
      if (open && (event.key === "Enter" || event.key === "Tab")) {
        event.preventDefault();
        chooseSuggestion(suggestions[activeIndex]);
        return true;
      }
      return false;
    };

    input.addEventListener("input", () => {
      onChange(input.value);
      activeIndex = 0;
      open = true;
      renderSuggestions();
    });
    input.addEventListener("focus", () => {
      open = true;
      renderSuggestions();
    });
    input.addEventListener("click", () => {
      activeIndex = 0;
      open = true;
      renderSuggestions();
    });
    input.addEventListener("select", renderSuggestions);
    input.addEventListener("blur", () => {
      open = false;
      renderSuggestions();
    });

    wrap.appendChild(input);
    wrap.appendChild(list);
    return { element: wrap, handleKeyDown };
  }

  function renderSnapshotCards(shadow, snapshots) {
    const wrap = document.createElement("div");
    wrap.className = "snapshots";
    for (const snapshot of snapshots) {
      const card = document.createElement("div");
      card.className = "snapshot-card";

      const image = document.createElement("img");
      image.src = snapshot.dataUrl;
      image.alt = snapshot.filename;
      card.appendChild(image);

      const footer = document.createElement("div");
      footer.className = "snapshot-footer";

      const label = document.createElement("span");
      label.textContent = snapshot.filename;
      footer.appendChild(label);

      const removeButton = document.createElement("button");
      removeButton.type = "button";
      removeButton.textContent = t("remove");
      removeButton.addEventListener("click", () => {
        browserCaptureState.snapshots = browserCaptureState.snapshots.filter((item) => item.id !== snapshot.id);
        renderBrowserCaptureDialog();
      });
      footer.appendChild(removeButton);

      card.appendChild(footer);
      wrap.appendChild(card);
    }
    return wrap;
  }

  async function renderBrowserCaptureDialog() {
    const ui = ensureBrowserCaptureUiRoot();
    const { shell, shadow } = ui;
    ui.refreshLanguage = () => { void renderBrowserCaptureDialog(); };
    const state = browserCaptureState;
    clearShell();

    const backdrop = document.createElement("div");
    backdrop.className = "backdrop";
    backdrop.addEventListener("click", () => closeBrowserCaptureUi());
    shell.appendChild(backdrop);

    const panel = document.createElement("section");
    panel.className = "panel";
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-modal", "true");
    panel.setAttribute("aria-labelledby", "incremento-capture-title");
    shell.appendChild(panel);

    const eyebrow = document.createElement("p");
    eyebrow.className = "eyebrow";
    eyebrow.textContent = state.mode === "snapshot" ? t("browser_snapshot") : t("browser_selection");
    panel.appendChild(eyebrow);

    const title = document.createElement("h2");
    title.id = "incremento-capture-title";
    title.textContent = t("send_capture_anki");
    panel.appendChild(title);

    const lead = document.createElement("p");
    lead.className = "lead";
    lead.textContent = state.mode === "snapshot"
      ? tn("snapshots_ready", state.snapshots.length, { url: state.context.url })
      : t("selected_text_from", { url: state.context.url });
    panel.appendChild(lead);

    const form = document.createElement("form");
    form.noValidate = true;
    ui.form = form;
    const grid = document.createElement("div");
    grid.className = "grid";
    form.appendChild(grid);

    const createField = (labelText, control, full = false, noteText = "") => {
      const field = document.createElement("div");
      field.className = `field${full ? " full" : ""}`;
      const label = document.createElement("label");
      label.textContent = labelText;
      const labelledControl = control.matches("input,textarea,select,button")
        ? control : (control.querySelector("input,textarea,select,button") || control);
      const controlId = labelledControl.id || `incremento-capture-field-${grid.children.length}`;
      labelledControl.id = controlId;
      label.htmlFor = controlId;
      field.appendChild(label);
      field.appendChild(control);
      if (noteText) {
        const note = document.createElement("p");
        note.className = "field-note";
        note.textContent = noteText;
        field.appendChild(note);
      }
      return field;
    };

    const noteTypeSelect = document.createElement("select");
    for (const noteType of state.meta.noteTypes) {
      const option = document.createElement("option");
      option.value = noteType.name;
      option.textContent = noteType.name;
      noteTypeSelect.appendChild(option);
    }
    noteTypeSelect.value = state.form.noteTypeName;
    noteTypeSelect.addEventListener("change", () => {
      const nextNoteType = state.meta.noteTypes.find((item) => item.name === noteTypeSelect.value);
      const nextMappings = normalizeFieldMappings(
        state.form.mappingsByNoteType?.[noteTypeSelect.value],
        nextNoteType?.fields || []
      );
      state.form = updateMappingsForNoteType(state.form, noteTypeSelect.value, nextMappings);
      renderBrowserCaptureDialog();
    });
    grid.appendChild(createField(t("note_type"), noteTypeSelect));

    const deckSelect = document.createElement("select");
    for (const deckName of state.meta.deckNames) {
      const option = document.createElement("option");
      option.value = deckName;
      option.textContent = deckName;
      deckSelect.appendChild(option);
    }
    deckSelect.value = state.form.deckName;
    deckSelect.addEventListener("change", () => {
      state.form.deckName = deckSelect.value;
    });
    grid.appendChild(createField(t("deck"), deckSelect));

    const tagAutocomplete = createTagAutocompleteControl(
      state.form.tagsText,
      state.meta.tagNames,
      (nextValue) => {
        state.form.tagsText = nextValue;
      }
    );
    browserCaptureUi.handleTagAutocompleteKeyDown = tagAutocomplete.handleKeyDown;
    grid.appendChild(createField(
      t("tags"),
      tagAutocomplete.element,
      true,
      t("tag_hint")
    ));

    const priorityWrap = document.createElement("div");
    priorityWrap.style.display = "grid";
    priorityWrap.style.gridTemplateColumns = "1fr auto";
    priorityWrap.style.gap = "10px";
    priorityWrap.style.alignItems = "center";
    const prioritySlider = document.createElement("input");
    prioritySlider.type = "range";
    prioritySlider.min = "0";
    prioritySlider.max = "100";
    prioritySlider.step = "0.1";
    prioritySlider.value = String(state.form.priority ?? DEFAULT_PRIORITY);
    const priorityValue = document.createElement("input");
    priorityValue.type = "number";
    priorityValue.setAttribute("aria-label", t("priority"));
    priorityValue.min = "0";
    priorityValue.max = "100";
    priorityValue.step = "0.1";
    priorityValue.style.width = "92px";
    priorityValue.value = String(state.form.priority ?? DEFAULT_PRIORITY);
    const syncPriority = (value) => {
      const numeric = Number(value);
      const safe = Number.isFinite(numeric) ? Math.min(100, Math.max(0, numeric)) : DEFAULT_PRIORITY;
      state.form.priority = Number(safe.toFixed(4));
      prioritySlider.value = String(state.form.priority);
      priorityValue.value = String(state.form.priority);
    };
    prioritySlider.addEventListener("input", () => syncPriority(prioritySlider.value));
    priorityValue.addEventListener("change", () => syncPriority(priorityValue.value));
    priorityWrap.appendChild(prioritySlider);
    priorityWrap.appendChild(priorityValue);
    grid.appendChild(createField(t("priority"), priorityWrap));

    const fields = state.meta.noteTypes.find((item) => item.name === state.form.noteTypeName)?.fields || [];
    const mappingOptions = ["", ...fields];
    const makeMappingSelect = (currentValue, onChange) => {
      const select = document.createElement("select");
      for (const fieldName of mappingOptions) {
        const option = document.createElement("option");
        option.value = fieldName;
        option.textContent = fieldName || t("do_not_insert");
        select.appendChild(option);
      }
      select.value = mappingOptions.includes(currentValue) ? currentValue : "";
      select.addEventListener("change", () => {
        onChange(select.value);
      });
      return select;
    };

    const hasTextContent = Boolean(state.context.selectedText);
    grid.appendChild(createField(
      t("page_title_field"),
      makeMappingSelect(state.form.fieldMappings.titleField, (value) => {
        state.form = updateMappingsForNoteType(state.form, state.form.noteTypeName, {
          ...state.form.fieldMappings,
          titleField: value,
        });
      }),
      false,
      t("page_title_field_note")
    ));

    grid.appendChild(createField(
      t("selected_text_field"),
      makeMappingSelect(state.form.fieldMappings.selectedTextField, (value) => {
        state.form = updateMappingsForNoteType(state.form, state.form.noteTypeName, {
          ...state.form.fieldMappings,
          selectedTextField: value,
        });
      }),
      false,
      hasTextContent
        ? t("chars_ready", { count: state.context.selectedText.length })
        : t("no_text_added")
    ));

    grid.appendChild(createField(
      t("source_url_field"),
      makeMappingSelect(state.form.fieldMappings.urlField, (value) => {
        state.form = updateMappingsForNoteType(state.form, state.form.noteTypeName, {
          ...state.form.fieldMappings,
          urlField: value,
        });
      }),
      false,
      t("source_url_note")
    ));

    grid.appendChild(createField(
      t("snapshot_field"),
      makeMappingSelect(state.form.fieldMappings.snapshotField, (value) => {
        state.form = updateMappingsForNoteType(state.form, state.form.noteTypeName, {
          ...state.form.fieldMappings,
          snapshotField: value,
        });
      }),
      true,
      state.snapshots.length > 0 ? tn("snapshots_selected", state.snapshots.length) : t("no_snapshots")
    ));

    const pageTitleInput = document.createElement("input");
    pageTitleInput.type = "text";
    pageTitleInput.maxLength = 1000;
    pageTitleInput.value = state.context.title;
    pageTitleInput.addEventListener("input", () => {state.context.title = pageTitleInput.value;});
    grid.appendChild(createField(t("capture_edit_title"), pageTitleInput, true));

    const passageToggle = document.createElement("input");
    passageToggle.type = "checkbox";
    passageToggle.checked = state.form.linkToPassage !== false;
    passageToggle.style.width = "auto";
    passageToggle.addEventListener("change", () => {state.form.linkToPassage = passageToggle.checked;});
    grid.appendChild(createField(t("capture_link_passage"), passageToggle, true, t("capture_passage_hint")));

    const selectedTextInput = document.createElement("textarea");
    selectedTextInput.value = state.context.selectedText;
    selectedTextInput.placeholder = state.mode === "snapshot"
      ? t("add_text_snapshots")
      : t("selected_text_edit");
    selectedTextInput.addEventListener("input", () => {
      state.context.selectedText = selectedTextInput.value;
    });
    grid.appendChild(createField(
      state.mode === "snapshot" ? t("text_to_add") : t("selected_text"),
      selectedTextInput,
      true,
      t("inserted_text_note")
    ));

    if (state.snapshots.length > 0) {
      const snapshotWrap = document.createElement("div");
      snapshotWrap.className = "field full";
      const label = document.createElement("label");
      label.textContent = t("snapshots");
      snapshotWrap.appendChild(label);
      snapshotWrap.appendChild(renderSnapshotCards(shadow, state.snapshots));
      grid.appendChild(snapshotWrap);
    }

    const previewContainer = document.createElement("section");
    previewContainer.dataset.capturePreview = "true";
    previewContainer.tabIndex = -1;
    previewContainer.setAttribute("aria-label", t("capture_field_preview"));
    previewContainer.hidden = !state.preview;
    if (state.preview) {
      const heading = document.createElement("h3");
      heading.textContent = t("capture_field_preview");
      previewContainer.appendChild(heading);
      const hint = document.createElement("p");
      hint.className = "field-note";
      hint.textContent = t(state.preview.uniqueTitle ? "capture_preview_unique_title" : "capture_preview_hint");
      previewContainer.appendChild(hint);
      const frame = document.createElement("iframe");
      frame.title = t("capture_field_preview");
      frame.setAttribute("sandbox", "");
      frame.setAttribute("referrerpolicy", "no-referrer");
      frame.srcdoc = capturePreviewDocument(state.preview.fields);
      frame.style.cssText = "width:100%;height:300px;border:1px solid #d6cbb9;border-radius:12px;background:white";
      previewContainer.appendChild(frame);
      const source = document.createElement("a");
      // Backend URL normalization is authoritative; fail closed in the page too.
      try {
        const url = new URL(state.preview.sourceLink);
        if (!/^https?:$/.test(url.protocol) || url.username || url.password) throw new Error();
        source.href = url.href;
        source.target = "_blank";
        source.rel = "noopener noreferrer";
        source.textContent = t("capture_source_link", {title: state.preview.sourceTitle});
        previewContainer.appendChild(source);
      } catch (_error) { /* omit invalid source */ }
    }
    form.appendChild(previewContainer);

    const duplicateContainer = document.createElement("div");
    duplicateContainer.hidden = !state.duplicate;
    duplicateContainer.setAttribute("role", "status");
    const duplicateNotice = document.createElement("p");
    duplicateNotice.textContent = t("capture_duplicate_found");
    duplicateContainer.appendChild(duplicateNotice);
    const openExisting = document.createElement("button");
    openExisting.dataset.captureOpenExisting = "true";
    openExisting.type = "button";
    openExisting.className = "secondary-btn";
    openExisting.textContent = t("capture_open_existing");
    openExisting.addEventListener("click", () => void sendCapture("open_existing"));
    duplicateContainer.appendChild(openExisting);
    const createAnother = document.createElement("button");
    createAnother.type = "button";
    createAnother.className = "secondary-btn";
    createAnother.textContent = t("capture_create_another");
    createAnother.addEventListener("click", () => void sendCapture("create", true));
    duplicateContainer.appendChild(createAnother);
    form.appendChild(duplicateContainer);

    const invalidateReview = () => {
      state.preview = null;
      state.duplicate = null;
      previewContainer.hidden = true;
      duplicateContainer.hidden = true;
    };
    form.addEventListener("input", invalidateReview);
    form.addEventListener("change", invalidateReview);

    const status = document.createElement("p");
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    status.className = `status${state.statusKind ? ` ${state.statusKind}` : ""}`;
    status.textContent = state.statusValidation
      ? captureValidationMessage(state.statusValidation)
      : (state.statusCode ? t(state.statusCode) : state.statusText);
    form.appendChild(status);

    const actions = document.createElement("div");
    actions.className = "actions";

    if (state.snapshots.length > 0) {
      const addMoreButton = document.createElement("button");
      addMoreButton.type = "button";
      addMoreButton.className = "ghost-btn";
      addMoreButton.textContent = t("capture_more");
      addMoreButton.addEventListener("click", () => startSnapshotCapture(state.snapshots));
      actions.appendChild(addMoreButton);
    }

    const previewButton = document.createElement("button");
    previewButton.type = "button";
    previewButton.className = "secondary-btn";
    previewButton.textContent = t("capture_preview");
    previewButton.disabled = !!state.submitting;
    previewButton.addEventListener("click", () => void sendCapture("preview"));
    actions.appendChild(previewButton);

    const cancelButton = document.createElement("button");
    cancelButton.type = "button";
    cancelButton.className = "secondary-btn";
    cancelButton.textContent = t("language_cancel");
    cancelButton.setAttribute("data-hover-shortcut", "Esc");
    cancelButton.addEventListener("click", () => closeBrowserCaptureUi());
    actions.appendChild(cancelButton);

    const submitButton = document.createElement("button");
    submitButton.type = "submit";
    submitButton.setAttribute("aria-keyshortcuts", "Enter");
    submitButton.className = "primary-btn";
    submitButton.textContent = state.submitting ? t("saving") : t("create_note");
    submitButton.disabled = !!state.submitting;
    actions.appendChild(submitButton);

    form.appendChild(actions);
    async function sendCapture(action = "create", allowDuplicate = false) {
      if (state.submitting) {
        return;
      }
      syncPriority(priorityValue.value);
      const payload = buildBrowserCapturePayload(
        {
          ...state.context,
          snapshots: state.snapshots.map((snapshot) => ({
            filename: snapshot.filename,
            base64: snapshot.base64,
          })),
        },
        state.form
      );
      payload.action = action;
      payload.allowDuplicate = allowDuplicate;
      const validation = validateBrowserCapturePayload(payload);
      if (!validation.ok) {
        state.statusKind = "error";
        state.statusCode = "";
        state.statusValidation = validation;
        state.statusText = captureValidationMessage(validation);
        renderBrowserCaptureDialog();
        return;
      }

      state.submitting = true;
      state.statusKind = "";
      state.statusValidation = null;
      state.statusCode = action === "preview" ? "capture_preview_loading"
        : (action === "open_existing" ? "capture_opening_existing" : "creating_note");
      state.statusText = t(state.statusCode);
      renderBrowserCaptureDialog();
      try {
        const result = await submitBrowserCapture(payload);
        if (browserCaptureState !== state || !browserCaptureUi) return;
        const resultKind = captureResultKind(result);
        if (resultKind === "preview" || resultKind === "duplicate") {
          state.submitting = false;
          state.statusCode = "";
          state.statusText = "";
          state.preview = resultKind === "preview" ? result : null;
          state.duplicate = resultKind === "preview" ? result.duplicate : result;
          await renderBrowserCaptureDialog();
          const reviewTarget = browserCaptureUi?.shadow.querySelector(
            resultKind === "preview" ? "[data-capture-preview]" : "[data-capture-open-existing]"
          );
          reviewTarget?.focus();
          return;
        }
        if (resultKind === "error") throw new Error(t("create_note_failed"));
        await saveBrowserCaptureSettings(state.form);
        if (browserCaptureState !== state || !browserCaptureUi) return;
        showToast(resultKind === "opened" ? t("capture_existing_opened")
          : t("created_note", { type: result.noteTypeName, deck: result.deckName }));
        closeBrowserCaptureUi();
      } catch (error) {
        if (browserCaptureState !== state || !browserCaptureUi) return;
        state.submitting = false;
        state.statusKind = "error";
        state.statusValidation = null;
        state.statusCode = "";
        state.statusText = error?.message || t("create_note_failed");
        renderBrowserCaptureDialog();
      }
    }
    form.addEventListener("submit", event => {
      event.preventDefault();
      void sendCapture();
    });
    if (state.submitting) {
      for (const control of form.querySelectorAll("input,select,textarea,button")) control.disabled = true;
      cancelButton.disabled = false;
    }

    panel.appendChild(form);
    focusCaptureSubmitButton(ui, submitButton);
  }

  function loadImage(dataUrl) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = () => reject(new Error(t("failed_decode_screenshot")));
      img.src = dataUrl;
    });
  }

  async function cropScreenshotDataUrl(dataUrl, region) {
    const image = await loadImage(dataUrl);
    const scaleX = image.width / window.innerWidth;
    const scaleY = image.height / window.innerHeight;
    const sx = Math.max(0, Math.round(region.x * scaleX));
    const sy = Math.max(0, Math.round(region.y * scaleY));
    const sw = Math.max(1, Math.round(region.width * scaleX));
    const sh = Math.max(1, Math.round(region.height * scaleY));
    const canvas = document.createElement("canvas");
    canvas.width = sw;
    canvas.height = sh;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(image, sx, sy, sw, sh, 0, 0, sw, sh);
    return canvas.toDataURL("image/png");
  }

  function dataUrlToBase64(dataUrl) {
    const raw = String(dataUrl || "");
    const index = raw.indexOf(",");
    return index >= 0 ? raw.slice(index + 1) : raw;
  }

  function normalizeSelectionRect(rect) {
    const width = Math.abs(rect.width);
    const height = Math.abs(rect.height);
    return {
      x: rect.width >= 0 ? rect.x : rect.x - width,
      y: rect.height >= 0 ? rect.y : rect.y - height,
      width,
      height,
    };
  }

  function waitForNextPaint(frames = 2) {
    return new Promise((resolve) => {
      const remaining = Math.max(1, Number(frames) || 1);
      let count = 0;
      const step = () => {
        count += 1;
        if (count >= remaining) {
          resolve();
          return;
        }
        requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });
  }

  function isScrollableElement(element, axis) {
    if (!(element instanceof Element)) {
      return false;
    }
    const style = window.getComputedStyle(element);
    const overflow = axis === "x" ? style.overflowX : style.overflowY;
    if (!/(auto|scroll|overlay)/.test(String(overflow || ""))) {
      return false;
    }
    if (axis === "x") {
      return element.scrollWidth > element.clientWidth;
    }
    return element.scrollHeight > element.clientHeight;
  }

  function findScrollableAncestor(startElement, axis) {
    let current = startElement instanceof Element ? startElement : null;
    while (current) {
      if (isScrollableElement(current, axis)) {
        return current;
      }
      current = current.parentElement;
    }
    const scrollingElement = document.scrollingElement;
    return scrollingElement instanceof Element ? scrollingElement : document.documentElement;
  }

  function forwardSnapshotWheel(event, host) {
    if (!event) {
      return;
    }
    const previousPointerEvents = host?.style?.pointerEvents || "";
    if (host?.style) {
      host.style.pointerEvents = "none";
    }
    let target = null;
    try {
      target = document.elementFromPoint(event.clientX, event.clientY);
    } finally {
      if (host?.style) {
        host.style.pointerEvents = previousPointerEvents;
      }
    }

    const deltaX = Number(event.deltaX) || 0;
    const deltaY = Number(event.deltaY) || 0;
    const scrollerX = deltaX ? findScrollableAncestor(target, "x") : null;
    const scrollerY = deltaY ? findScrollableAncestor(target, "y") : null;
    const fallbackScroller = document.scrollingElement instanceof Element
      ? document.scrollingElement
      : document.documentElement;

    if (deltaX) {
      (scrollerX || fallbackScroller).scrollBy({ left: deltaX, top: 0, behavior: "auto" });
    }
    if (deltaY) {
      (scrollerY || fallbackScroller).scrollBy({ left: 0, top: deltaY, behavior: "auto" });
    }
  }

  async function captureSnapshotRegion(region, existingSnapshots = []) {
    if (existingSnapshots.length >= MAX_BROWSER_CAPTURE_SNAPSHOTS) {
      throw new Error(t("too_many_snapshots", { count: MAX_BROWSER_CAPTURE_SNAPSHOTS }));
    }
    const ui = ensureBrowserCaptureUiRoot();
    dismissPageToast();
    ui.shell.style.display = "none";
    try {
      await waitForNextPaint(2);
      const dataUrl = await captureVisibleTabPng();
      const screenshotValidation = validateBrowserCaptureScreenshotDataUrl(dataUrl, {
        maxBytes: MAX_BROWSER_CAPTURE_SCREENSHOT_BYTES,
      });
      if (!screenshotValidation.ok) {
        throw new Error(captureValidationMessage(screenshotValidation));
      }
      const normalizedRegion = normalizeSelectionRect(region);
      const croppedDataUrl = await cropScreenshotDataUrl(dataUrl, normalizedRegion);
      const croppedValidation = validateBrowserCaptureScreenshotDataUrl(croppedDataUrl, {
        maxBytes: MAX_BROWSER_CAPTURE_IMAGE_BYTES,
      });
      if (!croppedValidation.ok) {
        throw new Error(captureValidationMessage(croppedValidation));
      }
      return {
        id: `${Date.now()}-${existingSnapshots.length}-${Math.random().toString(16).slice(2, 8)}`,
        filename: `browser-capture-${existingSnapshots.length + 1}.png`,
        dataUrl: croppedDataUrl,
        base64: dataUrlToBase64(croppedDataUrl),
      };
    } finally {
      if (browserCaptureUi?.shell) {
        browserCaptureUi.shell.style.display = "";
        await waitForNextPaint(1);
      }
    }
  }

  function startSnapshotCapture(existingSnapshots = []) {
    const ui = ensureBrowserCaptureUiRoot();
    clearShell();
    const continuedSelectedText = existingSnapshots.length > 0
      ? browserCaptureState?.context?.selectedText || ""
      : "";
    browserCaptureState = {
      mode: "snapshot",
      meta: browserCaptureState?.meta || null,
      form: browserCaptureState?.form || null,
      context: {
        url: window.location.href || "",
        title: document.title || "",
        selectedText: continuedSelectedText,
      },
      snapshots: [...existingSnapshots],
      statusKind: "",
      statusText: "",
      submitting: false,
    };

    const shell = ui.shell;
    const captureShell = document.createElement("div");
    captureShell.className = "capture-shell";
    shell.appendChild(captureShell);

    const toolbar = document.createElement("div");
    toolbar.className = "capture-toolbar";
    const setToolbarCopy = (hintKey) => {
      toolbar.replaceChildren();
      const heading = document.createElement("strong");
      heading.textContent = t("snapshot_mode");
      toolbar.appendChild(heading);
      const hint = document.createElement("span");
      hint.textContent = t(hintKey);
      toolbar.appendChild(hint);
      const spacer = document.createElement("span");
      spacer.className = "spacer";
      toolbar.appendChild(spacer);
    };
    setToolbarCopy("snapshot_mode_intro");
    shell.appendChild(toolbar);

    const snapshots = [...existingSnapshots];
    let activeRect = null;
    let activeRegion = null;
    let captureInFlight = false;

    const updateToolbar = () => {
      setToolbarCopy("snapshot_mode_hint");
      const count = document.createElement("span");
      count.textContent = captureInFlight
        ? t("capturing")
        : tn("snapshot_ready", snapshots.length);
      toolbar.appendChild(count);

      const undoButton = document.createElement("button");
      undoButton.type = "button";
      undoButton.className = "toolbar-btn";
      undoButton.textContent = t("undo");
      undoButton.disabled = captureInFlight || snapshots.length === 0;
      undoButton.addEventListener("click", () => {
        snapshots.pop();
        updateToolbar();
      });
      toolbar.appendChild(undoButton);

      const clearButton = document.createElement("button");
      clearButton.type = "button";
      clearButton.className = "toolbar-btn";
      clearButton.textContent = t("clear");
      clearButton.disabled = captureInFlight || snapshots.length === 0;
      clearButton.addEventListener("click", () => {
        snapshots.splice(0, snapshots.length);
        updateToolbar();
      });
      toolbar.appendChild(clearButton);

      const cancelButton = document.createElement("button");
      cancelButton.type = "button";
      cancelButton.className = "toolbar-btn";
      cancelButton.textContent = t("language_cancel");
      cancelButton.setAttribute("data-hover-shortcut", "Esc");
      cancelButton.addEventListener("click", () => closeBrowserCaptureUi());
      toolbar.appendChild(cancelButton);

      const quickCreateButton = document.createElement("button");
      quickCreateButton.type = "button";
      quickCreateButton.className = "toolbar-btn";
      quickCreateButton.textContent = t("extract_now");
      quickCreateButton.disabled = captureInFlight || snapshots.length === 0;
      quickCreateButton.addEventListener("click", async () => {
        if (captureInFlight) {
          return;
        }
        if (!snapshots.length) {
          showToast(t("draw_region_first"));
          return;
        }
        captureInFlight = true;
        updateToolbar();
        try {
          const result = await quickCreateSnapshotNote(
            browserCaptureState?.context?.selectedText || "",
            [...snapshots]
          );
          showToast(t("created_note", { type: result.noteTypeName, deck: result.deckName }));
          closeBrowserCaptureUi();
        } catch (error) {
          captureInFlight = false;
          updateToolbar();
          showToast(error?.message || t("create_note_failed"));
        }
      });
      toolbar.appendChild(quickCreateButton);

      const doneButton = document.createElement("button");
      doneButton.type = "button";
      doneButton.className = "toolbar-btn primary";
      doneButton.textContent = t("continue");
      doneButton.addEventListener("click", () => {
        if (captureInFlight) {
          return;
        }
        if (!snapshots.length) {
          showToast(t("draw_region_first"));
          return;
        }
        void openBrowserCaptureDialog({
          mode: "snapshot",
          selectedText: browserCaptureState?.context?.selectedText || "",
          snapshots: [...snapshots],
        });
      });
      toolbar.appendChild(doneButton);
    };
    ui.refreshLanguage = updateToolbar;

    const beginRect = (x, y) => {
      if (snapshots.length >= MAX_BROWSER_CAPTURE_SNAPSHOTS) {
        showToast(t("too_many_snapshots", { count: MAX_BROWSER_CAPTURE_SNAPSHOTS }));
        return;
      }
      activeRegion = { x, y, width: 0, height: 0 };
      activeRect = document.createElement("div");
      activeRect.className = "selection-rect";
      activeRect.dataset.label = t("capture_label", { count: snapshots.length + 1 });
      captureShell.appendChild(activeRect);
    };

    const syncActiveRect = () => {
      if (!activeRect || !activeRegion) {
        return;
      }
      const normalized = normalizeSelectionRect(activeRegion);
      Object.assign(activeRect.style, {
        left: `${normalized.x}px`,
        top: `${normalized.y}px`,
        width: `${normalized.width}px`,
        height: `${normalized.height}px`,
      });
    };

    captureShell.addEventListener("pointerdown", (event) => {
      if (captureInFlight || event.button !== 0 || event.target !== captureShell) {
        return;
      }
      event.preventDefault();
      beginRect(event.clientX, event.clientY);
      syncActiveRect();
    });

    captureShell.addEventListener("pointermove", (event) => {
      if (!activeRegion) {
        return;
      }
      event.preventDefault();
      activeRegion.width = event.clientX - activeRegion.x;
      activeRegion.height = event.clientY - activeRegion.y;
      syncActiveRect();
    });

    const handleWheel = (event) => {
      if (activeRegion || captureInFlight) {
        return;
      }
      event.preventDefault();
      forwardSnapshotWheel(event, ui.host);
    };

    captureShell.addEventListener("wheel", handleWheel, { passive: false });
    toolbar.addEventListener("wheel", handleWheel, { passive: false });

    const finishActiveRect = async () => {
      if (!activeRect || !activeRegion) {
        return;
      }
      const normalized = normalizeSelectionRect(activeRegion);
      const rectToRemove = activeRect;
      if (normalized.width >= 24 && normalized.height >= 24) {
        captureInFlight = true;
        updateToolbar();
        try {
          const snapshot = await captureSnapshotRegion(normalized, snapshots);
          snapshots.push(snapshot);
        } catch (error) {
          showToast(error?.message || t("failed_capture_tab"), {
            action: error?.code === "snapshot_permission_required" ? "open_shortcut_settings" : "",
          });
        }
      } else {
        rectToRemove.remove();
      }
      rectToRemove.remove();
      activeRect = null;
      activeRegion = null;
      captureInFlight = false;
      updateToolbar();
    };

    captureShell.addEventListener("pointerup", () => {
      void finishActiveRect();
    });
    captureShell.addEventListener("pointercancel", () => {
      void finishActiveRect();
    });
    updateToolbar();
  }

  async function openBrowserCaptureDialog({ mode, selectedText = "", snapshots = [] }) {
    rememberSelection();
    const captured = mode === "snapshot" ? {} : selectionContext(selectedText || getTrackedSelectionText());
    if (mode === "snapshot") {
      await loadSnapshotCaptureState(selectedText, snapshots);
    } else {
      const meta = browserCaptureState?.meta || await loadBrowserCaptureMeta();
      if (!Array.isArray(meta?.noteTypes) || meta.noteTypes.length === 0) {
        throw new Error(t("no_note_types"));
      }
      if (!Array.isArray(meta?.deckNames) || meta.deckNames.length === 0) {
        throw new Error(t("no_decks"));
      }
      const currentSettings = browserCaptureState?.form || await loadBrowserCaptureSettings(meta);
      browserCaptureState = {
        mode,
        meta,
        form: currentSettings,
        context: {
          url: window.location.href || "",
          title: document.title || "",
          selectedText: normalizeBrowserCaptureSelectedText(mode, selectedText, getTrackedSelectionText()),
          ...captured,
          profileToken: meta.profileToken || "",
        },
        snapshots: Array.isArray(snapshots) ? snapshots : [],
        statusKind: "",
        statusText: "",
        submitting: false,
      };
    }
    await renderBrowserCaptureDialog();
  }

  globalThis.__incrementoTriggerBrowserCapture = (mode) => {
    const captureMode = String(mode || "").trim().toLowerCase();
    if (captureMode === "snapshot") {
      void startSnapshotCapture();
      return { ok: true };
    }
    const selectedText = getTrackedSelectionText();
    if (!selectedText) {
      showToast(t("select_page_text"));
      return { ok: false, error: t("select_page_text") };
    }
    void openBrowserCaptureDialog({ mode: "selection", selectedText, snapshots: [] }).catch((error) => {
      showToast(error?.message || t("open_capture_failed"));
      closeBrowserCaptureUi();
    });
    return { ok: true };
  };

  document.addEventListener("keydown", (event) => {
    if (!event.altKey || !isBrowserCaptureKey(event)) {
      return;
    }
    if (isBrowserCaptureOpen()) {
      return;
    }
    if (isEditableTarget(event.target)) {
      return;
    }

    if (event.metaKey) {
      event.preventDefault();
      event.stopPropagation();
      // Page keydown handlers cannot grant Chrome's activeTab permission.
      // The commands API's registered shortcut owns keyboard snapshot capture.
      void snapshotPageShortcutFallback(runtimeRequest, showToast).catch(() => {
        showToast(t("snapshot_shortcut_unassigned"), {action: "open_shortcut_settings"});
      });
      return;
    }

    if (event.ctrlKey || event.shiftKey) {
      return;
    }

    const selectedText = getTrackedSelectionText();
    if (!selectedText) {
      return;
    }
    event.preventDefault();
    event.stopPropagation();
    void openBrowserCaptureDialog({ mode: "selection", selectedText, snapshots: [] }).catch((error) => {
      showToast(error?.message || t("open_capture_failed"));
      closeBrowserCaptureUi();
    });
  }, true);

  document.addEventListener("contextmenu", (event) => {
    const anchor = findSupportedAnchor(event.target);
    lastContextLinkInfo = buildAnchorLinkInfo(anchor);
  }, true);

  document.addEventListener("click", (event) => {
    if (!linkSaveSettings.modifierClickEnabled) {
      return;
    }
    if (event.defaultPrevented || Number(event.button) !== 0) {
      return;
    }
    if (isBrowserCaptureOpen() || isEditableTarget(event.target)) {
      return;
    }
    const anchor = findSupportedAnchor(event.target);
    if (!anchor || !eventMatchesLinkSaveModifier(event, linkSaveSettings)) {
      return;
    }
    const linkInfo = buildAnchorLinkInfo(anchor);
    if (!linkInfo) {
      return;
    }
    if (!linkSaveSettings.navigateAfterSave) {
      event.preventDefault();
    }
    const rt = getRuntime();
    rt?.sendMessage(
      {
        type: "SAVE_CLICKED_LINK_AS_WEBPAGE",
        url: linkInfo.url,
        title: linkInfo.title,
        sourcePageUrl: window.location.href || "",
        sourcePageTitle: document.title || "",
      },
      (_response) => {
        void chrome?.runtime?.lastError;
      }
    );
  }, true);

  document.addEventListener("selectionchange", rememberSelection, true);
  document.addEventListener("mouseup", rememberSelection, true);
  document.addEventListener("keyup", rememberSelection, true);

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && isBrowserCaptureOpen()) {
      event.preventDefault();
      event.stopPropagation();
      closeBrowserCaptureUi();
    }
  }, true);

  function extractYouTubeId(url) {
    try {
      const u = new URL(url);
      const v = u.searchParams.get("v");
      if (v) return v;
      const parts = u.pathname.split("/").filter(Boolean);
      if (u.hostname === "youtu.be" && parts[0]) return parts[0];
      if ((parts[0] === "shorts" || parts[0] === "live" || parts[0] === "embed") && parts[1]) {
        return parts[1];
      }
    } catch (_err) {
      // noop
    }
    return "";
  }

  function extractVimeoId(url) {
    const m = String(url || "").match(/(?:\/video\/|\/)(\d{5,})(?:[/?#]|$)/);
    return m ? m[1] : "";
  }

  function detectProviderAndId() {
    const href = window.location.href || "";
    const host = window.location.hostname || "";
    if (host.includes("youtube.com") || host === "youtu.be") {
      return { provider: "youtube", videoId: extractYouTubeId(href) };
    }
    if (host.includes("vimeo.com")) {
      return { provider: "vimeo", videoId: extractVimeoId(href) };
    }
    return { provider: "", videoId: "" };
  }

  function extractIncrementoCardId(url) {
    try {
      const u = new URL(url);
      const raw = u.searchParams.get("inc_card_id") || "";
      const cid = Number(raw);
      if (Number.isFinite(cid) && cid > 0) {
        return Math.floor(cid);
      }
    } catch (_err) {
      // noop
    }
    return 0;
  }

  function stripIncrementoResumeFragment(fragment) {
    const raw = String(fragment || "").replace(/^#/, "").trim();
    if (!raw) {
      return "";
    }
    const marker = "__incremento_resume__=1";
    const idx = raw.indexOf(marker);
    if (idx < 0) {
      return raw;
    }
    return raw.slice(0, idx).replace(/[&?]+$/, "");
  }

  function stripIncrementoTrackingParams(url) {
    try {
      const u = new URL(url);
      u.searchParams.delete("inc_card_id");
      u.searchParams.delete("inc_track_web");
      u.searchParams.delete("inc_resume_sec");
      u.searchParams.delete("inc_resume_media");
      const cleanFragment = stripIncrementoResumeFragment(u.hash);
      u.hash = cleanFragment ? `#${cleanFragment}` : "";
      return u.toString();
    } catch (_err) {
      return String(url || "");
    }
  }

  function extractIncrementoTrackWebFlag(url) {
    try {
      const u = new URL(url);
      const raw = String(u.searchParams.get("inc_track_web") || "").trim().toLowerCase();
      return raw === "1" || raw === "true" || raw === "yes" || raw === "on";
    } catch (_err) {
      return false;
    }
  }

  function sanitizeIncrementoTrackingUrl() {
    if (window.top !== window) {
      return;
    }
    const href = window.location.href || "";
    if (!href || !/inc_(card_id|track_web|resume_sec|resume_media)|__incremento_resume__=1/.test(href)) {
      return;
    }
    const cleaned = stripIncrementoTrackingParams(href);
    if (!cleaned || cleaned === href) {
      return;
    }
    try {
      history.replaceState(history.state, document.title || "", cleaned);
      lastSeenHref = cleaned;
    } catch (_err) {
      // noop
    }
  }

  let liveVideoElements = null;
  function bestVideoElement() {
    let best = null;
    let bestArea = 0;
    // A live collection tracks inserted/removed players without repeated DOM
    // selector scans or an observer on every page mutation. Still compare
    // dimensions on each sample so the largest-player selection stays exact.
    if (!liveVideoElements && typeof document.getElementsByTagName === "function") {
      liveVideoElements = document.getElementsByTagName("video");
    }
    for (const video of liveVideoElements || document.querySelectorAll("video")) {
      const area = (video.videoWidth || 0) * (video.videoHeight || 0);
      if (best === null || area > bestArea) {
        best = video;
        bestArea = area;
      }
    }
    return best;
  }

  function applyMediaResume(seconds, triesLeft = 12) {
    const targetSeconds = Math.max(0, Math.floor(Number(seconds) || 0));
    if (targetSeconds <= 0) {
      return false;
    }
    const video = bestVideoElement();
    if (!video) {
      if (triesLeft > 0) {
        window.setTimeout(() => applyMediaResume(targetSeconds, triesLeft - 1), 500);
      }
      return false;
    }
    try {
      video.currentTime = targetSeconds;
      showToast(t("resumed_to", { seconds: targetSeconds }));
      return true;
    } catch (_err) {
      if (triesLeft > 0) {
        window.setTimeout(() => applyMediaResume(targetSeconds, triesLeft - 1), 500);
      }
      return false;
    }
  }

  function currentTrackedMedia() {
    const href = window.location.href || "";
    const { provider, videoId } = detectProviderAndId();
    const video = bestVideoElement();
    const mediaUrl = provider
      ? href
      : String(video?.currentSrc || video?.src || "").trim();
    const mediaTitle =
      String(
        video?.getAttribute?.("title")
        || video?.getAttribute?.("aria-label")
        || document.title
        || ""
      ).trim();
    return {
      provider,
      videoId,
      video,
      mediaUrl,
      mediaTitle,
    };
  }

  function detectCurrentMediaSeconds(media = null) {
    const { provider, video } = media || currentTrackedMedia();
    let sec = -1;
    let found = false;
    if (video) {
      sec = Math.max(0, Math.floor(Number(video.currentTime) || 0));
      found = true;
    }
    if (provider === "youtube" && sec <= 0) {
      const ytSec = readYouTubeTimecodeSeconds();
      if (ytSec >= 0) {
        sec = ytSec;
        found = true;
      }
    }
    if (provider === "vimeo" && sec <= 0) {
      const vimeoSec = readVimeoTimecodeSeconds();
      if (vimeoSec >= 0) {
        sec = vimeoSec;
        found = true;
      }
    }
    return {
      found,
      seconds: found ? Math.max(0, sec) : 0,
    };
  }

  function getCurrentMediaContext() {
    const href = window.location.href || "";
    const media = currentTrackedMedia();
    const { provider, videoId, mediaUrl, mediaTitle } = media;
    const detected = detectCurrentMediaSeconds(media);
    return {
      ok: true,
      pageUrl: href,
      pageTitle: document.title || "",
      provider,
      videoId,
      mediaUrl,
      mediaTitle,
      hasDetectedTime: Boolean(detected.found),
      seconds: Math.max(0, Math.floor(Number(detected.seconds) || 0)),
      timeText: detected.found ? formatMediaTime(detected.seconds) : "",
    };
  }

  function parseClockToSeconds(text) {
    const raw = String(text || "").trim();
    if (!raw) return -1;
    const parts = raw.split(":").map((p) => p.trim());
    if (!parts.every((p) => /^\d+$/.test(p))) {
      return -1;
    }
    if (parts.length === 2) {
      return Number(parts[0]) * 60 + Number(parts[1]);
    }
    if (parts.length === 3) {
      return Number(parts[0]) * 3600 + Number(parts[1]) * 60 + Number(parts[2]);
    }
    return -1;
  }

  function readVimeoTimecodeSeconds() {
    const candidates = Array.from(
      document.querySelectorAll(
        '[data-progress-bar-timecode="true"], [class*="Timecode_module_timecode__"]'
      )
    );
    for (const el of candidates) {
      const txt = String(el?.textContent || "").trim();
      const sec = parseClockToSeconds(txt);
      if (sec >= 0) {
        return sec;
      }
    }
    return -1;
  }

  function readYouTubeTimecodeSeconds() {
    const candidates = Array.from(
      document.querySelectorAll(".ytp-time-current, [class*='ytp-time-current']")
    );
    for (const el of candidates) {
      const txt = String(el?.textContent || "").trim();
      const sec = parseClockToSeconds(txt);
      if (sec >= 0) {
        return sec;
      }
    }
    return -1;
  }

  async function refreshSavedBrowserMediaBadge() {
    try {
      const linked = await runtimeRequest({
        type: "GET_LINKED_CARD_CONTEXT",
        url: window.location.href || "",
      });
      if (!linked?.linked || Number(linked.cardId) <= 0) {
        setSavedBrowserMediaBadge(null);
        return;
      }
      const reference = await runtimeRequest({ type: "LOAD_BROWSER_MEDIA_REF" });
      if (!reference?.ok || !reference?.hasReference) {
        setSavedBrowserMediaBadge(null);
        return;
      }
      setSavedBrowserMediaBadge(reference);
    } catch (_err) {
      setSavedBrowserMediaBadge(null);
    }
  }

  let lastSentSec = -1;
  let lastSentAt = 0;
  let lastWebMediaSentSec = -1;
  let lastWebMediaSentAt = 0;
  let savedBrowserMediaBadgeDismissed = false;
  let extensionAlive = true;
  let periodic = null;
  let badgePoll = null;
  let lastSeenHref = window.location.href || "";

  function deactivateExtensionContext() {
    extensionAlive = false;
    if (periodic !== null) {
      clearInterval(periodic);
      periodic = null;
    }
  }

  function safeSendMessage(payload) {
    if (!extensionAlive) return false;
    try {
      const rt = getRuntime();
      if (!rt?.id) {
        deactivateExtensionContext();
        return false;
      }
      rt.sendMessage(payload, () => {
        try {
          const err = rt?.lastError;
          if (err && /context invalidated/i.test(String(err.message || ""))) {
            deactivateExtensionContext();
          }
        } catch (_err) {
          deactivateExtensionContext();
        }
      });
      return true;
    } catch (_err) {
      deactivateExtensionContext();
      return false;
    }
  }

  function fetchTrackingStatus() {
    if (!extensionAlive) {
      setTrackingBadge(false);
      return;
    }
    try {
      const rt = getRuntime();
      if (!rt?.id) {
        setTrackingBadge(false);
        return;
      }
      rt.sendMessage(
        {
          type: "GET_TRACKING_STATUS",
          url: window.location.href || "",
        },
        (response) => {
          try {
            const err = rt?.lastError;
            if (err) {
              setTrackingBadge(false);
              return;
            }
          } catch (_err) {
            setTrackingBadge(false);
            return;
          }
          setTrackingBadge(Boolean(response?.tracked), String(response?.mode || ""));
        }
      );
    } catch (_err) {
      setTrackingBadge(false);
    }
  }

  function sendHeartbeat(force = false, flush = false, media = null) {
    if (!extensionAlive) return;
    const { provider, videoId, video } = media || currentTrackedMedia();
    if (!provider) return;

    let sec = -1;
    if (video) {
      sec = Math.max(0, Math.floor(Number(video.currentTime) || 0));
    }
    if (provider === "youtube" && sec <= 0) {
      const ytSec = readYouTubeTimecodeSeconds();
      if (ytSec >= 0) {
        sec = ytSec;
      }
    }
    if (provider === "vimeo" && sec <= 0) {
      const vimeoSec = readVimeoTimecodeSeconds();
      if (vimeoSec >= 0) {
        sec = vimeoSec;
      }
    }
    if (sec < 0) return;
    const now = Date.now();
    if (!force && sec === lastSentSec && now - lastSentAt < 4000) {
      return;
    }
    lastSentSec = sec;
    lastSentAt = now;

    safeSendMessage({
      type: "heartbeat",
      provider,
      videoId,
      cardId: extractIncrementoCardId(window.location.href || ""),
      flush: !!flush,
      seconds: sec,
      url: window.location.href || "",
      title: document.title || "",
    });
  }

  function sendWebMediaHeartbeat(force = false, flush = false, media = null) {
    if (!extensionAlive) return;

    const href = window.location.href || "";
    const { provider, videoId, video, mediaUrl, mediaTitle } = media || currentTrackedMedia();
    if (!video && !provider) return;

    let sec = -1;
    if (video) {
      sec = Math.max(0, Math.floor(Number(video.currentTime) || 0));
    }
    if (provider === "youtube" && sec <= 0) {
      const ytSec = readYouTubeTimecodeSeconds();
      if (ytSec >= 0) {
        sec = ytSec;
      }
    }
    if (provider === "vimeo" && sec <= 0) {
      const vimeoSec = readVimeoTimecodeSeconds();
      if (vimeoSec >= 0) {
        sec = vimeoSec;
      }
    }
    if (sec < 0) return;

    const now = Date.now();
    if (!force && sec === lastWebMediaSentSec && now - lastWebMediaSentAt < 4000) {
      return;
    }
    lastWebMediaSentSec = sec;
    lastWebMediaSentAt = now;

    safeSendMessage({
      type: "web_media_heartbeat",
      provider,
      videoId,
      cardId: extractIncrementoCardId(href),
      trackEnabled: extractIncrementoTrackWebFlag(href),
      flush: !!flush,
      seconds: sec,
      url: href,
      mediaUrl,
      mediaTitle,
      title: document.title || "",
    });
  }

  function sendMediaHeartbeats(force = false, flush = false) {
    if (!extensionAlive) return;
    const media = currentTrackedMedia();
    sendHeartbeat(force, flush, media);
    sendWebMediaHeartbeat(force, flush, media);
  }

  periodic = window.setInterval(() => {
    if (document.visibilityState !== "hidden") sendMediaHeartbeats(false, false);
  }, 1000);
  badgePoll = window.setInterval(() => {
    const nextHref = window.location.href || "";
    if (nextHref !== lastSeenHref) {
      lastSeenHref = nextHref;
      savedBrowserMediaBadgeDismissed = false;
      fetchTrackingStatus();
      void refreshSavedBrowserMediaBadge();
    }
  }, 750);
  window.addEventListener("pagehide", () => {
    sendMediaHeartbeats(true, true);
  }, { capture: true });
  window.addEventListener("beforeunload", () => {
    sendMediaHeartbeats(true, true);
  }, { capture: true });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") {
      sendMediaHeartbeats(true, true);
    } else {
      sendMediaHeartbeats(true, false);
    }
  });
  document.addEventListener("timeupdate", () => {
    sendMediaHeartbeats(false, false);
  }, true);
  document.addEventListener("play", () => {
    sendMediaHeartbeats(true, false);
  }, true);
  document.addEventListener("pause", () => {
    sendMediaHeartbeats(true, true);
  }, true);
  document.addEventListener("ended", () => sendHeartbeat(true, true), true);

  window.setTimeout(() => sendHeartbeat(true, false), 1200);
  window.setTimeout(sanitizeIncrementoTrackingUrl, 1200);
  window.setTimeout(fetchTrackingStatus, 300);
  window.setTimeout(() => {
    void refreshSavedBrowserMediaBadge();
  }, 320);

  window.__incrementoContentScriptState = {
    ...(window.__incrementoContentScriptState || {}),
    version: CONTENT_SCRIPT_VERSION,
    ready: true,
  };
})();
