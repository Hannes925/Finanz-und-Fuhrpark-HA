"""Bank transactions: named columns, one shared category catalog and opt-in repair."""

from collections import Counter, defaultdict
from datetime import date
from itertools import chain, islice
import hashlib, re, json
from fastapi import HTTPException
from vault import check
from ledger import rows, put, one, fold, is_saving, savings_target
from values import cents, day

COLUMNS = {
    "date": ("datum", "date", "buchungsdatum", "buchungstag"),
    "name": ("buchungstext", "payee", "empfänger"),
    "amount": ("betrag", "betrag eur", "amount", "umsatz", "lastschrift"),
    "main": ("hauptkategorie", "category group", "kategorie"),
    "sub": ("unterkategorie", "subcategory", "category"),
    "note": ("verwendungszweck", "zahlungsgrund", "belegdaten", "notes"),
    "id": ("id", "bank-id", "buchungs-id"),
    "debit": ("soll", "belastung", "debit", "ausgang", "soll eur"),
    "credit": ("haben", "gutschrift", "credit", "eingang", "haben eur"),
    "payee": ("empfängername", "name empfänger"),
    "payer": ("auftraggebername", "name auftraggeber"),
    "memo": ("interne notiz", "notiz"),
    "currency": ("währung", "currency"),
    "details": (),  # Belegdaten next to a separate Verwendungszweck
}
# Several of these may occur together. The first alias found is used.
RANKED = ("name", "note", "main")
SUMMARY = re.compile(r"\W*(alter |neuer )?(summe|saldo|end\w*saldo|anfangs\w*saldo|kontostand|gesamt|total|umsätze)\b", re.I)


def norm(x):
    return " ".join(x.split()).casefold()


def column(x):
    return re.sub(r"[\s_()./-]+", "", x.casefold())


def detect(header, strict=False):
    fields = {}
    for key, aliases in COLUMNS.items():
        if not aliases:
            continue
        names = {column(n) for n in aliases}
        cols = [i for i, h in enumerate(header) if column(h) in names]
        if len(cols) > 1 and key in RANKED:
            best = next(column(n) for n in aliases if any(column(header[i]) == column(n) for i in cols))
            cols = [i for i in cols if column(header[i]) == best]
            if strict:
                check(cols, "Mehrdeutige Spalten für " + aliases[0])
        if strict:
            check(len(cols) <= 1, "Doppelte Spalte: " + aliases[0])
        if len(cols) == 1:
            fields[key] = cols[0]
    if "credit" in fields and "debit" not in fields and "amount" in fields:
        if column(header[fields["amount"]]) == "lastschrift":
            fields["debit"] = fields.pop("amount")
    if "amount" in fields:
        fields.pop("debit", None)
        fields.pop("credit", None)
    return with_details(header, fields)


def with_details(header, fields):
    """Bank Austria leaves the purpose empty and fills Belegdaten instead."""
    free = [i for i, h in enumerate(header) if column(h) == "belegdaten" and i not in fields.values()]
    if "note" in fields and len(free) == 1:
        fields["details"] = free[0]
    return fields


def tidy(text):
    """Bank Austria prints order receipts as a box of spaces and exclamation marks."""
    if not re.search(r"[ \t]{2,}!?[ \t]*$", text, re.M) or "!" not in text:
        return text
    lines = (" ".join(re.sub(r"(?<!\S)!(?!\S)", " ", x).split()) for x in text.splitlines())
    return "\n".join(x for x in lines if x and not re.fullmatch(r"[\w.]+:", x))


def usable(fields):
    return {"date", "name"} <= fields.keys() and bool({"amount", "debit", "credit"} & fields.keys())


def filled(x):
    return x is not None and str(x).strip() != ""


def is_day(x):
    if isinstance(x, (int, float)):
        return False
    try:
        return bool(day(x))
    except Exception:
        return False


def is_money(x):
    if isinstance(x, (int, float)):
        return not isinstance(x, bool)
    return isinstance(x, str) and bool(re.fullmatch(r"\s*[+-]?\s*[\d.]+,\d{2}\s*[+-]?\s*(€|EUR)?\s*", x))


def names(row):
    return [str(c).strip() if c is not None else "" for c in row]


def numbered(width):
    return [f"Spalte {i + 1}" for i in range(width)]


