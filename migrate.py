import sqlite3
from app import db

conn = db()
conn.execute("""CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE, pw_hash TEXT, salt TEXT)""")
conn.execute("""CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY, user_id INTEGER)""")

def add_col(table):
    cols = [r[1] for r in conn.execute("PRAGMA table_info(" + table + ")")]
    if "user_id" not in cols:
        conn.execute("ALTER TABLE " + table + " ADD COLUMN user_id INTEGER DEFAULT 1")

add_col("transactions")
add_col("withdrawals")

conn.execute("CREATE TABLE IF NOT EXISTS goals (user_id INTEGER PRIMARY KEY, name TEXT, target REAL)")
old = conn.execute("SELECT name, target FROM goal WHERE id = 1").fetchone()
if old:
    conn.execute("INSERT OR IGNORE INTO goals (user_id, name, target) VALUES (1, ?, ?)", old)
conn.commit()
print("migration done")
