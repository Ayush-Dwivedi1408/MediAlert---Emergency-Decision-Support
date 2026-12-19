// Runtime translator for the patient side of MediAlert.
//
// Hindi mode: every English text node / placeholder / title / aria-label on the
// page is looked up in hiDictionary.js and swapped for Hindi. English mode puts
// the original text back. Admin routes (/admin/...) are never translated.
//
// No page file needs to change: React keeps owning the DOM, we only change the
// `nodeValue` of text nodes (and a few attributes) and remember the original.
//
// Dev helper: anything on screen that is NOT in the dictionary is collected.
// In the browser console run:   copy(JSON.stringify(__i18nMissing(), null, 1))

import HI_DICT from "./hiDictionary.js";

/* ------------------------------------------------------------------ */
/* Normalising: leading/trailing emoji + arrows are kept out of the     */
/* lookup key and re-attached afterwards, so "⚠️ Needs Attention" and    */
/* "Needs Attention" share one entry.                                   */
/* ------------------------------------------------------------------ */
const BASE =
  "\\p{Extended_Pictographic}\\u{1F1E6}-\\u{1F1FF}\\uFE0E\\uFE0F\\u200D\\u20E3" +
  "\\u2190-\\u21FF\\u2713\\u2714\\u2717\\u2715\\u2022\\u25B2\\u25BC\\u25B6\\u25C0\\u00A0";
const PRE_RE = new RegExp(`^[${BASE}+\\s]+`, "u");
const SUF_RE = new RegExp(`[${BASE}\\s]+$`, "u");
const HAS_LETTER = /\p{L}/u;

function split(raw) {
  const pm = raw.match(PRE_RE);
  const pre = pm ? pm[0] : "";
  let rest = raw.slice(pre.length);
  const sm = rest.match(SUF_RE);
  const suf = sm ? sm[0] : "";
  rest = rest.slice(0, rest.length - suf.length);
  return { pre, core: rest.replace(/\s+/g, " "), suf };
}

/* ------------------------------------------------------------------ */
/* Dictionary                                                          */
/* ------------------------------------------------------------------ */
const EXACT = new Map();
const LOWER = new Map();
const TEMPLATES = [];

const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

for (const [k, v] of Object.entries(HI_DICT)) {
  const key = split(k).core;
  const val = split(v).core;
  if (!key || !val) continue;
  if (/\{\d+\}/.test(key)) {
    const parts = key.split(/\{\d+\}/);
    const src = "^" + parts.map(escapeRe).join("(.*?)") + "$";
    TEMPLATES.push({
      re: new RegExp(src, "i"),
      val,
      weight: parts.join("").length,
    });
  } else {
    EXACT.set(key, val);
    LOWER.set(key.toLowerCase(), val);
  }
}
TEMPLATES.sort((a, b) => b.weight - a.weight);

// Items that must stay as they are (language switch button label etc.)
const NEVER = new Set(["English", "हिंदी"]);

/* ------------------------------------------------------------------ */
/* Dates:  "18 Dec 2026 at 1:26 PM"  ->  "18 दिसंबर 2026 को 1:26 PM"    */
/* ------------------------------------------------------------------ */
const MONTHS = {
  jan: "जनवरी", feb: "फ़रवरी", mar: "मार्च", apr: "अप्रैल", may: "मई", jun: "जून",
  jul: "जुलाई", aug: "अगस्त", sep: "सितंबर", oct: "अक्तूबर", nov: "नवंबर", dec: "दिसंबर",
};
const DATE_RE =
  /\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* (\d{4})\b/g;

function dateLocalize(core) {
  if (!DATE_RE.test(core)) return null;
  DATE_RE.lastIndex = 0;
  return core
    .replace(DATE_RE, (_, d, m, y) => `${d} ${MONTHS[m.toLowerCase()]} ${y}`)
    .replace(/ at (\d{1,2}:\d{2})/g, " को $1");
}