def find_header(sample, profile):
    """Return the 1-based header row, or 0 for files that start with data."""
    known = set(profile.values())
    for i, row in enumerate(sample):
        if known and known <= set(names(row)) or usable(detect(names(row))):
            return i + 1
    for i, row in enumerate(sample):
        if any(map(is_day, row)) and any(map(is_money, row)):
            width = sum(map(filled, row))
            before = [j for j in range(i) if sum(map(filled, sample[j])) >= max(3, width - 2)]
            return before[-1] + 1 if before else 0
    return 1


def open_table(table, offset):
    if offset == 0:
        head = list(islice(table, 50))
        width = max(map(len, head), default=0)
        header, table = numbered(width), chain(head, table)
    else:
        for _ in range(offset - 1):
            next(table, None)
        header = names(next(table, []))
    check(any(header) and len(header) <= 1024, "Kopfzeile prüfen (maximal 1024 Spalten).")
    return header, table


def guess(header, sample):
    """Suggest columns by content for files without a header."""
    lines = [r for r in sample if any(map(is_day, r)) and any(map(is_money, r))]
    if not lines:
        return {}
    def share(i, test):
        return sum(i < len(r) and test(r[i]) for r in lines) / len(lines)
    columns = range(len(header))
    dates = [i for i in columns if share(i, is_day) == 1]
    money = [i for i in columns if i not in dates and share(i, is_money) == 1]
    def letters(i):
        return sum(sum(ch.isalpha() for ch in str(r[i] or "")) for r in lines if i < len(r))
    text = [i for i in columns if i not in dates + money and letters(i) > 3 * len(lines)]
    fields = {}
    if dates:
        fields["date"] = dates[0]
    if money:
        fields["amount"] = money[0]
    if text:
        fields["name"] = max(text, key=letters)
    return fields


BANK_AUSTRIA = {"buchungsdatum", "valutadatum", "buchungstext", "internenotiz", "betrag", "belegdaten"}


def inspect_columns(db, s, table, offset, body):
    account = one(db, s, body["target"], "accounts")
    profile = {}
    try:
        profile = json.loads(account.get("bankColumns") or "{}")
    except ValueError:
        pass
    if not (isinstance(profile, dict) and set(profile) <= COLUMNS.keys()
            and all(isinstance(h, str) and h for h in profile.values())):
        profile = {}
    sample = list(islice(table, 130))
    check(any(any(map(filled, r)) for r in sample), "Die Datei enthält keine Daten.")
    if offset is None:
        offset = find_header(sample[:40], profile)
    header, rest = open_table(iter(sample), offset)
    data = [r for r in rest if any(map(filled, r))][:20]
    fields = detect(header) if offset else guess(header, data)
    reused = bool(profile) and all(header.count(h) == 1 for h in profile.values())
    if reused:
        fields = with_details(header, {k: header.index(h) for k, h in profile.items()})
    example = next((r for r in data if any(map(is_day, r))), data[0] if data else [])
    bank = "Bank Austria" if BANK_AUSTRIA <= {column(h) for h in header} else ""
    return dict(header=header, headerRow=offset, fields=fields, reused=reused, bank=bank,
                example=[str(x)[:120] if x is not None else "" for x in example[:len(header)]])


def fold_lines(x):
    return " ".join(x.split())[:200]


class ImportedCategories:
    """Only the very first import may create or release categories."""

    def __init__(self, db, s, create=False):
        self.create = create
        self.unknown = {}
        self.catalog = defaultdict(list)
        self.parents = {}
        self.changes = []
        for c in rows(db, s, "categories"):
            if c["parent"].strip() and c["name"].strip():
                pair = norm(c["parent"]), norm(c["name"])
                self.catalog[pair].append(c)
                self.parents.setdefault(pair[0], c["parent"])

    def resolve(self, db, s, parent, name):
        if not all(isinstance(x, str) and 0 < len(x.strip()) <= 2000 for x in (parent, name)):
            return ""
        key = norm(parent), norm(name)
        matches = self.catalog[key]
        live = [c for c in matches if c.get("approved")]
        if live:
            return live[0]["id"] if len(live) == 1 else ""
        if len(matches) > 1:
            return ""
        if not self.create:
            self.unknown.setdefault(key, dict(parent=parent.strip(), name=name.strip()))
            return ""
        value = matches[0] if matches else dict(parent=self.parents.setdefault(key[0], parent.strip()), name=name.strip())
        saved = put(db, s, "categories", dict(value, approved=True), True)
        self.changes.append(dict(parent=saved["parent"],name=saved["name"],reactivated=bool(matches)))
        self.catalog[key] = [saved]
        return saved["id"]


