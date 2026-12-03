
import html
from pathlib import Path

import pandas as pd
import streamlit as st

import admin_data as ad
from common import show_sidebar

BASE_DIR = Path(__file__).resolve().parent.parent

# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="FamilyConnect | Admin Console",
    page_icon="🌳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================================================
# 2. AUTHENTICATION + ADMIN AUTHORISATION
# ==================================================

if not st.session_state.get("logged_in", False):
    st.switch_page("pages/1_Login.py")

user_id = st.session_state.get("user_id")
user_email = str(st.session_state.get("email", ""))
role = ad.get_admin_role(user_id)

# ==================================================
# 3. DESIGN
# ==================================================

CSS = """
<style>
.stApp {
    background:
        radial-gradient(ellipse at 5% 10%,rgba(35,100,69,.20),transparent 40%),
        linear-gradient(135deg,#071B16,#102C22 55%,#081A15);
    color:#F5EBD8;
}
[data-testid="stHeader"] { background:transparent; }
#MainMenu, footer { visibility:hidden; }
[data-testid="stSidebarNav"] { display:none !important; }
.block-container { max-width:1450px; padding:35px 40px 50px 40px; }

.adm-top { display:flex; justify-content:space-between; align-items:flex-end; gap:20px; flex-wrap:wrap; }
.adm-brand { color:#E5C47C; font-size:30px; font-weight:800; }
.adm-sub { color:#91A498; font-size:11px; letter-spacing:2px; margin-top:7px; }
.adm-badge {
    display:inline-block; padding:7px 14px; border-radius:20px; font-size:11px; font-weight:700;
    background:rgba(220,185,117,.10); color:#E3C27F; border:1px solid rgba(220,185,117,.30);
}
.adm-badge.dev { background:rgba(61,160,108,.14); color:#8FE0B4; border-color:rgba(112,201,154,.40); }

.adm-heading { color:#E5C47C; font-size:21px; font-weight:700; margin:26px 0 12px; }
.adm-note { color:#A9B9AD; font-size:13px; line-height:1.7; }

.adm-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(215px,1fr)); gap:16px; margin-top:8px; }
.adm-card {
    background:linear-gradient(115deg,#193A2A,#172C22); border:1px solid #385542;
    border-radius:16px; padding:20px 22px; transition:transform .2s ease, border-color .2s ease;
}
.adm-card:hover { transform:translateY(-3px); border-color:rgba(229,196,124,.55); }
.adm-card .ico { font-size:22px; }
.adm-card .num { color:#F5F7F5; font-size:32px; font-weight:800; margin-top:6px; line-height:1.1; }
.adm-card .lbl { color:#B4C5B9; font-size:12px; margin-top:6px; letter-spacing:.3px; }
.adm-card .hint { color:#E3C27F; font-size:11px; margin-top:8px; }
.adm-card.warn { border-color:rgba(230,182,174,.45); }

.adm-panel {
    background:rgba(20,39,30,.94); border:1px solid #2B4434;
    border-radius:16px; padding:20px 22px; margin-top:10px;
}
.adm-kv { display:flex; justify-content:space-between; gap:14px; padding:8px 0; border-bottom:1px solid #263B2F; font-size:13px; }
.adm-kv:last-child { border-bottom:none; }
.adm-kv span:first-child { color:#91A498; }
.adm-kv span:last-child { color:#F5EBD8; font-weight:600; text-align:right; word-break:break-word; }

.adm-danger-title { color:#E6B6AE; font-weight:700; font-size:14px; }

/* section switcher */
div[data-testid="stRadio"] div[role="radiogroup"] { flex-wrap:wrap; gap:8px; }
div[data-testid="stRadio"] label {
    background:#142A20; border:1px solid #2B4434; border-radius:10px;
    padding:8px 16px; cursor:pointer; transition:all .16s ease;
}
div[data-testid="stRadio"] label > div:first-child { display:none; }
div[data-testid="stRadio"] label:hover { border-color:rgba(229,196,124,.55); }
div[data-testid="stRadio"] label:has(input:checked) {
    background:rgba(232,213,173,.14); border-color:#D9BD83; box-shadow:inset 0 -3px 0 #D9BD83;
}
div[data-testid="stRadio"] label p { font-size:13px; font-weight:600; color:#E8E2D2; }

/* inputs + buttons */
.stTextInput label, .stTextArea label, .stDateInput label, .stSelectbox label, .stNumberInput label {
    color:#DCE6DE !important;
}
.stTextInput input, .stTextArea textarea, .stNumberInput input {
    background:#1A3025 !important; color:#F5F7F5 !important;
    border:1px solid #385542 !important; border-radius:9px !important;
}
.stSelectbox div[data-baseweb="select"] > div {
    background:#1A3025 !important; border-color:#385542 !important; color:#F5F7F5 !important;
}
.stButton button, .stFormSubmitButton button {
    background:linear-gradient(110deg,#B88B43,#E6CD91) !important; color:#17291D !important;
    border:none !important; border-radius:10px !important; font-weight:700 !important; min-height:42px;
}
.stButton button:hover, .stFormSubmitButton button:hover { filter:brightness(1.07); }
.st-key-danger_zone .stFormSubmitButton button,
[class*="st-key-danger"] .stFormSubmitButton button {
    background:linear-gradient(110deg,#8E3B33,#C0584B) !important; color:#FFF1EE !important;
}
[data-testid="stExpander"] { background:rgba(20,39,30,.6); border:1px solid #2B4434 !important; border-radius:12px; }
[data-testid="stImage"] img { border-radius:50%; border:3px solid #D9B875; object-fit:cover; }
hr { border-color:#293C30 !important; }
</style>
"""

