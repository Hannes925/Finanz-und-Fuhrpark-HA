"""Recognise bookings that belong together and assign them like earlier ones.

Two things identify a booking: the merchant (text without dates and branch
numbers) and numbers that keep coming back, such as an insurance policy or a licence plate.
A number that occurs once, such as an invoice, says nothing and is ignored.
"""

from collections import Counter, defaultdict
from datetime import date
import re
from vault import check
from ledger import fold, is_saving, one, put, rows

NEEDED = 3
# Bought items differ every time, so the merchant says nothing about them.
EXCLUDED = re.compile(r"amazon|amzn|pay\s?pal|\bpp[*.]", re.I)
NOISE = set(
    "pos echtzeit da zg ref um am uhr nr vom bis pk bankcard karte eur sagt danke at "
    "jänner januar februar feber märz april mai juni juli august september oktober november dezember".split()
)
# A text made of these words only does not name a merchant.
GENERIC = set(
    "überweisung ueberweisung lastschrift einzug dauerauftrag gutschrift sepa eingang ausgang abbuchung "
    "zahlung bezahlung kartenzahlung bankomat automat abhebung behebung einzahlung auszahlung online internet "
    "banking auftrag rechnung einkauf pos kauf buchung umbuchung transfer spesen konto von an für und der die das "
    "referenz verwendungszweck zahlungsreferenz belegnr kundennummer rechnungsnummer notiz empfänger auftraggeber "
    "polizze polizzen polizzennummer polizzennr police vertrag vertragsnummer prämie beitrag".split()
)
DATES = re.compile(
    r"\b\d{1,2}[./-]\d{1,2}[./-](?:\d{4}|\d{2})\b|\b\d{4}-\d{2}-\d{2}\b"
    r"|\b(?:0?[1-9]|1[0-2])[./-](?:19|20)\d{2}\b|\b(?:19|20)\d{2}[./-](?:(?:19|20)\d{2}|\d{1,2})\b"
)
MONEY = re.compile(r"\b\d{1,3}(?:\.\d{3})*,\d{2}\b|\b\d+,\d{2}\b")
LABELLED = re.compile(
    r"(?:poli(?:zz|c)en?|vertrags?|kunden|mitglieds?|versicherungs)[\s-]*(?:nummer|nr|no)?[\s.:#-]*"
    r"((?:[a-z]{0,4}[\s/-]?)?\d[\d/.-]*(?: \d[\d/.-]*)*)", re.I)
# Austrian plates: W-12345A, LL-123AB. With a label also spelled with blanks.
PLATE = re.compile(
    r"(?i:\b(?:wechsel|w)?[\s-]?(?:kz|kfz-kz|kennz(?:eichen)?)\b)[\s.:#-]*"
    r"([A-ZÄÖÜ]{1,3}[ -]?(?:[A-Z]{1,2} ?)?\d{1,6}(?: ?[A-Z]{1,3})?)\b"
    r"|(?<![\w/.-])([A-ZÄÖÜ]{1,2}-\d{1,5} ?[A-Z]{1,3})(?![\w-])")
# Card payments carry branch and terminal numbers.
CARD = re.compile(r"\b(?:pos|bankomat\w*|bankcard|karten?\w*|maestro|mastercard|visa|dankt|sagt|k\d{1,2})\b", re.I)
PLAIN = re.compile(r"(?<![\w/.-])[A-Za-z]{0,4}\d[\d/.-]*\d(?![\w])")


def numbers(t):
    """Numbers that name a contract, and others that only may do so."""
    text = MONEY.sub(" | ", DATES.sub(" | ", t["name"] + " \n " + t["note"]))
    found = set()
    for m in PLATE.finditer(text):
        found.add(re.sub(r"[\s-]", "", m[1] or m[2]))
    text = PLATE.sub(" | ", text)
    for m in LABELLED.finditer(text):
        n = re.sub(r"\D", "", m[1])
        if len(n) >= 4:
            found.add(n)
    weak = set()
    if CARD.search(t["name"]):
        return frozenset(found), frozenset()
    for m in PLAIN.finditer(LABELLED.sub(" | ", text)):
        n = re.sub(r"\D", "", m[0])
        if len(n) >= 6 and not is_date(n):
            weak.add(n)
    return frozenset(found), frozenset(weak - found)


def is_date(n):
    try:
        return len(n) == 8 and n[:2] in ("19", "20") and bool(date(int(n[:4]), int(n[4:6]), int(n[6:])))
    except ValueError:
        return False


def words(text):
    parts = [w for w in re.split(r"[\W_]+", text.lower()) if w]
    kept = [
        w for i, w in enumerate(parts)
        if w not in NOISE and len(w) > 1
        and (not re.search(r"\d", w) or (i == 0 and len(w) < 4 and re.search(r"[^\W\d_]", w)))
    ]
    return list(dict.fromkeys(kept))


