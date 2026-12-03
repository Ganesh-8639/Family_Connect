
from database import get_connection


# ==================================================
# 1. USERS TABLE
# ==================================================

def create_users_table(cursor):

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INT AUTO_INCREMENT PRIMARY KEY,
            full_name VARCHAR(100) NOT NULL,
            email VARCHAR(150) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB
    """)


# ==================================================
# 2. SHARED FAMILIES TABLE
# ==================================================

def create_families_table(cursor):

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS families (
            family_id INT AUTO_INCREMENT PRIMARY KEY,
            family_name VARCHAR(150) NOT NULL,
            created_by_user_id INT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            CONSTRAINT fk_family_creator
                FOREIGN KEY (created_by_user_id)
                REFERENCES users(user_id)
                ON DELETE CASCADE,

            INDEX idx_family_creator (created_by_user_id)
        ) ENGINE=InnoDB
    """)


# ==================================================
# 3. FAMILY PEOPLE TABLE
# ==================================================

def create_family_people_table(cursor):

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS family_people (
            person_id INT AUTO_INCREMENT PRIMARY KEY,
            family_id INT NOT NULL,
            account_user_id INT NULL,

            full_name VARCHAR(100) NOT NULL,
            email VARCHAR(150) NULL,

            date_of_birth DATE NULL,
            gender VARCHAR(30) NULL,
            phone_number VARCHAR(20) NULL,
            about_me TEXT NULL,
            photo_path VARCHAR(500) NULL,

            is_family_creator BOOLEAN DEFAULT FALSE,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            CONSTRAINT fk_person_family
                FOREIGN KEY (family_id)
                REFERENCES families(family_id)
                ON DELETE CASCADE,

            CONSTRAINT fk_person_account
                FOREIGN KEY (account_user_id)
                REFERENCES users(user_id)
                ON DELETE SET NULL,

            UNIQUE KEY unique_family_account (
                family_id,
                account_user_id
            ),

            INDEX idx_person_family (family_id),
            INDEX idx_person_email (email)
        ) ENGINE=InnoDB
    """)


# ==================================================
# 4. FAMILY RELATIONSHIPS TABLE
# ==================================================

def create_family_relationships_table(cursor):

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS family_relationships (
            relationship_id INT AUTO_INCREMENT PRIMARY KEY,

            family_id INT NOT NULL,
            person_id INT NOT NULL,
            related_person_id INT NOT NULL,

            relationship_type VARCHAR(50) NOT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            CONSTRAINT fk_relationship_family
                FOREIGN KEY (family_id)
                REFERENCES families(family_id)
                ON DELETE CASCADE,

            CONSTRAINT fk_relationship_person
                FOREIGN KEY (person_id)
                REFERENCES family_people(person_id)
                ON DELETE CASCADE,

            CONSTRAINT fk_relationship_related
                FOREIGN KEY (related_person_id)
                REFERENCES family_people(person_id)
                ON DELETE CASCADE,

            UNIQUE KEY unique_family_relationship (
                person_id,
                related_person_id,
                relationship_type
            ),

            INDEX idx_relationship_family (family_id)
        ) ENGINE=InnoDB
    """)


# ==================================================
# 5. FAMILY INVITATIONS TABLE
# ==================================================

def create_family_invitations_table(cursor):

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS family_invitations (
            invitation_id INT AUTO_INCREMENT PRIMARY KEY,

            family_id INT NOT NULL,

            inviter_user_id INT NOT NULL,
            inviter_person_id INT NOT NULL,

            invitee_name VARCHAR(100) NOT NULL,
            invitee_email VARCHAR(150) NOT NULL,

            relationship_to_inviter VARCHAR(50) NOT NULL,

            invitation_token CHAR(64) NOT NULL UNIQUE,

            status ENUM(
                'pending',
                'accepted',
                'declined',
                'expired'
            ) DEFAULT 'pending',

            expires_at DATETIME NOT NULL,

            accepted_user_id INT NULL,
            accepted_person_id INT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            CONSTRAINT fk_invitation_family
                FOREIGN KEY (family_id)
                REFERENCES families(family_id)
                ON DELETE CASCADE,

            CONSTRAINT fk_invitation_inviter
                FOREIGN KEY (inviter_user_id)
                REFERENCES users(user_id)
                ON DELETE CASCADE,

            CONSTRAINT fk_invitation_inviter_person
                FOREIGN KEY (inviter_person_id)
                REFERENCES family_people(person_id)
                ON DELETE CASCADE,

            CONSTRAINT fk_invitation_accepted_user
                FOREIGN KEY (accepted_user_id)
                REFERENCES users(user_id)
                ON DELETE SET NULL,

            CONSTRAINT fk_invitation_accepted_person
                FOREIGN KEY (accepted_person_id)
                REFERENCES family_people(person_id)
                ON DELETE SET NULL,

            INDEX idx_invitee_email (invitee_email),
            INDEX idx_invitation_status (status)
        ) ENGINE=InnoDB
    """)


# ==================================================
# 5b. TABLES USED BY THE APP PAGES
#     (profile, manually added members, relationship requests, password reset)
# ==================================================

def create_family_profiles_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS family_profiles (
            profile_id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL UNIQUE,
            date_of_birth DATE NULL,
            gender VARCHAR(30) NULL,
            family_identity VARCHAR(80) NULL,
            phone_number VARCHAR(20) NULL,
            about_me TEXT NULL,
            photo_path VARCHAR(500) NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ON UPDATE CURRENT_TIMESTAMP,
            CONSTRAINT fk_profile_user
                FOREIGN KEY (user_id) REFERENCES users(user_id)
                ON DELETE CASCADE
        ) ENGINE=InnoDB
    """)