# ==================================================
# 4. ACCESS GATE
# ==================================================

if not ad.admin_tables_ready():
    show_sidebar("dashboard")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="adm-brand">Admin Console</div>', unsafe_allow_html=True)
    st.warning(
        "The admin tables have not been created yet. In a terminal, from the project "
        "folder, run:  `python admin_setup.py your-email@example.com`"
    )
    st.stop()

if role is None:
    if not st.session_state.get("_adm_denied_logged"):
        ad.log_denied_access(user_id, user_email)
        st.session_state["_adm_denied_logged"] = True
    show_sidebar("dashboard")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="adm-brand">Restricted area</div>', unsafe_allow_html=True)
    st.error("Your account does not have administrator access.")
    st.page_link("pages/2_Dashboard.py", label="Back to dashboard", icon=":material/home:")
    st.stop()

ADMIN = {"user_id": user_id, "email": user_email, "role": role}
IS_DEV = role == "developer"

show_sidebar("admin")
st.markdown(CSS, unsafe_allow_html=True)


# ==================================================
# 5. UI HELPERS
# ==================================================

def esc(value):
    return html.escape(str(value))


def nz(value):
    """Convert pandas NaN/NaT to None."""
    if value is None:
        return None
    try:
        return None if pd.isna(value) else value
    except (TypeError, ValueError):
        return value


def fmt(value):
    value = nz(value)
    if value is None:
        return "—"
    if hasattr(value, "strftime"):
        return value.strftime("%d %b %Y, %H:%M") if hasattr(value, "hour") else value.strftime("%d %b %Y")
    return str(value)


def flash(message, kind="success"):
    st.session_state["_adm_flash"] = (kind, message)


def show_flash():
    pending = st.session_state.pop("_adm_flash", None)
    if pending:
        getattr(st, pending[0])(pending[1])


def run(action, *args, ok="Done."):
    """Run an admin action, show errors safely, flash success and refresh."""
    try:
        result = action(*args)
    except ad.AdminError as error:
        st.error(str(error))
        return
    except Exception as error:
        st.error(f"Unexpected error: {error}")
        return
    flash(ok(result) if callable(ok) else ok)
    st.rerun()


def show_table(df, height=360):
    if df is None or df.empty:
        st.info("No records found.")
        return
    view = df.copy()
    view.columns = [c.replace("_", " ").title() for c in view.columns]
    st.dataframe(view, use_container_width=True, hide_index=True, height=height)


def pick(df, id_col, label, key, prompt="Select a record"):
    """Selectbox over a dataframe; returns the chosen row (dict) or None."""
    if df is None or df.empty:
        return None
    lookup = {int(row[id_col]): row.to_dict() for _, row in df.iterrows()}
    chosen = st.selectbox(prompt, list(lookup), format_func=lambda i: label(lookup[i]), key=key)
    return lookup[chosen]


def kv(rows):
    body = "".join(f"<div class='adm-kv'><span>{esc(k)}</span><span>{esc(v)}</span></div>" for k, v in rows)
    st.markdown(f"<div class='adm-panel'>{body}</div>", unsafe_allow_html=True)


def heading(text):
    st.markdown(f"<div class='adm-heading'>{esc(text)}</div>", unsafe_allow_html=True)


