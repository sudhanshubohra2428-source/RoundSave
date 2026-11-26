import sqlite3
import sys
from datetime import datetime

DB = "roundsave.db"


def db():
    conn = sqlite3.connect(DB)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        paid REAL, rounded REAL, saved REAL, created TEXT)"""
    )
    return conn


def round_up(amount, step=100):
    if amount % step == 0:
        return amount, 0
    rounded = (amount // step + 1) * step
    return rounded, rounded - amount


def pay(amount, step=100):
    rounded, saved = round_up(amount, step)
    conn = db()
    conn.execute(
        "INSERT INTO transactions (paid, rounded, saved, created) VALUES (?,?,?,?)",
        (amount, rounded, saved, datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    print(f"Paid Rs.{amount:g} -> rounded to Rs.{rounded:g} -> saved Rs.{saved:g}")


def balance():
    total = db().execute("SELECT COALESCE(SUM(saved),0) FROM transactions").fetchone()[0]
    print(f"Wallet balance: Rs.{total:g}")


def history():
    rows = db().execute(
        "SELECT created, paid, saved FROM transactions ORDER BY id DESC LIMIT 10"
    )
    for r in rows:
        print(f"{r[0]}  paid Rs.{r[1]:g}  saved Rs.{r[2]:g}")



def init_extra():
    conn = db()
    conn.execute(
        """CREATE TABLE IF NOT EXISTS withdrawals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        amount REAL, created TEXT)"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS goal (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        name TEXT, target REAL)"""
    )
    conn.commit()
    conn.close()


init_extra()

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    if cmd == "pay":
        step = int(sys.argv[3]) if len(sys.argv) > 3 else 100
        pay(float(sys.argv[2]), step)
    elif cmd == "balance":
        balance()
    elif cmd == "history":
        history()
    else:
        print("Usage: python app.py pay <amount> [step] | balance | history")

