
import streamlit as st
import bcrypt
from database import get_connection
from theme import apply_theme
from i18n import apply_language, language_selector


st.set_page_config(
    page_title="FamilyConnect | Login",
    page_icon="🌳",
    layout="wide",
    initial_sidebar_state="collapsed"
)
apply_theme()
apply_language()
_lang_space, _lang_box = st.columns([5, 1.4])
with _lang_box:
    language_selector("top")


st.markdown("""
<style>
[data-testid="stSidebar"] {
    display: none !important;
}

[data-testid="collapsedControl"] {
    display: none !important;
}

@media (min-width: 900px) and (min-height: 700px) {
    .block-container {min-height:calc(100vh - 8px);display:flex;flex-direction:column;justify-content:center;}
    [data-testid="stHorizontalBlock"] {align-items:center;}
}
@media (max-height: 699px), (max-width: 899px) {
    .block-container {padding-top:10px !important;padding-bottom:16px !important;}
    .hero-title {font-size:clamp(29px,4vw,42px);margin-top:12px;}
    .tree-art {margin-top:12px;padding:12px;}
    .tree-node {padding:7px 10px;margin:4px;font-size:11px;}
    .login-heading {font-size:25px;}
    .stForm {padding:14px !important;}
}

</style>
""", unsafe_allow_html=True)

# If an authenticated session exists, go to dashboard
if st.session_state.get("logged_in", False):
    st.switch_page("pages/2_Dashboard.py")

# Registration confirmation
if st.session_state.pop("registration_success_pending", False):
    st.success(
        "Account created successfully! Please sign in with your new account."
    )

# ---------------- DESIGN ----------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Poppins:wght@500;600;700;800&display=swap');

