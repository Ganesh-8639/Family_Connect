"""
Reusable animated UI pieces for FamilyConnect.

Everything here is pure SVG + CSS (no external files, no JavaScript),
so it works inside Streamlit's st.html() on any machine.

    mascot_svg()            -> "Roo", the friendly tree-spirit mascot
    login_hero_html()       -> self-drawing family tree + Roo (login page)
    welcome_overlay_html()  -> full-screen welcome after sign-in
    buddy_html()            -> Roo strolling along the dashboard with tips
"""

import base64
import html

# --------------------------------------------------
# NOTE: Streamlit's st.html() strips inline <svg> tags for safety.
# We therefore embed every SVG as a base64 <img>. CSS animations that
# live *inside* the SVG keep running when it is used as an image.
# --------------------------------------------------

def _img(svg, width=None, css_class="", alt=""):
    encoded = base64.b64encode(svg.strip().encode("utf-8")).decode("ascii")
    size = f' width="{width}"' if width else ""
    return (
        f'<img class="{css_class}"{size} alt="{html.escape(alt)}" '
        f'src="data:image/svg+xml;base64,{encoded}"/>'
    )


# --------------------------------------------------
# MASCOT
# --------------------------------------------------

_MASCOT_RULES = """
.roo { overflow: visible; }
.roo .bob   { animation: roo-bob 2.6s ease-in-out infinite; }
.roo .wave  { transform-origin: 128px 100px; animation: roo-wave 1.15s ease-in-out infinite; }
.roo .blink { transform-origin: center; transform-box: fill-box; animation: roo-blink 4.2s infinite; }
.roo .sway  { transform-origin: 80px 22px; animation: roo-sway 3.4s ease-in-out infinite; }
.roo .foot-l, .roo .foot-r { animation: roo-step .9s ease-in-out infinite; }
.roo.idle .foot-l, .roo.idle .foot-r { animation: none; }
.roo .foot-r { animation-delay: .45s; }
@keyframes roo-bob   { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-5px); } }
@keyframes roo-wave  { 0%,100% { transform: rotate(-22deg); } 50% { transform: rotate(18deg); } }
@keyframes roo-blink { 0%,92%,100% { transform: scaleY(1); } 95% { transform: scaleY(.08); } }
@keyframes roo-sway  { 0%,100% { transform: rotate(-9deg); } 50% { transform: rotate(9deg); } }
@keyframes roo-step  { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-4px); } }
@media (prefers-reduced-motion: reduce) { .roo * { animation: none !important; } }
"""


