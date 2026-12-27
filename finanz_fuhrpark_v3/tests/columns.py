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
    cols = [f"Sonstiges {i}" for i in range(160)]
    cols[2:6]=["Valuta", "Inhaber", "Info", "Summe"]
    cols[-3:]=["Bereich", "Gruppe", "Referenz"]
    mapping=dict(date=2,name=3,note=4,amount=5,main=157,sub=158,id=159)
    def line(ref,parent,sub):
        x=["-123"]*160
        x[2:6]=["25.12.2026","Karte","  Text; unverändert  ",-9.17]
        x[-3:]=[parent,sub,ref]
        return x
    a,b,c1=line("x","Reise","Zug"),line("y","Reise","Bus"),line("z","","")
    data=[["Bankexport"],cols,a,b,c1]
    r=bank(data,headerRow=2,inspect=True)
    assert r["header"]==cols and len(r["example"])==160
    args=dict(headerRow=2,header=cols,columns=mapping,remember=True,defer=True)
    assert bank(data,preview=True,**args)["unassigned"]==1
    assert not get("categories") and not get("tx") and not get("accounts")[0].get("bankColumns")
    bank(data,400,**dict(args,columns=dict(mapping,note=2)))
    bank(data,400,**dict(args,header=cols[::-1]))
    report=bank(data,**args)
    assert report["added"]==3 and report["unassigned"]==1
    assert len(get("categories"))==2
    tx=get("tx")
    assert tx[0]["category"]!=tx[1]["category"] and not tx[2]["category"]
    assert all(t["amount"]==-917 and t["note"]=="  Text; unverändert  " for t in tx)
    r=bank([cols[::-1],a[::-1]],inspect=True)
    assert r["reused"] and r["fields"]["main"]==2
    assert bank(data,**args)["skipped"]==3
    fixed=[["ID","Datum","Buchungstext","Betrag","Hauptkategorie","Unterkategorie"],
           ["z","25.12.2026","Karte",-9.17,"Reise","Flug"],
           ["x","25.12.2026","Karte",-9.17,"Reise","Flug"]]
    assert bank(fixed,repair=True,fill=True)["updated"]==0 and not get("tx")[2]["category"]
    save("categories",parent="Reise",name="Flug")
    assert bank(fixed,repair=True,fill=True)["updated"]==1
    after=get("tx")
    assert after[:2]==tx[:2] and after[2]["category"] and after[2]["note"]==tx[2]["note"]
    print("PASS 160 columns, header row, profile reorder, full, blank, repair and duplicate protection")
    # Simulate the open entries stored by 3.1.15.
    session=vault.session(c.headers["authorization"].split()[1])
    with vault.database(True) as db:
        for maincat, sub in [("Reise","Zug"),("Auto","Werkstatt"),("Auto","")]:
            ledger.put(db,session,"tx",dict(name="Alt",date="2025-01-01",account=giro["id"],
                       amount=-100,note="  vorher  ",importMain=maincat,importSub=sub),True)
    req=dict(kind="tx",target=giro["id"],recover=True)
    old=get("tx")
    r=api("import",preview=True,**req)
    assert r["updated"]==1 and r["remaining"]==2 and not r["changes"]
    save("categories",parent="Auto",name="Werkstatt")
    r=api("import",preview=True,**req)
    assert r["updated"]==2 and r["remaining"]==1 and get("tx")==old
    assert api("import",**req)==r
    assert api("import",**req)["updated"]==0
    assert len(get("tx"))==len(old) and get("tx")[-3]["category"]==tx[0]["category"]
    print("PASS 3.1.15 recovery, preview and idempotent retry")
