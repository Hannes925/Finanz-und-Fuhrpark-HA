import html, os, re, sqlite3, time, asyncio, traceback
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, Header
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from cryptography.exceptions import InvalidTag
import vault as v
import ledger as l
import exchange as x

PUBLIC = Path(__file__).parent / "public"


@asynccontextmanager
async def lifespan(app):
    v.init()

    async def cleanup():
        while True:
            await asyncio.sleep(10)
            if v.lock.acquire(False):
                try:
                    v.purge()
                finally:
                    v.lock.release()

    task = asyncio.create_task(cleanup())
    print("Finanz und Fuhrpark V3.8.0 bereit", flush=True)
    try:
        yield
    finally:
        task.cancel()
        v.sessions.clear()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/assets", StaticFiles(directory=PUBLIC / "assets"), name="assets")


@app.middleware("http")
async def ingress(request: Request, call_next):
    peer = "127.0.0.1" if os.environ.get("FF_LOCAL") == "1" else "172.30.32.2"
    if (
        request.client.host != peer
        or request.headers.get("sec-fetch-site") == "cross-site"
    ):
        return JSONResponse({"error": "Nur Home Assistant."}, 403)
    if request.method == "POST":
        n = request.headers.get("content-length", "")
        if not n.isdigit() or int(n) > 64 * 1024 * 1024:
            return JSONResponse({"error": "Datei zu groß."}, 413)
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            return Response(status_code=415)
    result = await call_next(request)
    result.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'self'; frame-ancestors 'self'; form-action 'none'",
        }
    )
    return result


@app.exception_handler(HTTPException)
async def error(request, exc):
    return JSONResponse({"error": exc.detail}, exc.status_code)


@app.get("/")
def index(request: Request):
    base = request.headers.get("X-Ingress-Path", "/")
    v.check(
        re.fullmatch(r"/[A-Za-z0-9._~/-]*", base)
        and "//" not in base
        and ".." not in base.split("/")
    )
    return HTMLResponse(
        (PUBLIC / "index.html")
        .read_text()
        .replace("__HA_BASE__", html.escape(base.rstrip("/") + "/"), 1)
    )


@app.get("/api/status")
def status():
    with v.database() as db:
        return {"ready": bool(db.execute("SELECT id FROM vault").fetchone())}


