import streamlit as st
import html
from datetime import date
from database import get_connection
from common import show_sidebar
from family_tree_builder import (
    get_family_tree_data, get_user_tree_data, calculate_generations
)
from tree_view import render_tree_view
from relationships import (
    options as relationship_options,
    option_label as relationship_option_label,
)


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="FamilyConnect | My Family Tree",
    page_icon="🌳",
    layout="wide"
)

if not st.session_state.get("logged_in", False):
    st.switch_page("pages/1_Login.py")

user_id = st.session_state.get("user_id")
user_name = st.session_state.get("full_name", "Family Member")

show_sidebar("tree")


# ==================================================
# 2. DATABASE FUNCTION
# ==================================================

def get_reverse_relationship(relationship, gender=None):
    from relationships import reverse
    return reverse(relationship, gender)


def get_family_members():

    connection = get_connection()

    if connection is None:
        st.error("Database connection failed.")
        return []

    cursor = connection.cursor()

    try:
        members = []

        cursor.execute("""
            SELECT
                member_id,
                full_name,
                date_of_birth,
                gender,
                relationship_to_owner,
                phone_number,
                about_me,
                family_side
            FROM family_members
            WHERE owner_user_id = %s
            ORDER BY date_of_birth ASC
        """, (user_id,))

        members.extend(tuple(row) + ('manual',) for row in cursor.fetchall())

        cursor.execute("""
            SELECT fp.person_id, fp.family_id
            FROM family_people fp
            WHERE fp.account_user_id = %s
            ORDER BY
                CASE
                    WHEN EXISTS (
                        SELECT 1
                        FROM family_invitations fi
                        WHERE fi.family_id = fp.family_id
                          AND fi.accepted_user_id = fp.account_user_id
                          AND fi.status = 'accepted'
                    ) THEN 0
                    ELSE 1
                END,
                fp.person_id DESC
            LIMIT 1
        """, (user_id,))

        current_person = cursor.fetchone()

        if current_person:
            current_person_id, family_id = current_person

            cursor.execute("""
                SELECT
                    other_person.person_id,
                    other_person.full_name,
                    profile.date_of_birth,
                    profile.gender,
                    relationship.relationship_type,
                    profile.phone_number,
                    profile.about_me,
                    relationship.person_id,
                    relationship.related_person_id
                FROM family_person_relationships relationship
                JOIN family_people other_person
                    ON other_person.person_id = CASE
                        WHEN relationship.person_id = %s
                        THEN relationship.related_person_id
                        ELSE relationship.person_id
                    END
                LEFT JOIN family_profiles profile
                    ON profile.user_id = other_person.account_user_id
                WHERE relationship.family_id = %s
                    AND relationship.status = 'confirmed'
                    AND (
                        relationship.person_id = %s
                        OR relationship.related_person_id = %s
                    )
            """, (
                current_person_id,
                family_id,
                current_person_id,
                current_person_id
            ))

            invited_members = cursor.fetchall()

            for member in invited_members:
                member = list(member)

                relationship_name = member[4]

                if member[8] == current_person_id:
                    relationship_name = get_reverse_relationship(
                        relationship_name
                    )

                member[4] = relationship_name

                if relationship_name in ("Father", "Grandfather"):
                    member[7] = "Paternal"
                elif relationship_name in ("Mother", "Grandmother"):
                    member[7] = "Maternal"
                else:
                    member[7] = "Both / Immediate Family"

                members.append((
                    member[0],
                    member[1],
                    member[2],
                    member[3],
                    member[4],
                    member[5],
                    member[6],
                    member[7],
                    "invited"
                ))

        return members

    except Exception as error:
        st.error(f"Unable to load family members: {error}")
        return []

    finally:
        cursor.close()
        connection.close()


