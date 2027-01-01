import asyncio
import json
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from backend.config.llm import llm_service
from backend.services.agent.planner import CATEGORIES, HELP, plan
from backend.services.mcp_client.client import registry
from backend.services.memory.recall import recall
from backend.services.prompts.system_prompt import FORMAT


class State(TypedDict, total=False):
    id: str
    owner: str
    question: str
    previous: dict
    plan: dict
    tokens: int
    result: dict
    decision: bool


def rupees(value):
    return f"₹{value:,}"


async def execute(state):
    p = state["plan"]
    kind = p["intent"]
    category = p.get("category", "all")
    r = dict(plan=p, trace=[], tokens=state["tokens"], ready=False, message=p.get("message", HELP))
    jobs = {}
    if kind in ("compare", "order"):
        if (
            category not in CATEGORIES
            or not 1 <= p["quantity"] <= 10000
            or not 0 <= p["budget"] <= 10**12
        ):
            r["message"] = (
                "Use one supported category, 1–10,000 units and a non-negative INR budget up to 1 trillion."
            )
            return {"result": r}
        jobs = {
            "check_stock": {"category": category},
            "compare_prices": {k: p[k] for k in ("category", "quantity", "budget")},
            "search_policy": {"query": category + " warranty existing stock budget approval"},
        }
        r["related"] = recall(state["owner"], category)
    elif kind == "policy":
        jobs = {"search_policy": {"query": p["query"]}}
    elif kind == "stock":
        jobs = {"check_stock": {"category": category}}
    elif kind == "suppliers":
        jobs = {"list_suppliers": {}}
    results = await asyncio.gather(*(registry.invoke(k, a) for k, a in jobs.items()))
    for data, trace in results:
        r.update(data)
        r["trace"].append(trace)

    if kind in ("compare", "order"):
        if r["items"][0]["available"] != r["available"]:
            raise ValueError("Stock changed. Request a new quote.")
        need = r["need"]
        best = next((o for o in r["offers"] if not o["reason"]), None) if need else None
        r["best"] = best
        msg = f"{r['available']} in stock. "
        if not need:
            msg += "Existing inventory covers the full request. No purchase is needed."
            r["offers"] = []
        elif not best:
            msg += f"No single eligible supplier covers the remaining {need} units within your constraints."
        else:
            msg += (
                f"For the remaining {need}, choose {best['supplier']} at {rupees(best['price'])} each. "
                f"Total {rupees(best['total'])}."
            )
            if p["budget"]:
                msg += f" This leaves {rupees(p['budget'] - best['total'])} in the budget."
            else:
                msg += " Specify a total budget to request approval."
            if kind == "order" and p["budget"]:
                r["ready"] = True
                r["draft"] = (
                    f"Dear {best['supplier']},\nPlease confirm availability of {need} × "
                    f"{best['product']} for {rupees(best['total'])} including tax and shipping, "
                    f"with delivery in {best['days']} days.\nProcurement team"
                )
                msg += " Awaiting manager review."
        r["message"] = msg
    elif kind == "policy":
        r["message"] = r["docs"][0]["body"] if r["docs"] else "No matching policy found."
    elif kind == "stock":
        r["message"] = (
            "Current internal inventory. These units can be used before placing an order."
        )
    elif kind == "suppliers":
        r["message"] = "These are the approved suppliers in the sample catalog."
    return {"result": r}


async def format_answer(state):
    r = dict(state["result"])
    model = llm_service.get_general_llm()
    if model and r["trace"]:
        answer = await model.ainvoke(
            [
                ("system", FORMAT),
                (
                    "human",
                    json.dumps({"question": state["question"], "evidence": r}, ensure_ascii=False),
                ),
            ]
        )
        r["tokens"] += (answer.usage_metadata or {}).get("total_tokens", 0)
        if answer.text:
            r["message"] = answer.text
    p = r["plan"]
    r["suggestions"] = ["Show inventory", "Explain the warranty policy"]
    if p["intent"] == "compare" and r.get("best") and p["budget"]:
        r["suggestions"].insert(
            0, f"Buy {p['quantity']} {p['category']} units under ₹{p['budget']}"
        )
    elif p["intent"] in ("policy", "stock", "help"):
        r["suggestions"].insert(0, "Compare 10 laptops under ₹7 lakh")
    return {"result": r}


def approval(state):
    decision = interrupt({"request_id": state["id"], "quote": state["result"]["best"]})
    return {"decision": decision is True}


async def commit(state):
    r = dict(state["result"], ready=False)
    if not state["decision"]:
        r["message"] = "Request rejected. No order or email draft was created."
    else:
        for name in ("create_order", "save_email_draft"):
            data, trace = await registry.invoke(name, {"request_id": state["id"]})
            r.update(data)
            r["trace"] = r["trace"] + [trace]
        r["message"] = f"{r['order']} recorded. The email draft is saved locally. Nothing was sent."
    return {"result": r}


def build(saver):
    graph = StateGraph(State)
    for name, func in [
        ("plan", plan),
        ("read", execute),
        ("format", format_answer),
        ("review", approval),
        ("commit", commit),
    ]:
        graph.add_node(name, func)
    graph.add_edge(START, "plan")
    graph.add_edge("plan", "read")
    graph.add_edge("read", "format")
    graph.add_conditional_edges("format", lambda s: "review" if s["result"]["ready"] else END)
    graph.add_edge("review", "commit")
    graph.add_edge("commit", END)
    return graph.compile(checkpointer=saver)