def danger(key, title, note, button, action, *args, ok="Deleted."):
    """Destructive action: developer only, typed confirmation required."""
    if not IS_DEV:
        st.caption("🔒 Deleting is restricted to the developer account.")
        return
    with st.expander(f"⚠️ {title}"):
        st.markdown(f"<div class='adm-note'>{note}</div>", unsafe_allow_html=True)
        with st.form(f"danger_{key}"):
            typed = st.text_input("Type DELETE to confirm", key=f"{key}_confirm")
            go = st.form_submit_button(button, use_container_width=True)
        if go:
            if typed.strip() != "DELETE":
                st.error("Confirmation text does not match.")
            else:
                run(action, *args, ok=ok)


def search_box(label, key):
    return st.text_input(label, key=key, placeholder="Search…", label_visibility="collapsed")


def csv_button(df, name, key):
    if df is not None and not df.empty:
        st.download_button("Download CSV", df.to_csv(index=False).encode("utf-8"),
                           file_name=name, mime="text/csv", key=key)


def photo_path(path):
    if not path:
        return None
    for candidate in (BASE_DIR / path, BASE_DIR / "uploads" / "profile_photos" / Path(path).name):
        if candidate.is_file():
            return str(candidate)
    return None


# ==================================================
# 6. HEADER
# ==================================================

badge_class = "adm-badge dev" if IS_DEV else "adm-badge"
badge_text = "DEVELOPER · FULL ACCESS" if IS_DEV else "ADMINISTRATOR"

st.markdown(f"""
<div class="adm-top">
    <div>
        <div class="adm-brand">Admin Console</div>
        <div class="adm-sub">FAMILYCONNECT · RESTRICTED AREA</div>
    </div>
    <div>
        <span class="{badge_class}">{badge_text}</span>
        <span class="adm-note" style="margin-left:12px;">{esc(user_email)}</span>
    </div>
</div>
""", unsafe_allow_html=True)

SECTIONS = ["Overview", "Users", "Families", "People", "Relationships",
            "Invitations", "Password Resets", "Audit Log"]
if IS_DEV:
    SECTIONS += ["Data & Export", "Administrators"]

st.write("")
section = st.radio("Section", SECTIONS, horizontal=True, key="adm_section",
                   label_visibility="collapsed")
show_flash()


# ==================================================
# 7. SECTIONS
# ==================================================

def section_overview():
    s = ad.overview_stats()

    cards = [
        ("👤", s["users"], "Registered users", f"+{s['new_users_7d']} in the last 7 days", False),
        ("🌳", s["families"], "Families", "", False),
        ("👪", s["people"], "Family members", "", False),
        ("🔗", s["relationships"], "Relationships", "", False),
        ("⏳", s["pending_relationships"], "Awaiting confirmation", "Pending relationships", s["pending_relationships"] > 0),
        ("✉️", s["pending_invites"], "Pending invitations", "", False),
        ("🔑", s["active_resets"], "Active reset links", "Unused and not expired", False),
        ("🛡️", s["admins"], "Administrators", "", False),
    ]
    items = "".join(
        f"<div class='adm-card{' warn' if warn else ''}'><div class='ico'>{ico}</div>"
        f"<div class='num'>{num:,}</div><div class='lbl'>{esc(lbl)}</div>"
        f"{f'<div class=hint>{esc(hint)}</div>' if hint else ''}</div>"
        for ico, num, lbl, hint, warn in cards
    )
    st.markdown(f"<div class='adm-grid'>{items}</div>", unsafe_allow_html=True)

    left, right = st.columns([3, 2])
    with left:
        heading("New accounts · last 30 days")
        st.area_chart(ad.signups_last_30_days(), color="#E5C47C", height=250)
    with right:
        heading("Invitations by status")
        st.bar_chart(ad.invitation_status_counts(), color="#70C99A", height=250)

    left, right = st.columns(2)
    with left:
        heading("Newest accounts")
        show_table(ad.list_users().head(8)[["full_name", "email", "created_at"]], height=320)
    with right:
        heading("Recent admin activity")
        audit = ad.list_audit(limit=8)
        show_table(audit[["created_at", "admin_email", "action", "target_type"]]
                   if not audit.empty else audit, height=320)


