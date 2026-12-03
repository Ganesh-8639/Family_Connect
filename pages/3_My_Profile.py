import os
import uuid
from datetime import date
from pathlib import Path

import streamlit as st
from PIL import Image, ImageOps

from database import get_connection
from common import show_sidebar
from relationships import (
    options as relationship_options,
    option_label as relationship_option_label,
    canonical as canonical_relationship,
)


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="FamilyConnect | My Profile",
    page_icon="👤",
    layout="wide"
)


# ==================================================
# 2. AUTHENTICATION
# ==================================================

if not st.session_state.get("logged_in", False):
    st.switch_page("pages/1_Login.py")

user_id = st.session_state.get("user_id")
user_name = st.session_state.get("full_name", "Family Member")
user_email = st.session_state.get("email", "")

if not user_id:
    st.error("User information not found. Please log in again.")
    if st.button("Go to Login"):
        st.switch_page("pages/1_Login.py")
    st.stop()

show_sidebar("profile")


# ==================================================
# 3. DESIGN
# ==================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Poppins:wght@500;600;700;800&display=swap');

.stApp {
    background:
        radial-gradient(ellipse at 8% 5%, rgba(35,100,69,.22), transparent 38%),
        linear-gradient(135deg, #071B16, #102C22 55%, #081A15);
    color: #F5EBD8;
    font-family: 'Inter', 'Segoe UI', Arial, sans-serif;
}

[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }

.block-container {
    max-width: 1200px;
    padding: 34px 40px 50px 40px;
}

.profile-title {
    color: #E5C47C;
    font-family: 'Poppins', 'Segoe UI', Arial, sans-serif;
    font-size: 36px;
    font-weight: 700;
}

.profile-subtitle {
    color: #A9B9AD;
    font-size: 13px;
    letter-spacing: 1.4px;
    margin-top: 5px;
}

.hero-card {
    background: linear-gradient(120deg, rgba(31,69,49,.98), rgba(17,43,31,.98));
    border: 1px solid rgba(226,196,124,.35);
    border-radius: 20px;
    padding: 24px;
    margin-top: 22px;
    box-shadow: 0 12px 32px rgba(0,0,0,.16);
}

.hero-name {
    color: #F4DDAA;
    font-family: 'Poppins', 'Segoe UI', Arial, sans-serif;
    font-size: 27px;
    font-weight: 700;
    margin-bottom: 4px;
}

.hero-meta {
    color: #B8C9BA;
    font-size: 13px;
    line-height: 1.8;
}

.identity-pill {
    display: inline-block;
    background: #294638;
    color: #F0D59E;
    border: 1px solid #B99552;
    border-radius: 20px;
    padding: 6px 13px;
    font-size: 12px;
    font-weight: 700;
    margin-top: 10px;
}

.section-heading {
    color: #E5C47C;
    font-family: 'Poppins', 'Segoe UI', Arial, sans-serif;
    font-size: 23px;
    font-weight: 600;
    margin: 28px 0 12px 0;
}

.profile-card {
    background: rgba(20,39,30,.94);
    border: 1px solid #2B4434;
    border-radius: 16px;
    padding: 23px;
    margin-top: 14px;
}

.profile-note {
    color: #A9B9AD;
    font-size: 13px;
    line-height: 1.7;
}

.completion-label {
    color: #E8D8B6;
    font-size: 12px;
    font-weight: 700;
}

.stTextInput label, .stTextArea label, .stDateInput label,
.stSelectbox label, .stFileUploader label {
    color: #DCE6DE !important;
}

.stTextInput input, .stTextArea textarea, .stDateInput input {
    background: #1A3025 !important;
    color: #F5F7F5 !important;
    border: 1px solid #385542 !important;
    border-radius: 9px !important;
}

.stSelectbox div[data-baseweb="select"] > div {
    background: #1A3025 !important;
    border-color: #385542 !important;
    color: #F5F7F5 !important;
}

.stButton button, .stFormSubmitButton button {
    background: linear-gradient(110deg, #B88B43, #E6CD91) !important;
    color: #17291D !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    min-height: 44px;
}

.stButton button:hover, .stFormSubmitButton button:hover {
    filter: brightness(1.07);
}

[data-testid="stImage"] img {
    border-radius: 50%;
    border: 3px solid #D9B875;
    object-fit: cover;
}

hr { border-color: #293C30 !important; }
</style>
""", unsafe_allow_html=True)


# ==================================================
# 4. FETCH EXISTING PROFILE
# ==================================================

connection = get_connection()

if connection is None:
    st.error("Unable to connect to the database. Please check your MySQL service.")
    st.stop()

cursor = None
try:
    cursor = connection.cursor()
    cursor.execute("""
        SELECT
            date_of_birth,
            gender,
            family_identity,
            phone_number,
            about_me,
            photo_path
        FROM family_profiles
        WHERE user_id = %s
    """, (user_id,))
    profile = cursor.fetchone()
except Exception as error:
    st.error(f"Unable to load your profile: {error}")
    st.stop()
finally:
    if cursor:
        cursor.close()
    connection.close()


if profile:
    existing_dob = profile[0]
    existing_gender = profile[1] or "Select"
    existing_identity = profile[2] or "Not specified"
    existing_phone = profile[3] or ""
    existing_about = profile[4] or ""
    existing_photo = profile[5]
else:
    existing_dob = None
    existing_gender = "Select"
    existing_identity = "Not specified"
    existing_phone = ""
    existing_about = ""
    existing_photo = None


# ==================================================
# 5. PROFILE COMPLETENESS
# ==================================================

profile_values = [
    bool(str(user_name).strip()),
    bool(str(user_email).strip()),
    existing_dob is not None,
    existing_gender != "Select",
    existing_identity != "Not specified",
    bool(existing_phone.strip()),
    bool(existing_about.strip()),
    bool(existing_photo and Path(existing_photo).is_file())
]

completion = round(sum(profile_values) / len(profile_values) * 100)
initials = "".join(
    part[0].upper()
    for part in str(user_name).split()
    if part
)[:2] or "FC"


# ==================================================
# 6. PAGE HEADER AND PROFILE HERO
# ==================================================

st.markdown("""
<div class="profile-title">My Personal Profile</div>
<div class="profile-subtitle">YOUR IDENTITY. YOUR STORY. YOUR FAMILY.</div>
""", unsafe_allow_html=True)

hero_left, hero_right = st.columns([1, 3], vertical_alignment="center")

with hero_left:
    if existing_photo and Path(existing_photo).is_file():
        st.image(existing_photo, width=145)
    else:
        st.markdown(
            f"""
            <div style="
                width:132px;height:132px;border-radius:50%;
                display:flex;align-items:center;justify-content:center;
                background:linear-gradient(135deg,#B88B43,#E6CD91);
                color:#17291D;font-size:38px;font-weight:800;
                border:4px solid #D9B875;margin:8px auto;">
                {initials}
            </div>
            """,
            unsafe_allow_html=True
        )

with hero_right:
    identity_label = (
        existing_identity
        if existing_identity != "Not specified"
        else "Family identity not set"
    )

    st.markdown(
        f"""
        <div class="hero-name">{user_name}</div>
        <div class="hero-meta">
            {user_email if user_email else "Email address not available"}<br>
            Build your family story by keeping your profile up to date.
        </div>
        <span class="identity-pill">{identity_label}</span>
        """,
        unsafe_allow_html=True
    )

st.markdown('<div class="profile-card">', unsafe_allow_html=True)
progress_col, percentage_col = st.columns([4, 1], vertical_alignment="center")
with progress_col:
    st.markdown('<div class="completion-label">PROFILE COMPLETENESS</div>', unsafe_allow_html=True)
    st.progress(completion / 100)
with percentage_col:
    st.markdown(
        f'<div style="text-align:right;color:#E5C47C;font-size:25px;font-weight:800;">{completion}%</div>',
        unsafe_allow_html=True
    )
st.markdown(
    '<div class="profile-note">Complete your personal details and add a profile photo to make your family profile easier to recognize.</div>',
    unsafe_allow_html=True
)
st.markdown('</div>', unsafe_allow_html=True)


# ==================================================
# 7. PROFILE DETAILS FORM
# ==================================================

st.markdown('<div class="section-heading">Personal Information</div>', unsafe_allow_html=True)

with st.form("profile_form"):
    full_name = st.text_input(
        "Full Name",
        value=str(user_name),
        disabled=True
    )

    email = st.text_input(
        "Email Address",
        value=str(user_email),
        disabled=True
    )

    col1, col2 = st.columns(2)

    with col1:
        dob = st.date_input(
            "Date of Birth",
            value=existing_dob,
            min_value=date(1900, 1, 1),
            max_value=date.today(),
            format="DD/MM/YYYY"
        )

    with col2:
        gender_options = [
            "Select", "Female", "Male", "Other", "Prefer not to say"
        ]
        gender_index = (
            gender_options.index(existing_gender)
            if existing_gender in gender_options else 0
        )
        gender = st.selectbox(
            "Gender",
            gender_options,
            index=gender_index
        )

    st.markdown('<div class="section-heading">My Family Identity</div>', unsafe_allow_html=True)
    st.caption("Choose how you identify yourself in your family. This is your self-description; confirmed family connections are shown in the Family Tree.")

    # This field describes the member's own place in the family.
    # Keep "Spouse" for compatibility with profiles already saved,
    # while also offering the more specific Wife and Husband options.
    identity_options = (
        ["Not specified"]
        + relationship_options()
        + [
            "Father of the Family", "Mother of the Family",
            "Stepfather", "Stepmother", "Stepson", "Stepdaughter",
            "Stepbrother", "Stepsister",
            "Adoptive Father", "Adoptive Mother", "Adopted Son", "Adopted Daughter",
            "Guardian", "Ward",
        ]
    )
    identity_index = (
        identity_options.index(existing_identity)
        if existing_identity in identity_options else 0
    )
    family_identity = st.selectbox(
        "Who are you in your family?",
        identity_options,
        index=identity_index,
        format_func=lambda key: (
            relationship_option_label(key, st.session_state.get("lang", "en"))
            if canonical_relationship(key) else key
        ),
    )

    phone_number = st.text_input(
        "Phone Number",
        value=existing_phone,
        max_chars=20,
        placeholder="Enter your phone number"
    )

    about_me = st.text_area(
        "About Me",
        value=existing_about,
        placeholder="Write a little about yourself and your interests...",
        height=120,
        max_chars=1000
    )

    st.markdown('<div class="section-heading">Profile Photo</div>', unsafe_allow_html=True)
    uploaded_photo = st.file_uploader(
        "Upload a profile picture",
        type=["jpg", "jpeg", "png", "webp"],
        help="Maximum file size: 5 MB. Your photo will be resized before saving."
    )

    submitted = st.form_submit_button(
        "SAVE MY PROFILE",
        use_container_width=True
    )


# ==================================================
# 8. SAVE PROFILE
# ==================================================

if submitted:
    photo_path = existing_photo

    if uploaded_photo is not None:
        if uploaded_photo.size > 5 * 1024 * 1024:
            st.error("Please choose an image smaller than 5 MB.")
            st.stop()

        try:
            image = Image.open(uploaded_photo)
            image = ImageOps.exif_transpose(image).convert("RGB")
            image.thumbnail((900, 900))

            upload_folder = Path("uploads") / "profile_photos"
            upload_folder.mkdir(parents=True, exist_ok=True)

            unique_filename = f"user_{user_id}_{uuid.uuid4().hex}.jpg"
            saved_path = upload_folder / unique_filename
            image.save(saved_path, format="JPEG", quality=88, optimize=True)

            photo_path = str(saved_path)
        except Exception as error:
            st.error(f"Unable to process this image. Please choose another picture. Details: {error}")
            st.stop()

    connection = get_connection()

    if connection is None:
        st.error("Database connection failed. Your profile was not saved.")
        st.stop()

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO family_profiles
            (
                user_id, date_of_birth, gender, family_identity,
                phone_number, about_me, photo_path
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                date_of_birth = VALUES(date_of_birth),
                gender = VALUES(gender),
                family_identity = VALUES(family_identity),
                phone_number = VALUES(phone_number),
                about_me = VALUES(about_me),
                photo_path = VALUES(photo_path)
        """, (
            user_id,
            dob,
            None if gender == "Select" else gender,
            None if family_identity == "Not specified" else family_identity,
            phone_number.strip() or None,
            about_me.strip() or None,
            photo_path
        ))

        connection.commit()
        st.success("Your profile has been saved successfully!")
        st.rerun()

    except Exception as error:
        connection.rollback()
        st.error(f"Unable to save your profile: {error}")

    finally:
        if cursor:
            cursor.close()
        connection.close()


# ==================================================
# 9. FOOTER
# ==================================================

st.divider()
st.markdown("""
<div style="
    text-align:center;
    color:#81958A;
    font-size:11px;
    padding:18px;
    letter-spacing:1px;">
    FAMILYCONNECT © 2026<br><br>
    PRESERVING ROOTS. CONNECTING GENERATIONS.
</div>
""", unsafe_allow_html=True)
