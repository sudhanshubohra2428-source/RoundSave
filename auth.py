import hashlib
import os
import secrets
from app import db


def hash_pw(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()


def register(username, password):
    username = username.strip().lower()
    if len(username) < 3 or len(password) < 6:
        return None, "Username min 3 and password min 6 characters"
    conn = db()
    if conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
        return None, "Username already taken"
    salt = os.urandom(16).hex()
    conn.execute(
        "INSERT INTO users (username, pw_hash, salt) VALUES (?,?,?)",
        (username, hash_pw(password, salt), salt),
    )
    conn.commit()
    uid = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()[0]
    return new_session(uid), None


def login(username, password):
    username = username.strip().lower()
    conn = db()
    row = conn.execute(
        "SELECT id, pw_hash, salt FROM users WHERE username = ?", (username,)
    ).fetchone()
    if not row or not secrets.compare_digest(row[1], hash_pw(password, row[2])):
        return None, "Wrong username or password"
    return new_session(row[0]), None


def new_session(uid):
    token = secrets.token_hex(24)
    conn = db()
    conn.execute("INSERT INTO sessions (token, user_id) VALUES (?,?)", (token, uid))
    conn.commit()
    return token


def user_from_token(token):
    if not token:
        return None
    row = db().execute("SELECT user_id FROM sessions WHERE token = ?", (token,)).fetchone()
    return row[0] if row else None
