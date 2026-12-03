import streamlit as st
from datetime import datetime

from common import show_sidebar
from relationships import (
    options as relationship_options,
    option_label as relationship_option_label,
    canonical as canonical_relationship,
)
from invitation_manager import (
    get_invitation_by_token,
    accept_invitation
)

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="FamilyConnect | Accept Invitation",
    page_icon="✉️",
    layout="wide"
)

if not st.session_state.get("logged_in", False):
    st.switch_page("pages/1_Login.py")

show_sidebar("accept_invitation")

user_id = st.session_state.get("user_id")

if not user_id:
    st.error("User information not found. Please log in again.")
    st.stop()

# ==========================================
# 2. DESIGN
# ==========================================

st.markdown("""
<style>
.stApp {
    background: #0B1713;
    color: #F5F7F5;
}

[data-testid="stHeader"] {
    background: #0B1713;
}

.block-container {
    max-width: 1100px;
    padding: 35px 40px 50px 40px;
}

.page-title {
    color: #E4C17C;
    font-size: 30px;
    font-weight: 800;
}

.page-subtitle {
    color: #A9B9AD;
    margin-top: 8px;
    margin-bottom: 25px;
}

.invitation-card {
    background: #14271E;
    border: 1px solid #385542;
    border-radius: 15px;
    padding: 24px;
    margin-top: 20px;
    margin-bottom: 20px;
}

.section-title {
    color: #E4C17C;
    font-size: 19px;
    font-weight: 700;
}

.stTextInput label,
.stSelectbox label {
    color: #DCE6DE !important;
}

.stTextInput input,
.stSelectbox div[data-baseweb="select"] > div {
    background: #1A3025 !important;
    color: #F5F7F5 !important;
    border-color: #385542 !important;
}

.stButton button {
    background: #D5B477 !important;
    color: #13231A !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 700 !important;
    min-height: 43px;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. PAGE HEADER
# ==========================================

st.markdown("""
<div class="page-title">✉ Accept Family Invitation</div>
<div class="page-subtitle">
Join your family's shared network using the invitation code you received.
</div>
""", unsafe_allow_html=True)

# ==========================================
# 4. ENTER INVITATION CODE
# ==========================================

st.markdown("""
<div class="invitation-card">
    <div class="section-title">Enter Your Invitation Code</div>
    <p style="color:#A9B9AD;">
        Enter the secure code shared with you by your family member.
    </p>
</div>
""", unsafe_allow_html=True)

invitation_token = st.text_input(
    "Invitation Code",
    placeholder="Paste your 64-character invitation code",
    max_chars=64
)

if st.button("Verify Invitation", use_container_width=True):

    token = invitation_token.strip()

    if not token:
        st.error("Please enter your invitation code.")

    elif len(token) != 64:
        st.error("The invitation code appears to be invalid.")

    else:
        invitation = get_invitation_by_token(token)

        if not invitation:
            st.error("Invitation not found. Please check your code.")

        else:
            st.session_state["verified_invitation"] = invitation
            st.session_state["verified_invitation_token"] = token
            st.rerun()

# ==========================================
# 5. DISPLAY INVITATION DETAILS
# ==========================================

invitation = st.session_state.get("verified_invitation")

if invitation:

    st.markdown("---")
    st.markdown(
        '<div class="section-title">Invitation Details</div>',
        unsafe_allow_html=True
    )

    expires_at = invitation["expires_at"]
    is_expired = expires_at <= datetime.now()

    if invitation["status"] != "pending":
        st.warning(
            f"This invitation is already {invitation['status']}."
        )

    elif is_expired:
        st.error("This invitation has expired.")

    else:

        st.markdown(f"""
        <div class="invitation-card">
            <p style="color:#A9B9AD;">Family Network</p>
            <h3 style="color:#E4C17C;">
                {invitation['family_name']}
            </h3>
            <p style="color:#A9B9AD;">Invited by</p>
            <h4 style="color:#F5F7F5;">
                {invitation['inviter_name']}
            </h4>
            <p style="color:#A9B9AD;">Invitation created for</p>
            <h4 style="color:#F5F7F5;">
                {invitation['invitee_name']}
            </h4>
            <p style="color:#A9B9AD;">Proposed relationship</p>
            <h4 style="color:#E4C17C;">
                {invitation['relationship_to_inviter']}
            </h4>
        </div>
        """, unsafe_allow_html=True)

        st.info(
            "Please review the invitation and confirm the relationship "
            "before joining the family."
        )

        # ==================================
        # 6. CONFIRM OR CORRECT RELATIONSHIP
        # ==================================

        relationship_choices = relationship_options()

        proposed = canonical_relationship(invitation["relationship_to_inviter"])
        default_index = (
            relationship_choices.index(proposed)
            if proposed in relationship_choices
            else relationship_choices.index("Other")
        )

        inviter_label = invitation.get("inviter_name") or "the person who invited you"
        confirmed_relationship = st.selectbox(
            f"You are {inviter_label}'s ...",
            relationship_choices,
            index=default_index,
            format_func=lambda key: relationship_option_label(
                key, st.session_state.get("lang", "en")
            ),
            help="Check that this is correct. For example, if you are the inviter's son, choose 'Son'."
        )

        # ==================================
        # 7. ACCEPT INVITATION
        # ==================================

        if st.button("Accept Invitation", use_container_width=True):

            success, message, new_person_id = accept_invitation(
                st.session_state["verified_invitation_token"],
                user_id,
                confirmed_relationship
            )

            if success:
                st.session_state["person_id"] = new_person_id
                st.session_state["family_id"] = invitation["family_id"]

                st.success(message)
                st.balloons()

                st.markdown(
                    "**You are now connected to this family network.**"
                )

                if st.button("Go to Family Dashboard"):
                    st.switch_page("pages/2_Dashboard.py")

            else:
                st.error(message)

st.write("")
st.caption("FAMILYCONNECT © 2026")