def section_users():
    heading("Users")
    df = ad.list_users(search_box("Search users", "u_search"))
    show_table(df[["user_id", "full_name", "email", "created_at", "family_links", "admin_role"]]
               if not df.empty else df)
    if IS_DEV:
        csv_button(df, "users.csv", "u_csv")

    row = pick(df, "user_id", lambda r: f"#{r['user_id']} · {r['full_name']} · {r['email']}", "u_pick",
               "Select an account to manage")
    if not row:
        return

    uid = int(row["user_id"])
    profile = ad.get_profile(uid) or {}
    left, right = st.columns([3, 2])

    with left:
        heading("Edit account")
        with st.form(f"u_edit_{uid}"):
            name = st.text_input("Full name", value=row["full_name"])
            email = st.text_input("E-mail address", value=row["email"])
            saved = st.form_submit_button("Save changes", use_container_width=True)
        if saved:
            run(ad.update_user, ADMIN, uid, name, email, ok="Account updated.")

    with right:
        heading("Account details")
        photo = photo_path(profile.get("photo_path"))
        if photo:
            st.image(photo, width=110)
        kv([
            ("User ID", uid),
            ("Joined", fmt(row["created_at"])),
            ("Family links", row["family_links"]),
            ("Admin role", nz(row["admin_role"]) or "None"),
            ("Phone", profile.get("phone_number") or "—"),
            ("Date of birth", fmt(profile.get("date_of_birth"))),
            ("Family identity", profile.get("family_identity") or "—"),
        ])

    heading("Security")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Revoke pending password-reset links", key=f"u_revoke_{uid}", use_container_width=True):
            run(ad.revoke_user_resets, ADMIN, uid, ok=lambda n: f"{n} reset link(s) revoked.")
    with col2:
        if IS_DEV:
            with st.expander("Set a new password"):
                with st.form(f"u_pw_{uid}"):
                    pw = st.text_input("New password (min. 8 characters)", type="password")
                    go = st.form_submit_button("Replace password", use_container_width=True)
                if go:
                    run(ad.set_user_password, ADMIN, uid, pw, ok="Password replaced.")
        else:
            st.caption("🔒 Setting passwords is restricted to the developer account.")

    impact = ad.user_impact(uid)
    danger(
        f"user_{uid}", "Delete this account",
        f"Permanently deletes <b>{esc(row['full_name'])}</b>. This also removes the "
        f"<b>{impact['families_owned']}</b> family(ies) they created "
        f"(<b>{impact['people_in_owned_families']}</b> family members, with all relationships and "
        f"invitations). They are linked to <b>{impact['memberships']}</b> family tree(s). "
        "This cannot be undone.",
        "Delete account permanently", ad.delete_user, ADMIN, uid, ok="Account deleted.",
    )


def section_families():
    heading("Families")
    df = ad.list_families(search_box("Search families", "f_search"))
    show_table(df)

    row = pick(df, "family_id", lambda r: f"#{r['family_id']} · {r['family_name']} ({r['members']} members)",
               "f_pick", "Select a family to manage")
    if not row:
        return

    fid = int(row["family_id"])
    left, right = st.columns([3, 2])
    with left:
        heading("Rename family")
        with st.form(f"f_edit_{fid}"):
            name = st.text_input("Family name", value=row["family_name"])
            saved = st.form_submit_button("Save changes", use_container_width=True)
        if saved:
            run(ad.rename_family, ADMIN, fid, name, ok="Family renamed.")
    with right:
        heading("Family details")
        kv([("Family ID", fid), ("Created by", f"{row['created_by'] or '—'}"),
            ("Created", fmt(row["created_at"])), ("Members", row["members"]),
            ("Relationships", row["relationships"]), ("Invitations", row["invitations"])])

    heading("Members of this family")
    members = ad.list_people(family_id=fid)
    show_table(members[["person_id", "full_name", "email", "date_of_birth",
                        "is_family_creator", "account_user_id"]]
               if not members.empty else members, height=280)

    danger(
        f"family_{fid}", "Delete this family",
        f"Permanently deletes <b>{esc(row['family_name'])}</b> with its <b>{row['members']}</b> members, "
        f"<b>{row['relationships']}</b> relationships and <b>{row['invitations']}</b> invitations. "
        "User accounts are kept. This cannot be undone.",
        "Delete family permanently", ad.delete_family, ADMIN, fid, ok="Family deleted.",
    )


