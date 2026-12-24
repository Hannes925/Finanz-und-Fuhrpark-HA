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


from openpyxl import Workbook


def bank(data, status=200, **kw):
    if isinstance(data, list):
        w = Workbook()
        for row in data:
            w.active.append(row)
        f = io.BytesIO()
        w.save(f)
        data = f.getvalue()
    else:
        data = data.encode()
    return api(
        "import",
        status,
        kind="tx",
        target=giro["id"],
        file=base64.b64encode(data).decode(),
        **kw,
    )


with TestClient(main.app, client=("127.0.0.1", 1)) as c:
    auth(api("setup", password="demo-bank", pin="1234"))
    api("unlock", pin="1234")
    giro = get("accounts")[0]
    savings = save("accounts", name="Sparkonto A", start="2017-01-01")
    save("accounts", name="Sparkonto B", start="2017-01-01")
    header = [
        "Betrag",
        "Verwendungszweck",
        "Datum",
        "Unterkategorie",
        "ID",
        "Buchungstext",
        "Hauptkategorie",
    ]
    note = "  Sparen; Mobilität / Tanken, 000123\n  Zweite  Zeile  "
    a = [-51.2, note, "24.12.2026", "Tanken", "001", "Banktext", "Mobilität"]
    b = [-5, " abc ", "24.12.2026", "Tanken", "002", "Banktext", "Betrieb"]
    z = [-100, note, "22.12.2026", "sparen", "003", "Umbuchung", "Sparen"]
    assert "Sparkonto" in bank([header, a, b, z], 400)["error"]
    assert not get("categories") and not get("tx")
    giro = save("accounts", **dict(giro, savings=savings["id"]))
    preview = bank([header, a, b, z], preview=True)
    assert (
        preview["added"] == 3
        and preview["transfers"] == 1
        and len(preview["created"]) == 6
    )
    assert not get("categories") and not get("tx")
    assert bank([header, a, b, z]) == preview
    assert bank([header, a, b, z])["skipped"] == 3
    tx = get("tx")
    assert len(tx) == 4 and tx[0]["category"] != tx[1]["category"]
    assert tx[0]["note"] == note and tx[1]["note"] == " abc "
    assert all(t["note"] == note for t in tx[2:])
    assert tx[3]["account"] == savings["id"] and tx[3]["amount"] == 10000
    assert tx[2]["bankId"] == "pair:" + tx[3]["id"]
    opposite = [100, note, "22.12.2026", "sparen", "opposite", "Umbuchung", "Sparen"]
    giro, original = savings, giro
    assert bank([header, opposite])["paired"] == [2]
    giro = original
    err = bank(
        [
            header,
            [-8, "x", "24.12.2026", "Tanken", "004", "A", "Mobilität"],
            [-2, "Z", "24.12.2026", "Neu", "005", "Y", "Mobilität"],
        ],
        400,
    )
    assert "Zeile 3" in err["error"] and get("tx") == tx
    assert (
        "nicht eindeutig"
        in bank([header, [-8, "A", "23.12.2026", "Tanken", "006", "A", ""]], 400)[
            "error"
        ]
    )
    assert (
        "Doppelte" in bank([header + ["Hauptkategorie"], a + ["Essen"]], 400)["error"]
    )
    a[1] = "  0000 / Korrektur  "
    a[6] = "Betrieb"
    assert bank([header, a, b, z], repair=True)["updated"] == 2
    tx = get("tx")
    assert (
        tx[0]["note"] == a[1]
        and tx[0]["category"] == tx[1]["category"]
        and len(tx) == 4
    )
    csv = 'Datum;Buchungstext;Hauptkategorie;Unterkategorie;Betrag;Verwendungszweck\n01.01.2026;A;Mobilität;Tanken;-1,55;"  Test;A\nB  "'
    bank(csv)
    assert get("tx")[-1]["note"] == "  Test;A\nB  "
    assert bank(csv, repair=True)["updated"] == 1
    bank(csv)
    assert bank(csv, repair=True)["ambiguous"] == [2]
    bank(csv + ";Zusatz", 400)
    cat = tx[-1]["category"]
    r = save(
        "tx",
        category=cat,
        date="2026-01-02",
        name="Zurück",
        amount=1300,
        account=giro["id"],
        note=note,
    )
    assert get("tx")[-1]["amount"] == -1300
    api("delete", kind="tx", value=r)
    assert len(get("tx")) == 6
    print(
        "PASS Excel, CSV, exact notes, category locks, repair, duplicate protection, savings and rollback"
    )
