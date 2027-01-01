import json

from database.store import load_run, now, quotes, write


def create_order(request_id: str) -> dict:
    """Record only the exact quote from an approved request, once."""
    run = load_run(request_id)
    if run["status"] != "approved":
        raise ValueError("Manager approval required")
    result = run["result"]
    plan = result["plan"]
    quote = quotes(plan["category"], plan["quantity"], plan["budget"])
    best = next((o for o in quote["offers"] if not o["reason"]), None)
    if (
        not best
        or not plan["budget"]
        or not quote["need"]
        or best != result["best"]
        or quote["need"] != result["need"]
        or plan["intent"] != "order"
    ):
        raise ValueError("Quote changed or missing. Request a fresh approval.")
    details = dict(best, quantity=quote["need"], owner=run["owner"])
    write(
        "INSERT INTO orders VALUES(?,?,?) ON CONFLICT DO NOTHING",
        request_id,
        json.dumps(details),
        now(),
    )
    return {"order": "PO-" + request_id[:8].upper(), "details": details}
