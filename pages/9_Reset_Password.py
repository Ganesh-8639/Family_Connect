
import streamlit as st
import hashlib
import bcrypt
from database import get_connection

st.set_page_config(
    page_title="Reset Password | FamilyConnect",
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


# Hide sidebar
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
    background: linear-gradient(110deg, #B88B43, #E6CD91) !important;
    color: #17291D !important;
    border: none !important;
    border-radius: 12px !important;
    font-weight: 700 !important;
}
</style>
""", unsafe_allow_html=True)

# Retrieve token passed from app.py
reset_token = st.session_state.get("reset_token")

if not reset_token:
    reset_token = st.query_params.get("reset_token")

st.markdown(
    "<h1 style='text-align:center;'>🌳 FamilyConnect</h1>",
    unsafe_allow_html=True
)

st.title("Create a New Password")
st.write("Choose a strong password to secure your account.")

if not reset_token:
    st.error("Reset link is missing. Please request a new password reset link.")
    st.page_link("pages/8_Forgot_Password.py", label="Request a new reset link")

else:
    # Hash the token received from the URL
    token_hash = hashlib.sha256(
        reset_token.encode("utf-8")
    ).hexdigest()

    connection = get_connection()

    if connection is None:
        st.error("Unable to connect to the database. Please try again.")

    else:
        cursor = connection.cursor()

        try:
            # Validate token and expiry
            cursor.execute("""
                SELECT user_id
                FROM password_reset_tokens
                WHERE token_hash = %s
                  AND used_at IS NULL
                  AND expires_at > NOW()
                LIMIT 1
            """, (token_hash,))

            token_record = cursor.fetchone()

            if not token_record:
                st.error("This reset link is invalid, expired, or already used.")
                st.page_link(
                    "pages/8_Forgot_Password.py",
                    label="Request a new reset link"
                )

            else:
                user_id = token_record[0]

                with st.form("reset_password_form"):
                    new_password = st.text_input(
                        "New Password",
                        type="password",
                        placeholder="Enter your new password"
                    )

                    confirm_password = st.text_input(
                        "Confirm New Password",
                        type="password",
                        placeholder="Re-enter your new password"
                    )

                    submitted = st.form_submit_button(
                        "RESET PASSWORD",
                        use_container_width=True
                    )

                if submitted:
                    if not new_password or not confirm_password:
                        st.warning("Please fill in both password fields.")

                    elif new_password != confirm_password:
                        st.error("Passwords do not match.")

                    elif len(new_password) < 8:
                        st.warning("Password must contain at least 8 characters.")

                    else:
                        password_hash = bcrypt.hashpw(
                            new_password.encode("utf-8"),
                            bcrypt.gensalt()
                        ).decode("utf-8")

                        # Update password and consume the reset token
                        cursor.execute("""
                            UPDATE users
                            SET password_hash = %s
                            WHERE user_id = %s
                        """, (password_hash, user_id))

                        cursor.execute("""
                            UPDATE password_reset_tokens
                            SET used_at = NOW()
                            WHERE token_hash = %s
                              AND used_at IS NULL
                        """, (token_hash,))

                        if cursor.rowcount == 1:
                            connection.commit()

                            st.session_state.pop("reset_token", None)
                            st.query_params.clear()

                            st.success("Your password has been reset successfully!")
                            st.info("You can now log in using your new password.")

                            st.page_link(
                                "pages/1_Login.py",
                                label="Go to Login"
                            )
                        else:
                            connection.rollback()
                            st.error("The reset link is no longer valid. Please request a new one.")

        except Exception as error:
            connection.rollback()
            st.error("Something went wrong. Please try again.")
            print("Password reset error:", error)

        finally:
            cursor.close()
            connection.close()
