
import streamlit as st
import secrets
import hashlib
import os
from datetime import datetime, timedelta
from database import get_connection
from cryptography.fernet import Fernet

st.set_page_config(
    page_title="Forgot Password | FamilyConnect",
    page_icon="🌳",
    layout="centered"
)

from theme import apply_theme
from i18n import apply_language, language_selector

apply_theme()
apply_language()
_lang_space, _lang_box = st.columns([5, 1.4])
with _lang_box:
    language_selector("top")


# Public deployment URL will be configured later.
APP_BASE_URL = os.getenv(
    "APP_BASE_URL",
    "http://localhost:8501"
).rstrip("/")

# Keep this key outside source code. Use the same key in the UiPath
# workflow when decrypting the queued reset URL.
RESET_ENCRYPTION_KEY = os.getenv("FAMILYCONNECT_RESET_ENCRYPTION_KEY")

# UiPath API Trigger endpoint is stored in .streamlit/secrets.toml.
def _secret(name, default=""):
    """st.secrets raises when there is no secrets.toml; treat that as 'not set'."""
    try:
        return str(st.secrets.get(name, default) or default).strip()
    except Exception:
        return default


UIPATH_PASSWORD_RESET_URL = _secret("FAMILYCONNECT_PASSWORD_RESET_URL")


def trigger_password_reset_uipath():
    """Start the UiPath process that sends queued password-reset emails."""
    import requests

    token = _secret("UIPATH_PAT")
    if not token:
        raise RuntimeError("UIPATH_PAT is missing from Streamlit secrets.")
    if not UIPATH_PASSWORD_RESET_URL:
        raise RuntimeError(
            "FAMILYCONNECT_PASSWORD_RESET_URL is missing from Streamlit secrets."
        )

    # The API Trigger was configured with the GET verb in Orchestrator.
    response = requests.get(
        UIPATH_PASSWORD_RESET_URL,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        },
        timeout=30,
    )

    if response.status_code not in (200, 201, 202):
        raise RuntimeError(
            f"UiPath API Trigger returned HTTP {response.status_code}."
        )

    return response.status_code

st.markdown("""
<style>
[data-testid="stSidebar"] {
    display: none !important;
}

[data-testid="collapsedControl"] {
    display: none !important;
}

[data-testid="stHeader"] {
    background: transparent;
}

.stFormSubmitButton button {
    background: linear-gradient(110deg,#B88B43,#E6CD91) !important;
    color: #17291D !important;
    border: none !important;
    border-radius: 12px !important;
    font-weight: 700 !important;
}
</style>
""", unsafe_allow_html=True)

st.markdown("<h1>🌳 FamilyConnect</h1>", unsafe_allow_html=True)
st.title("Forgot Password?")
st.write("Enter your registered email address to request a password reset.")

with st.form("forgot_password_form"):
    email = st.text_input(
        "Email Address",
        placeholder="Enter your registered email"
    )

    submitted = st.form_submit_button(
        "SEND RESET LINK",
        use_container_width=True
    )

if submitted:

    if not email.strip():
        st.warning("Please enter your email address.")

    else:
        connection = get_connection()

        if connection is None:
            st.error("Unable to connect to the database. Please try again.")
        else:
            cursor = connection.cursor()

            try:
                cursor.execute(
                    """
                    SELECT user_id, full_name, email
                    FROM users
                    WHERE LOWER(email) = LOWER(%s)
                    LIMIT 1
                    """,
                    (email.strip(),)
                )

                user = cursor.fetchone()

                # Use a generic response to avoid revealing
                # whether an email address has an account.
                if user:
                    if not RESET_ENCRYPTION_KEY:
                        raise RuntimeError(
                            "FAMILYCONNECT_RESET_ENCRYPTION_KEY is not configured."
                        )

                    user_id = user[0]
                    recipient_email = user[2]

                    # Generate a cryptographically secure, one-time token.
                    raw_token = secrets.token_urlsafe(32)

                    # Store only the SHA-256 token hash for validation.
                    token_hash = hashlib.sha256(
                        raw_token.encode("utf-8")
                    ).hexdigest()

                    expiry_time = datetime.now() + timedelta(minutes=30)

                    # Build the link and encrypt it before database storage.
                    reset_url = f"{APP_BASE_URL}/?reset_token={raw_token}"
                    cipher = Fernet(RESET_ENCRYPTION_KEY.encode("utf-8"))
                    encrypted_reset_url = cipher.encrypt(
                        reset_url.encode("utf-8")
                    ).decode("utf-8")

                    # Invalidate previous unused reset tokens.
                    cursor.execute(
                        """
                        DELETE FROM password_reset_tokens
                        WHERE user_id = %s AND used_at IS NULL
                        """,
                        (user_id,)
                    )

                    # Save the new token hash.
                    cursor.execute(
                        """
                        INSERT INTO password_reset_tokens
                        (user_id, token_hash, expires_at)
                        VALUES (%s, %s, %s)
                        """,
                        (user_id, token_hash, expiry_time)
                    )

                    # Queue the encrypted link for UiPath email delivery.
                    cursor.execute(
                        """
                        INSERT INTO password_reset_email_queue
                        (user_id, recipient_email, encrypted_reset_url)
                        VALUES (%s, %s, %s)
                        """,
                        (user_id, recipient_email, encrypted_reset_url)
                    )

                    connection.commit()

                    # Start UiPath only after the queue record is committed.
                    try:
                        trigger_status = trigger_password_reset_uipath()
                        print(
                            "Password-reset UiPath trigger accepted "
                            f"(HTTP {trigger_status})."
                        )
                    except Exception as trigger_error:
                        # Keep the generic user-facing response; log details
                        # for troubleshooting without exposing account status.
                        print(
                            "Password-reset UiPath trigger failed:",
                            trigger_error
                        )

                st.success(
                    "If an account exists with that email, "
                    "you will receive a password reset email shortly."
                )

            except Exception as error:
                connection.rollback()
                st.error("Unable to create the reset request. Please try again.")
                print("Password reset request error:", error)

            finally:
                cursor.close()
                connection.close()

st.divider()

st.page_link(
    "pages/1_Login.py",
    label="← Back to Login"
)
