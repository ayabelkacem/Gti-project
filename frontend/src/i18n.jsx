/**
 * Lightweight i18n — no external dependencies.
 * Provides a LangContext, useTranslation() hook, and a LanguageToggle button.
 *
 * Language is persisted in localStorage under "gti_lang" ("fr" by default).
 */
import {
  createContext,
  useContext,
  useEffect,
  useState,
  useCallback,
} from "react";
import { dict } from "./translations";

const LangContext = createContext(null);
export const DEFAULT_LANG = "fr";
export const STORAGE_KEY = "gti_lang";

// Resolve a key against the dictionary for the active language, with
// graceful fallbacks so a missing key never crashes the UI.
export function resolve(dict, key, lang) {
  if (!key) return "";
  const entry = dict[key];
  if (!entry) return key;
  if (typeof entry === "string") return entry;
  return entry[lang] ?? entry.fr ?? entry.en ?? key;
}

export function LangProvider({ children, defaultLang = DEFAULT_LANG }) {
  const [lang, setLang] = useState(
    () => typeof localStorage !== "undefined" && localStorage.getItem(STORAGE_KEY) || defaultLang
  );

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, lang);
    if (typeof document !== "undefined") {
      document.documentElement.lang = lang;
    }
  }, [lang]);

  const toggleLang = useCallback(() => setLang((l) => (l === "fr" ? "en" : "fr")), []);

  const t = useCallback(
    (key, vars) => {
      let val = resolve(dict, key, lang);
      if (vars) {
        Object.keys(vars).forEach((k) => {
          val = val.replace(new RegExp(`\\{${k}\\}`, "g"), String(vars[k]));
        });
      }
      return val;
    },
    [lang]
  );

  return (
    <LangContext.Provider value={{ lang, setLang, toggleLang, t }}>
      {children}
    </LangContext.Provider>
  );
}

// Hook usable inside a LangProvider. When used outside, falls back to FR.
export function useTranslation() {
  const ctx = useContext(LangContext);
  if (ctx) return ctx;
  return {
    lang: DEFAULT_LANG,
    t: (key) => resolve(dict, key, DEFAULT_LANG),
    toggleLang: () => {},
    setLang: () => {},
  };
}

// Standalone toggle button (FR / EN).
export function LanguageToggle() {
  const { lang, toggleLang, t } = useTranslation();
  return (
    <button
      type="button"
      className="lang-toggle"
      onClick={toggleLang}
                  aria-label={t("lang.switch")}
      title={lang === "fr" ? "Passer à l'anglais" : "Switch to French"}
      style={{
        padding: "6px 10px",
        borderRadius: "8px",
        border: "1px solid var(--line)",
        background: "var(--surface)",
        color: "var(--ink)",
        fontSize: "12px",
        fontWeight: 700,
        cursor: "pointer",
        minWidth: "36px",
        height: "32px",
      }}
    >
      {lang === "fr" ? "FR" : "EN"}
    </button>
  );
}