.stApp {
    background:
        radial-gradient(ellipse at 5% 10%,rgba(35,100,69,.32),transparent 40%),
        radial-gradient(ellipse at 95% 90%,rgba(197,155,76,.12),transparent 35%),
        linear-gradient(135deg,#071B16,#102C22 55%,#081A15);
    color:#F5EBD8;
    font-family:'Inter','Segoe UI',Arial,sans-serif;
}
[data-testid="stHeader"] {background:transparent;}
#MainMenu,footer {visibility:hidden;}
.block-container {max-width:1350px;padding-top:0.45rem !important;padding-bottom:0.35rem !important;}

section[data-testid="stSidebar"] {background:#061B14;}
section[data-testid="stSidebar"] * {color:#E8D8B6;}

.brand {
    font-family:'Poppins','Segoe UI',Arial,sans-serif;
    color:#E5C47C;
    font-size:38px;
    font-weight:700;
}
.hero-title {
    font-family:'Poppins','Segoe UI',Arial,sans-serif;
    color:#F5EBD2;
    font-size:clamp(32px,3.7vw,48px);
    line-height:1.12;
    margin-top:18px;
}
.gold {color:#E5C47C;}
.tagline {color:#B8C9BA;font-size:14px;}
.hero-description {color:#C2D0C4;font-size:14px;line-height:1.6;margin-top:10px;margin-bottom:0;}

.tree-art {
    margin-top:18px;
    padding:17px 20px;
    border:1px solid rgba(226,196,124,.3);
    border-radius:22px;
    background:linear-gradient(145deg,rgba(255,255,255,.065),rgba(255,255,255,.025));
    box-shadow:0 18px 45px rgba(0,0,0,.14);
    animation:float 5s ease-in-out infinite;
    overflow:hidden;
}
.tree-node {
    display:inline-block;
    margin:5px;
    padding:9px 13px;
    border-radius:13px;
    border:1px solid rgba(226,196,124,.4);
    background:rgba(226,196,124,.09);
    color:#F2D99C;
    font-size:13px;
    opacity:0;
    transform:translateY(14px) scale(.94);
    animation:nodeGrow .65s ease-out forwards,glow 3s ease-in-out 1.2s infinite alternate;
}
.tree-node:nth-child(1) {animation-delay:.15s,1.2s;}
.tree-node:nth-child(2) {animation-delay:.35s,1.2s;}
.tree-art > div:nth-of-type(3) .tree-node:nth-child(1) {animation-delay:.65s,1.2s;}
.tree-art > div:nth-of-type(3) .tree-node:nth-child(2) {animation-delay:.85s,1.2s;}
.tree-center {animation-delay:1.15s,1.2s;}

.tree-center {
    background:linear-gradient(120deg,#B88B43,#E6CD91);
    color:#17291D;
    font-weight:700;
}
.tree-line {
    height:2px;
    width:65%;
    margin:12px auto;
    background:linear-gradient(90deg,transparent,#CBAA65,transparent);
    transform:scaleX(0);
    transform-origin:center;
    animation:branchGrow .8s ease-out forwards;
}
.tree-art > .tree-line:nth-of-type(3) {animation-delay:.45s;}
.tree-art > .tree-line:nth-of-type(5) {animation-delay:.95s;}
@keyframes nodeGrow {
    to {opacity:1;transform:translateY(0) scale(1);}
}
@keyframes branchGrow {
    to {transform:scaleX(1);}
}
@keyframes float {
    0%,100% {transform:translateY(0);}
    50% {transform:translateY(-9px);}
}
@keyframes glow {
    from {box-shadow:0 0 3px rgba(226,196,124,.1);}
    to {box-shadow:0 0 18px rgba(226,196,124,.4);}
}
.login-heading {
    font-family:'Poppins','Segoe UI',Arial,sans-serif;
    color:#F5EBD2;
    font-size:29px;
    text-align:center;
}
.login-subtitle {color:#B8C6B8;text-align:center;font-size:14px;}
.login-roo-row {
    display:flex;
    align-items:center;
    justify-content:center;
    gap:12px;
    margin-top:12px;
}
.login-roo {
    display:inline-block;
    font-size:32px;
    transform-origin:bottom center;
    animation:rooWave 2.4s ease-in-out infinite;
}
.login-roo-message {
    color:#D7E2D8;
    background:rgba(226,196,124,.08);
    border:1px solid rgba(226,196,124,.22);
    border-radius:13px 13px 13px 3px;
    padding:9px 12px;
    font-size:12px;
}
@keyframes rooWave {
    0%,100% {transform:rotate(0) translateY(0);}
    15%,45% {transform:rotate(13deg) translateY(-3px);}
    30%,60% {transform:rotate(-8deg) translateY(-2px);}
}

.stTextInput label {color:#E7DABF !important;}
.stTextInput input {
    background:rgba(255,255,255,.08) !important;
    color:white !important;
    border:1px solid rgba(226,196,124,.3) !important;
    border-radius:11px !important;
    min-height:39px;
}
.stForm {
    border:1px solid rgba(226,196,124,.3) !important;
    border-radius:20px !important;
    padding:17px 21px !important;
    background:rgba(255,255,255,.045) !important;
}
.stFormSubmitButton button {
    background:linear-gradient(110deg,#B88B43,#E6CD91) !important;
    color:#17291D !important;
    border:none !important;
    border-radius:12px !important;
    font-weight:700 !important;
    min-height:42px;
}
</style>
""", unsafe_allow_html=True)

# ---------------- LAYOUT ----------------

left, right = st.columns([1.1, 0.9], gap="large")

with left:
    st.html("""
    <div style="margin-top:8px;">
        <div class="brand">🌳 FamilyConnect</div>
        <div class="tagline">Every family has a story. Let's preserve yours.</div>

        <div class="hero-title">
            Your Roots.<br>
            Your People.<br>
            <span class="gold">Your Story.</span>
        </div>

        <p class="hero-description">
            Discover your family connections, bring generations
            together, and preserve the stories that make your family unique.
        </p>

        <div class="tree-art">
            <div style="text-align:center;color:#E5C47C;letter-spacing:3px;">
                CONNECTING GENERATIONS
            </div>
            <div style="text-align:center;margin-top:25px;">
                <span class="tree-node">Grandfather</span>
                <span class="tree-node">Grandmother</span>
            </div>
            <div class="tree-line"></div>
            <div style="text-align:center;">
                <span class="tree-node">Father</span>
                <span class="tree-node">Mother</span>
            </div>
            <div class="tree-line"></div>
            <div style="text-align:center;">
                <span class="tree-node tree-center">YOU</span>
            </div>
            <div style="text-align:center;color:#AFC0AE;margin-top:20px;">
                One family. Many generations. Endless memories.
            </div>
        </div>
    </div>
    """)

with right:
    st.html("""
    <div style="margin-top:8px;padding:8px 10px;text-align:center;">
        <div class="login-heading">Welcome Back</div>
        <div class="login-subtitle">
            Sign in to continue your family journey.
        </div>
        <div class="login-roo-row">
            <span class="login-roo">🌳</span>
            <span class="login-roo-message">Hello! Your family story is waiting for you.</span>
        </div>
    </div>
    """)

    with st.form("premium_login_form"):
        email = st.text_input(
            "Email Address",
            placeholder="Enter your email address"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password"
        )

        submitted = st.form_submit_button(
            "SIGN IN →",
            use_container_width=True
        )

    # Navigation link must stay outside the Streamlit form.
    st.page_link(
        "pages/8_Forgot_Password.py",
        label="Forgot Password?"
    )

    if submitted:
        if not email.strip() or not password:
            st.error("Please enter both email and password.")

        else:
            connection = get_connection()

            if connection:
                cursor = connection.cursor()

                try:
                    cursor.execute("""
                        SELECT user_id, full_name, email, password_hash
                        FROM users
                        WHERE email = %s
                    """, (email.strip().lower(),))

                    user = cursor.fetchone()

                    if user is None:
                        st.error("No account found with this email address.")

                    else:
                        stored_hash = user[3]

                        if isinstance(stored_hash, str):
                            stored_hash = stored_hash.encode("utf-8")

                        password_valid = bcrypt.checkpw(
                            password.encode("utf-8"),
                            stored_hash
                        )

                        if password_valid:
                            # Set session ONLY after successful verification
                            st.session_state["logged_in"] = True
                            st.session_state["user_id"] = user[0]
                            st.session_state["full_name"] = user[1]
                            st.session_state["email"] = user[2]
                            st.session_state["login_success_pending"] = True

                            st.switch_page("pages/2_Dashboard.py")

                        else:
                            # Do not authenticate an incorrect password
                            st.error("Incorrect password. Please try again.")

                except Exception as error:
                    st.error("Unable to verify login. Please try again.")
                    print("Login error:", error)

                finally:
                    cursor.close()
                    connection.close()

            else:
                st.error("Database connection failed.")

    st.html("""
    <div style="text-align:center;color:#B8C6B8;font-size:11px;margin-top:8px;">
        🔒 Your family information matters. We value your privacy.
    </div>
    """)

    st.page_link(
        "pages/4_Register.py",
        label="New to FamilyConnect? Create an account",
        icon=":material/person_add:"
    )
