"""
FamilyConnect relationship catalog  -  the ONE place every relationship lives.

Every page (profile, invitations, accept-invitation), the invitation / relationship
managers and the family tree import from here, so adding or correcting a term is a
one-line change.

How a stored relationship reads
-------------------------------
A row  (person, related_person, "Wife")  means:  related_person is the Wife of person.

Each entry has
    key      the English name that is stored in the database
    te       the Telugu term (shown when the language is Telugu)
    roman    the Telugu term in English letters (helps people who cannot read Telugu)
    kind     parent | child | spouse | sibling | grandparent | grandchild |
             uncle_aunt | nephew_niece | cousin | inlaw | other
    offset   how many generations the related person sits above (-) or below (+)
    gender   M / F / "" (gender of the related person)
    pick     False = used internally (tree labels) but not offered in dropdowns

NOTE: please have a native Telugu speaker in the family confirm the terms for your
own region; Telugu kinship words vary a little between regions and families.
"""

from collections import OrderedDict


def _r(key, te, roman, kind, offset, gender="", group="", pick=True):
    return key, {
        "key": key, "te": te, "roman": roman, "kind": kind, "offset": offset,
        "gender": gender, "group": group, "pick": pick,
    }


G_CORE = "Parents & children"
G_SPOUSE = "Husband, wife & partner"
G_SIB = "Brothers & sisters"
G_GRAND = "Grandparents & grandchildren"
G_UNCLE = "Uncles & aunts"
G_COUSIN = "Nephews, nieces & cousins"
G_INLAW = "In-laws"
G_OTHER = "Other"