def _mascot_source(uid="a", idle=False):
    """Return the Roo mascot as inline SVG.

    uid  : makes gradient ids unique when Roo appears more than once.
    idle : True stops the walking feet (used on the login page).
    """
    cls = "roo idle" if idle else "roo"
    return f"""
<svg class="{cls}" viewBox="-16 -8 196 208" xmlns="http://www.w3.org/2000/svg">
  <style>{_MASCOT_RULES}</style>
  <defs>
    <radialGradient id="canopy-{uid}" cx="40%" cy="30%" r="75%">
      <stop offset="0" stop-color="#5FBF84"/><stop offset="1" stop-color="#23805A"/>
    </radialGradient>
    <linearGradient id="trunk-{uid}" x1="0" x2="1">
      <stop offset="0" stop-color="#7A4E2D"/><stop offset="1" stop-color="#A87444"/>
    </linearGradient>
  </defs>
  <ellipse cx="80" cy="192" rx="40" ry="7" fill="rgba(0,0,0,.35)"/>
  <g class="bob">
    <rect x="64" y="128" width="32" height="52" rx="12" fill="url(#trunk-{uid})"/>
    <ellipse class="foot-l" cx="68" cy="184" rx="15" ry="7" fill="#6B4226"/>
    <ellipse class="foot-r" cx="94" cy="184" rx="15" ry="7" fill="#6B4226"/>
    <path d="M32 98 Q14 104 10 122" stroke="#8B5E3C" stroke-width="8" stroke-linecap="round" fill="none"/>
    <ellipse cx="9" cy="124" rx="7" ry="9" fill="#3FA06C" transform="rotate(-20 9 124)"/>
    <g class="sway"><path d="M80 24 Q72 6 84 2 Q92 14 80 24Z" fill="#E5C47C"/></g>
    <circle cx="48" cy="62" r="30" fill="#2D8F62"/>
    <circle cx="112" cy="62" r="30" fill="#2D8F62"/>
    <circle cx="80" cy="46" r="34" fill="#37A06F"/>
    <circle cx="80" cy="88" r="54" fill="url(#canopy-{uid})"/>
    <circle cx="58" cy="52" r="6" fill="#E5C47C" opacity=".9"/>
    <circle cx="104" cy="44" r="4.5" fill="#E5C47C" opacity=".8"/>
    <g class="blink"><ellipse cx="62" cy="88" rx="9.5" ry="11" fill="#fff"/><circle cx="64" cy="90" r="5.6" fill="#16271D"/><circle cx="66" cy="87.5" r="1.9" fill="#fff"/></g>
    <g class="blink"><ellipse cx="98" cy="88" rx="9.5" ry="11" fill="#fff"/><circle cx="100" cy="90" r="5.6" fill="#16271D"/><circle cx="102" cy="87.5" r="1.9" fill="#fff"/></g>
    <circle cx="46" cy="104" r="7" fill="#FF9AA2" opacity=".65"/>
    <circle cx="114" cy="104" r="7" fill="#FF9AA2" opacity=".65"/>
    <path d="M67 106 Q80 120 93 106" stroke="#16271D" stroke-width="3.6" stroke-linecap="round" fill="none"/>
    <g class="wave">
      <path d="M128 100 Q146 92 150 70" stroke="#8B5E3C" stroke-width="8" stroke-linecap="round" fill="none"/>
      <ellipse cx="151" cy="64" rx="7" ry="10" fill="#3FA06C" transform="rotate(14 151 64)"/>
    </g>
  </g>
</svg>
"""


def mascot_svg(uid="a", width=150, idle=False):
    """Return Roo as an <img> tag (animated SVG inside)."""
    return _img(_mascot_source(uid, idle), width, alt="Roo, the FamilyConnect mascot")


# --------------------------------------------------
# LOGIN HERO: SELF-DRAWING FAMILY TREE + ROO
# --------------------------------------------------

_HERO_SVG_RULES = """.fcx-ln { fill: none; stroke: #CBAA65; stroke-width: 2.2; stroke-linecap: round;
  stroke-dasharray: 1; stroke-dashoffset: 1; animation: fcx-draw .9s ease-out forwards; }
@keyframes fcx-draw { to { stroke-dashoffset: 0; } }
.fcx-nd { transform-box: fill-box; transform-origin: center; opacity: 0; animation: fcx-pop .6s cubic-bezier(.3,1.6,.5,1) forwards; cursor: default; }
@keyframes fcx-pop { 0% { opacity: 0; transform: scale(0); } 100% { opacity: 1; transform: scale(1); } }
.fcx-nd circle.ring { fill: #17342A; stroke: #E5C47C; stroke-width: 2.4; transition: all .25s; }
.fcx-nd:hover circle.ring { fill: #24503F; stroke-width: 4; filter: drop-shadow(0 0 10px rgba(229,196,124,.8)); }
.fcx-nd text.emo { font-size: 26px; text-anchor: middle; dominant-baseline: central; }
.fcx-nd text.lbl { font: 700 15px Arial, sans-serif; fill: #E9DDBF; text-anchor: middle; }
.fcx-you circle.ring { fill: url(#fcx-gold); stroke: #FFF2CC; }
.fcx-you text.lbl { fill: #F5D88B; font-weight: 800; }
.fcx-pulse { fill: none; stroke: #E5C47C; stroke-width: 2; transform-box: fill-box; transform-origin: center;
  opacity: 0; animation: fcx-pulse 2.6s ease-out 3.1s infinite; }
@keyframes fcx-pulse { 0% { opacity: .9; transform: scale(1); } 100% { opacity: 0; transform: scale(1.9); } }
.fcx-heart { font-size: 16px; text-anchor: middle; fill: #FF8FA0; stroke: #12302A; stroke-width: 5px; paint-order: stroke; opacity: 0; animation: fcx-pop .5s ease forwards; }
.fcx-caption { text-align: center; color: #AFC0AE; font-size: 13px; margin-top: 4px; }
"""

