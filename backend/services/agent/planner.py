import json
import re

from backend.config.llm import llm_service
from backend.services.mcp_client.client import registry
from backend.services.prompts.system_prompt import PLANNER

CATEGORIES = ("laptop", "monitor", "keyboard", "headset", "mouse", "webcam")
HELP = "Try a request for laptops, monitors, keyboards, headsets, mice or webcams. Include the quantity and your total budget in rupees."
WRITE = r"\b(buy|purchase|order|prepare|procure|approval request|request approval)\b"
READ = ("check_stock", "compare_prices", "search_policy", "list_suppliers")


def demo_plan(text, previous):
    q = text.lower().replace(",", "").replace("mice", "mouse")
    if re.search(
        r"\b(?:do not|don.t|cancel|never|no need to)\s+(?:place|buy|purchase|order|procure)", q
    ):
        return {
            "intent": "help",
            "message": "No new order requested. Open Approvals to reject a pending request.",
        }
    cats = [c for c in CATEGORIES if c in q]
    if len(cats) > 1:
        return {"intent": "help", "message": "Please request one product category at a time."}
    follow = bool(
        re.search(r"\b(instead|same|those|them|that|it|change|make|what if|how about)\b", q)
    )
    base = previous if follow and (not cats or previous.get("category") in cats) else {}
    category = cats[0] if cats else base.get("category", "all")
    if re.search(r"polic|warrant|rules|how .*approv|why |requirement|who .*approv", q):
        return {"intent": "policy", "query": text}
    if re.search(r"\b(inventory|stock|available|on hand)\b", q) and not re.search(WRITE, q):
        return {"intent": "stock", "category": category}
    if category == "all":
        return {"intent": "suppliers" if "supplier" in q or "vendor" in q else "help"}
    budget = re.search(
        r"(?:₹|\brs\.?|inr|budget(?: of)?|under|within|below|up to)\s*(?:₹|\brs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(lakhs?|lac[s]?|k|l\b)?",
        q,
    )
    if not budget:
        budget = re.search(r"(\d+(?:\.\d+)?)\s*(lakhs?|lac[s]?|k\b|l\b|rupees|inr)", q)
    limit = base.get("budget", 0)
    if budget:
        if len(budget.group(1)) > 15:
            return {"intent": "help", "message": "Please provide a smaller INR budget."}
        unit = budget.group(2) or ""
        limit = int(
            float(budget.group(1))
            * (100000 if unit.startswith("l") else 1000 if unit == "k" else 1)
        )
        q = q[: budget.start()] + " " + q[budget.end() :]
    number = re.search(r"\b(\d+)\b", q)
    quantity = int(number.group(1)) if number else base.get("quantity", 0)
    if not quantity:
        return {
            "intent": "help",
            "message": f"How many {category}s do you need? Please include the quantity and category together.",
        }
    return {
        "intent": "order" if re.search(WRITE, q) else "compare",
        "category": category,
        "quantity": quantity,
        "budget": limit,
    }


async def plan(state):
    model = llm_service.get_agent_llm()
    text = state["question"]
    if model is None:
        return {"plan": demo_plan(text, state["previous"]), "tokens": 0}
    agent = model.bind_tools([registry.tools[name] for name in READ])
    answer = await agent.ainvoke(
        [
            ("system", PLANNER),
            ("human", json.dumps({"previous": state["previous"], "question": text})),
        ]
    )
    tokens = (answer.usage_metadata or {}).get("total_tokens", 0)
    calls = {c["name"]: c["args"] for c in answer.tool_calls if c["name"] in READ}
    p = {"intent": "help", "message": answer.text[:300] or HELP}
    if "compare_prices" in calls:
        args = calls["compare_prices"]
        p = dict(
            intent="order" if re.search(WRITE, text.lower()) else "compare",
            category=args.get("category"),
            quantity=int(args.get("quantity", 0)),
            budget=int(args.get("budget", 0)),
        )
    elif "check_stock" in calls:
        p = dict(intent="stock", category=calls["check_stock"].get("category", "all"))
    elif "list_suppliers" in calls:
        p = dict(intent="suppliers")
    elif "search_policy" in calls:
        p = dict(intent="policy", query=calls["search_policy"].get("query", text))
    return {"plan": p, "tokens": tokens}
