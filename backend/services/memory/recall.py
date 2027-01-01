"""Small offline vectorizer. The same feature space is used for both storage modes."""

import hashlib
import json
import math
import re

from database.store import DATABASE, rows, write

SYNONYMS = {
    "cost": "budget",
    "spending": "budget",
    "price": "budget",
    "vendor": "supplier",
    "purchase": "order",
    "buy": "order",
    "guarantee": "warranty",
    "approve": "approval",
    "inventory": "stock",
}


def words(text):
    tokens = re.findall("[a-z0-9]+", text.lower())
    return [
        SYNONYMS.get(w, w)
        for w in tokens
        if len(w) > 2 and w not in "the and what how for can are with from does our about".split()
    ]


def vector(text):
    out = [0.0] * 256
    for token in words(text):
        out[hashlib.sha256(token.encode()).digest()[0]] += 1
    length = math.sqrt(sum(n * n for n in out)) or 1
    return [n / length for n in out]


def similarity(a, b):
    return sum(x * y for x, y in zip(a, b))


def remember(run_id, owner, note):
    if DATABASE:
        write(
            "INSERT INTO memories VALUES(?,?,?,?::vector) ON CONFLICT DO NOTHING",
            run_id,
            owner,
            note,
            json.dumps(vector(note)),
        )
    else:
        write("INSERT OR IGNORE INTO memories VALUES(?,?,?)", run_id, owner, note)


def recall(owner, query):
    v = vector(query)
    if DATABASE:
        matches = rows(
            "SELECT note FROM memories WHERE owner=? AND embedding <=> ?::vector < 0.8 "
            "ORDER BY embedding <=> ?::vector LIMIT 2",
            owner,
            json.dumps(v),
            json.dumps(v),
        )
        return [r["note"] for r in matches]
    notes = rows("SELECT note FROM memories WHERE owner=?", owner)
    scores = sorted([(similarity(v, vector(n["note"])), n["note"]) for n in notes], reverse=True)
    return [note for score, note in scores[:2] if score > 0.2]
