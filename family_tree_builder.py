from collections import deque

from database import get_connection
from relationships import (
    canonical as canonical_relation,
    kind as relation_kind,
    offset as relation_offset,
    reverse as reverse_relation,
)


def get_family_tree_data(family_id):
    """Retrieve members and confirmed relationships for one family."""

    if not family_id:
        return {"members": [], "relationships": []}

    connection = get_connection()

    if connection is None:
        raise ConnectionError("Unable to connect to FamilyConnect database.")

    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                fp.person_id,
                fp.family_id,
                fp.account_user_id,
                fp.full_name,
                COALESCE(fp.date_of_birth, profile.date_of_birth)
                    AS date_of_birth,
                COALESCE(fp.gender, profile.gender) AS gender,
                COALESCE(fp.phone_number, profile.phone_number)
                    AS phone_number,
                COALESCE(fp.about_me, profile.about_me) AS about_me,
                COALESCE(fp.photo_path, profile.photo_path) AS photo_path,
                fp.is_family_creator
            FROM family_people fp
            LEFT JOIN family_profiles profile
                ON profile.user_id = fp.account_user_id
            WHERE fp.family_id = %s
            ORDER BY fp.person_id ASC
        """, (family_id,))

        member_rows = cursor.fetchall()

        member_columns = [
            "person_id", "family_id", "account_user_id",
            "full_name", "date_of_birth", "gender",
            "phone_number", "about_me", "photo_path",
            "is_family_creator"
        ]

        members = [
            dict(zip(member_columns, row))
            for row in member_rows
        ]

        cursor.execute("""
            SELECT
                relationship_id,
                person_id,
                related_person_id,
                relationship_type,
                confirmed_at
            FROM family_person_relationships
            WHERE family_id = %s
              AND status = 'confirmed'
            ORDER BY relationship_id ASC
        """, (family_id,))

        relationship_rows = cursor.fetchall()

        relationship_columns = [
            "relationship_id",
            "person_id",
            "related_person_id",
            "relationship_type",
            "confirmed_at"
        ]

        relationships = [
            dict(zip(relationship_columns, row))
            for row in relationship_rows
        ]

        return {
            "members": members,
            "relationships": relationships
        }

    finally:
        cursor.close()
        connection.close()


# ==================================================
# RELATIONSHIP RULES
# ==================================================
#
# A stored row means:   person_id --(relationship_type)--> related_person_id
# i.e. "related_person is the <relationship_type> of person".
#
# GENERATION_OFFSET says how many generations the RELATED person sits
# above (-) or below (+) the person they are related to.

GENERATION_OFFSET = {
    "father": -1, "mother": -1,
    "grandfather": -2, "grandmother": -2,
    "uncle": -1, "aunt": -1,
    "son": 1, "daughter": 1,
    "nephew": 1, "niece": 1,
    "grandson": 2, "granddaughter": 2,
    "brother": 0, "sister": 0,
    "spouse": 0, "fiancé": 0, "fiancée": 0, "fiance": 0, "fiancee": 0, "partner": 0,
    "cousin": 0, "other": 0,
}

PARENT_TYPES = ("father", "mother")
CHILD_TYPES = ("son", "daughter")
SPOUSE_TYPES = ("spouse", "fiancé", "fiancée", "fiance", "fiancee", "partner")
SIBLING_TYPES = ("brother", "sister")
PEER_TYPES = SPOUSE_TYPES + SIBLING_TYPES




# ==================================================
# ONE TREE FOR ONE USER (all families they belong to)
# ==================================================

def get_user_tree_data(user_id):
    """Everyone connected to this user, across ALL the families they belong to.

    When a friend invites you, you are added to *their* family as a new person.
    Your own family and your friend's family are different families, so a tree
    built from a single family could never show both. Here every family the
    user belongs to is loaded and the user's several person rows (one per
    family) are merged into one person: the viewer ("YOU").
    """
    empty = {"members": [], "relationships": [], "viewer_person_id": None}

    if not user_id:
        return empty

    connection = get_connection()
    if connection is None:
        raise ConnectionError("Unable to connect to FamilyConnect database.")

    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT DISTINCT family_id FROM family_people WHERE account_user_id = %s",
            (user_id,),
        )
        family_ids = [row[0] for row in cursor.fetchall()]

        if not family_ids:
            return empty

        marks = ",".join(["%s"] * len(family_ids))

        cursor.execute(f"""
            SELECT
                fp.person_id, fp.family_id, fp.account_user_id, fp.full_name,
                COALESCE(fp.date_of_birth, profile.date_of_birth),
                COALESCE(fp.gender, profile.gender),
                COALESCE(fp.phone_number, profile.phone_number),
                COALESCE(fp.about_me, profile.about_me),
                COALESCE(fp.photo_path, profile.photo_path),
                fp.is_family_creator
            FROM family_people fp
            LEFT JOIN family_profiles profile
                ON profile.user_id = fp.account_user_id
            WHERE fp.family_id IN ({marks})
            ORDER BY fp.person_id ASC
        """, family_ids)

        columns = [
            "person_id", "family_id", "account_user_id", "full_name",
            "date_of_birth", "gender", "phone_number", "about_me",
            "photo_path", "is_family_creator",
        ]
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]

        cursor.execute(f"""
            SELECT relationship_id, person_id, related_person_id,
                   relationship_type, confirmed_at
            FROM family_person_relationships
            WHERE family_id IN ({marks}) AND status = 'confirmed'
            ORDER BY relationship_id ASC
        """, family_ids)

        relationship_columns = [
            "relationship_id", "person_id", "related_person_id",
            "relationship_type", "confirmed_at",
        ]
        raw_relationships = [
            dict(zip(relationship_columns, row)) for row in cursor.fetchall()
        ]

        cursor.execute("SELECT full_name FROM users WHERE user_id = %s", (user_id,))
        account_row = cursor.fetchone()
        account_name = account_row[0] if account_row else None
    finally:
        cursor.close()
        connection.close()

    # ---- merge the same account appearing in several families ----
    merged_to = {}              # person_id -> kept person_id
    kept_by_account = {}        # account_user_id -> kept person row
    members = []

    for row in rows:
        account_id = row["account_user_id"]

        if account_id and account_id in kept_by_account:
            keeper = kept_by_account[account_id]
            merged_to[row["person_id"]] = keeper["person_id"]
            for field in ("date_of_birth", "gender", "phone_number",
                          "about_me", "photo_path"):
                if not keeper.get(field) and row.get(field):
                    keeper[field] = row[field]
            continue

        merged_to[row["person_id"]] = row["person_id"]
        row["is_viewer"] = account_id == user_id
        members.append(row)
        if account_id:
            kept_by_account[account_id] = row

    viewer = kept_by_account.get(user_id)
    viewer_id = viewer["person_id"] if viewer else None

    if viewer and account_name:
        # The logged-in person is shown under their ACCOUNT name so the tree,
        # the sidebar and the profile page always agree.
        viewer["record_name"] = viewer["full_name"]
        viewer["full_name"] = account_name

    # ---- re-point relationships at the merged people ----
    relationships = []
    seen = set()

    for relationship in raw_relationships:
        person_id = merged_to.get(relationship["person_id"])
        related_id = merged_to.get(relationship["related_person_id"])
        relation = canonical_relation(relationship["relationship_type"]) or "Other"

        if person_id is None or related_id is None or person_id == related_id:
            continue

        key = (person_id, related_id, relation)
        if key in seen:
            continue
        seen.add(key)

        relationships.append({
            **relationship,
            "person_id": person_id,
            "related_person_id": related_id,
            "relationship_type": relation,
        })

    return {
        "members": members,
        "relationships": relationships,
        "viewer_person_id": viewer_id,
    }


# ==================================================
# RELATIONSHIP CALCULATOR
# ==================================================
#
# One stored fact ("Ravi is the father of Sanjay") reads differently for every
# viewer: Father for Sanjay, Husband for Ravi's wife, Uncle for Sanjay's cousins.
# The calculator walks the shortest path of parent / child / spouse / sibling
# steps from the viewer to a person and turns that path into a catalog name.

def _pick(person, male, female, neutral):
    gender = str((person or {}).get("gender") or "").strip().lower()
    return male if gender == "male" else female if gender == "female" else neutral


def _is_older(first, second):
    """True / False when both birth dates are known, otherwise None."""
    one = (first or {}).get("date_of_birth")
    two = (second or {}).get("date_of_birth")
    if not one or not two or one == two:
        return None
    return one < two


def _name_from_path(steps, people):
    """people[0] is the viewer, people[-1] the target; steps looks like 'PBC'."""
    target = people[-1]
    pick = lambda m, f, n: _pick(target, m, f, n)

    if steps == "P":
        return pick("Father", "Mother", "Parent")
    if steps == "C":
        return pick("Son", "Daughter", "Child")
    if steps == "S":
        return pick("Husband", "Wife", "Spouse")
    if steps == "B":
        noun = pick("Brother", "Sister", "Sibling")
        older = _is_older(target, people[0])
        if noun == "Sibling" or older is None:
            return noun
        return ("Elder " if older else "Younger ") + noun
    if steps in ("PP", "PPS"):
        side = _pick(people[1], "Paternal", "Maternal", "")
        role = pick("Grandfather", "Grandmother", "Grandparent")
        return f"{side} {role}" if side and role != "Grandparent" else role
    if steps == "CC":
        return pick("Grandson", "Granddaughter", "Grandchild")
    if steps == "PS":
        return pick("Father", "Mother", "Parent")        # the other parent
    if steps in ("SC", "CB"):
        return pick("Son", "Daughter", "Child")
    if steps in ("PC", "PPC"):
        if steps == "PC":
            noun = pick("Brother", "Sister", "Sibling")
            older = _is_older(target, people[0])
            if noun == "Sibling" or older is None:
                return noun
            return ("Elder " if older else "Younger ") + noun
        return pick("Uncle", "Aunt", "Related Family Member")
    if steps == "BP":
        return pick("Father", "Mother", "Parent")
    if steps == "PB":
        parent = people[1]
        older = _is_older(target, parent)
        parent_gender = _pick(parent, "M", "F", "")
        target_gender = _pick(target, "M", "F", "")
        if parent_gender == "M":                          # father's side
            if target_gender == "M":
                return ("Paternal Uncle (Elder)" if older
                        else "Paternal Uncle (Younger)" if older is False else "Uncle")
            return "Paternal Aunt" if target_gender == "F" else "Aunt"
        if parent_gender == "F":                          # mother's side
            if target_gender == "M":
                return "Maternal Uncle"
            return ("Maternal Aunt (Elder)" if older
                    else "Maternal Aunt (Younger)" if older is False else "Aunt")
        return pick("Uncle", "Aunt", "Related Family Member")
    if steps == "PBS":
        return pick("Uncle", "Aunt", "Related Family Member")
    if steps == "PBC":
        return pick("Cousin Brother", "Cousin Sister", "Cousin")
    if steps in ("BS", "SB"):
        return pick("Brother-in-law", "Sister-in-law", "Sibling-in-law")
    if steps == "BC":
        return pick("Nephew", "Niece", "Niece or Nephew")
    if steps == "SP":
        return pick("Father-in-law", "Mother-in-law", "Parent-in-law")
    if steps == "CS":
        return pick("Son-in-law", "Daughter-in-law", "Child-in-law")
    return "Related Family Member"


def resolve_labels(viewer_id, members, parent_edges, spouse_pairs, sibling_groups):
    """{person_id: catalog name} for everyone connected to the viewer."""
    member_map = {m.get("person_id"): m for m in members}
    if viewer_id not in member_map:
        return {}

    adjacency = {pid: [] for pid in member_map}
    for parent_id, child_id in parent_edges:
        if parent_id in adjacency and child_id in adjacency:
            adjacency[child_id].append(("P", parent_id))
            adjacency[parent_id].append(("C", child_id))
    for first, second in spouse_pairs:
        if first in adjacency and second in adjacency:
            adjacency[first].append(("S", second))
            adjacency[second].append(("S", first))
    for group in sibling_groups:
        for first in group:
            for second in group:
                if first != second and first in adjacency and second in adjacency:
                    adjacency[first].append(("B", second))

    paths = {viewer_id: ("", [viewer_id])}
    queue = deque([viewer_id])
    while queue:
        current = queue.popleft()
        steps, people = paths[current]
        for step, neighbour in adjacency[current]:
            if neighbour not in paths:
                paths[neighbour] = (steps + step, people + [neighbour])
                queue.append(neighbour)

    labels = {}
    for person_id, (steps, people) in paths.items():
        labels[person_id] = (
            "YOU" if person_id == viewer_id
            else _name_from_path(steps, [member_map[p] for p in people])
        )
    return labels


def build_relationship_labels(members, relationships, viewer_id):
    """Labels for people directly linked to the viewer, as the viewer sees them."""
    member_map = {m.get("person_id"): m for m in members}
    labels = {}
    if viewer_id in member_map:
        labels[viewer_id] = "YOU"

    for relationship in relationships:
        person_id = relationship.get("person_id")
        related_id = relationship.get("related_person_id")
        relation = canonical_relation(relationship.get("relationship_type")) or "Other"

        if person_id == viewer_id and related_id in member_map:
            labels[related_id] = relation
        elif related_id == viewer_id and person_id in member_map:
            labels[person_id] = reverse_relation(relation, member_map[person_id].get("gender"))
    return labels


# ==================================================
# GENERATIONS & EDGE CLASSIFICATION
# ==================================================

EXTENDED_KINDS = ("grandparent", "grandchild", "uncle_aunt", "nephew_niece", "inlaw")


def calculate_generations(tree_data):
    """
    Place every connected person in a generation row and classify the links.

    Generation 0 is the viewer (or the family creator when no viewer is set).
    Negative numbers are older generations, positive numbers younger ones.

    Returned keys
      generations        {person_id: generation}
      parent_child_edges [(parent, child)]           stored parent/child links
      inferred_edges     [(parent, child)]           dashed: shared parents of
                                                     siblings, extended-family links
      spouse_edges       [(a, b)]                    husband / wife / partner
      sibling_edges      [(a, b)]                    stored brother / sister links
      sibling_groups     [[ids]]                     people who are brothers/sisters
      peer_edges         spouse_edges + sibling_edges
      labels             {person_id: catalog name}   from the viewer's point of view
    """
    tree_data = tree_data or {}
    members = tree_data.get("members") or []
    relationships = tree_data.get("relationships") or []

    member_ids = {m.get("person_id") for m in members if m.get("person_id") is not None}

    parent_child_edges, spouse_pairs, sibling_pairs, extended = [], [], [], []
    seen = set()
    adjacency = {pid: [] for pid in member_ids}

    for relationship in relationships:
        person_id = relationship.get("person_id")
        related_id = relationship.get("related_person_id")
        relation = canonical_relation(relationship.get("relationship_type")) or "Other"

        if (person_id is None or related_id is None or person_id == related_id
                or person_id not in member_ids or related_id not in member_ids):
            continue

        offset = relation_offset(relation)
        adjacency[person_id].append((related_id, offset))
        adjacency[related_id].append((person_id, -offset))

        link_kind = relation_kind(relation)
        if link_kind == "parent":
            edge = (related_id, person_id)
            if edge not in seen:
                seen.add(edge)
                parent_child_edges.append(edge)
        elif link_kind == "child":
            edge = (person_id, related_id)
            if edge not in seen:
                seen.add(edge)
                parent_child_edges.append(edge)
        elif link_kind in ("spouse", "sibling"):
            pair = tuple(sorted((person_id, related_id)))
            if pair not in seen:
                seen.add(pair)
                (spouse_pairs if link_kind == "spouse" else sibling_pairs).append(pair)
        elif link_kind in EXTENDED_KINDS and offset != 0:
            extended.append((related_id, person_id) if offset < 0 else (person_id, related_id))

    # A parent's husband / wife is a parent too: when only the father invited
    # the children, the mother is still their mother.  One line from the couple.
    partners = {}
    for first, second in spouse_pairs:
        partners.setdefault(first, set()).add(second)
        partners.setdefault(second, set()).add(first)
    existing = set(parent_child_edges)
    for parent_id, child_id in list(parent_child_edges):
        for partner in sorted(partners.get(parent_id, ())):
            if partner != child_id and (partner, child_id) not in existing:
                existing.add((partner, child_id))
                parent_child_edges.append((partner, child_id))

    viewer_id = tree_data.get("viewer_person_id")
    if viewer_id not in member_ids:
        viewer_id = next(
            (m.get("person_id") for m in members
             if m.get("person_id") in member_ids and m.get("is_family_creator")), None)

    if viewer_id is None:
        return {
            "root_person_id": None, "generations": {},
            "parent_child_edges": parent_child_edges, "inferred_edges": [],
            "spouse_edges": spouse_pairs, "sibling_edges": sibling_pairs,
            "sibling_groups": [], "peer_edges": spouse_pairs + sibling_pairs,
            "labels": {}, "unassigned_person_ids": sorted(member_ids, key=str),
            "warnings": ["No family creator found."],
            "message": "No family creator found.",
        }

    # ---- generation rows ----
    generations = {viewer_id: 0}
    queue = deque([viewer_id])
    warnings = []
    while queue:
        current = queue.popleft()
        for related_id, change in adjacency[current]:
            expected = generations[current] + change
            if related_id not in generations:
                generations[related_id] = expected
                queue.append(related_id)
            elif generations[related_id] != expected:
                note = "Some confirmed relationships point to conflicting generations."
                if note not in warnings:
                    warnings.append(note)

    # ---- people with the same parent are brothers and sisters ----
    children_of = {}
    for parent_id, child_id in parent_child_edges:
        children_of.setdefault(parent_id, []).append(child_id)

    all_sibling_pairs = {tuple(sorted(p)) for p in sibling_pairs}
    for kids in children_of.values():
        for index, first in enumerate(kids):
            for second in kids[index + 1:]:
                all_sibling_pairs.add(tuple(sorted((first, second))))

    group_of = {}

    def find(item):
        while group_of.get(item, item) != item:
            group_of[item] = group_of.get(group_of[item], group_of[item])
            item = group_of[item]
        return item

    for first, second in all_sibling_pairs:
        group_of.setdefault(first, first)
        group_of.setdefault(second, second)
        group_of[find(first)] = find(second)

    groups = {}
    for person_id in list(group_of):
        groups.setdefault(find(person_id), []).append(person_id)
    sibling_groups = [sorted(group) for group in groups.values()]

    parents_of = {}
    for parent_id, child_id in parent_child_edges:
        parents_of.setdefault(child_id, set()).add(parent_id)

    # a parent known for one brother / sister is drawn for the others too (dashed)
    inferred_edges = []
    for group in sibling_groups:
        shared = set()
        for person_id in group:
            shared |= parents_of.get(person_id, set())
        for person_id in group:
            if parents_of.get(person_id):
                continue
            for parent_id in sorted(shared):
                inferred_edges.append((parent_id, person_id))
                parents_of.setdefault(person_id, set()).add(parent_id)

    # grandparent / uncle / in-law links get a dashed line when no closer link exists
    for upper, lower in extended:
        if not parents_of.get(lower) and (upper, lower) not in inferred_edges:
            inferred_edges.append((upper, lower))

    # ---- labels: stored relationships first, the calculator for everyone else ----
    labels = build_relationship_labels(members, relationships, viewer_id)
    calculated = resolve_labels(
        viewer_id, members,
        parent_child_edges + [e for e in inferred_edges if e[1] in group_of],
        spouse_pairs, sibling_groups,
    )
    for person_id, name in calculated.items():
        labels.setdefault(person_id, name)

    unassigned = sorted(member_ids - set(generations), key=str)
    if unassigned:
        warnings.append("Some family members are not yet connected to you through a confirmed relationship.")

    return {
        "root_person_id": viewer_id,
        "generations": generations,
        "parent_child_edges": parent_child_edges,
        "inferred_edges": inferred_edges,
        "spouse_edges": spouse_pairs,
        "sibling_edges": sibling_pairs,
        "sibling_groups": sibling_groups,
        "peer_edges": spouse_pairs + sibling_pairs,
        "labels": labels,
        "unassigned_person_ids": unassigned,
        "warnings": warnings,
        "message": "Generation calculation completed.",
    }


def _member_sort_key(member):
    dob = member.get("date_of_birth")
    dob_key = dob.isoformat() if hasattr(dob, "isoformat") else str(dob or "9999-99-99")
    return (
        dob_key,
        int(member.get("person_id") or 0),
        str(member.get("full_name") or "").casefold(),
    )


def organize_family_generations(tree_data, generation_data):
    """Group connected members by generation, keeping spouses and siblings adjacent."""
    tree_data = tree_data or {}
    generation_data = generation_data or {}

    members = tree_data.get("members") or []
    generations = generation_data.get("generations") or {}
    parent_child_edges = generation_data.get("parent_child_edges") or []
    spouse_edges = generation_data.get("spouse_edges") or []
    sibling_edges = generation_data.get("sibling_edges") or []

    member_by_id = {
        m.get("person_id"): m
        for m in members
        if m.get("person_id") in generations
    }

    grouped_members = {}
    for pid, member in member_by_id.items():
        grouped_members.setdefault(generations[pid], []).append(member)

    parents_of = {}
    for parent_id, child_id in parent_child_edges:
        parents_of.setdefault(child_id, []).append(parent_id)

    spouses_of = {}
    for a, b in spouse_edges:
        if generations.get(a) == generations.get(b):
            spouses_of.setdefault(a, []).append(b)
            spouses_of.setdefault(b, []).append(a)

    siblings_of = {}
    for a, b in sibling_edges:
        if generations.get(a) == generations.get(b):
            siblings_of.setdefault(a, []).append(b)
            siblings_of.setdefault(b, []).append(a)

    pos_in_prev = {}
    ordered_generations = {}

    for level in sorted(grouped_members):
        level_members = grouped_members[level]
        level_ids = {m["person_id"] for m in level_members}

        def parent_anchor(pid):
            p_positions = [pos_in_prev[p] for p in parents_of.get(pid, []) if p in pos_in_prev]
            if p_positions:
                return sum(p_positions) / len(p_positions)
            return None

        # Build connected clusters of same-generation spouses (and siblings without parents)
        visited = set()
        units = []

        for member in sorted(level_members, key=_member_sort_key):
            pid = member["person_id"]
            if pid in visited:
                continue

            # Prioritize keeping spouse adjacent to partner
            unit_ids = [pid]
            visited.add(pid)
            for sp in spouses_of.get(pid, []):
                if sp in level_ids and sp not in visited:
                    unit_ids.append(sp)
                    visited.add(sp)

            # Attach direct siblings that aren't already placed with a spouse
            queue = list(unit_ids)
            while queue:
                curr = queue.pop(0)
                for sib in siblings_of.get(curr, []):
                    if sib in level_ids and sib not in visited:
                        unit_ids.append(sib)
                        visited.add(sib)
                        queue.append(sib)

            # Sort inside the unit so members with parents sit on the appropriate side,
            # otherwise preserve age / ID order
            unit_members = [member_by_id[i] for i in unit_ids]
            anchors = [a for a in (parent_anchor(i) for i in unit_ids) if a is not None]
            unit_anchor = min(anchors) if anchors else float("inf")
            units.append((unit_anchor, _member_sort_key(unit_members[0]), unit_members))

        units.sort(key=lambda u: (u[0], u[1]))
        final_list = []
        for _, _, unit_members in units:
            final_list.extend(unit_members)

        ordered_generations[level] = final_list
        for idx, member in enumerate(final_list):
            pos_in_prev[member["person_id"]] = idx

    return ordered_generations