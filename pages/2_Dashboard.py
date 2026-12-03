
import streamlit as st
import html
from datetime import datetime
from common import show_sidebar
from family_data import get_dashboard_stats, photo_data_uri, get_recent_activity, time_ago
from ui_components import welcome_overlay_html, buddy_html

# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="FamilyConnect | Dashboard",
    page_icon="🌳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================================================
# 2. AUTHENTICATION
# ==================================================

if not st.session_state.get("logged_in", False):
    st.switch_page("pages/1_Login.py")

user_name = html.escape(
    str(st.session_state.get("full_name", "Family Member"))
)

if st.session_state.pop("login_success_pending", False):
    # Animated welcome: Roo drops in, greets the user, leaves after ~3.5 s
    st.html(welcome_overlay_html(st.session_state.get("full_name", "Family Member")))

# ==================================================
# 3. SHARED SIDEBAR
# ==================================================

show_sidebar("dashboard")

# ==================================================
# 4. DASHBOARD DESIGN
# ==================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Playfair+Display:wght@500;600;700&display=swap');

.stApp {
    background:
        radial-gradient(ellipse at 5% 10%,rgba(35,100,69,.20),transparent 40%),
        linear-gradient(135deg,#071B16,#102C22 55%,#081A15);
    color:#F5EBD8;
    font-family:'Inter',sans-serif;
}

[data-testid="stHeader"] {
    background:transparent;
}

#MainMenu, footer {
    visibility:hidden;
}

[data-testid="stSidebarNav"] {
    display:none !important;
}

.block-container {
    max-width:1450px;
    padding:35px 40px 50px 40px;
}

/* MAIN BRAND */

.top-brand {
    color:#E5C47C;
    font-family:'Playfair Display',serif;
    font-size:30px;
    font-weight:700;
}

.top-subtitle {
    color:#91A498;
    font-size:11px;
    letter-spacing:2px;
    margin-top:7px;
}

/* WELCOME CARD */

