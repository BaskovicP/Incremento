import { extensionApi as chrome } from "../shared/extensionApi.js";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  captureSnapshot,
  getCurrentMediaContextForTab,
  getLinkedCardContextForTab,
  getCommandShortcuts,
  getLocalExtensionSetting,
  copyLatestVideoTime,
  getActiveTab,
  openExtensionShortcutsPage,
  openBookmarksPage,
  registerWebCardTrackingForTab,
  setLocalExtensionSetting,
  triggerBrowserCaptureForTab,
  updateBrowserMediaRefBadgeForTab,
} from "../shared/chromeApi.js";
import {
  formatBridgeError,
  importIntoIncremento,
  loadBrowserCaptureMeta,
  loadWebsiteTags,
  saveWebsiteTags,
  saveBrowserMediaRef,
} from "../shared/bridge.js";
import { getPdfPayloadForUrl } from "../shared/pdfFetch.js";
import { isHttpUrl, isSupportedVideoUrl } from "../shared/url.js";
import {
  buildAutomaticWritingTitle,
  buildPreferredWritingFilename,
  shouldAutoGenerateWritingTitle,
} from "../shared/writingTitle.js";
import {
  DEFAULT_LINK_SAVE_SETTINGS,
  LINK_SAVE_SETTINGS_KEY,
  MODIFIER_OPTIONS,
  normalizeLinkSaveSettings,
  resolveContextMenuDeckName,
} from "../shared/linkSaveModel.js";
import {
  DEFAULT_PRIORITY,
  PRIORITY_SLIDER_MAX,
  formatPriority,
  parseTags,
  parsePriorityText,
  priorityToSliderValue,
  sliderValueToPriority,
} from "../bookmarks/bookmarkModel.js";
import {
  hasPersistentSiteAccess,
  removePersistentSiteAccess,
  requestPersistentSiteAccess,
} from "../shared/siteAccess.js";
import { normalizeAvailableTags } from "../shared/tagAutocomplete.js";
import { pageContextOptionsForImport } from "../shared/pageContext.js";
import { TagAutocompleteInput } from "./TagAutocompleteInput.jsx";
import { WebsiteTagControls } from "./WebsiteTagControls.jsx";
import { createWebsiteTagPreferences, websiteOrigin } from "../shared/websiteTags.js";
import { LanguageSettingsPanel } from "./LanguageSettingsPanel.jsx";
import { PdfExportSettingsPanel } from "./PdfExportSettingsPanel.jsx";
import { PdfCaptureButton } from "./PdfCaptureButton.jsx";
import { BUTTON_HOVER_HELP_KEY, loadButtonHoverHelp } from "../shared/buttonHoverHelp.js";
import { DEFAULT_PDF_EXPORT_SETTINGS, PDF_EXPORT_SETTINGS_KEY, loadPdfExportSettings, normalizePdfExportSettings, pdfExportPayload, pdfExportSettingsForCapture } from "../shared/pdfExportSettings.js";
import { runPopupStartupTasks } from "./startup.js";
import { runVisibleOperation } from "./visibleOperation.js";
import {
  buildImportErrorReport,
  copyErrorReport,
  normalizeErrorCode,
  safePositiveInteger,
} from "./errorReport.js";
import { createOutcomeFlashController } from "./outcomeFlash.js";
import { currentPreference, currentLanguagePacks, resolveLocale, displayMessage, message, saveLanguageSettings, t, formatNumber } from "../shared/i18n.js";
import { builtinLanguagePack, downloadLanguagePackCsv, readLanguagePackFile, packCoverage, stageLanguagePack, LanguagePackError, MAX_PACKS } from "../shared/languagePacks.js";
import { useLanguage } from "../shared/i18nReact.js";
import { cardKindMessage } from "../shared/cardKind.js";

function languagePackErrorText(error) {
  const reasonKeys = {
    header: "language_pack_error_header", metadata: "language_pack_error_metadata",
    version: "language_pack_error_version", locale: "language_pack_error_locale",
    name: "language_pack_error_name", duplicate: "language_pack_error_duplicate",
    unknown: "language_pack_error_unknown", component: "language_pack_error_unknown",
    source: "language_pack_error_source", tokens: "language_pack_error_tokens",
    markup: "language_pack_error_markup", size: "language_pack_error_size",
    rows: "language_pack_error_rows", cell: "language_pack_error_cell", packs: "language_pack_error_packs",
    columns: "language_pack_error_csv", csv: "language_pack_error_csv", encoding: "language_pack_error_encoding",
  };
  if (error instanceof LanguagePackError) return t("language_pack_error", {row: formatNumber(error.row), reason: t(reasonKeys[error.code] || "language_pack_error_file")});
  return t("language_pack_error_file");
}

function initialStatus() {
  return { text: "", detail: "", kind: "" };
}

function importValidationError(statusText) {
  const error = new Error("Popup import validation failed");
  error.code = "validation_failed";
  error.statusText = statusText;
  return error;
}

