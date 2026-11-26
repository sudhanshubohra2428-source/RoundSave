import random, sqlite3
from datetime import datetime, timedelta
from app import db, round_up

conn = db()
for d in range(25, 0, -1):
    day = datetime.now() - timedelta(days=d)
    for _ in range(random.randint(1, 4)):
        amt = random.choice([47, 83, 120, 180, 235, 325, 410, 96, 152])
        step = random.choice([10, 50, 100])
        rounded, saved = round_up(amt, step)
        ts = day.replace(hour=random.randint(8, 21), minute=random.randint(0, 59)).isoformat(timespec="seconds")
        conn.execute("INSERT INTO transactions (paid, rounded, saved, created) VALUES (?,?,?,?)", (amt, rounded, saved, ts))
conn.commit()
print("demo history added")
