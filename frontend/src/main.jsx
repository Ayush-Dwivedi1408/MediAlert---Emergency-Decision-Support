import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import AutoTranslate from "./i18n/AutoTranslate.jsx";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
    <AutoTranslate />
  </StrictMode>
);