CATALOG = OrderedDict([
    # ---- parents & children ----
    _r("Father", "నాన్న", "Nanna", "parent", -1, "M", G_CORE),
    _r("Mother", "అమ్మ", "Amma", "parent", -1, "F", G_CORE),
    _r("Son", "కొడుకు", "Koduku", "child", 1, "M", G_CORE),
    _r("Daughter", "కూతురు", "Kuthuru", "child", 1, "F", G_CORE),
    # ---- husband / wife / partner ----
    _r("Husband", "భర్త", "Bharta", "spouse", 0, "M", G_SPOUSE),
    _r("Wife", "భార్య", "Bharya", "spouse", 0, "F", G_SPOUSE),
    _r("Spouse", "జీవిత భాగస్వామి", "Jeevitha Bhagaswami", "spouse", 0, "", G_SPOUSE),
    _r("Fiancé", "కాబోయే భర్త", "Kaboye Bharta", "spouse", 0, "M", G_SPOUSE),
    _r("Fiancée", "కాబోయే భార్య", "Kaboye Bharya", "spouse", 0, "F", G_SPOUSE),
    # ---- brothers & sisters ----
    _r("Elder Brother", "అన్నయ్య", "Annayya", "sibling", 0, "M", G_SIB),
    _r("Younger Brother", "తమ్ముడు", "Thammudu", "sibling", 0, "M", G_SIB),
    _r("Brother", "సోదరుడు", "Sodarudu", "sibling", 0, "M", G_SIB),
    _r("Elder Sister", "అక్క", "Akka", "sibling", 0, "F", G_SIB),
    _r("Younger Sister", "చెల్లి", "Chelli", "sibling", 0, "F", G_SIB),
    _r("Sister", "సోదరి", "Sodari", "sibling", 0, "F", G_SIB),
    # ---- grandparents & grandchildren ----
    _r("Paternal Grandfather", "తాత (నాన్న వైపు)", "Thatha", "grandparent", -2, "M", G_GRAND),
    _r("Paternal Grandmother", "నాన్నమ్మ", "Nannamma", "grandparent", -2, "F", G_GRAND),
    _r("Maternal Grandfather", "తాతయ్య (అమ్మ వైపు)", "Thathayya", "grandparent", -2, "M", G_GRAND),
    _r("Maternal Grandmother", "అమ్మమ్మ", "Ammamma", "grandparent", -2, "F", G_GRAND),
    _r("Grandfather", "తాత", "Thatha", "grandparent", -2, "M", G_GRAND),
    _r("Grandmother", "అమ్మమ్మ / నాన్నమ్మ", "Ammamma / Nannamma", "grandparent", -2, "F", G_GRAND),
    _r("Grandson", "మనవడు", "Manavadu", "grandchild", 2, "M", G_GRAND),
    _r("Granddaughter", "మనవరాలు", "Manavaralu", "grandchild", 2, "F", G_GRAND),
    # ---- uncles & aunts ----
    _r("Paternal Uncle (Elder)", "పెద్దనాన్న", "Peddanna", "uncle_aunt", -1, "M", G_UNCLE),
    _r("Paternal Uncle (Younger)", "బాబాయి", "Babai", "uncle_aunt", -1, "M", G_UNCLE),
    _r("Paternal Aunt", "అత్త (మేనత్త)", "Atta", "uncle_aunt", -1, "F", G_UNCLE),
    _r("Maternal Uncle", "మామయ్య (మేనమామ)", "Mamayya", "uncle_aunt", -1, "M", G_UNCLE),
    _r("Maternal Aunt (Elder)", "పెద్దమ్మ", "Peddamma", "uncle_aunt", -1, "F", G_UNCLE),
    _r("Maternal Aunt (Younger)", "పిన్ని", "Pinni", "uncle_aunt", -1, "F", G_UNCLE),
    _r("Uncle", "అంకుల్", "Uncle", "uncle_aunt", -1, "M", G_UNCLE),
    _r("Aunt", "ఆంటీ", "Aunty", "uncle_aunt", -1, "F", G_UNCLE),
    # ---- nephews, nieces & cousins ----
    _r("Nephew", "మేనల్లుడు", "Menalludu", "nephew_niece", 1, "M", G_COUSIN),
    _r("Niece", "మేనకోడలు", "Menakodalu", "nephew_niece", 1, "F", G_COUSIN),
    _r("Cousin Brother", "కజిన్ సోదరుడు", "Cousin Brother", "cousin", 0, "M", G_COUSIN),
    _r("Cousin Sister", "కజిన్ సోదరి", "Cousin Sister", "cousin", 0, "F", G_COUSIN),
    _r("Cousin", "కజిన్", "Cousin", "cousin", 0, "", G_COUSIN),
    # ---- in-laws ----
    _r("Father-in-law", "మామగారు", "Mamagaru", "inlaw", -1, "M", G_INLAW),
    _r("Mother-in-law", "అత్తగారు", "Attagaru", "inlaw", -1, "F", G_INLAW),
    _r("Son-in-law", "అల్లుడు", "Alludu", "inlaw", 1, "M", G_INLAW),
    _r("Daughter-in-law", "కోడలు", "Kodalu", "inlaw", 1, "F", G_INLAW),
    _r("Brother-in-law", "బావ / బావమరిది", "Bava / Bavamaridi", "inlaw", 0, "M", G_INLAW),
    _r("Sister-in-law", "వదిన / మరదలు", "Vadina / Maradalu", "inlaw", 0, "F", G_INLAW),
    # ---- other ----
    _r("Other", "ఇతరులు", "Itharulu", "other", 0, "", G_OTHER),
    # ---- internal only (tree labels when gender is unknown, etc.) ----
    _r("Parent", "తల్లిదండ్రులు", "Thallidandrulu", "parent", -1, "", G_CORE, False),
    _r("Child", "సంతానం", "Santhanam", "child", 1, "", G_CORE, False),
    _r("Sibling", "తోబుట్టువు", "Thobuttuvu", "sibling", 0, "", G_SIB, False),
    _r("Grandparent", "తాత / అమ్మమ్మ", "Thatha / Ammamma", "grandparent", -2, "", G_GRAND, False),
    _r("Grandchild", "మనవడు / మనవరాలు", "Manavadu / Manavaralu", "grandchild", 2, "", G_GRAND, False),
    _r("Niece or Nephew", "మేనల్లుడు / మేనకోడలు", "Menalludu / Menakodalu", "nephew_niece", 1, "", G_COUSIN, False),
    _r("Parent-in-law", "అత్తమామలు", "Attamamalu", "inlaw", -1, "", G_INLAW, False),
    _r("Child-in-law", "అల్లుడు / కోడలు", "Alludu / Kodalu", "inlaw", 1, "", G_INLAW, False),
    _r("Sibling-in-law", "బావ / వదిన", "Bava / Vadina", "inlaw", 0, "", G_INLAW, False),
    _r("Related Family Member", "బంధువు", "Bandhuvu", "other", 0, "", G_OTHER, False),
])

# Old / alternative spellings that may already be in the database or typed by users.
ALIASES = {
    "fiance": "Fiancé", "fiancé": "Fiancé", "fiancee": "Fiancée", "fiancée": "Fiancée",
    "partner": "Spouse", "husband": "Husband", "wife": "Wife",
    "elder brother": "Elder Brother", "younger brother": "Younger Brother",
    "elder sister": "Elder Sister", "younger sister": "Younger Sister",
    "grand father": "Grandfather", "grand mother": "Grandmother",
    "related family member": "Related Family Member",
}

_LOOKUP = {key.lower(): key for key in CATALOG}
_LOOKUP.update(ALIASES)

import json
import os

_LOCALE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "locales")
_PREFERRED_ORDER = ["hi", "te", "ta", "kn", "ml", "mr", "bn", "gu", "pa"]


