"""SQLite for the laptop run, PostgreSQL for Compose. Bind all data values."""

import csv
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from backend.config.settings import DATABASE, ROOT, RUNTIME


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


@contextmanager
def connect():
    if DATABASE:
        import psycopg
        from psycopg.rows import dict_row

        db = psycopg.connect(DATABASE, row_factory=dict_row)
    else:
        db = sqlite3.connect(RUNTIME / "procure.db", timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
    try:
        with db:
            yield db
    finally:
        db.close()


def execute(db, sql, args=()):
    return db.execute(sql.replace("?", "%s") if DATABASE else sql, args)


def rows(sql, *args):
    with connect() as db:
        return [dict(r) for r in execute(db, sql, args).fetchall()]


def write(sql, *args):
    with connect() as db:
        return execute(db, sql, args).rowcount


def init():
    with connect() as db:
        for sql in (ROOT / "database/schema.sql").read_text().split(";"):
            if sql.strip():
                execute(db, sql)
        if DATABASE:
            execute(db, "CREATE EXTENSION IF NOT EXISTS vector")
            execute(db, "ALTER TABLE memories ADD COLUMN IF NOT EXISTS embedding vector(256)")
        for table in ("inventory", "products"):
            with (ROOT / f"data/{table}.csv").open(encoding="utf8") as f:
                records = csv.reader(f)
                keys = next(records)
                for record in records:
                    marks = ",".join("?" for _ in keys)
                    execute(
                        db, f"INSERT INTO {table} VALUES({marks}) ON CONFLICT DO NOTHING", record
                    )


def quotes(category, quantity, budget):
    stock = rows("SELECT * FROM inventory WHERE category=?", category)
    if not stock or not 1 <= quantity <= 10000 or budget < 0:
        raise ValueError("Invalid request")
    available = stock[0]["available"]
    need = max(0, quantity - available)
    offers = rows("SELECT * FROM products WHERE category=? ORDER BY price, days", category)
    for offer in offers:
        total = need * offer["price"]
        reason = ""
        if offer["warranty"] < (3 if category in ("laptop", "monitor") else 1):
            reason = "Warranty too short"
        elif offer["stock"] < need:
            reason = "Insufficient stock"
        elif budget and total > budget:
            reason = "Over budget"
        offer.update(total=total, reason=reason)
    return dict(available=available, need=need, offers=offers)


def load_run(run_id):
    record = rows("SELECT * FROM runs WHERE id=?", run_id)
    if not record:
        raise ValueError("Unknown request")
    row = record[0]
    row["result"] = json.loads(row.pop("payload"))
    return row