@app.post("/api/{action}")
def api(action: str, body: dict, authorization: str = Header(default="")):
    token = authorization.removeprefix("Bearer ")
    k = body.get("kind", "")
    v.check(isinstance(k, str))
    with v.lock:
        try:
            if action in ("login", "setup"):
                with v.database(action == "setup") as db:
                    if action == "login":
                        s = v.login(db, body["password"])
                    else:
                        s = v.setup(db, body["password"], body["pin"])
                        if body.get("backup"):
                            x.restore(db, s, body["backup"], body["backupPassword"])
                        elif body.get("demo"):
                            from sample import seed

                            seed(db, s)
                        else:
                            l.put(
                                db,
                                s,
                                "accounts",
                                dict(name="Girokonto", opening=0, start="2017-01-01"),
                            )
                return v.new_session(s)
            s = v.session(token)
            if action == "logout":
                v.sessions.pop(token, None)
                return {}
            if action == "ping":
                return {}
            if action == "lock":
                s.pop("finance", None)
                return {}
            if action in ("reset-info", "reset-backup", "start-empty"):
                l.key(s, "accounts")
                with v.database(action == "start-empty") as db:
                    previous = db.execute("SELECT created FROM reset_backup").fetchone()
                    counts = dict(db.execute("SELECT kind, COUNT(*) FROM records GROUP BY kind"))
                    if action == "reset-info":
                        return {"created": previous[0] if previous else None, "counts": counts}
                    v.login(db, body["password"])
                    if action == "reset-backup":
                        v.check(previous, "Keine Wechsel-Sicherung vorhanden.")
                        data = db.execute("SELECT payload FROM reset_backup").fetchone()[0]
                        return Response(content=data, media_type="application/json")
                    v.check(body.get("confirmation") == "LEER", "Bitte LEER eingeben.")
                    v.check(counts, "Der Bestand ist bereits leer.")
                    v.check(counts == body.get("counts"), "Bestand geändert. Bitte Ansicht neu öffnen.", 409)
                    v.check(not previous or body.get("replace") is True,
                            "Vorherige Wechsel-Sicherung zuerst prüfen.", 409)
                    # Keep archive and reset in one transaction. Login keys remain unchanged.
                    archive = x.export(db, s, body["password"])
                    db.execute("INSERT OR REPLACE INTO reset_backup VALUES(1,?,?)",
                               (int(time.time()), v.raw(archive)))
                    db.execute("DELETE FROM edges")
                    db.execute("DELETE FROM records")
                v.sessions.clear()
                return {}
            if action == "restore":
                l.key(s, "accounts")
                with v.database(True) as db:
                    v.login(db, body["password"])
                    db.execute("DELETE FROM edges")
                    db.execute("DELETE FROM records")
                    x.restore(db, s, body["backup"], body["backupPassword"])
                v.sessions.clear()
                return {}
            with v.database(
                action
                in (
                    "save",
                    "bulk", "category-group", "category-save",
                    "match",
                    "unassign", "rule", "learn", "pair", "unpair", "insurance", "invoice-save", "order-duplicates", "merge-parts", "link-orders",
                    "delete",
                    "transfer",
                    "import",
                    "password",
                    "pin",
                )
            ) as db:
                if action == "unlock":
                    v.unlock(db, s, body["pin"])
                    return {}
                if action == "list":
                    kinds = body["kinds"]
                    v.check(
                        isinstance(kinds, list)
                        and all(isinstance(t, str) for t in kinds)
                        and len(kinds) <= len(l.FIELDS)
                    )
                    return {t: l.rows(db, s, t) for t in set(kinds)}
                if action == "parts":
                    ids = body["ids"]
                    v.check(isinstance(ids, list) and len(ids) <= 1000)
                    return [l.one(db, s, ident, "parts") for ident in ids]
                if action == "save":
                    value = body["value"]
                    if k == "tx":  # Saved by hand counts as confirmed.
                        value = dict(value, learned=False)
                    return l.put(db, s, k, value)
                if action == "category-save":
                    from category_catalog import save_group
                    l.key(s, "categories")
                    return save_group(db, s, body)
                if action == "category-group":
                    from category_catalog import change_group
                    l.key(s, "categories")
                    return change_group(db, s, body)
                if action == "bulk":
                    l.key(s, "tx")
                    for item in body["changes"]:
                        record = l.one(db, s, item["id"], "tx")
                        v.check(
                            record["rev"] == item["rev"], "Liste wurde geändert.", 409
                        )
                        record.update(category=body["category"], learned=False)
                        l.put(db, s, "tx", record)
                    return {}
                if action == "learn":
                    from learning import assign_open
                    l.key(s, "tx")
                    return x.previewed(db, body.get("preview"), lambda: assign_open(db, s, body))
                if action == "invoice-read":
                    from order_import import read_invoice
                    return read_invoice(db, s, body)
                if action == "order-duplicates":
                    from order_import import duplicate_orders
                    return duplicate_orders(db, s, body)
                if action == "link-orders":
                    from parts import link
                    return link(db, s, body)
                if action == "merge-parts":
                    from parts import merge
                    return merge(db, s, body)
                if action == "invoice-save":
                    from order_import import save_invoice
                    return save_invoice(db, s, body)
                if action == "insurance":
                    from matching import link_insurance
                    l.key(s, "matches")
                    return x.previewed(db, body.get("preview"), lambda: link_insurance(db, s, body))
                if action == "pair":
                    return l.pair(db, s, body)
                if action == "unpair":
                    return l.unpair(db, s, body["value"])
                if action == "suggest":
                    from learning import suggestions
                    l.key(s, "tx")
                    return suggestions(db, s, body)
                if action == "unassign":
                    l.key(s, "tx")
                    return l.unassign(db, s, body["changes"], body.get("note"))
                if action == "rule":
                    l.key(s, "rules")
                    return l.apply_rule(db, s, body["value"])
                if action == "match":
                    l.key(s, "matches")
                    for pair in body["pairs"]:
                        l.put(db, s, "matches", pair)
                    for id in body.get("release", []):
                        l.put(db, s, "tx", dict(l.one(db, s, id, "tx"), released=True), True)
                    return {}
                if action == "transfer":
                    return l.transfer(db, s, body["value"])
                if action == "delete":
                    return l.remove(db, s, k, body["value"])
                if action == "import":
                    return x.load(db, s, k, body)
                if action == "backup":
                    return x.export(db, s, body["password"])
                if action == "template":
                    l.key(s, k)
                    return Response(
                        x.template(k, body["format"]),
                        media_type="application/octet-stream",
                    )
                if action in ("password", "pin"):
                    l.key(s, "accounts")
                    v.login(db, body["password"])
                    if action == "password":
                        v.check(len(body["new"]) >= 8, "Mindestens acht Zeichen.")
                        salt = os.urandom(16)
                        db.execute(
                            "UPDATE vault SET salt=?,garage=?",
                            (
                                salt,
                                v.seal(
                                    v.derive(body["new"], salt),
                                    v.b64(s["garage"]),
                                    "garage",
                                ),
                            ),
                        )
                    else:
                        db.execute(
                            "UPDATE vault SET finance=?",
                            (
                                v.seal(
                                    v.pin_key(s["garage"], body["new"]),
                                    v.b64(s["finance"]),
                                    "finance",
                                ),
                            ),
                        )
                    for t in list(v.sessions):
                        if t != token:
                            del v.sessions[t]
                    return {}
                v.check(False, "Unbekannte Aktion.", 404)
        except InvalidTag:
            raise HTTPException(403, "Passwort, PIN oder Daten ungültig.")
        except sqlite3.IntegrityError:
            raise HTTPException(
                409, "Noch verknüpft. Bitte zuerst die Zuordnung lösen."
            )
        except HTTPException:
            raise
        except Exception as error:
            # Place and type only: the message could contain private values.
            place = traceback.extract_tb(error.__traceback__)[-1]
            print(f"Fehler bei {action}: {type(error).__name__} in "
                  f"{os.path.basename(place.filename)}:{place.lineno}", flush=True)
            raise HTTPException(
                400,
                "Daten konnten nicht verarbeitet werden. Keine Änderung gespeichert.",
            )