def bookable(db, s, category, account):
    """Savings need a target account. Without one the entry stays open."""
    if not is_saving(one(db, s, category, "categories")):
        return True
    try:
        savings_target(rows(db, s, "accounts"), account)
        return True
    except HTTPException:
        return False


def import_key(day, amount, name):
    return hashlib.sha256(f"{day}|{amount}|{fold(name)}".encode()).hexdigest()[:32]


def cell(row, fields, key):
    j = fields.get(key)
    return row[j] if j is not None and j < len(row) and row[j] is not None else ""


def value_of(row, fields):
    if "amount" in fields:
        return cents(cell(row, fields, "amount"))
    return abs(cents(cell(row, fields, "credit"))) - abs(cents(cell(row, fields, "debit")))


def label_of(row, fields):
    """Some banks leave the text empty and only fill in the details."""
    text = [str(cell(row, fields, k)).strip() for k in ("name", "payee", "payer", "note", "details")]
    return text[0] or fold_lines(next(filter(None, text), ""))


def row_key(row, fields):
    try:
        return import_key(day(cell(row, fields, "date")), value_of(row, fields), label_of(row, fields))
    except Exception:  # Reported with its line number by the import itself.
        return ""


def days_apart(a, b):
    return abs((date.fromisoformat(a) - date.fromisoformat(b)).days)


class Known:
    """Find repeated rows. Each stored entry explains one row of the file only."""

    def __init__(self, transactions, account, expected=None):
        """expected: how often each key occurs in the file, to continue the last import."""
        self.start = self.end = ""
        imported, loose = [], []
        expected = Counter(expected)
        self.loose = defaultdict(list) if expected else {}
        self.refs = defaultdict(set)
        self.keys = defaultdict(list)
        self.pairs = defaultdict(list)
        for t in transactions:
            if t["account"] != account:
                continue
            ref = t.get("sourceRef") or t["bankId"]
            pair = ref.startswith("pair:")
            if ref and not pair:
                self.refs[ref].add((t["date"], t["amount"]))
            if pair and not t.get("importKey"):
                self.pairs[t["amount"]].append(t["date"])
            else:
                key = t.get("importKey") or import_key(t["date"], t["amount"], t["name"])
                self.keys[key].append("" if pair else ref)
                loose.append((key, t["amount"], t["date"], "" if pair else ref))
                if t.get("importKey"):
                    imported.append(t["date"])
        if expected and loose:
            days = imported or [x[2] for x in loose]
            self.start, self.end = min(days), max(days)
            # Entries without a twin in the file may appear there with another text.
            for key, amount, date_, ref in loose:
                if expected[key] > 0:
                    expected[key] -= 1
                else:
                    self.loose[amount].append((date_, ref))

    def repeated(self, ref, signature, key):
        day, amount, _ = signature
        if ref and (day, amount) in self.refs[ref]:
            return "id"
        stored = self.keys[key]
        # Two different bank IDs are two different bookings.
        match = next((r for r in stored if not (ref and r)), None)
        if match is not None:
            stored.remove(match)
            return "content"
        near = [d for d in self.pairs[amount] if days_apart(d, day) <= 3]
        if near:
            self.pairs[amount].remove(min(near, key=lambda d: days_apart(d, day)))
            return "pair"
        if self.start and self.start <= day <= self.end:
            near = [x for x in self.loose.get(amount, []) if days_apart(x[0], day) <= 3 and not (ref and x[1])]
            if near:
                self.loose[amount].remove(min(near, key=lambda x: days_apart(x[0], day)))
                return "similar"
            if day < self.end:
                return "gap"
        return ""


