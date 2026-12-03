
import streamlit as st

st.set_page_config(
    page_title="FamilyConnect",
    page_icon="🌳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if "user_id" not in st.session_state:
    st.session_state["user_id"] = None

if "full_name" not in st.session_state:
    st.session_state["full_name"] = ""

if "email" not in st.session_state:
    st.session_state["email"] = ""

if "login_success_pending" not in st.session_state:
    st.session_state["login_success_pending"] = False

if "registration_success_pending" not in st.session_state:
    st.session_state["registration_success_pending"] = False

# Password reset routing
reset_token = st.query_params.get("reset_token")

if reset_token:
    st.session_state["reset_token"] = reset_token
    st.switch_page("pages/9_Reset_Password.py")

# Normal application routing
elif st.session_state["logged_in"]:
    st.switch_page("pages/2_Dashboard.py")

else:
    st.switch_page("pages/1_Login.py")
