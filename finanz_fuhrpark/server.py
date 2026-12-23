"""Home Assistant ingress-only web app. Never store unencrypted finance state."""
import base64
import binascii
import hashlib
import html
import json
import os
import re
import sqlite3
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

APP_DIR = Path(__file__).resolve().parent
TEST = os.environ.get('FINANZ_TEST') == '1'
DATA = Path(os.environ.get('FINANZ_DATA', '/data')) if TEST else Path('/data')
PORT = int(os.environ.get('FINANZ_PORT', '8099')) if TEST else 8099
MAX_BODY = 64 * 1024 * 1024
MAX_PLAIN = 24 * 1024 * 1024
FORMAT = 'meine-finanzen-v1'
CSP = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'none'; frame-ancestors 'self'"

class APIError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


def require(condition, message='Ungültige Anfrage.', status=400):
    if not condition:
        raise APIError(status, message)


def b64(value):
    return base64.b64encode(value).decode('ascii')


def un64(value, size=None):
    require(isinstance(value, str) and len(value) <= MAX_BODY, 'Ungültiges Binärformat.')
    try:
        data = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error):
        raise APIError(400, 'Ungültiges Binärformat.')
    require(size is None or len(data) == size, 'Ungültige Schlüssel- oder Datenlänge.')
    return data


def validate_state(state):
    require(isinstance(state, dict) and state.get('version') == 1 and isinstance(state.get('tx'), list) and isinstance(state.get('accounts'), list) and isinstance(state.get('categories'), dict), 'Ungültiger Datenbestand.')
    require('fleet' not in state or isinstance(state['fleet'], dict), 'Ungültige Fuhrparkdaten.')
    if 'fleet' in state:
        require(all(isinstance(state['fleet'].get(k, []), list) for k in ('cars','fuel','parts','service','plans','purchases','extraCosts','plates','platePayments','links','orders','matchRules','matchAudit')), 'Ungültige Fuhrparkdaten.')
    return state


def packed_obj(packed):
    require(isinstance(packed, str) and len(packed) <= MAX_BODY, 'Ungültige Sicherung.')
    try:
        ob = json.loads(packed)
    except (ValueError, RecursionError):
        raise APIError(400, 'Ungültige Sicherung.')
    require(isinstance(ob, dict) and ob.get('format') == FORMAT, 'Keine gültige Sicherung.')
    un64(ob.get('salt'), 16)
    un64(ob.get('iv'), 12)
    cipher = un64(ob.get('cipher'))
    require(16 <= len(cipher) <= MAX_PLAIN + 16, 'Ungültige Sicherungsgröße.')
    return ob


def decrypt(packed, key):
    ob = packed_obj(packed)
    try:
        plain = AESGCM(key).decrypt(un64(ob['iv'], 12), un64(ob['cipher']), None)
    except InvalidTag:
        raise APIError(403, 'Passwort falsch oder Sicherung beschädigt.')
    try:
        return validate_state(json.loads(plain))
    except (ValueError, UnicodeError, RecursionError):
        raise APIError(400, 'Ungültiger Datenbestand.')