_HERO_CSS = """
<style>
.fcx-hero { margin-top: 30px; padding: 22px 22px 16px; border: 1px solid rgba(226,196,124,.3);
  border-radius: 22px; background: rgba(255,255,255,.045); position: relative; overflow: hidden; }
.fcx-hero-title { text-align: center; color: #E5C47C; letter-spacing: 3px; font-size: 14px; }
.fcx-top { display: flex; align-items: center; gap: 14px; margin-top: 6px; }
.fcx-roo { width: 96px; flex: none; }
.fcx-roo img { display: block; width: 96px; }
.fcx-bubble-box { position: relative; flex: 1; height: 62px; }
.fcx-bubble { position: absolute; inset: 0; background: #F5EBD8; color: #17291D; border-radius: 16px;
  padding: 0 16px; display: flex; align-items: center; font-size: 14px; line-height: 1.35; font-weight: 600; opacity: 0;
  animation: fcx-bub 12s infinite both; box-shadow: 0 8px 22px rgba(0,0,0,.35); }
.fcx-bubble:after { content: ""; position: absolute; left: -9px; top: 50%; margin-top: -9px; border: 9px solid transparent;
  border-right-color: #F5EBD8; border-left: 0; }
.fcx-bubble:nth-child(2) { animation-delay: 4s; }
.fcx-bubble:nth-child(3) { animation-delay: 8s; }
@keyframes fcx-bub { 0% { opacity: 0; transform: translateY(8px) scale(.96); }
  4%, 30% { opacity: 1; transform: none; } 34%, 100% { opacity: 0; transform: translateY(-4px); } }
.fcx-tree { width: 100%; height: auto; display: block; }
</style>
"""


def _line(path, delay):
    return f'<path class="fcx-ln" pathLength="1" d="{path}" style="animation-delay:{delay}s"/>'


def _node(x, y, emoji, label, delay, r=28, you=False):
    cls = "fcx-nd fcx-you" if you else "fcx-nd"
    extra = f'<circle class="fcx-pulse" cx="{x}" cy="{y}" r="{r + 2}"/>' if you else ""
    return (
        f'<g class="{cls}" style="animation-delay:{delay}s">'
        f'<circle class="ring" cx="{x}" cy="{y}" r="{r}"/>'
        f'<text class="emo" x="{x}" y="{y + 1}">{emoji}</text>'
        f'<text class="lbl" x="{x}" y="{y + r + 17}">{label}</text></g>{extra}'
    )


