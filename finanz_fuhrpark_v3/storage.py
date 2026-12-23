"""Encrypted rows. Only ordinal relations, row counts, salt and revision are public."""

import base64
import hashlib
import hmac
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from fastapi import HTTPException

ROOT = Path(os.getenv("FF_DIR", "/data"))
LIMIT = 24 * 1024 * 1024
TABLES = {
    "accounts": None,
    "tx": ("account", "accounts"),
    "cars": None,
    "parts": None,
    "plates": None,
    "orders": None,
    "fuel": ("car", "cars"),
    "service": ("car", "cars"),
    "plans": ("car", "cars"),
    "purchases": ("part", "parts"),
    "extraCosts": ("car", "cars"),
    "platePayments": ("plate", "plates"),
    "links": ("tx", "tx"),
    "matchRules": None,
    "matchAudit": None,
}


def require(ok, message="Ungültige Daten.", status=400):
    if not ok:
        raise HTTPException(status, message)


def encode(x):
    return json.dumps(
        x, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def b64(x):
    return base64.b64encode(x).decode()


def binary(x, size=None):
    require(isinstance(x, str))
    raw = base64.b64decode(x, validate=True)
    require(size is None or len(raw) == size)
    return raw


def validate(d):
    require(
        isinstance(d, dict)
        and d.get("version") == 1
        and isinstance(d.get("categories"), dict)
    )
    require(
        isinstance(d.get("accounts"), list)
        and d["accounts"]
        and isinstance(d.get("tx"), list)
    )
    f = d.get("fleet", {})
    require(isinstance(f, dict))
    for name in TABLES:
        rows = (d if name in ("tx", "accounts") else f).get(name, [])
        require(isinstance(rows, list) and all(isinstance(v, dict) for v in rows))
        ids = [r["id"] for r in rows if "id" in r]
        if name in ("accounts", "tx", "cars", "parts"):
            require(
                len(ids) == len(rows)
                and all(isinstance(i, str) and i for i in ids)
                and len(ids) == len(set(ids)),
                "Fehlende oder doppelte IDs in " + name,
            )
    accounts = {a["id"] for a in d["accounts"]}
    for a in d["accounts"]:
        require(type(a.get("start")) is int and isinstance(a.get("startDate"), str))
    for t in d["tx"]:
        require(
            type(t.get("amount")) is int
            and t.get("account") in accounts
            and isinstance(t.get("date"), str),
            "Ungültige Buchung oder fehlendes Konto.",
        )
    require(len(encode(d)) <= LIMIT, "Datenbestand zu groß.", 413)
    return d


def unpack(blob, key):
    obj = json.loads(blob)
    require(obj["format"] == "meine-finanzen-v1", "Unbekanntes Sicherungsformat.")
    raw = AESGCM(key).decrypt(binary(obj["iv"], 12), binary(obj["cipher"]), None)
    return validate(json.loads(raw)), binary(obj["salt"], 16)


def pack(state, key, salt):
    iv = os.urandom(12)
    cipher = AESGCM(key).encrypt(iv, encode(validate(state)), None)
    return encode(
        dict(format="meine-finanzen-v1", salt=b64(salt), iv=b64(iv), cipher=b64(cipher))
    ).decode()


@contextmanager
def connection():
    ROOT.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(ROOT / "v3.sqlite", timeout=15)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            yield db
    finally:
        db.close()


def initialize():
    with connection() as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS meta(id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL, salt BLOB NOT NULL, manifest BLOB NOT NULL)"
        )
        for name, relation in TABLES.items():
            ref = f" REFERENCES {relation[1]}(pos)" if relation else ""
            db.execute(
                f"CREATE TABLE IF NOT EXISTS {name}(pos INTEGER PRIMARY KEY, parent INTEGER{ref}, payload BLOB NOT NULL)"
            )
            if relation:
                db.execute(
                    f"CREATE INDEX IF NOT EXISTS {name}_parent ON {name}(parent)"
                )


