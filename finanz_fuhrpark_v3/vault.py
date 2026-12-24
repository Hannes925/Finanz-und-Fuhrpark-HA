"""Per-session keys. The finance key is released only after PIN verification."""

import base64, json, os, re, secrets, sqlite3, time, threading
from contextlib import contextmanager
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
from hashlib import pbkdf2_hmac
from fastapi import HTTPException

ROOT = Path(os.environ.get("FF_DIR", "/data"))
ROOT.mkdir(parents=True, exist_ok=True)
DB = ROOT / "fuhrpark31.sqlite"
lock = threading.RLock()
sessions = {}
fails = {"login": [], "pin": []}
TTL = 300


def check(ok, reason="Eingabe prüfen.", code=400):
    if not ok:
        raise HTTPException(code, reason)


def raw(obj):
    return json.dumps(
        obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode()


def b64(buf):
    return base64.b64encode(buf).decode()


def un64(s):
    return base64.b64decode(s, validate=True)


def derive(pw, salt):
    check(isinstance(pw, str) and 1 <= len(pw) <= 512, "Passwort prüfen.")
    return pbkdf2_hmac("sha256", pw.encode(), salt, 600000, 32)


def seal(key, data, label):
    nonce = os.urandom(12)
    return nonce + AESGCM(key).encrypt(nonce, raw(data), label.encode())


def unpack(key, blob, label):
    return json.loads(AESGCM(key).decrypt(blob[:12], blob[12:], label.encode()))


@contextmanager
def database(write=False):
    db = sqlite3.connect(DB, timeout=12)
    db.row_factory = sqlite3.Row
    try:
        with db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
    finally:
        db.close()


def init():
    with database(True) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS vault(id INTEGER PRIMARY KEY CHECK(id=1),salt BLOB, garage BLOB, finance BLOB)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY,kind TEXT NOT NULL,rev INTEGER NOT NULL,payload BLOB NOT NULL)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS reset_backup(id INTEGER PRIMARY KEY CHECK(id=1), created INTEGER NOT NULL, payload BLOB NOT NULL)"
        )
        db.execute("CREATE INDEX IF NOT EXISTS kind_index ON records(kind)")
        db.execute(
            "CREATE TABLE IF NOT EXISTS edges(src TEXT REFERENCES records(id) ON DELETE CASCADE,dst TEXT REFERENCES records(id) ON DELETE RESTRICT,PRIMARY KEY(src,dst))"
        )
        db.execute("CREATE INDEX IF NOT EXISTS target_index ON edges(dst)")


def purge():
    now = time.monotonic()
    for token, s in list(sessions.items()):
        if now - s["last"] >= TTL:
            sessions.pop(token, None)


def limit(kind):
    attempts = fails[kind]
    attempts[:] = [t for t in attempts if t > time.monotonic() - 60]
    check(len(attempts) < 6, "Zu viele Versuche. Bitte eine Minute warten.", 429)
    attempts.append(time.monotonic())


def pin_key(garage, pin):
    check(
        isinstance(pin, str) and re.fullmatch("[0-9]{4}", pin),
        "Vierstellige PIN eingeben.",
    )
    return derive(pin, b"ff31-pin:" + garage)


def setup(db, pw, pin):
    check(isinstance(pw, str) and len(pw) >= 8, "Mindestens acht Zeichen eingeben.")
    check(
        not db.execute("SELECT id FROM vault").fetchone(), "Bereits eingerichtet.", 409
    )
    salt, garage, finance = os.urandom(16), os.urandom(32), os.urandom(32)
    db.execute(
        "INSERT INTO vault VALUES(1,?,?,?)",
        (
            salt,
            seal(derive(pw, salt), b64(garage), "garage"),
            seal(pin_key(garage, pin), b64(finance), "finance"),
        ),
    )
    return {"garage": garage, "finance": finance}


def login(db, pw):
    limit("login")
    row = db.execute("SELECT * FROM vault").fetchone()
    check(row, "Zuerst einrichten.")
    garage = un64(unpack(derive(pw, row["salt"]), row["garage"], "garage"))
    fails["login"].clear()
    return {"garage": garage}


def unlock(db, s, pin):
    limit("pin")
    s.pop("finance", None)
    s["finance"] = un64(
        unpack(
            pin_key(s["garage"], pin),
            db.execute("SELECT finance FROM vault").fetchone()[0],
            "finance",
        )
    )
    fails["pin"].clear()


def new_session(keys):
    token = secrets.token_urlsafe(32)
    sessions[token] = {"garage": keys["garage"], "last": time.monotonic()}
    return {"token": token}


def session(token):
    purge()
    check(token in sessions, "Bitte erneut anmelden.", 401)
    s = sessions[token]
    s["last"] = time.monotonic()
    return s