def merchant(t):
    """Merchant and whether it is specific enough to act on."""
    payee = re.search(r"^(?:Empfänger|Auftraggeber|Zahlungsempf\.?): *(\S.*)$", t["note"], re.M)
    reason = re.search(r"^Zahlungsgrund: *(\S.*)$", t["note"], re.M)
    if reason and not set(words(t["name"])) - GENERIC:
        # A standing order without a name. The reason tells rent from savings.
        payee = [None, (payee[1] if payee else "") + " " + reason[1]]
    kept = words(t["name"] + " " + (payee[1] if payee else ""))
    named = bool(set(kept) - GENERIC)
    if not named:
        # "SEPA LASTSCHRIFT" alone: the details name the merchant.
        details = [w for w in words(t["note"]) if w not in GENERIC][:3]
        named = bool(details)
        kept += details
    sign = "+" if t["amount"] > 0 else "-"
    safe = named and not EXCLUDED.search(t["name"] + " " + t["note"])
    return sign + (" ".join(kept) or fold(t["name"])), safe


class Learned:
    def __init__(self, db, s, transactions, everything=False):
        """everything: include open and automatic entries, for suggestions only."""
        self.categories = {c["id"]: c for c in rows(db, s, "categories")}
        self.entries = defaultdict(list)
        self.used = {}
        for t in transactions:
            if t["bankId"].startswith("pair:"):
                continue
            if everything or t["category"] and not t["learned"]:
                self.entries[merchant(t)[0]].append((numbers(t), t["category"]))
        self.recurring = {}
        self.groups = defaultdict(Counter)
        for key, entries in self.entries.items():
            count = Counter(n for (sure, weak), _ in entries for n in sure | weak)
            # An unlabelled number matters only where the merchant alone is not enough.
            mixed = len({c for _, c in entries if c}) > 1
            self.recurring[key] = {n for n, c in count.items() if c > 1
                                   and (mixed or any(n in sure for (sure, _), _ in entries))}
            for found, category in entries:
                if category:
                    self.groups[self.group(key, found)][category] += 1

    def group(self, key, found):
        return key, frozenset((found[0] | found[1]) & self.recurring.get(key, set()))

    def active(self, id):
        c = self.categories.get(id, {})
        return c if c.get("approved") and c["parent"].strip() and c["name"].strip() else None

    def category(self, t):
        """The category, if all earlier bookings agree and there are enough of them."""
        return self.decide(t)[0]

    def decide(self, t):
        """Category, or an empty one and the reason."""
        key, safe = merchant(t)
        if not safe:
            return "", "excluded"
        group = self.group(key, numbers(t))
        found = self.groups.get(group, {})
        if len(found) > 1:
            return "", "mixed"
        if not found:
            return "", "few"
        id, count = next(iter(found.items()))
        c = self.active(id)
        # Savings would create a counter entry. That needs a decision.
        if not c or is_saving(c):
            return "", "category"
        if count < NEEDED:
            return "", "few"
        item = self.used.setdefault(group, dict(name=self.label(group), category=c["parent"] + " / " + c["name"], count=0))
        item["count"] += 1
        return id, ""

    def label(self, group):
        return " · ".join([group[0][1:], *(n if n[0].isalpha() else f"Nr. {n}" for n in sorted(group[1]))])

    def row(self, t, category):
        """One line of the list the user ticks."""
        group = self.group(merchant(t)[0], numbers(t))
        c = self.categories[category]
        return dict(date=t["date"], name=t["name"], note=t["note"][:200], amount=t["amount"],
                    group=self.label(group) + " → " + c["parent"] + " / " + c["name"])

    def suggest(self, t):
        """Group for similar entries, and the usual category if one prevails."""
        key, _ = merchant(t)
        group = self.group(key, numbers(t))
        result = dict(group=" ".join([key, *sorted(group[1])]))
        found = self.groups.get(group)
        if not found:
            found = Counter(c for _, c in self.entries.get(key, ()) if c)
        if found:
            id, count = found.most_common(1)[0]
            if count * 2 > sum(found.values()) and self.active(id):
                result.update(category=id, count=count)
        return result

    def report(self):
        return sorted(self.used.values(), key=lambda x: -x["count"])


def suggestions(db, s, body):
    account = one(db, s, body["target"], "accounts")
    transactions = rows(db, s, "tx")
    learned = Learned(db, s, transactions, True)
    return {t["id"]: learned.suggest(t) for t in transactions
            if t["account"] == account["id"] and not t["category"] and not t["bankId"].startswith("pair:")}


def assign_open(db, s, body):
    """Assign what is known. `only` holds the ticked ids, the others found stay open."""
    only = body.get("only")
    check(only is None or isinstance(only, list), "Auswahl prüfen.")
    found = []
    account = one(db, s, body["target"], "accounts")
    transactions = rows(db, s, "tx")
    learned = Learned(db, s, transactions)
    updated = 0
    open_ = Counter()
    for t in transactions:
        # A category named by the file but unknown here is left to the user.
        if t["account"] != account["id"] or t["category"] or t["bankId"].startswith("pair:"):
            continue
        if t["importMain"] and t["importSub"]:
            open_["file"] += 1
            continue
        category, reason = learned.decide(t)
        if category:
            found.append(dict(learned.row(t, category), id=t["id"], off=t["declined"]))
            if only is None or t["id"] in only:
                put(db, s, "tx", dict(t, category=category, learned=True, declined=False))
                updated += 1
            elif not t["declined"]:
                put(db, s, "tx", dict(t, declined=True), True)
        else:
            open_[reason] += 1
    return dict(updated=updated, items=learned.report(), open=open_, rows=found)