def info(db):
    return db.execute("SELECT revision,salt FROM meta").fetchone() or (0, b"")


def cipher(key, salt):
    return AESGCM(
        HKDF(
            algorithm=hashes.SHA256(), length=32, salt=salt, info=b"ff3/rows/v1"
        ).derive(key)
    )


def seal(box, obj, aad):
    nonce = os.urandom(12)
    return nonce + box.encrypt(nonce, encode(obj), aad)


def read(db, key, header=False):
    revision, salt = info(db)
    require(revision, "Noch kein Datenbestand.", 404)
    box = cipher(key, salt)
    blob = db.execute("SELECT manifest FROM meta").fetchone()[0]
    meta = json.loads(box.decrypt(blob[:12], blob[12:], str(revision).encode()))
    if header:
        return meta
    d = meta["data"]
    for name, count in meta["counts"].items():
        digest = hashlib.sha256()
        rows = []
        for i, parent, blob in db.execute(
            f"SELECT pos,parent,payload FROM {name} ORDER BY pos"
        ):
            require(i == len(rows), "Reihenfolge beschädigt.")
            digest.update(hashlib.sha256(blob).digest())
            rows.append(
                json.loads(box.decrypt(blob[:12], blob[12:], encode([name, i, parent])))
            )
        require(
            len(rows) == count
            and hmac.compare_digest(digest.hexdigest(), meta["hashes"][name]),
            "Unvollständige Datenbank.",
        )
        (d if name in ("accounts", "tx") else d["fleet"])[name] = rows
    return validate(d)


def write(db, d, key, salt, revision, previous):
    validate(d)
    db.execute("BEGIN IMMEDIATE")
    old, old_salt = info(db)
    require(
        old == revision, "Ein anderes Gerät hat gespeichert. Bitte neu öffnen.", 409
    )
    existing = read(db, previous) if old else {}
    reuse = bool(old and old_salt == salt and hmac.compare_digest(previous, key))
    new = old + 1
    box = cipher(key, salt)
    counts, indices, hashes = {}, {}, {}
    head = dict(d)
    if "fleet" in head:
        head["fleet"] = dict(d["fleet"])
    db.execute("PRAGMA defer_foreign_keys=ON")
    for name, relation in TABLES.items():
        rows = (head if name in ("accounts", "tx") else head.get("fleet", {})).pop(
            name, None
        )
        indices[name] = {}
        db.execute(f"DELETE FROM {name} WHERE pos>=?", (len(rows or []),))
        if rows is None:
            continue
        counts[name] = len(rows)
        batch = []
        old_rows = (
            existing if name in ("accounts", "tx") else existing.get("fleet", {})
        ).get(name, [])
        current = (
            {
                i: (parent, blob)
                for i, parent, blob in db.execute(
                    f"SELECT pos,parent,payload FROM {name}"
                )
            }
            if reuse
            else {}
        )
        digest = hashlib.sha256()
        for i, row in enumerate(rows):
            if row.get("id"):
                indices[name][row["id"]] = i
            parent = (
                indices[relation[1]].get(row.get(relation[0])) if relation else None
            )
            if (
                i in current
                and i < len(old_rows)
                and current[i][0] == parent
                and encode(old_rows[i]) == encode(row)
            ):
                blob = current[i][1]
            else:
                blob = seal(box, row, encode([name, i, parent]))
                batch.append((i, parent, blob))
            digest.update(hashlib.sha256(blob).digest())
        hashes[name] = digest.hexdigest()
        db.executemany(
            f"INSERT INTO {name} VALUES(?,?,?) ON CONFLICT(pos) DO UPDATE SET parent=excluded.parent,payload=excluded.payload",
            batch,
        )
    manifest = seal(
        box, dict(data=head, counts=counts, hashes=hashes), str(new).encode()
    )
    db.execute("INSERT OR REPLACE INTO meta VALUES(1,?,?,?)", (new, salt, manifest))
    require(read(db, key) == d, "Kontrolle nach Speicherung fehlgeschlagen.", 500)
    return {"revision": new}
