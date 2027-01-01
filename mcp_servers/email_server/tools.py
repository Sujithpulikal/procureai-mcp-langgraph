from database.store import load_run, now, rows, write


def save_email_draft(request_id: str) -> dict:
    """Save the reviewed email for an approved, recorded order. Never transmits email."""
    run = load_run(request_id)
    if run["status"] != "approved" or not rows("SELECT id FROM orders WHERE id=?", request_id):
        raise ValueError("Approved order required")
    body = run["result"]["draft"]
    write("INSERT INTO drafts VALUES(?,?,?) ON CONFLICT DO NOTHING", request_id, body, now())
    return {"draft": body}
