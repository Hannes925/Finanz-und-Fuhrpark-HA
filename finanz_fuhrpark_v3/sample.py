from ledger import put
from datetime import date, timedelta


def seed(db, s):
    def add(k, **v):
        return put(db, s, k, v)["id"]

    def ago(n):
        return (date.today() - timedelta(days=n)).isoformat()

    a = add("accounts", name="Giro · Demo", start=ago(400), opening=45000)
    add("accounts", name="Rücklage · Demo", start=ago(400), opening=300000)
    gas = add("categories", name="Tanken", parent="Mobilität")
    ins = add("categories", name="Versicherung Auto", parent="Mobilität")
    parts = add("categories", name="Ersatzteile", parent="Mobilität")
    plate = add("plates", name="TEST 31")
    cars = [
        add(
            "cars",
            name=name,
            plate=plate if i < 2 else "",
            year=2011 + i,
            km=90000 + i * 5000,
            picker=ago(-90)[:7],
            bought=ago(300),
            price=700000,
            fuel=i < 2,
            insurance=i < 2,
        )
        for i, name in enumerate(
            ["Mazda 3 · Demo", "Seat Leon · Demo", "Opel Corsa · Familie"]
        )
    ]
    ids = [
        add(
            "parts",
            name=name,
            oem="DEMO-" + str(i),
            aliases="ALT-" + str(i),
            alternatives=[
                dict(maker="Nordteile", number=f"N{i}"),
                dict(maker="Filterwerk", number=f"F{i}"),
            ],
            cars=[cars[i % 3]],
            stock=3,
            minimum=5 if i == 0 else 0,
            unit="l" if i == 5 else "Stk.",
            price=850 + i * 100,
        )
        for i, name in enumerate(
            [
                "Ölfilter",
                "Luftfilter",
                "Innenraumfilter",
                "Dieselfilter",
                "Ölablassschraube",
                "Motoröl",
                "Bremsscheibe",
                "Koppelstange",
                "Schraube M8",
                "Wischerblatt",
            ]
        )
    ]
    for i, name in enumerate(["AUTODOC", "Motointegrator"]):
        items = [
            dict(
                name="Mitbestellung" if j % 5 == 4 else "",
                friend="Gast" if j % 5 == 4 else "",
                car="" if j % 5 == 4 else cars[j % 3],
                part="" if j % 5 == 4 else ids[j % 10],
                qty=1 + j % 2,
                price=630 + j * 63 + i * 90,
                maker="Nordteile" if i else "Filterwerk",
                number="ART-" + str(j),
            )
            for j in range(20)
        ]
        add(
            "orders",
            name=name,
            date=ago(60 + i * 20),
            invoice="TEST-3" + str(i),
            items=items,
            shipping=550,
        )
        add(
            "tx",
            account=a,
            date=ago(59 + i * 20),
            amount=-550 - sum(t["qty"] * t["price"] for t in items),
            category=parts,
            name=name,
        )
    for i, c in enumerate(cars):
        add(
            "service",
            name="Ölwechsel",
            type="Wartung",
            car=c,
            date=ago(14),
            km=90000 + i * 5000,
            items=[dict(part=ids[0], qty=1, price=850)],
            cost=2500,
            nextKm=105000 + i * 5000,
        )
        if i < 2:
            for j in range(12):
                add(
                    "fuel",
                    car=c,
                    date=ago(120 - j * 10),
                    km=83000 + i * 5000 + j * 600,
                    rate=1.6,
                    litres=40 + i + j,
                    full=j % 5 != 1,
                )
                add(
                    "tx",
                    account=a,
                    date=ago(118 - j * 10),
                    amount=-160 * (40 + i + j),
                    name="Tankstelle Demo",
                    category=gas,
                )
    income = add("categories", name="Gehalt", parent="Einkommen")
    add("categories", name="Zinsen", parent="Bank")
    add("tx", category=income, name="Gehalt · Demo", date=ago(15), amount=225000, account=a)
    add(
        "tx",
        name="Versicherung TEST 31",
        date=ago(8),
        amount=-10900,
        category=ins,
        account=a,
    )