.welcome-card {
    background:linear-gradient(115deg,#193A2A,#172C22);
    border:1px solid #385542;
    border-radius:18px;
    padding:35px;
    margin-top:30px;
    position:relative;
    overflow:hidden;
    animation:fadeIn .7s ease both;
}

.welcome-card:after {
    content:"🌳";
    position:absolute;
    right:45px;
    top:25px;
    font-size:90px;
    opacity:.12;
}

.welcome-title {
    color:#F5F7F5;
    font-size:clamp(24px,3vw,34px);
    font-weight:700;
}

.welcome-description {
    color:#B4C5B9;
    font-size:14px;
    line-height:1.8;
    margin-top:12px;
    max-width:650px;
}

.welcome-tag {
    display:inline-block;
    margin-top:20px;
    padding:8px 13px;
    background:rgba(220,185,117,.10);
    color:#E3C27F;
    border:1px solid rgba(220,185,117,.22);
    border-radius:20px;
    font-size:11px;
}

/* SECTION HEADINGS */

.section-heading {
    color:#F0F3EF;
    font-size:19px;
    font-weight:700;
    margin-top:35px;
    margin-bottom:17px;
}

/* STATISTICS */

.stat-card {
    background:#14271E;
    border:1px solid #2B4434;
    border-radius:15px;
    padding:22px;
    min-height:145px;
    transition:all .3s ease;
}

.stat-card:hover {
    transform:translateY(-4px);
    border-color:#B99B60;
    box-shadow:0 12px 30px rgba(0,0,0,.2);
}

.stat-icon {
    font-size:22px;
}

.stat-label {
    color:#A9B9AD;
    font-size:12px;
    margin-top:12px;
}

.stat-number {
    color:#E2BF78;
    font-size:34px;
    font-weight:800;
    margin-top:8px;
}

.stat-caption {
    color:#809487;
    font-size:11px;
    margin-top:4px;
}

/* FEATURE CARDS */

.feature-card {
    background:#14271E;
    border:1px solid #2B4434;
    border-radius:15px;
    padding:25px;
    min-height:175px;
    transition:all .3s ease;
}

.feature-card:hover {
    transform:translateY(-4px);
    border-color:#B99B60;
}

.feature-icon {
    font-size:30px;
}

.feature-title {
    color:#F0D59E;
    font-size:17px;
    font-weight:700;
    margin-top:13px;
}

.feature-description {
    color:#9DAFA2;
    font-size:12px;
    line-height:1.8;
    margin-top:9px;
}

/* PROGRESS */

.progress-card {
    background:#14271E;
    border:1px solid #2B4434;
    border-radius:15px;
    padding:25px;
}

.progress-step {
    padding:12px 0;
    border-bottom:1px solid #293C30;
    color:#C1CEC4;
    font-size:13px;
}

.progress-step:last-child {
    border-bottom:none;
}

.progress-number {
    display:inline-flex;
    width:25px;
    height:25px;
    align-items:center;
    justify-content:center;
    border-radius:50%;
    background:#284734;
    color:#E4C17C;
    margin-right:12px;
    font-size:11px;
    font-weight:700;
}

/* MAIN BUTTONS */

.stButton button {
    background:linear-gradient(110deg,#B88B43,#E6CD91) !important;
    color:#17291D !important;
    border:none !important;
    border-radius:10px !important;
    font-weight:700 !important;
    min-height:43px;
    transition:all .25s ease;
}

.stButton button:hover {
    background:#E8CA91 !important;
    transform:translateY(-2px);
}

hr {
    border-color:#304638 !important;
}

/* FOOTER */

.footer {
    text-align:center;
    color:#81958A;
    font-size:11px;
    letter-spacing:.7px;
    margin-top:45px;
    padding:20px;
}

/* SUBTLE PROFESSIONAL ANIMATION */

@keyframes fadeIn {
    from {
        opacity:0;
        transform:translateY(12px);
    }
    to {
        opacity:1;
        transform:translateY(0);
    }
}

</style>
""", unsafe_allow_html=True)

# ==================================================
# 5. LIVE DATA
# ==================================================

user_id = st.session_state.get("user_id")
stats = get_dashboard_stats(user_id)

profile_done = bool(stats["profile"])
members_done = stats["members"] > 0
connected_done = stats["connections"] > 0
invited_done = stats["invites_total"] > 0

journey = [
    ("Create your personal profile", "Add your photo and details", profile_done,
     "pages/3_My_Profile.py", "Open profile"),
    ("Add your family members", "Parents, grandparents, siblings…", members_done,
     "pages/5_Family_Tree.py", "Add members"),
    ("Connect family relationships", "Link relatives who have accounts", connected_done,
     "pages/7_Family_Invitations.py", "Connect"),
    ("Invite your relatives", "Send an invitation by email", invited_done,
     "pages/7_Family_Invitations.py", "Invite"),
]
steps_done = sum(1 for step in journey if step[2])
journey_pct = round(steps_done * 100 / len(journey))

next_step = next((step for step in journey if not step[2]), None)

# ==================================================
# 6. EXTRA STYLES (animations, ring, count-up)
# ==================================================

count_targets = {
    "m": stats["members"], "c": stats["connections"],
    "i": stats["pending_invites"], "p": stats["completeness"],
}
count_keyframes = "".join(
    f"@keyframes fcCount-{key} {{ to {{ --n: {value}; }} }}"
    for key, value in count_targets.items()
)

st.html("""
<style>
@property --n { syntax: '\\3c integer\\3e '; inherits: false; initial-value: 0; }
""" + count_keyframes + """
.dash-hero { display:flex; align-items:center; justify-content:space-between; gap:28px; flex-wrap:wrap;
  background: linear-gradient(135deg, rgba(36,86,62,.75), rgba(14,40,30,.85));
  border:1px solid rgba(229,196,124,.35); border-radius:24px; padding:34px 40px; position:relative; overflow:hidden;
  animation: dashIn .7s ease both; }
.dash-hero:before { content:""; position:absolute; width:420px; height:420px; right:-120px; top:-200px;
  background: radial-gradient(circle, rgba(229,196,124,.22), transparent 65%); animation: dashGlow 6s ease-in-out infinite alternate; }
.dash-hero h1 { margin:0 0 10px; font-size:38px; color:#F6EBD3; font-weight:800; }
.dash-hero p { margin:0 0 18px; color:#C4D3C6; font-size:16px; line-height:1.7; max-width:620px; }
.dash-wave { display:inline-block; transform-origin:70% 70%; animation: dashWave 2.2s ease-in-out infinite; }
.dash-chip { display:inline-block; border:1px solid rgba(229,196,124,.55); border-radius:30px; padding:9px 18px;
  font-size:12px; letter-spacing:1px; color:#E5C47C; background:rgba(229,196,124,.08); }
.ring-wrap { text-align:center; position:relative; z-index:1; }
.ring { --p:0; width:128px; height:128px; border-radius:50%; display:grid; place-items:center; margin:0 auto;
  background: conic-gradient(#E5C47C calc(var(--p) * 1%), rgba(255,255,255,.1) 0); animation: ringIn 1.4s ease both; }
.ring i { width:100px; height:100px; border-radius:50%; background:#0F2A20; display:grid; place-items:center;
  font-style:normal; font-size:28px; font-weight:800; color:#F0D59E; }
.ring-cap { margin-top:10px; font-size:11px; letter-spacing:1.6px; color:#91A498; }
@property --p { syntax:'\\3c number\\3e '; inherits:false; initial-value:0; }
@keyframes ringIn { from { --p:0; } }
.dash-stats { display:grid; grid-template-columns:repeat(4,1fr); gap:18px; margin-top:6px; }
.dash-stat { background:rgba(255,255,255,.045); border:1px solid rgba(229,196,124,.22); border-radius:20px; padding:22px;
  transition:transform .25s, border-color .25s, box-shadow .25s; animation: dashIn .7s ease both; }
.dash-stat:nth-child(2){animation-delay:.08s} .dash-stat:nth-child(3){animation-delay:.16s} .dash-stat:nth-child(4){animation-delay:.24s}
.dash-stat:hover { transform:translateY(-6px); border-color:rgba(229,196,124,.7); box-shadow:0 14px 34px rgba(0,0,0,.35); }
.dash-stat .ic { font-size:28px; }
.dash-stat .lb { color:#B8C9BA; font-size:13px; margin-top:12px; }
.dash-stat .nm { font-size:42px; font-weight:800; color:#E5C47C; line-height:1.15; counter-reset:num var(--n); --n:0; }
.dash-stat .nm:after { content: counter(num); }
.dash-stat .nm.m { animation: fcCount-m 1.5s ease-out forwards; } .dash-stat .nm.c { animation: fcCount-c 1.5s ease-out forwards; }
.dash-stat .nm.i { animation: fcCount-i 1.5s ease-out forwards; } .dash-stat .nm.p { animation: fcCount-p 1.5s ease-out forwards; }
.dash-stat .nm.p:after { content: counter(num) "%"; }
.dash-stat .cp { color:#7F9587; font-size:12px; }
.panel { background:rgba(255,255,255,.045); border:1px solid rgba(229,196,124,.22); border-radius:22px; padding:26px; height:100%; }
.panel h3 { margin:0 0 4px; color:#F0D59E; font-size:19px; }
.panel .sub { color:#8FA396; font-size:12.5px; margin-bottom:14px; }
.step { display:flex; align-items:center; gap:14px; padding:13px 14px; border-radius:14px; margin-top:9px;
  background:rgba(255,255,255,.04); border:1px solid transparent; transition:all .2s; }
.step:hover { border-color:rgba(229,196,124,.4); transform:translateX(4px); }
.step .dot { width:30px; height:30px; border-radius:50%; display:grid; place-items:center; font-weight:800; font-size:14px;
  border:2px solid #4B6657; color:#8FA396; flex:none; }
.step.done .dot { background:linear-gradient(135deg,#B88B43,#E6CD91); border-color:transparent; color:#17291D; }
.step .t { color:#F0E6D2; font-weight:600; font-size:14.5px; } .step .d { color:#8FA396; font-size:12px; }
.step.done .t { text-decoration:line-through; text-decoration-color:rgba(229,196,124,.5); color:#B8C6B8; }
.step.next { border-color:rgba(229,196,124,.6); background:rgba(229,196,124,.08); animation: nextPulse 2.4s ease-in-out infinite; }
.bd { display:flex; align-items:center; gap:13px; padding:11px 0; border-bottom:1px solid rgba(255,255,255,.07); }
.bd:last-child { border-bottom:0; }
.bd .day { width:50px; text-align:center; background:rgba(229,196,124,.12); border-radius:12px; padding:6px 0; color:#E5C47C; }
.bd .day b { display:block; font-size:19px; line-height:1.1; } .bd .day span { font-size:10px; letter-spacing:1px; }
.av { width:44px; height:44px; border-radius:50%; object-fit:cover; border:2px solid #E5C47C; flex:none; }
.av.ph { display:grid; place-items:center; background:linear-gradient(135deg,#2D8F62,#17503A); color:#F5EBD8; font-weight:800; font-size:16px; }
.faces { display:flex; flex-wrap:wrap; gap:14px; margin-top:6px; }
.face { text-align:center; width:76px; } .face .av { width:62px; height:62px; margin:0 auto; transition:transform .25s; }
.face:hover .av { transform:scale(1.12) rotate(-3deg); }
.face div.n { color:#F0E6D2; font-size:12.5px; margin-top:7px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.face div.r { color:#E5C47C; font-size:10.5px; }
.act { display:flex; gap:13px; align-items:center; padding:11px 0; border-bottom:1px solid rgba(255,255,255,.07); transition:transform .2s; }
.act:last-child { border-bottom:0; } .act:hover { transform:translateX(4px); }
.act-ic { width:38px; height:38px; border-radius:12px; display:grid; place-items:center; font-size:18px; flex:none;
  background:color-mix(in srgb, var(--c) 16%, transparent); border:1px solid color-mix(in srgb, var(--c) 45%, transparent); }
.act-tx div { color:#F0E6D2; font-size:14px; font-weight:600; } .act-tx span { color:#7F9587; font-size:12px; }
.empty { color:#8FA396; font-size:13.5px; line-height:1.7; padding:10px 0; }
@keyframes dashIn { from { opacity:0; transform:translateY(16px); } to { opacity:1; transform:none; } }
@keyframes dashGlow { from { transform:scale(1); } to { transform:scale(1.25); } }
@keyframes dashWave { 0%,60%,100% { transform:rotate(0); } 10%,30% { transform:rotate(16deg); } 20%,40% { transform:rotate(-10deg); } 50% { transform:rotate(10deg); } }
@keyframes nextPulse { 0%,100% { box-shadow:0 0 0 0 rgba(229,196,124,.0); } 50% { box-shadow:0 0 0 6px rgba(229,196,124,.12); } }
@media (max-width: 1000px) { .dash-stats { grid-template-columns:repeat(2,1fr); } }
@media (prefers-reduced-motion: reduce) { .dash-hero *, .dash-stat, .dash-stat *, .ring, .step { animation:none !important; } }
</style>
""")

# ==================================================
# 7. HEADER + WELCOME BANNER
# ==================================================

st.html("""
<div class="top-brand">🌳 FamilyConnect</div>
<div class="top-subtitle">PRESERVING ROOTS. CONNECTING GENERATIONS.</div>
""")

hour = datetime.now().hour
greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"

if next_step:
    hero_text = f"Your next step: <b style='color:#F0D59E'>{html.escape(next_step[0])}</b>. Every branch you add brings your family closer."
    hero_chip = f"✨ {steps_done} OF {len(journey)} STEPS COMPLETE"
else:
    hero_text = "Your family tree is up and running. Keep adding stories, photos and relatives to keep it growing."
    hero_chip = "🏆 ALL STEPS COMPLETE"

st.html(f"""
<div class="dash-hero">
  <div style="position:relative;z-index:1">
    <h1>{greeting}, {user_name} <span class="dash-wave">👋</span></h1>
    <p>{hero_text}</p>
    <span class="dash-chip">{hero_chip}</span>
  </div>
  <div class="ring-wrap">
    <div class="ring" style="--p:{journey_pct}"><i>{journey_pct}%</i></div>
    <div class="ring-cap">JOURNEY PROGRESS</div>
  </div>
</div>
""")

# ==================================================
# 8. LIVE STATISTICS
# ==================================================

st.html('<div class="section-heading">Your Family Overview</div>')

st.html(f"""
<div class="dash-stats">
  <div class="dash-stat"><div class="ic">👨‍👩‍👧‍👦</div><div class="lb">Family Members</div><div class="nm m"></div><div class="cp">People in your tree</div></div>
  <div class="dash-stat"><div class="ic">🔗</div><div class="lb">Connected Accounts</div><div class="nm c"></div><div class="cp">Relatives who joined</div></div>
  <div class="dash-stat"><div class="ic">✉️</div><div class="lb">Pending Invitations</div><div class="nm i"></div><div class="cp">Waiting for a reply</div></div>
  <div class="dash-stat"><div class="ic">⭐</div><div class="lb">Profile Complete</div><div class="nm p"></div><div class="cp">Photo, details &amp; about</div></div>
</div>
""")

# ==================================================
# 9. JOURNEY CHECKLIST + BIRTHDAYS / RECENT MEMBERS
# ==================================================

st.html('<div class="section-heading">Your Family Journey</div>')

left_col, right_col = st.columns([1.15, 1], gap="large")

with left_col:
    rows = ""
    next_marked = False
    for index, (title, desc, done, _page, _label) in enumerate(journey, start=1):
        css = "step done" if done else "step"
        if not done and not next_marked:
            css += " next"
            next_marked = True
        mark = "✓" if done else str(index)
        rows += (f'<div class="{css}"><div class="dot">{mark}</div>'
                 f'<div><div class="t">{html.escape(title)}</div><div class="d">{html.escape(desc)}</div></div></div>')
    st.html(f'<div class="panel"><h3>Build your family story</h3>'
            f'<div class="sub">Complete each step to grow your tree.</div>{rows}</div>')

    if next_step:
        if st.button(f"{next_step[4]} →", key="journey_cta", use_container_width=True):
            st.switch_page(next_step[3])

with right_col:
    ICONS = {"accepted": ("🤝", "#3DDC84"), "pending": ("✉️", "#E5C47C"),
             "member": ("🌱", "#6FD0C0"), "other": ("•", "#8FA396")}
    activity = get_recent_activity(user_id, 6)
    if activity:
        feed = ""
        for kind, text, when in activity:
            icon, color = ICONS.get(kind, ICONS["other"])
            feed += (f'<div class="act"><div class="act-ic" style="--c:{color}">{icon}</div>'
                     f'<div class="act-tx"><div>{html.escape(text)}</div>'
                     f'<span>{time_ago(when)}</span></div></div>')
    else:
        feed = '<div class="empty">Nothing yet. Add a family member or send an invitation and it will show up here. ✨</div>'
    st.html(f'<div class="panel"><h3>⚡ Recent Activity</h3>'
            f'<div class="sub">The latest changes in your family network.</div>{feed}</div>')

# ---------- people row: birthdays + recently added ----------

def avatar(person, css="av"):
    uri = photo_data_uri(person.get("photo_path"), 96)
    if uri:
        return f'<img class="{css}" src="{uri}" alt="">'
    initial = html.escape((person["name"] or "?")[:1].upper())
    return f'<div class="{css} ph">{initial}</div>'

st.html('<div class="section-heading">Your People</div>')
bd_col, face_col = st.columns(2, gap="large")

with bd_col:
    if stats["birthdays"]:
        items = ""
        for bday in stats["birthdays"]:
            when = "Today 🎉" if bday["days"] == 0 else f'in {bday["days"]} day{"s" if bday["days"] != 1 else ""}'
            items += (f'<div class="bd"><div class="day"><b>{bday["date"].strftime("%d")}</b>'
                      f'<span>{bday["date"].strftime("%b").upper()}</span></div>'
                      f'<div><div class="t" style="color:#F0E6D2;font-weight:700">{html.escape(bday["name"])}</div>'
                      f'<div style="color:#8FA396;font-size:12px">{html.escape(bday["relationship"])} · turns {bday["turning"]} · {when}</div></div></div>')
    else:
        items = '<div class="empty">Add dates of birth to your relatives and their birthdays will appear here. 🎂</div>'
    st.html(f'<div class="panel"><h3>🎂 Upcoming Birthdays</h3><div class="sub">Never miss a family celebration.</div>{items}</div>')

with face_col:
    if stats["recent"]:
        faces = "".join(
            f'<div class="face">{avatar(p)}<div class="n">{html.escape(p["name"].split()[0])}</div>'
            f'<div class="r">{html.escape(p["relationship"])}</div></div>' for p in stats["recent"])
        recent_html = f'<div class="faces">{faces}</div>'
    else:
        recent_html = '<div class="empty">No relatives yet. Add your first family member to see their face here. 🌱</div>'
    st.html(f'<div class="panel"><h3>👪 Recently Added</h3><div class="sub">Latest faces in your tree.</div>{recent_html}</div>')

# ==================================================
# 10. QUICK ACCESS
# ==================================================

st.html('<div class="section-heading">Explore FamilyConnect</div>')

col1, col2, col3 = st.columns(3, gap="large")

features = [
    (col1, "🌳", "My Family Tree", "See your relatives as an interactive tree with profile photos.",
     "Open Family Tree →", "quick_tree", "pages/5_Family_Tree.py"),
    (col2, "👤", "My Personal Profile", "Upload your photo and become the root of your family tree.",
     "Edit My Profile →", "quick_profile", "pages/3_My_Profile.py"),
    (col3, "✉️", "Invite Relatives", "Invite family by email. When they accept, they appear in your tree.",
     "Send Invitations →", "quick_invite", "pages/7_Family_Invitations.py"),
]

for column, icon, title, text, label, key, page in features:
    with column:
        st.html(f"""
        <div class="feature-card">
            <div class="feature-icon">{icon}</div>
            <div class="feature-title">{title}</div>
            <div class="feature-description">{text}</div>
        </div>
        """)
        if st.button(label, key=key, use_container_width=True):
            st.switch_page(page)

# ==================================================
# 11. FOOTER + ROO THE DASHBOARD BUDDY
# ==================================================

st.html("""
<div class="footer">
    FAMILYCONNECT © 2026
    <br><br>
    PRESERVING ROOTS. CONNECTING GENERATIONS.
</div>
""")

first_name = str(st.session_state.get("full_name", "friend")).split()[0]
tips = [
    f"Hi {first_name}! I'm Roo 🌳 Nice to see you!",
    (f"Next up: {next_step[0].lower()}!" if next_step else "Your tree looks great! 🎉"),
    "Tip: add photos so relatives are easy to spot 📸",
]
st.html(buddy_html(tips))
