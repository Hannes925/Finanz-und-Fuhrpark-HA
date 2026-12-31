"""Combine interchangeable parts, such as cabin filters of two makers, into one article."""

import re
from ledger import one, put, remove, rows
from vault import check


def code(s):
    return re.sub(r"[\s-]+", "", s.casefold())


def joined(old, new, sep):
    """Append what is not there yet."""
    return sep.join(dict.fromkeys(x for x in (old, new) if x))


def merge(db, s, body):
    """Move everything from the parts in `items` to `value`, then delete them."""
    from order_import import same_unit

    def current(item):
        p = one(db, s, item["id"], "parts")
        check(p["rev"] == item["rev"], "Zwischenzeitlich geändert. Bitte neu laden.", 409)
        return p

    items = body["items"]
    check(isinstance(items, list) and 0 < len(items) <= 20, "Artikel auswählen.")
    keep = current(body["value"])
    gone = {}
    for item in items:
        p = current(item)
        check(p["id"] != keep["id"] and p["id"] not in gone, "Einen anderen Artikel auswählen.")
        check(not p["unit"] or not keep["unit"] or same_unit(p["unit"], keep["unit"]),
              "Artikel mit verschiedenen Einheiten lassen sich nicht zusammenlegen: " + p["name"])
        check(not p["screws"] and not keep["screws"], "Schraubensätze lassen sich nicht zusammenlegen.")
        gone[p["id"]] = p

    # An order without maker and number still has to show which one was bought.
    label = {}
    for p in [keep, *gone.values()]:
        known = [a for a in p["alternatives"] if a["maker"] or a["number"]]
        if len(known) == 1:
            label[p["id"]] = dict(maker=known[0]["maker"], number=known[0]["number"])
        elif not known and p["variants"]:
            label[p["id"]] = dict(maker="", number=p["variants"])

    alternatives = [a for a in keep["alternatives"] if a["maker"] or a["number"]]
    for p in gone.values():
        for a in p["alternatives"]:
            same = next((x for x in alternatives
                         if (code(x["maker"]), code(x["number"])) == (code(a["maker"]), code(a["number"]))), None)
            if not same:
                alternatives.append(a)
            elif a.get("note") and not same.get("note"):
                same["note"] = a["note"]
        if p["oem"] and code(p["oem"]) != code(keep["oem"]):
            if keep["oem"]:
                keep["aliases"] = joined(keep["aliases"], p["oem"], "; ")
            else:
                keep["oem"] = p["oem"]
        keep["aliases"] = joined(keep["aliases"], p["aliases"], "; ")
        keep["variants"] = joined(keep["variants"], p["variants"], "; ")
        keep["info"] = joined(keep["info"], p["info"], " · ")
        keep["cars"] = list(dict.fromkeys([*keep["cars"], *p["cars"]]))
        keep["stock"] = round(keep["stock"] + p["stock"], 5)
        keep["minimum"] = max(keep["minimum"], p["minimum"])
        for field in ("unit", "price", "service"):
            keep[field] = keep[field] or p[field]
        for x in p["contents"]:
            if x not in keep["contents"]:
                keep["contents"].append(x)
    keep["alternatives"] = alternatives

    for kind in ("orders", "service"):
        for r in rows(db, s, kind):
            touched = False
            for x in r["items"]:
                if x["part"] not in gone and x["part"] != keep["id"]:
                    continue
                if not x["maker"] and not x["number"] and x["part"] in label:
                    x.update(label[x["part"]])
                    touched = True
                if x["part"] in gone:
                    x["part"] = keep["id"]
                    touched = True
            if touched:  # The stock is already counted, so no movement.
                put(db, s, kind, r, True)
    for p in rows(db, s, "parts"):
        if set(p["screws"]) & set(gone):
            p["screws"] = list(dict.fromkeys(keep["id"] if x in gone else x for x in p["screws"]))
            put(db, s, "parts", p, True)
    for p in gone.values():
        remove(db, s, "parts", p)
    return put(db, s, "parts", keep, True)


def link(db, s, body):
    """Assign lines of stored orders to a part, moving the stock along."""
    part = one(db, s, body["value"]["id"], "parts")
    check(part["rev"] == body["value"]["rev"], "Zwischenzeitlich geändert. Bitte neu laden.", 409)
    lines = body["lines"]
    check(isinstance(lines, list) and 0 < len(lines) <= 200, "Bestellungen auswählen.")
    known = {(code(a["maker"]), code(a["number"])) for a in part["alternatives"]}
    added = []
    chosen = {}
    for x in lines:
        chosen.setdefault((x["id"], x["rev"]), set()).add(x["index"])
    for (id, rev), indexes in chosen.items():
        o = one(db, s, id, "orders")
        check(o["rev"] == rev, "Zwischenzeitlich geändert. Bitte neu laden.", 409)
        for i in indexes:
            check(type(i) is int and 0 <= i < len(o["items"]), "Position fehlt.")
            x = o["items"][i]
            check(not x["friend"], "Mitbestellungen für andere gehören nicht ins Lager.")
            x["part"] = part["id"]
            pair = (code(x["maker"]), code(x["number"]))
            if any(pair) and pair not in known:
                known.add(pair)
                added.append(dict(maker=x["maker"], number=x["number"]))
        put(db, s, "orders", o)  # Books the stock from the old part to this one.
    part = one(db, s, part["id"], "parts")
    if added:
        part = put(db, s, "parts", dict(part, alternatives=[*part["alternatives"], *added]), True)
    return part
