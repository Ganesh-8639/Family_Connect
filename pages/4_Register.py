
import streamlit as st
import bcrypt
from database import get_connection

# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="FamilyConnect | Create Account",
    page_icon="🌳",
    layout="wide",
    initial_sidebar_state="collapsed"
)

from theme import apply_theme
from i18n import apply_language, language_selector

apply_theme()
apply_language()
_lang_space, _lang_box = st.columns([5, 1.4])
with _lang_box:
    language_selector("top")


# ==================================================
# 2. ANIMATED DESIGN
# ==================================================

st.html("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Playfair+Display:wght@600;700&display=swap');

.stApp {
    background: radial-gradient(circle at top right, #193729, #0B1713 55%);
    color: #F5F7F5;
    font-family: 'Inter', sans-serif;
}

/* Public registration page: no application navigation sidebar. */
[data-testid="stSidebar"],
[data-testid="stSidebarNav"],
[data-testid="stSidebarCollapsedControl"] {
    display: none !important;
}

[data-testid="stHeader"] {
    background: transparent;
}

#MainMenu, footer {
    visibility: hidden;
}

.block-container {
    max-width: 950px;
    padding-top: 35px;
    padding-bottom: 50px;
}

/* Animated background family tree */

.tree-animation {
    position: fixed;
    top: 5%;
    right: 5%;
    width: 250px;
    height: 250px;
    pointer-events: none;
    opacity: 0.22;
    z-index: 0;
    animation: floatTree 6s ease-in-out infinite;
}

.tree-node {
    position: absolute;
    width: 13px;
    height: 13px;
    border-radius: 50%;
    background: #E4C17C;
    box-shadow: 0 0 18px #D5B477;
    animation: nodeGlow 3s ease-in-out infinite alternate;
}

.node-one { top: 10px; left: 115px; }
.node-two { top: 90px; left: 45px; animation-delay: 0.5s; }
.node-three { top: 90px; left: 185px; animation-delay: 1s; }
.node-four { top: 175px; left: 15px; animation-delay: 1.5s; }
.node-five { top: 175px; left: 115px; animation-delay: 2s; }
.node-six { top: 175px; left: 215px; animation-delay: 2.5s; }

.tree-line {
    position: absolute;
    height: 2px;
    background: #D5B477;
    transform-origin: left center;
    opacity: 0.6;
}

.line-one {
    top: 24px;
    left: 120px;
    width: 105px;
    transform: rotate(135deg);
}

.line-two {
    top: 24px;
    left: 125px;
    width: 105px;
    transform: rotate(45deg);
}

.line-three {
    top: 103px;
    left: 50px;
    width: 90px;
    transform: rotate(45deg);
}

.line-four {
    top: 103px;
    left: 190px;
    width: 90px;
    transform: rotate(135deg);
}

@keyframes floatTree {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-15px); }
}

@keyframes nodeGlow {
    from {
        opacity: 0.5;
        box-shadow: 0 0 8px #D5B477;
    }
    to {
        opacity: 1;
        box-shadow: 0 0 24px #E4C17C;
    }
}

/* Registration heading */

.register-heading {
    text-align: center;
    font-family: 'Playfair Display', serif;
    font-size: 38px;
    font-weight: 700;
    color: #E4C17C;
    animation: fadeIn 1.2s ease;
}

.register-subtitle {
    text-align: center;
    color: #A9B9AD;
    font-size: 13px;
    letter-spacing: 2px;
    margin-top: 8px;
    animation: fadeIn 1.6s ease;
}

.register-card {
    background: rgba(20, 39, 30, 0.96);
    border: 1px solid #385542;
    border-radius: 18px;
    padding: 30px;
    margin-top: 25px;
    animation: cardAppear 0.9s ease;
    box-shadow: 0 15px 45px rgba(0, 0, 0, 0.25);
}

@keyframes fadeIn {
    from { opacity: 0; transform: translateY(12px); }
    to { opacity: 1; transform: translateY(0); }
}

@keyframes cardAppear {
    from {
        opacity: 0;
        transform: translateY(25px) scale(0.98);
    }
    to {
        opacity: 1;
        transform: translateY(0) scale(1);
    }
}

.stTextInput label {
    color: #DCE6DE !important;
}

.stTextInput input {
    background: #1A3025 !important;
    color: #F5F7F5 !important;
    border: 1px solid #385542 !important;
    border-radius: 8px !important;
}

.stTextInput input:focus {
    border-color: #D5B477 !important;
    box-shadow: 0 0 8px rgba(213, 180, 119, 0.2);
}

