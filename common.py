"""Shared FamilyConnect sidebar.

This is a drop-in replacement for the existing common.py. Existing pages can
continue calling show_sidebar("dashboard"), show_sidebar("profile"), etc.
"""

import base64
import io
import os

import streamlit as st

from theme import apply_theme
from i18n import apply_language, language_selector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

NAV_SECTIONS = [
    ("HOME", [
        ("dashboard", "Dashboard", "dashboard", "⌂", "pages/2_Dashboard.py"),
    ]),
    ("MY FAMILY", [
        ("profile", "My Profile", "person", "♙", "pages/3_My_Profile.py"),
        ("tree", "Family Tree", "account_tree", "♧", "pages/5_Family_Tree.py"),
        ("setup", "Family Setup", "settings_accessibility", "♟", "pages/6_Family_Setup.py"),
    ]),
    ("CONNECTIONS", [
        ("invitations", "Sent Invitations", "outgoing_mail", "✉", "pages/7_Family_Invitations.py"),
        ("accept_invitation", "Received Invitations", "mark_email_read", "✓", "pages/8_Accept_Invitation.py"),
    ]),
]

SESSION_KEYS = [
    "logged_in", "user_id", "full_name", "email",
    "login_success_pending", "person_id", "family_id",
]

SIDEBAR_CSS = """
<style>
[data-testid="stSidebarNav"] { display: none !important; }

section[data-testid="stSidebar"] {
    background: #10271F !important;
    border-right: 1px solid rgba(232, 213, 173, .12);
    min-width: 260px !important;
    max-width: 260px !important;
}
section[data-testid="stSidebar"] > div:first-child { padding-top: 0 !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding: .15rem .65rem .75rem .65rem;
    scrollbar-width: thin;
    scrollbar-color: rgba(232, 213, 173, .25) transparent;
}
section[data-testid="stSidebar"] [data-testid="stElementContainer"] { padding: 0 3px; }
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: .42rem !important; }
section[data-testid="stSidebar"] [data-testid="stMarkdown"] { margin-bottom: 0 !important; }
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { padding: 0 !important; }

/* Brand */
.fc-brand-wrap {
    display: flex; align-items: center; gap: 11px;
    padding: 5px 7px 15px; margin-bottom: 10px;
    border-bottom: 1px solid rgba(255,255,255,.09);
}
.fc-logo {
    width: 38px; height: 38px; flex: 0 0 38px;
    display: grid; place-items: center; border-radius: 11px;
    color: #14291F; background: #E8D5AD; font-size: 20px;
}
.fc-brand {
    color: #F4F0E7; font-family: 'Plus Jakarta Sans', 'Noto Sans Telugu', sans-serif;
    font-size: 17px; line-height: 1.2; font-weight: 750;
}
.fc-tagline {
    color: #A9B8AD; font-family: 'Plus Jakarta Sans', 'Noto Sans Telugu', sans-serif;
    font-size: 9px; letter-spacing: 1.15px; margin-top: 4px;
}

/* Navigation groups */
.fc-heading {
    color: #91A69A; font-family: 'Plus Jakarta Sans', 'Noto Sans Telugu', sans-serif;
    font-size: 10px; font-weight: 700; letter-spacing: 1.35px;
    margin: 17px 8px 11px !important;
    padding: 0 0 3px; line-height: 1.5; display: block;
}
section[data-testid="stSidebar"] .stButton { margin: 0 0 5px !important; }
section[data-testid="stSidebar"] .stButton > button {
    min-height: 40px; height: 40px; width: 100%;
    justify-content: flex-start !important; text-align: left !important;
    padding: 0 11px !important; border-radius: 8px !important;
    font-family: 'Plus Jakarta Sans', 'Noto Sans Telugu', sans-serif !important;
    font-size: 12.5px !important; font-weight: 550 !important;
    letter-spacing: 0 !important; box-shadow: none !important;
    transition: background .16s ease, color .16s ease, border-color .16s ease !important;
}
section[data-testid="stSidebar"] .stButton > button p,
section[data-testid="stSidebar"] .stButton > button > div {
    justify-content: flex-start !important; text-align: left !important;
    margin: 0 !important;
}
section[data-testid="stSidebar"] .stButton > button span[data-testid="stIconMaterial"] {
    font-size: 19px !important; margin-right: 7px;
}
section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
    color: #D1DCD4 !important; background: transparent !important;
    border: 1px solid transparent !important;
}
section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
    color: #F4F0E7 !important; background: rgba(255,255,255,.065) !important;
    border-color: rgba(255,255,255,.07) !important;
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    color: #F2DEB7 !important; background: rgba(232,213,173,.12) !important;
    border: 1px solid rgba(232,213,173,.20) !important;
    box-shadow: inset 3px 0 0 #D9BD83 !important;
    font-weight: 700 !important;
}
section[data-testid="stSidebar"] .stButton > button:focus-visible {
    outline: 2px solid rgba(232,213,173,.65) !important; outline-offset: 2px;
}

/* Account area */
.fc-divider { height: 1px; background: rgba(255,255,255,.10); margin: 17px 4px 12px; }
.fc-user { display: flex; align-items: center; gap: 10px; padding: 7px 5px 9px; }
.fc-avatar-wrap { position: relative; flex: 0 0 38px; }
.fc-avatar {
    display: block; width: 38px; height: 38px; border-radius: 50%;
    object-fit: cover; border: 1px solid rgba(232,213,173,.55);
}
.fc-avatar.ph {
    display: grid; place-items: center; color: #F4F0E7;
    background: #315B48; font-size: 15px; font-weight: 700;
}
.fc-online {
    position: absolute; right: 0; bottom: 0; width: 9px; height: 9px;
    border-radius: 50%; background: #70C99A; border: 2px solid #10271F;
}
.fc-user-info { min-width: 0; }
.fc-user-name {
    color: #F4F0E7; font-family: 'Plus Jakarta Sans', 'Noto Sans Telugu', sans-serif;
    font-size: 12px; font-weight: 700; white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis;
}
.fc-user-mail {
    color: #A9B8AD; font-family: 'Plus Jakarta Sans', 'Noto Sans Telugu', sans-serif;
    font-size: 10px; margin-top: 3px; white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis;
}
section[data-testid="stSidebar"] .st-key-fc_signout { margin-top: 3px; }
section[data-testid="stSidebar"] .st-key-fc_signout button {
    min-height: 36px; height: 36px; color: #E6B6AE !important;
    background: transparent !important; border: 1px solid rgba(230,182,174,.22) !important;
    border-radius: 8px !important; font-size: 12px !important;
    box-shadow: none !important;
}
section[data-testid="stSidebar"] .st-key-fc_signout button:hover {
    color: #F3D0C9 !important; background: rgba(230,182,174,.08) !important;
    border-color: rgba(230,182,174,.42) !important;
}
.fc-footer {
    color: #71877A; text-align: center; font-family: 'Plus Jakarta Sans', 'Noto Sans Telugu', sans-serif;
    font-size: 9px; letter-spacing: .7px; padding: 12px 4px 2px;
}

@media (max-width: 700px) {
    section[data-testid="stSidebar"] { min-width: 250px !important; max-width: 250px !important; }
}
@media (prefers-reduced-motion: reduce) {
    section[data-testid="stSidebar"] * { transition: none !important; }
}
</style>
"""


