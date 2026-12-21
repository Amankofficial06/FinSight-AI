"""Local SQLite persistence with expiring, hashed bearer sessions."""
from contextlib import contextmanager
import hashlib
import secrets
import sqlite3
import time
from pathlib import Path
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import get_settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS watchlist(user_id INTEGER NOT NULL REFERENCES users(id), symbol TEXT NOT NULL, target REAL, direction TEXT NOT NULL DEFAULT 'above', PRIMARY KEY(user_id,symbol));
CREATE TABLE IF NOT EXISTS holdings(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), symbol TEXT NOT NULL, quantity REAL NOT NULL, cost REAL NOT NULL, currency TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), title TEXT NOT NULL, body TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS holdings_owner ON holdings(user_id);
CREATE INDEX IF NOT EXISTS documents_owner ON documents(user_id);
"""

@contextmanager
def db():
    path=Path(get_settings().database_path)
    path.parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(path,timeout=10)
    conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def password_hash(password, salt=None):
    salt=salt or secrets.token_hex(16)
    digest=hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),600_000).hex()
    return salt+":"+digest


def check_password(password, stored):
    return secrets.compare_digest(password_hash(password,stored.split(":")[0]),stored)


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def new_session(conn, user_id):
    token=secrets.token_urlsafe(32)
    conn.execute("DELETE FROM sessions WHERE expires<=?",(time.time(),))
    conn.execute("INSERT INTO sessions VALUES(?,?,?)",(token_hash(token),user_id,time.time()+86400*7))
    return token


bearer=HTTPBearer(auto_error=False)

def current_user(auth:HTTPAuthorizationCredentials|None=Depends(bearer)):
    if not auth:
        raise HTTPException(401,"Sign in to access your workspace")
    with db() as conn:
        row=conn.execute("SELECT users.id,username FROM sessions JOIN users ON users.id=sessions.user_id WHERE token=? AND expires>?",
                         (token_hash(auth.credentials),time.time())).fetchone()
    if not row:
        raise HTTPException(401,"Session expired or invalid")
    return dict(row)
