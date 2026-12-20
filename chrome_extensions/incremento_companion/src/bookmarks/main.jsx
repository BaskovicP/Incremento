import React from "react";
import { createRoot } from "react-dom/client";
import { BookmarksApp } from "./App.jsx";
import { initializeLanguage, localizeDocument, subscribeLanguage, watchLanguageStorage } from "../shared/i18n.js";
import { installCompanionButtonHoverHelp } from "../shared/buttonHoverHelp.js";

watchLanguageStorage();
subscribeLanguage(() => localizeDocument("bookmarks_title"));
void initializeLanguage().then(() => {
  localizeDocument("bookmarks_title");
  const rootElement = document.getElementById("root");
  installCompanionButtonHoverHelp(rootElement);
  createRoot(rootElement).render(
    <React.StrictMode>
      <BookmarksApp />
    </React.StrictMode>
  );
});
