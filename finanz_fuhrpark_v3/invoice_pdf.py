"""Read orders from PDF invoices and order confirmations of parts dealers.

Known: Autodoc, and Motointegrator with invoice and confirmation. Other
invoices are searched for lines where quantity times price is the total.
"""

import io, re
from vault import check
from values import cents, day, decimal

SHOPS = {  # Found in web and mail addresses. The letterhead names the company behind it.
    "motointegrator": "Motointegrator", "auto-doc": "Autodoc", "autodoc": "Autodoc", "pkwteile": "Autodoc",
    "kfzteile24": "kfzteile24", "atp-autoteile": "ATP Autoteile", "autoteile-markt": "Autoteile-Markt",
}
# Brands that are not written in capitals everywhere, or follow other capitals.
BRANDS = """febi bilstein|lemförder|mann-filter|mann filter|hans pries|quick brake|autofren seinsa|meyle|bosch|sachs|
elring|corteco|skf|ina|fag|luk|ate|trw|hella|philips|osram|valeo|denso|ngk|beru|pierburg|delphi|hepu|stabilus|webasto|
motorad|tedgum|reinhoch|bilstein|topran|swag|ridex|stark|mahle|knecht|continental|contitech|gates|dayco|brembo|textar|
zimmermann|ferodo|jurid|pagid|moog|monroe|kyb|nissens|behr|wahler|vaico|vemo|victor reinz|reinz|ajusa|glyco|kolbenschmidt|
liqui moly|castrol|mobil|shell|motul|bpart|triscan|metzger|jp group|dr\\.motor|vierol|varta|walker|bosal|spidan|gkn|löbro""".replace("\n", "")
BRAND = re.compile(rf"(?<!\w)(?:{BRANDS})(?!\w)", re.I)
MONEY = r"-?\d{1,3}(?:[. ]\d{3})*,\d{2,4}|-?\d+[.,]\d{2,4}"
AMOUNT = re.compile(rf"(?<![\d.,])({MONEY})\s*(?:€|EUR)?(?![\d.,%])")


def alnum(x):
    return re.sub(r"[\W_]+", "", x).casefold()


def euro(x):
    """Amounts always have decimals here, so "22.81" is not a thousand."""
    return decimal(x.replace(" ", ""), "decimal")


def rounded(x):
    return int((x * 100).to_integral_value("ROUND_HALF_UP"))


def split_name(text, article):
    """"Ölfilter MANN-FILTER HU 719/7 x" -> name, maker and the maker's number."""
    text = re.sub(r"\s*/\s+", "/", " ".join(text.split()))
    article = " ".join(article.split())
    tokens = text.split(" ")
    wanted = alnum(article)
    # The dealer puts a short code in front: LMI29742 is "LEMFÖRDER 29742 01".
    best = None
    for a in range(len(tokens)):
        for b in range(a + 1, min(len(tokens), a + 6) + 1):
            found = alnum(" ".join(tokens[a:b]))
            exact = found == wanted
            if not exact and (len(found) < 4 or not re.search(r"\d", found)):
                continue
            if exact or wanted.endswith(found) and len(wanted) - len(found) <= 4 or (
                    wanted.startswith(found) and len(wanted) - len(found) <= 1):
                if not best or len(found) > best[2]:
                    best = a, b, len(found)
    number, rest, head = article, "", text
    if best:
        a, b, _ = best
        while b < len(tokens) and re.fullmatch(r"\d{2}", tokens[b]) and alnum(tokens[b - 1]).isdigit():
            b += 1
        number = " ".join(tokens[a:b])
        head, rest = " ".join(tokens[:a]), " ".join(tokens[b:])
    brands = list(BRAND.finditer(head))
    maker = ""
    if brands:
        m = brands[-1]
        maker = m[0]
        head, rest = head[:m.start()], head[m.end():] + " " + rest
    elif best:
        # Otherwise the capitals right before the number.
        m = re.search(r"((?:[A-ZÄÖÜ][A-ZÄÖÜ&.-]+ ?)+)$", head)
        if m and m.start():
            maker, head = m[1].strip(), head[:m.start()]
    if not best and maker:
        code = re.match(r"([A-Z]{2,4})[ -]?(?=.*\d)", article)
        if code and alnum(maker).startswith(code[1].casefold()):
            number = article[code.end():]
    rest = " ".join(w for w in rest.split() if re.search(r"\w", w) and not re.fullmatch(r"\(\w*\)?", w))
    name = " ".join((head.strip(" ,-") + " " + rest).split())
    return dict(name=name or text, maker=maker.strip(), number=number)


def item(text, article, qty, price):
    return dict(split_name(text, article), article=article, qty=qty, price=price)


def after(text, *labels):
    for label in labels:
        m = re.search(rf"{label}\s*:?[ \t]*(\S+)", text, re.I)
        if m and re.search(r"\d", m[1]):
            return m[1].strip(",;")
    return ""