function importActionMessage(kind, options = {}) {
  if (kind === "pdf") return message(options.openedPage === true ? "capture_opened_page_pdf" : "add_as_pdf");
  if (kind === "video") return message("add_as_video");
  if (kind === "document") return message("save_offline_document");
  if (kind === "webpage") return message("add_as_webpage");
  if (kind === "writing" && options.writingMode === "webpage_markdown") {
    return message("add_page_markdown");
  }
  if (kind === "writing") return message("add_selection_markdown");
  return cardKindMessage(kind);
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

function parseManualTimeInput(rawValue) {
  const raw = String(rawValue || "").trim().toLowerCase();
  if (!raw) {
    return null;
  }
  if (/^\d+$/.test(raw)) {
    return Math.max(0, Number(raw));
  }
  const clockParts = raw.split(":").map((part) => part.trim());
  if (clockParts.length >= 2 && clockParts.length <= 3 && clockParts.every((part) => /^\d+$/.test(part))) {
    if (clockParts.length === 2) {
      return Number(clockParts[0]) * 60 + Number(clockParts[1]);
    }
    return Number(clockParts[0]) * 3600 + Number(clockParts[1]) * 60 + Number(clockParts[2]);
  }
  const matches = Array.from(raw.matchAll(/(\d+)\s*([hms])/g));
  if (!matches.length) {
    return null;
  }
  let total = 0;
  let consumed = "";
  for (const match of matches) {
    const value = Number(match[1] || 0);
    const unit = String(match[2] || "");
    consumed += match[0] || "";
    if (unit === "h") {
      total += value * 3600;
    } else if (unit === "m") {
      total += value * 60;
    } else if (unit === "s") {
      total += value;
    }
  }
  return consumed.replace(/\s+/g, "") === raw.replace(/\s+/g, "") ? total : null;
}

function getTabUrl(tab) {
  return String(tab?.url || tab?.pendingUrl || "").trim();
}

export function PopupApp() {
  const language = useLanguage();
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [languageDraft, setLanguageDraft] = useState(currentPreference);
  const [languageBusy, setLanguageBusy] = useState(false);
  const [languageError, setLanguageError] = useState("");
  const [languagePacksDraft, setLanguagePacksDraft] = useState({});
  const [languagePackPreview, setLanguagePackPreview] = useState(null);
  const [pdfExportDraft, setPdfExportDraft] = useState(DEFAULT_PDF_EXPORT_SETTINGS);
  const [buttonHoverHelpDraft, setButtonHoverHelpDraft] = useState(true);
  const languageFileInput = useRef(null);
  const [activeTab, setActiveTab] = useState(null);
  const [snapshot, setSnapshot] = useState(null);
  // Page inspection starts on mount; don't report an unsupported page before it finishes.
  const [operationBusy, setBusy] = useState(true);
  const addOperationInFlight = useRef(false);
  const outcomeFlashController = useRef(null);
  const [outcomeFlash, setOutcomeFlash] = useState({ kind: "", revision: 0 });
  const [status, setStatus] = useState(initialStatus);
  const [title, setTitle] = useState("");
  const [commandShortcuts, setCommandShortcuts] = useState([]);
  const [pageContentScope, setPageContentScope] = useState("main");
  const [documentFormat, setDocumentFormat] = useState("html");
  const [linkedCard, setLinkedCard] = useState({ linked: false, cardId: 0 });
  const [mediaContext, setMediaContext] = useState(null);
  const [manualTime, setManualTime] = useState("");
  const [linkSaveSettings, setLinkSaveSettings] = useState(DEFAULT_LINK_SAVE_SETTINGS);
  const [persistentSiteAccess, setPersistentSiteAccess] = useState(false);
  const [deckNames, setDeckNames] = useState(["Topics"]);
  const [deckName, setDeckName] = useState("Topics");
  const [deckLoadError, setDeckLoadError] = useState("");
  const [priority, setPriority] = useState(DEFAULT_PRIORITY);
  const [priorityText, setPriorityText] = useState(formatPriority(DEFAULT_PRIORITY));
  const [tagsText, setTagsText] = useState("");
  const [tagNames, setTagNames] = useState([]);
  const [websiteTags, setWebsiteTags] = useState({enabled: false, ready: false, loading: false});
  const websiteTagController = useRef(null);
  const busy = operationBusy || websiteTags.loading;

  const pageUrl = String(snapshot?.url || getTabUrl(activeTab) || "").trim();
  const pageTitle = String(snapshot?.title || activeTab?.title || "").trim();
  const selectionText = String(snapshot?.selectionText || "");
  const hasSupportedPage = Boolean(activeTab && isHttpUrl(pageUrl));
  const tagOrigin = websiteOrigin(pageUrl);
  const onVideoPage = isSupportedVideoUrl(pageUrl);
  const detectedTimeText = mediaContext?.hasDetectedTime ? formatMediaTime(mediaContext.seconds) : "";
  const contextMenuDeckName = resolveContextMenuDeckName(
    linkSaveSettings.contextMenuDeckName,
    deckNames,
  );

  useEffect(() => {
    const controller = createWebsiteTagPreferences({
      load: loadWebsiteTags, save: saveWebsiteTags, onState: setWebsiteTags, onTags: setTagsText,
    });
    websiteTagController.current = controller;
    void controller.load(tagOrigin);
    return () => {
      controller.dispose();
      websiteTagController.current = null;
    };
  }, [tagOrigin]);

  useEffect(() => {
    outcomeFlashController.current = createOutcomeFlashController({ onChange: setOutcomeFlash });
    return () => {
      outcomeFlashController.current?.dispose();
      outcomeFlashController.current = null;
    };
  }, []);

  async function openSettings() {
    setLanguageBusy(true);
    try {
      const [pdfSettings, buttonHoverHelp] = await Promise.all([loadPdfExportSettings(), loadButtonHoverHelp()]);
      setPdfExportDraft(pdfSettings);
      setButtonHoverHelpDraft(buttonHoverHelp);
      setLanguageDraft(currentPreference());
      setLanguagePacksDraft({});
      setLanguagePackPreview(null);
      setLanguageError("");
      setSettingsOpen(true);
    } catch (_error) {
      setStatus({text: message("settings_load_error"), kind: "error"});
    } finally {
      setLanguageBusy(false);
    }
  }

  async function saveSettings() {
    setLanguageBusy(true);
    setLanguageError("");
    try {
      await saveLanguageSettings(languageDraft, languagePacksDraft, chrome, {
        [PDF_EXPORT_SETTINGS_KEY]: normalizePdfExportSettings(pdfExportDraft),
        [BUTTON_HOVER_HELP_KEY]: buttonHoverHelpDraft,
      });
      setSettingsOpen(false);
    } catch (error) {
      setLanguageError(error instanceof LanguagePackError ? languagePackErrorText(error) : t("settings_save_error"));
    } finally {
      setLanguageBusy(false);
    }
  }

  async function importLanguageFile(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setLanguageBusy(true);
    setLanguageError("");
    try {
      const pack = await readLanguagePackFile(file);
      const staged = stageLanguagePack(languagePacksDraft, pack);
      if (Object.keys({...currentLanguagePacks(), ...staged}).length > MAX_PACKS) throw new LanguagePackError("packs");
      setLanguagePacksDraft(staged);
      setLanguageDraft(`custom:${pack.locale}`);
      setLanguagePackPreview({name: pack.name, ...packCoverage(pack)});
    } catch (error) {
      setLanguageError(languagePackErrorText(error));
    } finally {
      setLanguageBusy(false);
    }
  }

  async function exportLanguageFile(blank = false) {
    setLanguageBusy(true);
    setLanguageError("");
    try {
      let pack = null;
      if (!blank) {
        pack = languageDraft.startsWith("custom:")
          ? {...currentLanguagePacks(), ...languagePacksDraft}[languageDraft.slice(7)]
          : await builtinLanguagePack(resolveLocale(languageDraft, chrome.i18n.getUILanguage()));
        if (!pack) throw new LanguagePackError("locale");
      }
      downloadLanguagePackCsv(pack);
    } catch (error) {
      setLanguageError(languagePackErrorText(error));
    } finally {
      setLanguageBusy(false);
    }
  }

  const writingNote = useMemo(() => {
    if (onVideoPage) {
      return t("video_cards_note");
    }
    if (selectionText) {
      return t("selection_writing_note", { count: selectionText.length });
    }
    return t("page_writing_note");
  }, [onVideoPage, selectionText, language]);

  useEffect(() => {
    let cancelled = false;

    async function initialize() {
      setBusy(true);
      const { page } = await runPopupStartupTasks({
        loadConnection: async () => {
          try {
            const meta = await loadBrowserCaptureMeta();
            if (cancelled) {
              return meta;
            }
            const nextDeckNames = Array.from(
              new Set(
                Array.isArray(meta?.deckNames)
                  ? meta.deckNames.map((value) => String(value || "").trim()).filter(Boolean)
                  : []
              )
            );
            const availableDecks = nextDeckNames.length > 0 ? nextDeckNames : ["Topics"];
            setDeckNames(availableDecks);
            setTagNames(normalizeAvailableTags(meta?.tagNames));
            setDeckName((currentDeck) => {
              if (availableDecks.includes(currentDeck)) {
                return currentDeck;
              }
              if (availableDecks.includes("Topics")) {
                return "Topics";
              }
              return availableDecks[0] || "Topics";
            });
            setDeckLoadError("");
            return meta;
          } catch (error) {
            if (!cancelled) {
              setDeckNames(["Topics"]);
              setTagNames([]);
              setDeckName((currentDeck) => currentDeck || "Topics");
              setDeckLoadError(error);
            }
            throw error;
          }
        },
        inspectPage: async () => {
          const tab = await getActiveTab();
          if (cancelled) {
            return;
          }
          setActiveTab(tab);

          try {
            const enabled = await hasPersistentSiteAccess();
            if (!cancelled) {
              setPersistentSiteAccess(enabled);
            }
          } catch (_error) {
            if (!cancelled) {
              setPersistentSiteAccess(false);
            }
          }

          let nextSnapshot = null;
          if (tab?.id && isHttpUrl(getTabUrl(tab))) {
            nextSnapshot = await captureSnapshot(tab.id, { includeHtml: false });
            if (cancelled) {
              return;
            }
            setSnapshot(nextSnapshot);
          }

          const nextTitle = String(nextSnapshot?.title || tab?.title || nextSnapshot?.url || getTabUrl(tab) || "").trim();
          if (nextTitle) {
            setTitle(nextTitle);
          }

          if (tab?.id) {
            try {
              const linked = await getLinkedCardContextForTab(tab.id, getTabUrl(tab));
              if (!cancelled) {
                setLinkedCard(linked?.linked ? {
                  linked: true,
                  cardId: Number(linked.cardId) || 0,
                } : { linked: false, cardId: 0 });
              }
            } catch (_error) {
              if (!cancelled) {
                setLinkedCard({ linked: false, cardId: 0 });
              }
            }

            if (isHttpUrl(getTabUrl(tab))) {
              try {
                const media = await getCurrentMediaContextForTab(tab.id);
                if (!cancelled) {
                  setMediaContext(media?.ok ? media : null);
                }
              } catch (_error) {
                if (!cancelled) {
                  setMediaContext(null);
                }
              }
            } else if (!cancelled) {
              setMediaContext(null);
            }
          }

          const commands = await getCommandShortcuts();
          if (!cancelled) {
            setCommandShortcuts(Array.isArray(commands) ? commands : []);
          }

          const storedLinkSaveSettings = await getLocalExtensionSetting(
            LINK_SAVE_SETTINGS_KEY,
            DEFAULT_LINK_SAVE_SETTINGS,
          );
          if (!cancelled) {
            setLinkSaveSettings(normalizeLinkSaveSettings(storedLinkSaveSettings));
          }
        },
      });

      if (cancelled) {
        return;
      }

      if (page.status === "rejected") {
        setStatus({
          text: page.reason?.message || t("page_inspect_failed"),
          kind: "error",
        });
      }
      setBusy(false);
    }

    void initialize();
    return () => {
      cancelled = true;
    };
  }, []);

  async function refreshManualTimeContext(currentTab = null) {
    const tab = currentTab || await getActiveTab();
    if (!tab?.id) {
      setLinkedCard({ linked: false, cardId: 0 });
      setMediaContext(null);
      return { tab: null, linked: { linked: false, cardId: 0 }, media: null };
    }

    let linked = { linked: false, cardId: 0 };
    try {
      const result = await getLinkedCardContextForTab(tab.id, getTabUrl(tab));
      if (result?.linked && Number(result.cardId) > 0) {
        linked = {
          linked: true,
          cardId: Number(result.cardId) || 0,
        };
      }
    } catch (_error) {
      linked = { linked: false, cardId: 0 };
    }
    setLinkedCard(linked);

    let media = null;
    if (isHttpUrl(getTabUrl(tab))) {
      try {
        const result = await getCurrentMediaContextForTab(tab.id);
        media = result?.ok ? result : null;
      } catch (_error) {
        media = null;
      }
    }
    setMediaContext(media);
    if (currentTab) {
      setActiveTab(currentTab);
    }
    return { tab, linked, media };
  }

  async function readCurrentPageContext(options = {}) {
    const tab = await getActiveTab();
    let nextSnapshot = null;
    if (tab?.id && isHttpUrl(getTabUrl(tab))) {
      nextSnapshot = await captureSnapshot(tab.id, options);
    }
    if (tab) {
      setActiveTab(tab);
    }
    setSnapshot(nextSnapshot);
    return {
      tab,
      snapshot: nextSnapshot,
      pageUrl: String(nextSnapshot?.url || getTabUrl(tab) || "").trim(),
      pageTitle: String(nextSnapshot?.title || tab?.title || nextSnapshot?.url || getTabUrl(tab) || "").trim(),
      selectionText: String(nextSnapshot?.selectionText || ""),
    };
  }

  async function resolveWebpageMediaTiming(tab, pageUrl) {
    const rawManualTime = String(manualTime || "").trim();
    const parsedManualTime = rawManualTime ? parseManualTimeInput(rawManualTime) : null;
    if (rawManualTime && parsedManualTime === null) {
      return {
        ok: false,
        error: t("manual_time_invalid"),
      };
    }

    const fallbackMedia = String(mediaContext?.pageUrl || "").trim() === String(pageUrl || "").trim()
      ? mediaContext
      : null;
    let media = fallbackMedia;
    if (tab?.id && isHttpUrl(pageUrl)) {
      try {
        const result = await getCurrentMediaContextForTab(tab.id);
        media = result?.ok ? result : null;
        setMediaContext(media);
      } catch (_error) {
        media = fallbackMedia;
      }
    }

    const detectedSeconds = media?.hasDetectedTime ? Number(media.seconds) : 0;
    const seconds = parsedManualTime ?? detectedSeconds;
    if (!Number.isFinite(Number(seconds)) || Number(seconds) <= 0) {
      return { ok: true, seconds: 0, media: media || null };
    }
    return {
      ok: true,
      seconds: Math.max(0, Math.floor(Number(seconds) || 0)),
      media: media || null,
    };
  }

  useEffect(() => {
    if (!busy && !hasSupportedPage) {
      setStatus({
        text: message("open_http_page"),
        kind: "error",
      });
    }
  }, [busy, hasSupportedPage]);

  function handlePrioritySlider(value) {
    const nextPriority = sliderValueToPriority(value);
    setPriority(nextPriority);
    setPriorityText(formatPriority(nextPriority));
  }

  function handlePriorityText(value) {
    setPriorityText(value);
    const parsed = parsePriorityText(value, priority);
    if (parsed !== null) {
      setPriority(parsed);
    }
  }

  function commitPriorityText() {
    const parsed = parsePriorityText(priorityText, priority);
    const nextPriority = parsed ?? priority ?? DEFAULT_PRIORITY;
    setPriority(nextPriority);
    setPriorityText(formatPriority(nextPriority));
  }

  async function handleAdd(kind, options = {}) {
    if (addOperationInFlight.current) {
      return;
    }
    addOperationInFlight.current = true;
    setBusy(true);
    const kindLabel = cardKindMessage(kind);
    const actionLabel = importActionMessage(kind, options);
    let pdfErrorOptions = null;
    try {
      const operation = await runVisibleOperation({
        initialStatus: {
          text: message("add_step_reading"),
          detail: message("add_step_reading_detail"),
          kind: "",
        },
        onStatus: setStatus,
        run: async (report) => {
          const requestedWritingMode = String(options.writingMode || "selection");
          const pdfSettings = kind === "pdf"
            ? pdfExportSettingsForCapture(await loadPdfExportSettings(), {openedPage: options.openedPage === true})
            : null;
          pdfErrorOptions = pdfSettings;
          const context = await readCurrentPageContext(pageContextOptionsForImport(kind, {
            writingMode: requestedWritingMode,
            pageContentScope,
            documentFormat,
            pdfOptions: pdfSettings,
          }));
          const currentTab = context.tab;
          const currentSnapshot = context.snapshot;
          const currentPageUrl = context.pageUrl;
          const currentPageTitle = context.pageTitle;
          const currentSelectionText = context.selectionText;

          if (!currentTab) {
            throw importValidationError(message("no_active_tab"));
          }
          if (!isHttpUrl(currentPageUrl)) {
            throw importValidationError(message("only_http_pages"));
          }
          if (websiteOrigin(currentPageUrl) !== tagOrigin) {
            throw importValidationError(message("website_tags_page_changed"));
          }
          await websiteTagController.current?.flush();
          if (kind === "video" && !isSupportedVideoUrl(currentPageUrl)) {
            throw importValidationError(message("open_video_page"));
          }

          const payload = {
            kind,
            url: currentPageUrl,
            title: title.trim() || currentPageTitle || currentPageUrl,
            deckName,
            priority,
            tags: parseTags(tagsText),
            selectedText: currentSelectionText,
          };
          report({
            text: message("add_step_preparing", { kind: kindLabel }),
            detail: message("add_step_destination_detail", {
              deck: deckName,
              count: payload.tags.length,
              priority: formatPriority(priority),
            }),
            kind: "",
          });

          let currentLinkedCard = linkedCard;
          try {
            const linked = await getLinkedCardContextForTab(currentTab.id, currentPageUrl);
            currentLinkedCard = linked?.linked && Number(linked.cardId) > 0
              ? { linked: true, cardId: Number(linked.cardId) || 0 }
              : { linked: false, cardId: 0 };
            setLinkedCard(currentLinkedCard);
          } catch (_error) {
            currentLinkedCard = linkedCard;
          }
          if (currentLinkedCard?.linked && Number(currentLinkedCard.cardId) > 0) {
            payload.parentCardId = Math.max(0, Math.floor(Number(currentLinkedCard.cardId) || 0));
          }
          if (kind === "pdf") {
            if (options.openedPage === true && !String(currentSnapshot?.html || "").trim()) {
              throw importValidationError(message("web_content_failed"));
            }
            Object.assign(payload, pdfExportPayload(pdfSettings, {openedPage: options.openedPage === true}));
            if (currentSnapshot?.html) payload.html = String(currentSnapshot.html);
          }
          if (kind === "writing") {
            const writingMode = requestedWritingMode;
            const shouldAutoTitle = shouldAutoGenerateWritingTitle(title, currentPageTitle, currentPageUrl);
            if (shouldAutoTitle) {
              payload.title = buildAutomaticWritingTitle(
                currentPageTitle,
                currentPageUrl,
                writingMode,
                currentSelectionText
              );
            }
            payload.writingMode = writingMode;
            payload.preferredFilename = buildPreferredWritingFilename(
              shouldAutoTitle ? currentPageTitle : payload.title,
              currentPageUrl
            );
            if (writingMode === "selection" && !currentSelectionText) {
              throw importValidationError(message("select_page_text"));
            }
            if (writingMode === "webpage_markdown") {
              payload.pageContentScope = String(pageContentScope || "main");
              if (!currentSnapshot?.html) {
                throw importValidationError(message("web_content_failed"));
              }
              payload.html = String(currentSnapshot.html);
            }
          }
          if (kind === "document") {
            if (!currentSnapshot?.html) throw importValidationError(message("web_content_failed"));
            payload.html = String(currentSnapshot.html);
            payload.pageContentScope = documentFormat === "html" ? "full" : String(pageContentScope || "main");
            payload.documentFormat = documentFormat;
          }
          if (kind === "pdf" && options.openedPage !== true) {
            const pdfPayload = await getPdfPayloadForUrl(currentPageUrl);
            if (pdfPayload) {
              payload.pdfBase64 = pdfPayload.pdfBase64;
              payload.pdfFilename = pdfPayload.pdfFilename;
            }
          }
          if (kind === "webpage") {
            const timing = await resolveWebpageMediaTiming(currentTab, currentPageUrl);
            if (!timing.ok) {
              throw importValidationError(timing.error || message("web_time_invalid"));
            }
            if (Number(timing.seconds) > 0) {
              payload.mediaSeconds = Number(timing.seconds);
              payload.mediaUrl = String(timing.media?.mediaUrl || "").trim();
              payload.mediaTitle = String(
                timing.media?.mediaTitle || timing.media?.pageTitle || currentPageTitle || ""
              ).trim();
            }
          }

          report({
            text: kind === "writing" && payload.writingMode === "webpage_markdown"
              ? message("adding_writing")
              : message("add_step_sending", { kind: kindLabel }),
            detail: message("add_step_sending_detail"),
            kind: "",
          });
          const result = await importIntoIncremento(payload);
          if (kind === "webpage" && currentTab?.id && Number(result?.cardId) > 0) {
            try {
              await registerWebCardTrackingForTab(currentTab.id, Number(result.cardId), currentPageUrl);
              setLinkedCard({ linked: true, cardId: Number(result.cardId) });
              if (Number(payload.mediaSeconds) > 0) {
                await updateBrowserMediaRefBadgeForTab(currentTab.id, {
                  ok: true,
                  hasReference: true,
                  cardId: Number(result.cardId),
                  pageUrl: currentPageUrl,
                  mediaUrl: String(payload.mediaUrl || ""),
                  mediaTitle: String(payload.mediaTitle || ""),
                  seconds: Number(payload.mediaSeconds),
                  timeText: formatMediaTime(payload.mediaSeconds),
                });
              }
            } catch (_error) {
              // Card creation succeeded; tracking can still start when the page is opened from Anki.
            }
          }
          report({
            text: message("added_card", { kind: cardKindMessage(result.kind), title: result.title }),
            detail: kind === "document" && Number(result.omittedImages) > 0
              ? message("offline_images_omitted", {count: Number(result.omittedImages)})
              : message("add_success_detail", {
              deck: deckName,
              count: payload.tags.length,
              priority: formatPriority(priority),
            }),
            kind: "success",
          });
          return result;
        },
        failureStatus: (error, lastStatus) => {
          const reason = error?.statusText || formatBridgeError(error, t("add_content_failed"));
          return {
            text: reason,
            detail: message("add_failed_detail", { stage: lastStatus?.text || kindLabel }),
            kind: "error",
            errorDetails: {
              action: actionLabel,
              stage: lastStatus?.text || kindLabel,
              reason,
              code: normalizeErrorCode(error?.code),
              serverMessage: error?.serverMessage,
              httpStatus: error?.httpStatus,
              backendStage: error?.backendStage,
              pdfOptions: pdfErrorOptions,
              contentScope: ["main", "full"].includes(error?.details?.scope)
                ? error.details.scope
                : "",
              actualChars: safePositiveInteger(error?.details?.actual),
              maxChars: safePositiveInteger(error?.details?.count),
            },
          };
        },
      });
      outcomeFlashController.current?.trigger(operation.ok ? "success" : "error");
    } finally {
      addOperationInFlight.current = false;
      setBusy(false);
    }
  }

  async function handleCopyVideoTime() {
    setBusy(true);
    setStatus({ text: message("copying_video_time"), kind: "" });
    try {
      const response = await copyLatestVideoTime();
      if (response?.ok) {
        setStatus({ text: message("copied_video_time"), kind: "success" });
      } else {
        setStatus({ text: message("no_stored_video_time"), kind: "error" });
      }
    } catch (error) {
      setStatus({ text: error?.message || t("copy_video_time_failed"), kind: "error" });
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveManualTime() {
    setBusy(true);
    setStatus({ text: message("saving_browser_time"), kind: "" });
    try {
      const tab = await getActiveTab();
      if (!tab?.id) {
        setStatus({ text: message("no_active_tab"), kind: "error" });
        return;
      }

      const { linked, media } = await refreshManualTimeContext(tab);
      if (!linked?.linked || Number(linked.cardId) <= 0) {
        setStatus({
          text: message("tab_not_linked"),
          kind: "error",
        });
        return;
      }

      const rawManualTime = String(manualTime || "").trim();
      const parsedManualTime = rawManualTime ? parseManualTimeInput(rawManualTime) : null;
      if (rawManualTime && parsedManualTime === null) {
        setStatus({
          text: message("manual_time_invalid"),
          kind: "error",
        });
        return;
      }

      const detectedSeconds = media?.hasDetectedTime ? Number(media.seconds) : null;
      const seconds = parsedManualTime ?? detectedSeconds;
      if (seconds === null || !Number.isFinite(Number(seconds)) || Number(seconds) < 0) {
        setStatus({
          text: message("no_detected_time"),
          kind: "error",
        });
        return;
      }

      const pageUrlForSave = String(media?.pageUrl || getTabUrl(tab) || "").trim();
      if (!isHttpUrl(pageUrlForSave)) {
        setStatus({
          text: message("only_http_time"),
          kind: "error",
        });
        return;
      }

      const saved = await saveBrowserMediaRef({
        cardId: Number(linked.cardId),
        pageUrl: pageUrlForSave,
        mediaUrl: String(media?.mediaUrl || "").trim(),
        mediaTitle: String(media?.mediaTitle || media?.pageTitle || tab.title || "").trim(),
        seconds: Number(seconds),
      });
      await updateBrowserMediaRefBadgeForTab(tab.id, saved);
      setManualTime("");
      setStatus({
        text: message("saved_time_card", { time: saved.timeText || formatMediaTime(saved.seconds), count: saved.cardId }),
        kind: "success",
      });
    } catch (error) {
      setStatus({
        text: formatBridgeError(error, t("save_browser_time_failed")),
        kind: "error",
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleOpenBookmarks() {
    try {
      await openBookmarksPage();
      window.close();
    } catch (error) {
      setStatus({
        text: error?.message || t("open_bookmarks_failed"),
        kind: "error",
      });
    }
  }

  async function handleOpenShortcutsPage() {
    try {
      await openExtensionShortcutsPage();
    } catch (error) {
      setStatus({
        text: error?.message || t("open_shortcuts_failed"),
        kind: "error",
      });
    }
  }

  async function handleTriggerBrowserCapture(mode) {
    if (!activeTab?.id) {
      setStatus({
        text: message("no_active_tab"),
        kind: "error",
      });
      return;
    }
    setBusy(true);
    setStatus({
      text: mode === "snapshot" ? message("starting_snapshot") : message("starting_text_capture"),
      kind: "",
    });
    try {
      await websiteTagController.current?.flush();
      const response = await triggerBrowserCaptureForTab(activeTab.id, mode);
      if (response?.ok) {
        setStatus({
          text: mode === "snapshot" ? message("snapshot_opened") : message("text_capture_opened"),
          kind: "success",
        });
        window.close();
        return;
      }
      setStatus({
        text: response?.error || (mode === "snapshot"
          ? message("snapshot_not_started")
          : message("text_capture_not_started")),
        kind: "error",
      });
    } catch (error) {
      setStatus({
        text: error?.message || t("trigger_capture_failed"),
        kind: "error",
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveLinkSettings() {
    setBusy(true);
    setStatus({ text: message("saving_link_settings"), kind: "" });
    try {
      const normalized = normalizeLinkSaveSettings({
        ...linkSaveSettings,
        contextMenuDeckName,
      });
      await setLocalExtensionSetting(LINK_SAVE_SETTINGS_KEY, normalized);
      setLinkSaveSettings(normalized);
      setStatus({ text: message("saved_link_settings"), kind: "success" });
    } catch (error) {
      setStatus({
        text: error?.message || t("save_link_settings_failed"),
        kind: "error",
      });
    } finally {
      setBusy(false);
    }
  }

  async function handlePersistentSiteAccess() {
    setBusy(true);
    setStatus({
      text: persistentSiteAccess
        ? message("disabling_site_access")
        : message("requesting_site_access"),
      kind: "",
    });
    try {
      if (persistentSiteAccess) {
        await removePersistentSiteAccess();
        const stillEnabled = await hasPersistentSiteAccess();
        setPersistentSiteAccess(stillEnabled);
        setStatus({
          text: stillEnabled
            ? message("site_access_still_enabled")
            : message("site_access_disabled"),
          kind: stillEnabled ? "error" : "success",
        });
        return;
      }

      const granted = await requestPersistentSiteAccess();
      setPersistentSiteAccess(granted);
      setStatus({
        text: granted
          ? message("site_access_enabled")
          : message("site_access_not_granted"),
        kind: granted ? "success" : "error",
      });
    } catch (error) {
      setPersistentSiteAccess(await hasPersistentSiteAccess().catch(() => false));
      setStatus({
        text: error?.message || t("site_access_change_failed"),
        kind: "error",
      });
    } finally {
      setBusy(false);
    }
  }

  const shortcutFor = name => commandShortcuts.find(command => command.name === name)?.shortcut || undefined;
  const selectionShortcut = shortcutFor("browser-capture-selection");
  const snapshotShortcut = shortcutFor("browser-capture-snapshot");
  const pdfCaptureShortcut = shortcutFor("capture-opened-page-as-pdf");

  function localizedErrorReport(details) {
    return buildImportErrorReport(details, chrome.runtime.getManifest?.().version || "");
  }

  async function handleCopyErrorDetails() {
    const report = localizedErrorReport(status.errorDetails);
    try {
      await copyErrorReport(report);
      setStatus((current) => current.errorDetails
        ? { ...current, copyNotice: message("error_details_copied") }
        : current);
    } catch (_error) {
      setStatus((current) => current.errorDetails
        ? { ...current, copyNotice: message("error_details_copy_failed") }
        : current);
    }
  }

  const copyableErrorReport = localizedErrorReport(status.errorDetails);

  return (
    <main className="popup">
      {outcomeFlash.kind ? (
        <div
          key={outcomeFlash.revision}
          className={`outcome-flash is-${outcomeFlash.kind}`}
          aria-hidden="true"
        />
      ) : null}
      <nav className="popup-navigation">
        <button className="ghost-btn" type="button" disabled={languageBusy || busy} onClick={settingsOpen ? () => setSettingsOpen(false) : () => void openSettings()}>
          {settingsOpen ? t("language_cancel") : t("settings")}
        </button>
      </nav>
      <div hidden={settingsOpen}>
      <section className="panel">
        <div className="eyebrow">{t("current_page")}</div>
        <h1>{t("send_to_incremento")}</h1>
        <p className="muted" id="page-url">{pageUrl || t("no_supported_page")}</p>
        <label className="field">
          <span>{t("title")}</span>
          <input
            id="title-input"
            type="text"
            spellCheck="false"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
          />
        </label>
        <label className="field">
          <span>{t("deck")}</span>
          <select
            id="deck-select"
            value={deckName}
            disabled={busy}
            onChange={(event) => setDeckName(event.target.value)}
          >
            {deckNames.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>
        {deckLoadError ? (
          <p className="field-hint is-error">{formatBridgeError(deckLoadError, t("deck_load_failed"))}</p>
        ) : null}
        <div className="field">
          <label htmlFor="tags-input">{t("tags")}</label>
          <TagAutocompleteInput
            id="tags-input"
            value={tagsText}
            availableTags={tagNames}
            disabled={busy}
            onChange={value => websiteTagController.current?.changeTags(value)}
          />
          <p className="field-hint">{t("tag_hint")}</p>
          {hasSupportedPage ? <WebsiteTagControls state={websiteTags} busy={operationBusy}
            onToggle={value => websiteTagController.current?.setEnabled(value)}
            onRetry={() => websiteTagController.current?.retry()} /> : null}
        </div>
        <label className="field">
          <span>{t("priority")}</span>
          <div className="priority-controls">
            <div className="priority-slider-wrap">
              <input
                className="priority-slider"
                type="range"
                min="0"
                max={String(PRIORITY_SLIDER_MAX)}
                step="1"
                value={String(priorityToSliderValue(priority))}
                disabled={busy}
                onChange={(event) => handlePrioritySlider(event.target.value)}
              />
              <div className="priority-scale">
                <span>0</span>
                <span>100</span>
              </div>
            </div>
            <input
              className="priority-number"
              type="text"
              inputMode="decimal"
              pattern="^\\d{1,3}(\\.\\d{0,4})?$"
              value={priorityText}
              placeholder="50.0000"
              spellCheck="false"
              disabled={busy}
              onChange={(event) => handlePriorityText(event.target.value)}
              onBlur={commitPriorityText}
            />
          </div>
        </label>
        <p className="note" id="selection-note">{writingNote}</p>
        <label className="field">
          <span>{t("offline_save_as")}</span>
          <select id="document-format" value={documentFormat} disabled={busy}
            onChange={event => setDocumentFormat(event.target.value)}>
            <option value="html">{t("offline_html_snapshot")}</option>
            <option value="markdown">{t("offline_reading_copy")}</option>
          </select>
        </label>
        <p className="note">{t("offline_snapshot_help")}</p>
        <label className="field">
          <span>{t("markdown_scope")}</span>
          <select
            id="writing-scope"
            value={pageContentScope}
            onChange={(event) => setPageContentScope(event.target.value)}
          >
            <option value="main">{t("main_content")}</option>
            <option value="full">{t("entire_page")}</option>
          </select>
        </label>
        <div className="actions">
          <button
            className="kind-btn"
            data-kind="document"
            data-hover-description={t("hover_help_offline_document")}
            data-hover-shortcut={shortcutFor("save-offline-document")}
            disabled={busy || !hasSupportedPage}
            onClick={() => void handleAdd("document")}
          >
            {t("save_offline_document")}
          </button>
          <button
            className="kind-btn"
            data-kind="pdf"
            data-hover-description={t("command_add_pdf")}
            data-hover-shortcut={shortcutFor("add-current-page-as-pdf")}
            disabled={busy || !hasSupportedPage}
            onClick={() => void handleAdd("pdf")}
          >
            {t("add_as_pdf")}
          </button>
          <PdfCaptureButton busy={busy} hasSupportedPage={hasSupportedPage} shortcut={pdfCaptureShortcut} onAdd={handleAdd} />
          <button
            className="kind-btn"
            data-kind="video"
            data-hover-description={t("command_add_video")}
            data-hover-shortcut={shortcutFor("add-current-page-as-video")}
            disabled={busy || !hasSupportedPage || !onVideoPage}
            onClick={() => void handleAdd("video")}
          >
            {t("add_as_video")}
          </button>
          <button
            className="kind-btn"
            data-kind="webpage"
            data-hover-description={t("command_add_webpage")}
            data-hover-shortcut={shortcutFor("add-current-page-as-webpage")}
            disabled={busy || !hasSupportedPage}
            onClick={() => void handleAdd("webpage")}
          >
            {t("add_as_webpage")}
          </button>
          <button
            className="kind-btn"
            data-kind="writing"
            data-hover-description={t("command_add_selection")}
            data-hover-shortcut={shortcutFor("add-selection-to-markdown")}
            disabled={busy || !hasSupportedPage}
            onClick={() => void handleAdd("writing", { writingMode: "selection" })}
          >
            {t("add_selection_markdown")}
          </button>
          <button
            className="kind-btn"
            data-kind="writing-page"
            data-hover-description={t("command_add_page_markdown")}
            data-hover-shortcut={shortcutFor("add-page-to-markdown")}
            disabled={busy || !hasSupportedPage}
            onClick={() => void handleAdd("writing", { writingMode: "webpage_markdown" })}
          >
            {t("add_page_markdown")}
          </button>
        </div>
        <div className={`status${status.kind ? ` is-${status.kind}` : ""}`} id="status">
          <div role="status" aria-live="polite" aria-atomic="true">
            <span className="status-main">{displayMessage(status.text)}</span>
            {status.detail ? <span className="status-detail">{displayMessage(status.detail)}</span> : null}
          </div>
          {status.errorDetails ? (
            <section className="error-diagnostics" aria-label={t("error_details_title")}>
              <strong>{t("error_details_title")}</strong>
              <pre>{copyableErrorReport}</pre>
              <button
                className="copy-error-btn"
                type="button"
                onClick={() => void handleCopyErrorDetails()}
              >
                {t("copy_error_details")}
              </button>
              {status.copyNotice ? (
                <span className="copy-error-notice" role="status">
                  {displayMessage(status.copyNotice)}
                </span>
              ) : null}
            </section>
          ) : null}
        </div>
      </section>

      <section className="panel panel-secondary">
        <div className="eyebrow">{t("automatic_site_access")}</div>
        <p className="note">
          {t("automatic_site_access_note")}
        </p>
        <button
          className="ghost-btn"
          type="button"
          disabled={busy}
          onClick={() => void handlePersistentSiteAccess()}
        >
          {persistentSiteAccess
            ? t("disable_auto_site_access")
            : t("enable_auto_site_access")}
        </button>
      </section>

      <section className="panel panel-secondary">
        <div className="eyebrow">{t("quick_link_save")}</div>
        <p className="note">
          {t("quick_link_save_note")}
        </p>
        <label className="toggle-row">
          <input
            type="checkbox"
            checked={linkSaveSettings.modifierClickEnabled}
            onChange={(event) => setLinkSaveSettings((current) => ({
              ...current,
              modifierClickEnabled: event.target.checked,
            }))}
          />
          <span>{t("enable_modifier_save")}</span>
        </label>
        <label className="field">
          <span>{t("modifier_key")}</span>
          <select
            value={linkSaveSettings.modifierKey}
            onChange={(event) => setLinkSaveSettings((current) => ({
              ...current,
              modifierKey: event.target.value,
            }))}
          >
            {MODIFIER_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
        <label className="toggle-row">
          <input
            type="checkbox"
            checked={linkSaveSettings.navigateAfterSave}
            onChange={(event) => setLinkSaveSettings((current) => ({
              ...current,
              navigateAfterSave: event.target.checked,
            }))}
          />
          <span>{t("continue_following_link")}</span>
        </label>
        <label className="toggle-row">
          <input
            type="checkbox"
            checked={linkSaveSettings.contextMenuEnabled}
            onChange={(event) => setLinkSaveSettings((current) => ({
              ...current,
              contextMenuEnabled: event.target.checked,
            }))}
          />
          <span>{t("enable_context_link")}</span>
        </label>
        <label className="field">
          <span>{t("context_link_deck")}</span>
          <select
            value={contextMenuDeckName}
            disabled={busy}
            onChange={(event) => setLinkSaveSettings((current) => ({
              ...current,
              contextMenuDeckName: event.target.value,
            }))}
          >
            {deckNames.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <button
          className="ghost-btn"
          type="button"
          disabled={busy}
          onClick={() => void handleSaveLinkSettings()}
        >
          {t("save_quick_link_settings")}
        </button>
      </section>

      <section className="panel panel-secondary">
        <button
          className="ghost-btn"
          id="open-bookmarks"
          disabled={busy}
          onClick={() => void handleOpenBookmarks()}
        >
          {t("download_bookmarks")}
        </button>
      </section>

      <section className="panel panel-secondary">
        <div className="actions">
          <button
            className="kind-btn"
            type="button"
            disabled={busy || !hasSupportedPage}
            data-hover-description={t("hover_help_text_capture")}
            data-hover-shortcut={selectionShortcut || undefined}
            onClick={() => void handleTriggerBrowserCapture("selection")}
          >
            {t("trigger_text_capture")}
          </button>
          <button
            className="kind-btn"
            type="button"
            disabled={busy || !hasSupportedPage}
            data-hover-description={t("hover_help_snapshot_capture")}
            data-hover-shortcut={snapshotShortcut || undefined}
            onClick={() => void handleTriggerBrowserCapture("snapshot")}
          >
            {t("trigger_snapshot_capture")}
          </button>
        </div>
      </section>

      <section className="panel panel-secondary">
        <div className="shortcut-status">
          <div>
            <strong>{t("text_capture")}</strong>
            <span>{selectionShortcut || t("not_assigned_chrome")}</span>
          </div>
          <div>
            <strong>{t("snapshot_capture")}</strong>
            <span>{snapshotShortcut || t("not_assigned_chrome")}</span>
          </div>
          <div>
            <strong>{t("capture_opened_page_pdf")}</strong>
            <span>{pdfCaptureShortcut || t("not_assigned_chrome")}</span>
          </div>
        </div>
        <p className="note">{t("snapshot_shortcut_scope")}</p>
        <button
          className="ghost-btn"
          type="button"
          onClick={() => void handleOpenShortcutsPage()}
        >
          {t("open_shortcut_settings")}
        </button>
      </section>

      <section className="panel panel-secondary">
        <div className="eyebrow">{t("linked_card")}</div>
        <p className="note">
          {linkedCard.linked && linkedCard.cardId > 0
            ? t("linked_card_status", { count: linkedCard.cardId })
            : t("not_linked_card_status")}
        </p>
        <p className="note">
          {detectedTimeText
            ? t("detected_video_time", { time: detectedTimeText })
            : t("no_video_time_page")}
        </p>
        <label className="field">
          <span>{t("manual_time")}</span>
          <input
            id="manual-time-input"
            type="text"
            spellCheck="false"
            placeholder={t("manual_time_placeholder")}
            value={manualTime}
            onChange={(event) => setManualTime(event.target.value)}
          />
        </label>
        <button
          className="kind-btn"
          type="button"
          disabled={busy || !activeTab || !hasSupportedPage}
          onClick={() => void handleSaveManualTime()}
        >
          {t("save_manual_time")}
        </button>
      </section>

      <section className="panel panel-secondary">
        <button
          className="ghost-btn"
          id="copy-video-time"
          data-hover-description={t("command_copy_video_time")}
          data-hover-shortcut={shortcutFor("copy-last-video-time")}
          disabled={busy}
          onClick={() => void handleCopyVideoTime()}
        >
          {t("copy_last_video_time")}
        </button>
      </section>
      </div>
      {settingsOpen ? (
        <LanguageSettingsPanel
          languageDraft={languageDraft} pendingPacks={languagePacksDraft}
          busy={languageBusy} error={languageError} preview={languagePackPreview}
          fileInputRef={languageFileInput} onSelect={setLanguageDraft}
          onExportTemplate={() => void exportLanguageFile(true)}
          onExportSelected={() => void exportLanguageFile()}
          onImport={event => void importLanguageFile(event)}
          onSave={() => void saveSettings()}
          onCancel={() => setSettingsOpen(false)}
        >
          <PdfExportSettingsPanel settings={pdfExportDraft} busy={languageBusy} onChange={setPdfExportDraft} />
          <label className="toggle-row">
            <input type="checkbox" checked={buttonHoverHelpDraft} disabled={languageBusy}
              onChange={event => setButtonHoverHelpDraft(event.target.checked)} />
            {t("hover_help_setting")}
          </label>
        </LanguageSettingsPanel>
      ) : null}
    </main>
  );
}
