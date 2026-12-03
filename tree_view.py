"""
Interactive family-tree diagram for FamilyConnect.

render_tree_view(tree_data, generation_data) draws an SVG tree:

  * one row per generation (grandparents -> parents -> you -> children ...)
  * circular profile photos (initials when there is no photo)
  * husband / wife joined by a heart line, kept side by side
  * children hang from their parents' line; brothers and sisters sit together
  * dashed lines = inferred (shared parents of brothers/sisters, extended family)
  * names are shown in English or Telugu (st.session_state["lang"])
  * click a person for details; zoom with + / - / Fit
"""

import base64
import html
import io
import json
from datetime import date, datetime
from pathlib import Path

import streamlit as st
from frames import html_frame

from relationships import label as relationship_label
from i18n import font_faces_css, font_stack, tree_text

CANVAS_W = 1000
ROW_GAP = 235
TOP_Y = 100
NODE_R = 40
YOU_R = 48

LABEL_COLORS = {
    "YOU": "#F6DE9F",
    "Father": "#E5C47C", "Mother": "#E5C47C", "Parent": "#E5C47C",
    "Son": "#CFE3D4", "Daughter": "#CFE3D4", "Child": "#CFE3D4",
    "Husband": "#E89BB0", "Wife": "#E89BB0", "Spouse": "#E89BB0",
    "Fiancé": "#E89BB0", "Fiancée": "#E89BB0",
}
for _name in ("Elder Brother", "Younger Brother", "Brother", "Elder Sister",
              "Younger Sister", "Sister", "Sibling"):
    LABEL_COLORS[_name] = "#CFE3D4"

TEXT = {
    "en": {
        "you": "YOU", "your_gen": "YOUR GENERATION", "gen": "GENERATION",
        "hint": "👆 Click any family member to see their details",
        "born": "Born", "gender": "Gender", "phone": "Phone", "yrs": "yrs",
        "account": "✓ ACCOUNT", "not_provided": "Not provided",
        "l_you": "You", "l_parents": "Parents", "l_couple": "Husband / wife",
        "l_kids": "Brothers, sisters & children", "l_dash": "Inferred link",
        "l_acc": "Has FamilyConnect account", "fit": "Fit",
        "empty_t": "No connected family members found",
        "empty_x": "Relatives appear here as soon as a relationship with you has been confirmed.",
    },
    "te": {
        "you": "మీరు", "your_gen": "మీ తరం", "gen": "తరం",
        "hint": "👆 వివరాలు చూడటానికి ఎవరినైనా నొక్కండి",
        "born": "పుట్టిన తేదీ", "gender": "లింగం", "phone": "ఫోన్", "yrs": "సం.",
        "account": "✓ ఖాతా ఉంది", "not_provided": "ఇవ్వలేదు",
        "l_you": "మీరు", "l_parents": "తల్లిదండ్రులు", "l_couple": "భార్యాభర్తలు",
        "l_kids": "తోబుట్టువులు & పిల్లలు", "l_dash": "అంచనా సంబంధం",
        "l_acc": "FamilyConnect ఖాతా ఉంది", "fit": "సరిపోయేలా",
        "empty_t": "కుటుంబ సభ్యులు ఎవరూ కనెక్ట్ కాలేదు",
        "empty_x": "మీతో సంబంధం నిర్ధారించిన వెంటనే బంధువులు ఇక్కడ కనిపిస్తారు.",
    },
}


# ==================================================
# SMALL HELPERS
# ==================================================

def get_photo_data(photo_path, size=200):
    """Load a profile photo (any known upload folder) as a small square data URI."""
    if not photo_path:
        return ""

    path = Path(str(photo_path))
    project_folder = Path(__file__).resolve().parent
    candidates = [path] if path.is_absolute() else [
        project_folder / path,
        project_folder / "pages" / path,
        project_folder / "pages" / "uploads" / "profile_photos" / path.name,
        project_folder / "uploads" / "profile_photos" / path.name,
    ]
    photo_file = next((item for item in candidates if item.is_file()), None)
    if photo_file is None:
        return ""

    try:
        from PIL import Image
        with Image.open(photo_file) as img:
            img = img.convert("RGB")
            side = min(img.size)
            left, top = (img.width - side) // 2, (img.height - side) // 2
            img = img.crop((left, top, left + side, top + side)).resize((size, size))
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=85)
        return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")
    except Exception:
        return ""