def date_of(text, *labels):
    for label in labels:
        m = re.search(rf"{label}\s*:?\s*(\d{{1,2}}\.\d{{1,2}}\.\d{{4}}|\d{{4}}-\d\d-\d\d)", text, re.I)
        if m:
            return day(m[1])
    return ""


def total_of(text, *labels):
    for label in labels:
        m = re.search(rf"{label}[^\n\d-]*({MONEY})", text, re.I)
        if m:
            return rounded(euro(m[1]))
    return 0


def join(a, b):
    """Wrapped cells. "CR-" + "Einspritzanlage" is one word."""
    return a + b if re.search(r"[^\W\d]-$", a) and b[:1].isalpha() else (a + " " + b).strip()


def motointegrator_invoice(text):
    row = re.compile(rf"\s*(\d+)\s{{2,}}(\S.*?)\s{{2,}}(?:(\d{{6,10}})\s+)?(\S.*?)\s{{2,}}(?:\d+\.\d+\s+)?(\d+)\s+\d+\s?%\s+({MONEY}).*?({MONEY})\s*$")
    items, shipping, open_ = [], 0, None
    for line in text.split("\n"):
        m = row.match(line)
        if m:
            open_ = dict(article=m[2], text=m[4], qty=int(m[5]), total=euro(m[7]), at=m.start(4))
            items.append(open_)
        elif open_ and line.strip():
            cells = [(c.start(), c[0]) for c in re.finditer(r"\S+(?: \S+)*", line)]
            if re.search(r"Total|MwSt|Seite|€", line) or len(cells) > 2:
                open_ = None
                continue
            for x, c in cells:
                k = "text" if x >= open_["at"] - 3 else "article"
                open_[k] = join(open_[k], c)
    parts = []
    for i in items:
        if re.match(r"versand", i["text"], re.I):
            shipping += rounded(i["total"])
        else:
            parts.append(item(i["text"], i["article"], i["qty"], rounded(i["total"] / i["qty"])))
    return dict(
        kind="Rechnung",
        invoice=after(text, "Ihre Bestellungsnummer") or after(text, "Rechnung"),
        other=after(text, "Rechnung"), date=date_of(text, "Rechnungsdatum"),
        items=parts, shipping=shipping, total=total_of(text, r"Brutto-Gesamt"))


def motointegrator_order(text):
    parts = []
    for page in text.split("\f"):
        block = []
        for line in page.split("\n"):
            if re.search(r"^\s*Produkt\s|Preis inkl\.|^\s*MwSt\.\s*$", line):
                block = []
                continue
            m = re.match(r"\s*Index:\s*(.+?)\s+-\s+\w+(?:\s{2,}|\s*$)", line)
            if not m:
                block.append(line)
                continue
            name, numbers = "", []
            for x in filter(str.strip, block):
                left = re.match(r"\s{0,8}(\S+(?: \S+)*)", x)
                if left and not AMOUNT.fullmatch(left[1].strip()):
                    name = join(name, left[1])
                    x = x[left.end():]
                numbers.append(x)
            block = []
            numbers = "  ".join(numbers)
            money = [euro(a) for a in AMOUNT.findall(numbers)]
            counts = [int(q) for q in re.findall(r"(?<!\S)(\d{1,4})(?!\S)(?!\s*€)", numbers)]
            hit = next(((q, p) for q in counts for p in money for t in money if p * q == t), None)
            if hit and name:
                parts.append(item(name, m[1], hit[0], rounded(hit[1])))
    return dict(
        kind="Bestellbestätigung", invoice=after(text, "Bestellnummer"), other="", date=date_of(text, "Datum"),
        items=parts, shipping=total_of(text, "Versandkosten"), discount=abs(total_of(text, "Rabatt[^\n:]*:")),
        total=total_of(text, r"\n\s*Gesamt:"))


def autodoc(text):
    """Net prices. The parts app and the bank work with gross amounts."""
    row = re.compile(rf"\s*\d+\.\s+(\S.*?)\s{{2,}}(\S.*?)\s{{2,}}(?:\d{{6,10}}\s+)?(?:\d+,\d{{3}}\s+)?(\d+)\s+({MONEY})\s*€\s+({MONEY})\s*€")
    rate = re.search(r"MwSt\.?\s*(\d+)\s*%", text)
    factor = 1 + decimal(rate[1]) / 100 if rate else 1
    parts, last = [], None
    for line in text.split("\n"):
        m = row.match(line)
        if m:
            last = [m[2], m[1], int(m[3]), rounded(euro(m[4]) * factor), m.start(2)]
            parts.append(last)
        elif last and line.strip():
            c = re.match(r"(\s*)(\S+(?: \S+)*)\s*$", line)
            if c and abs(len(c[1]) - last[4]) <= 3:
                last[0] = join(last[0], c[2])
            else:
                last = None
    return dict(
        kind="Rechnung", invoice=after(text, "Auftragsnummer", "Bestellnummer", "Rechnungsnummer"),
        other=after(text, "Rechnungsnummer"), date=date_of(text, "Bestelldatum", "Rechnungsdatum"),
        items=[item(*p[:4]) for p in parts], shipping=0, total=total_of(text, "Gesamtbetrag"))


