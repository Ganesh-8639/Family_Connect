from database import get_connection


# ==================================================
# 1. RELATIONSHIP REVERSAL
# ==================================================

def get_reverse_relationship(relationship_type, gender=None):
    """If B is the <relationship_type> of A, what is A to B?  (see relationships.py)"""
    from relationships import reverse
    return reverse(relationship_type, gender)


# ==================================================
# 2. CREATE PENDING RELATIONSHIP
# ==================================================

def create_pending_relationship(
    family_id,
    person_id,
    related_person_id,
    relationship_type
):
    """Create a proposed relationship awaiting confirmation."""

    if person_id == related_person_id:
        return False, "A person cannot be related to themselves."

    if not relationship_type or not relationship_type.strip():
        return False, "Please provide a relationship type."

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT COUNT(*)
            FROM family_people
            WHERE family_id = %s
            AND person_id IN (%s, %s)
        """, (family_id, person_id, related_person_id))

        if cursor.fetchone()[0] != 2:
            return False, "Both people must belong to the same family."

        cursor.execute("""
            SELECT relationship_id, status
            FROM family_person_relationships
            WHERE family_id = %s
            AND (
                (person_id = %s AND related_person_id = %s)
                OR
                (person_id = %s AND related_person_id = %s)
            )
        """, (
            family_id,
            person_id,
            related_person_id,
            related_person_id,
            person_id
        ))

        existing = cursor.fetchone()

        if existing:
            return False, (
                f"A relationship already exists between these people "
                f"(status: {existing[1]})."
            )

        normalized_rel = relationship_type.strip().title()
        if normalized_rel == "Fiance":
            normalized_rel = "Fiancé"

        cursor.execute("""
            INSERT INTO family_person_relationships (
                family_id,
                person_id,
                related_person_id,
                relationship_type,
                status
            )
            VALUES (%s, %s, %s, %s, 'pending')
        """, (
            family_id,
            person_id,
            related_person_id,
            normalized_rel
        ))

        connection.commit()

        return True, "Relationship submitted for confirmation."

    except Exception as error:
        connection.rollback()
        return False, str(error)

    finally:
        cursor.close()
        connection.close()


# ==================================================
# 3. CONFIRM RELATIONSHIP
# ==================================================

def confirm_relationship(relationship_id, accepting_user_id):
    """Only the account linked to the invited person can confirm."""

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                r.related_person_id,
                r.family_id,
                p.account_user_id
            FROM family_person_relationships r
            JOIN family_people p
                ON p.person_id = r.related_person_id
                AND p.family_id = r.family_id
            WHERE r.relationship_id = %s
            AND r.status = 'pending'
            FOR UPDATE
        """, (relationship_id,))

        result = cursor.fetchone()

        if not result:
            return False, "Pending relationship not found."

        if result[2] != accepting_user_id:
            return False, "You are not authorised to confirm this relationship."

        cursor.execute("""
            UPDATE family_person_relationships
            SET status = 'confirmed',
                confirmed_at = CURRENT_TIMESTAMP
            WHERE relationship_id = %s
            AND status = 'pending'
        """, (relationship_id,))

        if cursor.rowcount != 1:
            connection.rollback()
            return False, "Relationship could not be confirmed."

        connection.commit()

        return True, "Relationship confirmed successfully."

    except Exception as error:
        connection.rollback()
        return False, str(error)

    finally:
        cursor.close()
        connection.close()


# ==================================================
# 4. REJECT PENDING RELATIONSHIP
# ==================================================