def encrypt(state, key, salt):
    validate_state(state)
    try:
        plain = json.dumps(state, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
    except (ValueError, UnicodeError, RecursionError):
        raise APIError(400, 'Ungültiger Datenbestand.')
    require(len(plain) <= MAX_PLAIN, 'Datenbestand zu groß.', 413)
    iv = os.urandom(12)
    return json.dumps({'format':FORMAT,'salt':b64(salt),'iv':b64(iv),'cipher':b64(AESGCM(key).encrypt(iv,plain,None))}, separators=(',', ':'))


def connect():
    conn = sqlite3.connect(DATA / 'finanz.sqlite3', timeout=15, isolation_level=None)
    conn.execute('PRAGMA busy_timeout=15000')
    conn.execute('PRAGMA synchronous=FULL')
    return conn


def initialize():
    os.umask(0o077)
    DATA.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.execute('PRAGMA journal_mode=DELETE')
        db.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL, packed TEXT NOT NULL, updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
    os.chmod(DATA / 'finanz.sqlite3', 0o600)


def get_state():
    with connect() as db:
        row=db.execute('SELECT revision, packed FROM state WHERE id=1').fetchone()
    return {'revision':row[0], 'packed':row[1]} if row else {'revision':0,'packed':None}


def write_state(request):
    revision = request.get('revision')
    require(type(revision) is int and revision >= 0, 'Ungültige Version.')
    packed = request.get('packed')
    new_key = un64(request.get('key'),32)
    decrypt(packed, new_key) # authenticated and valid backup before any DB mutation
    db = connect()
    try:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT revision,packed FROM state WHERE id=1').fetchone()
        current = row[0] if row else 0
        require(current == revision, 'Auf einem anderen Gerät wurde gespeichert. Bitte neu laden.', 409)
        if row:
            # A matching revision alone is insufficient: require the current decryption key.
            decrypt(row[1], un64(request.get('previousKey'),32))
            db.execute('UPDATE state SET revision=?,packed=?,updated=CURRENT_TIMESTAMP WHERE id=1',(current+1,packed))
        else:
            db.execute('INSERT INTO state(id,revision,packed) VALUES(1,?,?)',(1,packed))
        db.execute('COMMIT')
        return {'revision':current+1}
    except Exception:
        if db.in_transaction: db.execute('ROLLBACK')
        raise
    finally:
        db.close()


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version = 'FinanzFuhrpark/2.3.0'
    def log_message(self, *_):
        # Never log request bodies, ingress tokens, passwords or keys.
        pass

    def reply(self, status, data, mime='application/json; charset=utf-8'):
        if not isinstance(data, bytes): data=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',CSP)
        self.send_header('Connection','close')
        self.end_headers()
        self.wfile.write(data)
        self.close_connection=True

    def allowed(self):
        require(self.client_address[0] == ('127.0.0.1' if TEST else '172.30.32.2'), 'Nur Home-Assistant-Ingress ist erlaubt.', 403)
        require(self.headers.get('Sec-Fetch-Site') != 'cross-site', 'Fremder Ursprung nicht erlaubt.', 403)

    def get_body(self):
        require(self.headers.get('Content-Type','').split(';')[0].strip().lower()=='application/json','Nur JSON erlaubt.',415)
        require(not self.headers.get('Transfer-Encoding'),'Chunked-Transfer nicht unterstützt.')
        try: count=int(self.headers.get('Content-Length',''))
        except ValueError: raise APIError(411,'Content-Length fehlt.')
        require(0<count<=MAX_BODY,'Anfrage zu groß oder leer.',413)
        try: data=json.loads(self.rfile.read(count))
        except (ValueError,UnicodeError,RecursionError): raise APIError(400,'Ungültiges JSON.')
        require(isinstance(data,dict))
        return data

    def dispatch(self, method):
        try:
            self.allowed()
            path=urlsplit(self.path).path
            if method=='GET' and path in ('/','/index.html'):
                base=self.headers.get('X-Ingress-Path','/')
                require(re.fullmatch(r'/(?:[A-Za-z0-9._~-]+/)*[A-Za-z0-9._~-]*',base) and '..' not in base.split('/'),'Ungültiger Ingress-Pfad.')
                base=base.rstrip('/')+'/'
                contents=(APP_DIR/'index.html').read_text(encoding='utf-8').replace('__HA_BASE__',html.escape(base,quote=True),1)
                self.reply(200,contents.encode('utf-8'),'text/html; charset=utf-8');return
            if method=='GET' and path=='/api/state': result=get_state()
            elif method=='GET' and path=='/api/revision':
                with connect() as db:
                    row=db.execute('SELECT revision FROM state WHERE id=1').fetchone()
                result={'revision':row[0] if row else 0}
            elif method=='POST' and path in ('/api/derive','/api/pack','/api/unpack','/api/state'):
                req=self.get_body()
                if path=='/api/derive':
                    password=req.get('password');require(isinstance(password,str) and 0<len(password)<=1024,'Ungültiges Passwort.')
                    result={'key':b64(hashlib.pbkdf2_hmac('sha256',password.encode('utf-8'),un64(req.get('salt'),16),600000,32))}
                elif path=='/api/pack': result={'packed':encrypt(req.get('state'),un64(req.get('key'),32),un64(req.get('salt'),16))}
                elif path=='/api/unpack': result={'state':decrypt(req.get('packed'),un64(req.get('key'),32))}
                else: result=write_state(req)
            else: raise APIError(404,'Nicht gefunden.')
            self.reply(200,result)
        except APIError as exc:
            self.reply(exc.status,{'error':exc.message})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:
            print('Interner Fehler:',type(exc).__name__,file=sys.stderr,flush=True)
            self.reply(500,{'error':'Interner Serverfehler. Bitte App-Protokoll prüfen.'})

    def do_GET(self): self.dispatch('GET')
    def do_POST(self): self.dispatch('POST')


if __name__=='__main__':
    initialize()
    address='127.0.0.1' if TEST else '0.0.0.0'
    print('Finanz und Fuhrpark V2.7.2 – Datenbank bereit; Webserver auf Port',PORT,flush=True)
    ThreadingHTTPServer((address, PORT),Handler).serve_forever()
