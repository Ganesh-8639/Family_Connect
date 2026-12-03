import streamlit as st
from database import get_connection
from common import show_sidebar
from invitation_manager import create_invitation
from relationships import (
    options as relationship_options,
    option_label as relationship_option_label,
)


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="FamilyConnect | Invitations",
    page_icon="✉️",
    layout="wide"
)


# ==================================================
# 2. LOGIN CHECK
# ==================================================

if not st.session_state.get("logged_in", False):
    st.switch_page("pages/1_Login.py")

show_sidebar("invitations")

user_id = st.session_state.get("user_id")

if not user_id:
    st.error("Your login session is incomplete. Please sign in again.")
    st.stop()


# ==================================================
# 3. DESIGN
# ==================================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg,#071B16,#102C22,#081A15);
    color: #F5EBD8;
}

[data-testid="stHeader"] {
    background: transparent;
}

#MainMenu, footer {
    visibility: hidden;
}

.block-container {
    max-width: 1150px;
    padding-top: 2.5rem;
    padding-bottom: 3rem;
}

.invitation-title {
    font-family: Georgia, serif;
    color: #E5C47C;
    font-size: 36px;
    font-weight: bold;
}

.invitation-subtitle {
    color: #B8C9BA;
    font-size: 15px;
    margin-bottom: 25px;
}

.invitation-card {
    background: rgba(255,255,255,.045);
    border: 1px solid rgba(226,196,124,.25);
    border-radius: 16px;
    padding: 22px;
    margin-bottom: 16px;
}

.section-heading {
    color: #E5C47C;
    font-size: 21px;
    font-weight: 700;
}

.stTextInput label,
.stSelectbox label {
    color: #E8D8B6 !important;
}

.stTextInput input {
    background: #14271E !important;
    color: #F5EBD8 !important;
    border: 1px solid #385542 !important;
    border-radius: 9px !important;
}

