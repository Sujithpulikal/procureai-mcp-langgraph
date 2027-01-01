"""Run against the local demo only. Adds simulated records to the active database."""

import json
import os
import uuid
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
url = "http://127.0.0.1:" + os.getenv("APP_PORT", "8000")
client = httpx.Client(base_url=url, timeout=60, trust_env=False)
info = client.get("/api/health").raise_for_status().json()
assert info["provider"] == "demo", "Set LLM_PROVIDER=demo and restart before testing"
assert len(info["servers"]) == 5
assert client.get("/api/workspace").status_code == 401


def sign_in(role):
    password = os.getenv(role.upper() + "_PASSWORD") or os.getenv("DEMO_PASSWORD", "procure-demo")
    token = (
        client.post("/api/login", json={"role": role, "password": password})
        .raise_for_status()
        .json()["token"]
    )
    client.headers["Authorization"] = "Bearer " + token


def ask(text, conversation=None):
    response = client.post(
        "/api/chat", json={"question": text, "conversation": conversation or str(uuid.uuid4())}
    )
    events = [
        json.loads(line[6:])
        for line in response.raise_for_status().text.splitlines()
        if line.startswith("data: ")
    ]
    assert "record" in events[-1], events
    return events[-1]["record"]


def review(row, decision, code):
    response = client.post("/api/review/" + row["id"], json={"approve": decision})
    assert response.status_code == code, response.text
    return response.json()


sign_in("buyer")
assert len(ask("Check stock")["result"]["items"]) == 6
assert len(ask("List suppliers")["result"]["suppliers"]) == 3
assert ask("What is the warranty policy?")["result"]["docs"]
assert ask("Buy 1 laptop under ₹7 lakh")["result"]["need"] == 0
assert ask("Buy 10 laptops under ₹1 lakh")["result"]["best"] is None
assert ask("Buy 10 laptops")["status"] == "done"
first = ask("Compare 10 laptops under ₹7 lakh")
assert first["status"] == "done"
assert ask("Make it 12 instead", first["conversation"])["result"]["need"] == 10
pending = ask("Buy 10 laptops under ₹7 lakh")
assert pending["status"] == "pending"
r = pending["result"]
assert r["best"]["supplier"] == "Northstar" and r["best"]["total"] == 496000
assert len(r["trace"]) == 3 and r["need"] == 8
review(pending, True, 403)
rejected = ask("Buy 12 monitors under ₹2 lakh")
sign_in("manager")
assert review(rejected, False, 200)["status"] == "rejected"
assert review(pending, True, 200)["status"] == "completed"
review(pending, True, 409)
orders = client.get("/api/workspace").json()["orders"]
assert not any(o["id"] == rejected["id"] for o in orders)
assert sum(o["id"] == pending["id"] and bool(o["body"]) for o in orders) == 1
sign_in("buyer")
assert ask("Compare 10 laptops under ₹7 lakh")["result"]["related"]
print(
    "PASS • 5 MCP servers, policy, inventory, quotes, memory, roles, rejection, approval, duplicate prevention and draft."
)
