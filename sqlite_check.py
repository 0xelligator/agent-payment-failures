"""Replay expired-order schedules with two independent SQLite connections."""

import sqlite3
from contextlib import ExitStack, closing
from itertools import permutations

from policies import atomic, separate
from race import explore

# Shared in-memory database. Each worker uses a different connection.
URI = "file:orders?mode=memory&cache=shared"


def execute(path, guarded):
    with ExitStack() as stack:
        db = {w: stack.enter_context(closing(sqlite3.connect(
            URI, uri=True, isolation_level=None))) for w in "12"}
        db["1"].executescript("""
            CREATE TABLE orders (id INTEGER PRIMARY KEY, token TEXT NOT NULL);
            CREATE TABLE charges (token TEXT PRIMARY KEY, amount INTEGER);
        """)
        held = {}
        sent = set()
        for worker in path:
            conn = db[worker]
            offer = "B" if worker == "1" else "C"
            if worker in sent:
                return None
            if worker not in held:
                if guarded:
                    conn.execute("INSERT OR IGNORE INTO orders VALUES (1, ?)", (offer,))
                row = conn.execute("SELECT token FROM orders WHERE id = 1").fetchone()
                held[worker] = row[0] if row else None
            elif held[worker] is None:
                conn.execute("INSERT OR REPLACE INTO orders VALUES (1, ?)", (offer,))
                held[worker] = offer
            else:
                conn.execute("INSERT OR IGNORE INTO charges VALUES (?, 100)", (held[worker],))
                sent.add(worker)
        if sent == {"1", "2"}:
            return conn.execute("SELECT sum(amount) FROM charges").fetchone()[0]
        return None


def matrix(guarded):
    # Generate candidate words independently of the Python scheduler.
    words = {"".join(p) for base in ("1122", "11122", "11222", "111222")
             for p in permutations(base)}
    return {w: total for w in sorted(words) if (total := execute(w, guarded)) is not None}


def cross_check():
    for policy in (separate, atomic):
        totals = matrix(policy is atomic)
        simulated = {s.path: len(s.charges) * 100 for s in explore(policy, "expired")}
        if totals != simulated:
            raise ValueError("SQL and model disagree")
        print(f"{policy.__name__}: {len(totals)} schedules agree with SQLite, "
              f"{sum(x > 100 for x in totals.values())} overpaid")


if __name__ == "__main__":
    cross_check()