.stButton button,
.stFormSubmitButton button {
    background: linear-gradient(110deg,#B88B43,#E6CD91) !important;
    color: #17291D !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 700 !important;
    min-height: 44px;
}

.invitation-muted {
    color: #A9B9AD;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# 4. VERIFY FAMILY MEMBERSHIP
# ==================================================

connection = get_connection()

if connection is None:
    st.error("Unable to connect to the database.")
    st.stop()

cursor = connection.cursor()

try:
    cursor.execute("""
        SELECT
            p.person_id,
            p.family_id,
            p.full_name,
            f.family_name
        FROM family_people p
        JOIN families f
            ON f.family_id = p.family_id
        WHERE p.account_user_id = %s
        ORDER BY p.is_family_creator DESC, p.person_id ASC
        LIMIT 1
    """, (user_id,))

    family_person = cursor.fetchone()

except Exception as error:
    st.error(f"Unable to load your family information: {error}")
    cursor.close()
    connection.close()
    st.stop()

cursor.close()
connection.close()

if not family_person:
    st.warning("You need to create or join a family network before inviting relatives.")

    if st.button("GO TO FAMILY SETUP"):
        st.switch_page("pages/6_Family_Setup.py")

    st.stop()

person_id = family_person[0]
family_id = family_person[1]
person_name = family_person[2]
family_name = family_person[3]

st.session_state["person_id"] = person_id
st.session_state["family_id"] = family_id


# ==================================================
# 5. PAGE HEADER
# ==================================================

st.markdown("""
<div class="invitation-title">✉️ Family Invitations</div>

<div class="invitation-subtitle">
    Bring your loved ones together.
    Invite relatives to join your shared family network.
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="invitation-card">
    <div class="section-heading">{family_name}</div>
    <p class="invitation-muted">
        Inviting as: <b>{person_name}</b>
    </p>
</div>
""", unsafe_allow_html=True)


# ==================================================
# 6. CREATE INVITATION
# ==================================================

st.markdown(
    '<div class="section-heading">Invite a Family Member</div>',
    unsafe_allow_html=True
)

st.write(
    "Enter basic details about your relative. "
    "They will review the relationship before joining."
)

with st.form("create_family_invitation", clear_on_submit=True):

    invitee_name = st.text_input(
        "Relative's Full Name",
        placeholder="Enter your relative's name"
    )

    invitee_email = st.text_input(
        "Email Address (Optional)",
        placeholder="Enter email address if available"
    )

    relationship = st.selectbox(
        "How is this relative related to you?",
        relationship_options(),
        format_func=lambda key: relationship_option_label(
            key, st.session_state.get("lang", "en")
        ),
        help="Example: choose 'Wife' if you are inviting your wife, 'Son' for your son."
    )

    expiry_days = st.selectbox(
        "Invitation Validity",
        [7, 14, 30],
        format_func=lambda days: f"{days} days"
    )

    submitted = st.form_submit_button(
        "GENERATE INVITATION CODE",
        use_container_width=True
    )


if submitted:

    success, message, token = create_invitation(
        family_id=family_id,
        inviter_user_id=user_id,
        inviter_person_id=person_id,
        invitee_name=invitee_name,
        relationship_to_inviter=relationship,
        invitee_email=invitee_email,
        expiry_days=expiry_days
    )

    if success:

        st.session_state["latest_invitation_token"] = token

        st.success(message)

    else:

        st.error(message)


# ==================================================
# 7. DISPLAY GENERATED INVITATION CODE
# ==================================================

latest_token = st.session_state.get("latest_invitation_token")

if latest_token:

    st.write("")

    st.markdown("""
    <div class="invitation-card">
        <div class="section-heading">Your Invitation Code</div>
        <p class="invitation-muted">
            Share this secure code with your relative.
            They will use it to review and accept the invitation.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.code(latest_token, language=None)

    st.info(
        "Keep this code private and share it only with the intended relative. "
        "The invitation expires according to the validity selected."
    )


# ==================================================
# 8. INVITATION HISTORY
# ==================================================

st.divider()

st.markdown(
    '<div class="section-heading">Invitation History</div>',
    unsafe_allow_html=True
)

st.write(
    "Track the invitations sent from your family network."
)

connection = get_connection()

if connection is None:

    st.error("Unable to load invitation history.")

else:

    cursor = connection.cursor()

    try:

        cursor.execute("""
            SELECT
                invitee_name,
                invitee_email,
                relationship_to_inviter,
                status,
                created_at,
                expires_at
            FROM family_invitations
            WHERE family_id = %s
            ORDER BY created_at DESC
        """, (family_id,))

        invitations = cursor.fetchall()

    except Exception as error:

        invitations = []
        st.error(f"Unable to retrieve invitations: {error}")

    finally:

        cursor.close()
        connection.close()

    if invitations:

        status_counts = {
            "pending": 0,
            "accepted": 0,
            "declined": 0,
            "expired": 0
        }

        for invitation in invitations:
            status = invitation[3]
            if status in status_counts:
                status_counts[status] += 1

        metric_columns = st.columns(4)

        for column, (status, count) in zip(
            metric_columns,
            status_counts.items()
        ):
            column.metric(status.title(), count)

        st.write("")

        for invitation in invitations:

            name = invitation[0]
            email = invitation[1] or "Not provided"
            relationship = invitation[2]
            status = invitation[3]
            created_at = invitation[4]
            expires_at = invitation[5]

            with st.container(border=True):

                left, right = st.columns([3, 1])

                with left:

                    st.markdown(f"**{name}**")
                    st.caption(f"{relationship} · {email}")
                    st.caption(
                        f"Created: {created_at} · Expires: {expires_at}"
                    )

                with right:

                    if status == "accepted":
                        st.success("Accepted")
                    elif status == "pending":
                        st.warning("Pending")
                    elif status == "declined":
                        st.error("Declined")
                    else:
                        st.caption("Expired")

    else:

        st.info(
            "No invitations have been created yet. "
            "Your invitation history will appear here."
        )


# ==================================================
# 9. FOOTER
# ==================================================

st.divider()

st.markdown("""
<div style="text-align:center; color:#81958A; font-size:11px;">
    FAMILYCONNECT © 2026<br><br>
    PRESERVING ROOTS. CONNECTING GENERATIONS.
</div>
""", unsafe_allow_html=True)