def recover(db, s, body):
    account = one(db, s, body["target"], "accounts")
    auto = ImportedCategories(db, s)
    updated = transfers = remaining = 0
    for t in rows(db, s, "tx"):
        if t["account"] != account["id"] or t["category"] or t["bankId"].startswith("pair:"):
            continue
        category = auto.resolve(db, s, t.get("importMain"), t.get("importSub"))
        if not category or not bookable(db, s, category, account["id"]):
            remaining += 1
            continue
        saved = put(db, s, "tx", dict(t, category=category))
        updated += 1
        transfers += int(saved["bankId"].startswith("pair:"))
    return dict(updated=updated, transfers=transfers, remaining=remaining, changes=auto.changes)


def import_bank(db, s, header, table, body):
    fields = body.get("columns")
    if fields is None:
        fields = detect(header, True)
    else:
        check(isinstance(fields, dict) and fields.keys() <= COLUMNS.keys() and
              all(type(i) is int and 0 <= i < len(header) for i in fields.values()) and
              len(set(fields.values())) == len(fields), "Spalten müssen eindeutig zugeordnet sein.")
        check(body.get("header") == header, "Spalten haben sich geändert. Bitte neu einlesen.")
    check(usable(fields), "Datum, Buchungstext und Betrag prüfen.")
    check(not ("amount" in fields and {"debit", "credit"} & fields.keys()),
          "Entweder Betrag oder Soll und Haben auswählen.")
    repair = body.get("repair") is True
    fill = repair and body.get("fill") is True
    if fill:
        check({"main", "sub"} <= fields.keys(), "Beide Kategoriespalten auswählen.")
    elif repair:
        check(
            "note" in fields,
            "Zur Korrektur Verwendungszweck angeben.",
        )
    account = one(db, s, body["target"], "accounts")
    if body.get("remember") is True and "columns" in body:
        check(all(header[i] and header.count(header[i]) == 1 for i in fields.values()),
              "Für das Speichern müssen die gewählten Spalten eindeutige Namen haben.")
        profile = json.dumps({k: header[i] for k, i in fields.items()}, ensure_ascii=False)
        if profile != account.get("bankColumns"):
            put(db, s, "accounts", dict(account, bankColumns=profile), True)
    transactions = rows(db, s, "tx")
    ids, by_data = defaultdict(list), defaultdict(list)
    for t in transactions:
        if t["account"] != account["id"]:
            continue
        ref = t.get("sourceRef") or t["bankId"]
        if ref:
            ids[ref].append(t)
        by_data[(t["date"], t["amount"], t["name"])].append(t)
    start = body.get("headerRow", 1)
    expected = {}
    if body.get("resume") is True and not repair:
        table = list(islice(table, 50001))
        expected = Counter(filter(None, (row_key(row, fields) for row in table)))
    known = Known(transactions, account["id"], expected)
    keep = body.get("keep", [])
    check(isinstance(keep, list) and all(type(i) is int for i in keep), "Auswahl prüfen.")
    keep = set(keep)
    first = not transactions
    auto = ImportedCategories(db, s, first)
    categories = defaultdict(list)
    catalog, parents = auto.catalog, auto.parents
    active = {}
    for pair, entries in catalog.items():
        for c in entries:
            if c.get("approved"):
                categories[pair].append(c["id"])
                active[c["id"]] = c["id"]

    # Resolve temporary form references anew on preview and on commit.
    approvals = body.get("approvals", [])
    check(isinstance(approvals, list), "Freigaben prüfen.")
    check(first or not approvals, "Folgeimporte legen keine Kategorien an. Bitte in den Einstellungen anlegen.")
    for j, item in enumerate(approvals):
        parent, name = item["parent"].strip(), item["name"].strip()
        check(parent and name, "Haupt- und Unterkategorie angeben.")
        pair = norm(parent), norm(name)
        matches = catalog.get(pair, [])
        check(not categories.get(pair) and len(matches) <= 1,
              "Kategorie bereits aktiv oder mehrdeutig. Vorschau erneut starten.", 409)
        old = matches[0] if matches else {}
        check((old.get("id"), old.get("rev")) == (item.get("id"), item.get("rev")),
              "Kategorien geändert. Vorschau erneut starten.", 409)
        value = old or dict(parent=parents.setdefault(pair[0], parent), name=name)
        saved = put(db, s, "categories", dict(value, approved=True), True)
        categories[pair].append(saved["id"])
        auto.catalog[pair] = [saved]
        active[f"draft:{j}"] = saved["id"]
    # The longest matching text decides. Equally long rules for different categories do not apply.
    rules = sorted(((fold(r["name"]), r["category"]) for r in rows(db, s, "rules")
                    if r["category"] in active), key=lambda r: -len(r[0]))

    def ruled(text):
        hits = [r for r in rules if r[0] in text]
        best = {c for t, c in hits if len(t) == len(hits[0][0])}
        return best.pop() if len(best) == 1 else ""

    decline = body.get("decline", [])
    check(isinstance(decline, list) and all(type(i) is int for i in decline), "Auswahl prüfen.")
    decline = set(decline)
    learned_rows = []
    learned = None
    if body.get("learn") is True and not repair:
        from learning import Learned
        learned = Learned(db, s, transactions)
    fits = {}

    def usable_category(category):
        if category not in fits:
            fits[category] = bookable(db, s, category, account["id"])
        return fits[category]

    suggestions = {}
    choices = body.get("assignments", {})
    check(isinstance(choices, dict), "Zuordnungen prüfen.")
    remaining = set(choices)
    issues = []
    uncertain = []
    duplicates = []
    mapping = {k: header[i] for k, i in fields.items()}

    defer = body.get("defer") is True and not repair
    added = updated = skipped = transfers = unassigned = automatic = savings_open = 0
    ignored = []
    optional = {fields[k] for k in fields if k in
                ("main", "sub", "payee", "payer", "memo", "currency", "debit", "credit", "details")}
    used = set()
    destinations = set()
    for i, row in enumerate(table, start + 1):
        check(i <= 50000 + start, "Maximal 50.000 Zeilen.")
        if not any(x is not None and str(x).strip() for x in row):
            continue

        def raw(key):
            return cell(row, fields, key)

        def text(key):
            return str(raw(key)).strip()

        # Totals and notes around the bookings have no date.
        if not is_day(raw("date")) and not isinstance(raw("date"), (int, float)):
            first = next(str(x) for x in row if filled(x))
            has_amount = any(filled(raw(k)) for k in ("amount", "debit", "credit"))
            if SUMMARY.match(first) or (not has_amount and sum(map(filled, row)) <= 2):
                ignored.append(i)
                continue

        try:
            check(
                not any(map(filled, row[len(header):])) and len(row) > max(set(fields.values()) - optional),
                "Spaltenzahl stimmt nicht. Texte mit Trennzeichen in Anführungszeichen setzen.",
            )
            ref = text("id")
            check(not ref.startswith("pair:"), "Ungültige Bankreferenz.")
            check(text("currency").upper() in ("", "EUR", "€"),
                  "Fremdwährung " + text("currency")[:10] + " wird nicht unterstützt.")
            amount = value_of(row, fields)
            check(amount != 0, "Betrag fehlt oder ist 0.")
            check(text("name") or not repair, "Buchungstext fehlt.")
            label = label_of(row, fields)
            check(label, "Buchungstext fehlt.")
            signature = (day(raw("date")), amount, label)
            note = tidy(str(raw("note")))
            details = tidy(str(raw("details")))
            if details.strip() and fold(details) not in fold(note):
                note += ("\n" if note.strip() else "") + details
            for field, title in (("payee", "Empfänger"), ("payer", "Auftraggeber"), ("memo", "Notiz")):
                other = {"payee": amount > 0, "payer": amount < 0}.get(field)  # the own name
                if not other and text(field) and fold(text(field)) not in fold(label + " " + note):
                    note += ("\n" if note else "") + title + ": " + text(field)
            value = dict(
                date=signature[0],
                amount=signature[1],
                name=signature[2],
                account=account["id"],
                bankId=ref,
                importKey=import_key(*signature),
            )
            if not repair:
                reason = known.repeated(ref, signature, value["importKey"])
                if reason == "id":
                    skipped += 1
                    continue
                if reason:
                    duplicates.append(dict(row=i, date=signature[0], amount=amount, name=label,
                                           note=note[:300], reason=reason))
                    if i not in keep:
                        skipped += 1
                        continue
                if ref:
                    known.refs[ref].add(signature[:2])
            if repair:
                matches = ids[ref] if ref else by_data[signature]
                if not matches:
                    skipped += 1
                    continue
                if len(matches) != 1:
                    uncertain.append(i)
                    skipped += 1
                    continue
                old = matches[0]
                check(
                    (old["date"], old["amount"], old["name"]) == signature,
                    "Bank-ID stimmt nicht mit Datum, Betrag und Buchungstext überein.",
                )
                check(old["id"] not in used, "Buchung mehrfach in der Korrekturdatei.")
                used.add(old["id"])
                if old["bankId"].startswith("pair:"):
                    skipped += 1
                    continue
                value = dict(old, learned=False)
                if fill and old["category"]:
                    skipped += 1
                    continue
            if not fill:
                value["note"] = note
            rule = "" if repair or text("main") and text("sub") else ruled(fold(label + " " + note))
            guess = ""
            if learned and not rule and not (text("main") and text("sub")) and str(i) not in choices:
                guess = learned.category(value)
                if guess:
                    learned_rows.append(dict(learned.row(value, guess), id=str(i)))
                if guess and i in decline:
                    guess = ""
                    value["declined"] = True
            candidates = categories.get((norm(text("main")), norm(text("sub"))), [])
            key = str(i)
            if len(candidates) == 1:
                value["category"] = candidates[0]
            elif key in choices:
                check(isinstance(choices[key], str) and choices[key] in active,
                      "Ungültige Zuordnung. Bitte Vorschau neu starten.")
                value["category"] = active[choices[key]]
                remaining.remove(key)
            elif rule:
                value["category"] = rule
                automatic += 1
            elif guess:
                value.update(category=guess, learned=True)
            elif defer or fill:
                category = auto.resolve(db, s, raw("main"), raw("sub"))
                if category:
                    value["category"] = category
                    categories[norm(text("main")), norm(text("sub"))].append(category)
                elif fill:
                    skipped += 1
                    continue
                else:
                    value.update(category="", importMain=text("main")[:2000], importSub=text("sub")[:2000])
                    unassigned += 1
            else:
                check(body.get("preview") is True,
                      "Kategorie fehlt oder ist nicht eindeutig. Bitte einzeln zuordnen.")
                pair = norm(text("main")), norm(text("sub"))
                matches = catalog.get(pair, [])
                if (first and all(pair) and len(matches) <= 1 and not candidates
                        and all(isinstance(raw(k), str) and len(text(k)) <= 2000 for k in ("main","sub"))):
                    old = matches[0] if matches else {}
                    proposal = suggestions.setdefault(pair, dict(
                        row=i, parent=parents.get(pair[0], text("main")),
                        name=old.get("name", text("sub")), id=old.get("id"),
                        rev=old.get("rev"), count=0))
                    proposal["count"] += 1
                issues.append(dict(row=i, main=text("main"), sub=text("sub"),
                                   name=signature[2], date=signature[0],
                                   amount=signature[1], note=value["note"]))
                continue
            if defer and value["category"] and not usable_category(value["category"]):
                value.update(category="", importMain="Sparen", importSub="Sparen")
                unassigned += 1
                savings_open += 1
            saved = put(db, s, "tx", value, allow_unassigned=defer)
            if saved["bankId"].startswith("pair:"):
                transfers += 1
                other = one(db, s, saved["bankId"][5:], "tx")
                destinations.add(one(db, s, other["account"], "accounts")["name"])
            if repair:
                updated += 1
            else:
                added += 1
        except Exception as exc:
            check(
                False,
                f"Zeile {i}: " + getattr(exc, "detail", "Werte und Spalten prüfen."),
            )
    check(not remaining, "Zuordnungen geändert. Bitte Vorschau neu starten.")
    check(added + updated + skipped or issues, "Keine Buchungen gefunden. Spalten und Kopfzeile prüfen.")
    check(not approvals or added + updated or issues, "Keine passenden Buchungen für die Freigabe.")
    return dict(
        learnedRows=learned_rows,
        added=added, unassigned=unassigned,
        updated=updated,
        skipped=skipped,
        created=[], issues=issues, suggestions=list(suggestions.values()),
        mapping=mapping, changes=auto.changes, first=first, unknown=list(auto.unknown.values()),
        ambiguous=uncertain,
        duplicates=duplicates,
        lastImport=known.end,
        ignored=ignored,
        automatic=automatic,
        learned=learned.report() if learned else [],
        savingsOpen=savings_open,
        transfers=transfers,
        destinations=sorted(destinations),
    )