def reject_relationship(relationship_id, accepting_user_id):
    """Allow the invited person to reject a proposed relationship."""

    connection = get_connection()

    if connection is None:
        return False, "Database connection failed."

    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE family_person_relationships r
            JOIN family_people p
                ON p.person_id = r.related_person_id
                AND p.family_id = r.family_id
            SET r.status = 'rejected'
            WHERE r.relationship_id = %s
            AND r.status = 'pending'
            AND p.account_user_id = %s
        """, (relationship_id, accepting_user_id))

        if cursor.rowcount != 1:
            connection.rollback()
            return False, "You are not authorised to reject this relationship."

        connection.commit()

        return True, "Relationship rejected successfully."

    except Exception as error:
        connection.rollback()
        return False, str(error)

    finally:
        cursor.close()
        connection.close()


# ==================================================
# 5. GET CONFIRMED RELATIONSHIPS
# ==================================================

def get_confirmed_relationships(person_id, family_id):
    """Retrieve confirmed relationships from the current person's perspective."""

    connection = get_connection()

    if connection is None:
        return []

    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                r.relationship_id,
                r.person_id,
                r.related_person_id,
                r.relationship_type,
                p.full_name,
                p.gender,
                p.account_user_id
            FROM family_person_relationships r
            JOIN family_people p
                ON p.person_id = r.related_person_id
                AND p.family_id = r.family_id
            WHERE r.family_id = %s
            AND r.person_id = %s
            AND r.status = 'confirmed'

            UNION ALL

            SELECT
                r.relationship_id,
                r.person_id,
                r.related_person_id,
                r.relationship_type,
                p.full_name,
                p.gender,
                p.account_user_id
            FROM family_person_relationships r
            JOIN family_people p
                ON p.person_id = r.person_id
                AND p.family_id = r.family_id
            WHERE r.family_id = %s
            AND r.related_person_id = %s
            AND r.status = 'confirmed'
        """, (
            family_id,
            person_id,
            family_id,
            person_id
        ))

        rows = cursor.fetchall()

        relationships = []

        for row in rows:

            relationship_id = row[0]
            first_person_id = row[1]
            related_person_id = row[2]
            relationship_type = row[3]
            name = row[4]
            gender = row[5]
            account_user_id = row[6]

            if first_person_id == person_id:
                displayed_relationship = relationship_type
            else:
                cursor.execute("""
                    SELECT gender
                    FROM family_people
                    WHERE person_id = %s
                    AND family_id = %s
                """, (person_id, family_id))

                current_person = cursor.fetchone()
                current_gender = current_person[0] if current_person else None

                displayed_relationship = get_reverse_relationship(
                    relationship_type,
                    current_gender
                )

            relationships.append({
                "relationship_id": relationship_id,
                "person_id": (
                    related_person_id
                    if first_person_id == person_id
                    else first_person_id
                ),
                "name": name,
                "gender": gender,
                "account_user_id": account_user_id,
                "relationship": displayed_relationship
            })

        return relationships

    except Exception as error:
        print("Unable to retrieve relationships:", error)
        return []

    finally:
        cursor.close()
        connection.close()


# ==================================================
# 6. GET PENDING RELATIONSHIPS FOR AN ACCOUNT
# ==================================================

def get_pending_relationships(user_id):
    """Get pending relationships awaiting this user's confirmation."""

    connection = get_connection()

    if connection is None:
        return []

    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                r.relationship_id,
                r.family_id,
                r.person_id,
                r.related_person_id,
                r.relationship_type,
                p.full_name
            FROM family_person_relationships r
            JOIN family_people p
                ON p.person_id = r.person_id
                AND p.family_id = r.family_id
            JOIN family_people invited
                ON invited.person_id = r.related_person_id
                AND invited.family_id = r.family_id
            WHERE invited.account_user_id = %s
            AND r.status = 'pending'
        """, (user_id,))

        return cursor.fetchall()

    except Exception as error:
        print("Unable to retrieve pending relationships:", error)
        return []

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":

    connection = get_connection()

    if connection:
        print("Database connection successful!")

        cursor = connection.cursor()

        cursor.execute("""
            SELECT COUNT(*)
            FROM family_person_relationships
        """)

        print(
            "Current relationship records:",
            cursor.fetchone()[0]
        )

        cursor.close()
        connection.close()

    else:
        print("Database connection failed!")