def _format_date(value):
    if not value:
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%d %B %Y")
    return str(value)


def _calculate_age(value):
    if not value:
        return None
    if isinstance(value, datetime):
        value = value.date()
    if not isinstance(value, date):
        return None
    today = date.today()
    return today.year - value.year - ((today.month, today.day) < (value.month, value.day))


def _empty_card(title, text, height=140):
    html_frame(
        f"""<div style="padding:24px;color:#f5e8cc;background:#0b2b20;border:1px solid #685c39;
        border-radius:16px;font-family:Arial,sans-serif"><h3 style="margin-top:0">{html.escape(title)}</h3>
        <p>{html.escape(text)}</p></div>""",
        height)


# ==================================================
# LAYOUT
# ==================================================

def _order_rows(rows, parents_of, peer_pairs, spouse_pairs, viewer_id):
    """Order people inside every generation: families together, couples side by
    side, children under their parents.  Returns (rows, {person_id: x})."""
    position = {}
    ordered = {}
    spouse_of = {}
    for first, second in spouse_pairs:
        spouse_of.setdefault(first, []).append(second)
        spouse_of.setdefault(second, []).append(first)

    for generation in sorted(rows):
        members = rows[generation]
        ids = {m["person_id"] for m in members}
        unit_of = {pid: pid for pid in ids}

        def find(item):
            while unit_of[item] != item:
                unit_of[item] = unit_of[unit_of[item]]
                item = unit_of[item]
            return item

        for first, second in peer_pairs:
            if first in ids and second in ids:
                unit_of[find(first)] = find(second)

        units = {}
        for member in members:
            units.setdefault(find(member["person_id"]), []).append(member)

        def unit_key(unit):
            xs = [position[p] for m in unit for p in parents_of.get(m["person_id"], ())
                  if p in position]
            average = sum(xs) / len(xs) if xs else None
            has_viewer = any(m["person_id"] == viewer_id for m in unit)
            name = min(str(m.get("full_name") or "").casefold() for m in unit)
            return (average is None, average if average is not None else 0,
                    0 if has_viewer else 1, name)

        def inside_key(member):
            return (0 if member["person_id"] == viewer_id else 1,
                    str(member.get("date_of_birth") or "9999"),
                    str(member.get("full_name") or "").casefold())

        def couples_together(unit):
            """Sort a unit, then put every spouse right next to their partner."""
            ordered_unit = sorted(unit, key=inside_key)
            by_id = {m["person_id"]: m for m in ordered_unit}
            result, used = [], set()
            for member in ordered_unit:
                pid = member["person_id"]
                if pid in used:
                    continue
                result.append(member)
                used.add(pid)
                for partner in spouse_of.get(pid, ()):
                    if partner in by_id and partner not in used:
                        result.append(by_id[partner])
                        used.add(partner)
            return result

        row = []
        for unit in sorted(units.values(), key=unit_key):
            row.extend(couples_together(unit))

        ordered[generation] = row
        count = len(row)
        for index, member in enumerate(row):
            position[member["person_id"]] = round(CANVAS_W * (index + 1) / (count + 1))

    return ordered, position


def _connector(parents, children, y_of, x_of, dashed, delay, lane=0):
    """Org-chart style path from a parent group down to a child group."""
    parents = [p for p in parents if p in x_of]
    children = [c for c in children if c in x_of]
    if not parents or not children:
        return ""

    y_parent = y_of[parents[0]]
    y_child = y_of[children[0]]
    start = y_parent + YOU_R + 54                      # below the name + relationship text
    bus_up = y_parent + YOU_R + 66 + lane * 12        # each family gets its own height,
    bus_down = y_child - NODE_R - 30 - lane * 12      # so two families never merge
    hub = round(sum(x_of[p] for p in parents) / len(parents))

    parts = [f"M{x_of[p]} {start} V{bus_up}" for p in parents]
    if len(parents) > 1:
        parts.append(f"M{min(x_of[p] for p in parents)} {bus_up} H{max(x_of[p] for p in parents)}")
    parts.append(f"M{hub} {bus_up} V{bus_down}")
    left = min(min(x_of[c] for c in children), hub)
    right = max(max(x_of[c] for c in children), hub)
    if left != right:
        parts.append(f"M{left} {bus_down} H{right}")
    for child in children:
        parts.append(f"M{x_of[child]} {bus_down} V{y_child - NODE_R - 3}")

    path = " ".join(parts)
    if dashed:
        return f'<path class="ln dash" d="{path}" style="animation-delay:{delay:.2f}s"/>'
    return f'<path class="ln" pathLength="1" d="{path}" style="animation-delay:{delay:.2f}s"/>'


