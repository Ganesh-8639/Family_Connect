import secrets
from datetime import datetime, timedelta

from database import get_connection
from relationships import canonical as canonical_relationship


# ==================================================
# 1. CREATE A SECURE FAMILY INVITATION
# ==================================================

def create_invitation(
    family_id,
    inviter_user_id,
    inviter_person_id,
    invitee_name,
    relationship_to_inviter,
    invitee_email=None,
    expiry_days=7
):
    """Create a secure invitation for a relative."""

    if not invitee_name or not invitee_name.strip():
        return False, "Please enter the invitee's name.", None

    if not relationship_to_inviter or not relationship_to_inviter.strip():
        return False, "Please select the relationship.", None

    relationship_to_inviter = canonical_relationship(relationship_to_inviter)
    if relationship_to_inviter is None:
        return False, "Please select a valid family relationship.", None

    if expiry_days < 1:
        return False, "Invitation expiry must be at least one day.", None

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed.", None

    cursor = connection.cursor()

    try:
        # Verify that the inviter owns this family identity.
        cursor.execute("""
            SELECT person_id
            FROM family_people
            WHERE person_id = %s
            AND family_id = %s
            AND account_user_id = %s
        """, (
            inviter_person_id,
            family_id,
            inviter_user_id
        ))

        if not cursor.fetchone():
            return False, "You are not authorised to invite members to this family.", None

        # Generate a cryptographically secure 64-character token.
        invitation_token = secrets.token_hex(32)

        expires_at = datetime.now() + timedelta(days=expiry_days)

        normalized_rel = relationship_to_inviter.strip().title()
        if normalized_rel == "Fiance":
            normalized_rel = "Fiancé"

        cursor.execute("""
            INSERT INTO family_invitations (
                family_id,
                inviter_user_id,
                inviter_person_id,
                invitee_name,
                invitee_email,
                relationship_to_inviter,
                invitation_token,
                status,
                expires_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'pending', %s)
        """, (
            family_id,
            inviter_user_id,
            inviter_person_id,
            invitee_name.strip(),
            invitee_email.strip() if invitee_email and invitee_email.strip() else None,
            normalized_rel,
            invitation_token,
            expires_at
        ))

        connection.commit()

        return True, "Invitation created successfully.", invitation_token

    except Exception as error:
        connection.rollback()
        return False, str(error), None

    finally:
        cursor.close()
        connection.close()


# ==================================================
# 2. GET INVITATION DETAILS USING TOKEN
# ==================================================

