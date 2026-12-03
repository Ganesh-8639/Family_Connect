"""
Language switch for the whole app  -  English plus every language in locales/.

    from i18n import apply_language, language_selector
    apply_language()            # translate the page text (call once per page)
    language_selector("key")    # the language drop-down

ADD A LANGUAGE:  copy locales/hi.json to locales/<code>.json, translate the values, and
(if its script is new) add the font to SCRIPTS below + put the .woff2 files in static/fonts.
Nothing else changes: the drop-down, dropdown relationship names and the tree pick it up.
Anything not translated simply stays in English.
"""

import json
import os

import streamlit as st
from frames import html_frame

from relationships import LANGUAGES, LOCALES

FONT_BASE = "/app/static/fonts"
_FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "fonts")

# script -> (font family, unicode range)
SCRIPTS = {
    "devanagari": ("Noto Sans Devanagari", "U+0900-097F"),
    "bengali": ("Noto Sans Bengali", "U+0980-09FF"),
    "gurmukhi": ("Noto Sans Gurmukhi", "U+0A00-0A7F"),
    "gujarati": ("Noto Sans Gujarati", "U+0A80-0AFF"),
    "tamil": ("Noto Sans Tamil", "U+0B80-0BFF"),
    "telugu": ("Noto Sans Telugu", "U+0C00-0C7F"),
    "kannada": ("Noto Sans Kannada", "U+0C80-0CFF"),
    "malayalam": ("Noto Sans Malayalam", "U+0D00-0D7F"),
}


def font_stack():
    """'Noto Sans Telugu','Noto Sans Devanagari',...  for every script that has a language."""
    scripts = [SCRIPTS[d["script"]][0] for d in LOCALES.values() if d.get("script") in SCRIPTS]
    unique = list(dict.fromkeys(scripts))
    return ",".join(f"'{name}'" for name in unique)


def font_faces_css():
    """@font-face rules; each font only downloads when its script appears on the page."""
    css = []
    for script in dict.fromkeys(d.get("script") for d in LOCALES.values()):
        if script not in SCRIPTS:
            continue
        family, urange = SCRIPTS[script]
        for weight in (400, 500, 700):
            name = f"noto-sans-{script}-{script}-{weight}-normal.woff2"
            if os.path.exists(os.path.join(_FONT_DIR, name)):
                css.append(
                    f"@font-face {{ font-family:'{family}'; font-style:normal; font-weight:{weight}; "
                    f"font-display:swap; unicode-range:{urange}; src:url('{FONT_BASE}/{name}') format('woff2'); }}")
    return "\n".join(css)


def current_language():
    code = st.session_state.get("lang", "en")
    return code if code in LANGUAGES else "en"


def ui_text(lang=None):
    """{lowercase English phrase: translation} for the page-text translator."""
    lang = lang or current_language()
    return (LOCALES.get(lang) or {}).get("ui", {})


def tree_text(lang=None):
    lang = lang or current_language()
    return (LOCALES.get(lang) or {}).get("tree", {})


_PATTERNS = {
    "te": [["^Good morning, (.+)$", "శుభోదయం, $1"], ["^Good afternoon, (.+)$", "శుభ మధ్యాహ్నం, $1"],
           ["^Good evening, (.+)$", "శుభ సాయంత్రం, $1"], ["^Hi (.+)! I.m Roo", "నమస్తే $1! నేను రూ 🌳"]],
    "hi": [["^Good morning, (.+)$", "सुप्रभात, $1"], ["^Good afternoon, (.+)$", "नमस्कार, $1"],
           ["^Good evening, (.+)$", "शुभ संध्या, $1"]],
}

_SCRIPT = """
<script>
(function () {
  const LANG = %%LANG%%, TE = %%TE%%;
  const PATTERNS = %%PATTERNS%%.map(p => [new RegExp(p[0]), p[1]]);
  const doc = window.parent.document;
  if (window.parent.__fcLangObserver) { try { window.parent.__fcLangObserver.disconnect(); } catch (e) {} }
  const norm = s => s.trim().replace(/\\s+/g, ' ').toLowerCase();
  function convert(root) {
    const walker = doc.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const p = node.parentElement;
      if (!p || /^(SCRIPT|STYLE|TEXTAREA)$/.test(p.tagName)) continue;
      if (p.closest('[data-testid="stIconMaterial"], .material-symbols-rounded, [class*="material"]')) continue;
      if (node.__fcOrig === undefined) node.__fcOrig = node.nodeValue;
      const original = node.__fcOrig;
      const trimmed = original.trim();
      const lead = (trimmed.match(/^[^A-Za-z0-9\\u0900-\\u0DFF]+/) || [''])[0];
      const key = norm(trimmed.slice(lead.length));
      let translated = null;
      if (LANG !== 'en') {
        if (TE[key]) translated = lead + TE[key];
        else for (const [re, out] of PATTERNS) { if (re.test(trimmed)) { translated = trimmed.replace(re, out); break; } }
      }
      if (translated !== null) {
        const next = original.replace(trimmed, translated);
        if (node.nodeValue !== next) node.nodeValue = next;
        node.__fcTranslated = true;
      } else if (node.__fcTranslated) {
        node.nodeValue = node.__fcOrig;
        node.__fcTranslated = false;
      }
    }
    root.querySelectorAll('input[placeholder],textarea[placeholder]').forEach(el => {
      if (el.__fcPh === undefined) el.__fcPh = el.getAttribute('placeholder');
      const t = LANG !== 'en' ? TE[norm(el.__fcPh)] : null;
      el.setAttribute('placeholder', t || el.__fcPh);
    });
  }
  let timer = null;
  const run = () => { clearTimeout(timer); timer = setTimeout(() => convert(doc.body), 60); };
  doc.documentElement.lang = LANG;
  convert(doc.body);
  const observer = new MutationObserver(run);
  observer.observe(doc.body, { childList: true, subtree: true, characterData: true });
  window.parent.__fcLangObserver = observer;
})();
</script>
"""


def apply_language():
    """Translate the page text when a non-English language is chosen (restores English)."""
    lang = current_language()
    if lang != "en":
        # Indian scripts join letters: letter-spacing / upper-casing would break them,
        # and the sidebar needs a font that has these letters.
        st.markdown(
            "<style>.stApp *, section[data-testid='stSidebar'], section[data-testid='stSidebar'] *, "
            "section[data-testid='stSidebar'] button, section[data-testid='stSidebar'] button *"
            "{letter-spacing:normal !important;word-spacing:normal !important;text-transform:none !important;"
            "font-kerning:normal;text-rendering:optimizeLegibility;}"
            "section[data-testid='stSidebar'] *:not([data-testid='stIconMaterial']):not(.material-symbols-rounded)"
            "{font-family:'Plus Jakarta Sans'," + font_stack() + ",sans-serif !important;}</style>",
            unsafe_allow_html=True,
        )
    script = (_SCRIPT.replace("%%LANG%%", json.dumps(lang))
              .replace("%%TE%%", json.dumps(ui_text(lang), ensure_ascii=False))
              .replace("%%PATTERNS%%", json.dumps(_PATTERNS.get(lang, []), ensure_ascii=False)))
    html_frame(script, 1)


def language_selector(key="main"):
    """Language drop-down. Stores the choice in st.session_state['lang']."""
    codes = list(LANGUAGES)
    current = current_language()
    choice = st.selectbox(
        "Language", codes, index=codes.index(current),
        format_func=lambda code: "🌐  " + LANGUAGES[code],
        key=f"lang_select_{key}", label_visibility="collapsed",
    )
    if choice != current:
        st.session_state["lang"] = choice
        st.rerun()
