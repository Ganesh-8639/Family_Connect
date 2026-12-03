"""
FamilyConnect design system (fonts + global polish).

    from theme import apply_theme
    apply_theme()

show_sidebar() already calls it, so every logged-in page gets the theme for
free. Login / Register pages should call apply_theme() themselves.

Fonts
-----
  Plus Jakarta Sans -> everything in the main area of every page
  (Outfit + DM Sans remain only for the sidebar)

The font files live in  static/fonts/  and are served by Streamlit itself
(requires  enableStaticServing = true  in .streamlit/config.toml), so they
work offline and never fall back to Times New Roman.
"""

import streamlit as st

FONT_BASE = "/app/static/fonts"


def _face(family, weight, file):
    return (
        f"@font-face {{ font-family:'{family}'; font-style:normal; font-weight:{weight}; "
        f"font-display:swap; src:url('{FONT_BASE}/{file}') format('woff2'); }}\n"
    )


from i18n import font_faces_css, font_stack

_FONT_FACES = (
    _face("Plus Jakarta Sans", 400, "plus-jakarta-sans-latin-400-normal.woff2")
    + _face("Plus Jakarta Sans", 500, "plus-jakarta-sans-latin-500-normal.woff2")
    + _face("Plus Jakarta Sans", 600, "plus-jakarta-sans-latin-600-normal.woff2")
    + _face("Plus Jakarta Sans", 700, "plus-jakarta-sans-latin-700-normal.woff2")
    + _face("Plus Jakarta Sans", 800, "plus-jakarta-sans-latin-800-normal.woff2")
    # Outfit + DM Sans are kept only for the sidebar (common.py)
    + _face("Outfit", 500, "outfit-latin-500-normal.woff2")
    + _face("Outfit", 600, "outfit-latin-600-normal.woff2")
    + _face("Outfit", 700, "outfit-latin-700-normal.woff2")
    + _face("Outfit", 800, "outfit-latin-800-normal.woff2")
    + _face("DM Sans", 400, "dm-sans-latin-400-normal.woff2")
    + _face("DM Sans", 500, "dm-sans-latin-500-normal.woff2")
    + _face("DM Sans", 700, "dm-sans-latin-700-normal.woff2")
)