def login_hero_html():
    """Animated 'Connecting Generations' card for the login page."""
    svg = f"""
<svg viewBox="0 0 600 424" xmlns="http://www.w3.org/2000/svg">
  <style>{_HERO_SVG_RULES}</style>
  <defs><radialGradient id="fcx-gold" cx="35%" cy="30%" r="80%"><stop offset="0" stop-color="#F6DE9F"/><stop offset="1" stop-color="#B88B43"/></radialGradient></defs>
  {_line("M55 114 V128 H185 V114", 0.9)}
  {_line("M415 114 V128 H545 V114", 1.0)}
  {_line("M120 128 V164", 1.5)}
  {_line("M480 128 V164", 1.6)}
  {_line("M120 254 V270 H480 V254", 2.2)}
  {_line("M300 270 V296 M210 296 H390 M210 296 V324 M390 296 V324 M300 296 V314", 2.8)}
  <text class="fcx-heart" x="120" y="152" style="animation-delay:1.6s">♥</text>
  <text class="fcx-heart" x="480" y="152" style="animation-delay:1.7s">♥</text>
  <text class="fcx-heart" x="300" y="287" style="animation-delay:2.9s">♥</text>
  {_node(55, 60, "👴", "Grandfather", 0.1)}
  {_node(185, 60, "👵", "Grandmother", 0.25)}
  {_node(415, 60, "👴", "Grandfather", 0.4)}
  {_node(545, 60, "👵", "Grandmother", 0.55)}
  {_node(120, 196, "👨", "Father", 1.9, 32)}
  {_node(480, 196, "👩", "Mother", 2.0, 32)}
  {_node(210, 352, "👧", "Sister", 3.3)}
  {_node(390, 352, "👦", "Brother", 3.4)}
  {_node(300, 350, "🧑", "YOU", 3.0, 36, True)}
</svg>
"""
    tree_img = _img(svg, css_class="fcx-tree", alt="A family tree drawing itself")
    bubbles = (
        '<div class="fcx-bubble">Hi, I\'m <b>Roo</b>! 🌳 Let\'s grow your family tree together.</div>'
        '<div class="fcx-bubble">Add your parents &amp; grandparents with their photos.</div>'
        '<div class="fcx-bubble">Invite relatives &amp; watch the tree connect! 💚</div>'
    )
    return (
        _HERO_CSS +
        '<div class="fcx-hero">'
        '<div class="fcx-hero-title">CONNECTING GENERATIONS</div>'
        f'<div class="fcx-top"><div class="fcx-roo">{mascot_svg("hero", 96, idle=True)}</div>'
        f'<div class="fcx-bubble-box">{bubbles}</div></div>'
        f'{tree_img}'
        '<div class="fcx-caption">One family. Many generations. Endless memories.</div>'
        '</div>'
    )


# --------------------------------------------------
# WELCOME OVERLAY (after sign-in)
# --------------------------------------------------

_WELCOME_CSS = """
<style>
.fcx-welcome { position: fixed; inset: 0; z-index: 999999; display: flex; align-items: center; justify-content: center;
  background: radial-gradient(circle at 50% 45%, rgba(26,70,48,.98), rgba(4,17,13,.99) 75%);
  pointer-events: none; animation: fcx-w-out 3.6s ease forwards; overflow: hidden; }
.fcx-w-box { text-align: center; color: #F5EBD8; animation: fcx-w-in .8s cubic-bezier(.2,.8,.2,1) both; position: relative; z-index: 2; }
.fcx-w-roo { display: inline-block; animation: fcx-w-drop .9s cubic-bezier(.3,1.5,.5,1) both; }
.fcx-w-hi { color: #E5C47C; font: 700 clamp(30px,4.2vw,46px) Georgia, serif; margin: 6px 0 8px; opacity: 0; animation: fcx-w-rise .7s ease .5s forwards; }
.fcx-w-name { font: 500 19px 'DM Sans', Arial, sans-serif; opacity: 0; animation: fcx-w-rise .7s ease .8s forwards; }
.fcx-w-bar { width: 220px; height: 4px; border-radius: 4px; margin: 22px auto 0; background: rgba(255,255,255,.12); overflow: hidden; }
.fcx-w-bar i { display: block; height: 100%; width: 0; background: linear-gradient(90deg, #B88B43, #F1D68E); animation: fcx-w-load 2.4s ease .6s forwards; }
.fcx-w-cap { font: 12px Arial, sans-serif; letter-spacing: 3px; color: #B8C9BA; margin-top: 14px; opacity: 0; animation: fcx-w-rise .7s ease 1.1s forwards; }
.fcx-leaf { position: absolute; bottom: -40px; font-size: 26px; opacity: 0; animation: fcx-w-leaf 3.4s ease-in infinite; }
@keyframes fcx-w-in { from { opacity: 0; transform: scale(.94); } to { opacity: 1; transform: scale(1); } }
@keyframes fcx-w-drop { 0% { transform: translateY(-120px) scale(.6); opacity: 0; } 100% { transform: none; opacity: 1; } }
@keyframes fcx-w-rise { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
@keyframes fcx-w-load { to { width: 100%; } }
@keyframes fcx-w-leaf { 0% { transform: translateY(0) rotate(0); opacity: 0; } 15% { opacity: .85; }
  100% { transform: translateY(-105vh) rotate(260deg); opacity: 0; } }
@keyframes fcx-w-out { 0%, 82% { opacity: 1; visibility: visible; } 100% { opacity: 0; visibility: hidden; } }
@media (prefers-reduced-motion: reduce) { .fcx-welcome * { animation-duration: .01ms !important; } }
</style>
"""


