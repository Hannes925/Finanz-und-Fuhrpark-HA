import os, sys, tempfile, io, time, base64, json
from pathlib import Path
from fastapi.testclient import TestClient
from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
tmp = tempfile.TemporaryDirectory()
os.environ.update(FF_DIR=tmp.name, FF_LOCAL="1")
import main, vault, ledger


def api(action, status=200, **body):
    r = c.post("/api/" + action, json=body)
    assert r.status_code == status, (action, r.status_code, r.text[:130])
    return r.json()


def auth(ans):
    c.headers["authorization"] = "Bearer " + ans["token"]


def get(k):
    return api("list", kinds=[k])[k]


def save(k, **r):
    return api("save", kind=k, value=r)


def checklocked():
    for k in ledger.FIN:
        api("list", 403, kinds=[k])
        api("save", 403, kind=k, value={})
    api("restore", 403)
    api("backup", 403, password="abcdefgh")
    api("import", 403, kind="tx")
    api("transfer", 403, value=dict(account="a", to="b", amount=1, date="2024-02-01"))
    api("match", 403, pairs=[])
    api("bulk", 403, changes=[])


def unlock():
    api("unlock", pin="1234")


with TestClient(main.app, client=("127.0.0.1", 1)) as c:
    r = c.get("/", headers={"X-Ingress-Path": "/api/hassio_ingress/test"})
    assert (
        r.status_code == 200
        and "unsafe-inline" not in r.headers["content-security-policy"]
        and "iframe" not in r.text
        and "<script>" not in r.text
        and "/api/hassio_ingress/test/" in r.text
    )
    assert c.get("/editor").status_code == 404
    api("list", 401, kinds=["cars"])
    auth(api("setup", password="alpha-test", pin="1234", demo=True))
    checklocked()
    api("unlock", 403, pin="9876")
    checklocked()
    vehicles = get("cars")
    p = get("parts")[0]
    v = save(
        "service",
        car=vehicles[2]["id"],
        date="2026-02-01",
        name="Service",
        items=[dict(part=p["id"], qty=1, price=232)],
    )
    after = next(x for x in get("parts") if x["id"] == p["id"])
    assert vehicles[2]["id"] in after["cars"] and after["stock"] == p["stock"] - 1
    api("delete", kind="service", value=v)
    assert next(x for x in get("parts") if x["id"] == p["id"])["stock"] == p["stock"]
    unlock()
    a, b = get("accounts")
    assert len(get("orders")[-1]["items"]) == 20
    api(
        "transfer",
        value=dict(account=a["id"], to=b["id"], amount=2514, date="2025-01-03"),
    )
    pair = [x for x in get("tx") if x["bankId"].startswith("pair:")]
    assert len(pair) == 2 and sum(x["amount"] for x in pair) == 0
    api("delete", kind="tx", value=pair[0])
    assert not any(x["bankId"].startswith("pair:") for x in get("tx"))
    buf = c.post("/api/template", json={"kind": "tx", "format": "xlsx"}).content
    w = load_workbook(io.BytesIO(buf))
    assert w.active.max_column == 7
    w.active.append(["x", "01.01.2017", "Exakt", -52.34, "Mobilität", "Tanken", "test"])
    blob = io.BytesIO()
    w.save(blob)
    api(
        "import",
        kind="tx",
        target=a["id"],
        file=base64.b64encode(blob.getvalue()).decode(),
    )
    assert get("tx")[-1]["amount"] == -5234
    csv = "ID;Datum;Buchungstext;Betrag;Kontostand;Hauptkategorie;Unterkategorie\n" + "".join(
        f"r{i};02.01.2017;Private Ausgabe;-10,20;kaputt;Mobilität;Tanken\n" for i in range(5215)
    )
    t = time.monotonic()
    assert (
        api(
            "import",
            kind="tx",
            target=a["id"],
            file=base64.b64encode(csv.encode()).decode(),
        )["added"]
        == 5215
    )
    print("5215 CSV", round(time.monotonic() - t, 3), "s")
    assert get("accounts")[0] == a
    rec = get("tx")[-1]
    orig = ledger.decode
    calls = []

    def count(s, r):
        calls.append(r["id"])
        return orig(s, r)

    ledger.decode = count
    t = time.monotonic()
    updated = save("tx", **dict(rec, amount=-1610))
    print(
        "single edit ms", round((time.monotonic() - t) * 1000, 3), "decoded", len(calls)
    )
    assert set(calls) == {rec["id"], rec["category"]} and updated["rev"] == rec["rev"] + 1
    ledger.decode = orig
    api("save", 409, kind="tx", value=rec)
    assert b"Private Ausgabe" not in vault.DB.read_bytes()
    target = get("orders")[0]
    api("match", pairs=[dict(tx=rec["id"], target=target["id"])])
    api("bulk", changes=[updated], category=get("categories")[0]["id"])
    codes = dict(vin="TEST0000000000001", engineCode="AB1", gearboxCode="XY2",
                 paintCode="0012", prCodes="1BA, 1ZE\n8T2")
    old = {k:v for k,v in get("cars")[0].items() if k not in codes}
    save("cars", **old)
    updated = next(x for x in get("cars") if x["id"] == old["id"])
    assert all(updated[k] == "" for k in codes)
    save("cars", **(updated | codes))
    assert any(all(c[k] == v for k,v in codes.items()) for c in get("cars"))
    api("save",400,kind="freight",value=dict(name="Demo",shipping=-1))
    save("freight",name="Demo",shipping=590)
    api("save",409,kind="freight",value=dict(name="  DEMO ",shipping=899))
    assert get("freight")[0]["shipping"] == 590
    backup = api("backup", password="backup-test")
    before = {k: get(k) for k in ledger.FIELDS}
    api("lock")
    checklocked()
    api("logout")
    api("list", 401, kinds=["tx"])
    auth(api("login", password="alpha-test"))
    checklocked()
    unlock()
    assert before["tx"] == get("tx")
    api("restore",403,password="alpha-test",backup=backup,backupPassword="bad-test")
    assert before["tx"] == get("tx")
    save("plates",name="TEMP")
    api("restore",password="alpha-test",backup=backup,backupPassword="backup-test")
    api("list",401,kinds=["cars"])
    auth(api("login",password="alpha-test"))
    assert not any(x["name"]=="TEMP" for x in get("plates"))
    vault.DB = Path(tmp.name) / "restored.sqlite"
    vault.init()
    auth(
        api(
            "setup",
            password="test-fresh",
            pin="1234",
            backup=backup,
            backupPassword="backup-test",
        )
    )
    unlock()
    for k, r in before.items():

        def sortedrows(rows):
            return {x["id"]: {a: b for a, b in x.items() if a != "rev"} for x in rows}

        assert sortedrows(get(k)) == sortedrows(r), k
    print("PASS PIN, service, transfers, matching, templates, import, restore")
    # Backups through 3.1.6 had no delivery preferences.
    old_data = {k: v for k, v in before.items() if k != "freight"}
    salt = os.urandom(16)
    old_backup = dict(format="ff31", salt=vault.b64(salt),
        data=vault.b64(vault.seal(vault.derive("backup-test", salt), old_data, "ff31")))
    api("restore",password="test-fresh",backup=old_backup,backupPassword="backup-test")
    auth(api("login",password="test-fresh"))
    assert not get("freight")
    assert sortedrows(get("orders")) == sortedrows(before["orders"])
    print("PASS 3.1.6 backup without shipping preferences")

    # Only use this temporary test database. Simulate an existing mixed installation.
    for action in ("reset-info", "reset-backup", "start-empty"):
        api(action, 403)
    unlock()
    snapshot = {k:get(k) for k in ledger.FIELDS}
    options = dict(password="test-fresh",confirmation="LEER",counts=api("reset-info")["counts"])
    api("start-empty",403,**(options|dict(password="bad-password")))
    api("start-empty",400,**(options|dict(confirmation="")))
    api("start-empty",409,**(options|dict(counts={})))
    with vault.database(True) as db:
        db.execute("CREATE TRIGGER stop_reset BEFORE DELETE ON records BEGIN SELECT RAISE(ABORT,'stop'); END")
    api("start-empty",409,**options)
    with vault.database(True) as db:
        db.execute("DROP TRIGGER stop_reset")
        assert db.execute("SELECT COUNT(*) FROM edges").fetchone()[0] > 0
    assert api("reset-info")["created"] is None
    assert get("tx")==snapshot["tx"]
    api("start-empty",**options)
    api("list",401,kinds=["cars"])
    auth(api("login",password="test-fresh"))
    api("reset-backup",403,password="test-fresh")
    unlock()
    assert not any(api("list",kinds=list(ledger.FIELDS)).values())
    assert api("reset-info")["created"]
    backup=api("reset-backup",password="test-fresh")
    save("accounts",name="Mein Konto",opening=0,start="2026-01-01")
    api("start-empty",409,**(options|dict(counts=api("reset-info")["counts"])))
    assert backup==api("reset-backup",password="test-fresh")
    api("restore",password="test-fresh",backup=backup,backupPassword="test-fresh")
    auth(api("login",password="test-fresh"))
    unlock()
    for k in snapshot:
        assert sortedrows(snapshot[k])==sortedrows(get(k)),k
    print("PASS reset, rollback, protection, empty start and full recovery")