def delete_family_member(member_source, member_id):
    """Remove a member from the current user's family tree."""
    connection = get_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:
        if member_source == "manual":
            cursor.execute("""
                DELETE FROM family_members
                WHERE member_id = %s
                  AND owner_user_id = %s
            """, (member_id, user_id))

            if cursor.rowcount == 0:
                connection.rollback()
                return False, "This family member could not be found."

            connection.commit()
            return True, "Family member removed from your tree."

        if member_source == "invited":
            cursor.execute("""
                SELECT fp.person_id, fp.family_id
                FROM family_people fp
                WHERE fp.account_user_id = %s
                ORDER BY
                    CASE
                        WHEN EXISTS (
                            SELECT 1
                            FROM family_invitations fi
                            WHERE fi.family_id = fp.family_id
                              AND fi.accepted_user_id = fp.account_user_id
                              AND fi.status = 'accepted'
                        ) THEN 0
                        ELSE 1
                    END,
                    fp.person_id DESC
                LIMIT 1
            """, (user_id,))
            current_person = cursor.fetchone()

            if not current_person:
                connection.rollback()
                return False, "Your family membership could not be found."

            current_person_id, family_id = current_person

            cursor.execute("""
                SELECT account_user_id, is_family_creator
                FROM family_people
                WHERE person_id = %s AND family_id = %s
                FOR UPDATE
            """, (member_id, family_id))
            target = cursor.fetchone()

            if not target:
                connection.rollback()
                return False, "This invited member was not found in your family."

            target_account_id, is_family_creator = target

            if int(member_id) == int(current_person_id):
                connection.rollback()
                return False, "You cannot remove your own family membership."

            if is_family_creator:
                connection.rollback()
                return False, "The Family Network Owner cannot be removed."

            cursor.execute("""
                UPDATE family_invitations
                SET accepted_person_id = NULL
                WHERE family_id = %s
                  AND accepted_person_id = %s
            """, (family_id, member_id))

            cursor.execute("""
                UPDATE family_invitations
                SET status = 'expired'
                WHERE family_id = %s
                  AND inviter_person_id = %s
                  AND status = 'pending'
            """, (family_id, member_id))

            cursor.execute("""
                DELETE FROM family_person_relationships
                WHERE family_id = %s
                  AND (
                      person_id = %s
                      OR related_person_id = %s
                  )
            """, (family_id, member_id, member_id))

            cursor.execute("""
                UPDATE family_people
                SET account_user_id = NULL
                WHERE person_id = %s
                  AND family_id = %s
                  AND account_user_id IS NOT NULL
            """, (member_id, family_id))

            connection.commit()
            return True, (
                "Member removed from this family network. "
                "Their login account and personal profile were preserved."
            )

        connection.rollback()
        return False, "Unknown family member type."

    except Exception as error:
        connection.rollback()
        return False, f"Unable to remove family member: {error}"

    finally:
        cursor.close()
        connection.close()


# ==================================================
# 3. PAGE DESIGN
# ==================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Poppins:wght@500;600;700;800&display=swap');

.stApp {
    background:
        radial-gradient(ellipse at 5% 10%,rgba(35,100,69,.25),transparent 40%),
        linear-gradient(135deg,#071B16,#102C22 55%,#081A15);
    color:#F5EBD8;
    font-family:'Inter','Segoe UI',Arial,sans-serif;
}

[data-testid="stHeader"] {
    background:transparent;
}

#MainMenu, footer {
    visibility:hidden;
}

.block-container {
    max-width:1250px;
    padding-top:2rem;
}

.page-title {
    font-family:'Poppins','Segoe UI',Arial,sans-serif;
    font-size:38px;
    color:#E5C47C;
    font-weight:700;
}

.page-subtitle {
    color:#B8C9BA;
    font-size:14px;
    margin-bottom:25px;
}

.section-title {
    font-family:'Poppins','Segoe UI',Arial,sans-serif;
    color:#E5C47C;
    font-size:24px;
    margin-top:25px;
    margin-bottom:15px;
}

