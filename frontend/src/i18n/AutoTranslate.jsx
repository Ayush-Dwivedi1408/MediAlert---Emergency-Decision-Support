import { useEffect } from "react";
import { useStore } from "../store";
import { setAutoLang } from "./autoTranslate";

// Mount once (see main.jsx). Renders nothing; it only tells the translator
// which language the store is currently in.
export default function AutoTranslate() {
  const lang = useStore((s) => s.lang ?? s.language ?? s.locale ?? "en");
  useEffect(() => {
    setAutoLang(lang);
  }, [lang]);
  return null;
}
