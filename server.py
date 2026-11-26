from datetime import datetime
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel
from app import db, round_up
import auth

api = FastAPI(title="RoundSave")


class Creds(BaseModel):
    username: str
    password: str


class Payment(BaseModel):
    amount: float
    step: int = 100


class Withdraw(BaseModel):
    amount: float


class Goal(BaseModel):
    name: str
    target: float


def uid_of(token):
    uid = auth.user_from_token(token)
    if not uid:
        raise HTTPException(status_code=401, detail="Please login")
    return uid


def wallet_balance(conn, uid):
    earned = conn.execute(
        "SELECT COALESCE(SUM(saved),0) FROM transactions WHERE user_id = ?", (uid,)
    ).fetchone()[0]
    taken = conn.execute(
        "SELECT COALESCE(SUM(amount),0) FROM withdrawals WHERE user_id = ?", (uid,)
    ).fetchone()[0]
    return earned - taken


@api.post("/register")
def do_register(c: Creds):
    token, err = auth.register(c.username, c.password)
    return {"ok": token is not None, "token": token, "error": err}


@api.post("/login")
def do_login(c: Creds):
    token, err = auth.login(c.username, c.password)
    return {"ok": token is not None, "token": token, "error": err}


@api.post("/pay")
def make_payment(p: Payment, x_token: str = Header(None)):
    uid = uid_of(x_token)
    rounded, saved = round_up(p.amount, p.step)
    conn = db()
    conn.execute(
        "INSERT INTO transactions (paid, rounded, saved, created, user_id) VALUES (?,?,?,?,?)",
        (p.amount, rounded, saved, datetime.now().isoformat(timespec="seconds"), uid),
    )
    conn.commit()
    return {"paid": p.amount, "rounded": rounded, "saved": saved}


@api.get("/summary")
def summary(x_token: str = Header(None)):
    uid = uid_of(x_token)
    conn = db()
    month = datetime.now().strftime("%Y-%m")
    m = conn.execute(
        "SELECT COALESCE(SUM(saved),0), COUNT(*) FROM transactions WHERE user_id = ? AND created LIKE ?",
        (uid, month + "%"),
    ).fetchone()
    rows = conn.execute(
        "SELECT created, paid, rounded, saved FROM transactions WHERE user_id = ? ORDER BY id DESC LIMIT 10",
        (uid,),
    ).fetchall()
    return {
        "balance": wallet_balance(conn, uid),
        "month_saved": m[0],
        "month_count": m[1],
        "history": [
            {"created": r[0], "paid": r[1], "rounded": r[2], "saved": r[3]} for r in rows
        ],
    }



@api.post("/withdraw")
def withdraw(w: Withdraw, x_token: str = Header(None)):
    uid = uid_of(x_token)
    conn = db()
    bal = wallet_balance(conn, uid)
    if w.amount <= 0 or w.amount > bal:
        return {"ok": False, "error": "Invalid amount. Available: Rs. " + str(bal)}
    conn.execute(
        "INSERT INTO withdrawals (amount, created, user_id) VALUES (?,?,?)",
        (w.amount, datetime.now().isoformat(timespec="seconds"), uid),
    )
    conn.commit()
    return {"ok": True, "balance": bal - w.amount}


@api.post("/goal")
def set_goal(g: Goal, x_token: str = Header(None)):
    uid = uid_of(x_token)
    conn = db()
    conn.execute(
        "INSERT OR REPLACE INTO goals (user_id, name, target) VALUES (?,?,?)",
        (uid, g.name, g.target),
    )
    conn.commit()
    return {"ok": True}


@api.get("/goal")
def get_goal(x_token: str = Header(None)):
    uid = uid_of(x_token)
    conn = db()
    row = conn.execute("SELECT name, target FROM goals WHERE user_id = ?", (uid,)).fetchone()
    bal = wallet_balance(conn, uid)
    if not row:
        return {"set": False, "balance": bal}
    pct = min(100, round(bal / row[1] * 100, 1)) if row[1] else 0
    return {"set": True, "name": row[0], "target": row[1], "balance": bal, "percent": pct}


@api.get("/report/{month}")
def monthly_report(month: str, x_token: str = Header(None)):
    uid = uid_of(x_token)
    rows = db().execute(
        "SELECT saved FROM transactions WHERE user_id = ? AND created LIKE ?",
        (uid, month + "%"),
    ).fetchall()
    total = sum(r[0] for r in rows)
    return {
        "month": month,
        "payments": len(rows),
        "total_saved": total,
        "average_per_payment": round(total / len(rows), 2) if rows else 0,
        "projected_yearly": round(total * 12, 2),
    }


@api.get("/daily")
def daily_savings(x_token: str = Header(None)):
    uid = uid_of(x_token)
    rows = db().execute(
        "SELECT substr(created,1,10), SUM(saved) FROM transactions WHERE user_id = ? "
        "GROUP BY substr(created,1,10) ORDER BY 1 DESC LIMIT 30",
        (uid,),
    ).fetchall()
    rows.reverse()
    return {"days": [r[0] for r in rows], "saved": [r[1] for r in rows]}


@api.get("/export/{month}", response_class=PlainTextResponse)
def export_csv(month: str, token: str = ""):
    uid = uid_of(token)
    rows = db().execute(
        "SELECT created, paid, rounded, saved FROM transactions WHERE user_id = ? AND created LIKE ? ORDER BY id",
        (uid, month + "%"),
    ).fetchall()
    lines = ["date,paid,rounded,saved"] + [f"{r[0]},{r[1]:g},{r[2]:g},{r[3]:g}" for r in rows]
    return "\n".join(lines)


@api.get("/", response_class=HTMLResponse)
def home():
    with open("index.html", encoding="utf-8") as f:
        return f.read()

