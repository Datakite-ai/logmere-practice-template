"""Count the queries a program sends: one per item (N+1), then one join.

Run from the practice folder: python data/n_plus_one.py
It only reads data/logmere.db (build it first with python data/build_db.py).
"""

import sqlite3

con = sqlite3.connect("data/logmere.db")
sent: list[str] = []
con.set_trace_callback(sent.append)  # record every SQL statement sent

# N+1: one query for the list of events, then one more query per event.
events = con.execute(
    "SELECT id, account_id FROM events WHERE kind = 'failed' ORDER BY ts DESC LIMIT 200"
).fetchall()
for _event_id, account_id in events:
    con.execute("SELECT customer FROM accounts WHERE id = ?", (account_id,)).fetchone()
for sql in sent[:6]:
    print(sql)
print(f"... and {len(sent) - 6} more: {len(sent)} queries")

# The fix: one join brings the customer along with each event.
sent.clear()
rows = con.execute(
    "SELECT events.id, accounts.customer FROM events"
    " LEFT JOIN accounts ON events.account_id = accounts.id"
    " WHERE events.kind = 'failed' ORDER BY events.ts DESC LIMIT 200"
).fetchall()
print(f"join: {len(sent)} query, {len(rows)} rows")