.stButton button,
.stFormSubmitButton button {
    background: #D5B477 !important;
    color: #13231A !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 700 !important;
    min-height: 45px;
    transition: all 0.3s ease;
}

.stButton button:hover,
.stFormSubmitButton button:hover {
    background: #E8CA91 !important;
    transform: translateY(-2px);
    box-shadow: 0 5px 15px rgba(213, 180, 119, 0.2);
}

.register-footer {
    text-align: center;
    color: #708477;
    font-size: 11px;
    padding-top: 35px;
    letter-spacing: 1px;
}

</style>

<div class="tree-animation">
    <div class="tree-line line-one"></div>
    <div class="tree-line line-two"></div>
    <div class="tree-line line-three"></div>
    <div class="tree-line line-four"></div>

    <div class="tree-node node-one"></div>
    <div class="tree-node node-two"></div>
    <div class="tree-node node-three"></div>
    <div class="tree-node node-four"></div>
    <div class="tree-node node-five"></div>
    <div class="tree-node node-six"></div>
</div>
""")

# ==================================================
# 3. PAGE HEADING
# ==================================================

st.markdown("""
<div class="register-heading">🌳 FamilyConnect</div>
<div class="register-subtitle">
    CREATE YOUR ACCOUNT · BEGIN YOUR FAMILY STORY
</div>
""", unsafe_allow_html=True)

# ==================================================
# 4. REGISTRATION FORM
# ==================================================

left_space, center_column, right_space = st.columns([1, 2, 1])

with center_column:

    st.markdown("""
    <div class="register-card">
        <h3 style="color:#E4C17C; text-align:center;">
            Create Your Account
        </h3>
        <p style="color:#A9B9AD; text-align:center; font-size:13px;">
            Join your family and preserve memories across generations.
        </p>
    </div>
    """, unsafe_allow_html=True)

    with st.form("registration_form"):

        full_name = st.text_input(
            "Full Name",
            placeholder="Enter your full name"
        )

        email = st.text_input(
            "Email Address",
            placeholder="Enter your email address"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Create a password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            placeholder="Re-enter your password"
        )

        submitted = st.form_submit_button(
            "Create My Account",
            use_container_width=True
        )

    # ==================================================
    # 5. SAVE REGISTRATION
    # ==================================================

    if submitted:

        full_name = full_name.strip()
        email = email.strip().lower()

        if not full_name or not email or not password or not confirm_password:
            st.error("Please fill in all the fields.")

        elif password != confirm_password:
            st.error("Passwords do not match.")

        elif len(password) < 8:
            st.error("Password must contain at least 8 characters.")

        else:

            connection = get_connection()

            if connection is None:
                st.error("Unable to connect to the database. Check XAMPP MySQL.")

            else:
                cursor = None

                try:
                    cursor = connection.cursor()

                    cursor.execute(
                        "SELECT user_id FROM users WHERE email = %s",
                        (email,)
                    )

                    existing_user = cursor.fetchone()

                    if existing_user:
                        st.error("An account with this email already exists.")

                    else:
                        password_hash = bcrypt.hashpw(
                            password.encode("utf-8"),
                            bcrypt.gensalt()
                        ).decode("utf-8")

                        cursor.execute("""
                            INSERT INTO users
                            (full_name, email, password_hash)
                            VALUES (%s, %s, %s)
                        """, (
                            full_name,
                            email,
                            password_hash
                        ))

                        connection.commit()

                        st.session_state["registration_success_pending"] = True
                        st.session_state["registered_email"] = email

                        st.success("Your account has been created successfully! 🎉")
                        st.switch_page("pages/1_Login.py")

                except Exception as error:
                    connection.rollback()
                    st.error(f"Registration failed: {error}")

                finally:
                    if cursor:
                        cursor.close()
                    connection.close()

    # ==================================================
    # 6. LOGIN NAVIGATION
    # ==================================================

    st.markdown(
        "<p style='text-align:center; color:#A9B9AD; margin-top:20px;'>"
        "Already have an account?</p>",
        unsafe_allow_html=True
    )

    if st.button("Back to Login", use_container_width=True):
        st.switch_page("pages/1_Login.py")

# ==================================================
# 7. FOOTER
# ==================================================

st.markdown("""
<div class="register-footer">
    FAMILYCONNECT © 2026<br><br>
    PRESERVING ROOTS. CONNECTING GENERATIONS.
</div>
""", unsafe_allow_html=True)
