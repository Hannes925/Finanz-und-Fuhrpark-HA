from pathlib import Path
import tempfile, sys, os, base64, io
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from datetime import datetime

folder = tempfile.TemporaryDirectory()
os.environ.update(FF_LOCAL="1", FF_DIR=folder.name)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main

with TestClient(main.app, client=("127.0.0.1", 1)) as c:

    def send(action, status=200, **body):
        r = c.post("/api/" + action, json=body)
        assert r.status_code == status, (r.status_code, r.text[:300])
        return r.json()

    token = send("setup", password="testpass", pin="1234")["token"]
    c.headers["authorization"] = "Bearer " + token

    def read():
        return send("list", kinds=["parts", "orders"])

    def load(data, preview=False, status=200):
        return send(
            "import",
            status,
            kind="orders",
            file=base64.b64encode(data).decode(),
            preview=preview,
        )

    a, b = [
        send("save", kind="cars", value={"name": name})["id"]
        for name in ("Wagen A", "Wagen B")
    ]
    send(
        "save",
        400,
        kind="fuel",
        value=dict(car=a, date="2026-02-01", litres=22, rate=1.6),
    )
    old = send(
        "save",
        kind="parts",
        value=dict(
            name="Filter",
            cars=[a],
            stock=2,
            oem="OE-001",
            aliases="B20; OE 123",
            minimum=2,
        ),
    )

    def tpl(fmt):
        return c.post("/api/template", json={"kind": "orders", "format": fmt}).content

    w = load_workbook(io.BytesIO(tpl("xlsx")))
    for i in range(20):
        w.active.append(
            [
                "AUTODOC",
                "0001",
                datetime(2026, 1, 1),
                "oe-123" if i % 2 else "OE9",
                "Neu" if i % 2 == 0 else "Filter",
                "Bosch",
                "X" + str(i % 2),
                2,
                "3,40",
                "Wagen B" if i != 19 else "",
                "Gast" if i == 19 else "",
                "4,99",
                1,
            ]
        )
    w.active.append(
        ["Motointegrator", "0001", "01.02.2026", "", "Bremse", "ATE", "007", 1, 22.15]
    )
    out = io.BytesIO()
    w.save(out)
    before = read()
    summary = load(out.getvalue(), True)
    assert read() == before
    listed = summary.pop("orders")
    assert [(o["invoice"], o["positions"], o["used"]) for o in listed] == [("0001", 20, False), ("0001", 1, False)]
    assert summary == dict(added=2, undated=[], created=2, positions=21, foreign=1, skipped=0, grown=[]), (
        summary
    )
    assert dict(load(out.getvalue()), orders=listed) == dict(summary, orders=listed)
    snap = read()
    assert len(snap["parts"]) == 3
    assert snap["parts"][0]["cars"] == [a, b] and snap["parts"][0]["stock"] == 20
    assert snap["parts"][1]["stock"] == 20
    order = snap["orders"][0]
    assert order["discount"] == 100 and order["shipping"] == 499
    assert not order["items"][-1]["part"]
    assert load(out.getvalue())["skipped"] == 2 and read() == snap
    csv = tpl("csv") + "Firma;ABC;01.02.2026;OE-900;Bremse;ATE;007;3;31,85\n".encode()
    assert load(csv)["created"] == 0
    assert read()["parts"][-1]["oem"] == "OE-900"
    snap = read()
    bad = (
        tpl("csv")
        + b"Firma;D;01.01.2026;X2;Teile;M;X2;1;2\nFirma;D;01.01.2026;X3;Andere;M;X3;2;3;FalscherName"
    )
    assert "Zeile 3" in load(bad, status=400)["error"]
    assert read() == snap
    send("delete", kind="orders", value=order)
    assert read()["parts"][0]["stock"] == 2
    print(
        "PASS 20 positions, CSV, XLSX, OEM, aliases, new articles, shipping, stock, vehicles, foreign, idempotent retry, rollback, undo, missing km"
    )

    # Suppliers are not manufacturers. Reject ambiguous lines atomically.
    invalid = tpl("csv") + (
        "Autodoc;A2;01.02.2026;OE-XY;Filter;;123;1;7,50\n"
        "Motointegrator;M2;01.02.2026;;Filter;;123;1;7,50\n"
    ).encode()
    snapshot = read()
    for preview in (True, False):
        error = load(invalid, preview=preview, status=400)["error"]
        assert "Zeile 3" in error and "Hersteller" in error
        assert read() == snapshot
    for supplier, invoice, maker in [("Autodoc", "A2", "MANN"), ("Motointegrator", "M2", "Mann")]:
        result = load(tpl("csv") + (
            f"{supplier};{invoice};01.02.2026;;Filter;{maker};HU987;1;7,50\n"
            f"{supplier};{invoice};01.02.2026;OEM-202;Öl;;123;2;8,20\n"
            f"{supplier};{invoice};01.02.2026;;Freie Position;;123;1;5;;Gast\n"
        ).encode())
        assert result["created"] == (2 if invoice=="A2" else 0)
        assert result["foreign"] == 1
    snapshot = read()
    assert len(snapshot["parts"]) == 5
    assert [p["stock"] for p in snapshot["parts"][-2:]] == [2,4]
    assert not snapshot["parts"][-1]["variants"]
    print("PASS two suppliers, OEM-only, maker + number, foreign line, missing maker rejection and rollback")

    data = "Bezeichnung;Teilenummer;Hersteller;Zubehörnummer\nFilter Test;QX;Werk Test;001/A\n"
    send("import", kind="parts", file=base64.b64encode(data.encode()).decode())
    target = next(x for x in read()["parts"] if x["oem"] == "QX")
    assert target["alternatives"] == [{"maker":"Werk Test","number":"001/A"}]
    result = load(tpl("csv") + b"Demo;M3;01.02.2026;;Filter;Werk Test;001/A;1;7,50\n")
    assert result["created"] == 0
    assert read()["orders"][-1]["items"][0]["part"] == target["id"]
    print("PASS cross-import manufacturer and number")

    before = len(read()["orders"])
    load(tpl("csv") + b"  dEmO  ;M4;01.02.2026;QX;Filter;Werk Test;001/A;1;7,50\n")
    load(tpl("csv") + b"DEMO;M4;01.02.2026;QX;Filter;Werk Test;001/A;1;7,50\n")
    assert len(read()["orders"]) == before + 1
    assert read()["orders"][-1]["name"] == "Demo"
    print("PASS supplier reuse and duplicate detection")

    # An invoice stored without makers, then the same order from a table under another shop name.
    body = dict(name="Autodoc", invoice="90000001", date="2020-03-01", used=True, shipping=0, discount=0, items=[
        dict(name="Lagersatz", maker="", number="55500011", oem="", unit="Stk.", qty=1, price=1000)])
    send("invoice-save", order=body)
    known = read()["parts"][-1]
    assert known["variants"] == "55500011" and known["unit"] == "Stk."
    today = datetime.now().date().isoformat()
    rows = (
        "teile shop;90000001;01.03.2020;;Lagersatz;WERK;55500011;1;10;;;;;Stk\n"
        "teile shop;90000002;02.04.2020;;Lagersatz;WERK;55500011;2;12;;;;;Stk\n"
        f"teile shop;90000003;{today};;Lagersatz;WERK;555 000 11;3;12;;;;;Stück\n"
        "teile shop;90000004;;;Dichtung;WERK;777;1;5;;;;;Stk\n"
        "teile shop;90000005;01.03.2021;;Lagersatz;WERK;55500011;1;12;;;;;Stk\n"
    ).encode()
    count = len(read()["parts"])
    def orders(**more):
        return send("import", kind="orders", oldUsed=True, file=base64.b64encode(tpl("csv") + rows).decode(), **more)
    r = orders(preview=True)
    assert (r["added"], r["skipped"], r["created"], r["undated"]) == (3, 1, 0, ["90000004"]), r
    assert [o["used"] for o in r["orders"]] == [True, False, True]
    r = orders(only=[o["id"] for o in r["orders"][:2]])
    assert r["added"] == 2
    snapshot = read()
    part = next(p for p in snapshot["parts"] if p["id"] == known["id"])
    assert len(snapshot["parts"]) == count and part["stock"] == 3
    assert part["alternatives"] == [{"maker": "WERK", "number": "55500011"}]
    r = orders()
    assert (r["added"], r["skipped"]) == (1, 3)
    # A different order with the same long number years apart stays separate.
    r = load(tpl("csv") + b"Anderer;90000001;01.03.2024;;Lagersatz;WERK;55500011;1;10\n")
    assert r["added"] == 1
    print("PASS order known from an invoice, units, installed parts, missing date, selection")

    # Same amount under another number: shown for a look, never skipped or deleted unasked.
    def store(name, invoice, day, price, **more):
        return send("save", kind="orders", value=dict(
            name=name, invoice=invoice, date=day, items=[dict(name="Welle " + invoice, qty=1, price=price)], **more))
    def table(*rows):
        head = "Lieferant;Bestellnummer;Datum;Bezeichnung;Hersteller;Artikelnummer;Menge;Einzelpreis\n"
        return (head + "\n".join(rows) + "\n").encode()
    first = store("Laden Eins", "RE-1", "2022-05-20", 43210, shipping=990)
    r = load(table(
        "Shop Zwei;70000001;01.05.2022;Welle;WERK;W1;2;216,06",  # goods, 2 cents off
        "Shop Zwei;70000002;01.05.2022;Welle;WERK;W1;1;442,00",  # with shipping
        "Shop Zwei;70000003;01.05.2022;Welle;WERK;W1;1;432,20",  # 10 cents off
        "Shop Zwei;70000004;01.09.2022;Welle;WERK;W1;1;432,10",  # months later
    ), True)
    assert r["added"] == 4 and r["skipped"] == 0
    assert [o["similar"] and o["similar"]["number"] for o in r["orders"]] == ["RE-1", "RE-1", None, None]
    assert r["orders"][0]["similar"]["amount"] == 44200 and r["orders"][0]["similar"]["parts"] == "Welle RE-1"
    # An order the file itself repeats by number is no candidate for its other orders.
    r = load(table("Laden Eins;RE-1;20.05.2022;Welle;WERK;W1;1;432,10",
                   "Laden Eins;RE-2;21.05.2022;Welle;WERK;W1;1;432,10"), True)
    assert (r["added"], r["skipped"], r["orders"][0]["similar"]) == (1, 1, None)

    second = store("Shop Zwei", "70000001", "2022-05-01", 43212)
    store("Shop Zwei", "70000005", "2022-09-01", 43212)
    guesses = lambda r: [(x["number"], x["keep"], x["off"], x["stock"]) for x in r["rows"] if x["guess"] and {x["number"], x["keep"]} & {"RE-1", "70000001"}]
    r = send("order-duplicates")
    assert guesses(r) == [("RE-1", "70000001", True, 0)] and r["deleted"] == 0, r["rows"]
    # The paid one stays. With two payments they are two purchases.
    send("unlock", pin="1234")
    account = send("save", kind="accounts", value=dict(name="Konto", start="2020-01-01"))
    category = send("save", kind="categories", value=dict(parent="Auto", name="Teile"))
    def pay(o, amount):
        t = send("save", kind="tx", value=dict(account=account["id"], date=o["date"], name="Zahlung", amount=-amount, category=category["id"]))
        return send("save", kind="matches", value=dict(tx=t["id"], target=o["id"]))
    pay(first, 44200)
    assert guesses(send("order-duplicates")) == [("70000001", "RE-1", True, 0)]
    link = pay(second, 43212)
    assert not guesses(send("order-duplicates"))
    send("delete", kind="matches", value=link)
    assert send("order-duplicates", only=[second["id"]])["deleted"] == 1
    # The deleted number is remembered, so the next import passes over it.
    assert next(o for o in read()["orders"] if o["id"] == first["id"])["reference"] == "70000001"
    r = load(table("Shop Zwei;70000001;01.05.2022;Welle;WERK;W1;2;216,06"), True)
    assert (r["added"], r["skipped"]) == (0, 1)
    print("PASS same amount is offered for a look")
