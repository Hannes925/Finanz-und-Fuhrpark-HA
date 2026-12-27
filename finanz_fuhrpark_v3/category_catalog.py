"""Manage the shared catalog independently of bank transactions."""
from collections import defaultdict
from bank_import import norm, column
from vault import check
from ledger import rows, put


def import_pairs(db, s, header, table, body):
    cols = [column(h) for h in header]
    for h in ("hauptkategorie", "unterkategorie"):
        check(cols.count(h) == 1, "Spalte „" + h.capitalize() + "“ genau einmal angeben.")
    a, b = cols.index("hauptkategorie"), cols.index("unterkategorie")
    catalog = defaultdict(list)
    parents = {}
    for c in rows(db, s, "categories"):
        if c["parent"]:
            p = norm(c["parent"])
            parents.setdefault(p, c["parent"])
            catalog[p, norm(c["name"])].append(c)
    seen, changes, errors = set(), [], []
    repeated = active = 0
    for i, row in enumerate(table, 2):
        check(i <= 50001, "Maximal 50.000 Zeilen.")
        if not any(x is not None and str(x).strip() for x in row):
            continue
        if len(row) > len(header) or len(row) <= max(a, b):
            errors.append(i)
            continue
        parent, name = row[a], row[b]
        if not all(isinstance(v, str) and 0 < len(v.strip()) <= 2000 for v in (parent, name)):
            errors.append(i)
            continue
        pair = norm(parent), norm(name)
        if pair in seen:
            repeated += 1
            continue
        seen.add(pair)
        found = catalog[pair]
        if any(c.get("approved") for c in found):
            active += 1
            continue
        if len(found) > 1:
            errors.append(i)
            continue
        if found:
            c = found[0]
            changes.append(dict(row=i, parent=c["parent"], name=c["name"], id=c["id"], rev=c["rev"]))
        else:
            label = parents.setdefault(pair[0], parent.strip())
            changes.append(dict(row=i, parent=label, name=name.strip()))
    check(seen or errors, "Keine Datenzeilen gefunden.")
    if body.get("preview") is True:
        return dict(changes=changes, errors=errors, repeated=repeated, active=active)
    selection = body.get("selection")
    check(isinstance(selection, list) and selection, "Unterkategorien auswählen.")
    valid = {x["row"]: x for x in changes}
    for selected in selection:
        item = valid.pop(selected["row"], None)
        check(item and item == selected, "Katalog geändert. Vorschau erneut laden.", 409)
        # Unique pair checked above, existing revisions verified by put.
        value = {k: v for k, v in item.items() if k != "row"}
        put(db, s, "categories", dict(value, approved=True), True)
    return dict(added=len(selection))


def change_group(db, s, body):
    catalog = rows(db, s, "categories")
    parent = norm(body["parent"])
    group = [c for c in catalog if norm(c["parent"]) == parent]
    check(parent and group and {c["id"]: c["rev"] for c in group} == body["versions"],
          "Gruppe geändert. Bitte neu laden.", 409)
    label = body.get("rename")
    if label is not None:
        check(isinstance(label, str) and label.strip(), "Hauptkategorie angeben.")
        check(norm(label) == parent or not any(norm(c["parent"]) == norm(label) for c in catalog),
              "Diese Hauptkategorie gibt es bereits.")
    else:
        check(type(body.get("approved")) is bool, "Status prüfen.")
        if body["approved"]:
            check(len({norm(c["name"]) for c in group}) == len(group),
                  "Doppelte Unterkategorien bitte einzeln prüfen.")
    for c in group:
        if label is not None:
            c["parent"] = label.strip()
        else:
            c["approved"] = body["approved"]
        put(db, s, "categories", c, True)
    return dict(updated=len(group))


def save_group(db, s, body):
    """Apply one form atomically, retaining references to renamed children."""
    from ledger import remove
    current = rows(db, s, "categories")
    old = body["original"]
    parent = body["parent"].strip()
    check(parent, "Hauptkategorie angeben.")
    group = {c["id"]: c for c in current if old and norm(c["parent"]) == norm(old)}
    check((not old or group) and body["versions"] == {i: c["rev"] for i, c in group.items()},
          "Gruppe wurde geändert. Bitte neu laden.", 409)
    check(not any(norm(c["parent"]) == norm(parent) and c["id"] not in group for c in current),
          "Hauptkategorie existiert bereits. Bitte dort bearbeiten.")
    items, deleted = body["items"], body["deleted"]
    check(isinstance(items, list) and isinstance(deleted, list) and (items or group),
          "Mindestens eine Unterkategorie eingeben.")
    ids = [v["id"] for v in items if v.get("id")] + deleted
    check(len(ids) == len(group) and set(ids) == set(group), "Unterkategorien prüfen.")
    seen = set()
    for v in items:
        name = v["name"].strip()
        check(name and type(v["approved"]) is bool, "Unterkategorie prüfen.")
        check(norm(name) not in seen, "Doppelte Unterkategorie: " + name)
        seen.add(norm(name))
        previous = group.get(v.get("id"), {})
        data = dict(previous, parent=parent, name=name, approved=v["approved"])
        if previous != data:
            put(db, s, "categories", data, True)
    for r in rows(db, s, "rules"):
        if r["category"] in deleted:
            remove(db, s, "rules", r)
    for i in deleted:
        check(not db.execute("SELECT 1 FROM edges WHERE dst=?", (i,)).fetchone(),
              "Diese Unterkategorie hat Buchungen. Bitte sperren.")
        remove(db, s, "categories", group[i])
    return {"ok": True}