/* ------------------------------------------------------------------ */
/* Lookup                                                              */
/* ------------------------------------------------------------------ */
const cache = new Map();

function lookup(core, depth = 0) {
  let v = EXACT.get(core);
  if (v != null) return v;
  v = LOWER.get(core.toLowerCase());
  if (v != null) return v;

  for (const t of TEMPLATES) {
    const m = core.match(t.re);
    if (m) {
      return t.val.replace(/\{(\d+)\}/g, (_, i) => {
        const g = m[Number(i) + 1];
        if (g == null) return "";
        const tr = HAS_LETTER.test(g) ? lookup(g, 1) : null;
        return tr == null ? g : tr;
      });
    }
  }

  v = dateLocalize(core);
  if (v != null) return v;

  return depth > 0 ? null : splitTranslate(core);
}

// "Day 3 — Symptoms persist without improvement -- recheck in 3 days":
// translate the pieces we know, leave the rest.
function trWithWs(part) {
  const m = part.match(/^([\s\-—–]*)([\s\S]*?)([\s\-—–]*)$/);
  const core = m[2].replace(/\s+/g, " ");
  if (!core || !HAS_LETTER.test(core)) return [part, false];
  const r = lookup(core, 1);
  return r == null ? [part, false] : [m[1] + r + m[3], true];
}

function mapParts(parts, skipOdd) {
  let any = false;
  const out = parts.map((p, i) => {
    if (skipOdd && i % 2 === 1) return p;
    const [s, ok] = trWithWs(p);
    if (ok) any = true;
    return s;
  });
  return any ? out.join("") : null;
}

function splitTranslate(core) {
  const sentences = core.match(/[^.!?]+(?:[.!?]+|$)\s*/g);
  if (sentences && sentences.length > 1) {
    const r = mapParts(sentences, false);
    if (r) return r;
  }
  const dashed = core.split(/(\s+(?:—|–|--|-)\s+)/);
  if (dashed.length > 1) {
    const r = mapParts(dashed, true);
    if (r) return r;
  }
  return null;
}

/* ------------------------------------------------------------------ */
/* Missing-string collector (dev helper)                               */
/* ------------------------------------------------------------------ */
const missing = new Map();

function noteMissing(core) {
  if (core.length < 3 || core.length > 220) return;
  if (NEVER.has(core)) return;
  if (!HAS_LETTER.test(core)) return;
  if (core.includes("@") || /^PAT-/i.test(core) || /^[\d\s+\-().:/]+$/.test(core)) return;
  missing.set(core, (missing.get(core) || 0) + 1);
}

/** Returns the on-screen strings that had no Hindi entry, most frequent first. */
export function getMissing() {
  return [...missing.entries()].sort((a, b) => b[1] - a[1]).map(([t]) => t);
}

/* ------------------------------------------------------------------ */
/* String translation (pure)                                           */
/* ------------------------------------------------------------------ */
export function translateString(raw) {
  if (!raw || !HAS_LETTER.test(raw)) return null;
  const { pre, core, suf } = split(raw);
  if (!core || !HAS_LETTER.test(core) || NEVER.has(core)) return null;

  let hi;
  if (cache.has(core)) {
    hi = cache.get(core);
  } else {
    hi = lookup(core);
    if (cache.size > 6000) cache.clear();
    cache.set(core, hi);
  }
  if (hi == null) {
    noteMissing(core);
    return null;
  }
  return pre + hi + suf;
}

/* ------------------------------------------------------------------ */
/* DOM                                                                 */
/* ------------------------------------------------------------------ */
const ATTRS = ["placeholder", "title", "aria-label", "alt"];
const ATTR_SELECTOR = ATTRS.map((a) => `[${a}]`).join(",");
const EXCLUDE = 'script,style,noscript,textarea,code,pre,[translate="no"],.notranslate';

const textRec = new WeakMap(); // Text -> { en, hi }
const attrRec = new WeakMap(); // Element -> Map(attr -> { en, hi })

