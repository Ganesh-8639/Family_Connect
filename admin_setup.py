"""FamilyConnect admin setup (run once, from the project folder).

    python admin_setup.py you@example.com

Creates the admin tables (safe to re-run) and gives the registered account with
that e-mail address the "developer" role, which has full access to the Admin
Console. Admin rights can only be granted this way or by an existing developer
inside the console - never from a public page.
"""

import sys

from database import get_connection


# ==================================================
# 1. ADMIN TABLES
# ==================================================

def create_admin_users_table(cursor):

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin_users (
            user_id INT PRIMARY KEY,
            role ENUM('developer', 'admin') NOT NULL DEFAULT 'admin',
            granted_by INT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            CONSTRAINT fk_admin_user
                FOREIGN KEY (user_id)
                REFERENCES users(user_id)
                ON DELETE CASCADE,

            CONSTRAINT fk_admin_granted_by
                FOREIGN KEY (granted_by)
                REFERENCES users(user_id)
                ON DELETE SET NULL
        ) ENGINE=InnoDB
    """)


def create_admin_audit_log_table(cursor):

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin_audit_log (
            log_id INT AUTO_INCREMENT PRIMARY KEY,
            admin_user_id INT NULL,
            admin_email VARCHAR(150) NOT NULL,
            action VARCHAR(60) NOT NULL,
            target_type VARCHAR(40) NOT NULL,
            target_id VARCHAR(60) NULL,
            details VARCHAR(1000) NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            CONSTRAINT fk_audit_admin
                FOREIGN KEY (admin_user_id)
                REFERENCES users(user_id)
                ON DELETE SET NULL,

            INDEX idx_audit_created (created_at),
            INDEX idx_audit_action (action)
        ) ENGINE=InnoDB
    """)


# ==================================================
# 2. PROMOTE DEVELOPER
# ==================================================

def promote_developer(cursor, email):

    cursor.execute(
        "SELECT user_id, full_name FROM users WHERE email = %s",
        (email.strip().lower(),)
    )
    user = cursor.fetchone()

    if user is None:
        return None

    cursor.execute("""
        INSERT INTO admin_users (user_id, role, granted_by)
        VALUES (%s, 'developer', NULL)
        ON DUPLICATE KEY UPDATE role = 'developer'
    """, (user[0],))

    return user


# ==================================================
# 3. RUN SETUP
# ==================================================

def setup_admin(email):

    connection = get_connection()

    if connection is None:
        print("Database connection failed.")
        return

    cursor = None

    try:
        cursor = connection.cursor()

        create_admin_users_table(cursor)
        create_admin_audit_log_table(cursor)

        user = promote_developer(cursor, email)

        if user is None:
            connection.rollback()
            print(f"No registered account uses '{email}'.")
            print("Register that account in FamilyConnect first, then run this again.")
            return

        connection.commit()

        print("-----------------------------------")
        print("FamilyConnect admin setup done!")
        print("-----------------------------------")
        print("Admin users table: Ready")
        print("Admin audit log table: Ready")
        print(f"Developer account: {user[1]} <{email.strip().lower()}>")
        print("-----------------------------------")

    except Exception as error:

        connection.rollback()
        print("Admin setup failed:", error)

    finally:

        if cursor:
            cursor.close()

        connection.close()


if __name__ == "__main__":

    if len(sys.argv) > 1:
        developer_email = sys.argv[1]
    else:
        developer_email = input("Developer account e-mail: ")

    setup_admin(developer_email)