def create_family_members_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS family_members (
            member_id INT AUTO_INCREMENT PRIMARY KEY,
            owner_user_id INT NOT NULL,
            full_name VARCHAR(100) NOT NULL,
            date_of_birth DATE NULL,
            gender VARCHAR(30) NULL,
            relationship_to_owner VARCHAR(60) NOT NULL,
            phone_number VARCHAR(20) NULL,
            about_me TEXT NULL,
            family_side VARCHAR(40) NULL,
            photo_path VARCHAR(500) NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT fk_member_owner
                FOREIGN KEY (owner_user_id) REFERENCES users(user_id)
                ON DELETE CASCADE,
            INDEX idx_member_owner (owner_user_id)
        ) ENGINE=InnoDB
    """)


def create_family_person_relationships_table(cursor):
    # relationship_type holds a catalog name from relationships.py (e.g. "Wife")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS family_person_relationships (
            relationship_id INT AUTO_INCREMENT PRIMARY KEY,
            family_id INT NOT NULL,
            person_id INT NOT NULL,
            related_person_id INT NOT NULL,
            relationship_type VARCHAR(60) NOT NULL,
            status ENUM('pending','confirmed','rejected') DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            confirmed_at DATETIME NULL,
            CONSTRAINT fk_fpr_family
                FOREIGN KEY (family_id) REFERENCES families(family_id)
                ON DELETE CASCADE,
            CONSTRAINT fk_fpr_person
                FOREIGN KEY (person_id) REFERENCES family_people(person_id)
                ON DELETE CASCADE,
            CONSTRAINT fk_fpr_related
                FOREIGN KEY (related_person_id) REFERENCES family_people(person_id)
                ON DELETE CASCADE,
            UNIQUE KEY unique_fpr (person_id, related_person_id, relationship_type),
            INDEX idx_fpr_family (family_id),
            INDEX idx_fpr_status (status)
        ) ENGINE=InnoDB
    """)


def create_password_reset_tables(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS password_reset_tokens (
            token_id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            token_hash VARCHAR(255) NOT NULL UNIQUE,
            expires_at DATETIME NOT NULL,
            used_at DATETIME NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT fk_reset_user
                FOREIGN KEY (user_id) REFERENCES users(user_id)
                ON DELETE CASCADE,
            INDEX idx_reset_user (user_id)
        ) ENGINE=InnoDB
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS password_reset_email_queue (
            queue_id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            recipient_email VARCHAR(255) NOT NULL,
            encrypted_reset_url TEXT NOT NULL,
            status VARCHAR(20) DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            sent_at DATETIME NULL,
            CONSTRAINT fk_queue_user
                FOREIGN KEY (user_id) REFERENCES users(user_id)
                ON DELETE CASCADE
        ) ENGINE=InnoDB
    """)


# ==================================================
# 6. DATABASE SETUP
# ==================================================

def setup_database():

    connection = get_connection()

    if connection is None:
        print("Database connection failed.")
        return

    cursor = None

    try:

        cursor = connection.cursor()

        create_users_table(cursor)
        create_families_table(cursor)
        create_family_people_table(cursor)
        create_family_relationships_table(cursor)
        create_family_invitations_table(cursor)
        create_family_profiles_table(cursor)
        create_family_members_table(cursor)
        create_family_person_relationships_table(cursor)
        create_password_reset_tables(cursor)

        connection.commit()

        print("-----------------------------------")
        print("FamilyConnect database setup done!")
        print("-----------------------------------")
        print("Users table: Ready")
        print("Families table: Ready")
        print("Family people table: Ready")
        print("Family relationships table: Ready")
        print("Family invitations table: Ready")
        print("-----------------------------------")

    except Exception as error:

        connection.rollback()
        print("Database setup failed:", error)

    finally:

        if cursor:
            cursor.close()

        connection.close()


# ==================================================
# 7. RUN SETUP
# ==================================================

if __name__ == "__main__":
    setup_database()