def get_invitation_by_token(invitation_token):
    """Retrieve invitation details without accepting the invitation."""

    if not invitation_token:
        return None

    connection = get_connection()

    if connection is None:
        return None

    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                i.invitation_id,
                i.family_id,
                i.inviter_user_id,
                i.inviter_person_id,
                i.invitee_name,
                i.invitee_email,
                i.relationship_to_inviter,
                i.status,
                i.expires_at,
                inviter.full_name,
                family.family_name
            FROM family_invitations i
            JOIN users inviter
                ON inviter.user_id = i.inviter_user_id
            JOIN families family
                ON family.family_id = i.family_id
            WHERE i.invitation_token = %s
        """, (invitation_token,))

        invitation = cursor.fetchone()

        if not invitation:
            return None

        return {
            "invitation_id": invitation[0],
            "family_id": invitation[1],
            "inviter_user_id": invitation[2],
            "inviter_person_id": invitation[3],
            "invitee_name": invitation[4],
            "invitee_email": invitation[5],
            "relationship_to_inviter": invitation[6],
            "status": invitation[7],
            "expires_at": invitation[8],
            "inviter_name": invitation[9],
            "family_name": invitation[10]
        }

    except Exception as error:
        print("Invitation lookup failed:", error)
        return None

    finally:
        cursor.close()
        connection.close()


# ==================================================
# 3. ACCEPT INVITATION
# ==================================================

def accept_invitation(
    invitation_token,
    accepting_user_id,
    confirmed_relationship=None
):
    """
    Accept an invitation after the invitee confirms
    or corrects the proposed relationship.

    Relationship convention:
    person_id = inviter
    related_person_id = invited member

    relationship_type describes how the invited member
    is related to the inviter.
    """

    if not invitation_token:
        return False, "Invalid invitation token.", None

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed.", None

    cursor = connection.cursor()

    try:
        # Lock the invitation during acceptance.
        cursor.execute("""
            SELECT
                invitation_id,
                family_id,
                inviter_user_id,
                inviter_person_id,
                invitee_name,
                invitee_email,
                relationship_to_inviter,
                status,
                expires_at
            FROM family_invitations
            WHERE invitation_token = %s
            FOR UPDATE
        """, (invitation_token,))

        invitation = cursor.fetchone()

        if not invitation:
            return False, "Invitation not found.", None

        invitation_id = invitation[0]
        family_id = invitation[1]
        inviter_user_id = invitation[2]
        inviter_person_id = invitation[3]
        invitee_email = invitation[5]
        status = invitation[7]
        expires_at = invitation[8]

        # Check invitation status.
        if status != "pending":
            return False, f"This invitation is already {status}.", None

        # Check invitation expiry.
        if expires_at <= datetime.now():
            cursor.execute("""
                UPDATE family_invitations
                SET status = 'expired'
                WHERE invitation_id = %s
                AND status = 'pending'
            """, (invitation_id,))

            connection.commit()
            return False, "This invitation has expired.", None

        # Verify the accepting account.
        cursor.execute("""
            SELECT full_name, email
            FROM users
            WHERE user_id = %s
        """, (accepting_user_id,))

        accepting_user = cursor.fetchone()

        if not accepting_user:
            return False, "Your user account was not found.", None

        account_name = accepting_user[0]
        account_email = accepting_user[1]

        # Verify the invitation email if one was provided.
        if invitee_email:
            if account_email.strip().lower() != invitee_email.strip().lower():
                return False, (
                    "This invitation was issued to a different email address."
                ), None

        # Verify that the inviter still belongs to this family.
        cursor.execute("""
            SELECT person_id
            FROM family_people
            WHERE person_id = %s
            AND family_id = %s
            AND account_user_id = %s
        """, (
            inviter_person_id,
            family_id,
            inviter_user_id
        ))

        if not cursor.fetchone():
            return False, (
                "The inviter's family identity could not be verified."
            ), None

        # Prevent duplicate family membership.
        cursor.execute("""
            SELECT person_id
            FROM family_people
            WHERE family_id = %s
            AND account_user_id = %s
        """, (family_id, accepting_user_id))

        existing_person = cursor.fetchone()

        if existing_person:
            return False, (
                "Your account is already connected to this family."
            ), existing_person[0]

        # Require explicit relationship confirmation.
        if (
            not confirmed_relationship
            or not confirmed_relationship.strip()
        ):
            return False, (
                "Please confirm or correct the proposed relationship."
            ), None

        relationship = canonical_relationship(confirmed_relationship)

        if relationship is None:
            return False, (
                "Please select a valid family relationship."
            ), None

        # Create exactly one family identity for this account.
        cursor.execute("""
            INSERT INTO family_people (
                family_id,
                account_user_id,
                full_name,
                email,
                is_family_creator
            )
            VALUES (%s, %s, %s, %s, FALSE)
        """, (
            family_id,
            accepting_user_id,
            account_name,
            account_email
        ))

        new_person_id = cursor.lastrowid

        # Save the confirmed relationship.
        cursor.execute("""
            INSERT INTO family_person_relationships (
                family_id,
                person_id,
                related_person_id,
                relationship_type,
                status,
                confirmed_at
            )
            VALUES (%s, %s, %s, %s, 'confirmed', CURRENT_TIMESTAMP)
        """, (
            family_id,
            inviter_person_id,
            new_person_id,
            relationship
        ))

        # Update invitation status.
        cursor.execute("""
            UPDATE family_invitations
            SET status = 'accepted',
                accepted_user_id = %s,
                accepted_person_id = %s,
                relationship_to_inviter = %s
            WHERE invitation_id = %s
            AND status = 'pending'
        """, (
            accepting_user_id,
            new_person_id,
            relationship,
            invitation_id
        ))

        if cursor.rowcount != 1:
            raise Exception(
                "Invitation status could not be updated."
            )

        connection.commit()

        return (
            True,
            "Welcome! You have successfully joined the family.",
            new_person_id
        )

    except Exception as error:
        connection.rollback()
        return False, str(error), None

    finally:
        cursor.close()
        connection.close()