_THEME_CSS = """
:root {
    --fc-head: 'Plus Jakarta Sans', 'Noto Sans Telugu', 'Segoe UI', system-ui, sans-serif;
    --fc-body: 'Plus Jakarta Sans', 'Noto Sans Telugu', 'Segoe UI', system-ui, sans-serif;
    --fc-gold: #E5C47C;
    --fc-gold-soft: #F0D59E;
    --fc-green: #0F2A20;
    --fc-cream: #F5EBD8;
}

/* ---------- ONE font for every page's main area (sidebar is left alone) ---------- */
[data-testid="stMain"], [data-testid="stMain"] *:not([data-testid="stIconMaterial"]):not(.material-symbols-rounded),
[data-testid="stMain"] input, [data-testid="stMain"] textarea, [data-testid="stMain"] button,
[data-baseweb="popover"] *:not([data-testid="stIconMaterial"]), [data-baseweb="menu"] *,
[data-testid="stToast"] *, [data-testid="stAlert"] * {
    font-family: var(--fc-body) !important;
}

/* headings only (NOT paragraphs / descriptions / captions) */
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3, [data-testid="stMain"] h4,
[data-testid="stMain"] [class*="title"]:not([class*="subtitle"]),
[data-testid="stMain"] [class*="brand"], [data-testid="stMain"] [class*="heading"],
[data-testid="stMain"] [class*="member-name"], [data-testid="stMain"] [class*="stat-number"],
[data-testid="stMain"] [class*="feature-title"] {
    font-weight: 800;
    letter-spacing: -0.015em;
}
/* body-like text keeps normal spacing and the page's own weight */
[data-testid="stMain"] p, [data-testid="stMain"] [class*="text"], [data-testid="stMain"] [class*="desc"],
[data-testid="stMain"] [class*="note"], [data-testid="stMain"] [class*="label"], [data-testid="stMain"] [class*="detail"] {
    letter-spacing: normal !important;
    word-spacing: normal !important;
}
[data-testid="stMain"] [class*="subtitle"], [data-testid="stMain"] [class*="tagline"],
[data-testid="stMain"] [class*="caption"] {
    font-weight: 600; letter-spacing: 1.4px;
}

/* Never touch icon fonts */
span[data-testid="stIconMaterial"], .material-symbols-rounded {
    font-family: 'Material Symbols Rounded' !important;
    letter-spacing: normal !important;
}

/* ---------- global polish ---------- */
html { scroll-behavior: smooth; }
[data-testid="stMain"], [data-testid="stAppViewContainer"] { overflow-x: hidden; }
.stApp { -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }

/* soft floating light behind every page */
.stApp::before {
    content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 0;
    background:
        radial-gradient(520px 520px at 88% 8%, rgba(229,196,124,.10), transparent 70%),
        radial-gradient(620px 620px at 6% 92%, rgba(61,160,108,.10), transparent 70%);
    animation: fcFloat 14s ease-in-out infinite alternate;
}
@keyframes fcFloat { from { transform: translate3d(0,0,0); } to { transform: translate3d(-24px,18px,0); } }

/* page content fades in */
[data-testid="stMainBlockContainer"], .main .block-container {
    animation: fcPageIn .55s cubic-bezier(.2,.8,.2,1) both;
}
/* opacity only: a transform here would trap position:fixed overlays (welcome screen) */
@keyframes fcPageIn { from { opacity: 0; } to { opacity: 1; } }

/* slim gold scrollbar */
* { scrollbar-width: thin; scrollbar-color: rgba(229,196,124,.45) transparent; }
::-webkit-scrollbar { width: 9px; height: 9px; }
::-webkit-scrollbar-button { display: none; width: 0; height: 0; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(229,196,124,.4); border-radius: 9px; }
::-webkit-scrollbar-thumb:hover { background: rgba(229,196,124,.7); }

/* inputs: gold focus glow */
.stApp input:focus, .stApp textarea:focus,
.stApp [data-baseweb="input"]:focus-within, .stApp [data-baseweb="select"]:focus-within,
.stApp [data-baseweb="textarea"]:focus-within {
    border-color: var(--fc-gold) !important;
    box-shadow: 0 0 0 3px rgba(229,196,124,.22) !important;
    transition: box-shadow .2s ease;
}

/* main-area buttons: lift on hover, press on click */
section.main .stButton > button, [data-testid="stMain"] .stButton > button,
[data-testid="stMain"] [data-testid="stFormSubmitButton"] button {
    font-weight: 700 !important; letter-spacing: .2px;
    transition: transform .2s ease, box-shadow .2s ease, filter .2s ease !important;
}
[data-testid="stMain"] .stButton > button:hover,
[data-testid="stMain"] [data-testid="stFormSubmitButton"] button:hover {
    transform: translateY(-3px); box-shadow: 0 12px 26px rgba(0,0,0,.35); filter: brightness(1.06);
}
[data-testid="stMain"] .stButton > button:active { transform: translateY(0) scale(.98); }

/* expanders and cards feel alive */
[data-testid="stExpander"] { transition: border-color .25s ease, box-shadow .25s ease; }
[data-testid="stExpander"]:hover { border-color: rgba(229,196,124,.55) !important; box-shadow: 0 10px 28px rgba(0,0,0,.25); }

@media (prefers-reduced-motion: reduce) {
    .stApp::before, [data-testid="stMainBlockContainer"] { animation: none !important; }
}
"""


def apply_theme():
    """Inject fonts + global styles (safe to call on every rerun)."""
    st.markdown(f"""<style>\n{font_faces_css()}\n{_FONT_FACES}{_THEME_CSS.replace("'Noto Sans Telugu',", font_stack() + ',')}</style>""", unsafe_allow_html=True)