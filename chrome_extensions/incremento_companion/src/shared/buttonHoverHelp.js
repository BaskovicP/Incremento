import { installButtonHoverHelp } from "../../../../frontend/src/buttonHoverHelp.mjs";
import { getLocalExtensionSetting } from "./chromeApi.js";
import { extensionApi as chrome } from "./extensionApi.js";
import { t } from "./i18n.js";

export const BUTTON_HOVER_HELP_KEY = "buttonHoverHelp";
let enabled = true;
let observing = false;

export async function loadButtonHoverHelp() {
  return (await getLocalExtensionSetting(BUTTON_HOVER_HELP_KEY, true)) !== false;
}

function watchHoverHelpPreference() {
  if (observing) return;
  observing = true;
  let preferenceChanged = false;
  chrome.storage?.onChanged?.addListener((changes, area) => {
    if (area === "local" && changes[BUTTON_HOVER_HELP_KEY]) {
      preferenceChanged = true;
      enabled = changes[BUTTON_HOVER_HELP_KEY].newValue !== false;
    }
  });
  void loadButtonHoverHelp().then(saved => {
    if (!preferenceChanged) enabled = saved;
  }).catch(() => {});
}

export function installCompanionButtonHoverHelp(root) {
  watchHoverHelpPreference();
  installButtonHoverHelp(root, {
    enabled: () => enabled,
    formatShortcut: (description, shortcut) => t("hover_help_shortcut", { description, shortcut }),
  });
}