def welcome_overlay_html(user_name="Family Member"):
    safe_name = html.escape(str(user_name))
    leaves = "".join(
        f'<span class="fcx-leaf" style="left:{6 + i * 12}%;animation-delay:{(i * 0.37) % 2.2:.2f}s">'
        f'{"🍃" if i % 2 else "🌿"}</span>' for i in range(8)
    )
    return (
        _WELCOME_CSS +
        f'<div class="fcx-welcome" aria-hidden="true">{leaves}'
        f'<div class="fcx-w-box"><div class="fcx-w-roo">{mascot_svg("welcome", 190, idle=True)}</div>'
        '<div class="fcx-w-hi">Welcome to FamilyConnect</div>'
        f'<div class="fcx-w-name">Great to see you again, {safe_name} 👋</div>'
        '<div class="fcx-w-bar"><i></i></div>'
        '<div class="fcx-w-cap">GROWING YOUR FAMILY TREE…</div></div></div>'
    )


# --------------------------------------------------
# DASHBOARD BUDDY (Roo strolls along the bottom with tips)
# --------------------------------------------------

_BUDDY_CSS = """
<style>
.fcx-buddy { position: fixed; bottom: 12px; right: 26px; z-index: 50; pointer-events: none; }
.fcx-buddy img { display: block; margin-left: auto; filter: drop-shadow(0 8px 14px rgba(0,0,0,.35)); }
.fcx-buddy-bubble { position: absolute; right: 4px; bottom: 100%; margin-bottom: -2px; width: 230px; }
.fcx-buddy-bubble span { position: absolute; left: 0; right: 0; bottom: 0; background: #F5EBD8; color: #17291D;
  padding: 10px 14px; border-radius: 14px; font: 600 12.5px/1.35 'Plus Jakarta Sans', 'Segoe UI', sans-serif; opacity: 0;
  animation: fcx-bub 15s infinite both; box-shadow: 0 8px 22px rgba(0,0,0,.4); text-align: center; }
.fcx-buddy-bubble span:after { content: ""; position: absolute; right: 42px; bottom: -8px; border: 8px solid transparent;
  border-top-color: #F5EBD8; border-bottom: 0; }
.fcx-buddy-bubble span:nth-child(2) { animation-delay: 5s; }
.fcx-buddy-bubble span:nth-child(3) { animation-delay: 10s; }
@keyframes fcx-bub { 0% { opacity: 0; transform: translateY(6px); } 3%, 30% { opacity: 1; transform: none; } 34%, 100% { opacity: 0; } }
@media (max-width: 900px) { .fcx-buddy { display: none; } }
</style>
"""


def buddy_html(tips):
    """Roo walking along the dashboard, cycling through up to three tips.

    The speech bubble sits outside the flipped wrapper so text never mirrors.
    """
    tips = (list(tips) + ["Welcome back to FamilyConnect! 🌳"] * 3)[:3]
    spans = "".join(f"<span>{html.escape(tip)}</span>" for tip in tips)
    return (
        _BUDDY_CSS +
        '<div class="fcx-buddy" aria-hidden="true">'
        f'<div class="fcx-buddy-bubble">{spans}</div>'
        f'{mascot_svg("buddy", 88, idle=True)}</div>'
    )