def _photo_uri(photo_path, size=96):
    """Return a small square JPEG data URI for an existing profile photo."""
    if not photo_path:
        return None

    candidates = []
    if os.path.isabs(photo_path):
        candidates.append(photo_path)
    else:
        candidates.extend([
            os.path.join(BASE_DIR, photo_path),
            os.path.join(BASE_DIR, "pages", photo_path),
            os.path.join(BASE_DIR, "pages", "uploads", "profile_photos", os.path.basename(photo_path)),
            os.path.join(BASE_DIR, "uploads", "profile_photos", os.path.basename(photo_path)),
        ])

    full_path = next((path for path in candidates if os.path.isfile(path)), None)
    if not full_path:
        return None

    try:
        from PIL import Image
        with Image.open(full_path) as image:
            image = image.convert("RGB")
            side = min(image.size)
            left = (image.width - side) // 2
            top = (image.height - side) // 2
            image = image.crop((left, top, left + side, top + side))
            image = image.resize((size, size))
            buffer = io.BytesIO()
            image.save(buffer, format="JPEG", quality=85)
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        return f"data:image/jpeg;base64,{encoded}"
    except Exception:
        return None


@st.cache_data(ttl=20, show_spinner=False)
def _sidebar_data(user_id, email):
    """Fetch the signed-in user's photo and pending invitation count."""
    result = {"photo": None, "pending": 0}
    if not user_id:
        return result

    connection = None
    cursor = None
    try:
        from database import get_connection
        connection = get_connection()
        if connection is None:
            return result

        cursor = connection.cursor()
        cursor.execute(
            "SELECT photo_path FROM family_profiles WHERE user_id = %s",
            (user_id,),
        )
        profile_row = cursor.fetchone()
        if profile_row:
            result["photo"] = _photo_uri(profile_row[0])

        if email:
            cursor.execute(
                "SELECT COUNT(*) FROM family_invitations "
                "WHERE invitee_email = %s AND status = 'pending'",
                (email,),
            )
            pending_row = cursor.fetchone()
            result["pending"] = int(pending_row[0] or 0) if pending_row else 0
    except Exception:
        # Sidebar must not prevent the rest of the application from loading.
        pass
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None:
            connection.close()

    return result