# ==================================================
# PAGE TEMPLATE  (plain string: tokens are replaced, so CSS/JS braces stay normal)
# ==================================================

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
%%FONTS%%
* { box-sizing:border-box; }
html,body { margin:0; background:transparent; color:#F5EBD8;
  font-family:'Plus Jakarta Sans',%%STACK%%,'Segoe UI',Arial,sans-serif; }
.wrap { border:1px solid rgba(229,196,124,.3); border-radius:22px; padding:14px 12px 12px;
  background:radial-gradient(ellipse at 50% 0%, rgba(40,100,70,.35), rgba(8,26,20,.65) 70%); }
.bar { display:flex; flex-wrap:wrap; gap:8px 18px; justify-content:space-between; align-items:center; padding:2px 8px 10px; }
.legend { display:flex; flex-wrap:wrap; gap:6px 16px; font-size:12px; color:#B8C9BA; }
.legend i { display:inline-block; width:11px; height:11px; border-radius:50%; margin-right:6px; vertical-align:-1px; }
.legend i.tick { background:#2FA36B; color:#fff; font-size:8px; text-align:center; line-height:11px; font-style:normal; }
.legend i.dashkey { border-radius:0; height:0; width:18px; border-top:2px dashed #CBAA65; vertical-align:3px; }
.zoom button { background:#E5C47C; color:#17291D; border:0; border-radius:9px; padding:7px 13px; font-weight:700; cursor:pointer; margin-left:6px; font-family:inherit; }
.stage { overflow:auto; border-radius:14px; scrollbar-width:thin; }
svg { display:block; width:100%; max-width:%%W%%px; margin:0 auto; height:auto; }
.ln { fill:none; stroke:#CBAA65; stroke-width:2.4; stroke-linecap:round; stroke-linejoin:round; stroke-dasharray:1; stroke-dashoffset:1; animation:draw 1s ease-out forwards; }
.ln.dash { stroke-dasharray:7 7; stroke-dashoffset:0; opacity:0; animation:fade .8s ease forwards; stroke-width:2.2; }
.ln.rose { stroke:#E89BB0; stroke-width:2.8; }
@keyframes draw { to { stroke-dashoffset:0; } } @keyframes fade { to { opacity:.95; } }
.heart { fill:#FF8FA0; font-size:18px; text-anchor:middle; stroke:#0E2A20; stroke-width:5px; paint-order:stroke; opacity:0; animation:fade .5s ease forwards; }
.gen { fill:#7F9788; font-size:12px; font-weight:700; letter-spacing:2px; }
.node { cursor:pointer; opacity:0; transform-box:fill-box; transform-origin:center; animation:pop .55s cubic-bezier(.3,1.6,.5,1) forwards; outline:none; }
@keyframes pop { from { opacity:0; transform:scale(.2); } to { opacity:1; transform:scale(1); } }
.node .ring { fill:#173A2D; stroke-width:4; transition:stroke-width .2s, filter .2s; }
.node:hover .ring,.node:focus .ring,.node.sel .ring { stroke-width:6.5; filter:drop-shadow(0 0 12px rgba(229,196,124,.85)); }
.node.me .ring { stroke-width:5; }
.node .nm { fill:#F5EBD8; font-size:17px; font-weight:700; text-anchor:middle; }
.node .rl { font-size:12px; font-weight:800; letter-spacing:.6px; text-anchor:middle; }
.node .init { fill:#F5EBD8; font-size:30px; font-weight:800; text-anchor:middle; dominant-baseline:central; }
.pulse { fill:none; stroke:#F6DE9F; stroke-width:2; transform-box:fill-box; transform-origin:center; opacity:0; animation:pulse 2.6s ease-out 2s infinite; }
@keyframes pulse { 0% { opacity:.9; transform:scale(1); } 100% { opacity:0; transform:scale(1.7); } }
.panel { margin:12px 4px 2px; padding:16px 22px; border-radius:18px; border:1px solid rgba(229,196,124,.3); background:rgba(255,255,255,.05);
  min-height:104px; display:flex; gap:20px; align-items:center; }
.panel.empty { justify-content:center; color:#9DB1A3; font-size:14px; }
.panel img,.panel .ph { width:80px; height:80px; border-radius:50%; object-fit:cover; flex:none; border:3px solid var(--c,#E5C47C); }
.panel .ph { display:grid; place-items:center; font-size:32px; font-weight:800; background:linear-gradient(135deg,#2D8F62,#17503A); }
.panel h3 { margin:0 0 4px; font-size:21px; color:#F6E3B0; }
.tag { display:inline-block; font-size:11px; font-weight:700; letter-spacing:.8px; padding:3px 11px; border-radius:20px; margin-right:6px; border:1px solid var(--c,#E5C47C); color:var(--c,#E5C47C); }
.tag.ok { color:#6FE0A6; border-color:#2FA36B; }
.grid { display:flex; flex-wrap:wrap; gap:6px 24px; margin-top:8px; font-size:13.5px; color:#D2DDD3; }
.grid b { color:#E5C47C; font-weight:600; }
.about { margin-top:6px; font-size:13px; color:#B8C9BA; font-style:italic; }
@media (prefers-reduced-motion: reduce) { * { animation-duration:.01ms !important; animation-delay:0s !important; } }
</style></head><body>
<div class="wrap">
<div class="bar"><div class="legend">%%LEGEND%%</div>
<div class="zoom"><button id="zo">−</button><button id="zr">%%FIT%%</button><button id="zi">+</button></div></div>
<div class="stage"><svg id="tree" viewBox="0 0 %%W%% %%H%%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Family tree">
<defs>
<linearGradient id="gp" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2D8F62"/><stop offset="1" stop-color="#17503A"/></linearGradient>
<linearGradient id="gm" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E6CD91"/><stop offset="1" stop-color="#B88B43"/></linearGradient>
</defs>
%%SVG%%
</svg></div>
<div id="panel" class="panel empty">%%HINT%%</div>
</div>
<script>
const D = %%DATA%%, T = %%TEXT%%;
const panel = document.getElementById('panel'), tree = document.getElementById('tree');
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function show(key) {
  const p = D[key]; if (!p) return;
  document.querySelectorAll('.node').forEach(n => n.classList.toggle('sel', n.dataset.key === key));
  const face = p.photo ? '<img src="' + p.photo + '" alt="">' : '<div class="ph">' + esc((p.name||'?')[0].toUpperCase()) + '</div>';
  panel.className = 'panel'; panel.style.setProperty('--c', p.color);
  const born = p.dob ? esc(p.dob) + (p.age !== null ? ' (' + p.age + ' ' + T.yrs + ')' : '') : T.not_provided;
  panel.innerHTML = face + '<div><h3>' + esc(p.name) + '</h3><span class="tag">' + esc(p.label) + '</span>' +
    (p.registered ? '<span class="tag ok">' + T.account + '</span>' : '') +
    '<div class="grid"><span><b>' + T.born + '</b> ' + born + '</span><span><b>' + T.gender + '</b> ' + esc(p.gender || T.not_provided) +
    '</span><span><b>' + T.phone + '</b> ' + esc(p.phone || T.not_provided) + '</span></div>' +
    (p.about ? '<div class="about">“' + esc(p.about) + '”</div>' : '') + '</div>';
}
document.querySelectorAll('.node').forEach(n => {
  n.addEventListener('click', () => show(n.dataset.key));
  n.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); show(n.dataset.key); } });
});
let zoom = 1;
const setZoom = z => { zoom = Math.max(.6, Math.min(1.8, z)); tree.style.maxWidth = zoom === 1 ? '%%W%%px' : 'none'; tree.style.width = (zoom * 100) + '%'; };
document.getElementById('zi').onclick = () => setZoom(zoom + .2);
document.getElementById('zo').onclick = () => setZoom(zoom - .2);
document.getElementById('zr').onclick = () => setZoom(1);
</script></body></html>"""


# ==================================================
# PUBLIC FUNCTION
# ==================================================

def render_tree_view(tree_data, generation_data):
    """Draw the family tree for the logged-in person."""
    lang = st.session_state.get("lang", "en")
    tx = dict(TEXT["en"])
    tx.update(tree_text(lang))          # any language in locales/ (missing words stay English)

    tree_data = tree_data or {}
    generation_data = generation_data or {}
    members = tree_data.get("members") or []
    generations = generation_data.get("generations") or {}
    labels = generation_data.get("labels") or {}
    viewer_id = generation_data.get("root_person_id")

    rows = {}
    for member in members:
        if member.get("person_id") in generations:
            rows.setdefault(generations[member["person_id"]], []).append(member)

    if not rows:
        _empty_card(tx["empty_t"], tx["empty_x"])
        return

    real_edges = list(generation_data.get("parent_child_edges") or [])
    inferred_edges = list(generation_data.get("inferred_edges") or [])
    spouse_edges = [tuple(p) for p in (generation_data.get("spouse_edges") or [])]
    sibling_groups = list(generation_data.get("sibling_groups") or [])
    peer_pairs = [tuple(p) for p in (generation_data.get("peer_edges") or [])]

    parents_of = {}
    for parent_id, child_id in real_edges + inferred_edges:
        parents_of.setdefault(child_id, []).append(parent_id)

    ordered, x_of = _order_rows(rows, parents_of, peer_pairs, spouse_edges, viewer_id)

    y_of = {}
    for index, generation in enumerate(sorted(ordered)):
        for member in ordered[generation]:
            y_of[member["person_id"]] = TOP_Y + index * ROW_GAP

    height = TOP_Y + (len(ordered) - 1) * ROW_GAP + 175
    svg = []
    delay = 0.3

    # ---------- connectors: parents -> children ----------
    def groups_by_parents(edges):
        per_child = {}
        for parent_id, child_id in edges:
            per_child.setdefault(child_id, set()).add(parent_id)
        grouped = {}
        for child_id, parent_set in per_child.items():
            grouped.setdefault(frozenset(parent_set), []).append(child_id)
        return grouped

    lane_counter = {}
    for dashed, edges in ((False, real_edges), (True, inferred_edges)):
        for parent_set, children in groups_by_parents(edges).items():
            row_key = y_of.get(sorted(parent_set)[0])
            lane = lane_counter.get(row_key, 0)
            lane_counter[row_key] = lane + 1
            svg.append(_connector(sorted(parent_set), sorted(children), y_of, x_of,
                                  dashed, delay, lane % 3))
            delay += 0.2

    # ---------- husband / wife: heart line ----------
    for first, second in spouse_edges:
        if first in x_of and second in x_of and y_of[first] == y_of[second]:
            left, right = sorted((x_of[first], x_of[second]))
            y = y_of[first]
            svg.append(
                f'<path class="ln dash rose" d="M{left + NODE_R + 8} {y} H{right - NODE_R - 8}" '
                f'style="animation-delay:{delay:.2f}s"/>'
                f'<text class="heart" x="{(left + right) // 2}" y="{y + 6}" '
                f'style="animation-delay:{delay + .4:.2f}s">♥</text>')
            delay += 0.2

    # ---------- brothers / sisters with no parent on the tree: dashed bracket ----------
    for group in sibling_groups:
        in_tree = [p for p in group if p in x_of]
        if len(in_tree) < 2 or any(p in parents_of for p in in_tree):
            continue
        y = y_of[in_tree[0]] - NODE_R - 26
        xs = sorted(x_of[p] for p in in_tree)
        ticks = " ".join(f"M{x_of[p]} {y} V{y_of[p] - NODE_R - 4}" for p in in_tree)
        svg.append(f'<path class="ln dash" d="M{xs[0]} {y} H{xs[-1]} {ticks}" '
                   f'style="animation-delay:{delay:.2f}s"/>')
        delay += 0.2

    # ---------- generation labels (left edge, never on a line) ----------
    for generation in sorted(ordered):
        y = y_of[ordered[generation][0]["person_id"]]
        text = tx["your_gen"] if generation == 0 else f'{tx["gen"]} {generation:+d}'
        svg.append(f'<text class="gen" x="8" y="{y - NODE_R + 8}">{html.escape(text)}</text>')

    # ---------- people ----------
    details, order = {}, 0
    for generation in sorted(ordered):
        for member in ordered[generation]:
            order += 1
            pid = member["person_id"]
            key = f"n{order}"
            x, y = x_of[pid], y_of[pid]
            is_you = pid == viewer_id
            r = YOU_R if is_you else NODE_R
            relation = labels.get(pid, "Related Family Member")
            shown = tx["you"] if relation == "YOU" else relationship_label(relation, lang)
            color = LABEL_COLORS.get(relation, "#8FB8A0")

            raw_name = str(member.get("full_name") or "Family member")
            short = raw_name if len(raw_name) <= 20 else raw_name[:19] + "…"
            photo = get_photo_data(member.get("photo_path"))
            initial = html.escape(raw_name.strip()[:1].upper() or "?")

            if photo:
                face = (f'<clipPath id="c-{key}"><circle cx="{x}" cy="{y}" r="{r - 3}"/></clipPath>'
                        f'<image href="{photo}" x="{x - r + 3}" y="{y - r + 3}" width="{(r - 3) * 2}" '
                        f'height="{(r - 3) * 2}" clip-path="url(#c-{key})" preserveAspectRatio="xMidYMid slice"/>')
            else:
                face = (f'<circle cx="{x}" cy="{y}" r="{r - 3}" fill="url(#{"gm" if is_you else "gp"})"/>'
                        f'<text class="init" x="{x}" y="{y + 1}">{initial}</text>')

            badge = ""
            if member.get("account_user_id"):
                bx, by = round(x + r * .72), round(y + r * .72)
                badge = (f'<circle cx="{bx}" cy="{by}" r="10" fill="#2FA36B" stroke="#0E2A20" stroke-width="2.5"/>'
                         f'<path d="M{bx - 4} {by} l3 3.2 l5.5 -6" stroke="#fff" stroke-width="2.2" fill="none" '
                         f'stroke-linecap="round" stroke-linejoin="round"/>')
            pulse = f'<circle class="pulse" cx="{x}" cy="{y}" r="{r + 3}"/>' if is_you else ""

            svg.append(
                f'<g class="node{" me" if is_you else ""}" data-key="{key}" tabindex="0" '
                f'style="animation-delay:{.15 + order * .1:.2f}s">{pulse}'
                f'<circle class="ring" cx="{x}" cy="{y}" r="{r}" stroke="{color}"/>{face}{badge}'
                f'<text class="nm" x="{x}" y="{y + r + (28 if is_you else 22)}">{html.escape(short)}</text>'
                f'<text class="rl" x="{x}" y="{y + r + (46 if is_you else 40)}" fill="{color}">{html.escape(shown)}</text></g>')

            dob = member.get("date_of_birth")
            age = _calculate_age(dob)
            details[key] = {
                "name": raw_name, "label": shown, "dob": _format_date(dob),
                "age": age if isinstance(age, int) else None,
                "gender": str(member.get("gender") or ""), "phone": str(member.get("phone_number") or ""),
                "about": str(member.get("about_me") or ""), "photo": photo,
                "registered": bool(member.get("account_user_id")), "color": color,
            }

    legend = (
        f'<span><i style="background:#F6DE9F"></i>{tx["l_you"]}</span>'
        f'<span><i style="background:#E5C47C"></i>{tx["l_parents"]}</span>'
        f'<span><i style="background:#E89BB0"></i>{tx["l_couple"]}</span>'
        f'<span><i style="background:#CFE3D4"></i>{tx["l_kids"]}</span>'
        f'<span><i class="dashkey"></i>{tx["l_dash"]}</span>'
        f'<span><i class="tick">✓</i>{tx["l_acc"]}</span>'
    )

    page = (PAGE
            .replace("%%W%%", str(CANVAS_W)).replace("%%H%%", str(height))
            .replace("%%SVG%%", "".join(svg)).replace("%%LEGEND%%", legend)
            .replace("%%FONTS%%", font_faces_css()).replace("%%STACK%%", font_stack())
            .replace("%%FIT%%", tx["fit"]).replace("%%HINT%%", tx["hint"])
            .replace("%%DATA%%", json.dumps(details).replace("</", "<\\/"))
            .replace("%%TEXT%%", json.dumps(tx).replace("</", "<\\/")))

    html_frame(page, height + 255)
