# RoundSave

A round-up micro-savings app prototype. Every payment is rounded up (to the next Rs. 10, 50 or 100) and the difference is saved in a wallet.

Example: pay Rs. 180, it rounds to Rs. 200, and Rs. 20 goes to the wallet.

## Features
- Round-up logic with selectable step
- Wallet, withdraw and savings goal
- Month-end report, CSV export and daily savings chart
- User register and login (salted PBKDF2 password hashing)

## Run
    pip install -r requirements.txt
    python migrate.py
    python seed.py
    python -m uvicorn server:api --reload

Open http://127.0.0.1:8000 (demo user: create with `python -c "import auth; auth.register('demo','demo123')"`).

Note: payments are simulated. Real UPI integration needs licensed partners (RBI/NPCI).

