"""
Data helpers shared by the Dashboard, Profile and Family Tree pages.

Keeping the SQL here (instead of inside every page) makes the pages
shorter and easier to test.
"""

import base64
import io
import os
from datetime import date

from PIL import Image

from database import get_connection

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Reverse of "how I describe them" -> "how they describe me"
REVERSE_RELATIONSHIP = {
    "Father": "Son", "Mother": "Son", "Son": "Father", "Daughter": "Father",
    "Grandfather": "Grandson", "Grandmother": "Grandson",
    "Grandson": "Grandfather", "Granddaughter": "Grandfather",
    "Brother": "Brother", "Sister": "Sister",
    "Spouse": "Spouse", "Fiancé": "Fiancé", "Fiance": "Fiancé",
    "Uncle": "Nephew", "Aunt": "Nephew", "Nephew": "Uncle",
    "Niece": "Uncle", "Cousin": "Cousin", "Other": "Other",
}


# ==================================================
# PHOTOS
# ==================================================

def photo_data_uri(photo_path, size=180):
    """Return a small square JPEG as a data URI (or None)."""
    if not photo_path:
        return None

    full_path = (
        photo_path if os.path.isabs(photo_path)
        else os.path.join(BASE_DIR, photo_path)
    )

    if not os.path.exists(full_path):
        return None

    try:
        with Image.open(full_path) as img:
            img = img.convert("RGB")
            side = min(img.size)
            left = (img.width - side) // 2
            top = (img.height - side) // 2
            img = img.crop((left, top, left + side, top + side))
            img = img.resize((size, size))
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=85)
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        return f"data:image/jpeg;base64,{encoded}"
    except Exception:
        return None


def save_member_photo(uploaded_file, user_id):
    """Save an uploaded photo for a manually added member."""
    import uuid

    folder = os.path.join("uploads", "member_photos")
    os.makedirs(folder, exist_ok=True)
    extension = os.path.splitext(uploaded_file.name)[1].lower() or ".jpg"
    path = os.path.join(folder, f"member_{user_id}_{uuid.uuid4().hex}{extension}")
    with open(path, "wb") as handle:
        handle.write(uploaded_file.getbuffer())
    return path


# ==================================================
# PROFILE
# ==================================================

PROFILE_FIELDS = (
    "date_of_birth", "gender", "family_identity",
    "phone_number", "about_me", "photo_path",
)


def get_profile(user_id):
    """Return the logged-in user's profile as a dict (empty dict if none)."""
    connection = get_connection()
    if connection is None:
        return {}
    cursor = connection.cursor()
    try:
        cursor.execute(
            f"SELECT {', '.join(PROFILE_FIELDS)} "
            "FROM family_profiles WHERE user_id = %s",
            (user_id,),
        )
        row = cursor.fetchone()
        return dict(zip(PROFILE_FIELDS, row)) if row else {}
    finally:
        cursor.close()
        connection.close()


def profile_completeness(profile):
    """Percentage (0-100) of profile fields that are filled in."""
    filled = sum(1 for field in PROFILE_FIELDS if profile.get(field))
    return round(filled * 100 / len(PROFILE_FIELDS))


# ==================================================
# FAMILY TREE PEOPLE
# ==================================================

def _side_for(relationship):
    if relationship in ("Father", "Grandfather"):
        return "Paternal"
    if relationship in ("Mother", "Grandmother"):
        return "Maternal"
    return "Both / Immediate Family"


def get_tree_people(user_id):
    """Return every person shown in this user's family tree."""
    connection = get_connection()
    if connection is None:
        return []

    cursor = connection.cursor()
    people = []

    try:
        cursor.execute("SHOW COLUMNS FROM family_members LIKE 'photo_path'")
        photo_col = "photo_path" if cursor.fetchone() else "NULL"
        cursor.execute(f"""
            SELECT member_id, full_name, date_of_birth, gender,
                   relationship_to_owner, phone_number, about_me,
                   family_side, {photo_col}
            FROM family_members
            WHERE owner_user_id = %s
            ORDER BY date_of_birth ASC
        """, (user_id,))

        for row in cursor.fetchall():
            people.append({
                "key": f"m{row[0]}", "id": row[0], "name": row[1],
                "dob": row[2], "gender": row[3], "relationship": row[4],
                "phone": row[5], "about": row[6],
                "side": row[7] or _side_for(row[4]),
                "photo_path": row[8], "connected": False,
            })

        cursor.execute("""
            SELECT fp.person_id, fp.family_id
            FROM family_people fp
            WHERE fp.account_user_id = %s
            ORDER BY fp.person_id DESC
            LIMIT 1
        """, (user_id,))
        current = cursor.fetchone()

        if current:
            current_person_id, family_id = current
            cursor.execute("""
                SELECT other.person_id, other.full_name,
                       profile.date_of_birth, profile.gender,
                       rel.relationship_type, profile.phone_number,
                       profile.about_me, rel.related_person_id,
                       profile.photo_path
                FROM family_person_relationships rel
                JOIN family_people other
                  ON other.person_id = CASE
                        WHEN rel.person_id = %s THEN rel.related_person_id
                        ELSE rel.person_id END
                LEFT JOIN family_profiles profile
                  ON profile.user_id = other.account_user_id
                WHERE rel.family_id = %s
                  AND rel.status = 'confirmed'
                  AND (rel.person_id = %s OR rel.related_person_id = %s)
            """, (current_person_id, family_id,
                  current_person_id, current_person_id))

            for row in cursor.fetchall():
                relationship = row[4]
                if row[7] == current_person_id:
                    relationship = REVERSE_RELATIONSHIP.get(relationship, "Other")
                people.append({
                    "key": f"p{row[0]}", "id": row[0], "name": row[1],
                    "dob": row[2], "gender": row[3],
                    "relationship": relationship, "phone": row[5],
                    "about": row[6], "side": _side_for(relationship),
                    "photo_path": row[8], "connected": True,
                })
        return people
    finally:
        cursor.close()
        connection.close()


