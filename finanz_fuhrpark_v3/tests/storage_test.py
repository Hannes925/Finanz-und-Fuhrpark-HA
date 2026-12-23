import hashlib
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cryptography.exceptions import InvalidTag
from fastapi import HTTPException

import storage as s

with tempfile.TemporaryDirectory() as folder:
    s.ROOT = Path(folder)
    s.initialize()
    salt = os.urandom(16)
    key = hashlib.pbkdf2_hmac("sha256", b"fixture-pw", salt, 600000, 32)
    rows = [
        dict(
            id=str(n),
            account="a",
            amount=n - 1500,
            date="2024-01-02",
            payee="Sensitive payee",
        )
        for n in range(5215)
    ]
    d = dict(
        version=1,
        accounts=[dict(id="a", start=70918, startDate="2017-01-01", name="Hauptkonto")],
        categories={},
        tx=rows,
        fleet=dict(
            cars=[dict(id="c")],
            fuel=[dict(id=str(n), car="c") for n in range(800)],
            unknown={"preserve": True},
        ),
        demo=False,
    )
    assert s.unpack(s.pack(d, key, salt), key)[0] == d
    with s.connection() as db:
        s.write(db, d, key, salt, 0, None)
    with s.connection() as db:
        assert s.read(db, key) == d
        before = dict(db.execute("SELECT pos,payload FROM tx"))
        rows[3]["amount"] = -17
        s.write(db, d, key, salt, 1, key)
        after = dict(db.execute("SELECT pos,payload FROM tx"))
        assert [x for x in before if before[x] != after[x]] == [3]
    assert b"Sensitive payee" not in (s.ROOT / "v3.sqlite").read_bytes()
    try:
        with s.connection() as db:
            s.write(db, d, key, salt, 1, key)
    except HTTPException as e:
        assert e.status_code == 409
    else:
        raise AssertionError("stale revision accepted")
    new = os.urandom(32)
    with s.connection() as db:
        s.write(db, d, new, os.urandom(16), 2, key)
    with s.connection() as db:
        try:
            s.read(db, key)
        except InvalidTag:
            pass
        else:
            raise AssertionError("old password accepted")
        assert s.read(db, new) == d
        db.execute("UPDATE tx SET payload=? WHERE pos=3", (before[3],))
        try:
            s.read(db, new)
        except InvalidTag:
            pass
        else:
            raise AssertionError("tampered row accepted")
print("OK 5215 bookings, 800 fills, encrypted update, stale write, rekey, tampering")
