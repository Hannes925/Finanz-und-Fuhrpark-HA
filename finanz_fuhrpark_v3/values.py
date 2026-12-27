"""Read amounts, numbers and dates from bank and spreadsheet files."""

from datetime import date, datetime, timedelta
from decimal import Decimal
import re
from openpyxl.utils.datetime import from_excel
from vault import check

GROUPED = re.compile(r"\d{1,3}(?:\.\d{3})+")


def decimal(v, dots="group"):
    """dots: how to read "1.500". group = 1500, decimal = 1.5, ask = reject."""
    if v is None or isinstance(v, bool):
        v = ""
    if isinstance(v, (int, float, Decimal)):
        n = Decimal(str(round(v, 6)))
        check(n.is_finite(), "Zahl prüfen.")
        return n
    t = str(v).strip()
    shown = t[:40]
    t = re.sub(r"[\s'’€]|EUR", "", t, flags=re.I).replace("−", "-").replace("–", "-")
    if not t:
        return Decimal(0)
    if t.endswith(("-", "+")) and t[0] not in "+-":
        t = t[-1] + t[:-1]
    sign, digits = (t[0], t[1:]) if t[0] in "+-" else ("", t)
    if GROUPED.fullmatch(digits):
        check(
            dots != "ask",
            f"„{shown}“ ist nicht eindeutig. Bitte ohne Tausenderpunkt oder mit Komma schreiben.",
        )
        if dots == "group" or digits.count(".") > 1:
            digits = digits.replace(".", "")
    elif re.fullmatch(r"(?:\d{1,3}(?:\.\d{3})+|\d+),\d+", digits):
        digits = digits.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(?:,\d{3})+\.\d+", digits):
        digits = digits.replace(",", "")
    check(re.fullmatch(r"\d+(?:\.\d+)?", digits), f"Zahl „{shown}“ prüfen.")
    return Decimal(sign + digits)


def cents(v):
    n = decimal(v) * 100
    check(n == int(n), f"Betrag „{str(v)[:40]}“ hat mehr als zwei Nachkommastellen.")
    return int(n)


def day(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        v = from_excel(v)
    if isinstance(v, datetime):
        v = v.date()
    if isinstance(v, date):
        return v.isoformat()
    t = str(v or "").strip()
    a = re.fullmatch(r"(\d{1,2})[./](\d{1,2})[./](\d{4}|\d{2})(?:[ T,].*)?", t)
    b = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})(?:[ T].*)?", t)
    try:
        if a:
            d, m, y = map(int, a.groups())
            return date(y + 2000 if y < 100 else y, m, d).isoformat()
        if b:
            return date(*map(int, b.groups())).isoformat()
    except ValueError:
        pass
    check(False, f"Datum „{t[:40]}“ prüfen." if t else "Datum fehlt.")


def plausible(iso):
    return "1950-01-01" <= iso <= (date.today() + timedelta(days=366)).isoformat()