.member-card {
    background:linear-gradient(145deg,#193A2A,#14271E);
    border:1px solid rgba(226,196,124,.3);
    border-radius:15px;
    padding:20px;
    margin-bottom:15px;
    min-height:190px;
    transition:all .3s ease;
}

.member-card:hover {
    border-color:#D9B875;
    transform:translateY(-3px);
    box-shadow:0 8px 22px rgba(0,0,0,.18);
}

.member-name {
    color:#F1D69A;
    font-size:18px;
    font-weight:700;
    margin-bottom:12px;
}

.member-detail {
    color:#C3D0C5;
    font-size:13px;
    line-height:1.8;
}

.tree-center {
    background:linear-gradient(110deg,#B88B43,#E6CD91);
    color:#17291D;
    border-radius:15px;
    padding:18px;
    text-align:center;
    font-weight:700;
    margin:15px auto;
    max-width:350px;
}

.stTextInput label,
.stSelectbox label,
.stDateInput label,
.stTextArea label,
.stButton button,
.stFormSubmitButton button,
[data-testid='stMarkdownContainer'] {
    color:#E7DABF !important;
}

.stTextInput input,
.stTextArea textarea {
    background:rgba(255,255,255,.08) !important;
    color:white !important;
    border:1px solid rgba(226,196,124,.3) !important;
    border-radius:10px !important;
}

.stForm {
    background:rgba(255,255,255,.035) !important;
    border:1px solid rgba(226,196,124,.25) !important;
    border-radius:16px !important;
    padding:22px !important;
}

.stFormSubmitButton button,
.stButton button {
    background:linear-gradient(110deg,#B88B43,#E6CD91) !important;
    color:#17291D !important;
    border:none !important;
    border-radius:10px !important;
    font-weight:700 !important;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 5. PAGE HEADER
# ==================================================

st.html("""
<div class="page-title">🌳 My Family Tree</div>

<div class="page-subtitle">
    Discover your roots. Connect your generations.
    Preserve your family story.
</div>
""")

safe_user_name = html.escape(str(user_name))

st.html(f"""
<div class="tree-center">
    👤 {safe_user_name}<br>
    <span style="font-size:12px;font-weight:400;">
        FAMILY TREE OWNER
    </span>
</div>
""")


# ==================================================
# 6. INTERACTIVE FAMILY TREE VIEW
# ==================================================

st.html("""
<div class="section-title">Interactive Family Tree</div>
<div style="color:#B8C9BA;font-size:13px;margin:-7px 0 14px 0;">
    Explore the family members connected through confirmed relationships.
</div>
""")

def get_pending_invitation_notes(account_id, account_email):
    """Invitations that are still waiting, so the tree never looks 'stuck'."""
    received, sent = [], []
    connection = get_connection()
    if connection is None:
        return received, sent
    cursor = connection.cursor()
    try:
        if account_email:
            cursor.execute("""
                SELECT u.full_name, i.relationship_to_inviter
                FROM family_invitations i
                JOIN users u ON u.user_id = i.inviter_user_id
                WHERE i.invitee_email = %s AND i.status = 'pending'
                  AND i.expires_at > NOW()
                ORDER BY i.created_at DESC
            """, (str(account_email).strip().lower(),))
            received = cursor.fetchall()
        cursor.execute("""
            SELECT invitee_name, relationship_to_inviter
            FROM family_invitations
            WHERE inviter_user_id = %s AND status = 'pending'
              AND expires_at > NOW()
            ORDER BY created_at DESC
        """, (account_id,))
        sent = cursor.fetchall()
    except Exception:
        pass
    finally:
        cursor.close()
        connection.close()
    return received, sent


try:
    received_notes, sent_notes = get_pending_invitation_notes(
        user_id, st.session_state.get("email")
    )
    note_style = (
        "padding:14px 18px;margin:0 0 12px 0;border-radius:14px;"
        "background:rgba(229,196,124,.10);border:1px solid rgba(229,196,124,.45);"
        "color:#F5EBD8;font-size:14px;line-height:1.55;"
    )
    for inviter_name, relation in received_notes:
        st.html(
            f'<div style="{note_style}">📩 <b style="color:#F0D59E">{html.escape(str(inviter_name))}</b> '
            f'invited you to join their family (you as their {html.escape(str(relation).lower())}). '
            f'Open <b style="color:#F0D59E">Received Invitations</b> in the sidebar to confirm it. '
            f'Once you accept, they appear in your tree.</div>'
        )
    for invitee_name, relation in sent_notes:
        st.html(
            f'<div style="{note_style}opacity:.9">⏳ Waiting for '
            f'<b style="color:#F0D59E">{html.escape(str(invitee_name))}</b> to accept your invitation '
            f'({html.escape(str(relation).lower())}). They will appear here once they do.</div>'
        )

    interactive_tree_data = get_user_tree_data(user_id)

    if interactive_tree_data["members"]:
        interactive_generation_data = calculate_generations(interactive_tree_data)
        render_tree_view(interactive_tree_data, interactive_generation_data)

        hidden_count = len(interactive_generation_data.get("unassigned_person_ids") or [])
        if hidden_count:
            st.caption(
                f"{hidden_count} family member(s) are not yet connected to you "
                f"through a confirmed relationship."
            )
    else:
        st.info(
            "Your interactive family tree will appear here once your family "
            "network has been created or you have joined one. You can still "
            "manage manually added family members below."
        )
except Exception as tree_error:
    st.warning(
        "The interactive tree could not be loaded. Your existing family-member "
        "management tools are still available below."
    )
    st.caption(f"Details: {tree_error}")


# ==================================================
# 7. ADD FAMILY MEMBER
# ==================================================

st.html("""
<div class="section-title">＋ Add a Family Member</div>
""")

with st.expander("Create a new family member profile", expanded=True):

    with st.form("add_family_member_form"):

        full_name = st.text_input(
            "Full Name",
            placeholder="Enter family member's name"
        )

        col1, col2 = st.columns(2)

        with col1:
            relationship = st.selectbox(
                "Relationship to You",
                relationship_options(),
                format_func=lambda key: relationship_option_label(
                    key, st.session_state.get("lang", "en")
                ),
            )

        with col2:
            family_side = st.selectbox(
                "Family Side",
                [
                    "Paternal",
                    "Maternal",
                    "Both / Immediate Family"
                ]
            )

        col3, col4 = st.columns(2)

        with col3:
            date_of_birth = st.date_input(
                "Date of Birth",
                value=None,
                min_value=date(1900, 1, 1),
                max_value=date.today(),
                format="DD/MM/YYYY"
            )

        with col4:
            gender = st.selectbox(
                "Gender",
                [
                    "Male",
                    "Female",
                    "Other",
                    "Prefer not to say"
                ]
            )

        phone_number = st.text_input(
            "Phone Number (Optional)",
            placeholder="Enter phone number"
        )

        about_me = st.text_area(
            "About This Person (Optional)",
            placeholder="Write a little about this family member..."
        )

        submitted = st.form_submit_button(
            "SAVE FAMILY MEMBER →",
            use_container_width=True
        )

    if submitted:

        if not full_name.strip():

            st.error("Please enter the family member's name.")

        else:

            connection = get_connection()

            if connection is None:

                st.error("Unable to connect to the database.")

            else:

                cursor = connection.cursor()

                try:

                    cursor.execute("""
                        INSERT INTO family_members (
                            owner_user_id,
                            full_name,
                            date_of_birth,
                            gender,
                            relationship_to_owner,
                            phone_number,
                            about_me,
                            family_side
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        user_id,
                        full_name.strip(),
                        date_of_birth,
                        gender,
                        relationship,
                        phone_number.strip() or None,
                        about_me.strip() or None,
                        family_side
                    ))

                    connection.commit()

                    st.success(
                        f"{full_name} has been added to your family tree!"
                    )

                    st.rerun()

                except Exception as error:

                    connection.rollback()
                    st.error(f"Unable to save member: {error}")

                finally:

                    cursor.close()
                    connection.close()


# ==================================================
# 9. DISPLAY FAMILY MEMBER CARDS
# ==================================================

members = get_family_members()

st.html("""
<div class="section-title">Your Family Members</div>
""")

st.caption(f"Total family members added: {len(members)}")


def display_members(title, member_list):

    safe_title = html.escape(title)

    st.html(f"""
    <div class="section-title">{safe_title}</div>
    """)

    if not member_list:
        st.caption("No members added to this branch yet.")
        return

    columns = st.columns(2)

    for index, member in enumerate(member_list):

        member_id = member[0]
        name = html.escape(str(member[1] or "Unnamed"))
        dob = member[2]
        gender_value = html.escape(str(member[3] or "Not provided"))
        relation = html.escape(str(member[4] or "Not provided"))
        phone = html.escape(str(member[5] or "Not provided"))
        about = html.escape(str(member[6] or ""))
        member_source = member[8]

        dob_text = (
            dob.strftime("%d %B %Y")
            if dob else "Not provided"
        )

        delete_key = f"delete_{member_source}_{member_id}"
        confirm_key = f"confirm_{member_source}_{member_id}"

        with columns[index % 2]:

            st.html(f"""
            <div class="member-card">

                <div class="member-name">
                    👤 {name}
                </div>

                <div class="member-detail">
                    <b>Relationship:</b> {relation}
                </div>

                <div class="member-detail">
                    <b>Date of Birth:</b> {dob_text}
                </div>

                <div class="member-detail">
                    <b>Gender:</b> {gender_value}
                </div>

                <div class="member-detail">
                    <b>Phone:</b> {phone}
                </div>

                <div class="member-detail">
                    <b>Member ID:</b> {member_id}
                </div>

                {"<div class='member-detail'><b>About:</b> " + about + "</div>" if about else ""}

            </div>
            """)

            if st.button(
                "🗑 Delete Member",
                key=delete_key,
                use_container_width=True
            ):
                st.session_state["pending_family_member_delete"] = {
                    "source": member_source,
                    "id": member_id,
                    "name": html.unescape(name)
                }
                st.rerun()

            pending_delete = st.session_state.get(
                "pending_family_member_delete"
            )

            if (
                pending_delete
                and pending_delete["source"] == member_source
                and pending_delete["id"] == member_id
            ):
                st.warning(
                    f"Are you sure you want to remove "
                    f"{pending_delete['name']} from this family tree?"
                )

                confirm_col, cancel_col = st.columns(2)

                with confirm_col:
                    if st.button(
                        "Confirm Delete",
                        key=confirm_key,
                        type="primary",
                        use_container_width=True
                    ):
                        success, message = delete_family_member(
                            member_source,
                            member_id
                        )

                        st.session_state.pop(
                            "pending_family_member_delete",
                            None
                        )

                        if success:
                            st.success(message)
                        else:
                            st.error(message)

                        st.rerun()

                with cancel_col:
                    if st.button(
                        "Cancel",
                        key=f"cancel_{member_source}_{member_id}",
                        use_container_width=True
                    ):
                        st.session_state.pop(
                            "pending_family_member_delete",
                            None
                        )
                        st.rerun()


# ==================================================
# 10. SEPARATE FAMILY BRANCHES
# ==================================================

if not members:

    st.info(
        "Your family tree is waiting to grow. "
        "Add your first family member using the form above."
    )

else:

    paternal_members = [
        member for member in members
        if member[7] == "Paternal"
    ]

    maternal_members = [
        member for member in members
        if member[7] == "Maternal"
    ]

    immediate_members = [
        member for member in members
        if member[7] == "Both / Immediate Family"
    ]

    display_members(
        "Father's Side · Paternal",
        paternal_members
    )

    display_members(
        "Mother's Side · Maternal",
        maternal_members
    )

    display_members(
        "Immediate Family",
        immediate_members
    )


# ==================================================
# 11. FOOTER
# ==================================================

st.divider()

st.html("""
<div style="
    text-align:center;
    color:#81958A;
    font-size:11px;
    padding:15px;">

    FAMILYCONNECT © 2026<br><br>
    PRESERVING ROOTS. CONNECTING GENERATIONS.

</div>
""")