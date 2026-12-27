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
    assert len(bank([header,a,b,z],preview=True)["issues"])==3
    assert not get("categories") and not get("tx")
    gas = save("categories",parent="Mobilität",name="Tanken")
    company = save("categories",parent="Betrieb",name="Tanken")
    save("categories",parent="Sparen",name="Sparen")
    assert "Sparkonto" in bank([header, a, b, z], 400)["error"]
    assert len(get("categories"))==3 and not get("tx")
    giro = save("accounts", **dict(giro, savings=savings["id"]))
    preview = bank([header, a, b, z], preview=True)
    assert (
        preview["added"] == 3
        and preview["transfers"] == 1
        and len(preview["created"]) == 0
    )
    assert len(get("categories"))==3 and not get("tx")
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
    assert [(d["row"], d["reason"]) for d in bank([header, opposite])["duplicates"]] == [(2, "pair")]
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
    assert bank(csv)["duplicates"][0]["reason"] == "content"
    assert bank(csv, keep=[2])["added"] == 1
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
    inactive=save("categories",parent="Mobilität",name="Alt",approved=False)
    mixed=[header,[-8,note,"24.12.2026","Tanken","004","A","Mobilität"],
           [-2,note,"24.12.2026","Alt","005","Y","Mobilität"],
           [-5,note,"24.12.2026","","006","Z",""]]
    report=bank(mixed,preview=True)
    assert [i["row"] for i in report["issues"]]==[3,4]
    assert report["issues"][0]["note"]==note and len(get("tx"))==6
    bank(mixed,400,assignments={"3":gas["id"]})
    bank(mixed,400,assignments={"3":inactive["id"],"4":gas["id"]})
    assert len(get("tx"))==6
    choices={"3":company["id"],"4":gas["id"]}
    assert bank(mixed,preview=True,assignments=choices)["added"]==3
    assert len(get("tx"))==6
    assert bank(mixed,assignments=choices)["added"]==3
    assert [x["category"] for x in get("tx")[-2:]]==list(choices.values())
    assert len(get("categories"))==4
    print(
        "PASS Excel, CSV, exact notes, category locks, repair, duplicate protection, savings and rollback"
    )
    old_tx = get("tx")
    template = c.post("/api/template",json={"kind":"categories","format":"xlsx"}).content
    w = load_workbook(io.BytesIO(template))
    assert list(w.active.values)[0] == ("Hauptkategorie","Unterkategorie")
    for row in [["Mobilität","Alt"],["Mobilität","Tanken"],["Wohnen","Strom"],
                [" wohnen ","STROM"],["Wohnen",None],["Andere","Strom"]]:
        w.active.append(row)
    buf = io.BytesIO()
    w.save(buf)
    data = dict(kind="categories",file=base64.b64encode(buf.getvalue()).decode())
    report = api("import",preview=True,**data)
    assert report["errors"]==[6] and report["repeated"]==report["active"]==1
    assert len(report["changes"])==3 and len(get("categories"))==4
    api("import",409,selection=report["changes"]+[report["changes"][0]],**data)
    assert len(get("categories"))==4
    api("import",selection=report["changes"],**data)
    assert not api("import",preview=True,**data)["changes"]
    assert len(get("categories"))==6 and get("tx")==old_tx
    row=next(x for x in get("categories") if x["parent"]=="Wohnen")
    args=dict(parent="Wohnen",versions={row["id"]:row["rev"]})
    api("category-group",400,rename="Andere",**args)
    api("category-group",rename="Wohnung",**args)
    assert any(x["parent"]=="Wohnung" and x["id"]==row["id"] for x in get("categories"))
    api("category-group",409,approved=False,**args)
    csv="Unterkategorie;Verwendungszweck;Hauptkategorie\nMiete;123;Wohnung"
    result=api("import",kind="categories",preview=True,file=base64.b64encode(csv.encode()).decode())
    assert result["changes"]==[dict(row=2,parent="Wohnung",name="Miete")]
    print("PASS category catalog, template, selection, deduplication, rollback, rename")
    old_tx = get("tx")
    cats = get("categories")
    children = [c for c in cats if c["parent"]=="Mobilität"]
    edit = dict(original="Mobilität",parent="Mobil",versions={c["id"]:c["rev"] for c in children},
                items=[dict(name="Neu",approved=True)],deleted=[c["id"] for c in children])
    api("category-save",400,**edit)
    assert get("categories")==cats
    edit.update(deleted=[],items=[dict(c,name="Test "+c["name"]) for c in children]+edit["items"])
    api("category-save",**edit)
    api("category-save",409,**edit)
    assert get("tx")==old_tx
    group=[c for c in get("categories") if c["parent"]=="Mobil"]
    assert len(group)==len(children)+1
    api("category-save",original="Mobil",parent="Mobil",versions={c["id"]:c["rev"] for c in group},
        items=[c for c in group if c["name"]!="Neu"],deleted=[c["id"] for c in group if c["name"]=="Neu"])
    assert get("tx")==old_tx and len(get("categories"))==len(cats)
    print("PASS grouped save, deletion protection, revisions and rollback")
    def fresh(name):
        """The first import needs an app without bookings."""
        global giro
        vault.DB = Path(tmp.name) / (name + ".sqlite")
        vault.init()
        auth(api("setup", password="demo-bank", pin="1234"))
        api("unlock", pin="1234")
        giro = get("accounts")[0]
    data=[header,[-8,note,"24.12.2026","Rom","new01","A","Urlaub"],
          [-5,note,"24.12.2026"," ROM ","new02","B","urlaub"],
          [-4,note,"24.12.2026","Wien","new03","C","Urlaub"],
          [-2,note,"24.12.2026","","new04","D",""]]
    original=get("tx"), get("categories")
    report=bank(data,preview=True)
    assert not report["first"] and not report["suggestions"] and len(report["issues"])==4
    assert "Folgeimporte" in bank(data,400,approvals=[dict(parent="Urlaub",name="Rom")])["error"]
    assert original==(get("tx"),get("categories"))
    fresh("first")
    original=get("tx"), get("categories")
    report=bank(data,preview=True)
    assert report["first"]
    proposals=report["suggestions"]
    assert [c["count"] for c in proposals]==[2,1]
    result=bank(data,preview=True,approvals=proposals)
    assert [r["row"] for r in result["issues"]]==[5]
    bank(data,400,approvals=proposals)
    assert original==(get("tx"),get("categories"))
    args=dict(approvals=proposals,assignments={"5":"draft:1"})
    assert bank(data,preview=True,**args)["added"]==4
    assert original==(get("tx"),get("categories"))
    bank(data,**args)
    assert len(get("categories"))==len(original[1])+2
    new=get("tx")[-4:]
    assert new[2]["category"]==new[3]["category"]!=new[0]["category"]==new[1]["category"]
    assert all(t["note"]==note for t in new)
    manual=[header,[-3,note,"24.12.2026","","new05","E",""]]
    bank(manual,400,approvals=[dict(parent="Test",name="Frei")],assignments={"2":"draft:0"})
    fresh("manual")
    bank(manual,approvals=[dict(parent="Test",name="Frei")],assignments={"2":"draft:0"})
    fresh("large")
    print("PASS category proposals, exact notes, atomic import and manual category")
    large="ID;Datum;Buchungstext;Hauptkategorie;Unterkategorie;Betrag;Verwendungszweck\n"+"".join(
        f"cat{i};24.12.2026;Test;Gruppe {i%7};Art {i%11};-1;  Zweck {i}  \n" for i in range(5215))
    suggestions=bank(large,preview=True)["suggestions"]
    assert len(suggestions)==77 and len({c["parent"] for c in suggestions})==7
    assert sum(c["count"] for c in suggestions)==5215
    assert bank(large,preview=True,approvals=suggestions)["added"]==5215
    assert bank(large,approvals=suggestions)["added"]==5215
    assert get("tx")[-1]["note"]=="  Zweck 5214  "
    print("PASS 5215 transactions, 7 groups, 77 subcategories")
    # New and follow-up imports, including files with no category columns.
    plain="ID;Datum;Buchungstext;Betrag;Verwendungszweck\nplain;24.12.2026;Offen;-12;  Test  "
    before=get("tx")
    assert bank(plain,preview=True,defer=True)["unassigned"]==1 and get("tx")==before
    assert bank(plain,defer=True)["added"]==1
    assert bank(plain,defer=True)["skipped"]==1
    t=get("tx")[-1]
    assert not t["category"] and t["note"]=="  Test  " and t["amount"]==-1200
    save("categories",parent="Urlaub",name="Rom")
    save("categories",parent="Offen",name="Anderes")
    more=[header,[-2,note,"24.12.2026","Rom","follow1","A","Urlaub"],
          [-5,note,"24.12.2026","Anderes","follow2","B","Offen"],
          [-4,note,"24.12.2026","","follow3","C","Urlaub"]]
    report=bank(more,defer=True)
    assert report["added"]==3 and report["unassigned"]==1
    new=get("tx")[-3:]
    assert new[0]["category"] and new[1]["category"] and new[1]["category"]!=new[0]["category"]
    assert new[2]["importMain"]=="Urlaub" and not new[2]["category"]
    api("bulk",changes=new[1:],category=new[0]["category"])
    assert all(x["category"]==new[0]["category"] for x in get("tx")[-3:])
    assert get("tx")[-4]==t
    assert bank(more,defer=True)["skipped"]==3
    # Unknown and locked categories are neither created nor released.
    save("categories",parent="Offen",name="Zu",approved=False)
    cats=get("categories")
    r=bank([header,[-1,note,"24.12.2026","Tokio","late1","X","Urlaub"],[-1,note,"24.12.2026","Zu","late2","Y","Offen"]],defer=True)
    assert r["added"]==r["unassigned"]==2 and get("categories")==cats
    assert [u["name"] for u in r["unknown"]]==["Tokio","Zu"]
    assert get("tx")[-2]["importSub"]=="Tokio"
    api("delete",kind="tx",value=get("tx")[-1])
    api("delete",kind="tx",value=get("tx")[-1])
    bank(more,400,repair=True,defer=True)
    assert all(x["category"]==new[0]["category"] for x in get("tx")[-3:])
    print("PASS deferred import, follow-up, category hints, bulk, duplicate and repair protection")
    # Keep this test in the same disposable database and use an empty account.
    giro = save("accounts",name="Leer",start="2017-01-01")
    simple = "ID;Datum;Buchungstext;Betrag\n" + "".join(
        f"open{i};01.01.2018;Noch offen;-1,25\n" for i in range(5215))
    assert bank(simple,defer=True)["unassigned"] == 5215
    follow = bank(simple+"newer;02.01.2018;Folgeimport;-2,00\n",defer=True)
    assert follow["skipped"] == 5215 and follow["unassigned"] == 1
    pending = [x for x in get("tx") if x["account"]==giro["id"]]
    assert len(pending)==5216 and all(not x["category"] for x in pending)
    assert sum(x["amount"] for x in pending)==-652075
    print("PASS 5215 unassigned and overlapping follow-up with correct total")
