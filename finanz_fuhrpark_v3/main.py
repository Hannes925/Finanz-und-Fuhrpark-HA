import hashlib
import html
import os
import re
from pathlib import Path

from cryptography.exceptions import InvalidTag
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import storage as s

HERE = Path(__file__).parent
WEB = HERE / "dist" if (HERE / "dist").is_dir() else HERE / "ui" / "dist"
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
s.initialize()
app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")


@app.middleware("http")
async def ingress(request: Request, call_next):
    peer = "127.0.0.1" if os.getenv("FF_LOCAL") == "1" else "172.30.32.2"
    if (
        request.client.host != peer
        or request.headers.get("sec-fetch-site") == "cross-site"
    ):
        return JSONResponse({"error": "Nur über Home Assistant verfügbar."}, 403)
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdigit() or int(size) > 64 * 1024 * 1024:
            return JSONResponse({"error": "Datei zu groß."}, 413)
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            return JSONResponse({"error": "JSON erwartet."}, 415)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    script = "'unsafe-inline'" if request.url.path == "/editor" else "'self'"
    response.headers["Content-Security-Policy"] = (
        f"default-src 'none'; script-src {script}; style-src 'self' 'unsafe-inline'; frame-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'self'; frame-ancestors 'self'; form-action 'none'"
    )
    return response


@app.exception_handler(HTTPException)
async def error(request, exc):
    return JSONResponse({"error": exc.detail}, exc.status_code)


@app.get("/")
@app.get("/editor")
def index(request: Request):
    base = request.headers.get("X-Ingress-Path", "/")
    s.require(
        re.fullmatch(r"/[A-Za-z0-9._~/-]*", base)
        and "//" not in base
        and ".." not in base.split("/")
    )
    editor = request.url.path == "/editor"
    page = (HERE / "editor.html" if editor else WEB / "index.html").read_text()
    if editor:
        page = page.replace(
            "login();\n</script>", (HERE / "bridge.js").read_text() + "\n</script>"
        ).replace("V2.7.2", "V3 · Werkzeuge")
    return HTMLResponse(
        page.replace("__HA_BASE__", html.escape(base.rstrip("/") + "/"), 1)
    )


@app.get("/api/revision")
def revision():
    with s.connection() as db:
        rev, salt = s.info(db)
        return {"revision": rev, "salt": s.b64(salt)}


@app.post("/api/{action}")
def api(action: str, body: dict):
    try:
        if action == "derive":
            pw = body["password"]
            s.require(
                isinstance(pw, str) and 0 < len(pw) <= 1024,
                "Passwort fehlt oder zu lang.",
            )
            key = hashlib.pbkdf2_hmac(
                "sha256", pw.encode(), s.binary(body["salt"], 16), 600000, 32
            )
            return {"key": s.b64(key)}
        key = s.binary(body["key"], 32)
        if action == "pack":
            return {"packed": s.pack(body["state"], key, s.binary(body["salt"], 16))}
        if action == "unpack":
            return {"state": s.unpack(body["packed"], key)[0]}
        with s.connection() as db:
            if action == "open":
                db.execute("BEGIN")
                return {"revision": s.info(db)[0], "state": s.read(db, key)}
            if action == "commit":
                return s.write(
                    db,
                    body["state"],
                    key,
                    s.binary(body["salt"], 16),
                    body["revision"],
                    key,
                )
            if action == "state":
                d, salt = s.unpack(body["packed"], key)
                previous = (
                    s.binary(body["previousKey"], 32) if body["revision"] else None
                )
                return s.write(db, d, key, salt, body["revision"], previous)
        raise HTTPException(404, "Unbekannte Aktion.")
    except InvalidTag:
        raise HTTPException(403, "Passwort falsch oder Daten beschädigt.")
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
        raise HTTPException(400, "Ungültige Eingabe oder Sicherung.")