@st.cache_data(ttl=20, show_spinner=False)
def _admin_role(user_id):
    """'developer' / 'admin' for administrators, otherwise None."""
    try:
        from admin_data import get_admin_role
        return get_admin_role(user_id)
    except Exception:
        return None


def _nav_button(label, material_icon, fallback_icon, key, active, page):
    """Render a navigation item and route only when it is clicked."""
    button_type = "primary" if active else "secondary"
    try:
        clicked = st.button(
            label,
            key=key,
            type=button_type,
            icon=f":material/{material_icon}:",
            use_container_width=True,
        )
    except TypeError:
        clicked = st.button(
            f"{fallback_icon}  {label}",
            key=key,
            type=button_type,
            use_container_width=True,
        )

    if clicked:
        st.switch_page(page)


def show_sidebar(active_page):
    """Render the shared sidebar without changing page-level functionality."""
    apply_theme()
    apply_language()
    st.markdown(SIDEBAR_CSS, unsafe_allow_html=True)

    user_name = str(st.session_state.get("full_name") or "Family Member")
    email = str(st.session_state.get("email") or "")
    user_id = st.session_state.get("user_id")
    info = _sidebar_data(user_id, email)

    # Escape values before inserting them into the small profile HTML block.
    safe_name = (user_name.replace("&", "&amp;")
                 .replace("<", "&lt;").replace(">", "&gt;")
                 .replace('"', "&quot;").replace("'", "&#x27;"))
    safe_email = (email.replace("&", "&amp;")
                  .replace("<", "&lt;").replace(">", "&gt;")
                  .replace('"', "&quot;").replace("'", "&#x27;"))

    with st.sidebar:
        st.markdown(
            """
            <div class="fc-brand-wrap">
                <div class="fc-logo">🌳</div>
                <div>
                    <div class="fc-brand">FamilyConnect</div>
                    <div class="fc-tagline">YOUR FAMILY. YOUR STORY.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        nav_sections = list(NAV_SECTIONS)
        if _admin_role(user_id):
            nav_sections.append((
                "ADMINISTRATION",
                [("admin", "Admin Console", "admin_panel_settings", "⚙", "pages/10_Admin.py")],
            ))

        for heading, items in nav_sections:
            st.markdown(f'<div class="fc-heading">{heading}</div>', unsafe_allow_html=True)
            for key, label, material, fallback, page in items:
                display_label = label
                if key == "accept_invitation" and info["pending"]:
                    display_label = f"{label}  ·  {info['pending']}"
                _nav_button(
                    display_label, material, fallback,
                    f"fc_{key}", active_page == key, page,
                )

        st.markdown('<div class="fc-divider"></div>', unsafe_allow_html=True)

        if info["photo"]:
            avatar_html = f'<img class="fc-avatar" src="{info["photo"]}" alt="Profile photo">'
        else:
            initial = safe_name[:1].upper() or "?"
            avatar_html = f'<div class="fc-avatar ph">{initial}</div>'

        st.markdown(
            f"""
            <div class="fc-user">
                <div class="fc-avatar-wrap">{avatar_html}<span class="fc-online"></span></div>
                <div class="fc-user-info">
                    <div class="fc-user-name">{safe_name}</div>
                    <div class="fc-user-mail">{safe_email or 'Active session'}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        try:
            signed_out = st.button(
                "Sign Out", key="fc_signout", icon=":material/logout:",
                use_container_width=True,
            )
        except TypeError:
            signed_out = st.button(
                "↪  Sign Out", key="fc_signout", use_container_width=True,
            )

        if signed_out:
            for session_key in SESSION_KEYS:
                st.session_state.pop(session_key, None)
            _sidebar_data.clear()
            _admin_role.clear()
            st.switch_page("pages/1_Login.py")

        st.markdown('<div style="margin-top:8px"></div>', unsafe_allow_html=True)
        language_selector("sidebar")
        st.markdown('<div class="fc-footer">FAMILYCONNECT · 2026</div>', unsafe_allow_html=True)
