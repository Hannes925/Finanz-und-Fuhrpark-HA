"""Link insurance payments to the licence plate named in their text."""

import re
from ledger import put, rows
from vault import check

# Tolls, fines and repairs name plates as well, so the plate alone is not enough.
INSURER = re.compile(
    r"versicherung|uniqa|generali|allianz|helvetia|wiener st(?:ä|ae)dtische|donau vers|z(?:ü|ue)rich vers"
    r"|\bvav\b|\bgrawe\b|\bmuki\b|\bergo\b|\bhdi\b|kasko|haftpflicht|vers\.?\s?st\b|polizze", re.I)
SPELLED = re.compile(r"(?<![A-ZÄÖÜ0-9])[A-ZÄÖÜ]{1,2}[\s-]*\d{1,6}[\s-]?[A-ZÄÖÜ]{0,3}(?![A-ZÄÖÜ0-9])", re.I)


def compact(text):
    return re.sub(r"[^A-ZÄÖÜ0-9]", "", text.upper())


def pattern(name):
    """Finds a plate however it is spaced: W-12345A, W 12345 A, W12345A."""
    # "Wechselkennzeichen W-12345A" contains the plate, "W-ANNA 1" is one.
    found = {compact(x) for x in [name, *SPELLED.findall(name)]}
    found = [x for x in found if len(x) >= 4 and re.search(r"\d", x) and re.search(r"[A-ZÄÖÜ]", x)]
    if not found:
        return None
    spelled = "|".join(r"[\s./-]*".join(map(re.escape, x)) for x in sorted(found, key=len, reverse=True))
    return re.compile(rf"(?<![A-ZÄÖÜ0-9])(?:{spelled})(?![A-ZÄÖÜ0-9])", re.I)


def link_insurance(db, s, body):
    """Link open insurance payments that name exactly one known plate.

    `only` holds the ticked ids. The others found are marked as released.
    """
    plates = [(p, pattern(p["name"])) for p in rows(db, s, "plates")]
    plates = [(p, find) for p, find in plates if find]
    only = body.get("only")
    check(only is None or isinstance(only, list), "Auswahl prüfen.")
    found, linked = [], 0
    done = {m["tx"] for m in rows(db, s, "matches")}
    categories = {c["id"]: c["parent"] + " " + c["name"] for c in rows(db, s, "categories")}
    for t in rows(db, s, "tx") if plates else []:
        if t["amount"] >= 0 or t["bankId"].startswith("pair:") or t["id"] in done:
            continue
        text = t["name"] + "\n" + t["note"]
        if not INSURER.search(text + "\n" + categories.get(t["category"], "")):
            continue
        hits = [p for p, find in plates if find.search(text)]
        if len(hits) != 1:
            continue
        found.append(dict(id=t["id"], plate=hits[0]["name"], off=t["released"]))
        if not t["released"] if only is None else t["id"] in only:
            put(db, s, "matches", dict(tx=t["id"], target=hits[0]["id"]))
            linked += 1
        elif not t["released"]:
            put(db, s, "tx", dict(t, released=True), True)
    return dict(linked=linked, plates=len(plates), rows=found)