# ==================================================
# DASHBOARD
# ==================================================

def _next_birthday(dob, today):
    try:
        upcoming = dob.replace(year=today.year)
    except ValueError:
        upcoming = date(today.year, 3, 1)
    if upcoming < today:
        try:
            upcoming = dob.replace(year=today.year + 1)
        except ValueError:
            upcoming = date(today.year + 1, 3, 1)
    return upcoming


def get_dashboard_stats(user_id):
    """Real numbers for the dashboard cards, checklist and birthdays."""
    stats = {
        "members": 0, "trees": 0, "pending_invites": 0, "invites_total": 0,
        "connections": 0, "profile": {}, "completeness": 0,
        "birthdays": [], "recent": [],
    }

    profile = get_profile(user_id)
    stats["profile"] = profile
    stats["completeness"] = profile_completeness(profile)

    people = get_tree_people(user_id)
    stats["members"] = len(people)
    stats["connections"] = sum(1 for person in people if person["connected"])
    stats["recent"] = people[-4:][::-1]

    today = date.today()
    birthdays = []
    for person in people:
        if person["dob"]:
            nxt = _next_birthday(person["dob"], today)
            birthdays.append({
                "name": person["name"], "relationship": person["relationship"],
                "date": nxt, "days": (nxt - today).days,
                "turning": nxt.year - person["dob"].year,
            })
    stats["birthdays"] = sorted(birthdays, key=lambda item: item["days"])[:3]

    connection = get_connection()
    if connection is None:
        return stats
    cursor = connection.cursor()
    try:
        cursor.execute("""
            SELECT COUNT(DISTINCT family_id) FROM family_people
            WHERE account_user_id = %s
        """, (user_id,))
        stats["trees"] = cursor.fetchone()[0]
        if stats["trees"] == 0 and (stats["members"] or profile):
            stats["trees"] = 1

        cursor.execute("""
            SELECT COUNT(*), SUM(status = 'pending')
            FROM family_invitations WHERE inviter_user_id = %s
        """, (user_id,))
        total, pending = cursor.fetchone()
        stats["invites_total"] = total or 0
        stats["pending_invites"] = int(pending or 0)
    except Exception:
        pass
    finally:
        cursor.close()
        connection.close()

    return stats


# ==================================================
# RECENT ACTIVITY
# ==================================================

def time_ago(moment):
    """'5 min ago', '3 days ago', '12 Oct 2026'."""
    if not moment:
        return ""
    from datetime import datetime
    seconds = (datetime.now() - moment).total_seconds()
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{int(seconds // 60)} min ago"
    if seconds < 86400:
        return f"{int(seconds // 3600)} h ago"
    if seconds < 86400 * 7:
        days = int(seconds // 86400)
        return f"{days} day{'s' if days != 1 else ''} ago"
    return moment.strftime("%d %b %Y")


def get_recent_activity(user_id, limit=6):
    """Latest things that happened in this user's family, newest first."""
    connection = get_connection()
    if connection is None:
        return []
    cursor = connection.cursor()
    events = []
    try:
        cursor.execute("""
            SELECT invitee_name, invitee_email, relationship_to_inviter, status, created_at
            FROM family_invitations WHERE inviter_user_id = %s
            ORDER BY created_at DESC
        """, (user_id,))
        best = {}
        rank = {"accepted": 3, "pending": 2}
        for name, email, relation, status, created in cursor.fetchall():
            key = (email or name).lower()
            if key not in best or rank.get(status, 1) > rank.get(best[key][3], 1):
                best[key] = (name, relation, created, status)
        for name, relation, created, status in best.values():
            if status == "accepted":
                events.append(("accepted", f"{name} joined as your {relation.lower()}", created))
            elif status == "pending":
                events.append(("pending", f"Invitation sent to {name} ({relation.lower()})", created))
            else:
                events.append(("other", f"Invitation to {name} is {status}", created))

        cursor.execute("""
            SELECT full_name, relationship_to_owner, created_at
            FROM family_members WHERE owner_user_id = %s
        """, (user_id,))
        for name, relation, created in cursor.fetchall():
            events.append(("member", f"You added {name} as {relation.lower()}", created))
    except Exception:
        pass
    finally:
        cursor.close()
        connection.close()

    events = [e for e in events if e[2]]
    events.sort(key=lambda e: e[2], reverse=True)
    return events[:limit]