def unknown(text):
    parts, shipping = [], 0
    for line in text.split("\n"):
        money = list(AMOUNT.finditer(line))
        if len(money) < 2:
            continue
        total = euro(money[-1][1])
        hit = None
        for q in re.finditer(r"(?<![\w.,/-])(\d{1,4})(?:[.,]0+)?(?![\w.,/%-])", line):
            for m in money[:-1]:
                if int(q[1]) and total > 0 and abs(euro(m[1]) * int(q[1]) - total) < decimal("0.02") and q.start() != m.start():
                    hit = hit or (int(q[1]), total / int(q[1]), min(q.start(), m.start()))
        if not hit:
            continue
        cells = re.findall(r"\S+(?: \S+)*", line[:hit[2]])
        name = max(cells, key=lambda c: sum(ch.isalpha() for ch in c), default="")
        if not re.search(r"[^\W\d]{3}", name):
            continue
        if re.match(r"versand|porto|fracht", name, re.I):
            shipping += rounded(total)
            continue
        article = next((c for c in cells if c != name and len(alnum(c)) >= 4 and re.search(r"\d", c)), "")
        parts.append(item(name, article, hit[0], rounded(hit[1])))
    company = re.search(r"\S+(?: \S+)*? ?\b(?:GmbH(?: & Co\. ?KG)?|e\.U\.|AG|KG|OG)(?!\w)", text)
    return dict(
        kind="Beleg", unknown=True, name=company[0][:80] if company else "",
        invoice=after(text, r"Bestell(?:ungs)?-?(?:nummer|nr\.?)", r"Auftrags-?(?:nummer|nr\.?)", r"Rechnungs-?(?:nummer|nr\.?)", r"Rechnung(?: Nr\.?)?"),
        other=after(text, r"Rechnungs-?(?:nummer|nr\.?)"),
        date=date_of(text, "Bestelldatum", "Rechnungsdatum", "Datum", ""),
        items=parts, shipping=shipping or total_of(text, "Versandkosten", "Versand"),
        total=total_of(text, "Gesamtbetrag", "Rechnungsbetrag", "Gesamtsumme", r"Gesamt", "Summe"))


def pages(buf):
    from pypdf import PdfReader
    try:
        reader = PdfReader(io.BytesIO(buf))
        if reader.is_encrypted:
            reader.decrypt("")
        count = len(reader.pages)
    except Exception:
        check(False, "PDF konnte nicht gelesen werden.")
    check(count <= 20, "Das PDF hat mehr als 20 Seiten.")
    try:
        return [p.extract_text(extraction_mode="layout") or "" for p in reader.pages]
    except Exception:
        check(False, "Text im PDF konnte nicht gelesen werden.")


def parse(buf):
    check(buf.startswith(b"%PDF"), "Bitte eine PDF-Datei auswählen.")
    text = "\f".join(pages(buf))
    check(len(alnum(text)) > 50, "Das PDF enthält keinen Text, vermutlich ist es ein Scan. "
          "Bitte die Bestellung von Hand oder über die Vorlage erfassen.")
    low = text.casefold()
    shop = next((n for k, n in SHOPS.items() if k in low), "")
    if shop == "Motointegrator" and "index:" in low:
        found = motointegrator_order(text)
    elif shop == "Motointegrator":
        found = motointegrator_invoice(text)
    elif shop == "Autodoc":
        found = autodoc(text)
    else:
        found = {}
    if not found.get("items"):
        found = unknown(text)
    check(found["items"], "Keine Artikel im PDF erkannt. Bitte die Bestellung von Hand oder über die Vorlage erfassen.")
    check(len(found["items"]) <= 500, "Maximal 500 Positionen pro Bestellung.")
    found["name"] = shop or found.get("name", "")
    found.setdefault("discount", 0)
    goods = sum(i["price"] * i["qty"] for i in found["items"])
    off = found["total"] - goods - found["shipping"] + found["discount"] if found["total"] else 0
    found["exact"] = found["total"] > 0 and off == 0
    # Fees such as "Sicher Bestellen", and cents lost when net prices are rounded.
    if off > 0 and shop == "Autodoc" or 0 < off <= len(found["items"]):
        found.update(shipping=found["shipping"] + off, exact=True)
    elif -len(found["items"]) * 5 <= off < 0:
        found.update(discount=found["discount"] - off, exact=True)
    return found