def _load_locales():
    """Every locales/<code>.json file is one language. Add a file = add a language."""
    found = {}
    if os.path.isdir(_LOCALE_DIR):
        for name in sorted(os.listdir(_LOCALE_DIR)):
            if name.endswith(".json"):
                try:
                    with open(os.path.join(_LOCALE_DIR, name), encoding="utf-8") as handle:
                        data = json.load(handle)
                    found[data["code"]] = data
                except Exception:
                    pass          # a broken file must never break the app
    return found


LOCALES = _load_locales()
_order = [c for c in _PREFERRED_ORDER if c in LOCALES] + sorted(c for c in LOCALES if c not in _PREFERRED_ORDER)
LANGUAGES = OrderedDict([("en", "English")] + [(c, LOCALES[c]["name"]) for c in _order])


# --------------------------------------------------
# lookups
# --------------------------------------------------

def canonical(text):
    """Return the catalog key for any spelling, or None if unknown."""
    if text is None:
        return None
    return _LOOKUP.get(str(text).strip().lower())


def info(text):
    key = canonical(text)
    return CATALOG.get(key) if key else None


def kind(text):
    entry = info(text)
    return entry["kind"] if entry else "other"


def offset(text):
    entry = info(text)
    return entry["offset"] if entry else 0


def is_valid(text):
    return canonical(text) is not None


def options():
    """Relationship keys offered in dropdowns, in a sensible order."""
    return [key for key, entry in CATALOG.items() if entry["pick"]]


def label(text, lang="en"):
    """Name of a relationship in the chosen language (English if it has no translation)."""
    key = canonical(text)
    if key is None:
        return str(text or "")
    if lang == "en" or lang not in LOCALES:
        return key
    return LOCALES[lang]["relationships"].get(key) or key


def option_label(text, lang="en"):
    """Dropdown label.  English: 'Wife'.  Other languages: 'पत्नी · Wife'."""
    key = canonical(text)
    if key is None:
        return str(text or "")
    if lang == "en" or lang not in LOCALES:
        return key
    term = label(key, lang)
    roman = (LOCALES[lang].get("roman") or {}).get(key, "")
    extra = f" ({roman})" if roman and roman.lower() != key.lower() else ""
    return f"{term}{extra} · {key}"


def grouped_options():
    """[(group name, [keys])] for pages that want headings."""
    groups = OrderedDict()
    for key, entry in CATALOG.items():
        if entry["pick"]:
            groups.setdefault(entry["group"], []).append(key)
    return list(groups.items())


# --------------------------------------------------
# reversing a relationship
# --------------------------------------------------

def _g(gender):
    value = str(gender or "").strip().lower()
    if value in ("male", "m"):
        return "M"
    if value in ("female", "f"):
        return "F"
    return ""


def reverse(text, person_gender=None):
    """If `related` is the <text> of `person`, what is `person` to `related`?

    person_gender is the gender of the PERSON (the one being described).
    Example: reverse("Father", "Female") -> "Daughter"
             reverse("Elder Brother", "Female") -> "Younger Sister"
    """
    key = canonical(text)
    gender = _g(person_gender)
    pick = lambda male, female, neutral: male if gender == "M" else female if gender == "F" else neutral

    if key is None:
        return "Related Family Member"

    k = CATALOG[key]["kind"]

    if k == "parent":
        return pick("Son", "Daughter", "Child")
    if k == "child":
        return pick("Father", "Mother", "Parent")
    if k == "spouse":
        if key in ("Fiancé", "Fiancée"):
            return pick("Fiancé", "Fiancée", "Fiancé")
        return pick("Husband", "Wife", "Spouse")
    if k == "sibling":
        if key.startswith("Elder"):
            return pick("Younger Brother", "Younger Sister", "Sibling")
        if key.startswith("Younger"):
            return pick("Elder Brother", "Elder Sister", "Sibling")
        return pick("Brother", "Sister", "Sibling")
    if k == "grandparent":
        return pick("Grandson", "Granddaughter", "Grandchild")
    if k == "grandchild":
        return pick("Grandfather", "Grandmother", "Grandparent")
    if k == "uncle_aunt":
        return pick("Nephew", "Niece", "Niece or Nephew")
    if k == "nephew_niece":
        return pick("Uncle", "Aunt", "Related Family Member")
    if k == "cousin":
        return pick("Cousin Brother", "Cousin Sister", "Cousin")
    if k == "inlaw":
        if key in ("Father-in-law", "Mother-in-law", "Parent-in-law"):
            return pick("Son-in-law", "Daughter-in-law", "Child-in-law")
        if key in ("Son-in-law", "Daughter-in-law", "Child-in-law"):
            return pick("Father-in-law", "Mother-in-law", "Parent-in-law")
        return pick("Brother-in-law", "Sister-in-law", "Sibling-in-law")
    return "Other" if key == "Other" else "Related Family Member"
