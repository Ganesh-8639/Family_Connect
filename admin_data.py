"""FamilyConnect admin data layer.

All database reads/writes used by pages/10_Admin.py live here. Every write:
  * re-checks the caller's role in the database (never trusts the session alone),
  * runs in one transaction together with its audit-log entry,
  * uses parameterised SQL only.

Roles
-----
  developer : full access (delete, set passwords, export data, manage admins)
  admin     : view + edit, but no deletes / passwords / exports / admin management
"""

import re
from contextlib import contextmanager
from datetime import datetime, timedelta

import bcrypt
import pandas as pd
import pymysql

from database import get_connection

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TABLE_RE = re.compile(r"^[A-Za-z0-9_]+$")

# Columns that must never be shown or exported.
SENSITIVE_COLUMNS = {
    "password_hash", "token_hash", "encrypted_reset_url", "invitation_token",
}

RELATIONSHIP_STATUSES = ["pending", "confirmed", "rejected"]
INVITATION_STATUSES = ["pending", "accepted", "declined", "expired"]


class AdminError(Exception):
    """Raised with a message that is safe to show to the administrator."""


# ==================================================
# 1. DATABASE HELPERS
# ==================================================

@contextmanager
def _db(commit=False):
    connection = get_connection()

    if connection is None:
        raise AdminError("Database connection failed. Check that MySQL is running.")

    cursor = connection.cursor(pymysql.cursors.DictCursor)

    try:
        yield cursor
        if commit:
            connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


def fetch_df(sql, params=()):
    with _db() as cur:
        cur.execute(sql, params)
        return pd.DataFrame(cur.fetchall())


def fetch_one(sql, params=()):
    with _db() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def scalar(sql, params=(), default=0):
    """Single value, or `default` if the query fails (e.g. table not created yet)."""
    try:
        row = fetch_one(sql, params)
        if row:
            value = next(iter(row.values()))
            return default if value is None else value
    except Exception:
        pass
    return default


def _like(text):
    text = (text or "").strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{text}%"


def _try_delete(cur, sql, params):
    """Delete from a table that may not exist in every installation."""
    try:
        cur.execute(sql, params)
    except pymysql.err.ProgrammingError:
        pass


# ==================================================
# 2. AUTHORISATION + AUDIT
# ==================================================

def admin_tables_ready():
    try:
        fetch_one("SELECT 1 FROM admin_users LIMIT 1")
        fetch_one("SELECT 1 FROM admin_audit_log LIMIT 1")
        return True
    except Exception:
        return False


def get_admin_role(user_id):
    """Return 'developer', 'admin' or None."""
    if not user_id:
        return None
    try:
        row = fetch_one("SELECT role FROM admin_users WHERE user_id = %s", (user_id,))
    except Exception:
        return None
    return row["role"] if row else None


def _authorize(cur, admin, dev_only=False):
    cur.execute("SELECT role FROM admin_users WHERE user_id = %s", (admin.get("user_id"),))
    row = cur.fetchone()

    if not row:
        raise AdminError("You no longer have administrator access.")

    if dev_only and row["role"] != "developer":
        raise AdminError("This action is restricted to the developer account.")

    return row["role"]


