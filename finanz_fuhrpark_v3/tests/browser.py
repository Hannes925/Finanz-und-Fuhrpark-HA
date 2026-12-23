"""Run after the UI build. V2_DIR may point to a local 2.7.2 checkout."""

import contextlib
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.getenv("V2_DIR", str(ROOT.parent / "finanz_fuhrpark")))
import server as v2

url = "http://127.0.0.1:18635/"


@contextlib.contextmanager
def serve(folder):
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "main:app",
            "--no-proxy-headers",
            "--no-access-log",
            "--port",
            "18635",
        ],
        cwd=ROOT,
        env={**os.environ, "FF_DIR": folder, "FF_LOCAL": "1"},
    )
    try:
        for _ in range(80):
            try:
                with urllib.request.urlopen(
                    urllib.request.Request(
                        url, headers={"X-Ingress-Path": "/api/hassio_ingress/test_3"}
                    )
                ) as res:
                    assert b'base href="/api/hassio_ingress/test_3/"' in res.read()
                break
            except OSError:
                time.sleep(0.1)
        yield
    finally:
        proc.terminate()
        proc.wait()


with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
        args=["--no-sandbox"],
    )
    p = b.new_page(viewport={"width": 390, "height": 844})
    p.set_default_timeout(12000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))

    def click(t):
        p.get_by_text(t, exact=True).first.click()

    def pin(value):
        p.fill(".overlay input", value)
        click("Entsperren")

    with serve(folder):
        p.goto(url)
        f = p.frames[1]
        demo = f.evaluate("makeDemo()")
        demo["financePin"] = f.evaluate("pinRecord('1234','1234')")
        salt = os.urandom(16)
        key = hashlib.pbkdf2_hmac("sha256", b"test-password", salt, 600000, 32)
        packed = v2.encrypt(demo, key, salt)
        p.select_option("select", "restore")
        p.set_input_files(
            "input[type=file]",
            dict(name="V2.json", mimeType="application/json", buffer=packed.encode()),
        )
        p.fill("[type=password]", "wrong")
        click("Kopie übernehmen")
        p.wait_for_selector(".error")
        assert json.load(urllib.request.urlopen(url + "api/revision"))["revision"] == 0
        p.fill("[type=password]", "test-password")
        click("Kopie übernehmen")
        p.wait_for_selector(".hero")
        state = f.evaluate("data")
        for k in ("accounts", "tx", "financePin", "categories"):
            assert state[k] == demo[k], k
        for k in ("links", "orders", "platePayments", "purchases", "fuel", "service"):
            assert state["fleet"][k] == demo["fleet"][k], k
        for idx in [1, 2, 3, 4, 5, 0]:
            p.locator(".tabs button").nth(idx).click()
            assert p.locator(".list").first.inner_text()
            if idx == 4:
                p.locator(".list .row").first.click()
                assert "20 Positionen" in p.locator(".sheet").inner_text()
                click("Schließen")
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        p.locator(".grid .primary").first.click()
        p.locator(".sheet [type=number]").nth(1).fill("35")
        p.locator(".sheet [type=number]").nth(2).fill("1.55")
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        p.locator(".grid .primary").last.click()
        f.click("#cancel")
        click("Zurück zu V3")
        click("Finanzen")
        pin("4321")
        p.wait_for_selector(".error")
        assert not p.locator('input[placeholder^="Buchungstext"]').count()
        pin("1234")
        click("Buchung")
        p.get_by_label("Buchungstext", exact=True).fill("Native Test")
        p.get_by_label("Betrag (€)", exact=False).last.fill("-10,30")
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        click("Umbuchung")
        p.get_by_label("Zielkonto").select_option(index=1)
        p.get_by_label("Betrag (€)", exact=False).last.fill("50,00")
        click("Speichern")
        p.locator(".sheet").wait_for(state="detached")
        click("Verwaltung")
        with p.expect_download() as download:
            click("Verschlüsselte Sicherung herunterladen")
        result = v2.decrypt(Path(download.value.path()).read_text(), key)
        assert (
            len(result["tx"]) == len(demo["tx"]) + 3
            and sum(x["amount"] for x in result["tx"][-3:]) == -1030
        )
        assert len(result["fleet"]["fuel"]) == len(demo["fleet"]["fuel"]) + 1
        click("Import")
        f.wait_for_selector("#importFile")
        click("Zurück zu V3")
        click("Finanzen")
        p.wait_for_selector(".overlay input")
        p.goto("about:blank")
    with serve(folder):
        p.goto(url)
        p.fill("[type=password]", "test-password")
        click("Entsperren")
        p.wait_for_selector(".hero")
        assert p.frames[1].evaluate("data") == result
        click("Finanzen")
        pin("1234")
        p.fill('input[placeholder^="Buchungstext"]', "Native Test")
        assert "10,30" in p.locator(".list").inner_text()
        assert not errors, errors
        print(
            "PASS migration, wrong password, matching, mobile layout, forms, PIN, V2 restore, restart"
        )
    b.close()