function excluded(el) {
  return !!(el && el.closest && el.closest(EXCLUDE));
}

function translateTextNode(node) {
  if (!node || node.nodeType !== 3) return;
  const raw = node.nodeValue;
  const rec = textRec.get(node);
  if (rec && raw === rec.hi) return; // our own write
  if (excluded(node.parentElement)) return;
  const out = translateString(raw);
  if (out == null || out === raw) {
    textRec.delete(node);
    return;
  }
  textRec.set(node, { en: raw, hi: out });
  node.nodeValue = out;
}

function translateAttr(el, name) {
  if (!el || el.nodeType !== 1 || !ATTRS.includes(name)) return;
  const raw = el.getAttribute(name);
  if (raw == null) return;
  let recs = attrRec.get(el);
  const rec = recs && recs.get(name);
  if (rec && raw === rec.hi) return;
  if (excluded(el)) return;
  const out = translateString(raw);
  if (out == null || out === raw) {
    if (recs) recs.delete(name);
    return;
  }
  if (!recs) attrRec.set(el, (recs = new Map()));
  recs.set(name, { en: raw, hi: out });
  el.setAttribute(name, out);
}

function walk(root) {
  if (!root) return;
  if (root.nodeType === 3) return translateTextNode(root);
  if (root.nodeType !== 1) return;
  if (excluded(root)) return;

  const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
    acceptNode(n) {
      if (n.nodeType === 1 && n.matches(EXCLUDE)) return NodeFilter.FILTER_REJECT;
      return NodeFilter.FILTER_ACCEPT;
    },
  });
  let n = root;
  do {
    if (n.nodeType === 3) translateTextNode(n);
    else for (const a of ATTRS) if (n.hasAttribute(a)) translateAttr(n, a);
  } while ((n = tw.nextNode()));
}

function restoreAll(root) {
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = tw.nextNode())) {
    const rec = textRec.get(n);
    if (rec) {
      if (n.nodeValue === rec.hi) n.nodeValue = rec.en;
      textRec.delete(n);
    }
  }
  root.querySelectorAll(ATTR_SELECTOR).forEach((el) => {
    const recs = attrRec.get(el);
    if (!recs) return;
    recs.forEach((rec, name) => {
      if (el.getAttribute(name) === rec.hi) el.setAttribute(name, rec.en);
    });
    attrRec.delete(el);
  });
}

/* ------------------------------------------------------------------ */
/* Switching + observing                                               */
/* ------------------------------------------------------------------ */
let lang = "en";
let applied = false;
let observer = null;

function isAdminRoute() {
  const { pathname, hash } = window.location;
  return /^\/admin(\/|$)/.test(pathname) || /^#\/admin(\/|$)/.test(hash);
}

function shouldRun() {
  return lang === "hi" && !isAdminRoute();
}

function onMutations(records) {
  if (!shouldRun()) {
    if (applied) {
      applied = false;
      restoreAll(document.body);
    }
    return;
  }
  if (!applied) {
    applied = true;
    walk(document.body);
    return;
  }
  for (const r of records) {
    if (r.type === "characterData") translateTextNode(r.target);
    else if (r.type === "attributes") translateAttr(r.target, r.attributeName);
    else r.addedNodes.forEach(walk);
  }
}

function ensureObserver() {
  if (observer || typeof MutationObserver === "undefined") return;
  observer = new MutationObserver(onMutations);
  observer.observe(document.body, {
    childList: true,
    subtree: true,
    characterData: true,
    attributes: true,
    attributeFilter: ATTRS,
  });
}

/** Call with the current UI language ("hi" translates, anything else restores English). */
export function setAutoLang(next) {
  lang = next === "hi" ? "hi" : "en";
  ensureObserver();
  onMutations([]);
}

if (typeof window !== "undefined") {
  window.__i18nMissing = () => {
    const list = getMissing();
    console.info(`[i18n] ${list.length} strings on screen have no Hindi entry yet`);
    return list;
  };
}