def section_people():
    heading("Family members")
    families = ad.list_families()
    options = {0: "All families"}
    if not families.empty:
        options.update({int(r["family_id"]): r["family_name"] for _, r in families.iterrows()})

    col1, col2 = st.columns([1, 2])
    with col1:
        family_id = st.selectbox("Family", list(options), format_func=options.get, key="p_family")
    with col2:
        search = search_box("Search members", "p_search")

    df = ad.list_people(family_id or None, search)
    show_table(df.drop(columns=["family_id"], errors="ignore") if not df.empty else df)

    row = pick(df, "person_id", lambda r: f"#{r['person_id']} · {r['full_name']} · {r['family_name']}",
               "p_pick", "Select a member to manage")
    if not row:
        return

    pid = int(row["person_id"])
    heading("Edit member")
    with st.form(f"p_edit_{pid}"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Full name", value=row["full_name"])
        email = c2.text_input("E-mail", value=nz(row["email"]) or "")
        c3, c4, c5 = st.columns(3)
        dob_value = nz(row["date_of_birth"])
        dob = c3.text_input("Date of birth (YYYY-MM-DD)", value=dob_value.strftime("%Y-%m-%d") if dob_value else "")
        gender = c4.text_input("Gender", value=nz(row["gender"]) or "")
        phone = c5.text_input("Phone number", value=nz(row["phone_number"]) or "")
        about = st.text_area("About", value=ad.get_person_about(pid))
        saved = st.form_submit_button("Save changes", use_container_width=True)
    if saved:
        run(ad.update_person, ADMIN, pid, name, email, dob, gender, phone, about, ok="Member updated.")

    danger(
        f"person_{pid}", "Delete this member",
        f"Removes <b>{esc(row['full_name'])}</b> from <b>{esc(row['family_name'])}</b> together with "
        "their relationships and invitations they sent. Their user account (if any) is kept.",
        "Delete member permanently", ad.delete_person, ADMIN, pid, ok="Member deleted.",
    )


def section_relationships():
    heading("Relationships")
    status = st.selectbox("Status", ["All"] + ad.RELATIONSHIP_STATUSES, key="r_status")
    df = ad.list_relationships(None if status == "All" else status)
    show_table(df)

    row = pick(df, "relationship_id",
               lambda r: f"#{r['relationship_id']} · {r['person']} → {r['related_person']} ({r['relationship_type']}, {r['status']})",
               "r_pick", "Select a relationship to manage")
    if not row:
        return

    rid = int(row["relationship_id"])
    heading("Change status")
    with st.form(f"r_edit_{rid}"):
        new_status = st.selectbox("Status", ad.RELATIONSHIP_STATUSES,
                                  index=ad.RELATIONSHIP_STATUSES.index(row["status"])
                                  if row["status"] in ad.RELATIONSHIP_STATUSES else 0)
        saved = st.form_submit_button("Update status", use_container_width=True)
    if saved:
        run(ad.set_relationship_status, ADMIN, rid, new_status, ok="Relationship updated.")

    danger(f"rel_{rid}", "Delete this relationship",
           "Removes the link between these two family members. Both people are kept.",
           "Delete relationship", ad.delete_relationship, ADMIN, rid, ok="Relationship deleted.")


def section_invitations():
    heading("Invitations")
    status = st.selectbox("Status", ["All"] + ad.INVITATION_STATUSES, key="i_status")
    df = ad.list_invitations(None if status == "All" else status)
    show_table(df)

    row = pick(df, "invitation_id",
               lambda r: f"#{r['invitation_id']} · {r['invitee_name']} <{r['invitee_email']}> ({r['status']})",
               "i_pick", "Select an invitation to manage")
    if not row:
        return

    iid = int(row["invitation_id"])
    col1, col2 = st.columns(2)
    with col1:
        heading("Change status")
        with st.form(f"i_status_{iid}"):
            new_status = st.selectbox("Status", ad.INVITATION_STATUSES,
                                      index=ad.INVITATION_STATUSES.index(row["status"])
                                      if row["status"] in ad.INVITATION_STATUSES else 0)
            saved = st.form_submit_button("Update status", use_container_width=True)
        if saved:
            run(ad.set_invitation_status, ADMIN, iid, new_status, ok="Invitation updated.")
    with col2:
        heading("Extend expiry")
        with st.form(f"i_extend_{iid}"):
            days = st.number_input("Valid for (days from now)", min_value=1, max_value=90, value=7)
            extend = st.form_submit_button("Extend and reopen", use_container_width=True)
        if extend:
            run(ad.extend_invitation, ADMIN, iid, days, ok="Invitation extended.")

    danger(f"inv_{iid}", "Delete this invitation",
           f"Removes the invitation sent to <b>{esc(row['invitee_email'])}</b>. Its link stops working.",
           "Delete invitation", ad.delete_invitation, ADMIN, iid, ok="Invitation deleted.")


def section_resets():
    heading("Password reset links")
    st.markdown("<div class='adm-note'>Reset tokens are stored hashed and are never displayed.</div>",
                unsafe_allow_html=True)
    try:
        tokens = ad.list_reset_tokens()
    except Exception as error:
        st.warning(f"Reset table unavailable: {error}")
        return
    show_table(tokens)

    col1, col2 = st.columns(2)
    with col1:
        if not tokens.empty:
            row = pick(tokens.drop_duplicates("user_id"), "user_id",
                       lambda r: f"#{r['user_id']} · {r['email']}", "pr_pick", "Account")
            if st.button("Revoke this account's pending links", key="pr_revoke", use_container_width=True):
                run(ad.revoke_user_resets, ADMIN, int(row["user_id"]),
                    ok=lambda n: f"{n} reset link(s) revoked.")
    with col2:
        st.write("")
        st.write("")
        if st.button("Purge used and expired links", key="pr_purge", use_container_width=True):
            run(ad.purge_expired_resets, ADMIN, ok=lambda n: f"{n} reset record(s) removed.")

    heading("E-mail delivery queue")
    try:
        show_table(ad.list_reset_queue(), height=260)
    except Exception as error:
        st.warning(f"Queue table unavailable: {error}")


def section_audit():
    heading("Audit log")
    st.markdown("<div class='adm-note'>Every administrator action is recorded here and cannot be edited.</div>",
                unsafe_allow_html=True)
    df = ad.list_audit(search_box("Search the log", "a_search"))
    show_table(df, height=520)
    if IS_DEV:
        csv_button(df, "audit_log.csv", "a_csv")


def section_data():
    heading("Database")
    health = ad.database_health()
    kv([("Database", health["database"]), ("Server version", health["version"]),
        ("Size", f"{health['size_mb']} MB")])

    heading("Tables")
    overview = ad.table_overview()
    show_table(overview, height=300)
    if overview.empty:
        return

    col1, col2 = st.columns([2, 1])
    with col1:
        table = st.selectbox("Browse a table", overview["table"].tolist(), key="d_table")
    with col2:
        limit = st.number_input("Rows", min_value=10, max_value=5000, value=200, step=50, key="d_limit")

    try:
        df = ad.read_table(ADMIN, table, limit)
    except ad.AdminError as error:
        st.error(str(error))
        return

    st.caption("Password hashes, reset tokens and invitation tokens are always hidden.")
    st.dataframe(df, use_container_width=True, hide_index=True, height=420)

    if not df.empty and st.button(f"Prepare export of `{table}`", key="d_export", use_container_width=True):
        try:
            export = ad.read_table(ADMIN, table, limit, for_export=True)
            st.session_state["_adm_export"] = (table, export.to_csv(index=False).encode("utf-8"))
        except ad.AdminError as error:
            st.error(str(error))
    ready = st.session_state.get("_adm_export")
    if ready and ready[0] == table:
        st.download_button(f"Download {table}.csv", ready[1], file_name=f"{table}.csv",
                           mime="text/csv", key="d_download")


def section_admins():
    heading("Administrators")
    admins = ad.list_admins()
    show_table(admins, height=240)

    col1, col2 = st.columns(2)
    with col1:
        heading("Grant access")
        with st.form("adm_grant"):
            email = st.text_input("Registered account e-mail")
            new_role = st.selectbox("Role", ["admin", "developer"],
                                    help="admin = view and edit. developer = full access.")
            go = st.form_submit_button("Grant access", use_container_width=True)
        if go:
            run(ad.grant_admin, ADMIN, email, new_role, ok="Access granted.")
    with col2:
        heading("Remove access")
        row = pick(admins, "user_id", lambda r: f"{r['full_name']} · {r['email']} ({r['role']})",
                   "adm_pick", "Administrator")
        if row and st.button("Remove admin access", key="adm_revoke", use_container_width=True):
            run(ad.revoke_admin, ADMIN, int(row["user_id"]), ok="Access removed.")


ROUTES = {
    "Overview": section_overview,
    "Users": section_users,
    "Families": section_families,
    "People": section_people,
    "Relationships": section_relationships,
    "Invitations": section_invitations,
    "Password Resets": section_resets,
    "Audit Log": section_audit,
    "Data & Export": section_data,
    "Administrators": section_admins,
}

try:
    ROUTES[section]()
except ad.AdminError as error:
    st.error(str(error))
except Exception as error:
    st.error(f"Something went wrong while loading this section: {error}")