def _audit(cur, admin, action, target_type, target_id=None, details=""):
    cur.execute("""
        INSERT INTO admin_audit_log
            (admin_user_id, admin_email, action, target_type, target_id, details)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        admin.get("user_id"),
        admin.get("email") or "",
        action,
        target_type,
        None if target_id is None else str(target_id),
        (details or "")[:1000],
    ))


def log_denied_access(user_id, email):
    try:
        with _db(commit=True) as cur:
            _audit(cur, {"user_id": user_id, "email": email},
                   "access_denied", "admin_console", None,
                   "Non-admin account tried to open the Admin Console")
    except Exception:
        pass


# ==================================================
# 3. OVERVIEW
# ==================================================

def overview_stats():
    queries = {
        "users": "SELECT COUNT(*) FROM users",
        "new_users_7d": "SELECT COUNT(*) FROM users WHERE created_at >= NOW() - INTERVAL 7 DAY",
        "families": "SELECT COUNT(*) FROM families",
        "people": "SELECT COUNT(*) FROM family_people",
        "relationships": "SELECT COUNT(*) FROM family_person_relationships",
        "pending_relationships": "SELECT COUNT(*) FROM family_person_relationships WHERE status = 'pending'",
        "pending_invites": "SELECT COUNT(*) FROM family_invitations WHERE status = 'pending'",
        "active_resets": ("SELECT COUNT(*) FROM password_reset_tokens "
                          "WHERE used_at IS NULL AND expires_at > NOW()"),
        "admins": "SELECT COUNT(*) FROM admin_users",
    }
    return {key: int(scalar(sql)) for key, sql in queries.items()}


def signups_last_30_days():
    df = fetch_df("""
        SELECT DATE(created_at) AS day, COUNT(*) AS signups
        FROM users
        WHERE created_at >= CURDATE() - INTERVAL 29 DAY
        GROUP BY DATE(created_at)
    """)
    days = pd.date_range(end=pd.Timestamp.today().normalize(), periods=30)
    series = pd.Series(0, index=days, name="New accounts")
    if not df.empty:
        df["day"] = pd.to_datetime(df["day"])
        for _, row in df.iterrows():
            if row["day"] in series.index:
                series[row["day"]] = int(row["signups"])
    return series


def invitation_status_counts():
    df = fetch_df("SELECT status, COUNT(*) AS total FROM family_invitations GROUP BY status")
    counts = pd.Series(0, index=INVITATION_STATUSES, name="Invitations")
    if not df.empty:
        for _, row in df.iterrows():
            if row["status"] in counts.index:
                counts[row["status"]] = int(row["total"])
    return counts


# ==================================================
# 4. USERS
# ==================================================

def list_users(search=""):
    return fetch_df("""
        SELECT u.user_id, u.full_name, u.email, u.created_at,
               (SELECT COUNT(*) FROM family_people fp
                 WHERE fp.account_user_id = u.user_id) AS family_links,
               a.role AS admin_role
        FROM users u
        LEFT JOIN admin_users a ON a.user_id = u.user_id
        WHERE u.full_name LIKE %s OR u.email LIKE %s
        ORDER BY u.created_at DESC
        LIMIT 500
    """, (_like(search), _like(search)))


def get_profile(user_id):
    try:
        return fetch_one("""
            SELECT date_of_birth, gender, family_identity,
                   phone_number, about_me, photo_path
            FROM family_profiles WHERE user_id = %s
        """, (user_id,))
    except Exception:
        return None


def user_impact(user_id):
    return {
        "families_owned": int(scalar(
            "SELECT COUNT(*) FROM families WHERE created_by_user_id = %s", (user_id,))),
        "people_in_owned_families": int(scalar("""
            SELECT COUNT(*) FROM family_people WHERE family_id IN
                (SELECT family_id FROM families WHERE created_by_user_id = %s)
        """, (user_id,))),
        "memberships": int(scalar(
            "SELECT COUNT(*) FROM family_people WHERE account_user_id = %s", (user_id,))),
    }


def update_user(admin, user_id, full_name, email):
    full_name = (full_name or "").strip()
    email = (email or "").strip().lower()

    if not full_name:
        raise AdminError("Full name cannot be empty.")
    if not EMAIL_RE.match(email):
        raise AdminError("Enter a valid e-mail address.")

    with _db(commit=True) as cur:
        _authorize(cur, admin)
        try:
            cur.execute(
                "UPDATE users SET full_name = %s, email = %s WHERE user_id = %s",
                (full_name, email, user_id),
            )
        except pymysql.err.IntegrityError:
            raise AdminError("Another account already uses that e-mail address.")
        _audit(cur, admin, "user_updated", "user", user_id, f"name={full_name}; email={email}")


def set_user_password(admin, user_id, new_password):
    if len(new_password or "") < 8:
        raise AdminError("Password must contain at least 8 characters.")

    password_hash = bcrypt.hashpw(
        new_password.encode("utf-8"), bcrypt.gensalt()
    ).decode("utf-8")

    with _db(commit=True) as cur:
        _authorize(cur, admin, dev_only=True)
        cur.execute("UPDATE users SET password_hash = %s WHERE user_id = %s",
                    (password_hash, user_id))
        _try_delete(cur, "DELETE FROM password_reset_tokens WHERE user_id = %s AND used_at IS NULL",
                    (user_id,))
        _audit(cur, admin, "password_set", "user", user_id, "Password replaced by developer")


def delete_user(admin, user_id):
    with _db(commit=True) as cur:
        _authorize(cur, admin, dev_only=True)

        if int(user_id) == int(admin["user_id"]):
            raise AdminError("You cannot delete your own account.")

        cur.execute("SELECT full_name, email FROM users WHERE user_id = %s", (user_id,))
        target = cur.fetchone()
        if not target:
            raise AdminError("That account no longer exists.")

        cur.execute("SELECT 1 FROM admin_users WHERE user_id = %s", (user_id,))
        if cur.fetchone():
            raise AdminError("Remove this account's admin role (Administrators tab) before deleting it.")

        for table in ("family_profiles", "password_reset_tokens", "password_reset_email_queue"):
            _try_delete(cur, f"DELETE FROM {table} WHERE user_id = %s", (user_id,))

        cur.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
        _audit(cur, admin, "user_deleted", "user", user_id,
               f"{target['full_name']} <{target['email']}>")


# ==================================================
# 5. FAMILIES
# ==================================================

def list_families(search=""):
    return fetch_df("""
        SELECT f.family_id, f.family_name,
               u.full_name AS created_by, u.email AS creator_email, f.created_at,
               (SELECT COUNT(*) FROM family_people p
                 WHERE p.family_id = f.family_id) AS members,
               (SELECT COUNT(*) FROM family_person_relationships r
                 WHERE r.family_id = f.family_id) AS relationships,
               (SELECT COUNT(*) FROM family_invitations i
                 WHERE i.family_id = f.family_id) AS invitations
        FROM families f
        LEFT JOIN users u ON u.user_id = f.created_by_user_id
        WHERE f.family_name LIKE %s OR u.email LIKE %s OR u.full_name LIKE %s
        ORDER BY f.created_at DESC
        LIMIT 500
    """, (_like(search), _like(search), _like(search)))


def rename_family(admin, family_id, family_name):
    family_name = (family_name or "").strip()
    if not family_name:
        raise AdminError("Family name cannot be empty.")

    with _db(commit=True) as cur:
        _authorize(cur, admin)
        cur.execute("UPDATE families SET family_name = %s WHERE family_id = %s",
                    (family_name, family_id))
        _audit(cur, admin, "family_renamed", "family", family_id, f"name={family_name}")


def delete_family(admin, family_id):
    with _db(commit=True) as cur:
        _authorize(cur, admin, dev_only=True)

        cur.execute("SELECT family_name FROM families WHERE family_id = %s", (family_id,))
        target = cur.fetchone()
        if not target:
            raise AdminError("That family no longer exists.")

        cur.execute("DELETE FROM family_invitations WHERE family_id = %s", (family_id,))
        _try_delete(cur, "DELETE FROM family_person_relationships WHERE family_id = %s", (family_id,))
        cur.execute("DELETE FROM family_people WHERE family_id = %s", (family_id,))
        cur.execute("DELETE FROM families WHERE family_id = %s", (family_id,))
        _audit(cur, admin, "family_deleted", "family", family_id, target["family_name"])


# ==================================================
# 6. FAMILY PEOPLE
# ==================================================

def list_people(family_id=None, search=""):
    sql = """
        SELECT p.person_id, p.family_id, f.family_name, p.full_name, p.email,
               p.date_of_birth, p.gender, p.phone_number,
               p.is_family_creator, p.account_user_id, p.created_at
        FROM family_people p
        JOIN families f ON f.family_id = p.family_id
        WHERE (p.full_name LIKE %s OR p.email LIKE %s)
    """
    params = [_like(search), _like(search)]
    if family_id:
        sql += " AND p.family_id = %s"
        params.append(family_id)
    sql += " ORDER BY p.created_at DESC LIMIT 500"
    return fetch_df(sql, tuple(params))


def get_person_about(person_id):
    row = fetch_one("SELECT about_me FROM family_people WHERE person_id = %s", (person_id,))
    return (row or {}).get("about_me") or ""


def update_person(admin, person_id, full_name, email, dob_text, gender, phone, about):
    full_name = (full_name or "").strip()
    email = (email or "").strip().lower() or None

    if not full_name:
        raise AdminError("Full name cannot be empty.")
    if email and not EMAIL_RE.match(email):
        raise AdminError("Enter a valid e-mail address (or leave it blank).")

    dob = None
    if (dob_text or "").strip():
        try:
            dob = datetime.strptime(dob_text.strip(), "%Y-%m-%d").date()
        except ValueError:
            raise AdminError("Date of birth must look like 1985-03-27.")

    with _db(commit=True) as cur:
        _authorize(cur, admin)
        cur.execute("""
            UPDATE family_people
            SET full_name = %s, email = %s, date_of_birth = %s, gender = %s,
                phone_number = %s, about_me = %s
            WHERE person_id = %s
        """, (full_name, email, dob, (gender or "").strip() or None,
              (phone or "").strip() or None, (about or "").strip() or None, person_id))
        _audit(cur, admin, "person_updated", "person", person_id, full_name)


def delete_person(admin, person_id):
    with _db(commit=True) as cur:
        _authorize(cur, admin, dev_only=True)

        cur.execute("SELECT full_name, is_family_creator FROM family_people WHERE person_id = %s",
                    (person_id,))
        target = cur.fetchone()
        if not target:
            raise AdminError("That person no longer exists.")
        if target["is_family_creator"]:
            raise AdminError("This person created their family. Delete the whole family instead.")

        _try_delete(cur, "DELETE FROM family_person_relationships "
                         "WHERE person_id = %s OR related_person_id = %s", (person_id, person_id))
        cur.execute("DELETE FROM family_invitations WHERE inviter_person_id = %s", (person_id,))
        cur.execute("UPDATE family_invitations SET accepted_person_id = NULL "
                    "WHERE accepted_person_id = %s", (person_id,))
        cur.execute("DELETE FROM family_people WHERE person_id = %s", (person_id,))
        _audit(cur, admin, "person_deleted", "person", person_id, target["full_name"])


# ==================================================
# 7. RELATIONSHIPS
# ==================================================

def list_relationships(status=None):
    sql = """
        SELECT r.relationship_id, f.family_name,
               a.full_name AS person, r.relationship_type,
               b.full_name AS related_person, r.status, r.confirmed_at
        FROM family_person_relationships r
        JOIN families f ON f.family_id = r.family_id
        JOIN family_people a ON a.person_id = r.person_id
        JOIN family_people b ON b.person_id = r.related_person_id
    """
    params = ()
    if status:
        sql += " WHERE r.status = %s"
        params = (status,)
    sql += " ORDER BY r.relationship_id DESC LIMIT 500"
    return fetch_df(sql, params)


def set_relationship_status(admin, relationship_id, status):
    if status not in RELATIONSHIP_STATUSES:
        raise AdminError("Invalid relationship status.")

    with _db(commit=True) as cur:
        _authorize(cur, admin)
        cur.execute("""
            UPDATE family_person_relationships
            SET status = %s,
                confirmed_at = CASE WHEN %s = 'confirmed' THEN NOW() ELSE NULL END
            WHERE relationship_id = %s
        """, (status, status, relationship_id))
        _audit(cur, admin, "relationship_status", "relationship", relationship_id, f"status={status}")


def delete_relationship(admin, relationship_id):
    with _db(commit=True) as cur:
        _authorize(cur, admin, dev_only=True)
        cur.execute("DELETE FROM family_person_relationships WHERE relationship_id = %s",
                    (relationship_id,))
        _audit(cur, admin, "relationship_deleted", "relationship", relationship_id)


# ==================================================
# 8. INVITATIONS
# ==================================================

def list_invitations(status=None):
    sql = """
        SELECT i.invitation_id, f.family_name, inviter.full_name AS inviter,
               i.invitee_name, i.invitee_email, i.relationship_to_inviter,
               i.status, i.expires_at, i.created_at
        FROM family_invitations i
        JOIN families f ON f.family_id = i.family_id
        JOIN users inviter ON inviter.user_id = i.inviter_user_id
    """
    params = ()
    if status:
        sql += " WHERE i.status = %s"
        params = (status,)
    sql += " ORDER BY i.created_at DESC LIMIT 500"
    return fetch_df(sql, params)


def set_invitation_status(admin, invitation_id, status):
    if status not in INVITATION_STATUSES:
        raise AdminError("Invalid invitation status.")

    with _db(commit=True) as cur:
        _authorize(cur, admin)
        cur.execute("UPDATE family_invitations SET status = %s WHERE invitation_id = %s",
                    (status, invitation_id))
        _audit(cur, admin, "invitation_status", "invitation", invitation_id, f"status={status}")


def extend_invitation(admin, invitation_id, days):
    expires = datetime.now() + timedelta(days=int(days))

    with _db(commit=True) as cur:
        _authorize(cur, admin)
        cur.execute("""
            UPDATE family_invitations SET expires_at = %s, status = 'pending'
            WHERE invitation_id = %s AND status IN ('pending', 'expired')
        """, (expires, invitation_id))
        if cur.rowcount == 0:
            raise AdminError("Only pending or expired invitations can be extended.")
        _audit(cur, admin, "invitation_extended", "invitation", invitation_id,
               f"expires={expires:%Y-%m-%d %H:%M}")


def delete_invitation(admin, invitation_id):
    with _db(commit=True) as cur:
        _authorize(cur, admin, dev_only=True)
        cur.execute("DELETE FROM family_invitations WHERE invitation_id = %s", (invitation_id,))
        _audit(cur, admin, "invitation_deleted", "invitation", invitation_id)


# ==================================================
# 9. PASSWORD RESETS
# ==================================================

def list_reset_tokens():
    df = fetch_df("""
        SELECT t.user_id, u.email, t.expires_at, t.used_at
        FROM password_reset_tokens t
        JOIN users u ON u.user_id = t.user_id
        ORDER BY t.expires_at DESC
        LIMIT 200
    """)
    if not df.empty:
        now = pd.Timestamp.now()

        def state(row):
            if pd.notna(row["used_at"]):
                return "used"
            return "expired" if row["expires_at"] < now else "active"

        df["state"] = df.apply(state, axis=1)
    return df


def list_reset_queue():
    df = fetch_df("SELECT * FROM password_reset_email_queue")
    return df.drop(columns=[c for c in df.columns if c in SENSITIVE_COLUMNS], errors="ignore")


def revoke_user_resets(admin, user_id):
    with _db(commit=True) as cur:
        _authorize(cur, admin)
        cur.execute("DELETE FROM password_reset_tokens WHERE user_id = %s AND used_at IS NULL",
                    (user_id,))
        removed = cur.rowcount
        _try_delete(cur, "DELETE FROM password_reset_email_queue WHERE user_id = %s", (user_id,))
        _audit(cur, admin, "reset_revoked", "user", user_id, f"{removed} link(s) revoked")
    return removed


def purge_expired_resets(admin):
    with _db(commit=True) as cur:
        _authorize(cur, admin)
        cur.execute("DELETE FROM password_reset_tokens "
                    "WHERE used_at IS NOT NULL OR expires_at < NOW()")
        removed = cur.rowcount
        _audit(cur, admin, "reset_purged", "password_reset_tokens", None, f"{removed} row(s)")
    return removed


# ==================================================
# 10. DATABASE TOOLS (developer only)
# ==================================================

def _table_names():
    with _db() as cur:
        cur.execute("SHOW TABLES")
        return [next(iter(row.values())) for row in cur.fetchall()]


def database_health():
    return {
        "version": scalar("SELECT VERSION()", default="unknown"),
        "database": scalar("SELECT DATABASE()", default="unknown"),
        "size_mb": float(scalar("""
            SELECT ROUND(SUM(data_length + index_length) / 1024 / 1024, 2)
            FROM information_schema.tables WHERE table_schema = DATABASE()
        """, default=0)),
    }


def table_overview():
    rows = []
    for name in _table_names():
        if TABLE_RE.match(name):
            rows.append({"table": name, "rows": int(scalar(f"SELECT COUNT(*) FROM `{name}`"))})
    return pd.DataFrame(rows)


def read_table(admin, table, limit=200, for_export=False):
    if table not in _table_names() or not TABLE_RE.match(table):
        raise AdminError("Unknown table.")

    with _db(commit=for_export) as cur:
        _authorize(cur, admin, dev_only=True)
        cur.execute(f"SELECT * FROM `{table}` LIMIT %s", (int(limit),))
        df = pd.DataFrame(cur.fetchall())
        if for_export:
            _audit(cur, admin, "table_exported", "table", table, f"{len(df)} row(s)")

    return df.drop(columns=[c for c in df.columns if c in SENSITIVE_COLUMNS], errors="ignore")


# ==================================================
# 11. ADMINISTRATORS (developer only)
# ==================================================

def list_admins():
    return fetch_df("""
        SELECT a.user_id, u.full_name, u.email, a.role, a.created_at,
               g.email AS granted_by
        FROM admin_users a
        JOIN users u ON u.user_id = a.user_id
        LEFT JOIN users g ON g.user_id = a.granted_by
        ORDER BY a.created_at
    """)


def grant_admin(admin, email, role):
    if role not in ("developer", "admin"):
        raise AdminError("Invalid role.")

    with _db(commit=True) as cur:
        _authorize(cur, admin, dev_only=True)
        cur.execute("SELECT user_id, full_name FROM users WHERE email = %s",
                    ((email or "").strip().lower(),))
        target = cur.fetchone()
        if not target:
            raise AdminError("No registered account uses that e-mail address.")
        cur.execute("""
            INSERT INTO admin_users (user_id, role, granted_by) VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE role = VALUES(role), granted_by = VALUES(granted_by)
        """, (target["user_id"], role, admin["user_id"]))
        _audit(cur, admin, "admin_granted", "user", target["user_id"], f"role={role}")


def revoke_admin(admin, user_id):
    with _db(commit=True) as cur:
        _authorize(cur, admin, dev_only=True)

        if int(user_id) == int(admin["user_id"]):
            raise AdminError("You cannot remove your own admin access.")

        cur.execute("SELECT role FROM admin_users WHERE user_id = %s", (user_id,))
        target = cur.fetchone()
        if not target:
            raise AdminError("That account is not an administrator.")

        if target["role"] == "developer":
            cur.execute("SELECT COUNT(*) AS total FROM admin_users WHERE role = 'developer'")
            if cur.fetchone()["total"] <= 1:
                raise AdminError("At least one developer account must remain.")

        cur.execute("DELETE FROM admin_users WHERE user_id = %s", (user_id,))
        _audit(cur, admin, "admin_revoked", "user", user_id)


# ==================================================
# 12. AUDIT LOG
# ==================================================

def list_audit(search="", limit=500):
    return fetch_df("""
        SELECT log_id, created_at, admin_email, action, target_type, target_id, details
        FROM admin_audit_log
        WHERE admin_email LIKE %s OR action LIKE %s
           OR target_type LIKE %s OR details LIKE %s
        ORDER BY log_id DESC
        LIMIT %s
    """, (_like(search), _like(search), _like(search), _like(search), int(limit)))
